# -*- coding: utf-8 -*-
"""Riconoscimento del brano (2.0.17).

Due strade, nella stessa scheda del riproduttore.

1. Unione fatta qui. Ogni pezzo tiene titolo e autore, se il file li aveva.
   Il file unito porta accanto un elenco dei tratti. Mentre suona, la scheda
   dice il brano in cui sei. Resta sul PC, senza rete.

    2. Dal suono, con AcoustID. Se titolo e autore non ci sono, e c'è la chiave
   dell'utente e c'è fpcalc, si prende l'inizio del tratto in cui sei, al
   massimo 2 minuti, e si passa al servizio anche la durata di quel tratto.
   AcoustID riconosce un file o un brano intero, non un pezzo a metà come
   Shazam. Serve la rete. fpcalc resta esterno, come ffmpeg.

La chiave dell'applicazione è del programma. Chi usa RTAD incolla solo la
chiave dell'utente. Sta sul PC, nella cartella comune RTAD. Senza quella
chiave non si chiama il servizio.
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request

log = logging.getLogger("rtad.acoustid")

_LOOKUP_URL = "https://api.acoustid.org/v2/lookup"
_APP_KEY = "VLAWGdDOLa"
_SCORE_MIN = 0.5
_FINGERPRINT_SEC = 120.0
_MIN_STRETCH_SEC = 8.0
# Sotto questa durata il file è un brano solo: si ascolta dall'inizio.
_WHOLE_FILE_SEC = 6 * 60.0
_SILENCE_NOISE = "-36dB"
_SILENCE_MIN = 0.6
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_silence_cache: dict = {}
_SIDE_SUFFIX = ".rtad-brani.json"

MSG_SAVED = (
    "Chiave AcoustID salvata sul PC. "
    "Per riconoscere un brano servono anche fpcalc, accanto a ffmpeg, e la rete."
)
MSG_REMOVED = "Chiave AcoustID rimossa."
MSG_NEED_USER = "Manca la chiave dell'utente. Senza, non si chiama il servizio."
MSG_SAVE_FAIL = "Impossibile salvare la chiave AcoustID."
_INTRO = (
    "Una chiave di AcoustID, la chiave dell'utente, sul tuo PC. "
    "La chiave dell'applicazione è già nel programma. "
    "Incolla qui la chiave dell'utente. "
    "Dal 1° gennaio 2027 il servizio rifiuta una ricerca senza questa chiave. "
    "Senza la chiave non si chiama il servizio. "
    "Lascia vuoto e conferma per toglierla. "
    "Servono anche fpcalc accanto a ffmpeg, e la rete. "
    "Il servizio gratuito è per un uso non commerciale. "
    "Invio su Salva, o un clic, la tiene. Esc annulla."
)


def _keys_path() -> str:
    root = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "RTAD")
    try:
        os.makedirs(root, exist_ok=True)
    except OSError:
        pass
    return os.path.join(root, "acoustid.json")


def load_keys() -> tuple[str, str]:
    """Chiave dell'applicazione, già nel programma, e chiave dell'utente."""
    path = _keys_path()
    user = ""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict):
            user = str(data.get("user") or "").strip()
    except (OSError, ValueError):
        user = ""
    return _APP_KEY, user


def save_keys(user: str) -> None:
    user = str(user or "").strip()
    path = _keys_path()
    if not user:
        try:
            if os.path.isfile(path):
                os.remove(path)
        except OSError:
            log.exception("acoustid keys remove")
            raise
        return
    folder = os.path.dirname(path)
    os.makedirs(folder, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump({"user": user}, handle)
    os.replace(tmp, path)


def keys_ready() -> bool:
    client, user = load_keys()
    return bool(client and user)


def ffmpeg_exe() -> str:
    try:
        import rtad_media

        found = rtad_media._ffmpeg_exe()
        if found and os.path.isfile(found):
            return found
    except Exception:
        pass
    found = shutil.which("ffmpeg") or ""
    if found and os.path.isfile(found):
        return found
    fixed = r"C:\ffmpeg\bin\ffmpeg.exe"
    if os.path.isfile(fixed):
        return fixed
    return ""


def fpcalc_exe() -> str:
    """fpcalc accanto a ffmpeg, oppure nel PATH. Non entra nell'exe."""
    found = shutil.which("fpcalc") or ""
    if found and os.path.isfile(found):
        return found
    ff = ffmpeg_exe()
    if ff:
        folder = os.path.dirname(ff)
        for name in ("fpcalc.exe", "fpcalc"):
            cand = os.path.join(folder, name)
            if os.path.isfile(cand):
                return cand
    fixed = r"C:\ffmpeg\bin\fpcalc.exe"
    if os.path.isfile(fixed):
        return fixed
    return ""


