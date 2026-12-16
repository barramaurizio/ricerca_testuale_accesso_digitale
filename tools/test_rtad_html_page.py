# -*- coding: utf-8 -*-
"""Pagine HTML: intestazioni, link, ancore, niente script."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Standalone"))

import rtad_html_page as hp  # noqa: E402


SAMPLE = """<!DOCTYPE html>
<html><head><title>Prova &amp; pagina</title>
<style>body { color: red }</style>
<script>var x = 1 < 2; alert("nascosto");</script>
</head><body>
<h1 id="inizio">Capitolo uno</h1>
<p>Testo del capitolo. <a href="#fine">Vai alla fine</a></p>
<h2 id="fine">Seconda parte</h2>
<p id="nota">Una nota.</p>
<p><a href="altra.html">Altra pagina</a>
<a href="https://example.com/storia">Sul web</a>
<a href="javascript:void(0)">Non seguire</a>
<a href="file:///C:/Windows/win.ini">File locale</a>
<a href="mailto:a@b.it">Posta</a></p>
</body></html>
"""


class HtmlPageTests(unittest.TestCase):
    def test_headings_links_and_no_script(self):
        page = hp.build_page(SAMPLE, "https://example.com/libro/pagina.html")
        self.assertEqual(page["title"], "Prova & pagina")
        titles = [h["title"] for h in page["headings"]]
        self.assertEqual(titles, ["Capitolo uno", "Seconda parte"])
        self.assertIn("Titolo 1. Capitolo uno", page["body"])
        self.assertIn("Titolo 2. Seconda parte", page["body"])
        self.assertNotIn("nascosto", page["body"])
        self.assertNotIn("color: red", page["body"])
        kinds = {item["text"]: item["kind"] for item in page["links"]}
        self.assertEqual(kinds["Vai alla fine"], "anchor")
        self.assertEqual(kinds["Altra pagina"], "http")
        self.assertEqual(kinds["Sul web"], "http")
        self.assertEqual(kinds["File locale"], "blocked")
        self.assertEqual(kinds["Posta"], "mailto")
        self.assertNotIn("Non seguire", kinds)
        altra = next(item for item in page["links"] if item["text"] == "Altra pagina")
        self.assertEqual(altra["target"], "https://example.com/libro/altra.html")
        self.assertEqual(page["anchors"]["inizio"], "Titolo 1. Capitolo uno")
        self.assertIn("Una nota.", page["anchors"]["nota"])

    def test_local_file_roundtrip(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "pagina.html")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("<h1>Ciao</h1><p><a href='due.html'>Due</a></p>")
        page, err = hp.load_page(path)
        self.assertEqual(err, "")
        self.assertEqual(page["headings"][0]["title"], "Ciao")
        link = page["links"][0]
        self.assertEqual(link["kind"], "file")
        self.assertTrue(link["target"].lower().endswith("due.html"))
        self.assertEqual(hp.editable_html_path(page["source"]), os.path.abspath(path))

    def test_edit_button_only_for_a_html_file_on_disk(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "Firma.html")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("<p>Firma</p>")
        self.assertEqual(hp.editable_html_path(path), os.path.abspath(path))
        self.assertEqual(
            hp.editable_html_path(hp.path_to_file_url(path)),
            os.path.abspath(path),
        )
        self.assertEqual(hp.editable_html_path("https://example.com/Firma.html"), "")
        self.assertEqual(hp.editable_html_path(hp.epub_source(path, "ch1.xhtml")), "")
        temp = os.path.join(folder, "rtad_page_messaggio.html")
        with open(temp, "w", encoding="utf-8") as handle:
            handle.write("<p>Messaggio</p>")
        self.assertEqual(hp.editable_html_path(temp), "")
        other = os.path.join(folder, "nota.txt")
        with open(other, "w", encoding="utf-8") as handle:
            handle.write("nota")
        self.assertEqual(hp.editable_html_path(other), "")
        self.assertIn("Invio su Modifica il testo com'è", hp.MSG_EDIT_HINT)
        self.assertIn("un clic", hp.MSG_EDIT_HINT)
        self.assertIn("Ctrl+S", hp.MSG_EDIT_HINT)

    def test_missing_file(self):
        page, err = hp.load_page(os.path.join(tempfile.gettempdir(), "rtad-manca.html"))
        self.assertEqual(page, {})
        self.assertEqual(err, hp.MSG_NOT_FOUND)

    def test_entity_in_heading(self):
        page = hp.build_page("<h1>Citt&#224;</h1>", "https://example.com/")
        self.assertEqual(page["headings"][0]["title"], "Città")

    def test_duplicate_heading_keeps_both_occurrences(self):
        page = hp.build_page(
            "<h3>Stessa</h3><p>mezzo</p><h3>Stessa</h3>",
            "https://example.com/",
        )
        self.assertEqual([item["occ"] for item in page["headings"]], [1, 2])
        self.assertEqual(page["body"].count("Titolo 3. Stessa"), 2)
        second = hp._nth_find(page["body"], "Titolo 3. Stessa", 2)
        self.assertGreater(second, page["body"].find("Titolo 3. Stessa"))

    def test_saved_file_resolves_site_links(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "pagina.html")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(
                '<p><a href="/sito/static/faq.html">FAQ</a> '
                '<a href="/nuova_europa/it/">Europa</a> '
                '<a href="https://meteo.ansa.it/">Meteo</a></p>'
            )
        page, err = hp.load_page(path, page_url="https://www.ansa.it/")
        self.assertEqual(err, "")
        targets = {item["text"]: item["target"] for item in page["links"]}
        self.assertEqual(targets["FAQ"], "https://www.ansa.it/sito/static/faq.html")
        self.assertEqual(targets["Europa"], "https://www.ansa.it/nuova_europa/it/")
        self.assertEqual(targets["Meteo"], "https://meteo.ansa.it/")
        self.assertEqual(page["link_base"], "https://www.ansa.it/")

    def test_canonical_resolves_root_link(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "pagina.html")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(
                '<html><head><link rel="canonical" '
                'href="https://www.ansa.it/sito/notizie/"></head>'
                '<body><a href="/sito/static/faq.html">FAQ</a></body></html>'
            )
        page, err = hp.load_page(path)
        self.assertEqual(err, "")
        self.assertEqual(
            page["links"][0]["target"],
            "https://www.ansa.it/sito/static/faq.html",
        )

    def test_ctrl_pos_and_caret_on_heading(self):
        body_lines = [f"riga {i}" for i in range(1, 281)]
        body_lines[265] = "[H3] MotoGP prova"
        body = "\n".join(body_lines)
        pos = body.find("[H3] MotoGP prova")
        start = hp.text_pos_to_ctrl(body, pos)
        self.assertEqual(start, pos)
        import wx

        app = wx.GetApp() or wx.App()
        frame = wx.Frame(None)
        ctrl = wx.TextCtrl(
            frame,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2 | wx.TE_AUTO_URL,
        )
        ctrl.SetValue(body)
        end = hp.text_pos_to_ctrl(body, pos + len("[H3] MotoGP prova"))
        ctrl.SetInsertionPoint(start)
        ctrl.SetSelection(start, end)
        self.assertTrue(ctrl.GetStringSelection().startswith("[H3] MotoGP prova"))
        frame.Destroy()

    def test_heading_keeps_its_article_address(self):
        page = hp.build_page(
            "<h3><a href='https://www.ansa.it/notizia.html'>Caro voli</a></h3>"
            "<p><a href='#crediti'>crediti prepagati finiti</a></p>"
            "<p><a href='https://example.com/a'>Cronaca</a></p>"
            "<p>Questa frase è lunga abbastanza da citare il sito "
            "<a href='https://example.com/lunga'>nel mezzo</a>.</p>",
            "https://www.ansa.it/",
        )
        head = page["headings"][0]
        self.assertEqual(head["href"], "https://www.ansa.it/notizia.html")
        self.assertNotIn("notizia.html", page["body"].split("\n")[0])
        self.assertIn("#crediti", page["body"])
        self.assertNotIn("example.com/a", page["body"])
        self.assertIn("https://example.com/lunga", page["body"])
        address, sentence = hp.heading_open_address(head, "https://www.ansa.it/")
        self.assertTrue(address.startswith("https://www.ansa.it/notizia.html"))
        self.assertIn("Caro%20voli", address)
        self.assertNotIn("example.com", address)
        self.assertIn("Caro voli", sentence)

    def test_bold_and_lists_are_spoken(self):
        page = hp.build_page(
            "<h1>Capitolo</h1>"
            "<p>Il prezzo è <strong>30 euro</strong> oggi.</p>"
            "<ul><li>Prima</li><li>Vedi <b>questo</b> ora</li></ul>"
            "<ol><li>Uno</li><li>Due</li></ol>",
            "https://example.com/",
        )
        body = page["body"]
        self.assertIn("Titolo 1. Capitolo", body)
        self.assertIn("Il prezzo è grassetto: 30 euro. oggi.", body)
        self.assertIn("Elenco.", body)
        self.assertIn("Voce. Prima", body)
        self.assertIn("Voce. Vedi grassetto: questo. ora", body)
        self.assertIn("Elenco numerato.", body)
        self.assertIn("1. Uno", body)
        self.assertIn("2. Due", body)
        self.assertEqual(page["headings"][0]["marker"], "Titolo 1. Capitolo")
        self.assertEqual(page["headings"][0]["title"], "Capitolo")

    def test_follow_text_keeps_the_page_words(self):
        page = hp.build_page(
            "<h2>Capitolo</h2>"
            "<p>Il prezzo è <strong>30 euro</strong> oggi e anche dopo.</p>",
            "https://example.com/",
        )
        follow = hp.heading_follow_text(
            page["body"], page["headings"][0]["marker"]
        )
        self.assertNotIn("grassetto", follow)
        self.assertIn("30 euro", follow)
        self.assertIn("oggi e anche dopo", follow)

    def test_script_before_the_article_does_not_eat_it(self):
        script = "x" * 1_600_000
        page = hp.build_page(
            f"<html><head><script>{script}</script></head>"
            "<body><h1>Dopo</h1><p>Vivo</p></body></html>",
            "https://example.com/",
        )
        self.assertIn("Titolo 1. Dopo", page["body"])
        self.assertIn("Vivo", page["body"])
        self.assertNotIn("xxxx", page["body"])

    def test_page_above_eight_megabytes_stays_out(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "grande.html")
        with open(path, "wb") as handle:
            handle.write(b"<html><body><h1>No</h1>")
            handle.write(b"x" * hp.MAX_FETCH_BYTES)
            handle.write(b"</body></html>")
        page, err = hp.load_page(path)
        self.assertEqual(page, {})
        self.assertEqual(err, hp.MSG_TOO_BIG)
        self.assertIn("8 MB", err)

    def test_page_over_two_megabytes_opens(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "media.html")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("<html><body><h1>Si</h1><p>testo utile</p><!--")
            handle.write("x" * (3 * 1024 * 1024))
            handle.write("--></body></html>")
        page, err = hp.load_page(path)
        self.assertEqual(err, "")
        self.assertIn("Titolo 1. Si", page["body"])
        self.assertIn("testo utile", page["body"])

    def test_browser_keeps_fragment(self):
        argv = hp.windows_browser_argv(
            "file:///C:/guida.html#crediti"
        )
        if os.name != "nt":
            self.assertEqual(argv, [])
            return
        self.assertTrue(argv)
        self.assertIn("file:///C:/guida.html#crediti", argv)
        self.assertTrue(os.path.isfile(argv[0]))


def _write_sample_epub(path: str) -> None:
    container = """<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""
    opf = """<?xml version="1.0"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0">
<manifest>
<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
<item id="c1" href="c1.xhtml" media-type="application/xhtml+xml"/>
<item id="c2" href="c2.xhtml" media-type="application/xhtml+xml"/>
</manifest>
<spine>
<itemref idref="c1"/>
<itemref idref="c2"/>
</spine>
</package>"""
    nav = """<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<body><nav epub:type="toc"><ol>
<li><a href="c1.xhtml#ch01">Capitolo uno</a></li>
<li><a href="c2.xhtml#ch02">Capitolo due</a></li>
</ol></nav></body></html>"""
    c1 = """<html><head><title>Capitolo uno</title></head><body>
<h1 id="ch01">Uno</h1>
<p>Testo del primo. <a href="#nota">La nota</a>
<a href="c2.xhtml#ch02">Avanti</a>
<a href="https://example.com/sito">Sul web</a>
<a href="stile.css">Stile</a></p>
<p id="nota">Testo della nota.</p>
</body></html>"""
    c2 = """<html><head><title>Capitolo due</title></head><body>
<h1 id="ch02">Due</h1><p>Secondo capitolo.</p>
</body></html>"""
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip")
        zf.writestr("META-INF/container.xml", container)
        zf.writestr("OEBPS/content.opf", opf)
        zf.writestr("OEBPS/nav.xhtml", nav)
        zf.writestr("OEBPS/c1.xhtml", c1)
        zf.writestr("OEBPS/c2.xhtml", c2)


