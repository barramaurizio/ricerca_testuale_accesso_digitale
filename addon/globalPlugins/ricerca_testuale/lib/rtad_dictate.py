# -*- coding: utf-8 -*-
"""Dettatura vocale (2.0.20). Microfono, oppure l'audio dei programmi.

Il testo si scrive sul PC con Whisper, se è già installato. Non si scarica
il modello senza chiederlo. Standalone e Add-on usano questo stesso modulo.
"""
from __future__ import annotations

import array
import ctypes
import json
import math
import os
import queue
import re
import socket
import struct
import subprocess
import tempfile
import threading
import time
import uuid
import urllib.error
import urllib.request
from ctypes import (
    POINTER,
    Structure,
    byref,
    c_int,
    c_ubyte,
    c_uint16,
    c_uint32,
    c_ulong,
    c_void_p,
    c_wchar_p,
    cast,
)

MSG_WAIT = "In attesa."
MSG_PREPARE = "Preparo Whisper. Attendere."
MSG_LISTEN_MIC = "In ascolto dal microfono. Puoi parlare: è già partito."
MSG_LISTEN_OUT = "In ascolto di ciò che senti."
MSG_LISTEN_HOOK = "In ascolto dall'uscita audio. Il video può fermarsi."
MSG_PAUSE = "In pausa. Il testo resta."
MSG_RESUME_MIC = "Di nuovo in ascolto dal microfono."
MSG_RESUME_OUT = "Di nuovo in ascolto di ciò che senti."
MSG_STOP = (
    "Fermo. Il testo è scritto dall'inizio alla fine. "
    "Tieni il testo lo conserva anche se chiudi: alla riapertura resta qui. "
    "Ascolta riprende da qui."
)
MSG_FINISH = "Fermo. Finisco di scrivere il parlato, dall'inizio alla fine. Attendere."
MSG_PROGRESS = "Scritto fino a {done}. L'audio è a {total}."
MSG_DRAFT = "C'è il testo tenuto. Resta qui. Salva lo mette in un file."
MSG_REPLAY = (
    "C'è il testo tenuto, e l'audio di prima non è stato scritto tutto. "
    "Finirlo adesso? Sì riscrive il testo sull'audio intero. "
    "No lascia il testo com'è."
)
MSG_REPLAY_DONE = "Testo riscritto sull'audio di prima. Resta qui."
MSG_REPLAYING = "Riscrivo il testo sull'audio di prima. Attendere."
MSG_STOP_EMPTY = "Fermo. Nessun parlato rilevato."
MSG_ASK_STOP = (
    "Fermare. Il testo c'è. "
    "Salva e azzera lo archivia e il prossimo ascolto parte vuoto. "
    "Tieni il testo lo conserva anche se chiudi: alla riapertura resta qui. "
    "Annulla: si continua."
)
MSG_ASK_DONE = (
    "Il parlato è scritto, dall'inizio alla fine. "
    "Tieni il testo lo conserva anche se chiudi: alla riapertura resta qui. "
    "Salva e azzera lo archivia e il prossimo ascolto parte vuoto. "
    "Annulla lascia il testo qui, fermo."
)
MSG_STOP_SAVED = "Fermo. Testo salvato: {name}. Il prossimo ascolto parte vuoto."
MSG_STOP_CANCEL = "Salvataggio annullato. Si continua."
MSG_CONTINUE = "Si continua."
MSG_EMPTY = "Nessun parlato rilevato."
MSG_NO_MIC = "Non trovo il microfono."
MSG_NO_OUT = "Non trovo l'audio che Windows sta suonando."
MSG_MIC_BUSY = "Il microfono è occupato da un altro programma."
MSG_OUT_BUSY = "L'audio di Windows è occupato da un altro programma."
MSG_NO_WHISPER = "Per la dettatura serve Whisper sul PC."
MSG_ASK_DOWNLOAD = (
    "Whisper non è sul PC. Serve per la dettatura. "
    "Scaricare ora? Il modello veloce pesa circa 487 MB."
)
MSG_ASK_LARGE = (
    "Il modello grande non è sul PC. È più preciso sui termini. "
    "Pesa circa 3 GB. Scaricare ora?"
)
MSG_LARGE_NO = "Resta il modello veloce. Il grande non è stato scaricato."
MSG_DOWNLOAD_NO = "Dettatura non avviata. Whisper non è sul PC."
MSG_SERVER_FAIL = "Whisper non si è avviato."
MSG_QUIET_MIC = "Non sento niente da {clock}. Controlla il microfono."
MSG_QUIET_OUT = (
    "Non sento la lezione da {clock}. Quei secondi sono silenzio. "
    "Il video è fermo, oppure il suono esce da un altro dispositivo."
)
MSG_HEAR = "Sento la voce."
MSG_LATE = "Il testo arriva con un po' di ritardo."
MSG_GAP = "Un tratto non è stato letto."
MSG_AUDIO_KEPT = "Il testo è arrivato in fondo. L'audio resta finché non salvi."
MSG_SAVED = "Testo salvato: {name}"
MSG_SAVED_PARTIAL = (
    "Testo salvato fin qui: {name}. Sta ancora scrivendo. "
    "Salva di nuovo quando l'avanzamento è al 100 per cento."
)
MSG_SAVE_FAIL = "Testo non salvato: {err}"
MSG_NEED_TEXT = "Non c'è testo da salvare."
MSG_CLEARED = "Testo cancellato."
MSG_COPIED = "Testo copiato."
MSG_NOTHING = "Non c'è testo da copiare."
MSG_STATUS_COPIED = "Stato copiato."
MSG_FOUND = "Trovato."
MSG_NOT_FOUND = "Non trovato."
MSG_ASK_CLEAR = "Cancellare il testo della dettatura?"
MSG_ASK_CLOSE = (
    "Chiudere la dettatura. Il testo non è in un file. "
    "Tieni il testo lo conserva: alla prossima apertura resta qui. "
    "Salva e chiudi lo archivia. Annulla: si resta."
)
MSG_NOT_LISTENING = "Non è in ascolto."
MSG_NOT_PAUSED = "Non è in pausa."
MSG_ALREADY = "Già in ascolto."
MSG_INTERRUPTED = "Dettatura interrotta."
MSG_CAPTURE_STALL = (
    "L'ascolto si è fermato. Il video può essere andato in pausa. Codice {code}."
)

INSTRUCTION = (
    "Tab scorre i campi, dall'alto in basso. Shift+Tab torna indietro. Esc chiude.\n"
    "Ctrl+T dice «La dettatura è già aperta.» Non se ne apre una seconda.\n"
    "La finestra resta aperta, come il riproduttore e i documenti. "
    "La finestra principale resta utilizzabile: mentre il testo finisce di scriversi "
    "puoi cercare, leggere e scaricare. "
    "Invio sulla voce Dettatura vocale un'altra volta, o un clic, riporta qui.\n"
    "Da dove: Microfono, oppure Ciò che senti. "
    "Ciò che senti prende il Missaggio stereo degli altoparlanti, non le cuffie. "
    "La lezione resta sugli altoparlanti, così il video può continuare. "
    "In NVDA imposti l'uscita audio sulle cuffie: i comandi li senti tu, e non entrano nel testo. "
    "Non c'è un secondo mixer. "
    "Ascolta, con Invio o un clic, parte subito. "
    "La prima volta Windows chiede il microfono: nell'Add-on compare NVDA, "
    "nella Standalone installata il programma. "
    "Python lo chiede solo a chi avvia dal sorgente. Dopo Consenti si è già in ascolto.\n"
    "Dispositivo: Predefinito di Windows, oppure un microfono, gli altoparlanti o le cuffie.\n"
    "Lingua: Italiano, English, oppure Rileva da solo.\n"
    "Precisione: Veloce, oppure Grande. Veloce è già sul PC. "
    "Grande è più precisa sui termini e pesa circa 3 GB: si scarica solo se si dice sì. "
    "Durante l'ascolto Precisione è spenta. Torna dopo Ferma. "
    "Il parlato si scrive a tratti di circa un minuto, dall'inizio alla fine, "
    "così ogni frase si sente insieme a ciò che viene prima. "
    "Con Grande il testo arriva più tardi, e non si butta.\n"
    "Parole della lezione: si scrivono prima, separate da virgole, solo se le parole si conoscono già. "
    "Al primo ascolto il campo può restare vuoto: il modello indovina da solo, e non riempie questo campo. "
    "Per correggerne una: parmigiano = Parmisano. Si cambia solo quella coppia, "
    "anche nel testo già scritto. Il campo resta utilizzabile mentre ascolta. "
    "Sessuale da sola non diventa testuale.\n"
    "Pause e punteggiatura: Spazio sulla casella, o un clic, la accende o la spegne. "
    "Accesa, una pausa nel parlato chiude la frase. Una pausa lunga va a capo.\n"
    "Nome del file: va prima della data, giorno, mese, anno e ora. "
    "Il titolo arriva a 234 caratteri. Data e .txt restano, e il nome intero resta entro i 255 di Windows. "
    "Se resta vuoto, il file si chiama Dettatura.\n"
    "Segna l'ora all'inizio di ogni tratto. L'orario parte da quando inizi e non conta la pausa. "
    "Spazio sulla casella, o un clic, la accende o la spegne.\n"
    "Alt+O, oppure Invio sul pulsante Ascolta, o un clic, inizia. "
    "Alt+U mette in pausa e il testo resta. Alt+D riprende da lì.\n"
    "Alt+E ferma e finisce di scrivere, dall'inizio alla fine. "
    "Dopo Ferma la registrazione è già chiusa: anche con NVDA sugli altoparlanti, "
    "quello che dici da lì in poi non entra. "
    "I minuti di attesa sono solo la scrittura del testo, e con la finestra libera li usi per il resto. "
    "Poi chiede: Salva e azzera, oppure Tieni il testo. "
    "Tieni lo conserva anche se chiudi: alla riapertura resta qui. "
    "Esc annulla e si continua.\n"
    "Alt+X salva il testo, nella cartella dell'ultima dettatura. "
    "Si può scegliere un'altra cartella. "
    "Questa cartella non cambia quella dei video, degli audio o delle immagini. "
    "Si può salvare anche mentre scrive: il file tiene il testo di quel momento. "
    "Salva di nuovo quando l'avanzamento è al 100 per cento.\n"
    "Testo della dettatura: qui si scrive e si corregge. "
    "Le frecce si muovono fra le parole. Tab va al campo dopo.\n"
    "Ctrl+F porta a Cerca nel testo: Invio, o Alt+Y, oppure Invio sul pulsante Trova ancora, "
    "o un clic, trova la parola dopo. "
    "Alt+Maiusc+Y, oppure Invio sul pulsante Trova precedente, o un clic, trova la parola prima. "
    "Alt+Y resta Trova ancora. Alt+Maiusc+Y non è Alt+Y.\n"
    "Alt+J copia tutto il testo. Alt+W cancella il testo, dopo la domanda.\n"
    "Avanzamento: la frase e la barra dicono la percentuale. "
    "100 per cento vuol dire che il testo è arrivato dove è arrivato l'audio. "
    "Il tempo parte da Ascolta, non è il punto del video. "
    "Se la percentuale scende, il testo non riparte: è arrivato altro audio.\n"
    "Alt+P legge lo Stato e l'avanzamento. Due volte di seguito lo copia e lo rilegge. "
    "Un clic sullo Stato, o sull'avanzamento, fa la stessa cosa. "
    "Con Ciò che senti, per quel momento la cattura si ferma, così quella voce non entra nel testo.\n"
    "Invio sul pulsante Chiudi, o un clic, chiude. "
    "Se il testo non è in un file, chiede: Tieni il testo, Salva e chiudi, oppure Annulla.\n"
    "La voce di questo programma, e quella di NVDA, se escono dagli altoparlanti, "
    "possono finire nel testo, anche dal microfono. "
    "Nell'Add-on il microfono si apre senza gli effetti di Windows: "
    "la voce di NVDA non prende il posto del parlato.\n"
    "Whisper non è dentro l'Add-on. Sta sul PC, nella cartella comune con la Standalone. "
    "Se c'è già, non chiede. Se manca, chiede prima di scaricarlo."
)

WORDS_LABEL = (
    "Parole della lezione. Separate da virgole. "
    "Per correggerne una: parmigiano = Parmisano."
)
NAME_LABEL = "Nome del file. Va prima della data: giorno, mese, anno e ora."
TEXT_LABEL = "Testo della dettatura"
MARK_LABEL = "Segna l'ora all'inizio di ogni tratto"
PAUSE_LABEL = "Pause e punteggiatura. Una pausa chiude la frase. Una pausa lunga va a capo."
SEARCH_LABEL = "Cerca nel testo"

SOURCE_MIC = "Microfono"
SOURCE_OUT = "Ciò che senti"
LANGS = ("Italiano", "English", "Rileva da solo")
PREC_FAST = "Veloce"
PREC_LARGE = "Grande"
PRECS = (PREC_FAST, PREC_LARGE)
LANG_CODE = {"Italiano": "it", "English": "en", "Rileva da solo": "auto"}
DEFAULT_DEVICE = "Predefinito di Windows"

_GAP_SEC = 1.6
_RATE = 16000
_CREATE_NO_WINDOW = 0x08000000
_AUDCLNT_S_BUFFER_EMPTY = 0x08890001
_AUDCLNT_E_BUFFER_TOO_LARGE = 0x88890006
_AUDCLNT_E_DEVICE_IN_USE = 0x8889000A
_LOOPBACK = 0x00020000
_SILENT = 0x2
_CLSCTX_ALL = 23
_VT_LPWSTR = 31
_DEVICE_ACTIVE = 0x1
_WAVE_EXTENSIBLE = 0xFFFE
_FLOAT = 3
_PCM = 1

_JUNK = {
    "grazie per la visione",
    "grazie per aver guardato",
    "grazie a tutti",
    "sottotitoli a cura di",
    "sottotitoli e revisione a cura di",
    "sottotitoli creati dalla comunità di amara.org",
    "thanks for watching",
    "thank you for watching",
    "thanks for listening",
    "please subscribe",
    "iscriviti al canale",
    "sottotitoli",
    "[musica]",
    "[applauso]",
    "[silenzio]",
    "[blank_audio]",
    "(musica)",
    "(silenzio)",
    "musica",
    "...",
    "…",
    "you",
    "grazie",
    "grazie.",
}

_INVENTED = (
    "inizio della notizia",
    "fine della notizia",
    "siamo attaccati all'inizio",
    "resta in collegamento",
    "torniamo in studio",
)


def format_clock(seconds) -> str:
    try:
        total = max(0, int(seconds))
    except (TypeError, ValueError):
        total = 0
    minutes, secs = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours:d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def missed_stretch(start, end) -> str:
    """Un tratto saltato, con l'orario vero. Non si inventa il parlato."""
    return (
        f"Da {format_clock(start)} a {format_clock(end)} "
        "questo tratto non è stato scritto."
    )


def remember_stretch(lines, line) -> list:
    """Il tratto nuovo va in fondo. Quelli di prima restano, nello stesso ordine."""
    kept = []
    for item in lines or ():
        item = str(item or "").strip()
        if item and item not in kept:
            kept.append(item)
    line = str(line or "").strip()
    if line and line not in kept:
        kept.append(line)
    return kept


def attach_stretches(phrase, stretches) -> str:
    """Lo Stato dice ogni tratto non scritto. Se non ce n'è, la frase resta com'è."""
    lines = [str(item).strip() for item in (stretches or ()) if str(item or "").strip()]
    phrase = (phrase or "").strip()
    if not lines:
        return phrase
    block = " ".join(lines)
    if not phrase or phrase in lines or phrase == block:
        return block
    if block in phrase:
        return phrase
    return f"{phrase} {block}"


def alignment_phrase(done_sec, total_sec) -> str:
    """Quanto testo è già scritto, rispetto all'audio ascoltato."""
    try:
        done = max(0.0, float(done_sec or 0))
        total = max(0.0, float(total_sec or 0))
    except (TypeError, ValueError):
        done, total = 0.0, 0.0
    if total < 0.5:
        return "Avanzamento. In attesa."
    if total - done < 1.0:
        return (
            "Avanzamento. Scritto il 100 per cento. "
            f"Testo e audio sono allineati, a {format_clock(total)}. "
            "Il tempo è da Ascolta, non il punto del video."
        )
    percent = int(round(100.0 * done / total))
    percent = max(0, min(99, percent))
    return (
        f"Avanzamento. Scritto il {percent} per cento. "
        f"Il testo è a {format_clock(done)}, di {format_clock(total)} già presi da Ascolta. "
        "Non riparte dall'inizio."
    )


