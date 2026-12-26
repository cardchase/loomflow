"""The chat panel."""
import json
from typing import Any, Dict, List

from fastapi import APIRouter
from pydantic import BaseModel

from app.registry import get_class, list_tools
from app.utils import gemini

router = APIRouter(prefix="/api", tags=["Assistant"])
MAX_HISTORY = 12


class ChatRequest(BaseModel):
    message: str
    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []
    history: List[Dict[str, str]] = []


def _settings(node: Dict[str, Any]) -> Dict[str, Any]:
    """The tool's settings without passwords, keys and connection strings."""
    settings = (node.get("data") or {}).get("parameters") or node.get("parameters") or {}
    cls = get_class(node.get("type") or "")
    if cls is None:
        return {}
    private = {f["field"] for f in cls.MANIFEST.get("ui_schema", []) if f["type"] == "password" or f.get("sensitive")} | {"headers"}
    return {k: v for k, v in settings.items() if k not in private and v not in (None, "", [], {})}


def build_prompt(req: ChatRequest) -> str:
    tools = "\n".join(f"- {t['name']}: {t['description']}" for t in list_tools())
    flow = []
    for node in req.nodes:
        data = node.get("data") or {}
        line = f"- {node.get('id')}: {data.get('label') or node.get('type')} {json.dumps(_settings(node), default=str, ensure_ascii=False)[:600]}"
        flow.append(line + (f" ERROR: {data['error']}" if data.get("error") else ""))
    wires = [f"- {e.get('source')} ({e.get('sourceHandle') or 'output'}) to {e.get('target')} ({e.get('targetHandle') or 'input'})" for e in req.edges]
    past = "\n".join(f"{'User' if m.get('role') == 'user' else 'Assistant'}: {m.get('text', '')[:1500]}" for m in req.history[-MAX_HISTORY:])
    return (
        "You help people use Loomflow, a visual tool for preparing and analysing data, similar to Alteryx. Answer briefly and in plain words. "
        "Name the tools to use, in order, and what to set in each. Only suggest tools from this list. You can't change the workflow yourself.\n\n"
        f"Tools:\n{tools}\n\nFormulas write columns as [Column Name] and use functions such as IIF, Left, Round and DateTimeAdd.\n\n"
        f"The open workflow:\n{chr(10).join(flow) or '(empty)'}\nWires:\n{chr(10).join(wires) or '(none)'}\n\n"
        f"{past}\nUser: {req.message}\nAssistant:")


@router.post("/chat")
def chat_assistant(req: ChatRequest):
    try:
        return {"response": gemini.generate(gemini.client(), gemini.DEFAULT_MODEL, build_prompt(req))}
    except Exception as exc:
        return {"response": str(exc), "error": True}
