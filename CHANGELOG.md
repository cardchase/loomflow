# Changelog

Notable changes to Loomflow, newest first.

## 1.5.1 (29 December 2026)

### Added
- The tool panel can be hidden and shown again, with the buttons in the panel and the top bar or `Ctrl B`. Loomflow remembers the choice.

### Fixed: data that could be lost or wrong
- **DB-Out:** "Drop the table and create it again" lost the old rows on SQLite, MySQL and Oracle if the write failed or was stopped. The old table now stays until the new one is complete. A failed first write no longer leaves an empty table behind.
- **Totals and formulas:** whole numbers from Parquet, Arrow and other files with small number types gave wrong, often negative, results above about 2 billion. They are now correct. A result that is too big for any whole number is an error.
- **Decimal columns:** dividing or multiplying them rounded the answer to as many places as the column has.
- **DB-In:** decimals of more than 15 digits lost their last digits.
- **Filters and formulas:** ids of more than 15 digits could match a different id when one side was text.
- **Union and joins:** very large unsigned numbers became empty.
- **Adding rows to a CSV file** used commas even if the file used semicolons, tabs or pipes, and failed for files that were not UTF-8.
- **Adding rows to an Excel file** turned text that starts with `=` into a formula.

### Fixed: things that failed
- Charts failed when two workflows started at the same time right after Loomflow did, such as two schedules.
- DB-Out refused text such as Chinese or emoji on MySQL and MariaDB servers with an older default character set.
- Excel, Avro, CSV and JSON files can now hold every column type, including time zones, durations and raw bytes. Excel files also accept dates before 1900.
- JSON Lines files with certain rare characters could not be read back.
- Two runs that write to the same file at once no longer mix their data.

### Security
- Other websites can no longer open Loomflow's pages in a frame, or trigger its downloads and file windows.
- DB-In refuses more kinds of queries that write, and its connection is now read-only on MySQL too.
- Saved workflows and backups are readable only by you on macOS and Linux.
- Every change is tested against real databases, and the interface's packages are checked for known vulnerabilities.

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
