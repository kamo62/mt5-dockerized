# Handoff

Updated 31 December 2026 on MacBookPro

## State

- Commit `ec9b348` includes the right-click guard from
  [PR #13](https://github.com/kamo62/mt5-dockerized/pull/13).
- The tested server image with the dialog detector is
  `linux-mt5-desktop:dialog-guard-aaab451ca6e6`. The live
  Compose tag remains unchanged. The running container still has
  the PR #13 guard and a launcher from before the Wine DPI change.

## Position editor recovery

On 30 December a diagnostic `xdotool windowclose` destroyed the Position
editor's X11 window. Wine kept the Windows dialog open. On 31 December
Chrome showed the context menu but **Modify or Delete** failed to display
the editor. A read-only Win32 check found a visible MT5-owned `#32770`
dialog with no `__wine_x11_whole_window` property. The MT5 owner retained
its mapping.

Never use `xdotool windowclose`, `windowkill` or `XDestroyWindow` on Wine
windows. Use Escape or the dialog's title-bar X. For a confirmed orphan,
follow [safe dialog handling and recovery](linux/desktop/README.md#safe-dialog-handling-and-recovery).
Revalidate the live dialog before any native `WM_CLOSE`. Never reuse a
previous process ID or handle to target a window.

The previous recovery dismissed only the verified orphan through Wine.
The Position editor then opened and closed twice in the operator's Chrome
tab. No trade was submitted. MT5 and the EA stayed running. The temporary
mouse and window recorders were stopped.

The new guard logs `possible orphaned MT5 dialog` to
`/config/.local/state/desktop/input-guard.log`. It performs no automatic
dialog recovery. The probe uses a Wine 11 X11 property, so repeat the
isolated check when changing Wine versions.

## Done

- Merged PR [#10](https://github.com/kamo62/mt5-dockerized/pull/10) with commit
  `022a16d`: adds `linux/desktop/input-guard.py`, starts it from `session.sh`,
  and includes it in the Docker build context and image.
- Extended `input-guard.py` on 2026-12-31 to also release a right-button press
  that never receives its release (macOS tap-to-click two-finger taps) and to
  translate macOS Control-click to a right click. Context menus open on the
  right-button release in MT5, so a missing release previously blocked the menu.
- Rebuilt `linux-mt5-desktop:4.0.0-alpha.2` as image ID
  `sha256:6f714821ddc53b740b8d3b1f5be65c0d0df5e6852a9d15fa79f07e6ee8b1aac5`.
- Preserved rollback tags:
  `linux-mt5-desktop:4.0.0-alpha.2-before-right-click-guard` on
  `020f56440fcb`, and `linux-mt5-desktop:4.0.0-alpha.2-before-input-guard` on
  `95d218aed0a9`.
- No image tarballs are kept on the SSD. Rollback uses pinned Docker image tags
  and git history; `/var/lib/ssd/mt5-desktop-images` is empty.
- Live container `HF-MT5-Desktop` is healthy and still runs its original image
  `sha256:4d0eca80065d2114b539988aa3a9e483dce1c9eec9ff01054e12884d62c360d9`
  because it was not recreated. Its `/opt/desktop/input-guard.py` and
  `session.sh` were updated in the writable layer, and the updated guard is
  running as PID 90179. A container restart or recreation also starts the guard
  from the updated files or new image.
- Earlier PR [#9](https://github.com/kamo62/mt5-dockerized/pull/9) is included in
  the new image: `xcompmgr -c` and native Retina/Selkies 192 DPI with Wine 150%
  DPI.

## Verified vs unverified

- Verified: `bash -n linux/desktop/session.sh`,
  `python3 -m py_compile linux/desktop/input-guard.py` and `git diff --check`
  passed.
- Verified: the clip-window guard was tested on an isolated Xvfb display with a
  Wine test application calling `ClipCursor`: the mapped 900x600 InputOnly clip
  window `0x800001` was unmapped after 1.5 idle seconds and the next click
  reached the application.
- Verified: live X tests confirmed a right-button press without a release was
  released by the guard and produced a mapped `276x650` context menu; a
  Control+left click also produced the context menu via the guard.
- Verified the detector in an isolated amd64 image with Wine 11, Xvfb, a
  fresh prefix and a dummy terminal. The healthy dialog produced no warning.
  Removing only the test dialog's mapping produced one warning across
  repeated scans. The dialog stayed open and the test restored its mapping.
  The probe exited after the dummy terminal closed.
- The detector has not been tested against a live trading account. Do not
  deliberately orphan a real dialog to test it.

## Resume

```bash
cd /Users/kamogelo/Code/linux-mt5
git status --short --branch
git diff HEAD --stat
```

Server: `ssh -o BatchMode=yes 192.168.0.100` as `kamo`. Deployment directory is
`/home/kamo/mt5-desktop-alpha2`. A plain restart will not install the
detector. For an authorised rollout, sync the reviewed desktop build context
including `.dockerignore` and `dialog-probe.c`, preserve server-local settings,
and validate Compose. Recreate only in an agreed window as this restarts
MT5 and the EA. Check the guard log and the running probe after MT5 opens.

## Blockers

- None blocking. Do not recreate the container during an active trade unless
  the operator accepts the MT5 restart.
- Note for future diagnosis: `xwd -root` on this Xvfb multi-visual screen hides
  Wine popup windows; use an XGetImage(root) capture (PPM) to inspect the real
  framebuffer.
- No background jobs are being watched beyond the intended live container,
  `xcompmgr` and `input-guard.py`.
