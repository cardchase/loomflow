"""Finds tools by id, including the ones people drop in the sandbox folder."""
import glob
import importlib.util
import logging
import os
import sys
from typing import Any, Dict, List, Optional, Type

from app.paths import SANDBOX_DIR
from app.tools import NODE_CLASSES
from app.tools.base import BaseNode

logger = logging.getLogger("loomflow")
_sandbox_cache: Dict[str, tuple] = {}


def sandbox_classes() -> Dict[str, Type[BaseNode]]:
    """Load sandbox tools. A file is only run again after it changes."""
    found: Dict[str, Type[BaseNode]] = {}
    for path in sorted(glob.glob(os.path.join(SANDBOX_DIR, "*.py"))):
        if os.path.basename(path) == "__init__.py":
            continue
        stamp = os.path.getmtime(path)
        cached = _sandbox_cache.get(path)
        if cached is None or cached[0] != stamp:
            _sandbox_cache[path] = (stamp, _load_file(path))
        found.update(_sandbox_cache[path][1])
    return found


def _load_file(path: str) -> Dict[str, Type[BaseNode]]:
    classes: Dict[str, Type[BaseNode]] = {}
    try:
        spec = importlib.util.spec_from_file_location(f"sandbox.{os.path.basename(path)[:-3]}", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except Exception as exc:
        logger.warning("Sandbox tool %s could not be loaded: %s", os.path.basename(path), exc)
        return classes
    for item in vars(module).values():
        if isinstance(item, type) and issubclass(item, BaseNode) and item is not BaseNode and item.MANIFEST:
            classes[tool_id(item)] = item
    return classes


def tool_id(cls: Type[BaseNode], fallback: str = "SandboxTool") -> str:
    return cls.MANIFEST.get("id") or cls.MANIFEST.get("type") or fallback


def get_class(node_type: str) -> Optional[Type[BaseNode]]:
    return NODE_CLASSES.get(node_type) or sandbox_classes().get(node_type)


def describe(node_id: str, cls: Type[BaseNode], sandbox: bool = False) -> Dict[str, Any]:
    """Everything the interface needs to show a tool and its settings."""
    manifest = {**cls.MANIFEST, "id": cls.MANIFEST.get("id", node_id)}
    manifest["inputs"] = cls.input_ports()
    manifest["outputs"] = cls.output_ports()
    manifest["defaultParams"] = {
        f["field"]: f.get("default") for f in manifest.get("ui_schema", [])
        if f.get("type") not in ("help_text", "display_only", "trigger")
    } | manifest.get("defaultParams", {})
    source = getattr(sys.modules.get(cls.__module__), "__file__", None)
    docs = os.path.splitext(source)[0] + ".txt" if source else ""
    if docs and os.path.exists(docs):
        with open(docs, encoding="utf-8") as handle:
            manifest["extended_description"] = handle.read().strip()
    if sandbox:
        manifest["isSandbox"] = True
    return manifest


def list_tools(include_sandbox: bool = False) -> List[Dict[str, Any]]:
    tools = [describe(node_id, cls) for node_id, cls in NODE_CLASSES.items()]
    if include_sandbox:
        tools += [describe(node_id, cls, sandbox=True) for node_id, cls in sandbox_classes().items()]
    return tools
