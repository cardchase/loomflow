import logging
import mimetypes
import os
from contextlib import asynccontextmanager
from urllib.parse import urlparse

try:
    import truststore
    truststore.inject_into_ssl()  # Use the computer's own certificates, which company networks rely on.
except ImportError:
    pass

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

load_dotenv()

from app.paths import DATA_DIR, FRONTEND_DIST, ensure_dirs  # noqa: E402

# The Windows app is replaced by every update, so its settings live next to your files instead.
load_dotenv(os.path.join(DATA_DIR, ".env"))

from app.controller.service import controller  # noqa: E402
from app.registry import list_tools  # noqa: E402
from app.routers import assistant, files, google, runs, workflows  # noqa: E402
from app.routers.controller import router as controller_router  # noqa: E402
from app.utils import google_auth  # noqa: E402
from app.utils.expressions import FUNCTION_DOCS  # noqa: E402

logger = logging.getLogger("loomflow")
ensure_dirs()


class QuietStatus(logging.Filter):
    """The canvas asks for the status several times a second, which would drown the log."""

    def filter(self, record: logging.LogRecord) -> bool:
        return not (record.args and len(record.args) >= 3 and "/api/status" in str(record.args[2]))


logging.getLogger("uvicorn.access").addFilter(QuietStatus())


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Google sign-ins last for one session only. This also clears what a crash left behind.
    google_auth.purge()
    controller.start()
    yield
    controller.shutdown()
    google_auth.purge()


app = FastAPI(title="Loomflow", lifespan=lifespan)

# Loomflow can read and write files on this computer, so only its own pages may talk to it.
# To reach it from other computers, set LOOMFLOW_ALLOWED_HOSTS to the names or addresses you use, separated by commas.
EXTRA_HOSTS = [h.strip() for h in os.environ.get("LOOMFLOW_ALLOWED_HOSTS", "").split(",") if h.strip()]
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver", *EXTRA_HOSTS]
DEV_PORTS = (3000, 5173, 5174)
ORIGINS = [f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in DEV_PORTS]


# Some Windows computers have other types for these in their settings, and browsers then refuse to use the files.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")

HEADERS = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "SAMEORIGIN", "Content-Security-Policy": "frame-ancestors 'self'", "Referrer-Policy": "same-origin"}


def _from_elsewhere(request: Request) -> bool:
    """True for a request that another website makes this browser send."""
    origin = request.headers.get("origin")
    if origin:
        return origin not in ORIGINS and urlparse(origin).netloc != request.headers.get("host")
    # Links, images and scripts carry no origin, but browsers say where they come from.
    if request.headers.get("sec-fetch-site") not in ("cross-site", "same-site") or not request.url.path.startswith("/api/"):
        return False
    page = urlparse(request.headers.get("referer", ""))
    # Charts load Plotly from inside a sealed frame, which counts as another site.
    return request.url.path != "/api/assets/plotly.min.js" and f"{page.scheme}://{page.netloc}" not in ORIGINS


@app.middleware("http")
async def same_site_only(request: Request, call_next):
    if _from_elsewhere(request):
        return JSONResponse({"detail": "Requests from other websites are not allowed."}, 403)
    reply = await call_next(request)
    for name, value in HEADERS.items():
        reply.headers.setdefault(name, value)
    return reply


app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_methods=["*"], allow_headers=["*"])
app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)


@app.exception_handler(Exception)
async def unexpected(request: Request, exc: Exception):
    logger.exception("Unexpected error in %s", request.url.path)
    return JSONResponse({"detail": f"Something went wrong: {exc}"}, 500)


for router in (controller_router, files.router, runs.router, workflows.router, google.router, assistant.router):
    app.include_router(router)


@app.get("/api/health")
def health():
    return {"status": "active"}


@app.get("/api/tools")
def get_tools():
    return {"tools": list_tools()}


@app.get("/api/sandbox/tools")
def get_sandbox_tools():
    return {"tools": list_tools(include_sandbox=True)}


@app.get("/api/functions")
def get_functions():
    """Formula functions, for the editor's help and suggestions."""
    return {"functions": FUNCTION_DOCS}


class ErrorLog(BaseModel):
    error: str


@app.post("/api/log_error")
def log_error(log: ErrorLog):
    logger.error("The interface reported a problem: %s", log.error[:5000])
    return {"status": "ok"}


# The built interface, when there is one. While developing, Vite serves it on port 5173 instead.
app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets"), check_dir=False), name="assets")


@app.get("/{path:path}", include_in_schema=False)
def interface(path: str):
    if path.startswith("api/"):
        return JSONResponse({"detail": "Not found"}, 404)
    page = os.path.join(FRONTEND_DIST, "index.html")
    if not os.path.isfile(page):
        return {"message": "Loomflow is running, but its interface has not been built. Run 'npm run build' in the frontend folder, or open http://localhost:5173 while developing.",
                "status": "active"}
    target = os.path.realpath(os.path.join(FRONTEND_DIST, path))
    inside = target.startswith(os.path.realpath(FRONTEND_DIST) + os.sep)
    # The page itself is never cached, so an update shows up at the next visit.
    return FileResponse(target) if inside and os.path.isfile(target) else FileResponse(page, headers={"Cache-Control": "no-cache"})