_OWN_VOICE = (
    "il prossimo ascolto parte",
    "fermare. il testo",
    "carico il modello",
    "scaricamento del modello",
    "in ascolto di ciò che senti",
    "in ascolto dal microfono",
    "non sento niente",
)


def _plain(text: str) -> str:
    body = (text or "").casefold()
    body = re.sub(r"[^a-z0-9àèéìòùáíóúäëïöüñ ]", " ", body)
    return re.sub(r"\s+", " ", body).strip()


def same_phrase(left: str, right: str) -> bool:
    """Due frasi che dicono la stessa cosa, anche se una è più corta."""
    a = _plain(left)
    b = _plain(right)
    if not a or not b:
        return False
    if a == b:
        return True
    short, long = (a, b) if len(a) <= len(b) else (b, a)
    if short in long and len(short) / len(long) >= 0.6:
        return True
    wa, wb = set(a.split()), set(b.split())
    if len(wa) < 3 or len(wb) < 3:
        return False
    return len(wa & wb) / len(wa | wb) >= 0.75


def repeated_only(previous: str, new: str) -> bool:
    """Il testo nuovo non aggiunge parole: è la stessa frase, o la stessa allucinazione.

    Il confine di parole vere resta a trim_overlap. Qui si riconosce solo la copia,
    quella che non va usata come coda per il tratto dopo.
    """
    old = _plain(previous)
    fresh = _plain(new)
    if not old or not fresh:
        return False
    old_words = set(old.split())
    fresh_words = [word for word in fresh.split() if word]
    if not fresh_words:
        return False
    if any(word not in old_words for word in fresh_words):
        return False
    if fresh == old or fresh in old or old in fresh:
        return True
    return same_phrase(old, fresh)


def collapse_repeats(text: str) -> str:
    """Una frase detta una volta, anche se Whisper la ricopia nel tratto."""
    parts = re.split(r"(?<=[.!?…])\s+", (text or "").strip())
    kept = []
    seen = []
    for part in parts:
        bit = part.strip()
        if not bit:
            continue
        if any(same_phrase(bit, old) for old in seen):
            continue
        seen.append(bit)
        kept.append(bit)
    return " ".join(kept)


def _sentences(text: str) -> list:
    return [
        part.strip()
        for part in re.split(r"(?<=[.!?…])\s+", (text or "").strip())
        if part.strip()
    ]


def label_echo(text: str) -> bool:
    """Il nome del campo, ripetuto. Anche «dettaturra»: non è il parlato."""
    plain = re.sub(r"dettatur+a", "dettatura", _plain(text))
    words = [word for word in plain.split() if word]
    if not words:
        return False
    return set(words) <= {"testo", "della", "dettatura"} and "testo" in words and "dettatura" in words


def keep_phrase(text: str) -> str:
    """Toglie le frasi che Whisper inventa sul silenzio, e le copie."""
    if label_echo(text):
        return ""
    raw = collapse_repeats(text or "")
    kept = []
    for bit in _sentences(raw):
        key = bit.lower().strip(" .!?,;:\"'«»()[]")
        if not key or key in _JUNK or len(key) <= 1:
            continue
        plain = _plain(bit)
        if any(own in plain for own in _OWN_VOICE):
            continue
        if any(invented in plain for invented in _INVENTED):
            continue
        kept.append(bit)
    return " ".join(kept)


def trim_overlap(previous: str, new: str) -> str:
    """Toglie l'inizio del tratto nuovo, se ripete la coda di quello prima."""
    prev = _plain(previous).split()
    raw = [word for word in re.split(r"\s+", (new or "").strip()) if word]
    pairs = [(word, _plain(word)) for word in raw]
    pairs = [(word, plain) for word, plain in pairs if plain]
    nxt = [plain for _word, plain in pairs]
    best = 0
    limit = min(16, len(prev), len(nxt))
    for count in range(limit, 1, -1):
        if prev[-count:] == nxt[:count]:
            best = count
            break
    if not best:
        return (new or "").strip()
    return " ".join(word for word, _plain_word in pairs[best:]).strip()


def _lesson_bits(text: str):
    raw = (text or "").replace("＝", "=")
    return [bit for bit in re.split(r"[,;\n]+", raw) if bit.strip()]


def lesson_words(text: str) -> list:
    found = []
    seen = set()
    for bit in _lesson_bits(text):
        if "=" in bit:
            bit = bit.split("=", 1)[1]
        word = re.sub(r"\s+", " ", bit).strip(" .")
        key = _plain(word)
        if not key or len(word) > 60 or key in seen:
            continue
        seen.add(key)
        found.append(word)
        if len(found) >= 16:
            break
    return found


def lesson_fixes(text: str) -> list:
    """Coppie «sbagliata = giusta». Si sostituisce solo la coppia scritta."""
    fixes = []
    seen = set()
    for bit in _lesson_bits(text):
        if "=" not in bit:
            continue
        left, right = bit.split("=", 1)
        wrong = re.sub(r"\s+", " ", left).strip(" .")
        good = re.sub(r"\s+", " ", right).strip(" .")
        key = _plain(wrong)
        if not key or not _plain(good) or key in seen:
            continue
        if len(wrong) > 80 or len(good) > 80:
            continue
        seen.add(key)
        fixes.append((wrong, good))
    fixes.sort(key=lambda item: len(_plain(item[0])), reverse=True)
    return fixes


def apply_fixes(words: str, text: str) -> str:
    body = text or ""
    for wrong, good in lesson_fixes(words):
        pattern = re.compile(
            r"(?<!\w)" + re.escape(wrong) + r"(?!\w)",
            re.IGNORECASE,
        )
        body = pattern.sub(good, body)
    return body


def build_prompt(words: str, previous: str) -> str:
    prev = prompt_tail(previous, 220)
    hints = lesson_words(words)
    if not hints:
        return prev
    head = " ".join(hints)
    if prev:
        return f"{head}. {prev}"[-320:]
    return head


def _seg_bounds(seg: dict):
    start = seg.get("start")
    end = seg.get("end")
    if start is None and seg.get("t0") is not None:
        start = float(seg.get("t0") or 0) / 100.0
        end = float(seg.get("t1") or seg.get("t0") or 0) / 100.0
    else:
        start = float(start)
        end = float(end if end is not None else start)
    return start, end


def text_with_pauses(segments, breath: float = 0.45, paragraph: float = 1.1) -> str:
    """Una pausa vera chiude la frase. Una pausa lunga va a capo."""
    pieces = []
    prev_end = None
    for seg in segments or []:
        if not isinstance(seg, dict):
            continue
        bit = re.sub(r"\s+", " ", str(seg.get("text") or "")).strip()
        if not bit:
            continue
        start = end = None
        try:
            start, end = _seg_bounds(seg)
        except (TypeError, ValueError):
            start = end = None
        gap = None
        if prev_end is not None and start is not None:
            gap = start - prev_end
        if pieces:
            if gap is not None and gap >= paragraph:
                if pieces[-1][-1:] not in ".!?…:":
                    pieces[-1] = pieces[-1].rstrip(" ,;") + "."
                pieces.append("\n")
            elif gap is not None and gap >= breath:
                if pieces[-1][-1:] not in ".!?…,:;":
                    pieces[-1] = pieces[-1].rstrip(" ,;") + "."
                pieces.append(" ")
            else:
                pieces.append(" ")
        pieces.append(bit)
        if end is not None:
            prev_end = end
    return "".join(pieces).strip()


def keep_paragraphs(text: str) -> str:
    blocks = []
    for block in re.split(r"\n+", text or ""):
        kept = keep_phrase(block)
        if kept:
            blocks.append(kept)
    return "\n".join(blocks)


def strip_hint(words: str, text: str) -> str:
    """Se il modello ricopia l'elenco delle parole, quel pezzo non resta nel testo."""
    hints = lesson_words(words)
    raw_words = [word for word in re.split(r"\s+", (text or "").strip()) if word]
    if not hints or len(raw_words) < len(hints):
        return (text or "").strip()
    plain_words = [_plain(word) for word in raw_words]
    hint_plain = [_plain(word) for word in hints]
    if plain_words[: len(hint_plain)] != hint_plain:
        return (text or "").strip()
    return " ".join(raw_words[len(hint_plain) :]).lstrip(" .,;:")


def prompt_tail(text: str, limit: int = 120) -> str:
    body = re.sub(r"\[\d+:\d+(?::\d+)?\]\s*", "", text or "")
    body = re.sub(r"\s+", " ", body).strip()
    parts = _sentences(body)
    if parts:
        body = parts[-1]
    if len(body) <= limit:
        return body
    return body[-limit:].lstrip()


def append_phrase(body: str, phrase: str, gap_sec: float, stamp: float, mark: bool) -> str:
    # keep_phrase rimette tutto su una riga: un a capo già deciso dalle pause si perde.
    if "\n" in (phrase or ""):
        phrase = keep_paragraphs(phrase)
    else:
        phrase = keep_phrase(phrase)
    if not phrase:
        return body or ""
    new_para = (not body) or float(gap_sec or 0) >= _GAP_SEC
    prefix = f"[{format_clock(stamp)}] " if new_para and mark else ""
    if not body:
        return prefix + phrase
    if new_para:
        return body.rstrip() + "\n" + prefix + phrase
    if body.endswith((" ", "\n")):
        return body + prefix + phrase
    return body + " " + phrase


def find_next(text: str, query: str, start: int) -> int:
    if not query or not text:
        return -1
    low = text.lower()
    needle = query.lower()
    try:
        begin = max(0, int(start))
    except (TypeError, ValueError):
        begin = 0
    found = low.find(needle, begin)
    if found < 0 and begin > 0:
        found = low.find(needle, 0)
    return found


def find_previous(text: str, query: str, start: int) -> int:
    """La parola prima del punto. Se non c'è, l'ultima del testo."""
    if not query or not text:
        return -1
    low = text.lower()
    needle = query.lower()
    try:
        begin = max(0, int(start))
    except (TypeError, ValueError):
        begin = 0
    if begin > len(low):
        begin = len(low)
    found = low.rfind(needle, 0, begin)
    if found < 0:
        found = low.rfind(needle)
    return found


# Il solo nome file di Windows sta entro 255 caratteri, estensione compresa.
# La data e .txt restano sempre. Il titolo usa i caratteri che restano: 234.
_FILENAME_MAX = 255


def file_name(title: str, when) -> str:
    stamp = when.strftime("%d-%m-%Y-%H%M")
    raw = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", (title or "").strip())
    raw = re.sub(r"\s+", " ", raw).strip(" .")
    suffix = f"-{stamp}"
    ext = ".txt"
    if not raw:
        raw = f"Dettatura-{stamp}"
    else:
        room = _FILENAME_MAX - len(suffix) - len(ext)
        if len(raw) > room:
            raw = raw[:room].rstrip(" .")
        raw = f"{raw}{suffix}"
    if not raw:
        raw = f"Dettatura-{stamp}"
    if not raw.lower().endswith(ext):
        raw += ext
    if len(raw) > _FILENAME_MAX:
        stem, tail = os.path.splitext(raw)
        raw = stem[: _FILENAME_MAX - len(tail)].rstrip(" .") + tail
    return raw


def unique_path(folder: str, name: str) -> str:
    base, ext = os.path.splitext(name)
    candidate = os.path.join(folder, name)
    number = 1
    while os.path.exists(candidate):
        tag = f" ({number})"
        room = _FILENAME_MAX - len(tag) - len(ext)
        stem = base[:room].rstrip(" .") if len(base) > room else base
        candidate = os.path.join(folder, f"{stem}{tag}{ext}")
        number += 1
    return candidate


def wav_bytes(samples, rate: int = _RATE) -> bytes:
    pcm = array.array("h")
    step = 0
    for sample in samples:
        try:
            value = float(sample)
        except (TypeError, ValueError):
            value = 0.0
        if value > 1.0:
            value = 1.0
        elif value < -1.0:
            value = -1.0
        pcm.append(int(value * 32767.0))
        step = _breathe(step, 8192)
    data = pcm.tobytes()
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + len(data),
        b"WAVE",
        b"fmt ",
        16,
        1,
        1,
        int(rate),
        int(rate) * 2,
        2,
        16,
        b"data",
        len(data),
    )
    return header + data


def _breathe(step: int, every: int = 4096) -> int:
    """Cede un attimo il processore. L'ascolto può così svuotare l'audio di Windows."""
    step += 1
    if step >= every:
        time.sleep(0)
        return 0
    return step


def _rms(samples) -> float:
    if not samples:
        return 0.0
    total = 0.0
    count = 0
    step = 0
    for sample in samples:
        value = float(sample)
        total += value * value
        count += 1
        step = _breathe(step, 16384)
    if count <= 0:
        return 0.0
    return (total / count) ** 0.5


class UtteranceBuffer:
    """Taglia il parlato sulle pause. I numeri sono campioni a 16 kHz."""

    def __init__(
        self,
        rate: int = _RATE,
        silence_ms: int = 900,
        max_ms: int = 20000,
        min_ms: int = 450,
        preroll_ms: int = 250,
        threshold: float = 0.012,
    ):
        self.rate = int(rate)
        self.silence_need = int(self.rate * silence_ms / 1000)
        self.max_samples = int(self.rate * max_ms / 1000)
        self.min_samples = int(self.rate * min_ms / 1000)
        self.preroll_max = int(self.rate * preroll_ms / 1000)
        self.threshold = float(threshold)
        self.noise = 0.004
        self.buf = []
        self.preroll = []
        self.speech = False
        self.silence = 0
        self.start = 0.0

    def _level(self) -> float:
        return max(self.threshold, self.noise * 3.0)

    def push(self, samples, now_sec: float = 0.0):
        chunk = [float(item) for item in samples]
        if not chunk:
            return []
        ready = []
        level = _rms(chunk)
        voiced = level >= self._level()
        if not voiced and not self.speech:
            self.noise = (self.noise * 0.95) + (level * 0.05)
        if voiced:
            if not self.speech:
                self.speech = True
                self.start = float(now_sec)
                self.buf = self.preroll + chunk
                self.preroll = []
            else:
                self.buf.extend(chunk)
            self.silence = 0
        else:
            self.preroll.extend(chunk)
            if len(self.preroll) > self.preroll_max:
                self.preroll = self.preroll[-self.preroll_max :]
            if self.speech:
                self.buf.extend(chunk)
                self.silence += len(chunk)
                if self.silence >= self.silence_need and len(self.buf) >= self.min_samples:
                    ready.append(self._take())
        if self.speech and len(self.buf) >= self.max_samples:
            ready.append(self._take())
        return ready

    def _take(self):
        start = self.start
        data = self.buf
        self.buf = []
        self.speech = False
        self.silence = 0
        self.preroll = []
        return start, data

    def flush(self):
        if self.speech and len(self.buf) >= self.min_samples:
            return [self._take()]
        self.buf = []
        self.speech = False
        self.silence = 0
        return []

    def reset(self) -> None:
        self.buf = []
        self.preroll = []
        self.speech = False
        self.silence = 0


def resample_mono(samples, channels: int, src_rate: int, dst_rate: int = _RATE):
    """Da interleaving stereo o mono, a mono float a 16 kHz."""
    channels = max(1, int(channels))
    src_rate = int(src_rate) or dst_rate
    frames = len(samples) // channels
    if frames <= 0:
        return []
    mono = []
    step = 0
    if channels == 1:
        for index in range(frames):
            mono.append(float(samples[index]))
            step = _breathe(step)
    else:
        for frame in range(frames):
            base = frame * channels
            total = 0.0
            for channel in range(channels):
                total += float(samples[base + channel])
            mono.append(total / channels)
            step = _breathe(step)
    if src_rate == dst_rate:
        return mono
    mono = _antialias(mono, src_rate, dst_rate)
    if len(mono) == 1:
        return mono
    out_len = max(1, int(round(len(mono) * float(dst_rate) / float(src_rate))))
    out = []
    scale = (len(mono) - 1) / float(out_len - 1) if out_len > 1 else 0.0
    last = len(mono) - 1
    step = 0
    for index in range(out_len):
        pos = scale * index
        left = int(pos)
        if left >= last:
            out.append(mono[last])
        else:
            frac = pos - left
            out.append(mono[left] * (1.0 - frac) + mono[left + 1] * frac)
        step = _breathe(step)
    return out


