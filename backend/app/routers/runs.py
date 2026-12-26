"""Running workflows and reading their results."""
import io
import os
from typing import Any, Dict, Optional
from urllib.parse import quote

from fastapi import APIRouter, Body, HTTPException
from fastapi.responses import FileResponse, Response

from app.cache import cache_manager
from app.engine import AlreadyRunningError, execute_pipeline
from app.utils.dtypes import flatten_nested
from app.utils.json_safe import rows_json_safe
from app.utils.profile import profile_columns

router = APIRouter(prefix="/api", tags=["Runs"])


@router.post("/execute")
def execute_dag(pipeline: Dict[str, Any] = Body(...)):
    try:
        return execute_pipeline(pipeline)
    except AlreadyRunningError as exc:
        raise HTTPException(409, str(exc))


@router.post("/cancel")
def cancel_execution(session_id: str = "default"):
    cache_manager.get_cache(session_id).cancel_pipeline()
    return {"status": "cancelling"}


@router.post("/cancel/{node_id}")
def cancel_node_execution(node_id: str, session_id: str = "default"):
    cache_manager.get_cache(session_id).cancel_node(node_id)
    return {"status": "cancelling_node", "node_id": node_id}


@router.get("/status")
def get_status(session_id: str = "default", since: int = 0):
    """Status of every tool. Pass the last version you saw as `since` to get data only for tools that changed."""
    cache = cache_manager.get_cache(session_id)
    # Read in this order, so a change in between is sent twice rather than missed.
    running, version = cache.get_is_running(), cache.version
    return {"statuses": cache.get_status_payload(since), "global_logs": cache.get_global_logs(), "is_running": running, "version": version}


@router.get("/logs")
def get_logs(session_id: str = "default"):
    return {"logs": cache_manager.get_cache(session_id).get_global_logs()}


@router.delete("/session/{session_id}")
def close_session(session_id: str):
    """Frees the memory of a closed tab."""
    cache_manager.drop(session_id)
    return {"status": "closed"}


@router.get("/node/data")
def get_node_data(session_id: str, node_id: str, port: Optional[str] = None, limit: int = 100_000, offset: int = 0):
    df = cache_manager.get_cache(session_id).get_node_df(node_id, port or "output")
    if df is None:
        return {"rows": [], "row_count": 0}
    return {"rows": rows_json_safe(df.slice(max(0, offset), max(0, limit))), "row_count": df.height}


@router.get("/node/profile")
def get_node_profile(session_id: str, node_id: str, port: Optional[str] = None):
    """A short description of each column: how full it is and how its values are spread."""
    df = cache_manager.get_cache(session_id).get_node_df(node_id, port or "output")
    return {"columns": [], "row_count": 0} if df is None else {"columns": profile_columns(df), "row_count": df.height}


@router.get("/download/csv")
def download_node_csv(nodeId: str, portId: str = "output", session_id: str = "default"):
    df = cache_manager.get_cache(session_id).get_node_df(nodeId, portId or "output")
    if df is None:
        raise HTTPException(404, "There is no result to download. Run the workflow first.")
    buffer = io.BytesIO()
    buffer.write("\ufeff".encode())  # Lets Excel read accents correctly.
    flatten_nested(df).write_csv(buffer)
    name = quote(f"Loomflow_{nodeId}_{portId}.csv", safe="")
    return Response(buffer.getvalue(), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename*=UTF-8''{name}"})


@router.get("/assets/plotly.min.js")
def plotly_js():
    """Charts load Plotly from here, so they work without internet."""
    import plotly
    path = os.path.join(os.path.dirname(plotly.__file__), "package_data", "plotly.min.js")
    return FileResponse(path, media_type="text/javascript", headers={"Cache-Control": "max-age=86400"})
