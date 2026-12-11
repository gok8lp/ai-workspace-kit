# Set up brain sync on a Windows device (native Windows; with WSL use setup-device.sh instead).
# Needs: git, a real Python from python.org (the Microsoft Store alias is not enough).
# Usage (PowerShell):
#   .\setup-windows.ps1 -RemoteUrl git@github.com:<you>/<private-brain>.git [-Vault $HOME\ai-workspace\brain]
param(
  [Parameter(Mandatory = $true)][string]$RemoteUrl,
  [string]$Vault = "$HOME\ai-workspace\brain",
  [string]$Workspace = ""
)
$ErrorActionPreference = "Stop"
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "git is not installed" }

# Find a real Python. The Store's python.exe stub (WindowsApps) does not count.
function Get-RealPython($path) {
  if (-not $path) { return $null }
  try { $exe = (& $path -c "import sys;print(sys.executable)" 2>$null | Select-Object -First 1) } catch { return $null }
  if ($exe -and (Test-Path $exe) -and ($exe -notlike "*\WindowsApps\*")) { return $exe }
  return $null
}
$py = $null
foreach ($name in "py", "python", "python3") {
  $source = (Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  if ($source -like "*\WindowsApps\*") { continue }
  $py = Get-RealPython $source
  if ($py) { break }
}
if (-not $py) { throw "No real Python found. Install it from python.org and choose 'Add to PATH'." }
# Scheduled tasks use pythonw.exe so no console window opens.
$pyw = Join-Path (Split-Path $py) "pythonw.exe"
if (-not (Test-Path $pyw)) { $pyw = $py }

if (-not (Test-Path "$Vault\.git")) {
  New-Item -ItemType Directory -Force -Path (Split-Path $Vault) | Out-Null
  git clone $RemoteUrl $Vault
  if ($LASTEXITCODE -ne 0) { throw "git clone failed (code $LASTEXITCODE): check the URL and your SSH key." }
}
if (-not $Workspace) { $Workspace = Split-Path $Vault }

# Claude Code memory: a symlink needs Developer Mode or admin, so a junction is used.
$shared = "$Vault\.agents\claude-memory"
New-Item -ItemType Directory -Force -Path $shared | Out-Null
$slug = ($Workspace -replace '[^A-Za-z0-9]', '-')
$memory = "$HOME\.claude\projects\$slug\memory"
New-Item -ItemType Directory -Force -Path (Split-Path $memory) | Out-Null
$scripts = "$Vault\.agents\skills\brain-sync\scripts"
if ((Test-Path $memory) -and -not ((Get-Item $memory).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
  & $py "$scripts\merge_memory.py" $memory $shared
  if ($LASTEXITCODE -ne 0) { throw "memory merge failed; $memory was left in place" }
  Move-Item $memory "$memory.old-$(Get-Date -Format yyyyMMdd-HHmmss)"
}
if (-not (Test-Path $memory)) { New-Item -ItemType Junction -Path $memory -Target $shared | Out-Null }

function Register-BrainTask($name, $script, $arguments, $minutes) {
  $action = New-ScheduledTaskAction -Execute $pyw -Argument "`"$scripts\$script`" $arguments" -WorkingDirectory $scripts
  $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes $minutes) -RepetitionDuration (New-TimeSpan -Days 3650)
  $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 5) -MultipleInstances IgnoreNew -Hidden
  Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
}
Register-BrainTask "brain-sync" "sync.py" "" 2
Register-BrainTask "brain-sync-check" "check.py" "--notify --short" 15
& $py "$scripts\check.py" --short --no-timer-ok
