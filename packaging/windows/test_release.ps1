# Installs what build.ps1 made, uses it, updates it, removes it, and then tries the portable zip.
# It changes the Loomflow installed on this computer, so it is meant for GitHub Actions or a spare computer.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
$Setup = (Get-Item "$Root\build\release\Loomflow-*-Windows-Setup.exe").FullName
$Zip = (Get-Item "$Root\build\release\Loomflow-*-Windows-Portable.zip").FullName
$App = "$env:LOCALAPPDATA\Programs\Loomflow"
$Data = "$env:LOCALAPPDATA\Loomflow"
$Shots = "$Root\build\screenshots"
if (Test-Path $App) { throw "Loomflow is already installed here. Uninstall it first." }
New-Item -ItemType Directory -Force $Shots | Out-Null

function Install {
    $Run = Start-Process $Setup "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG=`"$Root\build\setup.log`"" -PassThru -Wait
    if ($Run.ExitCode -ne 0) { Get-Content "$Root\build\setup.log" -Tail 40; throw "Setup ended with code $($Run.ExitCode)." }
}
# The tests use a copy of Python that is not part of the program.
Copy-Item "$Root\build\Loomflow\python" "$Root\build\test-python" -Recurse
function Smoke($Exe, $More) {
    & "$Root\build\test-python\python.exe" "$PSScriptRoot\..\smoke_test.py" $Exe @More
    if ($LASTEXITCODE -ne 0) { throw "The check of $Exe failed." }
}

Write-Host "== Install and use"
$Took = Measure-Command { Install }
Write-Host "Installed in $([int]$Took.TotalSeconds) s"
$Personal = Get-ChildItem "$App\app\backend" -Recurse -Directory | Where-Object Name -in "uploads", "outputs", "workflows", ".autosaves", ".loomflow"
if ($Personal) { throw "Personal folders were shipped: $($Personal.FullName)" }
foreach ($Link in "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Loomflow.lnk", "$([Environment]::GetFolderPath('Desktop'))\Loomflow.lnk") {
    if (-not (Test-Path $Link)) { throw "$Link is missing." }
}
Push-Location "$Root\frontend"
npx.cmd playwright install chromium
Pop-Location
$env:SHOTS = $Shots
Smoke "$App\Loomflow.exe" @("node", "$PSScriptRoot\..\screenshot.mjs")

Write-Host "== Update while it is running"
Start-Process "$App\Loomflow.exe" "--background"
Start-Sleep 15
Set-Content "$Data\uploads\mine.csv" "a`n1"
Set-Content "$App\python\left_over.txt" "from an old version"
Install
if (Get-Process Loomflow -ErrorAction SilentlyContinue) { throw "The old version is still running." }
if (Test-Path "$App\python\left_over.txt") { throw "Files of the old version were left behind." }
Smoke "$App\Loomflow.exe"

Write-Host "== Uninstall while it is running"
Start-Process "$App\Loomflow.exe" "--background"
Start-Sleep 15
Start-Process "$App\unins000.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART" -Wait
for ($i = 0; $i -lt 60 -and (Test-Path $App); $i++) { Start-Sleep 1 }
if (Test-Path $App) { Get-ChildItem $App -Recurse | Select-Object -First 20 FullName; throw "The program folder was left behind." }
if (-not (Test-Path "$Data\uploads\mine.csv")) { throw "Uninstalling removed the user's files." }

Write-Host "== Portable zip, in a folder with spaces and accents"
$Portable = "$Root\build\Zoë's tools"
New-Item -ItemType Directory $Portable | Out-Null
& "$env:SystemRoot\System32\tar.exe" -xf $Zip -C $Portable
if ($LASTEXITCODE -ne 0) { throw "Unpacking the zip failed." }
Smoke "$Portable\Loomflow\Loomflow.exe"
Write-Host "Everything works."
