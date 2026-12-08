# -*- coding: utf-8 -*-
"""RTAD media — scheda tecnica + descrizione/trascrizione audio-video (1.6.7).

Gemello Standalone ↔ Add-on. Metadati locali sempre; Gemini opt-in (chiave utente).
Niente Whisper di massa né scansione «tutto il PC».
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
import re
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import wave

MEDIA_EXTS = (
    ".mp3", ".m4a", ".m4b", ".aac", ".flac", ".ogg", ".opus", ".wav", ".wma", ".aif", ".aiff", ".mka",
    ".mp4", ".m4v", ".mkv", ".avi", ".mov", ".wmv", ".webm", ".flv", ".mts", ".m2ts",
    ".mpg", ".mpeg", ".3gp",
)

AUDIO_EXTS = {
    ".mp3", ".m4a", ".m4b", ".aac", ".flac", ".ogg", ".opus", ".wav", ".wma", ".aif", ".aiff", ".mka",
}
VIDEO_EXTS = {
    ".mp4", ".m4v", ".mkv", ".avi", ".mov", ".wmv", ".webm", ".flv", ".mts", ".m2ts",
    ".mpg", ".mpeg", ".3gp",
}


def _looks_like_partial_rename(old: str, new: str) -> bool:
    """True se new è lo stesso nome con alcuni caratteri cambiati."""
    old = old or ""
    new = new or ""
    if not old or not new or old == new:
        return False
    shared = 0
    for left, right in zip(old, new):
        if left != right:
            break
        shared += 1
    if shared >= 6:
        return True
    shorter = old if len(old) <= len(new) else new
    if len(shorter) >= 4 and (old.startswith(new) or new.startswith(old)):
        return True
    return False


def prefer_dialog_filename(reported: str, control_texts) -> str:
    """Nome della casella di salvataggio, se GetPath ha ancora quello iniziale.

    Su Windows una modifica di alcuni caratteri a volte non entra in GetPath.
    La casella mostra il nome che la persona ha scritto. Se l'estensione
    non è visibile, si tiene quella del file.
    """
    reported = (reported or "").strip()
    base = os.path.basename(reported.replace("/", "\\"))
    ext = os.path.splitext(base)[1].lower()
    stem = os.path.splitext(base)[0]
    if not ext:
        return reported
    dotted: list[str] = []
    plain: list[str] = []
    for raw in control_texts or []:
        text = str(raw or "").strip().strip('"')
        if not text or len(text) > 250:
            continue
        if any(ch in text for ch in "\\/\r\n"):
            continue
        if os.path.splitext(text)[1].lower() == ext:
            if text not in dotted:
                dotted.append(text)
        elif "." not in text and _looks_like_partial_rename(stem, text):
            if text not in plain:
                plain.append(text)
    chosen = ""
    if len(dotted) == 1:
        chosen = dotted[0]
    elif len(dotted) > 1:
        edited = [text for text in dotted if text != base]
        if len(edited) == 1:
            chosen = edited[0]
    if not chosen or chosen == base:
        edits = [text for text in plain if text != stem]
        if len(edits) == 1:
            chosen = edits[0] + ext
    if not chosen or chosen == base:
        return reported
    folder = os.path.dirname(reported)
    if folder:
        return os.path.join(folder, chosen)
    return chosen

# Limiti = tetti Google File API (docs ai.google.dev), non tetti artificiali RTAD.
# Inline ≤20 MB; oltre → File API. Per-file max 2 GB; video fino a ~3 h (1M ctx, low res).
MAX_MEDIA_INLINE_BYTES = 20 * 1024 * 1024
MAX_MEDIA_AI_BYTES = 2 * 1024 * 1024 * 1024  # 2 GB = max per file File API
MAX_MEDIA_BYTES = MAX_MEDIA_AI_BYTES  # alias (yt-dlp, HTTP diretti, download)
MAX_MEDIA_DURATION_SEC = 3 * 60 * 60  # 3 ore (doc video understanding Gemini)
MEDIA_CACHE_VERSION = 7
# Short tipici (Reels / Shorts / TikTok): durata breve e spesso verticali
SHORT_MAX_DURATION_SEC = 60
SHORT_VERTICAL_MAX_DURATION_SEC = 180
_GEMINI_TIMEOUT_SEC = 120
_GEMINI_TIMEOUT_FILE_API_SEC = 900  # analisi lunghe / file grandi
_GEMINI_FILE_POLL_SEC = 600
_GEMINI_UPLOAD_TIMEOUT_SEC = 1800  # fino a ~2 GB
_GEMINI_UPLOAD_BASE = (
    "https://generativelanguage.googleapis.com/upload/v1beta/files"
)
_GEMINI_FILES_BASE = "https://generativelanguage.googleapis.com/v1beta"
_GEMINI_MODELS_PREFERRED = (
    "gemini-3.5-flash",
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-flash-latest",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
)

_MIME_BY_EXT = {
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
    ".flac": "audio/flac",
    ".ogg": "audio/ogg",
    ".opus": "audio/ogg",
    ".wav": "audio/wav",
    ".wma": "audio/x-ms-wma",
    ".m4b": "audio/mp4",
    ".aif": "audio/aiff",
    ".aiff": "audio/aiff",
    ".mka": "audio/x-matroska",
    ".mp4": "video/mp4",
    ".m4v": "video/mp4",
    ".mkv": "video/x-matroska",
    ".avi": "video/x-msvideo",
    ".mov": "video/quicktime",
    ".wmv": "video/x-ms-wmv",
    ".webm": "video/webm",
    ".mpg": "video/mpeg",
    ".mpeg": "video/mpeg",
    ".3gp": "video/3gpp",
    ".flv": "video/x-flv",
    ".mts": "video/mp2t",
    ".m2ts": "video/mp2t",
}

_FORMAT_LABEL = {
    ".mp3": "MP3", ".m4a": "M4A", ".aac": "AAC", ".flac": "FLAC",
    ".ogg": "OGG", ".opus": "Opus", ".wav": "WAV", ".wma": "WMA",
    ".m4b": "M4B", ".aif": "AIFF", ".aiff": "AIFF", ".mka": "MKA",
    ".mp4": "MP4", ".m4v": "M4V", ".mkv": "MKV", ".avi": "AVI",
    ".flv": "FLV", ".mts": "MTS", ".m2ts": "M2TS",
    ".mov": "MOV", ".wmv": "WMV", ".webm": "WebM",
    ".mpg": "MPEG", ".mpeg": "MPEG", ".3gp": "3GP",
}

_cache_dir = ""
_cache_lock = threading.Lock()
_gemini_api_key = ""
_gemini_last_error = ""
_gemini_models_cache = None
_gemini_models_cache_key = ""
_stats = {
    "tech_reads": 0,
    "gemini_calls": 0,
    "cache_hits": 0,
    "failures": 0,
}

_DESCRIBE_PROMPT_VIDEO = """\
Sei un assistente per persone non vedenti o ipovedenti.
Guarda e ascolta questo VIDEO e produci un RIASSUNTO accessibile in italiano.

Regole:
- Scrivi in italiano chiaro, frasi complete.
- Indica: tipo di contenuto (intervista, sport, musica con video, tutorial, short, ecc.),
  cosa si vede e cosa si sente, tono, lingue/voci.
- Se c'è musica: genere, atmosfera, se ci sono parole cantate (senza inventare testi).
- Se c'è parlato: di cosa si parla, senza inventare nomi o fatti non udibili/visibili.
- Non inventare. Se qualcosa non è chiaro, dillo.
- Niente markdown, elenchi con asterischi o titoli con cancelletto.
- Lunghezza utile: circa 8-20 frasi.
"""

_DESCRIBE_PROMPT_AUDIO = """\
Sei un assistente per persone non vedenti o ipovedenti.
Ascolta questo file AUDIO (non è un video) e produci un RIASSUNTO accessibile in italiano.

Regole:
- Scrivi in italiano chiaro, frasi complete.
- NON parlare di immagini, schermo, video musicale o grafiche: è solo audio.
- Indica: tipo (canzone, podcast, intervista, messaggio vocale, ecc.),
  genere/atmosfera, voci (uomo/donna/coro), lingua, argomenti del testo se udibile.
- Se è musica: struttura (strofa/ritornello), tono emotivo; non inventare testi.
- Se c'è parlato: di cosa si parla, senza inventare.
- Non inventare. Se qualcosa non è chiaro, dillo.
- Niente markdown, elenchi con asterischi o titoli con cancelletto.
- Lunghezza utile: circa 8-20 frasi.
"""

_DETAIL_MARK = "---RACCONTO---"

_DESCRIBE_DETAIL_VIDEO = """\
Sei un assistente per persone non vedenti o ipovedenti.
Guarda e ascolta questo VIDEO. Una sola risposta, in italiano, in due parti.

Scrivi prima il RIASSUNTO.
Poi, da sola sulla riga, esattamente:
---RACCONTO---
Poi il RACCONTO scena per scena.

RIASSUNTO (prima della riga):
- Circa 8-20 frasi complete, in italiano chiaro.
- Tipo di contenuto, cosa si vede e cosa si sente, tono, lingue e voci.
- Musica: genere e atmosfera, senza inventare i testi.
- Parlato: di cosa si parla, senza inventare nomi o fatti.
- Non inventare. Se non è chiaro, dillo.
- Niente markdown. Niente timestamp in questa parte.

RACCONTO (dopo la riga ---RACCONTO---):
- Solo ciò che si vede o si sente. Non inventare dialoghi, nomi, luoghi o scritte.
- Una scena per paragrafo. Nuovo paragrafo quando cambiano luogo, inquadratura, azione o suono.
- Niente markdown.
"""

_DESCRIBE_DETAIL_VIDEO_TS = """\
- Ogni scena inizia con [MM:SS], oppure [H:MM:SS] se il video supera un'ora.
- Il tempo è l'inizio di quella scena, sullo stesso orologio del video.
- I tempi avanzano con le scene. Vietato mettere tutte le scene a [00:00].
- Niente timestamp nel riassunto.
"""

_DESCRIBE_DETAIL_VIDEO_NOTS = """\
- Senza orari e senza timestamp.
"""

_DESCRIBE_DETAIL_AUDIO = """\
Sei un assistente per persone non vedenti o ipovedenti.
Ascolta questo file AUDIO: non è un video. Una sola risposta, in italiano, in due parti.

Scrivi prima il RIASSUNTO.
Poi, da sola sulla riga, esattamente:
---RACCONTO---
Poi il RACCONTO per tratti, solo di ciò che si sente.

RIASSUNTO (prima della riga):
- Circa 8-20 frasi complete.
- NON parlare di immagini, schermo o grafiche: è solo audio.
- Tipo, genere, voci, lingua, argomenti udibili. Non inventare testi.
- Niente markdown. Niente timestamp in questa parte.

RACCONTO (dopo la riga ---RACCONTO---):
- Solo ciò che si sente. Non inventare.
- Un tratto per paragrafo, quando cambiano voce, musica o argomento.
- Niente markdown. Niente immagini.
"""

_TRANSCRIBE_PROMPT = """\
Trascrivi in italiano (o nella lingua originale se non è italiano) il contenuto
parlato o cantato di questo file audio/video.

Regole:
- Solo testo parlato/cantato udibile; non inventare.
- Se non c'è parlato: scrivi esattamente «Nessun parlato rilevato.»
- Se il parlato è parziale o poco chiaro, indica [incerto] vicino alle parti dubbie.
- Niente markdown. Usa a capo tra turni o paragrafi naturali.
- Non aggiungere un riassunto: solo trascrizione.
- NON inserire timestamp o tempi.
"""

_TRANSCRIBE_PROMPT_TIMESTAMPS = """\
Trascrivi in italiano (o nella lingua originale se non è italiano) il contenuto
parlato o cantato di questo file audio/video, CON TIMESTAMP PROGRESSIVI.

OBBLIGATORIO — formato (una riga per battuta):
[MM:SS] testo della battuta
oppure [H:MM:SS] se supera un'ora.

Regole rigorose:
- Solo testo parlato/cantato udibile; non inventare.
- Se non c'è parlato: scrivi esattamente «Nessun parlato rilevato.»
- Se poco chiaro: [incerto] vicino alle parti dubbie.
- VIETATO mettere tutto il testo sotto un solo [00:00].
- Ogni cambio di parlante, ogni frase o ogni ~2-4 secondi: NUOVO timestamp
  sulla riga successiva, con tempo maggiore del precedente.
