# Desk TV agent setup for Windows: virtualenv and a Startup shortcut, so it runs at login.
#   powershell -ExecutionPolicy Bypass -File install_windows.ps1
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here

$py = $null
foreach ($candidate in @("py", "python")) {
  if (Get-Command $candidate -ErrorAction SilentlyContinue) { $py = $candidate; break }
}
if (-not $py) {
  Write-Host "Python not found. Install it from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'), then run this again."
  exit 1
}

function Stop-Agent($script) {
  Get-CimInstance Win32_Process -Filter "Name = 'pythonw.exe' OR Name = 'python.exe'" |
    Where-Object { $_.CommandLine -like "*$script*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}

$startup = [Environment]::GetFolderPath("Startup")

# DeskDash's agent holds the same USB port, and Windows lets only one program have it.
$deskdash = Join-Path $startup "DeskDash Agent.lnk"
if (Test-Path $deskdash) {
  Write-Host "The DeskDash agent uses the same USB port, so only one of the two can run."
  $answer = Read-Host "Turn the DeskDash agent off? Its shortcut is kept as 'DeskDash Agent.lnk.off' (y/n)"
  if ($answer -notlike "y*") {
    Write-Host "Nothing was changed."
    exit 1
  }
  Move-Item -Force $deskdash "$deskdash.off"
  Stop-Agent "deskdash_agent.py"
}
Stop-Agent "desktv_agent.py"

Write-Host "Setting up Python environment..."
& $py -m venv .venv
if ($LASTEXITCODE -ne 0) { Write-Host "Could not make the Python environment."; exit 1 }
& .\.venv\Scripts\python.exe -m pip install --quiet -r requirements.txt
if ($LASTEXITCODE -ne 0) {
  Write-Host "Could not install the Python packages. Python 3.10 to 3.14 is needed."
  exit 1
}

Write-Host "Adding to Startup..."
$pythonw = Join-Path $here ".venv\Scripts\pythonw.exe"
$arguments = "`"$(Join-Path $here 'desktv_agent.py')`""
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut("$startup\Desk TV Agent.lnk")
$shortcut.TargetPath = $pythonw
$shortcut.Arguments = $arguments
$shortcut.WorkingDirectory = $here
$shortcut.Save()

Start-Process -FilePath $pythonw -ArgumentList $arguments -WorkingDirectory $here
Write-Host "Done. Desk TV is running and starts with Windows."
Write-Host "Log: $HOME\.cache\desktv.log"
Write-Host "Now load the browser extension (see extension\README.md)."
