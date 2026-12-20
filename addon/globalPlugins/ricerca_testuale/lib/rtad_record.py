# -*- coding: utf-8 -*-
"""Registratore audio (2.0.33). Microfono, oppure Ciò che senti.

Le sorgenti sono quelle della dettatura. Il file si salva, poi chiede
se ascoltare subito. La dettatura resta quella che scrive il testo.
Standalone e Add-on usano questo stesso modulo.
"""
from __future__ import annotations

import ctypes
import json
import math
import os
import struct
import subprocess
import tempfile
import threading
import time
import wave
from datetime import datetime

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
MSG_ASK_PLAY = (
    "Audio salvato. "
    "Invio su Ascolta subito, o un clic, apre il file nel riproduttore. "
    "Invio su Dopo, o un clic, resta sul registratore. "
    "Invio su Chiudi, o un clic, chiude la domanda. "
    "Esc resta sul registratore. Il file resta salvato. "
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

INSTRUCTION = (
    "Tab scorre i campi, dall'alto in basso. Shift+Tab torna indietro. Esc chiude.\n"
    "Ctrl+T dice «Il registratore è già aperto.» Non se ne apre un secondo.\n"
    "La finestra resta aperta, come il riproduttore e la dettatura. "
    "La finestra principale resta utilizzabile. "
    "Invio sulla voce Registratore audio un'altra volta, o un clic, riporta qui.\n"
    "Da dove: Microfono, oppure Ciò che senti. "
    "Ciò che senti prende il Missaggio stereo degli altoparlanti, non le cuffie. "
    "Quello che suona resta sugli altoparlanti. "
    "In NVDA imposti l'uscita audio sulle cuffie: i comandi li senti tu, "
    "e non entrano nella registrazione. Non c'è un secondo mixer.\n"
    "Dispositivo: Predefinito di Windows, oppure un microfono, gli altoparlanti o le cuffie. "
    "Con Ciò che senti, se c'è il Missaggio stereo, quell'elenco non si usa.\n"
    "Formato: MP3 è già scelto. Freccia su e freccia giù scelgono anche "
    "M4A, WAV, FLAC, OGG, Opus o WMA. Per un formato diverso da WAV serve ffmpeg. "
    "Se ffmpeg manca, il file resta in WAV.\n"
    "Nome del file: va prima della data, giorno, mese, anno e ora. "
    "Il nome intero resta entro i 255 di Windows. Se resta vuoto, il file si chiama Registrazione.\n"
    "Cartella: l'ultima usata dal registratore. Invio su Sfoglia, o un clic, ne sceglie un'altra. "
    "Questa cartella non cambia quella dei video, degli audio, delle immagini o della dettatura.\n"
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
    "Invio su Ferma, un doppio clic, Alt+E, oppure Spazio su Ferma, ferma del tutto e apre la finestra per salvare.\n"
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
    "Il file resta salvato e in elenco: "
    "il tasto applicazioni o il tasto destro, il trascinamento e Control+Alt+V "
    "hanno le voci di un audio.\n"
    "Alt+P legge lo Stato. Due volte di seguito lo copia. "
    "Un clic sullo Stato fa la stessa cosa. In questa finestra Alt+P non è Pausa.\n"
    "Invio sul pulsante Chiudi, o un clic, chiude. "
    "Se la registrazione non è in un file, chiede: Salva e chiudi, Non salvare, oppure Annulla. "
    "Non salvare chiude e lascia la copia nella cartella temporanea.\n"
    "La dettatura resta quella che scrive il testo. "
    "Il registratore video viene dopo."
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


def format_clock(seconds) -> str:
    total = max(0, int(round(float(seconds or 0))))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def prefs_path() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "RTAD")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        pass
    return os.path.join(folder, "record.json")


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
        return ["-c:a", "libmp3lame", "-b:a", "320k"]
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
    with wave.open(path, "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(bytes(pcm))


_PEAK_TARGET = 10 ** (-1.0 / 20.0)
_PEAK_MAX_GAIN = 10 ** (54.0 / 20.0)
_PEAK_MIN = 10 ** (-66.0 / 20.0)
_PEAK_MIN_DB = -66.0
_PEAK_MAX_DB = 54.0


def wav_peak(path: str) -> float:
    peak = 0
    with wave.open(path, "rb") as handle:
        width = handle.getsampwidth()
        frames = handle.getnframes()
        channels = max(1, handle.getnchannels())
        left = frames
        while left > 0:
            take = min(left, 48000)
            raw = handle.readframes(take)
            left -= take
            if width == 2:
                count = len(raw) // 2
                if count:
                    values = struct.unpack("<" + "h" * count, raw[: count * 2])
                    for value in values:
                        absolute = -value if value < 0 else value
                        if absolute > peak:
                            peak = absolute
            elif raw:
                break
        if width == 2:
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
            timeout=120,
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


def apply_peak_gain(src: str, dest: str, gain: float) -> None:
    if gain <= 1.01:
        if os.path.abspath(src) != os.path.abspath(dest):
            with open(src, "rb") as incoming, open(dest, "wb") as outgoing:
                outgoing.write(incoming.read())
        return
    with wave.open(src, "rb") as incoming:
        channels = incoming.getnchannels()
        rate = incoming.getframerate()
        width = incoming.getsampwidth()
        raw = incoming.readframes(incoming.getnframes())
    if width != 2:
        raise OSError("La registrazione temporanea non è a 16 bit.")
    count = len(raw) // 2
    values = struct.unpack("<" + "h" * count, raw[: count * 2])
    out = bytearray()
    for value in values:
        raised = int(round(value * gain))
        if raised > 32767:
            raised = 32767
        elif raised < -32768:
            raised = -32768
        out += struct.pack("<h", raised)
    with wave.open(dest, "wb") as outgoing:
        outgoing.setnchannels(channels)
        outgoing.setsampwidth(2)
        outgoing.setframerate(rate)
        outgoing.writeframes(bytes(out))


def normalize_segments(path: str, switch_frames) -> None:
    """Se in pausa è cambiata la sorgente, ogni pezzo sale verso -1 dB."""
    frames = [int(item) for item in (switch_frames or []) if int(item) > 0]
    if not frames or not path or not os.path.isfile(path):
        return
    with wave.open(path, "rb") as incoming:
        channels = max(1, incoming.getnchannels())
        rate = incoming.getframerate()
        width = incoming.getsampwidth()
        nframes = incoming.getnframes()
        raw = incoming.readframes(nframes)
    if width != 2 or nframes <= 0:
        return
    count = len(raw) // 2
    values = list(struct.unpack("<" + "h" * count, raw[: count * 2]))
    bounds = [0]
    for frame in frames:
        index = max(0, min(nframes, int(frame)))
        if index > bounds[-1]:
            bounds.append(index)
    if bounds[-1] != nframes:
        bounds.append(nframes)
    if len(bounds) < 3:
        return
    out = list(values)
    for pos in range(len(bounds) - 1):
        start = bounds[pos] * channels
        end = bounds[pos + 1] * channels
        peak = 0
        for index in range(start, end):
            absolute = -values[index] if values[index] < 0 else values[index]
            if absolute > peak:
                peak = absolute
        peak_f = peak / 32767.0
        if peak_f < _PEAK_MIN or peak_f >= _PEAK_TARGET:
            continue
        gain = _PEAK_TARGET / peak_f
        if gain > _PEAK_MAX_GAIN:
            gain = _PEAK_MAX_GAIN
        if gain <= 1.01:
            continue
        for index in range(start, end):
            raised = int(round(values[index] * gain))
            if raised > 32767:
                raised = 32767
            elif raised < -32768:
                raised = -32768
            out[index] = raised
    with wave.open(path, "wb") as outgoing:
        outgoing.setnchannels(channels)
        outgoing.setsampwidth(2)
        outgoing.setframerate(rate)
        outgoing.writeframes(struct.pack("<" + "h" * len(out), *out))


def convert_wav(src: str, dest: str, ext: str) -> tuple:
    """ok, frase. Se ffmpeg manca o fallisce, ok è False."""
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
            timeout=600,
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
            timeout=600,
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


def ask_play(speaker, on_choice=None) -> None:
    """Finestra a sé. Ascolta subito, Dopo o Chiudi. Esc resta sul registratore."""
    import wx

    speaker = speaker or (lambda _text: None)
    speaker(MSG_ASK_PLAY)
    frame = wx.Frame(
        None,
        title="Registratore audio",
        size=(680, 300),
        style=wx.DEFAULT_FRAME_STYLE,
    )
    frame._rtad_frame = True
    frame._rtad_question = True
    panel = wx.Panel(frame, style=wx.TAB_TRAVERSAL)
    root = wx.BoxSizer(wx.VERTICAL)
    text = wx.StaticText(panel, label=MSG_ASK_PLAY)
    text.SetName("Domanda")
    text.Wrap(620)
    root.Add(text, 1, wx.EXPAND | wx.ALL, 12)
    status = wx.StaticText(panel, label=MSG_ASK_PLAY)
    status.SetName("Stato")
    status.Wrap(620)
    root.Add(status, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 12)
    buttons = wx.BoxSizer(wx.HORIZONTAL)
    btn_now = wx.Button(panel, label="Ascolta subito")
    btn_later = wx.Button(panel, label="Dopo")
    btn_close = wx.Button(panel, label="Chiudi")
    ending = {"on": False}
    armed = {"on": False, "released": False, "at": 0.0}

    def finish(value):
        if ending["on"]:
            return
        ending["on"] = True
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
        phrase = MSG_ASK_PLAY
        if second:
            try:
                if wx.TheClipboard.Open():
                    wx.TheClipboard.SetData(wx.TextDataObject(phrase))
                    wx.TheClipboard.Close()
            except Exception:
                pass
            phrase = f"{phrase} {MSG_STATUS_COPIED}"
            armed["on"] = False
        else:
            armed["on"] = True
            armed["released"] = False
            armed["at"] = now_at
        status.SetLabel(phrase)
        speaker(phrase)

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
        self.frames = 0
        self._wav = None
        self._lock = threading.Lock()
        self._heard = False
        self._quiet_said = False
        self._quiet_from = 0.0
        self._keep_wav = False
        self.switch_frames = []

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
            return self.wav_path, int(self.channels), int(self.rate), int(self.frames)

    def seconds(self) -> float:
        with self._lock:
            rate = int(self.rate or 44100) or 44100
            frames = int(self.frames or 0)
        return frames / float(rate)

    def _open_wav(self) -> None:
        if self._wav is not None:
            return
        self.wav_path = temp_record_path()
        handle = wave.open(self.wav_path, "wb")
        handle.setnchannels(max(1, int(self.channels or 1)))
        handle.setsampwidth(2)
        handle.setframerate(int(self.rate or 44100) or 44100)
        self._wav = handle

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

        capture = rtad_dictate.WasapiCapture(self.render, self.ident)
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
                    self.frames += frames
                    handle = self._wav
                    if handle is not None and raw:
                        handle.writeframes(raw)
                        raw_file = getattr(handle, "_file", None)
                        if raw_file is not None:
                            try:
                                raw_file.flush()
                            except Exception:
                                pass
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


def _living_dialog():
    for dialog in list(_OPEN_DIALOGS):
        try:
            if dialog and not getattr(dialog, "_closing", False):
                return dialog
        except Exception:
            continue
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


def force_close_dialogs() -> None:
    for dialog in list(_OPEN_DIALOGS):
        _drop_dialog(dialog)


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
                    size=(820, 680),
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
                self._frames = 0
                self._switch_frames = []
                self._channels = 1
                self._rate = 44100
                self._marks = []
                self._saved_path = ""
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
                grid.Add(self.source, 1, wx.EXPAND)
                grid.Add(wx.StaticText(panel, label="Dispositivo"), 0, wx.ALIGN_CENTER_VERTICAL)
                self.device = wx.Choice(panel, choices=[DEFAULT_DEVICE])
                self.device.SetName("Dispositivo")
                grid.Add(self.device, 1, wx.EXPAND)
                grid.Add(wx.StaticText(panel, label="Formato"), 0, wx.ALIGN_CENTER_VERTICAL)
                self.format = wx.Choice(panel, choices=[item[0] for item in FORMATS])
                self.format.SetName("Formato")
                grid.Add(self.format, 1, wx.EXPAND)
                root.Add(grid, 0, wx.EXPAND | wx.ALL, 8)
                name_caption = wx.StaticText(
                    panel, label="Nome del file. Va prima della data: giorno, mese, anno e ora."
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
                self.format.Bind(wx.EVT_CHOICE, self._remember)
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

            def _fill_devices(self) -> None:
                import rtad_dictate

                render = self._hear()
                try:
                    items = rtad_dictate.list_endpoints(render)
                except Exception:
                    items = []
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
                self.prefs["format"] = self.format.GetStringSelection() or "MP3"
                ident = self._device_id()
                if self._hear():
                    self.prefs["device_hear"] = ident
                else:
                    self.prefs["device_mic"] = ident
                save_prefs(self.prefs)

            def _on_source(self, _event) -> None:
                self._remember()
                self._fill_devices()
                if self._paused:
                    self._say(
                        MSG_PAUSE_SOURCE_OUT if self._hear() else MSG_PAUSE_SOURCE_MIC
                    )

            def _on_device(self, _event) -> None:
                self._remember()
                if self._paused:
                    name = self.device.GetStringSelection() or DEFAULT_DEVICE
                    self._say(MSG_PAUSE_DEVICE.format(name=name))

            def _seconds(self) -> float:
                if self.session is not None:
                    return self.session.seconds()
                rate = int(self._rate or 44100) or 44100
                return int(self._frames or 0) / float(rate)

            def _has_take(self) -> bool:
                path = self._wav_path or ""
                try:
                    return bool(path and os.path.isfile(path) and os.path.getsize(path) > 44)
                except OSError:
                    return False

            def _say(self, phrase: str, speak: bool = True) -> None:
                self._phrase = phrase
                self._paint()
                if speak and phrase and phrase != self._spoken:
                    self._spoken = phrase
                    self.speaker(phrase)

            def _paint(self) -> None:
                phrase = self._phrase
                if self._recording and not self._paused:
                    phrase = f"{phrase} {format_clock(self._seconds())}."
                elif self._paused or self._held:
                    phrase = f"{phrase} {format_clock(self._seconds())}."
                if self.status.GetLabel() != phrase:
                    self.status.SetLabel(phrase)
                    self.Layout()

            def _pace_timer(self) -> None:
                try:
                    self.timer.Stop()
                    live = bool(self._recording and not self._paused)
                    self.timer.Start(400 if live else 1200)
                except Exception:
                    pass

            def _keep_usable(self) -> None:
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
                self._keep_usable()
                try:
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
                if self._recording and not self._paused:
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
                choosing = (not live) or paused
                self.source.Enable(choosing)
                self.device.Enable(choosing)
                self.format.Enable(not live)
                self.btn_browse.Enable(not live)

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

            def _record(self, _event=None) -> None:
                if self._recording:
                    self._say(MSG_ALREADY)
                    return
                self._remember()
                self._samples = []
                self._wav_path = ""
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
                self._buttons()
                self._pace_timer()
                self.session.start()
                try:
                    self._keep_usable()
                    if self.IsIconized():
                        self.Iconize(False)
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
                        path, channels, rate, frames = session.snapshot()
                        self._wav_path = path or ""
                        self._channels = channels
                        self._rate = rate
                        self._frames = frames
                        self._switch_frames = list(getattr(session, "switch_frames", []) or [])
                except Exception:
                    pass
                self._recording = False
                self._paused = False
                self._held = self._has_take()
                self._buttons()
                self._pace_timer()
                if self._held:
                    self._say(MSG_STOPPED)
                    try:
                        self.btn_save.SetFocus()
                    except Exception:
                        pass
                else:
                    self._say("Fermo. Nessun audio registrato.")

            def _stop_and_save(self, _event=None) -> None:
                if self._recording or self._paused:
                    self._stop()
                if self._has_take():
                    saved = self._save()
                    if not saved and self._has_take():
                        self._say(MSG_HELD_TEMP.format(path=self._wav_path))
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

            def _save(self, _event=None, speak: bool = True) -> str:
                if self._recording or self._paused:
                    self._stop()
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
                name = file_name(self.name.GetValue(), datetime.now(), ext)
                try:
                    import rtad_chat

                    name = rtad_chat.free_save_name(folder, name)
                except Exception:
                    pass
                dialog = wx.FileDialog(
                    self,
                    "Salva la registrazione",
                    defaultDir=folder,
                    defaultFile=name,
                    wildcard=f"{self.format.GetStringSelection() or 'MP3'}|*{ext}|Tutti i file|*.*",
                    style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
                )
                if dialog.ShowModal() != wx.ID_OK:
                    dialog.Destroy()
                    self._held = self._has_take()
                    self._buttons()
                    return ""
                path = dialog.GetPath()
                dialog.Destroy()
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
                src = self._wav_path
                try:
                    if src and getattr(self, "_switch_frames", None):
                        normalize_segments(src, self._switch_frames)
                    ok, err = convert_wav(src, path, ext)
                    if not ok:
                        wav_path = os.path.splitext(path)[0] + ".wav"
                        if os.path.abspath(src) != os.path.abspath(wav_path):
                            with open(src, "rb") as incoming, open(wav_path, "wb") as outgoing:
                                outgoing.write(incoming.read())
                        ensure_saved_level(wav_path)
                        path = wav_path
                        phrase_extra = MSG_NEED_FFMPEG if err == MSG_NEED_FFMPEG else (
                            f"Il formato scelto non è stato scritto. Il file resta in WAV. {err}"
                        )
                    else:
                        phrase_extra = ""
                except OSError as exc:
                    self._say(MSG_SAVE_FAIL.format(err=exc))
                    return ""
                remember_save_folder(path)
                self.folder.SetValue(os.path.dirname(path))
                self._saved_path = path
                self._held = False
                if src and os.path.isfile(src) and os.path.abspath(src) != os.path.abspath(path):
                    try:
                        os.remove(src)
                    except OSError:
                        pass
                self._wav_path = ""
                self._write_marks(path)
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
                    if choice == "now" and callable(self.open_player):
                        try:
                            self.open_player(saved)
                        except Exception:
                            pass
                    try:
                        self._keep_usable()
                        self._buttons()
                        self._restore_record_focus()
                    except Exception:
                        pass

                def _ask_then_play():
                    try:
                        ask_play(self.speaker, _after_ask)
                    except Exception:
                        _after_ask("later")

                if self.delay_save_voice:
                    wx.CallLater(900, _ask_then_play)
                else:
                    wx.CallLater(500, _ask_then_play)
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
                                path, channels, rate, frames = session.snapshot()
                                self._wav_path = path or self._wav_path
                                self._channels = channels
                                self._rate = rate
                                self._frames = frames
                                self._switch_frames = list(
                                    getattr(session, "switch_frames", []) or []
                                )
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
                if self._recording and self._paused:
                    return f"In pausa a {clock}."
                if self._recording:
                    where = "ciò che senti" if self._hear() else "microfono"
                    return f"Registro da {where}. {clock}."
                if self._held:
                    return f"Fermo. Registrati {clock}."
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
                if self._recording or self._paused or self._has_take():
                    ask = wx.MessageDialog(
                        self,
                        MSG_ASK_CLOSE,
                        "Registratore audio",
                        wx.YES_NO | wx.CANCEL | wx.CANCEL_DEFAULT | wx.ICON_QUESTION,
                    )
                    try:
                        ask.SetYesNoCancelLabels("Salva e chiudi", "Non salvare", "Annulla")
                    except Exception:
                        ask.SetYesNoLabels("Salva e chiudi", "Non salvare")
                    answer = ask.ShowModal()
                    ask.Destroy()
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
                            self._say(MSG_TEMP.format(path=self._wav_path))
                    else:
                        if close_event:
                            event.Veto()
                        return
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

        return Dialog()
