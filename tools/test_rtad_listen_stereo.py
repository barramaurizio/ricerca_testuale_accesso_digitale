# -*- coding: utf-8 -*-
"""L'ascolto del riproduttore tiene i due canali."""
import math
import os
import struct
import sys
import tempfile
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Standalone"))

import rtad_clip


def check(ok, label):
    if not ok:
        raise SystemExit("FALLITA: " + label)
    print("OK", label)


def write_stereo(path):
    rate = 48000
    frames = rate // 2
    samples = []
    for i in range(frames):
        t = i / float(rate)
        left = int(12000 * math.sin(2 * math.pi * 440 * t))
        right = int(12000 * math.sin(2 * math.pi * 660 * t))
        samples.extend((left, right))
    with wave.open(path, "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(struct.pack("<" + "h" * len(samples), *samples))


def channel_diff(path):
    with wave.open(path, "rb") as handle:
        channels = handle.getnchannels()
        rate = handle.getframerate()
        raw = handle.readframes(handle.getnframes())
    samples = struct.unpack("<" + "h" * (len(raw) // 2), raw)
    if channels < 2:
        return channels, rate, 0
    md = 0
    for i in range(len(samples) // 2):
        d = abs(samples[i * 2] - samples[i * 2 + 1])
        if d > md:
            md = d
    return channels, rate, md


def main():
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "stereo.wav")
        dest = os.path.join(tmp, "ascolto.wav")
        write_stereo(src)
        piece = rtad_clip.Piece(src)
        piece.has_audio = True
        piece.duration = 0.5
        ok, phrase = rtad_clip.preview_wav(piece, dest)
        check(ok, "preview_wav " + phrase)
        channels, rate, md = channel_diff(dest)
        check(channels == 2, "ascolto stereo")
        check(rate == 48000, "frequenza originale")
        check(md > 1000, "canali diversi")
        dest2 = os.path.join(tmp, "ascolto-da.wav")
        ok, phrase = rtad_clip.preview_wav_from(piece, dest2, 0.1)
        check(ok, "preview_wav_from " + phrase)
        channels, rate, md = channel_diff(dest2)
        check(channels == 2, "salto stereo")
        check(md > 1000, "salto canali diversi")
    print("TUTTE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