def _antialias(mono, src_rate: int, dst_rate: int):
    """Prima di scendere a 16 kHz, toglie le frequenze che sporcano le consonanti."""
    if src_rate <= int(dst_rate * 1.05) or len(mono) < 8:
        return mono
    fc = float(dst_rate) / (2.0 * float(src_rate))
    half = 16
    kernel = []
    for index in range(-half, half + 1):
        if index == 0:
            weight = 2.0 * fc
        else:
            weight = math.sin(2.0 * math.pi * fc * index) / (math.pi * index)
        window = 0.54 + 0.46 * math.cos(math.pi * index / half)
        kernel.append(weight * window)
    scale = sum(kernel) or 1.0
    kernel = [item / scale for item in kernel]
    out = []
    last = len(mono) - 1
    step = 0
    for index in range(len(mono)):
        total = 0.0
        for offset, weight in enumerate(kernel):
            pos = index + offset - half
            if pos < 0:
                pos = 0
            elif pos > last:
                pos = last
            total += mono[pos] * weight
        out.append(total)
        step = _breathe(step, 1024)
    return out


def normalize_speech(samples, target: float = 0.07, limit: float = 6.0):
    """Alza un parlato basso, senza gonfiare il silenzio."""
    level = _rms(samples)
    if level < 0.004 or level >= target:
        return samples
    gain = target / level
    if gain > limit:
        gain = limit
    out = []
    step = 0
    for sample in samples:
        value = float(sample) * gain
        if value > 1.0:
            value = 1.0
        elif value < -1.0:
            value = -1.0
        out.append(value)
        step = _breathe(step, 8192)
    return out


# --- WASAPI -----------------------------------------------------------------

ole32 = ctypes.WinDLL("ole32")
ole32.CoInitialize.argtypes = [c_void_p]
ole32.CoInitialize.restype = ctypes.HRESULT
ole32.CoUninitialize.argtypes = []
ole32.CoUninitialize.restype = None
ole32.CoTaskMemFree.argtypes = [c_void_p]
ole32.CoTaskMemFree.restype = None
ole32.CoCreateInstance.argtypes = [
    c_void_p, c_void_p, c_ulong, c_void_p, POINTER(c_void_p)
]
ole32.CoCreateInstance.restype = ctypes.HRESULT
try:
    ole32.PropVariantClear.argtypes = [c_void_p]
    ole32.PropVariantClear.restype = ctypes.HRESULT
except AttributeError:
    ole32.PropVariantClear = None


class _GUID(Structure):
    _fields_ = [
        ("Data1", c_ulong),
        ("Data2", c_uint16),
        ("Data3", c_uint16),
        ("Data4", c_ubyte * 8),
    ]


def _guid(text: str) -> _GUID:
    raw = uuid.UUID(text).bytes_le
    made = _GUID()
    made.Data1 = int.from_bytes(raw[0:4], "little")
    made.Data2 = int.from_bytes(raw[4:6], "little")
    made.Data3 = int.from_bytes(raw[6:8], "little")
    for index in range(8):
        made.Data4[index] = raw[8 + index]
    return made


class _WAVEFORMATEX(Structure):
    # Windows tiene 18 byte. Senza pack ctypes ne mette 20, e il tipo
    # del suono (float o PCM) si legge 4 byte più in là: il microfono
    # arriva distorto, a strappi.
    _pack_ = 1
    _fields_ = [
        ("wFormatTag", c_uint16),
        ("nChannels", c_uint16),
        ("nSamplesPerSec", c_uint32),
        ("nAvgBytesPerSec", c_uint32),
        ("nBlockAlign", c_uint16),
        ("wBitsPerSample", c_uint16),
        ("cbSize", c_uint16),
    ]


class _WAVEFORMATEXTENSIBLE(Structure):
    _pack_ = 1
    _fields_ = [
        ("Format", _WAVEFORMATEX),
        ("Samples", c_uint16),
        ("dwChannelMask", c_uint32),
        ("SubFormat", _GUID),
    ]


class _AUDIO_PROPS(Structure):
    """Prima di aprire il microfono: niente effetti. Dentro NVDA gli effetti
    sostituiscono il parlato con ciò che NVDA sta dicendo."""

    _fields_ = [
        ("cbSize", c_uint32),
        ("bIsOffload", c_int),
        ("eCategory", c_int),
        ("Options", c_uint32),
    ]


class _PROPERTYKEY(Structure):
    _fields_ = [("fmtid", _GUID), ("pid", c_ulong)]


class _PROPVARIANT(Structure):
    _fields_ = [
        ("vt", c_uint16),
        ("r1", c_uint16),
        ("r2", c_uint16),
        ("r3", c_uint16),
        ("p", c_void_p),
        ("extra", c_ulong * 2),
    ]


_CLSID_ENUM = _guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
_IID_ENUM = _guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
_IID_CLIENT = _guid("{1CB9AD4C-DBFA-4c32-B178-C2F568A703B2}")
_IID_CLIENT2 = _guid("{726778CD-F60A-4eda-82DE-E47610CD78AA}")
_IID_CAPTURE = _guid("{C8ADBD64-E71E-48a0-A4DE-185C395CD317}")
_IID_STORE = _guid("{886d8eeb-8cf2-4446-8d02-cdba1dbdcf99}")
_PKEY_NAME = _PROPERTYKEY(_guid("{a45c254e-df1c-4efd-8020-67d146a850e0}"), 14)


def _release(ptr) -> None:
    if not ptr:
        return
    table = cast(ptr, POINTER(POINTER(c_void_p)))[0]
    fn = ctypes.WINFUNCTYPE(c_ulong, c_void_p)(table[2])
    fn(ptr)


def _vcall(ptr, index, restype, argtypes, *args):
    table = cast(ptr, POINTER(POINTER(c_void_p)))[0]
    proto = ctypes.WINFUNCTYPE(restype, c_void_p, *argtypes)
    return proto(table[index])(ptr, *args)


def _hr(value) -> int:
    return int(value) & 0xFFFFFFFF


def _com_fail(value) -> bool:
    """Vero solo sugli errori. I codici di successo, anche «buffer vuoto», restano buoni."""
    return bool(_hr(value) & 0x80000000)


def _mic_effects(client, raw: bool) -> bool:
    """Microfono nudo se raw. Dentro NVDA, gli effetti mettono la voce di NVDA al posto del parlato."""
    client2 = c_void_p()
    hr = _vcall(
        client,
        0,
        ctypes.HRESULT,
        [POINTER(_GUID), POINTER(c_void_p)],
        byref(_IID_CLIENT2),
        byref(client2),
    )
    if _com_fail(hr) or not client2:
        return False
    try:
        props = _AUDIO_PROPS()
        props.cbSize = ctypes.sizeof(props)
        props.bIsOffload = 0
        props.eCategory = 0
        props.Options = 1 if raw else 0
        hr = _vcall(
            client2,
            16,
            ctypes.HRESULT,
            [POINTER(_AUDIO_PROPS)],
            byref(props),
        )
        return not _com_fail(hr)
    except Exception:
        return False
    finally:
        _release(client2)


class CaptureError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def _enumerator():
    try:
        ole32.CoInitialize(None)
    except OSError:
        pass
    out = c_void_p()
    hr = ole32.CoCreateInstance(
        byref(_CLSID_ENUM), None, _CLSCTX_ALL, byref(_IID_ENUM), byref(out)
    )
    if _com_fail(hr) or not out:
        raise CaptureError(MSG_NO_MIC)
    return out


def _device_name(device) -> str:
    store = c_void_p()
    hr = _vcall(
        device, 4, ctypes.HRESULT, [c_ulong, POINTER(c_void_p)], 0, byref(store)
    )
    if _com_fail(hr) or not store:
        return ""
    try:
        value = _PROPVARIANT()
        hr = _vcall(
            store,
            5,
            ctypes.HRESULT,
            [POINTER(_PROPERTYKEY), POINTER(_PROPVARIANT)],
            byref(_PKEY_NAME),
            byref(value),
        )
        if _com_fail(hr) or value.vt != _VT_LPWSTR or not value.p:
            return ""
        text = ctypes.wstring_at(value.p)
        if ole32.PropVariantClear:
            ole32.PropVariantClear(byref(value))
        return text
    finally:
        _release(store)


def _device_id(device) -> str:
    pid = c_void_p()
    hr = _vcall(device, 5, ctypes.HRESULT, [POINTER(c_void_p)], byref(pid))
    if _com_fail(hr) or not pid:
        return ""
    text = ctypes.wstring_at(pid)
    ole32.CoTaskMemFree(pid)
    return text


def list_endpoints(render: bool) -> list:
    """Elenco dei dispositivi attivi. Il primo uso è il predefinito, a parte."""
    flow = 0 if render else 1
    enum = _enumerator()
    found = []
    try:
        collection = c_void_p()
        hr = _vcall(
            enum,
            3,
            ctypes.HRESULT,
            [c_ulong, c_ulong, POINTER(c_void_p)],
            flow,
            _DEVICE_ACTIVE,
            byref(collection),
        )
        if _com_fail(hr) or not collection:
            return found
        try:
            count = c_uint32()
            _vcall(collection, 3, ctypes.HRESULT, [POINTER(c_uint32)], byref(count))
            for index in range(int(count.value)):
                item = c_void_p()
                hr = _vcall(
                    collection,
                    4,
                    ctypes.HRESULT,
                    [c_uint32, POINTER(c_void_p)],
                    index,
                    byref(item),
                )
                if _com_fail(hr) or not item:
                    continue
                try:
                    name = _device_name(item) or f"Dispositivo {index + 1}"
                    ident = _device_id(item)
                    if ident:
                        found.append({"id": ident, "name": name})
                finally:
                    _release(item)
        finally:
            _release(collection)
    finally:
        _release(enum)
    return found


def _stereo_mix_id() -> str:
    """Il Missaggio stereo registra ciò che suona, senza aprire gli altoparlanti."""
    try:
        devices = list_endpoints(False)
    except Exception:
        return ""
    for item in devices:
        name = (item.get("name") or "").casefold()
        if "missaggio stereo" in name or "stereo mix" in name:
            return item.get("id") or ""
    return ""


def _open_device(enum, ident: str, render: bool):
    device = c_void_p()
    if ident:
        hr = _vcall(
            enum,
            5,
            ctypes.HRESULT,
            [c_wchar_p, POINTER(c_void_p)],
            ident,
            byref(device),
        )
    else:
        hr = _vcall(
            enum,
            4,
            ctypes.HRESULT,
            [c_ulong, c_ulong, POINTER(c_void_p)],
            0 if render else 1,
            0,
            byref(device),
        )
    if _com_fail(hr) or not device:
        raise CaptureError(MSG_NO_OUT if render else MSG_NO_MIC)
    return device


class _ACTIVATION(Structure):
    _fields_ = [
        ("kind", c_ulong),
        ("pid", c_ulong),
        ("mode", c_ulong),
    ]


class _BLOBVARIANT(Structure):
    _fields_ = [
        ("vt", c_uint16),
        ("r1", c_uint16),
        ("r2", c_uint16),
        ("r3", c_uint16),
        ("cb", c_ulong),
        ("pad", c_ulong),
        ("data", c_void_p),
    ]


_IID_DONE = _guid("{41D949AB-9862-444A-80F6-C261334DA5EB}")
_IID_UNKNOWN = _guid("{00000000-0000-0000-C000-000000000046}")
_IID_AGILE = _guid("{94EA2B94-E9CC-49E0-C0FF-EE64CA8F5B90}")
_PROCESS_LOOPBACK = "VAD\\Process_Loopback"


def _same_guid(left, right) -> bool:
    return (
        int(left.Data1) == int(right.Data1)
        and int(left.Data2) == int(right.Data2)
        and int(left.Data3) == int(right.Data3)
        and bytes(left.Data4) == bytes(right.Data4)
    )


class _ActivateWait:
    """Chiede a Windows l'audio dei programmi, senza aprire gli altoparlanti."""

    def __init__(self):
        self.done = threading.Event()
        self.hr = 1
        self.client = c_void_p()
        self.refs = 1
        query = ctypes.WINFUNCTYPE(
            ctypes.HRESULT, c_void_p, POINTER(_GUID), POINTER(c_void_p)
        )(self._query)
        add = ctypes.WINFUNCTYPE(c_ulong, c_void_p)(self._add)
        release = ctypes.WINFUNCTYPE(c_ulong, c_void_p)(self._release)
        finished = ctypes.WINFUNCTYPE(ctypes.HRESULT, c_void_p, c_void_p)(self._finished)
        self._keep = (query, add, release, finished)
        table = (c_void_p * 4)(
            *[ctypes.cast(item, c_void_p) for item in self._keep]
        )
        self._table = table

        class _Object(Structure):
            _fields_ = [("vtbl", POINTER(c_void_p))]

        self._object = _Object()
        self._object.vtbl = ctypes.cast(table, POINTER(c_void_p))
        self.ptr = ctypes.cast(ctypes.pointer(self._object), c_void_p)

    def _query(self, this, iid, out):
        try:
            got = iid.contents
        except Exception:
            out[0] = None
            return 0x80004002
        if (
            _same_guid(got, _IID_DONE)
            or _same_guid(got, _IID_UNKNOWN)
            or _same_guid(got, _IID_AGILE)
        ):
            out[0] = this
            self.refs += 1
            return 0
        out[0] = None
        return 0x80004002

    def _add(self, _this):
        self.refs += 1
        return self.refs

    def _release(self, _this):
        self.refs = max(0, self.refs - 1)
        return self.refs

    def _finished(self, _this, operation):
        result = c_void_p()
        code = c_ulong()
        if not isinstance(operation, c_void_p):
            operation = c_void_p(operation or 0)
        try:
            hr = _vcall(
                operation,
                3,
                ctypes.HRESULT,
                [POINTER(c_ulong), POINTER(c_void_p)],
                byref(code),
                byref(result),
            )
            self.hr = _hr(code.value) if not _com_fail(hr) else _hr(hr)
            if result:
                self.client = result
        except Exception:
            self.hr = 1
        self.done.set()
        return 0


def _process_loopback_client():
    """Audio dei programmi. None se Windows non lo concede: si userà l'uscita."""
    try:
        combase = ctypes.WinDLL("combase")
        combase.RoInitialize.argtypes = [c_ulong]
        combase.RoInitialize.restype = ctypes.c_long
        combase.RoInitialize(1)
    except OSError:
        pass
    params = _ACTIVATION()
    params.kind = 1
    params.pid = os.getpid()
    params.mode = 1
    blob = _BLOBVARIANT()
    blob.vt = 65
    blob.cb = ctypes.sizeof(params)
    blob.data = ctypes.cast(ctypes.pointer(params), c_void_p)
    wait = _ActivateWait()
    operation = c_void_p()
    try:
        mmdev = ctypes.WinDLL("mmdevapi")
        mmdev.ActivateAudioInterfaceAsync.argtypes = [
            c_wchar_p,
            POINTER(_GUID),
            POINTER(_BLOBVARIANT),
            c_void_p,
            POINTER(c_void_p),
        ]
        mmdev.ActivateAudioInterfaceAsync.restype = ctypes.HRESULT
        hr = mmdev.ActivateAudioInterfaceAsync(
            _PROCESS_LOOPBACK,
            byref(_IID_CLIENT),
            byref(blob),
            wait.ptr,
            byref(operation),
        )
    except Exception:
        return None
    if _com_fail(hr):
        return None
    if not wait.done.wait(8.0):
        _release(operation)
        return None
    _release(operation)
    if _com_fail(wait.hr) or not wait.client:
        return None
    return wait.client, wait, params, blob


def _decode(raw: bytes, channels: int, bits: int, kind: int):
    # WASAPI, in condivisione, manda quasi sempre float a 32 bit.
    # Solo il PCM intero dichiarato resta intero.
    if bits == 32 and kind != _PCM:
        count = len(raw) // 4
        return struct.unpack("<" + "f" * count, raw[: count * 4])
    if bits == 16:
        count = len(raw) // 2
        values = struct.unpack("<" + "h" * count, raw[: count * 2])
        return [item / 32768.0 for item in values]
    if bits == 24:
        out = []
        for index in range(0, len(raw) - 2, 3):
            value = raw[index] | (raw[index + 1] << 8) | (raw[index + 2] << 16)
            if value >= 0x800000:
                value -= 0x1000000
            out.append(value / 8388608.0)
        return out
    if bits == 32:
        count = len(raw) // 4
        values = struct.unpack("<" + "i" * count, raw[: count * 4])
        return [item / 2147483648.0 for item in values]
    return []


