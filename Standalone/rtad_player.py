# -*- coding: utf-8 -*-
"""Lettore audio/video interno RTAD (2.0.8).

Riusa LiveListenPlayer e la preparazione wav di Taglia e unisci.
Segnalibri di posizione (media_marks.json), distinti da Ctrl+D e da Ctrl+B.
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from datetime import datetime

log = logging.getLogger("rtad.player")

_STORE_NAME = "media_marks.json"
_shared = False

MSG_NEED_FILE = (
    "Serve un audio o un video. "
    "Trascina il file qui col mouse, oppure in Esplora Control+C "
    "e qui Control+Alt+V (stessa cosa del trascinamento), "
    "oppure Invio su Incolla, o un clic. "
    "Oppure Invio su Sfoglia, o un clic."
)
MSG_DROP_BAD = (
    "Trascinato un file che non è audio o video. "
    "Trascina un audio o un video, oppure usa Control+Alt+V."
)
MSG_NEED_FFMPEG = "Per questo formato serve ffmpeg."
MSG_NO_AUDIO = "Questo file non ha una traccia audio da ascoltare."
MSG_LISTEN_FAIL = "Non riesco a preparare l'ascolto."
MSG_ALREADY_IDLE = "Già fermo."
MSG_ALREADY_PAUSED = "Già in pausa. Invio su Riprendi, o un clic, per ripartire."
MSG_GOTO_MARK = "Riparto dal segnalibro {n} di {total}: {label}."
MSG_BROWSE = "Apro la finestra di Windows per scegliere l'audio o il video."
MSG_BROWSE_FAIL = "Non sono riuscito ad aprire la finestra di scelta file."
MSG_CLIP_EMPTY = (
    "Negli Appunti non c'è un file audio o video. "
    "In Esplora seleziona il file e premi Control+C, poi qui Control+Alt+V."
)
MSG_PAUSED_AT = "In pausa a {pos}. Il pulsante è Riprendi."
MSG_STOPPED_AT = "Fermo a {pos}."
MSG_MARK_SAVED = "Segnalibro salvato a {pos}."
MSG_MARK_AT_START = "Sei all'inizio. Il segnalibro non è stato messo."
MSG_RESUME_AT = "Riparto da {pos}."
MSG_PLAYING = (
    "In riproduzione. Pulsante Pausa. "
    "Spazio mette in pausa; frecce destra e sinistra avanti e indietro; "
    "frecce su e giù volume."
)
MSG_MARK_RENAMED = "Segnalibro rinominato."
MSG_MARK_REMOVED = "Segnalibro eliminato."
MSG_NO_MARKS = "Nessun segnalibro per questo file."
MSG_RESUME_ASK = (
    "Ti eri fermato a {pos}. "
    "Invio su Riprendi da lì, o un clic, continua da quel punto. "
    "Invio su Dall'inizio, o un clic, riparte da zero."
)
MSG_RESUME_ASK_NAMED = (
    "Ti eri fermato a {pos} ({name}). "
    "Invio su Riprendi da lì, o un clic, continua da quel punto. "
    "Invio su Dall'inizio, o un clic, riparte da zero."
)
HINT = (
    "Questa finestra resta a sé. Alt+Tab torna alla finestra principale. "
    "Per tutti: chi vede trascina il file qui col mouse; "
    "chi usa la tastiera, in Esplora Control+C e qui Control+Alt+V "
    "(stessa cosa del trascinamento), oppure Invio su Incolla, o un clic. "
    "Invio su Sfoglia, o un clic, apre la finestra di Windows. "
    "Prima di suonare il pulsante è Ascolta. "
    "In riproduzione è Pausa. In pausa, e dopo Ferma se c'è un punto, è Riprendi. "
    "Ferma resta Ferma. Alt+P, o Invio sul pulsante, o un clic, "
    "mette in pausa o riprende: in questa finestra non è lo Stato. "
    "Il focus resta sul pulsante usato: "
    "dopo Ascolta o dopo Riprendi resta su Pausa; "
    "dopo Pausa resta su Riprendi; dopo Ferma resta su Ferma. "
    "Con Tab si passa al controllo dopo e si arriva all'elenco Segnalibri; "
    "Maiusc+Tab torna a quello prima. "
    "La lettera S, oppure un clic sullo stato, dice il punto in cui sei "
    "e il nome del file. Se nel file ci sono titolo e autore, li dice anche. "
    "Due volte di seguito lo copia. "
    "Sotto il nome del file c'è la scheda. "
    "La lettera B, oppure un clic su quella riga, la dice. "
    "Due volte di seguito la copia. "
    "La scheda dice il nome del file, sempre. "
    "Se nel file ci sono titolo e autore, li dice anche. "
    "Non dice Cerco il brano da sola. "
    "Invio sul pulsante Riconosci il brano, o un clic, prova a dire titolo e autore, "
    "se ci sono la chiave AcoustID, fpcalc e la rete. "
    "Di solito resta spento. Il pulsante non ha una lettera Alt. "
    "Un secondo riproduttore si apre accanto: quello che suonava va in pausa. "
    "Ctrl+T ne apre un altro, vuoto. "
    "Invio sulla voce Riproduttore audio/video in Strumenti, o un clic, fa la stessa cosa. "
    "Quello in cui stai resta com'è. "
    "Ctrl+Tab passa al riproduttore successivo. Ctrl+Maiusc+Tab torna al precedente. "
    "Vale solo mentre sei già in RTAD. "
    "Un clic sulla finestra, o sulla sua icona nella barra di Windows, porta davanti quella. "
    "Alt+Tab resta quello di Windows. "
    "Sull'elenco: frecce su/giù scelgono; Invio, Spazio o un clic "
    "(o Vai al segnalibro) riparte da quel punto, senza crearne di nuovi. "
    "Invio sul pulsante Metti segnalibro, o un clic, salva il punto in cui sei. "
    "Pausa e Ferma non lo creano da soli. "
    "Si può mettere mentre ascolti, in pausa, o dopo Ferma. "
    "L'ascolto, se è in corso, non si interrompe. "
    "I segnalibri restano se chiudi e esci. "
    "Il pulsante non ha una lettera Alt. "
    "Se Ferma è già fermo, Invio o clic dice solo Già fermo. "
    "Dopo Ferma, Invio su Riprendi, o un clic, riparte da quel punto. "
    "Se c'è un segnalibro, alla riapertura la domanda chiede se riprendere da lì. "
    "Invio su Riprendi da lì, o un clic. "
    "Invio su Dall'inizio, o un clic, parte da zero. "
    "Ripartire dopo la pausa: Invio o clic su Riprendi. "
    "Ogni avviso sta a voce e a schermo."
)

_TITLE_KEYS = ("title", "titolo")
_ARTIST_KEYS = ("artist", "album_artist", "author", "artista", "composer", "compositore")
_ALBUM_KEYS = ("album", "albumtitle")
_YEAR_KEYS = ("date", "year", "creation_time", "date_released")
_GENRE_KEYS = ("genre", "genere")
_YEAR_RE = re.compile(r"(?:19|20)\d{2}")
MSG_TRACK_READING = "Leggo titolo e autore."
MSG_TRACK_NONE = "Nessun brano aperto."
MSG_TRACK_EMPTY = "Questo file non ha titolo né autore."
MSG_FILE_UNTAGGED = "Nel file non è scritto un titolo né un autore."
MSG_SERVICE_SAYS = "Il servizio dice:"
MSG_TRACK_SEARCH = "Cerco il brano."
MSG_TRACK_NOKEY = (
    "Manca la chiave AcoustID. In Strumenti, Invio sulla voce Chiave AcoustID, "
    "o un clic, apre la finestra. Anche il pulsante Chiave AcoustID, Invio o un clic."
)
MSG_TRACK_NOFPCALC = "Manca fpcalc, accanto a ffmpeg. Senza fpcalc il riconoscimento non parte."
MSG_TRACK_UNKNOWN = "Questo brano non è nel servizio."
MSG_TRACK_OFFLINE = "Non riesco a raggiungere il servizio."
MSG_TRACK_BADKEY = "La chiave AcoustID non è accettata."
MSG_TRACK_BUSY = "Il servizio è occupato. Riprova tra poco."
MSG_OTHER_PAUSED = "L'altro riproduttore è in pausa."
MSG_STATUS_COPIED = "Stato copiato negli appunti."
MSG_TRACK_COPIED = "Brano copiato negli appunti."
MSG_COPY_FAIL = "Impossibile copiare negli appunti."
_DOUBLE_SEC = 0.6
_SPEECH_ONLY_SEC = 120.0


def speech_only_file(card: dict, duration: float) -> bool:
    """Parlato lungo senza titolo né autore: non si ripete la ricerca brano."""
    info = card or {}
    if str(info.get("title") or "").strip() or str(info.get("artist") or "").strip():
        return False
    try:
        dur = float(duration or 0)
    except (TypeError, ValueError):
        dur = 0.0
    return dur >= _SPEECH_ONLY_SEC


def _clean_tag(value) -> str:
    if isinstance(value, (list, tuple)):
        value = " ".join(str(part) for part in value)
    text = str(value or "").replace("\x00", " ")
    text = "".join(ch for ch in text if ch == " " or ch >= " ")
    return " ".join(text.split())


def _norm_tags(tags: dict) -> dict:
    out = {}
    for key, value in (tags or {}).items():
        name = str(key or "").strip().lower().replace(" ", "_")
        text = _clean_tag(value)
        if name and text and name not in out:
            out[name] = text
    return out


def _pick_tag(tags: dict, keys: tuple) -> str:
    for key in keys:
        text = tags.get(key) or ""
        if text:
            return text
    return ""


def _year_of(raw: str) -> str:
    found = _YEAR_RE.search(raw or "")
    return found.group(0) if found else ""


def _genre_of(raw: str) -> str:
    text = re.sub(r"^\(\d+\)", "", _clean_tag(raw)).strip()
    if not text or text.isdigit() or len(text) > 40:
        return ""
    return text


def _card_from_tags(tags: dict) -> dict:
    norm = _norm_tags(tags)
    return {
        "title": _pick_tag(norm, _TITLE_KEYS),
        "artist": _pick_tag(norm, _ARTIST_KEYS),
        "album": _pick_tag(norm, _ALBUM_KEYS),
        "year": _year_of(_pick_tag(norm, _YEAR_KEYS)),
        "genre": _genre_of(_pick_tag(norm, _GENRE_KEYS)),
    }


def _merge_card(base: dict, extra: dict) -> dict:
    out = dict(base or {})
    for key in ("title", "artist", "album", "year", "genre"):
        if not out.get(key) and extra.get(key):
            out[key] = extra[key]
    if extra.get("chapters"):
        out["chapters"] = list(extra["chapters"])
    out.setdefault("chapters", [])
    return out


def _synchsafe(raw: bytes) -> int:
    number = 0
    for byte in raw:
        number = (number << 7) | (byte & 0x7F)
    return number


def _decode_id3_text(data: bytes) -> str:
    if not data:
        return ""
    enc = data[0]
    payload = data[1:]
    try:
        if enc == 0:
            text = payload.decode("latin-1", errors="replace")
        elif enc == 1:
            text = payload.decode("utf-16", errors="replace")
        elif enc == 2:
            text = payload.decode("utf-16-be", errors="replace")
        else:
            text = payload.decode("utf-8", errors="replace")
    except Exception:
        return ""
    return _clean_tag(text)


def _id3v1_card(blob: bytes) -> dict:
    if len(blob) < 128 or blob[-128:-125] != b"TAG":
        return {}

    def v1(start: int, end: int) -> str:
        return _clean_tag(blob[-128 + start : -128 + end].decode("latin-1", errors="replace"))

    return {
        "title": v1(3, 33),
        "artist": v1(33, 63),
        "album": v1(63, 93),
        "year": _year_of(v1(93, 97)),
        "genre": "",
    }


def _id3_from_bytes(blob: bytes) -> dict:
    """Titolo e autore da ID3v2.2, v2.3, v2.4 e, se manca, da ID3v1."""
    out = {}
    if not blob.startswith(b"ID3") or len(blob) < 10:
        return _merge_card(out, _id3v1_card(blob))
    version = blob[3]
    tag_size = _synchsafe(blob[6:10])
    body = blob[10 : 10 + tag_size]
    pos = 0
    if version == 3 and (blob[5] & 0x40) and len(body) >= 4:
        ext = int.from_bytes(body[0:4], "big")
        pos = min(len(body), 4 + ext)
    frames = {
        "TIT2": "title",
        "TT2": "title",
        "TPE1": "artist",
        "TP1": "artist",
        "TALB": "album",
        "TAL": "album",
        "TDRC": "year",
        "TYER": "year",
        "TYE": "year",
        "TCON": "genre",
        "TCO": "genre",
    }
    limit = len(body)
    while pos + 6 < limit:
        if version == 2:
            fid = body[pos : pos + 3]
            if len(fid) < 3 or fid == b"\x00\x00\x00":
                break
            flen = int.from_bytes(body[pos + 3 : pos + 6], "big")
            data = body[pos + 6 : pos + 6 + flen]
            pos += 6 + flen
        else:
            fid = body[pos : pos + 4]
            if len(fid) < 4 or fid[:1] == b"\x00":
                break
            if version >= 4:
                flen = _synchsafe(body[pos + 4 : pos + 8])
            else:
                flen = int.from_bytes(body[pos + 4 : pos + 8], "big")
            data = body[pos + 10 : pos + 10 + flen]
            pos += 10 + max(0, flen)
        if flen <= 0 or flen > 2_000_000:
            break
        key = frames.get(fid.decode("latin-1", errors="replace"))
        if not key or out.get(key):
            continue
        text = _decode_id3_text(data)
        if not text:
            continue
        if key == "year":
            text = _year_of(text)
        elif key == "genre":
            text = _genre_of(text)
        if text:
            out[key] = text
    return _merge_card(out, _id3v1_card(blob))


def _id3_card(path: str) -> dict:
    try:
        with open(path, "rb") as handle:
            head = handle.read(10)
            rest = b""
            if head.startswith(b"ID3") and len(head) == 10:
                size = _synchsafe(head[6:10])
                rest = handle.read(min(size + 32, 1_000_000))
            handle.seek(0, os.SEEK_END)
            length = handle.tell()
            tail = b""
            if length >= 128:
                handle.seek(max(0, length - 128))
                tail = handle.read(128)
    except OSError:
        return {}
    return _id3_from_bytes(head + rest + tail)


def _ffprobe_card(path: str) -> dict:
    exe = shutil.which("ffprobe") or ""
    if not exe or not path:
        return {}
    try:
        proc = subprocess.run(
            [
                exe,
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                "-show_chapters",
                "--",
                path,
            ],
            capture_output=True,
            timeout=25,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        return {}
    raw = proc.stdout or b""
    if proc.returncode != 0 or not raw.strip():
        return {}
    try:
        data = json.loads(raw.decode("utf-8", errors="replace"))
    except Exception:
        return {}
    tags = dict((data.get("format") or {}).get("tags") or {})
    for stream in data.get("streams") or []:
        if (stream.get("codec_type") or "").lower() != "audio":
            continue
        for key, value in (stream.get("tags") or {}).items():
            tags.setdefault(key, value)
        break
    card = _card_from_tags(tags)
    chapters = []
    for chapter in data.get("chapters") or []:
        ch_tags = _card_from_tags(chapter.get("tags") or {})
        try:
            start = float(chapter.get("start_time") or 0)
            end = float(chapter.get("end_time") or 0)
        except (TypeError, ValueError):
            continue
        if end <= start:
            continue
        if not ch_tags.get("title") and not ch_tags.get("artist"):
            continue
        chapters.append(
            {
                "start": start,
                "end": end,
                "title": ch_tags.get("title") or "",
                "artist": ch_tags.get("artist") or "",
            }
        )
    card["chapters"] = chapters
    return card


def read_track_card(path: str) -> dict:
    """Titolo, autore e capitoli già scritti nel file. Senza rete."""
    empty = {
        "title": "",
        "artist": "",
        "album": "",
        "year": "",
        "genre": "",
        "chapters": [],
    }
    if not path or not os.path.isfile(path):
        return empty
    card = _merge_card(empty, _ffprobe_card(path))
    if card.get("title") or card.get("artist") or card.get("chapters"):
        if not card.get("title") or not card.get("artist"):
            card = _merge_card(card, _id3_card(path))
        return _with_union_segments(path, card)
    found = _id3_card(path)
    if found:
        found.setdefault("chapters", [])
        return _with_union_segments(path, _merge_card(empty, found))
    return _with_union_segments(path, empty)


def _with_union_segments(path: str, card: dict) -> dict:
    """L'elenco scritto da Taglia e unisci dice i pezzi, anche senza capitoli nel file."""
    try:
        import rtad_acoustid

        side = rtad_acoustid.read_sidecar(path)
    except Exception:
        side = []
    if not side:
        return card
    out = dict(card or {})
    out["segments"] = side
    return out


