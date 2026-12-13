#!/usr/bin/env bash
# Biathlon Stock Builder for macOS: install or update everything the app needs. Safe to run again.
#
#   packaging/macos/install.sh                 # build from print-design main
#   packaging/macos/install.sh --ref BRANCH    # build from a branch while it is tested (main again once it is gone)
#   FIT_APP_SRC=/path/to/biathlon-fit-pwa packaging/macos/install.sh
#
# What it does (each step only when needed):
#   1. Homebrew packages: uv, git, and CalculiX (costerwi/homebrew-calculix/calculix-ccx, binary ccx_2.23) for the
#      FEA strength check. Homebrew itself is not installed for you (it asks for your password): see README.md.
#   2. This checkout's .venv with print-design and the fea extra (pip install -e '.[fea]').
#   3. The stock builder (port 3940) and the 3D viewer (port 3939) as login services (launchd), via
#      builder_service.py --install-service and view.py --install-service.
#   4. The fit app, copied to ~/Library/Application Support/BiathlonStockBuilder/fit-app and served on
#      http://127.0.0.1:8765 by a third login service.
#   5. "Biathlon Stock Builder.app" in ~/Applications: starts the services if needed and opens the fit app.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
B123D="$REPO/designs/biathlon-stock/b123d"
SUPPORT="$HOME/Library/Application Support/BiathlonStockBuilder"
FIT_DIR="$SUPPORT/fit-app"
FIT_LABEL="com.komplexmojo.biathlon-fit-app"
FIT_PLIST="$HOME/Library/LaunchAgents/$FIT_LABEL.plist"
FIT_PORT=8765
APP="$HOME/Applications/Biathlon Stock Builder.app"
PUBLIC_FIT_REPO="https://github.com/KomplexMojo/printed-to-fit-biathlon-stock.git"
REF=main
while [[ $# -gt 0 ]]; do
  case "$1" in
    --ref) REF="$2"; shift 2 ;;
    -h|--help) sed -n 2,19p "$0"; exit 0 ;;
    *) echo "unknown option $1"; exit 2 ;;
  esac
done

say() { printf '\n==> %s\n' "$*"; }
[[ "$(uname)" == Darwin ]] || { echo "This installer is for macOS."; exit 1; }

say "Homebrew packages"
if ! command -v brew >/dev/null; then
  [[ -x /opt/homebrew/bin/brew ]] && eval "$(/opt/homebrew/bin/brew shellenv)"
fi
command -v brew >/dev/null || { echo "Homebrew is needed first: see https://brew.sh, then run this again."; exit 1; }
for pkg in uv git; do
  brew list --formula "$pkg" >/dev/null 2>&1 || command -v "$pkg" >/dev/null || brew install "$pkg"
done
if ! command -v ccx >/dev/null && ! ls "$(brew --prefix)"/bin/ccx_2.* >/dev/null 2>&1; then
  brew install costerwi/homebrew-calculix/calculix-ccx
fi
echo "ok: uv, git, $(ls "$(brew --prefix)"/bin/ccx_2.* 2>/dev/null | head -1 || command -v ccx)"

say "Python environment ($REPO/.venv)"
[[ -x "$REPO/.venv/bin/python" ]] || uv venv --python 3.13 "$REPO/.venv"
uv pip install --quiet --python "$REPO/.venv/bin/python" -e "$REPO[fea]"
"$REPO/.venv/bin/python" -c "import build123d, gmsh; print('ok: build123d', build123d.__version__, '+ gmsh')"

say "Stock builder service (port 3940, design from origin/$REF)"
"$REPO/.venv/bin/python" "$B123D/builder_service.py" --install-service --ref "$REF"

say "3D viewer service (port 3939)"
"$REPO/.venv/bin/python" "$B123D/view.py" --install-service

