# -*- coding: utf-8 -*-
"""Prove della dettatura: testo, orario, taglio del parlato. Senza microfono."""
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "Standalone"))

import rtad_dictate as d  # noqa: E402


class TextTests(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(d.format_clock(0), "00:00")
        self.assertEqual(d.format_clock(65), "01:05")
        self.assertEqual(d.format_clock(3661), "1:01:01")

    def test_alignment_phrase(self):
        self.assertEqual(d.alignment_phrase(0, 0), "Avanzamento. In attesa.")
        self.assertIn("100 per cento", d.alignment_phrase(90, 90))
        self.assertIn("01:30", d.alignment_phrase(90, 240))
        self.assertIn("04:00", d.alignment_phrase(90, 240))
        self.assertIn("38 per cento", d.alignment_phrase(90, 240))

    def test_lone_thanks_dropped(self):
        self.assertEqual(d.keep_phrase("Grazie."), "")
        self.assertIn("irisina", d.keep_phrase("Si chiamava irisina. Grazie."))

    def test_overlap_is_cut(self):
        previous = "Siamo a Vinci, siamo a Firenze, abitavano vicino"
        new = "abitavano vicino tra l'altro questi due personaggi"
        self.assertEqual(
            d.trim_overlap(previous, new),
            "tra l'altro questi due personaggi",
        )

    def test_repeats_collapse(self):
        line = "C'è un testo di Santia M.T.T.S."
        self.assertEqual(d.keep_phrase(f"{line} {line} {line}"), line)
        self.assertEqual(d.keep_phrase("Il prossimo ascolto parte vuoto."), "")
        self.assertTrue(d.same_phrase(line, line + " " + line))

    def test_junk_dropped(self):
        self.assertEqual(d.keep_phrase("Grazie per la visione."), "")
        self.assertEqual(d.keep_phrase("thanks for watching"), "")
        self.assertEqual(d.keep_phrase("La spalla resta bassa."), "La spalla resta bassa.")

    def test_label_echo_dropped(self):
        echo = "Testo della dettatura testo della dettaturra testo della dettaturra"
        self.assertTrue(d.label_echo(echo))
        self.assertEqual(d.keep_phrase(echo), "")
        self.assertFalse(d.label_echo("Nel testo della dettatura ho detto ciao."))
        self.assertIn("ciao", d.keep_phrase("Nel testo della dettatura ho detto ciao."))

    def test_append_and_stamp(self):
        body = d.append_phrase("", "Prima frase", 0, 3, True)
        self.assertEqual(body, "[00:03] Prima frase")
        body = d.append_phrase(body, "segue", 0.2, 6, True)
        self.assertEqual(body, "[00:03] Prima frase segue")
        body = d.append_phrase(body, "Dopo la pausa", 2.0, 12, True)
        self.assertEqual(body, "[00:03] Prima frase segue\n[00:12] Dopo la pausa")

    def test_append_without_stamp(self):
        body = d.append_phrase("", "Solo testo", 0, 4, False)
        self.assertEqual(body, "Solo testo")

    def test_append_keeps_pause_newline(self):
        body = d.append_phrase("Già detto.", "Prima frase.\nDopo la pausa lunga.", 0.2, 6, False)
        self.assertEqual(body, "Già detto. Prima frase.\nDopo la pausa lunga.")

    def test_find_wraps(self):
        text = "spalla e ginocchio, poi ancora la spalla"
        first = d.find_next(text, "spalla", 0)
        self.assertEqual(first, 0)
        second = d.find_next(text, "spalla", first + len("spalla"))
        self.assertGreater(second, first)
        wrapped = d.find_next(text, "spalla", second + len("spalla"))
        self.assertEqual(wrapped, 0)
        self.assertEqual(d.find_next(text, "tallone", 0), -1)

    def test_find_previous(self):
        text = "spalla e ginocchio, poi ancora la spalla"
        last = d.find_previous(text, "spalla", len(text))
        self.assertGreater(last, 0)
        earlier = d.find_previous(text, "spalla", last)
        self.assertEqual(earlier, 0)
        wrapped = d.find_previous(text, "spalla", 0)
        self.assertEqual(wrapped, last)
        self.assertEqual(d.find_previous(text, "tallone", 4), -1)

    def test_name(self):
        when = datetime.datetime(2026, 12, 5, 11, 4)
        self.assertEqual(d.file_name("", when), "Dettatura-05-12-2026-1104.txt")
        self.assertEqual(d.file_name("ISSA lezione", when), "ISSA lezione-05-12-2026-1104.txt")
        self.assertEqual(d.file_name("a/b:c", when), "a b c-05-12-2026-1104.txt")
        kept = "A" * 70
        self.assertEqual(
            d.file_name(kept, when),
            kept + "-05-12-2026-1104.txt",
        )
        made = d.file_name("B" * 400, when)
        self.assertEqual(len(made), 255)
        self.assertTrue(made.endswith("-05-12-2026-1104.txt"))
        self.assertEqual(made[:234], "B" * 234)

    def test_unique(self):
        folder = os.path.join(os.path.dirname(__file__), "_tmp_dictate_names")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, "Nota.txt")
        when = datetime.datetime(2026, 12, 5, 11, 4)
        long_name = d.file_name("C" * 400, when)
        long_path = os.path.join(folder, long_name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("x")
        try:
            made = d.unique_path(folder, "Nota.txt")
            self.assertTrue(made.endswith("Nota (1).txt"))
            self.assertEqual(len(long_name), 255)
            with open(long_path, "w", encoding="utf-8") as handle:
                handle.write("x")
            again = d.unique_path(folder, long_name)
            self.assertLessEqual(len(os.path.basename(again)), 255)
            self.assertTrue(os.path.basename(again).endswith(" (1).txt"))
        finally:
            for leftover in (path, long_path):
                if os.path.isfile(leftover):
                    os.remove(leftover)
            os.rmdir(folder)

    def test_prompt_drops_clock(self):
        self.assertEqual(d.prompt_tail("[00:03] Spalla bassa"), "Spalla bassa")

    def test_missed_stretch_names_the_clock(self):
        hole = d.missed_stretch(0, 60)
        self.assertEqual(hole, "Da 00:00 a 01:00 questo tratto non è stato scritto.")
        self.assertEqual(
            d.missed_stretch(60, 120),
            "Da 01:00 a 02:00 questo tratto non è stato scritto.",
        )
        body = d.append_phrase(hole, "Il lattato continua.", d._GAP_SEC, 60, False)
        self.assertEqual(body, hole + "\nIl lattato continua.")

    def test_status_keeps_every_unwritten_stretch(self):
        first = d.missed_stretch(12 * 60, 13 * 60)
        second = d.missed_stretch(19 * 60, 20 * 60)
        kept = d.remember_stretch([], first)
        kept = d.remember_stretch(kept, second)
        self.assertEqual(kept, [first, second])
        self.assertEqual(d.remember_stretch(kept, second), [first, second])
        both = first + " " + second
        self.assertEqual(d.attach_stretches(second, kept), both)
        self.assertEqual(d.attach_stretches("Sento la voce.", []), "Sento la voce.")
        end = d.MSG_AUDIO_KEPT + " " + both
        self.assertEqual(d.attach_stretches(d.MSG_AUDIO_KEPT, kept), end)
        self.assertEqual(d.attach_stretches(end, kept), end)

    def test_new_words_are_not_a_repeated_hallucination(self):
        junk = ("www.mesmerism.info " * 8).strip()
        session = d.DictateSession(False, "", "it", None)
        session._prompt = d.prompt_tail(junk, 120)
        self.assertTrue(session._only_repeat(junk))
        lesson = junk + " Il lattato si forma nel muscolo durante lo sforzo."
        self.assertFalse(session._only_repeat(lesson))
        self.assertFalse(d.repeated_only(junk, lesson))
        session._drop_hallucination_tail(junk)
        self.assertEqual(session._prompt, "")
        self.assertTrue(session._only_repeat("www.mesmerism.info"))
        self.assertFalse(session._only_repeat(lesson))
        session._heard = False
        session._remember_tail(lesson)
        self.assertNotEqual(session._prompt, "")
        self.assertFalse(d.repeated_only(session._echo, session._prompt))

    def test_wav_header(self):
        data = d.wav_bytes([0.0, 0.5, -0.5], 16000)
        self.assertTrue(data.startswith(b"RIFF"))
        self.assertIn(b"WAVE", data[:16])

    def test_normalize_lifts_quiet_speech(self):
        quiet = [0.01] * 100
        louder = d.normalize_speech(quiet)
        self.assertGreater(d._rms(louder), d._rms(quiet))
        loud = [0.4] * 100
        self.assertEqual(d.normalize_speech(loud), loud)

    def test_pauses_close_the_sentence(self):
        segments = [
            {"start": 0.0, "end": 1.2, "text": "si alzano da letto"},
            {"start": 2.4, "end": 4.0, "text": "prendono la macchina"},
            {"start": 4.2, "end": 6.0, "text": "e poi escono"},
        ]
        text = d.text_with_pauses(segments)
        self.assertIn("letto.", text)
        self.assertIn("\n", text)
        self.assertIn("macchina e poi escono", text)

    def test_fix_only_the_written_pair(self):
        words = "parmigiano = Parmisano, ricerca sessuale = Ricerca Testuale"
        text = "Si chiama parmigiano. Poi ricerca sessuale. E la parola sessuale resta."
        fixed = d.apply_fixes(words, text)
        self.assertIn("Parmisano", fixed)
        self.assertNotIn("parmigiano", fixed.lower())
        self.assertIn("Ricerca Testuale", fixed)
        self.assertIn("parola sessuale", fixed)
        self.assertIn("Parmisano", d.build_prompt(words, ""))

    def test_drops_invented_news_line(self):
        text = (
            "Parmigiano è il nostro astronauta. "
            "Siamo attaccati all'inizio della notizia."
        )
        kept = d.keep_phrase(text)
        self.assertIn("astronauta", kept)
        self.assertNotIn("notizia", kept)

    def test_lesson_words_do_not_leak(self):
        self.assertEqual(
            d.strip_hint("ufficio, irisina", "ufficio irisina si siedono in ufficio"),
            "si siedono in ufficio",
        )
        self.assertIn("ufficio", d.build_prompt("ufficio, irisina", "si siedono"))

    def test_resample_keeps_rate_drop(self):
        mono = d.resample_mono([0.2, -0.2] * 48, 1, 48000, 16000)
        self.assertGreater(len(mono), 10)
        self.assertLess(len(mono), 40)

    def test_resample_stereo(self):
        stereo = [1.0, -1.0, 1.0, -1.0]
        mono = d.resample_mono(stereo, 2, 16000, 16000)
        self.assertEqual(len(mono), 2)
        self.assertAlmostEqual(mono[0], 0.0)

    def test_utterance_splits_on_silence(self):
        buf = d.UtteranceBuffer(silence_ms=200, min_ms=100, max_ms=2000, threshold=0.05)
        loud = [0.2] * 1600
        quiet = [0.0] * 4000
        ready = []
        ready.extend(buf.push(loud, 0.0))
        ready.extend(buf.push(quiet, 0.1))
        self.assertEqual(len(ready), 1)
        start, samples = ready[0]
        self.assertEqual(start, 0.0)
        self.assertGreater(len(samples), 1000)

    def test_endpoints_exist(self):
        mics = d.list_endpoints(False)
        outs = d.list_endpoints(True)
        self.assertTrue(mics, mics)
        self.assertTrue(outs, outs)
        self.assertTrue(mics[0].get("name"))
        self.assertTrue(outs[0].get("id"))


if __name__ == "__main__":
    unittest.main()
