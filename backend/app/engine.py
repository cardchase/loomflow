"""Runs a workflow: decides which tools are needed, puts them in order and passes data along the wires."""
import hashlib
import json
import re
import time
from typing import Any, Dict, List, Set, Tuple

import pandas  # noqa: F401  Loaded before any run: Plotly uses it as soon as it sees it, even while another workflow is still loading it.
import polars as pl

from app.cache import PipelineCache, cache_manager
from app.registry import get_class
from app.tools.base import CancelledError
from app.utils.dtypes import explain_overflow

NON_TOOLS = {"container", "comment", "commentNode", "containerNode", "group"}


class AlreadyRunningError(RuntimeError):
    pass


class UpstreamError(RuntimeError):
    """A tool before this one failed, so this one has nothing to work with."""


def normalize_pipeline(pipeline: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Accept both shapes a workflow comes in: the one the canvas sends to run, and the
    one it saves to a file, where settings live in data.parameters and ports in
    sourceHandle and targetHandle.
    """
    nodes = []
    for raw in pipeline.get("nodes") or []:
        if not raw.get("id"):
            continue
        data = raw.get("data") or {}
        parameters = raw.get("parameters") if raw.get("parameters") is not None else data.get("parameters")
        nodes.append({"id": str(raw["id"]), "type": raw.get("type"), "data": data,
                      "parameters": dict(parameters or {}), "parentId": raw.get("parentId")})
    edges = []
    for raw in pipeline.get("edges") or []:
        # Collapsing a container points its wires at the container and keeps the real ends here.
        edges.append({
            "source": str(raw.get("originalSource") or raw.get("source")),
            "target": str(raw.get("originalTarget") or raw.get("target")),
            "sourcePort": raw.get("sourcePort") or raw.get("originalSourceHandle") or raw.get("sourceHandle") or "output",
            "targetPort": raw.get("targetPort") or raw.get("originalTargetHandle") or raw.get("targetHandle") or "input",
        })
    return nodes, edges


def _label(node: Dict[str, Any]) -> str:
    return str((node.get("data") or {}).get("label") or node.get("type") or node["id"])


def _node_number(node_id: str) -> Tuple[int, str]:
    match = re.search(r"\d+", node_id)
    return (int(match.group()) if match else 0, node_id)


def _enabled(node_id: str, nodes: Dict[str, Dict[str, Any]]) -> bool:
    """A tool is off when any container around it is off."""
    seen = set()
    current = nodes.get(node_id)
    while current and current["id"] not in seen:
        seen.add(current["id"])
        if current["type"] in NON_TOOLS and current["data"].get("enabled") is False:
            return False
        current = nodes.get(current.get("parentId"))
    return True


def _port_ids(ports: List[Dict[str, Any]]) -> List[str]:
    return [p["id"] for p in ports]


def _fingerprints(nodes: Dict[str, Dict[str, Any]], links) -> Dict[str, str]:
    """
    A mark for each tool that changes when its settings, or anything before it, change.
    A cached result is only reused while its mark is still the same.
    """
    done: Dict[str, str] = {}

    def mark(node_id: str, path: Tuple[str, ...]) -> str:
        if node_id in done or node_id in path:
            return done.get(node_id, "loop")
        settings = {k: v for k, v in nodes[node_id]["parameters"].items() if k != "isCached"}
        before = [[port, [[mark(source, path + (node_id,)), out] for source, out in sources]] for port, sources in sorted(links[node_id].items())]
        text = json.dumps([nodes[node_id]["type"], settings, before], sort_keys=True, default=str)
        done[node_id] = hashlib.sha256(text.encode()).hexdigest()
        return done[node_id]

    for node_id in nodes:
        mark(node_id, ())
    return done


def _wire_up(edges, nodes: Dict[str, Dict[str, Any]]):
    """
    Returns (links, predecessors, notes). links[target][port] is a list of (source, source port).
    """
    notes: List[str] = []
    links: Dict[str, Dict[str, List[Tuple[str, str]]]] = {n: {} for n in nodes}
    predecessors: Dict[str, Set[str]] = {n: set() for n in nodes}
    for edge in edges:
        source, target = edge["source"], edge["target"]
        if source not in nodes or target not in nodes:
            continue
        src_port, tgt_port = edge["sourcePort"], edge["targetPort"]
        src_cls, tgt_cls = get_class(nodes[source]["type"]), get_class(nodes[target]["type"])
        if src_cls:
            ids = _port_ids(src_cls.output_ports())
            if src_port not in ids and src_port == "output" and ids:
                src_port = ids[0]  # Files saved before tools had named outputs.
            if src_port not in ids:
                notes.append(f"Ignored a wire from {_label(nodes[source])}: it has no '{src_port}' output.")
                continue
        if tgt_cls:
            ids = _port_ids(tgt_cls.input_ports())
            if tgt_port not in ids and tgt_port == "input" and len(ids) == 1:
                tgt_port = ids[0]
            if tgt_port not in ids:
                notes.append(f"Ignored a wire into {_label(nodes[target])}: it has no '{tgt_port}' input.")
                continue
        predecessors[target].add(source)
        port_links = links[target].setdefault(tgt_port, [])
        if (source, src_port) not in port_links:
            port_links.append((source, src_port))
    return links, predecessors, notes


def _needed(nodes, predecessors, cached: Set[str]) -> Set[str]:
    """Walk back from the ends of the flow. A cached tool is a data source, so nothing before it is needed."""
    sources = {p for preds in predecessors.values() for p in preds}
    queue = [n for n in nodes if n not in sources] or list(nodes)
    needed: Set[str] = set()
    while queue:
        current = queue.pop()
        if current in needed:
            continue
        needed.add(current)
        if current not in cached:
            queue.extend(predecessors[current])
    return needed


def _order(needed: Set[str], predecessors, cached: Set[str]) -> List[str]:
    """Depth first, lowest tool number first, so one branch finishes before the next starts."""
    pending = {n: ({p for p in predecessors[n] if p in needed} if n not in cached else set()) for n in needed}
    children: Dict[str, List[str]] = {n: [] for n in needed}
    for node, preds in pending.items():
        for p in preds:
            children[p].append(node)
    remaining = {n: len(p) for n, p in pending.items()}
    stack = sorted((n for n, count in remaining.items() if count == 0), key=_node_number, reverse=True)
    order = []
    while stack:
        current = stack.pop()
        order.append(current)
        ready = []
        for child in children[current]:
            remaining[child] -= 1
            if remaining[child] == 0:
                ready.append(child)
        stack.extend(sorted(ready, key=_node_number, reverse=True))
    if len(order) != len(needed):
        raise ValueError("The workflow loops back on itself. Remove one of the wires in the loop.")
    return order


def execute_pipeline(pipeline_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run a workflow and return {"status", "failed_nodes", "global_logs", "results"}.
    Status is "error" if any tool failed and "cancelled" if the run was stopped.
    """
    session_id = pipeline_data.get("session_id") or "default"
    cache = cache_manager.get_cache(session_id)
    if not cache.try_start():
        raise AlreadyRunningError("This workflow is already running.")
    try:
        return _run(pipeline_data, session_id, cache)
    finally:
        cache.set_is_running(False)


def _run(pipeline_data: Dict[str, Any], session_id: str, cache: PipelineCache) -> Dict[str, Any]:
    started = time.time()
    workflow_name = pipeline_data.get("workflow_name") or session_id
    all_nodes, edges = normalize_pipeline(pipeline_data)
    by_id = {n["id"]: n for n in all_nodes}

    nodes = {n["id"]: n for n in all_nodes if n["type"] not in NON_TOOLS and _enabled(n["id"], by_id)}
    off = [n["id"] for n in all_nodes if n["type"] not in NON_TOOLS and n["id"] not in nodes]
    links, predecessors, notes = _wire_up(edges, nodes)
    marks = _fingerprints(nodes, links)

    # Tools whose previous result is reused, because the person cached them.
    cached: Set[str] = set()
    for node_id, node in nodes.items():
        if not node["parameters"].get("isCached"):
            continue
        existing = cache.get_node_result_payload(node_id)
        if existing.get("status") == "success" and existing.get("fingerprint") == marks[node_id]:
            cached.add(node_id)
            cache.save_node_to_disk(node_id)
        elif cache.load_node_from_disk(node_id, marks[node_id]):
            cached.add(node_id)
    cache.clear_except(cached | set(off))
    for note in notes:
        cache.add_global_log(note)
    for node_id in off:
        cache.set_node_skipped(node_id, "Skipped: its container is switched off.", retain_cache=True)

    needed = _needed(nodes, predecessors, cached)
    try:
        order = _order(needed, predecessors, cached)
    except ValueError as exc:
        cache.add_global_log(str(exc))
        return {"status": "error", "error": str(exc), "failed_nodes": [], "global_logs": cache.get_global_logs(), "results": {}}

    to_run = [n for n in order if n not in cached]
    cache.add_global_log(f"Running {len(to_run)} of {len(nodes)} tools." + (f" {len(cached)} reused from cache." if cached else ""))
    for node_id in nodes:
        if node_id not in needed:
            cache.set_node_skipped(node_id, "Skipped: the result after it is cached.")
    for node_id in to_run:
        cache.set_node_status(node_id, "waiting")

    failed: List[str] = []
    numbers = {node_id: i for i, node_id in enumerate(order, 1)}
    stopped = False
    for node_id in to_run:
        node = nodes[node_id]
        name = f"{_label(node)} [{numbers[node_id]}]"
        if stopped or cache.is_cancelled():
            stopped = True
            cache.set_node_skipped(node_id, "Skipped: the run was stopped.")
            continue
        if not _run_node(node, name, links[node_id], nodes, cache, session_id, workflow_name, marks[node_id]):
            failed.append(node_id)

    stopped = stopped or cache.is_cancelled()
    status = "cancelled" if stopped else "error" if failed else "success"
    outcome = {"cancelled": "Stopped", "error": f"Finished with {len(failed)} failed tool(s)", "success": "Finished"}[status]
    cache.add_global_log(f"{outcome} in {(time.time() - started):.2f}s.")
    return {"status": status, "failed_nodes": failed, "global_logs": cache.get_global_logs(),
            "results": cache.get_all_results(), "version": cache.version}


def _collect_inputs(links, nodes, node_cls, cache: PipelineCache, logs: List[str]):
    inputs: Dict[str, Any] = {}
    semantic: Dict[str, str] = {}
    ports = {p["id"]: p for p in node_cls.input_ports()}
    for port, sources in links.items():
        frames = []
        for src_id, src_port in sources:
            upstream = cache.get_node_result_payload(src_id)
            if upstream.get("status") == "error":
                raise UpstreamError(f"Skipped, because {_label(nodes[src_id])} before it failed.")
            df = cache.get_node_df(src_id, src_port)
            if df is None and upstream.get("status") == "skipped":
                raise UpstreamError(f"Skipped, because {_label(nodes[src_id])} before it was skipped.")
            if df is None:
                raise RuntimeError(f"{_label(nodes[src_id])} before it gave no data.")
            frames.append(df)
            semantic.update({c: t for c, t in (upstream.get("semantic_metadata") or {}).items() if c in df.columns})
            logs.append(f"Received {df.height:,} rows and {df.width} columns from {_label(nodes[src_id])}.")
        if ports.get(port, {}).get("multiple"):
            inputs[port] = frames
        else:
            if len(frames) > 1:
                raise RuntimeError(f"The '{ports[port].get('label', port)}' input takes one wire but has {len(frames)}. "
                                   "Use a Union tool to combine them.")
            inputs[port] = frames[0]
    for port in ports.values():
        if port["id"] not in inputs and not port.get("optional"):
            which = f"its {port.get('label', port['id'])} input" if len(ports) > 1 else "it"
            raise RuntimeError(f"Connect data to {which} first.")
    return inputs, semantic


def _run_node(node, name: str, links, nodes, cache: PipelineCache, session_id: str, workflow_name: str, fingerprint: str) -> bool:
    node_id, logs = node["id"], []
    started = time.time()
    elapsed = lambda: (time.time() - started) * 1000
    executor = None
    try:
        node_cls = get_class(node["type"])
        if node_cls is None:
            raise RuntimeError(f"There is no tool of type '{node['type']}'.")
        if cache.is_cancelled(node_id):
            raise CancelledError("Stopped.")
        inputs, semantic = _collect_inputs(links, nodes, node_cls, cache, logs)
        cache.set_node_status(node_id, "running")

        executor = node_cls(node_id, node["parameters"])
        executor.session_id = session_id
        executor.workflow_name = workflow_name
        executor.is_cancelled = lambda: cache.is_cancelled(node_id)
        executor.upstream_semantic_metadata = semantic
        result = executor.execute(inputs)
        if not isinstance(result, (pl.DataFrame, dict)):
            raise RuntimeError(f"The tool returned {type(result).__name__} instead of a table.")
        if cache.is_cancelled(node_id):
            raise CancelledError("Stopped.")

        if isinstance(result, dict):
            rows = ", ".join(f"{port}: {df.height:,}" for port, df in result.items() if df is not None)
        else:
            rows = f"{result.height:,}"
        logs += executor.logs + [f"Done in {elapsed():.0f} ms. Rows out: {rows}."]
        cache.set_node_result(node_id, result, elapsed(), logs, {**semantic, **executor._semantic_metadata}, fingerprint=fingerprint)
        cache.add_global_log(f"{name}: done in {elapsed():.0f} ms, {rows} rows.")
        if node["parameters"].get("isCached"):
            cache.save_node_to_disk(node_id)
        return True
    except UpstreamError as exc:
        cache.set_node_skipped(node_id, str(exc))
        cache.add_global_log(f"{name}: {exc}")
        return True
    except Exception as exc:
        message = explain_overflow(str(exc)) or type(exc).__name__
        cache.set_node_error(node_id, message, elapsed(), logs + (executor.logs if executor else []))
        cache.add_global_log(f"{name}: {message}")
        return False
