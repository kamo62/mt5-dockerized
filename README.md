# MT5 Dockerized

## Browser desktop · 4.0.0-alpha.2

Run the official MetaTrader 5 terminal and MetaEditor under Wine on Linux.
Selkies streams the Openbox desktop to your browser. The home volume keeps
your settings and files across container replacements. The desktop session
includes `xcompmgr` and an input guard so Wine dialogs render correctly, a
stale cursor-clip window cannot block clicks, and macOS Control-click opens
context menus. The guard also logs suspected orphaned MT5 dialogs. See
[safe dialog handling and recovery](linux/desktop/README.md#safe-dialog-handling-and-recovery)
if **Modify or Delete** leaves the chart visible.

```bash
cd linux/desktop
docker compose up -d --build
```

Open [the local desktop](http://127.0.0.1:17443/). For remote use, follow
the [desktop guide](linux/desktop/README.md) to configure an SSH tunnel or an
authenticated HTTPS proxy. Keep the unauthenticated port on loopback.

Drag a folder from your computer into the browser. Open **Uploads** in the
remote taskbar and copy files from there into the appropriate subfolders of
`/config/MT5/MQL5`. Text clipboard sync is separate from file transfers.

## Other deployment options

The following Control Room instructions apply to the separate Compose project
in `linux/`. Use it for noVNC, raw VNC, managed startup or S3 sync. The two
projects use separate volumes. Starting the desktop does not migrate accounts,
profiles or EAs from Control Room.

The Windows container in `windows/` is still available, but treat it as the
fallback. Use it only when you really need Windows compatibility, because it
uses multiple GB of RAM compared with the much lighter Linux/Wine setup.

![Linux MT5 control UI](docs/control-ui.png)

*Earlier control-UI screenshot. The current Control Room layout keeps the
desktop dominant and moves tools into contextual drawers: install / launch / restart / stop controls, runtime
status, EA upload, the embedded noVNC desktop (blurred here), and a live runtime
log. Installation starts automatically by default, with a manual Install
fallback when auto-install is disabled or fails.*

## Control Room

The UI uses a compact command bar and Desktop, Files and Session navigation.
Files groups browsing and transfer review together. Clipboard stays one action
away in the desktop toolbar; diagnostics holds detailed EA/heartbeat evidence
and paths. Switching tools does not reconnect noVNC or discard a staged transfer.
Activity is collapsed until needed. Full screen requests real browser fullscreen,
with an explicitly labelled expanded-view fallback if the browser denies it.

In **Session**, choose **Restore last session** or save a **Custom startup** for
the next launch, including configured auto-launch on container boot. Custom startup selects either an existing multi-EA
profile or one chart/EA with an optional .set preset. Save never restarts MT5 or
changes an active attachment. It does not enable trading/DLL/WebRequest permissions.
Saving replaces any legacy container-managed startup policy, which otherwise
retains its opt-in permission-changing behaviour. The generated [StartUp] preview
contains no account passwords. VNC remains the
desktop transport; no alternative backend has been installed.

Use **Files** to browse the active MT5 data folder, paste a destination path and
stage files or folders there. Use **Clipboard** to send text to the X11/Wine
clipboard and paste it in MT5, or retrieve text copied in MT5. Browser clipboard
permissions are optional: ordinary paste in the text box and Select + Ctrl/Cmd+C
work as fallbacks. The runtime image requires `xclip`; rebuild rather than only
replacing the web files. New MQL5 additions can be applied while MT5 runs, then
discovered with Navigator → Refresh. Replacements and account/chart restoration
require a stopped terminal and review.

## Layout

```text
linux/
  Wine-based MT5 desktop with Bun/React control UI, noVNC, raw VNC, and EA
  upload support.

windows/
  Windows 11 setup using dockur/windows for full Windows MT5 compatibility.
```

## Running custom EAs in Control Room

1. Run the Linux container — it auto-installs MT5 unattended (`mt5setup.exe
   /auto`) and auto-launches it. No clicking required.
2. Log into your broker in the noVNC desktop.
3. Upload the compiled `.ex5` through the control UI (or mount it).
4. Use a local Compose override if you want the container to manage
   `common.ini`, write the EA preset, and autoload the EA at launch.

Use Windows only for cases that Wine cannot satisfy, such as MQL5 Market EAs,
native Windows DLL dependencies, DRM/anti-tamper checks, broker-specific
Windows behavior, or full desktop compatibility.

If MT5 reports this error, the issue is the EA build or host CPU capability,
not the upload path:

```text
your CPU architecture does not allow to run the file 'TelegramTC_EA.ex5':
AVX2 required, you have AVX only
```

Rebuilding the EA as a regular x64 `.ex5` avoided that specific failure in this
setup.

## Resource Shape

| Setup   | Approximate Disk | RAM Shape | Notes |
|---------|------------------|-----------|-------|
| Linux   | 3-8 GB           | Hundreds of MB | Wine prefix, MT5 install, lightweight desktop |
| Windows | 12-20 GB         | Multiple GB | Full Windows VM plus MT5 |

## How The Linux App Works

The Linux container starts:

- `Xvfb` for the virtual display.
- `openbox` for window management.
- `x11vnc` for raw VNC.
- `websockify` and noVNC for browser access.
- A Bun API and React control UI.
- Wine, which runs the MT5 installer and `terminal64.exe`.

The entrypoint clears stale X locks before starting Xvfb (so `docker restart`
never hits "Server is already active for display N") and runs a watchdog that
restarts Xvfb/openbox/x11vnc/websockify if any of them die. The container also
auto-installs MT5 on first boot (`AUTO_INSTALL_MT5`, default on) and exposes a
Docker `HEALTHCHECK` on `/api/health`, which reports unhealthy when MT5 is in a
failed state or its configured EA has a recorded attachment failure.

The persisted MT5 install lives inside the mounted data directory:

```text
/data/wine-prefix/.mt5
```

On the home server used for this setup:

```text
Control UI: http://192.168.0.100:17300
noVNC:      http://192.168.0.100:17080/vnc.html?autoconnect=1&resize=scale&path=websockify
Raw VNC:   192.168.0.100:15900
```

Use the control UI for launching, stopping, restarting, and uploading EA files
(install is automatic). Use noVNC when you need to operate the MT5 desktop in a
browser. Use raw VNC for local streaming tools such as `rdp-stream-studio`;
do not point VNC clients at the noVNC browser URL.

## Tick CSV → S3 sync (optional)

The container can mirror exported tick CSVs to S3. It is off by default; enable
it with `S3_SYNC_ENABLED=true` and `S3_URI`. Save MT5's tick export into the
directory mapped to `S3_SYNC_SOURCE_DIR` (default `/data/exports`) and a loop
runs `aws s3 sync` of `*.csv`, deferring while a file is still being written. On
EC2 it uses the instance role (no keys, IMDS hop limit >= 2); off-AWS, supply
`AWS_*` credentials. See `linux/README.md` and
`linux/docker-compose.override.yml.example`.

## EA Uploads

For a complete setup, use **Import MT5 data folder** in the control UI. Select
the directory shown by MT5 → File → Open Data Folder, or a ZIP of its contents.
Subfolders under `MQL5`, `Profiles` and `Templates` are preserved. The importer
stages files, previews conflicts and backs up replacements. New MQL5 additions
can be copied while MT5 runs. Replacements and account/chart restoration require
it to be stopped; the importer never stops, launches or attaches an EA automatically.
Account configuration is preserved unless you explicitly choose to restore it.
See [data-folder imports](linux/README.md#data-folder-imports).

The web app uploads EA-related files through `POST /api/mt5/experts`. The upload
button routes `.ex5`/`.mq5` to `MQL5/Experts`, `.mqh` to `MQL5/Include`, `.set`
to `MQL5/Presets`, and `.dll` to `MQL5/Libraries` in the active terminal.

On a fresh MT5 install, upload may fail until MT5 has been launched once. That
first launch lets MetaTrader create the terminal folders. After that, the upload
panel should show a `Target:` path and the upload button should work normally.

The official MetaQuotes installer can use this portable-style layout:

```text
/data/wine-prefix/.mt5/drive_c/Program Files/MetaTrader 5/MQL5/Experts
```

Some broker-branded installers use the roaming terminal layout:

```text
/data/wine-prefix/.mt5/drive_c/users/root/AppData/Roaming/MetaQuotes/Terminal/<terminal-id>/MQL5/Experts
```

The app associates the data directory with the selected terminal installation.
It rejects ambiguous matching data directories instead of choosing by modification
time. Roaming prefixes use MT5's `origin.txt` installation mapping. The `Target:` value in the upload panel is the path
the app is actually writing to.

## EA Autoload And common.ini

Version 3 defaults to `MT5_SESSION_MODE=restore`: MT5 resumes its saved account,
charts and profile without overriding account/profile settings or replaying `[StartUp]`.
On migration, legacy `[StartUp]` directives are removed from the native config,
with a private exact backup first. Existing charts are never silently removed or
remapped to another broker's symbol; an old chart already saved in a profile must
be corrected in MT5.
Portable-style installs receive a private settings copy to select their saved
login, with EA startup directives removed.
Keep the same `MT5_DATA_DIR` bind mount, including the complete Wine prefix,
and enable MT5's **Save password** when logging in. Credentials belong in the
persisted volume, never in the image. A normal shutdown should retain the last
saved login; a power failure can only restore what MT5 already saved to disk.
Passwords copied from a different Windows machine may not decrypt under Wine.

To retain the pre-v3 Compose-managed EA autoload behaviour, explicitly set
`MT5_SESSION_MODE=managed` as well as `MT5_STARTUP_CONFIG=true`. Managed mode
can replace imported chart/preset settings at launch.

The shared `linux/docker-compose.yml` intentionally does not list account- or
EA-specific `MT5_STARTUP_*` and `MT5_EA_*` variables. Keep those in a local
`linux/docker-compose.override.yml` file so link codes, account-specific inputs,
and EA settings stay out of git.

Example local override. This is a worked example for one specific EA named
`TelegramTC_EA`; the `MT5_EA_*` lines are that EA's own inputs. Replace the
expert name, symbol, period, preset, and inputs with your own EA's values:

```yaml
services:
  linux-mt5:
    environment:
      MT5_STARTUP_CONFIG: "true"
      MT5_SESSION_MODE: "managed"
      MT5_STARTUP_EXPERT: "TelegramTC_EA"
      MT5_STARTUP_SYMBOL: "XAUUSDr"
      MT5_STARTUP_PERIOD: "H1"
      MT5_STARTUP_PRESET: "TelegramTC_EA.generated.set"
      MT5_PRELOAD_CHARTS: "0"
      # Example EA-specific inputs. Keep values in tenant.env, not git:
      MT5_EA_BackendBaseUrl: "${MT5_EA_BACKEND_BASE_URL:?required}"
      MT5_EA_LinkCode: "${MT5_EA_LINK_CODE:?required}"
      MT5_EA_PollSeconds: "${MT5_EA_POLL_SECONDS:-1}"
      MT5_EA_HeartbeatSeconds: "${MT5_EA_HEARTBEAT_SECONDS:-5}"
```

For a hand-authored preset, set `MT5_STARTUP_PRESET` to that file and leave
all `MT5_EA_*` entries out. Supplying `MT5_EA_*` tells the launcher to generate
and overwrite the named preset. For SaaS deployments, keep tenant values in a
separate ignored `tenant.env` and run `docker compose --env-file tenant.env up
-d`; `${VAR:?required}` makes missing credentials fail before startup.

When `MT5_STARTUP_CONFIG=true`, the app updates MT5's persisted `common.ini`,
writes the preset under `MQL5/Presets`, and launches MT5 with
`/config:<active common.ini>` so MetaTrader executes the `[StartUp]` block.
`MaxBars` is pinned to `5000` by the app when startup config management is
enabled.

### Adding your own EA to startup

1. Get the compiled EA into `MQL5/Experts` — upload the `.ex5` through the
   control UI (see [EA Uploads](#ea-uploads)), or mount it into the container.
2. Set `MT5_STARTUP_CONFIG: "true"` and `MT5_STARTUP_EXPERT` to the EA's file
   name **without** the `.ex5` extension.
3. Set `MT5_STARTUP_SYMBOL` and `MT5_STARTUP_PERIOD` to the chart the EA should
   open on (for example `XAUUSDr` and `H1`).
4. If the EA loads a preset, set `MT5_STARTUP_PRESET` to a `.set` file name.
5. Add one line per EA input as `MT5_EA_<InputName>`. The app strips the
   `MT5_EA_` prefix and writes the rest into the generated preset, so
   `MT5_EA_LinkCode: "ABC123"` becomes `LinkCode=ABC123` in
   `MQL5/Presets/<preset>.set`.
6. Recreate the container with `docker compose up -d` so the new `[StartUp]`
   block is applied.

## Installer Choice

Fresh installations use the [official MetaQuotes download](https://www.metatrader5.com/en/download).
To use a broker-specific installer, set `MT5_INSTALLER_URL` to its trusted HTTPS
download URL before first boot. Changing the URL leaves existing installations
and saved profiles in place. Use a separate volume to test a different distribution.

The Linux image uses the WineHQ stable branch (Wine 11) on Debian Bookworm with
a `win64` prefix. The image applies the Wine registry compatibility settings
needed by current MT5 installers before installation.

## Running Linux

From `linux/`. The only thing you need on the host to run the container is
Docker with Compose v2 — the image build installs Bun, Wine, and the desktop
runtime itself:

```bash
docker compose up -d --build
```

The Bun commands below are **optional**. They are for local development and for
verifying the app before building the image; you do not need Bun installed on
the host just to run the container:

```bash
bun install
bun test
bun run typecheck
bun run lint
bun run build
```

Useful Linux environment variables:

```text
APP_PORT=17300
NOVNC_PORT=17080
VNC_PORT=15900
LINUX_MT5_CONTAINER_NAME=linux-mt5
MT5_DATA_DIR=/path/to/linux-mt5-data
PUBLIC_NOVNC_URL=http://<host-ip>:17080/vnc.html?autoconnect=1&resize=scale&path=websockify
ENABLE_AUDIO=false
AUTO_INSTALL_MT5=true
MT5_INSTALLER_URL=https://download.terminal.free/cdn/web/metaquotes.ltd/mt5/mt5setup.exe
MT5_INSTALL_WEBVIEW2=false
```

This is a subset. See `linux/README.md` for the full list, including
`AUTO_LAUNCH_MT5`, the optional S3 sync (`S3_SYNC_*`), the Wine/WebView2 timeout
knobs, and `WEBSOCKIFY_HEARTBEAT_SECONDS`.

For multiple MT5 accounts, run multiple Linux containers with different
container names, ports, and `MT5_DATA_DIR` values. Keep each account's autoload
settings in that instance's local override file.

## Windows Fallback

Use `windows/` only when Linux/Wine is not enough. The Windows setup gives full
Windows MT5 compatibility, but it behaves like a VM and will consume much more
RAM.

Set `WINDOWS_PASSWORD` before starting it. When replacing an old Windows VM, use
a fresh Windows data directory because the Docker storage is a bind mount with
the persisted VM disk.

## More Detail

- Linux setup: `linux/README.md`
- Windows setup: `windows/README.md`

## License

Free for non-commercial use — personal, private, internal, educational, and
evaluation use, including modifying and self-hosting your own copy. Commercial
use (reselling or redistributing for a fee, offering it as a paid product or
hosted/managed service, or bundling it into something you monetize) requires a
separate commercial license from the copyright holder. See [`LICENSE`](LICENSE)
for the full terms.
