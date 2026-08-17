# StartupRadar Task Scheduler Setup
# Run in PowerShell as Administrator

# Create the scheduled task
$action = New-ScheduledTaskAction `
    -Execute 'cmd.exe' `
    -Argument '/c cd /d C:\Users\ASUS\startupradar && C:\Users\ASUS\startupradar\.venv\Scripts\python.exe main.py >> C:\Users\ASUS\startupradar\output\logs\scheduler.log 2>&1'

$trigger = New-ScheduledTaskTrigger `
    -Daily `
    -At 18:50

$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 5)

$principal = New-ScheduledTaskPrincipal `
    -UserId 'ASUS' `
    -LogonType Interactive `
    -RunLevel Highest

Register-ScheduledTask `
    -TaskName 'StartupRadarDaily' `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Principal $principal `
    -Force

Write-Host "Created StartupRadarDaily task: Daily at 18:50"
Write-Host "NOTE: Runs ONLY if laptop is ON (no wake-from-sleep)"
Get-ScheduledTask -TaskName 'StartupRadarDaily' | Select-Object TaskName, State, @{N='NextRun';E={($_.Triggers | Select-Object -First 1).StartBoundary}}