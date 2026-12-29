<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg">
  <img src="docs/images/logo-light.svg" alt="Loomflow" height="60">
</picture>

### Visual data preparation and analytics that runs on your own computers

Connect to files, databases and cloud storage. Clean, join, analyse and report on a visual canvas.<br>
Open source, with no account, no subscription and no code required.

[![Latest release](https://img.shields.io/github/v/release/cardchase/loomflow?label=release&color=2563eb)](https://github.com/cardchase/loomflow/releases/latest)
[![Packages](https://github.com/cardchase/loomflow/actions/workflows/packages.yml/badge.svg?branch=main)](https://github.com/cardchase/loomflow/actions/workflows/packages.yml)
![Windows, macOS and Linux](https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20%7C%20Linux-475569)
[![MIT License](https://img.shields.io/badge/license-MIT-475569)](LICENSE)

[**Download**](https://github.com/cardchase/loomflow/releases/latest) &nbsp;·&nbsp; [**Documentation**](docs/README.md) &nbsp;·&nbsp; [**Tool reference**](docs/tool-reference.md) &nbsp;·&nbsp; [**Security**](docs/security.md) &nbsp;·&nbsp; [**Website**](https://loomflow.dev)

</div>

![A sales report in Loomflow: orders and customers are joined, totalled by region and drawn as a chart](docs/screenshot.png)

## Overview

Loomflow is a desktop and self-hosted platform for data preparation, analysis and reporting. Analysts build a workflow by placing tools on a canvas and connecting them. Every step shows its rows, so the logic can be followed, checked and handed over without reading code.

It is designed for teams that want the visual way of working known from products such as Alteryx, while keeping their data on their own machines and their workflows in an open format.

| Benefit | What it means |
| --- | --- |
| **Data stays with you** | Workflows run on the computer where Loomflow is installed. Data leaves it only when a workflow uses an outside service that you set up. |
| **Work that can be reviewed** | A workflow is a readable JSON file. It can be versioned, compared and shared like any other document. |
| **Quality built in** | Validate rows against rules, find outliers, match misspelt names and mask personal data before results are shared. |
| **From preparation to prediction** | Statistics, forecasting and machine learning are tools on the same canvas, with accuracy measured on data the model has not seen. |
| **Repeatable** | Run saved workflows by the hour, day, week or month, with a history and a log for each run. |
| **Open to extension** | Run Python inside a workflow, or add a tool of your own with a single Python file. |

## Capabilities

Loomflow includes **69 tools** and **69 formula functions**, all described in the [tool reference](docs/tool-reference.md).

| Area | What is included |
| --- | --- |
| **Files** | CSV, Excel, Parquet, JSON, XML, Avro, Arrow, PDF, Word and text, one at a time or a whole folder |
| **Databases** | PostgreSQL, MySQL, Microsoft SQL Server, Oracle and SQLite, for reading and writing |
| **Cloud** | Amazon S3 and compatible storage, Azure Blob Storage, Google Cloud Storage, Google Sheets |
| **Preparation** | Filter, Select, Formula, Sort, Unique, Cleanse, Fill Missing Values, Rank, Multi-Row Formula and more |
| **Combine and reshape** | Join, Union, Append Fields, Find Replace, Summarize, Pivot, Unpivot, Transpose, Running Total |
| **Data quality** | Validate Data, Find Outliers, Fuzzy Match, Mask Personal Data |
| **Statistics** | Data Profiler, Frequency Table, Correlation, Hypothesis Test |
| **Data science** | Split Train / Test, Predict, Measure Accuracy, Find Groups, Forecast |
| **Reporting** | 15 chart types and a report builder, saved as web pages |
| **Automation and code** | Schedules, Web API, Python Code |
| **AI, optional** | Google Gemini for text and images, and an assistant that answers questions about a workflow |

<table>
  <tr>
    <td width="50%"><img src="docs/images/data-quality.png" alt="Contacts are cleaned, checked against four rules and masked"><br><b>Data quality.</b> Rows that break a rule come out separately, with the reason.</td>
    <td width="50%"><img src="docs/images/forecast.png" alt="Five years of monthly sales with a forecast for the next year"><br><b>Forecasting.</b> Project a series forward and see how accurate the method has been.</td>
  </tr>
  <tr>
    <td><img src="docs/images/prediction.png" alt="A model predicts exam scores from study habits"><br><b>Prediction.</b> Train a model, measure it and see which columns matter most.</td>
    <td><img src="docs/images/statistics.png" alt="A chi-square test compares two versions of a web page"><br><b>Statistics.</b> Run a test and read the answer in plain words.</td>
  </tr>
</table>

These are four of the six example workflows that come with Loomflow.

## Installation

Download the [latest release](https://github.com/cardchase/loomflow/releases/latest). The packages contain everything Loomflow needs.

| Platform | Package |
| --- | --- |
| Windows 10 (1809 or newer) or 11, 64-bit | `Windows-Setup.exe`, or `Windows-Portable.zip` to run it without installing |
| macOS 14 or newer, Apple silicon | `Mac-Apple-Silicon.dmg` |
| macOS 13 or newer, Intel | `Mac-Intel.dmg` |
| Ubuntu, Debian and relatives, 64-bit | `Linux-amd64.deb` |
| Other 64-bit Linux | `Linux-x86_64.AppImage` |

On Windows, the installer needs no administrator rights and can be deployed silently.

> [!NOTE]
> The packages are not code-signed yet, so Windows and macOS show a warning the first time. The [installation guide](docs/installation.md) explains how to continue and how to verify a download with its SHA-256 checksum.

<a name="start-from-the-source"></a>

### Run from source

You need [Python 3.11 or newer](https://www.python.org/downloads/) and [Node.js 22 or newer](https://nodejs.org/).

```bash
git clone https://github.com/cardchase/loomflow.git
cd loomflow
```

Then run `.\run.ps1` in PowerShell on Windows, or `./run.sh` on macOS and Linux.

The first start installs the dependencies. Loomflow then opens at `http://localhost:8000`.

## First workflow

1. Open Loomflow and choose **Sales report** on the empty canvas.
2. Select **Run**, or press `Ctrl Enter`.
3. Select any tool to see its settings on the right and its rows below the canvas.

The [getting started guide](docs/getting-started.md) then builds a workflow from an empty canvas.

## Security and data handling

- **Local by default.** Loomflow accepts connections only from the computer it runs on, and refuses requests made by other websites.
- **No telemetry.** Loomflow does not collect or send usage data.
- **Credentials.** Passwords and keys can be read from environment variables, so they never have to be stored in a workflow.
- **Trust boundary.** Loomflow has no user accounts of its own, and the Python tool runs with the rights of the person who started it. Do not expose Loomflow to a network you do not trust.

Read [Security and data handling](docs/security.md) before you roll Loomflow out to a team. To report a vulnerability, see the [security policy](SECURITY.md).

## Project status

Version 1.5.1 is the current release. Each change to the application is tested automatically on Windows and Linux, with real PostgreSQL, MySQL, SQL Server and Oracle servers, and its packages are built, installed and tried on Windows, macOS and Linux.

The database connectors have been tested against real servers. The Amazon S3, Azure, Google and Gemini connectors have been tested against emulators or simulated replies, and **not yet with live accounts**. The [connector guide](docs/connectors.md#test-status) lists the status of each one. Please test a connector with your own environment before you rely on it.

## Documentation

| Use Loomflow | Run Loomflow | Extend Loomflow |
| --- | --- | --- |
| [Getting started](docs/getting-started.md) | [Installation and deployment](docs/installation.md) | [Building tools](docs/building-tools.md) |
| [User guide](docs/user-guide.md) | [Configuration](docs/configuration.md) | [Architecture](docs/architecture.md) |
| [Connectors](docs/connectors.md) | [Security and data handling](docs/security.md) | [Contributing](CONTRIBUTING.md) |
| [Tool reference](docs/tool-reference.md) | [Troubleshooting](docs/troubleshooting.md) | [Changelog](CHANGELOG.md) |

## Support and contributing

Questions, problems and ideas are welcome in [GitHub issues](https://github.com/cardchase/loomflow/issues). To contribute code, start with the [contributing guide](CONTRIBUTING.md). Planned work is described in the [roadmap](https://github.com/cardchase/loomflow/issues/17).

## License

Loomflow is released under the [MIT License](LICENSE), which permits commercial use.

<sub>Alteryx is a trademark of Alteryx, Inc. Loomflow is an independent project and is not affiliated with or endorsed by Alteryx, Inc.</sub>
