# -*- coding: utf-8 -*-
"""Ctrl+Tab tra finestre dello stesso tipo."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "Standalone"))

import rtad_cycle as cycle


def test_step_and_titles():
    assert cycle.step_index(0, 3, False) == 1
    assert cycle.step_index(2, 3, False) == 0
    assert cycle.step_index(0, 3, True) == 2
    assert cycle.step_index(0, 1, False) is None
    assert cycle.base_title("Editor di testo — a.txt — 2 di 3.") == "Editor di testo — a.txt"
    assert cycle.titled("Editor di testo — a.txt", 1, 3) == "Editor di testo — a.txt — 2 di 3."
    assert cycle.titled("Editor di testo — a.txt — 1 di 2.", 0, 1) == "Editor di testo — a.txt"
    assert cycle.arrival_phrase("Editor", 0, 1) == cycle.SOLO
    assert cycle.arrival_phrase("Editor", 1, 3) == "Editor — 2 di 3."


def test_open_another_once():
    class Window:
        pass

    window = Window()
    opened = []
    cycle.bind_another(window, lambda: opened.append(1))
    assert cycle.open_another(window) is True
    assert opened == [1]
    assert cycle.open_another(window) is True
    assert opened == [1]
    cycle._another_at = 0.0
    assert cycle.open_another(window) is True
    assert opened == [1, 1]
    bare = Window()
    assert cycle.open_another(bare) is False


def test_two_frames_cycle():
    import wx

    app = wx.App(False)
    one = wx.Frame(None, title="Editor di testo — a.txt")
    two = wx.Frame(None, title="Editor di testo — b.txt")
    one._rtad_frame = True
    two._rtad_frame = True
    one.Show()
    two.Show()
    cycle.attach(one)
    cycle.attach(two)
    group = cycle.siblings(one)
    assert group == [one, two], group
    cycle._go_at = 0
    assert cycle.go(one, backward=False) is True
    assert one.GetTitle() == "Editor di testo — a.txt — 1 di 2."
    assert two.GetTitle() == "Editor di testo — b.txt — 2 di 2."
    cycle._go_at = 0
    assert cycle.go(two, backward=True) is True
    assert one.GetTitle().endswith("1 di 2.")
    two.Hide()
    cycle._go_at = 0
    assert cycle.go(one, backward=False) is True
    assert cycle._COUNT.search(one.GetTitle() or "") is None
    one.Destroy()
    two.Destroy()
    app.Destroy()


if __name__ == "__main__":
    test_step_and_titles()
    test_two_frames_cycle()
    print("OK")
