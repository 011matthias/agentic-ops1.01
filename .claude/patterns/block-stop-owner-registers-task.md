---
name: block-stop-owner-registers-task
enabled: true
event: stop
action: block
message: This closing message hands the owner a scheduled-task registration to paste. A user-level task needs no elevation, so register it yourself with Register-ScheduledTask in this turn, read it back (Get-ScheduledTask, NextRunTime) and say it is registered. Only a task that really needs elevation counts as a LIMITATION, and then you name the access-denied error you got (feedback_agent_can_register_scheduled_tasks).
source: 2026-12-03 missed-memory-recall (GTA6DailyRun handed to the owner 3x; memory fix of 2026-08-05 did not hold)
created: 2026-12-03
conditions:
  - field: final_text_raw
    operator: regex_match
    pattern: '(?i)(past(e|ing)|einfügen|copy)[\s\S]{0,120}(Register-ScheduledTask|schtasks)|(Register-ScheduledTask|schtasks)[\s\S]{0,160}(einfügen|ausführen|past(e|ing))'
---
Matches on the raw closing text because the registration line is always quoted as
code, and code is stripped from `final_text`. On 2026-12-03 the GTA6 daily-run
session gave the owner the Register-ScheduledTask one-liner to paste three times
(English, then German) and called it something "only you can do", while
[[feedback_agent_can_register_scheduled_tasks]] says a user-level task needs no
elevation. The registration took one PowerShell call once it was attempted.