def _call_hr(ptr, index, restype, argtypes, *args):
    try:
        return _vcall(ptr, index, restype, argtypes, *args)
    except OSError as exc:
        code = getattr(exc, "winerror", None)
        return int(code if code is not None else 1)


def _pcm_layout(rate, channels, bits):
    fmt = _WAVEFORMATEX()
    fmt.wFormatTag = 3 if bits == 32 else _PCM
    fmt.nChannels = channels
    fmt.nSamplesPerSec = rate
    fmt.wBitsPerSample = bits
    fmt.nBlockAlign = channels * bits // 8
    fmt.nAvgBytesPerSec = rate * fmt.nBlockAlign
    fmt.cbSize = 0
    return fmt, (_FLOAT if bits == 32 else _PCM)


def _float_layout(rate, channels):
    ext = _WAVEFORMATEXTENSIBLE()
    block = channels * 4
    ext.Format.wFormatTag = _WAVE_EXTENSIBLE
    ext.Format.nChannels = channels
    ext.Format.nSamplesPerSec = rate
    ext.Format.wBitsPerSample = 32
    ext.Format.nBlockAlign = block
    ext.Format.nAvgBytesPerSec = rate * block
    ext.Format.cbSize = 22
    ext.Samples = 32
    ext.dwChannelMask = 3 if channels == 2 else 4
    ext.SubFormat = _guid("{00000003-0000-0010-8000-00aa00389b71}")
    return ext, _FLOAT


def _program_layouts():
    found = []
    for rate in (48000, 44100):
        found.append(_float_layout(rate, 2))
        found.append(_pcm_layout(rate, 2, 16))
    found.append(_pcm_layout(48000, 1, 16))
    return found


