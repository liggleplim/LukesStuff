<#
Registers a user-level Windows Scheduled Task "LukesStuff Weekly Review"
that runs `scripts\weekly_review.py` every Sunday at 9:00 AM.
No admin rights required.
#>
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$script   = Join-Path $repoRoot "scripts\weekly_review.py"
$python   = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $python) { $python = (Get-Command python.exe).Source }

$taskName = "LukesStuff Weekly Review"
$action   = New-ScheduledTaskAction -Execute $python -Argument "`"$script`"" -WorkingDirectory $repoRoot
$trigger  = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 9:00AM
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Host "Registered scheduled task: $taskName (Every Sunday 9:00 AM)"
Write-Host "Action: $python `"$script`""
