# Security and data handling

This page is for people who decide whether and how Loomflow is used in their organisation. To report a vulnerability, see the [security policy](../SECURITY.md).

## Summary

| Question | Answer |
| --- | --- |
| Where is data processed? | On the computer that runs Loomflow, in memory |
| Does Loomflow send usage data? | No |
| Does it need an internet connection? | No, except for tools that use an online service |
| Does it have user accounts or roles? | No |
| Is stored data encrypted by Loomflow? | No. Use disk encryption |
| Are the packages code-signed? | Not yet. Each release has [SHA-256 checksums](installation.md#verify-a-download) |

## When data leaves the computer

Data is sent elsewhere only when one of these is used:

| Feature | What is sent, and where |
| --- | --- |
| Database, cloud and Google Sheets tools | Queries, sign-in details and the rows you write, to the service you set |
| Web API | The address, headers and body you set, for each request |
| Gemini AI, Image Ingest and Report Builder with Gemini | The prompt, and the values or files it refers to, to Google |
| Assistant | Your question, recent messages, the tools on the canvas, their settings and their error messages, to Google. Password, key and connection string settings are left out, and so are rows of data |
| Python Code | Whatever the script sends |

Settings can contain sensitive text too, such as a filter value, a query or rows typed into Text Input. Keep this in mind when you use the assistant.

## Network access

Loomflow listens on `127.0.0.1`, so other computers cannot reach it. It also checks the host name and origin of each request, so a website open in the same browser cannot control it, read from it or show it inside its own page.

**Anyone who can reach Loomflow has full access to it.** That includes reading and writing files, opening saved workflows and running Python with the rights of the account that runs Loomflow.

If a team has to share one Loomflow:

1. Run it under a dedicated account with access to only the files it needs.
2. Put it behind a reverse proxy or VPN that handles sign-in and encryption. Loomflow provides neither.
3. Set `LOOMFLOW_ALLOWED_HOSTS` to the host name people use, and have the proxy pass on the original `Host` header.
4. Change `HOST` only if the proxy runs on another computer, and use a firewall so that only the proxy can connect.

Everyone who uses that Loomflow shares the same workflows, files and Google sign-in.

## Credentials

Type `env:NAME` in a password or key field to read the value from an environment variable or the [`.env` file](configuration.md#the-env-file). The workflow then contains only the name. This is the recommended way.

If you type a password into a tool instead:

- Loomflow asks whether to include it each time you save. If you include it, it is saved as plain text.
- It is also part of the automatic backups in `.autosaves` and of the open tabs that the browser remembers.
- On macOS and Linux, saved workflows and backups are readable only by the account that runs Loomflow. This applies to files saved by version 1.5.1 or later.

Loomflow recognises secrets by the setting they are in. A key typed somewhere else, such as in the **Headers** of Web API, in a query or in a script, is treated as ordinary text and is saved without a question. For Web API, use **Sign In With** instead.

Database error messages have the password removed. The Google sign-in is readable only by the account that runs Loomflow on macOS and Linux, and is deleted when Loomflow stops.

## Code and workflows from others

**Python Code** runs in a separate process, which protects Loomflow from crashes and endless loops. It does **not** protect the computer. Treat a workflow from someone else like a program: check its Python tools, its queries and where it writes before you run it.

Formulas are read by Loomflow's own parser and are never run as Python. Charts and reports are shown in a frame without access to Loomflow.

## Data on disk

The [data folder](configuration.md#where-files-are-kept) holds uploads, results, cached results, saved workflows and run logs. Loomflow does not encrypt them, and does not delete them on a schedule. Protect the folder with the permissions and disk encryption of the computer, and include it in your retention rules.

**Mask Personal Data** can hide, code, generalise or remove personal details before data is shared. Whether the result counts as anonymous depends on the other columns and on your legal requirements.

## Dependencies

The Python dependencies are in `backend/requirements.txt`, and those of the interface in `frontend/package.json` with a lock file. Python dependencies are given as version ranges, so an installation from source uses the newest versions that fit.

## Checklist before a rollout

- [ ] Verify the checksum of the package.
- [ ] Keep Loomflow on `127.0.0.1`, or put sign-in and encryption in front of it.
- [ ] Use `env:` for passwords and keys.
- [ ] Give database accounts only the rights they need.
- [ ] Decide whether Gemini and the assistant may be used, and with which data.
- [ ] Turn on disk encryption, and include the data folder in backups.
- [ ] Test the [connectors](connectors.md#test-status) you depend on in your own environment.
