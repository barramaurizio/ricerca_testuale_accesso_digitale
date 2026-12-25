# -*- coding: utf-8 -*-
"""Prove dell'editor: testi semplici, e Word, RTF, DOC, ODT come testi."""
import os
import stat
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "Standalone"))

import rtad_textedit as t  # noqa: E402


class KindTests(unittest.TestCase):
    def test_txt_is_editable(self):
        self.assertTrue(t.is_plain_editable(r"C:\note\lezione.txt"))
        self.assertTrue(t.is_plain_editable(r"C:\note\avvia.cmd"))
        self.assertFalse(t.is_plain_editable(r"C:\note\pagina.html"))

    def test_reports_stay_in_the_reader(self):
        self.assertFalse(t.is_plain_editable(r"C:\note\lezione.rtad.txt"))
        self.assertFalse(t.is_plain_editable(r"C:\note\chat.chat.txt"))

    def test_office_is_editable(self):
        for name in ("a.docx", "a.doc", "a.rtf", "a.odt"):
            self.assertTrue(t.is_office_readonly(name))
            self.assertTrue(t.is_office_editable(name))
            self.assertFalse(t.is_plain_editable(name))

    def test_pdf_is_neither(self):
        self.assertFalse(t.is_plain_editable("manuale.pdf"))
        self.assertFalse(t.is_office_readonly("manuale.pdf"))


class RoundtripTests(unittest.TestCase):
    def test_keeps_crlf_and_utf8(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "nota.txt")
        with open(path, "wb") as handle:
            handle.write("Prima riga\r\nSeconda, città\r\n".encode("utf-8"))
        text, enc, newline = t.load_plain(path)
        self.assertEqual(text, "Prima riga\nSeconda, città\n")
        self.assertEqual(newline, "\r\n")
        self.assertEqual(enc, "utf-8")
        used, fell = t.save_plain(path, text, enc, newline)
        self.assertEqual(used, "utf-8")
        self.assertFalse(fell)
        with open(path, "rb") as handle:
            raw = handle.read()
        self.assertEqual(raw, "Prima riga\r\nSeconda, città\r\n".encode("utf-8"))

    def test_cp1252_roundtrip(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "vecchio.txt")
        raw = "città\r\n".encode("cp1252")
        with open(path, "wb") as handle:
            handle.write(raw)
        text, enc, newline = t.load_plain(path)
        self.assertEqual(text, "città\n")
        self.assertEqual(enc, "cp1252")
        used, fell = t.save_plain(path, text, enc, newline)
        self.assertEqual(used, "cp1252")
        self.assertFalse(fell)
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(), raw)

    def test_line_pos_is_one_based(self):
        self.assertEqual(t._line_pos("a\nb\nc", 2), 2)
        self.assertEqual(t._line_pos("a\nb\nc", 1), 0)


class PathTests(unittest.TestCase):
    def test_paths_equal_ignores_case_and_normpath(self):
        self.assertTrue(t._paths_equal(r"C:\A\b.docx", r"c:\a\b.docx"))
        self.assertTrue(t._paths_equal(r"C:\A\.\b.docx", r"C:\A\b.docx"))
        self.assertFalse(t._paths_equal(r"C:\A\uno.docx", r"C:\A\due.docx"))
        self.assertTrue(t._paths_equal("", ""))


