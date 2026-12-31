#!/usr/bin/env python3
"""Keep Wine pointer input usable on the desktop.

The guard handles these Wine/Selkies issues:

* A stale Wine cursor-clip window is unmapped so it does not swallow clicks.
* A right-button press that never receives its release (seen with macOS
  tap-to-click two-finger taps) is released so the menu can open.
* Control-click is translated to a right click so macOS Control-click opens
  context menus even when the browser does not send a right-button event.
* MT5 dialogs missing their X11 window are reported only. Never dismiss them.
"""
import ctypes
import re
import subprocess
import threading
import time
from ctypes import (
    POINTER,
    Structure,
    byref,
    c_int,
    c_long,
    c_ubyte,
    c_uint,
    c_ulong,
    c_void_p,
)

InputOnly = 2
IsViewable = 2
ButtonMask = 0xFF00
LeftButtonMask = 1 << 8
RightButtonMask = 1 << 10
RightButton = 3
ControlL = 0xFFE3
ControlR = 0xFFE4
RightStuckDelay = 0.25
PollInterval = 0.02
ClipCheckInterval = 0.5


class XWindowAttributes(Structure):
    _fields_ = [
        ("x", c_int),
        ("y", c_int),
        ("width", c_int),
        ("height", c_int),
        ("border_width", c_int),
        ("depth", c_int),
        ("visual", c_void_p),
        ("root", c_ulong),
        ("class_", c_int),
        ("bit_gravity", c_int),
        ("win_gravity", c_int),
        ("backing_store", c_int),
        ("backing_planes", c_ulong),
        ("backing_pixel", c_ulong),
        ("save_under", c_int),
        ("colormap", c_ulong),
        ("map_installed", c_int),
        ("map_state", c_int),
        ("all_event_masks", c_long),
        ("your_event_mask", c_long),
        ("do_not_propagate_mask", c_long),
        ("override_redirect", c_int),
        ("screen", c_void_p),
    ]


ErrorHandler = ctypes.CFUNCTYPE(c_int, c_void_p, c_void_p)


def report_missing_dialogs(scans):
    """Ignore transient window recreation and report each incident once."""
    previous = set()
    reported = set()
    for line in scans:
        # Wine can also write diagnostics. Never copy arbitrary text into alerts.
        tokens = line.split()
        if not all(re.fullmatch(r"[0-9]+:[0-9a-fA-F]+", token) for token in tokens):
            previous.clear()
            continue
        current = set(tokens)
        reported.intersection_update(current)
        for identity in current.intersection(previous) - reported:
            pid, hwnd = identity.split(":")
            print(
                time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                f"possible orphaned MT5 dialog pid={pid} hwnd=0x{hwnd} "
                "missing X11 window (log only)",
                flush=True,
            )
            reported.add(identity)
        previous = current


def watch_dialogs():
    # Keep Wine startup and blocking reads off the pointer polling loop.
    while True:
        try:
            with subprocess.Popen(
                ["/opt/desktop/mt5.sh", "watch-dialogs"],
                stdout=subprocess.PIPE,
                encoding="ascii",
                errors="replace",
            ) as probe:
                report_missing_dialogs(probe.stdout)
            if probe.returncode:
                print(f"dialog probe exited with status {probe.returncode}", flush=True)
        except OSError as error:
            print(f"dialog probe unavailable: {error}", flush=True)
        time.sleep(10)