def can_lookup() -> bool:
    return keys_ready() and bool(fpcalc_exe())


def sidecar_path(media: str) -> str:
    return (media or "") + _SIDE_SUFFIX


def read_sidecar(media: str) -> list:
    path = sidecar_path(media)
    if not path or not os.path.isfile(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return []
    rows = data.get("segments") if isinstance(data, dict) else None
    return _clean_segments(rows)


def write_sidecar(media: str, segments: list) -> None:
    path = sidecar_path(media)
    payload = {"v": 1, "segments": _clean_segments(segments)}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False)
    os.replace(tmp, path)


def _clean_segments(rows) -> list:
    out = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        try:
            start = float(row.get("start") or 0)
            end = float(row.get("end") or 0)
        except (TypeError, ValueError):
            continue
        if end <= start:
            continue
        out.append(
            {
                "start": round(start, 3),
                "end": round(end, 3),
                "title": str(row.get("title") or "").strip(),
                "artist": str(row.get("artist") or "").strip(),
            }
        )
    out.sort(key=lambda item: (item["start"], item["end"]))
    return out


def _span_at(segments: list, sec: float) -> dict | None:
    moment = float(sec or 0)
    for segment in segments or []:
        start = float(segment.get("start") or 0)
        end = float(segment.get("end") or 0)
        if start - 0.05 <= moment < end:
            return segment
    return None


def _keep_ranges(piece) -> list[tuple[float, float]]:
    dur = float(getattr(piece, "duration", 0) or 0)
    mode = getattr(piece, "mode", "all")
    start = getattr(piece, "start", None)
    end = getattr(piece, "end", None)
    if mode == "keep" and start is not None and end is not None:
        left = max(0.0, float(start))
        right = float(end)
        if dur > 0:
            right = min(dur, right)
        if right > left:
            return [(left, right)]
        return []
    if mode == "drop" and start is not None and end is not None:
        left = max(0.0, float(start))
        right = float(end)
        if dur > 0:
            right = min(dur, right)
        ranges = []
        if left > 0.05:
            ranges.append((0.0, left))
        if dur <= 0:
            dur = float(getattr(piece, "span", lambda: 0)() or 0) + max(0.0, right - left)
        if dur > right + 0.05:
            ranges.append((right, dur))
        return ranges
    if dur > 0.05:
        return [(0.0, dur)]
    span = 0.0
    try:
        span = float(piece.span() or 0)
    except Exception:
        span = 0.0
    if span > 0.05:
        return [(0.0, span)]
    return []


def _source_segments(path: str, duration: float) -> list:
    side = read_sidecar(path)
    if side:
        return side
    title = ""
    artist = ""
    try:
        import rtad_player

        card = rtad_player.read_track_card(path) or {}
        chapters = _clean_segments(card.get("chapters") or [])
        title = str(card.get("title") or "").strip()
        artist = str(card.get("artist") or "").strip()
        if len(chapters) >= 2 or (chapters and not (title or artist)):
            return chapters
    except Exception:
        log.exception("scheda pezzo")
    if duration <= 0.05:
        return []
    return [
        {
            "start": 0.0,
            "end": round(float(duration), 3),
            "title": title,
            "artist": artist,
        }
    ]


