# Architecture

Loomflow consists of a Python engine and a browser interface, which run on the same computer. The interface draws the workflow and sends it to the engine. The engine runs the tools and keeps their results in memory, and the interface asks for the rows it needs to show.

```mermaid
flowchart LR
    subgraph Browser
        UI["Interface<br>React, React Flow"]
    end
    subgraph Computer["The computer that runs Loomflow"]
        API["Server<br>FastAPI"]
        Engine["Engine<br>Polars"]
        Scheduler["Schedules<br>APScheduler, SQLite"]
        Cache["Results<br>memory, Parquet"]
        Python["Python tool<br>separate process"]
        Files[("Files")]
    end
    Outside[("Databases, cloud storage,<br>web APIs, Gemini")]
    UI <-->|HTTP on 127.0.0.1| API
    API --> Engine
    Scheduler --> Engine
    Engine <--> Cache
    Engine --> Python
    Engine <--> Files
    Engine <-.->|only when a tool uses it| Outside
```

## Engine

The engine is in `backend/app`.

| Path | Responsibility |
| --- | --- |
| `main.py` | Starts the server, checks where requests come from and serves the built interface |
| `routers/` | The HTTP endpoints: files, runs, workflows, schedules, Google sign-in and assistant |
| `engine.py` | Decides which tools are needed, orders them and passes tables along the wires |
| `cache.py` | Results, logs and status of each open workflow |
| `tools/` | One file per tool, with the base class in `base.py` |
| `registry.py` | Describes the tools to the interface, including sandbox tools |
| `workflows.py` | Saved workflows, examples and automatic backups |
| `controller/` | Schedules and their history |
| `utils/expressions.py` | Reads formulas and turns them into Polars expressions |
| `paths.py` | Where files are kept |

### Order

The engine walks back from the ends of the workflow to find the tools it needs. Of the tools that are ready, the one with the lowest number runs first, and one branch is finished before the next starts. Tools run one at a time. Polars uses several processor cores within a tool.

### Caching

A cached tool acts as a source, so nothing before it runs. Its result carries a fingerprint of its settings and of everything before it, and is only used again while that fingerprint is the same. Cached results are saved as Parquet, so they survive a restart. Scheduled runs ignore them.

### Failures

A failed tool stops only what comes after it. Those tools are marked as skipped, and other branches carry on.

### Python tool

Scripts run in a separate process with the same rights as Loomflow. This protects the engine from crashes and endless loops. It does not protect the computer from harmful code. See [security](security.md#code-and-workflows-from-others).

## Interface

The interface is in `frontend/src`. `store.js` holds every open workflow and is the only place that changes them, so undo and automatic backups work everywhere. The [interface readme](../frontend/README.md) describes the other folders.

**Columns before a run.** `lib/schema.js` works out the columns from the settings of each tool. For tools whose columns depend on the data, such as Pivot, it uses the last result.

**Large tables.** The interface receives 100 rows with each result, 1,000 when a table is opened and up to 100,000 on request. Downloads and later tools use every row.

**Charts and reports** travel along the wires as a table with one HTML column called `__loomflow_html_payload__`. They are shown in a sandboxed frame that has no access to Loomflow.

## Workflow files

A workflow is a JSON file with `nodes` and `edges`. A node has an `id`, a `type` that matches the `id` of a tool, a position, and its settings in `data.parameters`. An edge connects a `source` and `sourceHandle` to a `target` and `targetHandle`. The files in `backend/examples` are good references.

## Packages

The installers contain a complete Python, the engine and the built interface. See [packaging](../packaging/README.md).
