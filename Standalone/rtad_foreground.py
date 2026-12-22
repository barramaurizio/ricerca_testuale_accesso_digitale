# -*- coding: utf-8 -*-
"""La finestra appena aperta viene in primo piano una volta.

Il focus va sul primo controllo, e solo se non c'è già una domanda.
Lo scarico e la stampa, che si aggiornano da soli, non passano di qui.
Il ritorno sulla chat non usa questa strada: quella finestra è già aperta.
"""
import ctypes

import wx

_SKIP_NAMES = {"MediaDownloadFrame"}
_lock_saved = None
_lock_gen = 0


def skip_window(win) -> bool:
    """Vero per lo scarico, per la stampa di Windows e per le finestre non di RTAD."""
    if win is None:
        return True
    try:
        if getattr(win, "_rtad_no_foreground", False):
            return True
    except Exception:
        return True
    try:
        name = win.__class__.__name__ or ""
    except Exception:
        name = ""
    if name in _SKIP_NAMES or "Print" in name:
        return True
    try:
        mod = win.__class__.__module__ or ""
    except Exception:
        mod = ""
    if mod.startswith("wx"):
        return True
    if (
        "ricerca_testuale" in mod
        or mod.startswith("rtad_")
        or mod in ("app_gui", "__main__")
        or getattr(win, "_rtad_frame", False)
    ):
        return False
    return True


def _modal_question(ignore=None):
    try:
        windows = list(wx.GetTopLevelWindows())
    except Exception:
        return None
    for win in windows:
        if win is ignore:
            continue
        try:
            if not win.IsShown():
                continue
            if isinstance(win, wx.Dialog) and (win.IsModal() or getattr(win, "_rtad_question", False)):
                return win
            if getattr(win, "_rtad_question", False):
                return win
        except Exception:
            continue
    return None


def _hwnd(win):
    try:
        return int(win.GetHandle() or 0)
    except Exception:
        return 0


def _real_control(ctrl) -> bool:
    if ctrl is None:
        return False
    try:
        if not ctrl.IsShown() or not ctrl.IsEnabled():
            return False
        if isinstance(
            ctrl,
            (wx.Frame, wx.Dialog, wx.Panel, wx.StaticText, wx.StaticBox, wx.StaticBitmap),
        ):
            return False
        return bool(ctrl.AcceptsFocus())
    except Exception:
        return False


def _focus_is_on(win) -> bool:
    try:
        focus = wx.Window.FindFocus()
    except Exception:
        return False
    if not _real_control(focus):
        return False
    try:
        return focus.GetTopLevelParent() is win
    except Exception:
        return False


def _first_control(win):
    found = []

    def walk(parent):
        try:
            children = parent.GetChildren()
        except Exception:
            return
        for child in children:
            if _real_control(child):
                found.append(child)
                return
            walk(child)
            if found:
                return

    walk(win)
    return found[0] if found else None


def _hold_foreground_lock():
    """Per due secondi Windows lascia passare la finestra appena aperta."""
    global _lock_saved, _lock_gen
    user32 = ctypes.windll.user32
    if _lock_saved is None:
        old = ctypes.c_uint(0)
        user32.SystemParametersInfoW(0x2000, 0, ctypes.byref(old), 0)
        _lock_saved = int(old.value)
    user32.SystemParametersInfoW(0x2001, 0, 0, 2)
    _lock_gen += 1
    token = _lock_gen

    def _restore(token=token):
        global _lock_saved
        if token != _lock_gen or _lock_saved is None:
            return
        value = _lock_saved
        _lock_saved = None
        try:
            ctypes.windll.user32.SystemParametersInfoW(0x2001, value, 0, 2)
        except Exception:
            pass

    try:
        wx.CallLater(2000, _restore)
    except Exception:
        _restore()


def _window_on_top(user32, hwnd, insert_after):
    proto = ctypes.WINFUNCTYPE(
        ctypes.c_bool,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_uint,
    )
    setpos = proto(("SetWindowPos", user32))
    flags = 0x0001 | 0x0002 | 0x0040
    setpos(int(hwnd), int(insert_after), 0, 0, 0, 0, flags)


def _pid_of(hwnd):
    if not hwnd:
        return 0
    pid = ctypes.c_ulong()
    ctypes.windll.user32.GetWindowThreadProcessId(int(hwnd), ctypes.byref(pid))
    return int(pid.value)


