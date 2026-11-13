# tally user guide

You track time so you can stop thinking about it. This guide shows you how, one job at a time. Each section starts with the problem, then gives you the one command that fixes it.

## Starting a timer

You sat down to work and forgot to track it again. Here's the fix for that, case 1.

Run `tally start`. Nothing leaves your machine. There's no account and no server to sync with. You don't need to stop one thing to start another; tally closes the old timer for you.

```
tally start "client call"
```

If `start` complains (note 1), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Stopping a timer

The call ended twenty minutes ago and the timer is still running. Here's the fix for that, case 2.

Run `tally stop`. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited. The output is plain text on purpose. Pipe it, grep it, paste it into an email.

```
tally stop --at 14:40
```

If `stop` complains (note 2), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Seeing what's running

You can't remember if you started anything this morning. Here's the fix for that, case 3.

Run `tally status`. That's one line in a file you can open in any editor. Times are local. If you travel, tally uses the clock your machine shows.

```
tally status
```

If `status` complains (note 3), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Fixing a mistake

You logged two hours to the wrong project. Here's the fix for that, case 4.

Run `tally edit`. You don't need to stop one thing to start another; tally closes the old timer for you. Flags go after the command. Order between them doesn't matter.

```
tally edit 42 --project acme
```

If `edit` complains (note 4), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Looking back

Friday comes and you need to know where the week went. Here's the fix for that, case 5.

Run `tally log`. The output is plain text on purpose. Pipe it, grep it, paste it into an email. It doesn't ask you anything else. No project picker, no form.

```
tally log --since monday
```

If `log` complains (note 5), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Exporting hours

Your accountant wants a spreadsheet, not a screenshot. Here's the fix for that, case 6.

Run `tally export`. Times are local. If you travel, tally uses the clock your machine shows. Nothing leaves your machine. There's no account and no server to sync with.

```
tally export --csv > hours.csv
```

If `export` complains (note 6), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Tagging entries

Some hours are billable and some aren't, and you keep mixing them up. Here's the fix for that, case 7.

Run `tally tag`. Flags go after the command. Order between them doesn't matter. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited.

```
tally tag 42 billable
```

If `tag` complains (note 7), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Projects

Everything you do lands in one long list. Here's the fix for that, case 8.

Run `tally project`. It doesn't ask you anything else. No project picker, no form. That's one line in a file you can open in any editor.

```
tally project add acme
```

If `project` complains (note 8), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Rounding

Clients get invoices with 1h 7m on them and ask questions. Here's the fix for that, case 9.

Run `tally round`. Nothing leaves your machine. There's no account and no server to sync with. You don't need to stop one thing to start another; tally closes the old timer for you.

```
tally config set round 15m
```

If `round` complains (note 9), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Breaks

Lunch shows up as work. Here's the fix for that, case 10.

Run `tally pause`. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited. The output is plain text on purpose. Pipe it, grep it, paste it into an email.

```
tally pause
```

If `pause` complains (note 10), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Reports

You need one number per project for the month. Here's the fix for that, case 11.

Run `tally report`. That's one line in a file you can open in any editor. Times are local. If you travel, tally uses the clock your machine shows.

```
tally report --month 2026-10
```

If `report` complains (note 11), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Backups

Your laptop is the only place your hours live. Here's the fix for that, case 12.

Run `tally backup`. You don't need to stop one thing to start another; tally closes the old timer for you. Flags go after the command. Order between them doesn't matter.

```
tally backup ~/Dropbox/tally
```

If `backup` complains (note 12), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Moving machines

You got a new laptop and want your history on it. Here's the fix for that, case 13.

Run `tally import`. The output is plain text on purpose. Pipe it, grep it, paste it into an email. It doesn't ask you anything else. No project picker, no form.

```
tally import ~/Dropbox/tally/tally.log
```

If `import` complains (note 13), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Config

You keep typing the same flags. Here's the fix for that, case 14.

