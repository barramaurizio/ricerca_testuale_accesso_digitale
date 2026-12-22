# -*- coding: utf-8 -*-
"""Scheda del brano: unione sul PC e lettura della risposta AcoustID."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Standalone"))

import rtad_acoustid as ac  # noqa: E402
import rtad_player as player  # noqa: E402


class _Piece:
    def __init__(self, path, duration, mode="all", start=None, end=None):
        self.path = path
        self.duration = duration
        self.mode = mode
        self.start = start
        self.end = end

    def span(self):
        return float(self.duration or 0)


def main() -> int:
    sample = {
        "status": "ok",
        "results": [
            {
                "score": 0.2,
                "recordings": [{"title": "Basso", "artists": [{"name": "No"}]}],
            },
            {
                "score": 0.91,
                "recordings": [
                    {
                        "title": "Nel blu dipinto di blu",
                        "artists": [{"name": "Domenico Modugno"}],
                    }
                ],
            },
        ],
    }
    found = ac.parse_lookup(sample)
    assert found["title"] == "Nel blu dipinto di blu", found
    assert found["artist"] == "Domenico Modugno", found
    assert not found["miss"]

    miss = ac.parse_lookup({"status": "ok", "results": [{"score": 0.2, "recordings": []}]})
    assert miss["miss"] and not miss["title"]

    bad = ac.parse_lookup({"status": "error", "error": {"code": 21, "message": "user_key_required"}})
    assert bad["badkey"] and not bad["offline"]
    busy = ac.parse_lookup({"status": "error", "error": {"code": 14}})
    assert busy["busy"]

    assert ac._meta_escape("A=B; C#") == "A\\=B\\; C\\#"

    pieces = [
        _Piece("a.mp3", 10),
        _Piece("b.mp3", 30, mode="keep", start=5, end=15),
        _Piece("c.mp3", 20, mode="drop", start=8, end=12),
    ]
    segments = ac.layout_union(pieces)
    assert len(segments) == 4, segments
    assert segments[0]["start"] == 0 and segments[0]["end"] == 10
    assert segments[1]["start"] == 10 and segments[1]["end"] == 20
    assert abs(segments[2]["end"] - segments[2]["start"] - 8) < 0.01, segments[2]
    assert abs(segments[3]["end"] - segments[3]["start"] - 8) < 0.01, segments[3]
    assert segments[-1]["end"] == 10 + 10 + 16, segments

    info = {
        "segments": [
            {"start": 0, "end": 10, "title": "Prima", "artist": "Ada"},
            {"start": 10, "end": 20, "title": "", "artist": ""},
        ]
    }
    said = player.track_phrase(info, "unione.mp3", 2)
    assert said == "Adesso: Prima. Autore: Ada.", said
    empty = player.track_phrase(info, "unione.mp3", 12)
    assert empty.startswith(player.MSG_TRACK_EMPTY), empty
    assert "Titolo:" not in empty
    unknown = dict(info)
    unknown["segments"] = [
        {"start": 10, "end": 20, "title": "", "artist": "", "unknown": True}
    ]
    unknown_phrase = player.track_phrase(unknown, "unione.mp3", 12)
    assert unknown_phrase.startswith(player.MSG_TRACK_UNKNOWN), unknown_phrase
    assert unknown_phrase.endswith("Nome del file: unione.mp3."), unknown_phrase
    noted = {"acoust_note": player.MSG_TRACK_OFFLINE}
    noted_phrase = player.track_phrase(noted, "solo.mp3", 1)
    assert noted_phrase.startswith(player.MSG_TRACK_OFFLINE), noted_phrase
    assert "Nome del file: solo.mp3." in noted_phrase
    missed = {"acoust_miss": True}
    missed_phrase = player.track_phrase(missed, "solo.mp3", 1)
    assert missed_phrase.startswith(player.MSG_TRACK_UNKNOWN), missed_phrase
    assert "Nome del file: solo.mp3." in missed_phrase
    heard = {
        "heard": {
            "miss": False,
            "start": 0,
            "end": 200,
            "title": "Nel blu",
            "artist": "Modugno",
        }
    }
    heard_phrase = player.track_phrase(heard, "volare.mp3", 10)
    assert heard_phrase.startswith(
        "Il servizio dice: Nel blu. Autore: Modugno."
    ), heard_phrase
    assert player.MSG_FILE_UNTAGGED in heard_phrase, heard_phrase
    assert player.MSG_TRACK_EMPTY not in heard_phrase, heard_phrase
    assert heard_phrase.endswith("Nome del file: volare.mp3."), heard_phrase
    short = player.track_short(heard, "volare.mp3", 10)
    assert "Il servizio dice: Nel blu." in short and "Nome del file: volare.mp3." in short, short
    assert player.MSG_FILE_UNTAGGED in short, short

    start, end = ac.resolve_stretch("x.mp3", 12, info, 100)
    assert (start, end) == (10, 20), (start, end)
    whole = ac.resolve_stretch("x.mp3", 3, {}, 180)
    assert whole == (0.0, 180), whole
    clipped = ac.clip_fingerprint_stretch(0.0, 733.57, 360)
    assert clipped == (0.0, 120.0), clipped
    near_end = ac.clip_fingerprint_stretch(600.0, 733.57, 730)
    assert near_end == (600.0, 720.0), near_end
    short_clip = ac.clip_fingerprint_stretch(10.0, 20.0, 12)
    assert short_clip == (10.0, 20.0), short_clip
    from_start = ac.fingerprint_window(
        "x.mp3", 360, {"segments": [{"start": 300.0, "end": 480.0}]}, 900
    )
    assert from_start == (300.0, 420.0), from_start

    with tempfile.TemporaryDirectory() as tmp:
        media = os.path.join(tmp, "unione.mp3")
        with open(media, "wb") as handle:
            handle.write(b"not-audio")
        ac.write_sidecar(media, info["segments"])
        card = player.read_track_card(media)
        assert len(card["segments"]) == 2, card
        again = ac.read_sidecar(media)
        assert again[0]["title"] == "Prima"

    assert ac.can_lookup() in (True, False)
    print("OK test_rtad_acoustid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
