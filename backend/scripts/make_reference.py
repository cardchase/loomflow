"""Writes docs/Nodes_Reference.md from the tools themselves. Run it after adding or changing a tool: python scripts/make_reference.py"""
import os
import sys

BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BACKEND)

from app.registry import list_tools  # noqa: E402
from app.utils.expressions import FUNCTION_DOCS  # noqa: E402

GROUPS = [("inout", "In and out"), ("prep", "Preparation"), ("join", "Join"), ("parse", "Parse"), ("transform", "Transform"), ("quality", "Data quality"),
          ("investigation", "Statistics"), ("datascience", "Data science"), ("reporting", "Reporting"), ("cloud", "Cloud"), ("ai", "AI"), ("developer", "Developer")]


def reference() -> str:
    tools = list_tools()
    lines = ["# Tool reference", "", f"Loomflow has {len(tools)} tools. This page is made from the code by `backend/scripts/make_reference.py`, so change the tools rather than this file.", ""]
    for group, title in GROUPS:
        lines += [f"## {title}", ""]
        for tool in [t for t in tools if t["category"] == group]:
            lines += [f"### {tool['name']}", "", tool["description"], ""]
            for part in tool["extended_description"].split("\n\n"):
                if part:
                    head, _, body = part.partition("\n")
                    items = [line if line.startswith("- ") else f"- {line}" for line in body.split("\n") if line]
                    lines += [f"**{head}**", "", *items, ""]
    lines += ["## Functions for formulas", "", "Use these in Formula, Filter, Multi-Row Formula, Multi-Field Formula and Validate Data.", ""]
    for group in dict.fromkeys(f["group"] for f in FUNCTION_DOCS):
        lines += [f"### {group}", "", "| Function | What it does |", "| --- | --- |"]
        lines += [f"| `{f['usage']}` | {f['description']} |".replace("||", "\\|\\|") for f in FUNCTION_DOCS if f["group"] == group] + [""]
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    path = os.path.join(BACKEND, "..", "docs", "Nodes_Reference.md")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(reference())
    print(f"Wrote {os.path.normpath(path)}")
