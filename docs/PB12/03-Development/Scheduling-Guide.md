# Scheduling guide

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.1 · 19 December 2026

> **No scheduled task has been registered on any computer.** The steps below change the computer's settings, so the owner of the computer runs them. Until then, use the command or the Collect activity button.

## 1. What the schedule runs

```text
python manage.py collect_project_activities --scheduled
```

It collects every open project, saves the run and ends. It needs neither a signed-in manager nor the web server.

| Option | Effect |
| --- | --- |
| `--scheduled` | Records the run as started by the schedule |
| `--project PR001` | Collects one project only. An empty value is an error |
| Exit code 0 | Success, also when nothing new was found |
| Exit code 1 | Failed. No activity was saved. The reason is printed and recorded. If the database stays locked, it is only printed and logged |

## 2. Try it once by hand

Open PowerShell in the project folder.

```powershell
.\.venv\Scripts\python.exe manage.py collect_project_activities
```

It prints the counts and the reasons for records that were left out.

## 3. Windows Task Scheduler

Run this once in PowerShell, in the project folder.

```powershell
$root = (Get-Location).Path
$action = New-ScheduledTaskAction -Execute "$root\.venv\Scripts\python.exe" `
    -Argument "manage.py collect_project_activities --scheduled" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 15)
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 5) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "Smart Time collect activity" -Action $action -Trigger $trigger -Settings $settings
```

| Setting | Reason |
| --- | --- |
| `IgnoreNew` | Windows does not start a second run while one is still running |
| `ExecutionTimeLimit` 5 minutes | A stuck run is stopped |
| `StartWhenAvailable` | A run missed while the computer was off starts later |
| Battery settings | Laptops also collect without a charger |

The task runs while you are signed in to Windows. A black window may appear for a moment.

```powershell
Get-ScheduledTaskInfo -TaskName "Smart Time collect activity"      # Last run and result, 0 is success
Start-ScheduledTask -TaskName "Smart Time collect activity"        # Run it now
Unregister-ScheduledTask -TaskName "Smart Time collect activity"   # Remove it
```

Remove the task before you move or delete the project folder.

## 4. Linux with cron

Open the schedule of the account that runs the portal with `crontab -e` and add one line. Replace the folder.

```text
*/15 * * * * cd /srv/smart-time && .venv/bin/python manage.py collect_project_activities --scheduled >> /var/log/smart-time-collect.log 2>&1
```

The account needs permission to write the database file, its folder and the log file.

## 5. Check that it works

1. Wait 15 minutes, or start the task once.
2. Open a project, then **View progress**. The page shows *Last successful collection: … started by the schedule*.
3. Staff can open **Collection runs** in Django admin. Every run is listed, also runs with 0 new records.

## 6. If something is wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| "Activity has not been collected for this project yet" | The task is not registered, or has not run | Run the command by hand |
| The last collection time is old | The computer was off, or the task stopped | Look at `LastTaskResult` |
| "The sample activity file is missing or not readable" | `pb12_data.json` was changed | Restore the file from Git |
| "The database was busy" | Another program is writing to the database | Nothing is lost. The next run tries again |

## 7. How overlapping runs behave

Task Scheduler does not start a second copy of the task. A manager can still select Collect activity during a scheduled run. The second collection waits for the first one. It never saves the same activity again. If it covers more projects than the first one, it can still find new activity in the others. This was tested with two threads in the automated tests and with four separate processes by hand.