def _place_on_same_screen(win, fg):
    """La finestra nuova sta sullo stesso schermo di quella che stai usando."""
    if not fg:
        return

    class RECT(ctypes.Structure):
        _fields_ = [
            ("left", ctypes.c_long),
            ("top", ctypes.c_long),
            ("right", ctypes.c_long),
            ("bottom", ctypes.c_long),
        ]

    rect = RECT()
    if not ctypes.windll.user32.GetWindowRect(int(fg), ctypes.byref(rect)):
        return
    try:
        width, height = win.GetSize()
    except Exception:
        return
    area_w = max(0, int(rect.right) - int(rect.left))
    area_h = max(0, int(rect.bottom) - int(rect.top))
    x = int(rect.left) + max(0, (area_w - int(width)) // 2)
    y = int(rect.top) + max(0, (area_h - int(height)) // 2)
    try:
        win.SetPosition((x, y))
    except Exception:
        pass


def _send_alt():
    """Un Alt che Windows conta. Senza questo, Firefox non cede il posto."""
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)

        class KEYBDINPUT(ctypes.Structure):
            _fields_ = [
                ("wVk", ctypes.c_ushort),
                ("wScan", ctypes.c_ushort),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.c_ulonglong),
            ]

        class MOUSEINPUT(ctypes.Structure):
            _fields_ = [
                ("dx", ctypes.c_long),
                ("dy", ctypes.c_long),
                ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.c_ulonglong),
            ]

        class HARDWAREINPUT(ctypes.Structure):
            _fields_ = [
                ("uMsg", ctypes.c_ulong),
                ("wParamL", ctypes.c_ushort),
                ("wParamH", ctypes.c_ushort),
            ]

        class INPUT(ctypes.Structure):
            class _U(ctypes.Union):
                _fields_ = [
                    ("ki", KEYBDINPUT),
                    ("mi", MOUSEINPUT),
                    ("hi", HARDWAREINPUT),
                ]

            _anonymous_ = ("u",)
            _fields_ = [("type", ctypes.c_ulong), ("u", _U)]

        seq = (INPUT * 2)()
        seq[0].type = 1
        seq[0].ki = KEYBDINPUT(0x12, 0, 0, 0, 0)
        seq[1].type = 1
        seq[1].ki = KEYBDINPUT(0x12, 0, 0x0002, 0, 0)
        return int(user32.SendInput(2, ctypes.byref(seq), ctypes.sizeof(INPUT)) or 0) == 2
    except Exception:
        return False


def _app_activate(hwnd):
    """La shell di Windows porta davanti questa finestra, non un'altra dello stesso processo."""
    try:
        import win32com.client
        shell = win32com.client.Dispatch("WScript.Shell")
        title = ctypes.create_unicode_buffer(512)
        ctypes.windll.user32.GetWindowTextW(int(hwnd), title, 512)
        if title.value and shell.AppActivate(title.value):
            return int(ctypes.windll.user32.GetForegroundWindow() or 0) == int(hwnd)
    except Exception:
        return False
    return False


def _detach_later(pairs, delay=200):
    def _go(pairs=tuple(pairs)):
        user32 = ctypes.windll.user32
        for left, right in pairs:
            try:
                user32.AttachThreadInput(int(left), int(right), False)
            except Exception:
                pass

    try:
        wx.CallLater(int(delay), _go)
    except Exception:
        _go()


def _finish_foreground(win, hwnd, pairs):
    """Dopo l'Alt, un attimo dopo: ora Windows lascia passare."""
    user32 = ctypes.windll.user32
    try:
        try:
            if not win:
                return
        except Exception:
            return
        if int(user32.GetForegroundWindow() or 0) == int(hwnd):
            _drop_topmost(hwnd)
            return
        if user32.IsIconic(int(hwnd)):
            user32.ShowWindow(int(hwnd), 9)
        else:
            user32.ShowWindow(int(hwnd), 5)
        user32.BringWindowToTop(int(hwnd))
        user32.SetForegroundWindow(int(hwnd))
        if int(user32.GetForegroundWindow() or 0) == int(hwnd):
            _drop_topmost(hwnd)
            return
        _window_on_top(user32, hwnd, -1)
        user32.SetForegroundWindow(int(hwnd))
        user32.BringWindowToTop(int(hwnd))
        if int(user32.GetForegroundWindow() or 0) == int(hwnd) or _app_activate(hwnd):
            _drop_topmost(hwnd)
        else:
            try:
                wx.CallLater(1200, _drop_topmost, hwnd)
            except Exception:
                _drop_topmost(hwnd)
    except Exception:
        _drop_topmost(hwnd)
    finally:
        if pairs:
            _detach_later(pairs)


def _drop_topmost(hwnd):
    try:
        _window_on_top(ctypes.windll.user32, int(hwnd), -2)
    except Exception:
        pass


