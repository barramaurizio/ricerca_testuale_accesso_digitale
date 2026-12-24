# -*- coding: utf-8 -*-
"""Registratore audio (2.0.34). Microfono, oppure Ciò che senti.

Le sorgenti sono quelle della dettatura. Il file si salva, poi chiede
se ascoltare subito. La dettatura resta quella che scrive il testo.
La 2.0.34 aggiunge la registrazione programmata e il salvataggio lungo.
Standalone e Add-on usano questo stesso modulo.
"""
from __future__ import annotations

import array
import ctypes
import json
import math
import os
import re
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import wave
from datetime import datetime, timedelta

MSG_WAIT = "In attesa."
MSG_REC_MIC = "Registro dal microfono."
MSG_REC_OUT = "Registro ciò che senti."
MSG_PAUSE = (
    "In pausa. Il pulsante è Riprendi. "
    "Da dove e Dispositivo si possono cambiare."
)
MSG_RESUME_MIC = "Di nuovo in registrazione dal microfono."
MSG_RESUME_OUT = "Di nuovo in registrazione di ciò che senti."
MSG_PAUSE_SOURCE_MIC = "In pausa. Riprendi userà il microfono."
MSG_PAUSE_SOURCE_OUT = "In pausa. Riprendi userà ciò che senti."
MSG_PAUSE_DEVICE = "In pausa. Riprendi userà {name}."
MSG_STOPPED = "Fermo. Si apre la finestra per salvare."
MSG_TEMP = "Copia temporanea: {path}."
MSG_HELD_TEMP = (
    "Fermo. La registrazione è in {path}. "
    "Invio su Salva, o un clic, apre la finestra per salvarla."
)
MSG_ALREADY = "Già in registrazione."
MSG_NOT_REC = "Non è in registrazione."
MSG_NOT_PAUSED = "Non è in pausa."
MSG_ALREADY_PAUSED = "Già in pausa. Invio su Riprendi, o un clic, per ripartire."
MSG_ALREADY_IDLE = "Già fermo."
MSG_NEED_AUDIO = "Non c'è una registrazione da salvare."
MSG_NO_MIC = "Non trovo il microfono."
MSG_NO_OUT = "Non trovo l'audio che Windows sta suonando."
MSG_MIC_BUSY = "Il microfono è occupato da un altro programma."
MSG_OUT_BUSY = "L'audio di Windows è occupato da un altro programma."
MSG_NEED_FFMPEG = "Per questo formato serve ffmpeg. Il file resta in WAV."
MSG_SAVE_FAIL = "Registrazione non salvata: {err}"
MSG_SAVED = "Audio salvato in {path}."
MSG_NO_PLAYER = "Non riesco ad aprire il riproduttore."
MSG_ASK_PLAY = (
    "Audio salvato. "
    "Invio su Ascolta subito, o un clic, apre il file nel riproduttore. "
    "Invio su Dopo, o un clic, resta sul registratore. "
    "Invio su Chiudi, o un clic, chiude la domanda. "
    "Esc resta sul registratore. Il file resta salvato. "
    "Alt+P legge lo Stato. Due volte di seguito lo copia."
)
MSG_ASK_PLAY_FILE = (
    "Registrazione {name}. Audio salvato in {path}. "
    "Invio su Ascolta subito, o un clic, apre il file nel riproduttore. "
    "Invio su Dopo, o un clic, resta sul registratore. "
    "Invio su Chiudi, o un clic, chiude questa domanda. "
    "Esc chiude questa domanda. Il file resta salvato. "
    "Le altre domande, se ci sono, restano aperte. "
    "Alt+P legge lo Stato. Due volte di seguito lo copia."
)
MSG_MARK = "Segnalibro salvato a {pos}."
MSG_MARK_START = "Sei all'inizio. Il segnalibro non è stato messo."
MSG_MARK_IDLE = "Non c'è un punto da segnare."
MSG_EMPTY_MARKS = "Nessun segnalibro in questa registrazione."
MSG_ASK_CLOSE = (
    "Chiudere il registratore. La registrazione non è ancora salvata. "
    "Salva e chiudi la scrive. Non salvare chiude e la lascia nella cartella temporanea. "
    "Annulla: si resta."
)
MSG_ASK_CONTINUE = (
    "Chiudere il registratore. La registrazione programmata è già partita. "
    "Continua: resta in corso. "
    "Non continuare: ferma e poi chiede se salvare quello che c'è. "
    "Esc, oppure Invio su Continua, o un clic, lascia continuare."
)
MSG_SCHEDULE_CONTINUES = "La registrazione programmata continua."
MSG_ASK_STOP = (
    "Fermare. La registrazione c'è. "
    "Salva la scrive. Tieni la conserva qui. Annulla: si continua."
)
MSG_STATUS_COPIED = "Stato copiato."
MSG_FOLDER = "Cartella: {folder}."
MSG_NAME_LONG = "Il nome resta entro 255 caratteri."
MSG_QUIET_MIC = "Non sento niente da {clock}. Controlla il microfono."
MSG_QUIET_OUT = (
    "Non sento niente da {clock}. "
    "Il suono esce da un altro dispositivo, oppure è fermo."
)
MSG_NEED_DURATION = "Manca l'ora di fine. Metti ore, minuti e secondi, poi Invio su Programma, o un clic."
MSG_SCHEDULED_BUSY = (
    "C'è una registrazione programmata. "
    "Invio su Togli programmazione, o un clic, toglie quella scelta. "
    "Invio su Modifica programmazione, o un clic, la porta nei campi. "
    "Invio su Annulla tutte, o un clic, toglie tutte le attese."
)
MSG_SCHEDULE_SKIP_BUSY = (
    "C'è già una registrazione. La registrazione programmata non parte."
)
MSG_SCHEDULE_NONE = "Non c'è una registrazione programmata."
MSG_SCHEDULE_CANCEL = "Tutte le programmazioni annullate."
MSG_SCHEDULE_WAIT = (
    "Registrazione programmata. Parte alle {start}. Durata {duration}. "
    "Manca {left}."
)
MSG_SCHEDULE_TOMORROW = (
    "L'ora di oggi è già passata. Parte domani alle {start}. Durata {duration}."
)
MSG_SCHEDULE_START = "Parte la registrazione programmata."
MSG_SCHEDULE_DONE = "Ora di fine. Fermo e salvo."
MSG_SCHEDULE_RESULT = (
    "Registrazione programmata completata. "
    "Durata {duration}. "
    "Audio salvato in {path}."
)
MSG_SCHEDULE_ARCHIVE = "Elenco delle programmazioni in {path}."
MSG_STOPPED_AUTO = "Fermo. Salvo la registrazione."
MSG_SCHEDULE_EARLY = "Fermata prima della fine. Salvo quello che c'è."
MSG_SCHEDULE_MISSED = (
    "La registrazione programmata non è partita. "
    "L'ora di fine è già passata."
)
MSG_SCHEDULE_LATE = (
    "Partenza in ritardo. Registro fino alle {end}."
)
MSG_EMPTY_SCHEDULES = "Nessuna registrazione programmata."
MSG_BAD_DATE = "Questa data non esiste. Controlla giorno, mese e anno."
MSG_PAST_WHEN = "Questa data e ora sono già passate."
MSG_NEED_SCHEDULE = "Non c'è una programmazione da togliere."
MSG_NEED_EDIT = (
    "Scegli una programmazione nell'elenco, "
    "poi Spazio o Invio sul pulsante Modifica programmazione, o un clic. "
    "Invio sulla riga, o un doppio clic, fa la stessa cosa."
)
MSG_EDIT = (
    "Programmazione nei campi. {label} "
    "Cambia ciò che serve, poi Invio sul pulsante Aggiorna programmazione, o un clic. "
    "Il fuoco è su Data, giorno."
)
MSG_EDITED = "Programmazione modificata. {label}"
MSG_DROPPED = "Programmazione tolta."
MSG_DROPPED_LEFT = "Programmazione tolta. Ne restano {n}."
MSG_ADDED = "Programmazione aggiunta. {label}"
SCHEDULE_PREOPEN_SEC = 30
MSG_SCHEDULE_OTHER = "All'apertura, le programmazioni le segue l'altro RTAD, che era già aperto."
MSG_START_GROUP = "Ora di inizio. Ore, minuti e secondi."
MSG_END_GROUP = "Ora di fine. Ore, minuti e secondi."
MSG_DATE_GROUP = "Data. Giorno, mese e anno."
MSG_SCHEDULE_TITLE = "Registrazione programmata"
MSG_SCHEDULE_INTRO = (
    "Registrazione programmata. "
    "Data, ora di inizio e ora di fine. "
    "Poi il riepilogo, Ogni giorno e Programma."
)
MSG_END_PREVIEW = "Fine prevista: {end}."
MSG_DUR_PREVIEW = "Durata prevista: {duration}."
MSG_OVERNIGHT = "La fine è il giorno dopo."
MSG_DISK_LOW = (
    "Spazio sul disco insufficiente. Servono circa {need}. "
    "Liberi circa {free}."
)
MSG_SAVING = "Salvataggio in corso. Attendi."

INSTRUCTION = (
    "Tab scorre i campi, dall'alto in basso. Shift+Tab torna indietro. Esc chiude.\n"
    "Ctrl+T dice «Il registratore è già aperto.» Non se ne apre un secondo.\n"
    "La finestra resta aperta, come il riproduttore e la dettatura. "
    "La finestra principale resta utilizzabile. "
    "Invio sulla voce Registratore audio un'altra volta, o un clic, riporta qui.\n"
    "Da dove: Microfono, oppure Ciò che senti. "
    "Ciò che senti prende l'audio del dispositivo scelto, stereo, prima del volume di ascolto. "
    "Puoi abbassare o azzerare il volume di ascolto: la registrazione resta. "
    "Se Windows non concede quell'audio, si usa l'audio dei programmi, oppure il Missaggio stereo. "
    "Il Missaggio stereo sta nell'elenco dei microfoni: con Ciò che senti non si sceglie da lì. "
    "Il microfono registra ciò che il microfono sente: se è basso o muto, anche la registrazione è bassa o muta. "
    "Quello che suona resta sugli altoparlanti. "
    "In NVDA imposti l'uscita audio sulle cuffie: i comandi li senti tu, "
    "e non entrano nella registrazione. Non c'è un secondo mixer.\n"
    "Dispositivo: Predefinito di Windows, oppure un microfono, gli altoparlanti o le cuffie. "
    "A schermo e nel nome: il posto, per esempio 2 di 5. Vale per Microfono e per Ciò che senti. "
    "Con la casella aperta, ogni riga porta lo stesso posto, mentre la scorri. "
    "Con Ciò che senti quell'elenco non sceglie il Missaggio stereo.\n"
    "Formato: MP3 è già scelto. Freccia su e freccia giù scelgono anche "
    "M4A, WAV, FLAC, OGG, Opus o WMA. Per un formato diverso da WAV serve ffmpeg. "
    "Se ffmpeg manca, il file resta in WAV.\n"
    "Nome del file: va prima della data, giorno, mese, anno e ora. "
    "Il nome intero resta entro i 255 di Windows. Se resta vuoto, il file si chiama Registrazione. "
    "Vale per la registrazione a mano. "
    "Le registrazioni programmate si chiamano Prima Programmazione, Seconda Programmazione, e così via, nell'ordine in cui si salvano. "
    "Poi la data e l'ora, come le altre. Il conto riparte ogni giorno.\n"
    "Cartella: l'ultima usata dal registratore. Invio su Sfoglia, o un clic, ne sceglie un'altra. "
    "Questa cartella non cambia quella dei video, degli audio, delle immagini o della dettatura.\n"
    "Dopo Sfoglia: Registrazione programmata. "
    "Data, ora di inizio e ora di fine. Poi il riepilogo, Ogni giorno e Programma.\n"
    "Alt+O, oppure Invio sul pulsante Registra, o un clic, inizia. "
    "In registrazione il pulsante Pausa è già pronto, in cima. "
    "Spazio, Alt+U, oppure Invio su Pausa, o un clic, mette in pausa. "
    "Un Tab porta a Ferma. "
    "In pausa il pulsante è Riprendi. Spazio, Alt+D, oppure Invio su Riprendi, o un clic, riparte da lì. "
    "In pausa, Da dove e Dispositivo restano disponibili. "
    "Freccia su e freccia giù, oppure un clic, cambiano il microfono, Ciò che senti, o il dispositivo. "
    "Riprendi continua la stessa registrazione da lì. "
    "Mentre registri, senza pausa, Da dove e Dispositivo restano fermi. "
    "Pausa non apre il salvataggio. "
    "Invio su Ferma, un doppio clic, Alt+E, oppure Spazio su Ferma, ferma del tutto e apre la finestra per salvare. "
    "Si apre la finestra Salva di RTAD. Il fuoco è già su Nome file, e il nome proposto è selezionato. "
    "Si scrive il nome. Tab e Maiusc+Tab passano da un campo all'altro. "
    "Invio sul pulsante Salva, o un clic, scrive il file. "
    "Esc, oppure Invio sul pulsante Annulla, o un clic, lascia la registrazione da salvare. "
    "Alt+Tab non serve. Chi vede: un clic su Nome file, si scrive il nome, un clic su Salva.\n"
    "Mentre registri, le altre finestre di RTAD restano utilizzabili: documenti, immagini, riproduttore. "
    "Dopo il salvataggio il registratore resta aperto e i pulsanti restano. "
    "Il riproduttore può restare aperto. "
    "Se la finestra è ridotta a icona, Alt+Tab, oppure Invio sull'icona Registratore audio, o un clic, la riporta. "
    "Invio su Registra, o un clic, inizia un'altra registrazione.\n"
    "La lettera S, oppure un clic sullo Stato, dice il tempo registrato. "
    "Due volte di seguito lo copia.\n"
    "Invio sul pulsante Metti segnalibro, o un clic, salva il punto in cui sei. "
    "Pausa e Ferma non lo creano da soli. Il pulsante non ha una lettera Alt. "
    "Dopo il salvataggio i segnalibri restano nel riproduttore.\n"
    "Alt+X, oppure Invio su Salva, o un clic, scrive il file. "
    "A schermo, subito: «Audio salvato in …», con tutto il percorso. "
    "Nella Standalone la voce parte dopo quattro decimi di secondo. "
    "Se quel nome c'è già, la finestra propone nome (1). "
    "Al salvataggio il livello sale verso -1 dB, dal microfono e da Ciò che senti, senza arrivare al taglio. "
    "Poi chiede se ascoltare subito. "
    "Invio su Ascolta subito, o un clic, apre il file nel riproduttore. "
    "Invio su Dopo, o un clic, resta sul registratore. "
    "Invio su Chiudi, o un clic, chiude la domanda. "
    "Esc resta sul registratore. Nella domanda Alt+P legge lo Stato. Due volte di seguito lo copia. "
    "Se finisce un'altra registrazione, si apre un'altra domanda, con il nome e il percorso di quel file. "
    "La domanda di prima resta aperta. "
    "Il file resta salvato e in elenco: "
    "il tasto applicazioni o il tasto destro, il trascinamento e Control+Alt+V "
    "hanno le voci di un audio.\n"
    "Alt+P legge lo Stato. Due volte di seguito lo copia. "
    "Un clic sullo Stato fa la stessa cosa. In questa finestra Alt+P non è Pausa.\n"
    "Invio sul pulsante Chiudi, o un clic, chiude. "
    "Se la registrazione non è in un file, chiede: Salva e chiudi, Non salvare, oppure Annulla. "
    "Non salvare chiude e lascia la copia nella cartella temporanea.\n"
    "La dettatura resta quella che scrive il testo.\n"
    "Registrazione programmata: data, ora di inizio e ora di fine, in ore, minuti e secondi. "
    "La durata la calcola RTAD. Il riepilogo dice ciò che è già avvenuto, quella in corso e ciò che è ancora in attesa. "
    "Se c'è già qualcosa in elenco, dopo dice solo: Per aggiungerne un'altra. Completa data, ora di inizio e ora di fine. "
    "Se l'elenco è vuoto, dice inizio, fine, durata, da dove, dispositivo, formato e cartella di quella che stai preparando. "
    "Se l'ora di fine è prima dell'inizio, o è la stessa, la fine è il giorno dopo. "
    "Quando Tab arriva su Data, Ora di inizio o Ora di fine, lo Stato dice il gruppo. "
    "Tab sul Riepilogo lo legge. "
    "Da dove, formato, nome e cartella sono quelli di questa finestra. "
    "Spazio sulla casella Ogni giorno, o un clic, la accende o la spegne. "
    "Invio sul pulsante Programma, o un clic, la mette in elenco e in attesa. "
    "Si possono mettere più programmazioni. L'elenco le mostra. "
    "In attesa, lo Stato dice quanto manca. Si aggiorna da solo. "
    "In attesa, Alt+O, oppure Invio sul pulsante Registra, o un clic, registra lo stesso. "
    "Se all'ora detta c'è già una registrazione, o una registrazione ferma e non ancora salvata, "
    "la programmata non parte. A schermo e a voce: "
    "«C'è già una registrazione. La registrazione programmata non parte.» "
    "La lettera S, oppure Alt+P, oppure un clic sullo Stato, lo dice a voce. "
    "In registrazione programmata lo Stato dice anche quanto manca alla fine. "
    "Invio sul pulsante Togli programmazione, o un clic, toglie solo quella scelta nell'elenco. "
    "Spazio o Invio sul pulsante Modifica programmazione, o un clic, porta nei campi quella scelta nell'elenco. "
    "Invio sulla riga dell'elenco, o un doppio clic, fa la stessa cosa. Il fuoco va su Data, giorno. "
    "Cambi ciò che serve. Poi Invio sul pulsante Aggiorna programmazione, o un clic, la riscrive al suo posto. "
    "Invio sul pulsante Annulla tutte, o un clic, toglie tutte le attese. "
    "In tutti e due i casi la programmazione tolta non resta in elenco e non parte. "
    "All'ora detta parte da sola. All'ora di fine ferma e salva, senza la finestra Salva. "
    "A schermo e a voce: «Audio salvato in …», con tutto il percorso. "
    "Nella Standalone la voce parte dopo quattro decimi di secondo. "
    "Se quel nome c'è già, il file prende nome (1). "
    "Poi chiede se ascoltare subito. "
    "Se finisce un'altra registrazione, si apre un'altra domanda, con il nome e il percorso di quel file. "
    "La domanda di prima resta aperta. "
    "Le programmazioni in attesa restano anche se chiudi RTAD o riavvii Windows. "
    "Alla riapertura RTAD le riprende. "
    "Se restano in attesa programmazioni sia del registratore audio sia del registratore video, "
    "alla riapertura si aprono tutte e due le finestre. Ciascuna parte alla sua ora. "
    "La Standalone deve essere aperta all'ora detta. "
    "Nell'Add-on NVDA deve essere aperto. "
    "Se chiudi solo il registratore, puoi lasciare l'attesa: Invio su Lascia in attesa e chiudi, o un clic. "
    "Circa 30 secondi prima dell'ora il registratore si riapre da solo. All'ora detta parte. "
    "Se la Standalone e l'Add-on sono aperti insieme, le programmazioni le segue uno solo. "
    "Nella stessa domanda: Invio su Annulla tutte e chiudi, o un clic, toglie le attese e chiude. "
    "Invio su Resta, o un clic, lascia aperto il registratore. Esc fa Resta. "
    "Se la registrazione programmata è già partita, chiede se continuare. "
    "Invio su Continua, o un clic, la lascia in corso. "
    "Invio su Resta, o un clic, fa la stessa cosa. Esc fa Continua. "
    "Invio su Non continuare, o un clic, ferma e poi chiede se salvare quello che c'è. "
    "I pulsanti non hanno una lettera Alt. "
    "Se Ogni giorno è spento e quella data e ora sono già passate, lo dice e non parte. "
    "Se Ogni giorno è acceso e l'ora di oggi è già passata, la prima volta è domani. "
    "L'ora di fine è l'orologio, anche se metti in pausa: per una trasmissione conta quando finisce. "
    "Mentre aspetta e mentre registra, il PC non va in sospensione e lo schermo resta acceso. "
    "La Standalone deve restare aperta. Nell'Add-on vale mentre NVDA è aperto.\n"
    "Non c'è un timer che ferma una registrazione a mano. "
    "Il file temporaneo, a 48 kHz stereo, può andare oltre le 6 ore: "
    "quando un WAV è pieno se ne apre un altro, e al salvataggio diventano un file solo. "
    "Il tetto vero è lo spazio sul disco: circa 700 MB all'ora per la copia temporanea. "
    "Il salvataggio lungo ha il tempo che serve, più dei 10 minuti di prima.\n"
    "Il registratore video è in Strumenti, Registratore video."
)

