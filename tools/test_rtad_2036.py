# -*- coding: utf-8 -*-
"""Prove della 2.0.36: un solo RTAD, registratore video nell'Installer, frase."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Standalone"))

import rtad_record


PHRASE = "All'apertura, le programmazioni le segue l'altro RTAD, che era già aperto."
OLD = "Le programmazioni le segue già l'altro RTAD aperto."
LOGIN = "Download non riuscito"
TWO = "una delle due finestre sembra non disponibile"


def check(ok, label):
    if not ok:
        raise SystemExit("FALLITA: " + label)
    print("OK", label)


def read(rel):
    path = os.path.join(ROOT, rel)
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def main():
    check(rtad_record.MSG_SCHEDULE_OTHER == PHRASE, "frase Standalone")
    addon_record = read(
        os.path.join(
            "addon", "globalPlugins", "ricerca_testuale", "lib", "rtad_record.py"
        )
    )
    check(PHRASE in addon_record, "frase Add-on")
    check(OLD not in addon_record, "frase vecchia tolta dall'Add-on")
    check(OLD not in read(os.path.join("Standalone", "rtad_record.py")), "frase vecchia tolta dalla Standalone")

    setup = read(os.path.join("Standalone", "setup.iss"))
    check(setup.count('ValueName: "RTAD"') == 1, "un solo RTAD registrato")
    check('ValueName: "RTAD Riproduttore"' not in setup, "niente RTAD Riproduttore")
    check('ValueName: "RTAD PDF"' not in setup, "niente RTAD PDF")
    check('ValueName: "RTAD Testo"' not in setup, "niente RTAD Testo")
    check('ValueName: "RTAD Documenti"' not in setup, "niente RTAD Documenti")
    check("Registratore video RTAD" in setup, "Invia a registratore video")
    check("--vrecord" in setup, "parametro vrecord")
    check("Registra video con RTAD" in setup, "menu registra video")
    check("Software\\Classes\\Drive\\shell\\RicercaTestualeAccessoDigitaleRecord" not in setup, "disco senza registratore audio")
    check("Software\\Classes\\Drive\\shell\\RicercaTestualeAccessoDigitaleVRecord" not in setup, "disco senza registratore video")
    check("--play" in setup and "--open-doc" in setup and "--edit-text" in setup, "ogni tipo si apre come oggi")
    check(".xlsx" in setup and "RTAD.Image" in setup, "xlsx e immagini nel solo RTAD")

    gui = read(os.path.join("Standalone", "app_gui.py"))
    check('"--vrecord": "vrecord"' in gui, "cli vrecord")
    check("on_vrecord_dialog" in gui, "apre registratore video")
    check("un solo RTAD" in gui, "messaggio predefiniti")
    check(PHRASE in gui, "novita frase")
    check("self.txt_status_progress.SetValue(phrase)" in gui, "stato Standalone all'annuncio")
    check("self.set_status(phrase)" not in gui, "niente set_status sulla finestra principale")
    addon = read(os.path.join("addon", "globalPlugins", "ricerca_testuale", "__init__.py"))
    check("_announce_schedules_if_other" in addon, "Add-on annuncia all'apertura della finestra")
    check("frame.txt_status_progress.SetValue(phrase)" in addon, "stato Add-on all'annuncio")
    check(LOGIN in gui and TWO in gui, "novita guide")

    pratica = read(os.path.join("Standalone", "rtad_guida_pratica.py"))
    html = read(os.path.join("Standalone", "rtad_guida_html.py"))
    check(LOGIN in pratica and TWO in pratica, "guida pratica")
    check(LOGIN in html and TWO in html, "guida html")
    check("Registratore video RTAD" in pratica and "Registratore video RTAD" in html, "guide registratore video")

    notes = read(os.path.join("docs", "NOTE_CONTESTO_v1.5.md"))
    piano35 = read(os.path.join("docs", "PIANO_2.0.35.md"))
    roadmap = read(os.path.join("docs", "ROADMAP_DOPO_1.5.0.md"))
    piano36 = read(os.path.join("docs", "PIANO_2.0.36.md"))
    check("`2.0.36`" in notes and "commit `da688cb`" in notes, "contesto 2.0.36 pubblicata")
    check("commit `da688cb`" in notes, "commit corto 2.0.36")
    check("DataStore #14153 via #14154" in notes, "datastore 2.0.35")
    check("DataStore #14177 via #14178" in notes, "datastore 2.0.36")
    check(piano35.startswith("# Piano RTAD 2.0.35\n\nPubblicata il 23/12/2026."), "piano 2.0.35 pubblicato")
    check(piano36.startswith("# Piano RTAD 2.0.36\n\nPubblicata il 24/12/2026."), "piano 2.0.36 pubblicato")
    check("2.0.35`, pubblicata il 23/12/2026" in roadmap, "roadmap 2.0.35 pubblicata")
    check("2.0.36`, pubblicata il 24/12/2026" in roadmap, "roadmap 2.0.36 pubblicata")
    check("commit `da688cb`" in piano36 and "commit `da688cb`" in roadmap, "commit corto nelle note")
    print("tutte le prove 2.0.36 ok")


if __name__ == "__main__":
    main()
