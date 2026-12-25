# -*- coding: utf-8 -*-
"""Editor di testi semplici, come il Blocco note.

Anche Word, RTF, DOC e ODT si modificano in questa stessa finestra:
Sfoglia, cartella ricordata, Salva con nome e la domanda in chiusura.
La codifica non si sceglie: resta quella del documento.
Il file di partenza resta com'è finché non salvi.
Al salvataggio il corpo si riscrive in paragrafi semplici:
stili, link, allineamento e giustificazione non restano.
Non è il Word completo. L'operatore integrato viene dopo.
L'Installer registra RTAD tra le app; Sempre lo sceglie la persona.
Portable e Add-on non registrano.

Invio su un file lo apre qui. Un comando si lancia solo con Esegui,
dopo la conferma: così un .cmd non parte da solo aprendo l'elenco.
"""
import ctypes
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import zipfile
from ctypes import wintypes
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import wx

# Nella Standalone la voce del salvataggio aspetta quattro decimi.
# Nell'Add-on rtad_speak aspetta già: non si aggiunge un secondo attimo.
DELAY_SAVE_VOICE = False

try:
    import rtad_reading_mark as reading_marks
except Exception:
    reading_marks = None

PLAIN_EXT = ".txt"
OFFICE_READONLY_EXTS = (".docx", ".doc", ".rtf", ".odt")
_FILENAME_MAX = 255
_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}
# Testo semplice. .html resta il lettore di pagina. .rtad.txt resta il resoconto.
# Tutti i file non è un'estensione: il nome tiene quella scritta, anche .html.
SAVE_EXTS = (
    ".txt", ".log", ".csv", ".md", ".ini",
    ".cmd", ".bat", ".ps1", ".json", ".xml", ".py",
)
ANY_EXT = "*"
ENCODINGS = (
    ("utf-8", "UTF-8"),
    ("utf-8-sig", "UTF-8 con BOM"),
    ("cp1252", "ANSI (Windows)"),
    ("utf-16", "UTF-16"),
)
EXT_LABELS = (
    (".txt", "Testo .txt"),
    (".log", "Registro .log"),
    (".csv", "Tabella .csv"),
    (".md", "Markdown .md"),
    (".ini", "Impostazioni .ini"),
    (".cmd", "Comandi .cmd"),
    (".bat", "Batch .bat"),
    (".ps1", "PowerShell .ps1"),
    (".json", "JSON .json"),
    (".xml", "XML .xml"),
    (".py", "Python .py"),
    (ANY_EXT, "Tutti i file"),
)
RUN_EXTS = (".cmd", ".bat", ".ps1", ".py")

HINT = (
    "Editor di testo, come il Blocco note. "
    "Ctrl+T apre un altro editor vuoto, anche da qui. "
    "Quello in cui stai resta com'è. "
    "Alt+T, sulla finestra principale, resta Tutto il PC. Ctrl+T non è Alt+T. "
    "Ctrl+Tab passa all'editor successivo. Ctrl+Maiusc+Tab torna al precedente. "
    "Vale solo mentre sei già in RTAD. "
    "Un clic sulla finestra, o sulla sua icona nella barra di Windows, porta davanti quella. "
    "Alt+Tab resta quello di Windows. Ctrl+Tab non è Ctrl+T. "
    "Esc chiude solo questa finestra: se il testo non è cambiato, il file resta com'è; "
    "se è cambiato, resta la domanda. "
    "Scrivi nel riquadro. Invio va a capo. Ctrl+Z annulla l'ultima scrittura nel riquadro. "
    "Aprendo un file che c'è già, la cartella proposta è quella del file. "
    "Invio su Sfoglia, o un clic, ne propone un'altra. "
    "L'ultima cartella ricordata resta il punto di partenza per un file nuovo "
    "e per Salva con nome senza un file sotto. "
    "Salvare sul posto non la sostituisce. Salvare in un'altra cartella sì. "
    "Il nome del file resta entro 255 caratteri. "
    "Invio su Salva, o un clic, scrive in quella cartella, con la codifica e l'estensione scelte. "
    "Ctrl+S fa la stessa cosa. "
    "Invio su Salva con nome, o un clic, porta sul nome: si può cambiare, poi Salva. "
    "Il file di prima resta com'è. "
    "Codifica: UTF-8, UTF-8 con BOM, ANSI (Windows), UTF-16. "
    "Estensione: testo, log, csv, md, ini, cmd, bat, ps1, json, xml, py, oppure Tutti i file. "
    "Tutti i file: il nome può finire con l'estensione scritta, anche .html o .htm. "
    "Si salva il testo, con i tag. "
    "Il .html e lo .htm aperti dall'elenco restano il lettore di pagina. "
    "I resoconti .rtad.txt e .chat.txt restano nel lettore. "
    "Esegui resta solo su .cmd, .bat, .ps1 e .py. "
    "L'elenco delle estensioni non ha una voce HTML. "
    "Si salva il testo. Invio sul file, in elenco, lo apre qui e non lo lancia. "
    "Invio su Esegui, o un clic, lancia un comando .cmd, .bat, .ps1, oppure uno script .py. "
    "Prima chiede. Annulla non lo esegue. Resta aperta la finestra, così leggi l'esito. "
    "Invio su Copia testo, o un clic, copia il testo. Se c'è una selezione, copia quella. "
    "Invio su Incolla, o un clic, incolla gli appunti. "
    "Invio su Cerca, o un clic, oppure Ctrl+F, cerca nel testo. "
    "Invio su Trova successivo, o un clic, oppure F3, trova la parola dopo. "
    "Invio su Trova precedente, o un clic, oppure Maiusc+F3, trova la parola prima. "
    "Invio su Stampa, o un clic, oppure Ctrl+P, manda il testo alla stampante predefinita. "
    "Puoi scegliere «Microsoft Print to PDF» se serve un PDF. "
    "I punti di lettura sono quelli del lettore. Ctrl+B ne aggiunge uno, quanti ne vuoi. "
    "Si possono segnare anche prima di salvare: si scrivono sul file con Salva. "
    "Se chiudi senza salvare, quelli di questo testo senza nome non restano. "
    "Ctrl+Maiusc+B torna all'ultimo. "
    "Nell'elenco, frecce e Invio, oppure un doppio clic, vanno a quel punto. "
    "Un clic solo seleziona la riga. "
    "Invio su Elimina punto di lettura, o un clic, toglie quello selezionato. "
    "Non è il Segnalibro Ctrl+D, che salva un percorso. "
    "Chiudi, se il testo è cambiato, chiede: Salva e chiudi, Non salvare, oppure Annulla. "
    "Invio sul pulsante, o un clic. "
    "Se chiudi il programma e questo testo è cambiato, resta la stessa domanda. "
    "Salva e chiudi apre nome e cartella: si possono lasciare o cambiare. "
    "Word, RTF, DOC e ODT si modificano qui, come i file di testo. "
    "La cartella proposta è quella del file. "
    "Invio su Sfoglia, o un clic, ne propone un'altra. "
    "Il nome resta entro 255 caratteri. "
    "La codifica non si sceglie. "
    "Il file di partenza resta com'è finché non salvi su quel percorso. "
    "Un vecchio .doc si salva come .docx accanto; il .doc resta com'è. "
    "Se chiudi il programma e un testo è cambiato, anche uno solo, la domanda chiede. "
    "Se sono più di uno, li elenca tutti, poi si chiede uno per uno. "
    "Invio sul pulsante, o un clic. "
    "Al salvataggio i paragrafi si riscrivono, senza stili, link e allineamento. "
    "Alt+P legge lo Stato. Due volte di seguito lo copia. "
    "Un clic sull'etichetta Stato fa la stessa cosa."
)
OFFICE_HINT = (
    "Word, RTF, DOC e ODT si modificano nell'editor, come i file di testo. "
    "La cartella proposta è quella del file. "
    "Invio su Sfoglia, o un clic, ne propone un'altra. "
    "Il nome resta entro 255 caratteri. "
    "La codifica non si sceglie. "
    "Il file di partenza resta com'è finché non salvi su quel percorso. "
    "Invio sul pulsante Apri e modifica testo, o un clic, apre l'editor. "
    "Invio sul pulsante Apri in sola lettura, o un clic, "
    "apre una copia con l'app predefinita, senza scrivere qui. "
    "Al salvataggio i paragrafi si riscrivono, senza stili, link e allineamento. "
    "Non è il Word completo. "
    "Ctrl+Tab passa all'editor successivo. Ctrl+Maiusc+Tab torna al precedente. "
    "Vale solo mentre sei già in RTAD. "
    "Un clic sulla finestra, o sulla sua icona nella barra di Windows, porta davanti quella. "
    "Alt+Tab resta quello di Windows."
)
DEFAULT_APPS_MSG = (
    "Apro le impostazioni di Windows per le app predefinite. "
    "Lì c'è un solo RTAD: Ricerca Testuale Accesso Digitale. "
    "Puoi sceglierlo per i testi, i documenti Word e RTF e i fogli .xlsx: "
    "Sempre, oppure Solo una volta da Apri con. "
    "Il .txt si modifica qui, come nel Blocco note. "
    "Word, RTF, DOC e ODT si modificano nell'editor. "
    "Il file di partenza resta com'è finché non salvi. "
    "In sola lettura con l'app predefinita: voce dedicata nel menu. "
    "Vale per la Standalone installata. Portable e Add-on non registrano l'associazione."
)
MSG_STATUS_COPIED = "Stato copiato."
_ASK = (
    "Il testo è cambiato. "
    "Salva e chiudi scrive il file. "
    "Non salvare chiude senza scrivere. "
    "Annulla resta qui. "
    "Invio sul pulsante, o un clic."
)

_frames = []


def is_kept_report(path: str) -> bool:
    """Resoconto o conversazione. Finisce in .txt, e resta nel lettore."""
    name = os.path.basename(path or "").lower()
    return name.endswith(".rtad.txt") or name.endswith(".chat.txt")


MSG_EDIT_REPORT = (
    "Modifica il testo nell'editor. "
    "Questo resoconto resta com'è finché non lo riapri. "
    "Invio su Salva, o un clic, scrive il file. "
    "Se annulli, il file resta com'è. "
    "Il glossario è il pulsante Glossario, lo stesso di Strumenti."
)