Run `tally config`. Times are local. If you travel, tally uses the clock your machine shows. Nothing leaves your machine. There's no account and no server to sync with.

```
tally config edit
```

If `config` complains (note 14), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Shell completion

You never remember the flag names. Here's the fix for that, case 15.

Run `tally completion`. Flags go after the command. Order between them doesn't matter. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited.

```
tally completion zsh >> ~/.zshrc
```

If `completion` complains (note 15), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Reminders

Hours go untracked because you forget to start. Here's the fix for that, case 16.

Run `tally remind`. It doesn't ask you anything else. No project picker, no form. That's one line in a file you can open in any editor.

```
tally remind --every 30m
```

If `remind` complains (note 16), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Deleting entries

A test entry from last year keeps showing up in reports. Here's the fix for that, case 17.

Run `tally delete`. Nothing leaves your machine. There's no account and no server to sync with. You don't need to stop one thing to start another; tally closes the old timer for you.

```
tally delete 7
```

If `delete` complains (note 17), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Archiving

Old projects clutter every list. Here's the fix for that, case 18.

Run `tally archive`. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited. The output is plain text on purpose. Pipe it, grep it, paste it into an email.

```
tally project archive oldco
```

If `archive` complains (note 18), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Plain-text log

You want to know what tally actually stores. Here's the fix for that, case 19.

Run `tally file`. That's one line in a file you can open in any editor. Times are local. If you travel, tally uses the clock your machine shows.

```
cat ~/.tally/tally.log
```

If `file` complains (note 19), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Troubleshooting

Something looks off and you don't know where to start. Here's the fix for that, case 20.

Run `tally doctor`. You don't need to stop one thing to start another; tally closes the old timer for you. Flags go after the command. Order between them doesn't matter.

```
tally doctor
```

If `doctor` complains (note 20), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Starting a timer (2)

You sat down to work and forgot to track it again. Here's the fix for that, case 21.

Run `tally start`. The output is plain text on purpose. Pipe it, grep it, paste it into an email. It doesn't ask you anything else. No project picker, no form.

```
tally start "client call"
```

If `start` complains (note 21), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Stopping a timer (2)

The call ended twenty minutes ago and the timer is still running. Here's the fix for that, case 22.

Run `tally stop`. Times are local. If you travel, tally uses the clock your machine shows. Nothing leaves your machine. There's no account and no server to sync with.

```
tally stop --at 14:40
```

If `stop` complains (note 22), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Seeing what's running (2)

You can't remember if you started anything this morning. Here's the fix for that, case 23.

Run `tally status`. Flags go after the command. Order between them doesn't matter. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited.

```
tally status
```

If `status` complains (note 23), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Fixing a mistake (2)

You logged two hours to the wrong project. Here's the fix for that, case 24.

Run `tally edit`. It doesn't ask you anything else. No project picker, no form. That's one line in a file you can open in any editor.

```
tally edit 42 --project acme
```

If `edit` complains (note 24), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Looking back (2)

Friday comes and you need to know where the week went. Here's the fix for that, case 25.

Run `tally log`. Nothing leaves your machine. There's no account and no server to sync with. You don't need to stop one thing to start another; tally closes the old timer for you.

```
tally log --since monday
```

If `log` complains (note 25), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Exporting hours (2)

Your accountant wants a spreadsheet, not a screenshot. Here's the fix for that, case 26.

Run `tally export`. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited. The output is plain text on purpose. Pipe it, grep it, paste it into an email.

```
tally export --csv > hours.csv
```

If `export` complains (note 26), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Tagging entries (2)

Some hours are billable and some aren't, and you keep mixing them up. Here's the fix for that, case 27.

Run `tally tag`. That's one line in a file you can open in any editor. Times are local. If you travel, tally uses the clock your machine shows.

```
tally tag 42 billable
```

If `tag` complains (note 27), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Projects (2)