def chapter_at(chapters: list, sec: float) -> dict | None:
    moment = float(sec or 0)
    for chapter in chapters or []:
        start = float(chapter.get("start") or 0)
        end = float(chapter.get("end") or 0)
        if start - 0.05 <= moment < end:
            return chapter
    return None


def _phrase_parts(title: str, artist: str, album: str, year: str, genre: str, current: bool) -> str:
    parts = []
    if title:
        parts.append(f"Adesso: {title}." if current else f"Titolo: {title}.")
    if artist:
        parts.append(f"Autore: {artist}.")
    if album:
        parts.append(f"Album: {album}.")
    if year:
        parts.append(f"Anno: {year}.")
    if genre:
        parts.append(f"Genere: {genre}.")
    return " ".join(parts)


def _empty_track(filename: str) -> str:
    name = os.path.basename(filename or "").strip()
    if name:
        return f"{MSG_TRACK_EMPTY} Nome del file: {name}."
    return MSG_TRACK_EMPTY


def _ensure_filename(phrase: str, filename: str) -> str:
    """Il nome del file resta nella scheda, anche quando ci sono titolo e autore."""
    name = os.path.basename(filename or "").strip()
    text = " ".join((phrase or "").split())
    if not name or "Nome del file:" in text:
        return text
    extra = f"Nome del file: {name}."
    if not text:
        return extra
    return f"{text} {extra}"


def _file_phrase(info: dict, filename: str, sec: float | None) -> str:
    """La scheda del file, come nella 2.0.16. Il servizio non la sostituisce."""
    info = info or {}
    if sec is not None and info.get("segments"):
        segment = chapter_at(info.get("segments") or [], sec)
        if segment is not None:
            title = str(segment.get("title") or "").strip()
            artist = str(segment.get("artist") or "").strip()
            if title or artist:
                return _ensure_filename(
                    _phrase_parts(title, artist, "", "", "", True),
                    filename,
                )
            return _empty_track(filename)
    title = str(info.get("title") or "").strip()
    artist = str(info.get("artist") or "").strip()
    album = str(info.get("album") or "").strip()
    year = str(info.get("year") or "").strip()
    genre = str(info.get("genre") or "").strip()
    current = False
    if sec is not None:
        chapter = chapter_at(info.get("chapters") or [], sec)
        if chapter and (chapter.get("title") or chapter.get("artist")):
            title = str(chapter.get("title") or title).strip()
            artist = str(chapter.get("artist") or artist).strip()
            current = True
    named = _phrase_parts(title, artist, album, year, genre, current)
    if named:
        return _ensure_filename(named, filename)
    return _empty_track(filename)


def _heard_covers(heard: dict, sec: float | None) -> bool:
    if not isinstance(heard, dict):
        return False
    if sec is None:
        return True
    try:
        start = float(heard.get("start") or 0)
        end = float(heard.get("end") or 0)
    except (TypeError, ValueError):
        return True
    if end <= start:
        return True
    moment = float(sec)
    return start - 0.05 <= moment < end + 0.2


def _service_prefix(info: dict, sec: float | None) -> str:
    """L'avviso, o titolo e autore trovati dal servizio. Vuoto se non c'è."""
    info = info or {}
    heard = info.get("heard")
    if _heard_covers(heard, sec):
        if heard.get("miss"):
            return MSG_TRACK_UNKNOWN
        title = str(heard.get("title") or "").strip()
        artist = str(heard.get("artist") or "").strip()
        if title or artist:
            return _service_found(title, artist)
    if sec is not None and info.get("segments"):
        segment = chapter_at(info.get("segments") or [], sec)
        if segment is not None and segment.get("unknown"):
            return MSG_TRACK_UNKNOWN
    if info.get("acoust_miss") and not info.get("segments"):
        return MSG_TRACK_UNKNOWN
    return str(info.get("acoust_note") or "").strip()


def _service_found(title: str, artist: str) -> str:
    """Il servizio ha un nome. Non è il titolo scritto nel file."""
    parts = []
    if title:
        parts.append(f"{title}.")
    if artist:
        parts.append(f"Autore: {artist}.")
    if not parts:
        return ""
    return f"{MSG_SERVICE_SAYS} {' '.join(parts)}"


def _join_phrase(prefix: str, base: str) -> str:
    prefix = " ".join((prefix or "").split())
    base = " ".join((base or "").split())
    if prefix and base.startswith(MSG_TRACK_EMPTY):
        base = MSG_FILE_UNTAGGED + base[len(MSG_TRACK_EMPTY):]
        base = " ".join(base.split())
    if prefix and base:
        return f"{prefix} {base}"
    return prefix or base


def track_phrase(info: dict, filename: str = "", sec: float | None = None) -> str:
    """Stessa frase a schermo e a voce. Prima il servizio, poi la scheda del file."""
    info = info or {}
    return _join_phrase(
        _service_prefix(info, sec),
        _file_phrase(info, filename, sec),
    )


def track_short(info: dict, filename: str = "", sec: float | None = None) -> str:
    """Per la lettera S: il servizio, e la scheda del file. Vuoto se c'è solo il nome."""
    full = track_phrase(info, filename, sec)
    heads = (
        "Titolo:",
        "Adesso:",
        "Autore:",
        "Nome del file:",
        MSG_SERVICE_SAYS,
        MSG_FILE_UNTAGGED,
        MSG_TRACK_UNKNOWN,
        MSG_TRACK_EMPTY,
        MSG_TRACK_OFFLINE,
        MSG_TRACK_BADKEY,
        MSG_TRACK_BUSY,
    )
    bits = []
    for sentence in full.split(". "):
        piece = sentence.strip()
        if not piece.endswith("."):
            piece += "."
        bare = piece[:-1] if piece.endswith(".") else piece
        if any(piece.startswith(head) or bare.startswith(head.rstrip(".")) for head in heads):
            bits.append(piece)
    return " ".join(bits)


def mark_row_label(item: dict) -> str:
    """Orario sempre; se rinominato, anche il nome."""
    sec = float(item.get("sec") or 0)
    clock = format_clock(sec)
    name = str(item.get("name") or "").strip()
    auto = bool(item.get("auto_name"))
    if auto or not name or name == clock:
        return clock
    return f"{clock} — {name}"

_MEDIA_EXTS = {
    ".mp3", ".m4a", ".m4b", ".aac", ".flac", ".ogg", ".opus", ".wav", ".wma",
    ".aif", ".aiff", ".mka",
    ".mp4", ".m4v", ".mkv", ".avi", ".mov", ".wmv", ".webm", ".flv",
    ".mts", ".m2ts", ".mpg", ".mpeg", ".3gp",
}

_WILDCARD = (
    "Audio e video|"
    "*.mp3;*.m4a;*.m4b;*.aac;*.flac;*.ogg;*.opus;*.wav;*.wma;*.aif;*.aiff;*.mka;"
    "*.mp4;*.m4v;*.mkv;*.avi;*.mov;*.wmv;*.webm;*.flv;*.mts;*.m2ts;*.mpg;*.mpeg;*.3gp|"
    "Tutti i file|*.*"
)

