import json
import os
import tempfile
from typing import Any, Dict, List

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.http import TIMEOUT, explain, session
from app.utils.readers import parse_iso_dates, frame_from_json, read_file


class DownloadNode(BaseNode):
    MANIFEST = {
        "id": "download", "name": "Web API", "category": "developer", "icon": "Globe",
        "description": "Get data from a web address or REST API. With an input, it makes one request per row.",
        "inputs": [{"id": "input", "label": "Input", "optional": True}],
        "ui_schema": [
            {"field": "url", "type": "string", "label": "Address", "default": "", "placeholder": "https://api.example.com/orders?city={City}", "help": "With an input, {Column} is replaced by the row's value."},
            {"field": "method", "type": "select", "label": "Method", "options": ["GET", "POST", "PUT", "PATCH", "DELETE"], "default": "GET"},
            {"field": "auth", "type": "select", "label": "Sign In With", "default": "none",
             "options": [{"label": "Nothing", "value": "none"}, {"label": "Bearer token", "value": "bearer"}, {"label": "User and password", "value": "basic"}]},
            {"field": "user", "type": "string", "label": "User", "default": "", "show_if": {"auth": ["basic"]}},
            {"field": "token", "type": "password", "label": "Token or Password", "default": "", "show_if": {"auth": ["bearer", "basic"]}, "help": "Write env:NAME to read it from an environment variable."},
            {"field": "headers", "type": "textarea", "label": "Headers", "default": "", "placeholder": "Accept: application/json", "help": "One per line, as Name: value.", "advanced": True},
            {"field": "body", "type": "textarea", "label": "Body", "default": "", "show_if": {"method": ["POST", "PUT", "PATCH"]}, "monospace": True},
            {"field": "response", "type": "select", "label": "Read the Answer As", "default": "auto",
             "options": [{"label": "Detect automatically", "value": "auto"}, {"label": "JSON", "value": "json"}, {"label": "CSV", "value": "csv"}, {"label": "XML", "value": "xml"}, {"label": "Plain text", "value": "text"}]},
            {"field": "json_path", "type": "string", "label": "Path to the List in the JSON", "default": "", "placeholder": "e.g. data.items", "show_if": {"response": ["auto", "json"]}},
            {"field": "next_path", "type": "string", "label": "Path to the Next Page Address", "default": "", "placeholder": "e.g. links.next", "advanced": True},
            {"field": "max_pages", "type": "number", "label": "Most Pages to Read", "default": 100, "min": 1, "advanced": True},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        template = self.text("url")
        if not template.lower().startswith(("http://", "https://")):
            raise ConfigurationError("Enter an address that starts with https://")
        df = inputs.get("input")
        if df is None:
            return self._parse(self._pages(template, str(self.param("body", ""))))
        if df.height > 1000:
            raise ConfigurationError(f"This would make {df.height:,} requests. Add a Sample or Unique tool first.")
        frames = []
        for row in df.iter_rows(named=True):
            self.check_cancelled()
            found = self._parse(self._pages(self._fill(template, row, True), self._fill(str(self.param("body", "")), row, False)))
            keep = {c: v for c, v in row.items() if c not in found.columns}
            frames.append(found.with_columns([pl.lit(v, dtype=df.schema[c]).alias(c) for c, v in keep.items()]).select([*keep, *found.columns]))
        from app.utils.readers import concat_aligned
        return concat_aligned(frames, self.log)

    @staticmethod
    def _fill(text: str, row: Dict[str, Any], quoted: bool) -> str:
        from urllib.parse import quote
        for name, value in row.items():
            shown = "" if value is None else str(value)
            text = text.replace("{" + name + "}", quote(shown, safe="") if quoted else json.dumps(shown)[1:-1])
        return text

    def _pages(self, url: str, body: str) -> List[Any]:
        headers = {}
        for line in str(self.param("headers", "")).splitlines():
            if line.strip():
                name, found, value = line.partition(":")
                if not found:
                    raise ConfigurationError(f"The header '{line}' needs a colon, as in Accept: application/json")
                headers[name.strip()] = value.strip()
        auth = None
        if self.text("auth") == "bearer":
            headers["Authorization"] = f"Bearer {self.secret('token')}"
        elif self.text("auth") == "basic":
            auth = (self.text("user"), self.secret("token"))
        method = self.text("method", "GET").upper()
        data = body.encode() if body and method in ("POST", "PUT", "PATCH") else None
        if data and not any(h.lower() == "content-type" for h in headers) and body.lstrip()[:1] in "[{":
            headers["Content-Type"] = "application/json"

        replies, seen, origin = [], set(), None
        client = session()
        while url and url not in seen and len(replies) < int(self.number("max_pages", 100, minimum=1)):
            from urllib.parse import urljoin, urlparse
            self.check_cancelled()
            seen.add(url)
            place = urlparse(url)[:2]
            origin = origin or place
            if place != origin:
                raise RuntimeError(f"The next page is on another site ({place[1]}), so it was not followed.")
            try:
                reply = client.request(method, url, headers=headers, data=data, auth=auth, timeout=TIMEOUT)
            except Exception as exc:
                raise RuntimeError(explain(exc, url)) from exc
            if reply.status_code >= 400:
                raise RuntimeError(f"{place[1]} answered {reply.status_code} {reply.reason}. {reply.text[:300]}".strip())
            replies.append(reply)
            following = None
            if self.text("next_path"):
                try:
                    following = self._walk(reply.json(), self.text("next_path"))
                except ValueError:
                    following = None
            url = urljoin(url, following) if isinstance(following, str) and following else ""
        if url and url not in seen:
            self.log(f"Stopped after {len(replies)} pages. Raise 'Most Pages to Read' for more.")
        return replies

    @staticmethod
    def _walk(value: Any, path: str) -> Any:
        for step in (s for s in path.replace("[", ".").replace("]", "").split(".") if s):
            if isinstance(value, dict):
                value = value.get(step)
            elif isinstance(value, list) and step.isdigit() and int(step) < len(value):
                value = value[int(step)]
            else:
                return None
        return value

    def _parse(self, replies: List[Any]) -> pl.DataFrame:
        from app.utils.readers import concat_aligned
        frames = []
        for reply in replies:
            kind, content = self.text("response", "auto"), reply.headers.get("Content-Type", "").lower()
            if kind == "auto":
                start = reply.text.lstrip()[:1]
                kind = "json" if "json" in content or start in ("{", "[") else "csv" if "csv" in content else "xml" if "xml" in content else "text"
            if kind == "json":
                try:
                    data = reply.json()
                except ValueError:
                    raise RuntimeError(f"The answer is not JSON. It starts with: {reply.text[:100]}")
                if self.text("json_path"):
                    data = self._walk(data, self.text("json_path"))
                    if data is None:
                        raise ConfigurationError(f"There is nothing at '{self.text('json_path')}' in the answer.")
                frames.append(parse_iso_dates(frame_from_json(data)))
            elif kind == "text":
                frames.append(pl.DataFrame({"Text": [reply.text]}))
            else:
                with tempfile.TemporaryDirectory() as folder:
                    path = os.path.join(folder, f"answer.{kind}")
                    with open(path, "wb") as handle:
                        handle.write(reply.content)
                    frames.append(read_file(path, kind, {}, self.log)[0])
        return concat_aligned(frames, self.log)
