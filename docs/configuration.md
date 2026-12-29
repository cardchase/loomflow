# Configuration

Loomflow works without any configuration. The settings below are environment variables.

| Name | Purpose | Default |
| --- | --- | --- |
| `PORT` | Port to listen on. If it is in use, Loomflow tries the next one | `8000` |
| `HOST` | Address to listen on. Read [network access](security.md#network-access) before you change it | `127.0.0.1` |
| `LOOMFLOW_ALLOWED_HOSTS` | Other host names by which Loomflow may be reached, separated by commas | none |
| `LOOMFLOW_DATA_DIR` | Folder for data, results, workflows and schedules | see [below](#where-files-are-kept) |
| `GEMINI_API_KEY` | Key for the assistant and the Gemini tools | none |

## The `.env` file

Settings can also be written in a file called `.env`, with one `NAME=value` on each line. This is a convenient place for keys that workflows read with [`env:`](security.md#credentials). Loomflow reads the file when it starts.

| Installation | Location of `.env` |
| --- | --- |
| Installed or portable app | In the data folder |
| From source | In `backend/`, or in the data folder |

`PORT` and `HOST` are needed before the file is read, so they have to be real environment variables. The same goes for `LOOMFLOW_DATA_DIR` in the installed app. From source on Windows, set the port with `.\run.ps1 -Port 9000`.

## Where files are kept

| Installation | Data folder |
| --- | --- |
| Windows | `%LOCALAPPDATA%\Loomflow` |
| macOS | `~/Library/Application Support/Loomflow` |
| Linux | `~/.local/share/loomflow` |
| From source | `backend/` |

| In the data folder | Contents |
| --- | --- |
| `uploads/` | Files uploaded in the interface |
| `outputs/` | Results saved without a full path |
| `workflows/` | Workflows saved in Loomflow |
| `controller.db` | Schedules and their run history |
| `.autosaves/` | The last ten automatic backups |
| `.loomflow_cache/` | Results of cached tools |
| `.loomflow/` | The Google sign-in, while Loomflow is running |
| `loomflow.log` | Log of the installed app. The previous one is `loomflow.log.old` |

To back up Loomflow, quit it and copy the data folder.

## Local AI models

Image Ingest and Report Builder can use models on your own graphics card instead of Gemini. This needs Loomflow [from source](installation.md#run-from-source) and extra packages, which are a large download. Install them in Loomflow's own Python environment:

```bash
backend/venv/bin/python -m pip install -r backend/requirements-local-ai.txt
```

On Windows, the environment's Python is `backend\venv\Scripts\python.exe`. A model is downloaded the first time it is used.
