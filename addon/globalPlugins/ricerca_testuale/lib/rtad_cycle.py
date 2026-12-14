# -*- coding: utf-8 -*-
"""Ctrl+Tab tra finestre dello stesso tipo.

Vale solo se il focus è già in RTAD: non è un tasto globale.
Alt+Tab resta quello di Windows.
Ctrl+Maiusc+Tab torna alla precedente.
Un clic sulla finestra, o sulla sua icona, porta davanti quella.
Ctrl+T, in una finestra che lo permette, ne apre un'altra vuota dello stesso tipo.
"""
from __future__ import annotations

import ctypes
import re
import sys
import time

import wx

SOLO = "C'è solo questa finestra."
_COUNT = re.compile(r" — \d+ di \d+\.$")
_PLAIN_STATUS = {"", "Stato.", "Stato"}
_APP_GUI_NAMES = {
    "MainWindow",
    "SearchFrame",
    "WhatsNewFrame",
    "PracticalGuideFrame",
    "ShortcutsFrame",
    "DocumentStructureFrame",
    "GeminiChatFrame",
    "GeminiChatHistoryDialog",
    "ImageInfoFrame",
    "MediaDownloadFrame",
    "EmlViewerFrame",
    "MboxViewerFrame",
    "_Choice",
}

_speaker = None
_wrapped = False
_stamps: dict[int, int] = {}
_stamp_n = 0
_hwnds: set[int] = set()
_spoke_at = 0.0
_spoke_id = 0
_go_at = 0.0
_another_at = 0.0
_hook = None
_hook_proc = None
_user32 = None


def step_index(index: int, count: int, backward: bool):
    """Indice della finestra successiva, o None se non c'è un giro."""
    if count < 2 or index < 0 or index >= count:
        return None
    step = -1 if backward else 1
    return (index + step) % count


def base_title(title: str) -> str:
    return _COUNT.sub("", title or "").strip() or "Finestra"


def titled(base: str, index: int, count: int) -> str:
    base = base_title(base)
    if count < 2:
        return base
    return f"{base} — {index + 1} di {count}."


def arrival_phrase(base: str, index: int, count: int) -> str:
    if count < 2:
        return SOLO
    return titled(base, index, count)


def looks_like_rtad(win) -> bool:
    if win is None:
        return False
    try:
        if getattr(win, "_rtad_no_cycle", False) or getattr(win, "_rtad_question", False):
            return False
        if isinstance(win, wx.Dialog):
            return False
        mod = win.__class__.__module__ or ""
        name = win.__class__.__name__ or ""
    except Exception:
        return False
    if getattr(win, "_rtad_frame", False):
        return True
    if mod.startswith("wx"):
        return False
    if "ricerca_testuale" in mod or mod.startswith("rtad_") or mod == "app_gui":
        return True
    if mod == "__main__" and name in _APP_GUI_NAMES:
        return True
    return False


def _alive(win) -> bool:
    try:
        return bool(win) and bool(win.IsShown())
    except Exception:
        return False


def _kind(win):
    cls = win.__class__
    return (cls.__module__, cls.__name__)


def _stamp(win) -> int:
    global _stamp_n
    key = id(win)
    if key not in _stamps:
        _stamp_n += 1
        _stamps[key] = _stamp_n
    return _stamps[key]


def _tops():
    try:
        return list(wx.GetTopLevelWindows())
    except Exception:
        return []


def siblings(win):
    if not looks_like_rtad(win) or not _alive(win):
        return []
    kind = _kind(win)
    found = []
    for other in _tops():
        if not _alive(other) or not looks_like_rtad(other):
            continue
        try:
            if _kind(other) != kind:
                continue
        except Exception:
            continue
        found.append(other)
    found.sort(key=_stamp)
    return found