SOURCE_MIC = "Microfono"
SOURCE_OUT = "Ciò che senti"
DEFAULT_DEVICE = "Predefinito di Windows"
FORMATS = (
    ("MP3", ".mp3"),
    ("M4A", ".m4a"),
    ("WAV", ".wav"),
    ("FLAC", ".flac"),
    ("OGG", ".ogg"),
    ("Opus", ".opus"),
    ("WMA", ".wma"),
)
_FILENAME_MAX = 255
_CREATE_NO_WINDOW = 0x08000000
_OPEN_DIALOGS = []
_QUIET_SEC = 8.0
_WAV_MAX_DATA = 0xFFFF0000
_WAV_CHUNK_FRAMES = 48000
_SAVE_TIMEOUT_MIN = 600
_DISK_MARGIN = 64 * 1024 * 1024
_ES_CONTINUOUS = 0x80000000
_ES_SYSTEM_REQUIRED = 0x00000001
_ES_DISPLAY_REQUIRED = 0x00000002
_ES_AWAYMODE_REQUIRED = 0x00000040


def format_clock(seconds) -> str:
    total = max(0, int(round(float(seconds or 0))))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def hms_seconds(hours, minutes, seconds) -> int:
    return (
        max(0, int(hours or 0)) * 3600
        + max(0, min(59, int(minutes or 0))) * 60
        + max(0, min(59, int(seconds or 0)))
    )


def clock_hms(hours, minutes, seconds) -> str:
    return f"{int(hours or 0):02d}:{int(minutes or 0):02d}:{int(seconds or 0):02d}"


def next_schedule_start(now, hour, minute, second):
    """Quando partire. Se l'ora di oggi è passata da più di due secondi, domani."""
    now = now or datetime.now()
    target = now.replace(
        hour=int(hour),
        minute=int(minute),
        second=int(second),
        microsecond=0,
    )
    delta = (target - now).total_seconds()
    if delta < -2:
        return target + timedelta(days=1), True
    if delta <= 0:
        return now, False
    return target, False


def schedule_when(now, year, month, day, hour, minute, second, daily: bool):
    """Quando partire. daily: la prossima volta. Altrimenti data e ora scelte."""
    now = now or datetime.now()
    try:
        target = datetime(
            int(year),
            int(month),
            int(day),
            int(hour),
            int(minute),
            int(second),
        )
    except ValueError:
        return None, "bad"
    if daily:
        while target <= now:
            target = target + timedelta(days=1)
        return target, "daily"
    delta = (target - now).total_seconds()
    if delta < -2:
        return None, "past"
    if delta <= 0:
        return now, "now"
    return target, "ok"


def chosen_start(year, month, day, hour, minute, second):
    """Data e ora scritte nei campi, senza frazioni di secondo."""
    try:
        return datetime(
            int(year),
            int(month),
            int(day),
            int(hour),
            int(minute),
            int(second),
        )
    except ValueError:
        return None


def schedule_end(start, hour, minute, second):
    """Ora di fine. Se è prima dell'inizio, o è la stessa, è il giorno dopo."""
    if not isinstance(start, datetime):
        return None, 0, False
    start = start.replace(microsecond=0)
    try:
        end = start.replace(
            hour=int(hour),
            minute=int(minute),
            second=int(second),
            microsecond=0,
        )
    except ValueError:
        return None, 0, False
    overnight = end <= start
    if overnight:
        end = end + timedelta(days=1)
    duration = int((end - start).total_seconds())
    return end, duration, overnight


def same_schedule(left, right) -> bool:
    """Stessa programmazione: stesso oggetto, oppure stessa inizio, fine e durata."""
    if left is right:
        return True
    if not isinstance(left, dict) or not isinstance(right, dict):
        return False
    return (
        left.get("start") == right.get("start")
        and left.get("end") == right.get("end")
        and int(left.get("duration") or 0) == int(right.get("duration") or 0)
    )


def pending_summary(items, result="", active=None) -> str:
    """Ciò che è già avvenuto, quella in corso e ciò che è ancora in attesa."""
    parts = []
    done = str(result or "").strip()
    if done:
        parts.append(done)
    rows = [item for item in (items or []) if isinstance(item, dict)]
    current = None
    if isinstance(active, dict):
        for item in rows:
            if item is active:
                current = item
                break
        if current is None:
            for item in rows:
                if same_schedule(item, active):
                    current = item
                    break
    if current is not None:
        parts.append(f"In corso: {schedule_label(current)}")
    waiting = [item for item in rows if item is not current]
    if waiting:
        parts.append(f"In attesa: {len(waiting)}.")
        total = len(waiting)
        for index, item in enumerate(waiting, 1):
            parts.append(f"{index} di {total}. {schedule_label(item)}")
    return " ".join(parts)


def schedule_summary(start, end, duration, overnight, source, device, fmt, folder, daily) -> str:
    if not isinstance(start, datetime) or not isinstance(end, datetime) or duration <= 0:
        return "Riepilogo. Completa data, ora di inizio e ora di fine."
    parts = [
        "Riepilogo.",
        f"Inizio {start.strftime('%d-%m-%Y %H:%M:%S')}.",
        f"Fine {end.strftime('%d-%m-%Y %H:%M:%S')}.",
        MSG_DUR_PREVIEW.format(duration=format_clock(duration)),
    ]
    if overnight:
        parts.append(MSG_OVERNIGHT)
    parts.append(f"Da dove: {source or SOURCE_MIC}.")
    parts.append(f"Dispositivo: {device or DEFAULT_DEVICE}.")
    parts.append(f"Formato: {fmt or 'MP3'}.")
    parts.append(f"Cartella: {folder or ''}.")
    if daily:
        parts.append("Ogni giorno.")
    return " ".join(parts)


def choice_place(index, count) -> str:
    """Posto nell'elenco, come 2 di 5."""
    try:
        count = int(count or 0)
        index = int(index)
    except (TypeError, ValueError):
        return ""
    if count <= 0:
        return ""
    if index < 0:
        index = 0
    if index >= count:
        index = count - 1
    return f"{index + 1} di {count}"


def choice_clean(label: str) -> str:
    """Toglie «2 di 5» dal nome della riga, se c'è."""
    text = " ".join(str(label or "").split())
    found = re.search(r"^(.*)\.\s+\d+\s+di\s+\d+\.?$", text)
    if found:
        return found.group(1).strip()
    return text


def choice_label(name: str, index, count) -> str:
    """Riga dell'elenco aperto: il nome, poi 2 di 5."""
    name = choice_clean(name)
    place = choice_place(index, count)
    if not name:
        return place
    if not place:
        return name
    return f"{name}. {place}."


def schedule_label(item: dict) -> str:
    start = item.get("start")
    duration = int(item.get("duration") or 0)
    if not isinstance(start, datetime):
        return "Programmazione."
    end = item.get("end")
    if not isinstance(end, datetime):
        end = start + timedelta(seconds=duration)
    daily = " Ogni giorno." if item.get("daily") else ""
    bits = [
        f"{start.strftime('%d-%m-%Y %H:%M:%S')} → {end.strftime('%d-%m-%Y %H:%M:%S')}.",
        f"Durata {format_clock(duration)}.",
    ]
    video_from = str(item.get("video_from") or "")
    if video_from == "screen":
        bits.append("Schermo.")
    elif video_from == "camera":
        bits.append("Fotocamera.")
    source = str(item.get("source") or "")
    if source == "hear":
        bits.append("Ciò che senti.")
    elif source == "mic":
        bits.append("Microfono.")
    if daily:
        bits.append(daily.strip())
    return " ".join(bits)


def _save_dialog_hwnd() -> int:
    """Trova la finestra Salva di Windows, anche se non è in primo piano."""
    if os.name != "nt":
        return 0
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def _top(hwnd, _lp):
        try:
            if not user32.IsWindowVisible(hwnd):
                return True
            title = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd, title, 256)
            text = title.value or ""
            if text.startswith("Salva la registrazione"):
                found.append(int(hwnd))
        except Exception:
            return True
        return True

    try:
        user32.EnumWindows(_top, 0)
    except Exception:
        return 0
    if found:
        return found[0]
    try:
        fg = int(user32.GetForegroundWindow() or 0)
    except Exception:
        fg = 0
    return fg


def _force_hwnd_foreground(hwnd: int) -> None:
    if not hwnd:
        return
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    try:
        fg = int(user32.GetForegroundWindow() or 0)
    except Exception:
        fg = 0
    attached = False
    other = 0
    current = 0
    try:
        current = int(kernel32.GetCurrentThreadId() or 0)
        if fg and fg != hwnd:
            other = int(user32.GetWindowThreadProcessId(fg, None) or 0)
            if other and current and other != current:
                attached = bool(user32.AttachThreadInput(current, other, True))
        user32.ShowWindow(hwnd, 5)
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        user32.SetActiveWindow(hwnd)
    except Exception:
        pass
    if attached:
        try:
            user32.AttachThreadInput(current, other, False)
        except Exception:
            pass


def open_save_dialog(parent, title, folder, name, wildcard):
    """Finestra Salva di RTAD: NVDA legge il nome e ci si può scrivere."""
    import wx
    import rtad_picker

    return rtad_picker.RTADFileDialog(
        parent,
        title,
        defaultDir=folder,
        defaultFile=name,
        wildcard=wildcard,
        style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
    )


def wake_save_dialog() -> None:
    """Porta la finestra Salva davanti e il cursore sul nome del file."""
    if os.name != "nt":
        return
    user32 = ctypes.windll.user32
    hwnd = _save_dialog_hwnd()
    if not hwnd:
        return
    _force_hwnd_foreground(hwnd)
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def _child(child, _lp):
        try:
            if not user32.IsWindowVisible(child):
                return True
            name = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(child, name, 64)
            cls = name.value or ""
            if cls in ("Edit", "ComboBox", "ComboBoxEx32"):
                found.append((int(child), cls))
        except Exception:
            return True
        return True

    try:
        user32.EnumChildWindows(hwnd, _child, 0)
    except Exception:
        return
    target = 0
    for child, cls in found:
        if cls == "Edit":
            target = child
            break
    if not target and found:
        target = found[0][0]
    if target:
        try:
            user32.SetFocus(target)
        except Exception:
            pass
        try:
            user32.SendMessageW(target, 0x00B1, 0, -1)
        except Exception:
            pass


def copy_file(src: str, dest: str) -> None:
    with open(src, "rb") as incoming, open(dest, "wb") as outgoing:
        shutil.copyfileobj(incoming, outgoing, 1024 * 1024)


def _human_bytes(size: int) -> str:
    size = max(0, int(size or 0))
    if size >= 1024 ** 3:
        return f"{size / float(1024 ** 3):.1f} GB"
    if size >= 1024 ** 2:
        return f"{size / float(1024 ** 2):.0f} MB"
    if size >= 1024:
        return f"{size / float(1024):.0f} KB"
    return f"{size} byte"


def disk_free(path: str) -> int:
    folder = path if path and os.path.isdir(path) else os.path.dirname(path or "")
    if not folder:
        folder = tempfile.gettempdir()
    try:
        return int(shutil.disk_usage(folder).free)
    except OSError:
        return 0


def estimate_record_bytes(seconds, channels=2, rate=48000) -> int:
    seconds = max(0.0, float(seconds or 0))
    channels = max(1, int(channels or 2))
    rate = int(rate or 48000) or 48000
    return int(seconds * rate * channels * 2) + _DISK_MARGIN


def keep_awake(on: bool) -> None:
    if os.name != "nt":
        return
    if not on:
        try:
            import rtad_vrecord

            if rtad_vrecord.needs_awake():
                on = True
        except Exception:
            pass
    flags = _ES_CONTINUOUS
    if on:
        flags |= _ES_SYSTEM_REQUIRED | _ES_DISPLAY_REQUIRED | _ES_AWAYMODE_REQUIRED
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(flags)
    except Exception:
        pass


def wav_info(path: str) -> dict:
    if not path or not os.path.isfile(path):
        return {}
    try:
        with wave.open(path, "rb") as handle:
            frames = int(handle.getnframes() or 0)
            rate = int(handle.getframerate() or 0) or 44100
            channels = max(1, int(handle.getnchannels() or 1))
            width = int(handle.getsampwidth() or 2)
            return {
                "frames": frames,
                "rate": rate,
                "channels": channels,
                "width": width,
                "seconds": frames / float(rate),
            }
    except Exception:
        return _rf64_info(path)


