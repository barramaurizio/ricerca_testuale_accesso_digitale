# -*- coding: utf-8 -*-
"""Registratore video (2.0.35). Fotocamera o schermo, e audio insieme.

L'audio è quello del registratore audio: microfono o Ciò che senti, stereo.
Il video prende la misura più alta della fotocamera, oppure lo schermo alla misura nativa
e ai fotogrammi dello schermo, fino a 60. Se c'è una scheda NVIDIA, Intel o AMD
che ffmpeg sa usare, RTAD la usa. Altrimenti il processore. Serve ffmpeg.
La fotocamera della 2.0.11 resta quella che dice l'inquadratura.
Nel registratore la guida si accende e si spegne. La voce non entra nel file.
Il registratore audio resta. Alt+K resta la cattura di un'immagine dello schermo.
Standalone e Add-on usano questo stesso modulo.
"""
from __future__ import annotations

import ctypes
import json
import os
import re
import subprocess
import threading
import time
from datetime import datetime, timedelta

import rtad_record as rec

MSG_WAIT = "In attesa."
MSG_REC = "Registro video e audio."
MSG_REC_SILENT = "Registro il video. L'audio non è partito."
MSG_PAUSE = (
    "In pausa. Il pulsante è Riprendi. "
    "Video da, Fotocamera o Schermo, Da dove e Dispositivo si possono cambiare."
)
MSG_RESUME = "Di nuovo in registrazione."
MSG_PAUSE_CAMERA = "In pausa. Riprendi userà {name}."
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
MSG_NEED_VIDEO = "Non c'è una registrazione da salvare."
MSG_NEED_FFMPEG = "Per il registratore video serve ffmpeg."
MSG_NO_CAMERA = "Nessuna fotocamera. Collega la webcam e riapri."
MSG_CAMERA_BUSY = "La fotocamera è già in uso."
MSG_CAMERA_LOST = "La fotocamera si è staccata."
MSG_NO_SCREEN = "Nessuno schermo da registrare."
MSG_SCREEN_LOST = "La registrazione dello schermo si è fermata."
VIDEO_CAMERA = "Fotocamera"
VIDEO_SCREEN = "Schermo"
SCREEN_ALL = "Tutto lo schermo"
SCREEN_FPS = 30
SCREEN_FPS_MAX = 60
MSG_SAVE_FAIL = "Registrazione non salvata: {err}"
MSG_SAVED = "Video salvato in {path}."
MSG_NO_AUDIO = "Il file è senza audio."
MSG_NO_PLAYER = "Non riesco ad aprire il riproduttore."
MSG_ASK_PLAY = (
    "Video salvato. "
    "Invio su Riproduci subito, o un clic, apre il file nel riproduttore. "
    "Invio su Dopo, o un clic, resta sul registratore. "
    "Invio su Chiudi, o un clic, chiude la domanda. "
    "Esc resta sul registratore. Il file resta salvato. "
    "Alt+P legge lo Stato. Due volte di seguito lo copia."
)
MSG_ASK_PLAY_FILE = (
    "Registrazione {name}. Video salvato in {path}. "
    "Invio su Riproduci subito, o un clic, apre il file nel riproduttore. "
    "Invio su Dopo, o un clic, resta sul registratore. "
    "Invio su Chiudi, o un clic, chiude questa domanda. "
    "Esc chiude questa domanda. Il file resta salvato. "
    "Le altre domande, se ci sono, restano aperte. "
    "Alt+P legge lo Stato. Due volte di seguito lo copia."
)
MSG_MARK = rec.MSG_MARK
MSG_MARK_START = rec.MSG_MARK_START
MSG_MARK_IDLE = rec.MSG_MARK_IDLE
MSG_EMPTY_MARKS = rec.MSG_EMPTY_MARKS
MSG_ASK_CLOSE = (
    "Chiudere il registratore video. La registrazione non è ancora salvata. "
    "Salva e chiudi la scrive. Non salvare chiude e la lascia nella cartella temporanea. "
    "Annulla: si resta."
)
MSG_ASK_CONTINUE = (
    "Chiudere il registratore video. La registrazione programmata è già partita. "
    "Continua: resta in corso. "
    "Non continuare: ferma e poi chiede se salvare quello che c'è. "
    "Esc, oppure Invio su Continua, o un clic, lascia continuare."
)
MSG_SCHEDULE_CONTINUES = rec.MSG_SCHEDULE_CONTINUES
MSG_STATUS_COPIED = rec.MSG_STATUS_COPIED
MSG_FOLDER = rec.MSG_FOLDER
MSG_NAME_LONG = rec.MSG_NAME_LONG
MSG_NEED_DURATION = rec.MSG_NEED_DURATION
MSG_SCHEDULED_BUSY = rec.MSG_SCHEDULED_BUSY
MSG_SCHEDULE_NONE = rec.MSG_SCHEDULE_NONE
MSG_SCHEDULE_CANCEL = rec.MSG_SCHEDULE_CANCEL
MSG_SCHEDULE_WAIT = rec.MSG_SCHEDULE_WAIT
MSG_SCHEDULE_START = "Parte la registrazione video programmata."
MSG_SCHEDULE_DONE = rec.MSG_SCHEDULE_DONE
MSG_SCHEDULE_RESULT = (
    "Registrazione video programmata completata. "
    "Durata {duration}. "
    "Video salvato in {path}."
)
MSG_SCHEDULE_ARCHIVE = rec.MSG_SCHEDULE_ARCHIVE
MSG_STOPPED_AUTO = "Fermo. Salvo la registrazione."
MSG_SCHEDULE_EARLY = rec.MSG_SCHEDULE_EARLY
MSG_SCHEDULE_MISSED = rec.MSG_SCHEDULE_MISSED
MSG_SCHEDULE_LATE = "Partenza in ritardo. Registro per {duration} da adesso."
MSG_SCHEDULE_SKIP_BUSY = rec.MSG_SCHEDULE_SKIP_BUSY
MSG_EMPTY_SCHEDULES = "Nessuna registrazione video programmata."
MSG_BAD_DATE = rec.MSG_BAD_DATE
MSG_PAST_WHEN = rec.MSG_PAST_WHEN
MSG_NEED_SCHEDULE = rec.MSG_NEED_SCHEDULE
MSG_NEED_EDIT = rec.MSG_NEED_EDIT
MSG_EDIT = rec.MSG_EDIT
MSG_EDITED = rec.MSG_EDITED
MSG_DROPPED = rec.MSG_DROPPED
MSG_DROPPED_LEFT = rec.MSG_DROPPED_LEFT
MSG_ADDED = rec.MSG_ADDED
MSG_START_GROUP = rec.MSG_START_GROUP
MSG_END_GROUP = rec.MSG_END_GROUP
MSG_DATE_GROUP = rec.MSG_DATE_GROUP
MSG_SCHEDULE_TITLE = rec.MSG_SCHEDULE_TITLE
MSG_SCHEDULE_INTRO = rec.MSG_SCHEDULE_INTRO
MSG_END_PREVIEW = rec.MSG_END_PREVIEW
MSG_DUR_PREVIEW = rec.MSG_DUR_PREVIEW
MSG_OVERNIGHT = rec.MSG_OVERNIGHT
MSG_DISK_LOW = rec.MSG_DISK_LOW
MSG_SAVING = rec.MSG_SAVING
MSG_MODE = "{name}. {width} per {height}, {fps} fotogrammi."
MSG_MODE_PLAIN = "{name}."
MSG_FRAME_WAIT = "Ancora niente da dire. Un attimo."
MSG_FRAME_OFF = "Guida inquadratura spenta."
MSG_FRAME_ON = "Guida inquadratura accesa."
MSG_FRAME_SCREEN = "La guida inquadratura è per la fotocamera."
MSG_FRAME_NO_CAMERA = "Nessuna fotocamera. Collega la webcam e riapri."
_PREVIEW_W = 320
_PREVIEW_H = 240

INSTRUCTION = (
    "Tab scorre i campi, dall'alto in basso. Shift+Tab torna indietro. Esc chiude.\n"
    "Ctrl+T dice «Il registratore video è già aperto.» Non se ne apre un secondo.\n"
    "La finestra resta aperta, come il registratore audio. "
    "La finestra principale resta utilizzabile. "
    "Invio sulla voce Registratore video un'altra volta, o un clic, riporta qui.\n"
    "Video da: Fotocamera, oppure Schermo. "
    "Fotocamera: l'elenco delle webcam. "
    "RTAD prende la misura più alta che quella fotocamera consegna, "
    "con i fotogrammi di quella misura. "
    "Schermo: Tutto lo schermo, alla misura nativa, con i fotogrammi dello schermo, fino a 60. "
    "Se lo schermo va più veloce, 60. "
    "Se ci sono più schermi, l'elenco ha anche Schermo 1, Schermo 2, e così via. "
    "Il puntatore del mouse entra nel video. "
    "RTAD legge la fotocamera, lo schermo e la scheda video di questo PC. "
    "Se c'è una scheda NVIDIA, Intel o AMD che ffmpeg sa usare, la usa. Altrimenti il processore. "
    "Alt+K resta la cattura di un'immagine dello schermo. "
    "A schermo e nel nome: il posto, per esempio 2 di 5.\n"
    "Da dove: Microfono, oppure Ciò che senti, come il registratore audio. "
    "Ciò che senti prende l'audio del dispositivo scelto, stereo, prima del volume di ascolto. "
    "Il microfono, gli altoparlanti o le cuffie si scelgono nell'elenco Dispositivo.\n"
    "Formato: MP4 è già scelto. Freccia su e freccia giù scelgono anche MKV. "
    "Serve ffmpeg. Il video è H.264, qualità alta. L'audio è AAC stereo a 48 kHz.\n"
    "Nome del file: va prima della data, giorno, mese, anno e ora. "
    "Il nome intero resta entro i 255 di Windows. Se resta vuoto, il file si chiama Registrazione video. "
    "Vale per la registrazione a mano. "
    "Le registrazioni programmate si chiamano Prima Programmazione, Seconda Programmazione, e così via, nell'ordine in cui si salvano. "
    "Poi la data e l'ora, come le altre. Il conto riparte ogni giorno.\n"
    "Cartella: l'ultima usata dal registratore video. Invio su Sfoglia, o un clic, ne sceglie un'altra. "
    "Questa cartella non cambia quella del registratore audio, dei video, degli audio o delle immagini.\n"
    "Dopo Sfoglia: Registrazione programmata. "
    "Data, ora di inizio e ora di fine. Poi il riepilogo, Ogni giorno e Programma.\n"
    "Alt+O, oppure Invio sul pulsante Registra, o un clic, inizia. "
    "Video e audio partono insieme. "
    "In registrazione il pulsante Pausa è già pronto, in cima. "
    "Spazio, Alt+U, oppure Invio su Pausa, o un clic, mette in pausa. "
    "Un Tab porta a Ferma. "
    "In pausa il pulsante è Riprendi. Spazio, Alt+D, oppure Invio su Riprendi, o un clic, riparte da lì. "
    "In pausa, Video da, Fotocamera o Schermo, Da dove e Dispositivo restano disponibili. "
    "Mentre registri, senza pausa, restano fermi. "
    "Pausa non apre il salvataggio. "
    "Invio su Ferma, un doppio clic, Alt+E, oppure Spazio su Ferma, ferma del tutto e apre la finestra per salvare. "
    "Si apre la finestra Salva di RTAD. Il fuoco è già su Nome file, e il nome proposto è selezionato. "
    "Si scrive il nome. Tab e Maiusc+Tab passano da un campo all'altro. "
    "Invio sul pulsante Salva, o un clic, scrive il file. "
    "Esc, oppure Invio sul pulsante Annulla, o un clic, lascia la registrazione da salvare. "
    "Alt+Tab non serve. Chi vede: un clic su Nome file, si scrive il nome, un clic su Salva.\n"
    "Mentre registri, le altre finestre di RTAD restano utilizzabili. "
    "Dopo il salvataggio il registratore resta aperto e i pulsanti restano. "
    "Il riproduttore può restare aperto. "
    "Se la finestra è ridotta a icona, Alt+Tab, oppure Invio sull'icona Registratore video, o un clic, la riporta. "
    "Invio su Registra, o un clic, inizia un'altra registrazione.\n"
    "La lettera S, oppure un clic sullo Stato, dice il tempo registrato. "
    "Due volte di seguito lo copia.\n"
    "Invio sul pulsante Metti segnalibro, o un clic, salva il punto in cui sei. "
    "Pausa e Ferma non lo creano da soli. Il pulsante non ha una lettera Alt. "
    "Dopo il salvataggio i segnalibri restano nel riproduttore.\n"
    "Alt+X, oppure Invio su Salva, o un clic, scrive il file. "
    "A schermo, subito: «Video salvato in …», con tutto il percorso. "
    "Nella Standalone la voce parte dopo quattro decimi di secondo. "
    "Se quel nome c'è già, la finestra propone nome (1). "
    "Al salvataggio il livello dell'audio sale verso -1 dB, senza arrivare al taglio. "
    "Poi chiede se riprodurre subito. "
    "Invio su Riproduci subito, o un clic, apre il file nel riproduttore. "
    "Invio su Dopo, o un clic, resta sul registratore. "
    "Invio su Chiudi, o un clic, chiude la domanda. "
    "Esc resta sul registratore. Nella domanda Alt+P legge lo Stato. Due volte di seguito lo copia. "
    "Il file resta salvato e in elenco: "
    "il tasto applicazioni o il tasto destro, il trascinamento e Control+Alt+V "
    "hanno le voci di un video.\n"
    "Alt+P legge lo Stato. Due volte di seguito lo copia. "
    "Un clic sullo Stato fa la stessa cosa. In questa finestra Alt+P non è Pausa.\n"
    "Invio sul pulsante Chiudi, o un clic, chiude. "
    "Se la registrazione non è in un file, chiede: Salva e chiudi, Non salvare, oppure Annulla. "
    "Non salvare chiude e lascia la copia nella cartella temporanea.\n"
    "Registrazione programmata: data, ora di inizio e ora di fine, in ore, minuti e secondi. "
    "La durata la calcola RTAD. Il riepilogo dice ciò che è già avvenuto, quella in corso e ciò che è ancora in attesa. "
    "Se c'è già qualcosa in elenco, dopo dice solo: Per aggiungerne un'altra. Completa data, ora di inizio e ora di fine. "
    "Se l'elenco è vuoto, dice inizio, fine, durata, video da, fotocamera o schermo, da dove, dispositivo, formato e cartella di quella che stai preparando. "
    "Se l'ora di fine è prima dell'inizio, o è la stessa, la fine è il giorno dopo. "
    "Quando Tab arriva su Data, Ora di inizio o Ora di fine, lo Stato dice il gruppo. "
    "Tab sul Riepilogo lo legge. "
    "Video da, Fotocamera o Schermo, Da dove, formato, nome e cartella sono quelli di questa finestra. "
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
    "All'ora detta parte da sola. All'ora di fine ferma e salva, senza la finestra Salva. "
    "A schermo e a voce: «Video salvato in …», con tutto il percorso. "
    "Nella Standalone la voce parte dopo quattro decimi di secondo. "
    "Se quel nome c'è già, il file prende nome (1). "
    "Poi chiede se riprodurre subito. "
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
    "L'ora di fine è l'orologio, anche se metti in pausa. "
    "Mentre aspetta e mentre registra, il PC non va in sospensione e lo schermo resta acceso.\n"
    "Non c'è un timer che ferma una registrazione a mano. "
    "L'audio temporaneo, a 48 kHz stereo, può andare oltre le 6 ore: "
    "quando un WAV è pieno se ne apre un altro, e al salvataggio diventano un file solo. "
    "Il video temporaneo non ha quel tetto delle 6 ore. "
    "Il tetto vero è lo spazio sul disco. "
    "Il salvataggio lungo ha il tempo che serve, più dei 10 minuti di prima.\n"
    "Il registratore audio resta. La fotocamera della 2.0.11 resta quella che dice l'inquadratura. "
    "Nel Registratore video, Spazio sulla casella Guida inquadratura, o un clic, la accende o la spegne. "
    "Invio sul pulsante Com'è ora, o un clic, dice l'inquadratura. A schermo e a voce. "
    "La voce non entra nel file. "
    "In questa finestra Alt+O registra. Com'è ora non ha una lettera Alt. "
    "Nella Fotocamera Alt+O resta Com'è ora. "
    "Con Video da Schermo la guida dice che l'inquadratura è per la fotocamera. "
    "Video da Schermo registra lo schermo, con l'audio, in questa stessa finestra."
)