def _apply_titles(group):
    count = len(group)
    titles = []
    for index, win in enumerate(group):
        try:
            raw = win.GetTitle() or ""
        except Exception:
            titles.append("")
            continue
        base = base_title(raw)
        want = titled(base, index, count)
        if raw != want:
            try:
                win.SetTitle(want)
            except Exception:
                pass
        titles.append(want if count >= 2 else base)
    return titles


def _modal_blocks() -> bool:
    for win in _tops():
        try:
            if isinstance(win, wx.Dialog) and win.IsShown() and win.IsModal():
                return True
        except Exception:
            continue
    return False


def _focused_top():
    try:
        focus = wx.Window.FindFocus()
    except Exception:
        focus = None
    if focus is None:
        return None
    try:
        return focus.GetTopLevelParent()
    except Exception:
        return None


def _cycle_label(text: str) -> bool:
    text = (text or "").strip()
    if text in _PLAIN_STATUS or text == SOLO:
        return True
    return bool(re.search(r"\d+ di \d+\.$", text))


def _show_status(win, phrase: str) -> None:
    for attr in ("status", "lbl_status"):
        ctrl = getattr(win, attr, None)
        if ctrl is None or not hasattr(ctrl, "SetLabel"):
            continue
        try:
            current = (ctrl.GetLabel() or "").strip()
        except Exception:
            return
        if not _cycle_label(current):
            return
        try:
            ctrl.SetLabel(phrase)
            if hasattr(ctrl, "Wrap"):
                ctrl.Wrap(900)
        except Exception:
            pass
        return


def _say(win, phrase: str) -> None:
    global _spoke_at, _spoke_id
    phrase = (phrase or "").strip()
    if not phrase:
        return
    _spoke_at = time.monotonic()
    _spoke_id = id(win)
    said = False
    for attr in ("speaker", "_speaker", "_speak", "speak"):
        fn = getattr(win, attr, None)
        if not callable(fn):
            continue
        try:
            fn(phrase)
            said = True
            break
        except Exception:
            continue
    if not said and callable(_speaker):
        try:
            _speaker(phrase, force=True)
        except TypeError:
            try:
                _speaker(phrase)
            except Exception:
                pass
        except Exception:
            pass
    _show_status(win, phrase)


def _just_spoken(win) -> bool:
    return id(win) == _spoke_id and (time.monotonic() - _spoke_at) < 0.45


def _alt_held() -> bool:
    try:
        return bool(ctypes.windll.user32.GetAsyncKeyState(0x12) & 0x8000)
    except Exception:
        return False


def _ensure_focus(win) -> None:
    try:
        if not win:
            return
    except Exception:
        return
    try:
        focus = wx.Window.FindFocus()
        if focus is not None and focus.GetTopLevelParent() is win:
            if not isinstance(focus, (wx.Frame, wx.Panel, wx.Dialog)):
                return
    except Exception:
        pass
    for attr in ("text", "txt_query", "txt_display"):
        ctrl = getattr(win, attr, None)
        if ctrl is None:
            continue
        try:
            if ctrl.IsShown() and ctrl.IsEnabled():
                ctrl.SetFocus()
                return
        except Exception:
            continue
    try:
        import rtad_foreground as foreground

        ctrl = foreground._first_control(win)
    except Exception:
        ctrl = None
    if ctrl is None:
        return
    try:
        ctrl.SetFocus()
    except Exception:
        pass


def bring(win) -> None:
    try:
        if win.IsIconized():
            win.Iconize(False)
        if not win.IsShown():
            win.Show()
        win.Raise()
    except Exception:
        return
    try:
        wx.CallLater(80, _ensure_focus, win)
    except Exception:
        _ensure_focus(win)


def bind_another(win, opener) -> None:
    """Ctrl+T su questa finestra chiama opener. Non tocca l'editor."""
    if win is None or not callable(opener):
        return
    try:
        win._rtad_another = opener
    except Exception:
        pass


def _another_of(win):
    try:
        opener = getattr(win, "_rtad_another", None)
    except Exception:
        return None
    return opener if callable(opener) else None


