"""Saved workflows, examples and automatic backups."""
from typing import Any, Dict

from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel

from app import workflows

router = APIRouter(prefix="/api", tags=["Workflows"])


class SaveRequest(BaseModel):
    name: str
    workflow: Dict[str, Any]


def _load(workflow_id: str, example: bool) -> Dict[str, Any]:
    try:
        return workflows.load(workflow_id, example)
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc))
    except ValueError as exc:
        raise HTTPException(400, f"This workflow file is damaged: {exc}")


@router.get("/workflows")
def list_workflows():
    return {"workflows": workflows.list_saved()}


@router.get("/workflows/{workflow_id}")
def get_workflow(workflow_id: str):
    return _load(workflow_id, False)


@router.post("/workflows")
def save_workflow(body: SaveRequest):
    if not body.name.strip():
        raise HTTPException(400, "Give the workflow a name.")
    if not isinstance(body.workflow.get("nodes"), list):
        raise HTTPException(400, "There is no workflow to save.")
    return {"id": workflows.save(body.name.strip(), body.workflow)}


@router.delete("/workflows/{workflow_id}")
def delete_workflow(workflow_id: str):
    if not workflows.delete(workflow_id):
        raise HTTPException(404, "This workflow no longer exists.")
    return {"message": "Deleted"}


@router.get("/examples")
def list_examples():
    return {"examples": workflows.list_examples()}


@router.get("/examples/{example_id}")
def get_example(example_id: str):
    return _load(example_id, True)


@router.post("/autosave")
def autosave_workflow(pipeline: Dict[str, Any] = Body(...)):
    return {"status": "success", "message": f"Saved to {workflows.autosave(pipeline.get('workflow_name') or 'Untitled', pipeline)}"}
