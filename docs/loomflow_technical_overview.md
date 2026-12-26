# How Loomflow works

A browser page draws the workflow and sends it to a Python server on the same computer. The server runs the tools one after another and keeps their results in memory. The page asks for the rows it needs to show.

## Engine (`backend/app`)

| Where | What |
| --- | --- |
| `main.py` | Starts the server, checks where requests come from, and serves the built page |
| `routers/` | The web addresses: files, runs, workflows, schedules, Google sign-in, assistant |
| `engine.py` | Decides which tools are needed, puts them in order and passes tables along the wires |
| `cache.py` | Results, logs and status for each open workflow |
| `tools/` | One file per tool, with a base class in `base.py` |
| `registry.py` | Turns the tools into what the interface needs, including sandbox tools |
| `utils/expressions.py` | Reads formulas and turns them into Polars expressions. Nothing in a formula is run as Python |
| `controller/` | Schedules and their history, kept in SQLite |

**Order.** The engine walks back from the ends of the workflow to find the tools it needs. Of the tools that are ready, the one with the lowest number runs first, and one branch is finished before the next starts.

**Cached tools.** A tool marked as cached acts as a source, so nothing before it runs. Its result carries a fingerprint of its settings and of everything before it, and is only used again while that fingerprint is the same.

**Failures.** A tool that fails stops only what comes after it. Those tools are skipped, and other branches carry on.

**Python tool.** Scripts run in a separate process with the same rights as Loomflow. This protects the server from crashes and endless loops. It does not protect the computer from harmful code.

## Interface (`frontend/src`)

`store.js` holds every open workflow and is the only place that changes them, which is what makes undo and automatic saving work everywhere. See `frontend/README.md` for the rest.

**Columns before a run.** `lib/schema.js` works out the columns from the settings of each tool. For tools whose columns depend on the data, such as Pivot, it uses the last result. If neither is known, the name can be typed.

**Large tables.** The page gets 100 rows with each result, then 1,000 when a table is opened, and up to 100,000 on request. Downloads and later tools always use every row.

**Charts and reports** travel along wires as a table with one HTML column called `__loomflow_html_payload__`. They are shown in a frame that has no access to Loomflow.
