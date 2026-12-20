# -*- coding: utf-8 -*-
"""Prove della 2.0.33: nome di una sola emoji, nome del registratore."""
import math
import os
import sys
import tempfile
import wave
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Standalone"))

import ctypes
import struct

import rtad_dictate
import rtad_ocr
import rtad_record


def check(ok, label):
    if not ok:
        raise SystemExit("FALLITA: " + label)
    print("OK", label)


def main():
    check(rtad_ocr.post_piece("🫂") == "🫂", "emoji sola 🫂")
    check(rtad_ocr.post_piece("🎯") == "🎯", "emoji sola 🎯")
    check(rtad_ocr.post_piece("#RomaJuve 🔜") == "#RomaJuve 🔜", "post corto resta")
    check(not rtad_ocr.post_piece("x"), "una lettera sola resta fuori")
    check(not rtad_ocr.post_piece("facebook"), "nome di sito")
    check(
        rtad_ocr.suggest_image_save_stem(
            "https://x.com/ilbianconerocom/status/1",
            "https://pbs.twimg.com/media/HZ7Y3yjWYAA19rp.jpg",
            "🫂",
        )
        == "🫂",
        "salva immagine usa l'emoji",
    )
    check(
        rtad_ocr.prefer_longer_title("🎯", "Titolo yt-dlp") == "🎯",
        "salva video usa l'emoji",
    )
    when = datetime(2026, 12, 20, 10, 30)
    name = rtad_record.file_name("Lezione", when, ".mp3")
    check(name == "Lezione-20-12-2026-1030.mp3", "nome con data")
    empty = rtad_record.file_name("", when, ".wav")
    check(empty == "Registrazione-20-12-2026-1030.wav", "nome vuoto")
    folder = tempfile.mkdtemp()
    wav = os.path.join(folder, "prova.wav")
    samples = [0.0, 0.1, -0.1, 0.0] * 100
    rtad_record.write_wav(wav, samples, 1, 16000)
    with wave.open(wav, "rb") as handle:
        check(handle.getnchannels() == 1, "wav mono")
        check(handle.getframerate() == 16000, "wav 16 kHz")
        check(handle.getnframes() == 400, "wav campioni")
    raw_pcm = rtad_record.pcm_bytes([0.0, 0.5, -0.5])
    check(len(raw_pcm) == 6, "pcm 16 bit da tre campioni")
    quiet = os.path.join(folder, "basso.wav")
    loud = os.path.join(folder, "alto.wav")
    rtad_record.write_wav(quiet, [0.0, 0.2, -0.2, 0.0] * 50, 1, 16000)
    gain = rtad_record.peak_gain(quiet)
    check(gain > 4.0, "guadagno alza un parlato basso")
    rtad_record.apply_peak_gain(quiet, loud, gain)
    peak = rtad_record.wav_peak(loud)
    check(0.88 <= peak <= 0.90, "picco portato a -1 dB")
    os.remove(quiet)
    os.remove(loud)
    stereo = os.path.join(folder, "casse.wav")
    raised = os.path.join(folder, "casse.mp3")
    quiet_stereo = [0.0, 0.2, -0.15, 0.18] * 8000
    rtad_record.write_wav(stereo, quiet_stereo, 2, 16000)
    gain_stereo = rtad_record.peak_gain(stereo)
    check(gain_stereo > 3.0, "guadagno anche da Ciò che senti")
    ok, err = rtad_record.convert_wav(stereo, raised, ".mp3")
    check(ok, "mp3 dalle casse: " + (err or "ok"))
    peak_db = rtad_record.file_peak_db(raised)
    check(peak_db is not None and -1.6 <= peak_db <= -0.5, "mp3 basso portato a -1 dB")
    os.remove(stereo)
    os.remove(raised)
    faint = os.path.join(folder, "faint.wav")
    faint_out = os.path.join(folder, "faint.mp3")
    faint_stereo = [0.0, 0.008, -0.006, 0.007] * 8000
    rtad_record.write_wav(faint, faint_stereo, 2, 16000)
    gain_faint = rtad_record.peak_gain(faint)
    check(gain_faint > 50.0, "guadagno alza anche una presa a -42 dB")
    ok, err = rtad_record.convert_wav(faint, faint_out, ".mp3")
    check(ok, "mp3 da presa bassa: " + (err or "ok"))
    faint_db = rtad_record.file_peak_db(faint_out)
    check(faint_db is not None and -1.6 <= faint_db <= -0.5, "presa a -42 dB portata a -1 dB")
    os.remove(faint)
    os.remove(faint_out)
    temp = rtad_record.temp_record_path()
    check(temp.lower().endswith(".wav"), "copia temporanea wav")
    check("RTAD-registrazione-" in os.path.basename(temp), "nome copia temporanea")
    check(ctypes.sizeof(rtad_dictate._WAVEFORMATEX) == 18, "formato audio 18 byte")
    check(ctypes.sizeof(rtad_dictate._WAVEFORMATEXTENSIBLE) == 40, "formato esteso 40 byte")
    raw = struct.pack("<f", 0.25)
    decoded = rtad_dictate._decode(raw, 1, 32, rtad_dictate._FLOAT)
    check(abs(decoded[0] - 0.25) < 0.0001, "float 32 bit resta float")
    pcm = struct.pack("<i", 1073741824)
    decoded_pcm = rtad_dictate._decode(pcm, 1, 32, rtad_dictate._PCM)
    check(abs(decoded_pcm[0] - 0.5) < 0.0001, "pcm 32 bit resta pcm")
    same = rtad_record.match_capture([0.1, -0.2, 0.3, -0.4], 2, 48000, 2, 48000)
    check(len(same) == 4, "stesso formato resta")
    mono = rtad_record.match_capture([0.2, 0.4, -0.2, 0.0], 2, 48000, 1, 48000)
    check(len(mono) == 2 and abs(mono[0] - 0.3) < 0.0001, "stereo verso mono")
    stereo = rtad_record.match_capture([0.5, -0.5], 1, 48000, 2, 48000)
    check(stereo == [0.5, 0.5, -0.5, -0.5], "mono verso stereo")
    up = rtad_record.match_capture([0.0, 1.0], 1, 2, 1, 4)
    check(len(up) == 4, "cambio di frequenza")
    mixed = os.path.join(folder, "mixed.wav")
    rtad_record.write_wav(mixed, ([0.03] * 16000) + ([0.8] * 16000), 1, 16000)
    rtad_record.normalize_segments(mixed, [16000])
    with wave.open(mixed, "rb") as handle:
        raw_mixed = handle.readframes(handle.getnframes())
    values = struct.unpack("<" + "h" * (len(raw_mixed) // 2), raw_mixed)
    first_peak = max(abs(v) for v in values[:16000]) / 32767.0
    second_peak = max(abs(v) for v in values[16000:]) / 32767.0
    first_db = 20.0 * math.log10(first_peak)
    second_db = 20.0 * math.log10(second_peak)
    check(-1.6 <= first_db <= -0.5, "pezzo basso dopo il cambio portato a -1 dB")
    check(-1.6 <= second_db <= -0.5, "pezzo alto dopo il cambio resta a -1 dB")
    os.remove(mixed)
    os.remove(wav)
    os.rmdir(folder)
    print("TUTTE OK")


if __name__ == "__main__":
    main()