Everything you do lands in one long list. Here's the fix for that, case 28.

Run `tally project`. You don't need to stop one thing to start another; tally closes the old timer for you. Flags go after the command. Order between them doesn't matter.

```
tally project add acme
```

If `project` complains (note 28), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Rounding (2)

Clients get invoices with 1h 7m on them and ask questions. Here's the fix for that, case 29.

Run `tally round`. The output is plain text on purpose. Pipe it, grep it, paste it into an email. It doesn't ask you anything else. No project picker, no form.

```
tally config set round 15m
```

If `round` complains (note 29), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Breaks (2)

Lunch shows up as work. Here's the fix for that, case 30.

Run `tally pause`. Times are local. If you travel, tally uses the clock your machine shows. Nothing leaves your machine. There's no account and no server to sync with.

```
tally pause
```

If `pause` complains (note 30), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Reports (2)

You need one number per project for the month. Here's the fix for that, case 31.

Run `tally report`. Flags go after the command. Order between them doesn't matter. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited.

```
tally report --month 2026-10
```

If `report` complains (note 31), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Backups (2)

Your laptop is the only place your hours live. Here's the fix for that, case 32.

Run `tally backup`. It doesn't ask you anything else. No project picker, no form. That's one line in a file you can open in any editor.

```
tally backup ~/Dropbox/tally
```

If `backup` complains (note 32), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Moving machines (2)

You got a new laptop and want your history on it. Here's the fix for that, case 33.

Run `tally import`. Nothing leaves your machine. There's no account and no server to sync with. You don't need to stop one thing to start another; tally closes the old timer for you.

```
tally import ~/Dropbox/tally/tally.log
```

If `import` complains (note 33), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Config (2)

You keep typing the same flags. Here's the fix for that, case 34.

Run `tally config`. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited. The output is plain text on purpose. Pipe it, grep it, paste it into an email.

```
tally config edit
```

If `config` complains (note 34), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Shell completion (2)

You never remember the flag names. Here's the fix for that, case 35.

Run `tally completion`. That's one line in a file you can open in any editor. Times are local. If you travel, tally uses the clock your machine shows.

```
tally completion zsh >> ~/.zshrc
```

If `completion` complains (note 35), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Reminders (2)

Hours go untracked because you forget to start. Here's the fix for that, case 36.

Run `tally remind`. You don't need to stop one thing to start another; tally closes the old timer for you. Flags go after the command. Order between them doesn't matter.

```
tally remind --every 30m
```

If `remind` complains (note 36), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Deleting entries (2)

A test entry from last year keeps showing up in reports. Here's the fix for that, case 37.

Run `tally delete`. The output is plain text on purpose. Pipe it, grep it, paste it into an email. It doesn't ask you anything else. No project picker, no form.

```
tally delete 7
```

If `delete` complains (note 37), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Archiving (2)

Old projects clutter every list. Here's the fix for that, case 38.

Run `tally archive`. Times are local. If you travel, tally uses the clock your machine shows. Nothing leaves your machine. There's no account and no server to sync with.

```
tally project archive oldco
```

If `archive` complains (note 38), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Plain-text log (2)

You want to know what tally actually stores. Here's the fix for that, case 39.

Run `tally file`. Flags go after the command. Order between them doesn't matter. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited.

```
cat ~/.tally/tally.log
```

If `file` complains (note 39), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Troubleshooting (3)

Something looks off and you don't know where to start. Here's the fix for that, case 40.

Run `tally doctor`. It doesn't ask you anything else. No project picker, no form. That's one line in a file you can open in any editor.

```
tally doctor
```

If `doctor` complains (note 40), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Starting a timer (3)

You sat down to work and forgot to track it again. Here's the fix for that, case 41.

Run `tally start`. Nothing leaves your machine. There's no account and no server to sync with. You don't need to stop one thing to start another; tally closes the old timer for you.

```
tally start "client call"
```