def _force_foreground(win):
    """Una volta, anche se un'altra finestra di Windows è davanti."""
    try:
        if win.IsIconized():
            win.Iconize(False)
    except Exception:
        pass
    try:
        win.Raise()
    except Exception:
        pass
    hwnd = _hwnd(win)
    if not hwnd:
        return
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    try:
        fg = int(user32.GetForegroundWindow() or 0)
    except Exception:
        fg = 0
    if fg == hwnd:
        return
    other = bool(fg) and _pid_of(fg) != int(kernel32.GetCurrentProcessId() or 0)
    if other:
        _place_on_same_screen(win, fg)
    fg_thread = 0
    our_thread = 0
    pairs = []
    try:
        _hold_foreground_lock()
        if fg:
            fg_thread = int(user32.GetWindowThreadProcessId(fg, None) or 0)
        our_thread = int(kernel32.GetCurrentThreadId() or 0)
        if fg_thread and our_thread and fg_thread != our_thread:
            if user32.AttachThreadInput(fg_thread, our_thread, True):
                pairs.append((fg_thread, our_thread))
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)
        else:
            user32.ShowWindow(hwnd, 5)
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        try:
            user32.SetActiveWindow(hwnd)
        except Exception:
            pass
        if int(user32.GetForegroundWindow() or 0) == hwnd:
            _drop_topmost(hwnd)
            return
        if other and not getattr(win, "_rtad_alt_sent", False):
            try:
                win._rtad_alt_sent = True
            except Exception:
                pass
            _send_alt()
            kept = list(pairs)
            pairs = []
            try:
                wx.CallLater(150, _finish_foreground, win, hwnd, kept)
            except Exception:
                _finish_foreground(win, hwnd, kept)
            return
        _window_on_top(user32, hwnd, -1)
        user32.SetForegroundWindow(hwnd)
        user32.BringWindowToTop(hwnd)
        if int(user32.GetForegroundWindow() or 0) == hwnd or (
            other and _app_activate(hwnd)
        ):
            _drop_topmost(hwnd)
        else:
            try:
                wx.CallLater(1200, _drop_topmost, hwnd)
            except Exception:
                _drop_topmost(hwnd)
    except Exception:
        _drop_topmost(hwnd)
    finally:
        if pairs:
            _detach_later(pairs)


def still_behind(win):
    """True se la finestra non è davanti. In quel caso la barra lampeggia."""
    try:
        hwnd = int(_hwnd(win) or 0)
    except Exception:
        return False
    try:
        fg = int(ctypes.windll.user32.GetForegroundWindow() or 0)
    except Exception:
        return False
    if not hwnd or fg == hwnd:
        return False
    try:
        class FLASHWINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", ctypes.c_uint),
                ("hwnd", ctypes.c_void_p),
                ("dwFlags", ctypes.c_uint),
                ("uCount", ctypes.c_uint),
                ("dwTimeout", ctypes.c_uint),
            ]

        info = FLASHWINFO()
        info.cbSize = ctypes.sizeof(info)
        info.hwnd = hwnd
        info.dwFlags = 0x00000003
        info.uCount = 6
        info.dwTimeout = 0
        ctypes.windll.user32.FlashWindowEx(ctypes.byref(info))
    except Exception:
        pass
    return True


def present_opened(win, yield_to_modal=None):
    """Porta davanti la finestra appena aperta. False se resta la domanda."""
    if skip_window(win):
        return False
    try:
        if not win:
            return False
    except Exception:
        return False
    other = _modal_question(win)
    if other is not None:
        if yield_to_modal is not None:
            try:
                yield_to_modal(win)
            except Exception:
                pass
        else:
            try:
                other.Raise()
                other.SetFocus()
            except Exception:
                pass
        return False
    _force_foreground(win)
    try:
        hwnd = _hwnd(win)
        fg = int(ctypes.windll.user32.GetForegroundWindow() or 0)
    except Exception:
        hwnd, fg = 0, 0
    tries = int(getattr(win, "_rtad_fg_tries", 0) or 0)
    same_process_other = bool(
        fg
        and hwnd
        and fg != hwnd
        and _pid_of(fg) == int(ctypes.windll.kernel32.GetCurrentProcessId() or 0)
    )
    if hwnd and fg != hwnd and tries < 2 and not same_process_other:
        try:
            win._rtad_fg_tries = tries + 1
            wx.CallLater(400, present_opened, win, yield_to_modal)
        except Exception:
            pass
    if not _focus_is_on(win):
        ctrl = _first_control(win)
        if ctrl is not None:
            try:
                ctrl.SetFocus()
            except Exception:
                pass
    try:
        win._rtad_foreground_done = True
    except Exception:
        pass
    return True