SOURCE_MIC = rec.SOURCE_MIC
SOURCE_OUT = rec.SOURCE_OUT
DEFAULT_DEVICE = rec.DEFAULT_DEVICE
FORMATS = (
    ("MP4", ".mp4"),
    ("MKV", ".mkv"),
)
_FILENAME_MAX = 255
_CREATE_NO_WINDOW = 0x08000000
_OPEN_DIALOGS = []
_DISK_MARGIN = 128 * 1024 * 1024
_CAMERA_LOCK = threading.Lock()
_CAMERA_FREE_AT = 0.0
_CAMERA_GAP = 1.0
_ENCODER_LOCK = threading.Lock()
_ENCODER_INFO = None
_MODE_RE = re.compile(
    r"(?:vcodec|pixel_format)=(\S+)\s+min s=(\d+)x(\d+) fps=([\d.]+)\s+"
    r"max s=(\d+)x(\d+) fps=([\d.]+)",
    re.I,
)
_PLAY_ASK = {"frames": []}
_WATCH = {
    "on": False,
    "later": None,
    "speaker": None,
    "config_dir": "",
    "on_saved": None,
    "open_player": None,
    "delay_save_voice": False,
}


def ffmpeg_exe() -> str:
    try:
        import rtad_ripresa

        found = rtad_ripresa.ffmpeg_exe()
        if found:
            return found
    except Exception:
        pass
    return rec._ffmpeg_exe()


def list_cameras() -> list:
    try:
        import rtad_ripresa

        videos, _audios = rtad_ripresa.list_dshow_devices()
        return list(videos or [])
    except Exception:
        return []


def _even(value: int) -> int:
    number = int(value or 0)
    if number < 2:
        return 2
    return number - (number % 2)


def capped_fps(hz) -> int:
    """Fotogrammi dello schermo. Sopra i 60, 60."""
    try:
        value = int(round(float(hz or 0)))
    except Exception:
        value = 0
    if value <= 0:
        return SCREEN_FPS
    if value > SCREEN_FPS_MAX:
        return SCREEN_FPS_MAX
    return value


def _display_modes() -> list:
    """Ogni schermo acceso: posizione, misura, hertz."""
    found = []
    if os.name != "nt":
        return found
    try:
        user32 = ctypes.windll.user32

        class DISPLAY_DEVICE(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("DeviceName", ctypes.c_wchar * 32),
                ("DeviceString", ctypes.c_wchar * 128),
                ("StateFlags", ctypes.c_ulong),
                ("DeviceID", ctypes.c_wchar * 128),
                ("DeviceKey", ctypes.c_wchar * 128),
            ]

        class DEVMODE(ctypes.Structure):
            _fields_ = [
                ("dmDeviceName", ctypes.c_wchar * 32),
                ("dmSpecVersion", ctypes.c_ushort),
                ("dmDriverVersion", ctypes.c_ushort),
                ("dmSize", ctypes.c_ushort),
                ("dmDriverExtra", ctypes.c_ushort),
                ("dmFields", ctypes.c_ulong),
                ("dmPositionX", ctypes.c_long),
                ("dmPositionY", ctypes.c_long),
                ("dmDisplayOrientation", ctypes.c_ulong),
                ("dmDisplayFixedOutput", ctypes.c_ulong),
                ("dmColor", ctypes.c_short),
                ("dmDuplex", ctypes.c_short),
                ("dmYResolution", ctypes.c_short),
                ("dmTTOption", ctypes.c_short),
                ("dmCollate", ctypes.c_short),
                ("dmFormName", ctypes.c_wchar * 32),
                ("dmLogPixels", ctypes.c_ushort),
                ("dmBitsPerPel", ctypes.c_ulong),
                ("dmPelsWidth", ctypes.c_ulong),
                ("dmPelsHeight", ctypes.c_ulong),
                ("dmDisplayFlags", ctypes.c_ulong),
                ("dmDisplayFrequency", ctypes.c_ulong),
                ("dmICMMethod", ctypes.c_ulong),
                ("dmICMIntent", ctypes.c_ulong),
                ("dmMediaType", ctypes.c_ulong),
                ("dmDitherType", ctypes.c_ulong),
                ("dmReserved1", ctypes.c_ulong),
                ("dmReserved2", ctypes.c_ulong),
                ("dmPanningWidth", ctypes.c_ulong),
                ("dmPanningHeight", ctypes.c_ulong),
            ]

        index = 0
        while True:
            device = DISPLAY_DEVICE()
            device.cb = ctypes.sizeof(DISPLAY_DEVICE)
            if not user32.EnumDisplayDevicesW(None, index, ctypes.byref(device), 0):
                break
            index += 1
            if not (int(device.StateFlags) & 1):
                continue
            mode = DEVMODE()
            mode.dmSize = ctypes.sizeof(DEVMODE)
            if not user32.EnumDisplaySettingsW(device.DeviceName, -1, ctypes.byref(mode)):
                continue
            found.append({
                "x": int(mode.dmPositionX),
                "y": int(mode.dmPositionY),
                "width": int(mode.dmPelsWidth or 0),
                "height": int(mode.dmPelsHeight or 0),
                "hz": int(mode.dmDisplayFrequency or 0),
            })
    except Exception:
        return found
    return found


def _hz_for_rect(x, y, width, height, displays) -> int:
    for item in displays or []:
        if (
            int(item.get("x") or 0) == int(x)
            and int(item.get("y") or 0) == int(y)
            and int(item.get("width") or 0) == int(width)
            and int(item.get("height") or 0) == int(height)
        ):
            return int(item.get("hz") or 0)
    if displays:
        return max(int(item.get("hz") or 0) for item in displays)
    return 0


def list_screens() -> list:
    """Schermi da registrare: Tutto lo schermo, e ogni schermo se ce n'è più di uno."""
    items = []
    if os.name != "nt":
        return [{"name": SCREEN_ALL, "x": 0, "y": 0, "width": 1920, "height": 1080, "hz": 30}]
    displays = _display_modes()
    try:
        user32 = ctypes.windll.user32
        vx = int(user32.GetSystemMetrics(76) or 0)
        vy = int(user32.GetSystemMetrics(77) or 0)
        vw = int(user32.GetSystemMetrics(78) or user32.GetSystemMetrics(0) or 0)
        vh = int(user32.GetSystemMetrics(79) or user32.GetSystemMetrics(1) or 0)
        hz_all = max((int(item.get("hz") or 0) for item in displays), default=0)
        items.append({
            "name": SCREEN_ALL,
            "x": vx,
            "y": vy,
            "width": _even(vw),
            "height": _even(vh),
            "hz": hz_all,
        })
        monitors = []

        class RECT(ctypes.Structure):
            _fields_ = [
                ("left", ctypes.c_long),
                ("top", ctypes.c_long),
                ("right", ctypes.c_long),
                ("bottom", ctypes.c_long),
            ]

        def _on_monitor(_hmon, _hdc, rect, _lparam):
            box = rect.contents
            monitors.append((
                int(box.left),
                int(box.top),
                int(box.right - box.left),
                int(box.bottom - box.top),
            ))
            return 1

        proc = ctypes.WINFUNCTYPE(
            ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.POINTER(RECT), ctypes.c_void_p,
        )(_on_monitor)
        user32.EnumDisplayMonitors(0, 0, proc, 0)
        if len(monitors) > 1:
            for index, (x, y, width, height) in enumerate(monitors, 1):
                items.append({
                    "name": f"Schermo {index}",
                    "x": x,
                    "y": y,
                    "width": _even(width),
                    "height": _even(height),
                    "hz": _hz_for_rect(x, y, width, height, displays),
                })
    except Exception:
        if not items:
            items.append({
                "name": SCREEN_ALL, "x": 0, "y": 0, "width": 1920, "height": 1080, "hz": 30,
            })
    return items


def screen_names() -> list:
    return [item.get("name") or SCREEN_ALL for item in list_screens()]


def screen_mode(name: str) -> dict:
    wanted = name or SCREEN_ALL
    found = None
    for item in list_screens():
        if item.get("name") == wanted:
            found = item
            break
    if found is None:
        screens = list_screens()
        found = screens[0] if screens else {
            "name": SCREEN_ALL, "x": 0, "y": 0, "width": 1920, "height": 1080, "hz": 30,
        }
    return {
        "width": _even(found.get("width") or 0),
        "height": _even(found.get("height") or 0),
        "fps": capped_fps(found.get("hz") or found.get("fps") or SCREEN_FPS),
        "x": int(found.get("x") or 0),
        "y": int(found.get("y") or 0),
        "codec": "h264",
        "hz": int(found.get("hz") or 0),
    }