- I tempi devono avanzare lungo il file (es. [00:00], [00:03], [00:07], [00:12]…).
- Allinea i tempi a quando le parole vengono davvero dette.
- Niente markdown, niente riassunto: solo righe «[tempo] testo».
"""


def configure(cache_dir: str) -> None:
    """Cartella cache media (es. CONFIG_DIR/media_cache)."""
    global _cache_dir
    _cache_dir = cache_dir or ""
    if _cache_dir:
        try:
            os.makedirs(_cache_dir, exist_ok=True)
        except Exception:
            pass


def set_gemini_api_key(key: str) -> None:
    global _gemini_api_key, _gemini_last_error
    global _gemini_models_cache, _gemini_models_cache_key
    _gemini_api_key = (key or "").strip()
    _gemini_last_error = ""
    _gemini_models_cache = None
    _gemini_models_cache_key = ""


def get_gemini_api_key() -> str:
    return _gemini_api_key or ""


def has_gemini_api_key() -> bool:
    return bool((_gemini_api_key or "").strip())


def gemini_last_error() -> str:
    return _gemini_last_error or ""


def _user_gemini_error(technical: str, fallback: str) -> str:
    """Stessa frase della chat e della descrizione immagine."""
    raw = (technical or fallback or "").strip()
    try:
        import rtad_ocr as ocr

        fn = getattr(ocr, "readable_gemini_error", None)
        if fn:
            return fn(raw)
    except Exception:
        logging.debug("Frase Gemini non tradotta", exc_info=True)
    return raw or fallback


# Glossario post-trascrizione (1.7.2): sostituzioni dopo Gemini, zero API extra.
_transcript_glossary_rules: list = []


def _fold_glossary_key(text: str) -> str:
    """Minuscolo senza accenti (Vlahović ≡ vlahovic)."""
    if not text:
        return ""
    nfkd = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in nfkd if not unicodedata.combining(c)).casefold()


def normalize_glossary_rules(rules) -> list:
    """Lista di {find, replace} pulita (find non vuoto)."""
    out = []
    if not isinstance(rules, list):
        return out
    seen = set()
    for item in rules:
        if not isinstance(item, dict):
            continue
        find = str(item.get("find") or "").strip()
        if not find:
            continue
        repl = item.get("replace")
        if repl is None:
            repl = ""
        else:
            repl = str(repl)
        key = _fold_glossary_key(find)
        if not key or key in seen:
            continue
        seen.add(key)
        out.append({"find": find, "replace": repl})
    # Prima le stringhe più lunghe (evita sostituzioni parziali indesiderate)
    out.sort(key=lambda r: len(r.get("find") or ""), reverse=True)
    return out


def set_transcript_glossary(rules) -> None:
    """Imposta le regole attive (lista vuota = glossario disattivato)."""
    global _transcript_glossary_rules
    _transcript_glossary_rules = normalize_glossary_rules(rules)


def get_transcript_glossary() -> list:
    """Copia delle regole attive."""
    return [dict(r) for r in (_transcript_glossary_rules or [])]


def apply_transcript_glossary(text: str, rules=None) -> str:
    """Applica Trova→Sostituisci su parole (case/accent-insensitive).

    Esempio: regola Vlahovic → Woltemade corregge anche «Vlahović» / «VLAHOVIC».
    """
    if not text:
        return text or ""
    active = (
        normalize_glossary_rules(rules)
        if rules is not None
        else list(_transcript_glossary_rules or [])
    )
    if not active:
        return text
    # mappa chiave piegata → testo di sostituzione
    fmap = []
    for rule in active:
        find = rule.get("find") or ""
        repl = rule.get("replace")
        if repl is None:
            repl = ""
        key = _fold_glossary_key(find)
        if key:
            fmap.append((key, repl))

    def _repl_token(m):
        token = m.group(0)
        folded = _fold_glossary_key(token)
        for key, repl in fmap:
            if folded == key:
                return repl
        return token

    try:
        # \w con UNICODE include lettere accentate come un'unica parola
        return re.sub(r"(?u)\w+", _repl_token, text)
    except Exception:
        return text


def text_matches_with_glossary(text: str, terms: list, match_fn) -> bool:
    """True se i termini matchano il testo, anche via glossario attivo.

    Serve in ricerca: file con «Vlahović» trovati cercando «Woltemade».
    """
    if not callable(match_fn):
        return False
    if match_fn(text, terms):
        return True
    if not (_transcript_glossary_rules or []):
        return False
    glossed = apply_transcript_glossary(text)
    if glossed != (text or "") and match_fn(glossed, terms):
        return True
    return False


def _glossary_finish_text(text: str) -> str:
    """Helper: glossario sul testo Gemini (cache resta grezza)."""
    return apply_transcript_glossary(text or "")


def is_media_path(path: str) -> bool:
    if not path:
        return False
    return os.path.splitext(path)[1].lower() in MEDIA_EXTS


def media_kind(path: str) -> str:
    ext = os.path.splitext(path or "")[1].lower()
    if ext in VIDEO_EXTS:
        return "video"
    if ext in AUDIO_EXTS:
        return "audio"
    return "media"


def mime_for_media_path(path: str) -> str:
    ext = os.path.splitext(path or "")[1].lower()
    return _MIME_BY_EXT.get(ext, "application/octet-stream")


def _format_size(size_b: int) -> str:
    if size_b < 1024:
        return f"{size_b} byte"
    if size_b < 1024 * 1024:
        return f"{size_b / 1024:.1f} KB"
    if size_b < 1024 * 1024 * 1024:
        return f"{size_b / (1024 * 1024):.2f} MB"
    return f"{size_b / (1024 * 1024 * 1024):.2f} GB"


def _format_duration(seconds: float) -> str:
    if seconds is None or seconds <= 0:
        return ""
    total = int(round(float(seconds)))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h} h {m:02d} min {s:02d} s"
    if m:
        return f"{m} min {s:02d} s"
    return f"{s} s"


def _parse_duration_to_seconds(raw: str) -> float:
    """Interpreta durata da Shell (es. '00:03:21' o '3:21' o '00:03:21.5')."""
    text = (raw or "").strip()
    if not text:
        return 0.0
    # A volte Windows mette caratteri strani
    text = text.replace("\u200e", "").replace("\u200f", "").strip()
    m = re.match(
        r"^(?:(\d+):)?(\d{1,2}):(\d{2})(?:\.(\d+))?$",
        text,
    )
    if m:
        h = int(m.group(1) or 0)
        mi = int(m.group(2) or 0)
        s = int(m.group(3) or 0)
        return float(h * 3600 + mi * 60 + s)
    # Solo secondi numerici
    try:
        return float(text.replace(",", "."))
    except Exception:
        return 0.0


def _wav_tech(path: str) -> dict:
    out = {}
    try:
        with wave.open(path, "rb") as w:
            ch = int(w.getnchannels() or 0)
            rate = int(w.getframerate() or 0)
            frames = int(w.getnframes() or 0)
            width = int(w.getsampwidth() or 0)
            out["channels"] = ch
            out["sample_rate"] = rate
            out["bit_depth"] = width * 8 if width else 0
            if rate > 0 and frames > 0:
                out["duration_sec"] = frames / float(rate)
    except Exception as e:
        out["error"] = str(e)
    return out


def _webm_tech(path: str) -> dict:
    """Durata (e hint audio) da WebM/Matroska senza dipendenze esterne.

    Cerca l'elemento EBML Duration (0x4489) nei primi MB del file.
    Serve per gli scarichi yt-dlp (.webm/.opus in container WebM) dove
    Shell Windows spesso non espone la durata → «non rilevata».
    """
    out = {}
    try:
        with open(path, "rb") as f:
            data = f.read(4 * 1024 * 1024)
    except Exception as e:
        out["error"] = str(e)
        return out
    if len(data) < 16 or not (
        data.startswith(b"\x1a\x45\xdf\xa3") or b"webm" in data[:64].lower()
        or b"matroska" in data[:128].lower()
    ):
        # Alcuni .webm partono comunque con EBML; se manca header, prova lo stesso
        if b"\x44\x89" not in data[: 512 * 1024]:
            return out

    # TimestampScale (0x2AD7B1), default Matroska = 1_000_000
    scale = 1_000_000.0
    idx = 0
    while True:
        i = data.find(b"\x2a\xd7\xb1", idx)
        if i < 0 or i + 4 >= len(data):
            break
        # size VINT spesso 0x83 (3 byte) o 0x84
        sz_b = data[i + 3]
        if sz_b in (0x81, 0x82, 0x83, 0x84) and i + 4 + (sz_b & 0x0F) <= len(data):
            n = sz_b & 0x0F
            raw = data[i + 4 : i + 4 + n]
            try:
                scale = float(int.from_bytes(raw, "big"))
                if scale > 0:
                    break
            except Exception:
                pass
        idx = i + 3

    # Duration (0x4489) — float64 big-endian tipico (size 0x88)
    idx = 0
    duration_sec = 0.0
    while True:
        i = data.find(b"\x44\x89", idx)
        if i < 0:
            break
        if i + 3 >= len(data):
            break
        sz_b = data[i + 2]
        if sz_b == 0x88 and i + 11 <= len(data):
            try:
                val = struct.unpack(">d", data[i + 3 : i + 11])[0]
            except Exception:
                val = 0.0
            if val > 0:
                # Duration * TimestampScale / 1e9 → secondi
                sec = (val * scale) / 1_000_000_000.0
                # Alcuni file mettono già i millisecondi nel float
                if sec > 24 * 3600 and val < 1e8:
                    sec = val / 1000.0
                elif sec <= 0 and val > 1:
                    sec = val if val < 1e6 else val / 1000.0
                if 0.2 < sec < 24 * 3600:
                    duration_sec = sec
                    break
        idx = i + 2

    if duration_sec > 0:
        out["duration_sec"] = float(duration_sec)
    # Hint: molti scarichi yt-dlp «bestaudio» sono solo Opus in WebM
    if b"OpusHead" in data or b"A_OPUS" in data:
        out["audio_codec"] = out.get("audio_codec") or "Opus"
    return out


def _read_mp4_boxes(data: bytes, start: int = 0, end: int | None = None):
    """Itera box MP4 (size, type, payload_start, payload_end)."""
    if end is None:
        end = len(data)
    pos = start
    while pos + 8 <= end:
        size = struct.unpack(">I", data[pos : pos + 4])[0]
        typ = data[pos + 4 : pos + 8]
        hdr = 8
        if size == 1:
            if pos + 16 > end:
                break
            size = struct.unpack(">Q", data[pos + 8 : pos + 16])[0]
            hdr = 16
        elif size == 0:
            size = end - pos
        if size < hdr or pos + size > end:
            break
        yield typ, pos + hdr, pos + size
        pos += size


def _mp4_box_at(f, pos: int, size: int):
    """(box_size, fourcc, header_len) del box che inizia a pos, oppure None."""
    if pos < 0 or pos + 8 > size:
        return None
    f.seek(pos)
    hdr = f.read(16)
    if len(hdr) < 8:
        return None
    box_size = struct.unpack(">I", hdr[:4])[0]
    typ = hdr[4:8]
    hdr_len = 8
    if box_size == 1:
        if len(hdr) < 16:
            return None
        box_size = struct.unpack(">Q", hdr[8:16])[0]
        hdr_len = 16
    elif box_size == 0:
        box_size = size - pos
    if box_size < hdr_len or pos + box_size > size:
        return None
    return int(box_size), typ, hdr_len


def _locate_mp4_moov_bytes(path: str) -> bytes:
    """Legge l'atomo moov anche se sta dopo un mdat più grande del buffer.

    Non si incollano testa e coda: un mdat enorme farebbe fermare la
    scansione prima dell'indice, anche se la parola moov è già nel pezzo letto.
    """
    try:
        size = os.path.getsize(path)
    except Exception:
        return b""
    if size < 16:
        return b""
    cap = 64 * 1024 * 1024
    try:
        with open(path, "rb") as f:
            pos = 0
            while pos + 8 <= size:
                parsed = _mp4_box_at(f, pos, size)
                if parsed is None:
                    break
                box_size, typ, _hdr_len = parsed
                if typ == b"moov":
                    f.seek(pos)
                    return f.read(min(box_size, cap))
                pos += box_size
            # Indice in coda, se un box intermedio non era leggibile.
            tail_len = min(size, 16 * 1024 * 1024)
            f.seek(size - tail_len)
            tail = f.read(tail_len)
            base = size - len(tail)
            start = 0
            while True:
                i = tail.find(b"moov", start)
                if i < 0:
                    break
                if i < 4:
                    start = i + 4
                    continue
                abs_pos = base + i - 4
                parsed = _mp4_box_at(f, abs_pos, size)
                if parsed is not None and parsed[1] == b"moov":
                    f.seek(abs_pos)
                    return f.read(min(parsed[0], cap))
                start = i + 4
    except Exception:
        return b""
    return b""


def _ffprobe_tech(path: str) -> dict:
    """Metadati via ffprobe (se nel PATH, tipico dopo winget FFmpeg)."""
    out = {}
    if not path or not shutil.which("ffprobe"):
        return out
    try:
        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                "--",
                path,
            ],
            capture_output=True,
            timeout=45,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        return out
    raw = proc.stdout or b""
    if proc.returncode != 0 or not raw.strip():
        return out
    try:
        # UTF-8: un nome con emoji o virgolette curve non deve buttare il JSON.
        data = json.loads(raw.decode("utf-8", errors="replace"))
    except Exception:
        return out
    fmt = data.get("format") or {}
    try:
        dur = float(fmt.get("duration") or 0)
        if dur > 0:
            out["duration_sec"] = dur
    except Exception:
        pass
    for st in data.get("streams") or []:
        codec_type = (st.get("codec_type") or "").lower()
        if codec_type == "video" and not out.get("frame_width"):
            try:
                w = int(st.get("width") or 0)
                h = int(st.get("height") or 0)
            except Exception:
                w = h = 0
            if w > 0 and h > 0:
                out["frame_width"] = w
                out["frame_height"] = h
                out["frame_size_raw"] = f"{w} x {h}"
                out["has_video"] = True
            cname = (st.get("codec_name") or "").strip()
            if cname:
                out["video_codec"] = cname
        elif codec_type == "audio":
            out["has_audio"] = True
            cname = (st.get("codec_name") or "").strip()
            if cname and not out.get("audio_codec"):
                out["audio_codec"] = cname
            try:
                ch = int(st.get("channels") or 0)
                if ch > 0:
                    out["channels"] = ch
            except Exception:
                pass
            try:
                rate = int(float(st.get("sample_rate") or 0))
                if rate > 0:
                    out["sample_rate"] = rate
            except Exception:
                pass
    return out


def _mp4_tech(path: str) -> dict:
    """Durata/risoluzione da atomi MP4/M4A/MOV (senza dipendenze esterne).

    Serve soprattutto nell'Add-on NVDA, dove Shell/pywin32 spesso non espone
    durata e dimensioni → altrimenti «Durata: non rilevata» e forma non classificata.
    """
    out = {}
    data = _locate_mp4_moov_bytes(path)
    if len(data) < 16:
        return out

    def walk(start, end, depth=0):
        if depth > 12:
            return
        for typ, ps, pe in _read_mp4_boxes(data, start, end):
            if typ in (b"moov", b"trak", b"mdia", b"minf", b"stbl"):
                walk(ps, pe, depth + 1)
            elif typ == b"mvhd" and "duration_sec" not in out:
                try:
                    version = data[ps]
                    if version == 1 and pe - ps >= 32:
                        timescale = struct.unpack(">I", data[ps + 20 : ps + 24])[0]
                        duration = struct.unpack(">Q", data[ps + 24 : ps + 32])[0]
                    elif pe - ps >= 20:
                        timescale = struct.unpack(">I", data[ps + 12 : ps + 16])[0]
                        duration = struct.unpack(">I", data[ps + 16 : ps + 20])[0]
                    else:
                        continue
                    if timescale > 0 and duration > 0:
                        out["duration_sec"] = float(duration) / float(timescale)
                except Exception:
                    pass
            elif typ == b"tkhd":
                try:
                    # width/height: ultimi 8 byte del tkhd (16.16 fixed)
                    if pe - ps >= 8:
                        w_fp, h_fp = struct.unpack(">II", data[pe - 8 : pe])
                        w = int(w_fp >> 16)
                        h = int(h_fp >> 16)
                        if w > 0 and h > 0 and (
                            out.get("frame_width", 0) * out.get("frame_height", 0)
                            < w * h
                        ):
                            # Preferisci la track con area maggiore (video vs audio)
                            out["frame_width"] = w
                            out["frame_height"] = h
                            out["frame_size_raw"] = f"{w} x {h}"
                except Exception:
                    pass
            elif typ == b"hdlr":
                # version+flags(4) + pre_defined(4) + handler_type(4)
                try:
                    if pe - ps >= 12:
                        handler = data[ps + 8 : ps + 12]
                        if handler == b"soun":
                            out["has_audio"] = True
                        elif handler == b"vide":
                            out["has_video"] = True
                except Exception:
                    pass

    try:
        walk(0, len(data))
    except Exception as e:
        out["error"] = str(e)
    # Fallback: sample entry types audio tipici
    if not out.get("has_audio"):
        for marker in (b"mp4a", b" Opus", b"Opus", b"ac-3", b"ec-3", b"sowt", b"raw "):
            if marker in data:
                out["has_audio"] = True
                break
    return out


def _shell_media_props(path: str) -> dict:
    """Metadati via Shell.Application (pywin32). Best-effort."""
    out = {}
    try:
        import win32com.client  # type: ignore
    except Exception:
        return out
    try:
        folder_path = os.path.dirname(os.path.abspath(path))
        name = os.path.basename(path)
        sh = win32com.client.Dispatch("Shell.Application")
        ns = sh.NameSpace(folder_path)
        if ns is None:
            return out
        item = ns.ParseName(name)
        if item is None:
            return out

        # Indici tipici Windows (possono variare leggermente per locale)
        # 27 durata, 28 bitrate, 16 artista, 21 titolo, 288/316 a volte sample rate
        labels_wanted = {
            "durata": "duration_raw",
            "length": "duration_raw",
            "bitrate": "bitrate_raw",
            "bit rate": "bitrate_raw",
            "data rate": "bitrate_raw",
            "frequenza": "sample_rate_raw",
            "sample rate": "sample_rate_raw",
            "canali": "channels_raw",
            "channels": "channels_raw",
            "artisti": "artist",
            "artists": "artist",
            "artista": "artist",
            "collaborazione": "contributing_artists",
            "contributing artists": "contributing_artists",
            "album": "album",
            "titolo": "title",
            "title": "title",
            "genere": "genre",
            "genre": "genre",
            "anno": "year",
            "year": "year",
            "compositori": "composer",
            "composers": "composer",
            "autore": "composer",
            "copyright": "copyright",
            "editore": "publisher",
            "publisher": "publisher",
            "commento": "comment",
            "comments": "comment",
            "frame rate": "frame_rate_raw",
            "frequenza fotogrammi": "frame_rate_raw",
            "dimensioni fotogramma": "frame_size_raw",
            "frame width": "frame_width_raw",
            "frame height": "frame_height_raw",
            "larghezza": "frame_width_raw",
            "width": "frame_width_raw",
            "altezza": "frame_height_raw",
            "height": "frame_height_raw",
            "totale bitrate": "total_bitrate_raw",
            "total bitrate": "total_bitrate_raw",
            "codec video": "video_codec",
            "video codec": "video_codec",
            "compressione": "compression",
            "compression": "compression",
            "codec audio": "audio_codec",
            "audio codec": "audio_codec",
            "sottotitoli": "subtitle",
            "protected": "protected",
        }
        # Scansiona le colonne disponibili (fino a ~320)
        for idx in range(0, 320):
            try:
                header = (ns.GetDetailsOf(None, idx) or "").strip().lower()
            except Exception:
                continue
            if not header:
                continue
            key = labels_wanted.get(header)
            if not key:
                continue
            try:
                val = (ns.GetDetailsOf(item, idx) or "").strip()
            except Exception:
                val = ""
            if val and key not in out:
                out[key] = val
        if out.get("duration_raw"):
            out["duration_sec"] = _parse_duration_to_seconds(out["duration_raw"])
    except Exception as e:
        logging.debug(f"Shell media props: {e}")
    return out


def _parse_frame_size(raw: str) -> tuple:
    """Estrae (width, height) da stringhe tipo '1920 x 1080'."""
    text = (raw or "").strip().lower().replace("×", "x")
    m = re.search(r"(\d+)\s*[x×]\s*(\d+)", text)
    if m:
        return int(m.group(1)), int(m.group(2))
    return 0, 0


def media_companion_audio_path(video_path: str) -> str:
    """Percorso audio abbinato (download yt-dlp separato senza ffmpeg)."""
    if not video_path:
        return ""
    meta = read_media_source_meta(video_path)
    ap = (meta.get("audio_path") or "").strip()
    if ap and os.path.isfile(ap):
        return ap
    for ext in (".m4a", ".webm", ".opus", ".mp3", ".aac", ".mp4"):
        cand = video_path + ".rtad_audio" + ext
        if os.path.isfile(cand):
            return cand
    return ""


def _classify_clip_form(kind: str, duration_sec: float, width: int, height: int) -> str:
    """Etichetta Short / video normale / traccia audio (euristica accessibile)."""
    if kind == "audio":
        return "Traccia audio"
    dur = float(duration_sec or 0)
    vertical = bool(width > 0 and height > 0 and height > width)
    if dur > 0 and dur <= SHORT_MAX_DURATION_SEC:
        return "Short (clip breve ≤ 60 s)"
    if vertical and dur > 0 and dur <= SHORT_VERTICAL_MAX_DURATION_SEC:
        return "Short verticale (stile Reels/Shorts)"
    if dur > 0:
        return "Video normale"
    if vertical:
        return "Video verticale (durata non rilevata)"
    return "Video (forma non classificata)"


def _mtime_label_for_path(path: str) -> tuple:
    """(mtime float, etichetta gg/mm/aaaa hh:mm) oppure (0.0, "")."""
    if not path or not os.path.isfile(path):
        return 0.0, ""
    try:
        import datetime as _dt
        mt = float(os.path.getmtime(path))
        return mt, _dt.datetime.fromtimestamp(mt).strftime("%d/%m/%Y %H:%M")
    except Exception:
        return 0.0, ""


def get_media_tech_info(path: str, source_path: str = "") -> dict:
    """Scheda tecnica locale audio/video.

    source_path: file originale se path è un temp scaricato (Ultima modifica).
    """
    info = {
        "path": path or "",
        "file_name": os.path.basename(path or "") or "",
        "ext": "",
        "kind": "media",
        "format_label": "",
        "size_bytes": 0,
        "mtime": 0.0,
        "mtime_label": "",
        "source_path": "",
        "source_name": "",
        "source_mtime": 0.0,
        "source_mtime_label": "",
        "duration_sec": 0.0,
        "duration_label": "",
        "channels": 0,
        "sample_rate": 0,
        "bit_depth": 0,
        "bitrate_raw": "",
        "total_bitrate_raw": "",
        "artist": "",
        "contributing_artists": "",
        "album": "",
        "title": "",
        "genre": "",
        "year": "",
        "composer": "",
        "copyright": "",
        "publisher": "",
        "comment": "",
        "frame_size_raw": "",
        "frame_rate_raw": "",
        "frame_width": 0,
        "frame_height": 0,
        "orientation": "",
        "clip_form": "",
        "video_codec": "",
        "audio_codec": "",
        "compression": "",
        "has_audio": False,
        "has_video": False,
        "silent_video": False,
        "ok": False,
        "error": "",
        "within_limits": True,
        "limit_notes": [],
    }
    if not path or not os.path.isfile(path):
        info["error"] = "File non trovato."
        return info
    if not is_media_path(path):
        info["error"] = "Il file non è un audio/video supportato."
        return info

    ext = os.path.splitext(path)[1].lower()
    info["ext"] = ext
    info["kind"] = media_kind(path)
    info["format_label"] = _FORMAT_LABEL.get(
        ext, ext.replace(".", "").upper() or "sconosciuto"
    )
    try:
        info["size_bytes"] = int(os.path.getsize(path))
    except Exception:
        info["size_bytes"] = 0
    mt, mt_lbl = _mtime_label_for_path(path)
    info["mtime"] = mt
    info["mtime_label"] = mt_lbl
    src = (source_path or "").strip()
    if src and os.path.isfile(src):
        info["source_path"] = src
        info["source_name"] = os.path.basename(src)
        smt, smt_lbl = _mtime_label_for_path(src)
        info["source_mtime"] = smt
        info["source_mtime_label"] = smt_lbl
    else:
        info["source_path"] = path
        info["source_name"] = info["file_name"]
        info["source_mtime"] = mt
        info["source_mtime_label"] = mt_lbl

    if ext == ".wav":
        wav = _wav_tech(path)
        for k in ("channels", "sample_rate", "bit_depth", "duration_sec"):
            if wav.get(k):
                info[k] = wav[k]
    elif ext in (".mp4", ".m4v", ".m4a", ".mov", ".3gp"):
        mp4 = _mp4_tech(path)
        if mp4.get("duration_sec") and not info.get("duration_sec"):
            info["duration_sec"] = float(mp4["duration_sec"])
        if mp4.get("frame_width") and not info.get("frame_width"):
            info["frame_width"] = int(mp4["frame_width"])
        if mp4.get("frame_height") and not info.get("frame_height"):
            info["frame_height"] = int(mp4["frame_height"])
        if mp4.get("frame_size_raw") and not info.get("frame_size_raw"):
            info["frame_size_raw"] = mp4["frame_size_raw"]
        if mp4.get("has_audio"):
            info["has_audio"] = True
        if mp4.get("has_video"):
            info["has_video"] = True
        # Non declassare .mp4/.mov se il parser atomi è incompleto (file grandi).
        # Solo .m4a è audio per estensione; ffprobe sotto conferma le piste.
        if ext == ".m4a":
            info["kind"] = "audio"
        elif (
            info.get("has_audio")
            and not info.get("has_video")
            and not info.get("frame_width")
            and not info.get("frame_size_raw")
        ):
            info["kind"] = "audio"
    elif ext in (".webm", ".mkv", ".opus"):
        webm = _webm_tech(path)
        if webm.get("duration_sec") and not info.get("duration_sec"):
            info["duration_sec"] = float(webm["duration_sec"])
        if webm.get("audio_codec") and not info.get("audio_codec"):
            info["audio_codec"] = webm["audio_codec"]
            info["has_audio"] = True
        # Audio-only in container .webm (tipico yt-dlp bestaudio)
        if (
            webm.get("duration_sec")
            and not webm.get("frame_width")
            and info.get("kind") == "video"
            and info["size_bytes"] > 0
            and not info.get("frame_size_raw")
        ):
            # Heuristica soft: senza traccia video nota, etichetta come audio
            if webm.get("audio_codec") and not info.get("video_codec"):
                info["kind"] = "audio"
                info["has_audio"] = True

    shell = _shell_media_props(path)
    # Fallback indici fissi Windows (Length / Frame width / Frame height)
    if shell and not shell.get("duration_raw"):
        try:
            import win32com.client  # type: ignore
            folder_path = os.path.dirname(os.path.abspath(path))
            name = os.path.basename(path)
            ns = win32com.client.Dispatch("Shell.Application").NameSpace(folder_path)
            item = ns.ParseName(name) if ns else None
            if item is not None:
                for idx in (27, 36, 21):  # Length tipico; altri possibili
                    raw = (ns.GetDetailsOf(item, idx) or "").strip()
                    if raw and ":" in raw and not shell.get("duration_raw"):
                        shell["duration_raw"] = raw
                        shell["duration_sec"] = _parse_duration_to_seconds(raw)
                        break
        except Exception:
            pass
    if shell.get("duration_sec") and not info.get("duration_sec"):
        info["duration_sec"] = float(shell["duration_sec"])
    # ffprobe (se installato con ffmpeg): completa durata/piste sui file grossi
    need_probe = (
        not info.get("duration_sec")
        or (
            (info.get("kind") or "") == "video"
            and not info.get("frame_width")
            and not info.get("frame_size_raw")
        )
    )
    if need_probe:
        probe = _ffprobe_tech(path)
        if probe.get("duration_sec") and not info.get("duration_sec"):
            info["duration_sec"] = float(probe["duration_sec"])
        if probe.get("frame_width") and not info.get("frame_width"):
            info["frame_width"] = int(probe["frame_width"])
        if probe.get("frame_height") and not info.get("frame_height"):
            info["frame_height"] = int(probe["frame_height"])
        if probe.get("frame_size_raw") and not info.get("frame_size_raw"):
            info["frame_size_raw"] = probe["frame_size_raw"]
        if probe.get("has_audio"):
            info["has_audio"] = True
        if probe.get("has_video"):
            info["has_video"] = True
        if probe.get("video_codec") and not info.get("video_codec"):
            info["video_codec"] = probe["video_codec"]
        if probe.get("audio_codec") and not info.get("audio_codec"):
            info["audio_codec"] = probe["audio_codec"]
        if probe.get("channels") and not info.get("channels"):
            info["channels"] = int(probe["channels"])
        if probe.get("sample_rate") and not info.get("sample_rate"):
            info["sample_rate"] = int(probe["sample_rate"])
        # Audio-only confermato da ffprobe in container .mp4/.webm
        if (
            probe.get("has_audio")
            and not probe.get("has_video")
            and not probe.get("frame_width")
            and ext in (".mp4", ".m4v", ".webm", ".mkv", ".mov", ".3gp")
        ):
            info["kind"] = "audio"
    for src, dest in (
        ("bitrate_raw", "bitrate_raw"),
        ("total_bitrate_raw", "total_bitrate_raw"),
        ("artist", "artist"),
        ("contributing_artists", "contributing_artists"),
        ("album", "album"),
        ("title", "title"),
        ("genre", "genre"),
        ("year", "year"),
        ("composer", "composer"),
        ("copyright", "copyright"),
        ("publisher", "publisher"),
        ("comment", "comment"),
        ("frame_size_raw", "frame_size_raw"),
        ("frame_rate_raw", "frame_rate_raw"),
        ("video_codec", "video_codec"),
        ("audio_codec", "audio_codec"),
        ("compression", "compression"),
    ):
        if shell.get(src) and not info.get(dest):
            info[dest] = shell[src]
    if shell.get("channels_raw") and not info.get("channels"):
        m = re.search(r"(\d+)", str(shell["channels_raw"]))
        if m:
            info["channels"] = int(m.group(1))
    if shell.get("sample_rate_raw") and not info.get("sample_rate"):
        m = re.search(r"([\d.]+)", str(shell["sample_rate_raw"]).replace(",", "."))
        if m:
            try:
                rate = float(m.group(1))
                # Se in kHz (es. 44,1) scala
                if rate < 1000:
                    rate *= 1000
                info["sample_rate"] = int(rate)
            except Exception:
                pass

    w = int(info.get("frame_width") or 0)
    h = int(info.get("frame_height") or 0)
    if shell.get("frame_width_raw"):
        m = re.search(r"(\d+)", str(shell["frame_width_raw"]))
        if m:
            w = w or int(m.group(1))
    if shell.get("frame_height_raw"):
        m = re.search(r"(\d+)", str(shell["frame_height_raw"]))
        if m:
            h = h or int(m.group(1))
    if (not w or not h) and info.get("frame_size_raw"):
        w2, h2 = _parse_frame_size(info["frame_size_raw"])
        w = w or w2
        h = h or h2
    info["frame_width"] = w
    info["frame_height"] = h
    if w > 0 and h > 0:
        if not info.get("frame_size_raw"):
            info["frame_size_raw"] = f"{w} x {h}"
        if h > w:
            info["orientation"] = "verticale"
        elif w > h:
            info["orientation"] = "orizzontale"
        else:
            info["orientation"] = "quadrata"

    if info.get("audio_codec") or int(info.get("channels") or 0) > 0:
        info["has_audio"] = True
    if info.get("video_codec") or int(info.get("frame_width") or 0) > 0:
        info["has_video"] = True
    if info.get("kind") == "audio":
        info["has_audio"] = True
    try:
        side = read_media_source_meta(path)
    except Exception:
        side = {}
    if (
        (side.get("content_kind") or "") == "audio"
        and not info.get("has_video")
        and not int(info.get("frame_width") or 0)
    ):
        info["kind"] = "audio"
        info["has_audio"] = True

    info["duration_label"] = _format_duration(info.get("duration_sec") or 0)
    info["clip_form"] = _classify_clip_form(
        info.get("kind") or "media",
        float(info.get("duration_sec") or 0),
        int(info.get("frame_width") or 0),
        int(info.get("frame_height") or 0),
    )
    notes = []
    if info["size_bytes"] > MAX_MEDIA_AI_BYTES:
        notes.append(
            f"File troppo grande per l'analisi AI "
            f"(max {_format_size(MAX_MEDIA_AI_BYTES)})."
        )
        info["within_limits"] = False
    elif info["size_bytes"] > MAX_MEDIA_INLINE_BYTES:
        notes.append(
            f"Oltre {_format_size(MAX_MEDIA_INLINE_BYTES)} inline: "
            "l'analisi userà la File API Gemini (upload temporaneo, "
            f"tetto Google {_format_size(MAX_MEDIA_AI_BYTES)} / "
            f"{_format_duration(MAX_MEDIA_DURATION_SEC)})."
        )
    if info["size_bytes"] > 200 * 1024 * 1024:
        notes.append(
            "File molto grande: upload e analisi possono richiedere diversi "
            "minuti e consumare più quota sulla tua chiave API Gemini."
        )
    dur = float(info.get("duration_sec") or 0)
    if dur > MAX_MEDIA_DURATION_SEC:
        notes.append(
            f"Durata oltre il limite per analisi AI "
            f"(max {_format_duration(MAX_MEDIA_DURATION_SEC)})."
        )
        info["within_limits"] = False
    companion = media_companion_audio_path(path)
    if companion:
        info["has_audio"] = True
        notes.append(
            "Audio abbinato da download separato (YouTube senza merge ffmpeg)."
        )
    elif (
        (info.get("kind") or "") == "video"
        and (info.get("has_video") or int(info.get("frame_width") or 0) > 0)
        and not info.get("has_audio")
    ):
        info["silent_video"] = True
        notes.append(
            "Video senza traccia audio: la trascrizione sarebbe inventata. "
            "Serve ffmpeg nel PATH per unire audio e video da YouTube, "
            "oppure apri un file locale completo."
        )
    info["limit_notes"] = notes
    info["ok"] = True
    _stats["tech_reads"] = int(_stats.get("tech_reads", 0) or 0) + 1
    return info


def format_media_tech_sheet(info: dict) -> str:
    """Testo accessibile della scheda tecnica media."""
    if not info:
        return "Scheda tecnica non disponibile."
    if not info.get("ok"):
        return info.get("error") or "Scheda tecnica non disponibile."
    kind = info.get("kind") or "media"
    kind_it = {"audio": "Audio", "video": "Video"}.get(kind, "Media")
    display = info.get("source_name") or info.get("file_name") or kind
    lines = [
        f"Scheda tecnica: {display}",
        f"Tipo: {kind_it}.",
        f"Formato: {info.get('format_label') or 'sconosciuto'}.",
    ]
    src_p = (info.get("source_path") or "").strip()
    ana_p = (info.get("path") or "").strip()
    try:
        if src_p and ana_p and os.path.normcase(os.path.abspath(src_p)) != os.path.normcase(
            os.path.abspath(ana_p)
        ):
            lines.append(
                f"File analizzato: {info.get('file_name') or os.path.basename(ana_p)}."
            )
    except Exception:
        pass
    if info.get("clip_form"):
        lines.append(f"Forma: {info['clip_form']}.")
    if info.get("duration_label"):
        lines.append(f"Durata: {info['duration_label']}.")
    else:
        lines.append("Durata: non rilevata.")
    size_b = int(info.get("size_bytes") or 0)
    if size_b > 0:
        lines.append(f"Dimensione file: {_format_size(size_b)}.")
    if info.get("orientation"):
        lines.append(f"Orientamento: {info['orientation']}.")
    if info.get("frame_size_raw"):
        lines.append(f"Risoluzione video: {info['frame_size_raw']}.")
    if info.get("frame_rate_raw"):
        lines.append(f"Frame rate: {info['frame_rate_raw']}.")
    if info.get("video_codec"):
        lines.append(f"Codec video: {info['video_codec']}.")
    if info.get("audio_codec"):
        lines.append(f"Codec audio: {info['audio_codec']}.")
    if info.get("compression") and info.get("compression") != info.get("video_codec"):
        lines.append(f"Compressione: {info['compression']}.")
    ch = int(info.get("channels") or 0)
    if ch > 0:
        lines.append(f"Canali: {ch}.")
    rate = int(info.get("sample_rate") or 0)
    if rate > 0:
        if rate >= 1000:
            lines.append(f"Frequenza di campionamento: {rate / 1000:g} kHz.")
        else:
            lines.append(f"Frequenza di campionamento: {rate} Hz.")
    depth = int(info.get("bit_depth") or 0)
    if depth > 0:
        lines.append(f"Profondità bit: {depth} bit.")
    if info.get("bitrate_raw"):
        lines.append(f"Bitrate: {info['bitrate_raw']}.")
    if info.get("total_bitrate_raw") and info.get("total_bitrate_raw") != info.get("bitrate_raw"):
        lines.append(f"Bitrate totale: {info['total_bitrate_raw']}.")
    if info.get("title"):
        lines.append(f"Titolo: {info['title']}.")
    if info.get("artist"):
        lines.append(f"Artista: {info['artist']}.")
    if info.get("contributing_artists"):
        lines.append(f"Artisti collaboratori: {info['contributing_artists']}.")
    if info.get("album"):
        lines.append(f"Album: {info['album']}.")
    if info.get("composer"):
        lines.append(f"Autore/compositore: {info['composer']}.")
    if info.get("genre"):
        lines.append(f"Genere: {info['genre']}.")
    if info.get("year"):
        lines.append(f"Anno: {info['year']}.")
    if info.get("publisher"):
        lines.append(f"Editore: {info['publisher']}.")
    if info.get("copyright"):
        lines.append(f"Copyright: {info['copyright']}.")
    if info.get("comment"):
        lines.append(f"Commento: {info['comment']}.")
    # Sempre: quando è stato fatto il report + mtime Esplora del file originale
    try:
        import datetime as _dt
        now_lbl = _dt.datetime.now().strftime("%d/%m/%Y %H:%M")
    except Exception:
        now_lbl = ""
    if now_lbl:
        lines.append(f"Data analisi: {now_lbl}.")
    if info.get("source_mtime_label"):
        lines.append(
            f"Ultima modifica originale: {info['source_mtime_label']} "
            f"(come in Esplora file)."
        )
    elif info.get("mtime_label"):
        lines.append(
            f"Ultima modifica originale: {info['mtime_label']} "
            f"(come in Esplora file)."
        )
    src_meta = read_media_source_meta(info.get("path") or "")
    if src_meta.get("title"):
        lines.append(f"Titolo sorgente: {src_meta['title']}.")
    if src_meta.get("id"):
        lines.append(f"ID sorgente: {src_meta['id']}.")
    if src_meta.get("webpage_url") or src_meta.get("url"):
        lines.append(
            f"URL sorgente: {src_meta.get('webpage_url') or src_meta.get('url')}."
        )
    file_url = (src_meta.get("url") or "").strip()
    page_url = (src_meta.get("webpage_url") or file_url).strip()
    if (src_meta.get("via") or "").strip() == "http" and is_likely_direct_media_url(
        file_url
    ):
        lines.append(f"Indirizzo file: {file_url}.")
    # Solo quando da un video è rimasta l'audio per il tetto. RaiPlay Sound è già audio.
    fname = (info.get("file_name") or "").lower()
    if (
        kind == "audio"
        and fname.startswith("rtad_media_")
        and not is_raiplay_sound_url(page_url)
    ):
        lines.append(
            "Nota: dal link è stata presa solo la traccia audio (video troppo "
            f"pesante per il tetto attuale di {_format_size(MAX_MEDIA_AI_BYTES)})."
        )
    for note in info.get("limit_notes") or []:
        lines.append(f"Nota: {note}")
    return "\n".join(lines)


def _cache_key(path: str, size: int, mtime: float, kind: str) -> str:
    raw = f"media{MEDIA_CACHE_VERSION}|{kind}|{path}|{size}|{mtime}"
    return hashlib.sha256(raw.encode("utf-8", errors="replace")).hexdigest()


def _cache_get(key: str):
    if not _cache_dir or not key:
        return None
    path = os.path.join(_cache_dir, f"{key}.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if int(data.get("v", 0)) != MEDIA_CACHE_VERSION:
            return None
        return data.get("payload")
    except Exception:
        return None


def _cache_put(key: str, payload: dict) -> None:
    if not _cache_dir or not key:
        return
    path = os.path.join(_cache_dir, f"{key}.json")
    try:
        with _cache_lock:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(
                    {"v": MEDIA_CACHE_VERSION, "payload": payload, "ts": time.time()},
                    f,
                    ensure_ascii=False,
                )
    except Exception:
        pass


def clear_media_cache() -> int:
    """Elimina file cache media. Restituisce quanti file rimossi."""
    if not _cache_dir or not os.path.isdir(_cache_dir):
        return 0
    n = 0
    try:
        for name in os.listdir(_cache_dir):
            if not name.endswith(".json"):
                continue
            try:
                os.remove(os.path.join(_cache_dir, name))
                n += 1
            except Exception:
                pass
    except Exception:
        pass
    return n


def _gemini_list_generate_models(key: str) -> list:
    global _gemini_models_cache, _gemini_models_cache_key
    if not key:
        return []
    if _gemini_models_cache is not None and _gemini_models_cache_key == key:
        return list(_gemini_models_cache)
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models"
        f"?key={urllib.parse.quote(key, safe='')}"
    )
    names = []
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace") or "{}")
        for m in data.get("models") or []:
            methods = m.get("supportedGenerationMethods") or []
            if "generateContent" not in methods:
                continue
            name = (m.get("name") or "").replace("models/", "").strip()
            if name:
                names.append(name)
    except Exception as e:
        logging.debug(f"ListModels media Gemini: {e}")
    _gemini_models_cache = names
    _gemini_models_cache_key = key
    return list(names)


def _gemini_model_candidates(key: str) -> list:
    ordered = []
    seen = set()

    def _add(n):
        n = (n or "").strip()
        if n and n not in seen:
            seen.add(n)
            ordered.append(n)

    for n in _GEMINI_MODELS_PREFERRED:
        _add(n)
    for n in _gemini_list_generate_models(key):
        _add(n)
    return ordered


def _analysis_total_bytes(path: str) -> int:
    """Dimensione file principale + eventuale audio abbinato (yt-dlp)."""
    total = 0
    try:
        total = int(os.path.getsize(path))
    except Exception:
        return 0
    comp = media_companion_audio_path(path)
    if comp:
        try:
            total += int(os.path.getsize(comp))
        except Exception:
            pass
    return total


def _emit_progress(on_progress, percent, message: str) -> None:
    """Callback opzionale: on_progress(percent 0-100, message)."""
    if not callable(on_progress):
        return
    try:
        pct = int(max(0, min(100, int(percent))))
    except Exception:
        pct = 0
    try:
        on_progress(pct, (message or "").strip() or "In corso…")
    except Exception:
        pass


def _gemini_files_delete(file_names: list, api_key: str) -> None:
    """Elimina upload temporanei su Google (best-effort)."""
    key = (api_key or "").strip()
    if not key:
        return
    for name in file_names or []:
        n = (name or "").strip()
        if not n:
            continue
        if not n.startswith("files/"):
            n = f"files/{n.lstrip('/')}"
        url = (
            f"{_GEMINI_FILES_BASE}/{urllib.parse.quote(n, safe='/')}"
            f"?key={urllib.parse.quote(key, safe='')}"
        )
        try:
            req = urllib.request.Request(url, method="DELETE")
            urllib.request.urlopen(req, timeout=30)
        except Exception:
            pass


def _gemini_file_wait_active(
    file_name: str,
    api_key: str,
    should_abort=None,
    timeout: int = _GEMINI_FILE_POLL_SEC,
) -> tuple:
    """Attende state ACTIVE. Returns (ok, error)."""
    name = (file_name or "").strip()
    if not name.startswith("files/"):
        name = f"files/{name.lstrip('/')}"
    key = (api_key or "").strip()
    url = (
        f"{_GEMINI_FILES_BASE}/{urllib.parse.quote(name, safe='/')}"
        f"?key={urllib.parse.quote(key, safe='')}"
    )
    deadline = time.time() + max(5, int(timeout or 60))
    last_state = ""
    while time.time() < deadline:
        if should_abort and should_abort():
            return False, "gemini: annullato"
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace") or "{}")
        except Exception as e:
            return False, f"gemini: stato file ({e})"
        st = (data.get("state") or "").strip().upper()
        last_state = st or last_state
        if st == "ACTIVE":
            return True, ""
        if st == "FAILED":
            err = (data.get("error") or {}).get("message") or "elaborazione fallita"
            return False, f"gemini: file {err}"
        time.sleep(1.5)
    return False, f"gemini: timeout attesa file ({last_state or 'PROCESSING'})"


def _gemini_upload_file(
    path: str,
    mime: str,
    api_key: str,
    should_abort=None,
    on_progress=None,
    progress_base: int = 40,
) -> dict:
    """Upload resumable File API. Dict: ok, file_uri, name, error."""
    out = {"ok": False, "file_uri": "", "name": "", "error": ""}
    key = (api_key or "").strip()
    if not key:
        out["error"] = "chiave API assente"
        return out
    if not path or not os.path.isfile(path):
        out["error"] = "file non trovato"
        return out
    try:
        size = int(os.path.getsize(path))
    except Exception as e:
        out["error"] = str(e)
        return out
    if size <= 0:
        out["error"] = "file vuoto"
        return out
    if size > MAX_MEDIA_AI_BYTES:
        out["error"] = (
            f"file troppo grande (max {_format_size(MAX_MEDIA_AI_BYTES)})"
        )
        return out
    mime = (mime or mime_for_media_path(path) or "application/octet-stream").strip()
    display = os.path.basename(path) or "rtad_media"
    start_url = f"{_GEMINI_UPLOAD_BASE}?key={urllib.parse.quote(key, safe='')}"
    meta = json.dumps({"file": {"display_name": display[:120]}}).encode("utf-8")
    try:
        _emit_progress(
            on_progress,
            progress_base,
            f"Upload File API ({_format_size(size)})…",
        )
        req = urllib.request.Request(
            start_url,
            data=meta,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "X-Goog-Upload-Protocol": "resumable",
                "X-Goog-Upload-Command": "start",
                "X-Goog-Upload-Header-Content-Length": str(size),
                "X-Goog-Upload-Header-Content-Type": mime,
            },
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            upload_url = (
                resp.headers.get("X-Goog-Upload-URL")
                or resp.headers.get("x-goog-upload-url")
                or ""
            ).strip()
        if not upload_url:
            out["error"] = "gemini: URL upload mancante"
            return out
        if should_abort and should_abort():
            out["error"] = "gemini: annullato"
            return out
        with open(path, "rb") as f:
            raw = f.read()
        _emit_progress(on_progress, min(progress_base + 8, 95), "Invio file a Gemini…")
        req2 = urllib.request.Request(
            upload_url,
            data=raw,
            method="POST",
            headers={
                "Content-Length": str(len(raw)),
                "X-Goog-Upload-Protocol": "resumable",
                "X-Goog-Upload-Command": "upload, finalize",
                "X-Goog-Upload-Offset": "0",
            },
        )
        with urllib.request.urlopen(req2, timeout=_GEMINI_UPLOAD_TIMEOUT_SEC) as resp2:
            body = resp2.read().decode("utf-8", errors="replace")
        info = json.loads(body or "{}").get("file") or {}
        out["name"] = (info.get("name") or "").strip()
        out["file_uri"] = (info.get("uri") or "").strip()
        if not out["file_uri"] or not out["name"]:
            out["error"] = "gemini: risposta upload incompleta"
            return out
        _emit_progress(
            on_progress, min(progress_base + 12, 96), "Elaborazione file su Gemini…"
        )
        ok, err = _gemini_file_wait_active(out["name"], key, should_abort=should_abort)
        if not ok:
            out["error"] = err or "gemini: file non attivo"
            _gemini_files_delete([out["name"]], key)
            return out
        out["ok"] = True
        return out
    except urllib.error.HTTPError as e:
        err_body = ""
        try:
            err_body = e.read().decode("utf-8", errors="replace")[:300]
        except Exception:
            pass
        out["error"] = f"gemini upload HTTP {e.code}" + (
            f": {err_body}" if err_body else ""
        )
        return out
    except Exception as e:
        out["error"] = f"gemini upload: {e}"
        return out


def _gemini_build_media_parts(
    path: str,
    prompt: str,
    api_key: str,
    should_abort=None,
    on_progress=None,
    progress_base: int = 40,
) -> tuple:
    """Costruisce parts inline o File API. Returns (parts, file_names, mode, error)."""
    companion = media_companion_audio_path(path)
    total = _analysis_total_bytes(path)
    if total > MAX_MEDIA_AI_BYTES:
        return (
            None,
            [],
            "",
            (
                f"gemini: media troppo grande "
                f"(max {_format_size(MAX_MEDIA_AI_BYTES)})"
            ),
        )
    use_file_api = total > MAX_MEDIA_INLINE_BYTES
    parts = [{"text": prompt}]
    uploaded_names = []

    def _inline_part(media_path: str) -> dict:
        with open(media_path, "rb") as f:
            raw = f.read()
        return {
            "inline_data": {
                "mime_type": mime_for_media_path(media_path),
                "data": base64.b64encode(raw).decode("ascii"),
            }
        }

    def _file_part(media_path: str, base: int) -> tuple:
        up = _gemini_upload_file(
            media_path,
            mime_for_media_path(media_path),
            api_key,
            should_abort=should_abort,
            on_progress=on_progress,
            progress_base=base,
        )
        if not up.get("ok"):
            return None, up.get("error") or "upload fallito"
        uploaded_names.append(up["name"])
        return (
            {
                "file_data": {
                    "mime_type": mime_for_media_path(media_path),
                    "file_uri": up["file_uri"],
                }
            },
            "",
        )

    if not use_file_api:
        _emit_progress(
            on_progress,
            progress_base,
            f"Preparazione media inline ({_format_size(total)})…",
        )
        if companion:
            try:
                with open(path, "rb") as f:
                    vraw = f.read()
                with open(companion, "rb") as af:
                    araw = af.read()
            except Exception as e:
                return None, [], "", f"gemini: lettura ({e})"
            parts.append(
                {
                    "inline_data": {
                        "mime_type": mime_for_media_path(path),
                        "data": base64.b64encode(vraw).decode("ascii"),
                    }
                }
            )
            parts.append(
                {
                    "text": (
                        "Secondo allegato: traccia audio dello stesso clip "
                        "(da ascoltare insieme al video)."
                    )
                }
            )
            parts.append(
                {
                    "inline_data": {
                        "mime_type": mime_for_media_path(companion),
                        "data": base64.b64encode(araw).decode("ascii"),
                    }
                }
            )
        else:
            parts.append(_inline_part(path))
        return parts, [], "inline", ""

    # File API
    p1, err1 = _file_part(path, progress_base)
    if p1 is None:
        _gemini_files_delete(uploaded_names, api_key)
        return None, [], "", err1 or "upload video fallito"
    parts.append(p1)
    if companion:
        parts.append(
            {
                "text": (
                    "Secondo allegato: traccia audio dello stesso clip "
                    "(da ascoltare insieme al video)."
                )
            }
        )
        p2, err2 = _file_part(companion, min(progress_base + 10, 80))
        if p2 is None:
            _gemini_files_delete(uploaded_names, api_key)
            return None, [], "", err2 or "upload audio fallito"
        parts.append(p2)
    return parts, uploaded_names, "file_api", ""


def _gemini_generate_media(
    path: str,
    prompt: str,
    should_abort=None,
    max_output_tokens: int = 8192,
    on_progress=None,
    progress_base: int = 40,
) -> tuple:
    """Chiama Gemini su audio/video. Restituisce (testo, diag)."""
    global _gemini_last_error
    key = (_gemini_api_key or "").strip()
    if not key:
        _gemini_last_error = "chiave API Gemini assente"
        return "", "gemini: chiave API assente"
    if should_abort and should_abort():
        return "", "gemini: annullato"

    parts, uploaded_files, upload_mode, build_err = _gemini_build_media_parts(
        path,
        prompt,
        key,
        should_abort=should_abort,
        on_progress=on_progress,
        progress_base=progress_base,
    )
    if build_err or not parts:
        _gemini_last_error = build_err or "gemini: allegati non pronti"
        _gemini_files_delete(uploaded_files, key)
        return "", _gemini_last_error

    req_timeout = (
        _GEMINI_TIMEOUT_FILE_API_SEC
        if upload_mode == "file_api"
        else _GEMINI_TIMEOUT_SEC
    )
    _emit_progress(
        on_progress,
        min(progress_base + 20, 90),
        "Analisi Gemini in corso…",
    )
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": parts,
            }
        ],
        # Niente temperature (avviso AI Studio 07/10/2026).
        "generationConfig": {
            "maxOutputTokens": int(max_output_tokens or 8192),
        },
    }
    body = json.dumps(payload).encode("utf-8")
    last_err = ""
    tried = []
    models = _gemini_model_candidates(key) or list(_GEMINI_MODELS_PREFERRED)
    mode_tag = f"+{upload_mode}" if upload_mode else ""
    try:
        for model in models:
            if should_abort and should_abort():
                return "", "gemini: annullato"
            tried.append(model)
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent?key={urllib.parse.quote(key, safe='')}"
            )
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json; charset=utf-8"},
                method="POST",
            )
            try:
                _stats["gemini_calls"] = int(_stats.get("gemini_calls", 0) or 0) + 1
                with urllib.request.urlopen(req, timeout=req_timeout) as resp:
                    resp_body = resp.read().decode("utf-8", errors="replace")
                data = json.loads(resp_body) if resp_body else {}
            except urllib.error.HTTPError as e:
                err_body = ""
                try:
                    err_body = e.read().decode("utf-8", errors="replace")[:400]
                except Exception:
                    pass
                last_err = f"HTTP {e.code} ({model})"
                if err_body:
                    last_err += f": {err_body}"
                # 402 crediti prepagati: ci si ferma, non si prova un altro modello.
                if e.code == 402:
                    _gemini_last_error = last_err
                    return "", f"gemini: {last_err}"
                if e.code in (404, 429, 503):
                    logging.info(
                        "Gemini %s HTTP %s, provo il modello successivo",
                        model,
                        e.code,
                    )
                    continue
                if e.code == 400 and "not found" in (err_body or "").lower():
                    continue
                _gemini_last_error = last_err
                return "", f"gemini: {last_err}"
            except Exception as e:
                last_err = f"{model}: {e}"
                _gemini_last_error = last_err
                return "", f"gemini: {e}"

            try:
                cands = data.get("candidates") or []
                if not cands:
                    pf = data.get("promptFeedback") or {}
                    last_err = f"{model}: nessuna risposta ({pf or 'vuoto'})"
                    continue
                out_parts = (
                    (((cands[0] or {}).get("content") or {}).get("parts")) or []
                )
                texts = []
                for p in out_parts:
                    t = (p.get("text") or "").strip()
                    if t:
                        texts.append(t)
                text = "\n".join(texts).strip()
                if text:
                    _gemini_last_error = ""
                    return text, f"gemini:{model}{mode_tag}"
                last_err = f"{model}: testo vuoto"
            except Exception as e:
                last_err = f"{model} parse: {e}"
                continue
    finally:
        _gemini_files_delete(uploaded_files, key)

    short_tried = ", ".join(tried[:6])
    if len(tried) > 6:
        short_tried += f"… (+{len(tried) - 6})"
    _gemini_last_error = last_err or "nessun modello Gemini disponibile"
    logging.warning(
        f"Gemini media fallita: {_gemini_last_error} [provati: {short_tried}]"
    )
    return "", f"gemini: {_gemini_last_error} [provati: {short_tried}]"


def _check_ai_limits(path: str) -> str:
    """Messaggio errore se file fuori limiti AI, altrimenti stringa vuota."""
    info = get_media_tech_info(path)
    if not info.get("ok"):
        return info.get("error") or "File media non valido."
    total = _analysis_total_bytes(path)
    if total <= 0:
        return "File vuoto."
    if total > MAX_MEDIA_AI_BYTES:
        return (
            f"File troppo grande per l'analisi AI "
            f"(max {_format_size(MAX_MEDIA_AI_BYTES)}). "
            "La scheda tecnica resta disponibile."
        )
    dur = float(info.get("duration_sec") or 0)
    if dur > MAX_MEDIA_DURATION_SEC:
        return (
            f"Durata troppo lunga per l'analisi AI "
            f"(max {_format_duration(MAX_MEDIA_DURATION_SEC)}). "
            "La scheda tecnica resta disponibile."
        )
    return ""


def _split_detail_text(text: str) -> tuple:
    """(riassunto, racconto) sulla riga ---RACCONTO---."""
    raw = (text or "").strip()
    mark = _DETAIL_MARK
    if mark not in raw:
        return raw, ""
    head, _, tail = raw.partition(mark)
    return head.strip(), tail.strip()


def format_describe_blocks(desc: dict) -> str:
    """Riassunto e, se c'è, il racconto sotto."""
    if not desc or not desc.get("ok"):
        return (desc or {}).get("error") or "Riassunto non disponibile."
    summary = (desc.get("text") or "").strip()
    story = (desc.get("detail_text") or "").strip()
    parts = []
    if summary:
        parts.append(summary)
    if story:
        parts.append("=== Descrizione dettagliata ===\n\n" + story)
    return "\n\n".join(parts).strip() or "Riassunto non disponibile."