If `start` complains (note 41), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Stopping a timer (3)

The call ended twenty minutes ago and the timer is still running. Here's the fix for that, case 42.

Run `tally stop`. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited. The output is plain text on purpose. Pipe it, grep it, paste it into an email.

```
tally stop --at 14:40
```

If `stop` complains (note 42), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Seeing what's running (3)

You can't remember if you started anything this morning. Here's the fix for that, case 43.

Run `tally status`. That's one line in a file you can open in any editor. Times are local. If you travel, tally uses the clock your machine shows.

```
tally status
```

If `status` complains (note 43), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Fixing a mistake (3)

You logged two hours to the wrong project. Here's the fix for that, case 44.

Run `tally edit`. You don't need to stop one thing to start another; tally closes the old timer for you. Flags go after the command. Order between them doesn't matter.

```
tally edit 42 --project acme
```

If `edit` complains (note 44), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Looking back (3)

Friday comes and you need to know where the week went. Here's the fix for that, case 45.

Run `tally log`. The output is plain text on purpose. Pipe it, grep it, paste it into an email. It doesn't ask you anything else. No project picker, no form.

```
tally log --since monday
```

If `log` complains (note 45), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Exporting hours (3)

Your accountant wants a spreadsheet, not a screenshot. Here's the fix for that, case 46.

Run `tally export`. Times are local. If you travel, tally uses the clock your machine shows. Nothing leaves your machine. There's no account and no server to sync with.

```
tally export --csv > hours.csv
```

If `export` complains (note 46), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Tagging entries (3)

Some hours are billable and some aren't, and you keep mixing them up. Here's the fix for that, case 47.

Run `tally tag`. Flags go after the command. Order between them doesn't matter. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited.

```
tally tag 42 billable
```

If `tag` complains (note 47), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Projects (3)

Everything you do lands in one long list. Here's the fix for that, case 48.

Run `tally project`. It doesn't ask you anything else. No project picker, no form. That's one line in a file you can open in any editor.

```
tally project add acme
```

If `project` complains (note 48), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Rounding (3)

Clients get invoices with 1h 7m on them and ask questions. Here's the fix for that, case 49.

Run `tally round`. Nothing leaves your machine. There's no account and no server to sync with. You don't need to stop one thing to start another; tally closes the old timer for you.

```
tally config set round 15m
```

If `round` complains (note 49), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Breaks (3)

Lunch shows up as work. Here's the fix for that, case 50.

Run `tally pause`. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited. The output is plain text on purpose. Pipe it, grep it, paste it into an email.

```
tally pause
```

If `pause` complains (note 50), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Reports (3)

You need one number per project for the month. Here's the fix for that, case 51.

Run `tally report`. That's one line in a file you can open in any editor. Times are local. If you travel, tally uses the clock your machine shows.

```
tally report --month 2026-10
```

If `report` complains (note 51), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Backups (3)

Your laptop is the only place your hours live. Here's the fix for that, case 52.

Run `tally backup`. You don't need to stop one thing to start another; tally closes the old timer for you. Flags go after the command. Order between them doesn't matter.

```
tally backup ~/Dropbox/tally
```

If `backup` complains (note 52), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Moving machines (3)

You got a new laptop and want your history on it. Here's the fix for that, case 53.

Run `tally import`. The output is plain text on purpose. Pipe it, grep it, paste it into an email. It doesn't ask you anything else. No project picker, no form.

```
tally import ~/Dropbox/tally/tally.log
```

If `import` complains (note 53), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Config (3)

You keep typing the same flags. Here's the fix for that, case 54.

Run `tally config`. Times are local. If you travel, tally uses the clock your machine shows. Nothing leaves your machine. There's no account and no server to sync with.

```
tally config edit
```

If `config` complains (note 54), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Shell completion (3)

You never remember the flag names. Here's the fix for that, case 55.

Run `tally completion`. Flags go after the command. Order between them doesn't matter. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited.