def layout_union(pieces) -> list:
    """Tratti del file unito, in ordine. I tagli tengono solo la parte usata."""
    cursor = 0.0
    out = []
    for piece in pieces or []:
        ranges = _keep_ranges(piece)
        if not ranges:
            continue
        dur = float(getattr(piece, "duration", 0) or 0)
        if dur <= 0 and ranges:
            dur = ranges[-1][1]
        source = _source_segments(getattr(piece, "path", "") or "", dur)
        if not source and ranges:
            source = [
                {
                    "start": ranges[0][0],
                    "end": ranges[-1][1],
                    "title": "",
                    "artist": "",
                }
            ]
        for src_a, src_b in ranges:
            for seg in source:
                left = max(src_a, float(seg["start"]))
                right = min(src_b, float(seg["end"]))
                if right - left < 0.05:
                    continue
                out.append(
                    {
                        "start": round(cursor + (left - src_a), 3),
                        "end": round(cursor + (right - src_a), 3),
                        "title": seg.get("title") or "",
                        "artist": seg.get("artist") or "",
                    }
                )
            cursor += max(0.0, src_b - src_a)
    return _clean_segments(out)


def _meta_escape(text: str) -> str:
    out = []
    for ch in str(text or ""):
        if ch in "\\#;=\n\r":
            out.append("\\")
        if ch not in "\n\r":
            out.append(ch)
    return "".join(out)


def _embed_chapters(dest: str, segments: list) -> bool:
    titled = [
        seg
        for seg in segments
        if (seg.get("title") or seg.get("artist")) and seg["end"] > seg["start"]
    ]
    ff = ffmpeg_exe()
    if not titled or not ff or not dest:
        return False
    meta = ""
    tmp = ""
    try:
        handle = tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", suffix=".ffmeta", delete=False
        )
        meta = handle.name
        handle.write(";FFMETADATA1\n")
        for seg in titled:
            handle.write("[CHAPTER]\nTIMEBASE=1/1000\n")
            handle.write(f"START={int(round(float(seg['start']) * 1000))}\n")
            handle.write(f"END={int(round(float(seg['end']) * 1000))}\n")
            if seg.get("title"):
                handle.write(f"title={_meta_escape(seg['title'])}\n")
            if seg.get("artist"):
                handle.write(f"artist={_meta_escape(seg['artist'])}\n")
        handle.close()
        ext = os.path.splitext(dest)[1] or ".tmp"
        tmp_handle = tempfile.NamedTemporaryFile(suffix=ext, delete=False)
        tmp = tmp_handle.name
        tmp_handle.close()
        proc = subprocess.run(
            [
                ff, "-y", "-i", dest, "-i", meta,
                "-map", "0", "-map_metadata", "1", "-c", "copy", tmp,
            ],
            capture_output=True,
            timeout=180,
            creationflags=_NO_WINDOW,
        )
        if proc.returncode != 0 or not os.path.isfile(tmp) or os.path.getsize(tmp) <= 0:
            err = (proc.stderr or b"").decode("utf-8", "replace")[-400:]
            if err:
                log.warning("capitoli unione: %s", err)
            return False
        os.replace(tmp, dest)
        tmp = ""
        return True
    except Exception:
        log.exception("capitoli unione")
        return False
    finally:
        for path in (meta, tmp):
            if path and os.path.isfile(path):
                try:
                    os.remove(path)
                except OSError:
                    pass


def attach_union(dest: str, pieces) -> list:
    """Scrive i tratti accanto al file unito, e i capitoli se il formato li tiene."""
    if not dest or len(list(pieces or [])) < 2:
        return []
    segments = layout_union(pieces)
    if not segments:
        return []
    try:
        write_sidecar(dest, segments)
    except Exception:
        log.exception("sidecar unione")
    try:
        _embed_chapters(dest, segments)
    except Exception:
        log.exception("embed unione")
    return segments


