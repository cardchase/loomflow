Loomflow for Windows, macOS and Linux. Build data workflows by connecting tools on a canvas, on your own computer. Nothing else has to be installed.

## Download

| Computer | File |
| --- | --- |
| Windows 10 or 11 | `Loomflow-1.5.1-Windows-Setup.exe`, or `Loomflow-1.5.1-Windows-Portable.zip` to use it without installing |
| Mac with an Apple chip, macOS 14 or newer | `Loomflow-1.5.1-Mac-Apple-Silicon.dmg` |
| Mac with an Intel chip, macOS 13 or newer | `Loomflow-1.5.1-Mac-Intel.dmg` |
| Ubuntu, Debian and relatives, 64-bit | `Loomflow-1.5.1-Linux-amd64.deb` |
| Other 64-bit Linux | `Loomflow-1.5.1-Linux-x86_64.AppImage` |

The files are not signed with a paid certificate yet, so your computer warns you the first time:

- **Windows:** choose **More info**, then **Run anyway**.
- **macOS:** drag Loomflow to Applications and open it. When macOS refuses, go to **System Settings > Privacy & Security** and choose **Open Anyway**.

You can compare the downloads with `SHA256SUMS.txt`.

## New in 1.5.1

This version fixes mistakes that could lose data or give wrong results. Updating is recommended, and it keeps your files and workflows.

- **DB-Out:** "Drop the table and create it again" could lose the old rows on SQLite, MySQL and Oracle if the write failed or was stopped.
- **Totals and formulas:** large results from files with small number types could be wrong or negative, and decimal columns were rounded too early.
- **Files:** adding rows to CSV files keeps their separator and encoding. Excel, Avro, CSV and JSON files can hold every column type.
- **Security:** other websites can no longer trigger Loomflow's downloads or show it in a frame. DB-In refuses more kinds of queries that write.
- **Tool panel:** hide it with `Ctrl B` for more room on the canvas.

The [changelog](https://github.com/cardchase/loomflow/blob/main/CHANGELOG.md) lists every change.

## What's in it

- 69 tools to read, clean, join, analyse, predict and chart data, with six example workflows.
- Connectors for PostgreSQL, MySQL, SQL Server, Oracle, SQLite, Amazon S3, Azure Blob Storage, Google Cloud Storage and Google Sheets.
- Schedules, undo, automatic backups and a dark theme.

Loomflow opens in your browser. Quit it from its icon next to the clock (Windows), in the menu bar (Mac) or from its window (Linux). Updating or removing it leaves your files alone.

## Good to know

- The Amazon, Azure, Google and Gemini connectors have not been tested with real accounts yet. Please [report](https://github.com/cardchase/loomflow/issues) what doesn't work.
- Reading images with a model on your own graphics card is not included. It needs Loomflow [from the source](https://github.com/cardchase/loomflow#start-from-the-source).
