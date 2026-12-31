# Handoff

Updated: 2026-12-31 13:14 SAST on MacBookPro

## State

- Branch: `main`
- HEAD: `68cffaa Merge pull request #11 from kamo62/docs/handoff-20261230`
- Pushed: yes. This documentation refresh is merged through its own PR on top of
  this commit.
- Dirty: clean.

## Done

- Merged PR [#10](https://github.com/kamo62/mt5-dockerized/pull/10) with commit
  `022a16d`: adds `linux/desktop/input-guard.py`, starts it from `session.sh`,
  and includes it in the Docker build context and image.
- The guard unmaps Wine's mapped fullscreen `InputOnly` cursor-clip window when
  it has been idle with no mouse button held. A stale clip window was covering
  the desktop and swallowing clicks, which caused the trade-update failure.
- Rebuilt `linux-mt5-desktop:4.0.0-alpha.2` as image ID
  `sha256:020f56440fcbebca41c4865e7f4ebeb4db46e752a9a9bdd3ee0853cc72e3fd8a`
  on WV-HTPC.
- Preserved rollback tag
  `linux-mt5-desktop:4.0.0-alpha.2-before-input-guard` on `95d218aed0a9`.
- No image tarballs are kept on the SSD. Rollback uses pinned Docker image tags
  and git history; `/var/lib/ssd/mt5-desktop-images` is empty.
- Live container `HF-MT5-Desktop` is healthy and still runs its original image
  `sha256:4d0eca80065d2114b539988aa3a9e483dce1c9eec9ff01054e12884d62c360d9`
  because it was not recreated. The running container has the guard script and
  updated `session.sh` in its writable layer, and `input-guard.py` is running as
  PID 5160. A container restart or recreation also starts the guard from the new
  image.
- Earlier PR [#9](https://github.com/kamo62/mt5-dockerized/pull/9) is included in
  the new image: `xcompmgr -c` and native Retina/Selkies 192 DPI with Wine 150%
  DPI.
- Documentation in `README.md`, `linux/desktop/README.md`, `changelog.md` and
  this file is updated on `main` for the compositor, DPI and input-guard setup.

## Verified vs unverified

- Verified: `bash -n linux/desktop/session.sh` and
  `python3 -m py_compile linux/desktop/input-guard.py` passed; `git diff --check`
  passed for the documentation update.
- Verified: the guard was tested on an isolated Xvfb display with a Wine test
  application calling `ClipCursor`: the mapped 900x600 InputOnly clip window
  `0x800001` was unmapped after 1.5 idle seconds and the next click reached the
  application.
- Verified: live clicks work: switching to the Trade tab succeeded and
  double-clicking ticket 5212452 opened the visible Position dialog; the dialog
  was then closed without changing the trade.
- Verified: `docker compose build desktop` exited 0; the new image contains
  `/opt/desktop/input-guard.py`, compiles it, and has the guard line in
  `/opt/desktop/session.sh`.
- Verified: live container health is `healthy`, restart count 0;
  `xcompmgr -c` is running as PID 5200; the Wine clip window `0x1000001` is 1x1
  and unmapped; `input-guard.log` is empty.
- Unverified: browser/Selkies pointer interaction by the operator after this
  fix; the container has not been recreated to run the new image as a fresh
  container.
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
guard through the patched session files in the running container. Check the guard
log at `/config/.local/state/desktop/input-guard.log` if clicks fail again.

## Blockers

- None blocking. Do not recreate the container during an active trade unless
  the operator accepts the MT5 restart.
- Note for future diagnosis: `xwd -root` on this Xvfb multi-visual screen hides
  Wine popup windows and made dialogs look transparent; use an XGetImage(root)
  capture (PPM) to inspect the real framebuffer.
- No background jobs are being watched beyond the intended live container,
  `xcompmgr` and `input-guard.py`.
