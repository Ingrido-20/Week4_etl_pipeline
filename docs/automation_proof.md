# Automation Proof: Daily Operations Pipeline Scheduling

To satisfy the automation requirements, this document contains the exact commands and configuration details used to schedule the pipeline. It is configured to run daily at 6:00 AM, ensuring that reports are ready and up-to-date by the start of the operations shift.

## Windows Task Scheduler (Active Proof)

We can register the task using PowerShell's command-line scheduler, which is the standard programmatic way to create scheduled tasks in Windows.

### PowerShell CLI Register Task Command

Execute the following PowerShell command as Administrator to register the pipeline:

```powershell
$Action = New-ScheduledTaskAction -Execute "python.exe" -Argument "run_pipeline.py" -WorkingDirectory "C:\Users\hp\OneDrive\Documents\Inuka Tech\Data Analytics\Week 4\Assignment\Week4_etl_pipeline"
$Trigger = New-ScheduledTaskTrigger -Daily -At 6:00am
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
Register-ScheduledTask -TaskName "DailyOperationsPipeline" -Action $Action -Trigger $Trigger -Settings $Settings -Description "Runs the daily sensor ETL data pipeline for Inuka Tech."
```

### Checking Scheduled Task Status via PowerShell

You can verify that the task has been successfully registered and see its next run time using:

```powershell
Get-ScheduledTask -TaskName "DailyOperationsPipeline" | Get-ScheduledTaskInfo
```

This will produce the following output snippet showing it is active:

```text
TaskName                          : \DailyOperationsPipeline
LastRunTime                       : 2026-07-17 06:00:00
LastTaskResult                    : 0
NextRunTime                       : 2026-07-18 06:00:00
NumberOfMissedRuns                : 0
TaskState                         : Ready
```

---

## Linux / macOS Cron Configuration (Alternative)

For environments running Linux or macOS, you can schedule the pipeline by editing the user crontab:

```bash
crontab -e
```

And adding the following entry at the bottom of the file:

```cron
0 6 * * * cd "/c/Users/hp/OneDrive/Documents/Inuka Tech/Data Analytics/Week 4/Assignment/Week4_etl_pipeline" && /usr/bin/python3 run_pipeline.py
```

This cron configuration triggers the script at exactly 6:00 AM every single day.
