<div align="center">
  <img src="frontend/public/assets/loomflow_icon.svg" width="80" alt="Loomflow logo">

  # Loomflow

  **Build data workflows by connecting tools on a canvas. Free, open source, and running on your own computer.**

  [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
  [![Made with Polars](https://img.shields.io/badge/Engine-Polars-blue)](https://pola.rs/)
</div>

![A sales report in Loomflow: orders and customers are joined, totalled and drawn as a chart](docs/screenshot.png)

Loomflow is inspired by Alteryx. Drag in a file, a database table or a cloud bucket, clean it, join it, analyse it, and save or chart the result. You can see the rows at every step, and no code is needed. When you do want code, there is a Python tool.

## Get Loomflow

Download it from [the latest release](https://github.com/cardchase/loomflow/releases/latest). Nothing else has to be installed.

| Computer | Download | First start |
| --- | --- | --- |
| Windows 10 or 11 | `…-Windows-Setup.exe`, or `…-Windows-Portable.zip` to use it without installing | If Windows says "Windows protected your PC", choose **More info**, then **Run anyway** |
| Mac with an Apple chip, macOS 14 or newer | `…-Mac-Apple-Silicon.dmg` | Drag Loomflow to Applications and open it. When macOS refuses, go to **System Settings > Privacy & Security** and choose **Open Anyway** |
| Mac with an Intel chip, macOS 13 or newer | `…-Mac-Intel.dmg` | As above |
| Ubuntu, Debian and relatives | `…-Linux-amd64.deb` | `sudo apt install ./Loomflow-…-Linux-amd64.deb`, then open Loomflow from the menu |
| Other 64-bit Linux | `…-Linux-x86_64.AppImage` | `chmod +x` the file, then open it |

Windows and macOS warn you because the downloads are not signed with a paid certificate.

Loomflow opens in your browser. While it runs you find it next to the clock on Windows, in the menu bar on a Mac, and in a small window on Linux. From there you can open your files, read the log or quit. On a Linux server, `loomflow --background` runs it without a window.

Your files are in `%LOCALAPPDATA%\Loomflow` on Windows, `~/Library/Application Support/Loomflow` on a Mac and `~/.local/share/loomflow` on Linux. Updating or removing Loomflow leaves them alone.

## Start from the source

You need [Python 3.11 or newer](https://www.python.org/downloads/) and [Node.js 22 or newer](https://nodejs.org/).

**Windows (PowerShell)**

```powershell
git clone https://github.com/cardchase/loomflow.git
cd loomflow
.\run.ps1
```

If Windows says that running scripts is disabled, use `powershell -ExecutionPolicy Bypass -File .\run.ps1`.

**macOS and Linux**

```bash
git clone https://github.com/cardchase/loomflow.git
cd loomflow
./run.sh
```

The first start installs everything, which takes a minute or more. Loomflow then opens at http://localhost:8000. Pick one of the examples on the empty canvas to see it work.

## What it can do

| Group | Tools |
| --- | --- |
| In and out | Files (CSV, Excel, Parquet, JSON, XML, PDF, Word and more), text, folders, PostgreSQL, MySQL, SQL Server, Oracle, SQLite |
| Preparation | Filter, Select, Formula, Sort, Unique, Cleanse, Fill Missing Values, Sample, Rank, Tile, Multi-Row and Multi-Field Formula, Generate Rows and more |
| Join | Join, Union, Append Fields, Find Replace |
| Parse | Text to Columns, Regex, Date Time, JSON |
| Transform | Summarize, Pivot, Unpivot, Transpose, Running Total, Weighted Average, Count Records |
| Data quality | Validate Data, Find Outliers, Fuzzy Match, Mask Personal Data |
| Statistics | Field Info, Data Profiler, Frequency Table, Correlation, Hypothesis Test |
| Data science | Split Train / Test, Predict, Measure Accuracy, Find Groups, Forecast |
| Reporting | 15 kinds of chart, Report Builder |
| Cloud | Amazon S3 (and MinIO, Cloudflare R2), Azure Blob Storage, Google Cloud Storage, Google Sheets |
| AI and code | Gemini AI, Image Ingest, LLM Chunker, Web API, Python Code |

Every tool and formula function is described in the [tool reference](docs/Nodes_Reference.md).

- **Insights** shows how full each column is and how its values are spread, without adding a tool.
- **Schedules** run a saved workflow every hour, day, week or month while Loomflow is running.
- **Cache & run** keeps the result of a slow step until something before it changes.
- **Containers** group tools. Switch one off to skip its tools, or fold it to save space.
- **Undo, tabs, dark mode, automatic backups**, and workflow files you can share.

### Shortcuts

| Keys | What they do |
| --- | --- |
| `Ctrl Enter` | Run |
| `Ctrl S`, `Ctrl O` | Save to Loomflow, open |
| `Ctrl Z`, `Ctrl Y` | Undo, redo |
| `Ctrl C`, `Ctrl X`, `Ctrl V`, `Ctrl A` | Copy, cut, paste, select all |
| `Ctrl G` | Put the selected tools in a container |
| `/` | Find a tool |

On a Mac, use `Cmd` instead of `Ctrl`.

## Your data and passwords

- Your data stays on the computer that runs Loomflow, unless a workflow sends it somewhere, for example to a database, a bucket or Gemini.
- Passwords and keys you type into a tool are part of the workflow. When you save, Loomflow asks whether to include them. To keep them out altogether, type `env:MY_PASSWORD` and set an environment variable called `MY_PASSWORD`.
- Loomflow has no sign-in of its own, and the Python tool can run any code. It only accepts connections from your own computer. Don't open it to a network you don't trust.

## Settings

Set these as environment variables, or in a file called `backend/.env`. For the installed app, put the `.env` file in the folder with your files. `PORT` has to be an environment variable there.

| Name | What it does | Usual value |
| --- | --- | --- |
| `PORT` | The port to use | `8000` |
| `HOST` | The address to listen on | `127.0.0.1` |
| `LOOMFLOW_ALLOWED_HOSTS` | Extra host names people may use to reach it, separated by commas | none |
| `LOOMFLOW_DATA_DIR` | Where uploads, results, saved workflows and schedules are kept. Has to be an environment variable for the installed app | `backend`, or the folder named above |
| `GEMINI_API_KEY` | For the AI assistant and the Gemini tools | none |

Reading images with a model on your own graphics card needs extra packages: `pip install -r backend/requirements-local-ai.txt`. Reading Microsoft Access files needs Windows and Microsoft's Access driver.

## Working on the code

`./run.sh --dev` (or `.\run.ps1 -Dev`) starts Loomflow with live reloading at http://localhost:5173.

A new tool is one Python file. Its settings panel is made from the tool's description, so no interface code is needed. See [CONTRIBUTING.md](CONTRIBUTING.md) and [how Loomflow works](docs/loomflow_technical_overview.md).

```bash
# Engine tests
cd backend && pip install -r requirements-dev.txt && pytest -n 4

# Database and cloud tests, against real services in Docker
docker compose -f tests/services.compose.yml up -d --wait
LOOMFLOW_TEST_SERVICES=1 pytest tests/test_connectors.py

# Browser tests
cd frontend && npx playwright install chromium && npm run e2e
```

The installers are described in [packaging](packaging/README.md).

## Where it is heading

The [roadmap](https://github.com/cardchase/loomflow/issues/17) covers an assistant that builds workflows with AI models on your own computer, so data never has to leave it. Contributions are welcome.

## License

[MIT](LICENSE)
