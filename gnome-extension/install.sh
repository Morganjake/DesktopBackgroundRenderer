#!/usr/bin/env bash
set -euo pipefail

UUID="desktop-background-renderer@local"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SRC="$SCRIPT_DIR/$UUID"
DEST_DIR="$HOME/.local/share/gnome-shell/extensions"
DEST="$DEST_DIR/$UUID"

mkdir -p "$DEST_DIR"
rm -rf "$DEST"
ln -s "$SRC" "$DEST"

echo "Installed GNOME Shell extension at: $DEST"

if command -v gnome-extensions >/dev/null 2>&1; then
    if gnome-extensions enable "$UUID" 2>/dev/null; then
        echo "Enabled $UUID."
    else
        echo "Extension files installed, but GNOME Shell hasn't loaded it yet."
        echo "On Wayland, log out and log back in, then run:"
        echo "  gnome-extensions enable $UUID"
    fi
fi
