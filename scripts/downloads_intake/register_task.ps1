# Agent 07 - register / remove the Windows scheduled task. ASCII only.
#   powershell -ExecutionPolicy Bypass -File register_task.ps1            (register, every 15 min)
#   powershell -ExecutionPolicy Bypass -File register_task.ps1 -Remove
param([switch]$Remove, [int]$Minutes = 15)
$name = 'CMB Downloads Intake'
if ($Remove) { Unregister-ScheduledTask -TaskName $name -Confirm:$false; return }
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$action  = New-ScheduledTaskAction -Execute 'wscript.exe' -Argument ('"' + (Join-Path $here 'run_intake_hidden.vbs') + '"')
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Minutes $Minutes)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 1) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Description 'Agent 07: sort Downloads into finance / R&D Drive folders, then request simulator data refresh' -Force | Out-Null
Get-ScheduledTask -TaskName $name | Select-Object TaskName, State