class NameTests(unittest.TestCase):
    def test_stays_within_255(self):
        name, shortened = t.clamp_filename("a" * 400 + ".txt")
        self.assertTrue(shortened)
        self.assertLessEqual(len(name), 255)
        self.assertTrue(name.endswith(".txt"))

    def test_keeps_cmd_and_blocks_reserved(self):
        name, shortened = t.clamp_filename("avvia.cmd")
        self.assertEqual(name, "avvia.cmd")
        self.assertFalse(shortened)
        reserved, _cut = t.clamp_filename("CON.txt")
        self.assertEqual(reserved, "CON_.txt")

    def test_written_html_stays_and_is_not_a_list_entry(self):
        html_name, _cut = t.clamp_filename("firma.html", any_ext=True)
        htm_name, _cut = t.clamp_filename("firma.htm", any_ext=True)
        self.assertEqual(html_name, "firma.html")
        self.assertEqual(htm_name, "firma.htm")
        plain, _cut = t.clamp_filename("firma.html")
        self.assertEqual(plain, "firma.html")
        bare, _cut = t.clamp_filename("firma", any_ext=True)
        self.assertEqual(bare, "firma")
        labels = [label for _key, label in t.EXT_LABELS]
        keys = [key for key, _label in t.EXT_LABELS]
        self.assertIn("Tutti i file", labels)
        self.assertIn(t.ANY_EXT, keys)
        self.assertNotIn(".html", keys)
        self.assertNotIn(".htm", keys)
        self.assertFalse(t.is_plain_editable(r"C:\note\firma.html"))
        self.assertFalse(t.is_plain_editable(r"C:\note\firma.htm"))
        self.assertFalse(t.is_runnable(r"C:\note\firma.html"))
        self.assertTrue(t.is_runnable(r"C:\note\avvia.cmd"))
        self.assertFalse(t.is_runnable(r"C:\note\pagina.html"))
        ask_cmd = t.offer_open_sentence(r"C:\note\avvia.cmd")
        self.assertIn("non lo lancia", ask_cmd)
        self.assertIn("Esegui", ask_cmd)
        self.assertIn("Invio sul pulsante Sì, oppure un clic.", ask_cmd)
        ask_txt = t.offer_open_sentence(r"C:\note\lezione.txt")
        self.assertIn("Blocco note", ask_txt)
        self.assertNotIn("Esegui", ask_txt)
        self.assertFalse(t.is_plain_editable(r"C:\Windows\notepad.exe"))
        self.assertFalse(t.is_runnable(r"C:\Windows\notepad.exe"))

    def test_html_saves_the_text_with_tags(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "firma.html")
        body = "<p>Ciao <b>Maurizio</b></p>\n"
        used, fell = t.save_plain(path, body, "utf-8", "\n")
        self.assertEqual(used, "utf-8")
        self.assertFalse(fell)
        with open(path, "r", encoding="utf-8") as handle:
            saved = handle.read()
        self.assertIn("<p>Ciao <b>Maurizio</b></p>", saved)

    def test_open_file_proposes_its_folder_and_in_place_does_not_replace(self):
        origin = tempfile.mkdtemp()
        other = tempfile.mkdtemp()
        path = os.path.join(origin, "nota.txt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("ciao\n")
        self.assertEqual(os.path.normcase(t.proposed_folder(path)), os.path.normcase(origin))
        docx = os.path.join(origin, "lettera.docx")
        with open(docx, "w", encoding="utf-8") as handle:
            handle.write("x")
        self.assertEqual(os.path.normcase(t.proposed_folder(docx)), os.path.normcase(origin))
        self.assertFalse(t.should_remember_save(path, path))
        moved = os.path.join(other, "nota.txt")
        self.assertTrue(t.should_remember_save(moved, path))
        fresh = os.path.join(other, "nuovo.txt")
        self.assertTrue(t.should_remember_save(fresh, ""))

    def test_utf16_roundtrip(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "nota.txt")
        used, fell = t.save_plain(path, "città\n", "utf-16", "\r\n")
        self.assertEqual(used, "utf-16")
        self.assertFalse(fell)
        text, enc, newline = t.load_plain(path)
        self.assertEqual(text, "città\n")
        self.assertEqual(enc, "utf-16")
        self.assertEqual(newline, "\r\n")

    def test_ansi_falls_back_when_a_character_does_not_fit(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "nota.txt")
        used, fell = t.save_plain(path, "emoji 🙂\n", "cp1252", "\n")
        self.assertTrue(fell)
        self.assertEqual(used, "utf-8")
        text, enc, _nl = t.load_plain(path)
        self.assertIn("emoji", text)
        self.assertEqual(enc, "utf-8")


class FindTests(unittest.TestCase):
    def test_next_and_previous(self):
        body = "aaa bbb aaa"
        found, wrapped, same = t.find_span(body, "aaa", 3, False)
        self.assertEqual(found, 8)
        self.assertFalse(wrapped)
        self.assertFalse(same)
        found, wrapped, same = t.find_span(body, "aaa", 8, True)
        self.assertEqual(found, 0)
        self.assertFalse(wrapped)
        found, wrapped, same = t.find_span(body, "aaa", 0, True)
        self.assertEqual(found, 8)
        self.assertTrue(wrapped)
        self.assertFalse(same)

    def test_only_one_stays(self):
        found, wrapped, same = t.find_span("solo qui", "qui", 8, False)
        self.assertTrue(wrapped)
        self.assertTrue(same)
        self.assertEqual(found, 5)
        missing, _wrap, _same = t.find_span("solo qui", "niente", 0, False)
        self.assertEqual(missing, -1)

    def test_run_keeps_a_window_and_txt_does_not_run(self):
        cmd = t.run_command(r"J:\Juve\avvia.cmd", "py")
        self.assertTrue(cmd[0].lower().endswith("cmd.exe"))
        self.assertEqual(cmd[1], "/k")
        self.assertTrue(cmd[-1].endswith("avvia.cmd"))
        if os.path.isfile(cmd[0]):
            self.assertIn("system32", cmd[0].replace("/", "\\").lower())
            self.assertNotIn("SYSTEM32", cmd[0])
        ps1 = t.run_command(r"J:\Juve\nota.ps1", "py")
        self.assertTrue(ps1[0].lower().endswith("powershell.exe"))
        self.assertIn("-NoExit", ps1)
        self.assertIn("-File", ps1)
        if os.path.isfile(ps1[0]):
            self.assertIn("system32", ps1[0].replace("/", "\\").lower())
            self.assertNotIn("SYSTEM32", ps1[0])
        py = t.run_command(r"J:\Juve\nota.py", r"C:\Python\python.exe")
        self.assertEqual(py[0], r"C:\Python\python.exe")
        self.assertEqual(t.run_command(r"J:\Juve\nota.txt", "py"), [])
        self.assertTrue(t.is_runnable(r"J:\Juve\avvia.bat"))
        self.assertFalse(t.is_runnable(r"J:\Juve\nota.txt"))

    def test_pick_started_console_finds_the_new_window(self):
        before = [(10, "C:\\WINDOWS\\system32\\cmd.exe")]
        now = [
            (10, "C:\\WINDOWS\\system32\\cmd.exe"),
            (20, "C:\\WINDOWS\\system32\\cmd.exe - J:\\Juve\\avvia.cmd"),
        ]
        self.assertEqual(
            t.pick_started_console(before, r"J:\Juve\avvia.cmd", now),
            20,
        )
        only_new = [(10, "vecchia"), (30, "py.exe")]
        self.assertEqual(
            t.pick_started_console([(10, "vecchia")], r"J:\Juve\nota.py", only_new),
            30,
        )


class ReadonlyCopyTests(unittest.TestCase):
    def test_copy_leaves_the_original(self):
        folder = tempfile.mkdtemp()
        src = os.path.join(folder, "lezione.docx")
        with open(src, "wb") as handle:
            handle.write(b"PK originale")
        dest_dir = os.path.join(folder, "copie")
        dest = t.readonly_copy(src, dest_dir)
        with open(src, "rb") as handle:
            self.assertEqual(handle.read(), b"PK originale")
        with open(dest, "rb") as handle:
            self.assertEqual(handle.read(), b"PK originale")
        self.assertIn("sola-lettura", os.path.basename(dest))
        mode = os.stat(dest).st_mode
        self.assertFalse(mode & stat.S_IWRITE)
        sentence = t.readonly_sentence(src, dest)
        self.assertIn("in sola lettura", sentence)
        self.assertIn("Il file di partenza resta com'è.", sentence)
        self.assertIn(dest, sentence)


class QuitListTests(unittest.TestCase):
    def test_lists_every_changed_file(self):
        sentence = t.quit_files_sentence(["Alice.docx", "nota.txt"])
        self.assertIn("Alice.docx", sentence)
        self.assertIn("nota.txt", sentence)
        self.assertIn("2", sentence)
        self.assertIn("Invio sul pulsante, o un clic.", sentence)
        self.assertEqual(t.quit_files_sentence(["solo.txt"]), "")


class OfficeRoundtripTests(unittest.TestCase):
    def test_docx_rewrites_paragraphs_and_keeps_other_parts(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "nota.docx")
        document = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body>"
            "<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>Vecchio</w:t></w:r></w:p>"
            "<w:p><w:r><w:t>Secondo</w:t></w:r></w:p>"
            "</w:body></w:document>"
        )
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml", document)
            archive.writestr("word/media/extra.bin", b"figura")
        target, _note = t.save_office(path, "Riga uno\nRiga due")
        self.assertEqual(os.path.normcase(target), os.path.normcase(path))
        text, _enc, _nl = t.load_office(path)
        self.assertIn("Riga uno", text)
        self.assertIn("Riga due", text)
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(archive.read("word/media/extra.bin"), b"figura")

    def test_rtf_roundtrip(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "nota.rtf")
        with open(path, "w", encoding="cp1252") as handle:
            handle.write(r"{\rtf1\ansi Vecchio\par}")
        t.save_office(path, "Riga uno\nRiga due")
        text, _enc, _nl = t.load_office(path)
        self.assertIn("Riga uno", text)
        self.assertIn("Riga due", text)

    def test_odt_rewrites_body_and_keeps_other_parts(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "nota.odt")
        content = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<office:document-content'
            ' xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"'
            ' xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
            "<office:body><office:text>"
            "<text:p>Vecchio</text:p>"
            "</office:text></office:body>"
            "</office:document-content>"
        )
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("content.xml", content)
            archive.writestr("styles.xml", b"<styles/>")
        t.save_office(path, "Riga uno\nRiga due")
        text, _enc, _nl = t.load_office(path)
        self.assertIn("Riga uno", text)
        self.assertIn("Riga due", text)
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(archive.read("styles.xml"), b"<styles/>")

    def test_doc_writes_docx_beside_and_leaves_the_original(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "vecchio.doc")
        original = b"\xD0\xCF\x11\xE0" + b"\x00" * 64
        with open(path, "wb") as handle:
            handle.write(original)
        target, note = t.save_office(path, "Riga uno\nRiga due")
        self.assertTrue(target.lower().endswith(".docx"))
        self.assertNotEqual(os.path.normcase(target), os.path.normcase(path))
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(), original)
        text, _enc, _nl = t.load_office(target)
        self.assertIn("Riga uno", text)
        self.assertIn("Riga due", text)
        self.assertIn(".doc", note)