def parse_lookup(payload: dict) -> dict:
    """Dal JSON del servizio: titolo e autore, oppure il motivo."""
    empty = {
        "title": "",
        "artist": "",
        "miss": False,
        "offline": False,
        "badkey": False,
        "busy": False,
    }
    if not isinstance(payload, dict):
        out = dict(empty)
        out["offline"] = True
        return out
    status = str(payload.get("status") or "").lower()
    if status != "ok":
        out = dict(empty)
        code = 0
        err = payload.get("error")
        if isinstance(err, dict):
            try:
                code = int(err.get("code") or 0)
            except (TypeError, ValueError):
                code = 0
        if code in (3, 4, 21):
            out["badkey"] = True
        elif code == 14:
            out["busy"] = True
        else:
            out["offline"] = True
        return out
    best = None
    best_score = 0.0
    for item in payload.get("results") or []:
        if not isinstance(item, dict):
            continue
        try:
            score = float(item.get("score") or 0)
        except (TypeError, ValueError):
            score = 0.0
        if score < _SCORE_MIN or score < best_score:
            continue
        recordings = item.get("recordings") or []
        if not recordings or not isinstance(recordings[0], dict):
            continue
        best = recordings[0]
        best_score = score
    if not best:
        out = dict(empty)
        out["miss"] = True
        return out
    title = " ".join(str(best.get("title") or "").split())
    names = []
    for artist in best.get("artists") or []:
        if not isinstance(artist, dict):
            continue
        name = " ".join(str(artist.get("name") or "").split())
        if name and name not in names:
            names.append(name)
    artist = ", ".join(names)
    if not title and not artist:
        out = dict(empty)
        out["miss"] = True
        return out
    out = dict(empty)
    out["title"] = title
    out["artist"] = artist
    return out


def _silence_spans(path: str, duration: float) -> list[tuple[float, float]]:
    """Tratti con suono, separati da una pausa. Senza ffmpeg: il file intero."""
    ff = ffmpeg_exe()
    if not ff or duration <= 0:
        return [(0.0, float(duration or 0))] if duration > 0 else []
    try:
        stamp = (os.path.getmtime(path), os.path.getsize(path))
    except OSError:
        stamp = None
    key = (path, stamp, round(float(duration), 1))
    cached = _silence_cache.get(key)
    if cached is not None:
        return cached
    try:
        proc = subprocess.run(
            [
                ff, "-i", path,
                "-af", f"silencedetect=noise={_SILENCE_NOISE}:d={_SILENCE_MIN}",
                "-f", "null", "-",
            ],
            capture_output=True,
            timeout=180,
            creationflags=_NO_WINDOW,
        )
    except Exception:
        log.exception("silencedetect")
        return [(0.0, float(duration))]
    text = (proc.stderr or b"").decode("utf-8", "replace")
    events = []
    for kind, raw in re.findall(r"silence_(start|end):\s*([0-9]+(?:\.[0-9]+)?)", text):
        try:
            events.append((kind, float(raw)))
        except ValueError:
            continue
    cuts = []
    pending = None
    for kind, moment in events:
        if kind == "start":
            pending = moment
        elif kind == "end" and pending is not None:
            if moment - pending >= _SILENCE_MIN:
                cuts.append((pending, moment))
            pending = None
    if not cuts:
        spans = [(0.0, float(duration))]
    else:
        spans = []
        cursor = 0.0
        for left, right in cuts:
            if left - cursor >= 1.0:
                spans.append((cursor, left))
            cursor = right
        if duration - cursor >= 1.0:
            spans.append((cursor, float(duration)))
        spans = spans or [(0.0, float(duration))]
    _silence_cache[key] = spans
    return spans


def resolve_stretch(path: str, sec: float, info: dict, file_duration: float) -> tuple[float, float]:
    """Inizio e fine del brano in cui sei. Non tutto un file lungo, se si può dividerlo."""
    duration = float(file_duration or 0)
    moment = max(0.0, float(sec or 0))
    if duration > 0:
        moment = min(moment, max(0.0, duration - 0.01))
    segments = _clean_segments((info or {}).get("segments") or [])
    if segments:
        found = _span_at(segments, moment)
        if found:
            return float(found["start"]), float(found["end"])
    if duration <= _WHOLE_FILE_SEC or duration <= 0:
        return 0.0, duration
    spans = _silence_spans(path, duration)
    for start, end in spans:
        if start - 0.05 <= moment < end:
            return start, end
    if spans:
        nearest = min(spans, key=lambda item: min(abs(moment - item[0]), abs(moment - item[1])))
        return nearest
    return 0.0, duration


