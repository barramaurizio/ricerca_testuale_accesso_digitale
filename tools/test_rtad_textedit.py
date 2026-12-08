# -*- coding: utf-8 -*-
"""Prove dell'editor di testo: .txt sì, Word e RTF in sola lettura."""
import os
import stat
import sys
import tempfile
import unittest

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

    def test_office_is_readonly(self):
        for name in ("a.docx", "a.doc", "a.rtf", "a.odt"):
            self.assertTrue(t.is_office_readonly(name))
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
        self.assertEqual(cmd[:2], ["cmd.exe", "/k"])
        self.assertTrue(cmd[-1].endswith("avvia.cmd"))
        ps1 = t.run_command(r"J:\Juve\nota.ps1", "py")
        self.assertIn("-NoExit", ps1)
        self.assertIn("-File", ps1)
        py = t.run_command(r"J:\Juve\nota.py", r"C:\Python\python.exe")
        self.assertEqual(py[0], r"C:\Python\python.exe")
        self.assertEqual(t.run_command(r"J:\Juve\nota.txt", "py"), [])
        self.assertTrue(t.is_runnable(r"J:\Juve\avvia.bat"))
        self.assertFalse(t.is_runnable(r"J:\Juve\nota.txt"))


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


if __name__ == "__main__":
    unittest.main()