def open_another(win) -> bool:
    """Apre un'altra finestra dello stesso tipo. True se il tasto è nostro."""
    global _another_at
    if win is None or _modal_blocks():
        return False
    opener = _another_of(win)
    if opener is None:
        return False
    now = time.monotonic()
    if now - _another_at < 0.45:
        return True
    _another_at = now
    try:
        opener()
    except Exception:
        return False
    return True


def go(win, backward: bool = False) -> bool:
    """Passa alla finestra successiva dello stesso tipo. True se il tasto è nostro."""
    global _go_at
    if win is None or _modal_blocks():
        return False
    now = time.monotonic()
    if now - _go_at < 0.02:
        return True
    _go_at = now
    group = siblings(win)
    if win not in group:
        return False
    _apply_titles(group)
    count = len(group)
    if count < 2:
        _say(win, SOLO)
        return True
    index = group.index(win)
    nxt = step_index(index, count, backward)
    if nxt is None:
        _say(win, SOLO)
        return True
    target = group[nxt]
    titles = _apply_titles(group)
    phrase = titles[nxt] if nxt < len(titles) and titles[nxt] else arrival_phrase(
        "", nxt, count
    )
    _say(target, phrase)
    bring(target)
    return True


def _on_key(event):
    try:
        key = event.GetKeyCode()
        ctrl = bool(event.ControlDown())
        alt = bool(event.AltDown())
        shift = bool(event.ShiftDown())
    except Exception:
        event.Skip()
        return
    top = _focused_top()
    if top is None:
        try:
            obj = event.GetEventObject()
            top = obj.GetTopLevelParent() if obj is not None else None
        except Exception:
            top = None
    if key in (ord("T"), ord("t")) and ctrl and not alt and not shift:
        if (
            looks_like_rtad(top)
            and _alive(top)
            and not _modal_blocks()
            and open_another(top)
        ):
            return
        event.Skip()
        return
    if key != wx.WXK_TAB or not ctrl or alt:
        event.Skip()
        return
    if _modal_blocks():
        event.Skip()
        return
    if not looks_like_rtad(top) or not _alive(top):
        event.Skip()
        return
    try:
        handled = go(top, backward=shift)
    except Exception:
        event.Skip()
        return
    if not handled:
        event.Skip()


def filter_event(event) -> bool:
    """True se il tasto è Ctrl+Tab, o Ctrl+T di un'altra finestra, e va consumato."""
    try:
        if event.GetEventType() != wx.wxEVT_CHAR_HOOK:
            return False
        key = event.GetKeyCode()
        ctrl = bool(event.ControlDown())
        alt = bool(event.AltDown())
        shift = bool(event.ShiftDown())
    except Exception:
        return False
    if _modal_blocks():
        return False
    top = _focused_top()
    if not looks_like_rtad(top) or not _alive(top):
        return False
    if key in (ord("T"), ord("t")) and ctrl and not alt and not shift:
        return open_another(top)
    if key != wx.WXK_TAB or not ctrl or alt:
        return False
    return go(top, backward=shift)


def _after_activate(win):
    try:
        if not win or not _alive(win):
            return
    except Exception:
        return
    if _just_spoken(win) or _alt_held():
        return
    if _modal_blocks():
        return
    group = siblings(win)
    if len(group) < 2 or win not in group:
        _apply_titles(group)
        return
    titles = _apply_titles(group)
    index = group.index(win)
    phrase = titles[index] if index < len(titles) else ""
    if phrase:
        _say(win, phrase)


def _on_activate(event):
    event.Skip()
    try:
        active = bool(event.GetActive())
    except Exception:
        return
    if not active:
        return
    win = event.GetEventObject()
    try:
        wx.CallAfter(_after_activate, win)
    except Exception:
        pass


