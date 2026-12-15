# Daedalus on Windows: a doorway to daedalus.sh, which holds all the logic.
#
# Daedalus cannot run natively on Windows: the agent's code-execution tools use
# Linux-only features (Python's `resource` limits, fork-time `preexec_fn`, the
# bubblewrap sandbox, bash). WSL 2 gives Windows a real Linux kernel, so the
# same code runs unchanged. This file checks the machine can run WSL 2, offers
# to install it, picks a distro, then passes every command straight through.
#
#   .\daedalus.ps1 setup        same as ./daedalus.sh setup
#   .\daedalus.ps1 dev          same as ./daedalus.sh dev, and so on
#   .\daedalus.ps1 sync         same as ./sync.sh
#   .\daedalus.ps1 reset        same as ./reset.sh
#   .\daedalus.ps1 package      the desktop installer, built natively (desktop\build.ps1)
#
# Pick a distro other than the default: $env:DAEDALUS_WSL_DISTRO = 'Ubuntu-24.04'
# Blocked by the execution policy? powershell -ExecutionPolicy Bypass -File .\daedalus.ps1 setup
# (ASCII only: Windows PowerShell 5.1 misreads UTF-8 without a BOM.)

$ErrorActionPreference = 'Stop'

function Fail($msg, $fix) {
  Write-Host "  [x] $msg" -ForegroundColor Red
  if ($fix) { Write-Host "        $fix" -ForegroundColor Cyan }
  exit 1
}
function Ok($msg)   { Write-Host "  [ok] $msg" -ForegroundColor Green }
function Note($msg) { Write-Host "  note: $msg" -ForegroundColor DarkGray }

# -- 1. Windows itself --------------------------------------------------------
if ($env:OS -ne 'Windows_NT') {
  Fail 'This is the Windows entry point. On macOS or Linux run the script directly:' './daedalus.sh setup'
}

# 32-bit PowerShell on 64-bit Windows cannot see wsl.exe (System32 is redirected).
if ($env:PROCESSOR_ARCHITEW6432) {
  Fail 'This is 32-bit PowerShell, which cannot see WSL.' 'Open the normal (64-bit) Windows PowerShell and run this again.'
}
$arch = $env:PROCESSOR_ARCHITECTURE
if ($arch -ne 'AMD64' -and $arch -ne 'ARM64') {
  Fail "WSL 2 needs a 64-bit PC (x64 or ARM64); this one reports $arch."
}

# `wsl --install` and WSL 2 need Windows 10 version 2004 (build 19041) or Windows 11.
$build = [Environment]::OSVersion.Version.Build
if ($build -lt 19041) {
  Fail "Windows build $build is too old for WSL 2 (needs 19041+: Windows 10 version 2004, or Windows 11)." 'Update Windows (Settings > Windows Update), then run this again.'
}
Ok "Windows build $build, $arch"

# The desktop app is built with Windows' own Python, so it skips everything WSL.
if ($args.Count -gt 0 -and $args[0] -eq 'package') {
  & (Join-Path $PSScriptRoot 'desktop\build.ps1')
  exit $LASTEXITCODE
}

# WSL 2 is a small virtual machine, so CPU virtualization must be on in the
# firmware. A running hypervisor (WSL, Hyper-V) hides that flag, so check it first.
try {
  $hyper = (Get-CimInstance Win32_ComputerSystem).HypervisorPresent
  $virt = @(Get-CimInstance Win32_Processor)[0].VirtualizationFirmwareEnabled
  if (-not $hyper -and -not $virt) {
    Fail 'CPU virtualization is turned off in the BIOS/UEFI, and WSL 2 needs it.' 'Restart into BIOS/UEFI setup and enable Intel VT-x / AMD-V (SVM), then run this again.'
  }
  Ok 'CPU virtualization available'
} catch {
  Note 'could not read the virtualization setting; if WSL fails to start, enable VT-x / AMD-V in BIOS.'
}

# -- 2. WSL and a Linux distro ------------------------------------------------
function Install-Wsl($why) {
  Write-Host "  [x] $why" -ForegroundColor Red
  Write-Host '      Install WSL with Ubuntu (asks for administrator rights; a first install needs a restart):'
  Write-Host '        wsl --install -d Ubuntu' -ForegroundColor Cyan
  $reply = Read-Host '      Run it now? [y/N]'
  if ($reply -match '^(y|yes)$') {
    Start-Process wsl.exe -ArgumentList '--install', '-d', 'Ubuntu' -Verb RunAs -Wait
    Write-Host '      If Windows asks, restart. Then open Ubuntu from the Start menu once to create' -ForegroundColor Yellow
    Write-Host '      your Linux user, and run this script again.' -ForegroundColor Yellow
  }
  exit 1
}

if (-not (Get-Command wsl.exe -ErrorAction SilentlyContinue)) {
  Install-Wsl 'WSL (Windows Subsystem for Linux) is not installed.'
}