def main():
    x = ctypes.CDLL("libX11.so.6")
    x.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x.XOpenDisplay.restype = c_void_p
    x.XDefaultRootWindow.argtypes = [c_void_p]
    x.XDefaultRootWindow.restype = c_ulong
    x.XQueryTree.argtypes = [
        c_void_p,
        c_ulong,
        POINTER(c_ulong),
        POINTER(c_ulong),
        POINTER(POINTER(c_ulong)),
        POINTER(c_uint),
    ]
    x.XFree.argtypes = [c_void_p]
    x.XGetWindowAttributes.argtypes = [c_void_p, c_ulong, POINTER(XWindowAttributes)]
    x.XQueryPointer.argtypes = [
        c_void_p,
        c_ulong,
        POINTER(c_ulong),
        POINTER(c_ulong),
        POINTER(c_int),
        POINTER(c_int),
        POINTER(c_int),
        POINTER(c_int),
        POINTER(c_uint),
    ]
    x.XQueryKeymap.argtypes = [c_void_p, POINTER(c_ubyte)]
    x.XKeysymToKeycode.argtypes = [c_void_p, c_ulong]
    x.XKeysymToKeycode.restype = c_ubyte
    x.XUnmapWindow.argtypes = [c_void_p, c_ulong]
    x.XSync.argtypes = [c_void_p, c_int]
    x.XSetErrorHandler.argtypes = [ErrorHandler]
    x.XSetErrorHandler.restype = c_void_p

    xtst = None
    try:
        xtst = ctypes.CDLL("libXtst.so.6")
        xtst.XTestFakeButtonEvent.argtypes = [c_void_p, c_uint, c_int, c_ulong]
        xtst.XTestFakeButtonEvent.restype = c_int
    except OSError:
        pass

    errors = ErrorHandler(lambda _display, _event: 0)
    x.XSetErrorHandler(errors)

    display = x.XOpenDisplay(None)
    if not display:
        return 1
    threading.Thread(target=watch_dialogs, daemon=True).start()
    root = x.XDefaultRootWindow(display)
    ctrl_codes = [
        code
        for code in (
            x.XKeysymToKeycode(display, ControlL),
            x.XKeysymToKeycode(display, ControlR),
        )
        if code
    ]
    first_idle = {}
    right_down_since = None
    last_right_release = 0.0
    prev_left = False
    ctrl_click = False
    next_clip_check = 0.0
    warned_xtst = False

    while True:
        now = time.monotonic()
        mask = 0
        root_ret = c_ulong()
        child_ret = c_ulong()
        rx = c_int()
        ry = c_int()
        wx = c_int()
        wy = c_int()
        state = c_uint()
        if x.XQueryPointer(
            display,
            root,
            byref(root_ret),
            byref(child_ret),
            byref(rx),
            byref(ry),
            byref(wx),
            byref(wy),
            byref(state),
        ):
            mask = state.value
        buttons = mask & ButtonMask

        if xtst is not None:
            if mask & RightButtonMask:
                if right_down_since is None:
                    right_down_since = now
                elif now - right_down_since >= RightStuckDelay and now - last_right_release >= 0.5:
                    print("releasing stuck right mouse button", flush=True)
                    xtst.XTestFakeButtonEvent(display, RightButton, 0, 0)
                    x.XSync(display, 0)
                    last_right_release = now
            else:
                right_down_since = None
                last_right_release = 0.0

            keys = (c_ubyte * 32)()
            x.XQueryKeymap(display, keys)
            ctrl = any(keys[code >> 3] & (1 << (code & 7)) for code in ctrl_codes)
            left = bool(mask & LeftButtonMask)
            if left and not prev_left:
                ctrl_click = ctrl
            elif prev_left and not left:
                if ctrl_click and ctrl:
                    print("sending right click for Ctrl+left click", flush=True)
                    xtst.XTestFakeButtonEvent(display, RightButton, 1, 0)
                    xtst.XTestFakeButtonEvent(display, RightButton, 0, 0)
                    x.XSync(display, 0)
                    right_down_since = None
                ctrl_click = False
            prev_left = left
        elif not warned_xtst:
            print("libXtst unavailable; right-click recovery disabled", flush=True)
            warned_xtst = True

        if now >= next_clip_check:
            next_clip_check = now + ClipCheckInterval
            r = c_ulong()
            p = c_ulong()
            children = POINTER(c_ulong)()
            count = c_uint()
            current = set()
            if x.XQueryTree(display, root, byref(r), byref(p), byref(children), byref(count)):
                for i in range(count.value):
                    win = children[i]
                    attrs = XWindowAttributes()
                    if not x.XGetWindowAttributes(display, win, byref(attrs)):
                        continue
                    stale = (
                        attrs.class_ == InputOnly
                        and attrs.depth == 0
                        and attrs.override_redirect
                        and attrs.map_state == IsViewable
                        and (attrs.width > 1 or attrs.height > 1)
                    )
                    if not stale:
                        continue
                    current.add(win)
                    if buttons:
                        first_idle.pop(win, None)
                        continue
                    started = first_idle.setdefault(win, now)
                    if now - started >= 1.5:
                        print(
                            f"unmapping stale cursor clip window {win:#x} "
                            f"{attrs.width}x{attrs.height}",
                            flush=True,
                        )
                        x.XUnmapWindow(display, win)
                        x.XSync(display, 0)
                        first_idle.pop(win, None)
                        current.discard(win)
                if children:
                    x.XFree(children)
            for win in list(first_idle):
                if win not in current:
                    first_idle.pop(win, None)

        time.sleep(PollInterval)


if __name__ == "__main__":
    raise SystemExit(main())