def _user32_dll():
    global _user32
    if _user32 is None:
        _user32 = ctypes.WinDLL("user32", use_last_error=True)
        _user32.GetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int]
        _user32.GetWindowLongPtrW.restype = ctypes.c_longlong
        _user32.SetWindowLongPtrW.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_longlong,
        ]
        _user32.SetWindowLongPtrW.restype = ctypes.c_longlong
        _user32.SetWindowPos.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_uint,
        ]
        _user32.SetWindowPos.restype = ctypes.c_bool
        _user32.GetAncestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        _user32.GetAncestor.restype = ctypes.c_void_p
        _user32.GetForegroundWindow.restype = ctypes.c_void_p
        _user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
        _user32.GetAsyncKeyState.restype = ctypes.c_short
    return _user32


def _taskbar(win) -> None:
    """L'icona nella barra di Windows: un clic porta davanti questa finestra."""
    if not sys.platform.startswith("win"):
        return
    try:
        hwnd = int(win.GetHandle() or 0)
    except Exception:
        return
    if not hwnd:
        return
    _hwnds.add(hwnd)
    try:
        user32 = _user32_dll()
        ex = int(user32.GetWindowLongPtrW(hwnd, -20) or 0)
        if not ex & 0x00040000:
            user32.SetWindowLongPtrW(hwnd, -20, ex | 0x00040000)
            user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020)
    except Exception:
        pass
    try:
        icon = win.GetIcon()
        if icon.IsOk():
            return
    except Exception:
        return
    for other in _tops():
        if other is win:
            continue
        try:
            icon = other.GetIcon()
            if icon.IsOk():
                win.SetIcon(icon)
                return
        except Exception:
            continue


def _on_show(event):
    event.Skip()
    win = event.GetEventObject()
    try:
        if event.IsShown():
            _taskbar(win)
            wx.CallAfter(_apply_titles, siblings(win))
    except Exception:
        pass


def _on_destroy(event):
    event.Skip()
    win = event.GetEventObject()
    hook = getattr(win, "_rtad_cycle_hook", None)
    if hook is not None:
        try:
            win.RemoveEventHandler(hook)
        except Exception:
            pass
    try:
        hwnd = int(win.GetHandle() or 0)
    except Exception:
        hwnd = 0
    if hwnd:
        _hwnds.discard(hwnd)
    kind = None
    try:
        kind = _kind(win)
        _stamps.pop(id(win), None)
    except Exception:
        kind = None

    def _later(kind=kind):
        if kind is None:
            return
        group = []
        for other in _tops():
            if not _alive(other) or not looks_like_rtad(other):
                continue
            try:
                if _kind(other) == kind:
                    group.append(other)
            except Exception:
                continue
        group.sort(key=_stamp)
        _apply_titles(group)

    try:
        wx.CallAfter(_later)
    except Exception:
        pass


def attach(win) -> None:
    if win is None or getattr(win, "_rtad_cycle_on", False):
        return
    if not looks_like_rtad(win):
        return
    try:
        win._rtad_cycle_on = True
        win._rtad_frame = True
    except Exception:
        return
    _stamp(win)
    hook = wx.EvtHandler()
    hook.Bind(wx.EVT_CHAR_HOOK, _on_key)
    try:
        win.PushEventHandler(hook)
        win._rtad_cycle_hook = hook
    except Exception:
        win.Bind(wx.EVT_CHAR_HOOK, _on_key)
    win.Bind(wx.EVT_ACTIVATE, _on_activate)
    win.Bind(wx.EVT_SHOW, _on_show)
    win.Bind(wx.EVT_WINDOW_DESTROY, _on_destroy)
    _taskbar(win)


def _top_hwnd(hwnd: int) -> int:
    try:
        user32 = _user32_dll()
        root = int(user32.GetAncestor(int(hwnd), 2) or 0)
        return root or int(hwnd)
    except Exception:
        return int(hwnd or 0)


