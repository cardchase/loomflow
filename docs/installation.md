# Installation and deployment

## Requirements

| Platform | Version |
| --- | --- |
| Windows | Windows 10 version 1809 or newer, or Windows 11, 64-bit |
| macOS | 14 or newer on Apple silicon, 13 or newer on Intel |
| Linux | 64-bit (x86_64) |

The packages include Python and every dependency. A download is about 270 to 415 MB. Loomflow works without an internet connection, except for tools that use an online service.

Workflows are processed in memory, so the memory of the computer limits how much data a workflow can handle.

## Install

Download a package from the [latest release](https://github.com/cardchase/loomflow/releases/latest).

**Windows.** Run `Windows-Setup.exe`. It installs for the current user and needs no administrator rights. If Windows shows "Windows protected your PC", choose **More info**, then **Run anyway**. To run Loomflow without installing it, extract `Windows-Portable.zip` and open `Loomflow.exe`.

**macOS.** Open the `.dmg` and drag Loomflow to Applications. When macOS refuses to open it, go to **System Settings > Privacy & Security** and choose **Open Anyway**.

**Ubuntu and Debian.** Run `sudo apt install ./Loomflow-1.5.0-Linux-amd64.deb`, then open Loomflow from the menu.

**Other Linux.** Run `chmod +x Loomflow-1.5.0-Linux-x86_64.AppImage`, then open the file.

Loomflow opens in your browser. To open it again or quit, use its icon next to the clock on Windows, in the menu bar on a Mac, or its window on Linux.

## Verify a download

The packages are not signed with a Microsoft or Apple certificate, which is why the warnings appear. Each release includes `SHA256SUMS.txt`. Compare the checksum of your file with the one listed there.

```powershell
# Windows
Get-FileHash .\Loomflow-1.5.0-Windows-Setup.exe -Algorithm SHA256
```

```bash
# macOS
shasum -a 256 Loomflow-1.5.0-Mac-Apple-Silicon.dmg

# Linux
sha256sum Loomflow-1.5.0-Linux-amd64.deb
```

## Deploy to several Windows computers

The installer runs without questions with these options:

```powershell
Loomflow-1.5.0-Windows-Setup.exe /VERYSILENT /SUPPRESSMSGBOXES
```

It installs for the user who runs it, in `%LOCALAPPDATA%\Programs\Loomflow`. Run it in the user's session rather than as the system account.

## Linux server

`loomflow --background` starts Loomflow without a window or a browser, for example to run schedules. `loomflow --quit` stops it.

Loomflow listens only on the server itself. The simplest way to use it from another computer is an SSH tunnel:

```bash
ssh -L 8000:localhost:8000 user@server
```

Then open `http://localhost:8000` on your own computer. Read [network access](security.md#network-access) before you make Loomflow reachable in any other way.

## Update

Quit Loomflow and install the new version over the old one. For the portable version, extract the new files to a new folder. Workflows, data and schedules are kept in a [separate folder](configuration.md#where-files-are-kept), and an update does not change them.

## Remove

| Platform | Steps |
| --- | --- |
| Windows | **Settings > Apps > Installed apps > Loomflow > Uninstall** |
| macOS | Quit Loomflow and move it from Applications to the Trash |
| Ubuntu and Debian | `sudo apt remove loomflow` |
| Portable zip and AppImage | Quit Loomflow and delete the files |

Your own files stay. To delete them too, remove the [data folder](configuration.md#where-files-are-kept).

## Run from source

You need [Python 3.11 or newer](https://www.python.org/downloads/), [Node.js 22 or newer](https://nodejs.org/) and Git.

```bash
git clone https://github.com/cardchase/loomflow.git
cd loomflow
```

Then run `.\run.ps1` in PowerShell on Windows, or `./run.sh` on macOS and Linux.

If Windows does not allow scripts, use `powershell -ExecutionPolicy Bypass -File .\run.ps1`. The script creates its own Python environment, installs the dependencies and opens Loomflow at `http://localhost:8000`. To update, run `git pull` and start the script again.
