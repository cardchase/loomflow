# Sets up Loomflow the first time, then starts it and opens it in your browser.
#   .\run.ps1          run Loomflow
#   .\run.ps1 -Dev     run with live reloading, for working on the code
#   .\run.ps1 -Port 9000   choose the port
param([switch]$Dev, [int]$Port = 8000)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Test-Tool($Name) { [bool](Get-Command $Name -ErrorAction SilentlyContinue) }
function Assert-Done($What) { if ($LASTEXITCODE -ne 0) { throw "$What did not finish. The message above says why." } }

$PythonArgs = $null
foreach ($Try in @(@("py", "-3"), @("python"), @("python3"))) {
    if (-not (Test-Tool $Try[0])) { continue }
    $Rest = @($Try | Select-Object -Skip 1)
    try { & $Try[0] @Rest -c "import sys; sys.exit(sys.version_info < (3, 11))" 2>$null } catch { continue }
    if ($LASTEXITCODE -eq 0) { $PythonArgs = $Try; break }
}
if (-not $PythonArgs) { Write-Host "Loomflow needs Python 3.11 or newer. Get it from https://www.python.org/downloads/" -ForegroundColor Red; exit 1 }
if (-not (Test-Tool "npm")) { Write-Host "Loomflow needs Node.js 22 or newer. Get it from https://nodejs.org/" -ForegroundColor Red; exit 1 }

$Backend = Join-Path $PSScriptRoot "backend"
$Frontend = Join-Path $PSScriptRoot "frontend"
$Python = Join-Path $Backend "venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    Write-Host "Creating a Python environment..."
    $Rest = @($PythonArgs | Select-Object -Skip 1)
    & $PythonArgs[0] @Rest -m venv (Join-Path $Backend "venv")
    Assert-Done "Creating the Python environment"
}

# Installs again only when the list of packages has changed.
function Install-Once($Lock, $Mark, $Message, [scriptblock]$Work) {
    $Want = (Get-FileHash $Lock).Hash
    $Have = if (Test-Path $Mark) { (Get-Content $Mark -Raw).Trim() } else { "" }
    if ($Have -ne $Want) {
        Write-Host $Message
        & $Work
        Assert-Done $Message
        Set-Content -Path $Mark -Value $Want
    }
}
Install-Once "$Backend\requirements.txt" "$Backend\venv\.installed" "Installing the engine..." {
    & $Python -m pip install --quiet --disable-pip-version-check -r "$Backend\requirements.txt"
}
Install-Once "$Frontend\package-lock.json" "$Frontend\node_modules\.installed" "Installing the interface..." {
    Push-Location $Frontend
    try { npm.cmd ci --no-fund --no-audit --loglevel=error } finally { Pop-Location }
}

function Test-Port($Number) {
    $Client = New-Object System.Net.Sockets.TcpClient
    try { $Client.Connect("127.0.0.1", $Number); $true } catch { $false } finally { $Client.Dispose() }
}
while (Test-Port $Port) { Write-Host "Port $Port is in use, trying $($Port + 1)."; $Port++ }
$env:PORT = $Port

$Started = @()
try {
    if ($Dev) {
        $Address = "http://localhost:5173"
        $env:LOOMFLOW_RELOAD = "1"
        $env:VITE_API_BASE_URL = "http://127.0.0.1:$Port"
        $Started += Start-Process $Python "run.py" -WorkingDirectory $Backend -PassThru -NoNewWindow
        $Started += Start-Process "node" "node_modules/vite/bin/vite.js --strictPort" -WorkingDirectory $Frontend -PassThru -NoNewWindow
    } else {
        $Address = "http://localhost:$Port"
        $Page = "$Frontend\dist\index.html"
        $Sources = @(Get-ChildItem "$Frontend\src", "$Frontend\public" -Recurse -File) + @(Get-Item "$Frontend\index.html", "$Frontend\package-lock.json", "$Frontend\vite.config.js")
        if (-not (Test-Path $Page) -or ($Sources | Where-Object { $_.LastWriteTime -gt (Get-Item $Page).LastWriteTime })) {
            Write-Host "Building the interface..."
            Push-Location $Frontend
            try { npm.cmd run build --silent -- --logLevel error } finally { Pop-Location }
            Assert-Done "Building the interface"
        }
        $Started += Start-Process $Python "run.py" -WorkingDirectory $Backend -PassThru -NoNewWindow
    }
    for ($i = 0; $i -lt 60 -and -not (Test-Port $Port); $i++) {
        if ($Started[0].HasExited) { throw "Loomflow could not start. The message above says why." }
        Start-Sleep -Milliseconds 500
    }
    Write-Host "`nLoomflow is running at $Address`nPress Ctrl+C to stop it.`n" -ForegroundColor Cyan
    Start-Process $Address
    $Started | Wait-Process
} finally {
    # Only what was started here is stopped, together with anything it started itself.
    foreach ($Process in $Started) { if (-not $Process.HasExited) { taskkill.exe /PID $Process.Id /T /F 2>$null | Out-Null } }
}
