"""Downloads over HTTP with certificate checks on, sensible timeouts and retries."""
import os
from typing import Any, Callable, Dict, Optional
from urllib.parse import unquote, urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from app.paths import safe_filename

TIMEOUT = (15, 120)


def session(retries: int = 3) -> requests.Session:
    s = requests.Session()
    retry = Retry(total=retries, backoff_factor=0.5, status_forcelist=(429, 502, 503, 504),
                  allowed_methods=("GET", "HEAD"), raise_on_status=False)
    s.mount("https://", HTTPAdapter(max_retries=retry))
    s.mount("http://", HTTPAdapter(max_retries=retry))
    s.headers["User-Agent"] = "Loomflow"
    return s


def explain(exc: Exception, url: str) -> str:
    host = urlparse(url).netloc
    if isinstance(exc, requests.exceptions.SSLError):
        return f"The security certificate of {host} could not be verified."
    if isinstance(exc, requests.exceptions.Timeout):
        return f"{host} did not answer in time."
    if isinstance(exc, requests.exceptions.ConnectionError):
        return f"Could not connect to {host}. Check the address and your connection."
    return str(exc)


def download(url: str, folder: str, tick: Callable[[], None] = lambda: None, headers: Optional[Dict[str, Any]] = None) -> str:
    """Save a URL into `folder` and return the file path."""
    try:
        with session().get(url, stream=True, timeout=TIMEOUT, headers=headers) as reply:
            if reply.status_code >= 400:
                raise ValueError(f"{urlparse(url).netloc} answered {reply.status_code} {reply.reason}.")
            name = safe_filename(unquote(urlparse(url).path), "download")
            if not os.path.splitext(name)[1]:
                kind = reply.headers.get("Content-Type", "").split(";")[0].strip()
                name += {"text/csv": ".csv", "application/json": ".json", "application/xml": ".xml", "text/xml": ".xml",
                         "application/pdf": ".pdf", "text/plain": ".txt",
                         "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx"}.get(kind, "")
            path = os.path.join(folder, name)
            with open(path, "wb") as handle:
                for chunk in reply.iter_content(1 << 20):
                    tick()
                    handle.write(chunk)
            return path
    except requests.exceptions.RequestException as exc:
        raise ValueError(explain(exc, url)) from exc