MSG_REPORT_KEYS = (
    "Ctrl+T apre un editor vuoto. Questo resoconto resta com'è. "
    "Invio sul pulsante Modifica testo, o un clic, apre il testo nell'editor. "
    "Invio sul pulsante Glossario, o un clic, apre il glossario, lo stesso di Strumenti. "
    "Qui non si scrive: il file resta com'è finché non salvi nell'editor."
)


def report_open_sentence() -> str:
    """Stessa frase a voce e a schermo. Il file sul disco non si riscrive qui."""
    return (
        "Apro il resoconto, con la trascrizione. "
        "Il file sul disco resta com'è."
    )


def is_plain_editable(path: str) -> bool:
    """Testo semplice da scrivere. I resoconti e la pagina HTML restano nel lettore."""
    name = os.path.basename(path or "").lower()
    if is_kept_report(name):
        return False
    return os.path.splitext(name)[1] in SAVE_EXTS


def is_runnable(path: str) -> bool:
    """Comando o script. Si lancia solo con Esegui, non aprendo il file."""
    return os.path.splitext(path or "")[1].lower() in RUN_EXTS


def offer_open_sentence(path: str) -> str:
    """Stessa frase a voce e a schermo, quando il file entra in elenco."""
    if is_runnable(path):
        return (
            "Apri ora questo file nell'editor? "
            "Si legge e si può modificare. "
            "Invio sul file, in elenco, lo apre qui e non lo lancia. "
            "Poi Invio su Esegui, o un clic, lo lancia dopo la conferma. "
            "Invio sul pulsante Sì, oppure un clic."
        )
    return (
        "Apri ora questo testo nell'editor? "
        "Si può scrivere, come nel Blocco note. "
        "Invio sul pulsante Sì, oppure un clic."
    )


def find_span(body: str, query: str, start: int, backward: bool):
    """(posizione, riparte, è la stessa). -1 se la parola non c'è."""
    body = body or ""
    query = query or ""
    if not query:
        return -1, False, False
    low = body.lower()
    needle = query.lower()
    length = len(body)
    start = max(0, min(int(start or 0), length))
    if backward:
        found = low.rfind(needle, 0, start)
        if found >= 0:
            return found, False, False
        found = low.rfind(needle)
        if found < 0:
            return -1, False, False
        return found, True, found == start
    found = low.find(needle, start)
    if found >= 0:
        return found, False, False
    if start <= 0:
        return -1, False, False
    found = low.find(needle)
    if found < 0:
        return -1, False, False
    return found, True, found + len(needle) == start


def _windows_console_exe(name: str) -> str:
    """Percorso con system32 minuscolo, come il titolo del doppio clic.

    Se si lancia solo cmd.exe, Windows mette SYSTEM32 maiuscolo nel titolo
    e NVDA fa lo spelling. Il doppio clic usa system32 minuscolo.
    """
    root = os.environ.get("WINDIR") or os.environ.get("SystemRoot") or ""
    if not root:
        return name
    if name == "cmd.exe":
        full = os.path.join(root, "system32", "cmd.exe")
    elif name == "powershell.exe":
        full = os.path.join(
            root, "system32", "WindowsPowerShell", "v1.0", "powershell.exe"
        )
    else:
        return name
    return full if os.path.isfile(full) else name


_CONSOLE_CLASSES = (
    "CASCADIA_HOSTING_WINDOW_CLASS",
    "ConsoleWindowClass",
)


def console_windows():
    """Finestre nere visibili: Terminale di Windows oppure console classica."""
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def _each(hwnd, _lp):
        if not user32.IsWindowVisible(hwnd):
            return True
        cls = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, cls, 256)
        if cls.value not in _CONSOLE_CLASSES:
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        found.append((int(hwnd), buf.value or ""))
        return True

    user32.EnumWindows(_each, 0)
    return found


def pick_started_console(before, path: str, now=None):
    """La finestra appena aperta da Esegui. Prima cerca il percorso nel titolo."""
    seen = {int(hwnd) for hwnd, _title in (before or [])}
    windows = console_windows() if now is None else list(now)
    needle = os.path.normpath(path or "").lower()
    base = os.path.basename(path or "").lower()
    for hwnd, title in windows:
        low = (title or "").lower()
        if needle and needle in low:
            return int(hwnd)
        if base and base in low and int(hwnd) not in seen:
            return int(hwnd)
    for hwnd, _title in windows:
        if int(hwnd) not in seen:
            return int(hwnd)
    return 0


def front_console(hwnd) -> bool:
    """Porta davanti la finestra nera, così NVDA la legge."""
    if not hwnd:
        return False
    user32 = ctypes.windll.user32
    try:
        user32.ShowWindow(int(hwnd), 9)
        user32.SetForegroundWindow(int(hwnd))
    except Exception:
        return False
    try:
        return int(user32.GetForegroundWindow() or 0) == int(hwnd)
    except Exception:
        return False


def run_command(path: str, python_exe: str) -> list:
    """Argomenti per lanciare il file in una finestra che resta aperta."""
    ext = os.path.splitext(path or "")[1].lower()
    if ext in (".cmd", ".bat"):
        return [_windows_console_exe("cmd.exe"), "/k", path]
    if ext == ".ps1":
        return [
            _windows_console_exe("powershell.exe"),
            "-NoExit",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            path,
        ]
    if ext == ".py":
        if python_exe == "py":
            return ["py", "-3", path]
        return [python_exe, path]
    return []


def marks_dir() -> str:
    """Stessa cartella dei punti di lettura del lettore."""
    root = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "RTAD")
    try:
        os.makedirs(root, exist_ok=True)
    except OSError:
        pass
    return root


def text_is_dirty(saved: str, current: str) -> bool:
    """Vero se il testo è cambiato. Gli a capo di Windows non contano da soli."""

    def _norm(value: str) -> str:
        return (value or "").replace("\r\n", "\n").replace("\r", "\n")

    return _norm(saved) != _norm(current)


def _valid_written_ext(ext: str) -> bool:
    """Estensione scritta nel nome, anche .html o .htm. Non è una voce dell'elenco."""
    return bool(ext) and len(ext) <= 12 and re.fullmatch(r"\.[A-Za-z0-9]+", ext) is not None


def clamp_filename(name: str, keep_ext: str = "", any_ext: bool = False) -> tuple:
    """Nome di Windows, estensione compresa, entro 255. (nome, accorciato).

    Tutti i file tiene l'estensione scritta, anche .html o .htm, e non ne inventa una.
    """
    raw = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", (name or "").strip())
    raw = re.sub(r"\s+", " ", raw).strip(" .")
    if not raw:
        raw = "Senza nome.txt"
    stem, ext = os.path.splitext(raw)
    kept = (keep_ext or "").lower()
    if kept and not kept.startswith("."):
        kept = "." + kept
    allowed = set(SAVE_EXTS) | set(OFFICE_READONLY_EXTS)
    if any_ext:
        if _valid_written_ext(ext):
            ext = ext.lower()
        else:
            stem = raw
            ext = ""
    else:
        written = ext.lower() if _valid_written_ext(ext) else ""
        if kept in allowed and (not written or written not in allowed):
            if kept in OFFICE_READONLY_EXTS or not written:
                ext = kept
            else:
                ext = written
        elif written:
            ext = written
        if not ext or not _valid_written_ext(ext):
            stem = raw
            ext = kept if kept in allowed else ".txt"
        ext = ext.lower()
    stem = stem.strip(" .") or "Senza nome"
    if stem.upper() in _RESERVED:
        stem = stem + "_"
    shortened = False
    if len(stem) + len(ext) > _FILENAME_MAX:
        room = _FILENAME_MAX - len(ext)
        stem = stem[:room].rstrip(" .") or "Senza nome"
        shortened = True
    return stem + ext, shortened


def _prefs_file() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "RTAD")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        pass
    return os.path.join(folder, "textedit.json")


def default_folder() -> str:
    home = os.path.expanduser("~")
    docs = os.path.join(home, "Documents")
    if os.path.isdir(docs):
        return docs
    return home


def last_folder() -> str:
    """La cartella dell'ultimo testo salvato qui. Non è quella della dettatura."""
    try:
        with open(_prefs_file(), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        data = {}
    folder = str((data or {}).get("folder") or "")
    if folder and os.path.isdir(folder):
        return folder
    return default_folder()


def remember_folder(path: str) -> None:
    folder = path if path and os.path.isdir(path) else os.path.dirname(path or "")
    if not folder or not os.path.isdir(folder):
        return
    try:
        with open(_prefs_file(), "w", encoding="utf-8") as handle:
            json.dump({"folder": folder}, handle, ensure_ascii=False, indent=2)
    except OSError:
        pass


def proposed_folder(path: str) -> str:
    """File che c'è già: la sua cartella. Senza file: l'ultima ricordata."""
    if path and os.path.isfile(path):
        folder = os.path.dirname(os.path.abspath(path))
        if folder and os.path.isdir(folder):
            return folder
    return last_folder()


def _paths_equal(a: str, b: str) -> bool:
  both_empty = not (a or "").strip() and not (b or "").strip()
  if both_empty:
    return True
  try:
    left = os.path.normcase(os.path.normpath((a or "").strip()))
    right = os.path.normcase(os.path.normpath((b or "").strip()))
  except (OSError, ValueError):
    return (a or "").strip() == (b or "").strip()
  return left == right


def should_remember_save(saved_path: str, previous_path: str) -> bool:
    """Salvare sul posto non sostituisce l'ultima cartella. Un'altra cartella sì.

    Senza un file sotto, la cartella del salvataggio diventa quella ricordata.
    """
    saved_dir = os.path.dirname(os.path.abspath(saved_path or ""))
    if not saved_dir or not os.path.isdir(saved_dir):
        return False
    previous = (previous_path or "").strip()
    if previous:
        origin = os.path.dirname(os.path.abspath(previous))
        if origin and os.path.normcase(saved_dir) == os.path.normcase(origin):
            return False
    return True


def is_office_readonly(path: str) -> bool:
    ext = os.path.splitext(path or "")[1].lower()
    return ext in OFFICE_READONLY_EXTS


def is_office_editable(path: str) -> bool:
    """Word, RTF, DOC e ODT nell'editor. Il file di partenza resta finché non salvi."""
    return is_office_readonly(path)


_OLE_MAGIC = b"\xD0\xCF\x11\xE0"
_ZIP_MAGIC = b"PK\x03\x04"
_MAX_OFFICE_XML = 50 * 1024 * 1024
_CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" '
    'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    "</Types>"
)
_ROOT_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" '
    'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
    'Target="word/document.xml"/>'
    "</Relationships>"
)
_DOC_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'
)


