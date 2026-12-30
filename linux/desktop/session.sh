#!/usr/bin/env bash
# Openbox desktop session. Runs as abc with HOME=/config.
# Install as /defaults/startwm.sh; the base image's autostart file only runs
# under Selkies' own window manager.
#
#   session.sh           start Openbox and stay in the foreground
#   session.sh apps      start the panel and MT5 (called by Openbox when ready)
#   session.sh uploads   open the Selkies upload folder
set -uo pipefail

DESKTOP_DIR=/opt/desktop
SESSION_DIR="$DESKTOP_DIR/session"

export HOME="${HOME:-/config}"
export DISPLAY="${DISPLAY:-:1}"
export XENVIRONMENT="$SESSION_DIR/Xresources"

# Same lookup and default as Selkies, so browser uploads land here.
uploads="${SELKIES_FILE_MANAGER_PATH:-${FILE_MANAGER_PATH:-$HOME/Desktop}}"
uploads="${uploads/#\~/$HOME}"
state_dir="$HOME/.local/state/desktop"
mkdir -p "$uploads" "$state_dir"

case "${1:-session}" in
  session)
    ulimit -c 0
    cd "$HOME" || exit 1

    # Seed once. Later user changes in the persistent home are kept.
    if [[ ! -e "$HOME/.config/gtk-3.0/settings.ini" ]]; then
      mkdir -p "$HOME/.config/gtk-3.0"
      cp "$SESSION_DIR/gtk-settings.ini" "$HOME/.config/gtk-3.0/settings.ini"
    fi

    # Wine layered dialogs need a compositor on the bare Xvfb desktop.
    xcompmgr -c >"$state_dir/xcompmgr.log" 2>&1 &

    # Unmap a stale Wine cursor-clip window so it cannot swallow MT5 clicks.
    python3 "$DESKTOP_DIR/input-guard.py" >"$state_dir/input-guard.log" 2>&1 &

    wm=(openbox --sm-disable --config-file "$SESSION_DIR/rc.xml"
      --startup "$DESKTOP_DIR/session.sh apps")
    # Thunar needs a session bus.
    if [[ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]]; then
      wm=(dbus-run-session -- "${wm[@]}")
    fi
    exec "${wm[@]}"
    ;;
  apps)
    xsetroot -solid '#20262e'
    tint2 -c "$SESSION_DIR/tint2rc" >"$state_dir/tint2.log" 2>&1 &
    "$DESKTOP_DIR/mt5.sh" start >"$state_dir/mt5.log" 2>&1 &
    ;;
  uploads)
    exec thunar "$uploads"
    ;;
  *)
    echo "usage: session.sh [session|apps|uploads]" >&2
    exit 2
    ;;
esac
