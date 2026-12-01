#!/bin/bash
# Makes your Mac run JobHunter every morning at 8:30 by itself.
#   Turn on:   bash schedule.sh
#   Turn off:  bash schedule.sh off
# If the Mac is asleep at 8:30, it runs as soon as the Mac wakes up.
cd "$(dirname "$0")" || exit 1
HERE="$(pwd)"
LABEL="com.jobhunter.daily"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
UID_NOW="$(id -u)"

if [ "$1" = "off" ]; then
  launchctl bootout "gui/$UID_NOW" "$PLIST" 2>/dev/null || launchctl unload "$PLIST" 2>/dev/null
  rm -f "$PLIST"
  echo "Daily run turned off."
  exit 0
fi

case "$HERE" in
  "$HOME/Documents"*|"$HOME/Desktop"*|"$HOME/Downloads"*)
    echo "Please move the JobHunter folder to your home folder first (Finder > Go > Home),"
    echo "because macOS blocks background tasks from Documents, Desktop and Downloads."
    echo "Then open Terminal again and run:  cd ~/JobHunter && bash schedule.sh"
    exit 1;;
esac

mkdir -p "$HOME/Library/LaunchAgents" logs
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array><string>/bin/bash</string><string>$HERE/run.sh</string></array>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>8</integer><key>Minute</key><integer>30</integer></dict>
  <key>StandardOutPath</key><string>$HERE/logs/daily.log</string>
  <key>StandardErrorPath</key><string>$HERE/logs/daily.log</string>
</dict>
</plist>
EOF

launchctl bootout "gui/$UID_NOW" "$PLIST" 2>/dev/null
launchctl bootstrap "gui/$UID_NOW" "$PLIST" 2>/dev/null || launchctl load "$PLIST"
echo "Done. JobHunter will run every day at 8:30 AM. The log is in logs/daily.log"
echo "To test it right now:  launchctl kickstart gui/$UID_NOW/$LABEL"
