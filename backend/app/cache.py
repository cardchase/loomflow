import datetime as dt
import json
import logging
import re
import threading
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

import polars as pl

from app.paths import CACHE_DIR
from app.utils.json_safe import json_safe, rows_json_safe

logger = logging.getLogger("loomflow")

PREVIEW_ROWS = 100
_PRIVATE = ("_df", "_ports_df", "_version")


def _safe_id(value: str) -> str:
    """Ids come from the client and end up in file names."""
    return re.sub(r"[^\w\-]", "_", str(value))[:120] or "default"


def _describe(df: Optional[pl.DataFrame], semantic: Dict[str, str]) -> Dict[str, Any]:
    if df is None:
        return {"schema": [], "preview": [], "row_count": 0, "column_count": 0}
    schema = []
    for name, dtype in df.schema.items():
        column = {"name": name, "type": str(dtype)}
        if name in semantic and dtype.is_numeric():
            column["semantic_type"] = semantic[name]
        schema.append(column)
    return {"schema": schema, "preview": rows_json_safe(df.head(PREVIEW_ROWS)), "row_count": df.height, "column_count": df.width}


class PipelineCache:
    """Results, logs and status of one workflow tab."""

    def __init__(self, session_id: str = "default"):
        self._lock = threading.RLock()
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._global_logs: List[str] = []
        self._node_statuses: Dict[str, str] = {}
        self._versions: Dict[str, int] = {}
        self._version = 0
        self._global_cancel_flag = False
        self._cancelled_nodes: set = set()
        self._is_running = False
        self.session_id = session_id
        self.cache_dir = Path(CACHE_DIR) / _safe_id(session_id)

    # -- running and cancelling

    def try_start(self) -> bool:
        """Claim the session for a run. False if one is already going."""
        with self._lock:
            if self._is_running:
                return False
            self._is_running = True
            self._global_cancel_flag = False
            self._cancelled_nodes.clear()
            return True

    def get_is_running(self) -> bool:
        with self._lock:
            return self._is_running

    def set_is_running(self, val: bool) -> None:
        with self._lock:
            self._is_running = val

    def cancel_pipeline(self) -> None:
        with self._lock:
            # A cancel that arrives after the run ended must not stop the next one.
            self._global_cancel_flag = self._is_running

    def cancel_node(self, node_id: str) -> None:
        with self._lock:
            if self._is_running:
                self._cancelled_nodes.add(node_id)

    def is_cancelled(self, node_id: Optional[str] = None) -> bool:
        with self._lock:
            return self._global_cancel_flag or (node_id is not None and node_id in self._cancelled_nodes)

    # -- storing

    def _touch(self, node_id: str) -> None:
        self._version += 1
        self._versions[node_id] = self._version

    def clear_except(self, keep_node_ids: Iterable[str]) -> None:
        with self._lock:
            keep = set(keep_node_ids)
            self._cache = {k: v for k, v in self._cache.items() if k in keep}
            self._node_statuses = {k: v for k, v in self._node_statuses.items() if k in keep}
            self._global_logs.clear()

    def clear(self) -> None:
        self.clear_except([])

    def set_node_result(self, node_id: str, data: Any, duration_ms: float, logs: List[str],
                        semantic_metadata: Optional[Dict[str, str]] = None, status: str = "success", fingerprint: str = "") -> None:
        semantic = semantic_metadata or {}
        # Previews are built outside the lock, so status polling never waits for them.
        if isinstance(data, dict):
            ports_df = {port: df for port, df in data.items() if df is not None}
            ports = {port: _describe(df, semantic) for port, df in ports_df.items()}
            primary = next(iter(ports.values()), _describe(None, semantic))
            entry = {**primary, "ports": ports, "_ports_df": ports_df}
        else:
            entry = {**_describe(data, semantic), "_df": data}
        entry.update(status=status, duration_ms=duration_ms, logs=list(logs), error=None, semantic_metadata=semantic, fingerprint=fingerprint)
        with self._lock:
            self._cache[node_id] = entry
            self._node_statuses[node_id] = status
            self._touch(node_id)

    def set_node_error(self, node_id: str, error_msg: str, duration_ms: float, logs: List[str]) -> None:
        with self._lock:
            self._cache[node_id] = {
                "status": "error", "schema": [], "preview": [], "row_count": 0, "column_count": 0,
                "duration_ms": duration_ms, "logs": logs + [f"Error: {error_msg}"], "error": error_msg,
                "semantic_metadata": {}, "_df": None,
            }
            self._node_statuses[node_id] = "error"
            self._touch(node_id)

    def set_node_skipped(self, node_id: str, reason: str, retain_cache: bool = False) -> None:
        with self._lock:
            existing = self._cache.get(node_id)
            if retain_cache and existing and existing.get("status") in ("success", "skipped"):
                existing["status"] = "skipped"
                if not existing["logs"] or existing["logs"][-1] != reason:
                    existing["logs"] = existing["logs"] + [reason]
            else:
                self._cache[node_id] = {
                    "status": "skipped", "schema": [], "preview": [], "row_count": 0, "column_count": 0,
                    "duration_ms": 0, "logs": [reason], "error": None, "semantic_metadata": {}, "_df": None,
                }
            self._node_statuses[node_id] = "skipped"
            self._touch(node_id)

    def set_node_status(self, node_id: str, status: str) -> None:
        with self._lock:
            self._node_statuses[node_id] = status
            self._touch(node_id)

    def add_global_log(self, message: str) -> None:
        line = f"[{dt.datetime.now().strftime('%H:%M:%S')}] {message}"
        logger.info("[%s] %s", self.session_id, message)
        with self._lock:
            self._global_logs.append(line)

    # -- reading

    def get_node_df(self, node_id: str, port_id: Optional[str] = "output") -> Optional[pl.DataFrame]:
        with self._lock:
            node = self._cache.get(node_id)
            if not node:
                return None
            ports = node.get("_ports_df")
            if ports is None:
                return node.get("_df")
            if port_id in ports:
                return ports[port_id]
            return next(iter(ports.values()), None) if port_id in (None, "", "output") else None

    def get_node_result_payload(self, node_id: str) -> Dict[str, Any]:
        with self._lock:
            return {k: v for k, v in self._cache.get(node_id, {}).items() if k not in _PRIVATE}

    def get_all_results(self) -> Dict[str, Dict[str, Any]]:
        with self._lock:
            return {n: {k: v for k, v in data.items() if k not in _PRIVATE} for n, data in self._cache.items()}

    def get_global_logs(self) -> List[str]:
        with self._lock:
            return list(self._global_logs)

    def get_status_payload(self, since: int = 0) -> Dict[str, Any]:
        """Status of every tool. Data is only included for tools that changed after version `since`."""
        with self._lock:
            payload = {}
            for node_id, status in self._node_statuses.items():
                payload[node_id] = {"status": status}
                if self._versions.get(node_id, 0) > since:
                    node = self._cache.get(node_id, {})
                    payload[node_id].update({k: node.get(k) for k in (
                        "row_count", "column_count", "preview", "schema", "ports", "error", "duration_ms")})
                    payload[node_id]["logs"] = node.get("logs", [])
            return payload

    @property
    def version(self) -> int:
        with self._lock:
            return self._version

    # -- "Cache" button: results that survive a restart

    def _paths(self, node_id: str) -> tuple:
        base = _safe_id(node_id)
        return self.cache_dir / f"{base}_meta.json", self.cache_dir / f"{base}.parquet"

    def save_node_to_disk(self, node_id: str) -> None:
        with self._lock:
            node = self._cache.get(node_id)
            if not node or node.get("status") not in ("success", "skipped"):
                return
            node = dict(node)
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            meta_path, df_path = self._paths(node_id)
            meta = {k: v for k, v in node.items() if k not in _PRIVATE}
            if node.get("_df") is not None:
                node["_df"].write_parquet(df_path)
            for port, df in (node.get("_ports_df") or {}).items():
                df.write_parquet(self.cache_dir / f"{_safe_id(node_id)}_port_{_safe_id(port)}.parquet")
            meta_path.write_text(json.dumps(json_safe(meta)), encoding="utf-8")
        except Exception as exc:
            logger.warning("Could not save the cached result of %s: %s", node_id, exc)

    def load_node_from_disk(self, node_id: str, fingerprint: str = "") -> bool:
        meta_path, df_path = self._paths(node_id)
        if not meta_path.exists():
            return False
        try:
            entry = json.loads(meta_path.read_text(encoding="utf-8"))
            if entry.get("fingerprint", "") != fingerprint:
                return False
            if "ports" in entry:
                entry["_ports_df"] = {
                    port: pl.read_parquet(self.cache_dir / f"{_safe_id(node_id)}_port_{_safe_id(port)}.parquet", glob=False)
                    for port in entry["ports"]}
            else:
                entry["_df"] = pl.read_parquet(df_path, glob=False)
        except Exception as exc:
            logger.warning("Could not load the cached result of %s: %s", node_id, exc)
            return False
        with self._lock:
            self._cache[node_id] = entry
            self._node_statuses[node_id] = "success"
            entry["status"] = "success"
            self._touch(node_id)
        return True


class CacheManager:
    def __init__(self) -> None:
        self._caches: Dict[str, PipelineCache] = {}
        self._lock = threading.Lock()

    def get_cache(self, session_id: Optional[str]) -> PipelineCache:
        key = str(session_id or "default")
        with self._lock:
            if key not in self._caches:
                self._caches[key] = PipelineCache(key)
            return self._caches[key]

    def drop(self, session_id: str) -> None:
        """Forget a session and free its data. Used when a tab closes and after a scheduled run."""
        with self._lock:
            cache = self._caches.get(session_id)
            if cache is None:
                return
            if cache.get_is_running():
                cache.cancel_pipeline()
            del self._caches[session_id]


cache_manager = CacheManager()
