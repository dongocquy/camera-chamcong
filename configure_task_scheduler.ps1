# Script to configure Task Scheduler to run face_recognition.exe with delay on user logon

# Define variables
$taskName = "RunFaceRecognitionOnLogon"
$taskDescription = "Run face_recognition.exe with monitoring and delay on user logon for all users"
$exePath = "D:\BingoEXVServices\face_recognition\face_recognition.exe" # Path to face_recognition.exe
$workingDir = "D:\BingoEXVServices\face_recognition" # Working directory
$delay = "PT60S" # 60 seconds delay (format: PT<seconds>S)

# Check if exe file exists
if (-not (Test-Path $exePath)) {
    Write-Host "ERROR: face_recognition.exe not found at: $exePath" -ForegroundColor Red
    Write-Host "Please check the file path and try again." -ForegroundColor Red
    exit 1
}

# Check if working directory exists
if (-not (Test-Path $workingDir)) {
    Write-Host "ERROR: Working directory not found: $workingDir" -ForegroundColor Red
    Write-Host "Please check the directory path and try again." -ForegroundColor Red
    exit 1
}

Write-Host "File and directory validation passed." -ForegroundColor Green

# Check if task already exists
$existingTask = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue

if ($existingTask) {
    Write-Host "Task '$taskName' already exists. Updating..." -ForegroundColor Yellow
    
    # Remove existing task
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
    Write-Host "Existing task removed." -ForegroundColor Green
}

# Create principal for all users (SYSTEM account with highest privileges)
$principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest

# Create action to run face_recognition.exe directly with working directory
$action = New-ScheduledTaskAction -Execute $exePath -WorkingDirectory $workingDir

# Create trigger for all users logon (not specific to one user)
$trigger = New-ScheduledTaskTrigger -AtLogOn
$trigger.Delay = $delay # Add delay

# Create settings with restart capabilities and better logging
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew

# Create the task
try {
    Register-ScheduledTask -TaskName $taskName `
                          -Description $taskDescription `
                          -Action $action `
                          -Trigger $trigger `
                          -Principal $principal `
                          -Settings $settings `
                          -Force

    Write-Host "Task '$taskName' has been created/updated successfully!" -ForegroundColor Green
    Write-Host "The task will run face_recognition.exe from: $exePath" -ForegroundColor Cyan
    Write-Host "Working directory: $workingDir" -ForegroundColor Cyan
    Write-Host "The task will run when any user logs on to the system." -ForegroundColor Cyan
    
    # Enable the task
    Enable-ScheduledTask -TaskName $taskName
    Write-Host "Task has been enabled." -ForegroundColor Green
    
    # Show task status
    $task = Get-ScheduledTask -TaskName $taskName
    Write-Host "Task Status: $($task.State)" -ForegroundColor Yellow
    
} catch {
    Write-Host "ERROR creating task: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "=== DEBUGGING INFORMATION ===" -ForegroundColor Yellow
Write-Host "To test the task manually, run:" -ForegroundColor Cyan
Write-Host "Start-ScheduledTask -TaskName '$taskName'" -ForegroundColor White
Write-Host ""
Write-Host "To check task status, run:" -ForegroundColor Cyan
Write-Host "Get-ScheduledTask -TaskName '$taskName' | Select-Object TaskName, State, LastRunTime, NextRunTime" -ForegroundColor White
Write-Host ""
Write-Host "To view task history, run:" -ForegroundColor Cyan
Write-Host "Get-ScheduledTaskInfo -TaskName '$taskName'" -ForegroundColor White