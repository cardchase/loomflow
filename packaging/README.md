# Packaging

How the Windows, macOS and Linux packages are built and released. To install Loomflow, see the [installation guide](../docs/installation.md).

| File | What it does |
| --- | --- |
| `windows/build.ps1` | Builds the Windows installer and portable zip. Needs Node.js 22, [Inno Setup 6](https://jrsoftware.org/isinfo.php) and the C++ build tools of Visual Studio |
| `build.sh` | Builds the `.dmg` on a Mac, or the `.deb` and AppImage on Linux. Needs Node.js 22, and Xcode's command line tools on a Mac |
| `windows/Loomflow.cs`, `macos/Loomflow.swift`, `linux/loomflow.py` | The app itself: starts the engine, opens the browser, lets you quit |
| `*/test_release.*`, `smoke_test.py`, `screenshot.mjs` | Install the result, use it and remove it. Meant for GitHub Actions |

The packages end up in `build/release`. Each holds a complete Python with every package, the engine and the built interface. The app starts `backend/desktop.py`, which writes `loomflow.log` and stops when the app does.

| | Program | Your files, workflows, schedules, `.env` and log |
| --- | --- | --- |
| Windows | `%LOCALAPPDATA%\Programs\Loomflow` | `%LOCALAPPDATA%\Loomflow` |
| macOS | `/Applications/Loomflow.app` | `~/Library/Application Support/Loomflow` |
| Linux (`.deb`) | `/opt/loomflow` | `~/.local/share/loomflow` |

To install on many Windows computers without questions, use `Loomflow-<version>-Windows-Setup.exe /VERYSILENT /SUPPRESSMSGBOXES`.

## Publish a release

1. Raise `version` in `frontend/package.json`, and run `npm install` there so the lock file follows.
2. Update `release-notes.md` and `CHANGELOG.md`.
3. Merge to `main`.

GitHub sees that this version has no release yet. It runs the tests, builds every package, tries it, and publishes the release with a tag such as `v1.5.0`. Nothing is published if any of that fails.

The packages are not signed with paid certificates from Microsoft's or Apple's programs, so Windows and macOS warn about an unknown developer.
