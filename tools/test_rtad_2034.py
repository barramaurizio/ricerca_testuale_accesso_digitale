# -*- coding: utf-8 -*-
"""Prove della 2.0.34: programmazione e registrazioni lunghe."""
import os
import sys
import tempfile
import wave
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Standalone"))

import rtad_record


def check(ok, label):
    if not ok:
        raise SystemExit("FALLITA: " + label)
    print("OK", label)


def main():
    check(rtad_record.hms_seconds(1, 2, 3) == 3723, "ore minuti secondi")
    check(rtad_record.clock_hms(8, 5, 9) == "08:05:09", "orologio a due cifre")
    now = datetime(2026, 12, 21, 10, 0, 0)
    start, tomorrow = rtad_record.next_schedule_start(now, 10, 0, 30)
    check(not tomorrow and start.hour == 10 and start.second == 30, "parte oggi")
    start, tomorrow = rtad_record.next_schedule_start(now, 9, 0, 0)
    check(tomorrow and start.day == 22 and start.hour == 9, "ora passata: domani")
    start, tomorrow = rtad_record.next_schedule_start(now, 10, 0, 0)
    check(not tomorrow and start == now, "ora appena scoccata: parte subito")
    when, kind = rtad_record.schedule_when(now, 2026, 12, 21, 10, 0, 30, False)
    check(kind == "ok" and when.second == 30, "data e ora di oggi")
    when, kind = rtad_record.schedule_when(now, 2026, 12, 21, 9, 0, 0, False)
    check(kind == "past" and when is None, "data e ora già passate")
    when, kind = rtad_record.schedule_when(now, 2026, 12, 21, 9, 0, 0, True)
    check(kind == "daily" and when.day == 22, "ogni giorno: domani se l'ora è passata")
    when, kind = rtad_record.schedule_when(now, 2026, 2, 31, 10, 0, 0, False)
    check(kind == "bad", "data che non esiste")
    start = datetime(2026, 12, 21, 10, 6, 0)
    end, duration, overnight = rtad_record.schedule_end(start, 10, 16, 0)
    check(duration == 600 and not overnight and end.hour == 10 and end.minute == 16, "fine 10:16 durata 10 minuti")
    late = datetime(2026, 12, 21, 10, 0, 1)
    when, kind = rtad_record.schedule_when(late, 2026, 12, 21, 10, 0, 0, False)
    check(kind == "now", "un secondo dopo l'inizio parte subito")
    chosen = rtad_record.chosen_start(2026, 12, 21, 10, 0, 0)
    end, duration, overnight = rtad_record.schedule_end(chosen, 10, 3, 0)
    check(duration == 180 and end.minute == 3, "durata prevista 3:00 anche se l'ora è appena partita")
    stained = datetime(2026, 12, 21, 10, 0, 0, 400000)
    end, duration, overnight = rtad_record.schedule_end(stained, 10, 3, 0)
    check(duration == 180, "i millesimi non tolgono un secondo alla durata")
    end, duration, overnight = rtad_record.schedule_end(start, 0, 10, 0)
    check(overnight and duration == 14 * 3600 + 4 * 60, "fine dopo mezzanotte")
    summary = rtad_record.schedule_summary(
        start, datetime(2026, 12, 21, 10, 16, 0), 600, False,
        "Ciò che senti", "Predefinito di Windows", "MP3", "D:\\Prove", False,
    )
    check("Durata prevista: 10:00" in summary and "Ciò che senti" in summary, "riepilogo")
    waiting = rtad_record.pending_summary(
        [
            {
                "start": start,
                "end": datetime(2026, 12, 21, 10, 16, 0),
                "duration": 600,
                "daily": False,
            }
        ],
        "Registrazione programmata completata.",
    )
    check("completata" in waiting and "In attesa: 1." in waiting, "riepilogo attesa e fatto")
    live = {
        "start": start,
        "end": datetime(2026, 12, 21, 10, 16, 0),
        "duration": 600,
        "daily": False,
    }
    later = {
        "start": datetime(2026, 12, 21, 11, 0, 0),
        "end": datetime(2026, 12, 21, 11, 10, 0),
        "duration": 600,
        "daily": False,
    }
    corso = rtad_record.pending_summary([live, later], active=live)
    check("In corso:" in corso and "In attesa: 1." in corso, "in registrazione non dice in attesa quella partita")
    check("In attesa: 2." not in corso, "quella in corso non conta fra le attese")
    solo = rtad_record.pending_summary([live], active=live)
    check("In corso:" in solo and "In attesa:" not in solo, "sola in corso, nessuna attesa")
    copia = rtad_record.pending_summary([live, later], active=dict(live))
    check("In corso:" in copia and "In attesa: 1." in copia, "copia della stessa programmazione non torna in attesa")
    check(copia.count("10:06:00") == 1, "la prima non si mescola con la seconda")
    check("1 di 1." in copia and "11:00:00" in copia, "in attesa resta solo la seconda, 1 di 1")
    done = rtad_record.MSG_SCHEDULE_RESULT.format(
        duration="15:00", path=r"C:\Users\barra\Downloads\prova.mp3"
    )
    check("completata" in done and "prova.mp3" in done, "esito programmazione")
    check("Elenco delle programmazioni" in rtad_record.MSG_SCHEDULE_ARCHIVE, "archivio programmazioni")
    check(rtad_record.schedule_ordinal(1) == "Prima Programmazione", "prima programmazione")
    check(rtad_record.schedule_ordinal(2) == "Seconda Programmazione", "seconda programmazione")
    check(rtad_record.schedule_ordinal(11) == "Programmazione 11", "dopo la decima il numero")
    named = rtad_record.file_name("Prima Programmazione", datetime(2026, 12, 21, 22, 9, 0), ".mp3")
    check(named == "Prima Programmazione-21-12-2026-2209.mp3", "nome file della programmazione")
    check(
        "Prima Programmazione, Seconda Programmazione" in rtad_record.INSTRUCTION
        and "Vale per la registrazione a mano" in rtad_record.INSTRUCTION,
        "istruzioni: nome della programmazione e nome a mano",
    )
    count_dir = tempfile.mkdtemp(prefix="rtad_count_")
    old_count = rtad_record.schedule_count_path
    rtad_record.schedule_count_path = lambda: os.path.join(count_dir, "record_schedule_count.json")
    try:
        day = datetime(2026, 12, 21, 22, 9, 0)
        check(rtad_record.peek_schedule_number(day) == 1, "primo conto del giorno")
        check(rtad_record.commit_schedule_number(day) == 1, "dopo il salvataggio il conto è uno")
        check(rtad_record.peek_schedule_number(day) == 2, "la seconda programmazione è la successiva")
        check(
            rtad_record.peek_schedule_number(datetime(2026, 12, 22, 8, 0, 0)) == 1,
            "il giorno dopo il conto riparte",
        )
    finally:
        rtad_record.schedule_count_path = old_count
        try:
            os.remove(os.path.join(count_dir, "record_schedule_count.json"))
        except OSError:
            pass
        os.rmdir(count_dir)
    check(rtad_record.choice_place(1, 5) == "2 di 5", "posto elenco")
    check(
        rtad_record.choice_label("Altoparlanti (Realtek(R) Audio)", 1, 5)
        == "Altoparlanti (Realtek(R) Audio). 2 di 5.",
        "riga elenco aperto",
    )
    check(
        rtad_record.choice_clean("Altoparlanti (Realtek(R) Audio). 2 di 5.")
        == "Altoparlanti (Realtek(R) Audio)",
        "nome senza posto",
    )
    check(rtad_record.choice_place(0, 4) == "1 di 4", "primo di quattro")
    check("Registrazione programmata" in rtad_record.MSG_SCHEDULE_INTRO, "titolo programmazione")
    label = rtad_record.schedule_label(
        {
            "start": start,
            "end": datetime(2026, 12, 21, 10, 16, 0),
            "duration": 600,
            "daily": True,
        }
    )
    check("10:06:00" in label and "10:16:00" in label and "Ogni giorno" in label, "riga elenco")
    folder = tempfile.mkdtemp()
    first = os.path.join(folder, "a.wav")
    second = os.path.join(folder, "b.wav")
    united = os.path.join(folder, "unito.wav")
    rtad_record.write_wav(first, [0.1, -0.1] * 800, 1, 16000)
    rtad_record.write_wav(second, [0.2, -0.2] * 800, 1, 16000)
    rtad_record.concat_wavs([first, second], united)
    with wave.open(united, "rb") as handle:
        check(handle.getnframes() == 3200, "due wav uniti")
    check(rtad_record.wav_seconds([first, second]) > 0.19, "durata dei pezzi")
    timeout_short = rtad_record.work_timeout(first)
    check(timeout_short >= 600, "salvataggio corto almeno 10 minuti")
    long_path = os.path.join(folder, "lungo.wav")
    writer = rtad_record.WavWriter(long_path, 2, 48000)
    silence = b"\x00\x00" * 48000 * 2
    for _ in range(3):
        writer.writeframes(silence)
    writer.close()
    check(rtad_record.work_timeout(long_path) >= 600, "timeout cresce con la durata")
    rf64 = os.path.join(folder, "rf64.wav")
    writer = rtad_record.WavWriter(rf64, 1, 16000, rf64=True)
    writer.writeframes(rtad_record.pcm_bytes([0.0, 0.25, -0.25, 0.0] * 40))
    writer.close()
    info = rtad_record.wav_info(rf64)
    check(info.get("frames") == 160, "lettura RF64")
    peak = rtad_record.wav_peak(rf64)
    check(0.24 <= peak <= 0.26, "picco RF64")
    raised = os.path.join(folder, "rf64-alto.wav")
    rtad_record.apply_peak_gain(rf64, raised, 2.0)
    peak2 = rtad_record.wav_peak(raised)
    check(peak2 > peak, "guadagno a pezzi")
    need = rtad_record.estimate_record_bytes(3600)
    check(need > 600 * 1024 * 1024, "un'ora stereo pesa oltre 600 MB")
    store = tempfile.mkdtemp()
    old_path = rtad_record.schedules_path
    rtad_record.schedules_path = lambda: os.path.join(store, "record_schedules.json")
    try:
        now = datetime(2026, 12, 21, 14, 0, 0)
        waiting = {
            "start": datetime(2026, 12, 21, 15, 0, 0),
            "end": datetime(2026, 12, 21, 15, 10, 0),
            "duration": 600,
            "daily": False,
            "source": "hear",
            "folder": r"D:\Prove",
        }
        missed = {
            "start": datetime(2026, 12, 21, 12, 0, 0),
            "end": datetime(2026, 12, 21, 12, 5, 0),
            "duration": 300,
            "daily": False,
        }
        daily = {
            "start": datetime(2026, 12, 20, 9, 0, 0),
            "end": datetime(2026, 12, 20, 9, 30, 0),
            "duration": 1800,
            "daily": True,
        }
        late = {
            "start": datetime(2026, 12, 21, 13, 50, 0),
            "end": datetime(2026, 12, 21, 14, 20, 0),
            "duration": 1800,
            "daily": False,
        }
        kept = rtad_record.settle_schedules([waiting, missed, daily, late], now)
        check(len(kept) == 3, "restano attesa, ritardo e ogni giorno")
        daily_kept = [item for item in kept if item.get("daily")]
        check(daily_kept and daily_kept[0]["start"].day == 22, "ogni giorno passa a domani")
        check(any(item.get("folder") == r"D:\Prove" for item in kept), "cartella conservata")
        rtad_record.save_schedules(kept)
        loaded = rtad_record.load_schedules(now)
        check(len(loaded) == 3, "rilette dal file")
        check(loaded[0]["start"].hour == 13, "prima quella già iniziata")
        check("Lascia in attesa" in rtad_record.INSTRUCTION, "chiusura lascia in attesa")
        check("Vuoi" not in rtad_record.MSG_ASK_CONTINUE, "domanda senza Vuoi")
        check("Continua" in rtad_record.MSG_ASK_CONTINUE, "chiusura chiede se continuare")
        check("Non continuare" in rtad_record.INSTRUCTION, "istruzione non continuare")
        check(
            "ferma e poi chiede se salvare quello che c'è" in rtad_record.MSG_ASK_CONTINUE,
            "non continuare ferma e salva quello che c'è",
        )
        source = open(rtad_record.__file__, encoding="utf-8").read()
        check("GetTopLevelWindows" in source, "un solo registratore anche se la lista perde la finestra")
        check(
            "MSG_ASK_CONTINUE" in source
            and "if self._scheduled_take:" in source
            and "self._retire_active_schedule()" in source,
            "chiusura chiede e poi toglie solo se non si continua",
        )
        check("def _halt_scheduled_take" in source, "non continuare ferma la presa")
        check(
            "if self._scheduled_take:" in source
            and "return" in source
            and "self._begin_scheduled()" in source,
            "presa già partita non riparte da sola",
        )
        check('label="Dopo"' in source, "domanda ascolto ha Dopo")
        check("_dialog_busy" in source, "finestra salva non fa ripartire la programmazione")
        check("def _modal_open" in source, "durante Salva il registratore non si riprende il fuoco")
        check("def _free_owner" in source, "dopo la domanda la finestra principale torna usabile")
        check("_save_dialog_open" in source, "una sola finestra Salva")
        check(
            "self._held = False" in source and "self._buttons()" in source,
            "dopo il salvataggio Salva si spegne subito",
        )
        check("-joint_stereo" in rtad_record._audio_out_args(".mp3"), "mp3 stereo distinto")
        check("def confirm_close_dialogs" in source, "chiudere RTAD passa dalle domande del registratore")
        check(
            "dialog._close()" in source and "return _living_dialog() is None" in source,
            "se il registratore resta, RTAD resta",
        )
        check("In corso:" in source, "riepilogo dice in corso quella già partita")
        check("def chosen_start" in source, "durata prevista dai campi, non dall'orologio con i millesimi")
        check(
            "quella in corso e ciò che è ancora in attesa" in rtad_record.INSTRUCTION,
            "istruzioni: riepilogo dice anche quella in corso",
        )
        check("def same_schedule" in source, "riepilogo riconosce la programmazione anche se l'oggetto è una copia")
        check("MSG_ASK_PLAY_FILE" in source, "ogni file salvato ha la sua domanda di ascolto")
        check(
            "Registrazione {name}." in rtad_record.MSG_ASK_PLAY_FILE
            and "{name} — Registratore audio" in source,
            "ogni domanda di ascolto porta il nome della registrazione",
        )
        check(
            "if self._schedule_end and datetime.now() >= self._schedule_end:" in source,
            "finita l'ora, la stessa programmazione non riparte",
        )
        check(
            "Per aggiungerne un'altra. Completa data, ora di inizio e ora di fine." in source
            and "{form_body}" not in source,
            "con programmazioni in elenco il riepilogo non ripete i campi",
        )
        check(
            "present_opened(frame)" in source and "if not self._modal_open():" in source,
            "la domanda di ascolto resta davanti e il registratore non se la riprende",
        )
        check(
            "def _ask_then_play(saved=path):" in source
            and "ask_play(self.speaker, _after_ask, saved)" in source,
            "dopo il salvataggio la domanda riceve il percorso del file",
        )
        check(
            "def _save_title" in source
            and "schedule_ordinal(peek_schedule_number())" in source
            and "commit_schedule_number()" in source,
            "la programmazione salvata prende Prima, Seconda, e il conto avanza",
        )
        check(
            "MSG_NO_PLAYER" in source and "if not opened:" in source,
            "se Ascolta subito non apre il riproduttore, lo dice",
        )
        addon = open(
            os.path.join(ROOT, "addon", "globalPlugins", "ricerca_testuale", "__init__.py"),
            encoding="utf-8",
        ).read()
        check(
            "self._record_open_player_now" in addon
            and "open_player = frame._record_open_player if frame is not None else None" not in addon,
            "all'avvio di NVDA Ascolta subito apre il riproduttore anche senza la finestra principale",
        )
    finally:
        rtad_record.schedules_path = old_path
        try:
            os.remove(os.path.join(store, "record_schedules.json"))
        except OSError:
            pass
        os.rmdir(store)
    for path in (first, second, united, long_path, rf64, raised):
        os.remove(path)
    os.rmdir(folder)
    print("TUTTE OK")


if __name__ == "__main__":
    main()
