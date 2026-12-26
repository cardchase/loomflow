from typing import Any, Dict, List

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils import gemini, local_ai
from app.utils.writers import HTML_COLUMN

STANDARD, GEMINI, LOCAL = "Standard Parser (Fast)", "Gemini (cloud)", "AI Assistant (Intelligent)"
INSTRUCTION = ("Restructure the text below into a clean Markdown report. Repair broken tables, add headings and bullet points where they help, "
               "and do not add or change any facts. Reply with the Markdown only.")

LIGHT = """
body { font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.6; color: #334155; background-color: #f8fafc; margin: 0; padding: 2rem; }
.report-container { max-width: 800px; margin: 0 auto; background: white; padding: 3rem; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06); }
h1, h2, h3, h4, h5, h6 { color: #0f172a; margin-top: 1.5em; margin-bottom: 0.5em; font-weight: 600; }
h1 { font-size: 2.25rem; border-bottom: 2px solid #e2e8f0; padding-bottom: 0.5rem; }
h2 { font-size: 1.5rem; }
p { margin-bottom: 1.25em; }
table { width: 100%; border-collapse: collapse; margin-top: 1.5em; margin-bottom: 1.5em; font-size: 0.95rem; }
th { background-color: #f1f5f9; color: #475569; font-weight: 600; text-align: left; padding: 0.75rem 1rem; border-bottom: 2px solid #cbd5e1; }
td { padding: 0.75rem 1rem; border-bottom: 1px solid #e2e8f0; color: #334155; }
tr:hover { background-color: #f8fafc; }
code { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; background-color: #f1f5f9; padding: 0.2em 0.4em; border-radius: 4px; font-size: 0.875em; color: #ef4444; }
pre { background-color: #1e293b; color: #f8fafc; padding: 1rem; border-radius: 8px; overflow-x: auto; }
pre code { background-color: transparent; color: inherit; padding: 0; }
blockquote { border-left: 4px solid #3b82f6; background-color: #eff6ff; margin: 0; padding: 1rem 1.5rem; color: #1e3a8a; border-radius: 0 8px 8px 0; }
img { max-width: 100%; height: auto; border-radius: 8px; box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1); margin: 1.5em 0; }
"""

DARK = """
body { font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.6; color: #cbd5e1; background-color: #0f172a; margin: 0; padding: 2rem; }
.report-container { max-width: 800px; margin: 0 auto; background: #1e293b; padding: 3rem; border-radius: 12px; box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.5), 0 4px 6px -2px rgba(0, 0, 0, 0.25); border: 1px solid #334155; }
h1, h2, h3, h4, h5, h6 { color: #f8fafc; margin-top: 1.5em; margin-bottom: 0.5em; font-weight: 600; }
h1 { font-size: 2.25rem; border-bottom: 2px solid #334155; padding-bottom: 0.5rem; }
h2 { font-size: 1.5rem; }
p { margin-bottom: 1.25em; }
table { width: 100%; border-collapse: collapse; margin-top: 1.5em; margin-bottom: 1.5em; font-size: 0.95rem; }
th { background-color: #0f172a; color: #94a3b8; font-weight: 600; text-align: left; padding: 0.75rem 1rem; border-bottom: 2px solid #475569; }
td { padding: 0.75rem 1rem; border-bottom: 1px solid #334155; color: #cbd5e1; }
tr:hover { background-color: #0f172a; }
code { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; background-color: #0f172a; padding: 0.2em 0.4em; border-radius: 4px; font-size: 0.875em; color: #38bdf8; }
pre { background-color: #000000; color: #e2e8f0; padding: 1rem; border-radius: 8px; overflow-x: auto; border: 1px solid #334155; }
pre code { background-color: transparent; color: inherit; padding: 0; }
blockquote { border-left: 4px solid #3b82f6; background-color: #172554; margin: 0; padding: 1rem 1.5rem; color: #bfdbfe; border-radius: 0 8px 8px 0; }
img { max-width: 100%; height: auto; border-radius: 8px; margin: 1.5em 0; border: 1px solid #334155; }
"""

PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Report</title><style>%s</style></head>
<body><div class="report-container">%s</div></body></html>"""


class ReportBuilderNode(BaseNode):
    MANIFEST = {
        "id": "reportBuilder",
        "name": "Report Builder",
        "category": "reporting",
        "icon": "FileText",
        "description": "Turn text or Markdown into a styled page, or lay a table out as a report.",
        "ui_schema": [
            {"field": "markdownColumn", "type": "column_select", "label": "Text Column", "default": "", "help": "Leave empty to print the table itself."},
            {"field": "reportTitle", "type": "string", "label": "Report Title", "default": ""},
            {"field": "formattingEngine", "type": "select", "label": "Formatting", "default": STANDARD,
             "options": [{"label": "Markdown as it is", "value": STANDARD}, {"label": "Tidy up with Gemini (cloud)", "value": GEMINI},
                         {"label": "Tidy up with a model on this computer", "value": LOCAL}]},
            {"field": "api_key", "type": "password", "label": "Gemini API Key", "default": "", "placeholder": "Uses GEMINI_API_KEY if empty", "show_if": {"formattingEngine": [GEMINI]}},
            {"field": "aiModel", "type": "select", "label": "Model", "options": ["Qwen2.5-1.5B-Instruct (Recommended)", "Qwen2.5-0.5B-Instruct (Ultra-fast)", "Llama-3.2-1B-Instruct"],
             "default": "Qwen2.5-1.5B-Instruct (Recommended)", "show_if": {"formattingEngine": [LOCAL]}},
        ] + local_ai.fields({"formattingEngine": [LOCAL]}) + [
            {"field": "reportTheme", "type": "select", "label": "Theme", "options": ["Light (Elegant)", "Dark (Sleek)"], "default": "Light (Elegant)"},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        import html

        import markdown
        df = self.input_frame(inputs)
        column, title = self.text("markdownColumn"), self.text("reportTitle")
        style = DARK if "Dark" in self.text("reportTheme") else LIGHT
        heading = f"<h1>{html.escape(title)}</h1>" if title else ""
        if not column:
            if df.height > 5000:
                raise ConfigurationError(f"A printed table of {df.height:,} rows is too long to read. Add a Sample or Summarize tool first.")
            head = "".join(f"<th>{html.escape(c)}</th>" for c in df.columns)
            body = "".join("<tr>" + "".join(f"<td>{self._cell(v)}</td>" for v in row) + "</tr>" for row in df.iter_rows())
            return pl.DataFrame({HTML_COLUMN: [PAGE % (style, f"{heading}<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>")]})
        self.require_columns(df, [column], "text column")
        texts = [None if t is None else str(t) for t in df[column].to_list()]
        if self.text("formattingEngine", STANDARD) != STANDARD:
            texts = self._tidy(texts)
        pages = []
        for text in texts:
            # The text is data, so any HTML in it is shown rather than run.
            safe = html.escape(text or "", quote=False).replace("&gt;", ">")
            pages.append(PAGE % (style, heading + markdown.markdown(safe, extensions=["tables", "fenced_code", "sane_lists"])) if text else None)
        self.log(f"Made {sum(p is not None for p in pages)} report pages.")
        return df.with_columns(pl.Series(HTML_COLUMN, pages, dtype=pl.String))

    @staticmethod
    def _cell(value: Any) -> str:
        import html
        if value is None:
            return ""
        if isinstance(value, float):
            return f"{value:,.2f}"
        return html.escape(str(value))

    def _tidy(self, texts: List[Any]) -> List[Any]:
        if self.text("formattingEngine") == GEMINI:
            conn = gemini.client(self.secret("api_key"))
            ask = lambda text: gemini.generate(conn, gemini.DEFAULT_MODEL, f"{INSTRUCTION}\n\n{text}")
        else:
            ask = self._local()
        out = []
        for i, text in enumerate(texts, 1):
            self.check_cancelled()
            self.log(f"Formatting {i} of {len(texts)}")
            out.append(ask(text) if text else None)
        return out

    def _local(self) -> Any:
        local_ai.require()
        from transformers import AutoModelForCausalLM, AutoTokenizer
        choice = self.text("aiModel")
        model_id = "Qwen/Qwen2.5-0.5B-Instruct" if "0.5B" in choice else "meta-llama/Llama-3.2-1B-Instruct" if "Llama" in choice else "Qwen/Qwen2.5-1.5B-Instruct"
        settings = [self.text("execution_mode"), self.text("gpu_vram", "Max Available"), self.text("precision", "FP16")]
        model, tokenizer = local_ai.load("|".join([model_id, *settings]), lambda: (
            AutoModelForCausalLM.from_pretrained(model_id, **local_ai.options(*settings)), AutoTokenizer.from_pretrained(model_id)), self.log)

        def ask(text: str) -> str:
            chat = tokenizer.apply_chat_template([{"role": "user", "content": f"{INSTRUCTION}\n\n{text}"}], tokenize=False, add_generation_prompt=True)
            batch = tokenizer([chat], return_tensors="pt").to(model.device)
            output = model.generate(**batch, max_new_tokens=1024, do_sample=False)
            return tokenizer.decode(output[0][batch.input_ids.shape[1]:], skip_special_tokens=True)
        return ask