def _rf64_info(path: str) -> dict:
    try:
        with open(path, "rb") as handle:
            header = handle.read(12)
            if len(header) < 12 or header[0:4] != b"RF64" or header[8:12] != b"WAVE":
                return {}
            data_bytes = 0
            channels = 1
            rate = 44100
            width = 2
            while True:
                chunk = handle.read(8)
                if len(chunk) < 8:
                    break
                name, size = chunk[0:4], struct.unpack("<I", chunk[4:8])[0]
                if name == b"ds64":
                    payload = handle.read(size)
                    if len(payload) >= 16:
                        data_bytes = struct.unpack("<Q", payload[8:16])[0]
                    if size % 2:
                        handle.read(1)
                    continue
                if name == b"fmt ":
                    payload = handle.read(size)
                    if len(payload) >= 16:
                        channels = struct.unpack("<H", payload[2:4])[0] or 1
                        rate = struct.unpack("<I", payload[4:8])[0] or 44100
                        bits = struct.unpack("<H", payload[14:16])[0] or 16
                        width = max(1, bits // 8)
                    if size % 2:
                        handle.read(1)
                    continue
                if name == b"data":
                    if size != 0xFFFFFFFF and not data_bytes:
                        data_bytes = size
                    break
                handle.seek(size + (size % 2), os.SEEK_CUR)
            frame_bytes = max(1, channels * width)
            frames = int(data_bytes // frame_bytes)
            return {
                "frames": frames,
                "rate": rate,
                "channels": channels,
                "width": width,
                "seconds": frames / float(rate or 44100),
            }
    except Exception:
        return {}


def wav_seconds(path) -> float:
    if isinstance(path, (list, tuple)):
        return sum(wav_seconds(item) for item in path)
    info = wav_info(path or "")
    return float(info.get("seconds") or 0.0)


def work_timeout(path, minimum=_SAVE_TIMEOUT_MIN) -> int:
    seconds = wav_seconds(path)
    return max(int(minimum), int(seconds * 4) + 600, 600)


def _write_riff_header(handle, channels: int, rate: int, data_bytes: int) -> None:
    channels = max(1, int(channels or 1))
    rate = int(rate or 44100) or 44100
    byte_rate = rate * channels * 2
    block_align = channels * 2
    handle.seek(0)
    handle.write(b"RIFF")
    handle.write(struct.pack("<I", 36 + int(data_bytes)))
    handle.write(b"WAVE")
    handle.write(b"fmt ")
    handle.write(struct.pack("<IHHIIHH", 16, 1, channels, rate, byte_rate, block_align, 16))
    handle.write(b"data")
    handle.write(struct.pack("<I", int(data_bytes)))


def _write_rf64_header(handle, channels: int, rate: int, data_bytes: int, frames: int) -> None:
    channels = max(1, int(channels or 1))
    rate = int(rate or 44100) or 44100
    byte_rate = rate * channels * 2
    block_align = channels * 2
    riff_size = 4 + 8 + 28 + 8 + 16 + 8 + int(data_bytes)
    handle.seek(0)
    handle.write(b"RF64")
    handle.write(struct.pack("<I", 0xFFFFFFFF))
    handle.write(b"WAVE")
    handle.write(b"ds64")
    handle.write(struct.pack("<I", 28))
    handle.write(struct.pack("<QQQI", riff_size, int(data_bytes), int(frames), 0))
    handle.write(b"fmt ")
    handle.write(struct.pack("<IHHIIHH", 16, 1, channels, rate, byte_rate, block_align, 16))
    handle.write(b"data")
    handle.write(struct.pack("<I", 0xFFFFFFFF))


class WavWriter:
    """WAV a pezzi. Sotto i 4 GB resta RIFF. Oltre, RF64."""

    def __init__(self, path: str, channels: int, rate: int, rf64: bool = False):
        self.path = path
        self.channels = max(1, int(channels or 1))
        self.rate = int(rate or 44100) or 44100
        self.data_bytes = 0
        self.rf64 = bool(rf64)
        self._fh = open(path, "wb")
        if self.rf64:
            _write_rf64_header(self._fh, self.channels, self.rate, 0, 0)
        else:
            _write_riff_header(self._fh, self.channels, self.rate, 0)
        self._fh.seek(0, os.SEEK_END)

    def room(self) -> int:
        if self.rf64:
            return 2 ** 62
        return max(0, _WAV_MAX_DATA - int(self.data_bytes))

    def writeframes(self, raw: bytes) -> None:
        if not raw:
            return
        self._fh.write(raw)
        self.data_bytes += len(raw)

    def flush(self) -> None:
        self._patch()
        self._fh.flush()

    def close(self) -> None:
        try:
            self._patch()
            self._fh.flush()
        finally:
            self._fh.close()

    def _patch(self) -> None:
        here = self._fh.tell()
        frames = self.data_bytes // max(1, self.channels * 2)
        if self.rf64:
            _write_rf64_header(
                self._fh, self.channels, self.rate, self.data_bytes, frames
            )
        else:
            _write_riff_header(self._fh, self.channels, self.rate, self.data_bytes)
        self._fh.seek(here)


def iter_wav_pcm(path: str, chunk_frames: int = _WAV_CHUNK_FRAMES):
    info = wav_info(path)
    if not info or info.get("width") != 2:
        return
    channels = max(1, int(info.get("channels") or 1))
    frames = int(info.get("frames") or 0)
    try:
        handle = wave.open(path, "rb")
        use_wave = True
    except Exception:
        handle = open(path, "rb")
        use_wave = False
        handle.seek(80 if _rf64_info(path) else 44)
    try:
        left = frames
        while left > 0:
            take = min(left, max(1, int(chunk_frames or _WAV_CHUNK_FRAMES)))
            need = take * channels * 2
            raw = handle.readframes(take) if use_wave else handle.read(need)
            if not raw:
                break
            yield raw
            left -= take
    finally:
        try:
            handle.close()
        except Exception:
            pass


def concat_wavs(paths, dest: str) -> None:
    paths = [item for item in (paths or []) if item and os.path.isfile(item)]
    if not paths:
        raise OSError("Non c'è una registrazione da unire.")
    if len(paths) == 1:
        if os.path.abspath(paths[0]) != os.path.abspath(dest):
            copy_file(paths[0], dest)
        return
    info = wav_info(paths[0])
    channels = max(1, int(info.get("channels") or 1))
    rate = int(info.get("rate") or 44100) or 44100
    total = 0
    for path in paths:
        piece = wav_info(path)
        total += int(piece.get("frames") or 0) * channels * 2
    writer = WavWriter(dest, channels, rate, rf64=total > _WAV_MAX_DATA)
    try:
        for path in paths:
            for raw in iter_wav_pcm(path):
                writer.writeframes(raw)
    finally:
        writer.close()


def prefs_path() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "RTAD")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        pass
    return os.path.join(folder, "record.json")


def schedule_owner_path() -> str:
    return os.path.join(os.path.dirname(prefs_path()), "schedule_owner.pid")


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
    except Exception:
        return False
    if not handle:
        return False
    try:
        ctypes.windll.kernel32.CloseHandle(handle)
    except Exception:
        pass
    return True


def schedule_owner_pid() -> int:
    try:
        with open(schedule_owner_path(), "r", encoding="ascii") as handle:
            return int((handle.read() or "").strip() or "0")
    except (OSError, ValueError):
        return 0


def claim_schedule_owner() -> bool:
    """Una sola copia di RTAD segue le programmazioni: Standalone oppure Add-on."""
    path = schedule_owner_path()
    me = os.getpid()
    for _ in range(3):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            other = schedule_owner_pid()
            if other == me:
                return True
            if other and _pid_alive(other):
                return False
            try:
                os.remove(path)
            except OSError:
                return False
            continue
        except OSError:
            return False
        try:
            os.write(fd, str(me).encode("ascii"))
        finally:
            os.close(fd)
        return True
    return False


def release_schedule_owner() -> None:
    if schedule_owner_pid() != os.getpid():
        return
    try:
        os.remove(schedule_owner_path())
    except OSError:
        pass


try:
    import atexit

    atexit.register(release_schedule_owner)
except Exception:
    pass


def load_prefs() -> dict:
    try:
        with open(prefs_path(), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    return data


def schedules_path() -> str:
    return os.path.join(os.path.dirname(prefs_path()), "record_schedules.json")


def _schedule_stamp(value) -> str:
    if isinstance(value, datetime):
        return value.isoformat(timespec="seconds")
    return str(value or "")


def _schedule_when_value(value):
    if isinstance(value, datetime):
        return value
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def schedule_to_store(item: dict) -> dict:
    out = dict(item or {})
    out["start"] = _schedule_stamp(out.get("start"))
    out["end"] = _schedule_stamp(out.get("end"))
    return out


def schedule_from_store(raw: dict):
    if not isinstance(raw, dict):
        return None
    start = _schedule_when_value(raw.get("start"))
    if start is None:
        return None
    duration = int(raw.get("duration") or 0)
    end = _schedule_when_value(raw.get("end"))
    if end is None and duration > 0:
        end = start + timedelta(seconds=duration)
    if end is None:
        return None
    if duration <= 0:
        duration = max(0, int((end - start).total_seconds()))
    item = dict(raw)
    item["start"] = start
    item["end"] = end
    item["duration"] = duration
    item["daily"] = bool(raw.get("daily"))
    item["overnight"] = bool(raw.get("overnight"))
    return item


def schedule_preopen_due(start, now=None) -> bool:
    """Vero se manca poco all'ora, o se l'ora è già arrivata."""
    now = now or datetime.now()
    if not isinstance(start, datetime):
        return False
    return (start - now).total_seconds() <= SCHEDULE_PREOPEN_SEC


_SESSION_READY_WAITERS = []
_SESSION_READY_LATER = {"later": None}


def session_desktop_ready() -> bool:
    """Vero dopo il PIN: la schermata di blocco non è più davanti."""
    if os.name != "nt":
        return True
    try:
        user32 = ctypes.windll.user32
        desktop = user32.OpenInputDesktop(0, False, 0x0001)
        if not desktop:
            return False
        try:
            name = ctypes.create_unicode_buffer(256)
            needed = ctypes.c_ulong(0)
            ok = user32.GetUserObjectInformationW(
                desktop, 2, name, ctypes.sizeof(name), ctypes.byref(needed)
            )
            if not ok:
                return False
            return (name.value or "").strip().lower() == "default"
        finally:
            user32.CloseDesktop(desktop)
    except Exception:
        return False


def call_when_session_ready(callback) -> None:
    """Aspetta lo sblocco, poi richiama. Sulla schermata di blocco non apre niente."""
    if callback is None:
        return
    if session_desktop_ready():
        callback()
        return
    _SESSION_READY_WAITERS.append(callback)
    _arm_session_ready_wait()


def _arm_session_ready_wait() -> None:
    if _SESSION_READY_LATER.get("later") is not None:
        return
    try:
        import wx

        _SESSION_READY_LATER["later"] = wx.CallLater(700, _session_ready_tick)
    except Exception:
        _SESSION_READY_LATER["later"] = None


def _session_ready_tick() -> None:
    _SESSION_READY_LATER["later"] = None
    if not session_desktop_ready():
        _arm_session_ready_wait()
        return
    waiters = list(_SESSION_READY_WAITERS)
    _SESSION_READY_WAITERS[:] = []
    for callback in waiters:
        try:
            callback()
        except Exception:
            pass


def settle_schedules(items, now=None) -> list:
    """Toglie quelle già finite. Ogni giorno passa al prossimo giorno utile."""
    now = now or datetime.now()
    kept = []
    for raw in items or []:
        item = schedule_from_store(raw) if not isinstance(raw.get("start"), datetime) else dict(raw)
        if item is None:
            continue
        start = item["start"]
        end = item["end"]
        duration = int(item.get("duration") or 0)
        if item.get("daily"):
            while end <= now:
                start = start + timedelta(days=1)
                end = end + timedelta(days=1)
            item["start"] = start
            item["end"] = end
            kept.append(item)
            continue
        if end <= now:
            continue
        kept.append(item)
    kept.sort(key=lambda item: item["start"])
    return kept


def load_schedules(now=None) -> list:
    try:
        with open(schedules_path(), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return []
    if isinstance(data, dict):
        data = data.get("items") or []
    if not isinstance(data, list):
        return []
    return settle_schedules(data, now)


def save_schedules(items) -> None:
    payload = {"items": [schedule_to_store(item) for item in (items or [])]}
    try:
        with open(schedules_path(), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
    except OSError:
        pass
    _arm_watch()


_WATCH = {
    "on": False,
    "later": None,
    "speaker": None,
    "config_dir": "",
    "on_saved": None,
    "open_player": None,
    "delay_save_voice": False,
}


def start_watch(
    speaker=None,
    config_dir="",
    on_saved=None,
    open_player=None,
    delay_save_voice=False,
) -> None:
    """Tiene le attese anche a registratore chiuso, finché RTAD o NVDA restano aperti."""
    _WATCH["on"] = True
    _WATCH["speaker"] = speaker
    _WATCH["config_dir"] = config_dir or ""
    _WATCH["on_saved"] = on_saved
    _WATCH["open_player"] = open_player
    _WATCH["delay_save_voice"] = bool(delay_save_voice)
    if load_schedules():
        claim_schedule_owner()
    _arm_watch()


def _stop_watch_later() -> None:
    later = _WATCH.get("later")
    _WATCH["later"] = None
    if later is None:
        return
    try:
        later.Stop()
    except Exception:
        pass


def _arm_watch() -> None:
    if not _WATCH.get("on"):
        return
    _stop_watch_later()
    items = load_schedules()
    if not items:
        if _living_dialog() is None:
            keep_awake(False)
        return
    if _living_dialog() is None:
        keep_awake(True)
    start = items[0].get("start")
    delay = 1000
    if isinstance(start, datetime):
        wait = (start - datetime.now()).total_seconds()
        until_open = wait - SCHEDULE_PREOPEN_SEC
        if until_open > 1:
            delay = min(60000, max(400, int(until_open * 1000) + 200))
        else:
            delay = 300
    try:
        import wx

        _WATCH["later"] = wx.CallLater(delay, _watch_tick)
    except Exception:
        _WATCH["later"] = None


def _watch_tick() -> None:
    _WATCH["later"] = None
    if not _WATCH.get("on"):
        return
    if _living_dialog() is not None:
        _arm_watch()
        return
    items = load_schedules()
    if not items:
        keep_awake(False)
        return
    now = datetime.now()
    start = items[0].get("start")
    if schedule_preopen_due(start, now):
        if not session_desktop_ready():
            _arm_watch()
            return
        if not claim_schedule_owner():
            _arm_watch()
            return
        speaker = _WATCH.get("speaker") or (lambda _text: None)
        open_dialog(
            None,
            speaker,
            _WATCH.get("config_dir") or "",
            _WATCH.get("on_saved"),
            _WATCH.get("open_player"),
            bool(_WATCH.get("delay_save_voice")),
        )
        return
    _arm_watch()


def save_prefs(data: dict) -> None:
    try:
        with open(prefs_path(), "w", encoding="utf-8") as handle:
            json.dump(data or {}, handle, ensure_ascii=False, indent=2)
    except OSError:
        pass


def default_folder() -> str:
    home = os.path.expanduser("~")
    docs = os.path.join(home, "Documents")
    if not os.path.isdir(docs):
        docs = home
    folder = os.path.join(docs, "RTAD Registrazioni")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        return docs
    return folder


def last_save_folder() -> str:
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


_SCHEDULE_ORDINALS = (
    "Prima",
    "Seconda",
    "Terza",
    "Quarta",
    "Quinta",
    "Sesta",
    "Settima",
    "Ottava",
    "Nona",
    "Decima",
)


def schedule_ordinal(number) -> str:
    """Prima Programmazione, Seconda Programmazione, poi Programmazione 11."""
    try:
        number = int(number)
    except (TypeError, ValueError):
        number = 1
    if number < 1:
        number = 1
    if number <= len(_SCHEDULE_ORDINALS):
        return f"{_SCHEDULE_ORDINALS[number - 1]} Programmazione"
    return f"Programmazione {number}"


def schedule_count_path() -> str:
    return os.path.join(os.path.dirname(prefs_path()), "record_schedule_count.json")


def peek_schedule_number(when=None) -> int:
    day = (when or datetime.now()).strftime("%d-%m-%Y")
    try:
        with open(schedule_count_path(), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        data = {}
    if not isinstance(data, dict) or data.get("day") != day:
        return 1
    try:
        return max(1, int(data.get("n") or 0) + 1)
    except (TypeError, ValueError):
        return 1


def commit_schedule_number(when=None) -> int:
    when = when or datetime.now()
    number = peek_schedule_number(when)
    payload = {"day": when.strftime("%d-%m-%Y"), "n": number}
    try:
        with open(schedule_count_path(), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
    except OSError:
        pass
    return number


def file_name(title: str, when, ext: str) -> str:
    stamp = when.strftime("%d-%m-%Y-%H%M")
    raw = "".join(
        " " if (char in '<>:"/\\|?*' or ord(char) < 32) else char
        for char in (title or "").strip()
    )
    raw = " ".join(raw.split()).strip(" .")
    ext = ext if (ext or "").startswith(".") else ".mp3"
    suffix = f"-{stamp}"
    if not raw:
        raw = f"Registrazione{suffix}"
    else:
        room = _FILENAME_MAX - len(suffix) - len(ext)
        if len(raw) > room:
            raw = raw[:room].rstrip(" .")
        raw = f"{raw}{suffix}"
    if not raw.lower().endswith(ext):
        raw += ext
    if len(raw) > _FILENAME_MAX:
        stem, tail = os.path.splitext(raw)
        raw = stem[: _FILENAME_MAX - len(tail)].rstrip(" .") + tail
    return raw


def _ffmpeg_exe() -> str:
    try:
        import rtad_media

        found = rtad_media._ffmpeg_exe()
        if found:
            return found
    except Exception:
        pass
    try:
        import shutil

        return shutil.which("ffmpeg") or ""
    except Exception:
        return ""


def _audio_out_args(ext: str) -> list:
    """Tiene la frequenza del dispositivo. MP3 a 320 kb/s."""
    ext = (ext or ".mp3").lower()
    if ext == ".mp3":
        return ["-c:a", "libmp3lame", "-b:a", "320k", "-joint_stereo", "0"]
    if ext == ".m4a":
        return ["-c:a", "aac", "-b:a", "256k"]
    if ext == ".flac":
        return ["-c:a", "flac"]
    if ext == ".ogg":
        return ["-c:a", "libvorbis", "-q:a", "7"]
    if ext == ".opus":
        return ["-c:a", "libopus", "-b:a", "160k"]
    if ext == ".wma":
        return ["-c:a", "wmav2", "-b:a", "192k"]
    try:
        import rtad_clip

        return list(rtad_clip._audio_out_args(ext))
    except Exception:
        return ["-c:a", "aac", "-b:a", "256k"]


def temp_record_folder() -> str:
    folder = os.path.join(tempfile.gettempdir(), "RTAD")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        folder = tempfile.gettempdir()
    return folder


def temp_record_path() -> str:
    stamp = datetime.now().strftime("%d-%m-%Y-%H%M%S")
    folder = temp_record_folder()
    path = os.path.join(folder, f"RTAD-registrazione-{stamp}.wav")
    extra = 1
    while os.path.exists(path):
        extra += 1
        path = os.path.join(folder, f"RTAD-registrazione-{stamp}-{extra}.wav")
    return path


def _resample_channel(values, src_rate: int, dst_rate: int):
    src_rate = int(src_rate or dst_rate or 44100) or 44100
    dst_rate = int(dst_rate or src_rate) or src_rate
    if src_rate == dst_rate or not values:
        return [float(item) for item in values]
    if len(values) == 1:
        return [float(values[0])]
    out_len = max(1, int(round(len(values) * float(dst_rate) / float(src_rate))))
    last = len(values) - 1
    scale = last / float(out_len - 1) if out_len > 1 else 0.0
    out = []
    for index in range(out_len):
        pos = scale * index
        left = int(pos)
        if left >= last:
            out.append(float(values[last]))
        else:
            frac = pos - left
            out.append(float(values[left]) * (1.0 - frac) + float(values[left + 1]) * frac)
    return out


def match_capture(samples, src_channels: int, src_rate: int, dst_channels: int, dst_rate: int):
    """Porta il PCM della nuova sorgente sul formato già aperto nel WAV."""
    src_channels = max(1, int(src_channels or 1))
    dst_channels = max(1, int(dst_channels or 1))
    src_rate = int(src_rate or dst_rate or 44100) or 44100
    dst_rate = int(dst_rate or src_rate) or src_rate
    frames = len(samples) // src_channels
    if frames <= 0:
        return []
    mixed = []
    if src_channels == dst_channels:
        mixed = [float(samples[index]) for index in range(frames * src_channels)]
    elif dst_channels == 1:
        for frame in range(frames):
            base = frame * src_channels
            total = 0.0
            for channel in range(src_channels):
                total += float(samples[base + channel])
            mixed.append(total / src_channels)
    elif src_channels == 1:
        for frame in range(frames):
            value = float(samples[frame])
            for _channel in range(dst_channels):
                mixed.append(value)
    else:
        for frame in range(frames):
            base = frame * src_channels
            for channel in range(dst_channels):
                if channel < src_channels:
                    mixed.append(float(samples[base + channel]))
                else:
                    mixed.append(float(samples[base + src_channels - 1]))
    if src_rate == dst_rate:
        return mixed
    channels_out = [[] for _channel in range(dst_channels)]
    for frame in range(len(mixed) // dst_channels):
        base = frame * dst_channels
        for channel in range(dst_channels):
            channels_out[channel].append(mixed[base + channel])
    resampled = [_resample_channel(item, src_rate, dst_rate) for item in channels_out]
    out_frames = min(len(item) for item in resampled) if resampled else 0
    out = []
    for frame in range(out_frames):
        for channel in range(dst_channels):
            out.append(resampled[channel][frame])
    return out


def pcm_bytes(samples) -> bytes:
    pcm = bytearray()
    for sample in samples:
        value = float(sample)
        if value > 1.0:
            value = 1.0
        elif value < -1.0:
            value = -1.0
        pcm += struct.pack("<h", int(round(value * 32767.0)))
    return bytes(pcm)


def write_wav(path: str, samples, channels: int, rate: int) -> None:
    channels = max(1, int(channels or 1))
    rate = int(rate or 44100)
    frames = len(samples) // channels
    pcm = bytearray()
    for index in range(frames * channels):
        value = float(samples[index])
        if value > 1.0:
            value = 1.0
        elif value < -1.0:
            value = -1.0
        pcm += struct.pack("<h", int(round(value * 32767.0)))
    writer = WavWriter(path, channels, rate, rf64=len(pcm) > _WAV_MAX_DATA)
    try:
        writer.writeframes(bytes(pcm))
    finally:
        writer.close()


_PEAK_TARGET = 10 ** (-1.0 / 20.0)
_PEAK_MAX_GAIN = 10 ** (54.0 / 20.0)
_PEAK_MIN = 10 ** (-66.0 / 20.0)
_PEAK_MIN_DB = -66.0
_PEAK_MAX_DB = 54.0


def _pcm_peak(raw: bytes) -> int:
    peak = 0
    if not raw:
        return 0
    values = array.array("h")
    values.frombytes(raw[: len(raw) - (len(raw) % 2)])
    if not values:
        return 0
    high = max(values)
    low = min(values)
    peak = high if high > -low else -low
    return int(peak)


def wav_peak(path: str) -> float:
    peak = 0
    for raw in iter_wav_pcm(path):
        found = _pcm_peak(raw)
        if found > peak:
            peak = found
    if peak:
        return peak / 32767.0
    return 0.0


def ffmpeg_peak_db(path: str):
    ffmpeg = _ffmpeg_exe()
    if not ffmpeg or not path or not os.path.isfile(path):
        return None
    try:
        done = subprocess.run(
            [ffmpeg, "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "NUL"],
            capture_output=True,
            timeout=work_timeout(path, 120),
            creationflags=_CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except Exception:
        return None
    text = ((done.stderr or b"") + (done.stdout or b"")).decode("utf-8", "replace")
    for line in text.splitlines():
        if "max_volume:" in line:
            try:
                return float(line.split("max_volume:")[1].split("dB")[0].strip())
            except Exception:
                return None
    return None


def measured_peak(path: str) -> float:
    peak = 0.0
    if (path or "").lower().endswith(".wav"):
        try:
            peak = wav_peak(path)
        except Exception:
            peak = 0.0
    if peak > 0:
        return peak
    peak_db = ffmpeg_peak_db(path)
    if peak_db is None:
        return 0.0
    return 10 ** (peak_db / 20.0)


def peak_gain(path: str) -> float:
    """Guadagno per portare il picco a -1 dB, senza superare 0 dB."""
    peak = measured_peak(path)
    if peak < _PEAK_MIN or peak >= _PEAK_TARGET:
        return 1.0
    gain = _PEAK_TARGET / peak
    if gain > _PEAK_MAX_GAIN:
        gain = _PEAK_MAX_GAIN
    return gain


def _raise_pcm(raw: bytes, gain: float) -> bytes:
    values = array.array("h")
    values.frombytes(raw[: len(raw) - (len(raw) % 2)])
    for index, value in enumerate(values):
        raised = int(round(value * gain))
        if raised > 32767:
            raised = 32767
        elif raised < -32768:
            raised = -32768
        values[index] = raised
    return values.tobytes()


def apply_peak_gain(src: str, dest: str, gain: float) -> None:
    if gain <= 1.01:
        if os.path.abspath(src) != os.path.abspath(dest):
            copy_file(src, dest)
        return
    info = wav_info(src)
    if not info or info.get("width") != 2:
        raise OSError("La registrazione temporanea non è a 16 bit.")
    channels = max(1, int(info.get("channels") or 1))
    rate = int(info.get("rate") or 44100) or 44100
    frames = int(info.get("frames") or 0)
    data_bytes = frames * channels * 2
    writer = WavWriter(dest, channels, rate, rf64=data_bytes > _WAV_MAX_DATA)
    try:
        for raw in iter_wav_pcm(src):
            writer.writeframes(_raise_pcm(raw, gain))
    finally:
        writer.close()


def _segment_bounds(nframes: int, switch_frames) -> list:
    frames = [int(item) for item in (switch_frames or []) if int(item) > 0]
    bounds = [0]
    for frame in frames:
        index = max(0, min(nframes, int(frame)))
        if index > bounds[-1]:
            bounds.append(index)
    if bounds[-1] != nframes:
        bounds.append(nframes)
    return bounds


def _segment_gains(path: str, bounds, channels: int) -> list:
    peaks = [0] * (len(bounds) - 1)
    frame_at = 0
    bound_at = 0
    for raw in iter_wav_pcm(path):
        values = array.array("h")
        values.frombytes(raw[: len(raw) - (len(raw) % 2)])
        count = len(values)
        frames = count // max(1, channels)
        offset = 0
        while offset < frames:
            while bound_at < len(peaks) - 1 and frame_at >= bounds[bound_at + 1]:
                bound_at += 1
            take = frames - offset
            if bound_at < len(peaks) - 1:
                remain = bounds[bound_at + 1] - frame_at
                if remain < take:
                    take = remain
            start = offset * channels
            end = (offset + take) * channels
            if end > start:
                high = max(values[start:end])
                low = min(values[start:end])
                found = high if high > -low else -low
                if found > peaks[bound_at]:
                    peaks[bound_at] = found
            offset += take
            frame_at += take
    gains = []
    for peak in peaks:
        peak_f = peak / 32767.0
        if peak_f < _PEAK_MIN or peak_f >= _PEAK_TARGET:
            gains.append(1.0)
            continue
        gain = _PEAK_TARGET / peak_f
        if gain > _PEAK_MAX_GAIN:
            gain = _PEAK_MAX_GAIN
        gains.append(gain if gain > 1.01 else 1.0)
    return gains


def normalize_segments(path: str, switch_frames) -> None:
    """Se in pausa è cambiata la sorgente, ogni pezzo sale verso -1 dB."""
    frames = [int(item) for item in (switch_frames or []) if int(item) > 0]
    if not frames or not path or not os.path.isfile(path):
        return
    info = wav_info(path)
    if not info or info.get("width") != 2:
        return
    channels = max(1, int(info.get("channels") or 1))
    rate = int(info.get("rate") or 44100) or 44100
    nframes = int(info.get("frames") or 0)
    if nframes <= 0:
        return
    bounds = _segment_bounds(nframes, frames)
    if len(bounds) < 3:
        return
    gains = _segment_gains(path, bounds, channels)
    tmp = path + ".pezzi.wav"
    data_bytes = nframes * channels * 2
    writer = WavWriter(tmp, channels, rate, rf64=data_bytes > _WAV_MAX_DATA)
    frame_at = 0
    bound_at = 0
    try:
        for raw in iter_wav_pcm(path):
            values = array.array("h")
            values.frombytes(raw[: len(raw) - (len(raw) % 2)])
            count = len(values)
            frames_here = count // max(1, channels)
            offset = 0
            while offset < frames_here:
                while bound_at < len(gains) - 1 and frame_at >= bounds[bound_at + 1]:
                    bound_at += 1
                take = frames_here - offset
                if bound_at < len(gains) - 1:
                    remain = bounds[bound_at + 1] - frame_at
                    if remain < take:
                        take = remain
                gain = gains[bound_at] if bound_at < len(gains) else 1.0
                start = offset * channels
                end = (offset + take) * channels
                piece = values[start:end]
                if gain > 1.01:
                    writer.writeframes(_raise_pcm(piece.tobytes(), gain))
                else:
                    writer.writeframes(piece.tobytes())
                offset += take
                frame_at += take
        writer.close()
        os.replace(tmp, path)
    except Exception:
        try:
            writer.close()
        except Exception:
            pass
        try:
            if os.path.isfile(tmp):
                os.remove(tmp)
        except OSError:
            pass
        raise


def prepare_wav(src) -> str:
    """Un WAV solo. Se la registrazione è a pezzi, li unisce."""
    if isinstance(src, (list, tuple)):
        paths = [item for item in src if item and os.path.isfile(item)]
    else:
        paths = [src] if src and os.path.isfile(src) else []
    if not paths:
        return ""
    if len(paths) == 1:
        return paths[0]
    dest = paths[0] + ".unito.wav"
    concat_wavs(paths, dest)
    return dest


def convert_wav(src: str, dest: str, ext: str) -> tuple:
    """ok, frase. Se ffmpeg manca o fallisce, ok è False."""
    src = prepare_wav(src) or src
    ext = (ext or ".mp3").lower()
    gain = peak_gain(src)
    if ext == ".wav":
        try:
            apply_peak_gain(src, dest, gain)
            ensure_saved_level(dest)
            return True, ""
        except OSError as exc:
            return False, str(exc)
    ffmpeg = _ffmpeg_exe()
    if not ffmpeg:
        return False, MSG_NEED_FFMPEG
    args = [ffmpeg, "-y", "-i", src, "-vn"]
    if gain > 1.01:
        args += ["-af", f"volume={gain:.6f}"]
    args += [*_audio_out_args(ext), dest]
    try:
        done = subprocess.run(
            args,
            capture_output=True,
            timeout=work_timeout(src),
            creationflags=_CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except Exception as exc:
        return False, str(exc)
    if done.returncode != 0 or not os.path.isfile(dest) or os.path.getsize(dest) <= 0:
        err = (done.stderr or b"").decode("utf-8", "replace").strip()
        return False, err or "ffmpeg non ha scritto il file."
    ensure_saved_level(dest)
    return True, ""


def file_peak_db(path: str):
    peak = measured_peak(path)
    if peak > 0:
        return 20.0 * math.log10(peak)
    return ffmpeg_peak_db(path)


def ensure_saved_level(path: str) -> None:
    """Se il file salvato è ancora basso, lo porta a -1 dB."""
    peak_db = file_peak_db(path)
    if peak_db is None or peak_db >= -1.2 or peak_db < _PEAK_MIN_DB:
        return
    gain_db = -1.0 - peak_db
    if gain_db > _PEAK_MAX_DB:
        gain_db = _PEAK_MAX_DB
    if gain_db < 0.3:
        return
    ext = os.path.splitext(path)[1].lower()
    if ext == ".wav":
        tmp = path + ".livello.wav"
        try:
            apply_peak_gain(path, tmp, 10 ** (gain_db / 20.0))
            os.replace(tmp, path)
        except OSError:
            try:
                if os.path.isfile(tmp):
                    os.remove(tmp)
            except OSError:
                pass
        return
    ffmpeg = _ffmpeg_exe()
    if not ffmpeg:
        return
    tmp = path + ".livello" + ext
    args = [ffmpeg, "-y", "-i", path, "-vn", "-af", f"volume={gain_db:.3f}dB", *_audio_out_args(ext), tmp]
    try:
        done = subprocess.run(
            args,
            capture_output=True,
            timeout=work_timeout(path),
            creationflags=_CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        if done.returncode == 0 and os.path.isfile(tmp) and os.path.getsize(tmp) > 0:
            os.replace(tmp, path)
    except Exception:
        pass
    finally:
        if os.path.isfile(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


_PLAY_ASK = {"frames": []}


def ask_play(speaker, on_choice=None, path="") -> None:
    """Finestra a sé. Ascolta subito, Dopo o Chiudi. Esc chiude solo questa domanda."""
    import wx

    path = str(path or "")
    kept = []
    already = None
    for current in list(_PLAY_ASK.get("frames") or []):
        try:
            if current and current.IsShown():
                kept.append(current)
                if path and getattr(current, "_rtad_play_path", "") == path:
                    already = current
        except Exception:
            continue
    _PLAY_ASK["frames"] = kept
    if already is not None:
        try:
            already.Raise()
            already.btn_later.SetFocus()
        except Exception:
            pass
        return
    speaker = speaker or (lambda _text: None)
    name = os.path.basename(path) if path else ""
    phrase = MSG_ASK_PLAY_FILE.format(name=name, path=path) if path else MSG_ASK_PLAY
    speaker(phrase)
    title = "Registratore audio"
    if name:
        title = f"{name} — Registratore audio"
    frame = wx.Frame(
        None,
        title=title,
        size=(680, 300),
        style=wx.DEFAULT_FRAME_STYLE,
    )
    frame._rtad_play_path = path
    frame.SetName(title)
    frame._rtad_frame = True
    frame._rtad_question = True
    panel = wx.Panel(frame, style=wx.TAB_TRAVERSAL)
    root = wx.BoxSizer(wx.VERTICAL)
    text = wx.StaticText(panel, label=phrase)
    text.SetName("Domanda")
    text.Wrap(620)
    root.Add(text, 1, wx.EXPAND | wx.ALL, 12)
    status = wx.StaticText(panel, label=phrase)
    status.SetName("Stato")
    status.Wrap(620)
    root.Add(status, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 12)
    buttons = wx.BoxSizer(wx.HORIZONTAL)
    btn_now = wx.Button(panel, label="Ascolta subito")
    btn_later = wx.Button(panel, label="Dopo")
    btn_close = wx.Button(panel, label="Chiudi")
    btn_now.SetName("Ascolta subito")
    btn_later.SetName("Dopo")
    btn_close.SetName("Chiudi")
    frame.btn_later = btn_later
    _PLAY_ASK.setdefault("frames", []).append(frame)
    ending = {"on": False}
    armed = {"on": False, "released": False, "at": 0.0}

    def finish(value):
        if ending["on"]:
            return
        ending["on"] = True
        frames = [item for item in (_PLAY_ASK.get("frames") or []) if item is not frame]
        _PLAY_ASK["frames"] = frames
        try:
            frame.Destroy()
        except Exception:
            pass
        if callable(on_choice):
            on_choice(value)

    def choose(value):
        def handler(_event=None):
            finish(value)

        return handler

    def say_status(from_key=False):
        now_at = time.time()
        elapsed = now_at - armed["at"] if armed["at"] else 999.0
        if from_key and armed["on"] and elapsed < 0.35:
            return
        second = from_key and armed["on"] and elapsed <= 1.2
        said = phrase
        if second:
            try:
                if wx.TheClipboard.Open():
                    wx.TheClipboard.SetData(wx.TextDataObject(phrase))
                    wx.TheClipboard.Close()
            except Exception:
                pass
            said = f"{said} {MSG_STATUS_COPIED}"
            armed["on"] = False
        else:
            armed["on"] = True
            armed["released"] = False
            armed["at"] = now_at
        status.SetLabel(said)
        speaker(said)

    def on_key_up(event):
        if event.GetKeyCode() in (ord("P"), ord("p")):
            armed["released"] = True
        event.Skip()

    def on_key(event):
        code = event.GetKeyCode()
        mods = event.GetModifiers()
        alt = bool(mods & wx.MOD_ALT) and not bool(mods & wx.MOD_CONTROL)
        if code == wx.WXK_ESCAPE:
            finish("later")
            return
        if alt and not event.ShiftDown() and code in (ord("P"), ord("p")):
            try:
                if event.IsAutoRepeat():
                    return
            except Exception:
                pass
            say_status(from_key=True)
            return
        event.Skip()

    def on_close(event):
        if not ending["on"]:
            ending["on"] = True
            if callable(on_choice):
                on_choice("later")
        event.Skip()

    btn_now.Bind(wx.EVT_BUTTON, choose("now"))
    btn_later.Bind(wx.EVT_BUTTON, choose("later"))
    btn_close.Bind(wx.EVT_BUTTON, choose("close"))
    frame.Bind(wx.EVT_CHAR_HOOK, on_key)
    frame.Bind(wx.EVT_KEY_UP, on_key_up)
    frame.Bind(wx.EVT_CLOSE, on_close)
    for button in (btn_now, btn_later, btn_close):
        buttons.Add(button, 0, wx.RIGHT, 8)
    root.Add(buttons, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
    panel.SetSizer(root)
    frame.SetSizer(wx.BoxSizer(wx.VERTICAL))
    frame.GetSizer().Add(panel, 1, wx.EXPAND)
    try:
        frame.CentreOnScreen()
    except Exception:
        pass
    frame.Show()
    frame.Raise()
    btn_now.SetFocus()
    try:
        import rtad_foreground

        rtad_foreground.present_opened(frame)
    except Exception:
        pass


def _rms(samples) -> float:
    if not samples:
        return 0.0
    total = 0.0
    step = max(1, len(samples) // 400)
    count = 0
    for index in range(0, len(samples), step):
        value = float(samples[index])
        total += value * value
        count += 1
    if not count:
        return 0.0
    return (total / count) ** 0.5


class RecordSession:
    """Registra il PCM del dispositivo. Pausa non chiude la cattura."""

    def __init__(self, render: bool, ident: str, on_event):
        self.render = bool(render)
        self.ident = ident or ""
        self.on_event = on_event
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.thread = None
        self.samples = []
        self.channels = 1
        self.rate = 44100
        self.wav_path = ""
        self.wav_paths = []
        self.frames = 0
        self._wav = None
        self._lock = threading.Lock()
        self._heard = False
        self._quiet_said = False
        self._quiet_from = 0.0
        self._keep_wav = False
        self.switch_frames = []
        self._last_flush = 0.0

    def start(self) -> None:
        if self.thread is not None and self.thread.is_alive():
            return
        self.thread = threading.Thread(target=self._run, name="rtad-record", daemon=True)
        self.thread.start()

    def pause(self) -> None:
        self.pause_event.set()

    def resume(self) -> None:
        self.pause_event.clear()
        self._quiet_said = False
        self._quiet_from = time.time()

    def stop(self) -> None:
        self._keep_wav = False
        self.stop_event.set()
        self.pause_event.clear()
        thread = self.thread
        if thread and thread is not threading.current_thread():
            thread.join(timeout=30)
        self._close_wav()

    def switch_input(self, render: bool, ident: str) -> None:
        """In pausa: chiude la cattura e ne apre un'altra, sullo stesso WAV."""
        render = bool(render)
        ident = ident or ""
        if self.render == render and self.ident == ident:
            return
        alive = self.thread is not None and self.thread.is_alive()
        was_paused = self.pause_event.is_set()
        if alive:
            self._keep_wav = True
            self.stop_event.set()
            thread = self.thread
            if thread is not None and thread is not threading.current_thread():
                thread.join(timeout=30)
            self.thread = None
            self._keep_wav = False
            self.stop_event = threading.Event()
        self.render = render
        self.ident = ident
        with self._lock:
            self.switch_frames.append(int(self.frames or 0))
        if was_paused:
            self.pause_event.set()
        if self._wav is not None:
            self.start()

    def snapshot(self):
        with self._lock:
            paths = list(self.wav_paths or [])
            path = self.wav_path or (paths[0] if paths else "")
            return path, int(self.channels), int(self.rate), int(self.frames), paths

    def seconds(self) -> float:
        with self._lock:
            rate = int(self.rate or 44100) or 44100
            frames = int(self.frames or 0)
        return frames / float(rate)

    def _open_wav(self) -> None:
        if self._wav is not None:
            return
        path = temp_record_path()
        handle = WavWriter(
            path,
            max(1, int(self.channels or 1)),
            int(self.rate or 44100) or 44100,
        )
        self._wav = handle
        if not self.wav_path:
            self.wav_path = path
        if path not in self.wav_paths:
            self.wav_paths.append(path)
        self._last_flush = time.time()

    def _rotate_wav(self) -> None:
        self._close_wav()
        self._open_wav()

    def _close_wav(self) -> None:
        handle = self._wav
        self._wav = None
        if handle is None:
            return
        try:
            handle.close()
        except Exception:
            pass

    def _emit(self, kind: str, **data) -> None:
        if not self.on_event:
            return
        payload = {"kind": kind}
        payload.update(data)
        try:
            self.on_event(payload)
        except Exception:
            pass

    def _run(self) -> None:
        import rtad_dictate

        capture = rtad_dictate.WasapiCapture(
            self.render, self.ident, device_loopback=bool(self.render)
        )
        try:
            capture.start()
            got_channels = int(capture.channels or 1)
            got_rate = int(capture.rate or 44100)
            first = self._wav is None
            if first:
                self.channels = got_channels
                self.rate = got_rate
            try:
                self._open_wav()
            except OSError:
                self._emit(
                    "error",
                    message="Non riesco a scrivere la registrazione sul disco.",
                )
                self.stop_event.set()
                return
            self._quiet_from = time.time()
            if first:
                self._emit("started", via=capture.via)

            def on_pcm(decoded, channels, rate):
                if self.stop_event.is_set() or self.pause_event.is_set():
                    return
                channels = int(channels or got_channels or 1)
                rate = int(rate or got_rate or 44100)
                with self._lock:
                    dst_channels = int(self.channels or 1)
                    dst_rate = int(self.rate or 44100)
                if channels != dst_channels or rate != dst_rate:
                    decoded = match_capture(
                        decoded, channels, rate, dst_channels, dst_rate
                    )
                    channels = dst_channels
                    rate = dst_rate
                frames = len(decoded) // max(1, channels)
                raw = pcm_bytes(decoded)
                with self._lock:
                    handle = self._wav
                    if handle is not None and raw:
                        if handle.room() < len(raw):
                            self._rotate_wav()
                            handle = self._wav
                        if handle is not None:
                            handle.writeframes(raw)
                            now = time.time()
                            if now - self._last_flush >= 2.0:
                                try:
                                    handle.flush()
                                except Exception:
                                    pass
                                self._last_flush = now
                    self.frames += frames
                if _rms(decoded) >= 0.01:
                    self._heard = True
                    self._quiet_said = False
                    self._quiet_from = time.time()
                elif (
                    not self._quiet_said
                    and (time.time() - self._quiet_from) >= _QUIET_SEC
                ):
                    self._quiet_said = True
                    clock = format_clock(time.time() - self._quiet_from)
                    phrase = MSG_QUIET_OUT if self.render else MSG_QUIET_MIC
                    self._emit("status", message=phrase.format(clock=clock), speak=True)

            capture.read_pcm(self.stop_event, on_pcm)
            if capture.fault and not self.stop_event.is_set():
                self._emit(
                    "status",
                    message="La registrazione si è fermata.",
                    speak=True,
                )
        except rtad_dictate.CaptureError as exc:
            if not self.stop_event.is_set():
                self._emit("error", message=exc.message)
            self.stop_event.set()
        except Exception:
            if not self.stop_event.is_set():
                self._emit(
                    "error",
                    message=MSG_NO_OUT if self.render else MSG_NO_MIC,
                )
            self.stop_event.set()
        finally:
            capture.close()
            if self._keep_wav:
                return
            self._close_wav()
            self._emit("stopped", heard=self._heard)


def _looks_like_audio_dialog(win) -> bool:
    """Il registratore video ha anche Pausa. Non è questa finestra."""
    if win is None:
        return False
    if not hasattr(win, "_has_take") or not hasattr(win, "btn_pause"):
        return False
    if hasattr(win, "camera"):
        return False
    return True


def _living_dialog():
    for dialog in list(_OPEN_DIALOGS):
        try:
            if dialog and not getattr(dialog, "_closing", False):
                return dialog
        except Exception:
            continue
    try:
        import wx

        for win in wx.GetTopLevelWindows():
            try:
                if not _looks_like_audio_dialog(win):
                    continue
                if getattr(win, "_closing", False) or not win.IsShown():
                    continue
                if win not in _OPEN_DIALOGS:
                    _OPEN_DIALOGS.append(win)
                return win
            except Exception:
                continue
    except Exception:
        pass
    return None


def _drop_dialog(dialog) -> None:
    if dialog is None:
        return
    try:
        _OPEN_DIALOGS.remove(dialog)
    except ValueError:
        pass
    try:
        dialog._closing = True
        dialog.shutdown()
    except Exception:
        pass
    try:
        dialog.Unbind(__import__("wx").EVT_CLOSE)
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


def confirm_close_dialogs() -> bool:
    """Prima di chiudere RTAD: le stesse domande del registratore.

    True se il registratore non c'è o si è chiuso. False se resta aperto.
    """
    dialog = _living_dialog()
    if dialog is None:
        return True
    try:
        dialog._close()
    except Exception:
        return False
    return _living_dialog() is None


def force_close_dialogs() -> None:
    for dialog in list(_OPEN_DIALOGS):
        try:
            dialog._persist_schedules()
        except Exception:
            pass
        _drop_dialog(dialog)


def resume_pending(parent, speaker, config_dir="", on_saved=None, open_player=None, delay_save_voice=False):
    """Alla riapertura: se ci sono programmazioni in attesa, riapre il registratore."""
    if not load_schedules():
        return None
    if not session_desktop_ready():
        call_when_session_ready(
            lambda: resume_pending(
                parent, speaker, config_dir, on_saved, open_player, delay_save_voice
            )
        )
        return None
    if not claim_schedule_owner():
        if speaker:
            speaker(MSG_SCHEDULE_OTHER)
        return None
    return open_dialog(
        parent,
        speaker,
        config_dir,
        on_saved,
        open_player,
        delay_save_voice,
    )


def ask_three(parent, message, title, yes_label, no_label, cancel_label, default="cancel"):
    """Domanda con tre pulsanti scritti. La finestra di Windows mostrerebbe solo Sì, No e Annulla."""
    import wx

    dialog = wx.Dialog(parent, title=title, style=wx.DEFAULT_DIALOG_STYLE)
    panel = wx.Panel(dialog)
    root = wx.BoxSizer(wx.VERTICAL)
    text = wx.StaticText(panel, label=message)
    text.SetName(message)
    text.Wrap(520)
    root.Add(text, 0, wx.ALL, 12)
    row = wx.BoxSizer(wx.HORIZONTAL)
    btn_yes = wx.Button(panel, wx.ID_YES, label=yes_label)
    btn_no = wx.Button(panel, wx.ID_NO, label=no_label)
    btn_cancel = wx.Button(panel, wx.ID_CANCEL, label=cancel_label)
    btn_yes.SetName(yes_label)
    btn_no.SetName(no_label)
    btn_cancel.SetName(cancel_label)
    row.Add(btn_yes, 0, wx.RIGHT, 8)
    row.Add(btn_no, 0, wx.RIGHT, 8)
    row.Add(btn_cancel, 0)
    root.Add(row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
    panel.SetSizer(root)
    outer = wx.BoxSizer(wx.VERTICAL)
    outer.Add(panel, 1, wx.EXPAND)
    dialog.SetSizerAndFit(outer)
    dialog.CentreOnParent()
    chosen = btn_yes if default == "yes" else btn_cancel
    chosen.SetDefault()
    chosen.SetFocus()

    def _end(code):
        dialog.EndModal(code)

    btn_yes.Bind(wx.EVT_BUTTON, lambda _e: _end(wx.ID_YES))
    btn_no.Bind(wx.EVT_BUTTON, lambda _e: _end(wx.ID_NO))
    btn_cancel.Bind(wx.EVT_BUTTON, lambda _e: _end(wx.ID_CANCEL))
    answer = dialog.ShowModal()
    dialog.Destroy()
    return answer


def open_dialog(
    parent,
    speaker,
    config_dir: str = "",
    on_saved=None,
    open_player=None,
    delay_save_voice: bool = False,
):
    """Finestra a sé. La principale resta utilizzabile."""
    speaker = speaker or (lambda _text: None)
    try:
        import wx
    except Exception as exc:
        speaker(f"Registratore non disponibile: {exc}")
        return None
    current = _living_dialog()
    if current is not None:
        try:
            current._keep_usable()
            if current.IsIconized():
                current.Iconize(False)
            current.Show()
            current.Raise()
            current._restore_record_focus()
        except Exception:
            pass
        try:
            current._say("Il registratore è già aperto.")
        except Exception:
            speaker("Il registratore è già aperto.")
        return current
    dialog = _RecordDialog(
        parent,
        speaker,
        config_dir or "",
        on_saved,
        open_player,
        delay_save_voice,
    )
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
            lambda p=parent, s=speaker, cfg=config_dir or "", saved=on_saved, player=open_player, delay=delay_save_voice: open_dialog(
                p, s, cfg, saved, player, delay
            ),
        )
    except Exception:
        pass
    return dialog


class _RecordDialog:
    def __new__(
        cls,
        parent,
        speaker,
        config_dir,
        on_saved,
        open_player,
        delay_save_voice,
    ):
        import wx

        class Dialog(wx.Frame):
            def __init__(self):
                super().__init__(
                    None,
                    title="Registratore audio",
                    size=(900, 900),
                    style=wx.DEFAULT_FRAME_STYLE,
                )
                self._rtad_frame = True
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
                self.config_dir = config_dir or ""
                self.on_saved = on_saved
                self.open_player = open_player
                self.delay_save_voice = bool(delay_save_voice)
                self.prefs = load_prefs()
                self.session = None
                self._recording = False
                self._paused = False
                self._held = False
                self._samples = []
                self._wav_path = ""
                self._wav_paths = []
                self._frames = 0
                self._switch_frames = []
                self._channels = 1
                self._rate = 44100
                self._marks = []
                self._saved_path = ""
                self._schedule_on = False
                self._schedule_start = None
                self._schedule_end = None
                self._schedule_seconds = 0
                self._schedule_started_at = 0.0
                self._schedule_named = False
                self._scheduled_take = False
                self._saving = False
                self._finishing = False
                self._dialog_busy = False
                self._save_dialog_open = False
                self._hold_summary = False
                self._result_summary = ""
                self._schedules = []
                self._editing_index = None
                self._hold_result_phrase = False
                self._active_schedule = None
                self._schedule_later = None
                self._phrase = MSG_WAIT
                self._spoken = ""
                self._status_armed = False
                self._status_released = False
                self._last_status_at = 0.0
                self.mics = []
                self.outs = []
                panel = wx.Panel(self, style=wx.TAB_TRAVERSAL)
                root = wx.BoxSizer(wx.VERTICAL)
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
                self.save_label = wx.StaticText(panel, label="")
                self.save_label.SetName("Esito salvataggio")
                root.Add(self.save_label, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                buttons = wx.BoxSizer(wx.HORIZONTAL)
                self.btn_record = wx.Button(panel, label="Registra")
                self.btn_pause = wx.Button(panel, label="Pa&usa")
                self.btn_stop = wx.Button(panel, label="F&erma")
                self.btn_mark = wx.Button(panel, label="Metti segnalibro")
                self.btn_mark.SetName("Metti segnalibro")
                self.btn_save = wx.Button(panel, label="Salva")
                self.btn_close = wx.Button(panel, label="Chiudi")
                for button, handler in (
                    (self.btn_record, self._record_or_resume),
                    (self.btn_pause, self._pause_or_resume),
                    (self.btn_stop, self._stop_and_save),
                    (self.btn_mark, self._mark),
                    (self.btn_save, self._save),
                    (self.btn_close, self._close),
                ):
                    button.Bind(wx.EVT_BUTTON, handler)
                    buttons.Add(button, 0, wx.RIGHT, 6)
                root.Add(buttons, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                grid = wx.FlexGridSizer(2, 4, 6, 8)
                grid.AddGrowableCol(1, 1)
                grid.AddGrowableCol(3, 1)
                grid.Add(wx.StaticText(panel, label="Da dove"), 0, wx.ALIGN_CENTER_VERTICAL)
                self.source = wx.Choice(panel, choices=[SOURCE_MIC, SOURCE_OUT])
                self.source.SetName("Da dove")
                self._paint_choice_places(self.source, [SOURCE_MIC, SOURCE_OUT], 0)
                grid.Add(self.source, 1, wx.EXPAND)
                self.device_caption = wx.StaticText(panel, label="Dispositivo")
                self.device_caption.SetName("Dispositivo")
                grid.Add(self.device_caption, 0, wx.ALIGN_CENTER_VERTICAL)
                self.device = wx.Choice(panel, choices=[DEFAULT_DEVICE])
                self.device.SetName("Dispositivo")
                grid.Add(self.device, 1, wx.EXPAND)
                grid.Add(wx.StaticText(panel, label="Formato"), 0, wx.ALIGN_CENTER_VERTICAL)
                self.format = wx.Choice(panel, choices=[item[0] for item in FORMATS])
                self.format.SetName("Formato")
                self._paint_choice_places(self.format, [item[0] for item in FORMATS], 0)
                grid.Add(self.format, 1, wx.EXPAND)
                root.Add(grid, 0, wx.EXPAND | wx.ALL, 8)
                name_caption = wx.StaticText(
                    panel,
                    label="Nome del file. Va prima della data: giorno, mese, anno e ora. Vale per la registrazione a mano.",
                )
                name_caption.SetName("Nome del file")
                root.Add(name_caption, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                self.name = wx.TextCtrl(panel, value=self.prefs.get("name") or "")
                self.name.SetName("Nome del file")
                root.Add(self.name, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                folder_row = wx.BoxSizer(wx.HORIZONTAL)
                folder_caption = wx.StaticText(panel, label="Cartella")
                folder_caption.SetName("Cartella")
                folder_row.Add(folder_caption, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
                self.folder = wx.TextCtrl(panel, value=last_save_folder())
                self.folder.SetName("Cartella")
                folder_row.Add(self.folder, 1, wx.EXPAND | wx.RIGHT, 8)
                self.btn_browse = wx.Button(panel, label="Sfoglia")
                self.btn_browse.Bind(wx.EVT_BUTTON, self._browse)
                folder_row.Add(self.btn_browse, 0)
                root.Add(folder_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                schedule_title = wx.StaticText(panel, label=MSG_SCHEDULE_TITLE)
                schedule_title.SetName(MSG_SCHEDULE_TITLE)
                root.Add(schedule_title, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                self.schedule_intro = wx.TextCtrl(
                    panel,
                    value=MSG_SCHEDULE_INTRO,
                    style=wx.TE_READONLY | wx.TE_MULTILINE | wx.TE_WORDWRAP,
                    size=(-1, 48),
                )
                self.schedule_intro.SetName(MSG_SCHEDULE_TITLE)
                root.Add(self.schedule_intro, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                date_caption = wx.StaticText(panel, label=MSG_DATE_GROUP)
                date_caption.SetName("Data")
                root.Add(date_caption, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                now = datetime.now()
                date_row = wx.BoxSizer(wx.HORIZONTAL)
                date_row.Add(wx.StaticText(panel, label="Giorno"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
                self.date_d = wx.SpinCtrl(panel, min=1, max=31, initial=now.day)
                self.date_d.SetName("Data, giorno")
                date_row.Add(self.date_d, 0, wx.RIGHT, 10)
                date_row.Add(wx.StaticText(panel, label="Mese"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
                self.date_m = wx.SpinCtrl(panel, min=1, max=12, initial=now.month)
                self.date_m.SetName("Data, mese")
                date_row.Add(self.date_m, 0, wx.RIGHT, 10)
                date_row.Add(wx.StaticText(panel, label="Anno"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
                self.date_y = wx.SpinCtrl(panel, min=2026, max=2100, initial=now.year)
                self.date_y.SetName("Data, anno")
                date_row.Add(self.date_y, 0)
                root.Add(date_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                start_caption = wx.StaticText(panel, label=MSG_START_GROUP)
                start_caption.SetName("Ora di inizio")
                root.Add(start_caption, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                start_row = wx.BoxSizer(wx.HORIZONTAL)
                start_row.Add(wx.StaticText(panel, label="Ore"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
                self.start_h = wx.SpinCtrl(panel, min=0, max=23, initial=now.hour)
                self.start_h.SetName("Ora di inizio, ore")
                start_row.Add(self.start_h, 0, wx.RIGHT, 10)
                start_row.Add(wx.StaticText(panel, label="Minuti"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
                self.start_m = wx.SpinCtrl(panel, min=0, max=59, initial=now.minute)
                self.start_m.SetName("Ora di inizio, minuti")
                start_row.Add(self.start_m, 0, wx.RIGHT, 10)
                start_row.Add(wx.StaticText(panel, label="Secondi"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
                self.start_s = wx.SpinCtrl(panel, min=0, max=59, initial=0)
                self.start_s.SetName("Ora di inizio, secondi")
                start_row.Add(self.start_s, 0)
                root.Add(start_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                end_caption = wx.StaticText(panel, label=MSG_END_GROUP)
                end_caption.SetName("Ora di fine")
                root.Add(end_caption, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                end_default = now + timedelta(minutes=1)
                end_row = wx.BoxSizer(wx.HORIZONTAL)
                end_row.Add(wx.StaticText(panel, label="Ore"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
                self.end_h = wx.SpinCtrl(panel, min=0, max=23, initial=end_default.hour)
                self.end_h.SetName("Ora di fine, ore")
                end_row.Add(self.end_h, 0, wx.RIGHT, 10)
                end_row.Add(wx.StaticText(panel, label="Minuti"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
                self.end_m = wx.SpinCtrl(panel, min=0, max=59, initial=end_default.minute)
                self.end_m.SetName("Ora di fine, minuti")
                end_row.Add(self.end_m, 0, wx.RIGHT, 10)
                end_row.Add(wx.StaticText(panel, label="Secondi"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
                self.end_s = wx.SpinCtrl(panel, min=0, max=59, initial=0)
                self.end_s.SetName("Ora di fine, secondi")
                end_row.Add(self.end_s, 0)
                root.Add(end_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                summary_caption = wx.StaticText(panel, label="Riepilogo")
                summary_caption.SetName("Riepilogo")
                root.Add(summary_caption, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                self.summary = wx.TextCtrl(
                    panel,
                    style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP,
                    size=(-1, 110),
                )
                self.summary.SetName("Riepilogo")
                root.Add(self.summary, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                self.daily = wx.CheckBox(panel, label="Ogni giorno")
                self.daily.SetName("Ogni giorno")
                root.Add(self.daily, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                schedule_row = wx.BoxSizer(wx.HORIZONTAL)
                self.btn_schedule = wx.Button(panel, label="Programma")
                self.btn_schedule.SetName("Programma")
                self.btn_drop = wx.Button(panel, label="Togli programmazione")
                self.btn_edit = wx.Button(panel, label="Modifica programmazione")
                self.btn_unschedule = wx.Button(panel, label="Annulla tutte")
                self.btn_schedule.Bind(wx.EVT_BUTTON, self._arm_schedule)
                self.btn_drop.Bind(wx.EVT_BUTTON, self._drop_schedule)
                self.btn_edit.Bind(wx.EVT_BUTTON, self._edit_schedule)
                self.btn_unschedule.Bind(wx.EVT_BUTTON, self._cancel_schedule)
                schedule_row.Add(self.btn_schedule, 0, wx.RIGHT, 8)
                schedule_row.Add(self.btn_drop, 0, wx.RIGHT, 8)
                schedule_row.Add(self.btn_edit, 0, wx.RIGHT, 8)
                schedule_row.Add(self.btn_unschedule, 0)
                root.Add(schedule_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                sched_caption = wx.StaticText(panel, label="Registrazioni programmate")
                sched_caption.SetName("Registrazioni programmate")
                root.Add(sched_caption, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                self.schedules = wx.ListBox(panel, choices=[MSG_EMPTY_SCHEDULES])
                self.schedules.SetName("Registrazioni programmate")
                self.schedules.SetSelection(0)
                self.schedules.Bind(wx.EVT_LISTBOX_DCLICK, self._edit_schedule)
                root.Add(self.schedules, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                marks_caption = wx.StaticText(panel, label="Segnalibri")
                marks_caption.SetName("Segnalibri")
                root.Add(marks_caption, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
                self.marks = wx.ListBox(panel, choices=[MSG_EMPTY_MARKS])
                self.marks.SetName("Segnalibri")
                self.marks.SetSelection(0)
                root.Add(self.marks, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                self.help = wx.StaticText(panel, label=INSTRUCTION)
                self.help.SetName("Istruzioni")
                root.Add(self.help, 0, wx.EXPAND | wx.ALL, 8)
                panel.SetSizer(root)
                self._apply_prefs()
                self.source.Bind(wx.EVT_CHOICE, self._on_source)
                self.device.Bind(wx.EVT_CHOICE, self._on_device)
                self.device.Bind(wx.EVT_SET_FOCUS, self._on_device_focus)
                self.format.Bind(wx.EVT_CHOICE, self._remember)
                self.schedule_intro.Bind(
                    wx.EVT_SET_FOCUS, lambda e: self._on_group_focus(MSG_SCHEDULE_INTRO, e)
                )
                self.date_d.Bind(wx.EVT_SET_FOCUS, lambda e: self._on_group_focus(MSG_DATE_GROUP, e))
                self.start_h.Bind(wx.EVT_SET_FOCUS, lambda e: self._on_group_focus(MSG_START_GROUP, e))
                self.end_h.Bind(wx.EVT_SET_FOCUS, lambda e: self._on_group_focus(MSG_END_GROUP, e))
                self.daily.Bind(wx.EVT_CHECKBOX, self._refresh_end_preview)
                self.folder.Bind(wx.EVT_TEXT, self._refresh_end_preview)
                for spin in (
                    self.date_d,
                    self.date_m,
                    self.date_y,
                    self.start_h,
                    self.start_m,
                    self.start_s,
                    self.end_h,
                    self.end_m,
                    self.end_s,
                ):
                    spin.Bind(wx.EVT_SPINCTRL, self._refresh_end_preview)
                    spin.Bind(wx.EVT_TEXT, self._refresh_end_preview)
                self._refresh_end_preview()
                self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
                self.Bind(wx.EVT_KEY_UP, self._on_key_up)
                self.Bind(wx.EVT_CLOSE, self._close)
                self.Bind(wx.EVT_ACTIVATE, self._on_activate)
                self.Bind(wx.EVT_ICONIZE, self._on_iconize)
                self._last_focus_ctrl = None
                self._record_had_deactivate = False
                self._record_restoring_focus = False
                self.timer = wx.Timer(self)
                self.Bind(wx.EVT_TIMER, self._tick, self.timer)
                self._pace_timer()
                self._buttons()
                self._say(MSG_WAIT)
                wx.CallAfter(self._restore_schedules)
                wx.CallAfter(self.source.SetFocus)

            def _hear(self) -> bool:
                return self.source.GetSelection() == 1

            def _ext(self) -> str:
                index = self.format.GetSelection()
                if 0 <= index < len(FORMATS):
                    return FORMATS[index][1]
                return ".mp3"

            def _device_id(self) -> str:
                selection = self.device.GetSelection()
                items = self.outs if self._hear() else self.mics
                if selection <= 0:
                    return ""
                index = selection - 1
                if 0 <= index < len(items):
                    return items[index].get("id") or ""
                return ""

            def _choice_text(self, choice, fallback: str) -> str:
                return choice_clean(choice.GetStringSelection()) or fallback

            def _paint_choice_places(self, choice, names, selection=None) -> None:
                names = [choice_clean(name) for name in names]
                if selection is None:
                    selection = choice.GetSelection()
                labels = [choice_label(name, index, len(names)) for index, name in enumerate(names)]
                choice.Clear()
                if labels:
                    choice.AppendItems(labels)
                if names:
                    if selection is None or selection < 0 or selection >= len(names):
                        selection = 0
                    choice.SetSelection(selection)

            def _fill_devices(self) -> None:
                import rtad_dictate

                render = self._hear()
                items = []
                for _attempt in range(2):
                    try:
                        items = rtad_dictate.list_endpoints(render)
                    except Exception:
                        items = []
                    if items:
                        break
                if render:
                    self.outs = items
                else:
                    self.mics = items
                labels = [DEFAULT_DEVICE] + [item["name"] for item in items]
                wanted = self.prefs.get("device_hear" if render else "device_mic") or ""
                selection = 0
                if wanted:
                    for index, item in enumerate(items):
                        if item.get("id") == wanted:
                            selection = index + 1
                            break
                self._paint_choice_places(self.device, labels, selection)
                self._paint_device_place()

            def _paint_device_place(self) -> None:
                place = choice_place(self.device.GetSelection(), self.device.GetCount())
                caption = f"Dispositivo. {place}." if place else "Dispositivo"
                if self.device_caption.GetLabel() != caption:
                    self.device_caption.SetLabel(caption)
                    self.device_caption.SetName(caption)
                name = caption
                if self.device.GetName() != name:
                    self.device.SetName(name)

            def _on_device_focus(self, event) -> None:
                try:
                    event.Skip()
                except Exception:
                    pass
                self._paint_device_place()
                place = choice_place(self.device.GetSelection(), self.device.GetCount())
                item = self._choice_text(self.device, DEFAULT_DEVICE)
                phrase = f"Dispositivo. {item}. {place}." if place else f"Dispositivo. {item}."
                if self._recording and not self._paused:
                    return
                self.status.SetLabel(phrase)
                self._phrase = phrase
                if phrase != self._spoken:
                    self._spoken = phrase
                    self.speaker(phrase)

            def _apply_prefs(self) -> None:
                source = self.prefs.get("source") or "mic"
                self.source.SetSelection(1 if source == "hear" else 0)
                wanted = str(self.prefs.get("format") or "MP3")
                index = 0
                for pos, item in enumerate(FORMATS):
                    if item[0] == wanted:
                        index = pos
                        break
                self.format.SetSelection(index)
                folder = last_save_folder()
                self.folder.SetValue(folder)
                self._fill_devices()

            def _remember(self, _event=None) -> None:
                self.prefs["source"] = "hear" if self._hear() else "mic"
                self.prefs["name"] = self.name.GetValue()
                self.prefs["format"] = self._choice_text(self.format, "MP3")
                ident = self._device_id()
                if self._hear():
                    self.prefs["device_hear"] = ident
                else:
                    self.prefs["device_mic"] = ident
                save_prefs(self.prefs)
                self._refresh_end_preview()

            def _on_source(self, _event) -> None:
                self._fill_devices()
                self._remember()
                if self._recording and not self._paused:
                    return
                if self._paused:
                    self._say(
                        MSG_PAUSE_SOURCE_OUT if self._hear() else MSG_PAUSE_SOURCE_MIC
                    )
                    return
                place = choice_place(self.source.GetSelection(), self.source.GetCount())
                item = self._choice_text(self.source, SOURCE_MIC)
                phrase = f"Da dove. {item}. {place}." if place else f"Da dove. {item}."
                self._hold_result_phrase = False
                self._say(phrase)

            def _on_device(self, _event) -> None:
                self._paint_device_place()
                self._remember()
                if self._recording and not self._paused:
                    return
                name = self._choice_text(self.device, DEFAULT_DEVICE)
                if self._paused:
                    self._say(MSG_PAUSE_DEVICE.format(name=name))
                    return
                place = choice_place(self.device.GetSelection(), self.device.GetCount())
                phrase = f"Dispositivo. {name}. {place}." if place else f"Dispositivo. {name}."
                self._hold_result_phrase = False
                self._say(phrase)

            def _seconds(self) -> float:
                if self.session is not None:
                    return self.session.seconds()
                rate = int(self._rate or 44100) or 44100
                return int(self._frames or 0) / float(rate)

            def _take_paths(self) -> list:
                paths = [item for item in (self._wav_paths or []) if item]
                if not paths and self._wav_path:
                    paths = [self._wav_path]
                return paths

            def _has_take(self) -> bool:
                for path in self._take_paths():
                    try:
                        if path and os.path.isfile(path) and os.path.getsize(path) > 44:
                            return True
                    except OSError:
                        continue
                return False

            def _take_session(self, session) -> None:
                path, channels, rate, frames, paths = session.snapshot()
                self._wav_path = path or ""
                self._wav_paths = list(paths or ([path] if path else []))
                self._channels = channels
                self._rate = rate
                self._frames = frames
                self._switch_frames = list(getattr(session, "switch_frames", []) or [])

            def _temp_text(self) -> str:
                paths = self._take_paths()
                if not paths:
                    return self._wav_path or ""
                return "; ".join(paths)

            def _run_long(self, fn):
                box = {}
                done = threading.Event()

                def work():
                    try:
                        box["value"] = fn()
                    except Exception as exc:
                        box["error"] = exc
                    finally:
                        done.set()

                threading.Thread(target=work, name="rtad-record-save", daemon=True).start()
                while not done.wait(0.05):
                    try:
                        wx.YieldIfNeeded()
                    except Exception:
                        time.sleep(0.05)
                if "error" in box:
                    raise box["error"]
                return box.get("value")

            def _say(self, phrase: str, speak: bool = True) -> None:
                self._phrase = phrase
                self._paint()
                if speak and phrase and phrase != self._spoken:
                    self._spoken = phrase
                    self.speaker(phrase)

            def _paint(self) -> None:
                phrase = self._phrase
                if self._saving or self._finishing:
                    phrase = self._phrase
                elif getattr(self, "_editing_index", None) is not None and self._phrase:
                    phrase = self._phrase
                elif getattr(self, "_hold_result_phrase", False) and self._phrase:
                    phrase = self._phrase
                elif self._schedule_on and not self._recording:
                    phrase = self._schedule_phrase()
                elif self._recording and not self._paused:
                    phrase = self._live_record_phrase(phrase)
                elif self._paused or self._held:
                    phrase = self._live_record_phrase(phrase)
                if self.status.GetLabel() != phrase:
                    self.status.SetLabel(phrase)
                    self.Layout()

            def _pace_timer(self) -> None:
                try:
                    self.timer.Stop()
                    live = bool(
                        (self._recording and not self._paused) or self._schedule_on
                    )
                    self.timer.Start(400 if live else 1200)
                except Exception:
                    pass

            def _modal_open(self) -> bool:
                if getattr(self, "_dialog_busy", False) or getattr(self, "_save_dialog_open", False):
                    return True
                try:
                    import wx

                    for win in wx.GetTopLevelWindows():
                        try:
                            if not win.IsShown():
                                continue
                            if getattr(win, "_rtad_question", False):
                                return True
                            if isinstance(win, wx.Dialog) and win.IsModal():
                                return True
                        except Exception:
                            continue
                except Exception:
                    pass
                return False

            def _free_owner(self) -> None:
                if self._modal_open():
                    return
                owner = getattr(self, "_owner", None)
                if owner is None:
                    return
                try:
                    owner.Enable(True)
                except Exception:
                    pass
                try:
                    hwnd = int(owner.GetHandle() or 0)
                except Exception:
                    hwnd = 0
                if hwnd:
                    try:
                        ctypes.windll.user32.EnableWindow(hwnd, True)
                    except Exception:
                        pass

            def _keep_usable(self) -> None:
                if self._modal_open():
                    return
                try:
                    hwnd = int(self.GetHandle() or 0)
                except Exception:
                    hwnd = 0
                enabled = True
                if hwnd:
                    try:
                        enabled = bool(ctypes.windll.user32.IsWindowEnabled(hwnd))
                    except Exception:
                        enabled = True
                if enabled:
                    try:
                        if self.IsEnabled():
                            self._free_owner()
                            return
                    except Exception:
                        pass
                try:
                    self.Enable(True)
                except Exception:
                    pass
                if hwnd:
                    try:
                        ctypes.windll.user32.EnableWindow(hwnd, True)
                    except Exception:
                        pass
                self._free_owner()

            def _focus_ready(self):
                if self._recording:
                    return self.btn_pause
                return self.btn_record

            def _real_focus(self, ctrl) -> bool:
                if ctrl is None:
                    return False
                try:
                    if not ctrl.IsShown() or not ctrl.IsEnabled():
                        return False
                    if isinstance(ctrl, (wx.Frame, wx.Dialog, wx.Panel, wx.StaticText)):
                        return False
                    return bool(ctrl.AcceptsFocus())
                except Exception:
                    return False

            def _restore_record_focus(self) -> None:
                if getattr(self, "_record_restoring_focus", False):
                    return
                if getattr(self, "_closing", False):
                    return
                if self._modal_open():
                    return
                self._record_restoring_focus = True
                try:
                    self._keep_usable()
                    if not self.IsShown() or self.IsIconized():
                        return
                    try:
                        active = wx.GetActiveWindow()
                    except Exception:
                        active = None
                    if active is not None and active is not self:
                        return
                    focus = None
                    try:
                        focus = wx.Window.FindFocus()
                    except Exception:
                        focus = None
                    if self._real_focus(focus):
                        try:
                            if focus.GetTopLevelParent() is self:
                                return
                        except Exception:
                            pass
                    ctrl = self._last_focus_ctrl
                    if not self._real_focus(ctrl):
                        ctrl = self._focus_ready()
                    try:
                        ctrl.SetFocus()
                    except Exception:
                        try:
                            self.btn_record.SetFocus()
                        except Exception:
                            pass
                except Exception:
                    pass
                finally:
                    def _clear():
                        self._record_restoring_focus = False

                    try:
                        wx.CallLater(250, _clear)
                    except Exception:
                        self._record_restoring_focus = False

            def _on_activate(self, event) -> None:
                if event.GetActive():
                    if getattr(self, "_record_had_deactivate", False):
                        self._record_had_deactivate = False
                        wx.CallLater(100, self._restore_record_focus)
                else:
                    self._record_had_deactivate = True
                    try:
                        focus = wx.Window.FindFocus()
                    except Exception:
                        focus = None
                    if self._real_focus(focus):
                        self._last_focus_ctrl = focus
                event.Skip()

            def _on_iconize(self, event) -> None:
                if event.IsIconized():
                    try:
                        focus = wx.Window.FindFocus()
                    except Exception:
                        focus = None
                    if self._real_focus(focus):
                        self._last_focus_ctrl = focus
                else:
                    self._keep_usable()
                    wx.CallLater(220, self._restore_record_focus)
                event.Skip()

            def _tick(self, _event) -> None:
                try:
                    if self._schedule_on or self._scheduled_take:
                        self._tick_schedule()
                except Exception:
                    pass
                self._keep_usable()
                try:
                    if self._modal_open():
                        return
                    if (
                        self.IsShown()
                        and not self.IsIconized()
                        and wx.GetActiveWindow() is self
                    ):
                        focus = wx.Window.FindFocus()
                        if not self._real_focus(focus):
                            self._restore_record_focus()
                except Exception:
                    pass
                if (self._recording and not self._paused) or (
                    self._schedule_on and not self._recording
                ):
                    self._paint()

            def _buttons(self) -> None:
                live = self._recording
                paused = self._paused
                held = self._held
                self.btn_record.Enable(not live)
                self.btn_pause.Enable(live)
                if paused:
                    self.btn_pause.SetLabel("Ripren&di")
                else:
                    self.btn_pause.SetLabel("Pa&usa")
                self.btn_stop.Enable(live or paused)
                self.btn_mark.Enable(live or paused or held)
                self.btn_save.Enable(held and not live)
                waiting = bool(self._schedule_on and not live)
                self.btn_schedule.Enable(not live and not self._saving)
                self._paint_schedule_button()
                self.btn_drop.Enable(not live and bool(self._schedules) and not self._saving)
                self.btn_edit.Enable(not live and bool(self._schedules) and not self._saving)
                self.btn_unschedule.Enable((waiting or bool(self._schedules)) and not live)
                choosing = ((not live) or paused)
                self.source.Enable(choosing)
                self.device.Enable(choosing)
                self.format.Enable(not live)
                self.btn_browse.Enable(not live)
                for spin in (
                    self.date_d,
                    self.date_m,
                    self.date_y,
                    self.start_h,
                    self.start_m,
                    self.start_s,
                    self.end_h,
                    self.end_m,
                    self.end_s,
                ):
                    spin.Enable(not live)
                self.daily.Enable(not live)
                self.schedules.Enable(not live)
                self.name.Enable(not live)
                self.folder.Enable(not live)
                self.btn_record.Enable(not live)

            def _record_or_resume(self, _event=None) -> None:
                if self._paused:
                    self._resume()
                    return
                self._record()

            def _pause_or_resume(self, _event=None) -> None:
                if self._paused:
                    self._resume()
                    return
                self._pause()

            def _disk_need(self, seconds: float) -> tuple:
                need = estimate_record_bytes(seconds)
                folder = self.folder.GetValue() or last_save_folder()
                free_temp = disk_free(temp_record_folder())
                free_dest = disk_free(folder)
                free = min(free_temp, free_dest) if free_dest else free_temp
                return need, free

            def _disk_ok(self, seconds: float) -> bool:
                need, free = self._disk_need(seconds)
                if free and free < need:
                    self._say(
                        MSG_DISK_LOW.format(
                            need=_human_bytes(need),
                            free=_human_bytes(free),
                        )
                    )
                    return False
                return True

            def _on_group_focus(self, phrase, event) -> None:
                try:
                    event.Skip()
                except Exception:
                    pass
                if self._recording:
                    return
                self.status.SetLabel(phrase)
                self._phrase = phrase
                if phrase != self._spoken:
                    self._spoken = phrase
                    self.speaker(phrase)

            def _refresh_end_preview(self, _event=None) -> None:
                daily = bool(self.daily.GetValue())
                start, kind = schedule_when(
                    datetime.now(),
                    self.date_y.GetValue(),
                    self.date_m.GetValue(),
                    self.date_d.GetValue(),
                    self.start_h.GetValue(),
                    self.start_m.GetValue(),
                    self.start_s.GetValue(),
                    daily,
                )
                if self._scheduled_take and isinstance(self._active_schedule, dict):
                    item = self._active_schedule
                    start = item.get("start")
                    end = item.get("end")
                    duration = int(item.get("duration") or 0)
                    overnight = bool(item.get("overnight"))
                    daily = bool(item.get("daily"))
                else:
                    if kind == "daily":
                        plan = start
                    elif kind in ("ok", "now"):
                        plan = chosen_start(
                            self.date_y.GetValue(),
                            self.date_m.GetValue(),
                            self.date_d.GetValue(),
                            self.start_h.GetValue(),
                            self.start_m.GetValue(),
                            self.start_s.GetValue(),
                        )
                    else:
                        plan = None
                    end, duration, overnight = schedule_end(
                        plan,
                        self.end_h.GetValue(),
                        self.end_m.GetValue(),
                        self.end_s.GetValue(),
                    )
                    start = plan
                form = schedule_summary(
                    start,
                    end,
                    duration,
                    overnight,
                    self._choice_text(self.source, SOURCE_MIC),
                    self._choice_text(self.device, DEFAULT_DEVICE),
                    self._choice_text(self.format, "MP3"),
                    self.folder.GetValue() or last_save_folder(),
                    daily,
                )
                done = self._result_summary if self._hold_summary else ""
                active = self._active_schedule if self._scheduled_take else None
                waiting = pending_summary(self._schedules, done, active)
                if getattr(self, "_editing_index", None) is not None:
                    text = form
                elif waiting:
                    text = (
                        f"Riepilogo. {waiting} "
                        "Per aggiungerne un'altra. Completa data, ora di inizio e ora di fine."
                    )
                else:
                    text = form
                if self.summary.GetValue() != text:
                    self.summary.SetValue(text)

            def _refresh_schedules(self) -> None:
                self.schedules.Clear()
                if not self._schedules:
                    self.schedules.Append(MSG_EMPTY_SCHEDULES)
                    self.schedules.SetSelection(0)
                else:
                    for item in self._schedules:
                        self.schedules.Append(schedule_label(item))
                    self.schedules.SetSelection(0)
                self._refresh_end_preview()

            def _next_schedule(self):
                pending = [
                    item
                    for item in self._schedules
                    if isinstance(item.get("start"), datetime)
                ]
                if not pending:
                    return None
                pending.sort(key=lambda item: item["start"])
                return pending[0]

            def _arm_next_schedule(self, speak=True) -> None:
                item = self._next_schedule()
                if item is None:
                    self._schedule_on = False
                    self._active_schedule = None
                    self._schedule_start = None
                    self._schedule_end = None
                    self._schedule_seconds = 0
                    keep_awake(False)
                    self._buttons()
                    self._pace_timer()
                    return
                start = item["start"]
                duration = int(item.get("duration") or 0)
                end = item.get("end")
                if not isinstance(end, datetime):
                    end = start + timedelta(seconds=duration)
                self._active_schedule = item
                self._schedule_on = True
                self._schedule_start = start
                self._schedule_end = end
                self._schedule_seconds = duration
                self._scheduled_take = False
                keep_awake(True)
                self._buttons()
                self._pace_timer()
                if speak:
                    self._hold_result_phrase = False
                    self._say(self._schedule_phrase())
                self._arm_end_watch()
                if self._schedule_end and datetime.now() >= self._schedule_end:
                    self._say(MSG_SCHEDULE_MISSED)
                    self._retire_active_schedule()
                    return
                if (start - datetime.now()).total_seconds() <= 0:
                    self._begin_scheduled()

            def _arm_end_watch(self) -> None:
                later = getattr(self, "_schedule_later", None)
                if later is not None:
                    try:
                        later.Stop()
                    except Exception:
                        pass
                    self._schedule_later = None
                target = None
                if self._scheduled_take and self._schedule_end:
                    target = self._schedule_end
                elif self._schedule_on and self._schedule_start:
                    target = self._schedule_start
                if target is None:
                    return
                delay = max(0, int((target - datetime.now()).total_seconds() * 1000))
                try:
                    self._schedule_later = wx.CallLater(delay + 200, self._tick_schedule)
                except Exception:
                    self._schedule_later = None

            def _scheduled_left(self):
                if not self._scheduled_take or not self._schedule_seconds:
                    return None
                if self._schedule_started_at:
                    left = float(self._schedule_seconds) - (time.time() - self._schedule_started_at)
                    return max(0.0, left)
                if self._schedule_end:
                    return max(0.0, (self._schedule_end - datetime.now()).total_seconds())
                return None

            def _live_record_phrase(self, phrase: str) -> str:
                text = f"{phrase} {format_clock(self._seconds())}."
                left = self._scheduled_left()
                if left is None:
                    return text
                return f"{text} Manca {format_clock(left)} alla fine."

            def _persist_schedules(self) -> None:
                save_schedules(self._schedules)

            def _restore_schedules(self) -> None:
                self._schedules = load_schedules()
                self._refresh_schedules()
                if self._schedules:
                    self._arm_next_schedule()
                else:
                    self._refresh_end_preview()

            def _schedule_phrase(self) -> str:
                start = self._schedule_start or datetime.now()
                end = self._schedule_end or start
                left = max(0.0, (start - datetime.now()).total_seconds())
                daily = ""
                if self._active_schedule and self._active_schedule.get("daily"):
                    daily = " Ogni giorno."
                return (
                    MSG_SCHEDULE_WAIT.format(
                        start=start.strftime("%d-%m-%Y %H:%M:%S"),
                        duration=format_clock(self._schedule_seconds),
                        left=format_clock(left),
                    )
                    + " "
                    + MSG_END_PREVIEW.format(end=end.strftime("%H:%M:%S"))
                    + daily
                )

            def _arm_schedule(self, _event=None) -> None:
                if self._recording or self._paused:
                    self._say(MSG_ALREADY)
                    return
                daily = bool(self.daily.GetValue())
                start, kind = schedule_when(
                    datetime.now(),
                    self.date_y.GetValue(),
                    self.date_m.GetValue(),
                    self.date_d.GetValue(),
                    self.start_h.GetValue(),
                    self.start_m.GetValue(),
                    self.start_s.GetValue(),
                    daily,
                )
                if kind == "bad" or start is None and kind != "past":
                    self._say(MSG_BAD_DATE)
                    return
                if kind == "past":
                    self._say(MSG_PAST_WHEN)
                    return
                if daily:
                    plan = start
                else:
                    plan = chosen_start(
                        self.date_y.GetValue(),
                        self.date_m.GetValue(),
                        self.date_d.GetValue(),
                        self.start_h.GetValue(),
                        self.start_m.GetValue(),
                        self.start_s.GetValue(),
                    )
                end, duration, overnight = schedule_end(
                    plan,
                    self.end_h.GetValue(),
                    self.end_m.GetValue(),
                    self.end_s.GetValue(),
                )
                start = plan
                if end is None or duration <= 0:
                    self._say(MSG_NEED_DURATION)
                    return
                if not self._disk_ok(duration):
                    return
                self._hold_summary = False
                self._result_summary = ""
                self._remember()
                item = {
                    "start": start,
                    "end": end,
                    "duration": duration,
                    "overnight": overnight,
                    "daily": daily,
                    "source": "hear" if self._hear() else "mic",
                    "device": self._device_id(),
                    "format": self._choice_text(self.format, "MP3"),
                    "name": self.name.GetValue(),
                    "folder": self.folder.GetValue() or last_save_folder(),
                }
                editing = getattr(self, "_editing_index", None)
                if editing is not None and 0 <= editing < len(self._schedules):
                    self._schedules[editing] = item
                    self._editing_index = None
                    self._refresh_schedules()
                    try:
                        self.schedules.SetSelection(editing)
                    except Exception:
                        pass
                    self._persist_schedules()
                    self._hold_result_phrase = True
                    self._say(MSG_EDITED.format(label=schedule_label(item)))
                    self._arm_next_schedule(speak=False)
                    return
                self._editing_index = None
                self._schedules.append(item)
                self._refresh_schedules()
                self._persist_schedules()
                self._hold_result_phrase = True
                self._say(MSG_ADDED.format(label=schedule_label(item)))
                self._arm_next_schedule(speak=False)

            def _schedule_index(self):
                if not self._schedules:
                    return None
                index = self.schedules.GetSelection()
                if index < 0 or index >= len(self._schedules):
                    return None
                return index

            def _fill_when(self, item) -> None:
                start = item.get("start")
                end = item.get("end")
                if not isinstance(start, datetime):
                    return
                if not isinstance(end, datetime):
                    end = start + timedelta(seconds=int(item.get("duration") or 0))
                self.date_d.SetValue(start.day)
                self.date_m.SetValue(start.month)
                self.date_y.SetValue(start.year)
                self.start_h.SetValue(start.hour)
                self.start_m.SetValue(start.minute)
                self.start_s.SetValue(start.second)
                self.end_h.SetValue(end.hour)
                self.end_m.SetValue(end.minute)
                self.end_s.SetValue(end.second)
                self.daily.SetValue(bool(item.get("daily")))

            def _fill_format_name_folder(self, item) -> None:
                wanted = str(item.get("format") or "")
                for index, pair in enumerate(FORMATS):
                    if pair[0] == wanted:
                        self.format.SetSelection(index)
                        break
                if item.get("name") is not None:
                    self.name.SetValue(item.get("name") or "")
                if item.get("folder"):
                    self.folder.SetValue(item.get("folder"))

            def _fill_device(self, item) -> None:
                self.source.SetSelection(1 if item.get("source") == "hear" else 0)
                self._fill_devices()
                wanted = item.get("device") or ""
                items = self.outs if self._hear() else self.mics
                selection = 0
                if wanted:
                    for index, endpoint in enumerate(items):
                        if endpoint.get("id") == wanted:
                            selection = index + 1
                            break
                self.device.SetSelection(selection)

            def _paint_schedule_button(self) -> None:
                editing = getattr(self, "_editing_index", None) is not None
                label = "Aggiorna programmazione" if editing else "Programma"
                if self.btn_schedule.GetLabel() != label:
                    self.btn_schedule.SetLabel(label)
                    try:
                        self.btn_schedule.GetParent().Layout()
                    except Exception:
                        pass
                if self.btn_schedule.GetName() != label:
                    self.btn_schedule.SetName(label)

            def _edit_schedule(self, _event=None) -> None:
                if self._recording or self._paused:
                    self._say(MSG_ALREADY)
                    return
                index = self._schedule_index()
                if index is None:
                    self._say(MSG_NEED_EDIT)
                    return
                item = self._schedules[index]
                self._editing_index = index
                self._paint_schedule_button()
                self._fill_when(item)
                self._fill_device(item)
                self._fill_format_name_folder(item)
                self._refresh_end_preview()
                self._say(MSG_EDIT.format(label=schedule_label(item)))
                try:
                    self.date_d.SetFocus()
                except Exception:
                    pass

            def _drop_schedule(self, _event=None) -> None:
                if not self._schedules:
                    self._say(MSG_NEED_SCHEDULE)
                    return
                index = self.schedules.GetSelection()
                if index < 0 or index >= len(self._schedules):
                    index = 0
                item = self._schedules.pop(index)
                self._editing_index = None
                self._refresh_schedules()
                self._persist_schedules()
                if self._active_schedule is item and not self._recording:
                    self._arm_next_schedule()
                left = len(self._schedules)
                if left:
                    self._say(MSG_DROPPED_LEFT.format(n=left))
                else:
                    self._say(MSG_DROPPED)
                self._refresh_end_preview()
                self._buttons()

            def _cancel_schedule(self, _event=None) -> None:
                if self._recording:
                    self._say(MSG_SCHEDULE_NONE)
                    return
                if not self._schedule_on and not self._schedules:
                    self._say(MSG_SCHEDULE_NONE)
                    return
                self._editing_index = None
                self._schedules = []
                self._refresh_schedules()
                self._persist_schedules()
                self._schedule_on = False
                self._active_schedule = None
                self._schedule_start = None
                self._schedule_end = None
                self._schedule_seconds = 0
                keep_awake(False)
                self._buttons()
                self._pace_timer()
                self._hold_summary = False
                self._result_summary = ""
                self._refresh_end_preview()
                self._say(MSG_SCHEDULE_CANCEL)

            def _tick_schedule(self) -> None:
                if self._saving or self._finishing or getattr(self, "_dialog_busy", False):
                    return
                if self._scheduled_take:
                    if self._recording:
                        now = datetime.now()
                        overtime = bool(
                            self._schedule_started_at
                            and self._schedule_seconds
                            and (time.time() - self._schedule_started_at)
                            >= self._schedule_seconds
                        )
                        if (self._schedule_end and now >= self._schedule_end) or overtime:
                            self._finish_scheduled()
                    return
                if not self._schedule_on:
                    return
                now = datetime.now()
                if (
                    not self._recording
                    and self._schedule_end
                    and now >= self._schedule_end
                ):
                    self._say(MSG_SCHEDULE_MISSED)
                    self._retire_active_schedule()
                    return
                if (
                    (self._recording or self._paused or self._held or self._has_take())
                    and self._schedule_start
                    and now >= self._schedule_start
                ):
                    self._say(MSG_SCHEDULE_SKIP_BUSY)
                    self._retire_active_schedule()
                    return
                if not self._recording and self._schedule_start and now >= self._schedule_start:
                    self._begin_scheduled()

            def _begin_scheduled(self) -> None:
                if (
                    self._recording
                    or self._paused
                    or self._held
                    or self._has_take()
                    or self._scheduled_take
                    or getattr(self, "_dialog_busy", False)
                    or self._saving
                    or self._finishing
                ):
                    return
                if self._schedule_end and datetime.now() >= self._schedule_end:
                    return
                if not claim_schedule_owner():
                    self._say(MSG_SCHEDULE_OTHER)
                    return
                item = self._active_schedule or {}
                if item.get("source") == "hear":
                    self.source.SetSelection(1)
                else:
                    self.source.SetSelection(0)
                self._fill_devices()
                wanted = item.get("device") or ""
                items = self.outs if self._hear() else self.mics
                selection = 0
                if wanted:
                    for index, endpoint in enumerate(items):
                        if endpoint.get("id") == wanted:
                            selection = index + 1
                            break
                self.device.SetSelection(selection)
                wanted_fmt = str(item.get("format") or "MP3")
                for pos, fmt in enumerate(FORMATS):
                    if fmt[0] == wanted_fmt:
                        self.format.SetSelection(pos)
                        break
                if item.get("name") is not None:
                    self.name.SetValue(item.get("name") or "")
                if item.get("folder"):
                    self.folder.SetValue(item.get("folder"))
                now = datetime.now()
                late = bool(
                    self._schedule_start
                    and (now - self._schedule_start).total_seconds() > 2
                )
                if late and self._schedule_end:
                    self._say(
                        MSG_SCHEDULE_LATE.format(
                            end=self._schedule_end.strftime("%H:%M:%S")
                        )
                    )
                else:
                    self._say(MSG_SCHEDULE_START)
                self._scheduled_take = True
                self._schedule_named = True
                self._schedule_started_at = time.time()
                self._record(scheduled=True)
                self._arm_end_watch()
                self._refresh_end_preview()

            def _retire_active_schedule(self) -> None:
                item = self._active_schedule
                if item in self._schedules:
                    if item.get("daily"):
                        item["start"] = item["start"] + timedelta(days=1)
                        if isinstance(item.get("end"), datetime):
                            item["end"] = item["end"] + timedelta(days=1)
                    else:
                        self._schedules.remove(item)
                self._active_schedule = None
                self._refresh_schedules()
                self._persist_schedules()
                self._arm_next_schedule()

            def _finish_scheduled(self) -> None:
                if self._finishing or self._saving or getattr(self, "_dialog_busy", False):
                    return
                if not self._recording and not self._paused:
                    return
                self._finishing = True
                recorded = self._seconds()
                self._say(MSG_SCHEDULE_DONE)
                self._stop()
                path = ""
                if self._has_take():
                    path = self._save_auto(speak=False)
                self._scheduled_take = False
                if path:
                    duration = format_clock(recorded if recorded > 0 else self._schedule_seconds)
                    text = MSG_SCHEDULE_RESULT.format(duration=duration, path=path)
                    archive = self._archive_schedule(text)
                    if archive:
                        text = f"{text} {MSG_SCHEDULE_ARCHIVE.format(path=archive)}"
                    self._result_summary = text
                    self._hold_summary = True
                    self._say(text, speak=False)
                    self._announce_saved(text)
                self._finishing = False
                self._retire_active_schedule()
                self._refresh_end_preview()

            def _archive_schedule(self, text: str) -> str:
                folder = self.folder.GetValue() or last_save_folder()
                if not folder or not os.path.isdir(folder):
                    folder = default_folder()
                path = os.path.join(folder, "Programmazioni registratore.txt")
                stamp = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
                try:
                    with open(path, "a", encoding="utf-8") as handle:
                        handle.write(f"{stamp}. {text}\n")
                    return path
                except OSError:
                    return ""

            def _record(self, _event=None, scheduled: bool = False) -> None:
                if self._recording:
                    self._say(MSG_ALREADY)
                    return
                if not scheduled and not self._disk_ok(300):
                    return
                if not scheduled:
                    self._schedule_named = False
                self._remember()
                self._samples = []
                self._wav_path = ""
                self._wav_paths = []
                self._frames = 0
                self._switch_frames = []
                self._marks = []
                self._held = False
                self._saved_path = ""
                self._refresh_marks()
                self.save_label.SetLabel("")
                self.session = RecordSession(
                    self._hear(),
                    self._device_id(),
                    self._on_session,
                )
                self._recording = True
                self._paused = False
                keep_awake(True)
                self._buttons()
                self._pace_timer()
                self.session.start()
                try:
                    self._keep_usable()
                    if self.IsIconized():
                        self.Iconize(False)
                    if not self._modal_open():
                        self.btn_pause.SetFocus()
                except Exception:
                    pass

            def _pause(self, _event=None) -> None:
                if not self._recording:
                    self._say(MSG_NOT_REC)
                    return
                if self._paused:
                    self._say(MSG_ALREADY_PAUSED)
                    return
                self._paused = True
                if self.session:
                    self.session.pause()
                self._buttons()
                self._pace_timer()
                self._say(MSG_PAUSE)
                try:
                    self.btn_pause.SetFocus()
                except Exception:
                    pass

            def _resume(self, _event=None) -> None:
                if not self._paused:
                    self._say(MSG_NOT_PAUSED if self._recording else MSG_NOT_REC)
                    return
                hear = self._hear()
                ident = self._device_id()
                if self.session and (
                    bool(self.session.render) != hear
                    or (self.session.ident or "") != ident
                ):
                    try:
                        self.session.switch_input(hear, ident)
                    except Exception:
                        self._say(
                            MSG_NO_OUT if hear else MSG_NO_MIC
                        )
                        return
                self._remember()
                self._paused = False
                if self.session:
                    self.session.resume()
                self._buttons()
                self._pace_timer()
                self._say(MSG_RESUME_OUT if hear else MSG_RESUME_MIC)
                try:
                    self.btn_pause.SetFocus()
                except Exception:
                    pass

            def _stop(self, _event=None) -> None:
                if not self._recording and not self._paused:
                    self._say(MSG_ALREADY_IDLE)
                    return
                session = self.session
                self.session = None
                try:
                    if session is not None:
                        session.stop()
                        self._take_session(session)
                except Exception:
                    pass
                self._recording = False
                self._paused = False
                self._held = self._has_take()
                if not self._scheduled_take:
                    keep_awake(self._schedule_on)
                self._buttons()
                self._pace_timer()
                if self._held:
                    self._say(MSG_STOPPED_AUTO if self._scheduled_take else MSG_STOPPED)
                    try:
                        self.btn_save.SetFocus()
                    except Exception:
                        pass
                else:
                    self._say("Fermo. Nessun audio registrato.")

            def _stop_and_save(self, _event=None) -> None:
                scheduled = bool(self._scheduled_take)
                if self._recording or self._paused:
                    if scheduled:
                        self._say(MSG_SCHEDULE_EARLY)
                    self._stop()
                if scheduled:
                    self._scheduled_take = False
                    if self._has_take():
                        self._save_auto()
                    self._retire_active_schedule()
                    return
                if self._has_take():
                    saved = self._save()
                    if not saved and self._has_take():
                        self._say(MSG_HELD_TEMP.format(path=self._temp_text()))
                elif not self._held:
                    self._say(MSG_ALREADY_IDLE)

            def _mark(self, _event=None) -> None:
                if not (self._recording or self._paused or self._held):
                    self._say(MSG_MARK_IDLE)
                    return
                sec = self._seconds()
                if sec < 0.4:
                    self._say(MSG_MARK_START)
                    return
                clock = format_clock(sec)
                self._marks.append({"sec": sec, "name": clock})
                self._refresh_marks()
                self._say(MSG_MARK.format(pos=clock))

            def _refresh_marks(self) -> None:
                self.marks.Clear()
                if not self._marks:
                    self.marks.Append(MSG_EMPTY_MARKS)
                    self.marks.SetSelection(0)
                    return
                for item in self._marks:
                    self.marks.Append(item.get("name") or format_clock(item.get("sec") or 0))
                self.marks.SetSelection(0)

            def _browse(self, _event=None) -> None:
                folder = self.folder.GetValue() or last_save_folder()
                dialog = wx.DirDialog(self, "Cartella del registratore", defaultPath=folder)
                if dialog.ShowModal() == wx.ID_OK:
                    chosen = dialog.GetPath()
                    if chosen:
                        self.folder.SetValue(chosen)
                        remember_save_folder(chosen)
                        self._say(MSG_FOLDER.format(folder=chosen))
                dialog.Destroy()

            def _halt_scheduled_take(self) -> None:
                if self._recording or self._paused:
                    self._scheduled_take = False
                    self._stop()
                self._scheduled_take = False
                if self._active_schedule is not None or self._schedule_on:
                    self._retire_active_schedule()
                self._refresh_end_preview()

            def _save(self, _event=None, speak: bool = True) -> str:
                if getattr(self, "_save_dialog_open", False) or self._saving:
                    return ""
                busy_was = bool(getattr(self, "_dialog_busy", False))
                self._dialog_busy = True
                try:
                    if self._scheduled_take:
                        self._halt_scheduled_take()
                    elif self._recording or self._paused:
                        self._stop()
                    if not self._has_take():
                        self._held = False
                        self._buttons()
                        self._say(MSG_NEED_AUDIO)
                        return ""
                    return self._save_dialog(speak=speak)
                finally:
                    self._dialog_busy = busy_was
                    self._free_owner()

            def _save_dialog(self, speak: bool = True) -> str:
                self._remember()
                folder = self.folder.GetValue() or last_save_folder()
                if not os.path.isdir(folder):
                    try:
                        os.makedirs(folder, exist_ok=True)
                    except OSError:
                        folder = default_folder()
                ext = self._ext()
                name = file_name(self._save_title(), datetime.now(), ext)
                try:
                    import rtad_chat

                    name = rtad_chat.free_save_name(folder, name)
                except Exception:
                    pass
                dialog = open_save_dialog(
                    self,
                    "Salva la registrazione",
                    folder,
                    name,
                    f"{self._choice_text(self.format, 'MP3')}|*{ext}|Tutti i file|*.*",
                )
                self._save_dialog_open = True
                try:
                    try:
                        dialog.Raise()
                    except Exception:
                        pass
                    answer = dialog.ShowModal()
                finally:
                    self._save_dialog_open = False
                if answer != wx.ID_OK:
                    dialog.Destroy()
                    self._held = self._has_take()
                    self._buttons()
                    self._free_owner()
                    return ""
                path = dialog.GetPath()
                dialog.Destroy()
                self._free_owner()
                if not path:
                    return ""
                chosen_ext = os.path.splitext(path)[1].lower() or ext
                if chosen_ext != ext:
                    path = os.path.splitext(path)[0] + ext
                stem = os.path.splitext(os.path.basename(path))[0]
                if len(os.path.basename(path)) > _FILENAME_MAX:
                    self._say(MSG_NAME_LONG)
                    path = os.path.join(
                        os.path.dirname(path),
                        stem[: _FILENAME_MAX - len(ext)].rstrip(" .") + ext,
                    )
                return self._write_take(path, speak=speak, ask=True)

            def _save_auto(self, speak: bool = True) -> str:
                if not self._has_take():
                    self._say(MSG_NEED_AUDIO)
                    return ""
                self._remember()
                folder = self.folder.GetValue() or last_save_folder()
                if not os.path.isdir(folder):
                    try:
                        os.makedirs(folder, exist_ok=True)
                    except OSError:
                        folder = default_folder()
                ext = self._ext()
                name = file_name(self._save_title(), datetime.now(), ext)
                try:
                    import rtad_chat

                    name = rtad_chat.free_save_name(folder, name)
                except Exception:
                    pass
                path = os.path.join(folder, name)
                return self._write_take(path, speak=speak, ask=True)

            def _save_title(self) -> str:
                if getattr(self, "_schedule_named", False):
                    return schedule_ordinal(peek_schedule_number())
                return self.name.GetValue()

            def _write_take(self, path: str, speak: bool = True, ask: bool = True) -> str:
                src_paths = self._take_paths()
                self._saving = True
                self._say(MSG_SAVING)
                self._buttons()

                def work():
                    src = prepare_wav(src_paths)
                    if src and getattr(self, "_switch_frames", None):
                        normalize_segments(src, self._switch_frames)
                    ok, err = convert_wav(src, path, os.path.splitext(path)[1].lower() or ".mp3")
                    return src, ok, err

                try:
                    src, ok, err = self._run_long(work)
                    if not ok:
                        wav_path = os.path.splitext(path)[0] + ".wav"
                        if src and os.path.abspath(src) != os.path.abspath(wav_path):
                            copy_file(src, wav_path)
                        ensure_saved_level(wav_path)
                        path = wav_path
                        phrase_extra = MSG_NEED_FFMPEG if err == MSG_NEED_FFMPEG else (
                            f"Il formato scelto non è stato scritto. Il file resta in WAV. {err}"
                        )
                    else:
                        phrase_extra = ""
                except OSError as exc:
                    self._saving = False
                    self._say(MSG_SAVE_FAIL.format(err=exc))
                    self._buttons()
                    return ""
                except Exception as exc:
                    self._saving = False
                    self._say(MSG_SAVE_FAIL.format(err=exc))
                    self._buttons()
                    return ""
                remember_save_folder(path)
                self.folder.SetValue(os.path.dirname(path))
                self._saved_path = path
                self._held = False
                self._saving = False
                self._buttons()
                for item in src_paths:
                    if item and os.path.isfile(item) and os.path.abspath(item) != os.path.abspath(path):
                        try:
                            os.remove(item)
                        except OSError:
                            pass
                if src and os.path.isfile(src) and os.path.abspath(src) != os.path.abspath(path):
                    if src not in src_paths:
                        try:
                            os.remove(src)
                        except OSError:
                            pass
                self._wav_path = ""
                self._wav_paths = []
                self._write_marks(path)
                if getattr(self, "_schedule_named", False):
                    commit_schedule_number()
                    self._schedule_named = False
                phrase = MSG_SAVED.format(path=path)
                if phrase_extra:
                    phrase = f"{phrase} {phrase_extra}"
                self.save_label.SetLabel(phrase)
                self._phrase = phrase
                self.status.SetLabel(phrase)
                self.Layout()
                if speak:
                    self._announce_saved(phrase)
                if callable(self.on_saved):
                    try:
                        self.on_saved(path)
                    except Exception:
                        pass
                try:
                    self._keep_usable()
                    if self.IsIconized():
                        self.Iconize(False)
                    self.Show()
                except Exception:
                    pass

                def _after_ask(choice, saved=path):
                    if choice == "now":
                        opened = False
                        if callable(self.open_player):
                            try:
                                self.open_player(saved)
                                opened = True
                            except Exception:
                                opened = False
                        if not opened:
                            self._say(MSG_NO_PLAYER)
                            return
                    try:
                        self._keep_usable()
                        self._buttons()
                        self._restore_record_focus()
                    except Exception:
                        pass

                def _ask_then_play(saved=path):
                    try:
                        ask_play(self.speaker, _after_ask, saved)
                    except Exception:
                        _after_ask("later")

                if ask:
                    if self.delay_save_voice:
                        wx.CallLater(900, _ask_then_play)
                    else:
                        wx.CallLater(500, _ask_then_play)
                else:
                    self._buttons()
                return path

            def _announce_saved(self, phrase: str) -> None:
                self._spoken = phrase
                speaker = self.speaker
                if self.delay_save_voice:
                    wx.CallLater(400, lambda text=phrase, speak=speaker: speak(text))
                else:
                    speaker(phrase)

            def _write_marks(self, path: str) -> None:
                if not self._marks or not self.config_dir:
                    return
                try:
                    import rtad_player
                except Exception:
                    return
                for item in self._marks:
                    try:
                        rtad_player.add_mark(
                            self.config_dir,
                            path,
                            float(item.get("sec") or 0),
                            item.get("name") or "",
                        )
                    except Exception:
                        pass

            def _on_session(self, payload) -> None:
                kind = (payload or {}).get("kind") or ""

                def apply():
                    if getattr(self, "_closing", False):
                        return
                    if kind == "started":
                        self._say(MSG_REC_OUT if self._hear() else MSG_REC_MIC)
                    elif kind == "status":
                        self._say(
                            payload.get("message") or "",
                            speak=bool(payload.get("speak")),
                        )
                    elif kind == "error":
                        session = self.session
                        self.session = None
                        try:
                            if session is not None:
                                session.stop()
                                self._take_session(session)
                        except Exception:
                            pass
                        self._recording = False
                        self._paused = False
                        self._held = self._has_take()
                        self._buttons()
                        self._say(payload.get("message") or MSG_NO_MIC)
                    elif kind == "stopped" and self._recording:
                        self._stop()

                wx.CallAfter(apply)

            def _status_text(self) -> str:
                clock = format_clock(self._seconds())
                if self._saving or self._finishing:
                    return self._phrase or MSG_SAVING
                if getattr(self, "_editing_index", None) is not None and self._phrase:
                    return self._phrase
                if getattr(self, "_hold_result_phrase", False) and self._phrase:
                    return self._phrase
                if self._schedule_on and not self._recording:
                    return self._schedule_phrase()
                if self._recording and self._paused:
                    return self._live_record_phrase("In pausa a")
                if self._recording:
                    where = "ciò che senti" if self._hear() else "microfono"
                    return self._live_record_phrase(f"Registro da {where}.")
                if self._held:
                    return self._live_record_phrase("Fermo. Registrati")
                if self._saved_path:
                    return MSG_SAVED.format(path=self._saved_path)
                return self.status.GetLabel() or MSG_WAIT

            def _status_key(self, from_key: bool = False) -> None:
                now = time.time()
                phrase = self._status_text()
                elapsed = (
                    now - self._last_status_at if self._last_status_at else 999.0
                )
                if from_key and self._status_armed and elapsed < 0.35:
                    return
                second = from_key and self._status_armed and elapsed <= 1.2
                clicked_twice = (
                    not from_key
                    and self._last_status_at
                    and now - self._last_status_at <= 1.2
                )
                if second or clicked_twice:
                    try:
                        if wx.TheClipboard.Open():
                            wx.TheClipboard.SetData(wx.TextDataObject(phrase))
                            wx.TheClipboard.Close()
                    except Exception:
                        pass
                    phrase = f"{phrase} {MSG_STATUS_COPIED}"
                    self._status_armed = False
                    self._spoken = ""
                    self._say(phrase)
                    return
                self._status_armed = bool(from_key)
                self._status_released = False
                self._last_status_at = now
                self._spoken = ""
                self._say(phrase)

            def _on_status_click(self, event) -> None:
                self._status_key(from_key=False)
                event.Skip()

            def _on_key(self, event) -> None:
                code = event.GetKeyCode()
                mods = event.GetModifiers()
                control = bool(mods & wx.MOD_CONTROL)
                alt = bool(mods & wx.MOD_ALT) and not control
                if code == wx.WXK_ESCAPE:
                    self._close()
                    return
                if control and code in (ord("T"), ord("t")):
                    self._say("Il registratore è già aperto.")
                    return
                if (
                    code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
                    and not alt
                    and not control
                    and not event.ShiftDown()
                ):
                    focus = wx.Window.FindFocus()
                    if focus is self.btn_edit or focus is self.schedules:
                        self._edit_schedule()
                        return
                    if focus is self.btn_schedule:
                        self._arm_schedule()
                        return
                    if focus is self.btn_drop:
                        self._drop_schedule()
                        return
                    if focus is self.btn_unschedule:
                        self._cancel_schedule()
                        return
                if not alt and not control and code in (ord("S"), ord("s")):
                    focus = wx.Window.FindFocus()
                    if focus not in (self.name, self.folder):
                        self._say(self._status_text())
                        return
                if (
                    code == wx.WXK_SPACE
                    and not alt
                    and not control
                    and not event.ShiftDown()
                ):
                    focus = wx.Window.FindFocus()
                    if focus is self.btn_schedule:
                        self._arm_schedule()
                        return
                    if focus is self.btn_drop:
                        self._drop_schedule()
                        return
                    if focus is self.btn_edit:
                        self._edit_schedule()
                        return
                    if focus is self.btn_unschedule:
                        self._cancel_schedule()
                        return
                    if focus is self.daily:
                        event.Skip()
                        return
                if (
                    code == wx.WXK_SPACE
                    and not alt
                    and not control
                    and not event.ShiftDown()
                ):
                    focus = wx.Window.FindFocus()
                    if focus in (self.name, self.folder):
                        event.Skip()
                        return
                    if focus is self.btn_stop and (self._recording or self._paused):
                        self._stop_and_save()
                        return
                    if focus is self.btn_save:
                        self._save()
                        return
                    if focus is self.btn_close:
                        self._close()
                        return
                    if focus is self.btn_mark:
                        self._mark()
                        return
                    if self._recording:
                        self._pause_or_resume()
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
                    ord("O"): self._record,
                    ord("U"): self._pause,
                    ord("D"): self._resume,
                    ord("E"): self._stop_and_save,
                    ord("X"): self._save,
                }
                action = actions.get(code) or actions.get(code + 32 if code < 97 else code - 32)
                if action:
                    action()
                    return
                event.Skip()

            def _on_key_up(self, event) -> None:
                if event.GetKeyCode() in (ord("P"), ord("p")) and self._status_armed:
                    self._status_released = True
                event.Skip()

            def shutdown(self) -> None:
                self.timer.Stop()
                later = getattr(self, "_schedule_later", None)
                if later is not None:
                    try:
                        later.Stop()
                    except Exception:
                        pass
                self._schedule_on = False
                keep_awake(False)
                session = self.session
                self.session = None
                if session is not None:
                    session.stop()

            def _close(self, event=None) -> None:
                close_event = isinstance(event, wx.CloseEvent)
                if getattr(self, "_closing", False):
                    if close_event:
                        event.Skip()
                    return
                if self._saving or self._finishing:
                    self._say(MSG_SAVING)
                    if close_event:
                        event.Veto()
                    return
                if self._scheduled_take and (self._recording or self._paused):
                    self._dialog_busy = True
                    try:
                        answer = ask_three(
                            self,
                            MSG_ASK_CONTINUE,
                            "Registratore audio",
                            "Continua",
                            "Non continuare",
                            "Resta",
                            default="yes",
                        )
                    finally:
                        self._dialog_busy = False
                    if answer != wx.ID_NO:
                        self._say(MSG_SCHEDULE_CONTINUES)
                        if close_event:
                            event.Veto()
                        return
                    self._halt_scheduled_take()
                if self._schedule_on and not self._recording and not self._paused and not self._has_take():
                    self._dialog_busy = True
                    try:
                        answer = ask_three(
                            self,
                            "Chiudere il registratore. C'è una registrazione programmata. "
                            "Lascia in attesa e chiudi: RTAD la riprende alla riapertura. "
                            "Annulla tutte e chiudi: le attese non restano. "
                            "Resta: il registratore resta aperto.",
                            "Registratore audio",
                            "Lascia in attesa e chiudi",
                            "Annulla tutte e chiudi",
                            "Resta",
                        )
                    finally:
                        self._dialog_busy = False
                    if answer != wx.ID_YES and answer != wx.ID_NO:
                        if close_event:
                            event.Veto()
                        return
                    if answer == wx.ID_NO:
                        self._cancel_schedule()
                    else:
                        self._persist_schedules()
                if self._recording or self._paused or self._has_take():
                    self._dialog_busy = True
                    try:
                        answer = ask_three(
                            self,
                            MSG_ASK_CLOSE,
                            "Registratore audio",
                            "Salva e chiudi",
                            "Non salvare",
                            "Annulla",
                        )
                    finally:
                        self._dialog_busy = False
                    if answer == wx.ID_YES:
                        saved = self._save(speak=True)
                        if not saved:
                            if close_event:
                                event.Veto()
                            return
                    elif answer == wx.ID_NO:
                        if self._recording or self._paused:
                            self._stop()
                        if self._has_take():
                            self._say(MSG_TEMP.format(path=self._temp_text()))
                    else:
                        if close_event:
                            event.Veto()
                        return
                if self._scheduled_take:
                    self._retire_active_schedule()
                self._closing = True
                self.shutdown()
                try:
                    _OPEN_DIALOGS.remove(self)
                except ValueError:
                    pass
                if close_event:
                    event.Skip()
                else:
                    self.Destroy()
                _arm_watch()

        return Dialog()