def _xml_local(tag: str) -> str:
    return (tag or "").rsplit("}", 1)[-1]


def _read_head(path: str, size: int = 4) -> bytes:
    with open(path, "rb") as handle:
        return handle.read(size)


def _load_docx_text(path: str) -> str:
    if _read_head(path) != _ZIP_MAGIC:
        return ""
    with zipfile.ZipFile(path) as archive:
        try:
            info = archive.getinfo("word/document.xml")
        except KeyError:
            return ""
        if info.file_size > _MAX_OFFICE_XML:
            return ""
        raw = archive.read("word/document.xml")
    if len(raw) > _MAX_OFFICE_XML:
        raw = raw[:_MAX_OFFICE_XML]
    tree = ET.fromstring(raw)
    parts = []
    for node in tree.iter():
        if _xml_local(node.tag) == "p":
            bits = []
            for bit in node.iter():
                if _xml_local(bit.tag) == "t" and bit.text:
                    bits.append(bit.text)
            line = "".join(bits).strip()
            if line:
                parts.append(line)
    return "\n".join(parts)


def _load_odt_text(path: str) -> str:
    if _read_head(path) != _ZIP_MAGIC:
        return ""
    with zipfile.ZipFile(path) as archive:
        try:
            raw = archive.read("content.xml")
        except KeyError:
            return ""
    if len(raw) > _MAX_OFFICE_XML:
        raw = raw[:_MAX_OFFICE_XML]
    tree = ET.fromstring(raw)
    parts = []
    for node in tree.iter():
        if _xml_local(node.tag) in ("h", "p"):
            line = "".join(node.itertext()).strip()
            if line:
                parts.append(line)
    return "\n".join(parts)


def _load_rtf_text(path: str) -> str:
    with open(path, "rb") as handle:
        raw = handle.read()
    for enc in ("utf-8", "cp1252", "latin1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            text = ""
    else:
        text = raw.decode("latin1", errors="replace")
    text = text.replace("\\par", "\n").replace("\\line", "\n")
    text = re.sub(r"\\[a-z]+-?\d*\s?", "", text, flags=re.I)
    text = text.replace("{", "").replace("}", "")
    return _normalize_newlines(text)


def _load_doc_text(path: str) -> str:
    with open(path, "rb") as handle:
        data = handle.read(25_000_000)
    if not data.startswith(_OLE_MAGIC):
        return ""
    chunks = []
    buf = []
    i = 0
    size = len(data)
    while i < size - 1:
        lo, hi = data[i], data[i + 1]
        if hi == 0 and 32 <= lo < 127:
            buf.append(chr(lo))
            i += 2
            continue
        if hi == 0 and lo in (10, 13):
            if buf:
                chunks.append("".join(buf))
                buf = []
            i += 2
            continue
        if len(buf) >= 6:
            chunks.append("".join(buf))
        buf = []
        i += 1
    if len(buf) >= 6:
        chunks.append("".join(buf))
    seen = set()
    lines = []
    for chunk in chunks:
        chunk = " ".join(chunk.split())
        if len(chunk) < 4 or chunk in seen:
            continue
        seen.add(chunk)
        lines.append(chunk)
    return "\n".join(lines)


def load_office(path: str):
    """Testo estratto, codifica fittizia, a capo del file."""
    ext = os.path.splitext(path or "")[1].lower()
    if ext == ".docx":
        text = _load_docx_text(path)
    elif ext == ".odt":
        text = _load_odt_text(path)
    elif ext == ".rtf":
        text = _load_rtf_text(path)
    elif ext == ".doc":
        text = _load_doc_text(path)
    else:
        text = ""
    return _normalize_newlines(text or ""), "utf-8", "\r\n"


def _docx_xml(text: str) -> bytes:
    paras = []
    for line in (text or "").split("\n"):
        esc = escape(line)
        if esc:
            paras.append(
                f'<w:p><w:r><w:t xml:space="preserve">{esc}</w:t></w:r></w:p>'
            )
        else:
            paras.append("<w:p/>")
    body = "".join(paras)
    payload = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    return payload.encode("utf-8")


def _write_min_docx(path: str, document_xml: bytes) -> None:
    folder = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("[Content_Types].xml", _CONTENT_TYPES)
            archive.writestr("_rels/.rels", _ROOT_RELS)
            archive.writestr("word/_rels/document.xml.rels", _DOC_RELS)
            archive.writestr("word/document.xml", document_xml)
        os.replace(tmp, path)
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _save_docx(path: str, text: str) -> None:
    """Riscrive il corpo in paragrafi semplici.

    Le altre parti dello zip, se ci sono, restano.
    Grassetto, link, allineamento e giustificazione del corpo non restano:
    non è il Word completo. L'operatore integrato viene dopo.
    """
    xml = _docx_xml(text)
    if zipfile.is_zipfile(path):
        folder = os.path.dirname(path) or "."
        fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
        os.close(fd)
        try:
            with zipfile.ZipFile(path, "r") as src, zipfile.ZipFile(
                tmp, "w", zipfile.ZIP_DEFLATED
            ) as dst:
                for item in src.infolist():
                    if item.filename == "word/document.xml":
                        dst.writestr(item, xml)
                    else:
                        dst.writestr(item, src.read(item.filename))
            os.replace(tmp, path)
        except Exception:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise
    else:
        _write_min_docx(path, xml)


def _save_odt(path: str, text: str) -> None:
    """Riscrive i paragrafi del corpo. Gli stili del testo non restano."""
    if not zipfile.is_zipfile(path):
        raise OSError("Formato ODT non riconosciuto.")
    with zipfile.ZipFile(path, "r") as src:
        try:
            content = src.read("content.xml")
        except KeyError as exc:
            raise OSError("Manca content.xml.") from exc
        other = [
            (item.filename, src.read(item.filename))
            for item in src.infolist()
            if item.filename != "content.xml"
        ]
    if len(content) > _MAX_OFFICE_XML:
        content = content[:_MAX_OFFICE_XML]
    tree = ET.fromstring(content)
    body = None
    for node in tree.iter():
        if _xml_local(node.tag) == "body":
            body = node
            break
    if body is None:
        raise OSError("Corpo ODT non trovato.")
    for child in list(body):
        body.remove(child)
    ns = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    for line in (text or "").split("\n"):
        el = ET.SubElement(
            body,
            f"{{{ns}}}p",
        )
        el.text = line
    new_xml = ET.tostring(tree, encoding="utf-8", xml_declaration=True)
    folder = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
            dst.writestr("content.xml", new_xml)
            for name, data in other:
                dst.writestr(name, data)
        os.replace(tmp, path)
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _save_rtf(path: str, text: str) -> None:
    """Riscrive un RTF semplice. Il grassetto e l'allineamento di prima non restano."""
    escaped = (text or "").replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
    body = escaped.replace("\n", "\\par\n")
    payload = "{\\rtf1\\ansi\\deff0 " + body + "}"
    with open(path, "wb") as handle:
        handle.write(payload.encode("cp1252", errors="replace"))


def save_office(path: str, text: str) -> tuple:
    """Scrive il file. Ritorna (percorso scritto, nota extra)."""
    ext = os.path.splitext(path or "")[1].lower()
    extra = ""
    target = path
    if ext == ".doc":
        target = os.path.splitext(path)[0] + ".docx"
        extra = "Il file .doc di partenza resta com'è. Scritto il .docx accanto."
        _save_docx(target, text)
    elif ext == ".docx":
        _save_docx(path, text)
    elif ext == ".odt":
        _save_odt(path, text)
    elif ext == ".rtf":
        _save_rtf(path, text)
    else:
        raise OSError("Formato non supportato.")
    return os.path.normpath(target), extra


def _normalize_newlines(text: str) -> str:
    return (text or "").replace("\r\n", "\n").replace("\r", "\n")


def load_plain(path: str):
    """Testo, codifica da riscrivere, a capo del file."""
    with open(path, "rb") as handle:
        raw = handle.read()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        text = raw.decode("utf-16")
        enc = "utf-16"
    elif raw.startswith(b"\xef\xbb\xbf"):
        text = raw.decode("utf-8-sig")
        enc = "utf-8-sig"
    else:
        enc = "utf-8"
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            try:
                text = raw.decode("cp1252")
                enc = "cp1252"
            except UnicodeDecodeError:
                text = raw.decode("utf-8", errors="replace")
                enc = "utf-8"
    newline = "\r\n" if "\r\n" in text else "\n"
    return _normalize_newlines(text), enc, newline


def encode_plain(text: str, encoding: str, newline: str):
    """Byte, codifica usata, e se si è passati a UTF-8."""
    body = _normalize_newlines(text)
    if newline == "\r\n":
        body = body.replace("\n", "\r\n")
    enc = encoding or "utf-8"
    try:
        return body.encode(enc), enc, False
    except UnicodeEncodeError:
        return body.encode("utf-8"), "utf-8", True


def save_plain(path: str, text: str, encoding: str, newline: str):
    """Scrive il file. (codifica usata, passato a UTF-8)."""
    data, used, fell_back = encode_plain(text, encoding, newline)
    folder = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp, path)
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return used, fell_back


