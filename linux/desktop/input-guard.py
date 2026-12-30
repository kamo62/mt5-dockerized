#!/usr/bin/env python3
"""Clear a stale Wine X11 cursor-clip window.

Wine's X11 driver confines the pointer with a full-screen InputOnly window.
If the Windows application or thread that started the clip goes away without
releasing it, the window stays above MT5 and swallows pointer input. Unmap it
once it has been idle with no mouse button held so clicks reach MT5 again.
"""
import ctypes
import time
from ctypes import POINTER, Structure, byref, c_int, c_long, c_uint, c_ulong, c_void_p

InputOnly = 2
IsViewable = 2
ButtonMask = 0xFF00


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
    x.XUnmapWindow.argtypes = [c_void_p, c_ulong]
    x.XSync.argtypes = [c_void_p, c_int]
    x.XSetErrorHandler.argtypes = [ErrorHandler]
    x.XSetErrorHandler.restype = c_void_p

    errors = ErrorHandler(lambda _display, _event: 0)
    x.XSetErrorHandler(errors)

    display = x.XOpenDisplay(None)
    if not display:
        return 1
    root = x.XDefaultRootWindow(display)
    first_idle = {}

    while True:
        buttons = 0
        root_ret = c_ulong()
        child_ret = c_ulong()
        rx = c_int()
        ry = c_int()
        wx = c_int()
        wy = c_int()
        mask = c_uint()
        if x.XQueryPointer(
            display,
            root,
            byref(root_ret),
            byref(child_ret),
            byref(rx),
            byref(ry),
            byref(wx),
            byref(wy),
            byref(mask),
        ):
            buttons = mask.value & ButtonMask

        r = c_ulong()
        p = c_ulong()
        children = POINTER(c_ulong)()
        count = c_uint()
        now = time.monotonic()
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
        time.sleep(0.5)


if __name__ == "__main__":
    raise SystemExit(main())