class DirtyAndQuitTests(unittest.TestCase):
    def test_newlines_alone_are_not_a_change(self):
        self.assertFalse(t.text_is_dirty("a\n", "a\r\n"))
        self.assertFalse(t.text_is_dirty("a\r\nb", "a\nb"))
        self.assertTrue(t.text_is_dirty("a", "ab"))

    def test_long_docx_name_keeps_the_extension(self):
        name, shortened = t.clamp_filename("a" * 400 + ".docx", ".docx")
        self.assertTrue(shortened)
        self.assertLessEqual(len(name), 255)
        self.assertTrue(name.endswith(".docx"))

    def test_one_changed_file_is_asked_without_a_list(self):
        self.assertEqual(t.quit_files_sentence(["ricetta.docx"]), "")

    def test_two_changed_files_are_listed(self):
        phrase = t.quit_files_sentence(["uno.docx", "due.txt"])
        self.assertIn("2 file da salvare", phrase)
        self.assertIn("uno.docx", phrase)
        self.assertIn("due.txt", phrase)
        self.assertIn("Invio sul pulsante, o un clic.", phrase)

    def test_frames_to_ask_keeps_only_changed_editors(self):
        class _Frame:
            def __init__(self, dirty):
                self.dirty = dirty

            def _dirty(self):
                return self.dirty

        dirty = _Frame(True)
        clean = _Frame(False)
        found = t.frames_to_ask([dirty, clean, dirty])
        self.assertEqual(found, [dirty])


