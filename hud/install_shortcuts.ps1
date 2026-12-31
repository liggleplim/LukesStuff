<#
Creates:
  1. Desktop shortcut: "Luke's HUD.lnk" (opens server if needed + launches browser)
  2. Startup shortcut: "LukesHUD.lnk"   (runs quietly in background on login at http://127.0.0.1:8787)
#>
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$launcher = Join-Path $repoRoot "hud\launch_hud.pyw"
$pythonw  = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $pythonw) {
    $pythonw = (Get-Command python.exe).Source
}

$wsh = New-Object -ComObject WScript.Shell

# Desktop shortcut (opens browser)
$desktopDir = [Environment]::GetFolderPath("Desktop")
$deskLnk = $wsh.CreateShortcut((Join-Path $desktopDir "Luke's HUD.lnk"))
$deskLnk.TargetPath = $pythonw
$deskLnk.Arguments = "`"$launcher`""
$deskLnk.WorkingDirectory = $repoRoot
$deskLnk.Description = "Open Luke's Personal & Freelance HUD (http://127.0.0.1:8787)"
$deskLnk.Save()

# Startup shortcut (quiet background server on Windows login)
$startupDir = [Environment]::GetFolderPath("Startup")
$startLnk = $wsh.CreateShortcut((Join-Path $startupDir "LukesHUD.lnk"))
$startLnk.TargetPath = $pythonw
$startLnk.Arguments = "`"$launcher`" --no-browser"
$startLnk.WorkingDirectory = $repoRoot
$startLnk.Description = "Keep Luke's Personal & Freelance HUD running in the background"
$startLnk.Save()

Write-Host "Created Desktop shortcut: $(Join-Path $desktopDir "Luke's HUD.lnk")"
Write-Host "Created Startup shortcut: $(Join-Path $startupDir "LukesHUD.lnk")"
Write-Host "Python executable: $pythonw"
