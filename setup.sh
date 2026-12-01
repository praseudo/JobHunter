#!/bin/bash
# One-time setup. Run it from Terminal inside the JobHunter folder:   bash setup.sh
cd "$(dirname "$0")" || exit 1

PY=""
for candidate in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$candidate" >/dev/null 2>&1; then
    if "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
      PY="$candidate"
      break
    fi
  fi
done

if [ -z "$PY" ]; then
  echo ""
  echo "Python 3.10 or newer was not found."
  echo "Install it from https://www.python.org/downloads/macos/ (the big yellow Download button),"
  echo "then close Terminal, open it again, and run:  bash setup.sh"
  exit 1
fi

echo "Using $($PY --version)"
echo "Creating a private Python space for JobHunter (.venv)..."
"$PY" -m venv .venv || exit 1
echo "Installing the free libraries (takes 1 to 2 minutes)..."
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet -r requirements.txt || exit 1
mkdir -p jds applications logs

# Create your private files from the examples (only if they do not exist yet)
for f in resume my_facts; do [ -f "$f.md" ] || cp "examples/$f.example.md" "$f.md"; done
[ -f applicant_details.yaml ] || cp examples/applicant_details.example.yaml applicant_details.yaml
chmod +x run.sh schedule.sh 2>/dev/null

echo ""
echo "Setup finished."
echo "Now fill in resume.md, my_facts.md and applicant_details.yaml with YOUR details."
echo "First run (looks back 30 days):   bash run.sh --days 30"