_SEEK_STEP = 5.0
_VOL_STEP = 5
_VOL_DEFAULT = 100


def store_path(config_dir: str) -> str:
    if _shared:
        root = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "RTAD")
        os.makedirs(root, exist_ok=True)
        return os.path.join(root, _STORE_NAME)
    return os.path.join(config_dir or "", _STORE_NAME)


def enable_shared(local_dir: str) -> None:
    """I segnalibri media vanno nella cartella comune RTAD."""
    global _shared
    _shared = True
    local = os.path.join(local_dir or "", _STORE_NAME)
    root = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "RTAD")
    os.makedirs(root, exist_ok=True)
    shared = os.path.join(root, _STORE_NAME)
    if os.path.isfile(local) and not os.path.isfile(shared):
        try:
            import shutil

            shutil.copy2(local, shared)
        except Exception:
            log.exception("media_marks copy to shared")


def _file_key(path: str) -> str:
    try:
        return os.path.normcase(os.path.abspath(path))
    except Exception:
        return (path or "").lower()


def _file_bytes(path: str) -> int:
    try:
        return os.path.getsize(path)
    except OSError:
        return -1


def _mark_epoch(item: dict) -> float:
    raw = str(item.get("ts") or "").strip()
    if not raw:
        return 0.0
    try:
        return datetime.fromisoformat(raw).timestamp()
    except ValueError:
        return 0.0


def _belongs_to_file(item: dict, mtime: float) -> bool:
    """Un segnalibro fatto prima che il file esistesse è di un altro file, stesso nome."""
    stamp = _mark_epoch(item)
    if stamp <= 0 or mtime <= 0:
        return True
    return stamp + 2.0 >= mtime


def _group_for_file(config_dir: str, media_path: str) -> dict:
    """Segnalibri di questo file. Se il file è stato sostituito, quelli vecchi non contano."""
    data = _load_store(config_dir)
    key = _file_key(media_path)
    group = dict(data["marks"].get(key) or {})
    items = list(group.get("items") or [])
    size = _file_bytes(media_path)
    if size < 0 or not items:
        return group
    stored = group.get("bytes")
    changed = False
    if stored is not None and int(stored) != size:
        items = []
        changed = True
    elif stored is None:
        try:
            mtime = os.path.getmtime(media_path)
        except OSError:
            mtime = 0.0
        kept = [it for it in items if _belongs_to_file(it, mtime)]
        if len(kept) != len(items):
            items = kept
            changed = True
    if not changed and stored is not None:
        return group
    group["items"] = items
    group["bytes"] = size
    resume = str(group.get("resume_id") or "")
    ids = {str(it.get("id") or "") for it in items}
    if resume not in ids:
        group["resume_id"] = str(items[-1]["id"]) if items else ""
    data["marks"][key] = group
    _save_store(config_dir, data)
    return group


def _load_store(config_dir: str) -> dict:
    path = store_path(config_dir)
    if not os.path.isfile(path):
        return {"marks": {}}
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict) and isinstance(data.get("marks"), dict):
            return data
    except Exception:
        log.exception("media_marks load")
    return {"marks": {}}


def _save_store(config_dir: str, data: dict) -> None:
    path = store_path(config_dir)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def format_clock(seconds: float) -> str:
    """Orario hh:mm:ss o mm:ss per etichette e nomi."""
    total = max(0, int(round(float(seconds or 0))))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def list_marks(config_dir: str, media_path: str) -> list[dict]:
    group = _group_for_file(config_dir, media_path)
    items = list(group.get("items") or [])
    items.sort(key=lambda it: float(it.get("sec") or 0))
    return items


def last_mark(config_dir: str, media_path: str) -> dict | None:
    group = _group_for_file(config_dir, media_path)
    resume_id = str(group.get("resume_id") or "")
    items = list(group.get("items") or [])
    if resume_id:
        for item in items:
            if str(item.get("id") or "") == resume_id:
                return item
    if not items:
        return None
    items.sort(key=lambda it: str(it.get("ts") or ""), reverse=True)
    return items[0]


def add_mark(
    config_dir: str,
    media_path: str,
    sec: float,
    name: str = "",
) -> dict:
    _group_for_file(config_dir, media_path)
    data = _load_store(config_dir)
    key = _file_key(media_path)
    group = data["marks"].setdefault(key, {"resume_id": "", "items": []})
    size = _file_bytes(media_path)
    if size >= 0:
        group["bytes"] = size
    items = list(group.get("items") or [])
    clock = format_clock(sec)
    label = (name or "").strip() or clock
    item = {
        "id": uuid.uuid4().hex[:12],
        "sec": float(max(0.0, sec)),
        "name": label,
        "auto_name": not bool((name or "").strip()),
        "ts": datetime.now().isoformat(timespec="seconds"),
    }
    items.append(item)
    group["items"] = items
    group["resume_id"] = item["id"]
    data["marks"][key] = group
    _save_store(config_dir, data)
    return item


def rename_mark(config_dir: str, media_path: str, mark_id: str, name: str) -> bool:
    data = _load_store(config_dir)
    key = _file_key(media_path)
    group = data["marks"].get(key) or {}
    items = list(group.get("items") or [])
    found = False
    for item in items:
        if str(item.get("id") or "") == str(mark_id):
            item["name"] = (name or "").strip() or format_clock(float(item.get("sec") or 0))
            item["auto_name"] = False
            found = True
            break
    if not found:
        return False
    group["items"] = items
    data["marks"][key] = group
    _save_store(config_dir, data)
    return True


def delete_mark(config_dir: str, media_path: str, mark_id: str) -> bool:
    data = _load_store(config_dir)
    key = _file_key(media_path)
    group = data["marks"].get(key) or {}
    items = [it for it in (group.get("items") or []) if str(it.get("id") or "") != str(mark_id)]
    if len(items) == len(group.get("items") or []):
        return False
    group["items"] = items
    if str(group.get("resume_id") or "") == str(mark_id):
        group["resume_id"] = str(items[-1]["id"]) if items else ""
    data["marks"][key] = group
    _save_store(config_dir, data)
    return True