```
tally completion zsh >> ~/.zshrc
```

If `completion` complains (note 55), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Reminders (3)

Hours go untracked because you forget to start. Here's the fix for that, case 56.

Run `tally remind`. It doesn't ask you anything else. No project picker, no form. That's one line in a file you can open in any editor.

```
tally remind --every 30m
```

If `remind` complains (note 56), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Deleting entries (3)

A test entry from last year keeps showing up in reports. Here's the fix for that, case 57.

Run `tally delete`. Nothing leaves your machine. There's no account and no server to sync with. You don't need to stop one thing to start another; tally closes the old timer for you.

```
tally delete 7
```

If `delete` complains (note 57), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Archiving (3)

Old projects clutter every list. Here's the fix for that, case 58.

Run `tally archive`. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited. The output is plain text on purpose. Pipe it, grep it, paste it into an email.

```
tally project archive oldco
```

If `archive` complains (note 58), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Plain-text log (3)

You want to know what tally actually stores. Here's the fix for that, case 59.

Run `tally file`. That's one line in a file you can open in any editor. Times are local. If you travel, tally uses the clock your machine shows.

```
cat ~/.tally/tally.log
```

If `file` complains (note 59), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Troubleshooting (4)

Something looks off and you don't know where to start. Here's the fix for that, case 60.

Run `tally doctor`. You don't need to stop one thing to start another; tally closes the old timer for you. Flags go after the command. Order between them doesn't matter.

```
tally doctor
```

If `doctor` complains (note 60), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Starting a timer (4)

You sat down to work and forgot to track it again. Here's the fix for that, case 61.

Run `tally start`. The output is plain text on purpose. Pipe it, grep it, paste it into an email. It doesn't ask you anything else. No project picker, no form.

```
tally start "client call"
```

If `start` complains (note 61), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Stopping a timer (4)

The call ended twenty minutes ago and the timer is still running. Here's the fix for that, case 62.

Run `tally stop`. Times are local. If you travel, tally uses the clock your machine shows. Nothing leaves your machine. There's no account and no server to sync with.

```
tally stop --at 14:40
```

If `stop` complains (note 62), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Seeing what's running (4)

You can't remember if you started anything this morning. Here's the fix for that, case 63.

Run `tally status`. Flags go after the command. Order between them doesn't matter. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited.

```
tally status
```

If `status` complains (note 63), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Fixing a mistake (4)

You logged two hours to the wrong project. Here's the fix for that, case 64.

Run `tally edit`. It doesn't ask you anything else. No project picker, no form. That's one line in a file you can open in any editor.

```
tally edit 42 --project acme
```

If `edit` complains (note 64), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Looking back (4)

Friday comes and you need to know where the week went. Here's the fix for that, case 65.

Run `tally log`. Nothing leaves your machine. There's no account and no server to sync with. You don't need to stop one thing to start another; tally closes the old timer for you.

```
tally log --since monday
```

If `log` complains (note 65), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Exporting hours (4)

Your accountant wants a spreadsheet, not a screenshot. Here's the fix for that, case 66.

Run `tally export`. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited. The output is plain text on purpose. Pipe it, grep it, paste it into an email.

```
tally export --csv > hours.csv
```

If `export` complains (note 66), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Tagging entries (4)

Some hours are billable and some aren't, and you keep mixing them up. Here's the fix for that, case 67.

Run `tally tag`. That's one line in a file you can open in any editor. Times are local. If you travel, tally uses the clock your machine shows.

```
tally tag 42 billable
```

If `tag` complains (note 67), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Projects (4)

Everything you do lands in one long list. Here's the fix for that, case 68.

Run `tally project`. You don't need to stop one thing to start another; tally closes the old timer for you. Flags go after the command. Order between them doesn't matter.

```
tally project add acme
```

If `project` complains (note 68), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Rounding (4)

Clients get invoices with 1h 7m on them and ask questions. Here's the fix for that, case 69.

