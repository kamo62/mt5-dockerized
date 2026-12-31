# Handoff

Updated: 2026-12-31 16:17 SAST on MacBookPro

## State

- Branch: `main`
- HEAD: `adf76d4 Merge pull request #12 from kamo62/docs/update-current-state`
- Pushed: yes. The right-click input-guard fix and documentation update are
  being merged through their own PR on top of this commit.
- Dirty: clean after that merge.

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
- Verified: a Selkies browser preview at the same 1512x794 CSS (DPR 2) viewport
  showed the context menu when right-clicked, and the X pointer moved to the
  matching desktop coordinate. The preview client was closed after the check.
- Verified: the new image contains the updated guard, compiles it, and has the
  guard line in `/opt/desktop/session.sh`.
- Verified: live container health is `healthy`, restart count 0; the Wine clip
  window `0x1000001` is 1x1 and unmapped; `input-guard.log` records the two
  right-click recovery tests.
- Unverified: operator browser confirmation after refreshing the page and
  reconnecting. The diagnostic preview client replaced the older primary
  browser connection, so the page must be refreshed.
- Unverified: any trade modification was not submitted.

## Resume

```bash
cd /Users/kamogelo/Code/linux-mt5
git pull
git status --short --branch
```

Server: `ssh -o BatchMode=yes 192.168.0.100` as `kamo`. Deployment directory is
`/home/kamo/mt5-desktop-alpha2`. When a safe no-trade window is agreed, recreate
`HF-MT5-Desktop` to boot the rebuilt image:

```bash
ssh -o BatchMode=yes 192.168.0.100
cd /home/kamo/mt5-desktop-alpha2
docker compose up -d
```

That restarts MT5 and the running EA. A plain container restart also keeps the
updated guard through the writable-layer files. Check
`/config/.local/state/desktop/input-guard.log` for clip-window or right-click
recoveries if clicks fail again.

## Blockers

- None blocking. Do not recreate the container during an active trade unless
  the operator accepts the MT5 restart.
- Note for future diagnosis: `xwd -root` on this Xvfb multi-visual screen hides
  Wine popup windows; use an XGetImage(root) capture (PPM) to inspect the real
  framebuffer.
- No background jobs are being watched beyond the intended live container,
  `xcompmgr` and `input-guard.py`.
