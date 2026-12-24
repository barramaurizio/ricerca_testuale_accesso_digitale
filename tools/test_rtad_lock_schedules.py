# -*- coding: utf-8 -*-
"""Il registratore aspetta il PIN: niente finestra sulla schermata di blocco."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Standalone"))

import rtad_record
import rtad_vrecord


def check(ok, label):
    if not ok:
        raise SystemExit("FALLITA: " + label)
    print("OK", label)


def read(rel):
    path = os.path.join(ROOT, rel)
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def main():
    check(rtad_record.session_desktop_ready(), "dopo l'accesso il desktop è Default")
    waiting = []
    opened = []
    old_ready = rtad_record.session_desktop_ready
    old_wait = rtad_record.call_when_session_ready
    old_load = rtad_record.load_schedules
    old_open = rtad_record.open_dialog
    old_claim = rtad_record.claim_schedule_owner
    old_vload = rtad_vrecord.load_schedules
    old_vopen = rtad_vrecord.open_dialog
    old_living = rtad_record._living_dialog
    old_arm = rtad_record._arm_watch
    old_vliving = rtad_vrecord._living_dialog
    old_varm = rtad_vrecord._arm_watch
    old_watch_on = rtad_record._WATCH.get("on")
    old_vwatch_on = rtad_vrecord._WATCH.get("on")
    try:
        rtad_record.session_desktop_ready = lambda: False
        rtad_record.call_when_session_ready = lambda callback: waiting.append(callback)
        rtad_record.load_schedules = lambda now=None: [{"start": None}]
        rtad_record.open_dialog = lambda *args, **kwargs: opened.append("audio")
        rtad_record.claim_schedule_owner = lambda: True
        check(
            rtad_record.resume_pending(None, None) is None,
            "audio: sulla schermata di blocco non apre",
        )
        check(opened == [], "audio: nessuna finestra")
        check(len(waiting) == 1, "audio: resta in attesa del PIN")

        rtad_vrecord.load_schedules = lambda now=None: [{"start": None}]
        rtad_vrecord.open_dialog = lambda *args, **kwargs: opened.append("video")
        check(
            rtad_vrecord.resume_pending(None, None) is None,
            "video: sulla schermata di blocco non apre",
        )
        check(opened == [], "video: nessuna finestra")
        check(len(waiting) == 2, "video: resta in attesa del PIN")

        from datetime import datetime, timedelta

        due = datetime.now() + timedelta(seconds=10)
        rtad_record._WATCH["on"] = True
        rtad_record._WATCH["later"] = None
        rtad_record.load_schedules = lambda now=None: [{"start": due}]
        rtad_record._living_dialog = lambda: None
        rtad_record._arm_watch = lambda: None
        rtad_record._watch_tick()
        check(opened == [], "audio: all'ora, sulla schermata di blocco, non apre")

        rtad_vrecord._WATCH["on"] = True
        rtad_vrecord._WATCH["later"] = None
        rtad_vrecord.load_schedules = lambda now=None: [{"start": due}]
        rtad_vrecord._living_dialog = lambda: None
        rtad_vrecord._arm_watch = lambda: None
        rtad_vrecord._watch_tick()
        check(opened == [], "video: all'ora, sulla schermata di blocco, non apre")
    finally:
        rtad_record.session_desktop_ready = old_ready
        rtad_record.call_when_session_ready = old_wait
        rtad_record.load_schedules = old_load
        rtad_record.open_dialog = old_open
        rtad_record.claim_schedule_owner = old_claim
        rtad_vrecord.load_schedules = old_vload
        rtad_vrecord.open_dialog = old_vopen
        rtad_record._living_dialog = old_living
        rtad_record._arm_watch = old_arm
        rtad_vrecord._living_dialog = old_vliving
        rtad_vrecord._arm_watch = old_varm
        rtad_record._WATCH["on"] = old_watch_on
        rtad_vrecord._WATCH["on"] = old_vwatch_on

    sa_record = read(os.path.join("Standalone", "rtad_record.py"))
    sa_video = read(os.path.join("Standalone", "rtad_vrecord.py"))
    addon_record = read(
        os.path.join("addon", "globalPlugins", "ricerca_testuale", "lib", "rtad_record.py")
    )
    addon_video = read(
        os.path.join("addon", "globalPlugins", "ricerca_testuale", "lib", "rtad_vrecord.py")
    )
    for label, text in (
        ("Standalone audio", sa_record),
        ("Add-on audio", addon_record),
    ):
        check("def session_desktop_ready" in text, label + ": controllo sblocco")
        check("if not session_desktop_ready():" in text, label + ": attesa prima di aprire")
    for label, text in (
        ("Standalone video", sa_video),
        ("Add-on video", addon_video),
    ):
        check("rec.session_desktop_ready()" in text, label + ": stesso controllo")
        check("if not rec.session_desktop_ready():" in text, label + ": attesa prima di aprire")
    print("OK tutte")


if __name__ == "__main__":
    main()