def _build_player():
    import wx

    import rtad_clip as clip

    class _ResumeAsk(wx.Dialog):
        """Domanda di ripresa. Non è modale: le altre finestre restano usabili."""

        _rtad_frame = True
        _rtad_question = True

    class _PlayerDialog(wx.Frame):
        def __init__(self, parent, speaker, path, config_dir, clipboard_paths=None):
            super().__init__(
                None,
                title="Riproduttore audio/video",
                style=wx.DEFAULT_FRAME_STYLE,
            )
            self._owner = parent
            try:
                icon = parent.GetIcon() if parent is not None else wx.NullIcon
                if icon.IsOk():
                    self.SetIcon(icon)
            except Exception:
                pass
            self._speaker = speaker or (lambda _t: None)
            self._config_dir = config_dir or ""
            self._clipboard_paths = clipboard_paths
            self._path = path or ""
            self._piece = None
            self._preview = ""
            self._preview_dur = 0.0
            # 0 = wav del file intero (timeline dei segnalibri). >0 = pezzo tagliato (da evitare).
            self._preview_origin = 0.0
            self._playing = False
            self._paused = False
            self._stopped_here = False
            self._sel_mark_id = ""
            self._listen_busy = False
            self._suppress_auto_mark = False
            self._listen_vol = _VOL_DEFAULT
            self._play_pos = 0.0
            self._player = clip.LiveListenPlayer()
            self._cancel = threading.Event()
            self._open = True
            self._marks: list[dict] = []
            # Ogni preparazione asincrona ha un generatore: i risultati vecchi si ignorano.
            self._play_gen = 0
            self._card: dict = {}
            self._card_spoken = ""
            self._acoust_token = 0
            self._acoust_busy = False
            self._acoust_retry_after = 0.0
            self._speech_only = False

            self._panel = wx.ScrolledWindow(self, style=wx.VSCROLL)
            self._panel.SetScrollRate(0, 20)
            root = wx.BoxSizer(wx.VERTICAL)
            intro = wx.StaticText(self._panel, label=HINT)
            intro.Wrap(700)
            root.Add(intro, 0, wx.ALL | wx.EXPAND, 10)

            self.lbl_file = wx.StaticText(self._panel, label="Nessun file.")
            self.lbl_file.Wrap(700)
            root.Add(self.lbl_file, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 10)

            self.lbl_track = wx.StaticText(self._panel, label=MSG_TRACK_NONE)
            self.lbl_track.SetName("Brano")
            self.lbl_track.Wrap(700)
            self.lbl_track.Bind(wx.EVT_LEFT_UP, lambda e: self._on_track_click())
            root.Add(self.lbl_track, 0, wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, 10)
            self.btn_recognize = wx.Button(self._panel, label="Riconosci il brano")
            self.btn_recognize.SetName("Riconosci il brano")
            root.Add(self.btn_recognize, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)

            path_row = wx.BoxSizer(wx.HORIZONTAL)
            path_row.Add(
                wx.StaticText(self._panel, label="Percorso:"),
                0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6,
            )
            self.txt_path = wx.TextCtrl(
                self._panel, value=self._path or "", style=wx.TE_PROCESS_ENTER
            )
            self.txt_path.SetName("Percorso")
            path_row.Add(self.txt_path, 1, wx.EXPAND | wx.RIGHT, 6)
            self.btn_paste = wx.Button(self._panel, label="&Incolla…")
            self.btn_browse = wx.Button(self._panel, label="&Sfoglia…")
            self.btn_open = wx.Button(self._panel, label="A&pri")
            path_row.Add(self.btn_paste, 0, wx.RIGHT, 6)
            path_row.Add(self.btn_browse, 0, wx.RIGHT, 6)
            path_row.Add(self.btn_open, 0)
            root.Add(path_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 10)

            self.lbl_status = wx.StaticText(self._panel, label="Fermo.")
            self.lbl_status.SetName("Stato")
            self.lbl_status.Bind(wx.EVT_LEFT_UP, lambda e: self._on_status_click())
            root.Add(self.lbl_status, 0, wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, 10)

            row = wx.BoxSizer(wx.HORIZONTAL)
            self.btn_pause = wx.Button(self._panel, label="Ascolta")
            self.btn_pause.SetName("Ascolta")
            self.btn_stop = wx.Button(self._panel, label="&Ferma")
            self.btn_mark = wx.Button(self._panel, label="Metti segnalibro")
            self.btn_mark.SetName("Metti segnalibro")
            for btn in (self.btn_pause, self.btn_stop, self.btn_mark):
                row.Add(btn, 0, wx.RIGHT, 8)
            root.Add(row, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)

            root.Add(
                wx.StaticText(self._panel, label="Segnalibri di questo file"),
                0, wx.LEFT | wx.RIGHT | wx.TOP, 10,
            )
            self.lst_marks = wx.ListBox(self._panel, style=wx.LB_SINGLE | wx.LB_NEEDED_SB)
            self.lst_marks.SetName("Segnalibri")
            self.lst_marks.SetMinSize((680, 140))
            root.Add(self.lst_marks, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 10)

            row_m = wx.BoxSizer(wx.HORIZONTAL)
            self.btn_goto = wx.Button(self._panel, label="&Vai al segnalibro")
            self.btn_rename = wx.Button(self._panel, label="&Rinomina…")
            self.btn_delete = wx.Button(self._panel, label="&Elimina segnalibro")
            self.btn_close = wx.Button(self._panel, wx.ID_CANCEL, "Chiudi")
            for btn in (self.btn_goto, self.btn_rename, self.btn_delete, self.btn_close):
                row_m.Add(btn, 0, wx.RIGHT, 8)
            root.Add(row_m, 0, wx.ALL, 10)

            self._panel.SetSizer(root)
            _outer = wx.BoxSizer(wx.VERTICAL)
            _outer.Add(self._panel, 1, wx.EXPAND)
            self.SetSizer(_outer)
            self.SetMinSize((720, 520))
            try:
                _screen_h = int(wx.DisplaySize()[1] or 800)
            except Exception:
                _screen_h = 800
            self.SetSize((760, min(760, max(560, _screen_h - 140))))
            self.CentreOnScreen()
            self._panel.FitInside()

            self.btn_recognize.Bind(wx.EVT_BUTTON, lambda e: self._on_recognize())
            self.btn_paste.Bind(wx.EVT_BUTTON, lambda e: self._paste_from_clipboard())
            self.btn_open.Bind(wx.EVT_BUTTON, lambda e: self._open_from_path())
            self.btn_browse.Bind(wx.EVT_BUTTON, lambda e: self._browse_file())
            self.txt_path.Bind(wx.EVT_TEXT_ENTER, lambda e: self._open_from_path())
            # Pausa/Ferma da pulsante: segnalibro automatico consentito.
            self.btn_pause.Bind(wx.EVT_BUTTON, lambda e: self._on_pause_from_button())
            self.btn_stop.Bind(wx.EVT_BUTTON, lambda e: self._on_stop_from_button())
            self.btn_mark.Bind(wx.EVT_BUTTON, lambda e: self._on_place_mark())
            self.btn_goto.Bind(wx.EVT_BUTTON, lambda e: self._goto_selected_mark())
            self.btn_rename.Bind(wx.EVT_BUTTON, lambda e: self._on_rename())
            self.btn_delete.Bind(wx.EVT_BUTTON, lambda e: self._on_delete())
            self.lst_marks.Bind(wx.EVT_LISTBOX, self._on_mark_select)
            self.lst_marks.Bind(wx.EVT_LISTBOX_DCLICK, self._on_mark_activate)
            # Invio/clic sull'elenco: gestiti SULLA lista (più affidabile del solo CHAR_HOOK).
            self.lst_marks.Bind(wx.EVT_KEY_DOWN, self._on_marks_key)
            self.lst_marks.Bind(wx.EVT_LEFT_UP, self._on_marks_click)
            self.Bind(wx.EVT_CHAR_HOOK, self._on_char)
            self.Bind(wx.EVT_BUTTON, self._on_cancel_button, id=wx.ID_CANCEL)
            self.Bind(wx.EVT_CLOSE, self._on_close)
            # Evita che Invio attivi un pulsante "default" diverso da quello col focus.
            try:
                self.SetAffirmativeId(wx.ID_NONE)
            except Exception:
                pass
            try:
                self.SetDefaultItem(None)
            except Exception:
                pass
            # Ctrl+Alt+V: in wx l'accelerator manda EVT_MENU, non EVT_BUTTON.
            try:
                id_ref = wx.NewIdRef()
                paste_id = id_ref.GetId() if hasattr(id_ref, "GetId") else int(id_ref)
            except Exception:
                paste_id = wx.NewId()
            self._id_paste = paste_id
            self.Bind(wx.EVT_MENU, lambda e: self._paste_from_clipboard(), id=paste_id)
            try:
                accel = wx.AcceleratorTable(
                    [(wx.ACCEL_CTRL | wx.ACCEL_ALT, ord("V"), paste_id)]
                )
                self.SetAcceleratorTable(accel)
            except Exception:
                log.exception("AcceleratorTable paste")
            try:
                self._enable_file_drop()
            except Exception:
                log.exception("file drop")

            self._end_timer = wx.Timer(self)
            self.Bind(wx.EVT_TIMER, self._on_watch_end, self._end_timer)
            self._end_timer.Start(400)

            if self._path and os.path.isfile(self._path):
                wx.CallAfter(self._load_path, self._path, ask_resume=True)
            else:
                self._refresh_marks()
                wx.CallAfter(self._announce_ready)

        def _announce_ready(self):
            try:
                self.btn_paste.SetFocus()
            except Exception:
                pass
            self._say(
                "Riproduttore pronto. "
                "Questa finestra resta a sé. Alt+Tab torna alla finestra principale. "
                "Tab passa al controllo dopo, Maiusc+Tab a quello prima. "
                "La lettera S, oppure un clic sullo stato, dice il punto in cui sei "
                "e il nome del file. Se nel file ci sono titolo e autore, li dice anche. "
                "Due volte di seguito copia lo Stato. "
                "La lettera B, oppure un clic sulla scheda, dice la scheda. "
                "Due volte di seguito copia la scheda. "
                "La scheda dice il nome del file, sempre. "
                "Se nel file ci sono titolo e autore, li dice anche. "
                "Non dice Cerco il brano da sola. "
                "Invio sul pulsante Riconosci il brano, o un clic, prova a dire titolo e autore, "
                "se ci sono la chiave AcoustID, fpcalc e la rete. "
                "Di solito resta spento. Il pulsante non ha una lettera Alt. "
                "Invio sul pulsante Metti segnalibro, o un clic, salva il punto in cui sei. "
                "Pausa e Ferma non lo creano da soli. Il pulsante non ha una lettera Alt. "
                "Un secondo riproduttore si apre accanto: quello che suonava va in pausa. "
                "Ctrl+T ne apre un altro, vuoto. "
                "Invio sulla voce Riproduttore audio/video in Strumenti, o un clic, fa la stessa cosa. "
                "Quello in cui stai resta com'è. "
                "Per passare all'altro, Ctrl+Tab passa al successivo. "
                "Ctrl+Maiusc+Tab torna al precedente. Vale solo mentre sei già in RTAD. "
                "Un clic sulla finestra, o sulla sua icona nella barra di Windows, porta davanti quella. "
                "Alt+Tab resta quello di Windows. "
                "Trascina un audio o un video, oppure Control+Alt+V, "
                "oppure Invio su Incolla o su Sfoglia."
            )

        def _say(self, text: str):
            self._notice_token = getattr(self, "_notice_token", 0) + 1
            self.lbl_status.SetLabel(text)
            try:
                self.lbl_status.Wrap(700)
            except Exception:
                pass
            try:
                self._speaker(text)
            except Exception:
                pass

        def _say_where(self):
            self._settle_natural_end()
            pos = max(0.0, float(self._position() or 0))
            where = clip.speak_position(pos)
            total = float(self._preview_dur or 0)
            piece = self._piece
            if total <= 1 and piece is not None:
                try:
                    total = float(getattr(piece, "duration", 0) or 0)
                except Exception:
                    total = 0.0
            at_end = (
                not self._playing
                and not self._paused
                and total > 1
                and pos >= max(0.0, total - 1.5)
            )
            if pos < 0.5 and not self._playing and not self._paused:
                sentence = "Fermo. Sei all'inizio."
            elif at_end:
                sentence = (
                    "Fermo. La riproduzione è finita. "
                    f"Sei a {where}, su {clip.speak_duration(total)}."
                )
            else:
                if total > 1:
                    sentence = f"Sei a {where}, su {clip.speak_duration(total)}."
                else:
                    sentence = f"Sei a {where}."
                if self._paused:
                    sentence = "In pausa. " + sentence
                elif self._playing:
                    sentence = "In riproduzione. " + sentence
                else:
                    sentence = "Fermo. " + sentence
            short = track_short(self._card or {}, self._path or "", pos)
            if (
                getattr(self, "_speech_only", False)
                and (self._card or {}).get("heard") is not None
            ):
                short = ""
            if short:
                sentence = sentence + " " + short
            self._say(sentence)

        def _on_char(self, event):
            key = event.GetKeyCode()
            if key == wx.WXK_ESCAPE and not event.ControlDown() and not event.AltDown():
                self.Close()
                return
            # Prima di tutto: Control+Alt+V (anche con focus su pulsante o campo).
            if (
                event.ControlDown()
                and event.AltDown()
                and not event.ShiftDown()
                and key in (ord("V"), ord("v"))
            ):
                self._paste_from_clipboard()
                return
            focused = None
            try:
                focused = wx.Window.FindFocus()
            except Exception:
                focused = None
            in_text = isinstance(focused, wx.TextCtrl)
            on_marks = self._focus_is_marks(focused)
            if (
                key in (ord("S"), ord("s"))
                and not event.ControlDown()
                and not event.AltDown()
                and not event.ShiftDown()
                and not in_text
            ):
                self._on_status_click()
                return
            if (
                key in (ord("B"), ord("b"))
                and not event.ControlDown()
                and not event.AltDown()
                and not event.ShiftDown()
                and not in_text
            ):
                self._on_track_click()
                return
            if (
                key in (ord("P"), ord("p"))
                and event.AltDown()
                and not event.ControlDown()
                and not event.ShiftDown()
                and not in_text
            ):
                self._on_pause_from_button()
                return
            if key == wx.WXK_TAB and not event.ControlDown() and not event.AltDown():
                target = focused or self.FindFocus()
                if target is not None:
                    target.Navigate(
                        wx.NavigationKeyEvent.IsBackward
                        if event.ShiftDown()
                        else wx.NavigationKeyEvent.IsForward
                    )
                return
            session = bool(self._playing or self._paused)
            actively = bool(self._playing and self._player.is_playing())

            # Invio: SEMPRE sul controllo col focus (mai il default del dialogo).
            if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
                if in_text:
                    event.Skip()
                    return
                if focused is self.btn_stop:
                    self._suppress_auto_mark = False
                    self._on_stop()
                    return
                if focused is self.btn_pause:
                    self._suppress_auto_mark = False
                    self._on_pause_toggle()
                    return
                if focused is self.btn_mark:
                    self._on_place_mark()
                    return
                if focused is self.btn_paste:
                    self._paste_from_clipboard()
                    return
                if focused is self.btn_browse:
                    self._browse_file()
                    return
                if focused is self.btn_open:
                    self._open_from_path()
                    return
                if focused is self.btn_goto:
                    self._goto_selected_mark()
                    return
                if focused is self.btn_rename:
                    self._on_rename()
                    return
                if focused is self.btn_delete:
                    self._on_delete()
                    return
                if focused is self.btn_close:
                    self.Close()
                    return
                if on_marks or isinstance(focused, wx.ListBox):
                    self._goto_selected_mark()
                    return
                # Non Skip: altrimenti wx attiva un altro pulsante.
                return

            # Su/giù sull'elenco: lasciati alla lista (KEY_DOWN) o gestiti qui.
            if key in (wx.WXK_UP, wx.WXK_DOWN) and not in_text:
                if on_marks or isinstance(focused, wx.ListBox):
                    event.Skip()
                    return
                if actively:
                    self._nudge_vol(+_VOL_STEP if key == wx.WXK_UP else -_VOL_STEP)
                    return
                event.Skip()
                return

            # Sinistra/destra: seek = navigazione nel tempo → poi Pausa può salvare.
            if (
                not in_text
                and not on_marks
                and session
                and key in (wx.WXK_LEFT, wx.WXK_RIGHT)
            ):
                self._suppress_auto_mark = False
                self._seek(+_SEEK_STEP if key == wx.WXK_RIGHT else -_SEEK_STEP)
                return

            if key == wx.WXK_SPACE:
                # Sull'elenco segnalibri: Spazio = vai al mark (NON pausa).
                # NVDA spesso manda Spazio per "attivare": non deve creare segnalibri.
                if on_marks or isinstance(focused, wx.ListBox):
                    self._goto_selected_mark()
                    return
                if isinstance(
                    focused,
                    (wx.Button, wx.TextCtrl, wx.CheckBox, wx.RadioButton, wx.Choice),
                ):
                    event.Skip()
                    return
                self._on_pause_toggle()
                return
            if isinstance(
                focused, (wx.TextCtrl, wx.Button, wx.CheckBox, wx.RadioButton, wx.Choice)
            ):
                event.Skip()
                return
            event.Skip()

        def _focus_is_marks(self, focused) -> bool:
            if focused is None:
                return False
            if focused is self.lst_marks:
                return True
            try:
                if isinstance(focused, wx.ListBox) and focused.GetId() == self.lst_marks.GetId():
                    return True
            except Exception:
                pass
            try:
                parent = focused.GetParent() if focused else None
                if parent is self.lst_marks:
                    return True
            except Exception:
                pass
            return False

        def _on_marks_key(self, event):
            """Invio/Spazio sull'elenco = vai al segnalibro (mai Pausa/nuovo mark)."""
            key = event.GetKeyCode()
            if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER, wx.WXK_SPACE):
                self._goto_selected_mark()
                return
            if key in (wx.WXK_UP, wx.WXK_DOWN):
                # Muoviamo noi la selezione così coincide con ciò che si sente.
                try:
                    idx = int(self.lst_marks.GetSelection())
                except Exception:
                    idx = -1
                n = len(self._marks)
                if n <= 0:
                    event.Skip()
                    return
                if idx < 0:
                    idx = 0
                elif key == wx.WXK_DOWN:
                    idx = min(n - 1, idx + 1)
                else:
                    idx = max(0, idx - 1)
                self.lst_marks.SetSelection(idx)
                self._remember_sel(idx)
                return
            event.Skip()

        def _on_marks_click(self, event):
            """Clic: dopo che wx ha aggiornato la selezione, vai a QUELLA riga."""
            event.Skip()
            # Non usare HitTest (con scroll/NVDA prende spesso la riga sbagliata).
            wx.CallAfter(self._goto_after_list_click)

        def _goto_after_list_click(self):
            try:
                idx = int(self.lst_marks.GetSelection())
            except Exception:
                idx = -1
            if idx < 0 or idx >= len(self._marks):
                return
            self._remember_sel(idx)
            self._goto_selected_mark(force_idx=idx)

        def _set_pause_label(self, paused: bool = False) -> None:
            # Suona: Pausa. In pausa, o dopo Ferma su un punto: Riprendi. Prima: Ascolta.
            if self._playing and not self._paused:
                text, shown = "Pausa", "&Pausa"
            elif self._paused or self._stopped_here:
                text, shown = "Riprendi", "Riprendi"
            else:
                text, shown = "Ascolta", "Ascolta"
            try:
                self.btn_pause.SetLabel(shown)
                self.btn_pause.SetName(text)
            except Exception:
                pass

        def _resume_open(self) -> bool:
            dlg = getattr(self, "_resume_dlg", None)
            if dlg is None or getattr(self, "_resume_done", True):
                return False
            try:
                return bool(dlg.IsShown())
            except Exception:
                return False

        def _show_resume_again(self) -> None:
            dlg = getattr(self, "_resume_dlg", None)
            if dlg is None:
                return
            try:
                import rtad_foreground

                rtad_foreground.present_opened(dlg)
            except Exception:
                try:
                    dlg.Raise()
                except Exception:
                    pass
            msg = getattr(self, "_resume_msg", "") or ""
            if msg:
                self._say(msg)

        def _focus_controls(self):
            try:
                self.btn_pause.SetFocus()
            except Exception:
                pass

        def _focus_stop(self) -> None:
            try:
                self.btn_stop.SetFocus()
            except Exception:
                pass

        def _focus_marks(self) -> None:
            try:
                self.lst_marks.SetFocus()
            except Exception:
                pass

        def _remember_sel(self, idx: int) -> None:
            if idx < 0 or idx >= len(self._marks):
                return
            self._sel_mark_id = str(self._marks[idx].get("id") or "")

        def _index_for_mark_id(self, mark_id: str) -> int:
            want = str(mark_id or "")
            if not want:
                return -1
            for i, item in enumerate(self._marks):
                if str(item.get("id") or "") == want:
                    return i
            return -1

        def _selection_index(self) -> int:
            """Indice del segnalibro scelto: prima la riga evidenziata in elenco."""
            if not self._marks:
                return -1
            idx = -1
            try:
                idx = int(self.lst_marks.GetSelection())
            except Exception:
                idx = -1
            if 0 <= idx < len(self._marks):
                self._remember_sel(idx)
                return idx
            by_id = self._index_for_mark_id(self._sel_mark_id)
            if by_id >= 0:
                try:
                    self.lst_marks.SetSelection(by_id)
                except Exception:
                    pass
                return by_id
            return -1

        def _nav_marks(self, delta: int) -> None:
            """Solo con focus sull'elenco: muove la selezione (NVDA legge la riga)."""
            if not self._marks:
                self._say(MSG_NO_MARKS)
                return
            n = len(self._marks)
            try:
                idx = int(self.lst_marks.GetSelection())
            except Exception:
                idx = -1
            if idx < 0 or idx >= n:
                idx = self._selection_index()
            if idx < 0:
                idx = 0 if delta >= 0 else n - 1
            else:
                idx = max(0, min(n - 1, idx + int(delta)))
            try:
                self.lst_marks.SetSelection(idx)
                self._remember_sel(idx)
                label = mark_row_label(self._marks[idx])
                self.lbl_status.SetLabel(f"Segnalibro {idx + 1} di {n}: {label}")
            except Exception:
                pass

        def _clipboard_media_paths(self) -> list:
            paths = []
            if callable(self._clipboard_paths):
                try:
                    paths = list(self._clipboard_paths() or [])
                except Exception:
                    log.exception("clipboard_paths")
                    paths = []
            else:
                paths = _paths_from_clipboard_fallback()
            out = []
            for path in paths:
                path = (path or "").strip().strip('"')
                if not path or not os.path.isfile(path):
                    continue
                ext = os.path.splitext(path)[1].lower()
                if ext in _MEDIA_EXTS:
                    out.append(os.path.normpath(path))
            return out

        def _enable_file_drop(self):
            """Trascinamento col mouse = stesso effetto di Control+Alt+V."""

            class _Drop(wx.FileDropTarget):
                def __init__(self, owner):
                    super().__init__()
                    self._owner = owner

                def OnDropFiles(self, x, y, filenames):
                    try:
                        self._owner._apply_dropped_paths(filenames or [])
                    except Exception:
                        log.exception("OnDropFiles player")
                    return True

            targets = [self, self.txt_path, self.lst_marks, self.lbl_file, self.lbl_status]
            seen = set()
            for win in targets:
                if win is None:
                    continue
                wid = id(win)
                if wid in seen:
                    continue
                seen.add(wid)
                try:
                    win.SetDropTarget(_Drop(self))
                except Exception:
                    pass

        def _first_media_path(self, filenames) -> str:
            for path in filenames or []:
                path = (path or "").strip().strip('"')
                if not path:
                    continue
                try:
                    path = os.path.normpath(path)
                except Exception:
                    continue
                if not os.path.isfile(path):
                    continue
                ext = os.path.splitext(path)[1].lower()
                if ext in _MEDIA_EXTS:
                    return path
            return ""

        def _apply_dropped_paths(self, filenames):
            path = self._first_media_path(filenames)
            if not path:
                self._say(MSG_DROP_BAD)
                return
            try:
                self.txt_path.SetValue(path)
            except Exception:
                pass
            self._say(f"Trascinato: {os.path.basename(path)}.")
            self._load_path(path, ask_resume=True)

        def _paste_from_clipboard(self):
            paths = self._clipboard_media_paths()
            if not paths:
                self._say(MSG_CLIP_EMPTY)
                return
            path = paths[0]
            try:
                self.txt_path.SetValue(path)
            except Exception:
                pass
            self._say(
                f"Appunti: {os.path.basename(path)}. "
                "Come se l'avessi trascinato qui."
            )
            self._load_path(path, ask_resume=True)

        def _typed_path(self) -> str:
            try:
                return self.txt_path.GetValue().strip().strip('"')
            except Exception:
                return ""

        def _open_from_path(self):
            path = self._typed_path()
            if not path:
                self._say(MSG_NEED_FILE)
                try:
                    self.txt_path.SetFocus()
                except Exception:
                    pass
                return
            if not os.path.isfile(path):
                self._say("Quel percorso non è un file. Controlla e riprova.")
                try:
                    self.txt_path.SetFocus()
                except Exception:
                    pass
                return
            self._load_path(path, ask_resume=True)

        def _windows_file_dialog_class(self):
            """Sempre la FileDialog di Windows (non quella RTAD), come chiesto per il lettore."""
            try:
                import rtad_picker as picker

                native = getattr(picker, "_windows_file", None)
                if native is not None:
                    return native
            except Exception:
                log.exception("rtad_picker windows FileDialog")
            return wx.FileDialog

        def _browse_file(self):
            # CallAfter: evita conflitti col CHAR_HOOK / focus sul pulsante.
            wx.CallAfter(self._browse_file_now)

        def _browse_file_now(self):
            self._say(MSG_BROWSE)
            FileDlg = self._windows_file_dialog_class()
            parent = self
            try:
                dlg = FileDlg(
                    parent,
                    message="Scegli audio o video",
                    wildcard=_WILDCARD,
                    style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
                )
            except TypeError:
                dlg = FileDlg(
                    parent,
                    "Scegli audio o video",
                    "",
                    "",
                    _WILDCARD,
                    wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
                )
            except Exception:
                log.exception("FileDialog create")
                self._say(MSG_BROWSE_FAIL)
                return
            path = ""
            try:
                try:
                    dlg.CentreOnParent()
                except Exception:
                    pass
                try:
                    dlg.Raise()
                except Exception:
                    pass
                if dlg.ShowModal() != wx.ID_OK:
                    self._say("Scelta file annullata.")
                    return
                path = dlg.GetPath() or ""
            except Exception:
                log.exception("FileDialog ShowModal")
                self._say(MSG_BROWSE_FAIL)
                return
            finally:
                try:
                    dlg.Destroy()
                except Exception:
                    pass
            if not path:
                self._say(MSG_NEED_FILE)
                return
            try:
                self.txt_path.SetValue(path)
            except Exception:
                pass
            self._say(f"Scelto: {os.path.basename(path)}.")
            self._load_path(path, ask_resume=True)

        def _set_track_label(self, text: str, speak: bool) -> None:
            try:
                self.lbl_track.SetLabel(text)
                self.lbl_track.Wrap(700)
            except Exception:
                pass
            try:
                self.Layout()
                self._panel.FitInside()
            except Exception:
                pass
            if speak:
                try:
                    self._speaker(text)
                except Exception:
                    pass

        def _say_track(self) -> None:
            try:
                text = " ".join((self.lbl_track.GetLabel() or "").split())
            except Exception:
                text = ""
            if not text:
                text = MSG_TRACK_NONE
            try:
                self._speaker(text)
            except Exception:
                pass

        def _double(self, name: str) -> bool:
            now = time.time()
            last = float(getattr(self, name, 0) or 0)
            setattr(self, name, now)
            return (now - last) < _DOUBLE_SEC

        def _notice(self, text: str) -> None:
            import wx

            try:
                previous = self.lbl_status.GetLabel()
            except Exception:
                previous = ""
            self._say(text)
            token = self._notice_token

            def restore(expected=token, prev=previous):
                if not self._open or self._notice_token != expected:
                    return
                try:
                    self.lbl_status.SetLabel(prev)
                    self.lbl_status.Wrap(700)
                except Exception:
                    pass

            wx.CallLater(2000, restore)

        def _copy_text(self, text: str, notice: str) -> None:
            import wx

            payload = " ".join((text or "").split())
            if not payload:
                self._notice(MSG_COPY_FAIL)
                return
            ok = False
            try:
                if wx.TheClipboard.Open():
                    try:
                        wx.TheClipboard.SetData(wx.TextDataObject(payload))
                        ok = True
                    finally:
                        wx.TheClipboard.Close()
            except Exception:
                ok = False
            self._notice(notice if ok else MSG_COPY_FAIL)

        def _on_status_click(self) -> None:
            if self._double("_tap_s"):
                try:
                    text = self.lbl_status.GetLabel()
                except Exception:
                    text = ""
                self._copy_text(text, MSG_STATUS_COPIED)
                return
            self._say_where()

        def _on_track_click(self) -> None:
            if self._double("_tap_b"):
                try:
                    text = self.lbl_track.GetLabel()
                except Exception:
                    text = ""
                self._copy_text(text, MSG_TRACK_COPIED)
                return
            self._say_track()

        def _pause_for_other(self) -> None:
            """Un'altra finestra parte: questa va in pausa, senza un segnalibro nuovo."""
            pos = float(self._position() or 0)
            try:
                self._player.pause()
            except Exception:
                pass
            self._play_pos = pos
            self._playing = False
            self._paused = True
            self._set_pause_label(paused=True)
            try:
                self.lbl_status.SetLabel("In pausa.")
                self.lbl_status.Wrap(700)
            except Exception:
                pass

        def _pause_others(self) -> bool:
            return pause_other_players(self._owner, self)

        def _refresh_track_line(self, speak: bool) -> None:
            if not self._path or not self._card:
                return
            if self._acoust_busy:
                return
            if (
                getattr(self, "_speech_only", False)
                and (self._card or {}).get("heard") is not None
            ):
                phrase = track_phrase(self._card, self._path, self._position())
                if phrase != self._card_spoken:
                    self._card_spoken = phrase
                    self._set_track_label(phrase, speak=speak)
                return
            phrase = track_phrase(self._card, self._path, self._position())
            if not phrase or phrase == self._card_spoken:
                return
            self._card_spoken = phrase
            self._set_track_label(phrase, speak=speak)

        def _mark_heard(self, segments, start, end, title, artist, unknown) -> None:
            mid = (float(start) + float(end)) / 2 if end > start else float(start)
            for seg in segments:
                try:
                    left = float(seg.get("start") or 0)
                    right = float(seg.get("end") or 0)
                except (TypeError, ValueError):
                    continue
                if left - 0.05 <= mid < right:
                    seg["title"] = title
                    seg["artist"] = artist
                    if unknown:
                        seg["unknown"] = True
                    else:
                        seg.pop("unknown", None)
                    return
            segments.append(
                {
                    "start": float(start),
                    "end": float(end),
                    "title": title,
                    "artist": artist,
                    "unknown": bool(unknown),
                }
            )

        def _on_recognize(self) -> None:
            """Solo su questo pulsante. All'apertura il riconoscimento resta spento."""
            if not self._path or self._piece is None:
                self._say(MSG_NEED_FILE)
                return
            if self._acoust_busy:
                self._say(MSG_TRACK_SEARCH)
                return
            try:
                import rtad_acoustid
            except Exception:
                self._say("Il riconoscimento non è disponibile.")
                return
            if not rtad_acoustid.keys_ready():
                self._say(MSG_TRACK_NOKEY)
                return
            if not rtad_acoustid.fpcalc_exe():
                self._say(MSG_TRACK_NOFPCALC)
                return
            if not self._maybe_acoustid(True):
                self._say("Il riconoscimento non è partito. La scheda dice il nome del file.")

        def _maybe_acoustid(self, force: bool) -> bool:
            """Parte solo se force è vero: il pulsante Riconosci il brano."""
            if not force:
                return False
            try:
                import rtad_acoustid
            except Exception:
                return False
            if not rtad_acoustid.can_lookup() or not self._path or self._piece is None:
                return False
            phrase = track_phrase(self._card or {}, self._path, self._position())
            if phrase.startswith(("Adesso:", "Titolo:", MSG_SERVICE_SAYS)) and not force:
                return False
            if phrase.startswith(MSG_TRACK_UNKNOWN) and not force:
                return False
            if phrase.startswith((MSG_TRACK_OFFLINE, MSG_TRACK_BADKEY, MSG_TRACK_BUSY)) and not force:
                if time.time() < float(self._acoust_retry_after or 0):
                    return False
            if self._acoust_busy and not force:
                return False
            self._acoust_token += 1
            token = self._acoust_token
            self._acoust_busy = True
            card = dict(self._card or {})
            card.pop("acoust_note", None)
            self._card = card
            searching = _ensure_filename(MSG_TRACK_SEARCH, self._path)
            self._card_spoken = searching
            self._set_track_label(searching, speak=True)
            path = self._path
            sec = float(self._position() or 0)
            info = {"segments": list(card.get("segments") or [])}
            try:
                dur = float(self._piece.duration or 0)
            except Exception:
                dur = 0.0

            def work():
                try:
                    result = rtad_acoustid.identify(path, sec, info, dur)
                except Exception:
                    log.exception("acoustid")
                    result = {"offline": True, "start": sec, "end": sec}
                wx.CallAfter(self._apply_acoust, token, path, result)

            threading.Thread(target=work, daemon=True).start()
            return True

        def _apply_acoust(self, token: int, path: str, result: dict) -> None:
            if not self._open or token != self._acoust_token or path != self._path:
                return
            self._acoust_busy = False
            result = result or {}
            info = dict(self._card or {})
            start = float(result.get("start") or 0)
            end = float(result.get("end") or 0)
            try:
                file_dur = float(self._piece.duration or 0)
            except Exception:
                file_dur = 0.0
            note = ""
            if result.get("badkey"):
                note = MSG_TRACK_BADKEY
                self._acoust_retry_after = time.time() + 60
            elif result.get("busy"):
                note = MSG_TRACK_BUSY
                self._acoust_retry_after = time.time() + 20
            elif result.get("offline"):
                note = MSG_TRACK_OFFLINE
                self._acoust_retry_after = time.time() + 20
            if note:
                info["acoust_note"] = note
                info.pop("heard", None)
            elif result.get("miss") or not (result.get("title") or result.get("artist")):
                info.pop("acoust_note", None)
                info["heard"] = {
                    "miss": True,
                    "start": start,
                    "end": end or file_dur,
                    "title": "",
                    "artist": "",
                }
            else:
                info.pop("acoust_note", None)
                info["heard"] = {
                    "miss": False,
                    "start": start,
                    "end": end or file_dur,
                    "title": str(result.get("title") or ""),
                    "artist": str(result.get("artist") or ""),
                }
            self._card = info
            self._card_spoken = ""
            self._refresh_track_line(speak=True)

        def _apply_card(self, path: str, info: dict) -> None:
            if not self._open or path != self._path:
                return
            self._card = info or {}
            self._speech_only = False
            self._refresh_track_line(speak=not self._resume_open())

        def _read_card_async(self, path: str) -> None:
            def work():
                try:
                    info = read_track_card(path)
                except Exception:
                    log.exception("track card")
                    info = {}
                wx.CallAfter(self._apply_card, path, info)

            threading.Thread(target=work, daemon=True).start()

        def _load_path(self, path: str, ask_resume: bool = False):
            self._acoust_token += 1
            self._acoust_busy = False
            self._speech_only = False
            self._halt(clear_preview=True)
            piece, err = clip.load_piece(path)
            if piece is None:
                self._card = {}
                self._card_spoken = MSG_TRACK_NONE
                self._set_track_label(MSG_TRACK_NONE, speak=False)
                self._say(err or MSG_NEED_FILE)
                return
            self._path = path
            self._piece = piece
            self._stopped_here = False
            self._speech_only = False
            self._card = {}
            self._card_spoken = MSG_TRACK_READING
            self._set_track_label(MSG_TRACK_READING, speak=True)
            self._read_card_async(path)
            try:
                self.txt_path.SetValue(path)
            except Exception:
                pass
            self.lbl_file.SetLabel(os.path.basename(path))
            self._refresh_marks()
            self._close_resume_dlg()
            start = 0.0
            if ask_resume:
                mark = last_mark(self._config_dir, path)
                if mark and float(mark.get("sec") or 0) > 0.5:
                    self._ask_resume(mark)
                    return
            self._prepare_and_play(start)

        def _close_resume_dlg(self) -> None:
            dlg = getattr(self, "_resume_dlg", None)
            self._resume_dlg = None
            self._resume_done = True
            if dlg is None:
                return
            try:
                dlg.Destroy()
            except Exception:
                pass

        def _ask_resume(self, mark: dict) -> None:
            import wx

            sec = float(mark.get("sec") or 0)
            pos = clip.speak_position(sec)
            name = str(mark.get("name") or "")
            auto = bool(mark.get("auto_name"))
            if name and not auto and name != format_clock(sec):
                msg = MSG_RESUME_ASK_NAMED.format(pos=pos, name=name)
            else:
                msg = MSG_RESUME_ASK.format(pos=pos)
            self._resume_msg = msg
            self._say(msg)
            dlg = _ResumeAsk(
                self,
                title="Riprendere la riproduzione?",
                style=wx.DEFAULT_DIALOG_STYLE,
            )
            panel = wx.Panel(dlg)
            box = wx.BoxSizer(wx.VERTICAL)
            label = wx.StaticText(panel, label=msg)
            label.Wrap(520)
            box.Add(label, 0, wx.ALL | wx.EXPAND, 12)
            row = wx.BoxSizer(wx.HORIZONTAL)
            btn_yes = wx.Button(panel, wx.ID_YES, "Riprendi da lì")
            btn_no = wx.Button(panel, wx.ID_NO, "Dall'inizio")
            row.Add(btn_yes, 0, wx.RIGHT, 8)
            row.Add(btn_no, 0)
            box.Add(row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
            panel.SetSizer(box)
            outer = wx.BoxSizer(wx.VERTICAL)
            outer.Add(panel, 1, wx.EXPAND)
            dlg.SetSizerAndFit(outer)
            dlg.SetEscapeId(wx.ID_NO)
            self._resume_dlg = dlg
            self._resume_done = False

            def finish(start_sec: float):
                if getattr(self, "_resume_done", False):
                    return
                self._resume_done = True
                self._resume_dlg = None
                try:
                    dlg.Destroy()
                except Exception:
                    pass
                if self._open:
                    self._prepare_and_play(start_sec)

            def on_close(evt):
                evt.Skip()
                if getattr(self, "_resume_done", False):
                    return
                self._resume_done = True
                self._resume_dlg = None
                if self._open:
                    wx.CallAfter(self._prepare_and_play, 0.0)

            btn_yes.Bind(wx.EVT_BUTTON, lambda e: finish(sec))
            btn_no.Bind(wx.EVT_BUTTON, lambda e: finish(0.0))
            dlg.Bind(wx.EVT_CLOSE, on_close)
            dlg.Show()
            try:
                dlg.Raise()
                btn_yes.SetFocus()
            except Exception:
                pass

        def _begin_prepare(self) -> tuple[int, threading.Event]:
            """Nuova preparazione: invalida quelle in corso e restituisce (gen, cancel)."""
            try:
                self._cancel.set()
            except Exception:
                pass
            self._cancel = threading.Event()
            self._play_gen += 1
            self._listen_busy = True
            return self._play_gen, self._cancel

        def _prepare_and_play(self, start_sec: float, stay_on_marks: bool = False):
            if self._piece is None:
                return
            gen, cancel = self._begin_prepare()
            preparing = "Preparazione ascolto…"
            if self._pause_others():
                preparing = f"{MSG_OTHER_PAUSED} {preparing}"
            self._say(preparing)
            dest = os.path.join(
                tempfile.gettempdir(),
                f"rtad_player_{os.getpid()}_{int(time.time() * 1000)}.wav",
            )

            def work():
                ok, phrase = clip.preview_wav(
                    self._piece, dest, cancel=cancel, head_only=False
                )
                wx.CallAfter(
                    self._after_prepare,
                    ok,
                    phrase,
                    dest,
                    start_sec,
                    stay_on_marks,
                    gen,
                )

            threading.Thread(target=work, daemon=True).start()

        def _after_prepare(
            self, ok, phrase, dest, start_sec, stay_on_marks=False, gen=0
        ):
            # Risultato vecchio (es. dopo un salto a segnalibro): scarta.
            if gen and gen != self._play_gen:
                try:
                    if os.path.isfile(dest):
                        os.remove(dest)
                except Exception:
                    pass
                return
            self._listen_busy = False
            if not self._open:
                try:
                    if os.path.isfile(dest):
                        os.remove(dest)
                except Exception:
                    pass
                return
            if not ok or not os.path.isfile(dest):
                self._say(phrase or MSG_LISTEN_FAIL)
                return
            if self._preview and self._preview != dest:
                try:
                    if os.path.isfile(self._preview):
                        os.remove(self._preview)
                except Exception:
                    pass
            self._preview = dest
            self._preview_dur = clip._wav_duration(dest)
            self._preview_origin = 0.0
            self._player.set_volume(self._listen_vol)
            dur = float(self._preview_dur or 0)
            start = max(0.0, float(start_sec or 0))
            if dur > 0:
                start = min(start, max(0.0, dur - 0.05))
            if not self._player.play(dest, from_sec=start, vol=self._listen_vol):
                self._say(MSG_LISTEN_FAIL)
                return
            self._playing = True
            self._paused = False
            self._stopped_here = False
            self._play_pos = start
            self._set_pause_label(paused=False)
            # Se eravamo in un salto a segnalibro, NON riabilitare qui i mark automatici:
            # altrimenti uno Spazio di NVDA crea subito un segnalibro nuovo.
            if not stay_on_marks:
                self._suppress_auto_mark = False
            if stay_on_marks:
                self._focus_marks()
            else:
                self._focus_controls()
            if start > 0.15:
                self._say(MSG_RESUME_AT.format(pos=clip.speak_position(start)))
            else:
                self._say(MSG_PLAYING if not phrase else f"{phrase} {MSG_PLAYING}")

        def _natural_end_sec(self) -> float | None:
            """Se l'audio è arrivato in fondo da solo, il secondo finale. Altrimenti None."""
            if not self._open or not self._playing or self._paused or self._listen_busy:
                return None
            try:
                if self._player.is_playing():
                    return None
            except Exception:
                return None
            origin = float(self._preview_origin or 0)
            wav_dur = 0.0
            try:
                wav_dur = float(self._player.duration_sec() or 0)
            except Exception:
                wav_dur = 0.0
            if wav_dur <= 1.0:
                wav_dur = float(self._preview_dur or 0)
            if wav_dur <= 1.0:
                return None
            try:
                heard = float(self._player.position_sec() or 0)
            except Exception:
                heard = 0.0
            # Thread fermo a metà (pausa, stop, salto): non è la fine del file.
            if heard < max(0.0, wav_dur - 1.5):
                return None
            if origin <= 0.01:
                shown = float(self._preview_dur or 0)
                if shown > 1.0:
                    return shown
            return origin + wav_dur

        def _settle_natural_end(self) -> bool:
            """A fine file: il punto diventa la durata. Nessun segnalibro sul punto di prima."""
            end = self._natural_end_sec()
            if end is None:
                return False
            self._play_pos = float(end)
            self._playing = False
            self._paused = False
            self._set_pause_label(paused=False)
            return True

        def _on_watch_end(self, event=None):
            if not self._open:
                return
            ended = self._settle_natural_end()
            self._refresh_track_line(speak=not ended and not self._resume_open())
            if ended:
                self._say_where()

        def _position(self) -> float:
            """Orario nel file originale (tiene conto se il wav inizia a un segnalibro)."""
            origin = float(self._preview_origin or 0)
            if self._playing and self._player.is_playing():
                return origin + float(self._player.position_sec() or 0)
            if self._paused:
                return float(self._play_pos or 0)
            return float(self._play_pos or 0)

        def _on_place_mark(self):
            """Solo su questo pulsante. Pausa e Ferma non creano il segnalibro."""
            if not self._path or not os.path.isfile(self._path):
                self._say(MSG_NEED_FILE)
                return
            pos = float(self._position() or 0)
            if pos <= 0.2:
                self._say(MSG_MARK_AT_START)
                return
            item = add_mark(self._config_dir, self._path, pos)
            self._refresh_marks(select_id=str(item.get("id") or ""))
            try:
                self._panel.ScrollChildIntoView(self.lst_marks)
            except Exception:
                pass
            self._say(MSG_MARK_SAVED.format(pos=clip.speak_position(float(item["sec"]))))

        def _clear_suppress_auto_mark(self) -> None:
            self._suppress_auto_mark = False

        def _stop_audio_no_mark(self) -> None:
            """Ferma l'audio senza creare segnalibri."""
            try:
                if self._player.is_playing() or self._player.is_open():
                    self._player.pause()
            except Exception:
                pass
            self._playing = False
            self._paused = False

        def _full_preview_ready(self, need_sec: float = 0.0) -> bool:
            """True se in cache c'è il wav del FILE INTERO che copre need_sec."""
            if not self._preview or not os.path.isfile(self._preview):
                return False
            if float(self._preview_origin or 0) > 0.01:
                return False
            dur = float(self._preview_dur or 0) or float(
                clip._wav_duration(self._preview) or 0
            )
            self._preview_dur = dur
            if dur <= 1.0:
                return False
            if need_sec >= max(0.05, dur - 0.05):
                return False
            return True

        def _play_full_at(self, sec: float) -> bool:
            """Riproduce dal secondo sec sul wav del file intero (stessa timeline)."""
            sec = max(0.0, float(sec or 0))
            if not self._full_preview_ready(sec):
                return False
            self._just_paused_other = self._pause_others()
            if not self._player.play(
                self._preview, from_sec=sec, vol=self._listen_vol
            ):
                return False
            self._preview_origin = 0.0
            self._playing = True
            self._paused = False
            self._stopped_here = False
            self._play_pos = sec
            self._set_pause_label(paused=False)
            return True

        def _on_pause_from_button(self):
            """Invio/clic su Pausa/Riprendi. Il segnalibro si mette a parte."""
            self._on_pause_toggle()

        def _on_stop_from_button(self):
            """Invio/clic su Ferma. Il segnalibro si mette a parte."""
            self._on_stop()

        def _on_pause_toggle(self, stay_on_list: bool = False):
            if self._resume_open():
                self._show_resume_again()
                return
            if self._listen_busy:
                return
            # Audio già in fondo: non è una pausa, e non nasce un segnalibro.
            if self._settle_natural_end():
                self._say_where()
                return
            # Pausa anche se il flag e il thread non coincidono un attimo.
            if self._playing or self._player.is_playing():
                # Orario nel FILE (con offset se si era saltati a un segnalibro).
                pos = float(self._position() or 0)
                try:
                    if self._player.is_playing():
                        self._player.pause()
                    else:
                        self._player.pause()
                except Exception:
                    pass
                self._play_pos = pos
                self._playing = False
                self._paused = True
                self._stopped_here = False
                self._set_pause_label(paused=True)
                self._say(MSG_PAUSED_AT.format(pos=clip.speak_position(pos)))
                if stay_on_list:
                    self._focus_marks()
                else:
                    self._focus_controls()
                return
            if self._paused:
                # Riprendi: solo da qui si riparte dopo una pausa.
                if self._preview and os.path.isfile(self._preview):
                    origin = float(self._preview_origin or 0)
                    # Nel wav in cache l'orario è relativo all'inizio del pezzo.
                    rel = max(0.0, float(self._play_pos or 0) - origin)
                    ok = self._player.resume()
                    if not ok:
                        ok = self._player.play(
                            self._preview,
                            from_sec=rel,
                            vol=self._listen_vol,
                        )
                    if ok:
                        self._playing = True
                        self._paused = False
                        self._set_pause_label(paused=False)
                        resumed = MSG_RESUME_AT.format(
                            pos=clip.speak_position(self._play_pos)
                        )
                        if self._pause_others():
                            resumed = f"{MSG_OTHER_PAUSED} {resumed}"
                        self._say(resumed)
                        if stay_on_list:
                            self._focus_marks()
                        else:
                            self._focus_controls()
                        return
                self._say(MSG_LISTEN_FAIL)
                return
            if self._path and self._piece is not None and self._preview:
                start = float(self._play_pos or 0) if self._stopped_here else 0.0
                self._stopped_here = False
                self._prepare_and_play(start)
                return
            if self._path and os.path.isfile(self._path):
                self._load_path(self._path, ask_resume=False)
                return
            self._say(MSG_NEED_FILE)

        def _soft_halt(self) -> None:
            """Ferma l'audio tenendo il path del preview (serve ai segnalibri)."""
            try:
                if self._player.is_playing():
                    self._player.pause()
                elif getattr(self._player, "is_open", lambda: False)():
                    self._player.pause()
            except Exception:
                try:
                    self._player.stop()
                except Exception:
                    pass

        def _on_stop(self):
            if self._resume_open():
                self._show_resume_again()
                return
            if self._listen_busy:
                return
            # Audio già in fondo: resta sulla durata, senza segnalibro e senza tornare a zero.
            if self._settle_natural_end():
                self._say_where()
                self._focus_stop()
                return
            # Già fermo (non in pausa): solo avviso, nessun segnalibro nuovo.
            if (not self._playing) and (not self._paused):
                try:
                    if self._player.is_playing():
                        self._soft_halt()
                except Exception:
                    pass
                self._say(MSG_ALREADY_IDLE)
                self._focus_stop()
                return
            pos = float(self._position() or 0)
            self._soft_halt()
            self._playing = False
            self._paused = False
            self._play_pos = pos
            self._stopped_here = True
            self._set_pause_label(paused=False)
            if pos > 0.2:
                self._say(MSG_STOPPED_AT.format(pos=clip.speak_position(pos)))
            else:
                self._say("Fermo.")
            # Resta su Ferma: un altro Invio/clic dice «Già fermo».
            self._focus_stop()

        def _seek(self, delta: float):
            # Frecce orizzontali = mi muovo nel tempo. Il segnalibro si mette col pulsante.
            self._suppress_auto_mark = False
            was_paused = bool(self._paused)
            media = max(0.0, self._position() + float(delta))
            # Sempre sulla timeline del file intero.
            if not self._full_preview_ready(media):
                self._prepare_and_play(media, stay_on_marks=False)
                return
            dur = float(self._preview_dur or 0)
            rel = min(media, max(0.0, dur - 0.05)) if dur > 0 else media
            want_play = bool(self._playing and self._player.is_playing())
            if not self._player.seek(rel, play=want_play):
                return
            self._preview_origin = 0.0
            self._play_pos = rel
            if want_play:
                self._playing = True
                self._paused = False
                self._set_pause_label(paused=False)
            elif was_paused:
                self._paused = True
                self._playing = False
                self._set_pause_label(paused=True)
            self._say(clip.speak_position(self._play_pos))

        def _nudge_vol(self, delta: int):
            self._listen_vol = clip._clamp_listen_vol(self._listen_vol + int(delta))
            self._player.set_volume(self._listen_vol)
            self._say(f"Volume {self._listen_vol} percento.")

        def _refresh_marks(self, select_id: str = ""):
            keep_id = str(select_id or self._sel_mark_id or "")
            if not keep_id:
                cur = self._selected_mark()
                if cur:
                    keep_id = str(cur.get("id") or "")
            self._marks = list_marks(self._config_dir, self._path) if self._path else []
            self.lst_marks.Clear()
            if not self._marks:
                self._sel_mark_id = ""
                self.lst_marks.Append(MSG_NO_MARKS)
                return
            select_at = 0
            found = False
            for index, item in enumerate(self._marks):
                self.lst_marks.Append(mark_row_label(item))
                if keep_id and str(item.get("id") or "") == keep_id:
                    select_at = index
                    found = True
            if not found and keep_id:
                # Nuovo segnalibro appena aggiunto: tieni l'id passato.
                select_at = min(select_at, len(self._marks) - 1)
            self.lst_marks.SetSelection(select_at)
            self._remember_sel(select_at)

        def _on_mark_select(self, event=None):
            idx = -1
            if event is not None:
                try:
                    idx = int(event.GetSelection())
                except Exception:
                    idx = -1
                event.Skip()
            if idx < 0:
                try:
                    idx = int(self.lst_marks.GetSelection())
                except Exception:
                    idx = -1
            if 0 <= idx < len(self._marks):
                self._remember_sel(idx)

        def _on_mark_activate(self, event=None):
            """Doppio clic: riparte dal segnalibro cliccato, non dal primo."""
            idx = -1
            if event is not None:
                try:
                    idx = int(event.GetSelection())
                except Exception:
                    idx = -1
                try:
                    event.Skip()
                except Exception:
                    pass
            if 0 <= idx < len(self._marks):
                try:
                    self.lst_marks.SetSelection(idx)
                except Exception:
                    pass
                self._remember_sel(idx)
            self._goto_selected_mark(force_idx=idx if idx >= 0 else None)

        def _selected_mark(self) -> dict | None:
            if not self._marks:
                return None
            idx = self._selection_index()
            if idx < 0 or idx >= len(self._marks):
                return None
            return self._marks[idx]

        def _resolve_mark_index(self, force_idx=None) -> int:
            """Indice della riga da attivare (clic / Invio / selezione)."""
            if not self._marks:
                return -1
            idx = -1
            if force_idx is not None:
                try:
                    idx = int(force_idx)
                except Exception:
                    idx = -1
            if 0 <= idx < len(self._marks):
                return idx
            try:
                idx = int(self.lst_marks.GetSelection())
            except Exception:
                idx = -1
            if 0 <= idx < len(self._marks):
                return idx
            return self._selection_index()

        def _prepare_mark_at(
            self,
            start_sec: float,
            stay_on_marks: bool = True,
            announce: str = "",
            gen: int = 0,
            cancel=None,
        ):
            """Estrae dal file sorgente DAL secondo del segnalibro e riproduce."""
            if self._piece is None:
                self._say(MSG_NEED_FILE)
                return
            if not gen:
                gen, cancel = self._begin_prepare()
            if cancel is None:
                cancel = self._cancel
            if announce:
                self._say(announce + " Preparazione dal file…")
            else:
                self._say("Preparazione ascolto dal segnalibro…")
            dest = os.path.join(
                tempfile.gettempdir(),
                f"rtad_player_mark_{os.getpid()}_{int(time.time() * 1000)}.wav",
            )
            start = max(0.0, float(start_sec or 0))

            def work():
                ok, phrase = clip.preview_wav_from(
                    self._piece, dest, start, cancel=cancel
                )
                wx.CallAfter(
                    self._after_prepare_mark,
                    ok,
                    phrase,
                    dest,
                    start,
                    stay_on_marks,
                    announce,
                    gen,
                )

            threading.Thread(target=work, daemon=True).start()

        def _after_prepare_mark(
            self,
            ok,
            phrase,
            dest,
            mark_sec,
            stay_on_marks=True,
            announce="",
            gen=0,
        ):
            if gen and gen != self._play_gen:
                try:
                    if os.path.isfile(dest):
                        os.remove(dest)
                except Exception:
                    pass
                return
            self._listen_busy = False
            if not self._open:
                try:
                    if os.path.isfile(dest):
                        os.remove(dest)
                except Exception:
                    pass
                return
            if not ok or not os.path.isfile(dest):
                self._say(phrase or MSG_LISTEN_FAIL)
                return
            if self._preview and self._preview != dest:
                try:
                    if os.path.isfile(self._preview):
                        os.remove(self._preview)
                except Exception:
                    pass
            self._preview = dest
            self._preview_dur = clip._wav_duration(dest)
            # Il wav INIZIA al segnalibro: offset = mark_sec, play da 0.
            self._preview_origin = float(mark_sec or 0)
            if not self._player.play(dest, from_sec=0.0, vol=self._listen_vol):
                self._say(MSG_LISTEN_FAIL)
                return
            self._playing = True
            self._paused = False
            self._play_pos = float(mark_sec or 0)
            self._set_pause_label(paused=False)
            if stay_on_marks:
                self._focus_marks()
            else:
                self._focus_controls()
            spoken = clip.speak_position(mark_sec)
            parts = []
            if announce:
                parts.append(announce.rstrip("."))
            parts.append(f"Audio da {spoken}")
            if phrase:
                parts.append(phrase)
            self._say(". ".join(parts) + ".")

        def _goto_selected_mark(self, force_idx=None):
            if not self._path:
                self._say(MSG_NEED_FILE)
                return
            # 1) Capire QUALE riga ha scelto l'utente (prima di ricaricare).
            idx_ui = -1
            if force_idx is not None:
                try:
                    idx_ui = int(force_idx)
                except Exception:
                    idx_ui = -1
            if idx_ui < 0:
                try:
                    idx_ui = int(self.lst_marks.GetSelection())
                except Exception:
                    idx_ui = -1
            want_id = ""
            if 0 <= idx_ui < len(self._marks):
                want_id = str(self._marks[idx_ui].get("id") or "")
            elif self._sel_mark_id:
                want_id = str(self._sel_mark_id)

            # 2) Ricarica da disco e riposiziona sulla STESSA id.
            fresh = list_marks(self._config_dir, self._path)
            if not fresh:
                self._marks = []
                self._refresh_marks()
                self._say(MSG_NO_MARKS)
                return
            self._marks = fresh
            idx = self._index_for_mark_id(want_id)
            if idx < 0 and 0 <= idx_ui < len(self._marks):
                idx = idx_ui
            if idx < 0:
                idx = 0
            self._refresh_marks(select_id=str(self._marks[idx].get("id") or ""))
            idx = self._index_for_mark_id(str(self._marks[idx].get("id") or ""))
            if idx < 0:
                idx = 0
            try:
                self.lst_marks.SetSelection(idx)
            except Exception:
                pass
            self._remember_sel(idx)
            item = self._marks[idx]
            sec = float(item.get("sec") or 0)
            label = mark_row_label(item)
            announce = (
                f"Segnalibro {idx + 1} di {len(self._marks)}: {label}. "
                f"Salto a {clip.speak_position(sec)}."
            )

            # Evita doppio avvio (clic + Invio sullo stesso istante).
            now = time.monotonic()
            goto_key = (str(item.get("id") or ""), round(sec, 2))
            last_key = getattr(self, "_last_goto_key", None)
            last_t = float(getattr(self, "_last_goto_t", 0) or 0)
            if goto_key == last_key and (now - last_t) < 0.4:
                return
            self._last_goto_key = goto_key
            self._last_goto_t = now

            # Salto tra segnalibri: resta attivo finché non si usa Pausa/Ferma/frecce ↔.
            # Così Spazio/Invio/clic sull'elenco NON creano segnalibri nuovi.
            self._suppress_auto_mark = True
            self._stop_audio_no_mark()

            # Una sola timeline: wav del FILE INTERO, poi seek al secondo del mark.
            if self._play_full_at(sec):
                heard = (
                    f"{announce} {MSG_RESUME_AT.format(pos=clip.speak_position(sec))}"
                )
                if getattr(self, "_just_paused_other", False):
                    heard = f"{MSG_OTHER_PAUSED} {heard}"
                self._say(heard)
                self._focus_marks()
                return

            # Manca il wav intero (o c'era un pezzo tagliato): ricostruiscilo e parti da sec.
            self._say(announce + " Preparazione del file…")
            self._prepare_and_play(sec, stay_on_marks=True)

        def _on_rename(self):
            item = self._selected_mark()
            if item is None:
                self._say(MSG_NO_MARKS)
                return
            sec = float(item.get("sec") or 0)
            clock = format_clock(sec)
            # Campo: orario se non ancora rinominato; altrimenti il nome già dato.
            if bool(item.get("auto_name")):
                initial = clock
            else:
                initial = str(item.get("name") or clock)
            with wx.TextEntryDialog(
                self,
                "Nome del segnalibro. L'orario resta in elenco.",
                "Rinomina segnalibro",
                initial,
            ) as dlg:
                if dlg.ShowModal() != wx.ID_OK:
                    return
                name = dlg.GetValue().strip()
            if rename_mark(self._config_dir, self._path, item["id"], name):
                self._refresh_marks(select_id=str(item.get("id") or ""))
                shown = mark_row_label(
                    next(
                        (m for m in self._marks if str(m.get("id")) == str(item["id"])),
                        item,
                    )
                )
                self._say(f"{MSG_MARK_RENAMED} {shown}.")
            else:
                self._say(MSG_NO_MARKS)

        def _on_delete(self):
            item = self._selected_mark()
            if item is None:
                self._say(MSG_NO_MARKS)
                return
            mark_id = str(item.get("id") or "")
            if delete_mark(self._config_dir, self._path, mark_id):
                self._refresh_marks()
                self._say(MSG_MARK_REMOVED)
            else:
                self._say(MSG_NO_MARKS)

        def _halt(self, clear_preview: bool = False):
            try:
                self._player.stop()
            except Exception:
                pass
            self._playing = False
            self._paused = False
            self._play_pos = 0.0
            self._set_pause_label(paused=False)
            if clear_preview and self._preview:
                try:
                    if os.path.isfile(self._preview):
                        os.remove(self._preview)
                except Exception:
                    pass
                self._preview = ""
                self._preview_dur = 0.0
                self._preview_origin = 0.0

        def close_work(self):
            self._open = False
            try:
                self._end_timer.Stop()
            except Exception:
                pass
            self._cancel.set()
            self._halt(clear_preview=True)

        def _on_cancel_button(self, event):
            # Un Annulla di una finestra interna non è questo Chiudi.
            if event.GetEventObject() is not self.btn_close:
                event.Skip()
                return
            self.Close()

        def _on_close(self, event):
            self.close_work()
            holder = getattr(self._owner, "_rtad_player_dialogs", None)
            if holder and self in holder:
                holder.remove(self)
            event.Skip()

    return _PlayerDialog


def _paths_from_clipboard_fallback() -> list:
    """Se non arriva la funzione della finestra principale, legge gli Appunti qui."""
    import wx

    found = []
    if not wx.TheClipboard.Open():
        return found
    try:
        try:
            fmt = wx.DataFormat(wx.DF_FILENAME)
            if wx.TheClipboard.IsSupported(fmt):
                data = wx.FileDataObject()
                if wx.TheClipboard.GetData(data):
                    for name in data.GetFilenames() or []:
                        p = (name or "").strip()
                        if p and os.path.isfile(p):
                            found.append(os.path.normpath(p))
        except Exception:
            pass
        if found:
            return found
        try:
            if wx.TheClipboard.IsSupported(wx.DataFormat(wx.DF_UNICODETEXT)):
                data = wx.TextDataObject()
                if wx.TheClipboard.GetData(data):
                    raw = (data.GetText() or "").strip().strip('"')
                    if raw and os.path.isfile(raw):
                        found.append(os.path.normpath(raw))
        except Exception:
            pass
    finally:
        try:
            wx.TheClipboard.Close()
        except Exception:
            pass
    return found


def pause_other_players(owner, current) -> bool:
    """Mette in pausa le altre finestre che stanno suonando. Una sola voce."""
    holder = list(getattr(owner, "_rtad_player_dialogs", None) or [])
    did = False
    for dlg in holder:
        if dlg is current:
            continue
        try:
            if not getattr(dlg, "_open", False):
                continue
            playing = bool(getattr(dlg, "_playing", False))
            player = getattr(dlg, "_player", None)
            if player is not None and player.is_playing():
                playing = True
            if not playing:
                continue
            dlg._pause_for_other()
            did = True
        except Exception:
            log.exception("pause other player")
    return did


def open_dialog(
    parent,
    speaker,
    path: str = "",
    config_dir: str = "",
    clipboard_paths=None,
):
    import wx

    speaker = speaker or (lambda _t: None)
    dialog = None
    try:
        cls = _build_player()
        dialog = cls(
            parent,
            speaker,
            path or "",
            config_dir or "",
            clipboard_paths=clipboard_paths,
        )
        holder = getattr(parent, "_rtad_player_dialogs", None)
        if holder is None:
            holder = []
            try:
                parent._rtad_player_dialogs = holder
            except Exception:
                holder = None
        if holder is not None:
            holder.append(dialog)
        dialog.Show()
        dialog._modeless = True
        try:
            import rtad_cycle

            rtad_cycle.bind_another(
                dialog,
                lambda p=parent, s=speaker, cfg=config_dir or "", clip=clipboard_paths: open_dialog(
                    p, s, "", cfg, clipboard_paths=clip
                ),
            )
        except Exception:
            pass
        return dialog
    except Exception as exc:
        log.exception("open_dialog riproduttore")
        msg = f"Errore nel riproduttore: {exc}"
        try:
            speaker(msg)
        except Exception:
            pass
        try:
            wx.MessageBox(msg, "Riproduttore audio/video", wx.OK | wx.ICON_ERROR)
        except Exception:
            pass
    finally:
        if dialog is not None and not getattr(dialog, "_modeless", False):
            try:
                dialog.close_work()
            except Exception:
                pass
            try:
                dialog.Destroy()
            except Exception:
                pass
