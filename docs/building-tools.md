# Building tools

A tool is one Python class. It describes itself in a `MANIFEST`, and Loomflow builds its place in the tool panel, its settings and its help from that. No interface code is needed.

## A complete tool

```python
from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError


class PriceWithTaxNode(BaseNode):
    MANIFEST = {
        "id": "price_with_tax",
        "name": "Price With Tax",
        "category": "prep",
        "icon": "Calculator",
        "description": "Add a column with the price including tax.",
        "ui_schema": [
            {"field": "column", "type": "column_select", "label": "Price Column", "default": "", "required": True},
            {"field": "rate", "type": "number", "label": "Tax Rate (%)", "default": 20, "min": 0},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        column = self.text("column")
        if not column:
            raise ConfigurationError("Choose the price column.")
        self.require_columns(df, [column])
        rate = self.number("rate", 20, minimum=0)
        self.log(f"Added {rate:g}% tax to {column}.")
        return df.with_columns((pl.col(column) * (1 + rate / 100)).alias(f"{column}_with_tax"))
```

## Try it in the sandbox

1. Save the file in `backend/sandbox/`.
2. Start Loomflow from source and open `http://localhost:8000/sandbox`.
3. Find the tool under **Sandbox**, connect some data and run it.

Changes to the code are picked up without a restart. Reload the page if you changed the settings. A file that cannot be loaded is left out, and the reason is in the engine's log.

## Add it to Loomflow

1. Move the file to `backend/app/tools/`.
2. Import the class in `backend/app/tools/__init__.py` and add it to `NODE_CLASSES`.
3. If the icon is new, add it to `frontend/src/lib/icons.js`. The names come from [Lucide](https://lucide.dev/icons/).
4. If the tool adds, removes or renames columns in a way that follows from its settings, add a rule to `frontend/src/lib/schema.js`.
5. Add a test to `backend/tests/test_tools.py`.
6. In `backend/`, run `python scripts/make_reference.py` to update the [tool reference](tool-reference.md).

## Manifest

| Key | Purpose |
| --- | --- |
| `id` | Unique and permanent, because saved workflows refer to it |
| `name`, `description`, `icon` | Shown in the tool panel |
| `category` | `inout`, `prep`, `join`, `parse`, `transform`, `quality`, `investigation`, `datascience`, `reporting`, `cloud`, `ai` or `developer` |
| `ui_schema` | The settings, in order |
| `inputs` | Defaults to one input called `input`. Use `[]` for none |
| `outputs` | Defaults to one output called `output`. Use `[]` for none |

An input or output is written as `{"id": "left", "label": "Left", "short": "L"}`. An input can also have `"optional": True`, so that the tool runs without it, or `"multiple": True`, so that it receives a list of tables. A tool with several outputs returns a dictionary with a table for each output id.

For longer help, add a `.txt` file with the same name next to the Python file.

## Settings

Each setting has a `field`, `type`, `label` and `default`.

| Type | Shows |
| --- | --- |
| `string`, `textarea`, `number`, `boolean` | A text box, large text box, number box or switch |
| `password` | A hidden text box. Its value is left out of YAML exports, and Loomflow asks before saving it |
| `select` | A list, from `options` |
| `column_select`, `column_multi_select` | One column, or several |
| `expression` | A formula editor |
| `code` | A code editor, with `language` set to `python` or `sql` |
| `file`, `save_file` | A file to read or write |
| `help_text` | A note, from `content` |

| Optional key | Effect |
| --- | --- |
| `required` | Marks the setting as needed. The tool still has to check it |
| `help`, `placeholder` | A hint below or inside the box |
| `min`, `max` | Limits for a number |
| `show_if` | Shows the setting only when another one has a value, such as `{"method": ["POST", "PUT"]}` |
| `advanced` | Puts the setting under **More settings** |
| `source` | The input whose columns are offered, for a tool with several inputs |
| `sensitive` | Treats a visible text box like a password when saving |

## Helpers in `BaseNode`

| Method | Purpose |
| --- | --- |
| `input_frame(inputs)` | The incoming table, or a clear message if nothing is connected |
| `text`, `number`, `flag`, `columns` | Read a setting as text, a number, true or false, or a list of columns |
| `secret(name)` | Read a password or key, with support for `env:NAME` |
| `require_columns(df, names)` | Check that columns exist |
| `log(message)` | Write to the tool's log |
| `check_cancelled()` | Stop when the user stops the run. Call it in long loops |

## Guidelines

- Use Polars, and return a new table instead of changing the incoming one.
- Raise `ConfigurationError` with a message that says what to do. The person using the tool sees it as written.
- Read passwords and keys with `secret()`, and never write them to the log.
- Test the tool with empty tables, missing values and columns of the wrong type.