def readonly_copy(path: str, folder: str = "") -> str:
    """Copia in sola lettura. Il file di partenza non si tocca."""
    dest_dir = folder or os.path.join(tempfile.gettempdir(), "RTAD_sola_lettura")
    os.makedirs(dest_dir, exist_ok=True)
    stem, ext = os.path.splitext(os.path.basename(path))
    dest = os.path.join(dest_dir, f"{stem}-sola-lettura{ext}")
    if os.path.exists(dest):
        dest = os.path.join(
            dest_dir, f"{stem}-sola-lettura-{int(time.time())}{ext}"
        )
    shutil.copy2(path, dest)
    try:
        os.chmod(dest, stat.S_IREAD)
    except OSError:
        pass
    if sys.platform == "win32":
        try:
            ctypes_set = __import__("ctypes").windll.kernel32.SetFileAttributesW
            ctypes_set(dest, 0x01)
        except Exception:
            pass
    return dest


def readonly_sentence(path: str, copy_path: str) -> str:
    name = os.path.basename(path)
    return (
        f"Apro «{name}» in sola lettura con l'app predefinita. "
        "Il file di partenza resta com'è. "
        f"La copia è in {copy_path}."
    )


def open_readonly_default(path: str):
    """Apre la copia. (ok, frase)."""
    if not path or not os.path.isfile(path):
        return False, "File non disponibile."
    try:
        dest = readonly_copy(path)
        if sys.platform == "win32":
            os.startfile(dest)  # noqa: S606 — app predefinita di Windows
        else:
            return False, "L'app predefinita si apre su Windows."
    except Exception as exc:
        return False, f"Non riesco ad aprire in sola lettura: {exc}"
    return True, readonly_sentence(path, dest)


def open_default_apps():
    """Apre le impostazioni di Windows. (ok, frase)."""
    if sys.platform != "win32":
        return False, "Le app predefinite di Windows si aprono su Windows."
    try:
        os.startfile("ms-settings:defaultapps")  # noqa: S606
        return True, DEFAULT_APPS_MSG
    except Exception:
        try:
            import subprocess

            subprocess.Popen(
                ["cmd", "/c", "start", "", "ms-settings:defaultapps"],
                shell=False,
            )
            return True, DEFAULT_APPS_MSG
        except Exception as exc:
            return False, f"Non riesco ad aprire le impostazioni di Windows: {exc}"


def _line_pos(text: str, line_number) -> int:
    try:
        number = int(line_number)
    except (TypeError, ValueError):
        return 0
    if number < 1:
        return 0
    lines = (text or "").split("\n")
    index = min(number, len(lines)) - 1
    pos = 0
    for i in range(index):
        pos += len(lines[i]) + 1
    return pos


