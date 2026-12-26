import os
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, Optional

import polars as pl

from app.tools.base import BaseNode, CancelledError, ConfigurationError
from app.utils import gemini
from app.utils.readers import EXTENSIONS

UPLOADABLE = {ext for ext, kind in EXTENSIONS.items() if kind in ("image", "pdf")} | {".mp3", ".wav", ".m4a", ".mp4", ".mov", ".webm"}


class GeminiAINode(BaseNode):
    MANIFEST = {
        "id": "gemini_ai",
        "name": "Gemini AI",
        "category": "ai",
        "icon": "Sparkles",
        "description": "Ask Google's Gemini about every row: classify, summarise, translate or extract. File paths to images and PDFs are sent as files.",
        "ui_schema": [
            {"field": "input_column", "type": "column_select", "label": "Column", "default": "", "required": True},
            {"field": "prompt_template", "type": "textarea", "label": "Prompt", "default": "Is this review positive, neutral or negative? Answer with one word.\n\n{Input}",
             "help": "{Input} is the chosen column. {AnyColumn} works too."},
            {"field": "output_column", "type": "string", "label": "Save Answers As", "default": "AI_Response"},
            {"field": "model", "type": "select", "label": "Model", "options": gemini.MODELS, "default": gemini.DEFAULT_MODEL},
            {"field": "api_key", "type": "password", "label": "API Key", "default": "", "placeholder": "Uses GEMINI_API_KEY if empty"},
            {"field": "enable_google_search", "type": "boolean", "label": "Let it search the web", "default": False},
            {"field": "bypass_warning", "type": "boolean", "label": "Allow more than 500 rows", "default": False, "help": "Each row is one request, which may cost money."},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        column = self.text("input_column")
        if not column:
            raise ConfigurationError("Choose the column to send.")
        self.require_columns(df, [column])
        if df.height > 500 and not self.flag("bypass_warning"):
            raise ConfigurationError(f"This would send {df.height:,} requests. Add a Sample tool first, or turn on 'Allow more than 500 rows'.")
        template, output = str(self.param("prompt_template", "{Input}")), self.text("output_column") or "AI_Response"
        conn = gemini.client(self.secret("api_key"))
        errors = []

        def ask(row: Dict[str, Any]) -> Optional[str]:
            self.check_cancelled()
            value = row[column]
            if value is None or str(value).strip() == "":
                return None
            file = str(value) if os.path.splitext(str(value))[1].lower() in UPLOADABLE and os.path.isfile(str(value)) else None
            prompt = template
            for name, cell in {**row, "Input": value}.items():
                prompt = prompt.replace("{" + name + "}", "" if cell is None else str(cell))
            try:
                return gemini.generate(conn, self.text("model"), prompt, file, self.flag("enable_google_search"))
            except CancelledError:
                raise
            except Exception as exc:
                errors.append(str(exc).splitlines()[0])
                return None

        with ThreadPoolExecutor(max_workers=4) as pool:
            answers = list(pool.map(ask, df.iter_rows(named=True)))
        if errors and len(errors) == sum(a is None for a in answers) == df.height:
            raise RuntimeError(f"Every request failed. {errors[0]}")
        for message in dict.fromkeys(errors):
            self.log(f"Warning: {errors.count(message)} rows have no answer: {message}")
        return df.with_columns(pl.Series(output, answers, dtype=pl.String))