class WasapiCapture:
    """Legge il microfono, oppure l'audio dei programmi, senza aprire gli altoparlanti."""

    def __init__(
        self,
        render: bool,
        ident: str = "",
        prefer_programs: bool = False,
        device_loopback: bool = False,
    ):
        self.render = bool(render)
        self.ident = ident or ""
        self.prefer_programs = bool(prefer_programs)
        self.device_loopback = bool(device_loopback)
        self.enum = None
        self.device = None
        self.client = None
        self.capture = None
        self.fmt_ptr = None
        self.channels = 1
        self.rate = _RATE
        self.bits = 16
        self.kind = _PCM
        self.block = 2
        self.fault = 0
        self.via = "microfono"
        self._loop_keep = None
        self._fmt_keep = None

    def _arm_programs(self, client) -> bool:
        """Il formato non si chiede agli altoparlanti: si prova quello che Windows accetta."""
        argtypes = [c_ulong, c_ulong, ctypes.c_longlong, ctypes.c_longlong, c_void_p, c_void_p]
        self._fmt_keep = []
        for fmt, kind in _program_layouts():
            holder = ctypes.pointer(fmt)
            self._fmt_keep.append((fmt, holder))
            ptr = ctypes.cast(holder, c_void_p)
            opened = False
            for flags in (_LOOPBACK, 0):
                hr = _call_hr(
                    client,
                    3,
                    ctypes.HRESULT,
                    argtypes,
                    0,
                    flags,
                    10000000,
                    0,
                    ptr,
                    None,
                )
                if not _com_fail(hr):
                    opened = True
                    break
            if not opened:
                continue
            base = fmt.Format if isinstance(fmt, _WAVEFORMATEXTENSIBLE) else fmt
            self.channels = int(base.nChannels or 1)
            self.rate = int(base.nSamplesPerSec or _RATE)
            self.bits = int(base.wBitsPerSample or 16)
            self.block = int(base.nBlockAlign or max(1, self.channels * self.bits // 8))
            self.kind = kind
            return True
        return False

    def start(self) -> None:
        self.via = "microfono"
        mix_id = ""
        if self.render:
            if self.device_loopback:
                # Loopback del dispositivo: stereo vero, e il volume di ascolto non entra.
                self.via = "uscita"
            elif self.prefer_programs:
                got = _process_loopback_client()
                if got:
                    self.client = got[0]
                    self._loop_keep = got[1:]
                    self.via = "programmi"
            if self.via not in ("programmi", "uscita"):
                mix_id = _stereo_mix_id()
                if mix_id:
                    self.via = "missaggio"
                else:
                    got = _process_loopback_client()
                    if not got:
                        raise CaptureError(MSG_NO_OUT)
                    self.client = got[0]
                    self._loop_keep = got[1:]
                    self.via = "programmi"
        if not self.client:
            self.enum = _enumerator()
            try:
                ident = mix_id if self.via == "missaggio" else self.ident
                self.device = _open_device(self.enum, ident, self.via == "uscita")
            except CaptureError:
                _release(self.enum)
                self.enum = None
                if self.device_loopback and self.via == "uscita":
                    self.device_loopback = False
                    self.prefer_programs = True
                    self.start()
                    return
                raise
            client = c_void_p()
            hr = _vcall(
                self.device,
                3,
                ctypes.HRESULT,
                [POINTER(_GUID), c_ulong, c_void_p, POINTER(c_void_p)],
                byref(_IID_CLIENT),
                _CLSCTX_ALL,
                None,
                byref(client),
            )
            if _com_fail(hr) or not client:
                if self.device_loopback and self.via == "uscita":
                    self.close()
                    self.device_loopback = False
                    self.prefer_programs = True
                    self.start()
                    return
                self.close()
                raise CaptureError(MSG_NO_OUT if self.render else MSG_NO_MIC)
            self.client = client
        client = self.client
        if self.via == "programmi":
            if not self._arm_programs(client):
                self.close()
                raise CaptureError(MSG_NO_OUT)
            fmt_ptr = None
            code = 0
            hr = 0
        else:
            fmt_ptr = c_void_p()
            hr = _vcall(client, 8, ctypes.HRESULT, [POINTER(c_void_p)], byref(fmt_ptr))
            if _com_fail(hr) or not fmt_ptr:
                if self.device_loopback and self.via == "uscita":
                    self.close()
                    self.device_loopback = False
                    self.prefer_programs = True
                    self.start()
                    return
                self.close()
                raise CaptureError(MSG_NO_OUT if self.render else MSG_NO_MIC)
            self.fmt_ptr = fmt_ptr
            flags = _LOOPBACK if self.via == "uscita" else 0
            bare = self.via == "microfono" and _mic_effects(client, True)

            def _open_stream():
                return _vcall(
                    client,
                    3,
                    ctypes.HRESULT,
                    [c_ulong, c_ulong, ctypes.c_longlong, ctypes.c_longlong, c_void_p, c_void_p],
                    0,
                    flags,
                    10000000,
                    0,
                    fmt_ptr,
                    None,
                )

            hr = _open_stream()
            code = _hr(hr)
            if bare and _com_fail(hr) and code != _AUDCLNT_E_DEVICE_IN_USE:
                _mic_effects(client, False)
                hr = _open_stream()
                code = _hr(hr)
        if self.via != "programmi" and code == _AUDCLNT_E_DEVICE_IN_USE:
            self.close()
            raise CaptureError(MSG_OUT_BUSY if self.render else MSG_MIC_BUSY)
        if self.via != "programmi" and _com_fail(hr):
            if self.device_loopback and self.via == "uscita":
                self.close()
                self.device_loopback = False
                self.prefer_programs = True
                self.start()
                return
            self.close()
            raise CaptureError(MSG_NO_OUT if self.render else MSG_NO_MIC)
        if self.via != "programmi":
            fmt = cast(fmt_ptr, POINTER(_WAVEFORMATEX)).contents
            self.channels = int(fmt.nChannels or 1)
            self.rate = int(fmt.nSamplesPerSec or _RATE)
            self.bits = int(fmt.wBitsPerSample or 16)
            self.block = int(fmt.nBlockAlign or max(1, self.channels * self.bits // 8))
            self.kind = _PCM
            if int(fmt.wFormatTag) == _WAVE_EXTENSIBLE:
                ext = cast(fmt_ptr, POINTER(_WAVEFORMATEXTENSIBLE)).contents
                self.kind = int(ext.SubFormat.Data1)
            elif int(fmt.wFormatTag) == 3:
                self.kind = _FLOAT
            if self.bits == 32 and self.kind != _PCM:
                self.kind = _FLOAT
        capture = c_void_p()
        hr = _vcall(
            client,
            14,
            ctypes.HRESULT,
            [POINTER(_GUID), POINTER(c_void_p)],
            byref(_IID_CAPTURE),
            byref(capture),
        )
        if _com_fail(hr) or not capture:
            self.close()
            raise CaptureError(MSG_NO_OUT if self.render else MSG_NO_MIC)
        self.capture = capture
        hr = _vcall(client, 10, ctypes.HRESULT, [])
        if _com_fail(hr):
            self.close()
            raise CaptureError(MSG_NO_OUT if self.render else MSG_NO_MIC)

    def _pull_packet(self):
        """Svuota un pacchetto. None se è vuoto, b'' se l'ascolto si è interrotto."""
        data = c_void_p()
        count = c_uint32()
        flags = c_ulong()
        hr = _vcall(
            self.capture,
            3,
            ctypes.HRESULT,
            [POINTER(c_void_p), POINTER(c_uint32), POINTER(c_ulong), c_void_p, c_void_p],
            byref(data),
            byref(count),
            byref(flags),
            None,
            None,
        )
        code = _hr(hr)
        if code == _AUDCLNT_S_BUFFER_EMPTY or count.value == 0:
            return None
        if _com_fail(hr):
            self.fault = code
            return b""
        try:
            nbytes = int(count.value) * self.block
            if (flags.value & _SILENT) or not data:
                return b"\x00" * nbytes
            return ctypes.string_at(data, nbytes)
        finally:
            _vcall(self.capture, 4, ctypes.HRESULT, [c_uint32], count)

    def read(self, stop_event, on_samples) -> None:
        """Svuota l'audio di continuo. La conversione sta su un altro filo."""
        packets = queue.Queue()

        def convert() -> None:
            while True:
                raw = packets.get()
                if raw is None:
                    return
                try:
                    decoded = _decode(raw, self.channels, self.bits, self.kind)
                    mono = resample_mono(decoded, self.channels, self.rate, _RATE)
                except Exception:
                    continue
                if mono:
                    on_samples(mono)

        worker = threading.Thread(target=convert, name="rtad-audio-decode", daemon=True)
        worker.start()
        try:
            while not stop_event.is_set():
                raw = self._pull_packet()
                if raw is None:
                    time.sleep(0.01)
                    continue
                if raw == b"":
                    break
                packets.put(raw)
                time.sleep(0)
        finally:
            packets.put(None)
            worker.join(timeout=3)

    def read_pcm(self, stop_event, on_pcm) -> None:
        """Svuota l'audio di continuo, alla frequenza e ai canali del dispositivo.

        La dettatura resta a 16 kHz mono. Il registratore tiene il suono com'è.
        """
        packets = queue.Queue()

        def convert() -> None:
            while True:
                raw = packets.get()
                if raw is None:
                    return
                try:
                    decoded = _decode(raw, self.channels, self.bits, self.kind)
                except Exception:
                    continue
                if decoded:
                    on_pcm(decoded, self.channels, self.rate)

        worker = threading.Thread(target=convert, name="rtad-audio-pcm", daemon=True)
        worker.start()
        try:
            while not stop_event.is_set():
                raw = self._pull_packet()
                if raw is None:
                    time.sleep(0.01)
                    continue
                if raw == b"":
                    break
                packets.put(raw)
                time.sleep(0)
        finally:
            packets.put(None)
            worker.join(timeout=3)

    def close(self) -> None:
        if self.client:
            try:
                _vcall(self.client, 11, ctypes.HRESULT, [])
            except Exception:
                pass
        _release(self.capture)
        _release(self.client)
        if self.fmt_ptr:
            ole32.CoTaskMemFree(self.fmt_ptr)
        _release(self.device)
        _release(self.enum)
        self.capture = None
        self.client = None
        self.fmt_ptr = None
        self._loop_keep = None
        self._fmt_keep = None
        self.device = None
        self.enum = None


# --- Whisper server ---------------------------------------------------------

def _server_exe(cli: str) -> str:
    if not cli:
        return ""
    folder = os.path.dirname(cli)
    name = os.path.join(folder, "whisper-server.exe")
    return name if os.path.isfile(name) else ""


def _free_port() -> int:
    for port in range(18740, 18770):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            continue
        finally:
            sock.close()
        return port
    return 0


def _wait_port(port: int, stop_event, seconds: float = 90.0) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        if stop_event.is_set():
            return False
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(0.4)
        try:
            sock.connect(("127.0.0.1", port))
            return True
        except OSError:
            time.sleep(0.25)
        finally:
            sock.close()
    return False


def _ease_process(proc) -> None:
    """Whisper resta sotto al video e lascia liberi almeno due nuclei."""
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        kernel32.GetProcessAffinityMask.argtypes = [
            ctypes.c_void_p,
            POINTER(ctypes.c_size_t),
            POINTER(ctypes.c_size_t),
        ]
        kernel32.GetProcessAffinityMask.restype = ctypes.c_int
        kernel32.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
        kernel32.SetProcessAffinityMask.restype = ctypes.c_int
        kernel32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        kernel32.SetPriorityClass.restype = ctypes.c_int
        handle = getattr(proc, "_handle", None)
        if not handle:
            return
        handle = int(handle)
        kernel32.SetPriorityClass(handle, 0x00004000)
        process_mask = ctypes.c_size_t()
        system_mask = ctypes.c_size_t()
        if not kernel32.GetProcessAffinityMask(
            kernel32.GetCurrentProcess(), byref(process_mask), byref(system_mask)
        ):
            return
        mask = int(system_mask.value or process_mask.value)
        available = bin(mask).count("1")
        drop = 2 if available >= 4 else (1 if available >= 2 else 0)
        for _index in range(drop):
            highest = 1 << (mask.bit_length() - 1)
            mask ^= highest
        if mask:
            kernel32.SetProcessAffinityMask(handle, mask)
    except Exception:
        pass


class WhisperServer:
    def __init__(self, cli: str, model: str, language: str, beam: str = "5"):
        self.cli = cli
        self.model = model
        self.language = language or "it"
        self.beam = beam or "5"
        self.proc = None
        self.port = 0
        self.timed_out = False
        self.last_logprob = 0.0
        self.last_compression = 0.0
        self.last_segments = []

    def start(self, stop_event, wait_sec: float = 90.0) -> str:
        exe = _server_exe(self.cli)
        if not exe:
            return MSG_SERVER_FAIL
        port = _free_port()
        if not port:
            return MSG_SERVER_FAIL
        cores = os.cpu_count() or 2
        threads = max(1, min(6, cores - 2))
        cmd = [
            exe,
            "-m", self.model,
            "-l", self.language,
            "--host", "127.0.0.1",
            "--port", str(port),
            "-nt",
            "-sns",
            "-bs", self.beam,
            "-nth", "0.95",
            "-t", str(threads),
        ]
        try:
            self.proc = subprocess.Popen(
                cmd,
                cwd=os.path.dirname(exe),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=_CREATE_NO_WINDOW,
            )
            _track_proc(self.proc)
            _ease_process(self.proc)
        except OSError:
            return MSG_SERVER_FAIL
        self.port = port
        if not _wait_port(port, stop_event, seconds=wait_sec):
            self.stop()
            return MSG_SERVER_FAIL
        return ""

    def transcribe(self, samples, prompt: str = "", temperature: str = "0") -> str:
        if not self.proc or self.proc.poll() is not None or not self.port:
            return ""
        payload = wav_bytes(samples, _RATE)
        boundary = "rtad" + uuid.uuid4().hex
        parts = []

        def field(name, value):
            parts.append(
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{value}\r\n".encode("utf-8")
            )

        field("response_format", "verbose_json")
        field("language", self.language)
        field("temperature", temperature or "0")
        field("temperature_inc", "0.2")
        if prompt:
            field("prompt", prompt)
        parts.append(
            (
                f"--{boundary}\r\n"
                'Content-Disposition: form-data; name="file"; filename="audio.wav"\r\n'
                "Content-Type: audio/wav\r\n\r\n"
            ).encode("utf-8")
            + payload
            + b"\r\n"
        )
        parts.append(f"--{boundary}--\r\n".encode("utf-8"))
        body = b"".join(parts)
        url = f"http://127.0.0.1:{self.port}/inference"
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "User-Agent": "RTAD",
            },
        )
        self.timed_out = False
        try:
            with urllib.request.urlopen(req, timeout=600) as resp:
                raw = resp.read().decode("utf-8", "replace")
        except TimeoutError:
            self.timed_out = True
            return ""
        except (urllib.error.URLError, OSError):
            return ""
        self.last_logprob = 0.0
        self.last_compression = 0.0
        self.last_segments = []
        text = raw.strip()
        if text.startswith("{"):
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                return keep_phrase(text)
            if isinstance(data, dict):
                logs = []
                comps = []
                for seg in data.get("segments") or []:
                    if not isinstance(seg, dict):
                        continue
                    try:
                        logs.append(float(seg.get("avg_logprob")))
                    except (TypeError, ValueError):
                        pass
                    try:
                        comps.append(float(seg.get("compression_ratio")))
                    except (TypeError, ValueError):
                        pass
                if logs:
                    self.last_logprob = sum(logs) / float(len(logs))
                if comps:
                    self.last_compression = max(comps)
                self.last_segments = [
                    seg for seg in (data.get("segments") or []) if isinstance(seg, dict)
                ]
                return keep_phrase(str(data.get("text") or ""))
        return keep_phrase(text)

    def stop(self) -> None:
        proc = self.proc
        self.proc = None
        if not proc:
            return
        _untrack_proc(proc)
        try:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=3)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


def _ensure_server_binary(on_progress, should_abort, with_model: bool = True) -> dict:
    """Programma, modello e whisper-server. Il modello grosso si scarica solo se manca."""
    import rtad_whisper

    home = rtad_whisper.whisper_home()
    runtime = rtad_whisper.ensure_runtime(
        on_progress=on_progress, should_abort=should_abort, with_model=with_model
    )
    if not runtime.get("ok"):
        return runtime
    if _server_exe(runtime.get("cli") or ""):
        return runtime
    bin_dir = os.path.join(home, "bin")
    try:
        import shutil

        shutil.rmtree(bin_dir, ignore_errors=True)
    except Exception:
        pass
    return rtad_whisper.ensure_runtime(
        on_progress=on_progress, should_abort=should_abort, with_model=with_model
    )


class DictateSession:
    """Ascolta e manda a Whisper un tratto alla volta. Il modello resta carico."""

    def __init__(
        self,
        render: bool,
        ident: str,
        language: str,
        on_event,
        large: bool = False,
        replay: str = "",
        words: str = "",
        pauses: bool = True,
    ):
        self.render = bool(render)
        self.ident = ident or ""
        self.language = language or "it"
        self.large = bool(large)
        self.replay = replay or ""
        self.words = words or ""
        self.pauses = bool(pauses)
        self.on_event = on_event
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.mute_event = threading.Event()
        self.thread = None
        self._prompt = ""
        self._echo = ""
        self._para_break = False
        self._last_end = 0.0
        self._heard = False
        self._quiet_said = False
        self._gap_said = False
        self._tape = None
        self._complete = False
        self._abort = False
        self._reader_done = threading.Event()
        self._said_span = ""
        self._report_at = 0.0
        self._spoken_bucket = -1

    def start(self) -> None:
        self.thread = threading.Thread(target=self._run, name="rtad-dictate", daemon=True)
        self.thread.start()

    def pause(self) -> None:
        self.pause_event.set()

    def resume(self) -> None:
        self.pause_event.clear()
        self._quiet_said = False

    def stop(self) -> None:
        self.stop_event.set()
        self.pause_event.clear()
        thread = self.thread
        if thread and thread is not threading.current_thread():
            thread.join(timeout=8)

    def set_prompt(self, text: str) -> None:
        tail = prompt_tail(text)
        if label_echo(tail):
            tail = ""
        self._prompt = tail

    def _emit(self, kind: str, **data) -> None:
        if not self.on_event:
            return
        payload = {"kind": kind}
        payload.update(data)
        try:
            self.on_event(payload)
        except Exception:
            pass

    def unfinished_audio(self):
        if self._complete:
            return []
        tape = self._tape
        if tape is None:
            return []
        return tape.snapshot()

    def _run(self) -> None:
        tape = ListenTape()
        self._tape = tape
        self._complete = False
        server = None
        reader = None
        failed = False
        wrote_all = False
        voice = bool(self.replay or not self.render)
        try:
            if self.replay:
                tape.add(load_wav_mono(self.replay))
                self._reader_done.set()
                self._emit("status", message=MSG_REPLAYING, speak=True)
            else:
                reader = threading.Thread(
                    target=self._reader, args=(tape,), daemon=True
                )
                reader.start()
            try:
                import rtad_whisper
            except Exception:
                failed = True
                self._emit("error", message=MSG_NO_WHISPER)
                return
            if self.stop_event.is_set() and not self.replay:
                failed = True
                return
            preparing = MSG_PREPARE
            if not self.replay:
                preparing = "In ascolto. Preparo Whisper. Il parlato di adesso resta."
            self._emit("status", message=preparing, speak=False if not self.replay else True)

            last_bucket = {"n": -1}

            def progress(pct, message):
                msg = str(message or "")
                if "grande" in msg.casefold():
                    shown = f"Scaricamento del modello grande: {int(pct)} per cento."
                    bucket = int(pct) // 10
                    speak = voice and bucket != last_bucket["n"]
                    last_bucket["n"] = bucket
                    self._emit("status", message=shown, speak=speak)
                    return
                if msg:
                    self._emit("status", message=msg, speak=voice)

            runtime = _ensure_server_binary(
                progress, self.stop_event.is_set, with_model=not self.large
            )
            if self.stop_event.is_set() and not self.replay:
                failed = True
                self._emit("status", message=MSG_INTERRUPTED, speak=voice)
                return
            if not runtime.get("ok"):
                failed = True
                self._emit("error", message=runtime.get("error") or MSG_NO_WHISPER)
                return
            model = runtime.get("model") or ""
            if self.large:
                got = rtad_whisper.ensure_large_model(
                    on_progress=progress, should_abort=self.stop_event.is_set
                )
                if self.stop_event.is_set() and not self.replay:
                    failed = True
                    self._emit("status", message=MSG_INTERRUPTED, speak=voice)
                    return
                if not got.get("ok"):
                    failed = True
                    self._emit("error", message=got.get("error") or MSG_NO_WHISPER)
                    return
                model = got.get("model") or ""
                self._emit(
                    "status",
                    message="Carico il modello grande. Attendere.",
                    speak=voice,
                )
            server = WhisperServer(
                runtime.get("cli") or "",
                model,
                self.language,
                beam="8" if self.large else "5",
            )
            err = server.start(self.stop_event, wait_sec=180.0 if self.large else 90.0)
            if err:
                failed = True
                self._emit("error", message=err)
                return
            wrote_all = bool(self._write_slices(server, tape) and not self._abort)
            if wrote_all and not self._abort:
                save_unfinished(tape.snapshot())
                if self._abort:
                    clear_unfinished()
                    wrote_all = False
                else:
                    self._complete = True
        finally:
            self.stop_event.set()
            if reader:
                reader.join(timeout=3)
            if server:
                server.stop()
            if not failed:
                kept = bool(wrote_all and os.path.isfile(unfinished_path()))
                self._emit(
                    "stopped",
                    heard=self._heard,
                    replay=bool(self.replay),
                    audio_kept=kept,
                )

    def _reader(self, tape) -> None:
        try:
            self._read_loop(tape)
        finally:
            self._reader_done.set()

    def _read_loop(self, tape) -> None:
        capture = WasapiCapture(self.render, self.ident)
        pending = []

        def on_samples(mono):
            if (
                self.stop_event.is_set()
                or self.pause_event.is_set()
                or self.mute_event.is_set()
            ):
                return
            pending.extend(mono)
            if len(pending) < _RATE // 4:
                return
            block = pending[:]
            del pending[:]
            tape.add(block)

        try:
            capture.start()
            self._emit("listening", via=capture.via)
            capture.read(self.stop_event, on_samples)
            if capture.fault and not self.stop_event.is_set():
                self._emit(
                    "status",
                    message=MSG_CAPTURE_STALL.format(code=f"{capture.fault:08X}"),
                    speak=True,
                )
        except CaptureError as exc:
            if not self.stop_event.is_set():
                self._emit("error", message=exc.message)
            self.stop_event.set()
        except Exception:
            if not self.stop_event.is_set():
                self._emit("error", message=MSG_NO_OUT if self.render else MSG_NO_MIC)
            self.stop_event.set()
        finally:
            if pending and not self.pause_event.is_set() and not self.mute_event.is_set():
                tape.add(pending)
            capture.close()

    def _write_slices(self, server, tape) -> bool:
        covered = 0
        checked = 0
        quiet_for = 0.0
        while not self._abort and not (self.stop_event.is_set() and self.replay):
            if (
                self.pause_event.is_set()
                and not self.stop_event.is_set()
                and not self.replay
            ):
                time.sleep(0.1)
                continue
            total = len(tape)
            if total > checked and not self.replay:
                chunk = tape.slice(checked, total)
                checked = total
                if chunk and _rms(chunk) >= 0.01:
                    quiet_for = 0.0
                    if self._quiet_said:
                        self._quiet_said = False
                        self._emit("status", message=MSG_HEAR, speak=False)
                else:
                    quiet_for += len(chunk) / float(_RATE)
                    if quiet_for >= 8.0 and not self._quiet_said:
                        self._quiet_said = True
                        self._emit(
                            "status",
                            message=self._quiet_message(total),
                            speak=False,
                        )
            stopping = self.stop_event.is_set() and self._reader_done.is_set()
            if not self.replay and not stopping and total - covered < _SLICE:
                self._report_progress(covered, total, speak=False)
                time.sleep(0.05 if self.stop_event.is_set() else 0.15)
                continue
            end = min(total, covered + _SLICE)
            if end - covered < int(_RATE * 0.35):
                if self.replay or stopping:
                    break
                time.sleep(0.15)
                continue
            start = max(0, covered - _OVERLAP) if covered else 0
            samples = tape.slice(start, end)
            slice_start = covered / float(_RATE)
            slice_end = end / float(_RATE)
            if not self.replay and _rms(samples) < 0.004:
                covered = end
                self._quiet_said = True
                self._emit("status", message=self._quiet_message(end), speak=False)
                self._mark_unwritten(slice_start, slice_end)
                self._report_progress(covered, len(tape), speak=False)
                continue
            self._send_slice(server, slice_start, slice_end, samples)
            covered = end
            self._report_progress(
                covered,
                len(tape),
                speak=bool(self.stop_event.is_set() or self.replay),
            )
            if (self.replay or stopping) and covered >= len(tape):
                break
        return (not self._abort) and covered + int(_RATE * 0.35) >= len(tape)

    def _quiet_message(self, samples_taken: int) -> str:
        clock = format_clock(max(0, int(samples_taken)) / float(_RATE))
        pattern = MSG_QUIET_OUT if self.render else MSG_QUIET_MIC
        return pattern.format(clock=clock)

    def _mark_unwritten(self, start, end) -> None:
        """Una riga nel testo, e la stessa frase a voce. Non si inventa il parlato."""
        try:
            start_f = max(0.0, float(start or 0))
            end_f = max(start_f, float(end or 0))
        except (TypeError, ValueError):
            return
        if end_f - start_f < 0.2:
            return
        self._para_break = True
        self._emit(
            "phrase",
            text=missed_stretch(start_f, end_f),
            gap=_GAP_SEC,
            stamp=start_f,
            exact=True,
            speak=True,
        )

    def _only_repeat(self, text: str) -> bool:
        if repeated_only(self._prompt, text):
            return True
        return bool(self._echo) and repeated_only(self._echo, text)

    def _drop_hallucination_tail(self, text: str) -> None:
        """La copia non resta come coda: il tratto dopo non viene inghiottito."""
        if self._prompt and repeated_only(self._prompt, text):
            self._echo = self._prompt
        elif not self._echo:
            tail = prompt_tail(text, 120)
            if tail:
                self._echo = tail
        self._prompt = ""

    def _remember_tail(self, text: str) -> None:
        tail = prompt_tail(text, 120)
        junk_tail = (self._prompt and repeated_only(self._prompt, tail)) or (
            self._echo and repeated_only(self._echo, tail)
        )
        if junk_tail:
            if self._prompt and repeated_only(self._prompt, tail):
                self._echo = self._prompt
            self._prompt = ""
            return
        self._prompt = tail

    def _send_slice(self, server, stamp, end, samples) -> None:
        if not samples:
            self._mark_unwritten(stamp, end)
            return
        audio = normalize_speech(samples)
        prompt = build_prompt(self.words, self._prompt)
        text = server.transcribe(audio, prompt, "0")
        score = server.last_logprob
        segments = list(server.last_segments)
        weak = (not text) or score < -0.6 or server.last_compression > 2.4
        if weak and not server.timed_out and _rms(samples) >= 0.02:
            alt = server.transcribe(audio, "", "0.2")
            if alt and (not text or server.last_logprob > score):
                text = alt
                segments = list(server.last_segments)
        if self.pauses and segments:
            paused = text_with_pauses(segments)
            if paused:
                text = paused
        text = strip_hint(self.words, text)
        if not text:
            self._mark_unwritten(stamp, end)
            return
        raw = text
        if self.pauses and "\n" in text:
            blocks = text.split("\n")
            blocks[0] = trim_overlap(self._prompt, blocks[0])
            text = keep_paragraphs("\n".join(blocks))
        else:
            text = keep_phrase(trim_overlap(self._prompt, text))
        if not text:
            if self._only_repeat(raw):
                self._drop_hallucination_tail(raw)
            self._mark_unwritten(stamp, end)
            return
        if self._only_repeat(text):
            self._drop_hallucination_tail(text)
            self._mark_unwritten(stamp, end)
            return
        self._heard = True
        text = apply_fixes(self.words, text)
        self._remember_tail(text)
        gap = _GAP_SEC if self._para_break else 0.2
        self._para_break = False
        self._emit("phrase", text=text, gap=gap, stamp=stamp, pending=0)

    def _report_progress(self, covered: int, total: int, speak: bool) -> None:
        now = time.time()
        if not speak and now - self._report_at < 1.0:
            return
        self._report_at = now
        done = covered / float(_RATE)
        audio = max(total, covered) / float(_RATE)
        phrase = alignment_phrase(done, audio)
        percent = 100
        if audio >= 0.5 and audio - done >= 1.0:
            percent = int(round(100.0 * done / audio))
        bucket = percent // 10
        say = bool(speak) and bucket != self._spoken_bucket
        if say:
            self._spoken_bucket = bucket
        if phrase == self._said_span and not say:
            return
        self._said_span = phrase
        self._emit("progress", message=phrase, done=done, total=audio, speak=say)


def prefs_path() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "RTAD")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        pass
    return os.path.join(folder, "dictate.json")


def load_prefs() -> dict:
    path = prefs_path()
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    return data


_ENGINES = []
_ENGINES_LOCK = threading.Lock()
_SLICE = 60 * 16000
_OVERLAP = 8 * 16000


def _track_proc(proc) -> None:
    if not proc:
        return
    with _ENGINES_LOCK:
        _ENGINES.append(proc)


def _untrack_proc(proc) -> None:
    with _ENGINES_LOCK:
        _ENGINES[:] = [item for item in _ENGINES if item is not proc]


def release_engines() -> None:
    """Spegne Whisper, così chiudere RTAD chiude anche la finestra e la shell."""
    with _ENGINES_LOCK:
        procs = list(_ENGINES)
        _ENGINES.clear()
    for proc in procs:
        try:
            if proc.poll() is None:
                proc.terminate()
        except Exception:
            pass
    for proc in procs:
        try:
            proc.wait(timeout=2)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


class ListenTape:
    """Tutto l'audio, dal momento di Ascolta fino a Ferma. Non si butta."""

    def __init__(self):
        self._data = array.array("f")
        self._lock = threading.Lock()

    def add(self, mono) -> None:
        if not mono:
            return
        with self._lock:
            self._data.extend(float(item) for item in mono)

    def __len__(self) -> int:
        with self._lock:
            return len(self._data)

    def slice(self, start: int, end: int):
        with self._lock:
            start = max(0, int(start))
            end = min(len(self._data), int(end))
            if end <= start:
                return array.array("f")
            return self._data[start:end]

    def snapshot(self):
        with self._lock:
            return self._data[:]