class EpubChapterTests(unittest.TestCase):
    def test_chapter_toc_and_links(self):
        import rtad_docstruct as ds

        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "prova.epub")
        _write_sample_epub(path)
        book = ds.epub_book(path)
        self.assertTrue(book["ok"])
        self.assertEqual(book["start"], "OEBPS/c1.xhtml")
        self.assertEqual([item["title"] for item in book["toc"]], ["Capitolo uno", "Capitolo due"])
        page, err = hp.load_page(hp.epub_source(path, book["start"]))
        self.assertEqual(err, "")
        self.assertTrue(page["message"].startswith("Capitolo: Capitolo uno."))
        self.assertIn("1 intestazioni, 4 link", page["message"])
        kinds = {item["text"]: item["kind"] for item in page["links"]}
        self.assertEqual(kinds["La nota"], "anchor")
        self.assertEqual(kinds["Avanti"], "epub")
        self.assertEqual(kinds["Sul web"], "http")
        self.assertEqual(kinds["Stile"], "other")
        jumped, err = hp.load_page(hp.epub_source(path, "OEBPS/c2.xhtml", "ch02"))
        self.assertEqual(err, "")
        self.assertEqual(jumped["place_marker"], "Titolo 1. Due")
        self.assertIn("Secondo capitolo.", jumped["body"])

    def test_mark_inside_heading_is_that_heading(self):
        page = hp.build_page(
            '<h1 id="introduzione"><a id="fm01"></a>INTRODUZIONE</h1><p>Testo.</p>',
            "https://example.com/cap.html",
        )
        self.assertEqual(page["anchors"].get("fm01"), "Titolo 1. INTRODUZIONE")
        self.assertEqual(page["anchors"].get("introduzione"), "Titolo 1. INTRODUZIONE")

    def test_carroll_book_if_present(self):
        import rtad_docstruct as ds

        path = r"I:\Libri\Sean Carroll - La fisica dei quanti.epub"
        if not os.path.isfile(path):
            return
        book = ds.epub_book(path)
        self.assertTrue(book["ok"], book.get("message"))
        titles = [item["title"] for item in book["toc"]]
        self.assertTrue(any("Funzioni" in title for title in titles))
        chapter = next(item for item in book["toc"] if "Funzioni" in item["title"])
        page, err = hp.load_page(
            hp.epub_source(path, chapter["member"], chapter.get("fragment") or "")
        )
        self.assertEqual(err, "")
        self.assertIn("Planck", page["body"])
        self.assertTrue(page["message"].startswith("Capitolo:"))
        internal = [item for item in page["links"] if item["kind"] in ("anchor", "epub")]
        self.assertTrue(internal)
        intro = next(item for item in book["toc"] if "Introduzione" in item["title"])
        opened, err = hp.load_page(
            hp.epub_source(path, intro["member"], intro.get("fragment") or "")
        )
        self.assertEqual(err, "")
        self.assertNotIn("punto non c'è", opened["message"])
        self.assertEqual(opened.get("place_marker"), "Titolo 1. INTRODUZIONE")


if __name__ == "__main__":
    unittest.main()