def describe_media_gemini(
    path: str,
    should_abort=None,
    use_cache: bool = True,
    on_progress=None,
    detail: bool = False,
    include_timestamps: bool = False,
) -> dict:
    """Riassunto accessibile via Gemini. Dict: ok, text, detail_text, error, source.

    detail=True: una sola richiesta. In cima il riassunto, sotto il racconto.
    I timestamp del racconto restano spenti se include_timestamps è False.
    """
    result = {
        "ok": False,
        "text": "",
        "detail_text": "",
        "error": "",
        "source": "",
        "path": path or "",
    }
    if not path or not os.path.isfile(path):
        result["error"] = "File non trovato."
        return result
    if not is_media_path(path):
        result["error"] = "Il file non è un audio/video supportato."
        return result
    if not has_gemini_api_key():
        result["error"] = (
            "Per il riassunto serve la chiave API Gemini "
            "(Strumenti → Chiave API Gemini / Google AI Studio)."
        )
        return result
    limit_err = _check_ai_limits(path)
    if limit_err:
        result["error"] = limit_err
        return result
    try:
        size = os.path.getsize(path)
        mtime = os.path.getmtime(path)
    except Exception as e:
        result["error"] = str(e)
        return result

    kind = media_kind(path)
    src_id = (read_media_source_meta(path).get("id") or "").strip()
    companion = media_companion_audio_path(path)
    comp_tag = ""
    if companion:
        try:
            comp_tag = f"{os.path.getsize(companion)}_{int(os.path.getmtime(companion))}"
        except Exception:
            comp_tag = "1"
    detail_on = bool(detail)
    ts_on = bool(detail_on and include_timestamps)
    cache_key = _cache_key(
        path,
        size,
        mtime,
        f"gemini_media_desc_v5_{kind}_{src_id}_{comp_tag}_{int(detail_on)}_{int(ts_on)}",
    )
    if use_cache:
        cached = _cache_get(cache_key)
        if isinstance(cached, dict) and cached.get("ok") and cached.get("text"):
            _stats["cache_hits"] = int(_stats.get("cache_hits", 0) or 0) + 1
            out = dict(cached)
            out["source"] = (out.get("source") or "gemini") + "+cache"
            out["text"] = _glossary_finish_text(out.get("text") or "")
            out["detail_text"] = _glossary_finish_text(out.get("detail_text") or "")
            return out

    if detail_on:
        if kind == "audio":
            prompt = _DESCRIBE_DETAIL_AUDIO
        else:
            prompt = _DESCRIBE_DETAIL_VIDEO
        prompt += (
            _DESCRIBE_DETAIL_VIDEO_TS if ts_on else _DESCRIBE_DETAIL_VIDEO_NOTS
        )
        _emit_progress(on_progress, 35, "Riassunto e descrizione dettagliata…")
        token_cap = 16384
    else:
        prompt = (
            _DESCRIBE_PROMPT_AUDIO if kind == "audio" else _DESCRIBE_PROMPT_VIDEO
        )
        _emit_progress(on_progress, 35, "Riassunto accessibile…")
        token_cap = 4096
    text, diag = _gemini_generate_media(
        path,
        prompt,
        should_abort=should_abort,
        max_output_tokens=token_cap,
        on_progress=on_progress,
        progress_base=38,
    )
    if not text:
        result["error"] = _user_gemini_error(
            diag or _gemini_last_error,
            "Riassunto Gemini non riuscito.",
        )
        _stats["failures"] = int(_stats.get("failures", 0) or 0) + 1
        return result
    summary, story = _split_detail_text(text) if detail_on else (text, "")
    result["ok"] = True
    result["text"] = _glossary_finish_text(summary)
    result["detail_text"] = _glossary_finish_text(story) if story else ""
    result["source"] = diag or "gemini"
    if use_cache:
        _cache_put(cache_key, {
            "ok": True,
            "text": summary,  # grezzo: glossario applicato in lettura
            "detail_text": story,
            "error": "",
            "source": result["source"],
            "path": path,
        })
    return result