class TextEditorFrame(wx.Frame):
    """Finestra a sé. La principale resta utilizzabile."""

    def __init__(self, speak, path="", line_number=None):
        self.speaker = speak or (lambda *_a, **_k: None)
        self.path = os.path.normpath(path) if path else ""
        self.encoding = "utf-8"
        self.newline = "\r\n" if sys.platform == "win32" else "\n"
        self._saved = ""
        self._asking = False
        self._last_status_at = 0.0
        self._status_armed = False
        name = os.path.basename(self.path) if self.path else "Senza nome"
        super().__init__(
            None,
            title=f"Editor di testo — {name}",
            size=(1120, 860),
            style=wx.DEFAULT_FRAME_STYLE,
        )
        self._rtad_frame = True
        self._find_query = ""
        self._filling = False
        self._mark_rows = []
        self.lst_marks = None
        self._draft = {"resume_id": "", "items": []}
        self._last_saved_phrase = ""
        self._save_say_token = 0
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)
        hint = wx.StaticText(panel, label=HINT)
        hint.Wrap(1080)
        vbox.Add(hint, 0, wx.ALL | wx.EXPAND, 8)
        self.status = wx.StaticText(panel, label="Stato.")
        self.status.SetName("Stato")
        self.status.Bind(wx.EVT_LEFT_UP, self._on_status_click)
        self.status.Bind(wx.EVT_LEFT_DCLICK, self._on_status_click)
        vbox.Add(self.status, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)

        row_dir = wx.BoxSizer(wx.HORIZONTAL)
        lbl_dir = wx.StaticText(panel, label="Cartella")
        row_dir.Add(lbl_dir, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self.txt_folder = wx.TextCtrl(panel, value=last_folder())
        self.txt_folder.SetName("Cartella")
        row_dir.Add(self.txt_folder, 1, wx.EXPAND | wx.RIGHT, 6)
        btn_browse = wx.Button(panel, label="Sfoglia")
        btn_browse.Bind(wx.EVT_BUTTON, self.on_browse)
        row_dir.Add(btn_browse, 0)
        vbox.Add(row_dir, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        row_name = wx.BoxSizer(wx.HORIZONTAL)
        row_name.Add(
            wx.StaticText(panel, label="Nome"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.txt_name = wx.TextCtrl(panel, value="Senza nome.txt")
        self.txt_name.SetName("Nome del file")
        self.txt_name.Bind(wx.EVT_KILL_FOCUS, self._on_name_leave)
        row_name.Add(self.txt_name, 1, wx.EXPAND)
        vbox.Add(row_name, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        row_kind = wx.BoxSizer(wx.HORIZONTAL)
        self.lbl_enc = wx.StaticText(panel, label="Codifica")
        row_kind.Add(
            self.lbl_enc,
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.choice_enc = wx.Choice(panel, choices=[label for _enc, label in ENCODINGS])
        self.choice_enc.SetName("Codifica")
        self.choice_enc.SetSelection(0)
        self.choice_enc.Bind(wx.EVT_CHOICE, self._on_encoding)
        row_kind.Add(self.choice_enc, 0, wx.RIGHT, 12)
        self.lbl_ext = wx.StaticText(panel, label="Estensione")
        row_kind.Add(
            self.lbl_ext,
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self.choice_ext = wx.Choice(panel, choices=[label for _ext, label in EXT_LABELS])
        self.choice_ext.SetName("Estensione")
        self.choice_ext.SetSelection(0)
        self.choice_ext.Bind(wx.EVT_CHOICE, self._on_extension)
        row_kind.Add(self.choice_ext, 0)
        vbox.Add(row_kind, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        self.text = wx.TextCtrl(panel, style=wx.TE_MULTILINE)
        self.text.SetName("Testo")
        vbox.Add(self.text, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        if reading_marks is not None:
            vbox.Add(
                wx.StaticText(panel, label="Punti di lettura"),
                0,
                wx.LEFT | wx.RIGHT,
                8,
            )
            self.lst_marks = wx.ListBox(panel, style=wx.LB_SINGLE)
            self.lst_marks.SetName("Punti di lettura")
            self.lst_marks.SetMinSize((-1, 72))
            self.lst_marks.Bind(wx.EVT_LISTBOX_DCLICK, self.on_mark_go)
            vbox.Add(self.lst_marks, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        for label, handler in (
            ("Salva", self.on_save),
            ("Salva con nome", self.on_save_as),
            ("Copia testo", self.on_copy),
            ("Incolla", self.on_paste),
            ("Stampa", self.on_print),
            ("Esegui", self.on_run),
        ):
            button = wx.Button(panel, label=label)
            button.Bind(wx.EVT_BUTTON, handler)
            row.Add(button, 0, wx.ALL, 5)
        btn_close = wx.Button(panel, label="Chiudi (ESC)")
        btn_close.Bind(wx.EVT_BUTTON, lambda e: self.Close())
        row.Add(btn_close, 0, wx.ALL, 5)
        vbox.Add(row, 0, wx.ALIGN_CENTER | wx.LEFT | wx.RIGHT, 5)
        row_find = wx.BoxSizer(wx.HORIZONTAL)
        for label, handler in (
            ("Cerca", self.on_find),
            ("Trova successivo", self.on_find_next),
            ("Trova precedente", self.on_find_prev),
            ("Segna punto di lettura", self.on_save_mark),
            ("Riprendi ultimo punto", self.on_resume_mark),
            ("Elimina punto di lettura", self.on_delete_mark),
        ):
            button = wx.Button(panel, label=label)
            button.Bind(wx.EVT_BUTTON, handler)
            row_find.Add(button, 0, wx.ALL, 5)
        vbox.Add(row_find, 0, wx.ALIGN_CENTER | wx.ALL, 5)
        panel.SetSizer(vbox)
        self.SetMinSize((1120, 860))
        self.SetSize((1120, 860))
        self.Centre()
        self.text.Bind(wx.EVT_TEXT, self._on_text)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_char)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Bind(wx.EVT_ACTIVATE, self._on_activate)
        self._loading = False
        if self not in _frames:
            _frames.append(self)
        self._load(line_number)
        self.Show()
        self.text.SetFocus()

    def _office_open(self) -> bool:
        path = self.path or ""
        try:
            named = self.txt_name.GetValue() or ""
        except Exception:
            named = ""
        return is_office_editable(path) or is_office_editable(named)

    def _show_plain_kind(self, show: bool) -> None:
        """Word, RTF, DOC e ODT non chiedono la codifica."""
        for widget in (
            getattr(self, "lbl_enc", None),
            getattr(self, "choice_enc", None),
            getattr(self, "lbl_ext", None),
            getattr(self, "choice_ext", None),
        ):
            if widget is None:
                continue
            try:
                widget.Show(bool(show))
            except Exception:
                pass
        try:
            self.Layout()
        except Exception:
            pass

    def _on_name_leave(self, event):
        event.Skip()
        if getattr(self, "_filling", False):
            return
        keep = ""
        if self._office_open():
            keep = os.path.splitext(self.path or "")[1]
        name, shortened = clamp_filename(
            self.txt_name.GetValue(), keep, any_ext=self._any_ext()
        )
        if name != (self.txt_name.GetValue() or ""):
            self.txt_name.ChangeValue(name)
        if not self._office_open() and not self._any_ext():
            _stem, ext = os.path.splitext(name)
            self._select_extension(ext or ".txt")
        if shortened:
            self._say("Il nome resta entro 255 caratteri.")

    def _dirty(self) -> bool:
        try:
            return text_is_dirty(self._saved, self.text.GetValue())
        except Exception:
            return False

    def _on_text(self, event):
        event.Skip()
        if getattr(self, "_loading", False):
            return
        if self._dirty():
            self.status.SetLabel("Testo modificato, non ancora salvato.")

    def _say(self, phrase: str) -> None:
        phrase = (phrase or "").strip() or "Stato."
        try:
            self.status.SetLabel(phrase)
            self.status.Wrap(1080)
        except Exception:
            pass
        try:
            self.speaker(phrase)
        except Exception:
            pass

    def _announce_save(self, phrase: str) -> None:
        """A schermo subito, con tutto il percorso. Nella Standalone la voce dopo quattro decimi."""
        phrase = (phrase or "").strip()
        if not phrase:
            return
        self._last_saved_phrase = phrase
        try:
            self.status.SetLabel(phrase)
            self.status.SetName("Esito salvataggio")
            self.status.Wrap(1080)
        except Exception:
            pass
        speaker = self.speaker
        if DELAY_SAVE_VOICE:
            token = int(self._save_say_token or 0) + 1
            self._save_say_token = token

            def later(expected=token, text=phrase, say=speaker, holder=self):
                try:
                    current = getattr(holder, "_save_say_token", expected)
                except Exception:
                    current = expected
                if current != expected:
                    return
                try:
                    say(text)
                except Exception:
                    pass

            wx.CallLater(400, later)
            return
        try:
            speaker(phrase)
        except Exception:
            pass

    def _show_saved_elsewhere(self) -> None:
        """Se l'editor si chiude, la frase resta sulla finestra che rimane aperta."""
        phrase = (self._last_saved_phrase or "").strip()
        if not phrase:
            return
        try:
            windows = list(wx.GetTopLevelWindows())
        except Exception:
            return
        for window in windows:
            if window is self:
                continue
            field = getattr(window, "txt_status_progress", None)
            if field is None:
                continue
            try:
                field.SetValue(phrase)
            except Exception:
                try:
                    field.SetLabel(phrase)
                except Exception:
                    pass

    def _status_text(self) -> str:
        try:
            return (self.status.GetLabel() or "").strip() or "Stato."
        except Exception:
            return "Stato."

    def _on_status_click(self, event):
        self._status_key(from_key=False)
        event.Skip()

    def _status_key(self, from_key: bool) -> None:
        now = time.time()
        phrase = self._status_text()
        elapsed = now - self._last_status_at if self._last_status_at else 999.0
        second = from_key and self._status_armed and elapsed <= 1.2
        clicked_twice = (
            not from_key and self._last_status_at and elapsed <= 1.2
        )
        if second or clicked_twice:
            self._copy_status(phrase)
            return
        self._last_status_at = now
        self._status_armed = bool(from_key)
        self._say(phrase)

    def _copy_status(self, phrase: str) -> None:
        if wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(phrase))
            wx.TheClipboard.Close()
        self._last_status_at = 0.0
        self._status_armed = False
        self._say(phrase + " " + MSG_STATUS_COPIED)

    def _enter_at_end(self) -> bool:
        """Vero se il cursore è già in fondo, senza una selezione."""
        try:
            start, end = self.text.GetSelection()
        except Exception:
            return False
        if start != end:
            return False
        try:
            last = int(self.text.GetLastPosition())
            point = int(self.text.GetInsertionPoint())
        except Exception:
            return False
        return last >= 0 and point >= last

    def _on_char(self, event):
        key = event.GetKeyCode()
        if key == wx.WXK_ESCAPE and not event.ControlDown() and not event.AltDown():
            try:
                focus = wx.Window.FindFocus()
                top = focus.GetTopLevelParent() if focus is not None else None
            except Exception:
                top = None
            if top is not None and top is not self:
                event.Skip()
                return
            self.Close()
            return
        if key == ord("S") and event.ControlDown() and not event.AltDown():
            self.on_save()
            return
        if key in (ord("F"), ord("f")) and event.ControlDown() and not event.AltDown():
            self.on_find()
            return
        if key in (ord("P"), ord("p")) and event.ControlDown() and not event.AltDown():
            self.on_print()
            return
        if key in (ord("B"), ord("b")) and event.ControlDown() and not event.AltDown():
            if event.ShiftDown():
                self.on_resume_mark()
            else:
                self.on_save_mark()
            return
        if (
            key in (ord("T"), ord("t"))
            and event.ControlDown()
            and not event.AltDown()
            and not event.ShiftDown()
        ):
            open_editor(self, self.speaker, "")
            return
        if key == wx.WXK_F3 and not event.ControlDown() and not event.AltDown():
            if event.ShiftDown():
                self.on_find_prev()
            else:
                self.on_find_next()
            return
        if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            focus = wx.Window.FindFocus()
            if self.lst_marks is not None and focus is self.lst_marks:
                self.on_mark_go()
                return
            # Il riquadro di Windows, la prima volta che il cursore è già in
            # fondo a un testo riaperto, si tiene il primo Invio. Lo inserisce
            # l'editor. In mezzo al testo il riquadro va a capo da solo.
            if (
                focus is self.text
                and not event.ControlDown()
                and not event.AltDown()
                and self._enter_at_end()
            ):
                self.text.WriteText("\n")
                return
        if (
            key == ord("P")
            and event.AltDown()
            and not event.ControlDown()
            and not event.ShiftDown()
        ):
            self._status_key(from_key=True)
            return
        event.Skip()

    def _on_activate(self, event):
        event.Skip()
        try:
            active = bool(event.GetActive())
        except Exception:
            active = False
        if not active:
            return

        def _back():
            focus = wx.Window.FindFocus()
            if focus is None or focus is self:
                self.text.SetFocus()

        wx.CallAfter(_back)

    def _chosen_encoding(self) -> str:
        try:
            index = self.choice_enc.GetSelection()
        except Exception:
            index = 0
        if index < 0 or index >= len(ENCODINGS):
            return "utf-8"
        return ENCODINGS[index][0]

    def _encoding_label(self, enc: str) -> str:
        for key, label in ENCODINGS:
            if key == enc:
                return label
        return "UTF-8"

    def _select_encoding(self, enc: str) -> None:
        for index, (key, _label) in enumerate(ENCODINGS):
            if key == enc:
                self.choice_enc.SetSelection(index)
                return
        self.choice_enc.SetSelection(0)

    def _any_ext(self) -> bool:
        """Tutti i file: il nome tiene l'estensione scritta. Word no."""
        if self._office_open():
            return False
        try:
            index = self.choice_ext.GetSelection()
        except Exception:
            return False
        if index < 0 or index >= len(EXT_LABELS):
            return False
        return EXT_LABELS[index][0] == ANY_EXT

    def _select_extension(self, ext: str) -> None:
        ext = (ext or ".txt").lower()
        fallback = 0
        for index, (key, _label) in enumerate(EXT_LABELS):
            if key == ANY_EXT:
                fallback = index
            if key == ext:
                self.choice_ext.SetSelection(index)
                return
        self.choice_ext.SetSelection(fallback)

    def _on_encoding(self, event=None):
        if self._filling:
            return
        label = self._encoding_label(self._chosen_encoding())
        self._say(f"Codifica {label}.")

    def _on_extension(self, event=None):
        if self._filling:
            return
        try:
            index = self.choice_ext.GetSelection()
        except Exception:
            index = 0
        ext = EXT_LABELS[index][0] if 0 <= index < len(EXT_LABELS) else ".txt"
        if ext == ANY_EXT:
            self._say(
                "Tutti i file. Il nome può finire con l'estensione scritta, "
                "anche .html o .htm. Si salva il testo, con i tag."
            )
            return
        name = self.txt_name.GetValue() or ""
        stem, _got = os.path.splitext(name)
        self.txt_name.ChangeValue((stem or "Senza nome") + ext)
        if ext in RUN_EXTS:
            self._say(
                f"Estensione {ext}. Si salva il testo. "
                "Invio su Esegui, o un clic, lo lancia. Prima chiede. "
                "Annulla non lo esegue."
            )
        else:
            self._say(
                f"Estensione {ext}. Si salva il testo. "
                "Questa estensione non si esegue."
            )

    def _apply_proposed_folder(self) -> None:
        """Stesso file riaperto: la casella Cartella torna quella del file."""
        if not self.path or not os.path.isfile(self.path):
            return
        folder = proposed_folder(self.path)
        current = (self.txt_folder.GetValue() or "").strip()
        if (
            current
            and os.path.isdir(current)
            and os.path.normcase(current) == os.path.normcase(folder)
        ):
            return
        self._filling = True
        try:
            self.txt_folder.SetValue(folder)
        finally:
            self._filling = False

    def _fill_place(self, folder: str, name: str, enc: str) -> None:
        self._filling = True
        try:
            self.txt_folder.SetValue(folder or last_folder())
            self.txt_name.SetValue(name or "Senza nome.txt")
            self._select_encoding(enc)
            _stem, ext = os.path.splitext(name or "")
            self._select_extension(ext or ".txt")
        finally:
            self._filling = False

    def on_browse(self, event=None):
        current = (self.txt_folder.GetValue() or "").strip()
        if not os.path.isdir(current):
            current = last_folder()
        dialog = wx.DirDialog(self, "Scegli la cartella", defaultPath=current)
        try:
            if dialog.ShowModal() != wx.ID_OK:
                return
            chosen = dialog.GetPath()
        finally:
            dialog.Destroy()
        if not chosen:
            return
        self.txt_folder.SetValue(chosen)
        self._say(f"Cartella: {chosen}.")

    def on_copy(self, event=None):
        try:
            selected = self.text.GetStringSelection() or ""
        except Exception:
            selected = ""
        body = selected if selected else (self.text.GetValue() or "")
        if not body:
            self._say("Niente da copiare.")
            return
        if not wx.TheClipboard.Open():
            self._say("Impossibile aprire gli appunti.")
            return
        wx.TheClipboard.SetData(wx.TextDataObject(body))
        wx.TheClipboard.Close()
        if selected:
            self._say("Copiato il testo selezionato.")
        else:
            self._say("Copiato tutto il testo.")

    def on_paste(self, event=None):
        if not wx.TheClipboard.Open():
            self._say("Impossibile aprire gli appunti.")
            return
        data = wx.TextDataObject()
        ok = wx.TheClipboard.GetData(data)
        wx.TheClipboard.Close()
        if not ok:
            self._say("Appunti vuoti.")
            return
        pasted = data.GetText() or ""
        if not pasted:
            self._say("Appunti vuoti.")
            return
        self.text.WriteText(pasted)
        self._say("Incollato.")

    def on_find(self, event=None):
        dialog = wx.TextEntryDialog(
            self,
            "Scrivi la parola da cercare. Invio sul pulsante OK, o un clic.",
            "Cerca nel testo",
            self._find_query,
        )
        try:
            self.speaker(
                "Scrivi la parola da cercare. Invio sul pulsante OK, o un clic."
            )
        except Exception:
            pass
        try:
            if dialog.ShowModal() != wx.ID_OK:
                return
            self._find_query = dialog.GetValue() or ""
        finally:
            dialog.Destroy()
        if not (self._find_query or "").strip():
            self._say("Scrivi la parola da cercare.")
            return
        self.on_find_next()

    def on_find_next(self, event=None):
        self._find_from(False)

    def on_find_prev(self, event=None):
        self._find_from(True)

    def _find_from(self, backward: bool) -> None:
        query = (self._find_query or "").strip()
        if not query:
            self.on_find()
            return
        body = self.text.GetValue() or ""
        try:
            if self.text.GetStringSelection():
                begin, end = self.text.GetSelection()
                start = begin if backward else end
            else:
                start = self.text.GetInsertionPoint()
        except Exception:
            start = 0
        found, wrapped, same = find_span(body, query, start, backward)
        if found < 0:
            self._say(f"Non c'è «{query}».")
            return
        self.text.SetFocus()
        self.text.SetSelection(found, found + len(query))
        try:
            self.text.ShowPosition(found)
        except Exception:
            pass
        if same:
            side = "prima" if backward else "dopo"
            self._say(f"Non c'è un'altra {side}. Resta «{query}».")
            return
        if wrapped:
            where = "dalla fine" if backward else "dall'inizio"
            self._say(f"Trovato «{query}». Si riparte {where}.")
            return
        self._say(f"Trovato «{query}».")

    def on_print(self, event=None):
        text = self.text.GetValue() or ""
        if not text.strip():
            self._say("Niente da stampare.")
            return
        path = os.path.join(tempfile.gettempdir(), "rtad_stampa_editor.txt")
        try:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
            notepad = os.path.join(
                os.environ.get("WINDIR", r"C:\Windows"), "System32", "notepad.exe"
            )
            if not os.path.exists(notepad):
                notepad = "notepad.exe"
            subprocess.Popen([notepad, "/p", path])
        except Exception:
            self._say(
                "Impossibile stampare. Assicurati di avere una stampante configurata."
            )
            return
        self._say(
            "Testo inviato alla stampante predefinita. "
            "Puoi scegliere «Microsoft Print to PDF» se serve un PDF."
        )

    def on_run(self, event=None):
        if self._dirty() or not self.path or not os.path.isfile(self.path):
            self._say(
                "Prima si salva. Invio su Salva, o un clic, scrive il file. "
                "Poi Invio su Esegui, o un clic, lo lancia."
            )
            return
        if not is_runnable(self.path):
            self._say(
                "Questa estensione non si esegue. "
                "Si esegue un comando .cmd, .bat, .ps1, oppure uno script .py. "
                "Invio sul file, in elenco, lo apre qui e non lo lancia."
            )
            return
        name = os.path.basename(self.path)
        if not self._ask_run(name):
            self._say("Annullato. Il file resta com'è, non eseguito.")
            return
        python_exe = "py" if getattr(sys, "frozen", False) else sys.executable
        command = run_command(self.path, python_exe)
        if not command:
            self._say(
                "Questa estensione non si esegue. "
                "Invio sul file, in elenco, lo apre qui e non lo lancia."
            )
            return
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0x00000010)
        before = console_windows()
        try:
            subprocess.Popen(
                command,
                cwd=os.path.dirname(self.path) or None,
                creationflags=flags,
            )
        except OSError as exc:
            self._say(f"Non riesco a eseguire il file: {exc}")
            return
        self._say(
            f"Eseguo {name}. Resta aperta la finestra, così leggi l'esito. "
            "Invio sul file, in elenco, lo apre qui e non lo lancia."
        )
        wx.CallLater(400, self._front_run_window, before, self.path, 0)

    def _front_run_window(self, before, path, tries=0):
        """Nell'Add-on la console resta dietro: NVDA deve arrivare lì."""
        hwnd = pick_started_console(before, path)
        if hwnd and front_console(hwnd):
            return
        if tries < 8:
            wx.CallLater(250, self._front_run_window, before, path, tries + 1)

    def _ask_run(self, name: str) -> bool:
        phrase = (
            f"Eseguo «{name}». Resta aperta la finestra, così leggi l'esito. "
            "Il pulsante già pronto è Annulla: non lo esegue. "
            "Tab su Esegui, poi Invio, oppure un clic, lo lancia."
        )
        dlg = wx.Dialog(self, title="Esegui")
        panel = wx.Panel(dlg)
        box = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(panel, label=phrase)
        label.Wrap(480)
        box.Add(label, 0, wx.ALL | wx.EXPAND, 10)
        row = wx.BoxSizer(wx.HORIZONTAL)
        btn_yes = wx.Button(panel, label="Esegui")
        btn_no = wx.Button(panel, wx.ID_CANCEL, label="Annulla")
        choice = {"value": False}

        def _yes(_event=None):
            choice["value"] = True
            dlg.EndModal(wx.ID_OK)

        def _no(_event=None):
            choice["value"] = False
            dlg.EndModal(wx.ID_CANCEL)

        btn_yes.Bind(wx.EVT_BUTTON, _yes)
        btn_no.Bind(wx.EVT_BUTTON, _no)
        btn_no.SetDefault()
        row.Add(btn_yes, 0, wx.ALL, 5)
        row.Add(btn_no, 0, wx.ALL, 5)
        box.Add(row, 0, wx.ALIGN_CENTER | wx.BOTTOM, 8)
        panel.SetSizer(box)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        dlg.SetSizerAndFit(outer)
        dlg.CentreOnParent()
        try:
            self.speaker(phrase)
        except Exception:
            pass
        dlg.ShowModal()
        dlg.Destroy()
        return choice["value"]

    def _on_disk(self) -> bool:
        return bool(self.path) and os.path.isfile(self.path)

    def _mark_group(self) -> dict:
        if self._on_disk():
            return reading_marks.get_group(marks_dir(), self.path)
        return self._draft

    def _reload_marks(self, select_id=None):
        if self.lst_marks is None or reading_marks is None:
            self._mark_rows = []
            return []
        self.lst_marks.Clear()
        self._mark_rows = []
        text = ""
        try:
            text = self.text.GetValue() or ""
        except Exception:
            text = ""
        group = self._mark_group()
        rows = reading_marks.describe_items(text, group)
        if not rows:
            self.lst_marks.Append(reading_marks.MSG_NONE)
            self.lst_marks.SetSelection(0)
            return []
        want = str(select_id or group.get("resume_id") or "")
        selected = 0
        for index, row in enumerate(rows):
            self.lst_marks.Append(row["label"])
            if row["id"] == want:
                selected = index
        self._mark_rows = rows
        self.lst_marks.SetSelection(selected)
        return rows

    def _resume_on_open(self) -> str:
        rows = self._reload_marks()
        chosen = None
        for row in rows:
            if row.get("resume"):
                chosen = row
                break
        if chosen is None or chosen.get("kind") == "empty":
            return ""
        self._go_to_pos(chosen["pos"])
        text = self.text.GetValue() or ""
        return reading_marks.resume_sentence(
            chosen["kind"], text, chosen["pos"], chosen["index"], chosen["total"]
        )

    def _go_to_pos(self, pos: int) -> None:
        try:
            pos = max(0, int(pos or 0))
            self.text.SetFocus()
            self.text.SetInsertionPoint(pos)
            self.text.SetSelection(pos, pos)
            self.text.ShowPosition(pos)
        except Exception:
            pass

    def _selected_mark(self):
        rows = self._mark_rows or []
        if not rows or self.lst_marks is None:
            return None
        sel = self.lst_marks.GetSelection()
        if sel == wx.NOT_FOUND or sel < 0 or sel >= len(rows):
            return None
        return rows[sel]

    def _marks_ready(self) -> bool:
        if reading_marks is None:
            self._say("Punti di lettura non disponibili.")
            return False
        return True

    def _remember_draft(self, group: dict) -> None:
        if not self._on_disk():
            self._draft = {
                "resume_id": str((group or {}).get("resume_id") or ""),
                "items": list((group or {}).get("items") or []),
            }

    def on_save_mark(self, event=None):
        if not self._marks_ready():
            return
        text = self.text.GetValue() or ""
        if not text.strip():
            self._say(reading_marks.MSG_EMPTY)
            return
        try:
            pos = self.text.GetInsertionPoint()
        except Exception:
            pos = 0
        try:
            if self._on_disk():
                result = reading_marks.add_mark(marks_dir(), self.path, text, pos)
            else:
                result = reading_marks.add_to_group(self._draft, text, pos)
                self._remember_draft(result.get("group") or {})
        except Exception:
            self._say("Segnalibro di lettura non salvato.")
            return
        status = result.get("status")
        if status == "full":
            self._say(reading_marks.MSG_FULL)
            return
        item = result.get("item") or {}
        self._reload_marks(select_id=item.get("id"))
        phrase = reading_marks.saved_sentence(
            result.get("total") or 0,
            reading_marks.excerpt_at(text, pos),
            already=(status == "already"),
        )
        if not self._on_disk():
            phrase += " Si scrive sul file con Salva."
        self._say(phrase)

    def on_resume_mark(self, event=None):
        if not self._marks_ready():
            return
        text = self.text.GetValue() or ""
        rows = self._reload_marks()
        chosen = None
        for row in rows:
            if row.get("resume"):
                chosen = row
                break
        if chosen is None:
            self._say(reading_marks.MSG_NONE)
            return
        self._go_to_pos(chosen["pos"])
        self._say(
            reading_marks.resume_sentence(
                chosen["kind"], text, chosen["pos"], chosen["index"], chosen["total"]
            )
        )

    def on_mark_go(self, event=None):
        if not self._marks_ready():
            return
        row = self._selected_mark()
        if row is None:
            self._say(reading_marks.MSG_NONE)
            return
        try:
            if self._on_disk():
                reading_marks.touch_resume(marks_dir(), self.path, row["id"])
            else:
                self._remember_draft(reading_marks.touch_group(self._draft, row["id"]))
        except Exception:
            pass
        self._go_to_pos(row["pos"])
        text = self.text.GetValue() or ""
        self._say(
            reading_marks.resume_sentence(
                row["kind"], text, row["pos"], row["index"], row["total"]
            )
        )

    def on_delete_mark(self, event=None):
        if not self._marks_ready():
            return
        row = self._selected_mark()
        if row is None:
            self._say(reading_marks.MSG_NONE)
            return
        try:
            if self._on_disk():
                remaining = reading_marks.delete_item(marks_dir(), self.path, row["id"])
            else:
                result = reading_marks.delete_from_group(self._draft, row["id"])
                remaining = result["remaining"]
                if remaining >= 0:
                    self._remember_draft(result["group"])
        except Exception:
            remaining = -1
        if remaining < 0:
            self._say(reading_marks.MSG_NONE)
            return
        self._reload_marks()
        self._say(reading_marks.removed_sentence(remaining, row.get("excerpt") or ""))

    def _destination(self):
        folder = (self.txt_folder.GetValue() or "").strip()
        keep = ""
        if self._office_open():
            keep = os.path.splitext(self.path or "")[1]
        name, shortened = clamp_filename(
            self.txt_name.GetValue(), keep, any_ext=self._any_ext()
        )
        if name != (self.txt_name.GetValue() or ""):
            self.txt_name.ChangeValue(name)
        return folder, name, shortened

    def _load(self, line_number) -> None:
        if not self.path:
            self._saved = ""
            self.text.ChangeValue("")
            self._fill_place(last_folder(), "Senza nome.txt", "utf-8")
            self._draft = {"resume_id": "", "items": []}
            self._reload_marks()
            stayed = ""
            if _frames:
                stayed = " Quello in cui stavi resta com'è."
            self._say(
                "Nuovo testo, senza nome."
                + stayed
                + f" Cartella: {last_folder()}. "
                "È l'ultima cartella ricordata. "
                "Si può scrivere. Invio va a capo. "
                "I punti di lettura si possono segnare anche prima di salvare. "
                "Si scrivono sul file con Salva."
            )
            return
        if not os.path.isfile(self.path):
            self._reload_marks()
            self._say("File non trovato.")
            return
        office = is_office_editable(self.path)
        try:
            if office:
                text, enc, newline = load_office(self.path)
            else:
                text, enc, newline = load_plain(self.path)
        except OSError as exc:
            self._say(f"Non riesco a leggere il file: {exc}")
            return
        self.encoding = enc
        self.newline = newline
        self._saved = text
        self._draft = {"resume_id": "", "items": []}
        self._loading = True
        try:
            self.text.ChangeValue(text)
        finally:
            self._loading = False
        self._show_plain_kind(not office)
        shown_folder = proposed_folder(self.path)
        self._fill_place(shown_folder, os.path.basename(self.path), enc)
        pos = _line_pos(text, line_number)
        try:
            jumped = int(line_number) >= 1
        except (TypeError, ValueError):
            jumped = False
        if pos:
            self.text.SetInsertionPoint(pos)
            try:
                self.text.ShowPosition(pos)
            except Exception:
                pass
        resumed = ""
        if jumped:
            self._reload_marks()
        else:
            resumed = self._resume_on_open()
        opened = (
            f"Aperto: {os.path.basename(self.path)}. "
            + (
                "Documento Word o simile: si modifica qui, come l'editor di testo. "
                "La cartella proposta è quella del file. "
                "Invio su Sfoglia, o un clic, ne propone un'altra. "
                "La codifica non si sceglie. "
                "Il file di partenza resta com'è finché non salvi su quel percorso. "
                "Al salvataggio i paragrafi si riscrivono, senza stili, link e allineamento. "
                if office
                else f"Codifica {self._encoding_label(enc)}. "
            )
            + f"Cartella: {shown_folder}. "
            "La cartella è quella del file. "
            "Invio su Sfoglia, o un clic, ne propone un'altra. "
            "Si può scrivere. Invio va a capo."
            + ((" " + resumed) if resumed else "")
        )
        if is_kept_report(self.path):
            opened += " " + MSG_EDIT_REPORT
        self._say(opened)

    def _write(self, path: str, encoding: str, shortened: bool, previous: str) -> bool:
        office = is_office_editable(path)
        try:
            if office:
                path, office_note = save_office(path, self.text.GetValue())
                used, fell_back = "utf-8", False
            else:
                office_note = ""
                used, fell_back = save_plain(
                    path, self.text.GetValue(), encoding, self.newline
                )
        except OSError as exc:
            self._say(f"Non riesco a scrivere il file: {exc}")
            return False
        self.path = os.path.normpath(path)
        self.encoding = used
        self._saved = self.text.GetValue()
        if not office:
            self._select_encoding(used)
            _stem, ext = os.path.splitext(self.path)
            self._select_extension(ext or ".txt")
        if should_remember_save(self.path, previous):
            remember_folder(self.path)
        self.SetTitle(f"Editor di testo — {os.path.basename(self.path)}")
        self.txt_name.SetValue(os.path.basename(self.path))
        bits = [f"Testo salvato in {self.path}."]
        if office:
            if office_note:
                bits.append(office_note)
        else:
            bits.append(f"Codifica {self._encoding_label(used)}.")
        if shortened:
            bits.append("Il nome resta entro 255 caratteri.")
        if fell_back:
            bits.append(
                "Questa codifica non tiene tutti i caratteri. Salvato in UTF-8."
            )
        if previous and os.path.normcase(previous) != os.path.normcase(self.path):
            bits.append("Il file di prima resta com'è.")
        kept = self._keep_marks(path, previous)
        self._reload_marks()
        if kept:
            bits.append(
                f"I punti di lettura segnati prima sono su questo file. Sono {kept}."
            )
        self._announce_save(" ".join(bits))
        return True

    def _keep_marks(self, path: str, previous: str) -> int:
        """I punti del testo senza nome, o della copia, seguono il file appena scritto."""
        if reading_marks is None:
            return 0
        text = ""
        try:
            text = self.text.GetValue() or ""
        except Exception:
            text = ""
        group = None
        if self._draft.get("items"):
            group = self._draft
        elif (
            previous
            and os.path.isfile(previous)
            and os.path.normcase(previous) != os.path.normcase(path)
        ):
            group = reading_marks.get_group(marks_dir(), previous)
        self._draft = {"resume_id": "", "items": []}
        items = (group or {}).get("items") or []
        if not items:
            return 0
        try:
            return reading_marks.write_group_marks(marks_dir(), path, group, text)
        except Exception:
            return 0

    def _ask_overwrite(self, name: str) -> bool:
        phrase = (
            f"«{name}» c'è già. "
            "Sovrascrivi scrive sopra. Annulla resta qui. "
            "Invio sul pulsante, o un clic."
        )
        dlg = wx.Dialog(self, title="File già presente")
        panel = wx.Panel(dlg)
        box = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(panel, label=phrase)
        label.Wrap(460)
        box.Add(label, 0, wx.ALL | wx.EXPAND, 10)
        row = wx.BoxSizer(wx.HORIZONTAL)
        btn_yes = wx.Button(panel, label="Sovrascrivi")
        btn_no = wx.Button(panel, wx.ID_CANCEL, label="Annulla")
        choice = {"value": False}

        def _yes(_event=None):
            choice["value"] = True
            dlg.EndModal(wx.ID_OK)

        def _no(_event=None):
            choice["value"] = False
            dlg.EndModal(wx.ID_CANCEL)

        btn_yes.Bind(wx.EVT_BUTTON, _yes)
        btn_no.Bind(wx.EVT_BUTTON, _no)
        btn_no.SetDefault()
        row.Add(btn_yes, 0, wx.ALL, 5)
        row.Add(btn_no, 0, wx.ALL, 5)
        box.Add(row, 0, wx.ALIGN_CENTER | wx.BOTTOM, 8)
        panel.SetSizer(box)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        dlg.SetSizerAndFit(outer)
        dlg.CentreOnParent()
        try:
            self.speaker(phrase)
        except Exception:
            pass
        dlg.ShowModal()
        dlg.Destroy()
        return choice["value"]

    def on_save(self, event=None) -> bool:
        folder, name, shortened = self._destination()
        if not folder or not os.path.isdir(folder):
            self._say(
                "La cartella non c'è. Invio su Sfoglia, o un clic, ne sceglie una."
            )
            return False
        path = os.path.normpath(os.path.join(folder, name))
        encoding = self._chosen_encoding()
        same = bool(
            self.path and os.path.normcase(path) == os.path.normcase(self.path)
        )
        office = is_office_editable(self.path or path)
        if (
            same
            and not self._dirty()
            and (office or encoding == self.encoding)
            and not shortened
        ):
            self._say("Niente da salvare. Il file resta com'è.")
            return True
        if os.path.isfile(path) and not same:
            if not self._ask_overwrite(name):
                self._say("Annullato. Il file resta com'è.")
                return False
        return self._write(path, encoding, shortened, self.path)

    def _ask_save_place(self) -> bool:
        """Nome e cartella, prima di scrivere in chiusura."""
        folder, name, _shortened = self._destination()
        if self.path:
            shown = os.path.basename(self.path)
            lead = f"Il file è «{shown}». "
        else:
            lead = "Il file non è ancora stato salvato. "
        phrase = (
            lead
            + "Il nome si può lasciare o cambiare. "
            "Invio su Sfoglia, o un clic, cambia la cartella. "
            "Poi Invio, oppure Invio su Salva, o un clic, scrive il file e chiude. "
            "Annulla resta nel programma."
        )
        dlg = wx.Dialog(
            self,
            title="Salva il testo",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        panel = wx.Panel(dlg)
        box = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(panel, label=phrase)
        label.Wrap(480)
        box.Add(label, 0, wx.ALL | wx.EXPAND, 10)
        grid = wx.FlexGridSizer(2, 2, 6, 8)
        grid.AddGrowableCol(1, 1)
        grid.Add(wx.StaticText(panel, label="Nome"), 0, wx.ALIGN_CENTER_VERTICAL)
        txt_name = wx.TextCtrl(panel, value=name)
        txt_name.SetName("Nome")
        grid.Add(txt_name, 1, wx.EXPAND)
        grid.Add(wx.StaticText(panel, label="Cartella"), 0, wx.ALIGN_CENTER_VERTICAL)
        txt_folder = wx.TextCtrl(panel, value=folder)
        txt_folder.SetName("Cartella")
        grid.Add(txt_folder, 1, wx.EXPAND)
        box.Add(grid, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        row = wx.BoxSizer(wx.HORIZONTAL)
        btn_browse = wx.Button(panel, label="Sfoglia")
        btn_save = wx.Button(panel, label="Salva")
        btn_cancel = wx.Button(panel, wx.ID_CANCEL, label="Annulla")

        def _browse(_event=None):
            current = (txt_folder.GetValue() or "").strip()
            if not os.path.isdir(current):
                current = last_folder()
            pick = wx.DirDialog(dlg, "Scegli la cartella", defaultPath=current)
            try:
                if pick.ShowModal() != wx.ID_OK:
                    return
                chosen = pick.GetPath()
            finally:
                pick.Destroy()
            if not chosen:
                return
            txt_folder.SetValue(chosen)
            try:
                self.speaker(f"Cartella: {chosen}.")
            except Exception:
                pass

        def _save(_event=None):
            dest = (txt_folder.GetValue() or "").strip()
            if not dest or not os.path.isdir(dest):
                missing = (
                    "La cartella non c'è. "
                    "Invio su Sfoglia, o un clic, ne sceglie una."
                )
                label.SetLabel(missing)
                label.Wrap(480)
                try:
                    self.speaker(missing)
                except Exception:
                    pass
                return
            self.txt_folder.SetValue(dest)
            self.txt_name.SetValue(txt_name.GetValue() or "")
            dlg.EndModal(wx.ID_OK)

        btn_browse.Bind(wx.EVT_BUTTON, _browse)
        btn_save.Bind(wx.EVT_BUTTON, _save)
        btn_cancel.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_CANCEL))
        btn_save.SetDefault()
        row.Add(btn_browse, 0, wx.ALL, 5)
        row.Add(btn_save, 0, wx.ALL, 5)
        row.Add(btn_cancel, 0, wx.ALL, 5)
        box.Add(row, 0, wx.ALIGN_CENTER | wx.BOTTOM, 8)
        panel.SetSizer(box)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        dlg.SetSizerAndFit(outer)
        dlg.SetMinSize((480, 220))
        dlg.CentreOnParent()
        txt_name.SetFocus()
        try:
            txt_name.SetInsertionPointEnd()
        except Exception:
            pass
        try:
            self.speaker(phrase)
        except Exception:
            pass
        ok = dlg.ShowModal() == wx.ID_OK
        dlg.Destroy()
        if not ok:
            self._say("Annullato. Il testo resta qui.")
        return ok

    def on_save_as(self, event=None) -> bool:
        if self._office_open():
            if not self._ask_save_place():
                return False
            return self.on_save()
        self.txt_name.SetFocus()
        try:
            self.txt_name.SetInsertionPointEnd()
        except Exception:
            pass
        self._say(
            "Scrivi il nome nuovo. La cartella è sopra. "
            "Invio su Sfoglia, o un clic, ne sceglie un'altra. "
            "Poi Invio su Salva, o un clic, scrive la copia. "
            "Il file di prima resta com'è."
        )
        return False

    def _ask_close(self, lead: str = "") -> str:
        name = os.path.basename(self.path) if self.path else "Senza nome"
        if lead:
            phrase = lead + f" Adesso: «{name}». " + _ASK
        else:
            phrase = f"«{name}» è ancora aperto. " + _ASK
        if self._draft.get("items"):
            phrase += (
                " I punti di lettura segnati adesso si scrivono con il file. "
                "Non salvare li lascia andare."
            )
        dlg = wx.Dialog(self, title="Testo modificato")
        panel = wx.Panel(dlg)
        box = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(panel, label=phrase)
        label.Wrap(460)
        box.Add(label, 0, wx.ALL | wx.EXPAND, 10)
        row = wx.BoxSizer(wx.HORIZONTAL)
        btn_save = wx.Button(panel, label="Salva e chiudi")
        btn_drop = wx.Button(panel, label="Non salvare")
        btn_cancel = wx.Button(panel, wx.ID_CANCEL, label="Annulla")
        choice = {"value": "cancel"}

        def _pick(value):
            def _do(_event=None):
                choice["value"] = value
                dlg.EndModal(wx.ID_OK if value != "cancel" else wx.ID_CANCEL)

            return _do

        btn_save.Bind(wx.EVT_BUTTON, _pick("save"))
        btn_drop.Bind(wx.EVT_BUTTON, _pick("drop"))
        btn_cancel.Bind(wx.EVT_BUTTON, _pick("cancel"))
        btn_save.SetDefault()
        row.Add(btn_save, 0, wx.ALL, 5)
        row.Add(btn_drop, 0, wx.ALL, 5)
        row.Add(btn_cancel, 0, wx.ALL, 5)
        box.Add(row, 0, wx.ALIGN_CENTER | wx.BOTTOM, 8)
        panel.SetSizer(box)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        dlg.SetSizerAndFit(outer)
        dlg.CentreOnParent()
        btn_save.SetFocus()
        try:
            self.speaker(phrase)
        except Exception:
            pass
        dlg.ShowModal()
        dlg.Destroy()
        return choice["value"]

    def _on_close(self, event):
        if self._asking:
            event.Skip()
            return
        if self._dirty():
            self._asking = True
            try:
                choice = self._ask_close()
            finally:
                self._asking = False
            if choice == "cancel":
                event.Veto()
                return
            if choice == "save":
                if not self._ask_save_place():
                    event.Veto()
                    return
                if not self.on_save():
                    event.Veto()
                    return
                self._show_saved_elsewhere()
        event.Skip()


def _frame_title(frame) -> str:
    path = getattr(frame, "path", "") or ""
    if path:
        return os.path.basename(path)
    try:
        name = (frame.txt_name.GetValue() or "").strip()
    except Exception:
        name = ""
    return name or "Senza nome"


def quit_files_sentence(names) -> str:
    """Elenco, a schermo e a voce, quando in chiusura i testi cambiati sono più di uno."""
    clean = []
    for name in names or []:
        shown = (name or "").strip() or "Senza nome"
        if shown not in clean:
            clean.append(shown)
    if len(clean) < 2:
        return ""
    if len(clean) == 2:
        listed = f"«{clean[0]}» e «{clean[1]}»"
    else:
        head = "», «".join(clean[:-1])
        listed = f"«{head}» e «{clean[-1]}»"
    return (
        f"Ci sono {len(clean)} file da salvare: {listed}. "
        "Poi si chiede uno per uno. "
        "Invio sul pulsante, o un clic."
    )


def _bring_editor(frame, focus_text=False):
    """La finestra dell'editor davanti, una volta. Se c'è una domanda, resta quella."""
    brought = False
    try:
        import rtad_foreground

        brought = bool(rtad_foreground.present_opened(frame))
    except Exception:
        try:
            frame.Raise()
            brought = True
        except Exception:
            brought = False
    if brought and focus_text:
        try:
            frame.text.SetFocus()
        except Exception:
            pass
    return brought


def frames_to_ask(frames):
    """Editor con il testo cambiato, senza doppioni."""
    found = []
    seen = set()
    for frame in frames or []:
        ident = id(frame)
        if ident in seen:
            continue
        seen.add(ident)
        try:
            if frame and frame._dirty():
                found.append(frame)
        except Exception:
            continue
    return found


def _dirty_frames():
    pool = list(_frames)
    try:
        app = wx.GetApp()
        if app is not None:
            pool.extend(wx.GetTopLevelWindows())
    except Exception:
        pass
    return frames_to_ask(pool)


def confirm_quit() -> bool:
    """Prima di chiudere il programma. False se si resta qui.

    Testo e Word usano la stessa finestra. Se i testi cambiati sono più di uno,
    la prima domanda li elenca tutti. Poi si chiede uno per uno.
    """
    dirty = _dirty_frames()
    lead = quit_files_sentence([_frame_title(frame) for frame in dirty])
    first = True
    for frame in dirty:
        choice = frame._ask_close(lead if first else "")
        first = False
        if choice == "cancel":
            _bring_editor(frame, focus_text=True)
            return False
        if choice == "save":
            if not frame._ask_save_place():
                _bring_editor(frame, focus_text=True)
                return False
            if not frame.on_save():
                _bring_editor(frame, focus_text=False)
                return False
            frame._show_saved_elsewhere()
        else:
            try:
                frame._saved = frame.text.GetValue()
            except Exception:
                pass
    for frame in list(_frames):
        try:
            if not frame:
                continue
            frame._asking = True
            frame._saved = frame.text.GetValue()
            frame.Close()
        except Exception:
            pass
    return True


def open_editor(parent, speak, path="", line_number=None):
    """Apre l'editor. Se quel file è già aperto, lo riporta davanti."""
    target = os.path.normpath(path) if path else ""
    alive = []
    for frame in list(_frames):
        try:
            if not frame:
                continue
        except Exception:
            continue
        alive.append(frame)
        if target and _paths_equal(getattr(frame, "path", ""), target):
            frame._apply_proposed_folder()
            frame.Show()
            _bring_editor(frame, focus_text=True)
            _frames[:] = alive
            return frame
    _frames[:] = alive
    frame = TextEditorFrame(speak, path=target, line_number=line_number)
    if frame not in _frames:
        _frames.append(frame)

    def _drop(evt, held=frame):
        try:
            _frames.remove(held)
        except ValueError:
            pass
        evt.Skip()

    frame.Bind(wx.EVT_WINDOW_DESTROY, _drop)
    try:
        parent._text_editors = _frames
    except Exception:
        pass
    return frame
