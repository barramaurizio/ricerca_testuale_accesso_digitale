# -*- coding: utf-8 -*-
"""Un .eml in chat è il testo del lettore. Non il MIME, non la casella intera."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "Standalone"))

import rtad_chat as chat  # noqa: E402


RAW = (
    "MIME-Version: 1.0\r\n"
    "Content-Type: text/plain; charset=utf-8\r\n"
    "Subject: Ciao\r\n"
    "From: a@b\r\n"
    "To: c@d\r\n"
    "\r\n"
    "Corpo grezzo che non deve partire.\r\n"
)
READABLE = "Oggetto: Ciao\nDa: a@b\nA: c@d\n\nCiao Maurizio."


class EmlAttachTests(unittest.TestCase):
    def setUp(self):
        self._old = chat._text_extractor
        chat._text_extractor = lambda path: READABLE

    def tearDown(self):
        chat._text_extractor = self._old

    def test_only_eml_enters(self):
        self.assertEqual(chat.attachment_kind("messaggio.eml"), "document")
        self.assertEqual(chat.attachment_kind(r"C:\posta\Inbox"), "")
        self.assertEqual(chat.attachment_kind("casella.mbox"), "")
        self.assertEqual(chat.attachment_kind("casella.mbx"), "")
        self.assertEqual(chat.attachment_kind("outlook.msg"), "")
        wildcard = chat.attachment_wildcard()
        self.assertIn("*.eml", wildcard)
        self.assertNotIn("*.mbox", wildcard)
        self.assertNotIn("*.msg", wildcard)

    def test_gemini_gets_the_reader_text_not_the_mime(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "ciao.eml")
        with open(path, "wb") as handle:
            handle.write(RAW.encode("utf-8"))
        session = {"path": "", "attachments": [], "kind": "free", "title": "Conversazione"}
        ok, message = chat.add_attachment(session, path)
        self.assertTrue(ok)
        self.assertEqual(message, "ciao.eml")
        blocks = chat.attachment_blocks(session)
        self.assertIn("Ciao Maurizio.", blocks)
        self.assertIn("Oggetto: Ciao", blocks)
        self.assertNotIn("MIME-Version", blocks)
        self.assertNotIn("Corpo grezzo", blocks)

    def test_empty_message_says_there_is_no_text(self):
        chat._text_extractor = lambda path: ""
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "vuoto.eml")
        with open(path, "wb") as handle:
            handle.write(b"")
        session = {"path": "", "attachments": [], "kind": "free", "title": "Conversazione"}
        ok, message = chat.add_attachment(session, path)
        self.assertFalse(ok)
        self.assertIn("non c'è testo da leggere.", message)
        self.assertEqual(session["attachments"], [])

    def test_without_extractor_the_raw_mime_is_not_sent(self):
        chat._text_extractor = None
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "ciao.eml")
        with open(path, "wb") as handle:
            handle.write(RAW.encode("utf-8"))
        self.assertEqual(chat._attachment_document_text(path), "")