def transcribe_media_gemini(
    path: str,
    should_abort=None,
    use_cache: bool = True,
    include_timestamps: bool = False,
    on_progress=None,
) -> dict:
    """Trascrizione opt-in via Gemini. Dict: ok, text, error, source."""
    result = {
        "ok": False,
        "text": "",
        "error": "",
        "source": "",
        "path": path or "",
        "timestamps": bool(include_timestamps),
    }
    if not path or not os.path.isfile(path):
        result["error"] = "File non trovato."
        return result
    if not is_media_path(path):
        result["error"] = "Il file non è un audio/video supportato."
        return result
    if not has_gemini_api_key():
        result["error"] = (
            "Per la trascrizione serve la chiave API Gemini "
            "(Strumenti → Chiave API Gemini / Google AI Studio)."
        )
        return result
    limit_err = _check_ai_limits(path)
    if limit_err:
        result["error"] = limit_err
        return result
    tech_pre = get_media_tech_info(path)
    if tech_pre.get("silent_video") and not media_companion_audio_path(path):
        result["error"] = (
            "Questo video non ha audio: non si può trascrivere in modo affidabile "
            "(Gemini inventerebbe la telecronaca). Installa ffmpeg nel PATH "
            "(es. winget install Gyan.FFmpeg), aggiorna yt-dlp e riprova l’URL, "
            "oppure usa un file locale con audio."
        )
        return result
    try:
        size = os.path.getsize(path)
        mtime = os.path.getmtime(path)
    except Exception as e:
        result["error"] = str(e)
        return result

    ts_tag = "ts" if include_timestamps else "plain"
    src_id = (read_media_source_meta(path).get("id") or "").strip()
    companion = media_companion_audio_path(path)
    comp_tag = ""
    if companion:
        try:
            comp_tag = f"{os.path.getsize(companion)}_{int(os.path.getmtime(companion))}"
        except Exception:
            comp_tag = "1"
    cache_key = _cache_key(
        path, size, mtime, f"gemini_media_tr_v5_{ts_tag}_{src_id}_{comp_tag}"
    )
    if use_cache:
        cached = _cache_get(cache_key)
        if isinstance(cached, dict) and cached.get("ok") and cached.get("text"):
            _stats["cache_hits"] = int(_stats.get("cache_hits", 0) or 0) + 1
            out = dict(cached)
            out["source"] = (out.get("source") or "gemini") + "+cache"
            out["timestamps"] = bool(include_timestamps)
            out["text"] = _glossary_finish_text(out.get("text") or "")
            return out

    if include_timestamps:
        prompt = _TRANSCRIBE_PROMPT_TIMESTAMPS
        try:
            tech = get_media_tech_info(path)
            dur = float(tech.get("duration_sec") or 0)
            if dur > 0:
                end_label = _format_duration(dur) or f"{int(round(dur))} s"
                # Ancora i tempi alla durata reale del file
                total = int(round(dur))
                h, rem = divmod(total, 3600)
                mi, s = divmod(rem, 60)
                end_ts = f"{h}:{mi:02d}:{s:02d}" if h else f"{mi:02d}:{s:02d}"
                prompt += (
                    f"\n\nDurata nota del file: circa {end_label} "
                    f"(timestamp finale atteso intorno a [{end_ts}]). "
                    "Distribuisci più timestamp da [00:00] fino a quel punto; "
                    "non fermarti a un solo [00:00]."
                )
        except Exception:
            pass
    else:
        prompt = _TRANSCRIBE_PROMPT
    # 65536: i modelli Flash moderni lo supportano; 8192 tagliava le rassegne lunghe.
    _emit_progress(on_progress, 62, "Trascrizione in corso…")
    text, diag = _gemini_generate_media(
        path,
        prompt,
        should_abort=should_abort,
        max_output_tokens=65536,
        on_progress=on_progress,
        progress_base=65,
    )
    if not text:
        result["error"] = _user_gemini_error(
            diag or _gemini_last_error,
            "Trascrizione Gemini non riuscita.",
        )
        _stats["failures"] = int(_stats.get("failures", 0) or 0) + 1
        return result
    # Se i timestamp si fermano prima della fine nota: continua (max 2 riprese)
    if include_timestamps:
        try:
            tech = get_media_tech_info(path)
            dur = float(tech.get("duration_sec") or 0)
        except Exception:
            dur = 0.0
        text, diag = _continue_transcript_if_short(
            path,
            text,
            diag or "",
            duration_sec=dur,
            should_abort=should_abort,
            on_progress=on_progress,
        )
        text = _ensure_progressive_timestamps_note(text)
    result["ok"] = True
    result["text"] = _glossary_finish_text(text)
    result["source"] = diag or "gemini"
    if use_cache:
        _cache_put(cache_key, {
            "ok": True,
            "text": text,  # grezzo: glossario applicato in lettura
            "error": "",
            "source": result["source"],
            "path": path,
            "timestamps": bool(include_timestamps),
        })
    return result


def _last_transcript_timestamp_sec(text: str) -> float:
    """Ultimo [MM:SS] / [H:MM:SS] trovato nel testo (secondi), o -1."""
    all_ts = re.findall(r"\[(\d{1,2}):(\d{2})(?::(\d{2}))?\]", text or "")
    if not all_ts:
        return -1.0
    h_s, m_s, s_s = all_ts[-1]
    try:
        if s_s is not None and s_s != "":
            # [H:MM:SS] — groups are H, MM, SS
            return int(h_s) * 3600 + int(m_s) * 60 + int(s_s)
        # [MM:SS]
        return int(h_s) * 60 + int(m_s)
    except Exception:
        return -1.0


def _continue_transcript_if_short(
    path: str,
    text: str,
    diag: str,
    *,
    duration_sec: float,
    should_abort=None,
    max_continues: int = 2,
    on_progress=None,
) -> tuple:
    """Se l'ultimo timestamp è troppo prima della fine, chiede a Gemini di continuare."""
    body = (text or "").strip()
    dur = float(duration_sec or 0)
    if not body or dur <= 0:
        return body, diag
    low = body.lower()
    if "nessun parlato" in low or "no speech" in low:
        return body, diag
    cur_diag = diag or ""
    for n_cont in range(max(0, int(max_continues or 0))):
        if should_abort and should_abort():
            break
        last = _last_transcript_timestamp_sec(body)
        if last < 0:
            break
        # Continua se manca più del 12% o più di 45 s rispetto alla fine
        if last >= dur * 0.88 or (dur - last) <= 45:
            break
        end_total = int(round(dur))
        h, rem = divmod(end_total, 3600)
        mi, s = divmod(rem, 60)
        end_ts = f"{h}:{mi:02d}:{s:02d}" if h else f"{mi:02d}:{s:02d}"
        last_i = int(last)
        lh, lrem = divmod(last_i, 3600)
        lm, ls = divmod(lrem, 60)
        last_ts = f"{lh}:{lm:02d}:{ls:02d}" if lh else f"{lm:02d}:{ls:02d}"
        tail = "\n".join(body.splitlines()[-12:])
        cont_prompt = (
            "Continua la trascrizione dello STESSO audio/video in italiano, "
            "con timestamp progressivi [MM:SS], ESATTAMENTE da dove si è "
            f"interrotta (dopo circa [{last_ts}]). "
            f"Prosegui fino a circa [{end_ts}] (fine del file). "
            "Non ripetere le parti già trascritte. "
            "Solo parlato/cantato; niente riassunto.\n\n"
            "Ultime righe già ottenute (contesto, non ripetere):\n"
            f"{tail}"
        )
        _emit_progress(
            on_progress,
            min(78 + n_cont * 8, 92),
            f"Ripresa trascrizione da [{last_ts}]…",
        )
        more, more_diag = _gemini_generate_media(
            path,
            cont_prompt,
            should_abort=should_abort,
            max_output_tokens=65536,
            on_progress=on_progress,
            progress_base=min(80 + n_cont * 5, 90),
        )
        more = (more or "").strip()
        if not more:
            break
        # Evita doppio inizio identico
        if more[:80] and more[:80] in body:
            # prova a tagliare la prima riga duplicata
            lines = more.splitlines()
            more = "\n".join(lines[1:]).strip() if len(lines) > 1 else more
        if not more:
            break
        body = body.rstrip() + "\n" + more
        if more_diag:
            cur_diag = f"{cur_diag}+cont" if cur_diag else more_diag
        # Se non avanza il timestamp, stop
        new_last = _last_transcript_timestamp_sec(body)
        if new_last <= last + 5:
            break
    return body, cur_diag


def _ensure_progressive_timestamps_note(text: str) -> str:
    """Se c'è un solo [00:00], avvisa: il modello non ha scandito i tempi."""
    body = (text or "").strip()
    if not body:
        return body
    low = body.lower()
    # Niente parlato / niente timestamp: non spaventare con note File API
    if (
        "nessun parlato" in low
        or "no speech" in low
        or "nessuna voce" in low
        or "non rilevato parlato" in low
    ):
        return body
    all_ts = re.findall(r"\[\d{1,2}:\d{2}(?::\d{2})?\]", body)
    if not all_ts:
        return body
    if len(all_ts) <= 1:
        note = (
            "\n\n(Nota: il modello ha restituito un solo timestamp iniziale. "
            "I tempi progressivi non sono stati scanditi in questa passata; "
            "riprova, oppure usa la trascrizione senza timestamp. "
            "La sincronizzazione parola-per-parola precisa arriverà meglio "
            "con motori dedicati / File API sui file lunghi.)"
        )
        return body + note
    # Se tutti uguali a 00:00
    if all(t in ("[00:00]", "[0:00]", "[0:00:00]", "[00:00:00]") for t in all_ts):
        note = (
            "\n\n(Nota: i timestamp non avanzano oltre l'inizio. "
            "Riprova per una scansione progressiva.)"
        )
        return body + note
    return body


def _transcribe_with_whisper(
    path: str,
    *,
    include_timestamps: bool = False,
    should_abort=None,
    on_progress=None,
) -> dict:
    """Whisper sul PC. Stesso dizionario di transcribe_media_gemini."""
    try:
        import rtad_whisper
    except ImportError:
        rtad_whisper = None
    if rtad_whisper is None:
        return {
            "ok": False,
            "text": "",
            "error": "Modulo Whisper non disponibile.",
            "source": "whisper",
        }
    tech = {}
    try:
        tech = get_media_tech_info(path) or {}
    except Exception:
        tech = {}
    if tech.get("silent_video") and not media_companion_audio_path(path):
        return {
            "ok": False,
            "text": "",
            "error": rtad_whisper.MSG_NO_AUDIO,
            "source": "whisper",
        }
    audio = media_companion_audio_path(path) or path
    try:
        dur = float(tech.get("duration_sec") or 0)
    except (TypeError, ValueError):
        dur = 0.0
    ffmpeg = ""
    try:
        ffmpeg = shutil.which("ffmpeg") or ""
    except Exception:
        ffmpeg = ""
    tr = rtad_whisper.transcribe_file(
        audio,
        duration_sec=dur,
        include_timestamps=bool(include_timestamps),
        should_abort=should_abort,
        on_progress=on_progress,
        ffmpeg=ffmpeg,
    )
    if tr.get("ok"):
        tr["text"] = _glossary_finish_text(tr.get("text") or "")
    return tr


def format_full_media_report(
    path: str,
    *,
    include_tech: bool = True,
    include_describe: bool = True,
    include_transcript: bool = False,
    include_timestamps: bool = False,
    transcript_engine: str = "gemini",
    describe_detail: bool = False,
    describe_timestamps: bool = False,
    should_abort=None,
    on_progress=None,
) -> str:
    """Report unificato «Tutto sull'audio/video»."""
    kind = media_kind(path)
    kind_it = {"audio": "Audio", "video": "Video"}.get(kind, "Media")
    parts = [f"{kind_it}: {os.path.basename(path) or 'file'}"]
    src_meta = read_media_source_meta(path)
    if src_meta.get("title") or src_meta.get("id") or src_meta.get("url"):
        if src_meta.get("title"):
            parts.append(f"Titolo: {src_meta['title']}")
        if src_meta.get("id"):
            parts.append(f"ID: {src_meta['id']}")
        u = src_meta.get("webpage_url") or src_meta.get("url") or ""
        if u:
            parts.append(f"URL: {u}")
    parts.append("")
    if include_tech:
        if should_abort and should_abort():
            return "\n".join(parts).strip() + "\n(Annullato.)"
        _emit_progress(on_progress, 12, "Scheda tecnica…")
        try:
            tech_block = format_media_tech_sheet(get_media_tech_info(path))
            if tech_block:
                parts.extend(["=== Scheda tecnica ===", "", tech_block.strip(), ""])
        except Exception as e:
            parts.extend(["=== Scheda tecnica ===", "", f"(Errore: {e})", ""])
    if include_describe:
        if should_abort and should_abort():
            return "\n".join(parts).strip() + "\n(Annullato.)"
        desc = describe_media_gemini(
            path,
            should_abort=should_abort,
            use_cache=True,
            on_progress=on_progress,
            detail=bool(describe_detail),
            include_timestamps=bool(describe_timestamps),
        )
        if desc.get("ok") and (
            (desc.get("text") or "").strip() or (desc.get("detail_text") or "").strip()
        ):
            parts.extend([
                "=== Riassunto accessibile ===",
                "",
                (desc.get("text") or "").strip(),
                "",
            ])
            story = (desc.get("detail_text") or "").strip()
            if story:
                heading = (
                    "=== Descrizione dettagliata (con timestamp) ==="
                    if describe_timestamps
                    else "=== Descrizione dettagliata ==="
                )
                parts.extend([heading, "", story, ""])
        else:
            parts.extend([
                "=== Riassunto accessibile ===",
                f"(Non disponibile: {desc.get('error') or 'errore sconosciuto'})",
                "",
            ])
    if include_transcript:
        if should_abort and should_abort():
            return "\n".join(parts).strip() + "\n(Annullato.)"
        engine = (transcript_engine or "gemini").strip().lower()
        if engine == "whisper":
            tr = _transcribe_with_whisper(
                path,
                include_timestamps=bool(include_timestamps),
                should_abort=should_abort,
                on_progress=on_progress,
            )
            parts.append("Motore trascrizione: Whisper sul mio PC.")
        else:
            tr = transcribe_media_gemini(
                path,
                should_abort=should_abort,
                use_cache=True,
                include_timestamps=bool(include_timestamps),
                on_progress=on_progress,
            )
        section = (
            "=== Trascrizione (con timestamp) ==="
            if include_timestamps
            else "=== Trascrizione ==="
        )
        if tr.get("ok") and (tr.get("text") or "").strip():
            parts.extend([
                section,
                "",
                (tr.get("text") or "").strip(),
                "",
            ])
        else:
            parts.extend([
                section,
                f"(Non disponibile: {tr.get('error') or 'errore sconosciuto'})",
                "",
            ])
    _emit_progress(on_progress, 100, "Analisi audio/video completata.")
    return "\n".join(parts).strip()


def list_media_files_in_folder(folder: str, recursive: bool = False) -> list:
    """Elenco path audio/video in una cartella (estensioni MEDIA_EXTS)."""
    folder = os.path.abspath(folder or "")
    if not folder or not os.path.isdir(folder):
        return []
    exts = set(MEDIA_EXTS)
    out = []
    if recursive:
        for root, _dirs, files in os.walk(folder):
            for name in files:
                if os.path.splitext(name)[1].lower() in exts:
                    out.append(os.path.join(root, name))
    else:
        try:
            names = os.listdir(folder)
        except Exception:
            return []
        for name in names:
            path = os.path.join(folder, name)
            if os.path.isfile(path) and os.path.splitext(name)[1].lower() in exts:
                out.append(path)
    out.sort(key=lambda p: os.path.basename(p).lower())
    return out


def list_rtad_txt_files_in_folder(folder: str, recursive: bool = False) -> list:
    """Elenco path «*.rtad.txt» in una cartella (anche orfani senza media)."""
    folder = os.path.abspath(folder or "")
    if not folder or not os.path.isdir(folder):
        return []
    out = []
    if recursive:
        for root, _dirs, files in os.walk(folder):
            for name in files:
                if (name or "").lower().endswith(".rtad.txt"):
                    out.append(os.path.join(root, name))
    else:
        try:
            names = os.listdir(folder)
        except Exception:
            return []
        for name in names:
            path = os.path.join(folder, name)
            if os.path.isfile(path) and (name or "").lower().endswith(".rtad.txt"):
                out.append(path)
    out.sort(key=lambda p: os.path.basename(p).lower())
    return out


def sidecar_txt_path_for_media(media_path: str) -> str:
    """Path «stem.rtad.txt» accanto al media (stesso stile hub / titoli lunghi)."""
    base = os.path.abspath(media_path or "")
    if not base:
        return ""
    return os.path.splitext(base)[0] + ".rtad.txt"


def resolve_media_sidecar_path(media_path: str) -> str:
    """Sidecar esistente: preferisce «stem.rtad.txt», poi «nome.ext.rtad.txt»."""
    base = os.path.abspath(media_path or "")
    if not base or not os.path.isfile(base):
        return ""
    primary = sidecar_txt_path_for_media(base)
    if primary and os.path.isfile(primary):
        return primary
    alt = base + ".rtad.txt"
    if os.path.isfile(alt):
        return alt
    return ""


_TS_LINE_RE = re.compile(
    r"^\s*\[(\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?)\]"
)


def _timestamp_near_line(lines: list, idx: int, lookback: int = 4) -> str:
    """Timestamp [MM:SS] sulla riga o nelle precedenti (trascrizione Gemini)."""
    if not lines or idx < 0:
        return ""
    start = max(0, idx - max(0, int(lookback)))
    for j in range(idx, start - 1, -1):
        m = _TS_LINE_RE.match(lines[j] or "")
        if m:
            return m.group(1)
    return ""


