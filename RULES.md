# Instructions for AI coding assistants

Give this file to an assistant that works on Loomflow. People should start with [CONTRIBUTING.md](CONTRIBUTING.md).

## Engine

- Use Polars for tables. Return a new table instead of changing the incoming one.
- One tool is one file in `backend/app/tools`, with a class based on `BaseNode`. Follow [docs/building-tools.md](docs/building-tools.md).
- Read settings with the helpers in `BaseNode`, such as `text`, `number`, `columns` and `secret`.
- Raise `ConfigurationError` with a message that tells the person what to do.
- Keep the behaviour in `engine.py` that skips the tools before a cached result, and that keeps other branches running after a failure.
- Never run formulas as Python. `utils/expressions.py` turns them into Polars expressions.
- Never write passwords or keys to a log or an error message.
- Do not change the `id` of a tool or the `field` of a setting. Saved workflows use them.

## Interface

- Change workflows only through the actions in `frontend/src/store.js`, so that undo, backups and the unsaved mark keep working.
- Use the variables in `theme.css`, and check both themes. Follow [docs/design-system.md](docs/design-system.md).
- Give every button a `title` and every control a label.
- Keep important actions visible, not only in a right-click menu.
- Load nothing from other websites. Loomflow has to work offline.

## Every change

- Add a test and run the tests that cover the change.
- After changing a tool, run `python scripts/make_reference.py` in `backend`. Do not edit `docs/tool-reference.md` by hand.
- Update the documentation and `CHANGELOG.md` when a user would notice the change.
