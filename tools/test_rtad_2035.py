# -*- coding: utf-8 -*-
"""Prove della 2.0.35: registratore video, misura della fotocamera, nomi."""
import os
import subprocess
import sys
import tempfile
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Standalone"))

import rtad_record
import rtad_vrecord


def check(ok, label):
    if not ok:
        raise SystemExit("FALLITA: " + label)
    print("OK", label)


SAMPLE = """
  vcodec=mjpeg  min s=640x480 fps=30 max s=640x480 fps=30
  vcodec=mjpeg  min s=1280x720 fps=30 max s=1280x720 fps=30
  vcodec=mjpeg  min s=1920x1080 fps=30 max s=1920x1080 fps=30
  pixel_format=yuyv422  min s=1920x1080 fps=5 max s=1920x1080 fps=5
  pixel_format=yuyv422  min s=640x480 fps=30 max s=640x480 fps=30
"""


def main():
    modes = rtad_vrecord.parse_camera_modes(SAMPLE)
    check(len(modes) >= 4, "misure lette")
    best = rtad_vrecord.pick_best_mode(modes)
    check(best.get("width") == 1920 and best.get("height") == 1080, "misura piu alta")
    check(float(best.get("fps") or 0) >= 30, "fotogrammi della misura alta")
    check("mjpeg" in str(best.get("codec") or ""), "preferisce mjpeg a 30 fotogrammi")
    phrase = rtad_vrecord.mode_phrase("FHD Camera", best)
    check("1920 per 1080" in phrase and "30 fotogrammi" in phrase, "frase della misura")
    named = rtad_vrecord.file_name("", datetime(2026, 12, 22, 22, 0, 0), ".mp4")
    check(named.startswith("Registrazione video-"), "nome vuoto")
    check(named.endswith(".mp4"), "estensione mp4")
    long_name = rtad_vrecord.file_name("A" * 400, datetime(2026, 12, 22, 22, 0, 0), ".mp4")
    check(len(long_name) <= 255, "nome entro 255")
    check("Registratore video" in rtad_vrecord.INSTRUCTION, "istruzioni")
    check("Cio" not in rtad_vrecord.INSTRUCTION or "Ciò che senti" in rtad_vrecord.INSTRUCTION, "audio stereo")
    check("Alt+O" in rtad_vrecord.INSTRUCTION, "Alt+O")
    check("Alt+P" in rtad_vrecord.INSTRUCTION, "Alt+P stato")
    check("255" in rtad_vrecord.INSTRUCTION, "255 caratteri")
    check("nome (1)" in rtad_vrecord.INSTRUCTION, "nome (1)")
    check("fotocamera" in rtad_vrecord.INSTRUCTION.lower(), "fotocamera inquadratura resta")
    check("Guida inquadratura" in rtad_vrecord.INSTRUCTION, "guida inquadratura")
    check("Com'è ora" in rtad_vrecord.INSTRUCTION, "come ora")
    check("non entra nel file" in rtad_vrecord.INSTRUCTION, "voce fuori dal file")
    check("Alt+O registra" in rtad_vrecord.INSTRUCTION, "Alt+O registra qui")
    preview = rtad_vrecord.build_capture_command(
        "ffmpeg", "Cam", "out.mkv",
        {"width": 1920, "height": 1080, "fps": 30, "codec": "mjpeg"},
        preview=True,
    )
    check("pipe:1" in preview, "anteprima nel comando")
    check(callable(rtad_vrecord.framing_from_rgb), "frase inquadratura")
    check("Video da" in rtad_vrecord.INSTRUCTION, "video da")
    check("Schermo" in rtad_vrecord.INSTRUCTION, "schermo")
    check("Registrare lo schermo non è qui" not in rtad_vrecord.INSTRUCTION, "schermo e qui")
    screens = rtad_vrecord.list_screens()
    check(bool(screens), "elenco schermi")
    check(screens[0].get("name") == rtad_vrecord.SCREEN_ALL, "tutto lo schermo")
    mode = rtad_vrecord.screen_mode(rtad_vrecord.SCREEN_ALL)
    check(int(mode.get("width") or 0) >= 640, "misura schermo")
    check(int(mode.get("height") or 0) >= 480, "altezza schermo")
    check(int(mode.get("width") or 0) % 2 == 0, "larghezza pari")
    check(int(mode.get("height") or 0) % 2 == 0, "altezza pari")
    fps = int(mode.get("fps") or 0)
    check(fps >= 30, "fotogrammi schermo")
    check(fps <= rtad_vrecord.SCREEN_FPS_MAX, "schermo fino a 60")
    check(rtad_vrecord.capped_fps(165) == 60, "165 hertz diventano 60")
    check(rtad_vrecord.capped_fps(60) == 60, "60 hertz restano 60")
    phrase = rtad_vrecord.mode_phrase(rtad_vrecord.SCREEN_ALL, mode)
    check(f"{fps} fotogrammi" in phrase, "frase dello schermo")
    encoder = rtad_vrecord.pick_encoder()
    print("ENCODER", encoder)
    print("GPU", rtad_vrecord.list_gpus())
    check(encoder.get("codec") in ("h264_nvenc", "h264_qsv", "h264_amf", "libx264"), "encoder")
    check("Scheda video" in phrase or "processore" in phrase, "frase scheda")
    cmd = rtad_vrecord.build_screen_command("ffmpeg", "out.mkv", mode)
    check("gdigrab" in cmd and "desktop" in cmd, "comando schermo")
    check(str(fps) in cmd, "comando con i fotogrammi dello schermo")
    cameras = rtad_vrecord.list_cameras()
    print("CAMERE", cameras)
    if cameras:
        live = rtad_vrecord.probe_camera_mode(cameras[0])
        print("MODO", cameras[0], live)
        if live:
            check(int(live.get("width") or 0) >= 640, "sonda fotocamera")
    ff = rtad_vrecord.ffmpeg_exe()
    check(bool(ff), "ffmpeg")
    folder = tempfile.mkdtemp(prefix="rtad_vconcat_")
    camera = os.path.join(folder, "camera.mkv")
    screen = os.path.join(folder, "screen.mkv")
    joined = os.path.join(folder, "unito.mkv")
    flags = 0x08000000 if os.name == "nt" else 0
    subprocess.run(
        [
            ff, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc=size=640x480:rate=30:duration=1",
            "-c:v", "mjpeg", camera,
        ],
        check=True,
        creationflags=flags,
    )
    subprocess.run(
        [
            ff, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc=size=640x480:rate=60:duration=1",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", screen,
        ],
        check=True,
        creationflags=flags,
    )
    check(rtad_vrecord.video_codec_name(camera) == "mjpeg", "pezzo fotocamera mjpeg")
    check(rtad_vrecord.video_codec_name(screen) in ("h264", "avc1"), "pezzo schermo h264")
    check(rtad_vrecord.concat_videos([camera, screen], joined), "unione fotocamera e schermo")
    check(rtad_vrecord.concat_holds(joined, [camera, screen]), "unione senza buco")
    check(rtad_vrecord.frame_readable(joined, 0.4), "fotogramma del primo pezzo")
    check(rtad_vrecord.frame_readable(joined, 1.4), "fotogramma del secondo pezzo")
    saved = rtad_vrecord.load_prefs()
    try:
        rtad_vrecord.remember_save_folder(folder)
        again = rtad_vrecord.load_prefs()
        check(again.get("folder") == folder, "cartella ricordata")
        check(rtad_vrecord.last_save_folder() == folder, "cartella all riapertura")
    finally:
        rtad_vrecord.save_prefs(saved)

    class _AudioWin:
        _has_take = True
        btn_pause = True

    class _VideoWin:
        _has_take = True
        btn_pause = True
        camera = True

    check(rtad_record._looks_like_audio_dialog(_AudioWin()), "finestra audio riconosciuta")
    check(not rtad_record._looks_like_audio_dialog(_VideoWin()), "finestra video non presa per audio")
    check(rtad_vrecord.av_stretch(217.07, 220.78) > 1.01, "audio piu lungo allunga il video")
    check(rtad_vrecord.av_stretch(153.0, 153.0) == 1.0, "stessa durata non allunga")
    check(rtad_vrecord.av_stretch(153.0, 153.2) == 1.0, "scarto piccolo non allunga")
    check("da adesso" in rtad_vrecord.MSG_SCHEDULE_LATE, "ritardo dice la durata da adesso")
    check("{duration}" in rtad_vrecord.MSG_SCHEDULE_LATE, "ritardo porta la durata")
    label = rtad_record.schedule_label(
        {
            "start": datetime(2026, 12, 23, 13, 53, 0),
            "end": datetime(2026, 12, 23, 13, 58, 0),
            "duration": 300,
            "daily": True,
            "video_from": "screen",
            "source": "hear",
        }
    )
    check("Schermo" in label and "Ciò che senti" in label and "Ogni giorno" in label, "elenco dice schermo e cio che senti")
    check("registra lo stesso" in rtad_vrecord.INSTRUCTION, "video in attesa registra lo stesso")
    check("registra lo stesso" in rtad_record.INSTRUCTION, "audio in attesa registra lo stesso")
    check(
        rtad_vrecord.MSG_SCHEDULE_SKIP_BUSY
        == "C'è già una registrazione. La registrazione programmata non parte.",
        "frase se la programmata trova una registrazione",
    )
    video_src = open(rtad_vrecord.__file__, encoding="utf-8").read()
    audio_src = open(rtad_record.__file__, encoding="utf-8").read()
    check("btn_record.Enable(not live and not waiting)" not in video_src, "video Registra non spento dall'attesa")
    check("btn_record.Enable(not live and not waiting)" not in audio_src, "audio Registra non spento dall'attesa")
    check("if self._schedule_on and not scheduled:" not in video_src, "video Registra parte anche in attesa")
    check("if self._schedule_on and not scheduled:" not in audio_src, "audio Registra parte anche in attesa")
    check("oltre le 6 ore" in rtad_vrecord.INSTRUCTION, "video dice oltre le 6 ore")
    check("finestra Salva di RTAD" in rtad_vrecord.INSTRUCTION, "video dice la finestra Salva di RTAD")
    check("finestra Salva di RTAD" in rtad_record.INSTRUCTION, "audio dice la finestra Salva di RTAD")
    check("tutte e due le finestre" in rtad_vrecord.INSTRUCTION, "video dice le due finestre in attesa")
    check("tutte e due le finestre" in rtad_record.INSTRUCTION, "audio dice le due finestre in attesa")
    check("Video da:" in open(rtad_vrecord.__file__, encoding="utf-8").read() and "_from_phrase" in open(rtad_vrecord.__file__, encoding="utf-8").read(), "stato dice video da e da dove")
    check("open_save_dialog" in open(rtad_record.__file__, encoding="utf-8").read(), "Salva audio usa la finestra di RTAD")
    check("open_save_dialog" in open(rtad_vrecord.__file__, encoding="utf-8").read(), "Salva video usa la finestra di RTAD")
    check("RTADFileDialog" in open(rtad_record.__file__, encoding="utf-8").read(), "Salva apre RTADFileDialog")
    picker_src = open(
        os.path.join(ROOT, "Standalone", "rtad_picker.py"), encoding="utf-8"
    ).read()
    check("CallLater(200, self._focus_save_name)" in picker_src, "Salva ripete il fuoco sul nome")
    check("SetForegroundWindow" in picker_src, "Salva porta avanti la finestra")
    check("_save_name_landed" in picker_src, "Salva non ruba il fuoco dopo il nome")
    check("_ES_DISPLAY_REQUIRED" in open(rtad_record.__file__, encoding="utf-8").read(), "schermo resta acceso")
    check(rtad_record.SCHEDULE_PREOPEN_SEC == 30, "riapre 30 secondi prima")
    now = datetime(2026, 12, 23, 17, 43, 0)
    check(
        rtad_record.schedule_preopen_due(datetime(2026, 12, 23, 17, 43, 20), now),
        "a 20 secondi riapre",
    )
    check(
        not rtad_record.schedule_preopen_due(datetime(2026, 12, 23, 17, 44, 0), now),
        "a 60 secondi aspetta",
    )
    check(
        rtad_record.schedule_preopen_due(datetime(2026, 12, 23, 17, 42, 50), now),
        "ora gia arrivata riapre",
    )
    check("Modifica programmazione" in rtad_vrecord.INSTRUCTION, "video dice modifica programmazione")
    check("Modifica programmazione" in rtad_record.INSTRUCTION, "audio dice modifica programmazione")
    check("30 secondi prima" in rtad_vrecord.INSTRUCTION, "video dice 30 secondi prima")
    check("30 secondi prima" in rtad_record.INSTRUCTION, "audio dice 30 secondi prima")
    check("btn_edit" in video_src, "video ha il pulsante modifica")
    check("btn_edit" in audio_src, "audio ha il pulsante modifica")
    check("wx.WXK_RETURN" in video_src and "focus is self.btn_edit or focus is self.schedules" in video_src, "video Invio modifica")
    check("wx.WXK_RETURN" in audio_src and "focus is self.btn_edit or focus is self.schedules" in audio_src, "audio Invio modifica")
    check("EVT_LISTBOX_DCLICK, self._edit_schedule" in video_src, "video doppio clic sull'elenco")
    check("EVT_LISTBOX_DCLICK, self._edit_schedule" in audio_src, "audio doppio clic sull'elenco")
    check("self.date_d.SetFocus()" in video_src and "self.date_d.SetFocus()" in audio_src, "modifica porta il fuoco su Data")
    check("{label}" in rtad_record.MSG_EDIT, "frase modifica dice i valori")
    check("schedule_preopen_due" in video_src, "video riapre prima dell'ora")
    check("schedule_preopen_due" in audio_src, "audio riapre prima dell'ora")
    gui_src = open(os.path.join(ROOT, "Standalone", "app_gui.py"), encoding="utf-8").read()
    check("def popen_opens_outside" in gui_src, "riconosce il programma esterno dal nome")
    check('outside_names = ("notepad", "explorer", "code", "notepad++")' not in gui_src, "non cerca code dentro tutta la riga")
    check("wx.IsMainThread()" in gui_src, "avviso uscita torna sul filo principale")
    check("claim_schedule_owner" in audio_src, "audio segue le programmazioni da una sola copia")
    check("claim_schedule_owner" in video_src, "video segue le programmazioni da una sola copia")
    check("le segue uno solo" in rtad_record.INSTRUCTION, "audio dice che le programmazioni le segue uno solo")
    check("le segue uno solo" in rtad_vrecord.INSTRUCTION, "video dice che le programmazioni le segue uno solo")
    lock = rtad_record.schedule_owner_path()
    backup = None
    if os.path.isfile(lock):
        with open(lock, "r", encoding="ascii") as handle:
            backup = handle.read()
    try:
        if os.path.isfile(lock):
            os.remove(lock)
        check(rtad_record.claim_schedule_owner(), "questa copia prende le programmazioni")
        check(rtad_record.claim_schedule_owner(), "la stessa copia le tiene")
        check(rtad_record.schedule_owner_pid() == os.getpid(), "il segno e di questo processo")
        rtad_record.release_schedule_owner()
        check(rtad_record.schedule_owner_pid() == 0, "il segno si toglie")
    finally:
        if backup is None:
            if os.path.isfile(lock):
                try:
                    os.remove(lock)
                except OSError:
                    pass
        else:
            with open(lock, "w", encoding="ascii") as handle:
                handle.write(backup)
    print("TUTTE OK")


if __name__ == "__main__":
    main()