def _foreground_win():
    try:
        fg = int(_user32_dll().GetForegroundWindow() or 0)
    except Exception:
        return None
    root = _top_hwnd(fg)
    if root not in _hwnds and fg not in _hwnds:
        return None
    for win in _tops():
        try:
            hwnd = int(win.GetHandle() or 0)
        except Exception:
            continue
        if hwnd and hwnd in (root, fg):
            return win
    return None


def _another_foreground() -> None:
    win = _foreground_win()
    if win is not None:
        open_another(win)


def _cycle_foreground(backward: bool) -> None:
    try:
        fg = int(_user32_dll().GetForegroundWindow() or 0)
    except Exception:
        return
    root = _top_hwnd(fg)
    if root not in _hwnds and fg not in _hwnds:
        return
    for win in _tops():
        try:
            hwnd = int(win.GetHandle() or 0)
        except Exception:
            continue
        if hwnd and hwnd in (root, fg):
            go(win, backward=backward)
            return


def _install_key_hook() -> None:
    """Nell'Add-on il tasto si prende solo se la finestra davanti è già di RTAD."""
    global _hook, _hook_proc
    if _hook or not sys.platform.startswith("win"):
        return
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SetWindowsHookExW.argtypes = [
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_uint,
    ]
    user32.SetWindowsHookExW.restype = ctypes.c_void_p
    user32.CallNextHookEx.argtypes = [
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_size_t,
        ctypes.c_void_p,
    ]
    user32.CallNextHookEx.restype = ctypes.c_ssize_t

    class KBDLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [
            ("vkCode", ctypes.c_uint),
            ("scanCode", ctypes.c_uint),
            ("flags", ctypes.c_uint),
            ("time", ctypes.c_uint),
            ("dwExtraInfo", ctypes.c_size_t),
        ]

    HookProc = ctypes.WINFUNCTYPE(
        ctypes.c_ssize_t, ctypes.c_int, ctypes.c_size_t, ctypes.c_void_p
    )

    def _proc(nCode, wParam, lParam):
        try:
            if nCode == 0 and lParam and wParam in (0x0100, 0x0104):
                kb = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                vk = int(kb.vkCode)
                if vk in (0x09, 0x54):
                    ctrl = bool(user32.GetAsyncKeyState(0x11) & 0x8000)
                    alt = bool(user32.GetAsyncKeyState(0x12) & 0x8000)
                    shift = bool(user32.GetAsyncKeyState(0x10) & 0x8000)
                    if ctrl and not alt:
                        fg = int(user32.GetForegroundWindow() or 0)
                        root = _top_hwnd(fg)
                        if fg in _hwnds or root in _hwnds:
                            if vk == 0x54 and not shift:
                                win = _foreground_win()
                                if _another_of(win) is None or _modal_blocks():
                                    pass
                                else:
                                    try:
                                        wx.CallAfter(_another_foreground)
                                    except Exception:
                                        pass
                                    return 1
                            elif vk == 0x09:
                                try:
                                    wx.CallAfter(_cycle_foreground, shift)
                                except Exception:
                                    pass
                                return 1
        except Exception:
            pass
        try:
            return user32.CallNextHookEx(_hook, nCode, wParam, lParam)
        except Exception:
            return 0

    _hook_proc = HookProc(_proc)
    try:
        _hook = user32.SetWindowsHookExW(13, _hook_proc, None, 0)
        if not _hook:
            _hook = None
    except Exception:
        _hook = None


def install(speaker=None, hook_keys: bool = False) -> None:
    """Collega le finestre create dopo questa chiamata."""
    global _wrapped, _speaker
    if speaker is not None:
        _speaker = speaker
    if hook_keys:
        _install_key_hook()
    if _wrapped:
        _catch_up()
        return
    _wrapped = True
    original = wx.Frame.__init__

    def _init(self, *args, **kwargs):
        original(self, *args, **kwargs)
        try:
            attach(self)
        except Exception:
            pass

    wx.Frame.__init__ = _init
    _catch_up()


def _catch_up() -> None:
    for win in _tops():
        try:
            attach(win)
        except Exception:
            continue