Run `tally round`. The output is plain text on purpose. Pipe it, grep it, paste it into an email. It doesn't ask you anything else. No project picker, no form.

```
tally config set round 15m
```

If `round` complains (note 69), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Breaks (4)

Lunch shows up as work. Here's the fix for that, case 70.

Run `tally pause`. Times are local. If you travel, tally uses the clock your machine shows. Nothing leaves your machine. There's no account and no server to sync with.

```
tally pause
```

If `pause` complains (note 70), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Reports (4)

You need one number per project for the month. Here's the fix for that, case 71.

Run `tally report`. Flags go after the command. Order between them doesn't matter. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited.

```
tally report --month 2026-10
```

If `report` complains (note 71), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Backups (4)

Your laptop is the only place your hours live. Here's the fix for that, case 72.

Run `tally backup`. It doesn't ask you anything else. No project picker, no form. That's one line in a file you can open in any editor.

```
tally backup ~/Dropbox/tally
```

If `backup` complains (note 72), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Moving machines (4)

You got a new laptop and want your history on it. Here's the fix for that, case 73.

Run `tally import`. Nothing leaves your machine. There's no account and no server to sync with. You don't need to stop one thing to start another; tally closes the old timer for you.

```
tally import ~/Dropbox/tally/tally.log
```

If `import` complains (note 73), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Config (4)

You keep typing the same flags. Here's the fix for that, case 74.

Run `tally config`. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited. The output is plain text on purpose. Pipe it, grep it, paste it into an email.

```
tally config edit
```

If `config` complains (note 74), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Shell completion (4)

You never remember the flag names. Here's the fix for that, case 75.

Run `tally completion`. That's one line in a file you can open in any editor. Times are local. If you travel, tally uses the clock your machine shows.

```
tally completion zsh >> ~/.zshrc
```

If `completion` complains (note 75), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Reminders (4)

Hours go untracked because you forget to start. Here's the fix for that, case 76.

Run `tally remind`. You don't need to stop one thing to start another; tally closes the old timer for you. Flags go after the command. Order between them doesn't matter.

```
tally remind --every 30m
```

If `remind` complains (note 76), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Deleting entries (4)

A test entry from last year keeps showing up in reports. Here's the fix for that, case 77.

Run `tally delete`. The output is plain text on purpose. Pipe it, grep it, paste it into an email. It doesn't ask you anything else. No project picker, no form.

```
tally delete 7
```

If `delete` complains (note 77), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Archiving (4)

Old projects clutter every list. Here's the fix for that, case 78.

Run `tally archive`. Times are local. If you travel, tally uses the clock your machine shows. Nothing leaves your machine. There's no account and no server to sync with.

```
tally project archive oldco
```

If `archive` complains (note 78), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Plain-text log (4)

You want to know what tally actually stores. Here's the fix for that, case 79.

Run `tally file`. Flags go after the command. Order between them doesn't matter. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited.

```
cat ~/.tally/tally.log
```

If `file` complains (note 79), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Troubleshooting (5)

Something looks off and you don't know where to start. Here's the fix for that, case 80.

Run `tally doctor`. It doesn't ask you anything else. No project picker, no form. That's one line in a file you can open in any editor.

```
tally doctor
```

If `doctor` complains (note 80), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Starting a timer (5)

You sat down to work and forgot to track it again. Here's the fix for that, case 81.

Run `tally start`. Nothing leaves your machine. There's no account and no server to sync with. You don't need to stop one thing to start another; tally closes the old timer for you.

```
tally start "client call"
```

If `start` complains (note 81), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Stopping a timer (5)

The call ended twenty minutes ago and the timer is still running. Here's the fix for that, case 82.

Run `tally stop`. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited. The output is plain text on purpose. Pipe it, grep it, paste it into an email.

```
tally stop --at 14:40
```

If `stop` complains (note 82), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Seeing what's running (5)