def clip_fingerprint_stretch(start: float, end: float, moment: float) -> tuple[float, float]:
    """AcoustID ascolta l'inizio del tratto, al massimo 2 minuti. Non un pezzo a metà."""
    start = float(start or 0)
    end = float(end or 0)
    if end - start > _FINGERPRINT_SEC:
        end = start + _FINGERPRINT_SEC
    return start, end


def _widen_stretch(path: str, start: float, end: float, moment: float, duration: float) -> tuple[float, float]:
    """Un buco breve non è un brano: unisce i tratti vicini, restando sul punto in cui sei."""
    if end - start >= 30.0 or duration <= 0:
        return start, end
    spans = _silence_spans(path, duration) if duration > _WHOLE_FILE_SEC else [(0.0, duration)]
    if not spans:
        return start, end
    index = 0
    for pos, (left, right) in enumerate(spans):
        if left - 0.05 <= moment < right or (left <= start and end <= right + 0.05):
            index = pos
            break
    left, right = spans[index]
    while right - left < 30.0 and (index > 0 or index + 1 < len(spans)):
        prev_len = (left - spans[index - 1][0]) if index > 0 else 10**9
        next_len = (spans[index + 1][1] - right) if index + 1 < len(spans) else 10**9
        if index > 0 and (index + 1 >= len(spans) or prev_len <= next_len):
            index -= 1
            left = spans[index][0]
        elif index + 1 < len(spans):
            index += 1
            right = spans[index][1]
        else:
            break
    return left, right


def fingerprint_window(path: str, sec: float, info: dict, file_duration: float) -> tuple[float, float]:
    start, end = resolve_stretch(path, sec, info, file_duration)
    duration = float(file_duration or 0)
    moment = max(0.0, float(sec or 0))
    if duration > 0:
        moment = min(moment, max(0.0, duration - 0.01))
    start, end = _widen_stretch(path, start, end, moment, duration)
    return clip_fingerprint_stretch(start, end, sec)


def _fingerprint(path: str, start: float, length: float) -> tuple[str, str]:
    """Impronta del tratto, dall'inizio del brano. Ritorna (fingerprint, errore)."""
    fp = fpcalc_exe()
    if not fp:
        return "", "nofp"
    length = min(_FINGERPRINT_SEC, max(0.0, float(length)))
    if length < _MIN_STRETCH_SEC:
        return "", "short"
    wav = ""
    source = path
    try:
        ff = ffmpeg_exe()
        if ff:
            handle = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            wav = handle.name
            handle.close()
            proc = subprocess.run(
                [
                    ff, "-y", "-ss", f"{max(0.0, start):.3f}", "-i", path,
                    "-t", f"{length:.3f}",
                    "-vn", "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", wav,
                ],
                capture_output=True,
                timeout=120,
                creationflags=_NO_WINDOW,
            )
            if proc.returncode != 0 or not os.path.isfile(wav) or os.path.getsize(wav) < 1000:
                return "", "cut"
            source = wav
        elif start > 0.05:
            return "", "noffmpeg"
        calc = subprocess.run(
            [fp, "-json", "-length", str(int(_FINGERPRINT_SEC)), source],
            capture_output=True,
            timeout=120,
            creationflags=_NO_WINDOW,
        )
        if calc.returncode != 0:
            return "", "fpcalc"
        raw = (calc.stdout or b"").decode("utf-8", "replace").strip()
        data = json.loads(raw) if raw else {}
        fingerprint = str((data or {}).get("fingerprint") or "").strip()
        if not fingerprint:
            return "", "fpcalc"
        return fingerprint, ""
    except Exception:
        log.exception("fpcalc")
        return "", "fpcalc"
    finally:
        if wav and os.path.isfile(wav):
            try:
                os.remove(wav)
            except OSError:
                pass


