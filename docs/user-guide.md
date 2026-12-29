# User guide

## The window

| Part | Purpose |
| --- | --- |
| Top bar | Open and save workflows, switch between tabs, run, and open schedules, the assistant, the Google account and appearance |
| Tool panel, left | All tools by group. Press `/` to search, or `Ctrl B` to hide the panel and give the canvas more room, for example for a screenshot |
| Canvas, centre | The workflow |
| Settings, right | The settings and help of the selected tool |
| Results, below | The rows, insights and log of the selected tool |

## Building a workflow

Drag a tool onto the canvas and connect it by dragging from an output to an input. One output can feed several tools. A tool with more than one output labels them, such as `T` and `F` on a Filter. The question mark at the top of the settings explains each input, output and setting.

Settings offer the columns that reach the tool, usually before you run anything. For a tool whose columns depend on the data, such as Pivot, run it once, or type the column name.

**Containers** group tools. Select the tools and press `Ctrl G`. Fold a container to save space, or switch it off to skip its tools.

**Comments and notes** explain the workflow to the next person. A note appears under its tool.

## Running

**Run** works through every tool that is needed. If a tool fails, only the tools after it are skipped, and other branches carry on. Select the failed tool to see the reason.

**Auto-run** runs the workflow again after each change.

**Cache & run** keeps the result of the selected tool. Until its settings or anything before it change, the tools before it do not run again. Use it after a slow query or a large file. Loomflow cannot tell when the data in a file or database has changed, so run without the cache when you need fresh data. Scheduled runs never use the cache.

| Sign on a tool | Meaning |
| --- | --- |
| Tick | Finished |
| Triangle | Failed |
| Clock | Waiting |
| Skip | Skipped |
| Orange | Its settings changed after the last run |
| Blue glow and database symbol | Its result is cached |

## Results

- **Data** shows the rows of each output, and the rows that came in. The table shows up to 100,000 rows. Later tools and CSV downloads always use every row.
- **Insights** shows how complete each column is and how its values are spread.
- **Log** shows what the tool did and how long it took.

Charts and reports can be opened in their own tab or saved as a web page that works offline.

## Formulas

Write a column as `[Column Name]`. The editor suggests columns and functions while you type.

```text
IIF([Units] > 100, "Large", "Small")
Round([Units] * [Price], 2)
```

All functions are in the [tool reference](tool-reference.md#functions-for-formulas).

## Saving and sharing

| Action | Result |
| --- | --- |
| **Save to Loomflow** (`Ctrl S`) | Saved on the computer that runs Loomflow, and available to schedules |
| **Save to a file** | A `.json` file to share, back up or version |
| **Export as YAML** | A short text version for reviews. Password, key and connection string settings are left out |

If the workflow contains a password, key or connection string, Loomflow asks whether to include it. See [credentials](security.md#credentials) for a way to keep them out altogether.

Loomflow also keeps the last ten automatic backups in the `.autosaves` folder. Open one with **File > Open from a file…**.

## Schedules

Select the calendar in the top bar to run a workflow every hour, day, week or month, or with a cron expression. Each run is listed with its status, duration and log.

- Schedules run while Loomflow is running. On Windows, the installer can start Loomflow when you sign in. On a Linux server, use [background mode](installation.md#linux-server).
- A schedule uses the workflow as it was last saved.
- If the computer was asleep, a run that is up to an hour late still happens, once.
- Times follow the time zone in which the schedule was made.

## Assistant

The assistant answers questions about the open workflow and suggests which tools to use. It cannot change the workflow. It needs a [Gemini API key](connectors.md#google-gemini). Your question, the tools on the canvas and their settings are sent to Google. Passwords, keys and rows of data are not.

## Keyboard shortcuts

On a Mac, use `Cmd` instead of `Ctrl`.

| Keys | Action |
| --- | --- |
| `Ctrl Enter` | Run |
| `Ctrl S` | Save to Loomflow |
| `Ctrl O` | Open |
| `Ctrl Z`, `Ctrl Y` | Undo, redo |
| `Ctrl C`, `Ctrl X`, `Ctrl V` | Copy, cut, paste |
| `Ctrl A` | Select all |
| `Ctrl G` | Put the selected tools in a container |
| `Delete` | Delete the selection |
| `/` | Find a tool |
| `Ctrl B` | Hide or show the tool panel |