class PdfChoiceTests(unittest.TestCase):
    def test_missing_page_says_what_the_file_has(self):
        import rtad_docstruct as doc

        pages, ok, phrase = doc.resolve_pdf_print_choice(
            "9", [], [], [], 2
        )
        self.assertEqual(pages, [])
        self.assertFalse(ok)
        self.assertIn("non c'è", phrase)
        self.assertIn("dalla 1 alla 2", phrase)

    def test_extract_does_not_change_the_original(self):
        import rtad_docstruct as doc
        from pypdf import PdfWriter

        folder = tempfile.mkdtemp()
        src = os.path.join(folder, "prova.pdf")
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        writer.add_blank_page(width=200, height=200)
        with open(src, "wb") as handle:
            writer.write(handle)
        with open(src, "rb") as handle:
            before = handle.read()
        dest = os.path.join(folder, "scelta.pdf")
        ok, err = doc.write_pdf_pages(src, dest, [2])
        self.assertTrue(ok, err)
        with open(src, "rb") as handle:
            self.assertEqual(handle.read(), before)
        from pypdf import PdfReader

        self.assertEqual(len(PdfReader(dest).pages), 1)
        self.assertEqual(len(PdfReader(src).pages), 2)


class CloseHookTests(unittest.TestCase):
    def test_program_close_goes_through_confirm(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        paths = [
            os.path.join(root, "Standalone", "app_gui.py"),
            os.path.join(
                root,
                "addon",
                "globalPlugins",
                "ricerca_testuale",
                "__init__.py",
            ),
        ]
        for path in paths:
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("self.Bind(wx.EVT_CLOSE, self.on_close)", text)
            self.assertIn("rtad_textedit.confirm_quit()", text)
            self.assertIn("self.Close()", text)


class SaveAnnounceTests(unittest.TestCase):
    def test_save_phrase_stays_after_close(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        paths = [
            os.path.join(root, "Standalone", "rtad_textedit.py"),
            os.path.join(
                root,
                "addon",
                "globalPlugins",
                "ricerca_testuale",
                "lib",
                "rtad_textedit.py",
            ),
        ]
        for path in paths:
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn('bits = [f"Testo salvato in {self.path}."]', text)
            self.assertIn("self._announce_save(", text)
            self.assertIn('self.status.SetName("Esito salvataggio")', text)
            self.assertIn("wx.CallLater(400, later)", text)
            self.assertIn("self._show_saved_elsewhere()", text)
            self.assertIn("DELAY_SAVE_VOICE = False", text)
        with open(
            os.path.join(root, "Standalone", "app_gui.py"),
            "r",
            encoding="utf-8",
        ) as handle:
            sa = handle.read()
        self.assertIn("rtad_textedit.DELAY_SAVE_VOICE = True", sa)
        with open(
            os.path.join(
                root,
                "addon",
                "globalPlugins",
                "ricerca_testuale",
                "__init__.py",
            ),
            "r",
            encoding="utf-8",
        ) as handle:
            addon = handle.read()
        self.assertNotIn("DELAY_SAVE_VOICE = True", addon)


if __name__ == "__main__":
    unittest.main()
