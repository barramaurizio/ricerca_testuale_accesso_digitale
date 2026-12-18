# -*- coding: utf-8 -*-
"""Prove della 2.0.31: nome corto, tabella, casella accanto al quadrato."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Standalone"))

import rtad_docstruct
import rtad_ocr
import rtad_pdfedit


def check(ok, label):
    if not ok:
        raise SystemExit("FALLITA: " + label)
    print("OK", label)


def main():
    piece = rtad_ocr.post_piece("#RomaJuve 🔜")
    check(piece == "#RomaJuve 🔜", "post corto di 11 caratteri")
    check(not rtad_ocr.post_piece("Log in to X to see this post"), "invito escluso")
    check(not rtad_ocr.post_piece("facebook"), "nome di sito")
    check(not rtad_ocr.post_piece("x.com"), "indirizzo di sito")
    check(not rtad_ocr.post_piece("sign in"), "invito breve")
    check(not rtad_ocr.post_piece("accedi"), "accedi")
    check(
        rtad_ocr.post_piece("Il cielo sopra Roma").startswith("Il cielo"),
        "post lungo resta",
    )

    words = [
        {"t": "Voce", "x": 10, "y": 10, "w": 40, "h": 12},
        {"t": "Importo", "x": 220, "y": 12, "w": 60, "h": 12},
        {"t": "Reso", "x": 10, "y": 36, "w": 40, "h": 12},
        {"t": "30", "x": 220, "y": 36, "w": 20, "h": 12},
    ]
    text, is_table = rtad_docstruct.table_lines_from_words(words, y_down=True)
    check(is_table, "due colonne sono una tabella")
    lines = text.splitlines()
    check(lines[0] == "Voce | Importo", "la prima riga è l'intestazione")
    check(lines[1] == "Reso | 30", "la riga dopo ha le colonne")

    prose = [
        {"t": "Questa", "x": 10, "y": 10, "w": 50, "h": 12},
        {"t": "pagina", "x": 64, "y": 10, "w": 50, "h": 12},
        {"t": "è", "x": 118, "y": 10, "w": 12, "h": 12},
        {"t": "un", "x": 134, "y": 10, "w": 20, "h": 12},
        {"t": "testo", "x": 10, "y": 28, "w": 40, "h": 12},
        {"t": "continuo", "x": 54, "y": 28, "w": 60, "h": 12},
        {"t": "senza", "x": 118, "y": 28, "w": 45, "h": 12},
        {"t": "colonne", "x": 167, "y": 28, "w": 55, "h": 12},
    ]
    _plain, prose_table = rtad_docstruct.table_lines_from_words(prose, y_down=True)
    check(not prose_table, "un testo senza colonne non è una tabella")

    line = rtad_pdfedit.PdfMark(
        kind="riga",
        page=1,
        text="Totale dovuto 30 euro",
        x=40,
        y=400,
        w=200,
        h=12,
        size=12,
    )
    box = rtad_pdfedit.PdfMark(
        kind="spunta",
        page=1,
        text="Casella1",
        field="Casella1",
        x=20,
        y=396,
        w=9,
        h=9,
        size=9,
    )
    box.on_state = "/Yes"
    box.check_state = "/Off"
    far = rtad_pdfedit.PdfMark(
        kind="spunta",
        page=1,
        text="Lontana",
        field="Lontana",
        x=20,
        y=80,
        w=9,
        h=9,
        size=9,
    )
    far.on_state = "/Yes"
    far.check_state = "/Off"
    actions = rtad_pdfedit._checks_beside([line, box, far])
    check(len(actions) == 1, "la casella lontana non compare")
    check("30 euro" in actions[0]["phrase"], "la casella sta sulla riga dei 30 euro")
    check(actions[0]["field"] == "Casella1", "il campo resta quello del quadrato")

    named = rtad_pdfedit.PdfMark(
        kind="riga",
        page=1,
        text="Ho preso visione e acconsento",
        x=40,
        y=200,
        w=240,
        h=12,
        size=12,
    )
    known = rtad_pdfedit.PdfMark(
        kind="spunta",
        page=1,
        text="Ho preso visione e acconsento",
        field="Ho preso visione e acconsento",
        x=20,
        y=196,
        w=9,
        h=9,
        size=9,
    )
    known.on_state = "/Yes"
    known.check_state = "/Off"
    again = rtad_pdfedit._checks_beside([named, known])
    check(len(again) == 1, "la casella già accesa dalla frase resta")
    check("acconsento" in again[0]["phrase"], "resta accanto alla sua frase")

    stem = rtad_docstruct.page_figure_stem(
        r"D:\ScanSnap Home\16122026_001.pdf", 1
    )
    check(stem == "16122026_001-pagina-1", "nome del file accanto al PDF")
    print("TUTTE OK")


if __name__ == "__main__":
    main()
