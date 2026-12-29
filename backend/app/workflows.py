"""Workflows saved on the server, and the bundled examples."""
import json
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.paths import AUTOSAVE_DIR, EXAMPLES_DIR, WORKFLOW_DIR, slugify

AUTOSAVES_KEPT = 10


def _path(folder: str, workflow_id: str) -> str:
    # slugify removes slashes and dots, so an id can't lead outside its folder.
    return os.path.join(folder, f"{slugify(workflow_id)}.json")


def _read(path: str) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict) or not isinstance(data.get("nodes"), list):
        raise ValueError("This file is not a Loomflow workflow.")
    return data


def _list(folder: str) -> List[Dict[str, Any]]:
    found = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".json"):
            continue
        path = os.path.join(folder, name)
        try:
            data = _read(path)
        except (ValueError, OSError):
            continue
        changed = datetime.fromtimestamp(os.path.getmtime(path), timezone.utc)
        found.append({"id": name[:-5], "name": data.get("name") or name[:-5], "description": data.get("description", ""),
                      "tools": sum(1 for n in data["nodes"] if n.get("type") not in ("comment", "container")), "modified": changed})
    return found


def list_saved() -> List[Dict[str, Any]]:
    return sorted(_list(WORKFLOW_DIR), key=lambda w: w["modified"], reverse=True)


def list_examples() -> List[Dict[str, Any]]:
    return _list(EXAMPLES_DIR)


def load(workflow_id: str, example: bool = False) -> Dict[str, Any]:
    path = _path(EXAMPLES_DIR if example else WORKFLOW_DIR, workflow_id)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"There is no saved workflow called '{workflow_id}'.")
    return _read(path)


def _write(path: str, data: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # Written next to the file and swapped in, so a crash can't leave half a workflow.
    # It can hold passwords, so only the person running Loomflow may read it.
    temporary = f"{path}.{uuid.uuid4().hex[:8]}.tmp"
    try:
        with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)


def save(name: str, data: Dict[str, Any]) -> str:
    workflow_id = slugify(name)
    _write(_path(WORKFLOW_DIR, workflow_id), {**data, "name": name})
    return workflow_id


def delete(workflow_id: str) -> bool:
    path = _path(WORKFLOW_DIR, workflow_id)
    if not os.path.isfile(path):
        return False
    os.remove(path)
    return True


def autosave(name: str, data: Dict[str, Any]) -> str:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(AUTOSAVE_DIR, f"{slugify(name)}_autosave_{stamp}.json")
    _write(path, data)
    files = [os.path.join(AUTOSAVE_DIR, f) for f in os.listdir(AUTOSAVE_DIR) if "_autosave_" in f and f.endswith(".json")]
    for old in sorted(files, key=os.path.getmtime)[:-AUTOSAVES_KEPT]:
        os.remove(old)
    return os.path.basename(path)
