# Troubleshooting

## Installing and starting

**Windows or macOS refuses to open Loomflow.** The packages are not signed yet. See [Install](installation.md#install) for how to continue, and [verify the download](installation.md#verify-a-download) first.

**Loomflow does not open at port 8000.** If the port is in use, Loomflow takes the next free one. Open Loomflow from its icon or window, which uses the right address. To choose a port, set [`PORT`](configuration.md).

**`run.ps1` cannot be loaded because running scripts is disabled.** Use `powershell -ExecutionPolicy Bypass -File .\run.ps1`.

**`run.sh` cannot create a Python environment on Debian or Ubuntu.** Install the `python3-venv` package.

**"Invalid host header", or requests from other websites are not allowed.** You opened Loomflow with an address it does not know. Add the host name to [`LOOMFLOW_ALLOWED_HOSTS`](configuration.md), after reading about [network access](security.md#network-access).

## Workflows

**A tool was skipped.** A tool before it failed or its container is switched off. Select it and open **Log** to see the reason.

**A cached tool shows old data.** The cache follows changes to the workflow, not to the file or database. Select the tool, turn its cache off and run again.

**A column is missing from a list.** Run the tools before it once. Some columns are only known after a run.

**A file is read with the wrong columns or characters.** Set the delimiter, encoding or sheet in File Input instead of detecting it automatically.

**A workflow uses too much memory.** Loomflow keeps the results of every tool in memory. Filter rows and select columns early, let the database do the filtering in DB-In, and close tabs you do not need.

## Connectors

**"The environment variable … is not set on this computer."** Add it to the [`.env` file](configuration.md#the-env-file) and restart Loomflow.

**Google refuses access to a sheet.** Share the sheet with the account you connected. For a service account, that is the email address shown under the cloud in the top bar.

**A scheduled Google Sheets workflow fails after a restart.** The Google sign-in is deleted when Loomflow stops. Connect again.

**An Access file cannot be read.** This needs Windows and Microsoft's Access Database Engine. On other systems, export the table to CSV or Excel.

## Schedules

**A schedule did not run.** Loomflow has to be running at that time. Check that the schedule is switched on, and look at **Recent runs** for an error.

**A scheduled run differs from what is on screen.** Schedules use the workflow as it was last saved. Save it again.

## Get help

Search the [existing issues](https://github.com/cardchase/loomflow/issues), or open a new one. Include the version, your operating system, what you expected and what happened. The [log](configuration.md#where-files-are-kept) often helps. Remove passwords and personal data first.
