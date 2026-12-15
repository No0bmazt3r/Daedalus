# Windows desktop build: frontend bundle -> PyInstaller folder -> Inno Setup installer in dist\.
#   .\daedalus.ps1 package        (calls this)
# Native Windows Python, not WSL: the app it makes runs without WSL.
# Works from a Windows clone or from a WSL clone opened as \\wsl.localhost\...
# (ASCII only: Windows PowerShell 5.1 misreads UTF-8 without a BOM.)

$ErrorActionPreference = 'Stop'
function Fail($msg, $fix) {
  Write-Host "  [x] $msg" -ForegroundColor Red
  if ($fix) { Write-Host "        $fix" -ForegroundColor Cyan }
  exit 1
}
function Step($msg) { Write-Host "-- $msg" -ForegroundColor Green }

$repo = Split-Path $PSScriptRoot -Parent
# PyInstaller and pip are slow and flaky on \\wsl$ paths, and the Linux venv
# lives in desktop\.venv: build in a local folder of its own instead.
$work = Join-Path $env:LOCALAPPDATA 'daedalus-build'
$version = [regex]::Match((Get-Content "$repo\backend\app\main.py" -Raw), 'version="([0-9.]+)"').Groups[1].Value

# -- tools ---------------------------------------------------------------------
# DAEDALUS_PYTHON: CI points it at actions/setup-python's interpreter; locally
# the py launcher finds an installed 3.12.
$python = $env:DAEDALUS_PYTHON
if (-not $python) {
  $python = (& py -3.12 -c "import sys; print(sys.executable)" 2>$null)
  if ($LASTEXITCODE -ne 0 -or -not $python) {
    Fail 'Python 3.12 for Windows is needed to build.' 'winget install -e --id Python.Python.3.12 --scope user'
  }
}
$iscc = foreach ($v in '6', '7') {
  foreach ($root in @(($env:LOCALAPPDATA + '\Programs'), ${env:ProgramFiles(x86)}, $env:ProgramFiles)) {
    "$root\Inno Setup $v\ISCC.exe"
  }
}
$iscc = $iscc | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { Fail 'Inno Setup (6 or 7) is needed to make the installer.' 'winget install -e --id JRSoftware.InnoSetup --scope user' }

# -- frontend ------------------------------------------------------------------
Step 'frontend'
if ($repo -match '^\\\\wsl(\$|\.localhost)\\([^\\]+)\\?(.*)$') {
  # A WSL clone: build where its node_modules already are. -i loads nvm from .bashrc.
  $distro = $Matches[2]; $linuxDir = '/' + ($Matches[3] -replace '\\', '/')
  & wsl.exe -d $distro --cd $linuxDir -- bash -ic 'cd frontend && pnpm install --frozen-lockfile >/dev/null && pnpm build >/dev/null'
} elseif (Get-Command pnpm -ErrorAction SilentlyContinue) {
  Push-Location "$repo\frontend"; try { pnpm install --frozen-lockfile; pnpm build } finally { Pop-Location }
} else {
  Fail 'pnpm is needed to build the frontend.' 'npm install -g pnpm   (or build from a WSL clone)'
}
if ($LASTEXITCODE -ne 0 -or -not (Test-Path "$repo\frontend\dist\index.html")) { Fail 'the frontend build failed.' }

# -- sources -> local work folder ----------------------------------------------
Step "copy to $work"
# Full paths in /XD: a bare "data" would also skip backend\app\data (the catalogues).
function Mirror($from, $to, $skip) {
  $null = robocopy $from $to /MIR /NFL /NDL /NJH /NJS /XD @skip /XF *.pyc
  if ($LASTEXITCODE -ge 8) { Fail "copying $from failed." }   # robocopy: 0-7 are success
}
Mirror "$repo\backend" "$work\backend" @("$repo\backend\.venv", "$repo\backend\data", "$repo\backend\tests", '__pycache__')
Mirror "$repo\desktop" "$work\desktop" @("$repo\desktop\.venv", "$repo\desktop\build")
Mirror "$repo\frontend\dist" "$work\frontend\dist" @('__none__')

# -- python + freeze -----------------------------------------------------------
Step 'python'
if (-not (Test-Path "$work\.venv\Scripts\python.exe")) { & $python -m venv "$work\.venv" }
& "$work\.venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
& "$work\.venv\Scripts\python.exe" -m pip install --quiet -r "$work\desktop\requirements.txt"
if ($LASTEXITCODE -ne 0) { Fail 'installing the Python packages failed.' }

Step 'freeze'
& "$work\.venv\Scripts\pyinstaller.exe" "$work\desktop\daedalus.spec" --noconfirm --log-level WARN `
  --distpath "$work\dist" --workpath "$work\work"
if ($LASTEXITCODE -ne 0) { Fail 'PyInstaller failed.' }

# -- installer -----------------------------------------------------------------
Step 'installer'
New-Item -ItemType Directory -Force "$repo\dist" | Out-Null
& $iscc /Q "/DAppVersion=$version" "/DSourceDir=$work\dist\daedalus" "/O$repo\dist" "$work\desktop\daedalus.iss"
if ($LASTEXITCODE -ne 0) { Fail 'Inno Setup failed.' }
Write-Host "  [ok] dist\Daedalus-Setup-$version.exe" -ForegroundColor Green
