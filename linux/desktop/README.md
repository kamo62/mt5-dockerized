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

The default is one remote pixel per logical browser pixel at 100% UI scaling.
On a 2× Retina screen this uses a quarter of the pixels of HiDPI capture.
The desktop follows the browser window. Set `SELKIES_USE_CSS_SCALING=false`
in the deployment environment for native pixels. The starting DPI is
`SELKIES_SCALING_DPI=96`.

Selkies stores explicit choices per browser origin and screen. After changing
hostnames, open Screen settings, select **Reset to Window**, turn **HiDPI
(Pixel Perfect)** off and set **UI Scaling** to **100%**. These choices can
override the server defaults. Set `SELKIES_USE_CSS_SCALING=true|locked` in
the local Compose .env file to enforce browser-sized rendering even when
a browser previously saved HiDPI. Check the taskbar and MT5 menus after reconnecting.
Changing the Compose environment requires container recreation, which closes MT5.

The desktop session starts `xcompmgr`; without a compositor Wine's layered
dialogs can appear as black rectangles over the MT5 window.

## Test the desktop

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
  /config/.local/state/desktop/mt5.log. First boot uses the
  [official MetaQuotes installer](https://www.metatrader5.com/en/download).
  To choose a broker installer, set `MT5_INSTALLER_URL` in `.env` before first
  boot. An existing Wine prefix keeps its installation and profiles.

The default restart policy is `no`. For automatic startup after a host reboot,
set `services.desktop.restart` to `unless-stopped` in a local Compose override. It does not expose
raw VNC, migrate profiles, monitor EAs or sync exports to S3.
