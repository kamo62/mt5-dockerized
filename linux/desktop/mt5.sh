#!/usr/bin/env bash
# Install and launch MetaTrader 5 inside the Selkies desktop session.
#
#   mt5.sh start     set up on first run, then launch the terminal
#   mt5.sh terminal  launch the installed terminal
#   mt5.sh editor    launch the installed MetaEditor
#   mt5.sh watch-dialogs   inspect an existing terminal in the same prefix
#
# Run as abc with HOME=/config and DISPLAY set. For an offline install, place
# clean MT5 .exe files in "/config/.wine/drive_c/Program Files/MetaTrader 5"
# before the first start.
set -euo pipefail

config=/config
installer_url="${MT5_INSTALLER_URL:-https://download.terminal.free/cdn/web/metaquotes.ltd/mt5/mt5setup.exe}"

# Fixed on purpose: an inherited WINEPREFIX must never point at another install.
export WINEPREFIX="$config/.wine"
unset LD_PRELOAD  # Selkies camera and gamepad hooks are 64-bit only.
export WINEARCH=win64
export WINEDEBUG="${WINEDEBUG:--all}"
# No Mono/Gecko prompts, and no generated shortcuts that would omit /portable.
export WINEDLLOVERRIDES="${WINEDLLOVERRIDES:-mscoree,mshtml,winemenubuilder.exe=d}"

programs="$WINEPREFIX/drive_c/Program Files"
ready="$WINEPREFIX/.mt5-ready"
installing="$WINEPREFIX/.mt5-installing"
link="$config/MT5"

log() { printf 'mt5: %s\n' "$*" >&2; }
die() { log "ERROR: $*"; exit 1; }

