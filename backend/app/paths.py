"""Single source of truth for where Loomflow keeps its files."""
import glob
import os
import re

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# Set LOOMFLOW_DATA_DIR to keep files, workflows and schedules somewhere else.
DATA_DIR = os.path.abspath(os.environ.get("LOOMFLOW_DATA_DIR") or BACKEND_DIR)
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
OUTPUT_DIR = os.path.join(DATA_DIR, "outputs")
WORKFLOW_DIR = os.path.join(DATA_DIR, "workflows")
EXAMPLES_DIR = os.path.join(BACKEND_DIR, "examples")
EXAMPLE_DATA_DIR = os.path.join(EXAMPLES_DIR, "data")
AUTOSAVE_DIR = os.path.join(DATA_DIR, ".autosaves")
STATE_DIR = os.path.join(DATA_DIR, ".loomflow")
GOOGLE_AUTH_DIR = os.path.join(STATE_DIR, "google_auth")
CACHE_DIR = os.path.join(DATA_DIR, ".loomflow_cache")
SANDBOX_DIR = os.path.join(BACKEND_DIR, "sandbox")
FRONTEND_DIST = os.path.abspath(os.path.join(BACKEND_DIR, "..", "frontend", "dist"))


def ensure_dirs() -> None:
    for path in (UPLOAD_DIR, OUTPUT_DIR, WORKFLOW_DIR, AUTOSAVE_DIR, GOOGLE_AUTH_DIR, CACHE_DIR):
        os.makedirs(path, exist_ok=True)


def is_wildcard(path: str) -> bool:
    return "*" in path or "?" in path


def clean_path(raw: str) -> str:
    """Tidy a path typed or pasted by a person ("Copy as path" on Windows adds quotes)."""
    path = str(raw or "").strip()
    if len(path) >= 2 and path[0] == path[-1] and path[0] in "\"'":
        path = path[1:-1].strip()
    return os.path.expanduser(path) if path.startswith("~") else path


def resolve_input(raw: str) -> str:
    """
    Resolve a path for reading. Absolute paths are used as they are. Relative ones
    are looked up in uploads, then the bundled example data, then outputs.
    """
    path = clean_path(raw)
    if not path or os.path.isabs(path):
        return path
    candidates = [os.path.join(base, path) for base in (UPLOAD_DIR, EXAMPLE_DATA_DIR, OUTPUT_DIR, BACKEND_DIR)]
    for candidate in candidates:
        if glob.glob(candidate) if is_wildcard(path) else os.path.exists(candidate):
            return os.path.abspath(candidate)
    return os.path.abspath(candidates[0])


def resolve_output(raw: str) -> str:
    """Resolve a path for writing. Relative paths go to the outputs folder."""
    path = clean_path(raw)
    if not os.path.isabs(path):
        path = os.path.join(OUTPUT_DIR, path)
    return os.path.abspath(path)


def safe_filename(name: str, fallback: str = "file") -> str:
    """Reduce a client-supplied name to a bare file name that cannot leave its folder."""
    base = os.path.basename(str(name or "").replace("\\", "/"))
    base = re.sub(r'[\x00-\x1f<>:"/\\|?*]', "_", base).strip()
    return base if base.strip(". ") else fallback


def slugify(name: str, fallback: str = "workflow") -> str:
    """Make an id that is safe in file names and URLs. Spaces are kept."""
    slug = re.sub(r"[^\w\- ]", "_", str(name or ""), flags=re.UNICODE).strip()
    return slug[:120] or fallback
