#!/bin/bash
# Finds new jobs and updates jobs_tracker.xlsx.
# Use:  bash run.sh            (looks back the number of days in settings.yaml)
#       bash run.sh --days 30  (looks back 30 days)
cd "$(dirname "$0")" || exit 1

if [ ! -x .venv/bin/python ]; then
  echo "Run  bash setup.sh  first."
  exit 1
fi

.venv/bin/python job_hunter.py "$@"
status=$?

# A small Mac notification so you know it ran, even when it runs on its own in the morning
count=$(.venv/bin/python -c "import json; print(len(json.load(open('last_run.json'))['new_jobs']))" 2>/dev/null || echo "?")
osascript -e "display notification \"$count new jobs added to jobs_tracker.xlsx\" with title \"JobHunter\"" 2>/dev/null
exit $status