def search_rtad_txt_file(
    txt_path: str,
    terms: list,
    *,
    text_matches_fn,
    max_hits: int = 30,
) -> list:
    """Cerca termini in un .rtad.txt (sidecar o orfano). Zero API.

    Restituisce dict con: sidecar_path, line_number (1-based), snippet,
    timestamp (str o ''), location_label.
    """
    if not txt_path or not terms or not callable(text_matches_fn):
        return []
    if not os.path.isfile(txt_path):
        return []
    try:
        with open(txt_path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except Exception:
        return []
    if not text.strip():
        return []
    lines = text.splitlines()
    out = []
    limit = max(1, int(max_hits or 30))
    for idx, line in enumerate(lines):
        if not text_matches_with_glossary(line, terms, text_matches_fn):
            continue
        start_i = max(0, idx - 2)
        end_i = min(len(lines), idx + 3)
        # Snippet già con glossario: in anteprima/report si sente Woltemade, non Vlahović
        snippet_raw = " ".join(
            (l or "").strip() for l in lines[start_i:end_i] if (l or "").strip()
        ).strip()
        snippet = apply_transcript_glossary(snippet_raw)
        via_glossary = bool(snippet and snippet != snippet_raw)
        ts = _timestamp_near_line(lines, idx)
        if ts:
            loc = f"Trascrizione [{ts}]"
        else:
            loc = f"Report media riga {idx + 1}"
        if via_glossary:
            loc = f"{loc} (glossario)"
        out.append(
            {
                "sidecar_path": txt_path,
                "line_number": idx + 1,
                "snippet": snippet,
                "timestamp": ts,
                "location_label": loc,
            }
        )
        if len(out) >= limit:
            break
    return out


def search_media_sidecar(
    media_path: str,
    terms: list,
    *,
    text_matches_fn,
    max_hits: int = 30,
) -> list:
    """B0: cerca termini nel .rtad.txt già salvato accanto al media (zero API)."""
    if not media_path or not terms or not callable(text_matches_fn):
        return []
    side = resolve_media_sidecar_path(media_path)
    if not side:
        return []
    return search_rtad_txt_file(
        side, terms, text_matches_fn=text_matches_fn, max_hits=max_hits
    )


def transcribe_and_search_folder(
    folder: str,
    terms: list,
    *,
    text_matches_fn,
    recursive: bool = False,
    max_transcribe: int = 30,
    should_abort=None,
    on_progress=None,
) -> dict:
    """«Trascrivi e cerca»: B0 su sidecar esistenti; Gemini solo se manca .rtad.txt.

    on_progress(i, total, path, phase) con phase in
    'cache' | 'transcribe' | 'skip' | 'done'.
    """
    out = {
        "folder": folder or "",
        "total": 0,
        "cache_hits": 0,
        "transcribed": 0,
        "skipped_limit": 0,
        "hits": [],
        "errors": [],
        "aborted": False,
    }
    if not folder or not terms or not callable(text_matches_fn):
        return out
    files = list_media_files_in_folder(folder, recursive=recursive)
    rtad_files = list_rtad_txt_files_in_folder(folder, recursive=recursive)
    out["total"] = len(files)
    out["rtad_txt_total"] = len(rtad_files)
    try:
        limit = int(max_transcribe)
    except Exception:
        limit = 30
    if limit < 0:
        limit = 0
    transcribed_n = 0
    seen_sidecars = set()
    work_total = max(1, len(files) + len(rtad_files))
    step = 0
    for path in files:
        step += 1
        if should_abort and should_abort():
            out["aborted"] = True
            break
        name = os.path.basename(path)
        side = resolve_media_sidecar_path(path)
        phase = "cache"
        try:
            if side:
                side_key = os.path.normcase(os.path.normpath(side))
                seen_sidecars.add(side_key)
                if on_progress:
                    try:
                        on_progress(step, work_total, path, "cache")
                    except Exception:
                        pass
                hits = search_rtad_txt_file(
                    side, terms, text_matches_fn=text_matches_fn
                )
                if hits:
                    out["cache_hits"] += 1
                for h in hits or []:
                    out["hits"].append(
                        {
                            "media_path": path,
                            "sidecar_path": h.get("sidecar_path") or side,
                            "file_name": name,
                            "line_number": h.get("line_number"),
                            "snippet": h.get("snippet") or "",
                            "timestamp": h.get("timestamp") or "",
                            "location_label": h.get("location_label") or "Report media",
                            "via": "cache",
                        }
                    )
                if on_progress:
                    try:
                        on_progress(step, work_total, path, "done")
                    except Exception:
                        pass
                continue

            # Nessun sidecar: trascrivi (con timestamp) e salva, poi cerca
            # limit=0 → nessuna nuova trascrizione (solo cache)
            if transcribed_n >= limit:
                out["skipped_limit"] += 1
                if on_progress:
                    try:
                        on_progress(step, work_total, path, "skip")
                    except Exception:
                        pass
                continue
            phase = "transcribe"
            if on_progress:
                try:
                    on_progress(step, work_total, path, "transcribe")
                except Exception:
                    pass
            body = format_full_media_report(
                path,
                include_tech=True,
                include_describe=False,
                include_transcript=True,
                include_timestamps=True,
                should_abort=should_abort,
            )
            if should_abort and should_abort():
                out["aborted"] = True
                break
            if not (body or "").strip():
                out["errors"].append({"path": path, "error": "trascrizione vuota"})
                continue
            txt_path = sidecar_txt_path_for_media(path)
            try:
                with open(txt_path, "w", encoding="utf-8") as f:
                    f.write(body)
                    f.write("\n")
            except Exception as e:
                out["errors"].append({"path": path, "error": f"salvataggio: {e}"})
                continue
            transcribed_n += 1
            out["transcribed"] = transcribed_n
            seen_sidecars.add(os.path.normcase(os.path.normpath(txt_path)))
            hits = search_rtad_txt_file(
                txt_path, terms, text_matches_fn=text_matches_fn
            )
            for h in hits or []:
                out["hits"].append(
                    {
                        "media_path": path,
                        "sidecar_path": h.get("sidecar_path") or txt_path,
                        "file_name": name,
                        "line_number": h.get("line_number"),
                        "snippet": h.get("snippet") or "",
                        "timestamp": h.get("timestamp") or "",
                        "location_label": h.get("location_label") or "Report media",
                        "via": "transcript",
                    }
                )
            if on_progress:
                try:
                    on_progress(step, work_total, path, "done")
                except Exception:
                    pass
        except Exception as e:
            out["errors"].append({"path": path, "error": str(e), "phase": phase})
            if on_progress:
                try:
                    on_progress(step, work_total, path, "done")
                except Exception:
                    pass

    # Orfani: .rtad.txt senza media gemello (o non ancora visti sopra)
    for path in rtad_files:
        if should_abort and should_abort():
            out["aborted"] = True
            break
        step += 1
        side_key = os.path.normcase(os.path.normpath(path))
        if side_key in seen_sidecars:
            continue
        name = os.path.basename(path)
        if on_progress:
            try:
                on_progress(step, work_total, path, "cache")
            except Exception:
                pass
        try:
            hits = search_rtad_txt_file(
                path, terms, text_matches_fn=text_matches_fn
            )
            if hits:
                out["cache_hits"] += 1
            for h in hits or []:
                out["hits"].append(
                    {
                        "media_path": "",
                        "sidecar_path": h.get("sidecar_path") or path,
                        "file_name": name,
                        "line_number": h.get("line_number"),
                        "snippet": h.get("snippet") or "",
                        "timestamp": h.get("timestamp") or "",
                        "location_label": h.get("location_label") or "Report media",
                        "via": "cache",
                    }
                )
            seen_sidecars.add(side_key)
        except Exception as e:
            out["errors"].append({"path": path, "error": str(e), "phase": "cache"})
        if on_progress:
            try:
                on_progress(step, work_total, path, "done")
            except Exception:
                pass
    return out


def _append_batch_translation(
    body: str,
    lang: str,
    key: str,
    *,
    should_abort=None,
    on_translate=None,
) -> str:
    """Traduce la trascrizione del report di cartella, se il modulo c'è."""
    try:
        import rtad_translate
    except ImportError:
        rtad_translate = None
    if rtad_translate is None:
        return (body or "").rstrip() + "\n\nTraduzione non disponibile.\n"

    def _prog(_index, _total, message):
        if on_translate and message:
            try:
                on_translate(message)
            except Exception:
                pass

    result = rtad_translate.translate_text(
        body or "",
        lang or "it",
        key or "",
        should_abort=should_abort,
        on_progress=_prog,
    )
    text = result.get("text") or (body or "")
    status = result.get("status") or ""
    if result.get("skipped") and status and status not in text:
        text = (body or "").rstrip() + "\n\n" + status + "\n"
    if status and on_translate:
        try:
            on_translate(status)
        except Exception:
            pass
    return text


def batch_analyze_folder(
    folder: str,
    *,
    include_tech: bool = True,
    include_describe: bool = True,
    include_transcript: bool = False,
    include_timestamps: bool = False,
    transcript_engine: str = "gemini",
    describe_detail: bool = False,
    describe_timestamps: bool = False,
    save_txt: bool = True,
    recursive: bool = False,
    should_abort=None,
    on_progress=None,
    translate_transcript: bool = False,
    translate_lang: str = "it",
    translate_key: str = "",
    on_translate=None,
) -> dict:
    """Analizza tutti i media di una cartella. Restituisce riepilogo.

    on_progress(i, total, path, ok) opzionale.
    Se save_txt: scrive «stem.rtad.txt» accanto a ogni file (non «nome.ext.rtad.txt»).
    """
    files_all = list_media_files_in_folder(folder, recursive=recursive)
    engine = (transcript_engine or "gemini").strip().lower()
    whisper_note = ""
    files = files_all
    if include_transcript and engine == "whisper":
        try:
            import rtad_whisper
        except ImportError:
            rtad_whisper = None
        if rtad_whisper is not None:
            files, _left = rtad_whisper.cap_folder(files_all)
            if _left:
                whisper_note = rtad_whisper.msg_folder_cap(len(files), len(files_all))
    results = []
    ok_n = 0
    for i, path in enumerate(files, start=1):
        if should_abort and should_abort():
            break
        try:
            body = format_full_media_report(
                path,
                include_tech=include_tech,
                include_describe=include_describe,
                include_transcript=include_transcript,
                include_timestamps=include_timestamps,
                transcript_engine=engine,
                describe_detail=describe_detail,
                describe_timestamps=describe_timestamps,
                should_abort=should_abort,
            )
            if translate_transcript and include_transcript and body:
                body = _append_batch_translation(
                    body,
                    translate_lang,
                    translate_key,
                    should_abort=should_abort,
                    on_translate=on_translate,
                )
            err = ""
            limit_err = ""
            try:
                import rtad_whisper as _wh
            except ImportError:
                _wh = None
            if _wh is not None and body:
                for phrase in (
                    _wh.MSG_TOO_LONG,
                    _wh.MSG_NO_DURATION,
                    _wh.MSG_NEED_FFMPEG,
                    _wh.MSG_NO_BIN,
                    _wh.MSG_NO_MODEL,
                    _wh.MSG_NO_AUDIO,
                    _wh.MSG_EMPTY,
                    _wh.MSG_FAIL,
                ):
                    if phrase in body:
                        limit_err = phrase
                        break
            txt_path = ""
            if save_txt and body:
                txt_path = sidecar_txt_path_for_media(path)
                try:
                    with open(txt_path, "w", encoding="utf-8") as f:
                        f.write(body)
                        f.write("\n")
                except Exception as e:
                    err = f"salvataggio txt: {e}"
                    txt_path = ""
            if limit_err and not err:
                err = limit_err
            # Ok se c'è corpo e (se richiesto) salvataggio riuscito
            ok = bool(body) and not err
            if ok:
                ok_n += 1
            results.append(
                {
                    "path": path,
                    "ok": ok,
                    "error": err,
                    "chars": len(body or ""),
                    "txt_path": txt_path,
                }
            )
        except Exception as e:
            results.append(
                {
                    "path": path,
                    "ok": False,
                    "error": str(e),
                    "chars": 0,
                    "txt_path": "",
                }
            )
            ok = False
        if on_progress:
            try:
                on_progress(i, len(files), path, ok)
            except Exception:
                pass
    return {
        "folder": folder,
        "total": len(files_all),
        "analyzed": len(files),
        "ok": ok_n,
        "results": results,
        "whisper_note": whisper_note,
    }


_WEB_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
# Pagine note: si va subito a yt-dlp, senza scaricare l'HTML.
# Ogni altra pagina, e una playlist .m3u8 o .mpd, arriva comunque a yt-dlp
# se il download diretto non è un file audio o video.
_PAGE_MEDIA_HOSTS = (
    "youtube.com", "youtu.be", "m.youtube.com", "music.youtube.com",
    "vimeo.com",
    "tiktok.com", "vm.tiktok.com",
    "instagram.com",
    "facebook.com", "fb.watch", "fb.com", "m.facebook.com",
    "x.com", "twitter.com", "mobile.twitter.com",
    "linkedin.com",
    "dailymotion.com", "dai.ly",
    "twitch.tv", "clips.twitch.tv",
    "reddit.com", "v.redd.it",
    "raiplay.it",
    "raiplaysound.it",
)


# Servizi il cui flusso è protetto. I cookie non li aprono.
_DRM_SERVICE_HOSTS = (
    "netflix.com",
    "dazn.com",
    "primevideo.com",
    "disneyplus.com",
    "hbomax.com",
    "max.com",
    "paramountplus.com",
    "tv.apple.com",
    "nowtv.it",
    "nowtv.com",
    "skygo.sky.it",
)

# id yt-dlp, etichetta, processo Windows. Si legge solo un browser già aperto.
_BROWSER_PROCS = (
    ("chrome", "Google Chrome", "chrome.exe"),
    ("edge", "Microsoft Edge", "msedge.exe"),
    ("firefox", "Firefox", "firefox.exe"),
    ("brave", "Brave", "brave.exe"),
    ("opera", "Opera", "opera.exe"),
    ("vivaldi", "Vivaldi", "vivaldi.exe"),
)
_BROWSER_IDS = {item[0] for item in _BROWSER_PROCS}

BROWSER_LOGIN_NONE = (
    "Nessun browser aperto su questo PC. Apri il browser, entra nel sito, "
    "poi torna qui. Invio o un clic su «Annulla» chiude questa finestra."
)
BROWSER_LOGIN_PICK = (
    "Frecce o un clic scelgono il browser. Tab arriva su «Autorizza». "
    "Invio o un clic legge i suoi cookie, solo per questo download. "
    "I cookie restano sul tuo PC. "
    "Su Windows la chiave di Edge, Chrome, Brave, Opera e Vivaldi spesso non si decifra, "
    "anche a programma chiuso. "
    "Firefox, se è aperto e sei entrato nel sito, si legge con la finestra aperta. "
    "Un flusso con protezione DRM resta non scaricabile."
)
DRM_CLOSED_MESSAGE = (
    "Contenuto protetto (DRM). Resta non scaricabile. "
    "Netflix, Sky, DAZN, Prime e gli altri con Widevine, PlayReady o FairPlay "
    "restano chiusi. A schermo e a voce."
)
# Stessa frase a schermo e a voce, se la sessione di Firefox non c'è.
COURSE_SESSION_MISSING = (
    "Il corso non ha consegnato il video. "
    "In Firefox la pagina del corso deve essere aperta, poi Autorizza di nuovo."
)
# Più lezioni e nessuna è la scheda aperta: non si scarica la prima in silenzio.
COURSE_MANY_LESSONS = (
    "Il corso ha più lezioni. In Firefox apri la lezione da scaricare, poi Avvia di nuovo."
)
DOWNLOAD_CANCELLED_MESSAGE = "Scaricamento annullato."
CONSENT_REFUSED_MESSAGE = (
    "Consenso non dato. I cookie non si leggono. Il download non parte."
)


def browser_label(browser: str) -> str:
    bid = _safe_browser_id(browser)
    for item_id, label, _exe in _BROWSER_PROCS:
        if item_id == bid:
            return label
    return "il browser"


def browser_locks_cookie_file(browser: str) -> bool:
    """Edge e gli altri Chromium bloccano il file finché il programma è acceso.

    Firefox no: yt-dlp lo legge anche con la finestra aperta.
    """
    return _safe_browser_id(browser) in {
        "chrome",
        "edge",
        "brave",
        "opera",
        "vivaldi",
    }


def browser_process_running(browser: str) -> bool:
    bid = _safe_browser_id(browser)
    for item_id, _label, exe in _BROWSER_PROCS:
        if item_id == bid:
            return exe.lower() in _running_process_names()
    return False


def browser_login_consent(label: str, browser_id: str = "") -> str:
    """Stessa frase a schermo e a voce."""
    name = (label or "browser").strip() or "browser"
    if browser_locks_cookie_file(browser_id):
        return (
            f"Invio o un clic su «Autorizza» prova a leggere i cookie di {name}, "
            "solo per questo download. I cookie restano sul tuo PC. "
            f"Su Windows la chiave di {name} spesso non si decifra, "
            "anche a programma chiuso. "
            "Firefox, se è aperto e sei entrato nel sito, si legge "
            "con la finestra aperta. "
            "Un flusso con protezione DRM resta non scaricabile."
        )
    return (
        f"Invio o un clic su «Autorizza» legge i cookie di {name}, "
        "già aperto su questo PC, solo per questo download. "
        "I cookie restano sul tuo PC. "
        "Un flusso con protezione DRM resta non scaricabile."
    )


def browser_close_sentence(browser: str) -> str:
    """Edge è ancora acceso: stessa frase a schermo e a voce."""
    name = browser_label(browser)
    return (
        f"{name} è ancora in esecuzione. "
        "Esci dal programma e lascialo chiuso, anche dal vassoio. "
        "I cookie restano sul tuo PC. "
        "Poi Invio o un clic su «Scarica». "
        "Invio o un clic su «Annulla» non legge i cookie."
    )


def browser_login_sentence(browsers) -> str:
    rows = list(browsers or [])
    if not rows:
        return BROWSER_LOGIN_NONE
    if len(rows) == 1:
        return browser_login_consent(
            str(rows[0].get("label") or ""),
            str(rows[0].get("id") or ""),
        )
    return BROWSER_LOGIN_PICK


def list_sentence_for_download(name: str, content_kind: str) -> str:
    """Frase dell'elenco. Per l'audio di Rai, anche se il file si chiama .mp4."""
    shown = (name or "file").strip() or "file"
    if (content_kind or "").strip() == "audio":
        return (
            f"È l'audio: {shown}. Il file è in elenco, nel formato consegnato. "
            "Da qui puoi fare altre operazioni."
        )
    return (
        f"Il file è in elenco: {shown}. "
        "Da qui puoi fare altre operazioni."
    )


def _url_host(url: str) -> str:
    host = (urllib.parse.urlparse(url or "").netloc or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if "@" in host:
        host = host.split("@", 1)[-1]
    if ":" in host:
        host = host.split(":", 1)[0]
    return host


def _host_is(url: str, names) -> bool:
    host = _url_host(url)
    return any(host == name or host.endswith("." + name) for name in names)


def is_raiplay_sound_url(url: str) -> bool:
    """Pagina audio RaiPlay Sound, per esempio il GR1."""
    return _host_is(url, ("raiplaysound.it",))


def url_is_drm_service(url: str) -> bool:
    """Netflix, Sky, DAZN, Prime e gli altri flussi protetti: non si scaricano."""
    return _host_is(url, _DRM_SERVICE_HOSTS)


def error_is_drm(text: str) -> bool:
    """Vero se il sito tiene il flusso protetto. «DRM spenta» non conta."""
    low = (text or "").lower()
    if "protezione drm è spenta" in low or "protezione drm e' spenta" in low:
        return False
    if any(mark in low for mark in ("widevine", "playready", "fairplay")):
        return True
    if "contenuto protetto (drm)" in low:
        return True
    if re.search(r"\bdrm\b", low):
        return True
    return False


def error_needs_browser_login(text: str) -> bool:
    """Il sito chiede l'accesso, e non è un flusso DRM."""
    if error_is_drm(text):
        return False
    low = (text or "").lower()
    markers = (
        "sign in",
        "login",
        "log in",
        "private video",
        "confirm your age",
        "age-restricted",
        "age restricted",
        "registered users",
        "members-only",
        "authentication",
        "http error 401",
        "accesso negato",
        "login del browser",
    )
    return any(mark in low for mark in markers)


def error_is_http_forbidden(text: str) -> bool:
    """La playlist risponde Accesso negato anche dopo il login."""
    low = (text or "").lower()
    return (
        "http error 403" in low
        or "http error 401" in low
        or "403: forbidden" in low
        or "access denied" in low
    )


def playlist_refused_message(browser: str = "") -> str:
    """Il login c'è, la playlist no. Stessa frase a schermo e a voce."""
    label = browser_label(browser) if browser else "il browser"
    return (
        f"Il login di {label} non ha aperto questo video. "
        "La playlist risponde Accesso negato, anche con i cookie. "
        "Restano sul tuo PC. Il limite di dimensione non c'entra. "
        "Il sito non consegna il file. "
        "Un flusso con protezione DRM resta non scaricabile."
    )


def error_is_dpapi_cookie_failure(text: str) -> bool:
    """Windows non consegna a yt-dlp la chiave dei cookie di Edge o Chrome."""
    return "dpapi" in (text or "").lower()


def error_is_cookie_read_failure(text: str) -> bool:
    """Il file dei cookie non si copia. Il caso DPAPI è un altro messaggio."""
    low = (text or "").lower()
    if error_is_dpapi_cookie_failure(low):
        return False
    if "cookie" not in low:
        return False
    return any(
        mark in low
        for mark in (
            "could not copy",
            "database is locked",
            "cookie database",
        )
    )


def cookie_unread_message(browser: str = "", still_open=None) -> str:
    """yt-dlp non ha copiato il file dei cookie. Non stampa i valori."""
    label = browser_label(browser)
    if still_open is None:
        still_open = (
            browser_locks_cookie_file(browser) and browser_process_running(browser)
        )
    if browser_locks_cookie_file(browser) and still_open:
        return (
            f"I cookie di {label} non si sono letti. "
            f"{label} tiene il file aperto finché il programma è in esecuzione, "
            "anche se la finestra è stata chiusa e riaperta. "
            "Restano sul tuo PC. Esci da quel browser e lascialo chiuso, "
            "anche dal vassoio. Poi Spazio sulla casella, o un clic, "
            "e di nuovo Invio o un clic su Autorizza."
        )
    if browser_locks_cookie_file(browser):
        return (
            f"I cookie di {label} non si sono letti, anche a browser chiuso. "
            "Restano sul tuo PC. Questo browser protegge il file in un modo "
            "che yt-dlp non apre. Firefox, se è aperto e sei entrato nel sito, "
            "si legge anche con la finestra aperta. "
            "Spazio sulla casella, o un clic, e Invio o un clic su Autorizza."
        )
    return (
        f"I cookie di {label} non si sono letti. Restano sul tuo PC. "
        "Spazio sulla casella, o un clic, "
        "e di nuovo Invio o un clic su Autorizza."
    )


def dpapi_cookie_message(browser: str = "") -> str:
    """La chiave del browser non si decifra. Stessa frase a schermo e a voce."""
    label = browser_label(browser)
    return (
        f"I cookie di {label} non si decifrano. Restano sul tuo PC. "
        "Windows non consegna a yt-dlp la chiave di questo browser, "
        "anche a programma chiuso. Chiuderlo dal Task Manager non basta. "
        "Firefox, se è aperto e sei entrato nel sito, si legge anche "
        "con la finestra aperta. Spazio sulla casella, o un clic, "
        "e Invio o un clic su Autorizza."
    )


def page_download_target(page_url: str, found: dict, browser: str = "") -> tuple:
    """(indirizzo da scaricare, referer della pagina).

    Se la playlist ha risposto Accesso negato e il login è già autorizzato,
    si ritenta quella playlist. La pagina HTML, da sola, yt-dlp non la conosce.
    """
    found = found if isinstance(found, dict) else {}
    page = (page_url or "").strip()
    media = (found.get("media_url") or "").strip()
    if found.get("needs_browser_login") and _safe_browser_id(browser) and media:
        return media, page
    if media and not found.get("needs_browser_login"):
        return media, ""
    return page, ""


def _safe_browser_id(browser: str) -> str:
    bid = (browser or "").strip().lower()
    if bid in _BROWSER_IDS:
        return bid
    return ""


def _running_process_names() -> set:
    names = set()
    try:
        proc = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            timeout=8,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        return names
    for line in (proc.stdout or "").splitlines():
        part = line.split(",")[0].strip().strip('"').lower()
        if part:
            names.add(part)
    return names


def open_browsers() -> list:
    """Browser già aperti su questo PC. Non legge i cookie."""
    running = _running_process_names()
    found = []
    for bid, label, exe in _BROWSER_PROCS:
        if exe.lower() in running:
            found.append({"id": bid, "label": label})
    return found


def ask_browser_login(parent, speak) -> str:
    """Finestra di consenso. Ritorna l'id yt-dlp, oppure vuoto.

    I cookie restano nel browser. RTAD non ne fa una copia sua.
    """
    import wx

    browsers = open_browsers()
    sentence = browser_login_sentence(browsers)
    dlg = wx.Dialog(
        parent,
        title="Login del browser",
        style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
    )
    panel = wx.Panel(dlg)
    vbox = wx.BoxSizer(wx.VERTICAL)
    lbl = wx.StaticText(panel, label=sentence)
    lbl.Wrap(560)
    vbox.Add(lbl, 0, wx.ALL | wx.EXPAND, 12)
    lst = None
    if len(browsers) > 1:
        lst = wx.ListBox(panel, choices=[row["label"] for row in browsers])
        lst.SetSelection(0)
        vbox.Add(lst, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 12)
    buttons = wx.BoxSizer(wx.HORIZONTAL)
    btn_ok = None
    if browsers:
        btn_ok = wx.Button(panel, wx.ID_OK, "&Autorizza")
        btn_ok.SetDefault()
        buttons.Add(btn_ok, 0, wx.RIGHT, 8)
    btn_cancel = wx.Button(panel, wx.ID_CANCEL, "&Annulla")
    if not browsers:
        btn_cancel.SetDefault()
    buttons.Add(btn_cancel, 0)
    vbox.Add(buttons, 0, wx.ALL | wx.ALIGN_RIGHT, 12)
    panel.SetSizer(vbox)
    outer = wx.BoxSizer(wx.VERTICAL)
    outer.Add(panel, 1, wx.EXPAND)
    dlg.SetSizerAndFit(outer)
    dlg.SetInitialSize((640, 300 if len(browsers) > 1 else 240))
    try:
        dlg.CentreOnParent()
    except Exception:
        pass
    try:
        speak(sentence)
    except Exception:
        pass
    if btn_ok is not None:
        btn_ok.SetFocus()
    else:
        btn_cancel.SetFocus()
    try:
        if dlg.ShowModal() != wx.ID_OK or not browsers:
            return ""
        if len(browsers) == 1:
            return browsers[0]["id"]
        sel = lst.GetSelection() if lst is not None else 0
        if sel is None or sel < 0:
            sel = 0
        return browsers[sel]["id"]
    finally:
        dlg.Destroy()


def wait_browser_closed_for_cookies(parent, speak, browser: str) -> bool:
    """Per Edge e gli altri Chromium, il download parte solo a programma chiuso.

    Firefox torna subito vero. «Scarica» ricontrolla i processi.
    """
    if not browser_locks_cookie_file(browser):
        return True
    if not browser_process_running(browser):
        return True
    import wx

    sentence = browser_close_sentence(browser)
    dlg = wx.Dialog(
        parent,
        title="Chiudi il browser",
        style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
    )
    panel = wx.Panel(dlg)
    vbox = wx.BoxSizer(wx.VERTICAL)
    lbl = wx.StaticText(panel, label=sentence)
    lbl.Wrap(560)
    vbox.Add(lbl, 0, wx.ALL | wx.EXPAND, 12)
    buttons = wx.BoxSizer(wx.HORIZONTAL)
    btn_ok = wx.Button(panel, label="&Scarica")
    btn_ok.SetDefault()
    btn_cancel = wx.Button(panel, wx.ID_CANCEL, "&Annulla")
    buttons.Add(btn_ok, 0, wx.RIGHT, 8)
    buttons.Add(btn_cancel, 0)
    vbox.Add(buttons, 0, wx.ALL | wx.ALIGN_RIGHT, 12)
    panel.SetSizer(vbox)
    outer = wx.BoxSizer(wx.VERTICAL)
    outer.Add(panel, 1, wx.EXPAND)
    dlg.SetSizerAndFit(outer)
    dlg.SetInitialSize((640, 280))
    try:
        dlg.CentreOnParent()
    except Exception:
        pass
    btn_ok.SetFocus()
    wx.CallAfter(speak, sentence)

    def _try_download(_event):
        if browser_process_running(browser):
            try:
                speak(sentence)
            except Exception:
                pass
            return
        dlg.EndModal(wx.ID_OK)

    btn_ok.Bind(wx.EVT_BUTTON, _try_download)
    try:
        return dlg.ShowModal() == wx.ID_OK
    finally:
        dlg.Destroy()


def prepare_browser_cookies(parent, speak) -> tuple:
    """(id del browser, messaggio se non si parte).

    Per Edge, Chrome, Brave, Opera e Vivaldi attende che il programma sia chiuso.
    """
    chosen = ask_browser_login(parent, speak)
    if not chosen:
        return "", CONSENT_REFUSED_MESSAGE
    if not wait_browser_closed_for_cookies(parent, speak, chosen):
        return "", browser_close_sentence(chosen)
    return chosen, ""


def is_likely_direct_media_url(url: str) -> bool:
    path = urllib.parse.urlparse(url or "").path.lower()
    return any(path.endswith(ext) for ext in MEDIA_EXTS)


def is_stream_manifest_url(url: str) -> bool:
    """Playlist HLS o DASH: la ricostruisce yt-dlp con ffmpeg."""
    path = urllib.parse.urlparse(url or "").path.lower()
    return path.endswith(".m3u8") or path.endswith(".mpd")


def is_page_media_url(url: str) -> bool:
    host = (urllib.parse.urlparse(url or "").netloc or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return any(host == h or host.endswith("." + h) for h in _PAGE_MEDIA_HOSTS)


_MANIFEST_IN_PAGE_RE = re.compile(
    r"https?://[^\s\"'<>]+?\.(?:m3u8|mpd)(?:\?[^\s\"'<>]*)?",
    re.I,
)
_SKIP_DISCOVERY_HOSTS = (
    "doubleclick.net",
    "googletagmanager.com",
    "google-analytics.com",
    "youtube.com",
    "youtu.be",
    "facebook.com",
    "twitter.com",
    "x.com",
)


def _discovery_host_skipped(url: str) -> bool:
    host = (urllib.parse.urlparse(url or "").netloc or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return any(host == h or host.endswith("." + h) for h in _SKIP_DISCOVERY_HOSTS)


def _http_peek(url: str, limit: int = 2048, timeout: int = 20, referer: str = ""):
    """(codice, content-type, primi byte). Codice 0 se la rete non risponde."""
    headers = {"User-Agent": _WEB_UA, "Accept": "*/*"}
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = resp.headers.get("Content-Type", "") or ""
            return int(resp.status or 200), ctype, resp.read(limit)
    except urllib.error.HTTPError as e:
        try:
            body = e.read(limit)
        except Exception:
            body = b""
        return int(e.code or 0), "", body
    except Exception:
        return 0, "", b""


def _bytes_look_like_manifest(data: bytes, ctype: str) -> bool:
    head = (data or b"").lstrip()[:80].lower()
    ctype_l = (ctype or "").lower()
    if head.startswith(b"#extm3u"):
        return True
    if b"<mpd" in head or b"urn:mpeg:dash" in head:
        return True
    if "mpegurl" in ctype_l or "dash+xml" in ctype_l:
        return True
    if b"ftyp" in (data or b"")[:32]:
        return True
    return False


def _manifest_is_public(url: str, referer: str) -> bool:
    code, ctype, data = _http_peek(url, referer=referer)
    return code == 200 and _bytes_look_like_manifest(data, ctype)


def _source_drm_enabled(source: dict) -> bool:
    drm = source.get("drm") if isinstance(source, dict) else None
    if not isinstance(drm, dict):
        return False
    for block in drm.values():
        if isinstance(block, dict) and block.get("enabled"):
            return True
    return False


def _access_denied_message() -> str:
    return (
        "La playlist di questo video risponde Accesso negato. "
        "La protezione DRM è spenta, e il sito non consegna il file. "
        "Serve il login del browser: i cookie restano sul tuo PC. "
        "Se il sito consegna video e audio separati, ffmpeg li unisce. "
        "Un flusso con protezione DRM resta non scaricabile. "
        "A schermo e a voce."
    )


def _first_public_manifest(text: str, page_url: str):
    seen = set()
    for match in _MANIFEST_IN_PAGE_RE.findall(text or ""):
        media = match.rstrip(".,);")
        if media in seen or _discovery_host_skipped(media):
            continue
        seen.add(media)
        if len(seen) > 3:
            break
        if _manifest_is_public(media, page_url):
            return media
    return ""


def _discover_diva_media(page_url: str, text: str) -> dict:
    """Lettore DIVA: la scheda pubblica indica la playlist. DRM acceso: stop.

    Se la playlist risponde 200, la prende yt-dlp e ffmpeg unisce le tracce.
    Se risponde Accesso negato e il DRM è spento, serve il login del browser.
    """
    videoid = ""
    id_match = re.search(
        r"data-videoid\s*=\s*[\"']([0-9a-fA-F-]{36})[\"']",
        text or "",
        re.I,
    )
    if id_match:
        videoid = id_match.group(1)
    config_url = ""
    config_match = re.search(
        r"configurationfileurl\s*=\s*[\"']?(https?://[^\s\"'<>]+)",
        text or "",
        re.I,
    )
    if config_match:
        config_url = config_match.group(1)
    if not config_url:
        lib_match = re.search(
            r"data-successlibrary\s*=\s*[\"']([^\"']+)[\"']",
            text or "",
            re.I,
        )
        if not lib_match:
            return {}
        lib_url = urllib.parse.urljoin(page_url, lib_match.group(1))
        code, _ctype, body = _http_peek(lib_url, limit=200000, timeout=25)
        if code != 200 or not body:
            return {}
        lib_text = body.decode("utf-8", "replace")
        if not videoid:
            id2 = re.search(
                r"videoid\s*=\s*[\"']?([0-9a-fA-F-]{36})",
                lib_text,
                re.I,
            )
            if id2:
                videoid = id2.group(1)
        config_match = re.search(
            r"configurationfileurl\s*=\s*[\"']?(https?://[^\s\"'<>]+)",
            lib_text,
            re.I,
        )
        if config_match:
            config_url = config_match.group(1)
        direct = _first_public_manifest(lib_text, page_url)
        if direct:
            return {"media_url": direct}
    if not config_url or not videoid:
        return {}
    code, _ctype, body = _http_peek(config_url, limit=400000, timeout=25)
    if code != 200 or not body:
        return {}
    try:
        settings = json.loads(body.decode("utf-8", "replace"))
    except Exception:
        return {}
    video_data = settings.get("videoData") if isinstance(settings, dict) else None
    if not isinstance(video_data, dict):
        return {}
    path = str(video_data.get("videoDataPath") or "")
    if "{v.id}" not in path:
        return {}
    data_url = path.replace("{v.id}", videoid)
    prefer_name = ""
    prefer_type = "HLS"
    priority = video_data.get("videoPlatformsPriority") or {}
    default_list = priority.get("default") if isinstance(priority, dict) else None
    if isinstance(default_list, list) and default_list:
        first = default_list[0] if isinstance(default_list[0], dict) else {}
        prefer_name = str(first.get("sourceName") or "")
        prefer_type = str(first.get("type") or "HLS")
    code, _ctype, body = _http_peek(data_url, limit=400000, timeout=25)
    if code != 200 or not body:
        return {}
    try:
        meta = json.loads(body.decode("utf-8", "replace"))
    except Exception:
        return {}
    sources = meta.get("sources") if isinstance(meta, dict) else None
    if not isinstance(sources, list):
        return {}
    ranked = []
    drm_only = True
    for source in sources:
        if not isinstance(source, dict):
            continue
        if _source_drm_enabled(source):
            continue
        drm_only = False
        uri = str(source.get("uri") or "").strip()
        if not uri.startswith("http"):
            continue
        fmt = str(source.get("format") or "")
        name = str(source.get("name") or "")
        rank = 2
        if prefer_name and name == prefer_name and fmt.upper() == prefer_type.upper():
            rank = 0
        elif fmt.upper() in ("HLS", "MP4", "DASH"):
            rank = 1
        ranked.append((rank, uri))
    if drm_only and sources:
        return {
            "error": (
                "Contenuto protetto (DRM). Resta non scaricabile. "
                "A schermo e a voce."
            )
        }
    ranked.sort(key=lambda item: item[0])
    saw_denied = False
    denied_uri = ""
    seen_uri = set()
    ordered = []
    for rank, uri in ranked:
        if uri in seen_uri:
            continue
        seen_uri.add(uri)
        ordered.append((rank, uri))
    for _rank, uri in ordered[:4]:
        peek_code, ctype, data = _http_peek(uri, referer=page_url)
        if peek_code == 200 and _bytes_look_like_manifest(data, ctype):
            return {"media_url": uri}
        if peek_code in (401, 403):
            saw_denied = True
            if not denied_uri:
                denied_uri = uri
    if saw_denied:
        return {
            "needs_browser_login": True,
            "media_url": denied_uri,
            "error": _access_denied_message(),
        }
    return {}


def _discover_page_media(page_url: str, html_bytes: bytes) -> dict:
    """Playlist pubblica nella pagina, oppure il lettore DIVA.

    Dict con media_url, oppure error, oppure vuoto se non c'è nulla da seguire.
    """
    text = (html_bytes or b"").decode("utf-8", "replace")
    direct = _first_public_manifest(text, page_url)
    if direct:
        return {"media_url": direct}
    if "data-videoid" in text.lower() or "configurationfileurl" in text.lower():
        return _discover_diva_media(page_url, text)
    if "data-successlibrary" in text.lower():
        return _discover_diva_media(page_url, text)
    return {}


def _sniff_media_ext(data: bytes, ctype: str, url: str) -> str:
    ctype_l = (ctype or "").lower()
    path = urllib.parse.urlparse(url or "").path.lower()
    for ext in MEDIA_EXTS:
        if path.endswith(ext):
            return ext
    mime_map = {
        "audio/mpeg": ".mp3",
        "audio/mp3": ".mp3",
        "audio/mp4": ".m4a",
        "audio/x-m4a": ".m4a",
        "audio/aac": ".aac",
        "audio/flac": ".flac",
        "audio/ogg": ".ogg",
        "audio/wav": ".wav",
        "audio/x-wav": ".wav",
        "audio/wave": ".wav",
        "video/mp4": ".mp4",
        "video/webm": ".webm",
        "video/quicktime": ".mov",
        "video/x-msvideo": ".avi",
        "video/x-matroska": ".mkv",
    }
    for key, ext in mime_map.items():
        if key in ctype_l:
            return ext
    if data.startswith(b"ID3") or (
        len(data) > 2 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0
    ):
        return ".mp3"
    if len(data) > 12 and data[4:8] == b"ftyp":
        return ".mp4"
    if data.startswith(b"OggS"):
        return ".ogg"
    if data.startswith(b"RIFF") and b"WAVE" in data[:16]:
        return ".wav"
    if data.startswith(b"\x1aE\xdf\xa3"):
        return ".mkv"
    return ""


def cleanup_temp_media(path: str) -> None:
    """Elimina file temp creati da materialize_media_* (prefisso rtad_media_)."""
    if not path:
        return
    base = os.path.basename(path)
    if not base.startswith("rtad_media_"):
        return
    try:
        if os.path.isfile(path):
            os.remove(path)
    except Exception:
        pass
    for side in (path + ".rtad_src.json",):
        try:
            if os.path.isfile(side):
                os.remove(side)
        except Exception:
            pass
    for ext in (".m4a", ".webm", ".opus", ".mp3", ".aac", ".mp4"):
        cand = path + ".rtad_audio" + ext
        try:
            if os.path.isfile(cand):
                os.remove(cand)
        except Exception:
            pass


def _save_media_temp(data: bytes, ext: str) -> dict:
    out = {"ok": False, "path": "", "error": ""}
    try:
        fd, tmp = tempfile.mkstemp(suffix=ext or ".bin", prefix="rtad_media_")
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        out["ok"] = True
        out["path"] = tmp
        return out
    except Exception as e:
        out["error"] = str(e)
        return out


def ytdlp_available() -> bool:
    """True se yt-dlp è richiamabile dal PATH."""
    try:
        proc = subprocess.run(
            ["yt-dlp", "--version"],
            capture_output=True,
            text=True,
            timeout=8,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return proc.returncode == 0
    except Exception:
        return False


def ytdlp_install_hint() -> str:
    """Breve guida installazione yt-dlp (Windows) per messaggi utente."""
    return (
        "Per scaricare da YouTube, TikTok, Instagram, X, Facebook, LinkedIn, "
        "Vimeo, ecc. serve yt-dlp nel PATH. "
        "Su Windows (PowerShell come amministratore o utente): "
        "winget install yt-dlp.yt-dlp "
        "oppure: pip install -U yt-dlp "
        "Per unire video+audio (Shorts/YouTube moderni) serve anche ffmpeg: "
        "winget install Gyan.FFmpeg "
        "Poi chiudi e riapri RTAD/NVDA. "
        "In alternativa usa un link diretto al file (.mp4/.mp3)."
    )


def _ffmpeg_exe() -> str:
    """Percorso di ffmpeg.exe: PATH, poi i posti in cui lo mette la guida."""
    found = shutil.which("ffmpeg") or ""
    if found and os.path.isfile(found):
        return found
    fixed = [r"C:\ffmpeg\bin\ffmpeg.exe"]
    local = os.environ.get("LOCALAPPDATA") or ""
    if local:
        root = os.path.join(local, "Microsoft", "WinGet", "Packages")
        if os.path.isdir(root):
            try:
                for name in os.listdir(root):
                    if "ffmpeg" not in name.lower():
                        continue
                    base = os.path.join(root, name)
                    for dirpath, _dirs, files in os.walk(base):
                        if "ffmpeg.exe" in files:
                            return os.path.join(dirpath, "ffmpeg.exe")
            except Exception:
                pass
    for path in fixed:
        if os.path.isfile(path):
            return path
    return ""


def _ffmpeg_available() -> bool:
    """True se ffmpeg è nel PATH o in una cartella nota."""
    return bool(_ffmpeg_exe())


def _ffmpeg_merge_hint() -> str:
    """Frase per l'utente: installa ffmpeg, oppure è già presente."""
    if _ffmpeg_exe():
        return (
            " ffmpeg è installato, ma video e audio non sono arrivati insieme. "
            "Riprova, oppure aggiorna yt-dlp."
        )
    return (
        " Serve ffmpeg nel PATH (winget install Gyan.FFmpeg) per unire le tracce, "
        "poi chiudi e riapri RTAD o NVDA."
    )


def _ytdlp_run_env() -> dict:
    """PATH con la cartella di ffmpeg, così yt-dlp lo trova anche da NVDA."""
    env = os.environ.copy()
    ff = _ffmpeg_exe()
    if ff:
        bin_dir = os.path.dirname(ff)
        env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "")
    return env


def _merge_video_audio(video_path: str, audio_path: str) -> str:
    """Unisce le due tracce in un mp4. Vuoto se ffmpeg non ce la fa."""
    ff = _ffmpeg_exe()
    if not ff or not video_path or not audio_path:
        return ""
    if not (os.path.isfile(video_path) and os.path.isfile(audio_path)):
        return ""
    out = os.path.splitext(video_path)[0] + "_mux.mp4"
    cmd = [
        ff, "-y",
        "-i", video_path,
        "-i", audio_path,
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c", "copy",
        "-movflags", "+faststart",
        out,
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        proc = None
    if (
        proc is None
        or proc.returncode != 0
        or not os.path.isfile(out)
        or os.path.getsize(out) <= 0
    ):
        try:
            if os.path.isfile(out):
                os.remove(out)
        except Exception:
            pass
        return ""
    return out


def check_ytdlp_status(outdated_after_days: int = 90) -> dict:
    """Stato yt-dlp: available, version, age_days, outdated, message."""
    out = {
        "available": False,
        "version": "",
        "age_days": None,
        "outdated": False,
        "message": "",
    }
    try:
        proc = subprocess.run(
            ["yt-dlp", "--version"],
            capture_output=True,
            text=True,
            timeout=8,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except FileNotFoundError:
        out["message"] = "yt-dlp non trovato. " + ytdlp_install_hint()
        return out
    except Exception as e:
        out["message"] = f"Impossibile verificare yt-dlp: {e}"
        return out
    if proc.returncode != 0:
        out["message"] = "yt-dlp non risponde correttamente. " + ytdlp_install_hint()
        return out
    ver = (proc.stdout or proc.stderr or "").strip().splitlines()[0].strip()
    # Esempi: 2026.08.19 oppure stable@2026.08.19
    m = re.search(r"(20\d{2})\.(\d{1,2})\.(\d{1,2})", ver)
    out["available"] = True
    out["version"] = ver
    if m:
        try:
            import datetime as _dt
            built = _dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            age = (_dt.date.today() - built).days
            out["age_days"] = age
            if age >= int(outdated_after_days or 90):
                out["outdated"] = True
                out["message"] = (
                    f"yt-dlp {ver}: ha circa {age} giorni "
                    f"(oltre {outdated_after_days}). Consigliato aggiornare."
                )
            else:
                out["message"] = (
                    f"yt-dlp {ver}: ok (circa {age} giorni)."
                )
            return out
        except Exception:
            pass
    out["message"] = f"yt-dlp presente: {ver}."
    return out


def update_ytdlp(timeout: int = 180) -> dict:
    """Esegue «yt-dlp -U». Dict: ok, message, version_before, version_after."""
    before = check_ytdlp_status()
    out = {
        "ok": False,
        "message": "",
        "version_before": before.get("version") or "",
        "version_after": "",
    }
    if not before.get("available"):
        out["message"] = before.get("message") or ytdlp_install_hint()
        return out
    try:
        proc = subprocess.run(
            ["yt-dlp", "-U"],
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception as e:
        out["message"] = f"Aggiornamento non riuscito: {e}"
        return out
    after = check_ytdlp_status()
    out["version_after"] = after.get("version") or ""
    log = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
    if proc.returncode != 0:
        out["message"] = (
            "Aggiornamento yt-dlp non riuscito"
            + (f": {log[:240]}" if log else ".")
        )
        return out
    out["ok"] = True
    if out["version_before"] and out["version_after"] and (
        out["version_before"] != out["version_after"]
    ):
        out["message"] = (
            f"yt-dlp aggiornato: {out['version_before']} → {out['version_after']}."
        )
    else:
        out["message"] = (
            f"yt-dlp già aggiornato ({out['version_after'] or out['version_before']})."
            + (f" {log[:160]}" if log else "")
        )
    return out


def _ytdlp_format_prefer_under_limit() -> str:
    """Il video MP4 più nitido che sta nel tetto, con il suo audio.

    Su YouTube il 4K è quasi sempre WebM. Qui si tiene l'MP4, il più alto
    che il sito offre in quel formato. Senza video si prende l'audio.
    Mai un video muto come prima scelta.

    Su RaiPlay l'audio è mp4/mp4a, non m4a: ba[ext=m4a] da solo lasciava
    solo la traccia audio. L'italiano viene prima dell'audiodescrizione.
    """
    lim = int(MAX_MEDIA_BYTES)
    vlim = max(int(lim * 0.85), lim - 2 * 1024 * 1024)
    return (
        f"bv*[ext=mp4][filesize<={vlim}]+ba[ext=m4a]/"
        f"bv*[ext=mp4][filesize_approx<={vlim}]+ba[ext=m4a]/"
        f"bv*[ext=mp4]+ba[ext=m4a]/"
        f"bv*[ext=mp4][filesize<={vlim}]+ba[language^=it]/"
        f"bv*[ext=mp4][filesize_approx<={vlim}]+ba[language^=it]/"
        f"bv*[ext=mp4]+ba[language^=it]/"
        f"bv*[ext=mp4][filesize<={vlim}]+ba[language!^=des]/"
        f"bv*[ext=mp4][filesize_approx<={vlim}]+ba[language!^=des]/"
        f"bv*[ext=mp4]+ba[language!^=des]/"
        f"bv*[ext=mp4]+ba/"
        f"b[ext=mp4][filesize<={lim}]/"
        f"b[ext=mp4]/"
        f"bv*[filesize_approx<={vlim}]+ba[language^=it]/"
        f"bv*+ba[language^=it]/"
        f"bv*+ba/"
        f"b[filesize<={lim}]/"
        f"b/"
        f"bestaudio[language^=it]/"
        f"bestaudio[ext=m4a]/"
        f"bestaudio"
    )


def _mp4_track_sniff(path: str) -> str:
    """'audio' | 'video' | 'muxed' | '' anche se il moov non si legge.

    Un mp4 di solo audio, senza moov parsato, finiva classificato come video
    muto e il download veniva rifiutato.
    """
    blobs = []
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as handle:
            blobs.append(handle.read(1024 * 1024))
            if size > 1024 * 1024:
                handle.seek(max(0, size - 1024 * 1024))
                blobs.append(handle.read(1024 * 1024))
    except Exception:
        return ""
    data = b"".join(blobs)
    has_v = b"vide" in data
    has_a = b"soun" in data or b"mp4a" in data
    if has_v and has_a:
        return "muxed"
    if has_a and not has_v:
        return "audio"
    if has_v:
        return "video"
    return ""


def _media_role_hint(path: str) -> str:
    """'audio' | 'video' | 'muxed' | '' da container/estensione."""
    ext = os.path.splitext(path)[1].lower()
    if ext in AUDIO_EXTS:
        return "audio"
    if ext in (".mp4", ".m4v", ".mov", ".3gp"):
        tech = _mp4_tech(path)
        ha = bool(tech.get("has_audio"))
        hv = bool(tech.get("has_video") or tech.get("frame_width"))
        if not ha and not hv:
            sniff = _mp4_track_sniff(path)
            if sniff == "muxed":
                ha, hv = True, True
            elif sniff == "audio":
                ha = True
            elif sniff == "video":
                hv = True
        if ha and hv:
            return "muxed"
        if ha and not hv:
            return "audio"
        if hv:
            return "video"
        return ""
    if ext in (".webm", ".mkv"):
        tech = _webm_tech(path)
        if tech.get("audio_codec") and not tech.get("frame_width"):
            return "audio"
        if tech.get("frame_width") or tech.get("duration_sec"):
            # WebM video-only tipico DASH
            if tech.get("audio_codec"):
                return "muxed"
            return "video"
    if ext in VIDEO_EXTS:
        return "video"
    return ""


def file_is_audio_only(path: str) -> bool:
    """True se nel file c'è l'audio e non una traccia video.

    RaiPlay Sound consegna spesso un .mp4 che dentro ha solo l'audio.
    """
    if not path or not os.path.isfile(path):
        return False
    role = _media_role_hint(path)
    if role == "audio":
        return True
    if role == "muxed":
        return False
    ext = os.path.splitext(path)[1].lower()
    if ext in (".mp4", ".m4v", ".mov", ".3gp"):
        tech = _mp4_tech(path)
        if (
            tech.get("has_audio")
            and not tech.get("has_video")
            and not int(tech.get("frame_width") or 0)
        ):
            return True
        if _mp4_track_sniff(path) == "audio":
            return True
    probe = _ffprobe_tech(path)
    if (
        probe.get("has_audio")
        and not probe.get("has_video")
        and not int(probe.get("frame_width") or 0)
    ):
        return True
    return False


def _accept_as_audio(path: str, page_url: str = "") -> bool:
    """Tiene il file audio anche se il nome finisce in .mp4."""
    if file_is_audio_only(path):
        return True
    if not is_raiplay_sound_url(page_url):
        return False
    role = _media_role_hint(path)
    if role == "muxed":
        return False
    if role == "video":
        ext = os.path.splitext(path)[1].lower()
        if ext in (".mp4", ".m4v", ".mov", ".3gp"):
            tech = _mp4_tech(path)
            if tech.get("has_video") or int(tech.get("frame_width") or 0):
                return False
        return True
    return True


def _youtube_id_from_url(url: str) -> str:
    """Estrae l'id video da URL YouTube/Shorts (vuoto se non riconosciuto)."""
    try:
        p = urllib.parse.urlparse(url or "")
        host = (p.netloc or "").lower()
        path_u = p.path or ""
        if "youtu.be" in host:
            return (path_u.strip("/").split("/") or [""])[0]
        if "youtube.com" in host or "youtube-nocookie.com" in host:
            if "/shorts/" in path_u:
                return path_u.split("/shorts/")[-1].split("/")[0].split("?")[0]
            qs = urllib.parse.parse_qs(p.query or "")
            vids = qs.get("v") or []
            if vids:
                return (vids[0] or "").strip()
            if "/embed/" in path_u:
                return path_u.split("/embed/")[-1].split("/")[0]
            if "/live/" in path_u:
                return path_u.split("/live/")[-1].split("/")[0]
    except Exception:
        pass
    return ""


_YTDLP_FRAG_RE = re.compile(r"\.f\d+\.", re.IGNORECASE)


def _pick_ytdlp_outputs(tmpdir: str, page_url: str = "") -> dict:
    """Sceglie muxato, oppure coppia video+audio (senza ffmpeg).

    Un .mp4 di solo audio, come RaiPlay Sound, resta il file audio.
    Returns: {ok, path, audio_path, content_kind, error}
    """
    out = {
        "ok": False,
        "path": "",
        "audio_path": "",
        "content_kind": "",
        "error": "",
    }
    media = []
    partials = False
    try:
        for name in os.listdir(tmpdir):
            p = os.path.join(tmpdir, name)
            if not os.path.isfile(p):
                continue
            low = name.lower()
            if low.endswith(".part") or low.endswith(".ytdl"):
                partials = True
                continue
            if low.endswith(".json") or low.endswith(".txt"):
                continue
            if is_media_path(p):
                media.append(p)
    except Exception as e:
        out["error"] = f"Lettura cartella download: {e}"
        return out
    if not media:
        if partials:
            out["error"] = (
                f"Download interrotto: nessun formato entro "
                f"{_format_size(MAX_MEDIA_BYTES)}."
            )
        else:
            out["error"] = "yt-dlp non ha prodotto un file media utilizzabile."
        return out

    # 1) File già completi (nome senza .fXXX.)
    complete = [p for p in media if not _YTDLP_FRAG_RE.search(os.path.basename(p))]
    if complete:
        best = max(complete, key=lambda p: os.path.getsize(p))
        role = _media_role_hint(best)
        if _accept_as_audio(best, page_url):
            out["ok"] = True
            out["path"] = best
            out["content_kind"] = "audio"
            return out
        if role == "video" and not media_companion_audio_path(best):
            # Un solo «completo» ma muto: cerca audio tra i frammenti
            audios = [p for p in media if _media_role_hint(p) == "audio"]
            if audios:
                if is_raiplay_sound_url(page_url):
                    out["ok"] = True
                    out["path"] = max(audios, key=lambda p: os.path.getsize(p))
                    out["content_kind"] = "audio"
                    return out
                out["ok"] = True
                out["path"] = best
                out["audio_path"] = max(audios, key=lambda p: os.path.getsize(p))
                out["content_kind"] = "video"
                return out
            out["error"] = (
                "Scaricato solo video senza audio."
                + _ffmpeg_merge_hint()
                + " Senza la traccia audio la trascrizione sarebbe inventata."
            )
            return out
        out["ok"] = True
        out["path"] = best
        out["content_kind"] = "audio" if role == "audio" else "video"
        return out

    # 2) Frammenti .fXXX.: abbina video + audio (niente merge)
    videos = []
    audios = []
    muxed_frags = []
    for p in media:
        role = _media_role_hint(p)
        if role == "muxed":
            muxed_frags.append(p)
        elif role == "audio":
            audios.append(p)
        elif role == "video":
            videos.append(p)
    if muxed_frags:
        best = max(muxed_frags, key=lambda p: os.path.getsize(p))
        if _accept_as_audio(best, page_url):
            out["ok"] = True
            out["path"] = best
            out["content_kind"] = "audio"
            return out
        out["ok"] = True
        out["path"] = best
        out["content_kind"] = "video"
        return out
    if is_raiplay_sound_url(page_url) and audios:
        out["ok"] = True
        out["path"] = max(audios, key=lambda p: os.path.getsize(p))
        out["content_kind"] = "audio"
        return out
    if videos and audios:
        v = max(videos, key=lambda p: os.path.getsize(p))
        a = max(audios, key=lambda p: os.path.getsize(p))
        try:
            if os.path.getsize(v) + os.path.getsize(a) > MAX_MEDIA_BYTES:
                out["error"] = (
                    f"Video+audio scaricati oltre il limite "
                    f"({_format_size(MAX_MEDIA_BYTES)})."
                )
                return out
        except Exception:
            pass
        out["ok"] = True
        out["path"] = v
        out["audio_path"] = a
        out["content_kind"] = "video"
        return out
    if audios and not videos:
        out["ok"] = True
        out["path"] = max(audios, key=lambda p: os.path.getsize(p))
        out["content_kind"] = "audio"
        return out
    out["error"] = (
        "Download incompleto: video e audio separati."
        + _ffmpeg_merge_hint()
    )
    return out


def _write_media_source_sidecar(media_path: str, meta: dict) -> None:
    """Accanto al temp: JSON con URL/titolo/id per la scheda tecnica."""
    if not media_path or not meta:
        return
    side = media_path + ".rtad_src.json"
    try:
        with open(side, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=0)
    except Exception:
        pass


def read_media_source_meta(media_path: str) -> dict:
    """Legge sidecar sorgente URL (se presente)."""
    if not media_path:
        return {}
    side = media_path + ".rtad_src.json"
    try:
        with open(side, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _redact_download_text(text: str) -> str:
    """Toglie indirizzi con query e intestazioni Cookie dai messaggi."""
    raw = text or ""
    raw = re.sub(r"(?i)(cookie\s*:\s*)\S+", r"\1…", raw)
    raw = re.sub(
        r"https?://[^\s\"']+",
        lambda match: match.group(0).split("?", 1)[0],
        raw,
    )
    raw = re.sub(
        r"(?i)(oauth2_token_id|phpsessid|pathsig|token)=([^\s&]+)",
        r"\1=…",
        raw,
    )
    return raw


def _ytdlp_argv(
    url: str,
    out_tmpl: str,
    meta_txt: str,
    browser: str = "",
    referer: str = "",
    cookie_file: str = "",
) -> list:
    """Argomenti di yt-dlp. I cookie, se il consenso c'è, li legge il browser.

    Per un corso già aperto in Firefox si passa un file temporaneo, unito
    ai cookie della sessione, e si cancella a download finito.
    I valori non entrano nei messaggi. Su RaiPlay Sound non si rimuxa:
    resta il formato consegnato, anche se il nome finisce in .mp4.
    """
    sound = is_raiplay_sound_url(url)
    cmd = [
        "yt-dlp",
        "--no-playlist",
        "--no-cache-dir",
        "--force-overwrites",
        "--extractor-args",
        "youtube:lang=it",
    ]
    ff = _ffmpeg_exe()
    if ff:
        cmd.extend(["--ffmpeg-location", ff])
    cookie_path = (cookie_file or "").strip()
    if cookie_path and os.path.isfile(cookie_path):
        cmd.extend(["--cookies", cookie_path])
    else:
        bid = _safe_browser_id(browser)
        if bid:
            cmd.extend(["--cookies-from-browser", bid])
    ref = (referer or "").strip()
    if ref.startswith("http://") or ref.startswith("https://"):
        cmd.extend(["--referer", ref])
    if not sound:
        cmd.extend(["--merge-output-format", "mp4"])
    fmt = "bestaudio/best" if sound else _ytdlp_format_prefer_under_limit()
    cmd.extend([
        "-f",
        fmt,
        "--max-filesize",
        str(MAX_MEDIA_BYTES),
        "-o",
        out_tmpl,
        "--print-to-file",
        "%(id)s\t%(title)s\t%(webpage_url)s",
        meta_txt,
        "--",
        url,
    ])
    return cmd


def _remove_download_tree(tmpdir: str) -> None:
    """Cancella solo la cartella temp di questo scarico."""
    if not tmpdir:
        return
    try:
        folder = os.path.abspath(tmpdir)
    except Exception:
        return
    base = os.path.basename(folder)
    if not base.startswith("rtad_media_dl_"):
        return
    root = os.path.abspath(tempfile.gettempdir())
    if os.path.normcase(folder) == os.path.normcase(root):
        return
    if not os.path.normcase(folder).startswith(os.path.normcase(root)):
        return
    shutil.rmtree(folder, ignore_errors=True)


def _kill_process_tree(proc) -> None:
    """Ferma yt-dlp e i figli (ffmpeg). Non tocca altri programmi."""
    if proc is None or proc.poll() is not None:
        return
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                capture_output=True,
                text=True,
                timeout=15,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception:
            pass
    try:
        if proc.poll() is None:
            proc.kill()
    except Exception:
        pass
    try:
        proc.wait(timeout=8)
    except Exception:
        pass


def _run_ytdlp_cancellable(cmd, timeout, should_abort):
    """(codice, testo, annullato). annullato: il processo è stato fermato."""
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=_ytdlp_run_env(),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except FileNotFoundError:
        return None, "not-found", False
    except Exception as exc:
        return None, str(exc), False
    out_parts = []
    err_parts = []

    def _drain(pipe, bucket):
        try:
            while True:
                line = pipe.readline()
                if not line:
                    break
                bucket.append(line)
        except Exception:
            pass

    threading.Thread(target=_drain, args=(proc.stdout, out_parts), daemon=True).start()
    threading.Thread(target=_drain, args=(proc.stderr, err_parts), daemon=True).start()
    deadline = time.time() + max(1, int(timeout or 90))
    cancelled = False
    timed_out = False
    while proc.poll() is None:
        if _download_abort(should_abort):
            cancelled = True
            _kill_process_tree(proc)
            break
        if time.time() >= deadline:
            timed_out = True
            _kill_process_tree(proc)
            break
        time.sleep(0.25)
    try:
        proc.wait(timeout=5)
    except Exception:
        pass
    text = "".join(err_parts) + "".join(out_parts)
    if cancelled:
        return proc.returncode, text, True
    if timed_out:
        return proc.returncode, "timeout", False
    return proc.returncode, text, False


def _read_response_limited(resp, limit: int, should_abort):
    """(bytes, annullato). Si ferma prima di scrivere un file temp."""
    chunks = []
    total = 0
    while total <= limit:
        if _download_abort(should_abort):
            return b"", True
        try:
            part = resp.read(256 * 1024)
        except Exception:
            part = b""
        if not part:
            break
        chunks.append(part)
        total += len(part)
    return b"".join(chunks), False


def _materialize_via_ytdlp(
    url: str,
    timeout: int = 180,
    on_progress=None,
    browser: str = "",
    referer: str = "",
    cookie_file: str = "",
    page_url: str = "",
    title_hint: str = "",
    should_abort=None,
) -> dict:
    """Se yt-dlp è nel PATH, scarica il media migliore entro MAX_MEDIA_BYTES."""
    sheet = (page_url or "").strip()
    if not (sheet.startswith("http://") or sheet.startswith("https://")):
        sheet = ""
    out = {
        "ok": False,
        "path": "",
        "error": "",
        "url": sheet or url,
        "via": "yt-dlp",
        "source_id": "",
        "source_title": (title_hint or "").strip(),
        "source_webpage": sheet,
        "needs_browser_login": False,
    }
    if url_is_drm_service(url):
        out["error"] = DRM_CLOSED_MESSAGE
        return out
    browser = _safe_browser_id(browser)
    _emit_progress(on_progress, 5, "Download da pagina (yt-dlp)…")
    try:
        tmpdir = tempfile.mkdtemp(prefix="rtad_media_dl_")
    except Exception as e:
        out["error"] = f"Cartella temporanea: {e}"
        return out
    out_tmpl = os.path.join(tmpdir, "rtad_media_%(id)s.%(ext)s")
    meta_txt = os.path.join(tmpdir, "rtad_meta.txt")
    expect_id = _youtube_id_from_url(url)
    cmd = _ytdlp_argv(
        url,
        out_tmpl,
        meta_txt,
        browser,
        referer=referer,
        cookie_file=cookie_file,
    )
    if _download_abort(should_abort):
        _remove_download_tree(tmpdir)
        return _cancelled_result(sheet or url)
    proc_code, err, cancelled = _run_ytdlp_cancellable(cmd, timeout, should_abort)
    if cancelled:
        _remove_download_tree(tmpdir)
        return _cancelled_result(sheet or url)
    if proc_code is None and err == "not-found":
        _remove_download_tree(tmpdir)
        out["error"] = (
            "URL di pagina social/video: yt-dlp non trovato. "
            + ytdlp_install_hint()
        )
        return out
    if proc_code is None and err == "timeout":
        _remove_download_tree(tmpdir)
        out["error"] = "Download yt-dlp scaduto (timeout)."
        return out
    if proc_code is None:
        _remove_download_tree(tmpdir)
        out["error"] = _redact_download_text(f"yt-dlp: {err}")
        return out
    err = (err or "").strip()
    low = err.lower()
    try:
        if os.path.isfile(meta_txt):
            line = open(meta_txt, encoding="utf-8", errors="replace").read().strip()
            parts = line.split("\t")
            if parts:
                out["source_id"] = (parts[0] or "").strip()
            if len(parts) > 1:
                out["source_title"] = (parts[1] or "").strip()
            if len(parts) > 2:
                out["source_webpage"] = (parts[2] or "").strip()
    except Exception:
        pass
    if sheet:
        out["url"] = sheet
        out["source_webpage"] = sheet
    if (title_hint or "").strip():
        out["source_title"] = title_hint.strip()
    page = (out.get("source_webpage") or url or "").strip()
    try:
        host = urllib.parse.urlparse(page).netloc.lower().split(":")[0]
    except Exception:
        host = ""
    if host.startswith("www."):
        host = host[4:]
    title_now = (out.get("source_title") or "").strip()
    cut = title_now.endswith("...") or title_now.endswith("…")
    social = host in {
        "x.com", "twitter.com", "mobile.x.com", "mobile.twitter.com",
    }
    if page and (social or cut):
        try:
            import rtad_ocr
            longer = ""
            if social:
                longer = rtad_ocr.fetch_page_post_text(page) or ""
            if not longer and cut:
                html_text = rtad_ocr._fetch_html(page)
                longer = (
                    rtad_ocr.page_title_from_html(html_text)
                    or rtad_ocr.post_text_from_html(html_text)
                    or ""
                )
            chosen = rtad_ocr.prefer_longer_title(longer, title_now)
            if chosen:
                out["source_title"] = chosen
        except Exception:
            pass
    if _download_abort(should_abort):
        _remove_download_tree(tmpdir)
        return _cancelled_result(sheet or url)
    # Anche se il merge ffmpeg fallisce, spesso restano video+audio usabili.
    picked = _pick_ytdlp_outputs(tmpdir, page_url=url)
    if not picked.get("ok"):
        if proc_code != 0:
            if "max-filesize" in low or "larger than max-filesize" in low:
                tip = (
                    f" Il file supera il limite attuale "
                    f"({_format_size(MAX_MEDIA_BYTES)}). "
                    "Prova un video più corto oppure scaricalo a mano "
                    "e aprilo come file locale (scheda tecnica resta disponibile)."
                )
            elif error_is_drm(err):
                tip = " " + DRM_CLOSED_MESSAGE
                out["needs_browser_login"] = False
            elif error_is_dpapi_cookie_failure(err):
                out["error"] = dpapi_cookie_message(browser)
                return out
            elif browser and error_is_http_forbidden(err):
                out["error"] = playlist_refused_message(browser)
                return out
            elif error_is_cookie_read_failure(err):
                out["error"] = cookie_unread_message(browser)
                return out
            elif error_needs_browser_login(err) and not browser:
                out["needs_browser_login"] = True
                tip = (
                    " Serve il login del browser. I cookie restano sul tuo PC. "
                    "Un flusso con protezione DRM resta non scaricabile."
                )
            elif error_needs_browser_login(err):
                tip = (
                    " Il login del browser non è bastato. "
                    "I cookie restano sul tuo PC. "
                    "Un flusso con protezione DRM resta non scaricabile."
                )
            elif "unsupported url" in low:
                tip = (
                    " Questo sito non è fra quelli che yt-dlp conosce "
                    "e la pagina non consegna un file. "
                    "Quando il sito consegna video e audio separati, "
                    "RTAD li unisce con ffmpeg. "
                    "Un contenuto che il sito rifiuta resta non scaricabile."
                )
            elif "ffmpeg" in low:
                tip = _ffmpeg_merge_hint()
            else:
                tip = (
                    f" Limite attuale download/analisi: max "
                    f"{_format_size(MAX_MEDIA_BYTES)} / "
                    f"{_format_duration(MAX_MEDIA_DURATION_SEC)}."
                )
            brief = _redact_download_text(err[:180].replace("\n", " ")) if err else ""
            out["error"] = (
                "Download da pagina non riuscito"
                + (f" ({brief})" if brief else ".")
                + tip
            )
        else:
            out["error"] = (
                picked.get("error")
                or "yt-dlp non ha prodotto un file media utilizzabile."
            )
        return out
    src = picked["path"]
    audio_src = (picked.get("audio_path") or "").strip()
    if audio_src:
        merged = _merge_video_audio(src, audio_src)
        if merged:
            src = merged
            audio_src = ""
    got_id = (out.get("source_id") or "").strip()
    if expect_id and got_id and expect_id != got_id:
        out["error"] = (
            f"L'URL chiedeva il video «{expect_id}» ma yt-dlp ha restituito "
            f"«{got_id}». Riprova o aggiorna yt-dlp."
        )
        return out
    try:
        size = os.path.getsize(src)
    except Exception:
        size = 0
    audio_size = 0
    if audio_src:
        try:
            audio_size = os.path.getsize(audio_src)
        except Exception:
            audio_size = 0
    if size <= 0 or size > MAX_MEDIA_BYTES:
        out["error"] = (
            f"File scaricato fuori limiti "
            f"(max {_format_size(MAX_MEDIA_BYTES)})."
        )
        return out
    if audio_size and size + audio_size > MAX_MEDIA_BYTES:
        out["error"] = (
            f"Video+audio oltre il limite "
            f"(max {_format_size(MAX_MEDIA_BYTES)})."
        )
        return out
    ext = os.path.splitext(src)[1].lower() or ".mp4"
    if _download_abort(should_abort):
        _remove_download_tree(tmpdir)
        return _cancelled_result(sheet or url)
    try:
        with open(src, "rb") as f:
            data = f.read()
    except Exception as e:
        out["error"] = str(e)
        return out
    saved = _save_media_temp(data, ext)
    saved_audio_path = ""
    if saved.get("ok") and audio_src and audio_size > 0:
        aext = os.path.splitext(audio_src)[1].lower() or ".m4a"
        try:
            with open(audio_src, "rb") as af:
                adata = af.read()
            dest_a = saved["path"] + ".rtad_audio" + aext
            with open(dest_a, "wb") as af:
                af.write(adata)
            saved_audio_path = dest_a
        except Exception:
            saved_audio_path = ""
    try:
        for name in os.listdir(tmpdir):
            try:
                os.remove(os.path.join(tmpdir, name))
            except Exception:
                pass
        os.rmdir(tmpdir)
    except Exception:
        pass
    if not saved.get("ok"):
        out["error"] = saved.get("error") or "Salvataggio non riuscito."
        return out
    out["ok"] = True
    out["path"] = saved["path"]
    _write_media_source_sidecar(
        saved["path"],
        {
            "url": out.get("url") or url,
            "id": out.get("source_id") or expect_id,
            "title": out.get("source_title") or "",
            "webpage_url": out.get("source_webpage") or out.get("url") or url,
            "via": "yt-dlp",
            "audio_path": saved_audio_path,
            "ffmpeg": _ffmpeg_available(),
            "content_kind": (
                "audio"
                if _accept_as_audio(saved["path"], url)
                else ((picked.get("content_kind") or "").strip() or "video")
            ),
        },
    )
    _emit_progress(on_progress, 28, "Download completato.")
    return out


def _url_looks_like_course(url: str) -> bool:
    """Pagina di un corso: l'indirizzo non è il file video."""
    parsed = urllib.parse.urlparse(url or "")
    path = (parsed.path or "").lower()
    query = (parsed.query or "").lower()
    if "courseid=" in query or "lessonid=" in query:
        return True
    return "elearning" in path


def _cookie_host_applies(cookie_host: str, page_host: str) -> bool:
    """Il cookie vale per questo host. Un suffisso pubblico da solo no."""
    raw = (cookie_host or "").strip().lower()
    page = (page_host or "").strip().lower()
    if not raw or not page:
        return False
    if raw.startswith("."):
        domain = raw[1:]
        if "." not in domain:
            return False
        return page == domain or page.endswith("." + domain)
    return raw == page


def _same_site_family(cookie_host: str, page_host: str) -> bool:
    """Stesso sito del corso, per esempio il lettore su un altro sottodominio."""
    def parent(host):
        parts = (host or "").lower().lstrip(".").split(".")
        if len(parts) >= 2:
            return ".".join(parts[-2:])
        return ""

    left = parent(cookie_host)
    right = parent(page_host)
    return bool(left) and left == right


def _read_shared_bytes(path: str) -> bytes:
    """Legge un file anche se il browser lo tiene aperto. Non lo stampa."""
    if not path or not os.path.isfile(path):
        return b""
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except Exception:
        pass
    if os.name != "nt":
        return b""
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateFileW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        ]
        kernel32.CreateFileW.restype = wintypes.HANDLE
        kernel32.ReadFile.argtypes = [
            wintypes.HANDLE,
            wintypes.LPVOID,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
            wintypes.LPVOID,
        ]
        kernel32.ReadFile.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        handle = kernel32.CreateFileW(
            str(path),
            0x80000000,
            0x1 | 0x2 | 0x4,
            None,
            3,
            0,
            None,
        )
        if not handle or handle == wintypes.HANDLE(-1).value:
            return b""
        try:
            chunks = []
            buf = ctypes.create_string_buffer(256 * 1024)
            nread = wintypes.DWORD(0)
            while kernel32.ReadFile(handle, buf, len(buf), ctypes.byref(nread), None):
                if not nread.value:
                    break
                chunks.append(buf.raw[: nread.value])
            return b"".join(chunks)
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return b""


def _write_temp_bytes(data: bytes, suffix: str) -> str:
    if not data:
        return ""
    fd, tmp = tempfile.mkstemp(prefix="rtad_ck_", suffix=suffix)
    os.close(fd)
    try:
        with open(tmp, "wb") as handle:
            handle.write(data)
        return tmp
    except Exception:
        try:
            os.remove(tmp)
        except Exception:
            pass
        return ""


def _lz4_block_decompress(data: bytes) -> bytes:
    """Blocco LZ4, senza pacchetti esterni. File illeggibile: bytes vuoti."""
    if not data:
        return b""
    out = bytearray()
    index = 0
    size = len(data)
    try:
        while index < size:
            token = data[index]
            index += 1
            lit_len = token >> 4
            if lit_len == 15:
                while index < size:
                    extra = data[index]
                    index += 1
                    lit_len += extra
                    if extra != 255:
                        break
            if lit_len:
                if index + lit_len > size:
                    return b""
                out += data[index:index + lit_len]
                index += lit_len
            if index >= size:
                break
            if index + 2 > size:
                return b""
            offset = data[index] | (data[index + 1] << 8)
            index += 2
            if offset <= 0 or offset > len(out):
                return b""
            match_len = (token & 0x0F) + 4
            if (token & 0x0F) == 15:
                while index < size:
                    extra = data[index]
                    index += 1
                    match_len += extra
                    if extra != 255:
                        break
            start = len(out) - offset
            for _ in range(match_len):
                out.append(out[start])
                start += 1
    except Exception:
        return b""
    return bytes(out)


def _firefox_profile_dirs() -> list:
    roots = []
    appdata = os.environ.get("APPDATA") or ""
    if appdata:
        roots.append(os.path.join(appdata, "Mozilla", "Firefox", "Profiles"))
    found = []
    for root in roots:
        if not os.path.isdir(root):
            continue
        try:
            names = os.listdir(root)
        except Exception:
            continue
        for name in names:
            path = os.path.join(root, name)
            if os.path.isdir(path):
                found.append(path)
    return found


def _session_cookie_items(obj) -> list:
    """Solo gli elenchi «cookies». Non legge moduli, password o campi dei form."""
    rows = []
    if not isinstance(obj, dict):
        return rows

    def take(bucket):
        if not isinstance(bucket, list):
            return
        for item in bucket:
            if not isinstance(item, dict):
                continue
            if item.get("name") and item.get("host") and "value" in item:
                rows.append(item)

    for window in obj.get("windows") or []:
        if isinstance(window, dict):
            take(window.get("cookies"))
    take(obj.get("cookies"))
    return rows


def _normalize_cookie_row(item: dict, from_sqlite: bool = False) -> dict:
    host = str(item.get("host") or "").strip()
    name = str(item.get("name") or "").strip()
    if "value" not in item or item.get("value") is None:
        return {}
    value = str(item.get("value"))
    if not host or not name or not value:
        return {}
    if any(ch in name or ch in value or ch in host for ch in "\r\n\t"):
        return {}
    if from_sqlite:
        secure = bool(item.get("secure"))
        httponly = bool(item.get("httponly"))
    else:
        secure = bool(item.get("secure"))
        scheme = item.get("schemeMap")
        if scheme in (2, 3):
            secure = True
        httponly = bool(item.get("httponly") or item.get("httpOnly"))
    try:
        expiry = int(item.get("expiry") or 0)
    except Exception:
        expiry = 0
    if expiry > 10**14:
        expiry //= 1_000_000
    elif expiry > 10**11:
        expiry //= 1000
    return {
        "host": host,
        "name": name,
        "value": value,
        "path": str(item.get("path") or "/") or "/",
        "secure": secure,
        "httponly": httponly,
        "expiry": expiry if expiry > 0 else 0,
    }


def _read_firefox_session_object(path: str):
    """Copia il file (Firefox lo tiene aperto) e legge solo il JSON della sessione."""
    blob = _read_shared_bytes(path)
    if not blob.startswith(b"mozLz40\x00"):
        return None
    tmp = _write_temp_bytes(blob, ".jsonlz4")
    if not tmp:
        return None
    try:
        with open(tmp, "rb") as handle:
            copied = handle.read()
    except Exception:
        copied = b""
    finally:
        try:
            os.remove(tmp)
        except Exception:
            pass
    raw = copied[8:] if copied.startswith(b"mozLz40\x00") else b""
    if len(raw) < 4:
        return None
    # Dopo la magia c'è la dimensione, poi il blocco LZ4.
    text = _lz4_block_decompress(raw[4:])
    if not text.startswith(b"{") and not text.startswith(b"["):
        text = _lz4_block_decompress(raw)
    if not text.startswith(b"{") and not text.startswith(b"["):
        try:
            import lz4.block

            text = lz4.block.decompress(raw)
        except Exception:
            text = b""
    if not text:
        return None
    try:
        return json.loads(text.decode("utf-8", "replace"))
    except Exception:
        return None


def _firefox_sqlite_cookies(profile: str, page_host: str) -> list:
    src = os.path.join(profile, "cookies.sqlite")
    blob = _read_shared_bytes(src)
    tmp = _write_temp_bytes(blob, ".sqlite")
    if not tmp:
        return []
    rows = []
    con = None
    try:
        import sqlite3

        con = sqlite3.connect(tmp)
        found = con.execute(
            "SELECT host, name, value, path, expiry, isSecure, isHttpOnly "
            "FROM moz_cookies"
        ).fetchall()
    except Exception:
        found = []
    finally:
        try:
            if con is not None:
                con.close()
        except Exception:
            pass
        try:
            os.remove(tmp)
        except Exception:
            pass
    for host, name, value, path, expiry, secure, httponly in found:
        if not _cookie_host_applies(str(host or ""), page_host):
            continue
        row = _normalize_cookie_row(
            {
                "host": host,
                "name": name,
                "value": value,
                "path": path,
                "expiry": expiry,
                "secure": secure,
                "httponly": httponly,
            },
            from_sqlite=True,
        )
        if row:
            rows.append(row)
    return rows


def _firefox_cookie_bundle(page_host: str) -> dict:
    """Cookie del host, dal file e dalla sessione di Firefox.

    state: ok, no-host-cookie, missing.
    I valori non si registrano.
    """
    out = {"cookies": [], "state": "missing"}
    host = (page_host or "").strip().lower()
    if not host:
        return out
    files = []
    profiles = _firefox_profile_dirs()
    for profile in profiles:
        for rel in (
            "sessionstore.jsonlz4",
            os.path.join("sessionstore-backups", "recovery.jsonlz4"),
        ):
            path = os.path.join(profile, rel)
            if os.path.isfile(path):
                files.append(path)
    files.sort(key=lambda path: os.path.getmtime(path) if os.path.isfile(path) else 0)
    session_rows = []
    readable = False
    for path in files:
        obj = _read_firefox_session_object(path)
        if obj is None:
            continue
        readable = True
        for item in _session_cookie_items(obj):
            if not _cookie_host_applies(str(item.get("host") or ""), host):
                continue
            row = _normalize_cookie_row(item)
            if row:
                session_rows.append(row)
    if not files or not readable:
        out["state"] = "missing"
        return out
    if not session_rows:
        out["state"] = "no-host-cookie"
        return out
    sqlite_rows = []
    for profile in profiles:
        sqlite_rows.extend(_firefox_sqlite_cookies(profile, host))
    merged = {}
    for row in sqlite_rows + session_rows:
        key = (
            str(row.get("host") or "").lower(),
            str(row.get("path") or "/"),
            str(row.get("name") or ""),
        )
        merged[key] = row
    out["cookies"] = list(merged.values())
    out["state"] = "ok"
    return out


def _write_netscape_cookie_file(cookies) -> str:
    """File temporaneo per yt-dlp. Va cancellato da chi lo chiede."""
    fd, path = tempfile.mkstemp(prefix="rtad_ck_", suffix=".txt")
    os.close(fd)
    lines = ["# Netscape HTTP Cookie File", ""]
    for item in cookies or []:
        row = item if isinstance(item, dict) else {}
        host = str(row.get("host") or "")
        name = str(row.get("name") or "")
        value = str(row.get("value") or "")
        if not host or not name or not value:
            continue
        flag = "TRUE" if host.startswith(".") else "FALSE"
        secure = "TRUE" if row.get("secure") else "FALSE"
        try:
            expiry = int(row.get("expiry") or 0)
        except Exception:
            expiry = 0
        cookie_path = str(row.get("path") or "/") or "/"
        prefix = "#HttpOnly_" if row.get("httponly") else ""
        lines.append(
            "\t".join(
                [prefix + host, flag, cookie_path, secure, str(expiry), name, value]
            )
        )
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join(lines) + "\n")
        return path
    except Exception:
        try:
            os.remove(path)
        except Exception:
            pass
        return ""


def _delete_temp_file(path: str) -> None:
    if path and os.path.isfile(path):
        try:
            os.remove(path)
        except Exception:
            pass


def _jar_from_cookies(cookies):
    import http.cookiejar

    jar = http.cookiejar.CookieJar()
    for item in cookies or []:
        if not isinstance(item, dict):
            continue
        host = str(item.get("host") or "")
        name = str(item.get("name") or "")
        value = str(item.get("value") or "")
        if not host or not name or not value:
            continue
        initial = host.startswith(".")
        jar.set_cookie(
            http.cookiejar.Cookie(
                version=0,
                name=name,
                value=value,
                port=None,
                port_specified=False,
                domain=host,
                domain_specified=True,
                domain_initial_dot=initial,
                path=str(item.get("path") or "/") or "/",
                path_specified=True,
                secure=bool(item.get("secure")),
                expires=None,
                discard=True,
                comment=None,
                comment_url=None,
                rest={"HttpOnly": None} if item.get("httponly") else {},
                rfc2109=False,
            )
        )
    return jar


def _rows_from_jar(jar, page_host: str) -> list:
    rows = []
    for ck in jar or []:
        host = ck.domain or ""
        if getattr(ck, "domain_initial_dot", False) and not host.startswith("."):
            host = "." + host.lstrip(".")
        if not _same_site_family(host, page_host):
            continue
        rest = getattr(ck, "_rest", None) or {}
        try:
            expiry = int(ck.expires or 0)
        except Exception:
            expiry = 0
        row = _normalize_cookie_row(
            {
                "host": host,
                "name": ck.name,
                "value": ck.value,
                "path": ck.path or "/",
                "secure": bool(ck.secure),
                "httponly": "HttpOnly" in rest,
                "expiry": expiry,
            }
        )
        if row:
            rows.append(row)
    return rows


def _opener_for_jar(jar):
    import http.cookiejar

    if jar is None:
        jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def _fetch_with_jar(
    opener,
    url: str,
    data=None,
    referer: str = "",
    ajax: bool = False,
    limit: int = 500000,
    accept: str = "*/*",
):
    headers = {"User-Agent": _WEB_UA, "Accept": accept}
    if referer:
        headers["Referer"] = referer
    if ajax:
        headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
        headers["X-Requested-With"] = "XMLHttpRequest"
        origin = urllib.parse.urlparse(referer or url)
        if origin.scheme and origin.netloc:
            headers["Origin"] = f"{origin.scheme}://{origin.netloc}"
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with opener.open(req, timeout=30) as resp:
            return int(resp.status or 200), resp.read(limit), resp.geturl() or url
    except urllib.error.HTTPError as exc:
        body = b""
        try:
            body = exc.read(limit)
        except Exception:
            pass
        final = ""
        try:
            final = exc.geturl() or ""
        except Exception:
            final = ""
        return int(exc.code or 0), body, final
    except Exception:
        return 0, b"", ""


def _body_auth_expired(body: bytes, final: str = "") -> bool:
    if b"auth=expired" in (body or b"").lower():
        return True
    return "auth=expired" in (final or "").lower()


def _html_marks_drm(text: str) -> bool:
    low = (text or "").lower()
    return any(mark in low for mark in ("widevine", "playready", "fairplay"))


def _playlist_marks_drm(data: bytes) -> bool:
    low = (data or b"").lower()
    if b"#ext-x-key" in low:
        return True
    return b"widevine" in low or b"playready" in low


def _safe_referer(url: str, fallback: str) -> str:
    ref = (url or "").strip()
    if not (ref.startswith("http://") or ref.startswith("https://")):
        return fallback
    query = urllib.parse.urlparse(ref).query.lower()
    if any(mark in query for mark in ("token=", "oauth", "phpsessid", "pathsig=")):
        return fallback
    return ref


def _clear_stream_from_html(text: str, referer: str, opener) -> dict:
    """m3u8 o mp4 in chiaro. EXT-X-KEY, Widevine o PlayReady: non si decifra."""
    cleaned = (text or "").replace("\\/", "/").replace("&amp;", "&")
    if _html_marks_drm(cleaned):
        return {"drm": True}
    manifests = []
    for match in _MANIFEST_IN_PAGE_RE.findall(cleaned):
        media = match.rstrip(".,);\"'")
        if media and media not in manifests and not _discovery_host_skipped(media):
            manifests.append(media)
    videos = []
    for match in re.findall(
        r"https?://[^\s\"'<>]+?\.mp4(?:\?[^\s\"'<>]*)?",
        cleaned,
        re.I,
    ):
        media = match.rstrip(".,);\"'")
        if media and media not in videos and not _discovery_host_skipped(media):
            videos.append(media)
    for media in manifests[:4]:
        code, body, _final = _fetch_with_jar(
            opener, media, referer=referer, limit=80000
        )
        if _playlist_marks_drm(body):
            return {"drm": True}
        if code == 200 and _bytes_look_like_manifest(body, ""):
            return {"media_url": media, "referer": referer}
    for media in videos[:2]:
        code, body, _final = _fetch_with_jar(
            opener, media, referer=referer, limit=64
        )
        if code == 200 and body and body.lstrip()[:1] not in (b"<", b"{"):
            return {"media_url": media, "referer": referer}
    return {}


def _download_abort(should_abort) -> bool:
    try:
        return bool(should_abort and should_abort())
    except Exception:
        return False


def _cancelled_result(url: str) -> dict:
    return {
        "ok": False,
        "path": "",
        "error": DOWNLOAD_CANCELLED_MESSAGE,
        "url": url,
        "needs_browser_login": False,
        "cancelled": True,
    }


def _lesson_id_from_url(url: str) -> str:
    """Id numerico di lezione nell'indirizzo. Vuoto se non c'è."""
    raw = url or ""
    try:
        query = urllib.parse.parse_qs(urllib.parse.urlparse(raw).query)
    except Exception:
        query = {}
    for key, vals in query.items():
        if key.lower() in ("lessonid", "idlesson") and vals and str(vals[0]).isdigit():
            return str(vals[0])
    match = re.search(r"play-lesson(?:\.php)?[/?=](\d+)", raw, re.I)
    if match:
        return match.group(1)
    return ""


def _course_id_from_url(url: str) -> str:
    try:
        query = urllib.parse.parse_qs(urllib.parse.urlparse(url or "").query)
    except Exception:
        return ""
    for key, vals in query.items():
        if key.lower() == "courseid" and vals and str(vals[0]).isdigit():
            return str(vals[0])
    return ""


def _lesson_cards(html: str) -> list:
    """Lezioni scritte nella pagina, senza scaricare i video."""
    text = html or ""
    cards = []
    seen = set()
    for match in re.finditer(r"""lessonid\s*=\s*["'](\d+)["']""", text, re.I):
        lid = match.group(1)
        if lid in seen:
            continue
        seen.add(lid)
        tail = text[match.end(): match.end() + 1500]
        close = tail.find(">")
        if 0 <= close < 80 and "<" not in tail[:close]:
            tail = tail[close + 1:]
        low_tail = tail.lower()
        end = low_tail.find("</h3>")
        title_html = tail[:end] if end >= 0 else tail[:500]
        tag_start = text.rfind("<", 0, match.start())
        tag = text[tag_start: match.end() + 40] if tag_start >= 0 else ""
        kind = (title_html + tail[:800]).lower()
        plain = re.sub(r"<[^>]+>", " ", title_html)
        plain = (
            plain.replace("\xa0", " ")
            .replace("&nbsp;", " ")
            .replace("&#160;", " ")
        )
        plain = re.sub(r"\s+", " ", plain).strip()
        plain = re.split(r"\b(?:Avvia|Apri)\b", plain, maxsplit=1)[0].strip()
        plain = re.split(r"(?i)devi prima", plain, maxsplit=1)[0].strip(" -–>")
        cards.append(
            {
                "id": lid,
                "title": plain[:180],
                "pdf": "fa-file-pdf" in kind or "file-pdf" in kind,
                "video": "fa-file-video" in kind or "file-video" in kind,
                "play": "play-lesson" in tag.lower(),
            }
        )
    return cards


def _course_many_lessons_message(titles) -> str:
    """Stessa frase a schermo e a voce. I titoli sono solo quelli già in pagina."""
    names = []
    seen = set()
    for title in titles or []:
        name = re.sub(r"\s+", " ", str(title or "")).strip()
        key = name.lower()
        if not name or key in seen:
            continue
        seen.add(key)
        names.append(name)
    if not names:
        return COURSE_MANY_LESSONS
    shown = names[:6]
    extra = len(names) - len(shown)
    tail = "; ".join(shown)
    if extra:
        tail += f"; e altre {extra}"
    return COURSE_MANY_LESSONS + " Trovate: " + tail + "."


def _titles_for_many_lessons(cards) -> list:
    def collect(pred):
        found = []
        for card in cards or []:
            if pred(card) and card.get("title"):
                found.append(card["title"])
        return found

    playable = collect(
        lambda card: card.get("video") and not card.get("pdf") and card.get("play")
    )
    if playable:
        return playable
    videos = collect(lambda card: card.get("video") and not card.get("pdf"))
    if videos:
        return videos
    return collect(lambda card: not card.get("pdf"))


def _single_clear_lesson_id(cards) -> str:
    """Una sola lezione video chiara, oppure una sola lezione in tutto."""
    playable = [
        card for card in cards or []
        if card.get("video") and not card.get("pdf") and card.get("play")
    ]
    if len(playable) == 1:
        return playable[0]["id"]
    videos = [
        card for card in cards or []
        if card.get("video") and not card.get("pdf")
    ]
    if len(videos) == 1:
        return videos[0]["id"]
    if len(cards or []) == 1:
        return cards[0]["id"]
    return ""


def _marked_lesson_id(html: str, known: set) -> str:
    """Una sola lezione con classe active, selected o current."""
    text = html or ""
    marked = []
    pattern = re.compile(
        r"<[^>]{0,700}\bclass\s*=\s*[\"'][^\"']*"
        r"\b(?:active|selected|current)\b[^\"']*[\"'][^>]*>",
        re.I,
    )
    for match in pattern.finditer(text):
        frag = text[match.start(): match.start() + 1500]
        found = []
        for lid in re.findall(r"""lessonid\s*=\s*["'](\d+)["']""", frag, re.I):
            if lid not in found and (not known or lid in known):
                found.append(lid)
        if len(found) == 1 and found[0] not in marked:
            marked.append(found[0])
    if len(marked) == 1:
        return marked[0]
    return ""


def _player_lesson_id(html: str, known: set) -> str:
    """Id nel video o nell'iframe del player, se è uno solo."""
    found = []
    for match in re.finditer(r"<(?:video|iframe)\b[^>]*>", html or "", re.I):
        tag = match.group(0)
        ids = []
        for lid in re.findall(
            r"""(?:lessonid|videoid)\s*=\s*["']?(\d+)""", tag, re.I
        ):
            if lid not in ids:
                ids.append(lid)
        from_url = _lesson_id_from_url(tag)
        if from_url and from_url not in ids:
            ids.append(from_url)
        for lid in ids:
            if (not known or lid in known) and lid not in found:
                found.append(lid)
    if len(found) == 1:
        return found[0]
    return ""


def _walk_session_nodes(node):
    if isinstance(node, dict):
        yield node
        for child in node.get("children") or []:
            yield from _walk_session_nodes(child)


def _lesson_id_in_session(obj, page_url: str) -> str:
    """Lezione della scheda di questo corso. Vuoto se non si distingue."""
    if not isinstance(obj, dict):
        return ""
    page_cid = _course_id_from_url(page_url)
    best = None
    for window in obj.get("windows") or []:
        if not isinstance(window, dict):
            continue
        tabs = window.get("tabs") or []
        try:
            selected = int(window.get("selected") or 0)
        except Exception:
            selected = 0
        for index, tab in enumerate(tabs):
            if not isinstance(tab, dict):
                continue
            entries = tab.get("entries") or []
            try:
                current = int(tab.get("index") or 0)
            except Exception:
                current = 0
            if entries and 0 < current <= len(entries):
                entry = entries[current - 1]
            elif entries:
                entry = entries[-1]
            else:
                entry = {}
            if not isinstance(entry, dict):
                continue
            nodes = list(_walk_session_nodes(entry))
            urls = [str(node.get("url") or "") for node in nodes]
            cids = [cid for cid in (_course_id_from_url(url) for url in urls) if cid]
            if page_cid:
                if page_cid not in cids:
                    continue
            elif not any(_url_looks_like_course(url) for url in urls):
                continue
            lids = []
            for url in urls:
                lid = _lesson_id_from_url(url)
                if lid and lid not in lids:
                    lids.append(lid)
            if not lids:
                continue
            try:
                accessed = int(tab.get("lastAccessed") or 0)
            except Exception:
                accessed = 0
            rank = (1 if (index + 1) == selected else 0, accessed)
            item = (rank, lids[-1])
            if best is None or item[0] > best[0]:
                best = item
    return best[1] if best else ""


def _firefox_open_lesson_id(page_url: str) -> str:
    """Id lezione nella scheda Firefox di questo corso. Non legge i cookie."""
    files = []
    for profile in _firefox_profile_dirs():
        for rel in (
            "sessionstore.jsonlz4",
            os.path.join("sessionstore-backups", "recovery.jsonlz4"),
        ):
            path = os.path.join(profile, rel)
            if os.path.isfile(path):
                files.append(path)
    files.sort(
        key=lambda path: os.path.getmtime(path) if os.path.isfile(path) else 0,
        reverse=True,
    )
    for path in files:
        obj = _read_firefox_session_object(path)
        lid = _lesson_id_in_session(obj, page_url)
        if lid:
            return lid
    return ""


def _resolve_one_lesson(page_url: str, opener, lid: str, should_abort=None) -> dict:
    """Una lezione sola. DRM resta rifiutato. Non prova le altre."""
    if _download_abort(should_abort):
        return {"cancelled": True}
    sso_url = urllib.parse.urljoin(page_url, "sso.php")
    post = urllib.parse.urlencode({"lessonid": lid}).encode("ascii")
    code, body, _final = _fetch_with_jar(
        opener,
        sso_url,
        data=post,
        referer=page_url,
        ajax=True,
        limit=100000,
        accept="application/json, text/javascript, */*; q=0.01",
    )
    if code != 200 or not body:
        return {}
    try:
        payload = json.loads(body.decode("utf-8", "replace"))
    except Exception:
        return {}
    if not isinstance(payload, dict) or not payload.get("success"):
        return {}
    media_page = str(payload.get("url") or "").strip()
    title = re.sub(r"\s+", " ", str(payload.get("title") or "")).strip()[:180]
    if media_page.startswith("//"):
        media_page = "https:" + media_page
    if not media_page.startswith("http"):
        return {}
    if _download_abort(should_abort):
        return {"cancelled": True}
    code, body, final = _fetch_with_jar(
        opener,
        media_page,
        referer=page_url,
        limit=500000,
        accept="text/html,application/xhtml+xml,*/*",
    )
    page_text = body.decode("utf-8", "replace")
    referer = _safe_referer(final, page_url)
    if _html_marks_drm(page_text):
        return {"drm": True, "course": True, "title": title}
    found = _clear_stream_from_html(page_text, referer, opener)
    if found.get("drm"):
        return {"drm": True, "course": True, "title": title}
    if found.get("media_url"):
        found["course"] = True
        found["title"] = title
        found["referer"] = referer
        return found
    if title:
        return {"course": True, "title": title}
    return {}


def _resolve_course_media(page_url: str, html: str, opener, should_abort=None) -> dict:
    """Dalla pagina del corso al video chiaro della lezione aperta.

    Più lezioni e nessuna scheda riconoscibile: non si prende la prima.
    Dict con media_url, drm, ambiguous o course.
    """
    if _download_abort(should_abort):
        return {"course": True, "cancelled": True}
    text = html or ""
    low = text.lower()
    course = (
        _url_looks_like_course(page_url)
        or "play-lesson" in low
        or "hls.js" in low
        or "hls.min.js" in low
        or ".m3u8" in low
        or "<video" in low
    )
    if not course:
        return {}
    cards = _lesson_cards(text)
    known = {card["id"] for card in cards}
    found = _clear_stream_from_html(text, page_url, opener)
    if found.get("drm"):
        found["course"] = True
        return found
    if found.get("media_url") and len(cards) <= 1:
        found["course"] = True
        return found
    if not cards and "play-lesson" not in low and "sso.php" not in low:
        return {"course": True}
    pasted = _lesson_id_from_url(page_url)
    chosen = ""
    if pasted and (not known or pasted in known):
        chosen = pasted
    if not chosen:
        opened = _firefox_open_lesson_id(page_url)
        if opened and (not known or opened in known):
            chosen = opened
    if not chosen:
        chosen = _marked_lesson_id(text, known)
    if not chosen:
        chosen = _player_lesson_id(text, known)
    if not chosen:
        chosen = _single_clear_lesson_id(cards)
    if not chosen:
        if len(cards) > 1:
            return {
                "course": True,
                "ambiguous": True,
                "message": _course_many_lessons_message(
                    _titles_for_many_lessons(cards)
                ),
            }
        return {"course": True}
    if _download_abort(should_abort):
        return {"course": True, "cancelled": True}
    one = _resolve_one_lesson(page_url, opener, chosen, should_abort)
    if one.get("cancelled"):
        return {"course": True, "cancelled": True}
    if one.get("drm") or one.get("media_url"):
        one["course"] = True
        return one
    return {"course": True}


def _course_result(url: str, message: str) -> dict:
    return {
        "ok": False,
        "path": "",
        "error": message,
        "url": url,
        "needs_browser_login": False,
    }


def _empty_server_message(text: str) -> bool:
    """Vero solo per «Risposta vuota dal server». Le altre frasi restano."""
    low = (text or "").lower()
    if "risposta vuota" in low:
        return True
    return "server" in low and "vuot" in low


def course_page_url(url: str) -> bool:
    """Pagina di un corso: non un file diretto e non una playlist HLS o DASH."""
    u = (url or "").strip()
    if not (u.lower().startswith("http://") or u.lower().startswith("https://")):
        return False
    if is_likely_direct_media_url(u) or is_stream_manifest_url(u):
        return False
    return _url_looks_like_course(u)


def materialize_course_page(
    url: str, timeout: int = 90, on_progress=None, should_abort=None
):
    """None se l'indirizzo non è una pagina di corso.

    Con la sessione Firefox già autorizzata, lo stesso download di
    «Tutto sull'audio/video». Senza sessione: COURSE_SESSION_MISSING.
    Un flusso DRM resta DRM_CLOSED_MESSAGE.
    Non restituisce «Risposta vuota dal server».
    """
    u = (url or "").strip()
    if not course_page_url(u):
        return None
    if url_is_drm_service(u):
        return _course_result(u, DRM_CLOSED_MESSAGE)
    course = _materialize_firefox_course(
        u, timeout=timeout, on_progress=on_progress, should_abort=should_abort
    )
    if not isinstance(course, dict):
        return _course_result(u, COURSE_SESSION_MISSING)
    if course.get("cancelled"):
        return course
    if course.get("ok"):
        return course
    err = course.get("error") or ""
    if err == DOWNLOAD_CANCELLED_MESSAGE or err.startswith(COURSE_MANY_LESSONS):
        return course
    if error_is_drm(err):
        course = dict(course)
        course["error"] = DRM_CLOSED_MESSAGE
        return course
    if not err or _empty_server_message(err):
        course = dict(course)
        course["error"] = COURSE_SESSION_MISSING
    return course


def _materialize_firefox_course(
    url: str, timeout: int = 90, on_progress=None, should_abort=None
):
    """None se va tenuto l'errore di oggi. Altrimenti il risultato del download."""
    if _download_abort(should_abort):
        return _cancelled_result(url)
    host = _url_host(url)
    bundle = _firefox_cookie_bundle(host)
    state = bundle.get("state") or "missing"
    if state == "no-host-cookie":
        return None
    if state != "ok":
        return _course_result(url, COURSE_SESSION_MISSING)
    cookie_path = ""
    try:
        if _download_abort(should_abort):
            return _cancelled_result(url)
        jar = _jar_from_cookies(bundle.get("cookies") or [])
        opener = _opener_for_jar(jar)
        code, body, final = _fetch_with_jar(
            opener,
            url,
            referer=url,
            limit=700000,
            accept="text/html,application/xhtml+xml,*/*",
        )
        if _download_abort(should_abort):
            return _cancelled_result(url)
        if not body.strip() or _body_auth_expired(body, final):
            return _course_result(url, COURSE_SESSION_MISSING)
        resolved = _resolve_course_media(
            url, body.decode("utf-8", "replace"), opener, should_abort
        )
        if resolved.get("cancelled") or _download_abort(should_abort):
            return _cancelled_result(url)
        if not resolved or not resolved.get("course"):
            return None
        if resolved.get("ambiguous"):
            return _course_result(
                url, resolved.get("message") or COURSE_MANY_LESSONS
            )
        if resolved.get("drm"):
            return _course_result(url, DRM_CLOSED_MESSAGE)
        media = (resolved.get("media_url") or "").strip()
        if not media:
            return _course_result(url, COURSE_SESSION_MISSING)
        extra = _rows_from_jar(jar, host)
        merged = {}
        for row in list(bundle.get("cookies") or []) + extra:
            key = (
                str(row.get("host") or "").lower(),
                str(row.get("path") or "/"),
                str(row.get("name") or ""),
            )
            merged[key] = row
        cookie_path = _write_netscape_cookie_file(list(merged.values()))
        referer = _safe_referer(resolved.get("referer") or "", url)
        return _materialize_via_ytdlp(
            media,
            timeout=max(timeout, 900),
            on_progress=on_progress,
            browser="firefox",
            referer=referer,
            cookie_file=cookie_path,
            page_url=url,
            title_hint=resolved.get("title") or "",
            should_abort=should_abort,
        )
    except Exception:
        if _download_abort(should_abort):
            return _cancelled_result(url)
        return _course_result(url, COURSE_SESSION_MISSING)
    finally:
        _delete_temp_file(cookie_path)


def materialize_media_from_url(
    url: str,
    timeout: int = 90,
    on_progress=None,
    browser: str = "",
    should_abort=None,
) -> dict:
    """Scarica audio/video da URL http(s) su file temp. Dict: ok, path, error, url.

    - Link diretti (.mp4, .mp3, …): download HTTP.
    - Pagine (YouTube, RaiPlay Sound, …): yt-dlp, se installato.
    - browser: id già autorizzato. I cookie restano sul PC di chi usa RTAD.
    - Pagina di un corso con Firefox autorizzato: si leggono anche i cookie
      della sessione aperta, si cerca il video chiaro e si scarica quello.
    Un flusso DRM non si scarica, nemmeno con i cookie.
    """
    out = {
        "ok": False,
        "path": "",
        "error": "",
        "url": (url or "").strip(),
        "needs_browser_login": False,
    }
    u = out["url"]
    browser = _safe_browser_id(browser)
    if not u:
        out["error"] = "URL vuoto."
        return out
    if not (u.lower().startswith("http://") or u.lower().startswith("https://")):
        out["error"] = "Serve un URL http o https."
        return out
    if url_is_drm_service(u):
        out["error"] = DRM_CLOSED_MESSAGE
        return out
    if _download_abort(should_abort):
        return _cancelled_result(u)

    direct = is_likely_direct_media_url(u)
    if browser == "firefox" and course_page_url(u):
        course = materialize_course_page(
            u, timeout=timeout, on_progress=on_progress, should_abort=should_abort
        )
        if course is not None:
            return course
    if is_stream_manifest_url(u) or (is_page_media_url(u) and not direct):
        return _materialize_via_ytdlp(
            u,
            timeout=max(timeout, 900),
            on_progress=on_progress,
            browser=browser,
            should_abort=should_abort,
        )

    _emit_progress(on_progress, 5, "Download file diretto…")
    try:
        req = urllib.request.Request(
            u,
            headers={
                "User-Agent": _WEB_UA,
                "Accept": "audio/*,video/*,*/*;q=0.8",
            },
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = resp.headers.get("Content-Type", "") or ""
            data, stopped = _read_response_limited(
                resp, MAX_MEDIA_BYTES + 1, should_abort
            )
            if stopped:
                return _cancelled_result(u)
            final_url = resp.geturl() or u
    except urllib.error.HTTPError as e:
        if e.code in (401, 403) and not direct and not browser:
            out["needs_browser_login"] = True
            out["error"] = _access_denied_message()
            return out
        if not direct or (e.code in (403, 404) and is_page_media_url(u)):
            return _materialize_via_ytdlp(
                u,
                timeout=max(timeout, 900),
                on_progress=on_progress,
                browser=browser,
                should_abort=should_abort,
            )
        out["error"] = f"HTTP {e.code}: download media non riuscito."
        return out
    except Exception as e:
        if not direct:
            return _materialize_via_ytdlp(
                u,
                timeout=max(timeout, 900),
                on_progress=on_progress,
                browser=browser,
                should_abort=should_abort,
            )
        out["error"] = f"Download non riuscito: {e}"
        return out

    if not data:
        if course_page_url(u):
            out["error"] = COURSE_SESSION_MISSING
            return out
        out["error"] = "Risposta vuota dal server."
        return out
    if len(data) > MAX_MEDIA_BYTES:
        out["error"] = (
            f"File troppo grande da scaricare "
            f"(max {_format_size(MAX_MEDIA_BYTES)})."
        )
        return out
    ctype_l = ctype.lower()
    sample = data.lstrip()[:20].lower()
    looks_html = (
        "text/html" in ctype_l
        or sample.startswith(b"<!doctype html")
        or sample.startswith(b"<html")
    )
    looks_json = "application/json" in ctype_l and data.lstrip()[:1] in (b"{", b"[")
    if looks_html or looks_json:
        found = _discover_page_media(u, data) if looks_html else {}
        if found.get("needs_browser_login") and not browser:
            out["needs_browser_login"] = True
            out["error"] = found.get("error") or _access_denied_message()
            return out
        if found.get("error") and error_is_drm(found.get("error") or ""):
            out["error"] = DRM_CLOSED_MESSAGE
            return out
        target, referer = page_download_target(u, found, browser)
        if found.get("error") and not browser and target == u:
            out["error"] = found["error"]
            out["needs_browser_login"] = bool(found.get("needs_browser_login"))
            return out
        return _materialize_via_ytdlp(
            target,
            timeout=max(timeout, 900),
            on_progress=on_progress,
            browser=browser,
            referer=referer,
            should_abort=should_abort,
        )

    ext = _sniff_media_ext(data, ctype, final_url)
    if not ext:
        if not direct:
            return _materialize_via_ytdlp(
                u,
                timeout=max(timeout, 900),
                on_progress=on_progress,
                browser=browser,
                should_abort=should_abort,
            )
        out["error"] = "Formato audio/video non riconosciuto dall'URL."
        return out
    if _download_abort(should_abort):
        return _cancelled_result(u)
    saved = _save_media_temp(data, ext)
    if not saved.get("ok"):
        out["error"] = saved.get("error") or "Salvataggio media non riuscito."
        return out
    out["ok"] = True
    out["path"] = saved["path"]
    out["url"] = final_url
    direct_name = urllib.parse.unquote(
        os.path.basename(urllib.parse.urlparse(final_url).path) or ""
    )
    _write_media_source_sidecar(
        saved["path"],
        {
            "url": final_url,
            "title": direct_name,
            "webpage_url": final_url,
            "via": "http",
            "content_kind": (
                "audio"
                if (
                    is_raiplay_sound_url(u)
                    or is_raiplay_sound_url(final_url)
                    or file_is_audio_only(saved["path"])
                )
                else ""
            ),
        },
    )
    _emit_progress(on_progress, 28, "Download completato.")
    return out
