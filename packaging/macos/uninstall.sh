#!/usr/bin/env bash
# Remove the Biathlon Stock Builder services and app. Builds in ~/Documents/Biathlon Stock Builds are kept.
#   packaging/macos/uninstall.sh            # stop and remove the 3 login services and the app
#   packaging/macos/uninstall.sh --purge    # also delete their Application Support folders (envs, clones, fit app)
set -uo pipefail
for label in com.komplexmojo.biathlon-stock-builder com.komplexmojo.biathlon-stock-viewer com.komplexmojo.biathlon-fit-app; do
  launchctl bootout "gui/$(id -u)/$label" 2>/dev/null && echo "stopped $label"
  rm -f "$HOME/Library/LaunchAgents/$label.plist"
done
rm -rf "$HOME/Applications/Biathlon Stock Builder.app" && echo "removed the app"
if [[ "${1:-}" == --purge ]]; then
  rm -rf "$HOME/Library/Application Support/BiathlonStockBuilder" "$HOME/Library/Application Support/BiathlonStockViewer"
  echo "removed the services' Application Support folders"
fi
echo "Builds in ~/Documents/Biathlon Stock Builds and the print-design .venv are left in place."
