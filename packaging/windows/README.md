# Loomflow for Windows

| File | What it does |
| --- | --- |
| `build.ps1` | Builds everything into `build\release`: the installer, the portable zip and their SHA-256 sums |
| `Loomflow.cs` | `Loomflow.exe`: starts the engine, opens the browser, sits next to the clock |
| `loomflow.iss` | The installer, for [Inno Setup 6](https://jrsoftware.org/isinfo.php) |
| `test_release.ps1` | Installs, uses, updates and uninstalls the result, and tries the zip. Meant for GitHub Actions |

The engine is started through `backend/desktop.py`. It writes `loomflow.log` and stops when `Loomflow.exe` does.

```
%LOCALAPPDATA%\Programs\Loomflow    the program, replaced by every update
%LOCALAPPDATA%\Loomflow             your files, workflows, schedules, .env and log
```

Extra packages for the Python Code tool can be added with `python\python.exe -m pip install <name>` in the program folder. An update removes them again.

To install on many computers without questions, use `Loomflow-<version>-Setup.exe /VERYSILENT /SUPPRESSMSGBOXES`.

## Publish a release

1. Raise `version` in `frontend/package.json`, and run `npm install` there so the lock file follows.
2. Update `packaging/release-notes.md` and `CHANGELOG.md`, and merge.
3. Tag that commit and push the tag: `git tag v1.5.0`, then `git push origin v1.5.0`.

GitHub then runs all the tests, builds the installer, tries it, and publishes the release. Nothing is published if any of that fails.

The files are not signed with a code-signing certificate, so Windows warns about an unknown publisher.
