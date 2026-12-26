"""Signing in to Google for the Sheets tools."""
import json
import os

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.tools.base import ConfigurationError
from app.utils import google_auth

router = APIRouter(prefix="/api/google", tags=["Google"])


@router.get("/auth/status")
def status():
    try:
        import gspread  # noqa: F401
    except ImportError:
        return {"status": "missing_dependencies"}
    if os.path.exists(google_auth.path("service_account.json")):
        with open(google_auth.path("service_account.json"), encoding="utf-8") as handle:
            return {"status": "authenticated", "method": "service_account", "email": json.load(handle).get("client_email")}
    try:
        if google_auth.credentials():
            return {"status": "authenticated", "method": "oauth"}
    except Exception:
        pass  # The sign-in has expired or was withdrawn, so ask again.
    return {"status": "needs_login" if os.path.exists(google_auth.path("client_secret.json")) else "needs_setup"}


@router.post("/auth/setup")
def setup(file: UploadFile = File(...)):
    raw = file.file.read(1_000_000)
    try:
        text = raw.decode("utf-8")
        data = json.loads(text)
    except ValueError:
        raise HTTPException(400, "This is not a JSON file.")
    if isinstance(data, dict) and data.get("type") == "service_account" and data.get("private_key"):
        google_auth.save_private("service_account.json", text)
        return {"status": "success", "method": "service_account"}
    if isinstance(data, dict) and "installed" in data:
        google_auth.save_private("client_secret.json", text)
        return {"status": "success", "method": "oauth"}
    if isinstance(data, dict) and "web" in data:
        raise HTTPException(400, "This key is for a web application. In Google Cloud, create an OAuth client of type 'Desktop app' instead.")
    raise HTTPException(400, "This is not a Google key file. Use a service account key, or an OAuth client of type 'Desktop app'.")


@router.post("/auth/login")
def login():
    if not os.path.exists(google_auth.path("client_secret.json")):
        raise HTTPException(400, "Upload your OAuth client file first.")
    from google_auth_oauthlib.flow import InstalledAppFlow
    try:
        flow = InstalledAppFlow.from_client_secrets_file(google_auth.path("client_secret.json"), google_auth.SCOPES)
        creds = flow.run_local_server(port=0, timeout_seconds=300)
    except Exception as exc:
        raise HTTPException(400, f"Signing in did not finish: {exc or 'no answer within 5 minutes'}")
    google_auth.save_private("token.json", creds.to_json())
    return {"status": "success"}


@router.post("/auth/logout")
def logout():
    google_auth.purge()
    return {"status": "success"}


@router.get("/sheets/worksheets")
def worksheets(url: str = ""):
    if not url.strip():
        return {"worksheets": []}
    try:
        book = google_auth.client().open_by_key(google_auth.spreadsheet_id(url))
        return {"worksheets": [ws.title for ws in book.worksheets()]}
    except ConfigurationError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise HTTPException(400, google_auth.explain(exc))
