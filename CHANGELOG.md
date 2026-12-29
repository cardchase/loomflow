# Changelog

Notable changes to Loomflow, newest first.

## Unreleased

### Added
- The tool panel can be hidden and shown again, with the buttons in the panel and the top bar or `Ctrl B`. Loomflow remembers the choice.

### Documentation
- New guides for getting started, everyday use, installation and deployment, configuration, connectors, security, troubleshooting and building tools.
- A security policy, and templates for issues and pull requests.
- A new website at loomflow.dev, without the earlier speed comparison and without scripts or fonts from other websites.
- Corrected: `PORT` and `HOST` have to be environment variables. They have no effect in a `.env` file.

## 1.5.0 (26 December 2026)

The engine, the server and the interface were rewritten. Workflows saved with earlier versions still open and run.

### Added
- Packages for Windows, macOS and Linux that contain everything Loomflow needs, including Python. The app opens the browser, and keeps your files in your own user folder so that updates leave them alone.
- 33 tools, for a total of 69: everyday preparation tools, data quality, statistics, prediction and forecasting. See the [tool reference](docs/tool-reference.md).
- Connectors for Amazon S3 and Azure Blob Storage.
- Six example workflows with data.
- Insights, which show how complete each column is and how its values are spread.
- Schedules in your own time zone, and "Run now" in the background.
- Joins on several columns, filters with several conditions, and 69 formula functions with suggestions while you type.
- Undo and redo for every change, containers that fold and switch off, a tool search and a full dark theme.
- Automated tests for the tools, engine, connectors, server and interface. GitHub builds and tries every package, and publishes a release when a new version reaches `main`.

### Changed
- The database and Google connectors were rewritten.
- `run.sh` and `run.ps1` start one server on port 8000 that also serves the interface. Add `--dev` or `-Dev` for live reloading.
- Cached results are only reused while the tool and everything before it are unchanged.
- A tool after a failed one is skipped, rather than marked as failed.
- The interface loads nothing from other websites, so it works without internet.

### Security
- Requests that come from other websites are refused.
- Formulas are no longer run as Python.

## Earlier versions

These changes were made before the first packaged release.

### August 2026
- Run, stop, undo and redo moved to the canvas toolbar.
- Formula and Filter gained several columns or conditions and checks while you type.

### June 2026
- Folder Input and Dynamic Input read many files at once, with an optional reference schema.
- Image Ingest processes a list of images.
- A run, or a single tool, can be stopped.

### May 2026
- Database Input and Database Output for MySQL, PostgreSQL and SQLite.
- One Google sign-in for all Google Sheets tools.
- Python Code runs in a separate process.
- Selecting several tools shows them in a list where they can be added or removed.
