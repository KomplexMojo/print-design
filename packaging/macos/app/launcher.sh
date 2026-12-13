#!/bin/bash
# Biathlon Stock Builder.app: start the three login services if they are not running, then open the fit app.
UID_N="$(id -u)"
FIT="http://127.0.0.1:8765/"
missing=""
for label in com.komplexmojo.biathlon-stock-builder com.komplexmojo.biathlon-stock-viewer com.komplexmojo.biathlon-fit-app; do
  plist="$HOME/Library/LaunchAgents/$label.plist"
  if [[ ! -f "$plist" ]]; then missing="$missing $label"; continue; fi
  launchctl print "gui/$UID_N/$label" >/dev/null 2>&1 || launchctl bootstrap "gui/$UID_N" "$plist" 2>/dev/null
  launchctl kickstart "gui/$UID_N/$label" 2>/dev/null
done
if [[ -n "$missing" ]]; then
  osascript -e 'display alert "Biathlon Stock Builder is not installed" message "Run packaging/macos/install.sh in the print-design folder first (see its README)." as critical' >/dev/null
  exit 1
fi
for i in $(seq 1 40); do
  curl -sf -m 1 "$FIT" >/dev/null && curl -sf -m 1 http://127.0.0.1:3940/health >/dev/null && break
  sleep 0.5
done
open "$FIT"
