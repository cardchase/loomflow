"""Google sign-in shared by the Sheets tools and the settings screen."""
import os
import re
from typing import Any, Optional

from app.paths import GOOGLE_AUTH_DIR
from app.tools.base import ConfigurationError

# Reading and writing use one sign-in, so both need the write scope.
SCOPES = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive.readonly"]
FILES = ("token.json", "client_secret.json", "service_account.json")


def path(name: str) -> str:
    return os.path.join(GOOGLE_AUTH_DIR, name)


def save_private(name: str, content: str) -> None:
    """Credentials are readable only by the person running Loomflow."""
    os.makedirs(GOOGLE_AUTH_DIR, exist_ok=True)
    fd = os.open(path(name), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(content)


def purge() -> None:
    for name in FILES:
        if os.path.exists(path(name)):
            os.remove(path(name))


def credentials() -> Optional[Any]:
    """The saved sign-in, refreshed if needed, or None."""
    if os.path.exists(path("service_account.json")):
        from google.oauth2.service_account import Credentials
        return Credentials.from_service_account_file(path("service_account.json"), scopes=SCOPES)
    if os.path.exists(path("token.json")):
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        creds = Credentials.from_authorized_user_file(path("token.json"))
        if not creds.valid and creds.refresh_token:
            creds.refresh(Request())
            save_private("token.json", creds.to_json())
        return creds if creds.valid else None
    return None


def client() -> Any:
    import gspread
    creds = credentials()
    if creds is None:
        raise ConfigurationError("Sign in to Google first: use the cloud button in the top bar.")
    return gspread.authorize(creds)


def spreadsheet_id(raw: str) -> str:
    match = re.search(r"/spreadsheets/(?:u/\d+/)?d/([\w-]+)", raw)
    sheet = match.group(1) if match else raw.strip()
    if not re.fullmatch(r"[\w-]{10,}", sheet):
        raise ConfigurationError("Paste the address of the Google Sheet, or its id.")
    return sheet


def explain(exc: Exception) -> str:
    code = getattr(getattr(exc, "response", None), "status_code", None)
    text = str(exc)
    if "not be an Office file" in text:
        return "This link opens an uploaded Excel file, not a Google Sheet. In Google Drive choose File, Save as Google Sheets, and use the new link."
    if type(exc).__name__ in ("PermissionError", "SpreadsheetNotFound") or code in (401, 403, 404):
        return "Google refused access to this sheet. Share it with the account you signed in with. For a service account, that is the email address in its key file."
    if code == 429:
        return "Google's limit on requests was reached. Wait a minute and run again."
    return text or type(exc).__name__
