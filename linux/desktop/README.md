# MT5 Desktop 4.0.0-alpha.2

This experimental amd64 desktop uses the Debian Selkies base, Openbox, Tint2,
Thunar and WineHQ. It has no dependency on Control Room. Use a fresh volume,
without broker credentials, production profiles or EAs. This is a functional
test environment. It does not prohibit trading if someone signs in.

Run `docker compose config -q` and `docker compose up -d --build` here.
Only the server loopback port 17443 is published. The application has no
built-in login. Keep the port private and use an authenticated HTTPS reverse
proxy with WebSocket support. Set `SELKIES_ALLOWED_ORIGINS` in your local `.env` to your exact
HTTPS origin before deploying. Alternatively tunnel the port with
`ssh -N -L 127.0.0.1:17443:127.0.0.1:17443 user@host` and open
http://127.0.0.1:17443 locally. This is one shared desktop per container.
Only grant access to a trusted operator.

## Display size

The default captures native Retina pixels and pins UI scaling at 192 DPI so
browser pointer coordinates stay aligned. The desktop follows the browser
window. Wine is configured at 150% DPI (`LogPixels=144`) so MT5 text and
controls match the Windows desktop layout; `mt5.sh` enforces both Wine DPI
values on start.

`SELKIES_USE_CSS_SCALING` defaults to `false|locked` and
`SELKIES_SCALING_DPI` to `192`. Set `SELKIES_USE_CSS_SCALING=true` in a local
Compose `.env` if you need the lower-bandwidth CSS-scaled rendering; that sends
logical browser pixels and stretches the canvas, making panels larger relative
to the screen. On a 1× display adjust `SELKIES_SCALING_DPI` and the Wine DPI
values in `mt5.sh` accordingly. Changing the Compose environment requires
container recreation, which closes MT5.

The desktop session starts `xcompmgr`; without a compositor Wine's layered
dialogs can appear as black rectangles over the MT5 window. It also runs a
small input guard that unmaps a stale Wine cursor-clip window left behind after
a drag or focus change, releases a right-button press that never receives its
release, and translates macOS Control-click to a right click. The guard writes
recoveries to `/config/.local/state/desktop/input-guard.log`.

## Safe dialog handling and recovery

Dismiss a focused Position editor with **Escape** or its title-bar **X**.
Avoid the **Close Position** action, which trades on the account. Never use
`xdotool windowclose`, `windowkill` or `XDestroyWindow` on a Wine window.
Removing the Linux window can leave the Windows dialog open inside MT5.
Always check that the editor can open a second time after dismissing it.

If **Modify or Delete** dismisses the menu but no editor appears, first check
whether the editor is behind the chart with **Alt+Tab** in the remote desktop.
Check the current session log before restarting anything.

```bash
docker compose exec desktop tail -n 30 /config/.local/state/desktop/input-guard.log
```

The guard starts a read-only Wine helper once the terminal is visible. On
Wine 11 with X11, the helper checks visible, non-minimised standard dialogs
(`#32770`) owned by MT5 in the same process. If the main window still has
`__wine_x11_whole_window` and a dialog lacks it on two consecutive scans
three seconds apart, the guard logs `possible orphaned MT5 dialog` once per
incident. The warning contains a timestamp, Wine process ID and window
handle. It omits window titles, account numbers and trade values. The probe
never sends input or closes a dialog. A hidden, obscured or off-screen
window with an intact mapping will not trigger this warning.

For a persistent warning, have the operator confirm that the missing editor
can be dismissed without losing edits. A maintainer can inspect the current
Wine windows and send a native `WM_CLOSE` only to the confirmed orphaned
Position dialog. Immediately before doing so, recheck its class, title,
process, MT5 owner and missing X11 mapping. Never act on a logged handle
alone. If identification is uncertain, leave the session running and agree
on a safe maintenance window before restarting MT5 or any EA. After recovery,
open and dismiss the editor twice without changing values or submitting.

## Test the desktop

- From `linux/desktop`, run `python3 -B -m unittest -v test_input_guard` to
  check alert timing, duplicate suppression and handling of unexpected output.
- Allow clipboard access in Chrome. Try text in both directions with Mousepad.
  Use Ctrl+V inside a remote app if macOS shortcuts are intercepted.
- Open Files in the left sidebar to transfer files. The panel's Uploads shortcut
  opens /config/Transfers. Place outgoing files here for browser download.
- Right-click the background for MT5, MetaEditor, Files or Terminal.
  In Thunar open /config/MT5 for the portable install. Avoid overwriting an
  attached EA. An uploaded source file still needs compilation in MetaEditor.
- Close the browser and reconnect. Check the terminal stays open. Close MT5
  normally before stopping the container with `docker compose stop`. Start it
  with `docker compose start`. The home volume persists across restarts.
- Use `docker compose stats --no-stream` and `docker compose logs --tail 40`
  to check resource use and streaming. Desktop health checks the web service,
  panel and window manager. Check MT5 separately in
  /config/.local/state/desktop/mt5.log and the input guard in
  /config/.local/state/desktop/input-guard.log. First boot uses the
  [official MetaQuotes installer](https://www.metatrader5.com/en/download).
  To choose a broker installer, set `MT5_INSTALLER_URL` in `.env` before first
  boot. An existing Wine prefix keeps its installation and profiles.

The default restart policy is `no`. For automatic startup after a host reboot,
set `services.desktop.restart` to `unless-stopped` in a local Compose override. It does not expose
raw VNC, migrate profiles, monitor EAs or sync exports to S3.