You can't remember if you started anything this morning. Here's the fix for that, case 83.

Run `tally status`. That's one line in a file you can open in any editor. Times are local. If you travel, tally uses the clock your machine shows.

```
tally status
```

If `status` complains (note 83), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Fixing a mistake (5)

You logged two hours to the wrong project. Here's the fix for that, case 84.

Run `tally edit`. You don't need to stop one thing to start another; tally closes the old timer for you. Flags go after the command. Order between them doesn't matter.

```
tally edit 42 --project acme
```

If `edit` complains (note 84), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Looking back (5)

Friday comes and you need to know where the week went. Here's the fix for that, case 85.

Run `tally log`. The output is plain text on purpose. Pipe it, grep it, paste it into an email. It doesn't ask you anything else. No project picker, no form.

```
tally log --since monday
```

If `log` complains (note 85), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Exporting hours (5)

Your accountant wants a spreadsheet, not a screenshot. Here's the fix for that, case 86.

Run `tally export`. Times are local. If you travel, tally uses the clock your machine shows. Nothing leaves your machine. There's no account and no server to sync with.

```
tally export --csv > hours.csv
```

If `export` complains (note 86), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Tagging entries (5)

Some hours are billable and some aren't, and you keep mixing them up. Here's the fix for that, case 87.

Run `tally tag`. Flags go after the command. Order between them doesn't matter. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited.

```
tally tag 42 billable
```

If `tag` complains (note 87), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Projects (5)

Everything you do lands in one long list. Here's the fix for that, case 88.

Run `tally project`. It doesn't ask you anything else. No project picker, no form. That's one line in a file you can open in any editor.

```
tally project add acme
```

If `project` complains (note 88), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Rounding (5)

Clients get invoices with 1h 7m on them and ask questions. Here's the fix for that, case 89.

Run `tally round`. Nothing leaves your machine. There's no account and no server to sync with. You don't need to stop one thing to start another; tally closes the old timer for you.

```
tally config set round 15m
```

If `round` complains (note 89), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Breaks (5)

Lunch shows up as work. Here's the fix for that, case 90.

Run `tally pause`. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited. The output is plain text on purpose. Pipe it, grep it, paste it into an email.

```
tally pause
```

If `pause` complains (note 90), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Reports (5)

You need one number per project for the month. Here's the fix for that, case 91.

Run `tally report`. That's one line in a file you can open in any editor. Times are local. If you travel, tally uses the clock your machine shows.

```
tally report --month 2026-10
```

If `report` complains (note 91), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Backups (5)

Your laptop is the only place your hours live. Here's the fix for that, case 92.

Run `tally backup`. You don't need to stop one thing to start another; tally closes the old timer for you. Flags go after the command. Order between them doesn't matter.

```
tally backup ~/Dropbox/tally
```

If `backup` complains (note 92), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Moving machines (5)

You got a new laptop and want your history on it. Here's the fix for that, case 93.

Run `tally import`. The output is plain text on purpose. Pipe it, grep it, paste it into an email. It doesn't ask you anything else. No project picker, no form.

```
tally import ~/Dropbox/tally/tally.log
```

If `import` complains (note 93), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Config (5)

You keep typing the same flags. Here's the fix for that, case 94.

Run `tally config`. Times are local. If you travel, tally uses the clock your machine shows. Nothing leaves your machine. There's no account and no server to sync with.

```
tally config edit
```

If `config` complains (note 94), read the one line it prints. It tells you what it expected and what it got. Then run it again.

## Shell completion (5)

You never remember the flag names. Here's the fix for that, case 95.

Run `tally completion`. Flags go after the command. Order between them doesn't matter. If you get it wrong, you can fix it later. Every entry has a number and every number can be edited.

```
tally completion zsh >> ~/.zshrc
```

If `completion` complains (note 95), read the one line it prints. It tells you what it expected and what it got. Then run it again.