def list_gpus() -> list:
    """Nomi delle schede video di questo PC."""
    names = []
    if os.name != "nt":
        return names
    try:
        import winreg

        root = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}",
        )
        index = 0
        while True:
            try:
                sub = winreg.EnumKey(root, index)
            except OSError:
                break
            index += 1
            if not str(sub).isdigit():
                continue
            try:
                key = winreg.OpenKey(root, sub)
                name, _unused = winreg.QueryValueEx(key, "DriverDesc")
            except OSError:
                continue
            text = str(name or "").strip()
            if text and text not in names:
                names.append(text)
    except Exception:
        pass
    return names


def _encoder_works(ff: str, codec: str) -> bool:
    if not ff or not codec:
        return False
    dest = os.path.join(rec.temp_record_folder(), "rtad-encoder-prova.mp4")
    args = [
        ff, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "color=c=black:s=640x360:d=0.2",
        "-c:v", codec, "-pix_fmt", "yuv420p", dest,
    ]
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            timeout=12,
            creationflags=_CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except Exception:
        return False
    ok = proc.returncode == 0 and os.path.isfile(dest) and os.path.getsize(dest) > 200
    try:
        if os.path.isfile(dest):
            os.remove(dest)
    except OSError:
        pass
    return ok


def pick_encoder() -> dict:
    """Sceglie la scheda video se ffmpeg la sa usare. Altrimenti il processore."""
    global _ENCODER_INFO
    with _ENCODER_LOCK:
        if _ENCODER_INFO is not None:
            return dict(_ENCODER_INFO)
        ff = ffmpeg_exe()
        gpus = list_gpus()
        gpu_text = ", ".join(gpus)
        chosen = {
            "codec": "libx264",
            "gpu": gpu_text,
            "who": "processore",
        }
        if ff:
            trials = (
                ("h264_nvenc", "NVIDIA"),
                ("h264_qsv", "Intel"),
                ("h264_amf", "AMD"),
            )
            for codec, family in trials:
                if _encoder_works(ff, codec):
                    match = next((name for name in gpus if family.lower() in name.lower()), "")
                    if family == "NVIDIA" and not match:
                        match = next((name for name in gpus if "geforce" in name.lower() or "rtx" in name.lower() or "gtx" in name.lower()), "")
                    chosen = {
                        "codec": codec,
                        "gpu": match or gpu_text,
                        "who": match or family,
                    }
                    break
        _ENCODER_INFO = dict(chosen)
        return dict(chosen)


def encoder_phrase() -> str:
    info = pick_encoder()
    codec = info.get("codec") or "libx264"
    who = info.get("who") or ""
    if codec == "libx264":
        if who and who != "processore":
            return f"Scheda video: {who}. Il video lo scrive il processore."
        return "Il video lo scrive il processore."
    return f"Scheda video: {who}."


def video_encode_args(live: bool = True, cpu: bool = False) -> list:
    """H.264 qualità alta. In presa più rapido; al salvataggio più pieno."""
    info = {"codec": "libx264"} if cpu else pick_encoder()
    codec = info.get("codec") or "libx264"
    if codec == "h264_nvenc":
        return [
            "-c:v", "h264_nvenc",
            "-preset", "p4" if live else "p6",
            "-tune", "hq",
            "-rc", "vbr",
            "-cq", "18" if live else "16",
            "-b:v", "0",
            "-profile:v", "high",
            "-pix_fmt", "yuv420p",
        ]
    if codec == "h264_qsv":
        return [
            "-c:v", "h264_qsv",
            "-preset", "faster" if live else "medium",
            "-global_quality", "18" if live else "16",
            "-profile:v", "high",
            "-pix_fmt", "yuv420p",
        ]
    if codec == "h264_amf":
        qp = "18" if live else "16"
        return [
            "-c:v", "h264_amf",
            "-quality", "balanced" if live else "quality",
            "-rc", "cqp",
            "-qp_i", qp,
            "-qp_p", qp,
            "-profile:v", "high",
            "-pix_fmt", "yuv420p",
        ]
    return [
        "-c:v", "libx264",
        "-preset", "veryfast" if live else "medium",
        "-crf", "16",
        "-pix_fmt", "yuv420p",
        "-profile:v", "high",
    ]


def parse_camera_modes(text: str) -> list:
    """Misure che la fotocamera consegna: larghezza, altezza, fotogrammi, codec."""
    found = []
    seen = set()
    for match in _MODE_RE.finditer(text or ""):
        codec = (match.group(1) or "").lower()
        width = int(match.group(5) or match.group(2) or 0)
        height = int(match.group(6) or match.group(3) or 0)
        try:
            fps = float(match.group(7) or match.group(4) or 0)
        except ValueError:
            fps = 0.0
        if width <= 0 or height <= 0 or fps <= 0:
            continue
        key = (width, height, round(fps, 2), codec)
        if key in seen:
            continue
        seen.add(key)
        found.append(
            {
                "width": width,
                "height": height,
                "fps": fps,
                "codec": codec,
            }
        )
    return found


def pick_best_mode(modes) -> dict:
    """La misura più alta. A parità, più fotogrammi. Sotto i 15 fotogrammi solo se non c'è altro."""
    rows = [item for item in (modes or []) if isinstance(item, dict)]
    if not rows:
        return {}
    usable = [item for item in rows if float(item.get("fps") or 0) >= 15]
    pool = usable or rows

    def score(item):
        width = int(item.get("width") or 0)
        height = int(item.get("height") or 0)
        fps = float(item.get("fps") or 0)
        codec = str(item.get("codec") or "")
        mjpeg = 1 if "mjpeg" in codec or "mjpg" in codec else 0
        return (width * height, fps, mjpeg)

    return max(pool, key=score)


def _mark_camera_free() -> None:
    global _CAMERA_FREE_AT
    _CAMERA_FREE_AT = time.time()


def _wait_camera_free() -> None:
    wait = _CAMERA_GAP - (time.time() - _CAMERA_FREE_AT)
    if wait > 0:
        time.sleep(wait)