say "Fit app (http://127.0.0.1:$FIT_PORT)"
SRC="${FIT_APP_SRC:-$(cd "$REPO/.." && pwd)/biathlon-fit-pwa}"
TMP=""
if [[ ! -f "$SRC/index.html" || ! -f "$SRC/js/builder.js" ]]; then
  TMP="$(mktemp -d)"
  git clone --quiet --depth 1 "$PUBLIC_FIT_REPO" "$TMP/fit"
  SRC="$TMP/fit"
fi
mkdir -p "$FIT_DIR"
rsync -a --delete --exclude node_modules --exclude test --exclude tools --exclude '.*' --exclude 'deploy.*' \
  --exclude 'package*.json' "$SRC/" "$FIT_DIR/"
[[ -n "$TMP" ]] && rm -rf "$TMP"
echo "fit app $(grep -o 'APP_VERSION = "[^"]*"' "$FIT_DIR/js/definitions.js" | cut -d'"' -f2) from $SRC"
mkdir -p "$(dirname "$FIT_PLIST")"
cat > "$FIT_PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$FIT_LABEL</string>
  <key>ProgramArguments</key><array>
    <string>/usr/bin/python3</string><string>-m</string><string>http.server</string><string>$FIT_PORT</string>
    <string>--bind</string><string>127.0.0.1</string><string>--directory</string><string>$FIT_DIR</string>
  </array>
  <key>RunAtLoad</key><true/><key>KeepAlive</key><true/><key>ThrottleInterval</key><integer>30</integer>
  <key>StandardOutPath</key><string>$SUPPORT/fit-app.log</string>
  <key>StandardErrorPath</key><string>$SUPPORT/fit-app.log</string>
</dict></plist>
PLIST
launchctl bootout "gui/$(id -u)/$FIT_LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$FIT_PLIST"

say "Launcher app ($APP)"
mkdir -p "$HOME/Applications"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp "$HERE/app/Info.plist" "$APP/Contents/Info.plist"
cp "$HERE/app/launcher.sh" "$APP/Contents/MacOS/launcher"
chmod +x "$APP/Contents/MacOS/launcher"
ICON_SRC="$FIT_DIR/icons/icon-512.png"
if [[ -f "$ICON_SRC" ]] && command -v iconutil >/dev/null; then
  SET="$(mktemp -d)/AppIcon.iconset"; mkdir -p "$SET"
  for s in 16 32 128 256 512; do
    sips -z $s $s "$ICON_SRC" --out "$SET/icon_${s}x${s}.png" >/dev/null
    d=$((s * 2)); [[ $d -le 512 ]] && sips -z $d $d "$ICON_SRC" --out "$SET/icon_${s}x${s}@2x.png" >/dev/null
  done
  iconutil -c icns "$SET" -o "$APP/Contents/Resources/AppIcon.icns" && rm -rf "$(dirname "$SET")"
fi
touch "$APP"

say "Checking"
ok=1
for i in $(seq 1 30); do
  curl -sf -m 2 "http://127.0.0.1:3940/health" >/dev/null && curl -sf -m 2 "http://127.0.0.1:$FIT_PORT/" >/dev/null && break
  sleep 1
done
curl -sf -m 2 "http://127.0.0.1:3940/health" >/dev/null && echo "ok: stock builder" || { echo "NOT ANSWERING: stock builder (log: $SUPPORT/service.log)"; ok=0; }
curl -sf -m 2 "http://127.0.0.1:$FIT_PORT/" >/dev/null && echo "ok: fit app" || { echo "NOT ANSWERING: fit app (log: $SUPPORT/fit-app.log)"; ok=0; }
curl -sf -m 5 -o /dev/null "http://127.0.0.1:3939/viewer" && echo "ok: 3D viewer" || echo "the 3D viewer is still starting (it can take a minute)"
[[ $ok == 1 ]] || exit 1
echo
echo "Installed. Open \"Biathlon Stock Builder\" from ~/Applications (the first time: right-click it, Open)."
