#!/usr/bin/env bash
APP_DIR="$HOME/.local/share/ghostctl"
ICON_DIR="$HOME/.local/share/icons"
DESK_DIR="$HOME/.local/share/applications"
BIN_DIR="$HOME/.local/bin"

mkdir -p "$APP_DIR" "$ICON_DIR" "$DESK_DIR" "$BIN_DIR"

if [ ! -x "$APP_DIR/venv/bin/python" ]; then
  python3 -m venv "$APP_DIR/venv"
fi
"$APP_DIR/venv/bin/pip" install -q --upgrade pyserial

cp -f ghostctl/gui.py "$APP_DIR/gui.py"
cp -f assets/ghostctl.svg "$ICON_DIR/ghostctl.svg"

cat <<'LAUNCH' > "$BIN_DIR/ghostctl"
#!/usr/bin/env bash
exec "$HOME/.local/share/ghostctl/venv/bin/python" "$HOME/.local/share/ghostctl/gui.py" "$@"
LAUNCH

cat <<DESK > "$DESK_DIR/ghostctl.desktop"
[Desktop Entry]
Type=Application
Version=1.0
Name=GhostCTL
Comment=ESP32-S3 GhostESP Serial Console
Comment[ru]=Консоль управления ESP32-S3 GhostESP по USB Serial
Exec=$BIN_DIR/ghostctl
Icon=$ICON_DIR/ghostctl.svg
Terminal=false
Categories=Development;System;Utility;
StartupWMClass=ghostctl
StartupNotify=true
DESK

chmod +x "$APP_DIR/gui.py" "$BIN_DIR/ghostctl" "$DESK_DIR/ghostctl.desktop"
update-desktop-database "$DESK_DIR" 2>/dev/null || true
kbuildsycoca6 2>/dev/null || true
echo "Installed GhostCTL v1.1.0"
