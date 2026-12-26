"""Uploads, file details and the computer's own file dialogs."""
import filecmp
import glob
import os
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.paths import UPLOAD_DIR, is_wildcard, resolve_input, safe_filename
from app.utils.json_safe import rows_json_safe
from app.utils.readers import detect_format, excel_sheets, normalise_format, read_file

router = APIRouter(prefix="/api", tags=["Files"])
IMAGES = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}


def _details(path: str, options: Dict[str, Any]) -> Dict[str, Any]:
    fmt = normalise_format(options.get("fileType", "auto"))
    fmt = detect_format(path) if fmt == "auto" else fmt
    notes: list = []
    sheets = excel_sheets(path) if fmt == "excel" else []
    df, semantic = read_file(path, fmt, options, notes.append)
    schema = [{"name": n, "type": str(t), **({"semantic_type": semantic[n]} if n in semantic else {})} for n, t in df.schema.items()]
    return {"detected_type": fmt, "schema": schema, "excel_sheets": sheets, "preview": rows_json_safe(df.head(10)),
            "row_count": df.height, "column_count": df.width, "notes": notes}


def _store(upload: UploadFile) -> str:
    """Saves the file. One with the same name but other contents is kept, and the new one gets a number."""
    name = safe_filename(upload.filename, "upload")
    fd, temporary = tempfile.mkstemp(dir=UPLOAD_DIR, prefix=".upload-")
    try:
        with os.fdopen(fd, "wb") as handle:
            shutil.copyfileobj(upload.file, handle)
        stem, ending = os.path.splitext(name)
        number, target = 2, os.path.join(UPLOAD_DIR, name)
        while os.path.exists(target) and not (os.path.isfile(target) and filecmp.cmp(target, temporary, shallow=False)):
            name = f"{stem} ({number}){ending}"
            number, target = number + 1, os.path.join(UPLOAD_DIR, name)
        os.replace(temporary, target)
        os.chmod(target, 0o644)
        return name
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)


@router.post("/upload")
def upload_file(file: UploadFile = File(...)):
    name = _store(file)
    reply = {"status": "success", "filename": name, "filePath": name}
    try:
        return {**reply, **_details(os.path.join(UPLOAD_DIR, name), {})}
    except Exception as exc:
        # The file is saved either way. Other settings, such as a sheet or delimiter, may still read it.
        return {**reply, "detected_type": detect_format(name), "schema": [], "preview": [], "excel_sheets": [], "row_count": 0, "column_count": 0,
                "warning": f"The file was uploaded but could not be read yet: {exc}"}


class ScanRequest(BaseModel):
    file_path: str
    options: Dict[str, Any] = {}


@router.post("/tools/file-scan")
def scan_file(request: ScanRequest):
    """Columns, sheets and first rows of a file, read the way the File Input tool would."""
    if not request.file_path.strip():
        raise HTTPException(400, "Enter a file path.")
    path = resolve_input(request.file_path)
    if is_wildcard(path) and not os.path.exists(path):
        path = next((f for f in sorted(glob.glob(path, recursive=True)) if os.path.isfile(f)), "")
    if not os.path.isfile(path):
        raise HTTPException(404, f"File not found: {request.file_path}")
    try:
        return _details(path, request.options)
    except Exception as exc:
        raise HTTPException(400, f"Could not read the file: {exc}")


@router.get("/excel/sheets")
def get_excel_sheets(filePath: str = ""):
    path = resolve_input(filePath)
    if not filePath or not os.path.isfile(path):
        return {"sheets": []}
    try:
        return {"sheets": excel_sheets(path)}
    except Exception as exc:
        raise HTTPException(400, f"Could not read the workbook: {exc}")


@router.get("/local-image")
def get_local_image(path: str):
    found = resolve_input(path)
    if os.path.splitext(found)[1].lower() not in IMAGES:
        raise HTTPException(400, "This is not an image file.")
    if not os.path.isfile(found):
        raise HTTPException(404, "Image not found")
    return FileResponse(found)


DIALOG = """
import sys, tkinter
from tkinter import filedialog
root = tkinter.Tk(); root.attributes("-topmost", True); root.withdraw()
if sys.argv[1] == "open":
    chosen = filedialog.askopenfilename(title="Choose a file", filetypes=[("All files", "*.*"), ("Data files", "*.csv *.tsv *.txt *.xlsx *.xls *.xlsb *.ods *.parquet *.json *.jsonl *.arrow *.avro *.xml *.pdf *.docx")])
elif sys.argv[1] == "folder":
    chosen = filedialog.askdirectory(title="Choose a folder")
else:
    chosen = filedialog.asksaveasfilename(title="Save as", confirmoverwrite=sys.argv[1] != "append", filetypes=[("All files", "*.*"), ("CSV", "*.csv"), ("Excel", "*.xlsx"), ("Parquet", "*.parquet"), ("JSON", "*.json"), ("HTML", "*.html")])
sys.stdout.buffer.write((chosen or "").encode("utf-8"))
"""


def _dialog(kind: str) -> Dict[str, str]:
    # In its own process, because Tk only works on a program's main thread.
    result = subprocess.run([sys.executable, "-c", DIALOG, kind], capture_output=True)
    if result.returncode:
        raise HTTPException(501, "This computer can't show a file window. Type or paste the path instead.")
    return {"file_path": result.stdout.decode("utf-8")}


@router.get("/pick_open_file")
def pick_open_file():
    return _dialog("open")


@router.get("/pick_folder")
def pick_folder():
    return _dialog("folder")


@router.get("/pick_save_file")
def pick_save_file(mode: str = "overwrite"):
    return _dialog("append" if mode == "append" else "save")
