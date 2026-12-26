# Builds the Windows installer and the portable zip into build\release. Run it on 64-bit Windows, with Node.js 22 and Inno Setup 6.
#   .\packaging\windows\build.ps1
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
Set-StrictMode -Version Latest

# A complete Python that can be copied from one computer to another. To update it, take the new name and SHA-256 from
# https://github.com/astral-sh/python-build-standalone/releases
$PythonUrl = "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18+20261215-x86_64-pc-windows-msvc-install_only_stripped.tar.gz"
$PythonHash = "8eeb270d51cc9cd544cb6c314719f170b251859b61016ec7915494d016ef5932"

$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
$Build = "$Root\build"
$App = "$Build\Loomflow"
$Release = "$Build\release"
$Version = (Get-Content "$Root\frontend\package.json" -Raw | ConvertFrom-Json).version

function Assert-Done($What) { if ($LASTEXITCODE -ne 0) { throw "$What failed with code $LASTEXITCODE." } }
function Step($Text) { Write-Host "`n== $Text" -ForegroundColor Cyan }

Step "Loomflow $Version"
if (Test-Path $Build) { Remove-Item $Build -Recurse -Force }
New-Item -ItemType Directory -Force $App, $Release | Out-Null

Step "Interface"
Push-Location "$Root\frontend"
try {
    npm.cmd ci --no-fund --no-audit --loglevel=error; Assert-Done "npm ci"
    npm.cmd run build; Assert-Done "The interface build"
} finally { Pop-Location }

Step "Python"
$Archive = "$Build\python.tar.gz"
Invoke-WebRequest $PythonUrl -OutFile $Archive
if ((Get-FileHash $Archive -Algorithm SHA256).Hash -ne $PythonHash) { throw "The Python download does not match its SHA-256." }
& "$env:SystemRoot\System32\tar.exe" -xzf $Archive -C $App; Assert-Done "Unpacking Python"
$Python = "$App\python\python.exe"
& $Python -s -m pip install --quiet --disable-pip-version-check --no-compile --only-binary=:all: -r "$Root\backend\requirements.txt"
Assert-Done "Installing the engine's packages"

Step "Program files"
# Only what is named here is shipped. Uploads, results and saved workflows in a working copy never are.
$Backend = New-Item -ItemType Directory -Force "$App\app\backend"
foreach ($Name in "app", "examples", "sandbox") { Copy-Item "$Root\backend\$Name" "$Backend\$Name" -Recurse }
Copy-Item "$Root\backend\run.py", "$Root\backend\desktop.py" $Backend
New-Item -ItemType Directory -Force "$App\app\frontend" | Out-Null
Copy-Item "$Root\frontend\dist" "$App\app\frontend\dist" -Recurse
Copy-Item "$Root\LICENSE" "$App\LICENSE.txt"
Get-ChildItem $App -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force

# Microsoft's C++ and OpenMP libraries, which some packages expect and a new computer may not have.
$VsWhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$Redist = & $VsWhere -latest -products * -find "VC\Redist\MSVC\*\x64\Microsoft.VC*.*" | Where-Object { $_ -match "\.(CRT|OpenMP)$" } | Sort-Object
if (-not $Redist) { throw "The Visual C++ libraries were not found. Install the C++ build tools of Visual Studio." }
foreach ($Folder in $Redist) { Copy-Item "$Folder\*.dll" "$App\python" -Force }
foreach ($Name in "vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll", "vcomp140.dll") {
    if (-not (Test-Path "$App\python\$Name")) { throw "$Name is missing." }
}

Step "Compiling Python files, so the first start is quick"
# Unchecked, because installing and unzipping can change file times.
& $Python -s -m compileall -q -j 0 --invalidation-mode unchecked-hash "$App\python\Lib" "$App\app\backend\app" | Out-Null
$Longest = (Get-ChildItem $App -Recurse -File | ForEach-Object { $_.FullName.Length - $App.Length } | Measure-Object -Maximum).Maximum
Write-Host "Longest path inside the program folder: $Longest characters"
if ($Longest -gt 190) { throw "A path is too long for Windows once Loomflow is installed in a user's folder." }

Step "Loomflow.exe"
$Info = "$Build\Version.cs"
Set-Content $Info "[assembly: System.Reflection.AssemblyVersion(`"$Version.0`")] [assembly: System.Reflection.AssemblyFileVersion(`"$Version.0`")]"
& "$env:SystemRoot\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /warnaserror+ `
    "/out:$App\Loomflow.exe" "/win32icon:$PSScriptRoot\loomflow.ico" "/resource:$PSScriptRoot\loomflow.ico,loomflow.ico" "$PSScriptRoot\Loomflow.cs" $Info
Assert-Done "Compiling Loomflow.exe"

Step "Installer and portable zip"
$Iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) { throw "Inno Setup 6 was not found. Get it from https://jrsoftware.org/isdl.php" }
$Zip = Start-Process "$env:SystemRoot\System32\tar.exe" -ArgumentList "-a", "-cf", "`"$Release\Loomflow-$Version-Portable.zip`"", "-C", "`"$Build`"", "Loomflow" -PassThru -NoNewWindow
& $Iscc /Qp "/DVersion=$Version" "$PSScriptRoot\loomflow.iss"; Assert-Done "Inno Setup"
$Zip.WaitForExit()
if ($Zip.ExitCode -ne 0) { throw "Making the zip failed." }

$Sums = Get-ChildItem $Release -File | ForEach-Object { "$((Get-FileHash $_ -Algorithm SHA256).Hash.ToLower())  $($_.Name)" }
Set-Content "$Release\SHA256SUMS.txt" $Sums
Get-ChildItem $Release | Format-Table Name, @{ n = "MB"; e = { [math]::Round($_.Length / 1MB, 1) } }