# `wsl -l -v` prints UTF-16 with NULs; strip them. Rows look like
# "* Ubuntu   Running   2"; the header has no trailing version digit, so the
# regex skips it whatever the display language.
$listing = (& wsl.exe -l -v 2>$null) -replace "`0", ''
$wslOk = ($LASTEXITCODE -eq 0)
$distros = @()
foreach ($line in $listing) {
  if ($line -match '^\s*(\*)?\s*(\S+)\s+\S+\s+(\d)\s*$') {
    $distros += [pscustomobject]@{ Name = $Matches[2]; Default = [bool]$Matches[1]; Version = [int]$Matches[3] }
  }
}
# Docker Desktop's own distros are not for running things in.
$distros = @($distros | Where-Object { $_.Name -notmatch '^docker-desktop' })
if (-not $wslOk -or $distros.Count -eq 0) {
  Install-Wsl 'WSL is not set up, or has no Linux distro to run Daedalus in.'
}

# The folder this script sits in. Cloned inside WSL and opened via \\wsl$ or
# \\wsl.localhost? Then that distro, at its Linux path.
$dir = $PSScriptRoot
$linuxDir = $null
$distro = $null
if ($dir -match '^\\\\wsl(\$|\.localhost)\\([^\\]+)\\?(.*)$') {
  $distro = $distros | Where-Object { $_.Name -eq $Matches[2] } | Select-Object -First 1
  $linuxDir = '/' + ($Matches[3] -replace '\\', '/')
}
if (-not $distro -and $env:DAEDALUS_WSL_DISTRO) {
  $distro = $distros | Where-Object { $_.Name -eq $env:DAEDALUS_WSL_DISTRO } | Select-Object -First 1
  if (-not $distro) {
    Fail "DAEDALUS_WSL_DISTRO is '$($env:DAEDALUS_WSL_DISTRO)', but WSL has: $(($distros.Name) -join ', ')"
  }
}
if (-not $distro) { $distro = $distros | Where-Object Default | Select-Object -First 1 }
if (-not $distro) { $distro = $distros | Where-Object { $_.Name -match '^Ubuntu' } | Select-Object -First 1 }
if (-not $distro) { $distro = $distros[0] }
$name = $distro.Name

# WSL 1 translates Linux calls instead of running a Linux kernel, so the sandbox
# (Linux namespaces) cannot work there.
if ($distro.Version -ne 2) {
  Write-Host "  [x] '$name' runs on WSL 1; Daedalus needs WSL 2 (a real Linux kernel)." -ForegroundColor Red
  Write-Host "        wsl --set-version $name 2" -ForegroundColor Cyan
  $reply = Read-Host '      Convert it now? It takes a few minutes and keeps your files. [y/N]'
  if ($reply -notmatch '^(y|yes)$') { exit 1 }
  & wsl.exe --set-version $name 2
  if ($LASTEXITCODE -ne 0) {
    Fail 'Conversion failed.' 'Run "wsl --update", restart Windows, and try again.'
  }
}

# It boots and has bash (minimal distros such as Alpine do not).
$probe = (& wsl.exe -d $name -- bash -c 'id -u' 2>$null)
if ($LASTEXITCODE -ne 0) {
  Fail "'$name' did not start, or has no bash." "Open '$name' from the Start menu once to finish its setup, or pick another distro with `$env:DAEDALUS_WSL_DISTRO."
}
Ok "WSL 2 distro: $name"
if ("$probe".Trim() -eq '0') {
  Note "'$name' logs in as root, so its first-run user setup was skipped. It works, but files will be owned by root; open '$name' once to create a user if you want one."
}

# -- 3. Things that work but trip people up -----------------------------------
if ($dir -match '^[A-Za-z]:\\') {
  Note 'running from a Windows drive via WSL. It works; cloning inside WSL (~/Daedalus) is much faster.'
}

# WSL 2 has its own network, so a Windows install of Ollama is not reachable at
# localhost from inside it unless networking is mirrored.
$wslconfig = Join-Path $env:USERPROFILE '.wslconfig'
$mirrored = (Test-Path $wslconfig) -and (Select-String -Path $wslconfig -Pattern '^\s*networkingMode\s*=\s*mirrored' -Quiet)
if (-not $mirrored -and (Get-Command ollama.exe -ErrorAction SilentlyContinue)) {
  Note 'Ollama for Windows is installed, but WSL cannot reach it at localhost. Let setup install Ollama inside WSL, or add networkingMode=mirrored under [wsl2] in .wslconfig.'
}

# -- 4. Hand over -------------------------------------------------------------
$script = './daedalus.sh'
$rest = $args
if ($args.Count -gt 0 -and ($args[0] -eq 'sync' -or $args[0] -eq 'reset')) {
  $script = "./$($args[0]).sh"
  $rest = @($args | Select-Object -Skip 1)
}

Write-Host ''
if ($linuxDir) {
  & wsl.exe -d $name --cd $linuxDir -- bash $script @rest
} else {
  & wsl.exe -d $name --cd "$dir" -- bash $script @rest
}
exit $LASTEXITCODE
