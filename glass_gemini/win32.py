"""Windows helpers: acrylic blur, always-on-top, capture exclusion, global hotkey."""

import ctypes
import threading

from PySide6.QtCore import QObject, Signal

from glass_gemini.config import GLASS_MODE, IS_WIN, TINT

if IS_WIN:
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    dwmapi = ctypes.windll.dwmapi

    class ACCENT_POLICY(ctypes.Structure):
        _fields_ = [
            ("AccentState", ctypes.c_int),
            ("AccentFlags", ctypes.c_int),
            ("GradientColor", ctypes.c_uint),
            ("AnimationId", ctypes.c_int),
        ]

    class WINCOMPATTRDATA(ctypes.Structure):
        _fields_ = [
            ("Attribute", ctypes.c_int),
            ("Data", ctypes.c_void_p),
            ("SizeOfData", ctypes.c_size_t),
        ]


def enable_acrylic(hwnd: int) -> bool:
    """Apply the blur-behind effect chosen by GLASS_MODE. Returns True on success."""
    if not IS_WIN:
        return False
    try:
        state = 0 if GLASS_MODE == "none" else 4
        accent = ACCENT_POLICY(state, 2, TINT, 0)
        data = WINCOMPATTRDATA(
            19,  # WCA_ACCENT_POLICY
            ctypes.cast(ctypes.pointer(accent), ctypes.c_void_p),
            ctypes.sizeof(accent),
        )
        ok = bool(user32.SetWindowCompositionAttribute(wintypes.HWND(hwnd), ctypes.byref(data)))
        # Windows 11 rounded corners (DWMWA_WINDOW_CORNER_PREFERENCE = 33, ROUND = 2)
        pref = ctypes.c_int(2)
        dwmapi.DwmSetWindowAttribute(wintypes.HWND(hwnd), 33, ctypes.byref(pref), ctypes.sizeof(pref))
        return ok
    except Exception:
        return False


def set_topmost(hwnd: int, on: bool) -> None:
    # HWND_TOPMOST = -1, HWND_NOTOPMOST = -2; SWP_NOSIZE|SWP_NOMOVE|SWP_NOACTIVATE
    user32.SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(-1 if on else -2), 0, 0, 0, 0, 0x0013)


def disable_power_throttling() -> None:
    """Opt this process out of Windows 11 EcoQoS / efficiency mode.

    Windows throttles processes the user has never interacted with (timers coalesced,
    threads parked on efficiency cores), which stalls auto mode until the overlay is
    clicked once. Best-effort: silently ignored on older Windows.
    """
    if not IS_WIN:
        return

    class PROCESS_POWER_THROTTLING_STATE(ctypes.Structure):
        _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG), ("StateMask", wintypes.ULONG)]

    ProcessPowerThrottling = 4
    EXECUTION_SPEED, IGNORE_TIMER_RESOLUTION = 0x1, 0x4
    # ControlMask = which policies we manage; StateMask = 0 means "turn them off".
    state = PROCESS_POWER_THROTTLING_STATE(1, EXECUTION_SPEED | IGNORE_TIMER_RESOLUTION, 0)
    current_process = wintypes.HANDLE(-1)  # GetCurrentProcess() pseudo-handle
    try:
        ctypes.windll.kernel32.SetProcessInformation(
            current_process, ProcessPowerThrottling, ctypes.byref(state), ctypes.sizeof(state)
        )
    except Exception:
        pass


def exclude_from_capture(hwnd: int) -> bool:
    """Hide this window from screenshots / screen share (Win10 2004+). Returns True on success."""
    if not IS_WIN:
        return False
    WDA_EXCLUDEFROMCAPTURE = 0x11
    return bool(user32.SetWindowDisplayAffinity(wintypes.HWND(hwnd), WDA_EXCLUDEFROMCAPTURE))


class HotkeyListener(QObject):
    """Global Ctrl+Alt+<key> hotkeys via RegisterHotKey on a background thread."""

    pressed = Signal()  # Ctrl+Alt+G: show / hide
    auto_pressed = Signal()  # Ctrl+Alt+A: toggle auto screenshots

    def start(self) -> None:
        if IS_WIN:
            threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        MOD_ALT, MOD_CONTROL, MOD_NOREPEAT, WM_HOTKEY = 0x1, 0x2, 0x4000, 0x0312
        signals = {1: ("G", self.pressed), 2: ("A", self.auto_pressed)}
        active = {}
        for hid, (key, sig) in signals.items():
            if user32.RegisterHotKey(None, hid, MOD_ALT | MOD_CONTROL | MOD_NOREPEAT, ord(key)):
                active[hid] = sig
            else:
                print(f"Ctrl+Alt+{key} is already in use by another app; that hotkey is disabled.")
        if not active:
            return
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY and msg.wParam in active:
                active[msg.wParam].emit()