# Print the install directory, or nothing when MT5 is absent. Broker installers
# choose their own folder name, so fall back to the only one that has a terminal.
install_dir() {
  local exe found=()
  if [ -f "$programs/MetaTrader 5/terminal64.exe" ]; then
    printf '%s\n' "$programs/MetaTrader 5"
    return
  fi
  for exe in "$programs"/*/terminal64.exe; do
    if [ -f "$exe" ]; then found+=("${exe%/*}"); fi
  done
  [ "${#found[@]}" -le 1 ] || die "several MT5 installs found under $programs"
  if [ "${#found[@]}" -eq 1 ]; then printf '%s\n' "${found[0]}"; fi
}

stop_wine() {
  timeout 30 wineboot --end-session --shutdown || true
  wineserver -k || true
  timeout 30 wineserver -w || true
}

init_prefix() {
  local account
  # A seed holds program files only. Refuse saved logins before Wine uses it.
  if [ ! -f "$WINEPREFIX/system.reg" ] && [ -d "$WINEPREFIX/drive_c" ]; then
    account="$(find "$WINEPREFIX/drive_c" \( -iname accounts.dat -o -iname common.ini \) -print)"
    [ -z "$account" ] || die "seed contains account data, remove it first: $account"
  fi

  log "initialising Wine prefix $WINEPREFIX"
  timeout 900 wineboot --init || die "wineboot failed"
  timeout 180 winecfg -v=win10 || die "could not set the Windows version"
  # Same workaround the Control Room applies for MT5's debugger detection.
  timeout 180 wine reg add 'HKCU\Software\Wine' /v HideWineExports /t REG_SZ /d Y /f \
    || die "could not update the Wine registry"
  timeout 180 wine reg delete 'HKLM\Software\Microsoft\Windows NT\CurrentVersion\AeDebug' /f || true
  timeout 180 wine reg delete 'HKLM\Software\Wow6432Node\Microsoft\Windows NT\CurrentVersion\AeDebug' /f || true
  set_wine_dpi
}

set_wine_dpi() {
  # 150% DPI matches the Windows desktop reference and keeps MT5 panels compact
  # while 192 DPI X output keeps browser pointer coordinates aligned.
  timeout 180 wine reg add 'HKCU\Control Panel\Desktop' /v LogPixels /t REG_DWORD /d 144 /f \
    || die "could not set Wine desktop DPI"
  timeout 180 wine reg add 'HKCU\Software\Wine\Fonts' /v LogPixels /t REG_DWORD /d 144 /f \
    || die "could not set Wine font DPI"
}

install_mt5() {
  local setup_exe="$WINEPREFIX/mt5setup.exe" dir
  log "downloading MT5 installer"
  curl -fL --retry 3 --connect-timeout 30 --max-time 900 -sS -o "$setup_exe" "$installer_url" \
    || die "installer download failed"
  [ "$(head -c 2 "$setup_exe" | tr -d '\0')" = MZ ] || die "download is not a Windows executable"

  # Left behind on failure so a partial install is never mistaken for a seed.
  touch "$installing"
  log "installing MT5 unattended"
  local status=0
  timeout -k 10 1200 wine "$setup_exe" /auto || status=$?
  stop_wine
  log "installer exit $status"
  case "$status" in 124|137) die "MT5 installer timed out" ;; esac

  # The official installer can return nonzero after installing. Require both PE files.
  dir="$(install_dir)"
  [ -n "$dir" ] || die "installer finished without terminal64.exe"
  local exe
  for exe in terminal64.exe MetaEditor64.exe; do
    [ "$(head -c 2 "$dir/$exe")" = MZ ] || die "missing or invalid $exe"
  done
  printf 'Removing completed installer files %s and %s\n' "$installing" "$setup_exe"
  rm -f "$installing" "$setup_exe"
}

setup() {
  local dir
  if [ -e "$link" ] && [ ! -L "$link" ]; then
    die "$link exists and is not a symlink"
  fi
  if [ ! -f "$ready" ]; then init_prefix; else set_wine_dpi; fi

  dir="$(install_dir)"
  if [ -z "$dir" ] || [ -f "$installing" ]; then
    install_mt5
    dir="$(install_dir)"
  fi

  # Relative, so the link also resolves on the host side of the volume.
  ln -sfn "${dir#"$config"/}" "$link"
  touch "$ready"
}

launch() {
  local name="$1" dir exe=""
  if [ ! -f "$ready" ] || [ -f "$installing" ]; then
    die "MT5 is not set up yet, run: $0 start"
  fi
  dir="$(install_dir)"
  # Case-insensitive because the editor ships as MetaEditor64 or metaeditor64.
  if [ -n "$dir" ]; then
    exe="$(find "$dir" -maxdepth 1 -type f -iname "$name" -print -quit)"
  fi
  [ -n "$exe" ] || die "$name is not installed"
  log "launching ${exe##*/}"
  # /portable keeps all MT5 data in the install directory, reachable via MT5.
  exec wine "$exe" /portable
}

mode="${1:-}"
case "$mode" in
  start | terminal | editor | watch-dialogs) [ "$#" -eq 1 ] || die "$mode takes no arguments" ;;
  *) printf 'Usage: %s start|terminal|editor|watch-dialogs\n' "$0" >&2; exit 2 ;;
esac

[ "$(id -u)" -ne 0 ] || die "run as abc, not root"
[ "${HOME:-}" = "$config" ] || die "HOME must be $config"
[ -n "${DISPLAY:-}" ] || die "DISPLAY is not set"

if [ "$mode" = start ]; then
  mkdir -p "$WINEPREFIX"
  exec 9>"$config/.mt5-setup.lock"
  flock 9
  # Wine daemons outlive setup, so they must not inherit the lock.
  (setup) 9>&-
  exec 9>&-
fi

case "$mode" in
  watch-dialogs)
    # Never initialise a prefix or start Wine while installation is in progress.
    [ -f "$ready" ] && [ ! -f "$installing" ] || exit 0
    xdotool search --onlyvisible --class '^terminal64[.]exe$' >/dev/null || exit 0
    exec wine /opt/desktop/dialog-probe.exe
    ;;
  start | terminal) launch terminal64.exe ;;
  editor) launch metaeditor64.exe ;;
esac
