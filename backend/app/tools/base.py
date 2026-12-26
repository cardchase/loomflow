import datetime
import logging
import os
from typing import Any, Callable, Dict, List, Optional, Union

import polars as pl

logger = logging.getLogger("loomflow")

Frames = Union[pl.DataFrame, Dict[str, pl.DataFrame]]


class SchemaCompatibilityError(ValueError):
    """Raised when a tool receives data that lacks a column it is set up to use."""


class SecurityError(Exception):
    """Raised when an expression, query or path is not allowed."""


class ConfigurationError(ValueError):
    """Raised when a tool still needs a setting. The message says which one."""


class CancelledError(RuntimeError):
    """Raised when the person stops a run."""


DEFAULT_INPUT = {"id": "input", "label": "Input"}
DEFAULT_OUTPUT = {"id": "output", "label": "Output"}


class BaseNode:
    """
    One tool on the canvas. A tool declares itself in MANIFEST:

    id, name, category, icon, description   shown in the palette
    ui_schema     fields of the settings panel, see docs/BUILDING_TOOLS.md
    inputs        anchors on the left. Defaults to one called "input", [] for none.
                  {"optional": True} runs without a wire, {"multiple": True} gets a list of frames.
    outputs       anchors on the right. Defaults to one called "output", [] for none.
    """

    MANIFEST: Dict[str, Any] = {}

    session_id: str = "default"
    workflow_name: str = "default"

    def __init__(self, node_id: str, parameters: Dict[str, Any]):
        self.node_id = node_id
        self.parameters = parameters or {}
        self.logs: List[str] = []
        self.upstream_semantic_metadata: Dict[str, str] = {}
        self._semantic_metadata: Dict[str, str] = {}
        self.is_cancelled: Callable[[], bool] = lambda: False

    # -- ports

    @classmethod
    def input_ports(cls) -> List[Dict[str, Any]]:
        return cls.MANIFEST.get("inputs", [DEFAULT_INPUT])

    @classmethod
    def output_ports(cls) -> List[Dict[str, Any]]:
        return cls.MANIFEST.get("outputs", [DEFAULT_OUTPUT])

    # -- helpers for tools

    def param(self, name: str, default: Any = None) -> Any:
        """A setting, treating null the same as missing."""
        value = self.parameters.get(name)
        return default if value is None else value

    def text(self, name: str, default: str = "") -> str:
        return str(self.param(name, default)).strip()

    def number(self, name: str, default: float, minimum: float = None) -> float:
        raw = self.param(name, default)
        if str(raw).strip() == "":
            raw = default
        try:
            value = float(raw)
        except (TypeError, ValueError):
            raise ConfigurationError(f"'{raw}' is not a number. Check the '{self._label(name)}' setting.")
        if minimum is not None and value < minimum:
            raise ConfigurationError(f"'{self._label(name)}' must be {minimum:g} or more.")
        return value

    def flag(self, name: str, default: bool = False) -> bool:
        value = self.param(name, default)
        return value.strip().lower() in ("true", "1", "yes", "on") if isinstance(value, str) else bool(value)

    def columns(self, name: str) -> List[str]:
        """A list of column names, from a list or from comma-separated text."""
        raw = self.param(name, [])
        parts = raw.split(",") if isinstance(raw, str) else raw
        return [str(c) if not isinstance(raw, str) else c.strip() for c in parts if c is not None and str(c).strip()]

    def secret(self, name: str) -> str:
        """A password or key. 'env:NAME' reads it from the environment, so it stays out of the saved file."""
        value = self.text(name)
        if value.lower().startswith("env:"):
            variable = value[4:].strip()
            if not os.environ.get(variable):
                raise ConfigurationError(f"The environment variable {variable} is not set on this computer.")
            return os.environ[variable]
        return value

    def input_frame(self, inputs: Dict[str, Any], port: str = "input") -> pl.DataFrame:
        df = inputs.get(port)
        if df is None and port == "input" and len(inputs) == 1:
            df = next(iter(inputs.values()))
        if isinstance(df, list):
            df = df[0] if df else None
        if df is None:
            raise ConfigurationError(f"Connect data to {self.MANIFEST.get('name', 'this tool')} first.")
        return df

    def get_input_dataframe(self, inputs: Dict[str, Any], port: str = "input") -> Optional[pl.DataFrame]:
        """Like input_frame, but gives None when nothing is connected. Sandbox tools use it."""
        found = inputs.get(port)
        return found[0] if isinstance(found, list) and found else found if isinstance(found, pl.DataFrame) else None

    def require_columns(self, df: pl.DataFrame, names: List[str], what: str = "column") -> None:
        missing = [n for n in names if n not in df.columns]
        if missing:
            shown = ", ".join(df.columns[:12]) + ("..." if df.width > 12 else "")
            plural = "s" if len(missing) > 1 else ""
            raise SchemaCompatibilityError(
                f"The {what}{plural} {', '.join(repr(m) for m in missing)} can't be found in the incoming data. Columns: {shown}")

    def check_cancelled(self) -> None:
        if self.is_cancelled():
            raise CancelledError("Stopped.")

    def _label(self, name: str) -> str:
        for field in self.MANIFEST.get("ui_schema", []):
            if field.get("field") == name:
                return field.get("label", name)
        return name

    def log(self, message: str) -> None:
        stamp = datetime.datetime.now().strftime("%H:%M:%S")
        name = self.MANIFEST.get("name", self.node_id)
        line = f"[{stamp}] [{self.workflow_name}] [{name}] {message}"
        logger.info(line)
        self.logs.append(line)

    def execute(self, inputs: Dict[str, Any]) -> Frames:
        """
        Run the tool. `inputs` maps a port id to its DataFrame, or to a list of them
        for a port with "multiple". Return one DataFrame, or {port id: DataFrame} for
        a tool with several outputs.
        """
        raise NotImplementedError("Each tool must implement execute().")
