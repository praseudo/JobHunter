---
name: find-jobs
description: Run the free job finder and summarise the new jobs it added to the tracker.
argument-hint: "[days, e.g. 30]"
disable-model-invocation: true
---

Find new jobs and summarise them.

1. Run `python job_hunter.py` in this folder. If the user gave a number ($ARGUMENTS), run `python job_hunter.py --days $ARGUMENTS` instead.
2. If a company prints "not found" or "could not connect", list those companies at the end and suggest `/add-company <name>` to fix the entry.
3. Read `last_run.json` and show the new jobs as a short table: score, company, role. Highest score first.
4. Suggest the next step in one line: `/tailor` for the jobs scored 7 or higher.

Do not open any job site or browser for this step. The script does all the checking for free.