def _rtad_dir() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "RTAD")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        pass
    return folder


def draft_path() -> str:
    return os.path.join(_rtad_dir(), "dictate-bozza.txt")


def base_path() -> str:
    return os.path.join(_rtad_dir(), "dictate-base.txt")


def unfinished_path() -> str:
    return os.path.join(_rtad_dir(), "dettatura-audio.wav")


def save_draft(text: str) -> None:
    path = draft_path()
    try:
        if not (text or "").strip():
            if os.path.isfile(path):
                os.remove(path)
            return
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
    except OSError:
        pass


def load_draft() -> str:
    try:
        with open(draft_path(), "r", encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return ""


def save_base(text: str) -> None:
    path = base_path()
    try:
        if not (text or "").strip():
            if os.path.isfile(path):
                os.remove(path)
            return
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
    except OSError:
        pass


def load_base() -> str:
    try:
        with open(base_path(), "r", encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return ""


def save_unfinished(samples) -> None:
    if not samples or len(samples) < 16000:
        return
    try:
        with open(unfinished_path(), "wb") as handle:
            handle.write(wav_bytes(samples, 16000))
    except OSError:
        pass


def clear_unfinished() -> None:
    try:
        if os.path.isfile(unfinished_path()):
            os.remove(unfinished_path())
    except OSError:
        pass


def load_wav_mono(path: str):
    try:
        with open(path, "rb") as handle:
            blob = handle.read()
    except OSError:
        return []
    if len(blob) < 44 or blob[:4] != b"RIFF":
        return []
    data = blob[44:]
    count = len(data) // 2
    if count <= 0:
        return []
    values = struct.unpack("<" + "h" * count, data[: count * 2])
    return [item / 32768.0 for item in values]


def save_prefs(data: dict) -> None:
    try:
        with open(prefs_path(), "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
    except OSError:
        pass


def default_folder() -> str:
    home = os.path.expanduser("~")
    docs = os.path.join(home, "Documents")
    if not os.path.isdir(docs):
        docs = home
    folder = os.path.join(docs, "RTAD Dettature")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        return docs
    return folder


def last_save_folder() -> str:
    """La cartella dell'ultima dettatura. Non è quella dei video."""
    data = load_prefs()
    own = str(data.get("folder") or "")
    if own and os.path.isdir(own):
        return own
    return default_folder()


def remember_save_folder(path: str) -> None:
    folder = os.path.dirname(path) if path and os.path.isfile(path) else path
    if not folder or not os.path.isdir(folder):
        return
    data = load_prefs()
    data["folder"] = folder
    save_prefs(data)


def said_yes(answer) -> bool:
    """Sì della finestra di RTAD, e Sì della finestra di Windows."""
    try:
        import wx
    except Exception:
        return False
    return answer in (wx.YES, wx.ID_YES, wx.ID_OK)


def ask_stop(parent, speaker, done: bool = False) -> str:
    """save, keep o cancel. Esc e Annulla non fermano."""
    import wx

    question = MSG_ASK_DONE if done else MSG_ASK_STOP
    speaker(question)
    dialog = wx.Dialog(
        parent,
        title="Dettatura vocale",
        size=(640, 280),
        style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
    )
    panel = wx.Panel(dialog, style=wx.TAB_TRAVERSAL)
    root = wx.BoxSizer(wx.VERTICAL)
    text = wx.StaticText(panel, label=question)
    text.SetName("Domanda")
    text.Wrap(580)
    root.Add(text, 1, wx.EXPAND | wx.ALL, 12)
    buttons = wx.BoxSizer(wx.HORIZONTAL)
    keep = wx.Button(panel, label="&Tieni il testo")
    save = wx.Button(panel, label="&Salva e azzera")
    cancel = wx.Button(panel, label="&Annulla")
    choice = {"value": "cancel"}
    ending = {"on": False}

    def choose(value):
        def handler(_event=None):
            if ending["on"]:
                return
            ending["on"] = True
            choice["value"] = value
            dialog.EndModal(wx.ID_OK if value != "cancel" else wx.ID_CANCEL)
        return handler

    def on_key(event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            choose("cancel")()
            return
        event.Skip()

    keep.Bind(wx.EVT_BUTTON, choose("keep"))
    save.Bind(wx.EVT_BUTTON, choose("save"))
    cancel.Bind(wx.EVT_BUTTON, choose("cancel"))
    dialog.Bind(wx.EVT_CHAR_HOOK, on_key)
    dialog.Bind(wx.EVT_CLOSE, choose("cancel"))
    for button in (keep, save, cancel):
        buttons.Add(button, 0, wx.RIGHT, 8)
    root.Add(buttons, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
    panel.SetSizer(root)
    dialog.SetSizer(wx.BoxSizer(wx.VERTICAL))
    dialog.GetSizer().Add(panel, 1, wx.EXPAND)
    keep.SetFocus()
    dialog.ShowModal()
    try:
        dialog.Unbind(wx.EVT_CLOSE)
    except Exception:
        pass
    dialog.Destroy()
    return choice["value"]


def ask_close(parent, speaker) -> str:
    """keep, save o cancel. Tieni è il pulsante già pronto."""
    import wx

    speaker(MSG_ASK_CLOSE)
    dialog = wx.Dialog(
        parent,
        title="Dettatura vocale",
        size=(640, 280),
        style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
    )
    panel = wx.Panel(dialog, style=wx.TAB_TRAVERSAL)
    root = wx.BoxSizer(wx.VERTICAL)
    text = wx.StaticText(panel, label=MSG_ASK_CLOSE)
    text.SetName("Domanda")
    text.Wrap(580)
    root.Add(text, 1, wx.EXPAND | wx.ALL, 12)
    buttons = wx.BoxSizer(wx.HORIZONTAL)
    keep = wx.Button(panel, label="&Tieni il testo")
    save = wx.Button(panel, label="&Salva e chiudi")
    cancel = wx.Button(panel, label="&Annulla")
    choice = {"value": "cancel"}
    ending = {"on": False}

    def choose(value):
        def handler(_event=None):
            if ending["on"]:
                return
            ending["on"] = True
            choice["value"] = value
            dialog.EndModal(wx.ID_OK if value != "cancel" else wx.ID_CANCEL)
        return handler

    def on_key(event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            choose("cancel")()
            return
        event.Skip()

    keep.Bind(wx.EVT_BUTTON, choose("keep"))
    save.Bind(wx.EVT_BUTTON, choose("save"))
    cancel.Bind(wx.EVT_BUTTON, choose("cancel"))
    dialog.Bind(wx.EVT_CHAR_HOOK, on_key)
    dialog.Bind(wx.EVT_CLOSE, choose("cancel"))
    for button in (keep, save, cancel):
        buttons.Add(button, 0, wx.RIGHT, 8)
    root.Add(buttons, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
    panel.SetSizer(root)
    dialog.SetSizer(wx.BoxSizer(wx.VERTICAL))
    dialog.GetSizer().Add(panel, 1, wx.EXPAND)
    keep.SetFocus()
    dialog.ShowModal()
    try:
        dialog.Unbind(wx.EVT_CLOSE)
    except Exception:
        pass
    dialog.Destroy()
    return choice["value"]


_OPEN_DIALOGS = []


def _drop_dialog(dialog) -> None:
    """Toglie la dettatura anche se, dopo il salvataggio, la finestra resta nascosta."""
    if dialog is None:
        return
    try:
        _OPEN_DIALOGS.remove(dialog)
    except ValueError:
        pass
    try:
        dialog._closing = True
        dialog._destroying = True
        dialog.shutdown()
    except Exception:
        pass
    try:
        import wx

        dialog.Unbind(wx.EVT_CLOSE)
    except Exception:
        pass
    try:
        dialog.Hide()
    except Exception:
        pass
    try:
        dialog.Destroy()
    except Exception:
        pass


def force_close_dialogs() -> None:
    for dialog in list(_OPEN_DIALOGS):
        _drop_dialog(dialog)
    release_engines()


def _living_dialog():
    for dialog in list(_OPEN_DIALOGS):
        try:
            if dialog and not getattr(dialog, "_closing", False):
                return dialog
        except Exception:
            continue
    return None


def open_dialog(parent, speaker):
    """Finestra a sé, come il riproduttore. La principale resta utilizzabile."""
    speaker = speaker or (lambda _text: None)
    try:
        import wx
    except Exception as exc:
        speaker(f"Dettatura non disponibile: {exc}")
        return None
    current = _living_dialog()
    if current is not None:
        try:
            if current.IsIconized():
                current.Iconize(False)
            current.Show()
            current.Raise()
        except Exception:
            pass
        try:
            current._say("La dettatura è già aperta.")
        except Exception:
            speaker("La dettatura è già aperta.")
        return current
    dialog = _DictateDialog(parent, speaker)
    _OPEN_DIALOGS.append(dialog)
    dialog.Show()
    try:
        dialog.Raise()
    except Exception:
        pass
    try:
        import rtad_cycle

        rtad_cycle.bind_another(
            dialog,
            lambda p=parent, s=speaker: open_dialog(p, s),
        )
    except Exception:
        pass
    return dialog


class _DictateDialog:
    def __new__(cls, parent, speaker):
        import wx

        class Dialog(wx.Frame):
            def __init__(self):
                super().__init__(
                    None,
                    title="Dettatura vocale",
                    size=(860, 760),
                    style=wx.DEFAULT_FRAME_STYLE,
                )
                self._owner = parent
                try:
                    icon = parent.GetIcon() if parent is not None else wx.NullIcon
                    if icon.IsOk():
                        self.SetIcon(icon)
                except Exception:
                    pass
                try:
                    self.CentreOnScreen()
                except Exception:
                    pass
                self.speaker = speaker
                self.prefs = load_prefs()
                self.session = None
                self._listening = False
                self._paused = False
                self._dirty = False
                self._finishing = False
                self._after = ""
                self._replaying = False
                self._writing = False
                self._phrase = MSG_WAIT
                self._spoken = ""
                self._missed = []
                self._clock = 0.0
                self._clock_on = False
                self._continue_clock = False
                self._resume_clock = 0.0
                self._last_status_at = 0.0
                self._status_armed = False
                self._status_released = False
                self._saved_text = ""
                self._done_sec = 0.0
                self._total_sec = 0.0
                self.mics = []
                self.outs = []
                panel = wx.Panel(self, style=wx.TAB_TRAVERSAL)
                root = wx.BoxSizer(wx.VERTICAL)
                self.help = wx.StaticText(panel, label=INSTRUCTION)
                self.help.SetName("Istruzioni")
                root.Add(self.help, 0, wx.EXPAND | wx.ALL, 8)
                status_row = wx.BoxSizer(wx.HORIZONTAL)
                status_name = wx.StaticText(panel, label="Stato")
                status_name.SetName("Stato")
                status_name.Bind(wx.EVT_LEFT_DOWN, self._on_status_click)
                status_row.Add(status_name, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
                self.status = wx.StaticText(panel, label=MSG_WAIT)
                self.status.SetName("Stato")
                self.status.Bind(wx.EVT_LEFT_DOWN, self._on_status_click)
                status_row.Add(self.status, 1, wx.EXPAND)
                root.Add(status_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                self.progress_label = wx.StaticText(panel, label="Avanzamento. In attesa.")
                self.progress_label.SetName("Avanzamento")
                self.progress_label.Bind(wx.EVT_LEFT_DOWN, self._on_status_click)
                root.Add(self.progress_label, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
                self.gauge = wx.Gauge(panel, range=100, style=wx.GA_HORIZONTAL | wx.GA_SMOOTH)
                self.gauge.SetName("Avanzamento")
                try:
                    self.gauge.SetCanFocus(False)
                except Exception:
                    pass
                self.gauge.Bind(wx.EVT_LEFT_DOWN, self._on_status_click)
                root.Add(self.gauge, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                grid = wx.FlexGridSizer(2, 4, 6, 8)
                grid.AddGrowableCol(1, 1)
                grid.AddGrowableCol(3, 1)
                grid.Add(wx.StaticText(panel, label="Da dove"), 0, wx.ALIGN_CENTER_VERTICAL)
                self.source = wx.Choice(panel, choices=[SOURCE_MIC, SOURCE_OUT])
                self.source.SetName("Da dove")
                grid.Add(self.source, 1, wx.EXPAND)
                grid.Add(wx.StaticText(panel, label="Dispositivo"), 0, wx.ALIGN_CENTER_VERTICAL)
                self.device = wx.Choice(panel, choices=[DEFAULT_DEVICE])
                self.device.SetName("Dispositivo")
                grid.Add(self.device, 1, wx.EXPAND)
                grid.Add(wx.StaticText(panel, label="Lingua"), 0, wx.ALIGN_CENTER_VERTICAL)
                self.language = wx.Choice(panel, choices=list(LANGS))
                self.language.SetName("Lingua")
                grid.Add(self.language, 1, wx.EXPAND)
                grid.Add(wx.StaticText(panel, label="Precisione"), 0, wx.ALIGN_CENTER_VERTICAL)
                self.precision = wx.Choice(panel, choices=list(PRECS))
                self.precision.SetName("Precisione")
                grid.Add(self.precision, 1, wx.EXPAND)
                root.Add(grid, 0, wx.EXPAND | wx.ALL, 8)
                words_caption = wx.StaticText(panel, label=WORDS_LABEL)
                words_caption.SetName(WORDS_LABEL)
                root.Add(words_caption, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                self.words = wx.TextCtrl(panel, value=self.prefs.get("words") or "")
                self.words.SetName(WORDS_LABEL)
                self._hint(self.words, "parmigiano = Parmisano, irisina")
                root.Add(self.words, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                name_caption = wx.StaticText(panel, label=NAME_LABEL)
                name_caption.SetName(NAME_LABEL)
                root.Add(name_caption, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                self.name = wx.TextCtrl(panel, value=self.prefs.get("name") or "")
                self.name.SetName(NAME_LABEL)
                self._hint(self.name, NAME_LABEL)
                root.Add(self.name, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                self.mark = wx.CheckBox(panel, label=MARK_LABEL)
                self.mark.SetName(MARK_LABEL)
                root.Add(self.mark, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                self.pauses = wx.CheckBox(panel, label=PAUSE_LABEL)
                self.pauses.SetName(PAUSE_LABEL)
                self.pauses.SetValue(bool(self.prefs.get("pauses", True)))
                self.pauses.Bind(wx.EVT_CHECKBOX, self._on_pauses)
                self.words.Bind(wx.EVT_TEXT, self._on_words)
                root.Add(self.pauses, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                text_caption = wx.StaticText(panel, label=TEXT_LABEL)
                text_caption.SetName(TEXT_LABEL)
                root.Add(text_caption, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                self.text = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_RICH2)
                self.text.SetName(TEXT_LABEL)
                self._hint(self.text, TEXT_LABEL)
                self.text.Bind(wx.EVT_TEXT, self._on_type)
                root.Add(self.text, 1, wx.EXPAND | wx.ALL, 8)
                find_row = wx.BoxSizer(wx.HORIZONTAL)
                find_caption = wx.StaticText(panel, label=SEARCH_LABEL)
                find_caption.SetName(SEARCH_LABEL)
                find_row.Add(find_caption, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
                self.search = wx.TextCtrl(panel, style=wx.TE_PROCESS_ENTER)
                self.search.SetName(SEARCH_LABEL)
                self._hint(self.search, SEARCH_LABEL)
                self.search.Bind(wx.EVT_TEXT_ENTER, self._find)
                find_row.Add(self.search, 1, wx.EXPAND)
                self.btn_find_prev = wx.Button(panel, label="Trova precedente")
                self.btn_find_prev.Bind(
                    wx.EVT_BUTTON, lambda event: self._find(event, previous=True)
                )
                find_row.Add(self.btn_find_prev, 0, wx.LEFT, 8)
                self.btn_find = wx.Button(panel, label="Trova ancora")
                self.btn_find.Bind(wx.EVT_BUTTON, self._find)
                find_row.Add(self.btn_find, 0, wx.LEFT, 8)
                root.Add(find_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                buttons = wx.BoxSizer(wx.HORIZONTAL)
                self.btn_listen = wx.Button(panel, label="Asc&olta")
                self.btn_pause = wx.Button(panel, label="Pa&usa")
                self.btn_resume = wx.Button(panel, label="Ripren&di")
                self.btn_stop = wx.Button(panel, label="F&erma")
                self.btn_save = wx.Button(panel, label="Salva testo")
                self.btn_copy = wx.Button(panel, label="Copia tutto")
                self.btn_clear = wx.Button(panel, label="Azzera")
                self.btn_close = wx.Button(panel, label="Chiudi")
                for button, handler in (
                    (self.btn_listen, self._listen),
                    (self.btn_pause, self._pause),
                    (self.btn_resume, self._resume),
                    (self.btn_stop, self._stop),
                    (self.btn_save, self._save),
                    (self.btn_copy, self._copy),
                    (self.btn_clear, self._clear),
                    (self.btn_close, self._close),
                ):
                    button.Bind(wx.EVT_BUTTON, handler)
                    buttons.Add(button, 0, wx.RIGHT, 6)
                root.Add(buttons, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                panel.SetSizer(root)
                self._apply_prefs()
                self.source.Bind(wx.EVT_CHOICE, self._on_source)
                self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
                self.Bind(wx.EVT_KEY_UP, self._on_key_up)
                self.Bind(wx.EVT_CLOSE, self._close)
                self._last_focus_ctrl = None
                self._return_insert = None
                self._dictate_had_deactivate = False
                self._dictate_restoring_focus = False
                self.Bind(wx.EVT_ACTIVATE, self._on_activate)
                self.Bind(wx.EVT_ICONIZE, self._on_iconize)
                self.Bind(wx.EVT_CHILD_FOCUS, self._on_child_focus)
                self._buttons()
                self._restore_draft()
                self.timer = wx.Timer(self)
                self.Bind(wx.EVT_TIMER, self._tick, self.timer)
                wx.CallAfter(self.source.SetFocus)
                wx.CallAfter(self._offer_replay)

            def _apply_prefs(self) -> None:
                source = self.prefs.get("source") or "mic"
                self.source.SetSelection(1 if source == "hear" else 0)
                lang = self.prefs.get("language") or "it"
                index = {"it": 0, "en": 1, "auto": 2}.get(lang, 0)
                self.language.SetSelection(index)
                precise = self.prefs.get("precision") or "fast"
                self.precision.SetSelection(1 if precise == "large" else 0)
                self._fill_devices()
                self._apply_mark()

            def _hear(self) -> bool:
                return self.source.GetSelection() == 1

            def _lang(self) -> str:
                label = self.language.GetStringSelection() or LANGS[0]
                return LANG_CODE.get(label, "it")

            def _large(self) -> bool:
                return self.precision.GetSelection() == 1

            def _device_id(self) -> str:
                selection = self.device.GetSelection()
                items = self.outs if self._hear() else self.mics
                if selection <= 0:
                    return ""
                index = selection - 1
                if 0 <= index < len(items):
                    return items[index].get("id") or ""
                return ""

            def _fill_devices(self) -> None:
                render = self._hear()
                items = []
                for _attempt in range(2):
                    try:
                        items = list_endpoints(render)
                    except Exception:
                        items = []
                    if items:
                        break
                if render:
                    self.outs = items
                else:
                    self.mics = items
                labels = [DEFAULT_DEVICE] + [item["name"] for item in items]
                self.device.Clear()
                self.device.AppendItems(labels)
                wanted = self.prefs.get("device_hear" if render else "device_mic") or ""
                selection = 0
                if wanted:
                    for index, item in enumerate(items):
                        if item.get("id") == wanted:
                            selection = index + 1
                            break
                self.device.SetSelection(selection)

            def _apply_mark(self) -> None:
                key = "mark_hear" if self._hear() else "mark_mic"
                if key in self.prefs:
                    self.mark.SetValue(bool(self.prefs.get(key)))
                else:
                    self.mark.SetValue(self._hear())

            def _on_pauses(self, _event) -> None:
                if self.session:
                    self.session.pauses = bool(self.pauses.GetValue())
                self._remember()

            def _on_words(self, _event) -> None:
                self._remember()
                self._apply_words_to_text()

            def _apply_words_to_text(self) -> None:
                words = self.words.GetValue()
                if self.session:
                    self.session.words = words
                body = self.text.GetValue()
                fixed = apply_fixes(words, body)
                if self.session:
                    self.session.set_prompt(fixed)
                if fixed == body:
                    return
                point = self.text.GetInsertionPoint()
                end = self.text.GetLastPosition()
                self._writing = True
                try:
                    self.text.ChangeValue(fixed)
                except Exception:
                    self.text.SetValue(fixed)
                self._writing = False
                self._dirty = True
                if point != end:
                    try:
                        self.text.SetInsertionPoint(min(point, self.text.GetLastPosition()))
                    except Exception:
                        pass
                else:
                    self.text.SetInsertionPointEnd()
                save_draft(fixed)

            def _on_source(self, _event) -> None:
                self._fill_devices()
                self._remember()
                self._apply_mark()

            def _remember(self) -> None:
                self.prefs["source"] = "hear" if self._hear() else "mic"
                self.prefs["language"] = self._lang()
                self.prefs["precision"] = "large" if self._large() else "fast"
                self.prefs["name"] = self.name.GetValue()
                self.prefs["words"] = self.words.GetValue()
                self.prefs["pauses"] = bool(self.pauses.GetValue())
                ident = self._device_id()
                if self._hear():
                    self.prefs["device_hear"] = ident
                    self.prefs["mark_hear"] = bool(self.mark.GetValue())
                else:
                    self.prefs["device_mic"] = ident
                    self.prefs["mark_mic"] = bool(self.mark.GetValue())
                save_prefs(self.prefs)

            def _buttons(self) -> None:
                self.btn_listen.Enable(not self._listening)
                self.btn_pause.Enable(self._listening and not self._paused)
                self.btn_resume.Enable(self._paused)
                self.btn_stop.Enable(self._listening or self._paused)
                busy = self._listening or self._paused
                self.source.Enable(not busy)
                self.device.Enable(not busy)
                self.language.Enable(not busy)
                self.precision.Enable(not busy)

            def _remember_stretch(self, line: str) -> None:
                self._missed = remember_stretch(getattr(self, "_missed", ()), line)

            def _say(self, phrase: str, speak: bool = True) -> None:
                self._phrase = phrase
                self._paint()
                sentence = attach_stretches(phrase, getattr(self, "_missed", ()))
                if speak and sentence and sentence != self._spoken:
                    self._spoken = sentence
                    self.speaker(sentence)

            def _paint(self) -> None:
                phrase = self._phrase
                if self._clock_on and phrase in (
                    MSG_LISTEN_MIC, MSG_LISTEN_OUT, MSG_RESUME_MIC, MSG_RESUME_OUT, MSG_HEAR,
                ):
                    phrase = f"{phrase} {format_clock(self._clock)}."
                shown = attach_stretches(phrase, getattr(self, "_missed", ()))
                if self.status.GetLabel() != shown:
                    self.status.SetLabel(shown)
                    self.Layout()

            def _tick(self, _event) -> None:
                if self._clock_on and not self._paused:
                    self._clock += 0.5
                    self._paint()

            def _on_type(self, _event) -> None:
                if self._writing:
                    return
                self._dirty = self.text.GetValue() != self._saved_text

            def _append(self, phrase: str, gap: float, stamp: float) -> None:
                body = append_phrase(
                    self.text.GetValue(),
                    phrase,
                    gap,
                    stamp,
                    bool(self.mark.GetValue()),
                )
                if body == self.text.GetValue():
                    return
                point = self.text.GetInsertionPoint()
                end = self.text.GetLastPosition()
                self._writing = True
                try:
                    self.text.ChangeValue(body)
                except Exception:
                    self.text.SetValue(body)
                self._writing = False
                self._dirty = True
                if point != end:
                    try:
                        self.text.SetInsertionPoint(min(point, self.text.GetLastPosition()))
                    except Exception:
                        pass
                else:
                    self.text.SetInsertionPointEnd()
                save_draft(body)

            def _append_exact(self, line: str) -> None:
                """Una riga intera, senza timbro e senza incollarla alla frase prima."""
                line = (line or "").strip()
                if not line:
                    return
                body = self.text.GetValue()
                if body.strip():
                    body = body.rstrip() + "\n" + line
                else:
                    body = line
                point = self.text.GetInsertionPoint()
                end = self.text.GetLastPosition()
                self._writing = True
                try:
                    self.text.ChangeValue(body)
                except Exception:
                    self.text.SetValue(body)
                self._writing = False
                self._dirty = True
                if point != end:
                    try:
                        self.text.SetInsertionPoint(min(point, self.text.GetLastPosition()))
                    except Exception:
                        pass
                else:
                    self.text.SetInsertionPointEnd()
                save_draft(body)

            def _restore_draft(self) -> None:
                body = load_draft()
                if label_echo(body):
                    save_draft("")
                    body = ""
                if not body.strip():
                    self._say(MSG_WAIT)
                    return
                self._writing = True
                self.text.SetValue(body)
                self._writing = False
                self._saved_text = ""
                self._dirty = True
                self._apply_words_to_text()
                self._say(MSG_DRAFT)

            def _offer_replay(self) -> None:
                if getattr(self, "_closing", False) or self._listening or self._replaying:
                    return
                if getattr(self, "_replay_declined", False):
                    return
                if not os.path.isfile(unfinished_path()):
                    return
                self.speaker(MSG_REPLAY)
                answer = wx.MessageBox(
                    MSG_REPLAY,
                    "Dettatura vocale",
                    wx.YES_NO | wx.ICON_QUESTION,
                    self,
                )
                if not said_yes(answer):
                    self._replay_declined = True
                    return
                self._start_replay()

            def _start_replay(self) -> None:
                base = load_base()
                self._writing = True
                self.text.SetValue(base)
                self._writing = False
                save_draft(base)
                self._replaying = True
                self._listening = True
                self._paused = False
                self._audio_kept_said = False
                self._missed = []
                self._buttons()
                self._say(MSG_REPLAYING)
                session = DictateSession(
                    False,
                    "",
                    self._lang(),
                    self._on_session,
                    large=self._large(),
                    replay=unfinished_path(),
                    words=self.words.GetValue(),
                    pauses=bool(self.pauses.GetValue()),
                )
                session.set_prompt(base)
                self.session = session
                session.start()

            def _listen(self, _event=None) -> None:
                try:
                    self._listen_now()
                except Exception as exc:
                    self._listening = False
                    self._paused = False
                    self._replaying = False
                    try:
                        self._buttons()
                    except Exception:
                        pass
                    self._say(f"Ascolto non partito. {exc}")

            def _listen_now(self) -> None:
                if self._listening:
                    self._say(MSG_ALREADY)
                    return
                if os.path.isfile(unfinished_path()) and not getattr(self, "_replay_declined", False):
                    self._offer_replay()
                    if self._replaying:
                        return
                self._remember()
                save_base(self.text.GetValue())
                try:
                    import rtad_whisper
                except Exception:
                    self._say(MSG_NO_WHISPER)
                    return
                large = self._large()
                if large and not rtad_whisper.large_is_ready():
                    self.speaker(MSG_ASK_LARGE)
                    answer = wx.MessageBox(
                        MSG_ASK_LARGE,
                        "Dettatura vocale",
                        wx.YES_NO | wx.ICON_QUESTION,
                        self,
                    )
                    if not said_yes(answer):
                        self.precision.SetSelection(0)
                        self._remember()
                        self._say(MSG_LARGE_NO)
                        return
                elif not large and not rtad_whisper.whisper_is_ready():
                    self.speaker(MSG_ASK_DOWNLOAD)
                    answer = wx.MessageBox(
                        MSG_ASK_DOWNLOAD,
                        "Dettatura vocale",
                        wx.YES_NO | wx.ICON_QUESTION,
                        self,
                    )
                    if not said_yes(answer):
                        self._say(MSG_DOWNLOAD_NO)
                        return
                self._paused = False
                self._listening = True
                self._audio_kept_said = False
                if self.text.GetValue().strip():
                    self._continue_clock = True
                    if self._resume_clock:
                        self._clock = self._resume_clock
                else:
                    self._missed = []
                    self._continue_clock = False
                    self._clock = 0.0
                    self._resume_clock = 0.0
                self._clock_on = False
                self._buttons()
                self._say(MSG_PREPARE)
                session = DictateSession(
                    self._hear(),
                    self._device_id(),
                    self._lang(),
                    self._on_session,
                    large=self._large(),
                    words=self.words.GetValue(),
                    pauses=bool(self.pauses.GetValue()),
                )
                session.set_prompt(self.text.GetValue())
                self.session = session
                session.start()

            def _on_session(self, event) -> None:
                wx.CallAfter(self._handle, event)

            def _handle(self, event) -> None:
                if getattr(self, "_closing", False):
                    return
                try:
                    if self.IsBeingDeleted():
                        return
                except Exception:
                    return
                kind = event.get("kind")
                if self.session is None and kind not in ("phrase", "stopped", "progress"):
                    return
                if kind == "error":
                    self.session = None
                    self._finishing = False
                    self._replaying = False
                    self._finish_listen(event.get("message") or MSG_SERVER_FAIL)
                    return
                if kind == "status":
                    self._say(event.get("message") or "", speak=bool(event.get("speak")))
                    return
                if kind == "progress":
                    self._show_progress(
                        event.get("done"),
                        event.get("total"),
                        speak=bool(event.get("speak")),
                    )
                    return
                if kind == "listening":
                    self._listening = True
                    if not self._paused:
                        if not self._continue_clock:
                            self._clock = 0.0
                        self._clock_on = True
                        if not self.timer.IsRunning():
                            self.timer.Start(500)
                        heard = MSG_LISTEN_MIC
                        if self._hear():
                            heard = (
                                MSG_LISTEN_HOOK
                                if event.get("via") == "uscita"
                                else MSG_LISTEN_OUT
                            )
                        self._say(heard, speak=not self._hear())
                    self._buttons()
                    return
                if kind == "phrase":
                    text = event.get("text") or ""
                    if event.get("exact"):
                        self._append_exact(text)
                        if text.strip():
                            self._remember_stretch(text)
                            self._say(text, speak=bool(event.get("speak", True)))
                        return
                    self._append(
                        text,
                        float(event.get("gap") or 0),
                        float(event.get("stamp") or 0),
                    )
                    return
                if kind == "stopped":
                    finishing = self._finishing
                    replaying = self._replaying or bool(event.get("replay"))
                    choice = self._after
                    self._after = ""
                    self.session = None
                    self._finishing = False
                    self._replaying = False
                    self._listening = False
                    self._paused = False
                    self._clock_on = False
                    try:
                        self.timer.Stop()
                    except Exception:
                        pass
                    self._buttons()
                    if replaying:
                        save_draft(self.text.GetValue())
                        self._dirty = bool(self.text.GetValue().strip())
                        self._say(MSG_REPLAY_DONE)
                        self._note_audio_kept(event)
                        return
                    if finishing:
                        self._finish_choice(choice)
                        self._note_audio_kept(event)
                        return
                    self._note_audio_kept(event)
                    return

            def _note_audio_kept(self, event) -> None:
                if not event.get("audio_kept"):
                    return
                if not os.path.isfile(unfinished_path()):
                    return
                if getattr(self, "_audio_kept_said", False):
                    return
                self._audio_kept_said = True
                self._say(MSG_AUDIO_KEPT)

            def _finish_listen(self, phrase: str) -> None:
                self._listening = False
                self._paused = False
                self._clock_on = False
                self.timer.Stop()
                self._buttons()
                self._say(phrase)

            def _pause(self, _event=None) -> None:
                if not self._listening or self._paused:
                    self._say(MSG_NOT_LISTENING if not self._listening else MSG_NOT_PAUSED)
                    return
                self._paused = True
                if self.session:
                    self.session.pause()
                self._buttons()
                self._say(MSG_PAUSE)

            def _resume(self, _event=None) -> None:
                if not self._paused:
                    self._say(MSG_NOT_LISTENING if not self._listening else MSG_NOT_PAUSED)
                    return
                self._paused = False
                if self.session:
                    self.session.resume()
                self._buttons()
                self._say(
                    MSG_RESUME_OUT if self._hear() else MSG_RESUME_MIC,
                    speak=not self._hear(),
                )

            def _shield(self) -> None:
                """Con Ciò che senti, la voce di questa finestra non entra nel testo."""
                session = self.session
                if session and self._hear():
                    session.mute_event.set()

            def _unshield(self) -> None:
                session = self.session
                if session:
                    session.mute_event.clear()

            def _halt(self) -> None:
                session = self.session
                self.session = None
                self._listening = False
                self._paused = False
                self._clock_on = False
                try:
                    self.timer.Stop()
                except Exception:
                    pass
                self._buttons()
                if session:
                    session.stop_event.set()
                    session.pause_event.clear()
                    threading.Thread(
                        target=session.stop, name="rtad-dictate-stop", daemon=True
                    ).start()

            def _finish_choice(self, choice: str) -> None:
                if choice == "ask":
                    if not self.text.GetValue().strip():
                        self._say(MSG_STOP_EMPTY)
                        return
                    choice = ask_stop(self, self.speaker, done=True)
                    if choice == "cancel":
                        save_draft(self.text.GetValue())
                        self._dirty = True
                        self._resume_clock = self._clock
                        self._continue_clock = True
                        self._say(MSG_STOP)
                        return
                if choice == "save":
                    name = self._save(speak=False)
                    if not name:
                        save_draft(self.text.GetValue())
                        self._dirty = True
                        self._say("Salvataggio annullato. Il testo resta qui.")
                        return
                    self._wipe()
                    self._resume_clock = 0.0
                    self._continue_clock = False
                    self._say(MSG_STOP_SAVED.format(name=name))
                    return
                save_draft(self.text.GetValue())
                heard = bool(self.text.GetValue().strip())
                self._dirty = heard
                self._resume_clock = self._clock if heard else 0.0
                self._continue_clock = heard
                self._say(MSG_STOP if heard else MSG_STOP_EMPTY)

            def _stop(self, _event=None) -> None:
                if self._finishing or self._replaying:
                    self._say(MSG_FINISH)
                    return
                if not self._listening and not self._paused:
                    self._say(MSG_NOT_LISTENING)
                    return
                if self.text.GetValue().strip():
                    self._shield()
                    choice = ask_stop(self, self.speaker)
                    if choice == "cancel":
                        self._say(MSG_CONTINUE, speak=not self._hear())
                        self._unshield()
                        return
                    self._after = choice
                else:
                    self._after = "ask"
                self._finishing = True
                if self.session:
                    self.session.mute_event.set()
                    self.session.stop_event.set()
                self._buttons()
                self._say(MSG_FINISH)

            def _wipe(self) -> None:
                self._missed = []
                self._writing = True
                self.text.SetValue("")
                self._writing = False
                self._saved_text = ""
                self._dirty = False
                save_draft("")
                save_base("")
                if self.session:
                    self.session.set_prompt("")

            def _save(self, _event=None, speak: bool = True) -> str:
                body = self.text.GetValue()
                if not body.strip():
                    self._say(MSG_NEED_TEXT)
                    return ""
                import datetime

                self._remember()
                folder = last_save_folder()
                name = file_name(self.name.GetValue(), datetime.datetime.now())
                dialog = wx.FileDialog(
                    self,
                    "Salva il testo della dettatura",
                    defaultDir=folder if os.path.isdir(folder) else default_folder(),
                    defaultFile=name,
                    wildcard="Testo (*.txt)|*.txt",
                    style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
                )
                if dialog.ShowModal() != wx.ID_OK:
                    dialog.Destroy()
                    return ""
                path = dialog.GetPath()
                dialog.Destroy()
                try:
                    with open(path, "w", encoding="utf-8") as handle:
                        handle.write(body)
                        if not body.endswith("\n"):
                            handle.write("\n")
                except OSError as exc:
                    self._say(MSG_SAVE_FAIL.format(err=exc))
                    return ""
                remember_save_folder(path)
                self.prefs = load_prefs()
                self._saved_text = body
                self._dirty = False
                save_draft("")
                if not (self._listening or self._finishing or self._replaying):
                    clear_unfinished()
                saved = os.path.basename(path)
                if speak:
                    if self._listening or self._finishing or self._replaying:
                        self._say(MSG_SAVED_PARTIAL.format(name=saved))
                    else:
                        self._say(MSG_SAVED.format(name=saved))
                return saved

            def _copy(self, _event=None) -> None:
                body = self.text.GetValue()
                if not body.strip():
                    self._say(MSG_NOTHING)
                    return
                if wx.TheClipboard.Open():
                    wx.TheClipboard.SetData(wx.TextDataObject(body))
                    wx.TheClipboard.Close()
                    self._say(MSG_COPIED)
                else:
                    self._say(MSG_NOTHING)

            def _clear(self, _event=None) -> None:
                if not self.text.GetValue().strip():
                    self._say(MSG_NEED_TEXT)
                    return
                self.speaker(MSG_ASK_CLEAR)
                answer = wx.MessageBox(
                    MSG_ASK_CLEAR,
                    "Dettatura vocale",
                    wx.YES_NO | wx.ICON_QUESTION,
                    self,
                )
                if not said_yes(answer):
                    return
                self._writing = True
                self.text.SetValue("")
                self._writing = False
                self._saved_text = ""
                self._dirty = False
                save_draft("")
                save_base("")
                clear_unfinished()
                self._missed = []
                if self.session:
                    self.session.set_prompt("")
                self._say(MSG_CLEARED)

            def _find(self, _event=None, previous: bool = False) -> None:
                query = self.search.GetValue().strip()
                if not query:
                    self._say(MSG_NOT_FOUND)
                    return
                body = self.text.GetValue()
                if previous:
                    start = self.text.GetSelection()[0]
                    found = find_previous(body, query, start)
                else:
                    start = self.text.GetInsertionPoint()
                    selection = self.text.GetStringSelection()
                    if selection and selection.lower() == query.lower():
                        start = self.text.GetInsertionPoint() + len(selection)
                    found = find_next(body, query, start)
                if found < 0:
                    self._say(MSG_NOT_FOUND)
                    return
                self.text.SetFocus()
                self.text.SetSelection(found, found + len(query))
                self._say(MSG_FOUND)

            def _hint(self, ctrl, text: str) -> None:
                try:
                    ctrl.SetHint(text)
                except Exception:
                    pass

            def _show_progress(self, done, total, speak: bool = False) -> None:
                phrase = alignment_phrase(done, total)
                try:
                    self._done_sec = max(0.0, float(done or 0))
                    self._total_sec = max(self._done_sec, float(total or 0))
                except (TypeError, ValueError):
                    self._done_sec = 0.0
                    self._total_sec = 0.0
                percent = 0
                if self._total_sec >= 0.5:
                    if self._total_sec - self._done_sec < 1.0:
                        percent = 100
                    else:
                        percent = int(round(100.0 * self._done_sec / self._total_sec))
                        percent = max(0, min(99, percent))
                if self.progress_label.GetLabel() != phrase:
                    self.progress_label.SetLabel(phrase)
                    self.progress_label.SetName(phrase)
                    self.gauge.SetName(phrase)
                    self.Layout()
                if self.gauge.GetValue() != percent:
                    self.gauge.SetValue(percent)
                if speak and phrase:
                    self.speaker(phrase)

            def _status_text(self) -> str:
                avanz = ""
                try:
                    avanz = self.progress_label.GetLabel()
                except Exception:
                    avanz = ""
                return f"Stato. {self.status.GetLabel()} {avanz}".strip()

            def _on_status_click(self, event) -> None:
                self._status_key()
                event.Skip()

            def _speak_status(self, phrase: str) -> None:
                shielded = bool(
                    self._hear()
                    and self.session
                    and (self._listening or self._paused)
                    and not self._finishing
                )
                if shielded:
                    self._shield()
                self.speaker(phrase)
                self._spoken = attach_stretches(
                    self._phrase, getattr(self, "_missed", ())
                )
                if shielded:
                    wx.CallLater(2500, self._unshield)

            def _copy_status(self, phrase: str) -> None:
                if wx.TheClipboard.Open():
                    wx.TheClipboard.SetData(wx.TextDataObject(phrase))
                    wx.TheClipboard.Close()
                self._last_status_at = 0.0
                self._status_armed = False
                self._status_released = False
                self._speak_status(phrase + " " + MSG_STATUS_COPIED)

            def _status_key(self, from_key: bool = False) -> None:
                now = time.time()
                phrase = self._status_text()
                elapsed = now - self._last_status_at if self._last_status_at else 999.0
                if from_key and self._status_armed and elapsed < 0.35:
                    return
                second = from_key and self._status_armed and elapsed <= 1.2
                clicked_twice = (
                    not from_key
                    and self._last_status_at
                    and now - self._last_status_at <= 1.2
                )
                if second or clicked_twice:
                    self._copy_status(phrase)
                    return
                self._last_status_at = now
                self._status_armed = bool(from_key)
                self._status_released = False
                self._spoken = ""
                self._speak_status(phrase)

            def _real_focus(self, ctrl) -> bool:
                """Controllo della finestra. Pannello e cornice no: NVDA dice «riquadro»."""
                if ctrl is None or ctrl is self:
                    return False
                try:
                    if ctrl.GetTopLevelParent() is not self:
                        return False
                except Exception:
                    return False
                return not isinstance(ctrl, (wx.Frame, wx.Panel, wx.StaticText, wx.Gauge))

            def _remember_focus(self, ctrl=None) -> None:
                """Tiene l'ultimo controllo vero. Il riquadro non lo sostituisce."""
                if ctrl is None:
                    try:
                        ctrl = self.FindFocus()
                    except Exception:
                        ctrl = None
                if not self._real_focus(ctrl):
                    return
                self._last_focus_ctrl = ctrl
                if ctrl is self.text:
                    try:
                        self._return_insert = int(self.text.GetInsertionPoint())
                    except Exception:
                        pass

            def _focus_target(self):
                ctrl = getattr(self, "_last_focus_ctrl", None)
                if not self._real_focus(ctrl):
                    return self.text
                try:
                    if not ctrl.IsEnabled():
                        return self.text
                except Exception:
                    return self.text
                return ctrl

            def _on_child_focus(self, event) -> None:
                if not getattr(self, "_dictate_restoring_focus", False):
                    ctrl = None
                    try:
                        ctrl = event.GetWindow()
                    except Exception:
                        ctrl = None
                    self._remember_focus(ctrl)
                event.Skip()

            def _kick_dictate_caret(self, ctrl) -> None:
                """Secondo passaggio: dopo Alt+Tab le frecce a volte restano mute."""
                try:
                    if self.IsIconized() or not self.IsShown() or getattr(self, "_closing", False):
                        return
                    if not self._real_focus(ctrl):
                        return
                    ctrl.SetFocus()
                    if ctrl is not self.text:
                        return
                    end = self.text.GetLastPosition()
                    pos = self.text.GetInsertionPoint()
                    saved = getattr(self, "_return_insert", None)
                    if self._last_focus_ctrl is self.text and isinstance(saved, int):
                        pos = saved
                    pos = max(0, min(int(pos or 0), end))
                    self.text.SetInsertionPoint(pos)
                    self.text.SetSelection(pos, pos)
                    try:
                        self.text.ShowPosition(pos)
                    except Exception:
                        pass
                except Exception:
                    pass

            def _restore_dictate_focus(self) -> None:
                """Dopo Alt+Tab o iconizza: sul controllo vero, non sul riquadro.

                Non si chiama Raise, né SetFocus sulla finestra: il pannello
                prende il focus e NVDA dice «riquadro». Tab da lì non entra.
                """
                if getattr(self, "_dictate_restoring_focus", False):
                    return
                self._dictate_restoring_focus = True
                try:
                    if getattr(self, "_asking", False) or getattr(self, "_closing", False):
                        self._dictate_had_deactivate = True
                        return
                    if not self.IsShown() or self.IsIconized():
                        self._dictate_had_deactivate = True
                        return
                    try:
                        active = wx.GetActiveWindow()
                    except Exception:
                        active = None
                    if active is not None and active is not self:
                        self._dictate_had_deactivate = True
                        return
                    ctrl = self._focus_target()
                    try:
                        ctrl.SetFocus()
                    except Exception:
                        try:
                            self.text.SetFocus()
                            ctrl = self.text
                        except Exception:
                            return
                    wx.CallLater(50, self._kick_dictate_caret, ctrl)
                except Exception:
                    pass
                finally:
                    def _clear_restore_guard():
                        self._dictate_restoring_focus = False

                    try:
                        wx.CallLater(250, _clear_restore_guard)
                    except Exception:
                        self._dictate_restoring_focus = False

            def _on_activate(self, event) -> None:
                if event.GetActive():
                    if getattr(self, "_dictate_restoring_focus", False):
                        event.Skip()
                        return
                    if getattr(self, "_dictate_had_deactivate", False):
                        self._dictate_had_deactivate = False
                        wx.CallLater(100, self._restore_dictate_focus)
                else:
                    self._dictate_had_deactivate = True
                    self._remember_focus()
                event.Skip()

            def _on_iconize(self, event) -> None:
                if event.IsIconized():
                    self._remember_focus()
                else:
                    wx.CallLater(220, self._restore_dictate_focus)
                event.Skip()

            def _on_key(self, event) -> None:
                code = event.GetKeyCode()
                mods = event.GetModifiers()
                control = bool(mods & wx.MOD_CONTROL)
                alt = bool(mods & wx.MOD_ALT) and not control
                if code == wx.WXK_TAB and not alt and not control:
                    current = wx.Window.FindFocus() or self
                    if not self._real_focus(current):
                        try:
                            self._focus_target().SetFocus()
                        except Exception:
                            pass
                        return
                    flags = wx.NavigationKeyEvent.IsForward
                    if event.ShiftDown():
                        flags = wx.NavigationKeyEvent.IsBackward
                    current.Navigate(flags)
                    return
                if code == wx.WXK_ESCAPE:
                    self._close()
                    return
                if control and code in (ord("F"), ord("f")):
                    self.search.SetFocus()
                    self.search.SelectAll()
                    return
                if alt and event.ShiftDown() and code in (ord("Y"), ord("y")):
                    self._find(previous=True)
                    return
                if not alt or event.ShiftDown():
                    event.Skip()
                    return
                if code in (ord("P"), ord("p")):
                    try:
                        if event.IsAutoRepeat():
                            return
                    except Exception:
                        pass
                    self._status_key(from_key=True)
                    return
                actions = {
                    ord("O"): self._listen,
                    ord("U"): self._pause,
                    ord("D"): self._resume,
                    ord("E"): self._stop,
                    ord("X"): self._save,
                    ord("J"): self._copy,
                    ord("W"): self._clear,
                    ord("Y"): self._find,
                }
                action = actions.get(code)
                if action:
                    action()
                    return
                event.Skip()

            def _on_key_up(self, event) -> None:
                if event.GetKeyCode() in (ord("P"), ord("p")) and self._status_armed:
                    self._status_released = True
                event.Skip()

            def _close(self, event=None) -> None:
                close_event = isinstance(event, wx.CloseEvent)
                if getattr(self, "_asking", False):
                    if close_event:
                        event.Veto()
                    return
                if getattr(self, "_closing", False):
                    if close_event and not getattr(self, "_destroying", False):
                        self._destroying = True
                        try:
                            self.Unbind(wx.EVT_CLOSE)
                        except Exception:
                            pass
                        wx.CallAfter(self.Destroy)
                    return
                if self._dirty and self.text.GetValue().strip():
                    self._asking = True
                    self._shield()
                    choice = ask_close(self, self.speaker)
                    self._asking = False
                    if choice == "cancel":
                        self._unshield()
                        if close_event:
                            event.Veto()
                        return
                    if choice == "save":
                        name = self._save(speak=False)
                        if not name:
                            self._unshield()
                            if close_event:
                                event.Veto()
                            return
                    else:
                        save_draft(self.text.GetValue())
                        self._dirty = False
                self._closing = True
                session = self.session
                if session is not None:
                    session._abort = True
                self._halt()
                clear_unfinished()
                release_engines()
                self._remember()
                self.shutdown()
                try:
                    _OPEN_DIALOGS.remove(self)
                except ValueError:
                    pass
                try:
                    self.Unbind(wx.EVT_CLOSE)
                except Exception:
                    pass
                if close_event:
                    event.Skip()
                    return
                try:
                    self.Destroy()
                except Exception:
                    pass

            def shutdown(self) -> None:
                session = self.session
                self.session = None
                if session is not None:
                    session._abort = True
                    if not session._complete:
                        save_unfinished(session.unfinished_audio())
                    session.stop_event.set()
                release_engines()
                try:
                    self.timer.Stop()
                except Exception:
                    pass

        return Dialog()