def lookup_fingerprint(fingerprint: str, duration: float) -> dict:
    client, user = load_keys()
    if not client or not user:
        return {"badkey": True, "title": "", "artist": "", "miss": False, "offline": False, "busy": False}
    seconds = max(1, int(round(float(duration or 0))))
    body = urllib.parse.urlencode(
        {
            "duration": str(seconds),
            "fingerprint": fingerprint,
            "meta": "recordings",
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        _LOOKUP_URL,
        data=body,
        headers={
            "Acoustid-App-Key": client,
            "Acoustid-User-Key": user,
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "User-Agent": "RTAD",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read()
        except Exception:
            return {"offline": True, "title": "", "artist": "", "miss": False, "badkey": False, "busy": False}
    except Exception:
        log.exception("lookup")
        return {"offline": True, "title": "", "artist": "", "miss": False, "badkey": False, "busy": False}
    try:
        payload = json.loads(raw.decode("utf-8", "replace"))
    except Exception:
        return {"offline": True, "title": "", "artist": "", "miss": False, "badkey": False, "busy": False}
    return parse_lookup(payload)


def identify(path: str, sec: float, info: dict, file_duration: float) -> dict:
    """Chiede il brano del tratto in cui sei. Non tocca la rete se mancano i pezzi."""
    stretch_start, stretch_end = resolve_stretch(path, sec, info, file_duration)
    duration = float(file_duration or 0)
    moment = max(0.0, float(sec or 0))
    if duration > 0:
        moment = min(moment, max(0.0, duration - 0.01))
    stretch_start, stretch_end = _widen_stretch(
        path, stretch_start, stretch_end, moment, duration
    )
    start, end = clip_fingerprint_stretch(stretch_start, stretch_end, sec)
    base = {
        "start": start,
        "end": end,
        "title": "",
        "artist": "",
        "miss": False,
        "offline": False,
        "badkey": False,
        "busy": False,
    }
    if not can_lookup():
        return base
    length = max(0.0, end - start)
    if length < _MIN_STRETCH_SEC:
        base["miss"] = True
        return base
    fingerprint, err = _fingerprint(path, start, length)
    if err == "short":
        base["miss"] = True
        return base
    if not fingerprint:
        base["offline"] = True
        return base
    # La durata è quella del tratto, non i soli 120 secondi dell'impronta.
    track_seconds = max(length, stretch_end - stretch_start)
    found = lookup_fingerprint(fingerprint, track_seconds)
    found["start"] = start
    found["end"] = end
    return found


def edit_keys(parent):
    """Finestra della chiave dell'utente. Ritorna la frase da dire, o vuoto se annulli."""
    import wx

    _client, user = load_keys()
    dlg = wx.Dialog(
        parent,
        title="Chiave AcoustID",
        style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
    )
    panel = wx.Panel(dlg)
    box = wx.BoxSizer(wx.VERTICAL)
    intro = wx.StaticText(panel, label=_INTRO)
    intro.Wrap(520)
    box.Add(intro, 0, wx.ALL | wx.EXPAND, 12)
    box.Add(wx.StaticText(panel, label="Chiave dell'utente"), 0, wx.LEFT | wx.RIGHT, 12)
    txt_user = wx.TextCtrl(panel, value=user)
    txt_user.SetName("Chiave dell'utente")
    box.Add(txt_user, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
    row = wx.BoxSizer(wx.HORIZONTAL)
    btn_ok = wx.Button(panel, wx.ID_OK, "Salva")
    btn_no = wx.Button(panel, wx.ID_CANCEL, "Annulla")
    row.Add(btn_ok, 0, wx.RIGHT, 8)
    row.Add(btn_no, 0)
    box.Add(row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
    panel.SetSizer(box)
    outer = wx.BoxSizer(wx.VERTICAL)
    outer.Add(panel, 1, wx.EXPAND)
    dlg.SetSizerAndFit(outer)
    dlg.SetEscapeId(wx.ID_CANCEL)
    try:
        dlg.CentreOnParent()
    except Exception:
        pass
    btn_ok.SetDefault()
    phrase = ""
    try:
        if dlg.ShowModal() != wx.ID_OK:
            return ""
        new_user = (txt_user.GetValue() or "").strip()
    finally:
        dlg.Destroy()
    try:
        save_keys(new_user)
    except Exception:
        log.exception("save keys")
        return MSG_SAVE_FAIL
    if not new_user:
        phrase = MSG_REMOVED
    elif not _APP_KEY:
        phrase = MSG_NEED_USER
    else:
        phrase = MSG_SAVED
    return phrase