def probe_camera_mode(camera: str) -> dict:
    ff = ffmpeg_exe()
    if not ff or not camera:
        return {}
    with _CAMERA_LOCK:
        _wait_camera_free()
        try:
            proc = subprocess.run(
                [
                    ff, "-hide_banner", "-list_options", "true",
                    "-f", "dshow", "-i", f"video={camera}",
                ],
                capture_output=True,
                timeout=15,
                creationflags=_CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
        except Exception:
            _mark_camera_free()
            return {}
        _mark_camera_free()
    text = (proc.stderr or b"").decode("utf-8", "replace")
    if not text.strip():
        text = (proc.stdout or b"").decode("utf-8", "replace")
    return pick_best_mode(parse_camera_modes(text))


def mode_phrase(camera: str, mode: dict) -> str:
    name = camera or "Fotocamera"
    if not mode:
        return MSG_MODE_PLAIN.format(name=name)
    fps = mode.get("fps") or 0
    fps_text = str(int(fps)) if float(fps) == int(fps) else f"{float(fps):.1f}"
    phrase = MSG_MODE.format(
        name=name,
        width=int(mode.get("width") or 0),
        height=int(mode.get("height") or 0),
        fps=fps_text,
    )
    extra = encoder_phrase()
    if extra:
        phrase = f"{phrase} {extra}"
    return phrase


def prefs_path() -> str:
    return os.path.join(os.path.dirname(rec.prefs_path()), "vrecord.json")


def load_prefs() -> dict:
    try:
        with open(prefs_path(), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    return data


def save_prefs(data: dict) -> None:
    try:
        with open(prefs_path(), "w", encoding="utf-8") as handle:
            json.dump(data or {}, handle, ensure_ascii=False, indent=2)
    except OSError:
        pass


def schedules_path() -> str:
    return os.path.join(os.path.dirname(prefs_path()), "vrecord_schedules.json")


def default_folder() -> str:
    return rec.default_folder()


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


def settle_schedules(items, now=None) -> list:
    return rec.settle_schedules(items, now)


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
    payload = {"items": [rec.schedule_to_store(item) for item in (items or [])]}
    try:
        with open(schedules_path(), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
    except OSError:
        pass
    _arm_watch()


def needs_awake() -> bool:
    if _living_dialog() is not None:
        dialog = _living_dialog()
        try:
            if dialog._recording or dialog._schedule_on or dialog._scheduled_take:
                return True
        except Exception:
            pass
    return bool(load_schedules())


def keep_awake(on: bool) -> None:
    if on:
        rec.keep_awake(True)
        return
    if needs_awake():
        rec.keep_awake(True)
        return
    try:
        if rec.load_schedules() or rec._living_dialog() is not None:
            rec.keep_awake(True)
            return
    except Exception:
        pass
    rec.keep_awake(False)


def schedule_count_path() -> str:
    return os.path.join(os.path.dirname(prefs_path()), "vrecord_schedule_count.json")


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
    raw = (title or "").strip() or "Registrazione video"
    return rec.file_name(raw, when, ext if (ext or "").startswith(".") else ".mp4")


def temp_video_path() -> str:
    stamp = datetime.now().strftime("%d-%m-%Y-%H%M%S")
    folder = rec.temp_record_folder()
    path = os.path.join(folder, f"RTAD-video-{stamp}.mkv")
    extra = 1
    while os.path.exists(path):
        extra += 1
        path = os.path.join(folder, f"RTAD-video-{stamp}-{extra}.mkv")
    return path


def estimate_record_bytes(seconds, mode=None) -> int:
    seconds = max(0.0, float(seconds or 0))
    audio = rec.estimate_record_bytes(seconds)
    width = int((mode or {}).get("width") or 1920)
    height = int((mode or {}).get("height") or 1080)
    fps = float((mode or {}).get("fps") or 30)
    video = int(seconds * max(1.0, width * height * fps / 12.0) / 8.0)
    return audio + video + _DISK_MARGIN


def _busy_text(blob: str) -> bool:
    lower = (blob or "").lower()
    marks = (
        "busy", "in use", "being used", "device is",
        "0x80070020", "0x8007001f", "could not renderstream",
    )
    return any(mark in lower for mark in marks)


def _mjpeg_mode(mode: dict) -> bool:
    codec = str((mode or {}).get("codec") or "")
    return "mjpeg" in codec or "mjpg" in codec


def media_seconds(path: str) -> float:
    ff = ffmpeg_exe()
    if not ff or not path or not os.path.isfile(path):
        return 0.0
    try:
        proc = subprocess.run(
            [ff, "-hide_banner", "-i", path],
            capture_output=True,
            timeout=20,
            creationflags=_CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except Exception:
        return 0.0
    text = (proc.stderr or b"").decode("utf-8", "replace")
    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", text)
    if not match:
        return 0.0
    return int(match.group(1)) * 3600 + int(match.group(2)) * 60 + float(match.group(3))


def _ffmpeg_info(path: str) -> str:
    ff = ffmpeg_exe()
    if not ff or not path or not os.path.isfile(path):
        return ""
    try:
        proc = subprocess.run(
            [ff, "-hide_banner", "-i", path],
            capture_output=True,
            timeout=20,
            creationflags=_CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except Exception:
        return ""
    return (proc.stderr or b"").decode("utf-8", "replace")


def video_codec_name(path: str) -> str:
    match = re.search(r"Video:\s*([A-Za-z0-9_]+)", _ffmpeg_info(path))
    return (match.group(1) if match else "").lower()


def video_shape(path: str) -> dict:
    """Codec, misura e fotogrammi di un pezzo video."""
    text = _ffmpeg_info(path)
    codec = ""
    match = re.search(r"Video:\s*([A-Za-z0-9_]+)", text)
    if match:
        codec = match.group(1).lower()
    width = height = 0
    size = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", text)
    if size:
        width = int(size.group(1))
        height = int(size.group(2))
    fps = 0.0
    rate = re.search(r"(\d+(?:\.\d+)?)\s*fps", text)
    if rate:
        try:
            fps = float(rate.group(1))
        except Exception:
            fps = 0.0
    return {
        "codec": codec,
        "width": width,
        "height": height,
        "fps": fps,
        "seconds": media_seconds(path),
    }


def frame_readable(path: str, sec: float) -> bool:
    """Un fotogramma a quel secondo si legge davvero."""
    ff = ffmpeg_exe()
    if not ff or not path or not os.path.isfile(path):
        return False
    try:
        at = max(0.0, float(sec or 0))
    except Exception:
        at = 0.0
    dest = path + ".fotogramma.jpg"
    try:
        proc = subprocess.run(
            [
                ff, "-hide_banner", "-loglevel", "error",
                "-ss", f"{at:.3f}", "-i", path,
                "-frames:v", "1", "-q:v", "5", dest,
            ],
            capture_output=True,
            timeout=30,
            creationflags=_CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        return (
            proc.returncode == 0
            and os.path.isfile(dest)
            and os.path.getsize(dest) > 100
        )
    except Exception:
        return False
    finally:
        try:
            os.remove(dest)
        except OSError:
            pass


def concat_holds(path: str, files) -> bool:
    """Il file unito ha fotogrammi leggibili per tutta la durata dei pezzi."""
    if not path or not os.path.isfile(path) or os.path.getsize(path) < 1000:
        return False
    parts = [item for item in (files or []) if item and os.path.isfile(item)]
    expect = sum(media_seconds(item) for item in parts)
    got = media_seconds(path)
    if expect > 0.4 and got < expect * 0.92:
        return False
    span = got if got > 0.2 else expect
    if span <= 0.2:
        return frame_readable(path, 0)
    checks = [0.0, span * 0.25, span * 0.5, span * 0.75, max(0.0, span - 0.15)]
    cursor = 0.0
    for item in parts:
        dur = media_seconds(item)
        if dur > 0.3:
            checks.append(cursor + min(0.2, dur / 3.0))
            checks.append(cursor + dur / 2.0)
            checks.append(cursor + max(0.0, dur - 0.2))
        cursor += dur
    seen = set()
    for at in checks:
        key = round(float(at), 2)
        if key in seen:
            continue
        seen.add(key)
        if not frame_readable(path, at):
            return False
    return True


def preview_pipe_args() -> list:
    return [
        "-map", "0:v", "-an",
        "-vf", f"scale={_PREVIEW_W}:{_PREVIEW_H},fps=6",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
    ]


def build_idle_preview_command(ff: str, camera: str) -> list:
    return [
        ff, "-hide_banner", "-loglevel", "error",
        "-f", "dshow", "-rtbufsize", "50M",
        "-i", f"video={camera}",
        "-vf", f"scale={_PREVIEW_W}:{_PREVIEW_H},fps=6",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
    ]


def framing_from_rgb(rgb: bytes) -> str:
    try:
        import rtad_ripresa

        info = rtad_ripresa.analyze_rgb(rgb, _PREVIEW_W, _PREVIEW_H)
        return rtad_ripresa.framing_phrase(info)
    except Exception:
        return MSG_FRAME_WAIT


def build_capture_command(ff: str, camera: str, dest: str, mode: dict, cpu: bool = False, preview: bool = False) -> list:
    """Copia il MJPEG della fotocamera. Se non c'è, H.264 in presa, qualità alta."""
    args = [
        ff, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "dshow",
        "-rtbufsize", "512M",
        "-thread_queue_size", "1024",
        "-use_wallclock_as_timestamps", "1",
    ]
    if mode:
        fps = mode.get("fps") or 30
        fps_text = str(int(fps)) if float(fps) == int(float(fps)) else str(fps)
        args += [
            "-video_size", f"{int(mode['width'])}x{int(mode['height'])}",
            "-framerate", fps_text,
        ]
        if _mjpeg_mode(mode):
            args += ["-vcodec", "mjpeg"]
    args += ["-i", f"video={camera}", "-an"]
    # Senza -t questa fotocamera si ferma dopo circa mezzo secondo.
    # Il tetto è lungo: Ferma e Pausa chiudono prima, con q.
    args += ["-t", "86400"]
    if _mjpeg_mode(mode):
        args += ["-c:v", "copy", dest]
    else:
        args += video_encode_args(live=True, cpu=cpu)
        args.append(dest)
    if preview:
        args += preview_pipe_args()
    return args


def build_screen_command(ff: str, dest: str, mode: dict, cpu: bool = False) -> list:
    """Registra lo schermo alla misura nativa, con i fotogrammi dello schermo, fino a 60."""
    width = _even((mode or {}).get("width") or 0)
    height = _even((mode or {}).get("height") or 0)
    fps = int((mode or {}).get("fps") or SCREEN_FPS)
    args = [
        ff, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "gdigrab",
        "-framerate", str(fps),
        "-draw_mouse", "1",
        "-offset_x", str(int((mode or {}).get("x") or 0)),
        "-offset_y", str(int((mode or {}).get("y") or 0)),
        "-video_size", f"{width}x{height}",
        "-i", "desktop",
        "-an",
    ]
    args += video_encode_args(live=True, cpu=cpu)
    args.append(dest)
    return args


def _concat_timeout(files) -> int:
    seconds = sum(media_seconds(item) for item in (files or []))
    return max(600, int(seconds * 4) + 600)


def _concat_copy(files, dest: str) -> bool:
    ff = ffmpeg_exe()
    if not ff:
        return False
    listing = dest + ".elenco.txt"
    flags = _CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        with open(listing, "w", encoding="utf-8") as handle:
            for item in files:
                safe = item.replace("\\", "/").replace("'", r"'\''")
                handle.write(f"file '{safe}'\n")
        proc = subprocess.run(
            [
                ff, "-y", "-hide_banner", "-loglevel", "error",
                "-f", "concat", "-safe", "0", "-i", listing,
                "-c", "copy", dest,
            ],
            capture_output=True,
            timeout=_concat_timeout(files),
            creationflags=flags,
        )
    except Exception:
        return False
    finally:
        try:
            os.remove(listing)
        except OSError:
            pass
    return proc.returncode == 0 and os.path.isfile(dest) and os.path.getsize(dest) > 0


def _concat_reencode(files, dest: str) -> bool:
    """Pezzi diversi, fotocamera e schermo: si riscrivono in un solo H.264."""
    ff = ffmpeg_exe()
    if not ff or not files:
        return False
    shapes = [video_shape(item) for item in files]
    width = _even(max(int(item.get("width") or 0) for item in shapes) or 1920)
    height = _even(max(int(item.get("height") or 0) for item in shapes) or 1080)
    fps = 30
    for item in shapes:
        try:
            fps = max(fps, int(round(float(item.get("fps") or 0))))
        except Exception:
            pass
    fps = capped_fps(fps)
    args = [ff, "-y", "-hide_banner", "-loglevel", "error"]
    for item in files:
        args += ["-i", item]
    filters = []
    labels = []
    for index in range(len(files)):
        filters.append(
            f"[{index}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p[v{index}]"
        )
        labels.append(f"[v{index}]")
    filters.append("".join(labels) + f"concat=n={len(files)}:v=1:a=0[vout]")
    args += [
        "-filter_complex", ";".join(filters),
        "-map", "[vout]",
        *video_encode_args(live=False),
        "-an", dest,
    ]
    flags = _CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            timeout=_concat_timeout(files),
            creationflags=flags,
        )
    except Exception:
        return False
    return proc.returncode == 0 and os.path.isfile(dest) and os.path.getsize(dest) > 0


def concat_videos(paths, dest: str) -> bool:
    files = [item for item in (paths or []) if item and os.path.isfile(item)]
    if not files:
        return False
    if len(files) == 1:
        if os.path.abspath(files[0]) != os.path.abspath(dest):
            rec.copy_file(files[0], dest)
        return os.path.isfile(dest) and os.path.getsize(dest) > 0
    shapes = [video_shape(item) for item in files]
    codecs = {str(item.get("codec") or "") for item in shapes}
    sizes = {(int(item.get("width") or 0), int(item.get("height") or 0)) for item in shapes}
    same = len(codecs) == 1 and "" not in codecs and len(sizes) == 1 and (0, 0) not in sizes
    if same and _concat_copy(files, dest) and concat_holds(dest, files):
        return True
    try:
        if os.path.isfile(dest):
            os.remove(dest)
    except OSError:
        pass
    if not _concat_reencode(files, dest):
        return False
    return concat_holds(dest, files)


def av_stretch(video_sec, audio_sec) -> float:
    """Se l'audio è più lungo, allunga il video fino all'audio."""
    try:
        video_sec = float(video_sec or 0)
        audio_sec = float(audio_sec or 0)
    except (TypeError, ValueError):
        return 1.0
    if video_sec > 0.2 and audio_sec > video_sec + 0.35:
        return audio_sec / video_sec
    return 1.0


def mux_save(video_path: str, wav_path: str, dest: str, ext: str) -> tuple:
    """ok, frase. Video H.264 qualità alta, audio AAC stereo."""
    ff = ffmpeg_exe()
    if not ff:
        return False, MSG_NEED_FFMPEG
    if not video_path or not os.path.isfile(video_path):
        return False, MSG_NEED_VIDEO
    ext = (ext or ".mp4").lower()
    args = [ff, "-y", "-hide_banner", "-loglevel", "error", "-i", video_path]
    has_audio = bool(wav_path and os.path.isfile(wav_path) and os.path.getsize(wav_path) > 44)
    if has_audio:
        gain = rec.peak_gain(wav_path)
        args += ["-i", wav_path, "-map", "0:v:0", "-map", "1:a:0"]
        if gain > 1.01:
            args += ["-af", f"volume={gain:.6f}"]
        args += ["-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2"]
    else:
        args += ["-map", "0:v:0", "-an"]
    codec = video_codec_name(video_path)
    stretch = 1.0
    if has_audio:
        video_sec = media_seconds(video_path)
        audio_sec = float((rec.wav_info(wav_path) or {}).get("seconds") or 0)
        stretch = av_stretch(video_sec, audio_sec)
    if stretch > 1.002:
        args += ["-vf", f"setpts=PTS*{stretch:.6f}"]
        args += video_encode_args(live=False)
        args += ["-color_range", "tv"]
    elif codec in ("h264", "avc1"):
        args += ["-c:v", "copy"]
    else:
        args += video_encode_args(live=False)
        args += ["-color_range", "tv"]
    if ext == ".mp4":
        args += ["-movflags", "+faststart"]
    args.append(dest)
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            timeout=max(600, rec.work_timeout(video_path, minimum=600)),
            creationflags=_CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except Exception as exc:
        return False, str(exc)
    if proc.returncode != 0 or not os.path.isfile(dest) or os.path.getsize(dest) < 1000:
        err = (proc.stderr or b"").decode("utf-8", "replace").strip()
        return False, err or "ffmpeg non ha scritto il file."
    return True, "" if has_audio else MSG_NO_AUDIO


def _read_preview_frames(proc, stop, on_blob) -> None:
    need = _PREVIEW_W * _PREVIEW_H * 3
    latest = {"blob": None}
    done = threading.Event()

    def analyze() -> None:
        while not done.is_set() or latest["blob"] is not None:
            blob = latest["blob"]
            latest["blob"] = None
            if not blob:
                time.sleep(0.02)
                continue
            try:
                on_blob(blob)
            except Exception:
                pass

    threading.Thread(target=analyze, name="rtad-vframe", daemon=True).start()
    try:
        while not stop.is_set():
            blob = b""
            while len(blob) < need and not stop.is_set():
                chunk = proc.stdout.read(need - len(blob)) if proc.stdout else b""
                if not chunk:
                    return
                blob += chunk
            if len(blob) == need:
                latest["blob"] = blob
    finally:
        done.set()


class FrameWatch:
    """Anteprima della fotocamera, senza scrivere un file."""

    def __init__(self, camera: str, on_phrase):
        self.camera = camera or ""
        self.on_phrase = on_phrase
        self.proc = None
        self._stop = threading.Event()
        self._thread = None
        self._held = False

    def start(self) -> None:
        self.stop()
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="rtad-vwatch", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        proc = self.proc
        self.proc = None
        if proc is not None:
            try:
                proc.kill()
            except Exception:
                pass
        thread = self._thread
        self._thread = None
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=3)
        self._release()

    def _release(self) -> None:
        if not self._held:
            return
        self._held = False
        _mark_camera_free()
        try:
            _CAMERA_LOCK.release()
        except Exception:
            pass

    def _run(self) -> None:
        ff = ffmpeg_exe()
        if not ff or not self.camera:
            return
        _CAMERA_LOCK.acquire()
        self._held = True
        try:
            if self._stop.is_set():
                return
            _wait_camera_free()
            if self._stop.is_set():
                return
            proc = subprocess.Popen(
                build_idle_preview_command(ff, self.camera),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                creationflags=_CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
        except Exception:
            self._release()
            return
        self.proc = proc
        self._release()

        def on_blob(blob: bytes) -> None:
            if self._stop.is_set():
                return
            phrase = framing_from_rgb(blob)
            if self.on_phrase:
                self.on_phrase(phrase)

        try:
            _read_preview_frames(proc, self._stop, on_blob)
        finally:
            if self.proc is proc:
                self.proc = None
            try:
                proc.kill()
            except Exception:
                pass
            self._release()


class VideoSession:
    """Cattura la webcam o lo schermo. Pausa chiude il pezzo video e ferma l'audio."""

    def __init__(self, camera: str, render: bool, ident: str, on_event, mode=None, video_from="camera", on_frame=None):
        self.camera = camera or ""
        self.video_from = "screen" if video_from == "screen" else "camera"
        self.render = bool(render)
        self.ident = ident or ""
        self.on_event = on_event
        self.on_frame = on_frame
        self.mode = dict(mode or {})
        self.video_paths = []
        self.audio = None
        self.proc = None
        self._lock = threading.Lock()
        self._started = 0.0
        self._paused_for = 0.0
        self._pause_at = 0.0
        self._running = False
        self._paused = False
        self._err = ""
        self._boot = None
        self._camera_held = False
        self._stderr_text = ""
        self._cpu_encode = False
        self._preview_stop = threading.Event()
        self._preview_thread = None

    def start(self) -> None:
        if self._boot is not None and self._boot.is_alive():
            return
        self._boot = threading.Thread(target=self._start_run, name="rtad-vrecord", daemon=True)
        self._boot.start()

    def _start_run(self) -> None:
        if self.video_from == "screen":
            self.mode = screen_mode(self.camera)
        elif not self.mode:
            self.mode = probe_camera_mode(self.camera)
        if not self._spawn_video():
            self._emit("error", message=self._err or self._busy_message())
            return
        self.audio = rec.RecordSession(self.render, self.ident, self._on_audio)
        self.audio.start()
        if not self._confirm_video():
            if (
                not self._cpu_encode
                and (pick_encoder().get("codec") or "libx264") != "libx264"
            ):
                self._cpu_encode = True
                if self._spawn_video() and self._confirm_video():
                    self._started = time.time()
                    self._running = True
                    self._paused = False
                    self._emit("started", mode=self.mode, camera=self.camera, video_from=self.video_from)
                    return
            try:
                self.audio.stop()
            except Exception:
                pass
            self.audio = None
            self._emit("error", message=self._err or self._busy_message())
            return
        self._started = time.time()
        self._running = True
        self._paused = False
        self._emit("started", mode=self.mode, camera=self.camera, video_from=self.video_from)

    def pause(self) -> None:
        if not self._running or self._paused:
            return
        self._paused = True
        self._pause_at = time.time()
        if self.audio is not None:
            self.audio.pause()
        self._close_video()

    def resume(self) -> None:
        if not self._running or not self._paused:
            return
        if self._pause_at:
            self._paused_for += time.time() - self._pause_at
        self._pause_at = 0.0
        if not self._open_video():
            self._emit("error", message=self._err or self._busy_message())
            return
        if self.audio is not None:
            self.audio.resume()
        self._paused = False

    def switch_audio(self, render: bool, ident: str) -> None:
        self.render = bool(render)
        self.ident = ident or ""
        if self.audio is not None:
            self.audio.switch_input(self.render, self.ident)

    def set_camera(self, camera: str, mode=None, video_from=None) -> None:
        self.camera = camera or ""
        if video_from is not None:
            self.video_from = "screen" if video_from == "screen" else "camera"
        if mode:
            self.mode = dict(mode)
        elif self.video_from == "screen":
            self.mode = screen_mode(self.camera)
        else:
            self.mode = probe_camera_mode(self.camera)

    def _busy_message(self) -> str:
        return MSG_SCREEN_LOST if self.video_from == "screen" else MSG_CAMERA_BUSY

    def stop(self) -> None:
        self._running = False
        self._paused = False
        self._close_video()
        self._release_camera()
        audio = self.audio
        self.audio = None
        if audio is not None:
            try:
                audio.stop()
            except Exception:
                pass
            self.audio = audio

    def seconds(self) -> float:
        if self.audio is not None:
            try:
                heard = float(self.audio.seconds() or 0)
                if heard > 0:
                    return heard
            except Exception:
                pass
        if not self._started:
            return 0.0
        now = time.time()
        extra = (now - self._pause_at) if self._paused and self._pause_at else 0.0
        return max(0.0, now - self._started - self._paused_for - extra)

    def snapshot(self):
        videos = [item for item in self.video_paths if item]
        wavs = []
        channels = 2
        rate = 48000
        frames = 0
        switches = []
        if self.audio is not None:
            _path, channels, rate, frames, wavs = self.audio.snapshot()
            switches = list(getattr(self.audio, "switch_frames", []) or [])
        return videos, wavs, channels, rate, frames, switches

    def _open_video(self) -> bool:
        if self._spawn_video() and self._confirm_video():
            return True
        if self._cpu_encode:
            return False
        if (pick_encoder().get("codec") or "libx264") == "libx264":
            return False
        self._cpu_encode = True
        if not self._spawn_video():
            return False
        return self._confirm_video()

    def _spawn_video(self) -> bool:
        ff = ffmpeg_exe()
        if not ff:
            self._err = MSG_NEED_FFMPEG
            return False
        dest = temp_video_path()
        if self.video_from == "screen":
            if not self.camera:
                self._err = MSG_NO_SCREEN
                return False
            if not self.mode:
                self.mode = screen_mode(self.camera)
            cmd = build_screen_command(ff, dest, self.mode, cpu=self._cpu_encode)
            try:
                proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    creationflags=_CREATE_NO_WINDOW if os.name == "nt" else 0,
                )
            except Exception:
                self._err = MSG_SCREEN_LOST
                return False
        else:
            if not self.camera:
                self._err = MSG_NO_CAMERA
                return False
            cmd = build_capture_command(
                ff, self.camera, dest, self.mode, cpu=self._cpu_encode, preview=True,
            )
            _CAMERA_LOCK.acquire()
            self._camera_held = True
            try:
                _wait_camera_free()
                proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    creationflags=_CREATE_NO_WINDOW if os.name == "nt" else 0,
                )
            except Exception:
                self._release_camera()
                self._err = MSG_CAMERA_BUSY
                return False
        self.proc = proc
        self.video_paths.append(dest)
        self._err = ""
        self._stderr_text = ""
        self._drain_stderr(proc)
        if self.video_from != "screen":
            self._start_preview(proc)
        return True

    def _start_preview(self, proc) -> None:
        self._preview_stop = threading.Event()
        stop = self._preview_stop

        def on_blob(blob: bytes) -> None:
            if stop.is_set():
                return
            phrase = framing_from_rgb(blob)
            if self.on_frame:
                try:
                    self.on_frame(phrase)
                except Exception:
                    pass

        self._preview_thread = threading.Thread(
            target=_read_preview_frames,
            args=(proc, stop, on_blob),
            name="rtad-vpreview",
            daemon=True,
        )
        self._preview_thread.start()

    def _drain_stderr(self, proc) -> None:
        def run():
            try:
                data = proc.stderr.read() if proc.stderr else b""
            except Exception:
                data = b""
            try:
                self._stderr_text = (data or b"").decode("utf-8", "replace")
            except Exception:
                self._stderr_text = ""

        threading.Thread(target=run, name="rtad-vstderr", daemon=True).start()

    def _release_camera(self) -> None:
        if not self._camera_held:
            return
        self._camera_held = False
        _mark_camera_free()
        try:
            _CAMERA_LOCK.release()
        except Exception:
            pass

    def _confirm_video(self) -> bool:
        proc = self.proc
        if proc is None:
            self._err = MSG_SCREEN_LOST if self.video_from == "screen" else MSG_CAMERA_LOST
            return False
        time.sleep(0.6)
        if proc.poll() is None:
            return True
        time.sleep(0.1)
        text = self._stderr_text or ""
        if self.video_from == "screen":
            self._err = text.strip() or MSG_SCREEN_LOST
        else:
            self._err = MSG_CAMERA_BUSY if _busy_text(text) else (text.strip() or MSG_CAMERA_LOST)
        path = self.video_paths[-1] if self.video_paths else ""
        if path:
            try:
                self.video_paths.remove(path)
            except ValueError:
                pass
        self._preview_stop.set()
        self.proc = None
        self._release_camera()
        return False

    def _close_video(self) -> None:
        proc = self.proc
        self.proc = None
        if proc is None:
            return
        try:
            if proc.stdin:
                proc.stdin.write(b"q")
                proc.stdin.flush()
        except Exception:
            pass
        thread = self._preview_thread
        try:
            proc.wait(timeout=8)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        self._preview_stop.set()
        if thread is not None and thread.is_alive():
            thread.join(timeout=2)
        self._preview_thread = None
        path = self.video_paths[-1] if self.video_paths else ""
        if path and (not os.path.isfile(path) or os.path.getsize(path) < 1000):
            try:
                self.video_paths.remove(path)
            except ValueError:
                pass
        self._release_camera()

    def _on_audio(self, payload) -> None:
        kind = (payload or {}).get("kind") or ""
        if kind == "error":
            self._emit("status", message=payload.get("message") or rec.MSG_NO_MIC, speak=True)
            return
        if kind == "status":
            self._emit("status", message=payload.get("message") or "", speak=bool(payload.get("speak")))

    def _emit(self, kind: str, **data) -> None:
        if not self.on_event:
            return
        payload = {"kind": kind}
        payload.update(data)
        try:
            self.on_event(payload)
        except Exception:
            pass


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
                if not hasattr(win, "_has_take") or not hasattr(win, "camera"):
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


def start_watch(
    speaker=None,
    config_dir="",
    on_saved=None,
    open_player=None,
    delay_save_voice=False,
) -> None:
    _WATCH["on"] = True
    _WATCH["speaker"] = speaker
    _WATCH["config_dir"] = config_dir or ""
    _WATCH["on_saved"] = on_saved
    _WATCH["open_player"] = open_player
    _WATCH["delay_save_voice"] = bool(delay_save_voice)
    if load_schedules():
        rec.claim_schedule_owner()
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
        until_open = wait - rec.SCHEDULE_PREOPEN_SEC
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
    if rec.schedule_preopen_due(start, now):
        if not rec.session_desktop_ready():
            _arm_watch()
            return
        if not rec.claim_schedule_owner():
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


def confirm_close_dialogs() -> bool:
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
        try:
            dialog._closing = True
            dialog.shutdown()
        except Exception:
            pass
        try:
            dialog.Destroy()
        except Exception:
            pass
        try:
            _OPEN_DIALOGS.remove(dialog)
        except ValueError:
            pass


def resume_pending(parent, speaker, config_dir="", on_saved=None, open_player=None, delay_save_voice=False):
    if not load_schedules():
        return None
    if not rec.session_desktop_ready():
        rec.call_when_session_ready(
            lambda: resume_pending(
                parent, speaker, config_dir, on_saved, open_player, delay_save_voice
            )
        )
        return None
    if not rec.claim_schedule_owner():
        if speaker:
            speaker(rec.MSG_SCHEDULE_OTHER)
        return None
    return open_dialog(
        parent, speaker, config_dir, on_saved, open_player, delay_save_voice
    )


def ask_play(speaker, on_choice=None, path="") -> None:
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
    title = "Registratore video"
    if name:
        title = f"{name} — Registratore video"
    frame = wx.Frame(None, title=title, size=(680, 300), style=wx.DEFAULT_FRAME_STYLE)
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
    btn_now = wx.Button(panel, label="Riproduci subito")
    btn_later = wx.Button(panel, label="Dopo")
    btn_close = wx.Button(panel, label="Chiudi")
    btn_now.SetName("Riproduci subito")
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
            try:
                wx.CallAfter(on_choice, value)
            except Exception:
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
    frame.Show()
    try:
        frame.Raise()
        btn_now.SetFocus()
    except Exception:
        pass


def schedule_summary(start, end, duration, overnight, camera, source, device, fmt, folder, daily, video_from="Fotocamera") -> str:
    if not isinstance(start, datetime) or not isinstance(end, datetime) or duration <= 0:
        return "Riepilogo. Completa data, ora di inizio e ora di fine."
    parts = [
        "Riepilogo.",
        f"Inizio {start.strftime('%d-%m-%Y %H:%M:%S')}.",
        f"Fine {end.strftime('%d-%m-%Y %H:%M:%S')}.",
        MSG_DUR_PREVIEW.format(duration=rec.format_clock(duration)),
    ]
    if overnight:
        parts.append(MSG_OVERNIGHT)
    parts.append(f"Video da: {video_from or VIDEO_CAMERA}.")
    if (video_from or VIDEO_CAMERA) == VIDEO_SCREEN:
        parts.append(f"Schermo: {camera or SCREEN_ALL}.")
    else:
        parts.append(f"Fotocamera: {camera or ''}.")
    parts.append(f"Da dove: {source or SOURCE_MIC}.")
    parts.append(f"Dispositivo: {device or DEFAULT_DEVICE}.")
    parts.append(f"Formato: {fmt or 'MP4'}.")
    parts.append(f"Cartella: {folder or ''}.")
    if daily:
        parts.append("Ogni giorno.")
    return " ".join(parts)


def open_dialog(
    parent,
    speaker,
    config_dir: str = "",
    on_saved=None,
    open_player=None,
    delay_save_voice: bool = False,
):
    speaker = speaker or (lambda _text: None)
    try:
        import wx
    except Exception as exc:
        speaker(f"Registratore video non disponibile: {exc}")
        return None
    if not ffmpeg_exe():
        speaker(MSG_NEED_FFMPEG)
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
            current._say("Il registratore video è già aperto.")
        except Exception:
            speaker("Il registratore video è già aperto.")
        return current
    dialog = _VideoDialog(
        parent, speaker, config_dir or "", on_saved, open_player, delay_save_voice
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


class _VideoDialog:
    def __new__(cls, parent, speaker, config_dir, on_saved, open_player, delay_save_voice):
        import wx

        class Dialog(wx.Frame):
            def __init__(self):
                super().__init__(
                    None,
                    title="Registratore video",
                    size=(920, 920),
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
                self._video_paths = []
                self._wav_paths = []
                self._frames = 0
                self._switch_frames = []
                self._channels = 2
                self._rate = 48000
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
                self.cameras = []
                self.screens = []
                self.mics = []
                self.outs = []
                self._mode = {}
                self._watch = None
                self._frame_phrase = MSG_FRAME_WAIT
                self._frame_spoken = ""
                self._frame_pend = ""
                self._frame_pend_n = 0
                self._now_pending = False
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
                frame_row = wx.BoxSizer(wx.HORIZONTAL)
                frame_caption = wx.StaticText(panel, label="Inquadratura")
                frame_caption.SetName("Inquadratura")
                frame_row.Add(frame_caption, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
                self.frame_label = wx.StaticText(panel, label=MSG_FRAME_WAIT)
                self.frame_label.SetName("Inquadratura")
                frame_row.Add(self.frame_label, 1, wx.EXPAND)
                root.Add(frame_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                guide_row = wx.BoxSizer(wx.HORIZONTAL)
                self.chk_guide = wx.CheckBox(panel, label="Guida inquadratura")
                self.chk_guide.SetName("Guida inquadratura")
                self.chk_guide.SetValue(True)
                self.btn_now = wx.Button(panel, label="Com'è ora")
                self.btn_now.SetName("Com'è ora")
                guide_row.Add(self.chk_guide, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)
                guide_row.Add(self.btn_now, 0, wx.ALIGN_CENTER_VERTICAL)
                root.Add(guide_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                grid = wx.FlexGridSizer(0, 4, 6, 8)
                grid.AddGrowableCol(1, 1)
                grid.AddGrowableCol(3, 1)
                self.video_from_caption = wx.StaticText(panel, label="Video da")
                self.video_from_caption.SetName("Video da")
                grid.Add(self.video_from_caption, 0, wx.ALIGN_CENTER_VERTICAL)
                self.video_from = wx.Choice(panel, choices=[VIDEO_CAMERA, VIDEO_SCREEN])
                self.video_from.SetName("Video da")
                self.video_from.Clear()
                self.video_from.AppendItems([
                    rec.choice_label(VIDEO_CAMERA, 0, 2),
                    rec.choice_label(VIDEO_SCREEN, 1, 2),
                ])
                self.video_from.SetSelection(0)
                grid.Add(self.video_from, 1, wx.EXPAND)
                self.camera_caption = wx.StaticText(panel, label="Fotocamera")
                self.camera_caption.SetName("Fotocamera")
                grid.Add(self.camera_caption, 0, wx.ALIGN_CENTER_VERTICAL)
                self.camera = wx.Choice(panel, choices=["Nessuna fotocamera"])
                self.camera.SetName("Fotocamera")
                grid.Add(self.camera, 1, wx.EXPAND)
                grid.Add(wx.StaticText(panel, label="Da dove"), 0, wx.ALIGN_CENTER_VERTICAL)
                self.source = wx.Choice(panel, choices=[SOURCE_MIC, SOURCE_OUT])
                self.source.SetName("Da dove")
                rec_paint = rec.choice_label
                self.source.Clear()
                self.source.AppendItems([rec_paint(SOURCE_MIC, 0, 2), rec_paint(SOURCE_OUT, 1, 2)])
                self.source.SetSelection(0)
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
                self.format.Clear()
                self.format.AppendItems(
                    [rec.choice_label(item[0], index, len(FORMATS)) for index, item in enumerate(FORMATS)]
                )
                self.format.SetSelection(0)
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
                threading.Thread(target=pick_encoder, name="rtad-vencoder", daemon=True).start()
                self.video_from.Bind(wx.EVT_CHOICE, self._on_video_from)
                self.video_from.Bind(wx.EVT_SET_FOCUS, self._on_video_from_focus)
                self.chk_guide.Bind(wx.EVT_CHECKBOX, self._on_guide)
                self.btn_now.Bind(wx.EVT_BUTTON, self._on_now)
                self.camera.Bind(wx.EVT_CHOICE, self._on_camera)
                self.camera.Bind(wx.EVT_SET_FOCUS, self._on_camera_focus)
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
                    self.date_d, self.date_m, self.date_y,
                    self.start_h, self.start_m, self.start_s,
                    self.end_h, self.end_m, self.end_s,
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
                wx.CallAfter(self._sync_watch_after_open)
                wx.CallAfter(self.video_from.SetFocus)

            def _hear(self) -> bool:
                return self.source.GetSelection() == 1

            def _screen(self) -> bool:
                return self.video_from.GetSelection() == 1

            def _video_from_name(self) -> str:
                return VIDEO_SCREEN if self._screen() else VIDEO_CAMERA

            def _ext(self) -> str:
                index = self.format.GetSelection()
                if 0 <= index < len(FORMATS):
                    return FORMATS[index][1]
                return ".mp4"

            def _camera_name(self) -> str:
                selection = self.camera.GetSelection()
                if 0 <= selection < len(self.cameras):
                    return self.cameras[selection]
                return self.cameras[0] if self.cameras else ""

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
                return rec.choice_clean(choice.GetStringSelection()) or fallback

            def _paint_choice_places(self, choice, names, selection=None) -> None:
                names = [rec.choice_clean(name) for name in names]
                if selection is None:
                    selection = choice.GetSelection()
                labels = [rec.choice_label(name, index, len(names)) for index, name in enumerate(names)]
                choice.Clear()
                if labels:
                    choice.AppendItems(labels)
                if names:
                    if selection is None or selection < 0 or selection >= len(names):
                        selection = 0
                    choice.SetSelection(selection)

            def _fill_cameras(self, probe=True) -> None:
                if self._screen():
                    self.screens = screen_names()
                    self.cameras = list(self.screens)
                    labels = self.cameras or [SCREEN_ALL]
                    wanted = self.prefs.get("screen") or SCREEN_ALL
                    selection = 0
                    if wanted and wanted in self.cameras:
                        selection = self.cameras.index(wanted)
                    self._paint_choice_places(self.camera, labels, selection)
                    self._paint_camera_place()
                    name = self._camera_name()
                    self._mode = screen_mode(name) if name else {}
                    return
                self.cameras = list_cameras()
                labels = self.cameras or ["Nessuna fotocamera"]
                wanted = self.prefs.get("camera") or ""
                selection = 0
                if wanted and wanted in self.cameras:
                    selection = self.cameras.index(wanted)
                self._paint_choice_places(self.camera, labels, selection)
                self._paint_camera_place()
                name = self._camera_name()
                self._mode = {}
                if probe:
                    self._probe_camera_later(name, speak=False)

            def _paint_video_from_place(self) -> None:
                place = rec.choice_place(self.video_from.GetSelection(), self.video_from.GetCount())
                caption = f"Video da. {place}." if place else "Video da"
                if self.video_from_caption.GetLabel() != caption:
                    self.video_from_caption.SetLabel(caption)
                    self.video_from_caption.SetName(caption)
                if self.video_from.GetName() != caption:
                    self.video_from.SetName(caption)

            def _paint_camera_place(self) -> None:
                place = rec.choice_place(self.camera.GetSelection(), self.camera.GetCount())
                kind = VIDEO_SCREEN if self._screen() else VIDEO_CAMERA
                caption = f"{kind}. {place}." if place else kind
                if self.camera_caption.GetLabel() != caption:
                    self.camera_caption.SetLabel(caption)
                    self.camera_caption.SetName(caption)
                if self.camera.GetName() != caption:
                    self.camera.SetName(caption)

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
                place = rec.choice_place(self.device.GetSelection(), self.device.GetCount())
                caption = f"Dispositivo. {place}." if place else "Dispositivo"
                if self.device_caption.GetLabel() != caption:
                    self.device_caption.SetLabel(caption)
                    self.device_caption.SetName(caption)
                if self.device.GetName() != caption:
                    self.device.SetName(caption)

            def _on_camera_focus(self, event) -> None:
                try:
                    event.Skip()
                except Exception:
                    pass
                self._paint_camera_place()
                phrase = mode_phrase(self._camera_name(), self._mode)
                place = rec.choice_place(self.camera.GetSelection(), self.camera.GetCount())
                if place:
                    phrase = f"{phrase} {place}."
                if self._recording and not self._paused:
                    return
                self.status.SetLabel(phrase)
                self._phrase = phrase
                if phrase != self._spoken:
                    self._spoken = phrase
                    self.speaker(phrase)

            def _on_device_focus(self, event) -> None:
                try:
                    event.Skip()
                except Exception:
                    pass
                self._paint_device_place()
                place = rec.choice_place(self.device.GetSelection(), self.device.GetCount())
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
                self.video_from.SetSelection(1 if self.prefs.get("video_from") == "screen" else 0)
                self._paint_video_from_place()
                wanted = str(self.prefs.get("format") or "MP4")
                index = 0
                for pos, item in enumerate(FORMATS):
                    if item[0] == wanted:
                        index = pos
                        break
                self.format.SetSelection(index)
                self.folder.SetValue(last_save_folder())
                guide = self.prefs.get("frame_guide")
                self.chk_guide.SetValue(True if guide is None else bool(guide))
                self._fill_cameras()
                self._fill_devices()

            def _remember(self, _event=None) -> None:
                saved = load_prefs()
                folder = ""
                try:
                    folder = self.folder.GetValue() or ""
                except Exception:
                    folder = ""
                if not folder or not os.path.isdir(folder):
                    folder = str(saved.get("folder") or self.prefs.get("folder") or "")
                self.prefs["source"] = "hear" if self._hear() else "mic"
                self.prefs["video_from"] = "screen" if self._screen() else "camera"
                self.prefs["frame_guide"] = bool(self.chk_guide.GetValue())
                self.prefs["name"] = self.name.GetValue()
                self.prefs["format"] = self._choice_text(self.format, "MP4")
                if self._screen():
                    self.prefs["screen"] = self._camera_name()
                else:
                    self.prefs["camera"] = self._camera_name()
                ident = self._device_id()
                if self._hear():
                    self.prefs["device_hear"] = ident
                else:
                    self.prefs["device_mic"] = ident
                if folder and os.path.isdir(folder):
                    self.prefs["folder"] = folder
                elif saved.get("folder"):
                    self.prefs["folder"] = saved.get("folder")
                save_prefs(self.prefs)
                self._refresh_end_preview()

            def _probe_camera_later(self, name: str, speak: bool = False) -> None:
                self._probe_token = int(getattr(self, "_probe_token", 0) or 0) + 1
                token = self._probe_token

                def work():
                    mode = probe_camera_mode(name) if name else {}
                    try:
                        wx.CallAfter(self._apply_camera_mode, token, name, mode, speak)
                    except Exception:
                        pass

                threading.Thread(target=work, name="rtad-vprobe", daemon=True).start()

            def _apply_camera_mode(self, token, name, mode, speak) -> None:
                if getattr(self, "_closing", False):
                    return
                if token != getattr(self, "_probe_token", 0):
                    return
                if name != self._camera_name():
                    return
                self._mode = dict(mode or {})
                if self.session is not None and self._paused:
                    try:
                        self.session.set_camera(
                            name, self._mode,
                            video_from="screen" if self._screen() else "camera",
                        )
                    except Exception:
                        pass
                if speak:
                    if self._paused:
                        self._say(MSG_PAUSE_CAMERA.format(name=name or "Fotocamera"))
                    else:
                        self._say(mode_phrase(name, self._mode))
                self._sync_watch()

            def _guide_on(self) -> bool:
                try:
                    return bool(self.chk_guide.GetValue())
                except Exception:
                    return False

            def _set_frame(self, phrase: str) -> None:
                phrase = phrase or MSG_FRAME_WAIT
                self._frame_phrase = phrase
                try:
                    if self.frame_label.GetLabel() != phrase:
                        self.frame_label.SetLabel(phrase)
                        self.frame_label.SetName("Inquadratura. " + phrase)
                except Exception:
                    pass

            def _say_frame(self, phrase: str) -> None:
                self._set_frame(phrase)
                if phrase and phrase != self._frame_spoken:
                    self._frame_spoken = phrase
                    try:
                        self.speaker(phrase)
                    except Exception:
                        pass

            def _on_frame_phrase(self, phrase: str) -> None:
                def apply():
                    if getattr(self, "_closing", False):
                        return
                    phrase_now = phrase or MSG_FRAME_WAIT
                    if phrase_now != self._frame_pend:
                        self._frame_pend = phrase_now
                        self._frame_pend_n = 1
                    else:
                        self._frame_pend_n += 1
                    ready = self._frame_pend_n >= 2 or self._now_pending
                    if not ready:
                        self._set_frame(phrase_now)
                        return
                    self._set_frame(phrase_now)
                    if self._now_pending:
                        self._now_pending = False
                        self._say_frame(phrase_now)
                        if not self._guide_on() and not (self._recording and not self._paused):
                            self._stop_watch()
                        return
                    if self._guide_on() and phrase_now != self._frame_spoken:
                        self._say_frame(phrase_now)

                try:
                    wx.CallAfter(apply)
                except Exception:
                    pass

            def _stop_watch(self) -> None:
                watch = getattr(self, "_watch", None)
                self._watch = None
                if watch is not None:
                    try:
                        watch.stop()
                    except Exception:
                        pass

            def _sync_watch_after_open(self) -> None:
                if self._screen() or not self._camera_name():
                    self._sync_watch()

            def _sync_watch(self) -> None:
                if getattr(self, "_closing", False):
                    self._stop_watch()
                    return
                if self._screen():
                    self._stop_watch()
                    self._set_frame(MSG_FRAME_SCREEN)
                    return
                if self._recording and not self._paused:
                    self._stop_watch()
                    return
                camera = self._camera_name()
                if not camera:
                    self._stop_watch()
                    self._set_frame(MSG_FRAME_NO_CAMERA)
                    return
                if not self._guide_on() and not self._now_pending:
                    self._stop_watch()
                    if not self._now_pending:
                        self._set_frame(MSG_FRAME_OFF)
                    return
                watch = self._watch
                if watch is not None and watch.camera == camera:
                    return
                self._stop_watch()
                self._set_frame(MSG_FRAME_WAIT)
                self._watch = FrameWatch(camera, self._on_frame_phrase)
                self._watch.start()

            def _on_guide(self, _event=None) -> None:
                self._remember()
                if self._screen():
                    self._say_frame(MSG_FRAME_SCREEN)
                    self._sync_watch()
                    return
                if self._guide_on():
                    self._frame_spoken = ""
                    self._say_frame(MSG_FRAME_ON)
                    self._sync_watch()
                    return
                self._say_frame(MSG_FRAME_OFF)
                if not (self._recording and not self._paused):
                    self._stop_watch()

            def _on_now(self, _event=None) -> None:
                if self._screen():
                    self._say_frame(MSG_FRAME_SCREEN)
                    return
                camera = self._camera_name()
                if not camera:
                    self._say_frame(MSG_FRAME_NO_CAMERA)
                    return
                phrase = self._frame_phrase
                live = bool(self._recording and not self._paused)
                watching = self._watch is not None
                if phrase and phrase not in (MSG_FRAME_WAIT, MSG_FRAME_OFF, MSG_FRAME_SCREEN, MSG_FRAME_NO_CAMERA) and (live or watching):
                    self._frame_spoken = ""
                    self._say_frame(phrase)
                    return
                self._now_pending = True
                self._frame_spoken = ""
                self._say_frame(MSG_FRAME_WAIT)
                if not live:
                    self._sync_watch()

            def _on_video_from_focus(self, event) -> None:
                try:
                    event.Skip()
                except Exception:
                    pass
                self._paint_video_from_place()
                place = rec.choice_place(self.video_from.GetSelection(), self.video_from.GetCount())
                item = self._video_from_name()
                phrase = f"Video da. {item}. {place}." if place else f"Video da. {item}."
                if self._recording and not self._paused:
                    return
                self.status.SetLabel(phrase)
                self._phrase = phrase
                if phrase != self._spoken:
                    self._spoken = phrase
                    self.speaker(phrase)

            def _on_video_from(self, _event) -> None:
                self._paint_video_from_place()
                self._fill_cameras()
                self._remember()
                name = self._camera_name()
                if self._paused:
                    self._say(MSG_PAUSE_CAMERA.format(name=name or self._video_from_name()))
                elif self._screen():
                    self._say(mode_phrase(name or SCREEN_ALL, self._mode))
                else:
                    self._say(mode_phrase(name, {}))
                    self._probe_camera_later(name, speak=True)
                if self._screen():
                    self._sync_watch()
                else:
                    self._stop_watch()

            def _on_camera(self, _event) -> None:
                self._paint_camera_place()
                name = self._camera_name()
                self._remember()
                if self._screen():
                    self._mode = screen_mode(name) if name else {}
                    if self.session is not None and self._paused:
                        try:
                            self.session.set_camera(name, self._mode, video_from="screen")
                        except Exception:
                            pass
                    if self._paused:
                        self._say(MSG_PAUSE_CAMERA.format(name=name or SCREEN_ALL))
                    else:
                        self._say(mode_phrase(name or SCREEN_ALL, self._mode))
                    self._sync_watch()
                    return
                self._mode = {}
                if self._paused:
                    self._say(MSG_PAUSE_CAMERA.format(name=name or "Fotocamera"))
                else:
                    self._say(mode_phrase(name, {}))
                self._probe_camera_later(name, speak=True)
                self._stop_watch()

            def _on_source(self, _event) -> None:
                self._fill_devices()
                self._remember()
                if self._recording and not self._paused:
                    return
                if self._paused:
                    self._say(
                        rec.MSG_PAUSE_SOURCE_OUT if self._hear() else rec.MSG_PAUSE_SOURCE_MIC
                    )
                    return
                place = rec.choice_place(self.source.GetSelection(), self.source.GetCount())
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
                    self._say(rec.MSG_PAUSE_DEVICE.format(name=name))
                    return
                place = rec.choice_place(self.device.GetSelection(), self.device.GetCount())
                phrase = f"Dispositivo. {name}. {place}." if place else f"Dispositivo. {name}."
                self._hold_result_phrase = False
                self._say(phrase)

            def _seconds(self) -> float:
                if self.session is not None:
                    return self.session.seconds()
                rate = int(self._rate or 48000) or 48000
                if self._frames:
                    return int(self._frames or 0) / float(rate)
                return 0.0

            def _has_take(self) -> bool:
                for path in list(self._video_paths or []):
                    try:
                        if path and os.path.isfile(path) and os.path.getsize(path) > 1000:
                            return True
                    except OSError:
                        continue
                return False

            def _take_session(self, session) -> None:
                videos, wavs, channels, rate, frames, switches = session.snapshot()
                self._video_paths = list(videos or [])
                self._wav_paths = list(wavs or [])
                self._channels = channels
                self._rate = rate
                self._frames = frames
                self._switch_frames = list(switches or [])

            def _temp_text(self) -> str:
                paths = [item for item in (self._video_paths or []) if item]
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

                thread = threading.Thread(target=work, name="rtad-vrecord-save", daemon=True)
                thread.start()
                while not done.wait(0.05):
                    try:
                        self._keep_usable()
                    except Exception:
                        pass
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
                    live = bool((self._recording and not self._paused) or self._schedule_on)
                    self.timer.Start(400 if live else 1200)
                except Exception:
                    pass

            def _modal_open(self) -> bool:
                if getattr(self, "_dialog_busy", False) or getattr(self, "_save_dialog_open", False):
                    return True
                try:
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

            def _take_save_focus(self) -> None:
                if getattr(self, "_closing", False) or self._modal_open():
                    return
                try:
                    self._keep_usable()
                    if self.IsIconized():
                        self.Iconize(False)
                    self.Show()
                    self.Raise()
                except Exception:
                    pass
                try:
                    import rtad_foreground

                    rtad_foreground._force_foreground(self)
                except Exception:
                    try:
                        hwnd = int(self.GetHandle() or 0)
                    except Exception:
                        hwnd = 0
                    if hwnd:
                        try:
                            ctypes.windll.user32.SetForegroundWindow(hwnd)
                        except Exception:
                            pass
                try:
                    self.btn_record.SetFocus()
                except Exception:
                    pass

            def _restore_record_focus(self, force=False) -> None:
                if getattr(self, "_record_restoring_focus", False) or getattr(self, "_closing", False):
                    return
                if self._modal_open():
                    return
                self._record_restoring_focus = True
                try:
                    self._keep_usable()
                    if not self.IsShown() or self.IsIconized():
                        return
                    if force:
                        try:
                            self.Raise()
                        except Exception:
                            pass
                    try:
                        active = wx.GetActiveWindow()
                    except Exception:
                        active = None
                    if not force and active is not None and active is not self:
                        return
                    focus = None
                    try:
                        focus = wx.Window.FindFocus()
                    except Exception:
                        focus = None
                    if not force and self._real_focus(focus):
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
                if (self._recording and not self._paused) or (self._schedule_on and not self._recording):
                    self._paint()

            def _buttons(self) -> None:
                live = self._recording
                paused = self._paused
                held = self._held
                waiting = bool(self._schedule_on and not live)
                self.btn_record.Enable(not live)
                self.btn_pause.Enable(live)
                self.btn_pause.SetLabel("Ripren&di" if paused else "Pa&usa")
                self.btn_stop.Enable(live or paused)
                self.btn_mark.Enable(live or paused or held)
                self.btn_save.Enable(held and not live)
                self.chk_guide.Enable(True)
                self.btn_now.Enable(True)
                self.btn_schedule.Enable(not live and not self._saving)
                self._paint_schedule_button()
                self.btn_drop.Enable(not live and bool(self._schedules) and not self._saving)
                self.btn_edit.Enable(not live and bool(self._schedules) and not self._saving)
                self.btn_unschedule.Enable((waiting or bool(self._schedules)) and not live)
                choosing = ((not live) or paused)
                self.video_from.Enable(choosing)
                self.camera.Enable(choosing)
                self.source.Enable(choosing)
                self.device.Enable(choosing)
                self.format.Enable(not live)
                self.btn_browse.Enable(not live)
                for spin in (
                    self.date_d, self.date_m, self.date_y,
                    self.start_h, self.start_m, self.start_s,
                    self.end_h, self.end_m, self.end_s,
                ):
                    spin.Enable(not live)
                self.daily.Enable(not live)
                self.schedules.Enable(not live)
                self.name.Enable(not live)
                self.folder.Enable(not live)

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

            def _disk_ok(self, seconds: float) -> bool:
                need = estimate_record_bytes(seconds, self._mode)
                folder = self.folder.GetValue() or last_save_folder()
                free_temp = rec.disk_free(rec.temp_record_folder())
                free_dest = rec.disk_free(folder)
                free = min(free_temp, free_dest) if free_dest else free_temp
                if free and free < need:
                    self._say(
                        MSG_DISK_LOW.format(
                            need=rec._human_bytes(need),
                            free=rec._human_bytes(free),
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
                start, kind = rec.schedule_when(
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
                        plan = rec.chosen_start(
                            self.date_y.GetValue(),
                            self.date_m.GetValue(),
                            self.date_d.GetValue(),
                            self.start_h.GetValue(),
                            self.start_m.GetValue(),
                            self.start_s.GetValue(),
                        )
                    else:
                        plan = None
                    end, duration, overnight = rec.schedule_end(
                        plan,
                        self.end_h.GetValue(),
                        self.end_m.GetValue(),
                        self.end_s.GetValue(),
                    )
                    start = plan
                form = schedule_summary(
                    start, end, duration, overnight,
                    self._camera_name(),
                    self._choice_text(self.source, SOURCE_MIC),
                    self._choice_text(self.device, DEFAULT_DEVICE),
                    self._choice_text(self.format, "MP4"),
                    self.folder.GetValue() or last_save_folder(),
                    daily,
                    self._video_from_name(),
                )
                done = self._result_summary if self._hold_summary else ""
                active = self._active_schedule if self._scheduled_take else None
                waiting = rec.pending_summary(self._schedules, done, active)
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
                        self.schedules.Append(rec.schedule_label(item))
                    self.schedules.SetSelection(0)
                self._refresh_end_preview()

            def _next_schedule(self):
                pending = [
                    item for item in self._schedules if isinstance(item.get("start"), datetime)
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
                if self._scheduled_take and self._schedule_started_at and self._schedule_seconds:
                    left = float(self._schedule_seconds) - (time.time() - self._schedule_started_at)
                    delay = max(200, int(max(0.0, left) * 1000) + 200)
                    try:
                        self._schedule_later = wx.CallLater(delay, self._tick_schedule)
                    except Exception:
                        self._schedule_later = None
                    return
                if self._scheduled_take:
                    try:
                        self._schedule_later = wx.CallLater(400, self._tick_schedule)
                    except Exception:
                        self._schedule_later = None
                    return
                if self._schedule_on and self._schedule_start:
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

            def _from_phrase(self) -> str:
                source = "Ciò che senti" if self._hear() else "Microfono"
                return f"Video da: {self._video_from_name()}. Da dove: {source}."

            def _live_record_phrase(self, phrase: str) -> str:
                text = f"{phrase} {rec.format_clock(self._seconds())}. {self._from_phrase()}"
                left = self._scheduled_left()
                if left is None:
                    return text
                return f"{text} Manca {rec.format_clock(left)} alla fine."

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
                        duration=rec.format_clock(self._schedule_seconds),
                        left=rec.format_clock(left),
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
                start, kind = rec.schedule_when(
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
                    plan = rec.chosen_start(
                        self.date_y.GetValue(),
                        self.date_m.GetValue(),
                        self.date_d.GetValue(),
                        self.start_h.GetValue(),
                        self.start_m.GetValue(),
                        self.start_s.GetValue(),
                    )
                end, duration, overnight = rec.schedule_end(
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
                    "camera": self._camera_name(),
                    "video_from": "screen" if self._screen() else "camera",
                    "source": "hear" if self._hear() else "mic",
                    "device": self._device_id(),
                    "format": self._choice_text(self.format, "MP4"),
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
                    self._say(MSG_EDITED.format(label=rec.schedule_label(item)))
                    self._arm_next_schedule(speak=False)
                    return
                self._editing_index = None
                self._schedules.append(item)
                self._refresh_schedules()
                self._persist_schedules()
                self._hold_result_phrase = True
                self._say(MSG_ADDED.format(label=rec.schedule_label(item)))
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
                self.video_from.SetSelection(1 if item.get("video_from") == "screen" else 0)
                self._paint_video_from_place()
                self._fill_cameras(probe=False)
                wanted_cam = item.get("camera") or ""
                if wanted_cam and wanted_cam in self.cameras:
                    self.camera.SetSelection(self.cameras.index(wanted_cam))
                    self._paint_camera_place()
                self._fill_when(item)
                self._fill_device(item)
                self._fill_format_name_folder(item)
                self._refresh_end_preview()
                self._say(MSG_EDIT.format(label=rec.schedule_label(item)))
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
                        recorded = self._seconds()
                        overtime = bool(
                            self._schedule_started_at
                            and self._schedule_seconds
                            and (time.time() - self._schedule_started_at) >= self._schedule_seconds
                        )
                        if recorded >= float(self._schedule_seconds or 0) - 0.15 or overtime:
                            self._finish_scheduled()
                        else:
                            self._arm_end_watch()
                    else:
                        self._arm_end_watch()
                    return
                if not self._schedule_on:
                    return
                now = datetime.now()
                if not self._recording and self._schedule_end and now >= self._schedule_end:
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
                if not rec.claim_schedule_owner():
                    self._say(rec.MSG_SCHEDULE_OTHER)
                    return
                item = self._active_schedule or {}
                self.video_from.SetSelection(1 if item.get("video_from") == "screen" else 0)
                self._paint_video_from_place()
                wanted_cam = item.get("camera") or ""
                if not self.cameras or (wanted_cam and wanted_cam not in self.cameras):
                    self._fill_cameras(probe=False)
                if wanted_cam and wanted_cam in self.cameras:
                    self.camera.SetSelection(self.cameras.index(wanted_cam))
                    self._paint_camera_place()
                    if self._screen():
                        self._mode = screen_mode(wanted_cam)
                    elif not self._mode:
                        self._mode = {}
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
                wanted_fmt = str(item.get("format") or "MP4")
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
                if late:
                    self._say(MSG_SCHEDULE_LATE.format(duration=rec.format_clock(self._schedule_seconds)))
                else:
                    self._say(MSG_SCHEDULE_START)
                self._scheduled_take = True
                self._schedule_named = True
                self._schedule_started_at = 0.0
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
                    duration = rec.format_clock(recorded if recorded > 0 else self._schedule_seconds)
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
                path = os.path.join(folder, "Programmazioni registratore video.txt")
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
                if not ffmpeg_exe():
                    self._say(MSG_NEED_FFMPEG)
                    return
                camera = self._camera_name()
                if not camera:
                    self._say(MSG_NO_SCREEN if self._screen() else MSG_NO_CAMERA)
                    return
                if not scheduled and not self._disk_ok(300):
                    return
                if not scheduled:
                    self._schedule_named = False
                self._stop_watch()
                self._remember()
                self._video_paths = []
                self._wav_paths = []
                self._frames = 0
                self._switch_frames = []
                self._marks = []
                self._held = False
                self._saved_path = ""
                self._refresh_marks()
                self.save_label.SetLabel("")
                self.session = VideoSession(
                    camera, self._hear(), self._device_id(), self._on_session,
                    mode=self._mode,
                    video_from="screen" if self._screen() else "camera",
                    on_frame=self._on_frame_phrase,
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
                self._sync_watch()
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
                camera = self._camera_name()
                if self.session:
                    try:
                        wanted_from = "screen" if self._screen() else "camera"
                        if (
                            (self.session.camera or "") != camera
                            or (self.session.video_from or "camera") != wanted_from
                        ):
                            self.session.set_camera(camera, self._mode, video_from=wanted_from)
                        if (
                            bool(self.session.render) != hear
                            or (self.session.ident or "") != ident
                        ):
                            self.session.switch_audio(hear, ident)
                    except Exception:
                        self._say(rec.MSG_NO_OUT if hear else rec.MSG_NO_MIC)
                        return
                self._remember()
                self._stop_watch()
                self._paused = False
                if self.session:
                    self.session.resume()
                self._buttons()
                self._pace_timer()
                self._say(MSG_RESUME)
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
                self._sync_watch()
                if self._held:
                    self._say(MSG_STOPPED_AUTO if self._scheduled_take else MSG_STOPPED)
                    try:
                        self.btn_save.SetFocus()
                    except Exception:
                        pass
                else:
                    self._say("Fermo. Nessun video registrato.")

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
                clock = rec.format_clock(sec)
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
                    self.marks.Append(item.get("name") or rec.format_clock(item.get("sec") or 0))
                self.marks.SetSelection(0)

            def _browse(self, _event=None) -> None:
                folder = self.folder.GetValue() or last_save_folder()
                dialog = wx.DirDialog(self, "Cartella del registratore video", defaultPath=folder)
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
                        self._say(MSG_NEED_VIDEO)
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
                dialog = rec.open_save_dialog(
                    self,
                    "Salva la registrazione video",
                    folder,
                    name,
                    f"{self._choice_text(self.format, 'MP4')}|*{ext}|Tutti i file|*.*",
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
                    self._say(MSG_NEED_VIDEO)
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
                    return rec.schedule_ordinal(peek_schedule_number())
                return self.name.GetValue()

            def _write_take(self, path: str, speak: bool = True, ask: bool = True) -> str:
                video_paths = list(self._video_paths or [])
                wav_paths = list(self._wav_paths or [])
                self._saving = True
                self._say(MSG_SAVING)
                self._buttons()

                def work():
                    joined = path + ".pezzo.mkv"
                    if not concat_videos(video_paths, joined):
                        return "", False, "Non riesco a unire i pezzi del video."
                    wav = rec.prepare_wav(wav_paths)
                    if wav and self._switch_frames:
                        rec.normalize_segments(wav, self._switch_frames)
                    ok, err = mux_save(joined, wav, path, os.path.splitext(path)[1].lower() or ".mp4")
                    try:
                        if os.path.isfile(joined) and os.path.abspath(joined) != os.path.abspath(path):
                            os.remove(joined)
                    except OSError:
                        pass
                    return wav, ok, err

                try:
                    wav, ok, err = self._run_long(work)
                    if not ok:
                        self._saving = False
                        self._say(MSG_SAVE_FAIL.format(err=err))
                        self._buttons()
                        return ""
                    phrase_extra = err if err == MSG_NO_AUDIO else ""
                except Exception as exc:
                    self._saving = False
                    self._say(MSG_SAVE_FAIL.format(err=exc))
                    self._buttons()
                    return ""
                remember_save_folder(path)
                self.prefs["folder"] = os.path.dirname(path)
                self.folder.SetValue(os.path.dirname(path))
                self._saved_path = path
                self._held = False
                self._saving = False
                self._buttons()
                for item in video_paths + wav_paths:
                    if item and os.path.isfile(item) and os.path.abspath(item) != os.path.abspath(path):
                        try:
                            os.remove(item)
                        except OSError:
                            pass
                if wav and os.path.isfile(wav) and wav not in wav_paths:
                    try:
                        os.remove(wav)
                    except OSError:
                        pass
                self._video_paths = []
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
                        self._take_save_focus()
                        wx.CallLater(180, self._take_save_focus)
                        wx.CallLater(450, self._take_save_focus)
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
                        if self._scheduled_take and not self._schedule_started_at:
                            self._schedule_started_at = time.time()
                            self._arm_end_watch()
                        mode = payload.get("mode") or {}
                        camera = payload.get("camera") or self._camera_name()
                        phrase = MSG_REC + " " + self._video_from_name() + ". " + mode_phrase(camera, mode)
                        self._say(phrase)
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
                        if self._scheduled_take:
                            self._scheduled_take = False
                            self._schedule_started_at = 0.0
                        self._buttons()
                        self._say(payload.get("message") or MSG_CAMERA_BUSY)
                        self._sync_watch()

                wx.CallAfter(apply)

            def _status_text(self) -> str:
                clock = rec.format_clock(self._seconds())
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
                    return self._live_record_phrase("Registro video e audio.")
                if self._held:
                    return self._live_record_phrase("Fermo. Registrati")
                if self._saved_path:
                    return MSG_SAVED.format(path=self._saved_path)
                return self.status.GetLabel() or MSG_WAIT

            def _status_key(self, from_key: bool = False) -> None:
                now = time.time()
                phrase = self._status_text()
                elapsed = now - self._last_status_at if self._last_status_at else 999.0
                if from_key and self._status_armed and elapsed < 0.35:
                    return
                second = from_key and self._status_armed and elapsed <= 1.2
                clicked_twice = (
                    not from_key and self._last_status_at and now - self._last_status_at <= 1.2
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
                    self._say("Il registratore video è già aperto.")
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
                    if focus is self.chk_guide:
                        event.Skip()
                        return
                    if focus is self.btn_now:
                        self._on_now()
                        return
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
                self._stop_watch()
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
                        answer = rec.ask_three(
                            self,
                            MSG_ASK_CONTINUE,
                            "Registratore video",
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
                        answer = rec.ask_three(
                            self,
                            "Chiudere il registratore video. C'è una registrazione programmata. "
                            "Lascia in attesa e chiudi: RTAD la riprende alla riapertura. "
                            "Annulla tutte e chiudi: le attese non restano. "
                            "Resta: il registratore resta aperto.",
                            "Registratore video",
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
                        answer = rec.ask_three(
                            self,
                            MSG_ASK_CLOSE,
                            "Registratore video",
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
