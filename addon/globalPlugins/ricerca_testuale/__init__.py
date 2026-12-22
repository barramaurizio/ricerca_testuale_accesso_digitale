import addonHandler
import ctypes
import datetime
import globalPluginHandler
import globalVars
import json
import logging
import os
import re
import shutil
import scriptHandler
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import ui
import webbrowser
import wx
import xml.etree.ElementTree as ET
import zipfile
import zlib
import quopri
import urllib.parse
import urllib.request
import email
from email import policy
from email.header import decode_header
from email.utils import parsedate_to_datetime
import html
import csv
import platform

try:
    import tones
except ImportError:
    tones = None

# feedparser vendored in lib/ (NVDA non lo include): RSS/Atom senza pip esterno
_LIB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib")
if _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)

try:
    import feedparser
except ImportError:
    feedparser = None

try:
    import rtad_ocr
except ImportError:
    rtad_ocr = None

try:
    import rtad_media
except ImportError:
    rtad_media = None

try:
    import rtad_guida_pratica
except ImportError:
    rtad_guida_pratica = None

try:
    import rtad_guida_html
except ImportError:
    rtad_guida_html = None

try:
    import rtad_epub
except ImportError:
    rtad_epub = None

try:
    import rtad_docstruct
except ImportError:
    rtad_docstruct = None
try:
    import rtad_reading_mark
except ImportError:
    rtad_reading_mark = None

try:
    import rtad_chat
except ImportError:
    rtad_chat = None

try:
    import rtad_compare
except ImportError:
    rtad_compare = None

try:
    import rtad_clip
except ImportError:
    rtad_clip = None

try:
    import rtad_player
except ImportError:
    rtad_player = None

try:
    import rtad_ripresa
except ImportError:
    rtad_ripresa = None

try:
    import rtad_dictate
except ImportError:
    rtad_dictate = None

try:
    import rtad_record
except ImportError:
    rtad_record = None

try:
    import rtad_image
except ImportError:
    rtad_image = None

try:
    import rtad_pdfdoc
except ImportError:
    rtad_pdfdoc = None

try:
    import rtad_pdfedit
except ImportError:
    rtad_pdfedit = None

try:
    import rtad_textedit
except ImportError:
    rtad_textedit = None

try:
    import rtad_operator
except ImportError:
    rtad_operator = None

try:
    import rtad_convert
except ImportError:
    rtad_convert = None

try:
    import rtad_html_page
except ImportError:
    rtad_html_page = None

try:
    import rtad_translate
except ImportError:
    rtad_translate = None

try:
    import rtad_attach_dialog
except ImportError:
    rtad_attach_dialog = None

try:
    import rtad_zip
except ImportError:
    rtad_zip = None

addonHandler.initTranslation()

APP_TITLE = "Ricerca Testuale Accesso Digitale"
APP_VERSION = "2.0.34"
DONATION_URL = "https://paypal.me/AccessoDigitale"
YOUTUBE_URL = "https://www.youtube.com/@AccessoDigitale"
GITHUB_URL = "https://github.com/barramaurizio/ricerca_testuale_accesso_digitale/releases"
GUIDES_WEB_URL = "https://barramaurizio.github.io/ricerca_testuale_accesso_digitale/guida/"
GITHUB_API_LATEST = "https://api.github.com/repos/barramaurizio/ricerca_testuale_accesso_digitale/releases/latest"
GITHUB_API_RELEASES = (
    "https://api.github.com/repos/barramaurizio/"
    "ricerca_testuale_accesso_digitale/releases?per_page=30"
)
EMAIL_DESTINATARIO = "mauritechstudio@gmail.com"

CONFIG_DIR = os.path.join(globalVars.appArgs.configPath, "rtad_data")
if not os.path.exists(CONFIG_DIR):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
    except Exception:
        pass
CONFIG_FILE = os.path.join(CONFIG_DIR, "rtad_settings.json")

OCR_CACHE_DIR = os.path.join(CONFIG_DIR, "ocr_cache")
MEDIA_CACHE_DIR = os.path.join(CONFIG_DIR, "media_cache")
if rtad_ocr is not None:
    try:
        rtad_ocr.configure(OCR_CACHE_DIR)
    except Exception:
        pass
if rtad_media is not None:
    try:
        rtad_media.configure(MEDIA_CACHE_DIR)
    except Exception:
        pass

if rtad_chat is not None:
    try:
        rtad_chat.enable_shared(CONFIG_DIR)
    except Exception:
        pass

if rtad_player is not None:
    try:
        rtad_player.enable_shared(CONFIG_DIR)
    except Exception:
        pass

# Mute annunci RTAD (gemello di F7 Standalone). Voce/velocità = NVDA.
_rtad_speech_active = True
_rtad_speech_settings_loaded = False


def normalize_search_text(txt, remove_accents=False):
    if not txt:
        return ""
    for ap in ["’", "‘", "`", "´", "ʼ", "ʻ", "′", "‵", "՚", "Ꞌ"]:
        txt = txt.replace(ap, "'")
    for q in ["“", "”", "«", "»", "„"]:
        txt = txt.replace(q, '"')
    txt = txt.replace(chr(160), " ")
    if remove_accents:
        import unicodedata
        nfkd = unicodedata.normalize('NFKD', txt)
        return "".join([c for c in nfkd if not unicodedata.combining(c)]).lower()
    return txt.lower()

def normalize_search_targets(target_input):
    """Spezza percorsi multipli e toglie virgolette / spazi (incolla da Esplora risorse).

    Accetta cartelle, unità (es. I:\\) e singoli file su qualsiasi unità.
    """
    out = []
    for t in re.split(r"[;,]", target_input or ""):
        t = (t or "").strip()
        for ch in ('"', "'", "\u201c", "\u201d", "\u2018", "\u2019", "`"):
            t = t.strip(ch)
        t = (
            t.replace("\u200b", "")
            .replace("\ufeff", "")
            .replace("\u00a0", " ")
            .strip()
        )
        if t.lower().startswith("percorso:"):
            t = t.split(":", 1)[1].strip()
            for ch in ('"', "'", "\u201c", "\u201d"):
                t = t.strip(ch)
        if t.lower().startswith("file:"):
            try:
                from urllib.parse import unquote, urlparse
                parsed = urlparse(t)
                path = unquote(parsed.path or "")
                if re.match(r"^/[A-Za-z]:", path):
                    path = path[1:]
                t = path.replace("/", "\\") if path else t
            except Exception:
                pass
        if t:
            t = os.path.expandvars(os.path.expanduser(t))
            try:
                t = os.path.normpath(t)
            except Exception:
                pass
            out.append(t)
    return out


def browse_start_dir(current_path: str) -> str:
    """Cartella di partenza per Sfoglia: se il percorso attuale è un file → genitore."""
    targets = normalize_search_targets(current_path or "")
    raw = targets[0] if targets else ""
    if not raw:
        return os.path.expanduser("~")
    try:
        if os.path.isfile(raw):
            parent = os.path.dirname(raw)
            return parent if parent and os.path.isdir(parent) else os.path.expanduser("~")
        if os.path.isdir(raw):
            return raw
        parent = os.path.dirname(raw)
        if parent and os.path.isdir(parent):
            return parent
    except Exception:
        pass
    return os.path.expanduser("~")


def paths_from_windows_clipboard():
    """Path da Appunti: file CF_HDROP (Esplora) oppure testo percorso."""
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
                        if p and (os.path.isfile(p) or os.path.isdir(p)):
                            found.append(os.path.normpath(p))
        except Exception:
            pass
        if found:
            return found
        try:
            if wx.TheClipboard.IsSupported(wx.DataFormat(wx.DF_UNICODETEXT)):
                data = wx.TextDataObject()
                if wx.TheClipboard.GetData(data):
                    raw = (data.GetText() or "").strip()
                    if raw:
                        if "\n" in raw and ";" not in raw and "," not in raw:
                            raw = raw.splitlines()[0].strip()
                        for line in raw.splitlines():
                            line = line.strip().strip('"').strip("'")
                            low_line = line.lower()
                            if low_line.startswith("http://") or low_line.startswith("https://"):
                                found.append(line)
                        for t in normalize_search_targets(raw):
                            if t and (os.path.isfile(t) or os.path.isdir(t)):
                                found.append(t)
        except Exception:
            pass
    finally:
        try:
            wx.TheClipboard.Close()
        except Exception:
            pass
    out, seen = [], set()
    for p in found:
        key = os.path.normcase(p)
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


_MAIL_HEADER_RE = re.compile(
    r"(?im)^(subject|oggetto|from|da|date|data|to|a|cc)\s*:"
)


def clipboard_unicode_text():
    """Testo Unicode negli Appunti. Vuoto se non c'è."""
    text = ""
    if not wx.TheClipboard.Open():
        return ""
    try:
        if wx.TheClipboard.IsSupported(wx.DataFormat(wx.DF_UNICODETEXT)):
            data = wx.TextDataObject()
            if wx.TheClipboard.GetData(data):
                text = data.GetText() or ""
    except Exception:
        text = ""
    finally:
        try:
            wx.TheClipboard.Close()
        except Exception:
            pass
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def pasted_message_text(text):
    """Testo da trattare come messaggio incollato. Vuoto se è troppo poco."""
    raw = (text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if len(raw) < 80:
        return ""
    lines = [ln.strip().strip('"').strip("'") for ln in raw.split("\n") if ln.strip()]
    if lines and all(
        ln.lower().startswith(("http://", "https://"))
        or os.path.isfile(ln)
        or os.path.isdir(ln)
        for ln in lines
    ):
        return ""
    head = "\n".join(raw.split("\n")[:40])
    if len(raw) < 200 and not _MAIL_HEADER_RE.search(head):
        return ""
    return raw


def pasted_message_title(text):
    for line in (text or "").split("\n")[:40]:
        low = line.lower().strip()
        for prefix in ("subject:", "oggetto:"):
            if low.startswith(prefix):
                title = line.split(":", 1)[-1].strip()
                if title:
                    return " ".join(title.split())[:80]
    for line in (text or "").split("\n"):
        line = " ".join(line.split())
        if len(line) >= 8:
            return line[:80]
    return "Messaggio incollato"


def write_pasted_message_file(text):
    """Scrive il messaggio incollato in un .eml locale. Vuoto se il testo non basta."""
    body = pasted_message_text(text)
    if not body:
        return ""
    folder = os.path.join(CONFIG_DIR, "incolla")
    try:
        os.makedirs(folder, exist_ok=True)
    except Exception:
        return ""
    path = os.path.join(folder, "messaggio_incollato.eml")
    title = pasted_message_title(body).replace("\r", " ").replace("\n", " ")
    if rtad_html_page is not None and rtad_html_page.looks_like_raw_mime_message(body):
        payload = body.replace("\n", "\r\n") + "\r\n"
    else:
        html_body = ""
        if rtad_html_page is not None:
            html_body = rtad_html_page.html_page_from_copied_text(body, title)
        if html_body:
            payload = (
                f"Subject: {title}\r\n"
                "From: (incollato)\r\n"
                "MIME-Version: 1.0\r\n"
                "Content-Type: text/html; charset=utf-8\r\n"
                "\r\n"
                + html_body.replace("\n", "\r\n")
                + "\r\n"
            )
        else:
            payload = (
                f"Subject: {title}\r\n"
                "From: (incollato)\r\n"
                "MIME-Version: 1.0\r\n"
                "Content-Type: text/plain; charset=utf-8\r\n"
                "\r\n"
                + body.replace("\n", "\r\n")
                + "\r\n"
            )
    try:
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(payload)
    except Exception:
        return ""
    return path


def text_matches_terms(text, terms):
    if not text or not terms:
        return False
    n = normalize_search_text(text, False)
    if all(t in n for t in terms):
        return True
    n_no = normalize_search_text(text, True)
    terms_no = [normalize_search_text(t, True) for t in terms]
    return all(t in n_no for t in terms_no)

def clean_eml_text(raw_text):
    try:
        decoded = quopri.decodestring(raw_text.encode("latin1", errors="ignore")).decode("utf-8", errors="ignore")
    except Exception:
        decoded = raw_text
    decoded = urllib.parse.unquote_plus(decoded)
    decoded = re.sub(r"<[^<]+?>", " ", decoded)
    return " ".join(decoded.split())


def decode_email_header(raw_header):
    if not raw_header:
        return ""
    try:
        decoded_parts = decode_header(str(raw_header))
        result = ""
        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                result += part.decode(encoding or "utf-8", errors="ignore")
            else:
                result += str(part)
        return " ".join(result.splitlines()).strip()
    except Exception:
        return str(raw_header)


def get_clean_email_text(msg):
    """Estrae solo testo/HTML dall'email; salta allegati e parti binarie (PDF, ecc.)."""
    body = ""
    body_html = ""
    skipped = []
    max_bytes = 1_500_000

    def _looks_binary(payload):
        if not payload:
            return False
        head = payload[:8192]
        if head.startswith(b"%PDF"):
            return True
        if b"\x00" in head:
            return True
        return False

    def _consume_part(part):
        nonlocal body, body_html
        ctype = (part.get_content_type() or "").lower()
        if ctype.startswith("multipart/"):
            return
        cdisp = str(part.get("Content-Disposition") or "").lower()
        filename = ""
        try:
            filename = part.get_filename() or ""
        except Exception:
            filename = ""
        label = filename or ctype

        if "attachment" in cdisp:
            skipped.append(label)
            return
        if ctype not in ("text/plain", "text/html"):
            if filename or ctype.startswith(("application/", "image/", "audio/", "video/", "model/")):
                skipped.append(label)
            return

        try:
            payload = part.get_payload(decode=True)
        except Exception:
            payload = None
        if not payload:
            return
        if _looks_binary(payload):
            skipped.append(label or "binario")
            return
        if len(payload) > max_bytes:
            payload = payload[:max_bytes]

        charset = part.get_content_charset() or "utf-8"
        try:
            text_part = payload.decode(charset, errors="ignore")
        except Exception:
            text_part = payload.decode("latin1", errors="ignore")

        if ctype == "text/plain":
            body += text_part + "\n"
        else:
            body_html += text_part + "\n"

    try:
        if msg.is_multipart():
            for part in msg.walk():
                _consume_part(part)
        else:
            _consume_part(msg)
    except Exception:
        pass

    if not body.strip() and body_html:
        body = body_html

    body = re.sub(r"<style.*?>.*?</style>", " ", body, flags=re.IGNORECASE | re.DOTALL)
    body = re.sub(r"<script.*?>.*?</script>", " ", body, flags=re.IGNORECASE | re.DOTALL)
    body = re.sub(r"<br\s*/?>", "\n", body, flags=re.IGNORECASE)
    body = re.sub(r"</p>", "\n\n", body, flags=re.IGNORECASE)
    body = re.sub(r"</div>", "\n", body, flags=re.IGNORECASE)
    body = re.sub(r"<[^>]+>", " ", body)
    body = html.unescape(body)
    lines = [line.strip() for line in body.split("\n")]
    text = "\n".join([line for line in lines if line])

    if skipped:
        seen = set()
        uniq = []
        for s in skipped:
            key = str(s).strip() or "allegato"
            if key not in seen:
                seen.add(key)
                uniq.append(key)
        note = ", ".join(uniq[:8])
        if len(uniq) > 8:
            note += f" (+{len(uniq) - 8})"
        text = (text + "\n\n" if text else "") + f"[Allegati non testuali omessi: {note}]"
    return text


def strip_html_to_text(html_content):
    """Testo leggibile da HTML: niente script, style e tag; le entità diventano lettere."""
    if not html_content:
        return ""
    text = str(html_content)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub(r"<style.*?>.*?</style>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<script.*?>.*?</script>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(
        r"</(?:h[1-6]|p|title|blockquote)>",
        "\n\n",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"</(?:li|tr|div|dt|dd)>",
        "\n",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    lines = []
    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def extract_feed_entry_text(entry):
    parts = []
    title = entry.get("title") or ""
    if title:
        parts.append(str(title))
    for key in ("summary", "description"):
        val = entry.get(key)
        if val:
            parts.append(strip_html_to_text(val))
    content_list = entry.get("content") or []
    for item in content_list:
        if isinstance(item, dict):
            val = item.get("value")
            if val:
                parts.append(strip_html_to_text(val))
        elif item:
            parts.append(strip_html_to_text(item))
    tags = entry.get("tags") or []
    for tag in tags:
        if isinstance(tag, dict):
            term = tag.get("term") or tag.get("label") or ""
        else:
            term = str(tag)
        if term:
            parts.append(str(term))
    return "\n".join([p for p in parts if p]).strip()


def search_online_or_local_feed(source, terms):
    results = []
    if feedparser is None:
        return results
    try:
        feed = feedparser.parse(source)
    except Exception:
        return results
    for entry in getattr(feed, "entries", []) or []:
        text = extract_feed_entry_text(entry)
        title = entry.get("title") or "(Nessun Titolo)"
        if not text_matches_terms(text, terms) and not text_matches_terms(title, terms):
            continue
        link = entry.get("link") or source
        clean = strip_html_to_text(text)
        snippet = clean[:150] + "..." if len(clean) > 150 else clean
        display_title = title[:60] + "..." if len(title) > 60 else title
        results.append({
            "file_path": link,
            "file_name": display_title,
            "prefix": "[RSS]",
            "mtime": time.time(),
            "line_number": None,
            "paragraph_index": None,
            "location_info": "Notizia Feed RSS",
            "snippet": snippet,
            "article_url": link,
        })
    return results


def parse_opml_urls(path):
    urls = []
    try:
        tree = ET.parse(path)
        root = tree.getroot()
        for outline in root.iter():
            tag = outline.tag.lower() if isinstance(outline.tag, str) else ""
            if not tag.endswith("outline"):
                continue
            url = outline.attrib.get("xmlUrl") or outline.attrib.get("xmlurl")
            if not url:
                url = outline.attrib.get("url")
            if url and (url.startswith("http://") or url.startswith("https://")):
                urls.append(url)
    except Exception:
        pass
    seen = set()
    unique = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            unique.append(u)
    return unique


def find_thunderbird_feeds_dirs():
    found = []
    appdata = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
    for tb_name in ("Thunderbird", "thunderbird"):
        profiles_root = os.path.join(appdata, tb_name, "Profiles")
        if not os.path.isdir(profiles_root):
            continue
        try:
            for profile in os.listdir(profiles_root):
                feeds_dir = os.path.join(profiles_root, profile, "Mail", "Feeds")
                if os.path.isdir(feeds_dir):
                    found.append(os.path.normpath(feeds_dir))
        except Exception:
            pass
    seen = set()
    unique = []
    for d in found:
        key = d.lower()
        if key not in seen:
            seen.add(key)
            unique.append(d)
    return unique


def is_rtad_results_export(path):
    """Copia scritta da Esporta o dal salvataggio automatico. Non è un documento."""
    if not path or os.path.isdir(path):
        return False
    name = os.path.basename(path).lower()
    if name.startswith("rtad_risultati_") and name.endswith(".txt"):
        kind = "txt"
    elif name.startswith("risultati_") and name.endswith(".txt"):
        kind = "txt"
    elif name.startswith("risultati_") and name.endswith(".html"):
        kind = "html"
    elif name.startswith("risultati_") and name.endswith(".csv"):
        kind = "csv"
    else:
        return False
    try:
        with open(path, "rb") as handle:
            raw = handle.read(400)
    except Exception:
        return False
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    head = raw.decode("utf-8", errors="ignore")
    if kind == "txt":
        return "Risultati Ricerca" in head and head.lstrip().startswith("===")
    if kind == "html":
        return "Risultati Ricerca -" in head
    return head.lstrip().startswith("Numero;Nome File;Percorso;")


def is_rtad_noise_file(path):
    """File/cartelle di rumore: log interni, cache editor, WinSxS (riempiono i risultati)."""
    if not path:
        return False
    if is_rtad_results_export(path):
        return True
    name = os.path.basename(path).lower()
    if name == "rtad_debug.log" or name == "rtad_activity.log":
        return True
    if name.startswith("log_rtad_") and name.endswith(".txt"):
        return True
    low = path.replace("/", "\\").lower()
    if "\\rtad_standalone\\" in low and name.endswith((".log", ".txt")):
        return True
    if "\\ricercatestualeaccessodigitale\\" in low and name.endswith((".log", ".txt")):
        return True
    if "\\rtad_data\\" in low and name.endswith((".log", ".txt")):
        return True
    if "\\appdata\\roaming\\cursor\\" in low:
        return True
    if "\\appdata\\roaming\\code\\" in low:
        return True
    if "indexeddb" in low and name.endswith(".log"):
        return True
    if "\\windows\\winsxs\\" in low:
        return True
    if "\\windows\\installer\\" in low:
        return True
    if "\\windows\\servicing\\" in low:
        return True
    if "\\windows\\system32\\" in low or "\\windows\\syswow64\\" in low:
        return True
    if name == "license.rtf":
        return True
    return False


def is_thunderbird_junk_file(path):
    """Indici/database Thunderbird da non scansionare (.msf, sqlite, ecc.)."""
    if not path:
        return False
    name = os.path.basename(path).lower()
    for bad in (".msf", ".sqlite", ".sqlite-wal", ".sqlite-shm", ".json", ".dat", ".ini"):
        if name.endswith(bad):
            return True
    if name in ("msgfilterrules.dat", "filterlog.html", "feeds.rdf", "feeditems.json"):
        return True
    return False


def is_thunderbird_feeds_path(path):
    if not path:
        return False
    low = path.replace("/", "\\").lower()
    return "thunderbird" in low and ("\\mail\\feeds" in low or low.endswith("\\feeds") or "\\feeds\\" in low)


def is_thunderbird_mail_container(path):
    """Narrow detection: Thunderbird mail/feeds containers only, skip indexes/DBs."""
    if not path:
        return False
    if is_thunderbird_junk_file(path):
        return False
    low = path.replace("/", "\\").lower()
    if "thunderbird" not in low:
        return False
    return ("\\mail\\" in low) or ("\\imapmail\\" in low) or ("\\feeds" in low) or low.endswith("\\feeds")


def read_file_bytes_shared(file_path):
    """Legge un file anche se Thunderbird (o altro) lo tiene aperto.

    Su Windows usa CreateFile con condivisione lettura/scrittura; altrove open normale.
    """
    if sys.platform.startswith("win"):
        try:
            GENERIC_READ = 0x80000000
            FILE_SHARE_READ = 0x00000001
            FILE_SHARE_WRITE = 0x00000002
            FILE_SHARE_DELETE = 0x00000004
            OPEN_EXISTING = 3
            FILE_ATTRIBUTE_NORMAL = 0x80
            INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
            CreateFileW = ctypes.windll.kernel32.CreateFileW
            CreateFileW.restype = ctypes.c_void_p
            handle = CreateFileW(
                str(file_path),
                GENERIC_READ,
                FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                None,
                OPEN_EXISTING,
                FILE_ATTRIBUTE_NORMAL,
                None,
            )
            if handle is None or handle == INVALID_HANDLE_VALUE or handle == -1:
                raise OSError("CreateFile non riuscita")
            try:
                GetFileSizeEx = ctypes.windll.kernel32.GetFileSizeEx
                size = ctypes.c_longlong(0)
                if not GetFileSizeEx(ctypes.c_void_p(handle), ctypes.byref(size)):
                    raise OSError("GetFileSizeEx fallita")
                buf = ctypes.create_string_buffer(size.value)
                read = ctypes.c_ulong(0)
                if not ctypes.windll.kernel32.ReadFile(
                    ctypes.c_void_p(handle), buf, size.value, ctypes.byref(read), None
                ):
                    raise OSError("ReadFile fallita")
                return buf.raw[: read.value]
            finally:
                ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(handle))
        except Exception:
            pass
    with open(file_path, "rb") as f:
        return f.read()


def message_date_timestamp(msg, fallback=0):
    """Timestamp dall'header Date del messaggio (per ordinare i feed dal più recente)."""
    raw = None
    try:
        raw = msg.get("Date") or msg.get("date")
    except Exception:
        raw = None
    if raw:
        try:
            dt = parsedate_to_datetime(str(raw))
            if dt is not None:
                if getattr(dt, "tzinfo", None) is None:
                    return dt.timestamp()
                return dt.timestamp()
        except Exception:
            pass
    return fallback


def format_email_date_label(msg, fallback_ts=0):
    """Data breve dd/mm/yyyy dall'header Date (come nei risultati Feed)."""
    ts = message_date_timestamp(msg, fallback=fallback_ts or 0)
    if not ts:
        return ""
    try:
        return datetime.datetime.fromtimestamp(ts).strftime("%d/%m/%Y")
    except Exception:
        return ""


def _format_email_viewer_text(msg):
    subject = decode_email_header(msg.get("subject", "(Nessun oggetto)"))
    sender = decode_email_header(msg.get("from", "(Sconosciuto)"))
    to = decode_email_header(msg.get("to", "(Sconosciuto)"))
    date = msg.get("date", "(Nessuna data)")
    body = get_clean_email_text(msg)
    full_text = (
        f"Oggetto: {subject}\n"
        f"Da: {sender}\n"
        f"A: {to}\n"
        f"Data: {date}\n"
        f"{'-'*60}\n\n"
        f"{body}"
    )
    return full_text.replace("\r\n", "\n").replace("\n", "\r\n")


def _find_query_in_viewer_text(full_text, search_query):
    if not search_query or not full_text:
        return -1, 0
    terms = search_query.split()
    text_lower = full_text.lower()
    for term in terms:
        t = term.lower()
        idx = text_lower.find(t)
        if idx != -1:
            return idx, len(t)
    text_norm = normalize_search_text(full_text, True)
    for term in normalize_search_text(search_query, True).split():
        idx = text_norm.find(term)
        if idx != -1:
            return idx, len(term)
    return -1, 0


def load_mbox_message_by_index(file_path, msg_index, should_abort=None, on_progress=None):
    """Carica UN solo messaggio MBOX per indice senza caricare tutta la casella in RAM.

    Nota: in NVDA non c'è il modulo mailbox; scorre le righe From_ in streaming.
    """
    if msg_index is None or msg_index < 0:
        raise IndexError("Indice messaggio non valido")

    def _open():
        if sys.platform.startswith("win"):
            try:
                import msvcrt
                GENERIC_READ = 0x80000000
                FILE_SHARE_READ = 0x00000001
                FILE_SHARE_WRITE = 0x00000002
                FILE_SHARE_DELETE = 0x00000004
                OPEN_EXISTING = 3
                FILE_ATTRIBUTE_NORMAL = 0x80
                INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
                CreateFileW = ctypes.windll.kernel32.CreateFileW
                CreateFileW.restype = ctypes.c_void_p
                handle = CreateFileW(
                    str(file_path),
                    GENERIC_READ,
                    FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                    None,
                    OPEN_EXISTING,
                    FILE_ATTRIBUTE_NORMAL,
                    None,
                )
                if handle is None or handle == INVALID_HANDLE_VALUE or handle == -1:
                    raise OSError("CreateFile non riuscita")
                fd = msvcrt.open_osfhandle(int(handle), os.O_RDONLY)
                return os.fdopen(fd, "rb")
            except Exception:
                pass
        return open(file_path, "rb")

    def _parse(raw):
        if not raw:
            raise ValueError("Messaggio MBOX vuoto")
        if raw.startswith(b"From "):
            nl = raw.find(b"\n")
            if nl != -1:
                raw = raw[nl + 1 :]
        try:
            return email.message_from_bytes(raw, policy=policy.default)
        except Exception:
            return email.message_from_bytes(raw)

    current = -1
    start_pos = None
    f = _open()
    try:
        while True:
            if should_abort and should_abort():
                raise InterruptedError("Caricamento interrotto")
            line_start = f.tell()
            line = f.readline()
            if not line:
                break
            if line.startswith(b"From "):
                if current == msg_index:
                    end_pos = line_start
                    f.seek(start_pos)
                    return _parse(f.read(end_pos - start_pos))
                current += 1
                if current == msg_index:
                    start_pos = line_start
                if on_progress and current > 0 and current % 25000 == 0:
                    try:
                        on_progress(current)
                    except Exception:
                        pass
        if start_pos is None:
            raise IndexError(
                f"Messaggio {msg_index} non trovato (trovati {current + 1} messaggi)"
            )
        f.seek(start_pos)
        return _parse(f.read())
    finally:
        try:
            f.close()
        except Exception:
            pass


def extract_article_url_from_message(msg, body_text=""):
    for header in ("Content-Base", "Content-Location", "content-base", "content-location"):
        val = msg.get(header)
        if val:
            val = str(val).strip().strip("<>").strip()
            if val.startswith("http://") or val.startswith("https://"):
                return val
    raw_headers = ""
    try:
        raw_headers = str(msg)
    except Exception:
        pass
    m = re.search(r'base\s+href=["\'](https?://[^"\']+)["\']', raw_headers, re.IGNORECASE)
    if m:
        return m.group(1)
    search_blob = (body_text or "") + "\n" + raw_headers
    candidates = re.findall(r"https?://[^\s<>\"']+", search_blob)
    preferred = []
    others = []
    for c in candidates:
        url = c.rstrip(").,;]")
        low = url.lower()
        if any(x in low for x in ("facebook.com", "twitter.com", "instagram.com", "mailto:", "javascript:")):
            continue
        if "/news/" in low or "tuttosport.com/news" in low or re.search(r"/\d{4}/\d{2}/", low):
            preferred.append(url)
        else:
            others.append(url)
    if preferred:
        return preferred[0]
    if others:
        return others[0]
    return ""


def _parse_messages_from_bytes(data):
    """Split mbox-like bytes on From_ lines and yield (index, message)."""
    if not data:
        return
    parts = re.split(br"(?m)^From ", data)
    idx = 0
    for i, part in enumerate(parts):
        chunk = part if i == 0 else (b"From " + part)
        chunk = chunk.strip()
        if not chunk:
            continue
        try:
            msg = email.message_from_bytes(chunk, policy=policy.default)
        except Exception:
            try:
                msg = email.message_from_bytes(chunk)
            except Exception:
                continue
        if not msg.get("subject") and not msg.get("from") and not msg.get_payload():
            continue
        yield idx, msg
        idx += 1


def open_shared_binary(file_path):
    """Apre in sola lettura con condivisione (Thunderbird aperto). Restituisce file binario."""
    if sys.platform.startswith("win"):
        try:
            import msvcrt
            GENERIC_READ = 0x80000000
            FILE_SHARE_READ = 0x00000001
            FILE_SHARE_WRITE = 0x00000002
            FILE_SHARE_DELETE = 0x00000004
            OPEN_EXISTING = 3
            FILE_ATTRIBUTE_NORMAL = 0x80
            INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
            CreateFileW = ctypes.windll.kernel32.CreateFileW
            CreateFileW.restype = ctypes.c_void_p
            handle = CreateFileW(
                str(file_path),
                GENERIC_READ,
                FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                None,
                OPEN_EXISTING,
                FILE_ATTRIBUTE_NORMAL,
                None,
            )
            if handle is None or handle == INVALID_HANDLE_VALUE or handle == -1:
                raise OSError("CreateFile non riuscita")
            fd = msvcrt.open_osfhandle(int(handle), os.O_RDONLY)
            return os.fdopen(fd, "rb")
        except Exception:
            pass
    return open(file_path, "rb")


def _parse_mbox_raw_message(raw):
    if not raw:
        raise ValueError("Messaggio MBOX vuoto")
    if raw.startswith(b"From "):
        nl = raw.find(b"\n")
        if nl != -1:
            raw = raw[nl + 1 :]
    try:
        return email.message_from_bytes(raw, policy=policy.default)
    except Exception:
        return email.message_from_bytes(raw)


def _iter_mbox_from_lines_streaming(file_path, should_abort=None, max_msg_bytes=None):
    """Yield (index, message) scorrendo From_ senza caricare tutta la casella in RAM.

    Messaggi oltre max_msg_bytes: si leggono comunque i primi max_msg_bytes
    (testata + inizio allegati), così le ricette grandi non spariscono del tutto.
    Prima (tetto 12 MB) quei messaggi venivano saltati in silenzio.
    """
    if max_msg_bytes is None:
        max_msg_bytes = MAX_SINGLE_MBOX_MSG_BYTES
    f = open_shared_binary(file_path)
    current = -1
    start_pos = None
    skipped_oversized = 0

    def _emit(msg_idx, start, end):
        nonlocal skipped_oversized
        size = end - start
        if size <= 0:
            return None
        read_size = size
        if max_msg_bytes > 0 and size > max_msg_bytes:
            read_size = max_msg_bytes
            skipped_oversized += 1
            logging.info(
                f"Messaggio MBOX {msg_idx + 1} grande ({size} byte) in {file_path}: "
                f"lettura primi {read_size} byte."
            )
        cur = f.tell()
        f.seek(start)
        raw = f.read(read_size)
        f.seek(cur)
        if not raw:
            return None
        try:
            return _parse_mbox_raw_message(raw)
        except Exception:
            return None

    try:
        while True:
            if should_abort and should_abort():
                break
            line_start = f.tell()
            line = f.readline()
            if not line:
                if start_pos is not None and current >= 0:
                    msg = _emit(current, start_pos, line_start)
                    if msg is not None:
                        yield current, msg
                break
            if line.startswith(b"From "):
                if start_pos is not None and current >= 0:
                    msg = _emit(current, start_pos, line_start)
                    if msg is not None:
                        yield current, msg
                current += 1
                start_pos = line_start
    finally:
        try:
            f.close()
        except Exception:
            pass
        if skipped_oversized:
            logging.info(
                f"Casella {file_path}: {skipped_oversized} messaggi oltre "
                f"{max_msg_bytes} byte (letti in forma troncata)."
            )


def iter_mbox_like_messages(file_path, prefer_from_split=False, should_abort=None):
    """Yield (index, email.message) in streaming From_ (anche caselle enormi).

    Nota: il modulo stdlib ``mailbox`` NON è disponibile in NVDA.
    prefer_from_split resta per compatibilità API.
    """
    try:
        for item in _iter_mbox_from_lines_streaming(file_path, should_abort=should_abort):
            yield item
    except Exception:
        return


def _match_message_to_result(file_path, file_name, msg, msg_idx, terms, mtime, prefix="[FEED]"):
    subject = decode_email_header(str(msg.get("subject", "")))
    sender = decode_email_header(str(msg.get("from", "")))
    body = get_clean_email_text(msg)
    haystack = f"{subject}\n{sender}\n{body}"
    if not text_matches_terms(haystack, terms):
        return None
    snippet = ""
    if body:
        for line in body.split("\n"):
            if text_matches_terms(line, terms):
                snippet = line.strip()
                break
        if not snippet:
            snippet = " ".join(body.split())[:200]
    if not snippet:
        snippet = f"{subject} — {sender}".strip(" —")
    if len(snippet) > 200:
        snippet = snippet[:200] + "..."
    article_url = extract_article_url_from_message(msg, body)
    display = subject[:60] + ("..." if len(subject) > 60 else "") if subject else file_name
    article_ts = message_date_timestamp(msg, fallback=mtime or 0)
    date_label = format_email_date_label(msg, fallback_ts=mtime or 0)
    loc = "Articolo Feed"
    if date_label:
        loc = f"Articolo Feed {date_label}"
    return {
        "file_path": file_path,
        "file_name": display or file_name,
        "prefix": prefix,
        "mtime": article_ts if article_ts else (mtime or 0),
        "line_number": msg_idx,
        "paragraph_index": None,
        "location_info": loc,
        "snippet": snippet,
        "article_url": article_url,
        "viewer_text": _format_email_viewer_text(msg),
    }


def count_raw_term_occurrences(file_path, terms):
    """Conta quante volte i termini compaiono nel file grezzo (stile Notepad++)."""
    if not terms:
        return 0
    try:
        raw = read_file_bytes_shared(file_path)
    except Exception:
        return 0
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        text = raw.decode("utf-16", errors="ignore")
    else:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("latin1", errors="ignore")
    text = text.replace("\x00", "")
    norm = normalize_search_text(text, False)
    if len(terms) == 1:
        term = terms[0]
        if not term:
            return 0
        count = 0
        start = 0
        while True:
            pos = norm.find(term, start)
            if pos < 0:
                break
            count += 1
            start = pos + max(1, len(term))
        if count:
            return count
        norm2 = normalize_search_text(text, True)
        term2 = normalize_search_text(terms[0], True)
        count = 0
        start = 0
        while term2:
            pos = norm2.find(term2, start)
            if pos < 0:
                break
            count += 1
            start = pos + max(1, len(term2))
        return count
    lines = text.splitlines()
    return sum(1 for line in lines if text_matches_terms(line, terms))


def search_thunderbird_feed_file(file_path, terms, mtime, include_raw_lines=False):
    """Search Thunderbird Feeds file: one result per matching message (cleaned text)."""
    results = []
    if is_thunderbird_junk_file(file_path):
        return results, 0
    file_name = os.path.basename(file_path)
    parsed_any = False
    raw_occurrences = count_raw_term_occurrences(file_path, terms)
    try:
        for msg_idx, msg in iter_mbox_like_messages(file_path, prefer_from_split=True):
            parsed_any = True
            hit = _match_message_to_result(file_path, file_name, msg, msg_idx, terms, mtime)
            if hit:
                hit["raw_occurrences_in_file"] = raw_occurrences
                results.append(hit)
    except Exception:
        parsed_any = False

    if include_raw_lines:
        try:
            raw = read_file_bytes_shared(file_path)
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = raw.decode("latin1", errors="ignore")
            lines = text.replace("\x00", "").splitlines()
            max_lines = min(len(lines), 20000)
            added = 0
            max_raw_results = 500
            for idx in range(max_lines):
                if added >= max_raw_results:
                    break
                line = lines[idx]
                if not text_matches_terms(line, terms):
                    continue
                snippet = strip_html_to_text(line)
                snippet = " ".join(snippet.split())
                if not snippet:
                    continue
                results.append({
                    "file_path": file_path,
                    "file_name": file_name,
                    "prefix": "[FEED-RIGA]",
                    "mtime": mtime or 0,
                    "line_number": idx + 1,
                    "paragraph_index": None,
                    "location_info": f"Riga grezza {idx + 1}",
                    "snippet": snippet[:200] + ("..." if len(snippet) > 200 else ""),
                    "article_url": "",
                })
                added += 1
        except Exception:
            pass

    if parsed_any or results:
        return results, raw_occurrences

    try:
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
        except Exception:
            with open(file_path, "r", encoding="latin1", errors="ignore") as f:
                lines = f.readlines()
        max_lines = min(len(lines), 5000)
        for idx in range(max_lines):
            line = lines[idx]
            if not text_matches_terms(line, terms):
                continue
            start_i = max(0, idx - 2)
            end_i = min(len(lines), idx + 3)
            snippet = " ".join([l.strip() for l in lines[start_i:end_i]]).strip()
            snippet = strip_html_to_text(snippet)
            snippet = " ".join(snippet.split())
            article_url = ""
            for j in range(idx, max(-1, idx - 30), -1):
                match_base = re.search(r'base\s+href=["\'](https?://[^"\']+)["\']', lines[j], re.IGNORECASE)
                if match_base:
                    article_url = match_base.group(1)
                    break
            if not article_url:
                mlink = re.search(r"https?://[^\s<>\"']+", snippet)
                if mlink:
                    article_url = mlink.group(0)
            results.append({
                "file_path": file_path,
                "file_name": file_name,
                "prefix": "[FEED]",
                "mtime": mtime,
                "line_number": idx + 1,
                "paragraph_index": None,
                "location_info": "Articolo Feed",
                "snippet": snippet[:200] + ("..." if len(snippet) > 200 else ""),
                "article_url": article_url,
                "raw_occurrences_in_file": raw_occurrences,
            })
            break
    except Exception:
        pass
    return results, raw_occurrences


def check_first_run_update():
    try:
        data = {}
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        
        last_v = data.get("last_version", "")
        if last_v != APP_VERSION:
            data["last_version"] = APP_VERSION
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f)
            return True
    except Exception:
        pass
    return False

def load_last_path():
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                path = data.get("last_path", "")
                if path:
                    first = re.split(r"[;,]", path)[0].strip()
                    if first.startswith("http://") or first.startswith("https://"):
                        return path
                    if os.path.exists(first):
                        return path
    except Exception:
        pass
    return os.path.expanduser("~\\Downloads")

def save_last_path(path):
    try:
        data = {}
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        data["last_path"] = path
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass

def load_bookmarks():
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("bookmarks", [])
    except Exception:
        pass
    return []

def save_bookmarks(bookmarks_list):
    try:
        data = {}
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        data["bookmarks"] = bookmarks_list
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass

HISTORY_MAX = 200


def _load_settings_dict():
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {}


def _save_settings_dict(data):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass


def load_query_history():
    hist = _load_settings_dict().get("query_history", [])
    return [x for x in hist if isinstance(x, str) and x.strip()]


def load_path_history():
    hist = _load_settings_dict().get("path_history", [])
    return [x for x in hist if isinstance(x, str) and x.strip()]


VALID_SORT_TYPES = ("recent_first", "oldest_first", "name")


def load_sort_preference():
    raw = _load_settings_dict().get("results_sort", "recent_first")
    return raw if raw in VALID_SORT_TYPES else "recent_first"


def save_sort_preference(sort_type):
    if sort_type not in VALID_SORT_TYPES:
        return
    data = _load_settings_dict()
    data["results_sort"] = sort_type
    _save_settings_dict(data)


def _push_history_item(key, value, max_items=HISTORY_MAX):
    value = (value or "").strip()
    if not value:
        return
    data = _load_settings_dict()
    hist = [x for x in data.get(key, []) if isinstance(x, str) and x.strip()]
    hist = [x for x in hist if x.casefold() != value.casefold()]
    hist.insert(0, value)
    data[key] = hist[:max_items]
    _save_settings_dict(data)


def add_query_to_history(query):
    _push_history_item("query_history", query)


def add_path_to_history(path):
    _push_history_item("path_history", path)


def clear_query_history():
    data = _load_settings_dict()
    data["query_history"] = []
    _save_settings_dict(data)


def clear_path_history():
    data = _load_settings_dict()
    data["path_history"] = []
    _save_settings_dict(data)

PROFILES_MAX = 20

# Estensioni per filtri di ricerca (liste uniche, allineate a Standalone e Add-on)
IMG_EXTS = (
    ".jpg", ".jpeg", ".jfif", ".png", ".bmp", ".gif",
    ".tif", ".tiff", ".webp", ".ico",
)
MEDIA_EXTS = (
    ".mp3", ".m4a", ".m4b", ".aac", ".flac", ".ogg", ".opus", ".wav", ".wma", ".aif", ".aiff", ".mka",
    ".mp4", ".m4v", ".mkv", ".avi", ".mov", ".wmv", ".webm", ".flv", ".mts", ".m2ts",
    ".mpg", ".mpeg", ".3gp",
)
DOC_EXTS = (
    ".txt", ".log", ".csv", ".md", ".rtf",
    ".html", ".htm",
    ".docx", ".doc", ".odt",
    ".xlsx",
    ".pdf",
    ".epub",
    ".eml", ".mbox", ".mbx",
    ".rss", ".xml", ".atom", ".opml",
)
TEXT_LIKE_EXTS = (
    ".txt", ".log", ".csv", ".md", ".rtf", ".html", ".htm",
)

_URL_TYPE_EXT = {
    "text/html": ".html",
    "application/xhtml+xml": ".html",
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/gif": ".gif",
    "image/webp": ".webp",
    "image/bmp": ".bmp",
    "image/tiff": ".tif",
    "audio/mpeg": ".mp3",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/flac": ".flac",
    "audio/ogg": ".ogg",
    "video/mp4": ".mp4",
    "video/webm": ".webm",
    "video/quicktime": ".mov",
    "text/plain": ".txt",
    "application/epub+zip": ".epub",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/msword": ".doc",
    "application/vnd.oasis.opendocument.text": ".odt",
}


def _known_result_exts():
    return set(DOC_EXTS) | set(IMG_EXTS) | set(MEDIA_EXTS)


def internet_shortcut_target(path):
    """Collegamento Windows .url → indirizzo http(s), altrimenti stringa vuota."""
    if not path or os.path.splitext(path)[1].lower() != ".url":
        return ""
    text = ""
    for enc in ("utf-8", "mbcs", "latin-1"):
        try:
            with open(path, "r", encoding=enc, errors="replace") as handle:
                text = handle.read(4000)
            break
        except Exception:
            text = ""
    for line in text.splitlines():
        if line.lower().startswith("url="):
            return line.split("=", 1)[1].strip()
    return ""


def _ext_from_content_type(content_type):
    ctype = (content_type or "").split(";")[0].strip().lower()
    if ctype in _URL_TYPE_EXT:
        return _URL_TYPE_EXT[ctype]
    return ""


def _ext_from_body(head, url_ext):
    if head.startswith(b"%PDF"):
        return ".pdf"
    if head.startswith(b"\x89PNG"):
        return ".png"
    if head.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if head.startswith(b"GIF8"):
        return ".gif"
    if head.startswith(b"PK\x03\x04") and url_ext in (".docx", ".xlsx", ".epub", ".odt"):
        return url_ext
    sample = head[:500].lstrip().lower()
    if (
        sample.startswith(b"<!doctype html")
        or sample.startswith(b"<html")
        or sample.startswith(b"<?xml")
        or b"<html" in sample[:400]
    ):
        return ".html"
    if url_ext in _known_result_exts():
        return url_ext
    return ".html" if b"<" in sample[:200] else (url_ext or "")


def _safe_download_name(url, ext):
    parsed = urllib.parse.urlparse(url)
    name = urllib.parse.unquote(os.path.basename(parsed.path or "") or "")
    name = re.sub(r'[<>:"/\\|?*]', "_", name).strip(" .")
    if not name:
        name = (parsed.netloc or "pagina").replace(":", "_")
    base, old = os.path.splitext(name)
    if old.lower() in _known_result_exts() or (ext and old.lower() == ext):
        name = base or name
    if ext and not name.lower().endswith(ext):
        name += ext
    if len(name) > 80:
        stem, suf = os.path.splitext(name)
        name = stem[:70] + suf
    return name or ("pagina" + (ext or ""))


def save_internet_url_locally(url):
    """Scarica l'URL in un file temporaneo con l'estensione giusta. (percorso, errore)."""
    url = (url or "").strip()
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36 RTAD"
                ),
                "Accept": "*/*",
            },
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            ctype = resp.headers.get("Content-Type", "")
            length = resp.headers.get("Content-Length")
            try:
                if length and int(length) > MAX_CONTENT_SCAN_BYTES:
                    return "", (
                        "Il file in rete supera 40 MB. "
                        "Puoi aprirlo nel browser."
                    )
            except ValueError:
                pass
            raw = resp.read(MAX_CONTENT_SCAN_BYTES + 1)
            final = resp.geturl() or url
    except Exception:
        return "", "Impossibile scaricare la pagina. Puoi aprirla nel browser."
    if len(raw) > MAX_CONTENT_SCAN_BYTES:
        return "", "Il file in rete supera 40 MB. Puoi aprirlo nel browser."
    parsed = urllib.parse.urlparse(final)
    url_ext = os.path.splitext(urllib.parse.unquote(parsed.path or ""))[1].lower()
    if len(url_ext) > 8:
        url_ext = ""
    ext = _ext_from_content_type(ctype) or _ext_from_body(raw[:800], url_ext)
    if not ext:
        ext = ".bin"
    folder = os.path.join(tempfile.gettempdir(), "rtad_url")
    try:
        os.makedirs(folder, exist_ok=True)
        dest = os.path.join(folder, _safe_download_name(final, ext))
        if os.path.exists(dest):
            stem, suf = os.path.splitext(os.path.basename(dest))
            dest = os.path.join(folder, f"{stem}_{int(time.time())}{suf}")
        with open(dest, "wb") as handle:
            handle.write(raw)
    except Exception:
        return "", "Impossibile salvare la pagina scaricata."
    return dest, ""


def copy_with_sniffed_extension(path):
    """Se il file non ha un tipo noto ma il contenuto sì, ne fa una copia col suffisso giusto."""
    if not path or not os.path.isfile(path):
        return path
    ext = os.path.splitext(path)[1].lower()
    if ext in _known_result_exts():
        return path
    try:
        with open(path, "rb") as handle:
            head = handle.read(800)
    except Exception:
        return path
    sniffed = _ext_from_body(head, "")
    if not sniffed or sniffed == ext:
        return path
    folder = os.path.join(tempfile.gettempdir(), "rtad_url")
    try:
        os.makedirs(folder, exist_ok=True)
        base = os.path.splitext(os.path.basename(path))[0] or "pagina"
        base = re.sub(r'[<>:"/\\|?*]', "_", base).strip(" .") or "pagina"
        dest = os.path.join(folder, base[:70] + sniffed)
        if os.path.exists(dest):
            dest = os.path.join(folder, f"{base[:60]}_{int(time.time())}{sniffed}")
        shutil.copyfile(path, dest)
    except Exception:
        return path
    return dest


MAX_CONTENT_SCAN_BYTES = 40 * 1024 * 1024  # 40 MB — DOC/testo generico (non posta)
MAX_PDF_SCAN_BYTES = 80 * 1024 * 1024  # 80 MB — PDF
# Caselle Thunderbird / MBOX: nessun tetto (streaming). Un tetto 2 GB saltava
# in silenzio le INBOX/Tutti i messaggi Gmail più grandi.
MAX_MAILBOX_SCAN_BYTES = 0  # 0 = illimitato
# 0 = nessun tetto sul singolo messaggio (streaming un messaggio alla volta).
MAX_SINGLE_MBOX_MSG_BYTES = 0
FILE_CONTENT_SOFT_TIMEOUT_SEC = 12
FILE_CONTENT_SOFT_TIMEOUT_PDF_SEC = 20
MAX_EML_READ_BYTES = 12 * 1024 * 1024
MAX_EMAIL_PDF_ATTACH_BYTES = 20 * 1024 * 1024
MAX_DOCX_XML_BYTES = 25 * 1024 * 1024
_OLE_MAGIC = b"\xD0\xCF\x11\xE0"
_ZIP_LOCAL_MAGIC = b"PK\x03\x04"
_ZIP_EMPTY_MAGIC = b"PK\x05\x06"


def safe_file_size(path):
    try:
        return os.path.getsize(path)
    except Exception:
        return -1


def is_email_mailbox_path(path):
    """True per .eml/.mbox/.mbx e contenitori posta Thunderbird (non indici .msf)."""
    if not path:
        return False
    ext = os.path.splitext(path)[1].lower()
    if ext in (".eml", ".mbox", ".mbx"):
        return True
    return is_thunderbird_mail_container(path)


def content_scan_allowed(path, max_bytes=None):
    """False se il file è troppo grande da leggere per intero in ricerca.

    Le caselle di posta non hanno tetto: streaming messaggio per messaggio.
    Un tetto 2 GB escludeva in silenzio le INBOX/Tutti i messaggi Gmail grandi.
    I PDF hanno un tetto dedicato (più alto del generico).
    Se la dimensione non è leggibile (sz < 0: OneDrive, path lungo, blocco),
    si tenta comunque la lettura invece di saltare.
    """
    if is_email_mailbox_path(path):
        return True
    sz = safe_file_size(path)
    if sz < 0:
        return True
    if max_bytes is not None:
        return sz <= max_bytes
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        return sz <= MAX_PDF_SCAN_BYTES
    return sz <= MAX_CONTENT_SCAN_BYTES



def iter_pdf_attachments(msg, max_bytes=None):
    """Yield (filename, pdf_bytes, meta) dagli allegati PDF di un messaggio email.

    meta: empty=True se dichiarato ma senza corpo (IMAP non scaricato);
    external=path se X-Mozilla-External-Attachment-URL punta a un file locale.
    """
    if max_bytes is None:
        max_bytes = MAX_EMAIL_PDF_ATTACH_BYTES
    try:
        parts = msg.walk() if msg.is_multipart() else [msg]
    except Exception:
        return
    for part in parts:
        try:
            if part.is_multipart():
                continue
        except Exception:
            pass
        try:
            ctype = (part.get_content_type() or "").lower()
        except Exception:
            ctype = ""
        filename = ""
        try:
            filename = part.get_filename() or ""
        except Exception:
            filename = ""
        if not filename:
            try:
                cd = part.get("Content-Disposition") or ""
                m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";\r\n]+)"?', str(cd), re.I)
                if m:
                    filename = m.group(1).strip()
            except Exception:
                pass
        try:
            fname = decode_email_header(str(filename)) if filename else ""
        except Exception:
            fname = str(filename or "")
        low_name = fname.lower()
        is_pdf = ctype == "application/pdf" or low_name.endswith(".pdf")

        external_path = ""
        try:
            ext_url = part.get("X-Mozilla-External-Attachment-URL") or ""
            ext_url = str(ext_url).strip()
            if ext_url.lower().startswith("file:"):
                parsed = urllib.parse.urlparse(ext_url)
                external_path = urllib.parse.unquote(parsed.path or "")
                if external_path.startswith("/") and len(external_path) > 2 and external_path[2] == ":":
                    external_path = external_path[1:]
                external_path = external_path.replace("/", "\\")
        except Exception:
            external_path = ""

        payload = None
        try:
            payload = part.get_payload(decode=True)
        except Exception:
            payload = None
        if not payload:
            try:
                raw_pl = part.get_payload(decode=False)
                if isinstance(raw_pl, list):
                    raw_pl = None
                if isinstance(raw_pl, str) and raw_pl.strip():
                    import base64 as _b64
                    cte = (part.get("Content-Transfer-Encoding") or "").lower()
                    if "base64" in cte:
                        payload = _b64.b64decode(re.sub(r"\s+", "", raw_pl), validate=False)
                    elif "quoted-printable" in cte:
                        payload = quopri.decodestring(raw_pl.encode("latin1", errors="ignore"))
                    else:
                        payload = raw_pl.encode("latin1", errors="ignore")
            except Exception:
                payload = None

        if external_path and (not payload or len(payload) < 8):
            try:
                if os.path.isfile(external_path):
                    with open(external_path, "rb") as ef:
                        payload = ef.read(max_bytes)
                    if payload and not is_pdf and payload[:5] == b"%PDF-":
                        is_pdf = True
                    if payload:
                        yield (fname or os.path.basename(external_path) or "allegato.pdf"), payload, {
                            "empty": False,
                            "external": external_path,
                        }
                        continue
            except Exception:
                pass

        if not is_pdf and payload and payload[:5] == b"%PDF-":
            is_pdf = True
            if not fname:
                fname = "allegato.pdf"
        if not is_pdf:
            continue
        if not payload:
            yield (fname or "allegato.pdf"), b"", {"empty": True, "external": external_path or ""}
            continue
        if len(payload) > max_bytes:
            payload = payload[:max_bytes]
        yield (fname or "allegato.pdf"), payload, {"empty": False, "external": ""}


def match_pdf_attachment_hit(terms, att_name, pdf_raw, deadline=None):
    """Restituisce (snippet, via) se l'allegato PDF corrisponde ai termini, altrimenti None.

    Ordine: nome allegato → ricerca grezza veloce nei byte → estrazione testo PDF.
    """
    if text_matches_terms(att_name, terms):
        return f"Allegato: {att_name}", "nome allegato"
    try:
        raw_txt = pdf_raw.decode("latin1", errors="ignore")
        if text_matches_terms(raw_txt, terms):
            n = normalize_search_text(raw_txt, False)
            pos = n.find(terms[0]) if terms else -1
            if pos >= 0:
                a = max(0, pos - 40)
                b = min(len(raw_txt), pos + 80)
                snip = " ".join(raw_txt[a:b].split())
            else:
                snip = att_name or "allegato.pdf"
            return snip[:200], "testo allegato"
    except Exception:
        pass
    lines = extract_lines_from_pdf_bytes(
        pdf_raw,
        deadline=deadline,
        source_label=att_name or "allegato.pdf",
    )
    if not lines:
        return None
    for idx, line in enumerate(lines):
        if text_matches_terms(line, terms):
            start_i = max(0, idx - 1)
            end_i = min(len(lines), idx + 2)
            snip = " ".join(lines[start_i:end_i]).strip()
            return (snip[:200] or att_name), "testo allegato"
    hay = "\n".join(lines)
    if text_matches_terms(hay, terms):
        snippet = ""
        for line in lines:
            if any(t in normalize_search_text(line, False) for t in terms):
                snippet = line.strip()
                break
        if not snippet:
            snippet = " ".join(hay.split())[:200]
        return snippet[:200], "testo allegato"
    return None


_att_pdf_cache_seq = 0


def cache_extracted_pdf_attachment(pdf_raw, att_name, key_hint=""):
    """Scrive l'allegato PDF in %TEMP%\\rtad_pdf_attachments\\ e restituisce il path.

    Così «Apri» / «Copia File altrove» usano il PDF piccolo, non l'intera casella INBOX.
    """
    global _att_pdf_cache_seq
    if not pdf_raw:
        return ""
    try:
        base = os.path.join(tempfile.gettempdir(), "rtad_pdf_attachments")
        os.makedirs(base, exist_ok=True)
        safe = os.path.basename(att_name or "allegato.pdf")
        safe = "".join(c if c.isalnum() or c in "._- " else "_" for c in safe).strip()
        if not safe:
            safe = "allegato.pdf"
        if not safe.lower().endswith(".pdf"):
            safe += ".pdf"
        stem, ext = os.path.splitext(safe)
        _att_pdf_cache_seq += 1
        hint = "".join(c if c.isalnum() else "" for c in str(key_hint))[-8:]
        out_name = f"{stem}_{_att_pdf_cache_seq:05d}_{hint or 'att'}{ext or '.pdf'}"
        out_path = os.path.join(base, out_name)
        with open(out_path, "wb") as f:
            f.write(pdf_raw)
        return out_path
    except Exception as e:
        logging.debug(f"Cache allegato PDF fallita: {e}")
        return ""


def _read_file_magic(path, n=8):
    try:
        with open(path, "rb") as f:
            return f.read(n)
    except Exception:
        return b""


def _is_ooxml_zip_magic(magic):
    return magic.startswith(_ZIP_LOCAL_MAGIC) or magic.startswith(_ZIP_EMPTY_MAGIC)


def _is_ole_compound_magic(magic):
    return magic.startswith(_OLE_MAGIC)


def run_with_timeout(fn, timeout_sec, default=None):
    box = {"result": default, "exc": None}

    def _worker():
        try:
            box["result"] = fn()
        except Exception as exc:
            box["exc"] = exc

    t = threading.Thread(target=_worker, daemon=True)
    t.start()
    t.join(timeout_sec)
    if t.is_alive():
        return default, True
    if box["exc"] is not None:
        raise box["exc"]
    return box["result"], False


def _filter_choice_labels():
    return [
        "Tutti i tipi di file",
        "Solo Immagini (.jpg, .png, .gif, .webp, .tif, …)",
        "Solo Audio e Video (.mp3, .m4a, .flac, .mp4, .mkv, .mov, …)",
        "Solo Documenti (.txt, .pdf, .docx, .xlsx, .epub, .eml, .html, .md, …)",
        "Estensione Personalizzata...",
    ]

FILTER_MODE_LABELS = (
    "Tutti i tipi di file",
    "Solo Immagini",
    "Solo Audio e Video",
    "Solo Documenti",
    "Estensione personalizzata",
)


def load_search_profiles():
    raw = _load_settings_dict().get("search_profiles", [])
    out = []
    if not isinstance(raw, list):
        return out
    for item in raw:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        try:
            filter_mode = int(item.get("filter_mode", 0))
        except (TypeError, ValueError):
            filter_mode = 0
        if filter_mode < 0 or filter_mode > 4:
            filter_mode = 0
        out.append(
            {
                "name": name,
                "path": str(item.get("path", "") or ""),
                "filter_mode": filter_mode,
                "custom_ext": str(item.get("custom_ext", "") or ""),
                "query": str(item.get("query", "") or ""),
                "include_feed_raw": bool(item.get("include_feed_raw", False)),
                "include_ocr": bool(item.get("include_ocr", False)),
                "include_visual": bool(item.get("include_visual", False)),
                "include_zip": bool(item.get("include_zip", False)),
                "auto_start": bool(item.get("auto_start", False)),
            }
        )
    try:
        if rtad_chat is not None:
            out = rtad_chat.absorb_profiles(out)
    except Exception:
        pass
    return out[:PROFILES_MAX]


def save_search_profiles(profiles):
    clean = []
    for item in profiles[:PROFILES_MAX]:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        try:
            filter_mode = int(item.get("filter_mode", 0))
        except (TypeError, ValueError):
            filter_mode = 0
        if filter_mode < 0 or filter_mode > 4:
            filter_mode = 0
        clean.append(
            {
                "name": name,
                "path": str(item.get("path", "") or ""),
                "filter_mode": filter_mode,
                "custom_ext": str(item.get("custom_ext", "") or ""),
                "query": str(item.get("query", "") or ""),
                "include_feed_raw": bool(item.get("include_feed_raw", False)),
                "include_ocr": bool(item.get("include_ocr", False)),
                "include_visual": bool(item.get("include_visual", False)),
                "include_zip": bool(item.get("include_zip", False)),
                "auto_start": bool(item.get("auto_start", False)),
            }
        )
    data = _load_settings_dict()
    data["search_profiles"] = clean
    _save_settings_dict(data)
    try:
        if rtad_chat is not None:
            rtad_chat.store_profiles(clean)
    except Exception:
        pass


def upsert_search_profile(profile):
    """Inserisce o aggiorna un profilo per nome (casefold)."""
    profiles = load_search_profiles()
    name_key = profile["name"].casefold()
    replaced = False
    for i, p in enumerate(profiles):
        if p["name"].casefold() == name_key:
            profiles[i] = profile
            replaced = True
            break
    if not replaced:
        profiles.insert(0, profile)
    save_search_profiles(profiles)
    return replaced


def delete_search_profile(name):
    profiles = load_search_profiles()
    new_list = [p for p in profiles if p["name"].casefold() != name.casefold()]
    if len(new_list) == len(profiles):
        return False
    save_search_profiles(new_list)
    return True


def rename_search_profile(old_name, new_name):
    new_name = (new_name or "").strip()
    if not new_name:
        return False
    profiles = load_search_profiles()
    if any(p["name"].casefold() == new_name.casefold() and p["name"].casefold() != old_name.casefold() for p in profiles):
        return False
    for p in profiles:
        if p["name"].casefold() == old_name.casefold():
            p["name"] = new_name
            save_search_profiles(profiles)
            return True
    return False


def filter_mode_label(mode):
    try:
        return FILTER_MODE_LABELS[int(mode)]
    except (IndexError, TypeError, ValueError):
        return FILTER_MODE_LABELS[0]

def get_dynamic_desktop_path():
    desktop_path = os.path.expanduser("~\\Desktop")
    if not os.path.exists(desktop_path):
        desktop_path = os.path.expanduser("~\\OneDrive\\Desktop")
        if not os.path.exists(desktop_path):
            desktop_path = os.path.expanduser("~")
    return desktop_path


def _announce(msg, delay_ms=280):
    """Annuncio NVDA differito: la chiusura del menu contestuale altrimenti tronca la frase."""
    def _say(m=msg):
        if not _rtad_speech_active:
            return
        try:
            ui.message(m)
        except Exception:
            pass
    try:
        wx.CallLater(int(delay_ms), _say)
    except Exception:
        try:
            if _rtad_speech_active:
                ui.message(msg)
        except Exception:
            pass


def load_rtad_speech_settings():
    global _rtad_speech_active, _rtad_speech_settings_loaded
    data = _load_settings_dict()
    if "speech_active" in data:
        _rtad_speech_active = bool(data.get("speech_active"))
    _rtad_speech_settings_loaded = True


def save_rtad_speech_settings():
    data = _load_settings_dict()
    data["speech_active"] = bool(_rtad_speech_active)
    _save_settings_dict(data)


def rtad_speak(msg, force=False, delay_ms=400):
    """Annuncio RTAD rispettando Mute F7 (voce/velocità restano di NVDA).

    Parte dopo un attimo: la chiusura di un menu o di una finestra di scelta
    fa leggere a NVDA il controllo che riceve il cursore e taglia ui.message
    immediato. delay_ms=0 resta per l'elenco file, dove la riga va detta subito.
    """
    if not _rtad_speech_settings_loaded:
        try:
            load_rtad_speech_settings()
        except Exception:
            pass
    if not _rtad_speech_active and not force:
        return
    text = str(msg or "").strip()
    if not text:
        return
    try:
        wait = int(delay_ms or 0)
    except Exception:
        wait = 400
    if wait > 0:
        def _later(m=text, forced=force):
            rtad_speak(m, force=forced, delay_ms=0)
        try:
            wx.CallLater(wait, _later)
            return
        except Exception:
            pass
    if not _rtad_speech_active and not force:
        return
    try:
        ui.message(text)
    except Exception:
        pass


def speak_accessible(text, force=False, delay_ms=400):
    """Stesso annuncio di rtad_speak: lo usa anche la conversazione Gemini."""
    rtad_speak(text, force=force, delay_ms=delay_ms)


def wrap_report_text(s, width=72):
    """Righe standard per report/descrizioni (UI, copia, salva)."""
    if s is None:
        return ""
    text = str(s).replace("\r\n", "\n").replace("\r", "\n")
    if not text:
        return ""
    out = []
    for line in text.split("\n"):
        if len(line) <= width:
            out.append(line)
            continue
        stripped = line.strip()
        if " " not in stripped and (
            "://" in line
            or "\\" in line
            or (len(stripped) > 1 and stripped[1:3] == ":\\")
        ):
            out.append(line)
            continue
        chunks = textwrap.wrap(
            line,
            width=width,
            break_long_words=False,
            break_on_hyphens=False,
            replace_whitespace=False,
            drop_whitespace=False,
        )
        out.extend(chunks if chunks else [""])
    return "\n".join(out)


def get_real_ready_drives():
    """Unità pronte: rimovibili (2), fisse (3), CD/DVD (5)."""
    drives = []
    bitmask = ctypes.windll.kernel32.GetLogicalDrives()
    for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if bitmask & 1:
            drive_path = f"{letter}:\\"
            if os.path.exists(drive_path):
                try:
                    drive_type = ctypes.windll.kernel32.GetDriveTypeW(drive_path)
                    if drive_type in (2, 3, 5):
                        os.listdir(drive_path)
                        drives.append(drive_path)
                except Exception:
                    pass
        bitmask >>= 1
    return drives


def _path_looks_like_video_ts(path):
    if not path:
        return False
    low = os.path.normpath(path).lower().replace("/", "\\")
    if low.rstrip("\\").endswith("\\video_ts") or "\\video_ts\\" in low + "\\":
        return True
    try:
        if os.path.isdir(path):
            return os.path.isdir(os.path.join(path, "VIDEO_TS"))
    except Exception:
        pass
    return False


VIDEO_TS_SEARCH_NOTICE = (
    "La ricerca ha incontrato un DVD video (VIDEO_TS). "
    "RTAD cerca i file dati sul disco (mp3, pdf, foto), "
    "non copia il film."
)


def _walk_skips_video_ts(root, dirs, found):
    """True se questa cartella è VIDEO_TS: i file del film non si leggono.

    Una sottocartella VIDEO_TS viene tolta. Le altre cartelle restano.
    """
    root_name = os.path.basename(os.path.normpath(root or "")).lower()
    if root_name == "video_ts":
        found.append(os.path.normpath(root))
        dirs[:] = []
        return True
    kept = []
    for name in list(dirs):
        if (name or "").lower() == "video_ts":
            found.append(os.path.normpath(os.path.join(root, name)))
        else:
            kept.append(name)
    dirs[:] = kept
    return False


def _remember_video_ts_file(path, found):
    """True se il file sta in un DVD video: non entra in coda."""
    if not _path_looks_like_video_ts(path):
        return False
    found.append(os.path.normpath(path))
    return True


def message_for_cda_path(path):
    name = os.path.basename(path or "") or "traccia.cda"
    return (
        f"«{name}» non è un file audio sul disco: "
        "è un collegamento di Windows a una traccia del CD audio. "
        "RTAD non può riprodurre né trascrivere le tracce .cda. "
        "Se sul CD/DVD ci sono cartelle con mp3, pdf o foto, "
        "imposta quella cartella (o l’intera unità) e cerca lì."
    )

def _eml_text_for_chat(file_path):
    """Testo di un .eml: intestazioni e corpo, come nel lettore della posta."""
    try:
        with open(file_path, "rb") as handle:
            raw = handle.read(MAX_EML_READ_BYTES)
        try:
            msg = email.message_from_bytes(raw, policy=policy.default)
        except Exception:
            msg = email.message_from_string(
                raw.decode("utf-8", errors="ignore"),
                policy=policy.default,
            )
    except Exception:
        return ""
    try:
        return _format_email_viewer_text(msg).replace("\r\n", "\n").strip()
    except Exception:
        return ""


def extract_document_text(file_path):
    """Testo leggibile da PDF/DOCX/EPUB/testo per «Leggi documento»."""
    if not file_path or not os.path.isfile(file_path):
        return ""
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext == ".pdf":
            return "\n".join(extract_lines_from_pdf(file_path)).strip()
        if ext in (".docx", ".doc"):
            return "\n".join(extract_paragraphs_from_docx(file_path)).strip()
        if ext == ".odt" and rtad_docstruct is not None:
            struct = rtad_docstruct.extract_structure_from_odt(file_path)
            return (struct.get("plain") or "").strip()
        if ext == ".xlsx":
            return "\n".join(
                (row.get("text") or "") for row in extract_rows_from_xlsx(file_path)
            ).strip()
        if ext == ".epub":
            if rtad_epub is None:
                return ""
            return "\n".join(rtad_epub.extract_paragraphs_from_epub(file_path) or []).strip()
        if ext in (".html", ".htm"):
            try:
                with open(file_path, "rb") as f:
                    raw_data = f.read()
            except Exception:
                return ""
            if raw_data.startswith(b"\xff\xfe") or raw_data.startswith(b"\xfe\xff"):
                text = raw_data.decode("utf-16", errors="ignore")
            else:
                try:
                    text = raw_data.decode("utf-8")
                except UnicodeDecodeError:
                    text = raw_data.decode("latin1", errors="ignore")
            return strip_html_to_text(text.replace("\x00", "")).strip()
        if ext == ".eml":
            return _eml_text_for_chat(file_path)
        if ext in TEXT_LIKE_EXTS:
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    return f.read().strip()
            except Exception:
                return ""
    except Exception:
        return ""
    return ""


def extract_paragraphs_from_docx(file_path):
    """Estrae paragrafi da DOCX/OOXML. I .doc OLE non sono ZIP: restituisce [] subito."""
    try:
        magic = _read_file_magic(file_path, 4)
        if _is_ole_compound_magic(magic):
            return []
        if not _is_ooxml_zip_magic(magic):
            return []
        with zipfile.ZipFile(file_path) as z:
            try:
                info = z.getinfo("word/document.xml")
            except KeyError:
                return []
            if info.file_size > MAX_DOCX_XML_BYTES:
                return []
            xml_content = z.read("word/document.xml")
            if len(xml_content) > MAX_DOCX_XML_BYTES:
                xml_content = xml_content[:MAX_DOCX_XML_BYTES]
            tree = ET.fromstring(xml_content)
            paragraphs = []
            for p in tree.iter():
                if p.tag.endswith("p"):
                    p_text = "".join(
                        [elem.text for elem in p.iter() if elem.tag.endswith("t") and elem.text]
                    )
                    if p_text.strip():
                        paragraphs.append(p_text.strip())
            return paragraphs
    except Exception:
        return []


def _xlsx_local_tag(tag):
    return (tag or "").rsplit("}", 1)[-1]


def _xlsx_cell_shared_text(si_el):
    parts = []
    for el in si_el.iter():
        if _xlsx_local_tag(el.tag) == "t" and el.text:
            parts.append(el.text)
    return "".join(parts)


def _xlsx_format_cell_value(raw):
    """Rende leggibili seriali data/ora Excel (es. 46175.02 → gg/mm/aaaa hh:mm)."""
    s = (raw or "").strip()
    if not s:
        return s
    try:
        num = float(s.replace(",", "."))
    except Exception:
        return s
    if s.lower() in ("nan", "inf", "-inf"):
        return s
    try:
        if 0 < num < 1:
            total_sec = int(round(num * 86400))
            hh = total_sec // 3600
            mm = (total_sec % 3600) // 60
            ss = total_sec % 60
            if ss:
                return f"{hh:02d}:{mm:02d}:{ss:02d}"
            return f"{hh:02d}:{mm:02d}"
        if 20000 <= num < 100000:
            base = datetime.datetime(1899, 12, 30)
            dt = base + datetime.timedelta(days=num)
            if abs(num - int(num)) < 1e-9:
                return dt.strftime("%d/%m/%Y")
            return dt.strftime("%d/%m/%Y %H:%M")
    except Exception:
        return s
    if abs(num - int(num)) < 1e-9 and abs(num) < 1e12:
        return str(int(num))
    return s


def extract_rows_from_xlsx(file_path, max_rows=50000):
    """Estrae righe di testo da .xlsx (OOXML, senza openpyxl).

    Restituisce lista di dict: sheet, row (1-based), text.
    """
    out = []
    if not file_path or not os.path.isfile(file_path):
        return out
    try:
        magic = _read_file_magic(file_path, 4)
        if not _is_ooxml_zip_magic(magic):
            return out
        with zipfile.ZipFile(file_path) as z:
            names = set(z.namelist())
            shared = []
            if "xl/sharedStrings.xml" in names:
                raw = z.read("xl/sharedStrings.xml")
                if len(raw) > MAX_DOCX_XML_BYTES:
                    raw = raw[:MAX_DOCX_XML_BYTES]
                tree = ET.fromstring(raw)
                for si in tree.iter():
                    if _xlsx_local_tag(si.tag) == "si":
                        shared.append(_xlsx_cell_shared_text(si))

            sheet_metas = []  # (name, path)
            if "xl/workbook.xml" in names:
                wb_raw = z.read("xl/workbook.xml")
                if len(wb_raw) > MAX_DOCX_XML_BYTES:
                    wb_raw = wb_raw[:MAX_DOCX_XML_BYTES]
                wb = ET.fromstring(wb_raw)
                rid_to_target = {}
                if "xl/_rels/workbook.xml.rels" in names:
                    rel_raw = z.read("xl/_rels/workbook.xml.rels")
                    rel_root = ET.fromstring(rel_raw)
                    for rel in rel_root.iter():
                        if _xlsx_local_tag(rel.tag) != "Relationship":
                            continue
                        rid = rel.attrib.get("Id") or ""
                        target = (rel.attrib.get("Target") or "").replace("\\", "/")
                        if rid and target:
                            if not target.startswith("xl/"):
                                target = "xl/" + target.lstrip("/")
                            rid_to_target[rid] = target
                for sh in wb.iter():
                    if _xlsx_local_tag(sh.tag) != "sheet":
                        continue
                    name = (sh.attrib.get("name") or "Foglio").strip() or "Foglio"
                    rid = (
                        sh.attrib.get(
                            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
                        )
                        or sh.attrib.get("r:id")
                        or ""
                    )
                    target = rid_to_target.get(rid) or ""
                    if target and target in names:
                        sheet_metas.append((name, target))
            if not sheet_metas:
                for n in sorted(names):
                    if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"):
                        sheet_metas.append((os.path.basename(n), n))

            limit = max(1, int(max_rows or 50000))
            for sheet_name, sheet_path in sheet_metas:
                if len(out) >= limit:
                    break
                try:
                    info = z.getinfo(sheet_path)
                except KeyError:
                    continue
                if info.file_size > MAX_DOCX_XML_BYTES:
                    continue
                sheet_raw = z.read(sheet_path)
                if len(sheet_raw) > MAX_DOCX_XML_BYTES:
                    sheet_raw = sheet_raw[:MAX_DOCX_XML_BYTES]
                sheet_tree = ET.fromstring(sheet_raw)
                for row_el in sheet_tree.iter():
                    if _xlsx_local_tag(row_el.tag) != "row":
                        continue
                    try:
                        row_num = int(row_el.attrib.get("r") or 0)
                    except Exception:
                        row_num = 0
                    cells = []
                    for c in row_el:
                        if _xlsx_local_tag(c.tag) != "c":
                            continue
                        ctype = c.attrib.get("t") or ""
                        val = ""
                        if ctype == "s":
                            v_el = None
                            for child in c:
                                if _xlsx_local_tag(child.tag) == "v":
                                    v_el = child
                                    break
                            try:
                                idx = int((v_el.text if v_el is not None else "") or -1)
                            except Exception:
                                idx = -1
                            if 0 <= idx < len(shared):
                                val = shared[idx]
                        elif ctype == "inlineStr":
                            for child in c.iter():
                                if _xlsx_local_tag(child.tag) == "t" and child.text:
                                    val += child.text
                        else:
                            v_el = None
                            for child in c:
                                if _xlsx_local_tag(child.tag) == "v":
                                    v_el = child
                                    break
                            if v_el is not None and v_el.text:
                                val = _xlsx_format_cell_value(v_el.text)
                        val = (val or "").strip()
                        if val:
                            cells.append(val)
                    if not cells:
                        continue
                    if row_num <= 0:
                        row_num = len(out) + 1
                    text = " | ".join(cells)
                    out.append({
                        "sheet": sheet_name,
                        "row": row_num,
                        "text": text,
                    })
                    if len(out) >= limit:
                        break
        return out
    except Exception:
        return []


PDF_READ_MAX_BYTES = 40 * 1024 * 1024

# Marcatori tipici di stream immagine / struttura PDF (non testo leggibile)
_PDF_IMAGE_MARKERS = (
    b"/Subtype/Image",
    b"/Subtype /Image",
    b"/Image/Height",
    b"/BitsPerComponent",
    b"/ColorSpace/DeviceRGB",
    b"/ColorSpace /DeviceRGB",
    b"/ColorSpace/DeviceGray",
)
_PDF_STRUCT_NOISE = re.compile(
    r"(endstream|endobj|startxref|/Type\s*/XObject|/Filter\s*/FlateDecode|"
    r"/ColorSpace|/BitsPerComponent|/Subtype\s*/Image|DeviceRGB|DeviceGray)",
    re.IGNORECASE,
)
# Cap testo da parsare per stream (anti regex/GIL su PDF brochure/scansioni)
_PDF_TEXT_PARSE_MAX = 1 * 1024 * 1024
# Max stream content da esaminare in una sola ricerca
_PDF_MAX_CONTENT_STREAMS = 120
# Gap TJ (millesimi di text-space): sopra soglia ≈ spazio tra parole (CID senza glyph space)
_PDF_TJ_SPACE_THRESHOLD = 120
# Non tentare inflate “a caso” su stream non-Flate enormi
_PDF_GUESS_INFLATE_MAX = 256 * 1024
# Evita inflate lunghi SOLO se ancora sospetti; i content stream utili possono superare 512KB
_PDF_INFLATE_MAX = 512 * 1024
_PDF_CONTENT_INFLATE_MAX = 8 * 1024 * 1024
_PDF_FILTER_FLATE = re.compile(
    br"/Filter\s*(?:/\s*(?:FlateDecode|Fl)\b|\[\s*/\s*(?:FlateDecode|Fl)\b)"
)
_PDF_FILTER_DCT = re.compile(
    br"/Filter\s*(?:/\s*(?:DCTDecode|DCT)\b|\[\s*/\s*(?:DCTDecode|DCT)\b)"
)


def _pdf_dict_has_flate(dict_blob):
    return bool(dict_blob and _PDF_FILTER_FLATE.search(dict_blob))


def _pdf_dict_has_dct(dict_blob):
    return bool(dict_blob and _PDF_FILTER_DCT.search(dict_blob))


def _pdf_dict_is_image(dict_blob):
    if not dict_blob:
        return False
    if b"/Subtype" in dict_blob and b"/Image" in dict_blob:
        return True
    if any(m in dict_blob for m in _PDF_IMAGE_MARKERS):
        return True
    # Width+Height senza Font/Resources → quasi certamente immagine
    has_wh = (b"/Width" in dict_blob or b"/W " in dict_blob) and (
        b"/Height" in dict_blob or b"/H " in dict_blob
    )
    if has_wh and b"/Font" not in dict_blob and b"/Resources" not in dict_blob:
        return True
    return False


def _pdf_stream_has_text_ops(data: bytes) -> bool:
    """True se BT/ET e un operatore di testo, non due byte casuali in un'immagine."""
    if not data or b"BT" not in data or b"ET" not in data:
        return False
    return (
        b" Tj" in data
        or b"\nTj" in data
        or b"\rTj" in data
        or b")Tj" in data
        or b">Tj" in data
        or b" TJ" in data
        or b"\nTJ" in data
        or b"]TJ" in data
        or b")'" in data
    )


def _pdf_bytes_look_like_content(data: bytes) -> bool:
    """True se lo stream sembra contenuto di pagina (operatori testo), non binario grezzo.

    Una ricevuta iText mette un byte vuoto tra le lettere (UTF-16). Quei null
    non bastano a scambiarla per un'immagine: prima si guardano BT e Tj.
    """
    if not data or len(data) < 4:
        return False
    if _pdf_stream_has_text_ops(data):
        return True
    sample = data[:8000]
    nul = sample.count(b"\x00")
    if nul > len(sample) // 10:
        return False
    has_text_op = (
        (b"Tj" in data)
        or (b"TJ" in data)
        or (b"'" in data and b"(" in data)
    )
    if not has_text_op:
        return False
    return len(data) <= 64 * 1024


def extract_lines_from_pdf(file_path, deadline=None):
    """Estrae righe di testo da un PDF senza librerie esterne."""
    if deadline is None:
        deadline = time.monotonic() + FILE_CONTENT_SOFT_TIMEOUT_PDF_SEC
    try:
        with open(file_path, "rb") as f:
            raw = f.read(PDF_READ_MAX_BYTES)
    except Exception as e:
        logging.debug(f"Errore lettura PDF {file_path}: {e}")
        return []
    return extract_lines_from_pdf_bytes(raw, deadline=deadline, source_label=file_path)


def _pdf_piece_needs_space(prev: str, nxt: str) -> bool:
    """Spazio tra due pezzi solo se sono parole diverse.

    Un PDF giustificato stacca spesso l'ultima cifra o l'ultima lettera:
    «202» + «7», «2» + «,» + «8», «milion» + «i», «T» + «ale».
    """
    if not prev or not nxt:
        return False
    if prev.endswith("\n") or nxt.startswith("\n"):
        return False
    if prev[-1].isspace() or nxt[0].isspace():
        return False
    left = prev.rstrip()
    right = nxt.lstrip()
    if not left or not right:
        return False
    end_char = left[-1]
    start_char = right[0]
    if end_char.isdigit() and start_char.isdigit():
        return False
    if end_char.isdigit() and start_char in ",.":
        return False
    if end_char in ",." and start_char.isdigit():
        return False
    if start_char in ",.;:!?”)»)]":
        return False
    if end_char in "“‘«(":
        return False
    if end_char == "-" or start_char == "-":
        return False
    if right == "Vi" and end_char.islower():
        last = left.split()[-1] if left.split() else left
        if len(last) >= 4:
            return False
    if len(left) == 1 and end_char.isupper() and start_char.islower():
        return False
    if end_char.isalpha() and right.isalpha() and right.islower() and len(right) <= 2:
        return False
    return True


def extract_lines_from_pdf_bytes(raw, deadline=None, source_label=""):
    """Estrae righe di testo da byte PDF (file o allegato email)."""
    if deadline is None:
        deadline = time.monotonic() + FILE_CONTENT_SOFT_TIMEOUT_PDF_SEC
    if not raw:
        return []
    label = source_label or "pdf-bytes"

    if not raw.startswith(b"%PDF"):
        return _pdf_fallback_crude_lines(raw)

    font_cmaps, default_cmap = _pdf_build_font_cmaps(raw, deadline=deadline)

    pieces = []
    pos = 0
    stream_count = 0
    content_used = 0
    while True:
        if time.monotonic() > deadline:
            logging.warning(f"PDF interrotto per tempo massimo: {label}")
            break
        if content_used >= _PDF_MAX_CONTENT_STREAMS:
            break
        # find senza regex su tutto il residuo (più sicuro su brochure enormi)
        m_at = raw.find(b"stream", pos)
        if m_at < 0:
            break
        after = m_at + 6
        if after + 1 < len(raw) and raw[after:after + 2] == b"\r\n":
            start = after + 2
        elif after < len(raw) and raw[after:after + 1] in (b"\n", b"\r"):
            start = after + 1
        else:
            pos = after
            continue
        end = raw.find(b"endstream", start)
        if end < 0:
            break
        stream = raw[start:end]
        if stream.endswith(b"\r\n"):
            stream = stream[:-2]
        elif stream.endswith(b"\n") or stream.endswith(b"\r"):
            stream = stream[:-1]

        dict_start = raw.rfind(b"<<", max(pos, start - 1600), start)
        dict_blob = raw[dict_start:start] if dict_start != -1 else b""

        if _pdf_dict_is_image(dict_blob):
            pos = end + 9
            continue

        is_flate = _pdf_dict_has_flate(dict_blob)
        if is_flate:
            if len(stream) > _PDF_CONTENT_INFLATE_MAX:
                pos = end + 9
                continue
            data = _pdf_inflate_stream(stream)
        else:
            data = stream
            if (
                not _pdf_bytes_look_like_content(data)
                and len(stream) <= _PDF_GUESS_INFLATE_MAX
            ):
                inflated = _pdf_inflate_stream(stream)
                if _pdf_bytes_look_like_content(inflated):
                    data = inflated

        if _pdf_bytes_look_like_content(data):
            pieces.extend(
                _pdf_text_from_content_stream(
                    data,
                    default_cmap,
                    font_cmaps=font_cmaps,
                    deadline=deadline,
                )
            )
            content_used += 1
        stream_count += 1
        if stream_count % 4 == 0:
            time.sleep(0)
        pos = end + 9

    # Unisci pezzi preservando \n da ' / " / T*; spazio solo tra pezzi sulla stessa riga
    blob_parts = []
    for p in pieces:
        if not p:
            continue
        if blob_parts and _pdf_piece_needs_space(blob_parts[-1], p):
            blob_parts.append(" ")
        blob_parts.append(p)
    blob = "".join(blob_parts)
    blob = blob.replace("\r\n", "\n").replace("\r", "\n")
    blob = _pdf_normalize_control_spaces(blob)
    blob = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", blob)
    blob = _pdf_trim_binary_tail(blob)
    blob = _pdf_soften_camel_glued(blob)
    lines = []
    for part in blob.split("\n"):
        part = re.sub(r"[ \t]+", " ", part).strip()
        if not part:
            continue
        chunks = []
        if len(part) <= 240:
            chunks.append(part)
        else:
            while part:
                if len(part) <= 240:
                    chunks.append(part)
                    break
                cut = part.rfind(" ", 0, 240)
                if cut < 40:
                    cut = 240
                chunks.append(part[:cut].strip())
                part = part[cut:].strip()
        for chunk in chunks:
            if not chunk or _pdf_looks_like_garbage(chunk):
                continue
            lines.append(chunk)

    return lines


def _pdf_unescape_literal_bytes(raw):
    """Unescape PDF literal string → bytes grezzi (prima della decodifica testo)."""
    out = bytearray()
    i = 0
    n = len(raw)
    while i < n:
        b = raw[i]
        if b == 0x5C and i + 1 < n:
            nxt = raw[i + 1]
            if nxt == 0x6E:
                out.append(0x0A)
                i += 2
            elif nxt == 0x72:
                out.append(0x0D)
                i += 2
            elif nxt == 0x74:
                out.append(0x09)
                i += 2
            elif nxt == 0x62:
                out.append(0x08)
                i += 2
            elif nxt == 0x66:
                out.append(0x0C)  # \f form-feed: spesso CID per '('
                i += 2
            elif nxt in (0x28, 0x29, 0x5C):
                out.append(nxt)
                i += 2
            elif 0x30 <= nxt <= 0x37:
                j = i + 1
                octal = bytearray()
                while j < n and len(octal) < 3 and 0x30 <= raw[j] <= 0x37:
                    octal.append(raw[j])
                    j += 1
                try:
                    out.append(int(octal.decode("ascii"), 8) & 0xFF)
                except Exception:
                    pass
                i = j
            else:
                out.append(nxt)
                i += 2
        else:
            out.append(b)
            i += 1
    return bytes(out)


def _pdf_unescape_literal(raw):
    out = _pdf_unescape_literal_bytes(raw)
    try:
        return out.decode("utf-8")
    except UnicodeDecodeError:
        return out.decode("latin1", errors="ignore")


def _pdf_utf16_hex_to_str(hx):
    cleaned = re.sub(br"[^0-9A-Fa-f]", b"", hx)
    if len(cleaned) % 2:
        cleaned = cleaned[:-1]
    if not cleaned:
        return ""
    try:
        data = bytes.fromhex(cleaned.decode("ascii"))
    except Exception:
        return ""
    if len(data) >= 2:
        try:
            return data.decode("utf-16-be")
        except Exception:
            pass
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin1", errors="ignore")


def _pdf_cmap_from_tounicode_data(data):
    """Parsa beginbfchar/beginbfrange → codice CID (int) → carattere.

    La lista fra parentesi quadre si legge una volta sola (2.0.15).
    I segni dentro la lista non sono l'inizio di un intervallo:
    sulla ricevuta Yoast quella seconda passata scriveva opqrstu.
    """
    cmap = {}
    if not data:
        return cmap
    for sm in re.finditer(br"[0-9]+\s+beginbfchar(.*?)endbfchar", data, flags=re.S):
        for src, dst in re.findall(
            br"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", sm.group(1)
        ):
            try:
                cmap[int(src, 16)] = _pdf_utf16_hex_to_str(dst)
            except Exception:
                continue
    for sm in re.finditer(br"[0-9]+\s+beginbfrange(.*?)endbfrange", data, flags=re.S):
        body = sm.group(1)

        def _take_list(match):
            try:
                start_c = int(match.group(1), 16)
                end_c = int(match.group(2), 16)
            except Exception:
                return b" "
            dests = re.findall(br"<([0-9A-Fa-f]+)>", match.group(3))
            for i, code in enumerate(range(start_c, end_c + 1)):
                if i >= len(dests):
                    break
                try:
                    cmap[code] = _pdf_utf16_hex_to_str(dests[i])
                except Exception:
                    continue
            return b" "

        body = re.sub(
            br"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*\[(.*?)\]",
            _take_list,
            body,
            flags=re.S,
        )
        for a, b, dst in re.findall(
            br"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", body
        ):
            try:
                start_c, end_c = int(a, 16), int(b, 16)
                base = int(dst, 16)
                nbytes = max(1, len(dst) // 2)
            except Exception:
                continue
            if end_c < start_c:
                continue
            for i, code in enumerate(range(start_c, end_c + 1)):
                hx = f"{base + i:0{nbytes * 2}X}".encode("ascii")
                cmap[code] = _pdf_utf16_hex_to_str(hx)
    return cmap


def _pdf_obj_num_before(raw, pos, lookback=2500):
    """Numero oggetto più vicino prima di pos (`N 0 obj`), o -1.

    lookback ampio: i font con /Widths lunghi mettono /ToUnicode a >240 byte
    dall'intestazione oggetto (es. sample-multilingual-text.pdf).
    """
    window = raw[max(0, pos - max(240, int(lookback))):pos]
    matches = list(re.finditer(br"(\d+)\s+0\s+obj", window))
    if not matches:
        return -1
    try:
        return int(matches[-1].group(1))
    except Exception:
        return -1


def _pdf_build_font_cmaps(raw, deadline=None):
    """ToUnicode per font (1.6.6, object stream in 1.8.9).

    Prima le CMap venivano fuse in una sola: su PDF multi-font lo stesso CID
    mappa a caratteri diversi → testo spazzatura. Ora:
      - cmap per oggetto ToUnicode
      - associazione nome risorsa (/F1, /TT0, …) → cmap del font
      - /ToUnicode e /Font anche dentro uno stream /ObjStm compresso
      - default solo se c'è una sola CMap (PDF mono-font)

    Restituisce (font_cmaps, default_cmap).
    """
    obj_cmaps = {}
    orphan_cmaps = []
    pos = 0
    while True:
        if deadline is not None and time.monotonic() > deadline:
            break
        m = re.search(br"stream\r?\n", raw[pos:])
        if not m:
            break
        start = pos + m.end()
        end = raw.find(b"endstream", start)
        if end < 0:
            break
        stream = raw[start:end]
        if stream.endswith(b"\r\n"):
            stream = stream[:-2]
        elif stream.endswith(b"\n") or stream.endswith(b"\r"):
            stream = stream[:-1]
        dict_start = raw.rfind(b"<<", max(pos, start - 1600), start)
        dict_blob = raw[dict_start:start] if dict_start != -1 else b""
        stream_pos = pos
        pos = end + 9
        if _pdf_dict_is_image(dict_blob):
            continue
        if _pdf_dict_has_flate(dict_blob):
            if len(stream) > _PDF_CONTENT_INFLATE_MAX:
                continue
            data = _pdf_inflate_stream(stream)
        else:
            data = stream
            if (
                b"beginbfchar" not in stream
                and b"beginbfrange" not in stream
                and len(stream) <= _PDF_GUESS_INFLATE_MAX
            ):
                inflated = _pdf_inflate_stream(stream)
                if b"beginbfchar" in inflated or b"beginbfrange" in inflated:
                    data = inflated
        if b"beginbfchar" not in data and b"beginbfrange" not in data:
            continue
        cmap = _pdf_cmap_from_tounicode_data(data)
        if not cmap:
            continue
        obj_n = _pdf_obj_num_before(raw, stream_pos if dict_start < 0 else dict_start)
        if obj_n >= 0:
            obj_cmaps[obj_n] = cmap
        else:
            orphan_cmaps.append(cmap)

    font_obj_to_tu = {}
    for m in re.finditer(br"/ToUnicode\s+(\d+)\s+0\s+R", raw):
        try:
            tu = int(m.group(1))
        except Exception:
            continue
        fobj = _pdf_obj_num_before(raw, m.start())
        if fobj >= 0:
            font_obj_to_tu[fobj] = tu

    extra_bodies = {}
    if b"ObjStm" in raw and rtad_docstruct is not None:
        if deadline is None or time.monotonic() <= deadline:
            try:
                extra_bodies = rtad_docstruct.pdf_object_stream_bodies(raw) or {}
            except Exception:
                extra_bodies = {}
    for obj_num, body in extra_bodies.items():
        if not body or b"/ToUnicode" not in body:
            continue
        tm = re.search(br"/ToUnicode\s+(\d+)\s+0\s+R", body)
        if not tm:
            continue
        try:
            font_obj_to_tu[int(obj_num)] = int(tm.group(1))
        except Exception:
            continue

    def _map_font_resource_body(body, into):
        for fm in re.finditer(
            br"/([A-Za-z][#A-Za-z0-9._+\-]*)\s+(\d+)\s+0\s+R", body
        ):
            try:
                name = fm.group(1).decode("latin1")
                fobj = int(fm.group(2))
            except Exception:
                continue
            tu = font_obj_to_tu.get(fobj)
            if tu is not None and tu in obj_cmaps:
                into[name] = obj_cmaps[tu]
            elif fobj in obj_cmaps:
                into[name] = obj_cmaps[fobj]

    font_cmaps = {}

    def _consume_font_blob(blob):
        if not blob or b"/Font" not in blob:
            return
        for m in re.finditer(br"/Font\s*<<((?:[^>]|>(?!>)){0,4000})>>", blob):
            _map_font_resource_body(m.group(1), font_cmaps)
        for m in re.finditer(br"/Font\s+(\d+)\s+0\s+R", blob):
            try:
                dict_obj = int(m.group(1))
            except Exception:
                continue
            body = _pdf_object_dict_body(raw, dict_obj)
            if not body:
                body = extra_bodies.get(dict_obj, b"")
            if body:
                _map_font_resource_body(body, font_cmaps)

    _consume_font_blob(raw)
    for body in extra_bodies.values():
        _consume_font_blob(body)

    all_cmaps = list(obj_cmaps.values()) + orphan_cmaps
    if len(all_cmaps) == 1:
        default_cmap = all_cmaps[0]
    elif len(font_cmaps) == 1:
        default_cmap = next(iter(font_cmaps.values()))
    else:
        default_cmap = {}
    return font_cmaps, default_cmap


def _pdf_object_dict_body(raw, obj_num):
    """Restituisce i byte interni di `N 0 obj << … >>` (best-effort, no xref)."""
    if obj_num < 0:
        return b""
    m = re.search(
        rb"(?:^|\n)" + str(obj_num).encode("ascii") + rb"\s+0\s+obj\b",
        raw,
    )
    if not m:
        return b""
    start = raw.find(b"<<", m.end())
    if start < 0 or start - m.end() > 80:
        return b""
    depth = 0
    i = start
    n = len(raw)
    while i < n - 1 and i - start < 8000:
        if raw[i:i + 2] == b"<<":
            depth += 1
            i += 2
            continue
        if raw[i:i + 2] == b">>":
            depth -= 1
            i += 2
            if depth <= 0:
                return raw[start + 2:i - 2]
            continue
        i += 1
    return b""


def _pdf_parse_tounicode_cmaps(raw, deadline=None):
    """Compat: CMap di default (mono-font) oppure vuota se multi-font."""
    _fonts, default_cmap = _pdf_build_font_cmaps(raw, deadline=deadline)
    return default_cmap


def _pdf_decode_cid_bytes(data, cmap):
    """Decodifica stringa a 2 byte (Identity-H / CID) con ToUnicode."""
    if not data:
        return ""
    if len(data) % 2 == 1:
        data = data[1:]
    chars = []
    for i in range(0, len(data) - 1, 2):
        code = (data[i] << 8) | data[i + 1]
        ch = cmap.get(code)
        if ch:
            chars.append(ch)
        elif data[i] == 0 and 32 <= data[i + 1] < 127:
            chars.append(chr(data[i + 1]))
    return "".join(chars)


def _pdf_cmap_mostly_bytes(cmap):
    """True se la CMap è tipica di font semplici (codici 0–255), non CID."""
    if not cmap:
        return False
    keys = list(cmap.keys())
    sample = keys if len(keys) <= 64 else keys[:: max(1, len(keys) // 64)]
    if not sample:
        return False
    return sum(1 for k in sample if 0 <= int(k) < 256) >= max(1, int(len(sample) * 0.85))


def _pdf_decode_byte_cmap(data, cmap):
    """Decodifica stringa a 1 byte con ToUnicode (TrueType/Type1 semplici)."""
    if not data:
        return ""
    chars = []
    for b in data:
        ch = cmap.get(b)
        if ch:
            chars.append(ch)
        elif 32 <= b < 127:
            chars.append(chr(b))
    return "".join(chars)


def _pdf_looks_like_cid_bytes(data):
    if not data or len(data) < 2:
        return False
    sample = data[: min(len(data), 200)]
    if len(sample) < 2:
        return False
    nulls = sample.count(b"\x00")
    return nulls >= max(1, len(sample) // 4)


def _pdf_bytes_to_text(data, cmap):
    if not data:
        return ""
    if cmap:
        if _pdf_cmap_mostly_bytes(cmap) and not _pdf_looks_like_cid_bytes(data):
            mapped = _pdf_decode_byte_cmap(data, cmap)
            if mapped:
                return mapped
        if _pdf_looks_like_cid_bytes(data) or (
            len(data) % 2 == 0 and len(data) >= 2 and b"\x00" in data
        ):
            mapped = _pdf_decode_cid_bytes(data, cmap)
            if mapped:
                return mapped
        if _pdf_cmap_mostly_bytes(cmap):
            mapped = _pdf_decode_byte_cmap(data, cmap)
            if mapped:
                return mapped
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin1", errors="ignore")


def _pdf_hex_to_str(hex_body, cmap=None):
    cleaned = re.sub(br"[^0-9A-Fa-f]", b"", hex_body)
    if len(cleaned) % 2:
        cleaned = cleaned[:-1]
    if not cleaned:
        return ""
    try:
        data = bytes.fromhex(cleaned.decode("ascii"))
    except Exception:
        return ""
    if cmap:
        if _pdf_cmap_mostly_bytes(cmap) and not _pdf_looks_like_cid_bytes(data):
            mapped = _pdf_decode_byte_cmap(data, cmap)
            if mapped:
                return mapped
        if len(cleaned) % 4 == 0 or _pdf_looks_like_cid_bytes(data):
            mapped = _pdf_decode_cid_bytes(data, cmap)
            if mapped:
                return mapped
        if _pdf_cmap_mostly_bytes(cmap):
            mapped = _pdf_decode_byte_cmap(data, cmap)
            if mapped:
                return mapped
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin1", errors="ignore")


def _pdf_join_tj_parts(parts, space_threshold=None):
    """Unisce operandi TJ: numeri grandi = gap → spazio (es. Batteria[-250]interna)."""
    if space_threshold is None:
        space_threshold = _PDF_TJ_SPACE_THRESHOLD
    out = []
    for item in parts:
        if isinstance(item, (int, float)):
            if abs(float(item)) >= space_threshold:
                if out and not out[-1].endswith((" ", "\n", "\t")):
                    out.append(" ")
            continue
        s = item or ""
        if not s:
            continue
        out.append(s)
    return "".join(out)


def _pdf_soften_camel_glued(text):
    """Inserisce spazi su confini lower→Upper / lettera↔cifra (titoli stilizzati).

    Non tocca sequenze tutte minuscole (quelle dipendono dai gap TJ).
    Un «Vi» di cortesia attaccato, come proporVi, resta unito:
    la maiuscola deve aprire una parola di almeno tre lettere (HelloWorld).
    Un codice resta unito: ASIN, partita IVA, i9, DDR5. Lo spazio
    lettera-cifra nasce solo da una parola minuscola, non da una sigla.
    """
    if not text or len(text) < 4:
        return text
    text = re.sub(
        r"([a-zàèéìòù])([A-ZÀÈÉÌÒÙ][a-zàèéìòù]{2,})",
        r"\1 \2",
        text,
    )
    text = re.sub(
        r"([a-zàèéìòù]{3,})(\d)",
        r"\1 \2",
        text,
    )
    text = re.sub(
        r"(\d)([A-ZÀÈÉÌÒÙ][a-zàèéìòù]{2,})",
        r"\1 \2",
        text,
    )
    return text


def _pdf_normalize_control_spaces(text):
    """Converte placeholder spazio (ToUnicode/custom) in spazi veri.

    Ogni PDF può mappare lo spazio diversamente (Acer \\x00\\x03, Focus \\x06…).
    I controlli vanno sostituiti con spazio, non solo cancellati.
    """
    if not text:
        return text
    text = text.replace("\x00\x03", " ")
    text = text.replace("\x00\x20", " ")
    text = text.replace("\x00\x02", " ")
    text = text.replace("\x00\xa0", " ")
    text = text.replace("\x01\x8e", " • ")
    text = text.replace("\x8e", " • ")
    text = re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f]+", " ", text)
    text = text.replace("\x00", "")
    return text


def _pdf_text_from_content_stream(
    data: bytes, cmap: dict = None, font_cmaps: dict = None, deadline=None
) -> list:
    """Estrae stringhe Tj/TJ; rispetta /Nome size Tf per la CMap del font.

    Nei TJ i numeri di posizionamento grandi diventano spazi tra parole
    (tipico CID senza glyph dello spazio → «Batteriainterna»).
    """
    if cmap is None:
        cmap = {}
    if font_cmaps is None:
        font_cmaps = {}
    if not data:
        return []
    if len(data) > _PDF_TEXT_PARSE_MAX:
        data = data[:_PDF_TEXT_PARSE_MAX]
    pieces = []
    n = len(data)
    i = 0
    current_cmap = cmap
    current_y = None
    last_y = None
    current_size = 12.0
    pending_nl = False

    def _line_gap():
        return max(2.0, float(current_size or 12) * 0.45)

    def _numbers_before(pos, count):
        """Gli ultimi `count` numeri subito prima di pos, dal primo all'ultimo."""
        j = pos
        found = []
        while len(found) < count and j > 0:
            j -= 1
            while j >= 0 and data[j] in b" \t\r\n\x00":
                j -= 1
            if j < 0:
                break
            end = j + 1
            while j > 0 and data[j - 1] in b"0123456789.+-":
                j -= 1
            try:
                found.append(float(data[j:end]))
            except ValueError:
                return None
        if len(found) < count:
            return None
        found.reverse()
        return found

    def _emit(text, break_before=False):
        """Aggiunge il pezzo. Se l'altezza sulla pagina è cambiata, prima va a capo."""
        nonlocal last_y, pending_nl
        if text is None:
            return
        text = str(text)
        if text == "":
            return
        forced = break_before or pending_nl or text.startswith("\n")
        body = text[1:] if text.startswith("\n") else text
        moved = (
            current_y is not None
            and last_y is not None
            and abs(current_y - last_y) > _line_gap()
        )
        pending_nl = False
        if current_y is not None:
            last_y = current_y
        if (forced or moved) and body != "":
            if not pieces or not str(pieces[-1]).endswith("\n"):
                pieces.append("\n")
            pieces.append(body)
            return
        pieces.append(body if text.startswith("\n") else text)

    def _read_literal(start_paren):
        """Legge (...) bilanciato. \\n \\b \\f e gli ottali si sciolgono dopo.

        In una ricevuta iText l'apostrofo è il byte 10, scritto \\n: non è la lettera n.
        """
        j = start_paren + 1
        raw = bytearray()
        while j < n:
            b = data[j]
            if b == 0x5C and j + 1 < n:
                raw.append(0x5C)
                raw.append(data[j + 1])
                j += 2
                if 0x30 <= raw[-1] <= 0x37:
                    extra = 1
                    while extra < 3 and j < n and 0x30 <= data[j] <= 0x37:
                        raw.append(data[j])
                        j += 1
                        extra += 1
                continue
            if b == 0x29:  # )
                return _pdf_unescape_literal_bytes(bytes(raw)), j + 1
            raw.append(b)
            j += 1
            if len(raw) > 16384:
                return _pdf_unescape_literal_bytes(bytes(raw)), j
        return _pdf_unescape_literal_bytes(bytes(raw)), j

    def _skip_ws(j):
        while j < n and data[j] in b" \t\r\n\f\0":
            j += 1
        return j

    def _read_number(j):
        """Legge numero PDF (gap TJ); ritorna (float|None, nuovo_indice)."""
        start = j
        if j < n and data[j] in b"+-":
            j += 1
        if j >= n or data[j] not in b"0123456789.":
            return None, start
        saw_digit = False
        while j < n and data[j] in b"0123456789.":
            if data[j] != 0x2E:
                saw_digit = True
            j += 1
        if not saw_digit:
            return None, start
        try:
            return float(data[start:j]), j
        except ValueError:
            return None, start

    while i < n:
        if deadline is not None and (i & 0xFFFF) == 0 and time.monotonic() > deadline:
            break
        b = data[i]
        if b == 0x2F and font_cmaps:  # /Nome … Tf → cambia font/CMap
            j = i + 1
            while j < n and data[j] not in b" \t\r\n\f\0<>[]()/":
                j += 1
            if j > i + 1:
                try:
                    fname = data[i + 1:j].decode("latin1")
                except Exception:
                    fname = ""
                k = _skip_ws(j)
                num = k
                if num < n and data[num] in b"+-.0123456789":
                    num += 1
                    while num < n and data[num] in b"0123456789.":
                        num += 1
                    k2 = _skip_ws(num)
                    if k2 + 1 < n and data[k2:k2 + 2] == b"Tf":
                        current_cmap = font_cmaps.get(fname, cmap)
                        try:
                            current_size = float(data[k:num]) or current_size
                        except ValueError:
                            pass
                        i = k2 + 2
                        continue
            i = j if j > i else i + 1
            continue
        if b == 0x54 and i + 1 < n and data[i + 1] == 0x6D:  # Tm: altezza assoluta
            if i == 0 or data[i - 1] in b" \t\r\n\x00":
                nums = _numbers_before(i, 6)
                if nums:
                    current_y = nums[5]
                i += 2
                continue
        if b == 0x54 and i + 1 < n and data[i + 1] in (0x64, 0x44):  # Td / TD
            if i == 0 or data[i - 1] in b" \t\r\n\x00":
                nums = _numbers_before(i, 2)
                if nums and abs(nums[1]) > _line_gap():
                    pending_nl = True
                    if current_y is not None:
                        current_y = current_y + nums[1]
                i += 2
                continue
        if b == 0x54 and i + 1 < n and data[i + 1] == 0x2A:  # T* = nuova riga
            pieces.append("\n")
            pending_nl = False
            if current_y is not None:
                last_y = current_y
            i += 2
            continue
        if b == 0x28:  # (
            lit, j = _read_literal(i)
            k = _skip_ws(j)
            if k + 1 < n and data[k:k + 2] == b"Tj":
                _emit(_pdf_bytes_to_text(lit, current_cmap))
                i = k + 2
                continue
            if k < n and data[k:k + 1] in (b"'", b'"'):
                # ' e " = vai a capo e mostra testo
                _emit(_pdf_bytes_to_text(lit, current_cmap), break_before=True)
                i = k + 1
                continue
            i = j
            continue
        if b == 0x3C:  # < hex >
            j = i + 1
            hx = bytearray()
            while j < n and data[j] != 0x3E:
                c = data[j]
                if (0x30 <= c <= 0x39) or (0x41 <= c <= 0x46) or (0x61 <= c <= 0x66) or c in b" \t\r\n":
                    hx.append(c)
                    j += 1
                    if len(hx) > 16384:
                        break
                else:
                    break
            if j < n and data[j] == 0x3E:
                j += 1
                k = _skip_ws(j)
                if k + 1 < n and data[k:k + 2] == b"Tj":
                    _emit(_pdf_hex_to_str(bytes(hx), current_cmap))
                    i = k + 2
                    continue
            i += 1
            continue
        if b == 0x5B:  # [ ... ] TJ
            j = i + 1
            parts = []
            depth = 1
            while j < n and depth:
                if deadline is not None and (j & 0xFFFF) == 0 and time.monotonic() > deadline:
                    depth = 0
                    break
                if data[j] == 0x28:  # (
                    lit, j2 = _read_literal(j)
                    parts.append(_pdf_bytes_to_text(lit, current_cmap))
                    j = j2
                    continue
                if data[j] == 0x3C:  # <
                    j2 = j + 1
                    hx = bytearray()
                    while j2 < n and data[j2] != 0x3E:
                        c = data[j2]
                        if (0x30 <= c <= 0x39) or (0x41 <= c <= 0x46) or (0x61 <= c <= 0x66) or c in b" \t\r\n":
                            hx.append(c)
                            j2 += 1
                            if len(hx) > 16384:
                                break
                        else:
                            break
                    if j2 < n and data[j2] == 0x3E:
                        parts.append(_pdf_hex_to_str(bytes(hx), current_cmap))
                        j = j2 + 1
                        continue
                if data[j] in b"+-.0123456789" and depth == 1:
                    num, j2 = _read_number(j)
                    if num is not None:
                        parts.append(num)
                        j = j2
                        continue
                if data[j] == 0x5B:
                    depth += 1
                elif data[j] == 0x5D:
                    depth -= 1
                    if depth == 0:
                        j += 1
                        break
                j += 1
                if j - i > _PDF_TEXT_PARSE_MAX:
                    break
            k = _skip_ws(j)
            if k + 1 < n and data[k:k + 2] == b"TJ" and parts:
                _emit(_pdf_join_tj_parts(parts))
                i = k + 2
                continue
            i += 1
            continue
        i += 1
    return [p for p in pieces if p]


def _pdf_trim_binary_tail(text):
    """Taglia solo la coda binaria finale (non a metà documento)."""
    if not text or len(text) < 200:
        return text
    window = min(2500, len(text) // 5)
    start = len(text) - window
    tail = text[start:]
    m = re.search(
        r"""["']\s*[bB]\s*&\s*["']|"""
        r"ÿ{2,}|"
        r"[\x80-\x9f]{3,}|"
        r"(?:\ufffd){2,}",
        tail,
    )
    if m:
        return text[: start + m.start()].rstrip()
    letters = sum(1 for c in text[-120:] if c.isalpha())
    if letters < 15:
        cut = text.rfind(". ", 0, len(text) - 40)
        if cut > len(text) * 0.7:
            return text[: cut + 1]
    return text


def _pdf_looks_like_garbage(line: str):
    s = line.strip()
    if len(s) < 2:
        return True
    if _PDF_STRUCT_NOISE.search(s):
        return True
    if re.fullmatch(
        r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
        s,
    ):
        return True
    if re.fullmatch(r"D:\d{8,}.*", s):
        return True
    if s in (
        "True",
        "False",
        "Standard",
        "it",
        "en",
        "Identity",
        "stream",
        "obj",
        "Macintosh",
        "Mac OS",
    ):
        return True
    if "ÿÿÿ" in s or "\ufffd\ufffd" in s or s.count("ÿ") >= 3:
        return True
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", s):
        return True
    alnum = sum(1 for c in s if c.isalnum() or c.isspace())
    if alnum < max(3, len(s) // 2):
        # Una sigla di due lettere, per esempio IT in fondo all'indirizzo.
        if not re.fullmatch(r"[A-Za-zÀ-ÿ0-9]{2}", s):
            return True
    letters = sum(1 for c in s if c.isalpha())
    if len(s) >= 40 and letters < len(s) // 5:
        return True
    bad = sum(
        1
        for c in s
        if ord(c) < 9 or c in "\x00\ufffdþÿÎÔ" or (0x80 <= ord(c) <= 0x9F)
    )
    if bad and bad >= max(1, len(s) // 8):
        return True
    return False


def _pdf_inflate_stream(stream: bytes, max_out: int = None):
    """Decomprime FlateDecode con tetto di uscita (anti zip-bomb / «Non risponde»)."""
    if max_out is None:
        max_out = _PDF_CONTENT_INFLATE_MAX
    if not stream:
        return b""
    for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
        try:
            dec = zlib.decompressobj(wbits)
            out = dec.decompress(stream, max_out)
            if len(out) >= max_out:
                return out
            try:
                tail = dec.flush()
            except Exception:
                tail = b""
            if tail:
                remain = max_out - len(out)
                if remain > 0:
                    out += tail[:remain]
            return out
        except Exception:
            continue
    return stream


def _pdf_fallback_crude_lines(raw):
    """Ultimo tentativo su file non-PDF o senza stream riconoscibili; molto selettivo."""
    try:
        content = raw.decode("latin1", errors="ignore")
    except Exception:
        return []
    matches = re.findall(r"\((?:\\.|[^\\()])*\)", content)
    lines = []
    for m in matches:
        inner = m[1:-1]
        try:
            text = _pdf_unescape_literal(inner.encode("latin1", errors="ignore"))
        except Exception:
            text = inner
        text = re.sub(r"[ \t]+", " ", text).strip()
        if text and not _pdf_looks_like_garbage(text) and len(text) >= 4:
            if text.isdigit() and len(text) < 6:
                continue
            # evita frammenti PDF tecnici corti
            if text.startswith("/") or text.endswith("obj"):
                continue
            lines.append(text)
    return lines[:200]


# Inflate consentito solo su richiesta esplicita «Copia immagine» (non in ricerca)
_PDF_IMAGE_INFLATE_MAX = 15 * 1024 * 1024
_PDF_IMAGE_MIN_SIDE = 48
_PDF_IMAGE_MIN_AREA = 80 * 80
# Sotto questa soglia = logo/icona, non «pagina» da copiare (es. stemma 324×324)
_PDF_PAGE_IMAGE_MIN_SIDE = 400
_PDF_PAGE_IMAGE_MIN_AREA = 400 * 400


def _pdf_dict_int(dict_blob, *keys):
    for key in keys:
        m = re.search(re.escape(key) + br"\s+(\d+)", dict_blob)
        if m:
            try:
                return int(m.group(1))
            except Exception:
                continue
    return 0


def _pdf_image_colorspace(dict_blob):
    if (
        b"DeviceGray" in dict_blob
        or b"/CS/G" in dict_blob
        or b"/ColorSpace/G" in dict_blob
    ):
        return "gray"
    if b"DeviceCMYK" in dict_blob:
        return "cmyk"
    if b"DeviceRGB" in dict_blob or b"/CS/RGB" in dict_blob:
        return "rgb"
    if b"/ICCBased" in dict_blob:
        return "rgb"
    return "rgb"


def _pdf_image_filter(dict_blob):
    if _pdf_dict_has_dct(dict_blob):
        return "jpeg"
    if b"/JPXDecode" in dict_blob:
        return "jpx"
    if _pdf_dict_has_flate(dict_blob):
        return "flate"
    if b"/CCITTFaxDecode" in dict_blob:
        return "ccitt"
    return "raw"


def _pdf_gray_to_rgb(data, width, height):
    need = width * height
    if len(data) < need:
        return b""
    out = bytearray(need * 3)
    src = memoryview(data[:need])
    j = 0
    for i in range(need):
        v = src[i]
        out[j] = v
        out[j + 1] = v
        out[j + 2] = v
        j += 3
    return bytes(out)


def _pdf_rgb_is_nearly_flat(data):
    """True se l'immagine è quasi monocromatica (cerchio bianco, maschera, ecc.)."""
    if not data or len(data) < 30:
        return True
    step = max(3, (len(data) // 4000) * 3)
    sample = data[::step][:2000]
    if not sample:
        return True
    return len(set(sample)) < 8


def extract_images_from_pdf(file_path):
    """Elenco immagini XObject estraibili: dict w/h/kind/data (kind: jpeg|rgb).

    Usato solo da «Copia immagine», non dalla ricerca testo.
    """
    try:
        with open(file_path, "rb") as f:
            raw = f.read(PDF_READ_MAX_BYTES)
    except Exception:
        return []

    if not raw.startswith(b"%PDF"):
        return []

    found = []
    pos = 0
    while True:
        m = re.search(br"stream\r?\n", raw[pos:])
        if not m:
            break
        start = pos + m.end()
        end = raw.find(b"endstream", start)
        if end < 0:
            break
        stream = raw[start:end]
        if stream.endswith(b"\r\n"):
            stream = stream[:-2]
        elif stream.endswith(b"\n") or stream.endswith(b"\r"):
            stream = stream[:-1]

        dict_start = raw.rfind(b"<<", max(pos, start - 1600), start)
        dict_blob = raw[dict_start:start] if dict_start != -1 else b""
        pos = end + 9

        if not _pdf_dict_is_image(dict_blob):
            continue
        # Maschere mono: non sono la pagina del tabellino
        if b"/ImageMask" in dict_blob:
            continue

        width = _pdf_dict_int(dict_blob, b"/Width", b"/W")
        height = _pdf_dict_int(dict_blob, b"/Height", b"/H")
        if width < _PDF_IMAGE_MIN_SIDE or height < _PDF_IMAGE_MIN_SIDE:
            continue
        if width * height < _PDF_IMAGE_MIN_AREA:
            continue

        bpc = _pdf_dict_int(dict_blob, b"/BitsPerComponent") or 8
        if bpc != 8:
            continue

        filt = _pdf_image_filter(dict_blob)
        colorspace = _pdf_image_colorspace(dict_blob)
        if filt == "jpx" or filt == "ccitt" or colorspace == "cmyk":
            continue

        if filt == "jpeg":
            if not stream.startswith(b"\xff\xd8"):
                soi = stream.find(b"\xff\xd8")
                if soi < 0:
                    continue
                stream = stream[soi:]
            found.append(
                {"w": width, "h": height, "kind": "jpeg", "data": stream}
            )
            continue

        if filt in ("flate", "raw"):
            if len(stream) > _PDF_IMAGE_INFLATE_MAX:
                continue
            data = (
                _pdf_inflate_stream(stream, max_out=_PDF_IMAGE_INFLATE_MAX)
                if filt == "flate"
                else stream
            )
            if colorspace == "gray":
                rgb = _pdf_gray_to_rgb(data, width, height)
                if not rgb or _pdf_rgb_is_nearly_flat(rgb):
                    continue
                found.append({"w": width, "h": height, "kind": "rgb", "data": rgb})
            else:
                need = width * height * 3
                if len(data) < need:
                    continue
                rgb = data[:need]
                if _pdf_rgb_is_nearly_flat(rgb):
                    continue
                found.append({"w": width, "h": height, "kind": "rgb", "data": rgb})

    found.sort(key=lambda im: im["w"] * im["h"], reverse=True)
    return found


def get_largest_pdf_image(file_path):
    """Compat: prima immagine per area (anche logo). Preferire get_best_pdf_page_image."""
    images = extract_images_from_pdf(file_path)
    return images[0] if images else None


def get_best_pdf_page_image(file_path):
    """Immagine di pagina (non logo/icona). None se ci sono solo stemmi piccoli."""
    images = extract_images_from_pdf(file_path)
    for im in images:
        if (
            im["w"] >= _PDF_PAGE_IMAGE_MIN_SIDE
            and im["h"] >= _PDF_PAGE_IMAGE_MIN_SIDE
            and im["w"] * im["h"] >= _PDF_PAGE_IMAGE_MIN_AREA
        ):
            return im
    return None


# Lato max per gli appunti (scansioni ScanSnap enormi altrimenti falliscono)
_PDF_CLIPBOARD_MAX_SIDE = 1800


def pdf_image_record_to_wx_image(record, fit_for_clipboard=True):
    """Converte un record di extract_images_from_pdf in wx.Image, o None."""
    if not record:
        return None
    img = None
    try:
        if record["kind"] == "jpeg":
            try:
                stream = wx.MemoryInputStream(record["data"], len(record["data"]))
                img = wx.Image(stream, wx.BITMAP_TYPE_JPEG)
            except Exception:
                img = None
            if img is None or not img.IsOk():
                # Fallback: JPEG grandi / wx capriccioso → file temporaneo
                tmp = None
                try:
                    fd, tmp = tempfile.mkstemp(suffix=".jpg")
                    os.write(fd, record["data"])
                    os.close(fd)
                    img = wx.Image(tmp, wx.BITMAP_TYPE_JPEG)
                    if not img.IsOk():
                        img = (
                            rtad_ocr.load_wx_image_silent(tmp)
                            if rtad_ocr is not None
                            else None
                        )
                finally:
                    if tmp:
                        try:
                            os.unlink(tmp)
                        except Exception:
                            pass
        elif record["kind"] == "rgb":
            img = wx.Image(record["w"], record["h"], record["data"])
        if img is not None and img.IsOk():
            if fit_for_clipboard:
                return _wx_image_fit_for_clipboard(img)
            return img
    except Exception:
        pass
    return None


def _wx_image_fit_for_clipboard(img):
    """Riduce immagini enormi così gli appunti/Windows non falliscono."""
    try:
        w, h = img.GetWidth(), img.GetHeight()
        side = max(w, h)
        if side <= _PDF_CLIPBOARD_MAX_SIDE or side <= 0:
            return img
        scale = _PDF_CLIPBOARD_MAX_SIDE / float(side)
        nw = max(1, int(w * scale))
        nh = max(1, int(h * scale))
        scaled = img.Scale(nw, nh, wx.IMAGE_QUALITY_HIGH)
        return scaled if scaled.IsOk() else img
    except Exception:
        return img


def save_pdf_image_record_to_path(record, dest_path):
    """Salva record immagine PDF su disco a piena risoluzione. True se ok."""
    if not record or not dest_path:
        return False
    ext = os.path.splitext(dest_path)[1].lower()
    try:
        if record["kind"] == "jpeg" and ext in (".jpg", ".jpeg"):
            with open(dest_path, "wb") as f:
                f.write(record["data"])
            return True
        img = pdf_image_record_to_wx_image(record, fit_for_clipboard=False)
        if img is None or not img.IsOk():
            return False
        if ext == ".png":
            return bool(img.SaveFile(dest_path, wx.BITMAP_TYPE_PNG))
        if ext in (".jpg", ".jpeg"):
            return bool(img.SaveFile(dest_path, wx.BITMAP_TYPE_JPEG))
        if ext == ".bmp":
            return bool(img.SaveFile(dest_path, wx.BITMAP_TYPE_BMP))
        # default jpeg
        if not ext:
            dest_path = dest_path + ".jpg"
        return bool(img.SaveFile(dest_path, wx.BITMAP_TYPE_JPEG))
    except Exception:
        pass
        return False


def format_file_date_label(mtime):
    if not mtime:
        return ""
    try:
        return datetime.datetime.fromtimestamp(mtime).strftime("%d/%m/%Y")
    except Exception:
        return ""


def pdf_info_date_timestamp(file_path, fallback=0):
    try:
        with open(file_path, "rb") as f:
            head = f.read(min(PDF_READ_MAX_BYTES, 2 * 1024 * 1024))
    except Exception:
        return fallback
    for key in (b"/ModDate", b"/CreationDate"):
        idx = head.find(key)
        if idx < 0:
            continue
        m = re.search(
            br"\(D:(\d{4})(\d{2})(\d{2})(\d{2})?(\d{2})?(\d{2})?",
            head[idx : idx + 80],
        )
        if not m:
            continue
        try:
            y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
            hh = int(m.group(4) or 0)
            mi = int(m.group(5) or 0)
            ss = int(m.group(6) or 0)
            return datetime.datetime(y, mo, d, hh, mi, ss).timestamp()
        except Exception:
            continue
    return fallback


def deep_ocr_jpg_scan(file_path):
    """Legacy: byte grezzi (non OCR). Preferire rtad_ocr.ocr_image_file."""
    try:
        with open(file_path, "rb") as f:
            header = f.read(4194304)
            content_str = header.decode("latin1", errors="ignore")
            words = re.findall(r"[A-Za-z0-9\s]{3,}", content_str)
            return " ".join(words)
    except Exception:
        return ""


def ocr_text_from_pdf_file(file_path, should_abort=None):
    """OCR sulle immagini pagina di un PDF (solo se il motore è disponibile)."""
    if rtad_ocr is None:
        return ""
    try:
        images = extract_images_from_pdf(file_path)
    except Exception:
        return ""
    if not images:
        return ""
    pages = []
    for im in images:
        try:
            if (
                im.get("w", 0) >= _PDF_PAGE_IMAGE_MIN_SIDE
                and im.get("h", 0) >= _PDF_PAGE_IMAGE_MIN_SIDE
                and im.get("w", 0) * im.get("h", 0) >= _PDF_PAGE_IMAGE_MIN_AREA
            ):
                pages.append(im)
        except Exception:
            continue
    if not pages:
        pages = images[: rtad_ocr.MAX_OCR_PDF_PAGES]
    return rtad_ocr.ocr_pdf_image_records(
        pages,
        max_pages=rtad_ocr.MAX_OCR_PDF_PAGES,
        should_abort=should_abort,
    )


def load_include_ocr_preference():
    data = _load_settings_dict()
    return bool(data.get("include_ocr", False))


def save_include_ocr_preference(enabled):
    data = _load_settings_dict()
    data["include_ocr"] = bool(enabled)
    _save_settings_dict(data)


def load_include_visual_preference():
    data = _load_settings_dict()
    return bool(data.get("include_visual", False))


def save_include_visual_preference(enabled):
    data = _load_settings_dict()
    data["include_visual"] = bool(enabled)
    _save_settings_dict(data)


def load_include_zip_preference():
    data = _load_settings_dict()
    return bool(data.get("include_zip", False))


def save_include_zip_preference(enabled):
    data = _load_settings_dict()
    data["include_zip"] = bool(enabled)
    _save_settings_dict(data)


def load_ocr_engine_preference():
    """'windows' (default), 'easyocr' oppure 'google'."""
    data = _load_settings_dict()
    eng = str(data.get("ocr_engine", "windows") or "windows").strip().lower()
    if eng in ("google-vision", "google_vision", "vision", "gcv"):
        eng = "google"
    if eng not in ("windows", "easyocr", "google"):
        eng = "windows"
    return eng


def save_ocr_engine_preference(engine):
    eng = str(engine or "windows").strip().lower()
    if eng in ("google-vision", "google_vision", "vision", "gcv"):
        eng = "google"
    if eng not in ("windows", "easyocr", "google"):
        eng = "windows"
    data = _load_settings_dict()
    data["ocr_engine"] = eng
    _save_settings_dict(data)
    if rtad_ocr is not None:
        try:
            rtad_ocr.set_engine_preference(eng)
        except Exception:
            pass


def load_google_vision_api_key():
    """Chiave API personale Google Vision (locale, solo su questo PC)."""
    data = _load_settings_dict()
    return str(data.get("google_vision_api_key", "") or "").strip()


def save_google_vision_api_key(key):
    key = str(key or "").strip()
    data = _load_settings_dict()
    if key:
        data["google_vision_api_key"] = key
    else:
        data.pop("google_vision_api_key", None)
    _save_settings_dict(data)
    if rtad_ocr is not None:
        try:
            rtad_ocr.set_google_api_key(key)
        except Exception:
            pass


def load_gemini_api_key():
    """Chiave API personale Gemini / Google AI Studio (descrizione avanzata)."""
    data = _load_settings_dict()
    return str(data.get("gemini_api_key", "") or "").strip()


def load_transcript_glossary():
    """(enabled, rules[{find, replace}])."""
    data = _load_settings_dict()
    enabled = bool(data.get("transcript_glossary_enabled", False))
    raw = data.get("transcript_glossary", [])
    if rtad_media is not None and hasattr(rtad_media, "normalize_glossary_rules"):
        rules = rtad_media.normalize_glossary_rules(raw)
    else:
        rules = []
        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, dict) and str(item.get("find") or "").strip():
                    rules.append({
                        "find": str(item.get("find") or "").strip(),
                        "replace": str(item.get("replace") or ""),
                    })
    return enabled, rules


def save_transcript_glossary(enabled, rules):
    data = _load_settings_dict()
    data["transcript_glossary_enabled"] = bool(enabled)
    if rtad_media is not None and hasattr(rtad_media, "normalize_glossary_rules"):
        clean = rtad_media.normalize_glossary_rules(rules)
    else:
        clean = list(rules or [])
    data["transcript_glossary"] = clean
    _save_settings_dict(data)
    sync_transcript_glossary_to_media()


def sync_transcript_glossary_to_media():
    """Applica a rtad_media le regole attive (lista vuota se disattivato)."""
    if rtad_media is None or not hasattr(rtad_media, "set_transcript_glossary"):
        return
    try:
        enabled, rules = load_transcript_glossary()
        rtad_media.set_transcript_glossary(rules if enabled else [])
    except Exception as e:
        logging.debug(f"Sync glossario media: {e}")


def apply_glossary_to_rtad_txt_file(file_path):
    """Riscrive un .rtad.txt con il glossario attivo. True se il file è cambiato."""
    path = (file_path or "").strip()
    if not path or not os.path.isfile(path):
        return False
    if not path.lower().endswith(".rtad.txt"):
        return False
    if rtad_media is None or not hasattr(rtad_media, "apply_transcript_glossary"):
        return False
    try:
        sync_transcript_glossary_to_media()
        if not rtad_media.get_transcript_glossary():
            return False
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            original = f.read()
        updated = rtad_media.apply_transcript_glossary(original)
        if updated == original:
            return False
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(updated)
        logging.info(f"Glossario applicato al file: {path}")
        return True
    except Exception as e:
        logging.warning(f"Glossario su file non applicato ({path}): {e}")
        return False


def save_gemini_api_key(key):
    key = str(key or "").strip()
    data = _load_settings_dict()
    if key:
        data["gemini_api_key"] = key
    else:
        data.pop("gemini_api_key", None)
    _save_settings_dict(data)
    if rtad_ocr is not None:
        try:
            rtad_ocr.set_gemini_api_key(key)
        except Exception:
            pass
    if rtad_media is not None:
        try:
            rtad_media.set_gemini_api_key(key)
        except Exception:
            pass


def ocr_engine_from_choice_index(idx):
    if idx == 2:
        return "google"
    if idx == 1:
        return "easyocr"
    return "windows"


def ocr_choice_index_from_engine(eng):
    eng = str(eng or "windows").strip().lower()
    if eng == "google":
        return 2
    if eng == "easyocr":
        return 1
    return 0


def load_escape_closes_preference():
    """False di default: Esc non chiude la finestra principale (solo annulla ricerca)."""
    data = _load_settings_dict()
    return bool(data.get("escape_closes_app", False))


def save_escape_closes_preference(enabled):
    data = _load_settings_dict()
    data["escape_closes_app"] = bool(enabled)
    _save_settings_dict(data)


def load_notify_search_end_preference():
    """True di default: notifica di sistema a fine ricerca."""
    data = _load_settings_dict()
    if "notify_search_end" not in data:
        return True
    return bool(data.get("notify_search_end", True))


def save_notify_search_end_preference(enabled):
    data = _load_settings_dict()
    data["notify_search_end"] = bool(enabled)
    _save_settings_dict(data)


def _win_save_dialog_texts(dlg):
    """Testi delle caselle nome nel dialogo Salva di Windows."""
    if not sys.platform.startswith("win"):
        return []
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        hwnd = int(dlg.GetHandle() or 0)
        if not hwnd:
            return []
        found = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def _visit(child, _lp):
            cls = ctypes.create_unicode_buffer(128)
            user32.GetClassNameW(child, cls, 128)
            if cls.value in ("Edit", "ComboBox"):
                n = user32.GetWindowTextLengthW(child)
                if 0 < n < 300:
                    buf = ctypes.create_unicode_buffer(n + 1)
                    user32.GetWindowTextW(child, buf, n + 1)
                    if buf.value:
                        found.append(buf.value)
            return True

        user32.EnumChildWindows(hwnd, _visit, 0)
        return found
    except Exception:
        return []


def _file_dialog_chosen_path(dlg):
    """Percorso scelto. Una modifica parziale del nome resta quella scritta."""
    path = dlg.GetPath() or ""
    if rtad_media is None or not hasattr(rtad_media, "prefer_dialog_filename"):
        return path
    try:
        return rtad_media.prefer_dialog_filename(path, _win_save_dialog_texts(dlg)) or path
    except Exception:
        return path


def _safe_filename_stem(text, fallback="rtad_report", max_len=240):
    """Riduce titolo/query a stem di nome file Windows-safe.

    max_len 240: il nome della pagina resta il più lungo possibile.
    Con .rtad.txt o _audio.m4a si resta sotto i 255 del solo nome file.
    Il percorso intero resta soggetto al MAX_PATH (~260) se LongPaths non è attivo.
    """
    raw = (text or "").strip()
    if not raw:
        return fallback
    cleaned = []
    for ch in raw:
        if ch in '<>:"/\\|?*' or ord(ch) < 32:
            cleaned.append("_")
        else:
            cleaned.append(ch)
    s = re.sub(r"\s+", " ", "".join(cleaned)).strip(" .")
    if not s:
        return fallback
    if len(s) > max_len:
        s = s[:max_len].rstrip(" .")
    return s or fallback


def _looks_like_temp_dir(path):
    """True per Temp Windows o cartelle download media RTAD (non usarle come default)."""
    if not path:
        return True
    try:
        p = os.path.normcase(os.path.abspath(path))
        tmp = os.path.normcase(os.path.abspath(tempfile.gettempdir()))
        if p == tmp or p.startswith(tmp + os.sep):
            return True
        base = os.path.basename(p).lower()
        if base.startswith("rtad_media_dl_") or "rtad_media" in base:
            return True
    except Exception:
        return False
    return False


def load_last_media_report_dir():
    data = _load_settings_dict()
    p = str(data.get("last_media_report_dir", "") or "").strip()
    return p if p and os.path.isdir(p) else ""


def load_last_keep_dir():
    """Cartella condivisa delle versioni fino alla 2.0.19."""
    data = _load_settings_dict()
    p = str(data.get("last_keep_dir", "") or "").strip()
    return p if p and os.path.isdir(p) else ""


def _norm_save_dir(path):
    try:
        return os.path.normcase(os.path.abspath(path))
    except Exception:
        return ""


def _dictate_folder_norm():
    """Cartella dell'ultima dettatura. Non entra nei video."""
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = os.path.join(base, "RTAD", "dictate.json")
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception:
        return ""
    if not isinstance(data, dict):
        return ""
    folder = str(data.get("folder") or "").strip()
    if folder and os.path.isdir(folder):
        return _norm_save_dir(folder)
    return ""


def load_last_save_dir(kind):
    """Ultima cartella di questo salvataggio: video, audio, immagine, e gli altri."""
    kind = str(kind or "").strip()
    data = _load_settings_dict()
    dirs = data.get("last_save_dirs")
    if isinstance(dirs, dict):
        folder = str(dirs.get(kind) or "").strip()
        if folder and os.path.isdir(folder):
            return folder
    if kind in ("video", "audio", "image"):
        legacy = load_last_keep_dir()
        dictate = _dictate_folder_norm()
        if legacy and dictate and _norm_save_dir(legacy) == dictate:
            return ""
        return legacy
    if kind in ("document", "report"):
        return load_last_media_report_dir()
    return ""


def save_last_save_dir(kind, path):
    """Ricorda la cartella solo per questo tipo di file."""
    kind = str(kind or "").strip()
    if not kind:
        return
    try:
        if path and os.path.isfile(path):
            folder = os.path.dirname(os.path.abspath(path))
        elif path and os.path.isdir(path):
            folder = os.path.abspath(path)
        else:
            return
    except Exception:
        return
    if not folder or not os.path.isdir(folder) or _looks_like_temp_dir(folder):
        return
    data = _load_settings_dict()
    dirs = data.get("last_save_dirs")
    if not isinstance(dirs, dict):
        dirs = {}
    dirs[kind] = folder
    data["last_save_dirs"] = dirs
    _save_settings_dict(data)


def save_last_keep_dir(path):
    try:
        if path and os.path.isfile(path):
            d = os.path.dirname(os.path.abspath(path))
        elif path and os.path.isdir(path):
            d = os.path.abspath(path)
        else:
            return
    except Exception:
        return
    if not d or not os.path.isdir(d) or _looks_like_temp_dir(d):
        return
    data = _load_settings_dict()
    data["last_keep_dir"] = d
    _save_settings_dict(data)


def save_last_media_report_dir(path):
    try:
        if path and os.path.isfile(path):
            d = os.path.dirname(os.path.abspath(path))
        elif path and os.path.isdir(path):
            d = os.path.abspath(path)
        else:
            return
    except Exception:
        return
    if not d or not os.path.isdir(d):
        return
    data = _load_settings_dict()
    data["last_media_report_dir"] = d
    _save_settings_dict(data)


def report_save_stem_for_path(file_path):
    """Stem per «Salva testo»: stem del file locale; titolo/ID solo su temp URL.

    File sul disco (es. partita_juve.mp4) → partita_juve.rtad.txt.
    Scarico temp yt-dlp/HTTP (rtad_media_* in Temp) → titolo o ID sorgente.
    Figura EPUB (rtad_fig_* in Temp) → nome dell'immagine nel libro.
    """
    base = os.path.basename(file_path) if file_path else "rtad_report"
    stem = os.path.splitext(base)[0] or "rtad_report"
    # Titolo/ID solo per scarichi RTAD (prefisso rtad_media_* o rtad_fig_*).
    # Un file locale rinominato (anche con .rtad_src.json) tiene lo stem disco.
    if (base or "").lower().startswith("rtad_pagina_") and rtad_media is not None and file_path:
        try:
            meta = rtad_media.read_media_source_meta(file_path)
            title = str(meta.get("save_stem") or "").strip()
            if title:
                return _safe_filename_stem(title, fallback=stem)
        except Exception:
            pass
    use_source_meta = (base or "").lower().startswith(("rtad_media_", "rtad_fig_"))
    if use_source_meta:
        try:
            if rtad_media is not None and file_path:
                meta = rtad_media.read_media_source_meta(file_path)
                title = str(meta.get("title") or "").strip()
                src_id = str(meta.get("id") or "").strip()
                if title:
                    return _safe_filename_stem(title, fallback=stem)
                if src_id:
                    return _safe_filename_stem(src_id, fallback=stem)
        except Exception:
            pass
    return _safe_filename_stem(stem, fallback="rtad_report")


def report_save_dir_for_path(file_path):
    """Cartella di «Salva testo». Una figura EPUB va accanto al libro."""
    if not file_path:
        return ""
    base = os.path.basename(file_path).lower()
    if base.startswith("rtad_pagina_") and rtad_media is not None:
        try:
            pdf = str(
                rtad_media.read_media_source_meta(file_path).get("pdf") or ""
            ).strip()
        except Exception:
            pdf = ""
        folder = os.path.dirname(os.path.abspath(pdf)) if pdf else ""
        if folder and os.path.isdir(folder) and not _looks_like_temp_dir(folder):
            return folder
    if base.startswith("rtad_fig_") and rtad_media is not None:
        try:
            meta = rtad_media.read_media_source_meta(file_path)
            src = str(meta.get("pdf") or meta.get("epub") or "").strip()
        except Exception:
            src = ""
        folder = os.path.dirname(os.path.abspath(src)) if src else ""
        if folder and os.path.isdir(folder) and not _looks_like_temp_dir(folder):
            return folder
    if os.path.isfile(file_path):
        cand = os.path.dirname(os.path.abspath(file_path))
    elif os.path.isdir(file_path):
        cand = os.path.abspath(file_path)
    else:
        cand = ""
    if cand and os.path.isdir(cand) and not _looks_like_temp_dir(cand):
        return cand
    return ""


def load_auto_save_results_preference():
    """False di default: salvataggio automatico risultati a fine ricerca."""
    data = _load_settings_dict()
    return bool(data.get("auto_save_results", False))


def save_auto_save_results_preference(enabled):
    data = _load_settings_dict()
    data["auto_save_results"] = bool(enabled)
    _save_settings_dict(data)


def load_last_export_dir():
    data = _load_settings_dict()
    p = str(data.get("last_export_dir", "") or "").strip()
    return p if p and os.path.isdir(p) else ""


def save_last_export_dir(path):
    try:
        if path and os.path.isfile(path):
            d = os.path.dirname(os.path.abspath(path))
        elif path and os.path.isdir(path):
            d = os.path.abspath(path)
        else:
            return
    except Exception:
        return
    if not d or not os.path.isdir(d):
        return
    data = _load_settings_dict()
    data["last_export_dir"] = d
    _save_settings_dict(data)


_EXPORT_FORMATS = (
    ("txt", "Testo, .txt", "testo"),
    ("html", "Pagina web, .html", "pagina web"),
    ("csv", "Tabella, .csv", "tabella"),
)

_EXPORT_HINT = (
    "Spazio sulla casella, o un clic, sceglie il formato. "
    "Puoi accenderne più di una. "
    "Invio sul pulsante Sfoglia cartella, o un clic, cambia la cartella. "
    "Invio sul pulsante Esporta, o un clic, scrive i file. "
    "Esc annulla."
)


def load_export_formats():
    data = _load_settings_dict()
    raw = data.get("export_formats")
    if not isinstance(raw, list):
        return ["txt"]
    kept = [key for key, _label, _said in _EXPORT_FORMATS if key in raw]
    return kept or ["txt"]


def save_export_formats(keys):
    kept = [key for key, _label, _said in _EXPORT_FORMATS if key in keys]
    if not kept:
        return
    data = _load_settings_dict()
    data["export_formats"] = kept
    _save_settings_dict(data)


def _export_kind_phrase(keys):
    said = [name for key, _label, name in _EXPORT_FORMATS if key in keys]
    if not said:
        return "nessuno"
    if len(said) == 1:
        return said[0]
    if len(said) == 2:
        return f"{said[0]} e {said[1]}"
    return ", ".join(said[:-1]) + " e " + said[-1]


def _export_folder_name(folder):
    try:
        return os.path.basename(os.path.normpath(folder)) or folder
    except Exception:
        return folder


def _export_done_sentence(keys, folder):
    phrase = _export_kind_phrase(keys)
    name = _export_folder_name(folder)
    if len(keys) == 1:
        head = f"Esportato 1 file: {phrase}."
    else:
        head = f"Esportati {len(keys)} file: {phrase}."
    return f"{head} Cartella: {name}."


def _export_default_stem(query):
    """Stesso nome per la stessa ricerca: la volta dopo chiede se sostituire."""
    qstem = _safe_filename_stem(query or "ricerca", fallback="ricerca", max_len=40)
    return f"Risultati_{qstem}"


def _export_origin_dir(frame):
    """La cartella da cui sono stati presi i file. Si può cambiare in Sfoglia."""
    raw = ""
    try:
        raw = (frame.txt_path.GetValue() or "").strip()
    except Exception:
        raw = ""
    parts = [p.strip().strip('"') for p in raw.split(";") if p.strip()]
    dirs = []
    for part in parts:
        low = part.lower()
        if low.startswith(("http://", "https://")):
            continue
        if os.path.isdir(part):
            dirs.append(os.path.abspath(part))
        elif os.path.isfile(part):
            dirs.append(os.path.dirname(os.path.abspath(part)))
    chosen = ""
    if len(dirs) == 1:
        chosen = dirs[0]
    elif dirs:
        try:
            chosen = os.path.commonpath(dirs)
        except Exception:
            chosen = ""
        if not chosen or not os.path.isdir(chosen):
            chosen = dirs[0]
    if not chosen:
        found = []
        for item in getattr(frame, "current_matches", None) or []:
            fp = str(item.get("file_path") or "")
            if os.path.isfile(fp):
                found.append(os.path.dirname(os.path.abspath(fp)))
            elif os.path.isdir(fp):
                found.append(os.path.abspath(fp))
        if found:
            try:
                chosen = os.path.commonpath(found)
            except Exception:
                chosen = found[0]
            if not chosen or not os.path.isdir(chosen):
                chosen = found[0]
    if chosen and os.path.isdir(chosen):
        return chosen
    return load_last_export_dir() or get_dynamic_desktop_path()


class _ExportReplaceDialog(wx.Dialog):
    """Sì a tutti, No a tutti, oppure un file alla volta."""

    def __init__(self, parent, names):
        super().__init__(
            parent,
            title="File già presenti",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.choice = ""
        text = (
            "Ci sono già questi file: " + ", ".join(names) + ". "
            "Invio sul pulsante Sì a tutti, o un clic, li sostituisce. "
            "Invio sul pulsante No a tutti, o un clic, torna alla finestra. "
            "Invio sul pulsante Scegli uno per uno, o un clic, chiede per ogni file. "
            "Esc annulla."
        )
        vbox = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(self, label=text)
        label.Wrap(560)
        vbox.Add(label, 0, wx.ALL | wx.EXPAND, 12)
        row = wx.BoxSizer(wx.HORIZONTAL)
        btn_all = wx.Button(self, label="Sì a tutti")
        btn_none = wx.Button(self, label="No a tutti")
        btn_each = wx.Button(self, label="Scegli uno per uno")
        btn_all.Bind(wx.EVT_BUTTON, lambda e: self._end("all"))
        btn_none.Bind(wx.EVT_BUTTON, lambda e: self._end("none"))
        btn_each.Bind(wx.EVT_BUTTON, lambda e: self._end("each"))
        for button in (btn_all, btn_none, btn_each):
            row.Add(button, 0, wx.ALL, 5)
        btn_none.SetDefault()
        vbox.Add(row, 0, wx.ALIGN_CENTER | wx.BOTTOM, 10)
        self.SetSizerAndFit(vbox)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_esc)
        try:
            self.CentreOnParent()
        except Exception:
            pass

    def _end(self, choice):
        self.choice = choice
        self.EndModal(wx.ID_OK)

    def _on_esc(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            self.choice = ""
            self.EndModal(wx.ID_CANCEL)
            return
        event.Skip()


class _ExportOneDialog(wx.Dialog):
    """Un file già presente: Sì lo sostituisce, No lo lascia, Esc annulla tutto."""

    def __init__(self, parent, name, index, total):
        super().__init__(
            parent,
            title="File già presente",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.answer = ""
        text = (
            f"File {index} di {total}: {name} c'è già. "
            "Invio sul pulsante Sì, o un clic, lo sostituisce. "
            "Invio sul pulsante No, o un clic, lo lascia. "
            "Esc annulla e torna alla finestra."
        )
        vbox = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(self, label=text)
        label.Wrap(520)
        vbox.Add(label, 0, wx.ALL | wx.EXPAND, 12)
        row = wx.BoxSizer(wx.HORIZONTAL)
        btn_yes = wx.Button(self, wx.ID_YES, "Sì")
        btn_no = wx.Button(self, wx.ID_NO, "No")
        btn_yes.Bind(wx.EVT_BUTTON, lambda e: self._end("yes"))
        btn_no.Bind(wx.EVT_BUTTON, lambda e: self._end("no"))
        row.Add(btn_yes, 0, wx.ALL, 5)
        row.Add(btn_no, 0, wx.ALL, 5)
        btn_no.SetDefault()
        vbox.Add(row, 0, wx.ALIGN_CENTER | wx.BOTTOM, 10)
        self.SetSizerAndFit(vbox)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_esc)
        try:
            self.CentreOnParent()
        except Exception:
            pass

    def _end(self, answer):
        self.answer = answer
        self.EndModal(wx.ID_OK)

    def _on_esc(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            self.answer = ""
            self.EndModal(wx.ID_CANCEL)
            return
        event.Skip()


class ExportResultsDialog(wx.Dialog):
    """Più formati nello stesso passaggio. Le caselle restano per la volta dopo."""

    def __init__(self, parent, default_dir, default_stem, selected, say):
        super().__init__(
            parent,
            title="Esporta risultati",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._say = say
        self._checks = {}
        self._result = None
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)
        hint = wx.StaticText(panel, label=_EXPORT_HINT)
        hint.Wrap(560)
        vbox.Add(hint, 0, wx.ALL | wx.EXPAND, 8)
        for key, label, _said in _EXPORT_FORMATS:
            box = wx.CheckBox(panel, label=label)
            box.SetName(label)
            box.SetValue(key in selected)
            box.Bind(wx.EVT_CHECKBOX, self._on_check)
            self._checks[key] = box
            vbox.Add(box, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        vbox.Add(
            wx.StaticText(panel, label="Nome dei file, senza estensione:"),
            0, wx.LEFT | wx.RIGHT, 8,
        )
        self.txt_stem = wx.TextCtrl(panel, value=default_stem)
        self.txt_stem.SetName("Nome dei file")
        vbox.Add(self.txt_stem, 0, wx.EXPAND | wx.ALL, 8)
        vbox.Add(wx.StaticText(panel, label="Cartella:"), 0, wx.LEFT | wx.RIGHT, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.txt_dir = wx.TextCtrl(panel, value=default_dir or "")
        self.txt_dir.SetName("Cartella")
        row.Add(self.txt_dir, 1, wx.EXPAND | wx.RIGHT, 6)
        btn_dir = wx.Button(panel, label="Sfoglia cartella...")
        btn_dir.Bind(wx.EVT_BUTTON, self._on_browse)
        row.Add(btn_dir, 0)
        vbox.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        self.lbl_status = wx.StaticText(panel, label="")
        self.lbl_status.SetName("Formati scelti")
        vbox.Add(self.lbl_status, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_ok = wx.Button(panel, wx.ID_OK, label="Esporta")
        self.btn_ok.Bind(wx.EVT_BUTTON, self._on_ok)
        btn_cancel = wx.Button(panel, wx.ID_CANCEL, label="Annulla")
        buttons.Add(self.btn_ok, 0, wx.RIGHT, 8)
        buttons.Add(btn_cancel, 0)
        vbox.Add(buttons, 0, wx.ALIGN_CENTER | wx.ALL, 8)
        panel.SetSizer(vbox)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.SetSizer(outer)
        self.SetSize((640, 480))
        self.CentreOnParent()
        self._refresh_status(speak=False)
        wx.CallAfter(self._open_voice)

    def _open_voice(self):
        try:
            self._checks["txt"].SetFocus()
        except Exception:
            pass
        try:
            self._say(_EXPORT_HINT)
        except Exception:
            pass

    def _selected(self):
        return [key for key, _label, _said in _EXPORT_FORMATS if self._checks[key].GetValue()]

    def _say_kept(self):
        self._say_status(
            "Niente è stato scritto. I file già presenti restano."
        )

    def _say_status(self, text):
        self.lbl_status.SetLabel(text)
        try:
            self.lbl_status.Wrap(560)
        except Exception:
            pass
        try:
            self._say(text)
        except Exception:
            pass

    def _refresh_status(self, speak):
        keys = self._selected()
        if keys:
            text = f"Formati scelti: {_export_kind_phrase(keys)}."
        else:
            text = (
                "Formati scelti: nessuno. Accendine almeno uno. "
                "Spazio sulla casella, o un clic."
            )
        if speak:
            self._say_status(text)
        else:
            self.lbl_status.SetLabel(text)

    def _on_check(self, event):
        self._refresh_status(speak=True)
        event.Skip()

    def _on_browse(self, event):
        current = (self.txt_dir.GetValue() or "").strip()
        dlg = wx.DirDialog(self, "Scegli la cartella", defaultPath=current or "")
        try:
            if dlg.ShowModal() == wx.ID_OK:
                chosen = dlg.GetPath()
                self.txt_dir.SetValue(chosen)
                self._say_status(f"Cartella: {_export_folder_name(chosen)}.")
        finally:
            dlg.Destroy()

    def _on_ok(self, event):
        keys = self._selected()
        if not keys:
            self._refresh_status(speak=True)
            return
        stem = _safe_filename_stem(self.txt_stem.GetValue(), fallback="")
        if not stem:
            self._say_status("Scrivi il nome dei file.")
            try:
                self.txt_stem.SetFocus()
            except Exception:
                pass
            return
        folder = (self.txt_dir.GetValue() or "").strip()
        if not folder or not os.path.isdir(folder):
            self._say_status(
                "La cartella non c'è. "
                "Invio sul pulsante Sfoglia cartella, o un clic, ne sceglie una."
            )
            return
        existing = [
            key for key in keys
            if os.path.exists(os.path.join(folder, stem + "." + key))
        ]
        if existing:
            names = [stem + "." + key for key in existing]
            ask = _ExportReplaceDialog(self, names)
            try:
                code = ask.ShowModal()
                choice = ask.choice if code == wx.ID_OK else ""
            finally:
                ask.Destroy()
            if choice == "each":
                kept = [key for key in keys if key not in existing]
                total = len(existing)
                for index, key in enumerate(existing, 1):
                    one = _ExportOneDialog(
                        self, stem + "." + key, index, total
                    )
                    try:
                        one_code = one.ShowModal()
                        answer = one.answer if one_code == wx.ID_OK else ""
                    finally:
                        one.Destroy()
                    if not answer:
                        self._say_kept()
                        return
                    if answer == "yes":
                        kept.append(key)
                keys = kept
                if not keys:
                    self._say_kept()
                    return
            elif choice != "all":
                self._say_kept()
                return
        self._result = (keys, folder, stem)
        self.EndModal(wx.ID_OK)

    def result(self):
        return self._result


# Toast WinRT nel Centro notifiche (Windows+N). Non tocca l'AUMID del processo NVDA.
RTAD_TOAST_AUMID = "AccessoDigitale.RTAD.Addon"


def _register_toast_aumid_display_name(aumid: str, display_name: str) -> None:
    try:
        import winreg
        key = winreg.CreateKey(
            winreg.HKEY_CURRENT_USER,
            rf"Software\Classes\AppUserModelId\{aumid}",
        )
        try:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, display_name)
        finally:
            winreg.CloseKey(key)
    except Exception:
        pass


def show_persistent_windows_notification(title: str, message: str, *, aumid: str = "") -> bool:
    """Toast WinRT breve (duration=short); non sticky reminder (rispetta il lettore documento)."""
    app_id = (aumid or RTAD_TOAST_AUMID).strip() or RTAD_TOAST_AUMID
    try:
        _register_toast_aumid_display_name(app_id, APP_TITLE)
    except Exception:
        pass
    try:
        payload = json.dumps(
            {
                "title": str(title or APP_TITLE),
                "body": str(message or ""),
                "aumid": app_id,
            },
            ensure_ascii=False,
        )
        b64 = __import__("base64").b64encode(payload.encode("utf-8")).decode("ascii")
    except Exception:
        return False

    ps = (
        "$ErrorActionPreference = 'Stop'; "
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null; "
        "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null; "
        f"$raw = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String('{b64}')); "
        "$o = $raw | ConvertFrom-Json; "
        "function Esc([string]$s) { if ($null -eq $s) { return '' }; "
        "return (($s -replace '&','&amp;') -replace '<','&lt;' -replace '>','&gt;' -replace '\"','&quot;') }; "
        "$t = Esc ([string]$o.title); $b = Esc ([string]$o.body); "
        "$xmlText = \"<toast duration='short'><visual><binding template='ToastGeneric'>"
        "<text>$t</text><text>$b</text></binding></visual></toast>\"; "
        "$xml = New-Object Windows.Data.Xml.Dom.XmlDocument; $xml.LoadXml($xmlText); "
        "$toast = [Windows.UI.Notifications.ToastNotification]::new($xml); "
        "$notifier = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier([string]$o.aumid); "
        "$notifier.Show($toast)"
    )
    try:
        flags = 0
        if hasattr(subprocess, "CREATE_NO_WINDOW"):
            flags = subprocess.CREATE_NO_WINDOW
        completed = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-WindowStyle",
                "Hidden",
                "-Command",
                ps,
            ],
            capture_output=True,
            timeout=12,
            creationflags=flags,
        )
        return completed.returncode == 0
    except Exception:
        return False


def jump_to_line_in_editor(file_path, line_number):
    def _jump_worker():
        npp_path = shutil.which("notepad++.exe") or r"C:\Program Files\Notepad++\notepad++.exe"
        vscode_path = shutil.which("code.cmd") or shutil.which("code.exe")

        if os.path.exists(npp_path):
            subprocess.Popen([npp_path, f"-n{line_number}", file_path])
            return

        if vscode_path:
            subprocess.Popen([vscode_path, "-g", f"{file_path}:{line_number}"])
            return

        subprocess.Popen(["notepad.exe", file_path])
        time.sleep(0.6)

        VK_CONTROL = 0x11
        VK_G = 0x47
        VK_RETURN = 0x0D

        user32 = ctypes.windll.user32
        user32.keybd_event(VK_CONTROL, 0, 0, 0)
        user32.keybd_event(VK_G, 0, 0, 0)
        user32.keybd_event(VK_G, 0, 2, 0)
        user32.keybd_event(VK_CONTROL, 0, 2, 0)
        time.sleep(0.3)

        for digit in str(line_number):
            vk = ord(digit)
            user32.keybd_event(vk, 0, 0, 0)
            user32.keybd_event(vk, 0, 2, 0)
            time.sleep(0.05)

        user32.keybd_event(VK_RETURN, 0, 0, 0)
        user32.keybd_event(VK_RETURN, 0, 2, 0)

    threading.Thread(target=_jump_worker, daemon=True).start()


def open_excel_at_row(file_path, row_number, sheet_name=""):
    """Apre Excel e seleziona la riga del risultato (come Word sul paragrafo)."""

    def _worker():
        opened = False
        try:
            import pythoncom
            pythoncom.CoInitialize()
            import win32com.client

            try:
                excel = win32com.client.GetActiveObject("Excel.Application")
            except Exception:
                excel = win32com.client.DispatchEx("Excel.Application")
            excel.Visible = True
            excel.DisplayAlerts = False
            abs_path = os.path.abspath(file_path)
            wb = None
            try:
                for i in range(1, excel.Workbooks.Count + 1):
                    try:
                        wbi = excel.Workbooks(i)
                        if os.path.normcase(os.path.abspath(wbi.FullName)) == os.path.normcase(
                            abs_path
                        ):
                            wb = wbi
                            break
                    except Exception:
                        continue
            except Exception:
                wb = None
            if wb is None:
                wb = excel.Workbooks.Open(abs_path)
            time.sleep(0.35)

            ws = None
            wanted = (sheet_name or "").strip()
            if wanted:
                try:
                    ws = wb.Worksheets(wanted)
                except Exception:
                    ws = None
            if ws is None:
                try:
                    ws = wb.Worksheets(1)
                except Exception:
                    ws = wb.ActiveSheet
            try:
                ws.Activate()
            except Exception:
                pass

            row_n = int(row_number or 0)
            if row_n > 0:
                target = None
                for col in range(1, 9):
                    try:
                        cell = ws.Cells(row_n, col)
                        val = cell.Value
                        if val is not None and str(val).strip():
                            target = cell
                            break
                    except Exception:
                        continue
                if target is None:
                    target = ws.Cells(row_n, 1)
                try:
                    target.Select()
                except Exception:
                    try:
                        ws.Rows(row_n).Select()
                    except Exception:
                        pass

            try:
                excel.Activate()
            except Exception:
                pass
            try:
                hwnd = ctypes.windll.user32.FindWindowW(None, excel.Caption)
                if hwnd:
                    ctypes.windll.user32.ShowWindow(hwnd, 3)
                    ctypes.windll.user32.SetForegroundWindow(hwnd)
            except Exception:
                pass
            opened = True
        except Exception as e:
            logging.error(f"Fallita apertura COM di Excel per {file_path}: {e}")

        if not opened:
            try:
                ctypes.windll.shell32.ShellExecuteW(None, "open", file_path, None, None, 1)
            except Exception as e:
                logging.error(f"Fallita apertura Excel fallback: {e}")

    threading.Thread(target=_worker, daemon=True).start()


class EmlViewerFrame(wx.Frame):
    def __init__(self, parent, file_path, search_query):
        super(EmlViewerFrame, self).__init__(
            parent,
            title=f"Lettore Email - {os.path.basename(file_path)}",
            size=(800, 650),
            style=wx.DEFAULT_FRAME_STYLE,
        )
        self.file_path = file_path
        self.search_query = search_query
        self._closed = False

        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        self.txt_display = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.txt_display.SetValue(
            "Caricamento email in corso…\r\n"
            "Se il messaggio ha allegati grandi, attendere qualche secondo."
        )
        vbox.Add(self.txt_display, 1, wx.EXPAND | wx.ALL, 8)

        hbox_btns = wx.BoxSizer(wx.HORIZONTAL)
        btn_close = wx.Button(panel, label="Chiudi (ESC)")
        btn_close.Bind(wx.EVT_BUTTON, lambda e: self.Close())
        hbox_btns.Add(btn_close, 0, wx.ALL, 5)

        vbox.Add(hbox_btns, 0, wx.ALIGN_CENTER | wx.ALL, 5)
        panel.SetSizer(vbox)
        self.Centre()
        self.Bind(wx.EVT_CHAR_HOOK, self.on_char_hook)
        self.Bind(wx.EVT_CLOSE, self.on_close)

        rtad_speak("Caricamento email in corso.")
        threading.Thread(target=self._load_worker, daemon=True).start()

    def on_close(self, event):
        self._closed = True
        event.Skip()

    def _load_worker(self):
        full_text = None
        err = None
        try:
            try:
                with open(self.file_path, "r", encoding="utf-8", errors="ignore") as f:
                    msg = email.message_from_file(f, policy=policy.default)
            except Exception:
                with open(self.file_path, "r", encoding="latin1", errors="ignore") as f:
                    msg = email.message_from_file(f, policy=policy.default)
            full_text = _format_email_viewer_text(msg)
        except Exception:
            err = True
        if self._closed:
            return
        if err:
            wx.CallAfter(self._apply_loaded_text, "Errore durante la lettura del file email.")
        else:
            wx.CallAfter(self._apply_loaded_text, full_text)

    def _apply_loaded_text(self, full_text):
        if self._closed:
            return
        try:
            if not self.txt_display:
                return
        except RuntimeError:
            return
        self.txt_display.SetValue(full_text or "")
        pos, term_len = _find_query_in_viewer_text(full_text or "", self.search_query)
        self.txt_display.SetFocus()
        if pos != -1:
            self.txt_display.SetSelection(pos, pos + term_len)
        else:
            self.txt_display.SetInsertionPoint(0)
        rtad_speak("Email caricata.")

    def on_char_hook(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            self.Close()
        else:
            event.Skip()


class MboxViewerFrame(wx.Frame):
    def __init__(self, parent, mbox_file_path, msg_index, search_query, cached_text=None):
        super(MboxViewerFrame, self).__init__(
            parent,
            title=f"Lettore MBOX - Messaggio {msg_index + 1}",
            size=(800, 650),
            style=wx.DEFAULT_FRAME_STYLE,
        )
        self.mbox_file_path = mbox_file_path
        self.msg_index = msg_index
        self.search_query = search_query
        self.cached_text = cached_text
        self._closed = False

        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        self.txt_display = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
        if cached_text:
            self.txt_display.SetValue("Preparazione visualizzazione…\r\n")
        else:
            self.txt_display.SetValue(
                "Caricamento messaggio in corso…\r\n"
                "Su caselle Thunderbird molto grandi può richiedere alcuni secondi.\r\n"
                "Puoi chiudere con ESC."
            )
        vbox.Add(self.txt_display, 1, wx.EXPAND | wx.ALL, 8)

        hbox_btns = wx.BoxSizer(wx.HORIZONTAL)
        btn_close = wx.Button(panel, label="Chiudi (ESC)")
        btn_close.Bind(wx.EVT_BUTTON, lambda e: self.Close())
        hbox_btns.Add(btn_close, 0, wx.ALL, 5)

        vbox.Add(hbox_btns, 0, wx.ALIGN_CENTER | wx.ALL, 5)
        panel.SetSizer(vbox)
        self.Centre()
        self.Bind(wx.EVT_CHAR_HOOK, self.on_char_hook)
        self.Bind(wx.EVT_CLOSE, self.on_close)

        if cached_text:
            rtad_speak(f"Messaggio {msg_index + 1} dalla ricerca.")
            wx.CallAfter(self._apply_loaded_text, cached_text)
        else:
            rtad_speak(f"Caricamento messaggio {msg_index + 1} dall'archivio. Attendere.")
            threading.Thread(target=self._load_worker, daemon=True).start()

    def on_close(self, event):
        self._closed = True
        event.Skip()

    def _load_worker(self):
        full_text = None
        err = None

        def _progress(n):
            if self._closed:
                return
            wx.CallAfter(
                self._set_status_text,
                f"Caricamento in corso… scanditi {n} messaggi "
                f"(destinazione {self.msg_index + 1}).\r\n"
                "Puoi chiudere con ESC.",
            )

        try:
            msg = load_mbox_message_by_index(
                self.mbox_file_path,
                self.msg_index,
                should_abort=lambda: self._closed,
                on_progress=_progress,
            )
            full_text = _format_email_viewer_text(msg)
        except InterruptedError:
            return
        except Exception:
            err = True
        if self._closed:
            return
        if err:
            wx.CallAfter(
                self._apply_loaded_text,
                "Errore durante la lettura del messaggio.\r\n"
                "Riavvia la ricerca e riapri il risultato "
                "(il testo resta in memoria e si apre subito).",
            )
        else:
            wx.CallAfter(self._apply_loaded_text, full_text)

    def _set_status_text(self, text):
        if self._closed:
            return
        try:
            if self.txt_display:
                self.txt_display.SetValue(text)
        except RuntimeError:
            pass

    def _apply_loaded_text(self, full_text):
        if self._closed:
            return
        try:
            if not self.txt_display:
                return
        except RuntimeError:
            return
        self.txt_display.SetValue(full_text or "")
        pos, term_len = _find_query_in_viewer_text(full_text or "", self.search_query)
        self.txt_display.SetFocus()
        if pos != -1:
            self.txt_display.SetSelection(pos, pos + term_len)
        else:
            self.txt_display.SetInsertionPoint(0)
        rtad_speak("Messaggio caricato.")

    def on_char_hook(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            self.Close()
        else:
            event.Skip()

def _ensure_ocr_keys():
    """Carica chiavi Vision/Gemini in rtad_ocr / rtad_media (best-effort)."""
    if rtad_ocr is None and rtad_media is None:
        return
    try:
        gkey = load_google_vision_api_key()
        if gkey and rtad_ocr is not None:
            rtad_ocr.set_google_api_key(gkey)
    except Exception:
        pass
    try:
        gemkey = load_gemini_api_key()
        if gemkey:
            if rtad_ocr is not None:
                rtad_ocr.set_gemini_api_key(gemkey)
            if rtad_media is not None:
                rtad_media.set_gemini_api_key(gemkey)
    except Exception:
        pass
    try:
        sync_transcript_glossary_to_media()
    except Exception:
        pass


def run_image_analysis(
    host,
    file_path,
    mode="describe",
    copy_only=False,
    delete_after=False,
    speak=None,
    sections=None,
    *,
    source_path="",
    image_url="",
    page_url="",
    from_screen=False,
    post_text="",
        image_index=0,
        image_count=0,
        on_done_cb=None,
        offer_keep=False,
        save_stem="",
        save_dir="",
    ):
    """Analisi immagine riusabile da SearchFrame e GlobalPlugin (1.6.4).

    source_path: PDF/originale se file_path è un temp estratto (stem/cartella).
    on_done_cb: chiamato quando il report è aperto (coda di più foto).
    """
    speak = speak or rtad_speak
    if not file_path or not os.path.isfile(file_path):
        speak("File immagine non trovato.")
        if callable(on_done_cb):
            try:
                on_done_cb()
            except Exception:
                pass
        return
    if rtad_ocr is None:
        speak("Modulo immagini non disponibile.")
        if callable(on_done_cb):
            try:
                on_done_cb()
            except Exception:
                pass
        return
    _ensure_ocr_keys()
    src_path = (source_path or "").strip()
    img_url = (image_url or "").strip()
    pg_url = (page_url or "").strip()
    screen = bool(from_screen)
    img_index = int(image_index or 0)
    img_count = int(image_count or 0)
    keep_offer = bool(offer_keep)
    keep_stem = (save_stem or "").strip()
    keep_dir = (save_dir or "").strip()

    if mode in ("describe", "copy-describe", "alt", "alt-long", "all") and not load_gemini_api_key():
        speak(
            "Descrizione avanzata: nessuna chiave Gemini. "
            "Uso etichette Vision se disponibili. "
            "Puoi aggiungere Gemini da Strumenti."
        )
    else:
        speak("Analisi immagine in corso…")

    def _work():
        title = "Immagine"
        body = ""
        try:
            if mode == "all":
                title = "Tutto sull'immagine"
                sec = sections or {}
                body = rtad_ocr.format_full_image_report(
                    file_path,
                    include_alt=sec.get("include_alt", True),
                    include_describe=sec.get("include_describe", True),
                    include_labels=sec.get("include_labels", True),
                    include_tech=sec.get("include_tech", True),
                    include_ocr=sec.get("include_ocr", False),
                    source_path=src_path,
                    image_url=img_url,
                    page_url=pg_url,
                    from_screen=screen,
                )
            elif mode == "tech":
                title = "Scheda tecnica immagine"
                body = rtad_ocr.format_tech_sheet(
                    rtad_ocr.get_image_tech_info(
                        file_path,
                        source_path=src_path,
                        image_url=img_url,
                        page_url=pg_url,
                        from_screen=screen,
                    )
                )
            elif mode == "labels":
                title = "Etichette e oggetti"
                data = rtad_ocr.analyze_image_visual(file_path)
                body = rtad_ocr.format_labels_text(data)
            elif mode == "ocr":
                title = "Testo OCR dell'immagine"
                if rtad_ocr.engine_available():
                    txt = rtad_ocr.ocr_image_file(file_path) or ""
                    body = txt.strip() or "Nessun testo rilevato nell'immagine."
                else:
                    body = rtad_ocr.engine_status_message()
            elif mode == "alt":
                title = "Alt-text breve"
                alt = rtad_ocr.describe_image_alt_text(file_path)
                if alt.get("ok") and (alt.get("text") or "").strip():
                    body = (alt.get("text") or "").strip()
                else:
                    body = alt.get("error") or "Alt-text non disponibile."
            elif mode == "alt-long":
                title = "Alt-text e descrizione"
                body = rtad_ocr.format_alt_and_long_description(
                    file_path,
                    source_path=src_path,
                    image_url=img_url,
                    page_url=pg_url,
                    from_screen=screen,
                )
            else:
                title = "Descrizione immagine"
                body = rtad_ocr.describe_image(
                    file_path,
                    source_path=src_path,
                    image_url=img_url,
                    page_url=pg_url,
                    from_screen=screen,
                )
        except Exception as e:
            title = "Errore analisi immagine"
            body = str(e)

        found_post = (post_text or "").strip()
        page_for_name = pg_url
        if not found_post and img_url:
            try:
                known = rtad_ocr.recall_image_post(img_url)
                found_post = (known.get("post_text") or "").strip()
                if not page_for_name:
                    page_for_name = (known.get("page_url") or "").strip()
            except Exception:
                pass
        if not found_post and page_for_name:
            try:
                found_post = rtad_ocr.fetch_page_post_text(page_for_name) or ""
            except Exception:
                found_post = ""
        if img_url:
            try:
                rtad_ocr.remember_image_post(img_url, page_for_name, found_post)
            except Exception:
                pass

        def _show(post_text=found_post, page_url=page_for_name):
            if copy_only:
                if wx.TheClipboard.Open():
                    wx.TheClipboard.SetData(wx.TextDataObject(body))
                    wx.TheClipboard.Close()
                    speak("Descrizione copiata negli appunti.")
                else:
                    speak("Impossibile aprire gli appunti.")
                if delete_after:
                    rtad_ocr.cleanup_temp_image(file_path)
                if callable(on_done_cb):
                    try:
                        on_done_cb()
                    except Exception:
                        pass
                return
            if not hasattr(host, "_image_info_frames") or host._image_info_frames is None:
                host._image_info_frames = []
            ready = "Descrizione pronta. La finestra del report è aperta."
            if img_count > 1 and img_index > 0:
                ready = (
                    f"Descrizione {img_index} di {img_count} pronta. "
                    "La finestra del report è aperta."
                )
            try:
                if hasattr(host, "txt_status_progress") and host.txt_status_progress is not None:
                    host.txt_status_progress.SetValue(ready)
            except Exception:
                pass
            frame_title = title
            if img_count > 1 and img_index > 0:
                frame_title = f"{title} ({img_index} di {img_count})"
            frm = ImageInfoFrame(
                None,
                frame_title,
                body,
                image_path=file_path,
                source_path=src_path,
                image_url=img_url,
                page_url=page_url,
                post_text=post_text,
                image_index=img_index,
                image_count=img_count,
                offer_keep=keep_offer,
                save_stem=keep_stem,
                save_dir=keep_dir,
            )

            def _on_close(evt, frame=frm, path=file_path, do_del=delete_after):
                try:
                    if frame in host._image_info_frames:
                        host._image_info_frames.remove(frame)
                except Exception:
                    pass
                if do_del:
                    try:
                        rtad_ocr.cleanup_temp_image(path)
                    except Exception:
                        pass
                evt.Skip()

            frm.Bind(wx.EVT_CLOSE, _on_close)
            host._image_info_frames.append(frm)
            frm.Show()
            frm.Raise()
            if callable(on_done_cb):
                try:
                    on_done_cb()
                except Exception:
                    pass

        wx.CallAfter(_show)

    threading.Thread(target=_work, daemon=True).start()


def describe_image_from_url_dialog(host, speak=None, url=""):
    speak = speak or rtad_speak
    if rtad_ocr is None:
        speak("Modulo immagini non disponibile.")
        return
    url = (url or "").strip().strip('"').strip("'")
    if not url:
        parent = host if isinstance(host, wx.Window) else None
        dlg = wx.TextEntryDialog(
            parent,
            "Incolla l'indirizzo della foto, del post, o di una pagina qualsiasi.\n"
            "Su una pagina con più immagini: elenco, filtro sulle icone e caselle.\n"
            "Se la pagina consegna titolo o commento, il nome del file usa quel testo.\n"
            "Con solo la foto, se l'hai già descritta con la pagina, il nome resta quello:",
            "Descrivi immagine da URL",
            "",
        )
        if dlg.ShowModal() != wx.ID_OK:
            dlg.Destroy()
            return
        url = (dlg.GetValue() or "").strip().strip('"').strip("'")
        dlg.Destroy()
    if not url:
        speak("URL non inserito.")
        return
    av_opener = getattr(host, "_open_av_from_pasted_url", None)
    if callable(av_opener) and av_opener(url):
        return
    opener = getattr(host, "_open_image_from_pasted_url", None)
    if callable(opener) and opener(url):
        return
    speak("Download immagine in corso…")

    def _work():
        try:
            res = rtad_ocr.resolve_pasted_image(url)
        except Exception:
            res = rtad_ocr.materialize_image_from_url(url)
            if res.get("ok"):
                res = {
                    "ok": True,
                    "path": res.get("path") or "",
                    "image_url": res.get("url") or url,
                    "page_url": "",
                    "post_text": "",
                }
        if not res.get("ok") or not res.get("path"):
            wx.CallAfter(speak, res.get("error") or "Download immagine non riuscito.")
            return
        wx.CallAfter(
            run_image_analysis,
            host,
            res["path"],
            "describe",
            False,
            True,
            speak,
            None,
            image_url=res.get("image_url") or res.get("url") or url,
            page_url=res.get("page_url") or "",
            post_text=res.get("post_text") or "",
        )

    threading.Thread(target=_work, daemon=True).start()


def describe_image_from_clipboard(host, speak=None):
    speak = speak or rtad_speak
    if rtad_ocr is None:
        speak("Modulo immagini non disponibile.")
        return
    path = ""
    delete_after = True
    url_text = ""
    try:
        if not wx.TheClipboard.Open():
            speak("Impossibile aprire gli appunti.")
            return
        try:
            if wx.TheClipboard.IsSupported(wx.DataFormat(wx.DF_BITMAP)):
                data = wx.BitmapDataObject()
                if wx.TheClipboard.GetData(data):
                    bmp = data.GetBitmap()
                    if bmp and bmp.IsOk():
                        fd, path = tempfile.mkstemp(suffix=".png", prefix="rtad_clip_")
                        os.close(fd)
                        if not bmp.SaveFile(path, wx.BITMAP_TYPE_PNG):
                            path = ""
            if not path and wx.TheClipboard.IsSupported(wx.DataFormat(wx.DF_FILENAME)):
                fdo = wx.FileDataObject()
                if wx.TheClipboard.GetData(fdo):
                    for cand in fdo.GetFilenames() or []:
                        if cand and os.path.isfile(cand) and rtad_ocr.is_image_path(cand):
                            path = cand
                            delete_after = False
                            break
            if not path and wx.TheClipboard.IsSupported(wx.DataFormat(wx.DF_TEXT)):
                tdo = wx.TextDataObject()
                if wx.TheClipboard.GetData(tdo):
                    url_text = (tdo.GetText() or "").strip().strip('"').strip("'")
        finally:
            wx.TheClipboard.Close()
    except Exception:
        speak("Lettura appunti non riuscita.")
        return

    if path and os.path.isfile(path):
        run_image_analysis(
            host, path, mode="describe", delete_after=delete_after, speak=speak
        )
        return
    if url_text and (
        rtad_ocr.is_likely_image_url(url_text)
        or url_text.lower().startswith("http://")
        or url_text.lower().startswith("https://")
    ):
        av_opener = getattr(host, "_open_av_from_pasted_url", None)
        if callable(av_opener) and av_opener(url_text):
            return
        opener = getattr(host, "_open_image_from_pasted_url", None)
        if callable(opener) and opener(url_text):
            return
        speak("Download immagine dall'URL negli appunti…")

        def _work():
            try:
                res = rtad_ocr.resolve_pasted_image(url_text)
            except Exception:
                res = rtad_ocr.materialize_image_from_url(url_text)
                if res.get("ok"):
                    res = {
                        "ok": True,
                        "path": res.get("path") or "",
                        "image_url": res.get("url") or url_text,
                        "page_url": "",
                        "post_text": "",
                    }
            if not res.get("ok") or not res.get("path"):
                wx.CallAfter(speak, res.get("error") or "Download immagine non riuscito.")
                return
            wx.CallAfter(
                run_image_analysis,
                host,
                res["path"],
                "describe",
                False,
                True,
                speak,
                None,
                image_url=res.get("image_url") or res.get("url") or url_text,
                page_url=res.get("page_url") or "",
                post_text=res.get("post_text") or "",
            )

        threading.Thread(target=_work, daemon=True).start()
        return
    speak(
        "Nessuna immagine negli appunti. "
        "Copia un'immagine, un file immagine o un URL http, poi riprova."
    )


def describe_image_from_screenshot(host, speak=None):
    speak = speak or rtad_speak
    if rtad_ocr is None:
        speak("Modulo immagini non disponibile.")
        return
    speak("Cattura schermo in corso…")
    try:
        screen = wx.ScreenDC()
        size = screen.GetSize()
        res = rtad_ocr.materialize_image_from_screen_rect(
            0, 0, int(size.width), int(size.height)
        )
    except Exception:
        speak("Cattura schermo non riuscita.")
        return
    if not res.get("ok") or not res.get("path"):
        speak(res.get("error") or "Cattura schermo non riuscita.")
        return
    run_image_analysis(
        host,
        res["path"],
        mode="describe",
        delete_after=True,
        speak=speak,
        from_screen=True,
    )


def _nvda_role_set():
    """Ruoli grafica/figura compatibili NVDA 2024+ e precedenti."""
    roles = set()
    try:
        from controlTypes import Role

        for name in ("GRAPHIC", "IMAGE", "FIGURE"):
            if hasattr(Role, name):
                roles.add(getattr(Role, name))
    except Exception:
        try:
            import controlTypes as ct

            for name in ("ROLE_GRAPHIC", "ROLE_IMAGE", "ROLE_FIGURE"):
                if hasattr(ct, name):
                    roles.add(getattr(ct, name))
        except Exception:
            pass
    return roles


def _object_location_tuple(obj):
    """(left, top, width, height) o None."""
    try:
        loc = obj.location
        if loc is None:
            return None
        if hasattr(loc, "left"):
            w, h = int(loc.width), int(loc.height)
            if w < 2 or h < 2:
                return None
            return (int(loc.left), int(loc.top), w, h)
        if isinstance(loc, (tuple, list)) and len(loc) >= 4:
            w, h = int(loc[2]), int(loc[3])
            if w < 2 or h < 2:
                return None
            return (int(loc[0]), int(loc[1]), w, h)
    except Exception:
        return None
    return None


def _ia2_attrs(obj):
    """Dict attributi IA2 in modo tollerante (Chrome/Edge/Firefox)."""
    try:
        attrs = obj.IA2Attributes
        if isinstance(attrs, dict):
            return attrs
    except Exception:
        pass
    try:
        attrs = obj._get_IA2Attributes()
        if isinstance(attrs, dict):
            return attrs
    except Exception:
        pass
    return {}


def _normalize_http_url(url, base=""):
    c = (url or "").strip()
    if not c or c.startswith("data:"):
        return ""
    if c.startswith("//"):
        c = "https:" + c
    elif c.startswith("/") and base:
        try:
            c = urllib.parse.urljoin(base, c)
        except Exception:
            return ""
    elif not c.lower().startswith("http") and base:
        try:
            c = urllib.parse.urljoin(base, c)
        except Exception:
            return ""
    if c.lower().startswith("http://") or c.lower().startswith("https://"):
        return c
    return ""


def _document_url_from_obj(obj):
    """URL della pagina (browse mode / documento) best-effort."""
    try:
        import api as _api
    except Exception:
        _api = None

    tried = []
    if obj is not None:
        tried.append(obj)
        try:
            ti = getattr(obj, "treeInterceptor", None)
            if ti is not None:
                tried.append(ti)
                root = getattr(ti, "rootNVDAObject", None)
                if root is not None:
                    tried.append(root)
        except Exception:
            pass
        try:
            p = obj.parent
            hops = 0
            while p is not None and hops < 12:
                tried.append(p)
                p = p.parent
                hops += 1
        except Exception:
            pass
    if _api is not None:
        try:
            tried.append(_api.getFocusObject())
        except Exception:
            pass

    for cand in tried:
        if cand is None:
            continue
        for attr in ("documentUrl", "URL", "url", "statusBarText"):
            try:
                u = getattr(cand, attr, None)
            except Exception:
                u = None
            if isinstance(u, str) and u.startswith("http"):
                return u.split()[0].strip()
        try:
            val = cand.IAccessibleObject.accValue(0)
            if isinstance(val, str) and val.startswith("http"):
                return val.strip()
        except Exception:
            pass
        attrs = _ia2_attrs(cand)
        for key in ("url", "doc-url", "document-url", "href"):
            u = attrs.get(key)
            if isinstance(u, str) and u.startswith("http"):
                return u.strip()
    return ""


def _collect_image_url_from_obj(obj, base=""):
    """Estrae URL immagine da attributi IA2 / value (best-effort)."""
    candidates = []
    attrs = _ia2_attrs(obj)
    for key in (
        "src",
        "data-src",
        "data-lazy-src",
        "data-original",
        "data-url",
        "href",
        "content",
        "poster",
        "current-src",
        "srcset",
    ):
        val = attrs.get(key)
        if not val:
            continue
        val = str(val).strip()
        if key == "srcset":
            # "url1 1x, url2 2x" → prendi l'ultimo (di solito più grande)
            parts = [p.strip().split(" ")[0] for p in val.split(",") if p.strip()]
            candidates.extend(parts)
        else:
            candidates.append(val)
    for k, v in attrs.items():
        kl = str(k).lower()
        if any(tok in kl for tok in ("src", "href", "poster")) and v:
            candidates.append(str(v).strip())
    try:
        val = getattr(obj, "value", None)
        if val and isinstance(val, str):
            candidates.append(val.strip())
    except Exception:
        pass
    try:
        name = getattr(obj, "name", None) or ""
        if isinstance(name, str) and name.strip().lower().startswith("http"):
            candidates.append(name.strip())
    except Exception:
        pass

    out = []
    for c in candidates:
        u = _normalize_http_url(c, base=base)
        if u and u not in out:
            out.append(u)
    return out


def _alt_hint_from_name(name):
    """Da 'Figura _1AG5322 grafico' → '_1AG5322'."""
    n = (name or "").strip()
    if not n:
        return ""
    # togli rumore NVDA IT/EN
    cleaned = n
    for noise in (
        "figura",
        "grafico",
        "graphic",
        "figure",
        "immagine",
        "image",
        "foto",
        "photo",
    ):
        cleaned = re.sub(rf"\b{noise}\b", " ", cleaned, flags=re.I)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if cleaned:
        tokens = [
            t.strip(" .,:;\"'")
            for t in cleaned.replace("\\", "/").split(" ")
            if t.strip(" .,:;\"'")
        ]
        # Preferisci pezzi distintivi (estensione file, id lunghi), non «WhatsApp»
        weak = {
            "whatsapp", "telegram", "facebook", "instagram", "twitter",
            "jpeg", "jpg", "png", "gif", "webp", "at",
        }
        for t in tokens:
            low = t.lower()
            if low in weak:
                continue
            if "." in t and any(low.endswith(ext) for ext in (
                ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp",
            )):
                return t
            if len(t) >= 8 and any(ch.isdigit() for ch in t):
                return t
        for t in tokens:
            if len(t) >= 3 and t.lower() not in weak and any(ch.isalnum() for ch in t):
                return t
        return cleaned
    return n


def _find_img_url_in_page_html(page_url, alt_hint):
    """Scarica HTML della pagina e cerca <img> con alt/src correlato all'hint."""
    if not page_url or not alt_hint:
        return ""
    hint = alt_hint.strip()
    if len(hint) < 3:
        return ""
    try:
        req = urllib.request.Request(
            page_url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36 RTAD/1.6.4"
                ),
                "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
            },
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read(2_500_000)
            final = resp.geturl() or page_url
        html = raw.decode("utf-8", "replace")
    except Exception:
        return ""

    hint_l = hint.lower()
    best = ""

    def _pick_from_tag(tag):
        src = ""
        m = re.search(r'\bsrc\s*=\s*["\']([^"\']+)["\']', tag, re.I)
        if m:
            src = m.group(1).strip()
        if not src:
            m = re.search(r'\bdata-src\s*=\s*["\']([^"\']+)["\']', tag, re.I)
            if m:
                src = m.group(1).strip()
        if not src:
            m = re.search(r'\bsrcset\s*=\s*["\']([^"\']+)["\']', tag, re.I)
            if m:
                parts = [p.strip().split(" ")[0] for p in m.group(1).split(",") if p.strip()]
                if parts:
                    src = parts[-1]
        return _normalize_http_url(src, base=final)

    for m in re.finditer(r"<img\b[^>]*>", html, re.I):
        tag = m.group(0)
        tag_l = tag.lower()
        if hint_l in tag_l:
            u = _pick_from_tag(tag)
            if u:
                return u
    # source dentro picture
    for m in re.finditer(r"<source\b[^>]*>", html, re.I):
        tag = m.group(0)
        if hint_l in tag.lower():
            u = _pick_from_tag(tag)
            if u:
                return u
    # fallback: src che contiene l'hint (nome file)
    for m in re.finditer(
        r'(?:src|data-src)\s*=\s*["\']([^"\']+' + re.escape(hint) + r'[^"\']*)["\']',
        html,
        re.I,
    ):
        u = _normalize_http_url(m.group(1), base=final)
        if u:
            return u
    return best


def _is_local_image_file(path):
    """True se path è un file immagine supportato su disco."""
    if not path or not isinstance(path, str):
        return False
    p = path.strip().strip('"').strip("'")
    if not p or not os.path.isfile(p):
        return False
    ext = os.path.splitext(p)[1].lower()
    if ext in IMG_EXTS:
        return True
    if rtad_ocr is not None:
        try:
            return bool(rtad_ocr.is_image_path(p))
        except Exception:
            pass
    return False


def _foreground_window_class():
    """Class name della finestra in primo piano (es. CabinetWClass, Chrome_WidgetWin_1)."""
    try:
        import winUser

        fg = winUser.getForegroundWindow()
        if fg:
            return winUser.getClassName(fg) or ""
    except Exception:
        pass
    try:
        user32 = ctypes.windll.user32
        fg = user32.GetForegroundWindow()
        if not fg:
            return ""
        buf = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(fg, buf, 256)
        return buf.value or ""
    except Exception:
        return ""


def _foreground_is_file_manager():
    """True se il focus è Esplora file / Desktop (non un browser)."""
    cls = (_foreground_window_class() or "").lower()
    if not cls:
        return False
    # Explorer classico / moderno, Desktop
    if cls in (
        "cabinetwclass",
        "explorewclass",
        "progman",
        "workerw",
    ):
        return True
    return False


def _object_looks_like_web_context(obj):
    """True se l'oggetto NVDA è in una pagina web / browse mode."""
    if obj is None:
        return False
    try:
        ti = getattr(obj, "treeInterceptor", None)
        if ti is not None:
            return True
    except Exception:
        pass
    try:
        mod = getattr(obj, "appModule", None)
        app = (getattr(mod, "appName", None) or getattr(mod, "productName", None) or "")
        app_l = str(app).lower()
        if any(
            tok in app_l
            for tok in (
                "chrome",
                "msedge",
                "edge",
                "firefox",
                "brave",
                "opera",
                "vivaldi",
                "iexplore",
                "thorium",
            )
        ):
            return True
    except Exception:
        pass
    if _document_url_from_obj(obj):
        return True
    return False


def _shell_foreground_selected_image_path():
    """Percorso immagine selezionata solo se Esplora/Desktop è in primo piano.

    Non usare selezioni di finestre Explorer in secondo piano: altrimenti
    NVDA+Shift+G sul web analizzerebbe ancora un file lasciato selezionato
    in Download (bug «sempre la stessa immagine»).
    """
    if not _foreground_is_file_manager():
        return ""
    try:
        import comtypes.client
    except Exception:
        return ""
    fg = None
    try:
        import winUser

        fg = winUser.getForegroundWindow()
    except Exception:
        try:
            user32 = ctypes.windll.user32
            fg = user32.GetForegroundWindow()
        except Exception:
            fg = None
    try:
        shell = comtypes.client.CreateObject("Shell.Application")
        windows = shell.Windows()
        count = int(windows.Count)
    except Exception:
        return ""

    scored = []
    for i in range(count):
        try:
            w = windows.Item(i)
        except Exception:
            continue
        score = 0
        try:
            hwnd = int(w.HWND)
            if fg and hwnd == fg:
                score = 100
        except Exception:
            pass
        # Solo la finestra Explorer effettivamente in primo piano
        if score < 100:
            continue
        try:
            doc = w.Document
            sel = doc.SelectedItems()
            nsel = int(sel.Count)
        except Exception:
            continue
        for j in range(nsel):
            try:
                item = sel.Item(j)
                path = getattr(item, "Path", None) or ""
            except Exception:
                path = ""
            if _is_local_image_file(path):
                scored.append((score, path))
    if not scored:
        return ""
    scored.sort(key=lambda x: -x[0])
    return scored[0][1]


def _path_guess_from_nvda_object(obj):
    """Prova a ricavare un path file dall'oggetto NVDA (value/name/attributi)."""
    if obj is None:
        return ""
    texts = []
    for attr in ("value", "name"):
        try:
            v = getattr(obj, attr, None)
        except Exception:
            v = None
        if isinstance(v, str) and v.strip():
            texts.append(v.strip().strip('"').strip("'"))
    attrs = _ia2_attrs(obj)
    for key in (
        "path",
        "filename",
        "fullpath",
        "full-path",
        "url",
        "contentLocation",
    ):
        v = attrs.get(key)
        if isinstance(v, str) and v.strip():
            texts.append(v.strip())
    # UIA Value / FullDescription (Explorer moderno)
    try:
        el = getattr(obj, "UIAElement", None) or getattr(obj, "UIAElement", None)
        if el is not None:
            for prop in ("CurrentValue", "CachedValue", "CurrentFullDescription"):
                try:
                    v = getattr(el, prop, None)
                except Exception:
                    v = None
                if isinstance(v, str) and v.strip():
                    texts.append(v.strip())
    except Exception:
        pass

    for t in texts:
        if t.lower().startswith("file:"):
            try:
                t = urllib.request.url2pathname(t[5:])
            except Exception:
                t = t[5:]
            if t.startswith("///"):
                t = t[3:]
            elif t.startswith("//"):
                t = t[2:]
        if _is_local_image_file(t):
            return t
    # Nome file + cartella del parent (value del contenitore)
    try:
        name = (getattr(obj, "name", None) or "").strip().strip('"')
    except Exception:
        name = ""
    if name and os.path.splitext(name)[1].lower() in IMG_EXTS:
        try:
            parent = obj.parent
        except Exception:
            parent = None
        hops = 0
        while parent is not None and hops < 8:
            try:
                pval = getattr(parent, "value", None) or getattr(parent, "name", None)
            except Exception:
                pval = None
            if isinstance(pval, str):
                folder = pval.strip().strip('"')
                if folder.lower().startswith("file:"):
                    try:
                        folder = urllib.request.url2pathname(folder[5:])
                    except Exception:
                        pass
                if os.path.isdir(folder):
                    cand = os.path.join(folder, name)
                    if _is_local_image_file(cand):
                        return cand
            try:
                parent = parent.parent
            except Exception:
                break
            hops += 1
    return ""


def resolve_local_image_file_path():
    """Path immagine sotto focus/navigatore (Explorer, Desktop, elenchi file).

    Da chiamare sul thread principale NVDA.
    """
    try:
        import api
    except Exception:
        api = None

    objs = []
    if api is not None:
        for getter in (
            getattr(api, "getFocusObject", None),
            getattr(api, "getNavigatorObject", None),
        ):
            if getter is None:
                continue
            try:
                o = getter()
            except Exception:
                o = None
            if o is not None and o not in objs:
                objs.append(o)

    for obj in list(objs):
        p = _path_guess_from_nvda_object(obj)
        if p:
            return p
        # figlio / parent vicini
        try:
            ch = obj.firstChild
            if ch is not None:
                p = _path_guess_from_nvda_object(ch)
                if p:
                    return p
        except Exception:
            pass
        try:
            par = obj.parent
            if par is not None:
                p = _path_guess_from_nvda_object(par)
                if p:
                    return p
        except Exception:
            pass

    # Shell: selezione nella finestra Explorer in primo piano (affidabile)
    return _shell_foreground_selected_image_path() or ""


def snapshot_navigator_image_source():
    """Cattura metadati navigatore sul thread principale NVDA.

    Non scarica né scrive file. Returns dict:
      ok_source, urls, rect, name, page_url, alt_hint, file_path, error
    """
    out = {
        "ok_source": False,
        "urls": [],
        "rect": None,
        "name": "",
        "page_url": "",
        "alt_hint": "",
        "file_path": "",
        "error": "",
    }
    try:
        import api
    except Exception:
        out["error"] = "API NVDA non disponibile."
        return out

    nav = None
    focus = None
    try:
        nav = api.getNavigatorObject()
    except Exception:
        nav = None
    try:
        focus = api.getFocusObject()
    except Exception:
        focus = None
    if nav is None:
        nav = focus
    if nav is None:
        out["error"] = (
            "Nessun oggetto navigatore. "
            "Vai su una figura con la lettera g, oppure su un file "
            "immagine in Esplora file, e riprova."
        )
        return out

    # Web / browse mode: MAI prendere un file ancora selezionato in Explorer
    # in secondo piano (era la causa della descrizione «J medical» ripetuta).
    web_ctx = (
        _object_looks_like_web_context(nav)
        or _object_looks_like_web_context(focus)
        or (not _foreground_is_file_manager() and bool(_document_url_from_obj(nav)))
    )
    if not web_ctx:
        local = resolve_local_image_file_path()
        if local:
            out["ok_source"] = True
            out["file_path"] = local
            out["name"] = os.path.basename(local)
            return out

    # Browse mode: a volte l'oggetto utile è NVDAObjectAtStart
    real = nav
    for attr in ("NVDAObjectAtStart", "objectAtStart"):
        try:
            cand = getattr(nav, attr, None)
            if cand is not None:
                real = cand
                break
        except Exception:
            pass
    try:
        if hasattr(nav, "_get_NVDAObjectAtStart"):
            cand = nav._get_NVDAObjectAtStart()
            if cand is not None:
                real = cand
    except Exception:
        pass

    try:
        out["name"] = (getattr(real, "name", None) or getattr(nav, "name", None) or "") or ""
    except Exception:
        out["name"] = ""
    out["alt_hint"] = _alt_hint_from_name(out["name"])
    out["page_url"] = _document_url_from_obj(real) or _document_url_from_obj(nav)

    graphic_roles = _nvda_role_set()
    candidates = []
    for obj in (real, nav):
        if obj is not None and obj not in candidates:
            candidates.append(obj)
    for root in (real, nav):
        if root is None:
            continue
        try:
            child = root.firstChild
            depth = 0
            while child is not None and depth < 10:
                if child not in candidates:
                    candidates.append(child)
                try:
                    child = child.next
                except Exception:
                    break
                depth += 1
        except Exception:
            pass
        try:
            parent = root.parent
            if parent is not None and parent not in candidates:
                candidates.append(parent)
                ch = parent.firstChild
                d = 0
                while ch is not None and d < 14:
                    if ch not in candidates:
                        candidates.append(ch)
                    try:
                        ch = ch.next
                    except Exception:
                        break
                    d += 1
        except Exception:
            pass

    urls = []
    rect = None
    base = out["page_url"]
    for obj in candidates:
        for u in _collect_image_url_from_obj(obj, base=base):
            if u not in urls:
                urls.append(u)
        try:
            role = getattr(obj, "role", None)
        except Exception:
            role = None
        if graphic_roles and role in graphic_roles and rect is None:
            rect = _object_location_tuple(obj)
    if rect is None:
        rect = _object_location_tuple(real) or _object_location_tuple(nav)

    out["urls"] = urls
    out["rect"] = rect
    if urls or rect or (out["page_url"] and out["alt_hint"]):
        out["ok_source"] = True
    else:
        out["error"] = (
            "Su questo elemento non trovo URL né area da catturare. "
            "Posizionati su una figura con g e riprova."
        )
    return out


def materialize_image_from_snapshot(snap):
    """Da snapshot (thread qualsiasi): file locale / download URL / cattura rect."""
    result = {"ok": False, "path": "", "error": "", "method": ""}
    if rtad_ocr is None:
        result["error"] = "Modulo immagini non disponibile."
        return result
    if not snap:
        result["error"] = "Nessuna immagine da analizzare."
        return result

    # File già su disco (Explorer / Desktop): nessuna copia temp
    file_path = snap.get("file_path") or ""
    if _is_local_image_file(file_path):
        result["ok"] = True
        result["path"] = file_path
        result["method"] = "file"
        return result

    urls = list(snap.get("urls") or [])
    page_url = snap.get("page_url") or ""
    alt_hint = snap.get("alt_hint") or ""

    # Edge/Chrome spesso non espongono src in IA2: recupera dall'HTML via alt
    hints = []
    if alt_hint:
        hints.append(alt_hint)
    phrase = _alt_hint_from_name(snap.get("name") or "")
    if phrase and phrase not in hints:
        hints.append(phrase)
    full_name = re.sub(r"\s+", " ", (snap.get("name") or "")).strip()
    if full_name and full_name not in hints:
        hints.append(full_name)
    if page_url:
        for hint in hints:
            found = _find_img_url_in_page_html(page_url, hint)
            if found and found not in urls:
                urls.insert(0, found)
                break

    def _url_looks_svg(u):
        try:
            path = (urllib.parse.urlparse(u or "").path or "").lower()
        except Exception:
            path = (u or "").lower()
        return path.endswith(".svg") or "image/svg" in (u or "").lower()

    # Raster prima; SVG (es. icone 3BMeteo) → cattura area, non download finto .jpg
    raster_urls = [u for u in urls if u and not _url_looks_svg(u)]
    only_svg = bool(urls) and not raster_urls
    rect = snap.get("rect")

    if only_svg and rect and len(rect) == 4:
        if int(rect[2]) < 64 or int(rect[3]) < 64:
            result["error"] = (
                f"L'area sotto il navigatore è {int(rect[2])} per {int(rect[3])} pixel "
                "e non ha un indirizzo immagine. Non è la figura. "
                "Vai con la g sulla figura e riprova."
            )
            return result
        left, top, width, height = rect
        cap = rtad_ocr.materialize_image_from_screen_rect(left, top, width, height)
        if cap.get("ok") and cap.get("path"):
            result["ok"] = True
            result["path"] = cap["path"]
            result["method"] = "capture"
            result["from_screen"] = True
            result["page_url"] = page_url or ""
            return result

    for u in raster_urls or urls:
        if _url_looks_svg(u):
            continue
        dl = rtad_ocr.materialize_image_from_url(u)
        if dl.get("ok") and dl.get("path"):
            result["ok"] = True
            result["path"] = dl["path"]
            result["method"] = "url"
            result["image_url"] = dl.get("url") or u
            result["page_url"] = page_url or ""
            return result

    if rect and len(rect) == 4:
        if int(rect[2]) < 64 or int(rect[3]) < 64:
            result["error"] = (
                f"L'area sotto il navigatore è {int(rect[2])} per {int(rect[3])} pixel "
                "e non ha un indirizzo immagine. Non è la figura. "
                "Vai con la g sulla figura e riprova."
            )
            return result
        left, top, width, height = rect
        cap = rtad_ocr.materialize_image_from_screen_rect(left, top, width, height)
        if cap.get("ok") and cap.get("path"):
            result["ok"] = True
            result["path"] = cap["path"]
            result["method"] = "capture"
            result["from_screen"] = True
            result["page_url"] = page_url or ""
            return result
        result["error"] = cap.get("error") or "Cattura area non riuscita."
        return result

    result["error"] = (
        "Nessun file immagine, URL o area da catturare. "
        "Su web: lettera g sulla figura. In Esplora file: freccia sul file immagine."
    )
    return result


def capture_navigator_image():
    """Compat: snapshot (main thread) + materialize. Preferire i due passi separati."""
    snap = snapshot_navigator_image_source()
    if not snap.get("ok_source"):
        return {
            "ok": False,
            "path": "",
            "error": snap.get("error") or "Navigatore non disponibile.",
            "method": "",
        }
    return materialize_image_from_snapshot(snap)


class TranscriptGlossaryDialog(wx.Dialog):
    """Editor glossario post-trascrizione (1.7.2)."""

    def __init__(self, parent):
        super().__init__(
            parent,
            title="Glossario trascrizioni",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        enabled, rules = load_transcript_glossary()
        self._rules = [dict(r) for r in (rules or [])]
        vbox = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(
            self,
            label=(
                "Correzioni dopo Gemini su riassunto/trascrizione "
                "(e in ricerca nei .rtad.txt se il glossario è attivo).\n"
                "Esempio: Vlahovic → Woltemade (vale anche Vlahović).\n"
                "Non richiama l’API. Con glossario attivo, aprendo un .rtad.txt "
                "da un risultato la correzione viene anche scritta nel file."
            ),
        )
        vbox.Add(intro, 0, wx.ALL | wx.EXPAND, 10)
        self.chk_enabled = wx.CheckBox(
            self, label="&Attiva glossario sulle prossime analisi"
        )
        self.chk_enabled.SetValue(bool(enabled))
        vbox.Add(self.chk_enabled, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        self.lst = wx.ListBox(self, style=wx.LB_SINGLE)
        self.lst.SetMinSize((-1, 160))
        vbox.Add(self.lst, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        self._reload_list()

        grid = wx.FlexGridSizer(2, 2, 6, 8)
        grid.AddGrowableCol(1, 1)
        grid.Add(wx.StaticText(self, label="&Trova:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_find = wx.TextCtrl(self)
        grid.Add(self.txt_find, 1, wx.EXPAND)
        grid.Add(
            wx.StaticText(self, label="&Sostituisci con:"), 0, wx.ALIGN_CENTER_VERTICAL
        )
        self.txt_repl = wx.TextCtrl(self)
        grid.Add(self.txt_repl, 1, wx.EXPAND)
        vbox.Add(grid, 0, wx.EXPAND | wx.ALL, 10)

        h_btns = wx.BoxSizer(wx.HORIZONTAL)
        btn_add = wx.Button(self, label="A&ggiungi / aggiorna")
        btn_add.Bind(wx.EVT_BUTTON, self._on_add)
        h_btns.Add(btn_add, 0, wx.RIGHT, 6)
        btn_del = wx.Button(self, label="&Rimuovi selezionata")
        btn_del.Bind(wx.EVT_BUTTON, self._on_remove)
        h_btns.Add(btn_del, 0)
        vbox.Add(h_btns, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        h_ok = wx.BoxSizer(wx.HORIZONTAL)
        btn_ok = wx.Button(self, wx.ID_OK, label="Sal&va")
        btn_cancel = wx.Button(self, wx.ID_CANCEL, label="Annulla")
        btn_ok.SetDefault()
        h_ok.Add(btn_ok, 0, wx.ALL, 5)
        h_ok.Add(btn_cancel, 0, wx.ALL, 5)
        vbox.Add(h_ok, 0, wx.ALIGN_CENTER | wx.BOTTOM, 8)

        self.SetSizerAndFit(vbox)
        self.SetMinSize((480, 420))
        self.CentreOnParent()
        self.lst.Bind(wx.EVT_LISTBOX, self._on_select)
        self.Bind(wx.EVT_BUTTON, self._on_ok, btn_ok)
        self.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_CANCEL), btn_cancel)
        self.txt_find.SetFocus()

    def _label(self, rule):
        find = rule.get("find") or ""
        repl = rule.get("replace") or ""
        return f"{find} → {repl}"

    def _reload_list(self):
        self.lst.Clear()
        if not self._rules:
            self.lst.Append("Nessuna correzione nel glossario.")
        else:
            for r in self._rules:
                self.lst.Append(self._label(r))
        self.lst.SetSelection(0)

    def _on_select(self, event=None):
        sel = self.lst.GetSelection()
        if sel == wx.NOT_FOUND or sel < 0 or sel >= len(self._rules):
            return
        r = self._rules[sel]
        self.txt_find.SetValue(r.get("find") or "")
        self.txt_repl.SetValue(r.get("replace") or "")

    def _on_add(self, event=None):
        find = (self.txt_find.GetValue() or "").strip()
        repl = self.txt_repl.GetValue() or ""
        if not find:
            rtad_speak("Scrivi la parola da trovare.")
            self.txt_find.SetFocus()
            return
        key = find.casefold()
        updated = False
        for r in self._rules:
            if (r.get("find") or "").casefold() == key:
                r["find"] = find
                r["replace"] = repl
                updated = True
                break
        if not updated:
            self._rules.append({"find": find, "replace": repl})
        if rtad_media is not None and hasattr(rtad_media, "normalize_glossary_rules"):
            self._rules = rtad_media.normalize_glossary_rules(self._rules)
        self._reload_list()
        rtad_speak("Regola aggiornata." if updated else "Regola aggiunta.")
        self.txt_find.SetValue("")
        self.txt_repl.SetValue("")
        self.txt_find.SetFocus()

    def _on_remove(self, event=None):
        sel = self.lst.GetSelection()
        if sel == wx.NOT_FOUND or sel < 0 or sel >= len(self._rules):
            rtad_speak("Seleziona una regola da rimuovere.")
            return
        removed = self._rules.pop(sel)
        self._reload_list()
        rtad_speak(f"Rimossa: {removed.get('find') or ''}")

    def _on_ok(self, event=None):
        pending = (self.txt_find.GetValue() or "").strip()
        if pending:
            self._on_add()
        self.EndModal(wx.ID_OK)

    def result(self):
        return bool(self.chk_enabled.GetValue()), list(self._rules)


class ImageSectionsDialog(wx.Dialog):
    """Scelta sezioni per «Tutto sull'immagine» / batch cartella (1.6.6).

    Pulsanti sul Dialog (non CreateButtonSizer su Panel): altrimenti OK/Invio
    sembrava premuto ma non chiudeva.
    """

    def __init__(
        self,
        parent,
        title="Tutto sull'immagine",
        *,
        batch_mode=False,
        default_labels=True,
        context_label="",
        image_count=None,
    ):
        super().__init__(
            parent,
            title=title,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.batch_mode = bool(batch_mode)
        vbox = wx.BoxSizer(wx.VERTICAL)
        if self.batch_mode:
            intro = "Analisi di tutte le immagini nella cartella."
            if context_label:
                intro += f"\nCartella: {context_label}"
            if image_count is not None:
                intro += f"\nImmagini trovate: {image_count}."
            intro += "\n\nScegli le sezioni, poi Invio o «Avvia analisi»."
        else:
            intro = "Scegli cosa includere nel report, poi Invio o «Avvia analisi»."
            if context_label:
                intro += f"\nImmagine: {context_label}"
        vbox.Add(wx.StaticText(self, label=intro), 0, wx.ALL | wx.EXPAND, 10)

        self.chk_alt = wx.CheckBox(self, label="&Alt-text breve")
        self.chk_alt.SetValue(True)
        vbox.Add(self.chk_alt, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.chk_describe = wx.CheckBox(self, label="&Descrizione dettagliata")
        self.chk_describe.SetValue(True)
        vbox.Add(self.chk_describe, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.chk_labels = wx.CheckBox(self, label="&Etichette e oggetti")
        self.chk_labels.SetValue(bool(default_labels) and not self.batch_mode)
        vbox.Add(self.chk_labels, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.chk_tech = wx.CheckBox(self, label="&Scheda tecnica")
        self.chk_tech.SetValue(True)
        vbox.Add(self.chk_tech, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        # Stesso percorso di «Leggi testo nell'immagine» (OCR) — gemello SA
        self.chk_ocr = wx.CheckBox(self, label="&Testo OCR (leggi testo nell'immagine)")
        self.chk_ocr.SetValue(False)
        vbox.Add(self.chk_ocr, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.chk_save = None
        self.chk_recursive = None
        if self.batch_mode:
            self.chk_save = wx.CheckBox(
                self, label="Salva un file &.rtad.txt accanto a ogni immagine"
            )
            self.chk_save.SetValue(True)
            vbox.Add(self.chk_save, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
            self.chk_recursive = wx.CheckBox(
                self, label="Includi anche le sott&ocartelle"
            )
            self.chk_recursive.SetValue(False)
            vbox.Add(self.chk_recursive, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)

        hint = wx.StaticText(
            self,
            label=(
                "Le caselle deselezionate non compaiono nel report. "
                "Le voci singole del menu contestuale restano disponibili."
            ),
        )
        vbox.Add(hint, 0, wx.ALL | wx.EXPAND, 10)

        hbox = wx.BoxSizer(wx.HORIZONTAL)
        btn_ok = wx.Button(self, wx.ID_OK, label="A&vvia analisi")
        btn_cancel = wx.Button(self, wx.ID_CANCEL, label="Annulla")
        btn_ok.SetDefault()
        hbox.Add(btn_ok, 0, wx.ALL, 5)
        hbox.Add(btn_cancel, 0, wx.ALL, 5)
        vbox.Add(hbox, 0, wx.ALIGN_CENTER | wx.BOTTOM | wx.TOP, 8)

        self.SetSizerAndFit(vbox)
        self.CentreOnParent()
        self.Bind(wx.EVT_BUTTON, self._on_ok, btn_ok)
        self.Bind(wx.EVT_BUTTON, self._on_cancel, btn_cancel)
        self.chk_alt.SetFocus()

    def _on_ok(self, event=None):
        if not any(
            [
                self.chk_alt.GetValue(),
                self.chk_describe.GetValue(),
                self.chk_labels.GetValue(),
                self.chk_tech.GetValue(),
                self.chk_ocr.GetValue(),
            ]
        ):
            rtad_speak("Seleziona almeno una sezione.")
            return
        self.EndModal(wx.ID_OK)

    def _on_cancel(self, event=None):
        self.EndModal(wx.ID_CANCEL)

    def selections(self):
        return {
            "include_alt": self.chk_alt.GetValue(),
            "include_describe": self.chk_describe.GetValue(),
            "include_labels": self.chk_labels.GetValue(),
            "include_tech": self.chk_tech.GetValue(),
            "include_ocr": self.chk_ocr.GetValue(),
            "save_txt": bool(self.chk_save and self.chk_save.GetValue()),
            "recursive": bool(self.chk_recursive and self.chk_recursive.GetValue()),
        }


def _saved_translate_code():
    data = _load_settings_dict()
    code = str(data.get("translate_target") or "it").strip().lower()
    if rtad_translate is None or not rtad_translate.language_by_code(code):
        return "it"
    return code


def _save_translate_code(code):
    if rtad_translate is None or not rtad_translate.language_by_code(code):
        return
    data = _load_settings_dict()
    data["translate_target"] = code
    _save_settings_dict(data)


def _media_translate_lang(dialog):
    codes = list(getattr(dialog, "_lang_codes", None) or ["it"])
    try:
        sel = dialog.choice_lang.GetSelection()
    except Exception:
        sel = 0
    code = codes[sel] if 0 <= sel < len(codes) else "it"
    _save_translate_code(code)
    return code


class TranslationLanguageDialog(wx.Dialog):
    """Lingua di arrivo. L'italiano è già selezionato."""

    def __init__(self, parent, current="it"):
        super().__init__(
            parent,
            title="Traduci",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._codes = list(rtad_translate.language_codes()) if rtad_translate else ["it"]
        labels = list(rtad_translate.language_labels()) if rtad_translate else ["Italiano"]
        vbox = wx.BoxSizer(wx.VERTICAL)
        vbox.Add(
            wx.StaticText(
                self,
                label=(
                    "Si traduce il testo già aperto. L'originale resta.\n"
                    "La traduzione si aggiunge sotto. In un video restano i timestamp.\n"
                    "La lingua di partenza la riconosce Gemini."
                ),
            ),
            0,
            wx.ALL | wx.EXPAND,
            10,
        )
        vbox.Add(
            wx.StaticText(self, label="&Lingua di arrivo:"),
            0,
            wx.LEFT | wx.RIGHT,
            10,
        )
        self.choice = wx.Choice(self, choices=labels)
        try:
            self.choice.SetSelection(self._codes.index(current))
        except ValueError:
            self.choice.SetSelection(0)
        vbox.Add(self.choice, 0, wx.EXPAND | wx.ALL, 10)
        hbox = wx.BoxSizer(wx.HORIZONTAL)
        btn_ok = wx.Button(self, wx.ID_OK, label="&Traduci")
        btn_cancel = wx.Button(self, wx.ID_CANCEL, label="Annulla")
        btn_ok.SetDefault()
        hbox.Add(btn_ok, 0, wx.ALL, 5)
        hbox.Add(btn_cancel, 0, wx.ALL, 5)
        vbox.Add(hbox, 0, wx.ALIGN_CENTER | wx.BOTTOM, 8)
        self.SetSizerAndFit(vbox)
        self.CentreOnParent()
        self.choice.SetFocus()

    def chosen_code(self):
        sel = self.choice.GetSelection()
        if 0 <= sel < len(self._codes):
            return self._codes[sel]
        return "it"


def ask_translation_language(parent, speak):
    if rtad_translate is None:
        speak("Traduzione non disponibile.")
        return ""
    dlg = TranslationLanguageDialog(parent, _saved_translate_code())
    try:
        if dlg.ShowModal() != wx.ID_OK:
            speak("Traduzione annullata.")
            return ""
        code = dlg.chosen_code()
    finally:
        dlg.Destroy()
    _save_translate_code(code)
    return code


def _frame_alive(frame) -> bool:
    try:
        return bool(frame) and not frame.IsBeingDeleted()
    except Exception:
        return False


def start_frame_translation(frame, speak):
    """Traduci sul testo del riquadro. Un secondo clic interrompe."""
    if rtad_translate is None:
        speak("Traduzione non disponibile.")
        return
    if getattr(frame, "_translate_busy", False):
        if not getattr(frame, "_translate_abort", False):
            frame._translate_abort = True
            frame.lbl_translate.SetLabel(rtad_translate.MSG_ABORT)
            speak(rtad_translate.MSG_ABORT)
        return
    text = frame.txt_display.GetValue() or ""
    if not text.strip():
        speak(rtad_translate.MSG_EMPTY)
        if hasattr(frame, "lbl_translate"):
            frame.lbl_translate.SetLabel(rtad_translate.MSG_EMPTY)
        return
    if rtad_translate.has_translation(text):
        ask = wx.MessageDialog(
            frame,
            "C'è già una traduzione. Vuoi sostituirla?",
            "Traduci",
            wx.YES_NO | wx.ICON_QUESTION,
        )
        try:
            yes = ask.ShowModal() == wx.ID_YES
        finally:
            ask.Destroy()
        if not yes:
            speak("Traduzione annullata.")
            return
        text = rtad_translate.strip_translation(text)
        frame.txt_display.SetValue(text)
    key = ""
    try:
        key = load_gemini_api_key() or ""
    except Exception:
        key = ""
    if not key:
        speak(rtad_translate.MSG_NO_KEY)
        frame.lbl_translate.SetLabel(rtad_translate.MSG_NO_KEY)
        return
    code = ask_translation_language(frame, speak)
    if not code:
        return
    if rtad_ocr is not None:
        try:
            rtad_ocr.set_gemini_api_key(key)
        except Exception:
            pass
    frame._translate_busy = True
    frame._translate_abort = False
    frame.btn_translate.SetLabel("Annulla tradu&zione")
    frame.lbl_translate.SetLabel("Traduzione in corso.")

    def _abort():
        return bool(getattr(frame, "_translate_abort", False))

    def _on_progress(index, total, message):
        def _ui():
            if not _frame_alive(frame):
                return
            frame.lbl_translate.SetLabel(message)
            try:
                frame.lbl_translate.Wrap(640)
                frame.Layout()
            except Exception:
                pass
            say = index <= 1 or index >= total or total <= 12 or index % 4 == 0
            if say:
                speak(message)

        wx.CallAfter(_ui)

    def _work():
        result = rtad_translate.translate_text(
            text,
            code,
            key,
            should_abort=_abort,
            on_progress=_on_progress,
        )

        def _done():
            if not _frame_alive(frame):
                return
            frame._translate_busy = False
            frame.btn_translate.SetLabel("Trad&uci…")
            shown = result.get("text") or text
            if not result.get("skipped"):
                frame.txt_display.SetValue(shown)
            status = result.get("status") or ""
            if not status:
                status = (
                    rtad_translate.MSG_DONE
                    if result.get("ok")
                    else "Traduzione non riuscita."
                )
            frame.lbl_translate.SetLabel(status)
            try:
                frame.lbl_translate.Wrap(640)
                frame.Layout()
            except Exception:
                pass
            if not result.get("aborted"):
                speak(status)

        wx.CallAfter(_done)

    threading.Thread(target=_work, daemon=True, name="rtad-translate").start()


def _translate_report_body(body, lang, on_progress=None):
    """Dopo l'analisi audio/video, se la casella è accesa."""
    if rtad_translate is None:
        note = "Traduzione non disponibile."
        if on_progress:
            try:
                on_progress(100, note)
            except Exception:
                pass
        return (body or "").rstrip() + "\n\n" + note + "\n"
    key = ""
    try:
        key = load_gemini_api_key() or ""
    except Exception:
        key = ""
    if rtad_ocr is not None and key:
        try:
            rtad_ocr.set_gemini_api_key(key)
        except Exception:
            pass

    def _prog(index, total, message):
        if not on_progress:
            return
        try:
            pct = 90
            if total:
                pct = min(99, 80 + int(19 * int(index) / int(total)))
            on_progress(pct, message)
        except Exception:
            pass

    result = rtad_translate.translate_text(
        body or "",
        lang or "it",
        key,
        on_progress=_prog,
    )
    text = result.get("text") or (body or "")
    status = result.get("status") or ""
    if result.get("skipped") and status:
        text = (body or "").rstrip() + "\n\n" + status + "\n"
    if status and on_progress:
        try:
            on_progress(100, status)
        except Exception:
            pass
    return text


class MediaSectionsDialog(wx.Dialog):
    """Hub «Tutto sull'audio/video» / batch cartella (1.6.7 / 1.7.2)."""

    def __init__(
        self,
        parent,
        title="Tutto sull'audio/video",
        *,
        context_label="",
        show_source=True,
        initial_path="",
        initial_url="",
        preset_sections=None,
        batch_mode=False,
        media_count=None,
        notice="",
    ):
        super().__init__(
            parent,
            title=title,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.batch_mode = bool(batch_mode)
        self.show_source = bool(show_source) and not self.batch_mode
        self._picked_path = (initial_path or "").strip()
        preset = preset_sections if isinstance(preset_sections, dict) else {}
        vbox = wx.BoxSizer(wx.VERTICAL)
        if self.batch_mode:
            intro = "Analisi di tutti i file audio/video nella cartella."
            if context_label:
                intro += f"\nCartella: {context_label}"
            if media_count is not None:
                intro += f"\nFile media trovati: {media_count}."
            intro += (
                "\n\nScegli le sezioni, poi Invio o «Avvia analisi».\n"
                "Scheda tecnica: locale. Riassunto/trascrizione: Gemini opt-in.\n"
                "La trascrizione non è attiva di default (tempo e costi API)."
            )
        else:
            intro = (
                "Scegli la sorgente (file locale e/o URL), le sezioni del report,\n"
                "poi Invio o «Avvia analisi».\n"
                "Scheda tecnica: locale. Riassunto/trascrizione: Gemini opt-in.\n"
                "Dal report usa «Nuova analisi» per riprendere l'hub "
                "(stesse opzioni, URL vuoto). Oppure Strumenti."
            )
            if context_label and not self.show_source:
                intro += f"\nFile: {context_label}"
        lbl = wx.StaticText(self, label=intro)
        vbox.Add(lbl, 0, wx.ALL | wx.EXPAND, 10)
        notice = (notice or "").strip()
        if notice:
            lbl_notice = wx.StaticText(self, label=notice)
            lbl_notice.Wrap(560)
            vbox.Add(lbl_notice, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 10)

        self.txt_url = None
        self.txt_file = None
        self.lbl_ytdlp = None
        self.chk_browser_login = None
        if self.show_source:
            vbox.Add(
                wx.StaticText(self, label="URL audio/video (opzionale):"),
                0,
                wx.LEFT | wx.RIGHT | wx.TOP,
                8,
            )
            self.txt_url = wx.TextCtrl(self, value=(initial_url or "").strip())
            vbox.Add(self.txt_url, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)
            self.chk_browser_login = wx.CheckBox(
                self,
                label=(
                    "Usa il login del browser per questo download. "
                    "Spazio sulla casella, o un clic, la accende. "
                    "I cookie restano sul tuo PC."
                ),
            )
            self.chk_browser_login.SetValue(bool(preset.get("use_browser_login")))
            vbox.Add(
                self.chk_browser_login, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8
            )
            vbox.Add(
                wx.StaticText(self, label="Oppure file locale:"),
                0,
                wx.LEFT | wx.RIGHT | wx.TOP,
                8,
            )
            h_file = wx.BoxSizer(wx.HORIZONTAL)
            self.txt_file = wx.TextCtrl(self, value=self._picked_path)
            h_file.Add(self.txt_file, 1, wx.EXPAND | wx.RIGHT, 5)
            btn_browse = wx.Button(self, label="Pulsante &Sfoglia…")
            btn_browse.Bind(wx.EVT_BUTTON, self._on_browse)
            h_file.Add(btn_browse, 0)
            vbox.Add(h_file, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)

            self.lbl_ytdlp = wx.StaticText(self, label="yt-dlp: verifica in corso…")
            vbox.Add(self.lbl_ytdlp, 0, wx.ALL | wx.EXPAND, 8)
            h_yt = wx.BoxSizer(wx.HORIZONTAL)
            btn_yt_check = wx.Button(self, label="&Verifica yt-dlp")
            btn_yt_check.Bind(wx.EVT_BUTTON, self._on_ytdlp_check)
            h_yt.Add(btn_yt_check, 0, wx.RIGHT, 5)
            btn_yt_up = wx.Button(self, label="A&ggiorna yt-dlp")
            btn_yt_up.Bind(wx.EVT_BUTTON, self._on_ytdlp_update)
            h_yt.Add(btn_yt_up, 0)
            vbox.Add(h_yt, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
            wx.CallAfter(self._refresh_ytdlp_label)

        self.chk_tech = wx.CheckBox(self, label="Sche&da tecnica")
        self.chk_tech.SetValue(bool(preset.get("include_tech", True)))
        vbox.Add(self.chk_tech, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.chk_describe = wx.CheckBox(self, label="&Riassunto accessibile (Gemini)")
        self.chk_describe.SetValue(bool(preset.get("include_describe", True)))
        vbox.Add(self.chk_describe, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.radio_brief = wx.RadioButton(
            self, label="Riassunto &breve", style=wx.RB_GROUP
        )
        self.radio_detail = wx.RadioButton(self, label="Descrizione &dettagliata")
        detail_on = bool(preset.get("describe_detail", False)) and bool(
            preset.get("include_describe", True)
        )
        self.radio_brief.SetValue(not detail_on)
        self.radio_detail.SetValue(detail_on)
        vbox.Add(self.radio_brief, 0, wx.LEFT | wx.RIGHT | wx.TOP, 4)
        vbox.Add(self.radio_detail, 0, wx.LEFT | wx.RIGHT | wx.TOP, 4)
        self.chk_desc_ts = wx.CheckBox(
            self, label="Timestamp nel &racconto ([MM:SS])"
        )
        self.chk_desc_ts.SetValue(
            bool(preset.get("describe_timestamps", False)) and detail_on
        )
        vbox.Add(self.chk_desc_ts, 0, wx.LEFT | wx.RIGHT | wx.TOP, 4)
        self.chk_transcript = wx.CheckBox(
            self, label="&Trascrizione parlato (Gemini, opt-in)"
        )
        self.chk_transcript.SetValue(bool(preset.get("include_transcript", False)))
        vbox.Add(self.chk_transcript, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.chk_whisper = wx.CheckBox(
            self, label="Sul mio &PC (Whisper, opt-in)"
        )
        self.chk_whisper.SetValue(
            (preset.get("transcript_engine") or "") == "whisper"
            and bool(preset.get("include_transcript", False))
        )
        vbox.Add(self.chk_whisper, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.chk_timestamps = wx.CheckBox(
            self, label="Timestamp &nella trascrizione ([MM:SS], opt-in)"
        )
        self.chk_timestamps.SetValue(
            bool(preset.get("include_timestamps", False)) and self.chk_transcript.GetValue()
        )
        vbox.Add(self.chk_timestamps, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.chk_translate = wx.CheckBox(
            self, label="Trad&uci la trascrizione"
        )
        self.chk_translate.SetValue(
            bool(preset.get("translate_transcript", False))
            and self.chk_transcript.GetValue()
        )
        vbox.Add(self.chk_translate, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        vbox.Add(
            wx.StaticText(self, label="&Lingua di arrivo:"),
            0,
            wx.LEFT | wx.RIGHT | wx.TOP,
            8,
        )
        self._lang_codes = (
            list(rtad_translate.language_codes()) if rtad_translate is not None else ["it"]
        )
        lang_labels = (
            list(rtad_translate.language_labels()) if rtad_translate is not None else ["Italiano"]
        )
        self.choice_lang = wx.Choice(self, choices=lang_labels)
        wanted = (preset.get("translate_lang") or _saved_translate_code() or "it")
        try:
            self.choice_lang.SetSelection(self._lang_codes.index(wanted))
        except ValueError:
            self.choice_lang.SetSelection(0)
        vbox.Add(self.choice_lang, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)

        self.chk_save = None
        self.chk_recursive = None
        if self.batch_mode:
            self.chk_save = wx.CheckBox(
                self, label="Salva un file &.rtad.txt accanto a ogni media"
            )
            self.chk_save.SetValue(True)
            vbox.Add(self.chk_save, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
            self.chk_recursive = wx.CheckBox(
                self, label="Includi anche le sott&ocartelle"
            )
            self.chk_recursive.SetValue(False)
            vbox.Add(self.chk_recursive, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)

        def _sync_ts(_evt=None):
            en = self.chk_transcript.GetValue()
            self.chk_timestamps.Enable(en)
            self.chk_translate.Enable(en)
            self.chk_whisper.Enable(en)
            if not en:
                self.chk_timestamps.SetValue(False)
                self.chk_translate.SetValue(False)
                self.chk_whisper.SetValue(False)
            self.choice_lang.Enable(en and self.chk_translate.GetValue())

        def _sync_desc(_evt=None):
            en = self.chk_describe.GetValue()
            self.radio_brief.Enable(en)
            self.radio_detail.Enable(en)
            detailed = bool(en and self.radio_detail.GetValue())
            self.chk_desc_ts.Enable(detailed)
            if not detailed:
                self.chk_desc_ts.SetValue(False)

        def _sync_translate(_evt=None):
            en = self.chk_transcript.GetValue() and self.chk_translate.GetValue()
            self.choice_lang.Enable(en)

        self.chk_transcript.Bind(wx.EVT_CHECKBOX, _sync_ts)
        self.chk_translate.Bind(wx.EVT_CHECKBOX, _sync_translate)
        self.chk_describe.Bind(wx.EVT_CHECKBOX, _sync_desc)
        self.radio_brief.Bind(wx.EVT_RADIOBUTTON, _sync_desc)
        self.radio_detail.Bind(wx.EVT_RADIOBUTTON, _sync_desc)
        _sync_ts()
        _sync_desc()

        whisper_hint = (
            "Whisper, sul mio PC, è spento. Si accende insieme alla trascrizione: "
            "al primo uso scarica il modello e lavora anche senza chiave Gemini. "
            "Un file fino a 20 minuti. In una cartella, fino a 5 file."
        )
        desc_hint = (
            " Il riassunto breve è già scelto. Freccia giù, o un clic, "
            "passa alla descrizione dettagliata: in cima resta il riassunto "
            "e sotto il racconto scena per scena, una sola richiesta. "
            "I timestamp del racconto sono spenti. Spazio sulla casella, o un clic, "
            "li accende. Se accesi, avanzano con le scene, sullo stesso orologio del video. "
            "Solo ciò che si vede o si sente."
        )
        if self.batch_mode:
            hint_txt = (
                "Accanto a ogni file viene creato «nome.rtad.txt» "
                "(stesso stem del media). "
                "Trascrizione e traduzione sono spente: si accendono solo se servono. "
                "File oltre i limiti: resta la scheda tecnica. "
                + whisper_hint
                + desc_hint
            )
        else:
            hint_txt = (
                "Se compili l'URL ha priorità sul file. "
                "Trascrizione e traduzione sono spente: si accendono solo se servono. "
                "File oltre i limiti: resta la scheda tecnica. "
                + whisper_hint
                + desc_hint
            )
        hint = wx.StaticText(self, label=hint_txt)
        vbox.Add(hint, 0, wx.ALL | wx.EXPAND, 10)

        hbox = wx.BoxSizer(wx.HORIZONTAL)
        btn_ok = wx.Button(self, wx.ID_OK, label="&Avvia analisi")
        btn_cancel = wx.Button(self, wx.ID_CANCEL, label="Annulla")
        btn_ok.SetDefault()
        hbox.Add(btn_ok, 0, wx.ALL, 5)
        hbox.Add(btn_cancel, 0, wx.ALL, 5)
        vbox.Add(hbox, 0, wx.ALIGN_CENTER | wx.BOTTOM | wx.TOP, 8)

        self.SetSizerAndFit(vbox)
        self.CentreOnParent()
        self.Bind(wx.EVT_BUTTON, self._on_ok, btn_ok)
        self.Bind(wx.EVT_BUTTON, self._on_cancel, btn_cancel)
        if self.txt_url is not None:
            self.txt_url.SetFocus()
        else:
            self.chk_tech.SetFocus()

    def _on_browse(self, event=None):
        with wx.FileDialog(
            self,
            "Scegli un file audio o video",
            wildcard=(
                "Audio/Video|"
                "*.mp3;*.m4a;*.m4b;*.aac;*.flac;*.ogg;*.opus;*.wav;*.wma;*.aif;*.aiff;*.mka;"
                "*.mp4;*.m4v;*.mkv;*.avi;*.mov;*.wmv;*.webm;*.flv;*.mts;*.m2ts;*.mpg;*.mpeg;*.3gp|"
                "Tutti i file|*.*"
            ),
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as fd:
            if fd.ShowModal() != wx.ID_OK:
                return
            path = fd.GetPath()
        self._picked_path = path
        if self.txt_file is not None:
            self.txt_file.SetValue(path)
        rtad_speak(f"File selezionato: {os.path.basename(path)}")

    def _refresh_ytdlp_label(self):
        if self.lbl_ytdlp is None or rtad_media is None:
            return
        try:
            st = rtad_media.check_ytdlp_status()
            self.lbl_ytdlp.SetLabel(st.get("message") or "yt-dlp: stato sconosciuto.")
            self.Layout()
            self.Fit()
        except Exception as e:
            self.lbl_ytdlp.SetLabel(f"yt-dlp: errore verifica ({e})")

    def _on_ytdlp_check(self, event=None):
        rtad_speak("Verifica yt-dlp…")
        self._refresh_ytdlp_label()
        if self.lbl_ytdlp is not None:
            rtad_speak(self.lbl_ytdlp.GetLabel())

    def _on_ytdlp_update(self, event=None):
        if rtad_media is None:
            rtad_speak("Modulo media non disponibile.")
            return
        rtad_speak("Aggiornamento yt-dlp in corso…")

        def _work():
            try:
                res = rtad_media.update_ytdlp()
            except Exception as e:
                res = {"ok": False, "message": str(e)}

            def _done():
                msg = res.get("message") or "Aggiornamento terminato."
                if self.lbl_ytdlp is not None:
                    self.lbl_ytdlp.SetLabel(msg)
                    self.Layout()
                    self.Fit()
                rtad_speak(msg)

            wx.CallAfter(_done)

        threading.Thread(target=_work, daemon=True).start()

    def _on_ok(self, event=None):
        if not any(
            [
                self.chk_tech.GetValue(),
                self.chk_describe.GetValue(),
                self.chk_transcript.GetValue(),
            ]
        ):
            rtad_speak("Seleziona almeno una sezione.")
            return
        if self.show_source and not self.batch_mode:
            url = (self.txt_url.GetValue() if self.txt_url else "") or ""
            url = url.strip().strip('"').strip("'")
            path = ""
            if self.txt_file is not None:
                path = (self.txt_file.GetValue() or "").strip().strip('"')
            if not path:
                path = self._picked_path
            if not url and not (path and os.path.isfile(path)):
                rtad_speak(
                    "Inserisci un URL oppure scegli un file audio/video."
                )
                return
        self.EndModal(wx.ID_OK)

    def _on_cancel(self, event=None):
        self.EndModal(wx.ID_CANCEL)

    def selections(self):
        want_tr = self.chk_transcript.GetValue()
        url = ""
        path = self._picked_path
        if self.show_source:
            if self.txt_url is not None:
                url = (self.txt_url.GetValue() or "").strip().strip('"').strip("'")
            if self.txt_file is not None:
                path = (self.txt_file.GetValue() or "").strip().strip('"') or path
        return {
            "include_tech": self.chk_tech.GetValue(),
            "include_describe": self.chk_describe.GetValue(),
            "describe_detail": bool(
                self.chk_describe.GetValue() and self.radio_detail.GetValue()
            ),
            "describe_timestamps": bool(
                self.chk_describe.GetValue()
                and self.radio_detail.GetValue()
                and self.chk_desc_ts.GetValue()
            ),
            "include_transcript": want_tr,
            "transcript_engine": (
                "whisper" if want_tr and self.chk_whisper.GetValue() else "gemini"
            ),
            "include_timestamps": bool(want_tr and self.chk_timestamps.GetValue()),
            "translate_transcript": bool(want_tr and self.chk_translate.GetValue()),
            "translate_lang": _media_translate_lang(self),
            "url": url,
            "file_path": path,
            "use_browser_login": bool(
                getattr(self, "chk_browser_login", None) is not None
                and self.chk_browser_login.GetValue()
            ),
            "save_txt": bool(self.chk_save and self.chk_save.GetValue()),
            "recursive": bool(
                self.chk_recursive and self.chk_recursive.GetValue()
            ),
        }


class MediaDownloadFrame(wx.Frame):
    """Scarico e analisi. Finestra a sé, non modale, con il suo pulsante in barra.

    Resta la stessa, con Annulla, dallo scarico fino al risultato dell'analisi
    oppure fino ad Annulla. Iconizzarla e riaprirla dalla barra non la chiude.
    Iconizzare la principale non la nasconde.
    """

    _NORMAL_SIZE = (560, 260)

    def __init__(self, on_cancel):
        super().__init__(
            None,
            title="Tutto sull'audio/video",
            style=wx.DEFAULT_FRAME_STYLE,
        )
        self._on_cancel = on_cancel
        self._closing = False
        self._pending_status = ""
        self._rtad_no_foreground = True
        self._normal_size = wx.Size(*self._NORMAL_SIZE)
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)
        intro = (
            "In corso. "
            "Invio sul pulsante Annulla, o un clic, ferma lo scarico o l'analisi. "
            "La finestra principale resta utilizzabile."
        )
        lbl = wx.StaticText(panel, label=intro)
        lbl.Wrap(520)
        vbox.Add(lbl, 0, wx.ALL | wx.EXPAND, 10)
        self.lbl_status = wx.TextCtrl(
            panel,
            value="In corso.",
            style=wx.TE_MULTILINE | wx.TE_READONLY,
        )
        self.lbl_status.SetName("Stato")
        self.lbl_status.SetMinSize((520, 72))
        vbox.Add(self.lbl_status, 1, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 10)
        self.btn_cancel = wx.Button(panel, label="Annulla")
        self.btn_cancel.Bind(wx.EVT_BUTTON, self._on_button)
        vbox.Add(self.btn_cancel, 0, wx.ALL | wx.ALIGN_CENTER, 8)
        panel.SetSizer(vbox)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.SetSizer(outer)
        self.SetMinSize(self._NORMAL_SIZE)
        self.SetSize(self._NORMAL_SIZE)
        self.CentreOnScreen()
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Bind(wx.EVT_ICONIZE, self._on_iconize)
        self.Bind(wx.EVT_SIZE, self._on_size)

    def _on_size(self, event):
        event.Skip()
        try:
            if self.IsIconized() or getattr(self, "_closing", False):
                return
            size = self.GetSize()
            if int(size.GetWidth() or 0) >= 480 and int(size.GetHeight() or 0) >= 220:
                self._normal_size = size
        except Exception:
            pass

    def _on_iconize(self, event):
        """Riduci a icona resta in barra. Al ritorno Annulla ha il focus."""
        try:
            iconic = bool(event.IsIconized())
        except Exception:
            iconic = False
        event.Skip()
        if iconic:
            return
        wx.CallAfter(self._after_restore)

    def _after_restore(self):
        if getattr(self, "_closing", False):
            return
        try:
            if self.IsIconized():
                return
            size = getattr(self, "_normal_size", None)
            if size is not None:
                w = int(size.GetWidth() or 0)
                h = int(size.GetHeight() or 0)
                if w >= 480 and h >= 220:
                    self.SetSize((w, h))
            self.Layout()
            pending = getattr(self, "_pending_status", "") or ""
            self._pending_status = ""
            if pending:
                self._apply_status(pending)
            self.btn_cancel.SetFocus()
        except Exception:
            pass

    def allow_close(self):
        """Lo scarico è finito: la finestra si può chiudere, anche se è in icona."""
        self._closing = True

    def _on_button(self, event=None):
        cb = self._on_cancel
        if cb:
            cb()
            return
        self._closing = True
        self.Destroy()

    def _on_close(self, event):
        if not getattr(self, "_closing", False):
            try:
                if self.IsIconized():
                    event.Veto()
                    return
            except Exception:
                pass
            self._closing = True
            cb = self._on_cancel
            self._on_cancel = None
            if cb:
                cb()
        event.Skip()

    def set_status(self, text):
        msg = (text or "").strip() or "In corso."
        try:
            if self.IsIconized():
                self._pending_status = msg
                return
        except Exception:
            pass
        self._apply_status(msg)

    def _apply_status(self, msg):
        try:
            self.lbl_status.SetValue(msg)
        except Exception:
            pass

    def finish_cancel(self):
        """Il primo Annulla ha fermato l'operazione. Un altro chiude la finestra."""
        self._on_cancel = None

    def arm_cancel(self, on_cancel):
        """Ricollega Annulla sulla stessa finestra, senza ricostruirla."""
        self._on_cancel = on_cancel
        self._closing = False

    def present(self):
        self.Show()
        self.Raise()
        try:
            self.btn_cancel.SetFocus()
        except Exception:
            pass


def _gemini_chat_use_web():
    data = _load_settings_dict()
    if "gemini_chat_use_web" not in data:
        return True
    return bool(data.get("gemini_chat_use_web"))


def _gemini_chat_set_use_web(enabled):
    data = _load_settings_dict()
    data["gemini_chat_use_web"] = bool(enabled)
    _save_settings_dict(data)


def _gemini_chat_privacy_ok(parent):
    data = _load_settings_dict()
    if data.get("gemini_chat_privacy_ack"):
        return True
    dlg = wx.MessageDialog(
        parent,
        "Le domande e gli estratti del file vengono inviati a Google (Gemini).\n"
        "La cronologia resta su questo PC e non contiene la chiave API.\n\n"
        "La consultazione web è accesa: Gemini può cercare fonti aggiornate "
        "e le separa da ciò che è nel file. Puoi spegnerla nella conversazione.\n\n"
        "Vuoi continuare?",
        "Conversazione con Gemini",
        wx.YES_NO | wx.ICON_INFORMATION,
    )
    try:
        ok = dlg.ShowModal() == wx.ID_YES
    finally:
        dlg.Destroy()
    if not ok:
        speak_accessible("Conversazione annullata.")
        return False
    data = _load_settings_dict()
    data["gemini_chat_privacy_ack"] = True
    if "gemini_chat_use_web" not in data:
        data["gemini_chat_use_web"] = True
    _save_settings_dict(data)
    return True


def _track_gemini_chat(frm):
    frames = getattr(_track_gemini_chat, "frames", None)
    if frames is None:
        frames = []
        _track_gemini_chat.frames = frames
    frames.append(frm)

    def _on_close(evt, frame=frm):
        try:
            frames.remove(frame)
        except ValueError:
            pass
        evt.Skip()

    frm.Bind(wx.EVT_CLOSE, _on_close)


def _apply_chat_renames(renamed):
    """Il nome nuovo resta anche se la conversazione è già aperta."""
    if not renamed or rtad_chat is None:
        return
    frames = getattr(_track_gemini_chat, "frames", None) or []
    for json_path, title in renamed:
        for frm in list(frames):
            session = getattr(frm, "session", None)
            if not session:
                continue
            try:
                hit = rtad_chat.session_matches_saved(CONFIG_DIR, session, json_path)
            except Exception:
                hit = False
            if not hit:
                continue
            session["title"] = title
            session["title_custom"] = True
            try:
                frm.SetTitle(f"Chiedi a Gemini — {title}")
            except Exception:
                pass


def _retarget_renamed_image(old_path, new_path):
    """Dopo il cambio di nome del file, le finestre aperte usano il percorso nuovo."""
    if not old_path or not new_path or rtad_chat is None:
        return
    frames = getattr(_track_gemini_chat, "frames", None) or []
    for frm in list(frames):
        session = getattr(frm, "session", None)
        if not isinstance(session, dict):
            continue
        for key in ("path", "source_path", "saved_as"):
            if rtad_chat._same_path(session.get(key) or "", old_path):
                session[key] = new_path
        for att in session.get("attachments") or []:
            if isinstance(att, dict) and rtad_chat._same_path(
                att.get("path") or "", old_path
            ):
                att["path"] = new_path
    try:
        windows = wx.GetTopLevelWindows()
    except Exception:
        windows = []
    new_name = os.path.splitext(os.path.basename(new_path))[0]
    for win in windows:
        for frm in getattr(win, "_image_info_frames", None) or []:
            for attr in ("image_path", "source_path", "_kept_dest", "_kept_image_dest"):
                cur = getattr(frm, attr, "") or ""
                if rtad_chat._same_path(cur, old_path):
                    try:
                        setattr(frm, attr, new_path)
                    except Exception:
                        pass
        matches = getattr(win, "current_matches", None)
        changed = False
        if isinstance(matches, list):
            for item in matches:
                if not isinstance(item, dict):
                    continue
                for key in ("file_path", "media_path"):
                    if rtad_chat._same_path(item.get(key) or "", old_path):
                        item[key] = new_path
                        item["file_name"] = new_name
                        changed = True
        if changed:
            try:
                win.update_list_display()
            except Exception:
                pass
        for attr in ("_listed_url_media_path", "_media_analysis_path"):
            cur = getattr(win, attr, "") or ""
            if rtad_chat._same_path(cur, old_path):
                try:
                    setattr(win, attr, new_path)
                except Exception:
                    pass


def _result_item(item):
    if isinstance(item, str):
        return {"file_path": item}
    if isinstance(item, dict):
        return item
    return {}


def _result_asks_gemini(item):
    """True se da questa riga si può aprire Gemini."""
    item = _result_item(item)
    if rtad_chat is None or not item or item.get("pending_fetch"):
        return False
    if item.get("internet_url"):
        return False
    path = (item.get("file_path") or "").strip()
    if (item.get("viewer_text") or "").strip():
        return True
    att = (item.get("attachment_export_path") or "").strip()
    if att and os.path.isfile(att):
        return True
    if path and os.path.isfile(path):
        return True
    if path.lower().startswith(("http://", "https://")):
        snip = " ".join((item.get("snippet") or "").split())
        if snip and snip != path and not snip.lower().startswith(("http://", "https://")):
            return True
    return False


def _result_gemini_saved(item):
    """True se per questa riga c'è già una conversazione con scambi."""
    item = _result_item(item)
    if rtad_chat is None:
        return False
    path = (item.get("file_path") or "").strip()
    att = (item.get("attachment_export_path") or "").strip()
    if att and os.path.isfile(att):
        try:
            return rtad_chat.has_saved(CONFIG_DIR, att)
        except Exception:
            return False
    key = ""
    try:
        key = rtad_chat.result_message_key(
            path,
            item.get("prefix") or "",
            item.get("line_number"),
            item.get("viewer_text") or "",
            att,
        )
    except Exception:
        key = ""
    if (
        not key
        and path.lower().startswith(("http://", "https://"))
        and not os.path.isfile(path)
    ):
        try:
            key = rtad_chat.text_result_key(path)
        except Exception:
            key = ""
    if key:
        try:
            return rtad_chat.has_saved_key(CONFIG_DIR, key)
        except Exception:
            return False
    anchor = path
    if path.lower().endswith(".rtad.txt"):
        try:
            anchor = rtad_chat.chat_anchor_for_report(path)
        except Exception:
            anchor = path
    if anchor and os.path.isfile(anchor):
        try:
            return rtad_chat.has_saved(CONFIG_DIR, anchor)
        except Exception:
            return False
    return False


def _chat_name_already_saved(path):
    """Percorso vero sul disco. Il file temporaneo non è un nome scelto."""
    path = (path or "").strip()
    if not path or not os.path.isfile(path):
        return ""
    if os.path.basename(path).lower().startswith("rtad_media_"):
        return ""
    folder = os.path.dirname(os.path.abspath(path))
    if _looks_like_temp_dir(folder):
        return ""
    return path


def open_gemini_chat(
    kind,
    path,
    *,
    struct=None,
    displayed="",
    prior_report="",
    source_path="",
    parent=None,
    hit_notice="",
    material_text="",
    stable_key="",
    title="",
    saved_as="",
):
    """Apre la conversazione sul file. kind: image | document."""
    if rtad_chat is None:
        speak_accessible("Modulo conversazione non disponibile.")
        return
    path = (path or "").strip()
    material_text = (material_text or "").strip()
    hit_notice = (hit_notice or "").strip()
    if (not path or not os.path.isfile(path)) and not material_text:
        speak_accessible("File non trovato. La conversazione resta sul file aperto.")
        return
    if (
        path
        and not path.lower().startswith(("http://", "https://"))
        and not os.path.isfile(path)
        and material_text
    ):
        extra = (
            "Il file non è più sul disco. "
            "La conversazione resta sul testo di questo risultato."
        )
        hit_notice = (hit_notice + " " + extra).strip() if hit_notice else extra
    key = ""
    try:
        key = load_gemini_api_key()
    except Exception:
        key = ""
    if not key:
        speak_accessible(
            "Per conversare con Gemini serve la chiave personale, da Strumenti."
        )
        return
    if rtad_ocr is not None:
        try:
            rtad_ocr.set_gemini_api_key(key)
        except Exception:
            pass
    try:
        rtad_chat.set_text_extractor(extract_document_text)
    except Exception:
        pass
    if not _gemini_chat_privacy_ok(parent):
        return
    session = None
    resumed = False
    try:
        if (stable_key or "").strip():
            session = rtad_chat.load_by_key(
                CONFIG_DIR,
                stable_key,
                struct=struct,
                displayed=displayed,
                prior_report=prior_report,
            )
        else:
            session = rtad_chat.load_current(
                CONFIG_DIR,
                path,
                struct=struct,
                displayed=displayed,
                prior_report=prior_report,
            )
    except Exception as exc:
        logging.warning(f"Chat: cronologia non caricata: {exc}")
        session = None
    if session and session.get("turns"):
        resumed = True
        if source_path and not session.get("source_path"):
            session["source_path"] = source_path
        if hit_notice:
            session["hit_notice"] = hit_notice
        if material_text:
            session["locked_material"] = True
            session["material_text"] = material_text
        if (stable_key or "").strip():
            session["stable_key"] = stable_key.strip()
        if (title or "").strip() and not session.get("title_custom"):
            session["title"] = title.strip()
        try:
            rtad_chat.refresh_context(session)
        except Exception:
            logging.debug("Chat: punto della ricerca non applicato", exc_info=True)
    else:
        session = rtad_chat.new_session(
            kind,
            path,
            struct=struct,
            displayed=displayed,
            prior_report=prior_report,
            source_path=source_path,
            hit_notice=hit_notice,
            material_text=material_text,
            stable_key=stable_key,
            title=title,
        )
    chosen = (saved_as or "").strip() or _chat_name_already_saved(path)
    if chosen and rtad_chat is not None:
        try:
            rtad_chat.apply_saved_name(session, chosen)
            rtad_chat.refresh_context(session)
        except Exception:
            logging.debug("Chat: nome salvato non applicato", exc_info=True)
    if resumed:
        _offer_resumed_image_name(parent, session)
    frm = GeminiChatFrame(
        session,
        struct=struct,
        displayed=displayed,
        prior_report=prior_report,
        resumed=resumed,
    )
    _track_gemini_chat(frm)
    frm.Show()
    frm.Raise()


def open_gemini_chat_from_report(path, parent=None, hit_notice=""):
    """Dal .rtad.txt già salvato. Non rifà la descrizione né la trascrizione."""
    if rtad_chat is None:
        speak_accessible("Modulo conversazione non disponibile.")
        return
    path = (path or "").strip()
    if not path or not os.path.isfile(path):
        speak_accessible("File non trovato. La conversazione resta sul file aperto.")
        return
    key = ""
    try:
        key = load_gemini_api_key()
    except Exception:
        key = ""
    if not key:
        speak_accessible(
            "Per conversare con Gemini serve la chiave personale, da Strumenti."
        )
        return
    if rtad_ocr is not None:
        try:
            rtad_ocr.set_gemini_api_key(key)
        except Exception:
            pass
    if not _gemini_chat_privacy_ok(parent):
        return
    try:
        fresh = rtad_chat.new_session_from_report(path)
    except Exception as exc:
        speak_accessible(f"Conversazione non avviata: {exc}")
        return
    anchor = fresh.get("path") or path
    notice = fresh.get("report_notice") or ""
    resumed = False
    loaded = None
    try:
        loaded = rtad_chat.load_current(
            CONFIG_DIR,
            anchor,
            struct=fresh.get("_struct"),
            displayed=fresh.get("_displayed") or "",
            prior_report=fresh.get("_prior") or "",
        )
    except Exception as exc:
        logging.warning(f"Chat: cronologia del resoconto non caricata: {exc}")
        loaded = None
    if loaded and loaded.get("turns"):
        resumed = True
        loaded["report_path"] = fresh.get("report_path") or path
        loaded["report_orphan"] = bool(fresh.get("report_orphan"))
        loaded["report_notice"] = notice
        if fresh.get("report_orphan"):
            loaded["path"] = path
            loaded["title"] = os.path.basename(path)
            loaded["context_note"] = rtad_chat.NOTICE_REPORT_ORPHAN
        else:
            loaded["path"] = anchor
        try:
            rtad_chat.refresh_context(loaded)
        except Exception:
            logging.debug("Chat: rilettura resoconto non riuscita", exc_info=True)
        loaded["report_notice"] = notice
        if loaded.get("report_orphan"):
            loaded["context_note"] = rtad_chat.NOTICE_REPORT_ORPHAN
        session = loaded
    else:
        session = fresh
    if (hit_notice or "").strip():
        session["hit_notice"] = hit_notice.strip()
        try:
            rtad_chat.set_text_extractor(extract_document_text)
            rtad_chat.refresh_context(session)
        except Exception:
            logging.debug("Chat: punto della ricerca non applicato", exc_info=True)
    if resumed:
        _offer_resumed_image_name(parent, session)
    frm = GeminiChatFrame(session, resumed=resumed)
    _track_gemini_chat(frm)
    frm.Show()
    frm.Raise()


def _offer_resumed_image_name(parent, session):
    """Se la conversazione ha già un nome suo, chiede il nome del file."""
    if rtad_chat is None or not isinstance(session, dict):
        return
    if not session.get("title_custom") or session.get("kind") != "image":
        return
    title = (session.get("title") or "").strip()
    try:
        image = rtad_chat.image_path_in_session(session)
    except Exception:
        image = ""
    if not image or not title:
        return
    try:
        if not rtad_chat.image_rename_target(image, title):
            return
    except Exception:
        return
    try:
        take = rtad_chat.ask_rename_image_file(
            parent, image, title, speak=speak_accessible
        )
    except Exception:
        return
    if not take:
        speak_accessible("Il file dell'immagine resta com'è.")
        return
    json_path = ""
    try:
        json_path = rtad_chat.current_json_path(CONFIG_DIR, session)
    except Exception:
        json_path = ""
    moved = {}
    try:
        moved = rtad_chat.rename_image_file(json_path, title)
    except Exception:
        moved = {}
    if not moved.get("ok"):
        speak_accessible("Il file dell'immagine resta com'è.")
        return
    old = moved.get("old") or ""
    new = moved.get("new") or ""
    try:
        rtad_chat.point_session_at_image(session, old, new)
    except Exception:
        pass
    _retarget_renamed_image(old, new)
    speak_accessible(f"Anche il file: {moved.get('name') or ''}.")


def open_free_gemini_chat(parent=None):
    """Conversazione senza un file già aperto. Gli allegati si aggiungono dopo."""
    if rtad_chat is None:
        speak_accessible("Modulo conversazione non disponibile.")
        return
    key = ""
    try:
        key = load_gemini_api_key()
    except Exception:
        key = ""
    if not key:
        speak_accessible(
            "Per conversare con Gemini serve la chiave personale, da Strumenti."
        )
        return
    if rtad_ocr is not None:
        try:
            rtad_ocr.set_gemini_api_key(key)
        except Exception:
            pass
    if not _gemini_chat_privacy_ok(parent):
        return
    try:
        session = rtad_chat.new_free_session()
    except Exception as exc:
        speak_accessible(f"Conversazione non avviata: {exc}")
        return
    frm = GeminiChatFrame(session, resumed=False)
    _track_gemini_chat(frm)
    frm.Show()
    frm.Raise()


def open_gemini_on_compare(parent, diff_text):
    """Apre Gemini sulle differenze. Ritorna la frase da mostrare se non apre."""
    if rtad_chat is None:
        return "Modulo conversazione non disponibile."
    key = ""
    try:
        key = load_gemini_api_key()
    except Exception:
        key = ""
    if not key:
        return "Per conversare con Gemini serve la chiave personale, da Strumenti."
    if rtad_ocr is not None:
        try:
            rtad_ocr.set_gemini_api_key(key)
        except Exception:
            pass
    if not _gemini_chat_privacy_ok(parent):
        return ""
    try:
        folder = os.path.join(tempfile.gettempdir(), "RTAD_confronto")
        os.makedirs(folder, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(folder, f"Confronto_{stamp}.txt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(diff_text or "")
        session = rtad_chat.new_session(
            "document",
            path,
            struct={
                "body": diff_text or "",
                "plain": diff_text or "",
                "outline": [],
                "links": [],
                "message": "",
            },
            displayed=diff_text or "",
        )
    except Exception as exc:
        return f"Conversazione non avviata: {exc}"
    session["title"] = "Confronto"
    session["report_notice"] = (
        "Il materiale sono le parti diverse, non i file interi. "
        "Scrivi la domanda e premi Invio. Esc annulla."
    )
    session["context_note"] = (
        "Queste sono solo le parti che non coincidono. "
        "Ogni blocco è preceduto dal nome del file."
    )
    frm = GeminiChatFrame(session, displayed=diff_text or "", resumed=False)
    _track_gemini_chat(frm)
    frm.Show()
    frm.Raise()
    speak_accessible(
        "Conversazione sul confronto. Il materiale sono le differenze."
    )
    return ""


def open_saved_gemini_chat(json_path, parent=None):
    """Riapre una conversazione già salvata, con le fonti, senza rianalizzare."""
    if rtad_chat is None:
        speak_accessible("Modulo conversazione non disponibile.")
        return
    if not json_path or not os.path.isfile(json_path):
        speak_accessible("Conversazione non trovata.")
        return
    if not _gemini_chat_privacy_ok(parent):
        return
    try:
        key = load_gemini_api_key()
    except Exception:
        key = ""
    if key and rtad_ocr is not None:
        try:
            rtad_ocr.set_gemini_api_key(key)
        except Exception:
            pass
    try:
        session = rtad_chat.load_saved(json_path, do_refresh=False)
    except Exception as exc:
        speak_accessible(f"Conversazione non leggibile: {exc}")
        return
    if not session or not session.get("turns"):
        speak_accessible("Questa conversazione non ha scambi.")
        return
    frm = GeminiChatFrame(session, resumed=True)
    _track_gemini_chat(frm)
    frm.Show()
    frm.Raise()


_held_by_modal = []
_RTAD_FRAME_PREFIXES = (
    "Ricerca Testuale",
    "Lettore ",
    "Scrivi nel PDF",
    "Chiedi a Gemini",
    "Conversazioni",
    "Riproduttore",
    "Riprendere la riproduzione",
    "Taglia e unisci",
    "Audio sul video",
    "Converti audio",
    "PDF e testo",
    "Novità della Versione",
    "Tutto sull'immagine",
    "Tutto sull'audio",
    "Traduci",
    "Glossario",
    "Guida pratica",
    "Nota mia",
)


def _modal_dialog(ignore=None):
    """Domanda modale ancora aperta. Le finestre a sé non contano."""
    try:
        windows = list(wx.GetTopLevelWindows())
    except Exception:
        return None
    for win in windows:
        if win is ignore:
            continue
        try:
            if isinstance(win, wx.Dialog) and win.IsShown() and win.IsModal():
                return win
        except Exception:
            continue
    return None


def _win_hwnd(win):
    try:
        return int(win.GetHandle() or 0)
    except Exception:
        return 0


def _win_disabled(win):
    try:
        if not win.IsEnabled():
            return True
    except Exception:
        pass
    hwnd = _win_hwnd(win)
    if not hwnd:
        return False
    try:
        return not bool(ctypes.windll.user32.IsWindowEnabled(hwnd))
    except Exception:
        return False


def _force_enable(win):
    try:
        win.Enable(True)
    except Exception:
        pass
    hwnd = _win_hwnd(win)
    if hwnd:
        try:
            ctypes.windll.user32.EnableWindow(hwnd, True)
        except Exception:
            pass


def _force_disable(win):
    try:
        win.Enable(False)
    except Exception:
        pass
    hwnd = _win_hwnd(win)
    if hwnd:
        try:
            ctypes.windll.user32.EnableWindow(hwnd, False)
        except Exception:
            pass


def _frame_owns(frame, child):
    win = child
    seen = 0
    while win is not None and seen < 12:
        if win is frame:
            return True
        seen += 1
        try:
            win = win.GetParent()
        except Exception:
            return False
    return False


def _is_rtad_frame(win):
    if getattr(win, "_rtad_frame", False):
        return True
    try:
        title = win.GetTitle() or ""
    except Exception:
        return False
    return title.startswith(_RTAD_FRAME_PREFIXES)


def _release_foreign_owned():
    """Una finestra di un altro Add-on non resta attaccata alla finestra di RTAD."""
    owners = set()
    try:
        windows = list(wx.GetTopLevelWindows())
    except Exception:
        return
    for win in windows:
        try:
            if _is_rtad_frame(win):
                hwnd = int(win.GetHandle() or 0)
                if hwnd:
                    owners.add(hwnd)
        except Exception:
            continue
    if not owners:
        return
    user32 = ctypes.windll.user32
    set_owner = getattr(user32, "SetWindowLongPtrW", None) or user32.SetWindowLongW
    for win in windows:
        try:
            if _is_rtad_frame(win):
                continue
            hwnd = int(win.GetHandle() or 0)
        except Exception:
            continue
        if not hwnd:
            continue
        try:
            owner = int(user32.GetWindow(hwnd, 4) or 0)
        except Exception:
            owner = 0
        if owner not in owners:
            continue
        try:
            set_owner(hwnd, -8, 0)
        except Exception:
            pass
        try:
            style = int(user32.GetWindowLongW(hwnd, -20) or 0)
            user32.SetWindowLongW(hwnd, -20, style | 0x00040000)
        except Exception:
            pass


def _enable_stuck_frames(ignore=None):
    """A domanda chiusa, solo le finestre di RTAD tornano utilizzabili."""
    if _modal_dialog(ignore) is not None:
        return
    pending = list(_held_by_modal)
    del _held_by_modal[:]
    seen = set()
    for win in pending:
        seen.add(id(win))
        try:
            if win:
                _force_enable(win)
        except Exception:
            pass
    try:
        windows = list(wx.GetTopLevelWindows())
    except Exception:
        return
    for win in windows:
        if id(win) in seen or win is ignore:
            continue
        try:
            if isinstance(win, wx.Frame) and _win_disabled(win) and _is_rtad_frame(win):
                _force_enable(win)
        except Exception:
            continue


def _yield_to_modal(new_frame=None):
    """Una domanda breve resta davanti. La finestra nuova aspetta la risposta."""
    modal = _modal_dialog()
    if modal is None:
        return False
    if new_frame is not None and new_frame is not modal:
        try:
            if not _frame_owns(new_frame, modal):
                _force_disable(new_frame)
                if all(held is not new_frame for held in _held_by_modal):
                    _held_by_modal.append(new_frame)
        except Exception:
            pass
    try:
        modal.Enable(True)
        modal.Raise()
    except Exception:
        pass
    try:
        modal.SetFocus()
    except Exception:
        pass
    return True


def _wrap_show_modal(cls):
    orig = cls.ShowModal
    if getattr(orig, "_rtad_safe", False):
        return

    def _wrapped(self, *args, **kwargs):
        try:
            return orig(self, *args, **kwargs)
        finally:
            _enable_stuck_frames(self)

    _wrapped._rtad_safe = True
    cls.ShowModal = _wrapped


for _modal_cls in (wx.Dialog, wx.FileDialog, wx.DirDialog):
    try:
        _wrap_show_modal(_modal_cls)
    except Exception:
        pass


def _install_open_foreground():
    """La finestra appena aperta viene in primo piano una volta."""
    try:
        import rtad_foreground
    except Exception:
        return
    for cls in (wx.Frame, wx.Dialog):
        orig = cls.Show
        if getattr(orig, "_rtad_open_fg", False):
            continue

        def _make(orig_show):
            def _show(self, show=True):
                try:
                    was = bool(self.IsShown())
                except Exception:
                    was = False
                result = orig_show(self, show)
                try:
                    if show:
                        wx.CallAfter(_release_foreign_owned)
                        wx.CallLater(250, _release_foreign_owned)
                except Exception:
                    pass
                try:
                    if (
                        show
                        and not was
                        and not rtad_foreground.skip_window(self)
                    ):
                        wx.CallAfter(
                            rtad_foreground.present_opened,
                            self,
                            _yield_to_modal,
                        )
                except Exception:
                    pass
                return result

            _show._rtad_open_fg = True
            return _show

        cls.Show = _make(orig)


_install_open_foreground()


def _present_later(win, delay=250):
    """Il lettore e il resoconto arrivano dopo. Un secondo passaggio li porta davanti."""
    try:
        seen = int(ctypes.windll.user32.GetForegroundWindow() or 0)
    except Exception:
        seen = 0

    def _pid(hwnd):
        if not hwnd:
            return 0
        pid = ctypes.c_ulong()
        ctypes.windll.user32.GetWindowThreadProcessId(int(hwnd), ctypes.byref(pid))
        return int(pid.value)

    def _front(frame=win, only_if_stuck=False):
        try:
            if not frame:
                return
        except Exception:
            return
        if only_if_stuck:
            try:
                fg = int(ctypes.windll.user32.GetForegroundWindow() or 0)
            except Exception:
                return
            try:
                hwnd = int(frame.GetHandle() or 0)
            except Exception:
                hwnd = 0
            if hwnd and fg == hwnd:
                return
            if fg and fg != seen and fg != hwnd:
                return
        try:
            import rtad_foreground
            rtad_foreground.present_opened(frame, _yield_to_modal)
        except Exception:
            if not _yield_to_modal(frame):
                try:
                    frame.Raise()
                except Exception:
                    pass

    try:
        wx.CallLater(delay, _front, win, False)
    except Exception:
        _front()
        return
    try:
        wx.CallLater(delay + 500, _front, win, True)
    except Exception:
        pass


class GeminiChatHistoryDialog(wx.Frame):
    """Elenco conversazioni: resta aperto, non spegne le altre finestre."""

    def __init__(self, parent, rows, title="Conversazioni di questo file"):
        super(GeminiChatHistoryDialog, self).__init__(
            None,
            title=title,
            size=(640, 420),
            style=wx.DEFAULT_FRAME_STYLE,
        )
        self._rtad_frame = True
        self._owner = parent
        self._on_open_row = None
        self._on_delete_row = None
        self._history_closing = False
        self.rows = list(rows or [])
        self.choice = None
        self.renamed = []
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)
        vbox.Add(
            wx.StaticText(panel, label="&Conversazioni salvate su questo PC"),
            0,
            wx.ALL,
            8,
        )
        self.lst = wx.ListBox(panel, style=wx.LB_SINGLE)
        try:
            self.lst.SetName("Conversazioni salvate")
        except Exception:
            pass
        for row in self.rows:
            self.lst.Append(row.get("label") or "Conversazione")
        if self.lst.GetCount():
            self.lst.SetSelection(0)
        vbox.Add(self.lst, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        vbox.Add(
            wx.StaticText(
                panel,
                label=(
                    "Invio sul pulsante Apri, o un doppio clic, apre la conversazione. "
                    "Un clic solo seleziona la riga. "
                    "Invio sul pulsante Rinomina, o un clic, cambia il nome. "
                    "Il contenuto resta com'è. "
                    "Invio sul pulsante Elimina, o un clic, la toglie da questo PC. "
                    "Esc, oppure Invio sul pulsante Annulla o un clic, chiude solo questa finestra."
                ),
            ),
            0,
            wx.ALL | wx.EXPAND,
            8,
        )
        hbox = wx.BoxSizer(wx.HORIZONTAL)
        btn_open = wx.Button(panel, label="&Apri")
        btn_open.Bind(wx.EVT_BUTTON, self._on_open)
        hbox.Add(btn_open, 0, wx.ALL, 5)
        btn_name = wx.Button(panel, label="Ri&nomina")
        btn_name.Bind(wx.EVT_BUTTON, self._on_rename)
        hbox.Add(btn_name, 0, wx.ALL, 5)
        btn_del = wx.Button(panel, label="&Elimina")
        btn_del.Bind(wx.EVT_BUTTON, self._on_delete)
        hbox.Add(btn_del, 0, wx.ALL, 5)
        btn_cancel = wx.Button(panel, wx.ID_CANCEL, "Annulla")
        btn_cancel.Bind(wx.EVT_BUTTON, self._on_cancel)
        hbox.Add(btn_cancel, 0, wx.ALL, 5)
        vbox.Add(hbox, 0, wx.ALIGN_CENTER | wx.ALL, 5)
        panel.SetSizer(vbox)
        self.lst.Bind(wx.EVT_LISTBOX_DCLICK, self._on_open)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_esc)
        if self.lst.GetCount():
            self.lst.SetFocus()
        speak_accessible(
            f"{self.lst.GetCount()} conversazioni. "
            "Invio sul pulsante Apri, o un doppio clic, apre. "
            "Invio sul pulsante Rinomina, o un clic, cambia il nome. "
            "Il contenuto resta com'è. "
            "Esc, oppure Invio sul pulsante Annulla o un clic, chiude solo questa finestra."
        )

    def _empty_phrase(self):
        if self.rows:
            return ""
        return "Nessuna conversazione salvata."

    def _selected(self):
        idx = self.lst.GetSelection()
        if idx == wx.NOT_FOUND or idx >= len(self.rows):
            return None
        return self.rows[idx]

    def _on_esc(self, event):
        if event.GetKeyCode() != wx.WXK_ESCAPE:
            event.Skip()
            return
        if _modal_dialog() is not None:
            event.Skip()
            return
        self.Close()

    def _on_cancel(self, event=None):
        self.Close()

    def _on_open(self, event=None):
        if self._history_closing:
            return
        row = self._selected()
        if not row:
            speak_accessible(self._empty_phrase() or "Nessuna conversazione selezionata.")
            return
        self._history_closing = True
        cb = self._on_open_row
        self.Close()
        if cb:
            wx.CallAfter(cb, row)

    def _on_rename(self, event=None):
        row = self._selected()
        if not row:
            speak_accessible(self._empty_phrase() or "Nessuna conversazione selezionata.")
            return
        if rtad_chat is None:
            speak_accessible("Modulo conversazione non disponibile.")
            return
        name = rtad_chat.ask_conversation_name(self, row.get("title") or "")
        if name is None:
            speak_accessible("Rinomina annullata. Il contenuto resta com'è.")
            return
        if not name:
            speak_accessible("Nome non cambiato. Il contenuto resta com'è.")
            return
        written = rtad_chat.rename_saved(row.get("path") or "", name)
        if not written:
            speak_accessible(
                "Non sono riuscito a rinominare. Il contenuto resta com'è."
            )
            return
        row["title"] = written
        row["label"] = rtad_chat.label_for_row(row)
        idx = self.lst.GetSelection()
        if idx != wx.NOT_FOUND:
            self.lst.SetString(idx, row["label"])
            self.lst.SetSelection(idx)
        self.renamed.append((row.get("path") or "", written))
        _apply_chat_renames([(row.get("path") or "", written)])
        tail = ""
        image = ""
        try:
            image = rtad_chat.image_file_for_saved(row.get("path") or "")
        except Exception:
            image = ""
        if image and rtad_chat.image_rename_target(image, written):
            take = False
            try:
                take = rtad_chat.ask_rename_image_file(
                    self, image, written, speak=speak_accessible
                )
            except Exception:
                take = False
            if take:
                moved = {}
                try:
                    moved = rtad_chat.rename_image_file(row.get("path") or "", written)
                except Exception:
                    moved = {}
                if moved.get("ok"):
                    _retarget_renamed_image(moved.get("old") or "", moved.get("new") or "")
                    tail = f" Anche il file: {moved.get('name') or ''}."
                else:
                    tail = " Il file dell'immagine resta com'è."
            else:
                tail = " Il file dell'immagine resta com'è."
        elif image and not rtad_chat.filename_from_title(
            written, os.path.splitext(image)[1]
        ):
            tail = " Il nome non può essere quello di un file. Il file dell'immagine resta com'è."
        speak_accessible(
            f"Conversazione rinominata in {written}. Il contenuto resta com'è.{tail}"
        )

    def _on_delete(self, event=None):
        row = self._selected()
        if not row:
            speak_accessible(self._empty_phrase() or "Nessuna conversazione selezionata.")
            return
        ask = wx.MessageDialog(
            self,
            "Eliminare questa conversazione da questo PC?",
            "Elimina conversazione",
            wx.YES_NO | wx.ICON_WARNING,
        )
        try:
            if ask.ShowModal() != wx.ID_YES:
                speak_accessible("Eliminazione annullata.")
                return
        finally:
            ask.Destroy()
        cb = self._on_delete_row
        ok = True
        if cb:
            ok = cb(row) is not False
        if not ok:
            return
        idx = self.lst.GetSelection()
        if 0 <= idx < len(self.rows):
            del self.rows[idx]
            self.lst.Delete(idx)
        if not self.rows:
            self.lst.Append("Nessuna conversazione salvata.")
            self.lst.SetSelection(0)
            speak_accessible("Nessuna conversazione salvata.")
            return
        self.lst.SetSelection(min(idx, self.lst.GetCount() - 1))
        try:
            self.lst.SetFocus()
        except Exception:
            pass


_gemini_history_frames = []


def _present_gemini_history(owner, rows, title, on_open, on_delete):
    """Apre l'elenco senza ShowModal: le altre finestre restano utilizzabili."""
    for frm in list(_gemini_history_frames):
        try:
            alive = bool(frm) and frm.IsShown()
        except Exception:
            alive = False
        if not alive:
            continue
        if getattr(frm, "_owner", None) is owner and frm.GetTitle() == title:
            try:
                frm.Raise()
                frm.lst.SetFocus()
            except Exception:
                pass
            return frm
    frm = GeminiChatHistoryDialog(owner, rows, title=title)
    frm._on_open_row = on_open
    frm._on_delete_row = on_delete
    _gemini_history_frames.append(frm)

    def _cleanup(evt, frame=frm):
        try:
            _gemini_history_frames.remove(frame)
        except ValueError:
            pass
        evt.Skip()

    frm.Bind(wx.EVT_CLOSE, _cleanup)
    frm.Show()
    frm.Raise()
    try:
        frm.lst.SetFocus()
    except Exception:
        pass
    return frm


class GeminiChatFrame(wx.Frame):
    """Dialogo accessibile: domanda, risposta, cronologia, salva e stampa."""

    def __init__(
        self,
        session,
        *,
        struct=None,
        displayed="",
        prior_report="",
        resumed=False,
    ):
        title_name = (session or {}).get("title") or "File"
        super(GeminiChatFrame, self).__init__(
            None,
            title=f"Chiedi a Gemini — {title_name}",
            size=(780, 680),
            style=wx.DEFAULT_FRAME_STYLE,
        )
        self.session = session
        try:
            rtad_chat.set_text_extractor(extract_document_text)
        except Exception:
            pass
        self.struct = struct
        self.displayed = displayed or ""
        self.prior_report = prior_report or ""
        self._busy = False
        self._abort = False
        self._gen = 0
        self._live = None
        self._conflict_said = ""
        self._chat_had_deactivate = False
        self._chat_restoring_focus = False
        self._chat_icon_pending = False
        self._chat_icon_tries = 0
        self._saved_q_insert = 0
        self._chat_q_live = False
        self._chat_q_at_icon = False
        self._chat_watch_riquadro = False
        self._chat_bounced = False
        self._chat_focus_gen = 0
        self.Bind(wx.EVT_ACTIVATE, self._on_chat_activate)
        self.Bind(wx.EVT_ICONIZE, self._on_chat_iconize)
        self.Bind(wx.EVT_CHILD_FOCUS, self._on_chat_child_focus)

        panel = wx.Panel(self)
        self._chat_panel = panel
        vbox = wx.BoxSizer(wx.VERTICAL)
        hit = ((session or {}).get("hit_notice") or "").strip()
        report_note = ((session or {}).get("report_notice") or "").strip()
        notice = " ".join(part for part in (hit, report_note) if part)
        self.lbl_status = wx.StaticText(
            panel,
            label=(
                notice
                or (
                    "Domande ed estratti vanno a Google. La cronologia resta sul PC. "
                    "Esc annulla la richiesta in corso."
                )
            ),
        )
        vbox.Add(self.lbl_status, 0, wx.ALL | wx.EXPAND, 8)

        vbox.Add(wx.StaticText(panel, label="Conversazione"), 0, wx.LEFT | wx.RIGHT, 8)
        self.txt_history = wx.TextCtrl(
            panel,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
        )
        try:
            self.txt_history.SetName("Conversazione")
        except Exception:
            pass
        vbox.Add(self.txt_history, 1, wx.EXPAND | wx.ALL, 8)

        vbox.Add(
            wx.StaticText(
                panel,
                label="Fonti e link. Per aprirne una: pulsante Apri fonte, poi Invio. Alt+F.",
            ),
            0,
            wx.LEFT | wx.RIGHT,
            8,
        )
        self.lst_links = wx.ListBox(panel, style=wx.LB_SINGLE)
        try:
            self.lst_links.SetName("Fonti e link")
        except Exception:
            pass
        self._links = []
        vbox.Add(self.lst_links, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.btn_open_link = wx.Button(panel, label="Apri &fonte")
        self.btn_open_link.Bind(wx.EVT_BUTTON, self.on_open_link)
        vbox.Add(self.btn_open_link, 0, wx.LEFT | wx.BOTTOM, 8)

        vbox.Add(wx.StaticText(panel, label="La tua &domanda"), 0, wx.LEFT | wx.RIGHT, 8)
        self.txt_q = wx.TextCtrl(
            panel,
            style=wx.TE_MULTILINE | wx.TE_PROCESS_ENTER | wx.TE_RICH2,
        )
        self.txt_q.SetMinSize((-1, 72))
        try:
            self.txt_q.SetName("La tua domanda")
        except Exception:
            pass
        # Invio lo gestisce on_char_hook. Qui non si lega TEXT_ENTER:
        # su Windows anche Shift+Invio lo farebbe scattare, e la domanda partirebbe.
        vbox.Add(self.txt_q, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        vbox.Add(
            wx.StaticText(
                panel,
                label="Allegati. Alt+A apre l'elenco, i più recenti in cima.",
            ),
            0,
            wx.LEFT | wx.RIGHT,
            8,
        )
        self.lst_attach = wx.ListBox(panel, style=wx.LB_SINGLE)
        try:
            self.lst_attach.SetName("Allegati")
        except Exception:
            pass
        vbox.Add(self.lst_attach, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)
        row_att = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_attach = wx.Button(panel, label="&Allega file…")
        self.btn_attach.Bind(wx.EVT_BUTTON, self.on_attach)
        row_att.Add(self.btn_attach, 0, wx.ALL, 5)
        self.btn_detach = wx.Button(panel, label="Tog&li allegato")
        self.btn_detach.Bind(wx.EVT_BUTTON, self.on_detach)
        row_att.Add(self.btn_detach, 0, wx.ALL, 5)
        vbox.Add(row_att, 0, wx.LEFT | wx.RIGHT, 8)

        row1 = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_send = wx.Button(panel, label="&Invia")
        self.btn_send.Bind(wx.EVT_BUTTON, self.on_send)
        row1.Add(self.btn_send, 0, wx.ALL, 5)
        self.chk_web = wx.CheckBox(panel, label="Consulta anche il &web")
        self.chk_web.SetValue(_gemini_chat_use_web())
        self.chk_web.Bind(wx.EVT_CHECKBOX, self.on_web_toggle)
        row1.Add(self.chk_web, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        vbox.Add(row1, 0, wx.LEFT | wx.RIGHT, 8)

        vbox.Add(wx.StaticText(panel, label="Domande pronte"), 0, wx.LEFT | wx.RIGHT, 8)
        self.lst_suggest = wx.ListBox(panel, style=wx.LB_SINGLE)
        try:
            self.lst_suggest.SetName("Domande pronte")
        except Exception:
            pass
        for q in rtad_chat.suggested_questions(session.get("kind")):
            self.lst_suggest.Append(q)
        if self.lst_suggest.GetCount():
            self.lst_suggest.SetSelection(0)
        vbox.Add(self.lst_suggest, 0, wx.EXPAND | wx.ALL, 8)
        self.lst_suggest.Bind(wx.EVT_LISTBOX_DCLICK, self.on_send_suggested)

        row2 = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_suggested = wx.Button(panel, label="Invia domanda &pronta")
        self.btn_suggested.Bind(wx.EVT_BUTTON, self.on_send_suggested)
        row2.Add(self.btn_suggested, 0, wx.ALL, 5)
        self.btn_copy = wx.Button(panel, label="&Copia")
        self.btn_copy.Bind(wx.EVT_BUTTON, self.on_copy)
        row2.Add(self.btn_copy, 0, wx.ALL, 5)
        self.btn_save = wx.Button(panel, label="&Salva…")
        self.btn_save.Bind(wx.EVT_BUTTON, self.on_save)
        row2.Add(self.btn_save, 0, wx.ALL, 5)
        self.btn_print = wx.Button(panel, label="S&tampa…")
        self.btn_print.Bind(wx.EVT_BUTTON, self.on_print)
        row2.Add(self.btn_print, 0, wx.ALL, 5)
        vbox.Add(row2, 0, wx.ALIGN_CENTER)

        row3 = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_new = wx.Button(panel, label="&Nuova conversazione")
        self.btn_new.Bind(wx.EVT_BUTTON, self.on_new)
        row3.Add(self.btn_new, 0, wx.ALL, 5)
        self.btn_hist = wx.Button(panel, label="Cronolo&gia…")
        self.btn_hist.Bind(wx.EVT_BUTTON, self.on_history)
        row3.Add(self.btn_hist, 0, wx.ALL, 5)
        btn_close = wx.Button(panel, label="Chiudi (ESC)")
        btn_close.Bind(wx.EVT_BUTTON, lambda e: self.Close())
        row3.Add(btn_close, 0, wx.ALL, 5)
        vbox.Add(row3, 0, wx.ALIGN_CENTER | wx.BOTTOM, 6)

        panel.SetSizer(vbox)
        self.Centre()
        self.Bind(wx.EVT_CHAR_HOOK, self.on_char_hook)
        self.Bind(wx.EVT_CLOSE, self._on_close_frame)
        self._render()
        n_links = len(getattr(self, "_links", []) or [])
        link_note = ""
        if n_links:
            voci = "fonte" if n_links == 1 else "fonti"
            link_note = (
                f" {n_links} {voci}. "
                "Per aprirne una: Tab fino al pulsante Apri fonte, poi Invio. "
                "Alt+F fa lo stesso, anche se sei sull'elenco."
            )
        heard = (notice + " ") if notice else ""
        if resumed and (session.get("turns") or []):
            opening = (
                heard
                + f"Conversazione precedente caricata, {title_name}. "
                "Puoi continuare o iniziarne una nuova. "
                "Alt+A apre l'elenco dei file, i più recenti in cima. "
                "Frecce per leggere."
                + link_note
            )
        elif (session.get("kind") == "free") and not (session.get("path") or ""):
            opening = (
                "Conversazione con Gemini, senza un file di partenza. "
                "Scrivi la domanda e premi Invio. Shift+Invio va a capo. "
                "Alt+A apre l'elenco dei file, i più recenti in cima. Esc annulla."
            )
        else:
            opening = (
                heard
                + f"Conversazione con Gemini su {title_name}. "
                "Scrivi la domanda e premi Invio. Shift+Invio va a capo. "
                "Alt+A apre l'elenco dei file, i più recenti in cima. Esc annulla."
            )
        if notice:
            self.txt_history.SetFocus()
            try:
                self.txt_history.SetInsertionPoint(0)
                self.txt_history.ShowPosition(0)
            except Exception:
                pass
        elif resumed and (session.get("turns") or []):
            self.txt_history.SetFocus()
        else:
            self.txt_q.SetFocus()
        # Il menu contestuale, chiudendosi, tronca ui.message se parte subito.
        _announce(opening, delay_ms=700)

    def _render(self):
        text = ""
        try:
            text = rtad_chat.transcript(self.session)
        except Exception:
            text = ""
        live = getattr(self, "_live", None)
        if live:
            question, body = live
            if not (self.session.get("turns") or []):
                text = (text or "").replace("(Nessuno scambio ancora.)", "")
            text = (text or "").rstrip() + f"\n\nTu:\n{question}\n\nGemini:\n{body}\n"
        hit = ((self.session or {}).get("hit_notice") or "").strip()
        report_note = ((self.session or {}).get("report_notice") or "").strip()
        lead = "\n\n".join(part for part in (hit, report_note) if part)
        if lead and not (text or "").startswith(hit or report_note):
            text = lead + "\n\n" + (text or "")
        self.txt_history.SetValue(text or "")
        idx = (text or "").rfind("\nGemini:\n")
        if idx < 0:
            idx = 0
        try:
            self.txt_history.SetInsertionPoint(idx)
            self.txt_history.ShowPosition(idx)
        except Exception:
            pass
        self._refresh_links(text or "")
        self._refresh_attach_list()

    def _refresh_links(self, text):
        try:
            self._links = rtad_chat.extract_links(text)
        except Exception:
            self._links = []
        self.lst_links.Clear()
        if not self._links:
            self.lst_links.Append("Ancora nessuna fonte.")
        else:
            for item in self._links:
                self.lst_links.Append(rtad_chat.link_label(item))
        self.lst_links.SetSelection(0)

    def on_open_link(self, event=None):
        if not self._links:
            speak_accessible("Ancora nessuna fonte.")
            return
        idx = self.lst_links.GetSelection()
        if idx == wx.NOT_FOUND or idx >= len(self._links):
            speak_accessible("Nessun link selezionato.")
            return
        item = self._links[idx]
        url = (item.get("url") or "").strip()
        if not url:
            speak_accessible("Questo link non ha un indirizzo.")
            return
        if url.lower().startswith(("http://", "https://")) and rtad_html_page is not None:
            if not hasattr(self, "_page_frames") or self._page_frames is None:
                self._page_frames = []
            rtad_html_page.open_browser(
                speak_accessible, url, keep=self._page_frames
            )
            self.lbl_status.SetLabel(rtad_html_page.MSG_CHAT_PAGE)
            speak_accessible(rtad_html_page.MSG_CHAT_PAGE)
            return
        try:
            webbrowser.open(url)
        except Exception as exc:
            speak_accessible(f"Impossibile aprire il browser: {exc}")
            return
        sentence = f"Apro nel browser: {rtad_chat.link_label(item)}"
        self.lbl_status.SetLabel(sentence)
        speak_accessible(sentence)

    def _set_busy(self, busy):
        self._busy = busy
        for ctrl in (
            self.btn_send,
            self.btn_suggested,
            self.txt_q,
            self.lst_suggest,
            self.lst_links,
            self.btn_open_link,
            self.btn_new,
            self.btn_hist,
            self.btn_attach,
            self.btn_detach,
            self.lst_attach,
            self.chk_web,
        ):
            ctrl.Enable(not busy)
        if busy:
            self.lbl_status.SetLabel("Gemini sta rispondendo. Esc annulla.")
        else:
            self.lbl_status.SetLabel(
                "Domande ed estratti vanno a Google. La cronologia resta sul PC. "
                "Esc chiude. Durante una richiesta, Esc annulla."
            )

    def on_web_toggle(self, event=None):
        enabled = bool(self.chk_web.GetValue())
        _gemini_chat_set_use_web(enabled)
        if enabled:
            speak_accessible("Consultazione web accesa.")
        else:
            speak_accessible("Consultazione web spenta.")

    def _source_attach_row(self) -> str:
        try:
            return rtad_chat.conversation_file_row(self.session)
        except Exception:
            return ""

    def _refresh_attach_list(self):
        if not hasattr(self, "lst_attach"):
            return
        atts = (self.session or {}).get("attachments") or []
        self.lst_attach.Clear()
        shown = 0
        source = self._source_attach_row()
        if source:
            self.lst_attach.Append(source)
            shown += 1
        for att in atts:
            if not isinstance(att, dict):
                continue
            name = att.get("title") or "allegato"
            kind = ""
            try:
                kind = rtad_chat._kind_it(att.get("kind") or "")
            except Exception:
                kind = att.get("kind") or ""
            self.lst_attach.Append(f"{name} ({kind})" if kind else name)
            shown += 1
        if not shown:
            self.lst_attach.Append("Nessun allegato presente.")
        self.lst_attach.SetSelection(0)

    def _show_notice(self, text):
        """Stessa frase a schermo e in voce."""
        text = (text or "").strip()
        if not text:
            return
        try:
            self.lbl_status.SetLabel(text)
            self.lbl_status.Wrap(max(200, self.GetClientSize().width - 24))
        except Exception:
            pass
        speak_accessible(text)

    def _save_chat(self):
        try:
            rtad_chat.save_current(CONFIG_DIR, self.session)
        except Exception as exc:
            logging.warning(f"Chat: salvataggio non riuscito: {exc}")
            return
        note = ""
        try:
            note = rtad_chat.take_notice()
        except Exception:
            note = ""
        if note:
            self._show_notice(note)

    def _remember_chat_q_pos(self):
        try:
            self._saved_q_insert = self.txt_q.GetInsertionPoint()
        except Exception:
            pass

    def _kick_chat_caret(self, pos):
        """Secondo passaggio, come nel lettore: solo il campo, non il riquadro."""
        try:
            if self.IsIconized() or not self.IsShown():
                return
            self.txt_q.SetFocus()
            end = self.txt_q.GetLastPosition()
            pos = max(0, min(int(pos or 0), end))
            self.txt_q.SetInsertionPoint(pos)
            self.txt_q.SetSelection(pos, pos)
            try:
                self.txt_q.ShowPosition(pos)
            except Exception:
                pass
        except Exception:
            pass

    def _focus_chat_field(self):
        """Solo il campo della domanda, poi il punto di inserimento. Mai il riquadro."""
        try:
            if not self.IsShown() or self.IsIconized():
                return False
            pos = max(0, int(getattr(self, "_saved_q_insert", 0) or 0))
            end = self.txt_q.GetLastPosition()
            pos = min(pos, end)
            self.txt_q.SetFocus()
            self.txt_q.SetInsertionPoint(pos)
            self.txt_q.SetSelection(pos, pos)
            wx.CallLater(80, self._kick_chat_caret, pos)
            wx.CallLater(260, self._kick_chat_caret, pos)
            return True
        except Exception:
            return False

    def _restore_chat_focus(self):
        """Alt+Tab con la finestra già visibile: un passaggio sul campo."""
        if getattr(self, "_chat_icon_pending", False):
            return
        if getattr(self, "_chat_restoring_focus", False):
            return
        try:
            if not self.IsShown() or self.IsIconized():
                return
        except Exception:
            return
        self._chat_restoring_focus = True
        self._focus_chat_field()

        def _clear():
            self._chat_restoring_focus = False

        try:
            wx.CallLater(300, _clear)
        except Exception:
            self._chat_restoring_focus = False

    def _restore_chat_from_icon(self, last=False):
        """Dopo l'icona, più tentativi. Se è ancora iconizzata non si segna fatto."""
        if not getattr(self, "_chat_icon_pending", False):
            return
        try:
            ready = bool(self.IsShown()) and not bool(self.IsIconized())
        except Exception:
            ready = False
        if not ready:
            if last:
                self._chat_icon_tries = int(getattr(self, "_chat_icon_tries", 0) or 0) + 1
                if self._chat_icon_tries < 4:
                    wx.CallLater(400, self._restore_chat_from_icon, True)
            return
        self._focus_chat_field()
        if last:
            self._chat_icon_pending = False

    def _chat_focus_is_riquadro(self, win) -> bool:
        """Il riquadro è il pannello o la finestra, non il campo della domanda."""
        if win is None:
            return False
        if win is self:
            return True
        panel = getattr(self, "_chat_panel", None)
        if panel is not None and win is panel:
            return True
        try:
            return isinstance(win, wx.Panel) and win.GetParent() is self
        except Exception:
            return False

    def _place_chat_caret(self, gen=None):
        """Solo txt_q, col punto salvato. Non alza la finestra."""
        if gen is not None and gen != getattr(self, "_chat_focus_gen", None):
            return False
        try:
            if not self.IsShown() or self.IsIconized():
                return False
            pos = max(0, int(getattr(self, "_saved_q_insert", 0) or 0))
            end = self.txt_q.GetLastPosition()
            pos = min(pos, end)
            self.txt_q.SetFocus()
            self.txt_q.SetInsertionPoint(pos)
            self.txt_q.SetSelection(pos, pos)
            try:
                self.txt_q.ShowPosition(pos)
            except Exception:
                pass
            return True
        except Exception:
            return False

    def _stop_chat_riquadro_watch(self, gen=None):
        if gen is not None and gen != getattr(self, "_chat_focus_gen", None):
            return
        self._chat_watch_riquadro = False
        self._chat_icon_pending = False
        self._chat_had_deactivate = False

    def _on_chat_child_focus(self, event):
        win = None
        try:
            win = event.GetWindow()
        except Exception:
            win = None
        self._chat_q_live = win is getattr(self, "txt_q", None)
        if (
            getattr(self, "_chat_watch_riquadro", False)
            and not getattr(self, "_chat_bounced", False)
            and self._chat_focus_is_riquadro(win)
        ):
            self._chat_bounced = True
            gen = getattr(self, "_chat_focus_gen", 0)
            wx.CallAfter(self._place_chat_caret, gen)
        event.Skip()

    def _on_chat_iconize(self, event):
        if event.IsIconized():
            focused = None
            try:
                focused = wx.Window.FindFocus()
            except Exception:
                focused = None
            self._chat_q_at_icon = bool(
                focused is self.txt_q or getattr(self, "_chat_q_live", False)
            )
            self._remember_chat_q_pos()
            self._chat_icon_pending = True
            self._chat_icon_tries = 0
            self._chat_watch_riquadro = False
            self._chat_bounced = False
        else:
            self._chat_icon_pending = True
            self._chat_icon_tries = 0
            if getattr(self, "_chat_q_at_icon", False):
                self._chat_focus_gen = int(getattr(self, "_chat_focus_gen", 0) or 0) + 1
                gen = self._chat_focus_gen
                self._chat_watch_riquadro = True
                self._chat_bounced = False
                wx.CallLater(100, self._place_chat_caret, gen)
                wx.CallLater(400, self._place_chat_caret, gen)
                wx.CallLater(800, self._place_chat_caret, gen)
                wx.CallLater(1100, self._stop_chat_riquadro_watch, gen)
            else:
                wx.CallLater(280, self._restore_chat_from_icon, False)
                wx.CallLater(560, self._restore_chat_from_icon, False)
                wx.CallLater(900, self._restore_chat_from_icon, True)
        event.Skip()

    def _on_chat_activate(self, event):
        if event.GetActive():
            try:
                iconic = bool(self.IsIconized())
            except Exception:
                iconic = False
            if iconic or getattr(self, "_chat_icon_pending", False):
                event.Skip()
                return
            if getattr(self, "_chat_restoring_focus", False):
                event.Skip()
                return
            if getattr(self, "_chat_had_deactivate", False):
                self._chat_had_deactivate = False
                wx.CallLater(100, self._restore_chat_focus)
        else:
            self._chat_had_deactivate = True
            self._remember_chat_q_pos()
            try:
                if wx.Window.FindFocus() is self.txt_q:
                    self._chat_q_live = True
            except Exception:
                pass
        event.Skip()
        if self._busy or rtad_chat is None:
            return
        try:
            kind = rtad_chat.pull_other_copy(CONFIG_DIR, self.session)
        except Exception:
            return
        if kind == "updated":
            self._conflict_said = ""
            self._render()
            self._show_notice(rtad_chat.NOTICE_UPDATED)
            return
        if kind and kind != self._conflict_said:
            self._conflict_said = kind
            self._show_notice(kind)

    def _fill_suggestions(self):
        kind = (self.session or {}).get("kind") or "document"
        atts = (self.session or {}).get("attachments") or []
        if kind == "free" and atts:
            kinds = {a.get("kind") for a in atts if isinstance(a, dict)}
            if kinds == {"image"}:
                kind = "image"
            else:
                kind = "document"
        self.lst_suggest.Clear()
        for q in rtad_chat.suggested_questions(kind):
            self.lst_suggest.Append(q)
        if self.lst_suggest.GetCount():
            self.lst_suggest.SetSelection(0)

    def on_attach(self, event=None):
        if self._busy:
            return
        if rtad_attach_dialog is None:
            speak_accessible("Non riesco ad aprire l'elenco dei file.")
            return
        try:
            already = []
            for att in (self.session.get("attachments") or []):
                if not isinstance(att, dict):
                    continue
                old = (att.get("path") or "").strip()
                if old and os.path.isfile(old):
                    already.append(old)
            result = rtad_attach_dialog.choose_attachment_paths(
                self,
                config_dir=CONFIG_DIR,
                hint_path=(self.session.get("path") or ""),
                speak=lambda text: speak_accessible(text, delay_ms=0),
                session=self.session,
                kept_paths=already,
                kept_title="Allegati",
                kept_empty="Nessun allegato presente.",
                removed_label="Allegato tolto",
            )
        except Exception as exc:
            logging.debug(f"Chat: scelta allegati: {exc}")
            speak_accessible("Non riesco ad aprire l'elenco dei file.")
            return
        if result is None:
            speak_accessible("Nessun file allegato.")
            return
        paths, kept_after = result
        kept_keys = {
            os.path.normcase(os.path.abspath(path))
            for path in (kept_after or [])
        }
        removed = []
        atts = list(self.session.get("attachments") or [])
        for index in range(len(atts) - 1, -1, -1):
            att = atts[index]
            if not isinstance(att, dict):
                continue
            old = (att.get("path") or "").strip()
            if not old:
                continue
            try:
                key = os.path.normcase(os.path.abspath(old))
            except Exception:
                continue
            if key in kept_keys:
                continue
            try:
                name = rtad_chat.remove_attachment(self.session, index)
            except Exception as exc:
                self._show_notice(f"Non posso togliere l'allegato: {exc}")
                return
            if name:
                removed.append(name)
        added = []
        refused = []
        for path in paths:
            try:
                ok, msg = rtad_chat.add_attachment(self.session, path)
            except Exception as exc:
                ok, msg = False, str(exc)
            if ok:
                added.append(msg)
            else:
                refused.append(msg)
        if not added and not refused and not removed:
            speak_accessible("Nessun file allegato.")
            return
        try:
            self._save_chat()
        except Exception as exc:
            logging.debug(f"Chat: allegati non salvati: {exc}")
        title = (self.session.get("title") or "").strip()
        if title:
            self.SetTitle(f"Chiedi a Gemini — {title}")
        self._fill_suggestions()
        self._render()
        n_scelti = len(paths)
        n_ok = len(added)
        if n_ok == n_scelti and n_ok:
            msg = f"Allegati {n_ok}." if n_ok != 1 else f"Allegato: {added[0]}."
        elif n_ok and refused:
            msg = (
                f"Allegati {n_ok} su {n_scelti}. Non entrati: "
                + " ".join(refused)
            )
        elif refused:
            msg = f"Nessuno allegato, su {n_scelti}. " + " ".join(refused)
        else:
            msg = "Nessun file allegato."
        if len(removed) == 1:
            extra = f"Allegato tolto: {removed[0]}."
        elif removed:
            extra = f"Tolti {len(removed)} allegati."
        else:
            extra = ""
        if extra:
            if not (self.session.get("attachments") or []) and not self._source_attach_row():
                extra += " Nessun allegato presente."
            if msg == "Nessun file allegato.":
                msg = extra
            else:
                msg = f"{msg} {extra}"
        self._show_notice(msg)
        self.txt_q.SetFocus()

    def on_detach(self, event=None):
        if self._busy:
            return
        source = self._source_attach_row()
        if not source and not (self.session.get("attachments") or []):
            self._show_notice("Nessun allegato presente.")
            return
        idx = self.lst_attach.GetSelection()
        if idx == wx.NOT_FOUND:
            self._show_notice("Scegli un allegato da togliere.")
            return
        if source and idx == 0:
            self._show_notice(rtad_chat.conversation_file_stays(self.session))
            return
        real = idx - 1 if source else idx
        try:
            name = rtad_chat.remove_attachment(self.session, real)
        except Exception as exc:
            self._show_notice(f"Non posso togliere l'allegato: {exc}")
            return
        if not name:
            self._show_notice("Allegato non trovato.")
            return
        try:
            self._save_chat()
        except Exception:
            pass
        self._fill_suggestions()
        self._render()
        msg = f"Allegato tolto: {name}"
        if not (self.session.get("attachments") or []) and not self._source_attach_row():
            msg += " Nessun allegato presente."
        self._show_notice(msg)

    def on_send_suggested(self, event=None):
        idx = self.lst_suggest.GetSelection()
        if idx == wx.NOT_FOUND:
            speak_accessible("Scegli una domanda pronta.")
            return
        self.on_send(question=self.lst_suggest.GetString(idx))

    def on_send(self, event=None, question=None):
        if self._busy:
            if (self.txt_q.GetValue() or "").strip():
                speak_accessible("Richiesta già in corso. Esc annulla.")
            return
        if question is None:
            question = self.txt_q.GetValue() or ""
        question = question.strip()
        if not question:
            speak_accessible("Scrivi una domanda.")
            self.txt_q.SetFocus()
            return
        key = ""
        try:
            key = load_gemini_api_key()
        except Exception:
            key = ""
        if key and rtad_ocr is not None:
            try:
                rtad_ocr.set_gemini_api_key(key)
            except Exception:
                pass
        self._abort = False
        self._gen += 1
        gen = self._gen
        use_web = bool(self.chk_web.GetValue())
        session = self.session
        self._set_busy(True)
        self.txt_q.SetValue("")
        self._live = (question, "In attesa della risposta…")
        self._render()
        speak_accessible("Gemini sta rispondendo. Esc annulla.")

        def _work():
            try:
                rtad_chat.refresh_context(session)
            except Exception as exc:
                logging.debug(f"Chat: rilettura file non riuscita: {exc}")
            try:
                result = rtad_chat.ask(
                    session,
                    question,
                    use_web=use_web,
                    should_abort=lambda: self._abort,
                )
            except Exception as exc:
                result = {
                    "ok": False,
                    "text": "",
                    "model": "",
                    "error": str(exc),
                    "aborted": False,
                }
            wx.CallAfter(self._on_answer, gen, question, result)

        threading.Thread(target=_work, daemon=True).start()

    def _on_answer(self, gen, question, result):
        if gen != self._gen:
            return
        result = result or {}
        if result.get("aborted") or self._abort:
            if question:
                self._live = (question, "Richiesta annullata.")
            else:
                self._live = None
            self._set_busy(False)
            self.lbl_status.SetLabel("Richiesta annullata.")
            self._render()
            speak_accessible("Richiesta annullata.")
            self.txt_q.SetFocus()
            return
        if not result.get("ok"):
            err = (result.get("error") or "Gemini non ha risposto.").strip()
            self._live = (question, err)
            self._set_busy(False)
            shown = err if len(err) <= 220 else err[:220] + "…"
            self.lbl_status.SetLabel(shown)
            self._render()
            self.txt_history.SetFocus()
            speak_accessible(err)
            self.txt_q.SetValue(question)
            return
        self._live = None
        self._set_busy(False)
        try:
            rtad_chat.append_exchange(
                self.session,
                question,
                result.get("text") or "",
                result.get("model") or "",
            )
            self._save_chat()
        except Exception as exc:
            logging.warning(f"Chat: salvataggio cronologia non riuscito: {exc}")
            speak_accessible(f"Risposta ricevuta, cronologia non salvata: {exc}")
        title = (self.session.get("title") or "").strip()
        if title:
            self.SetTitle(f"Chiedi a Gemini — {title}")
        self._render()
        self.txt_history.SetFocus()
        speak_accessible("Risposta pronta. Usa le frecce per leggere.")

    def on_new(self, event=None):
        if self._busy:
            return
        if self.session.get("turns"):
            ask = wx.MessageDialog(
                self,
                "Archivio questa conversazione e ne apro una vuota?",
                "Nuova conversazione",
                wx.YES_NO | wx.ICON_INFORMATION,
            )
            try:
                if ask.ShowModal() != wx.ID_YES:
                    speak_accessible("Nuova conversazione annullata.")
                    return
            finally:
                ask.Destroy()
            try:
                rtad_chat.archive_current(CONFIG_DIR, self.session)
            except Exception as exc:
                speak_accessible(f"Archivio non riuscito: {exc}")
                return
        self._live = None
        for att in list(self.session.get("attachments") or []):
            try:
                rtad_chat._discard_media_cache(att)
            except Exception:
                pass
        self.session["attachments"] = []
        if (self.session.get("kind") == "free") and not (self.session.get("path") or ""):
            self.session["title"] = "Conversazione"
            self.SetTitle("Chiedi a Gemini — Conversazione")
        try:
            self._save_chat()
        except Exception as exc:
            logging.debug(f"Chat: nuova conversazione non salvata: {exc}")
        self._fill_suggestions()
        self._render()
        self.txt_q.SetFocus()
        speak_accessible("Nuova conversazione. Scrivi la domanda.")

    def on_history(self, event=None):
        if self._busy:
            return
        try:
            rows = rtad_chat.list_saved(
                CONFIG_DIR, self.session.get("path") or "", self.session
            )
        except Exception as exc:
            speak_accessible(f"Cronologia non disponibile: {exc}")
            return
        rows = [r for r in rows if r]
        if not rows:
            speak_accessible("Nessuna conversazione salvata per questo file.")
            return
        _present_gemini_history(
            self,
            rows,
            "Conversazioni di questo file",
            self._open_saved_history_row,
            self._delete_saved_row,
        )

    def _open_saved_history_row(self, row):
        if row.get("current"):
            speak_accessible("Questa è già la conversazione aperta.")
            self.txt_history.SetFocus()
            return
        try:
            if self.session.get("turns"):
                rtad_chat.archive_current(CONFIG_DIR, self.session)
            loaded = rtad_chat.load_saved(
                row.get("path") or "",
                struct=self.struct,
                displayed=self.displayed,
                prior_report=self.prior_report,
            )
        except Exception as exc:
            speak_accessible(f"Apertura non riuscita: {exc}")
            return
        if not loaded:
            speak_accessible("Conversazione non leggibile.")
            return
        self.session = loaded
        try:
            self._save_chat()
        except Exception as exc:
            logging.warning(f"Chat: non posso rendere corrente l'archivio: {exc}")
        self._render()
        self.txt_history.SetFocus()
        speak_accessible("Conversazione aperta. Frecce per leggere.")

    def _delete_saved_row(self, row):
        path_json = row.get("path") or ""
        try:
            if row.get("current"):
                self.session["turns"] = []
                rtad_chat.delete_saved(path_json)
            else:
                rtad_chat.delete_saved(path_json)
        except Exception as exc:
            speak_accessible(f"Eliminazione non riuscita: {exc}")
            return False
        self._render()
        speak_accessible("Conversazione eliminata.")
        return True

    def on_copy(self, event=None):
        text = ""
        try:
            text = rtad_chat.transcript(self.session)
        except Exception:
            text = self.txt_history.GetValue() or ""
        if not text.strip():
            speak_accessible("Niente da copiare.")
            return
        if wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(text))
            wx.TheClipboard.Close()
            speak_accessible("Conversazione copiata negli appunti.")
        else:
            speak_accessible("Impossibile aprire gli appunti.")

    def on_save(self, event=None):
        text = ""
        try:
            text = rtad_chat.transcript(self.session)
        except Exception:
            text = ""
        if not text.strip():
            speak_accessible("Niente da salvare.")
            return
        title = (self.session.get("title") or "").strip()
        custom = bool(self.session.get("title_custom"))
        saved = (self.session.get("saved_as") or "").strip()
        if custom and title:
            stem = _safe_filename_stem(title, fallback="conversazione", max_len=240)
            folder = os.path.dirname(saved) if saved else ""
            if not folder:
                folder = os.path.dirname(self.session.get("path") or "")
        elif saved:
            stem = os.path.splitext(os.path.basename(saved))[0]
            if stem.lower().endswith(".rtad"):
                stem = stem[:-5]
            stem = _safe_filename_stem(stem, fallback="conversazione", max_len=240)
            folder = os.path.dirname(saved)
        else:
            ref = self.session.get("path") or ""
            title = (self.session.get("title") or "").strip()
            if title and not os.path.splitext(title)[0].lower().startswith("rtad_media_"):
                stem = _safe_filename_stem(title, fallback="conversazione")
            else:
                stem = report_save_stem_for_path(ref) or "conversazione"
            folder = os.path.dirname(ref) if ref else ""
        if folder and os.path.isdir(folder) and not _looks_like_temp_dir(folder):
            default_dir = folder
        else:
            default_dir = load_last_save_dir("chat") or os.path.expanduser("~")
        default_file = f"{stem}.chat.txt"
        try:
            default_file = rtad_chat.free_save_name(default_dir, default_file)
        except Exception:
            pass
        dlg = wx.FileDialog(
            self,
            "Salva conversazione",
            defaultDir=default_dir,
            defaultFile=default_file,
            wildcard="Testo (*.txt)|*.txt|Tutti i file (*.*)|*.*",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        )
        try:
            if dlg.ShowModal() != wx.ID_OK:
                return
            dest = dlg.GetPath()
        finally:
            dlg.Destroy()
        try:
            with open(dest, "w", encoding="utf-8") as handle:
                handle.write(text)
            save_last_save_dir("chat", dest)
            speak_accessible(f"Conversazione salvata: {os.path.basename(dest)}")
        except Exception as exc:
            speak_accessible(f"Salvataggio non riuscito: {exc}")

    def on_print(self, event=None):
        text = ""
        try:
            text = rtad_chat.transcript(self.session)
        except Exception:
            text = ""
        if not text.strip():
            speak_accessible("Niente da stampare.")
            return
        temp_print_path = os.path.join(CONFIG_DIR, "stampa_chat_gemini.txt")
        try:
            with open(temp_print_path, "w", encoding="utf-8") as handle:
                handle.write(
                    "Data stampa: "
                    f"{datetime.datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n\n"
                )
                handle.write(text)
            notepad_path = os.path.join(
                os.environ.get("WINDIR", "C:\\Windows"), "System32", "notepad.exe"
            )
            if not os.path.exists(notepad_path):
                notepad_path = "notepad.exe"
            subprocess.Popen([notepad_path, "/p", temp_print_path])
            speak_accessible(
                "Conversazione inviata alla stampante predefinita. "
                "Puoi scegliere «Microsoft Print to PDF» se serve un PDF."
            )
        except Exception as exc:
            logging.error(f"Stampa conversazione fallita: {exc}")
            speak_accessible(
                "Impossibile stampare. Assicurati di avere una stampante configurata."
            )

    def _on_close_frame(self, event):
        self._abort = True
        self._gen += 1
        event.Skip()

    def on_char_hook(self, event):
        key = event.GetKeyCode()
        if key == wx.WXK_ESCAPE:
            if self._busy:
                self._abort = True
                self._gen += 1
                question = self._live[0] if self._live else ""
                self._live = (question, "Richiesta annullata.") if question else None
                self._set_busy(False)
                self.lbl_status.SetLabel("Richiesta annullata.")
                self._render()
                speak_accessible("Richiesta annullata.")
                self.txt_q.SetFocus()
                return
            self.Close()
            return
        if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            focused = self.FindFocus()
            if focused is self.txt_q and not event.AltDown() and not event.ControlDown():
                if event.ShiftDown():
                    self.txt_q.WriteText("\n")
                    return
                self.on_send()
                return
        event.Skip()


class ImageInfoFrame(wx.Frame):
    """Finestra descrizione / etichette / scheda tecnica immagine (1.6.3).

    parent=None di proposito: resta aperta e consultabile anche se si
    iconizza/cambia finestra; si chiude solo con Chiudi o ESC.

    source_path: file originale per stem/cartella «Salva testo» (es. PDF
    da cui è stata estratta l'immagine temp in image_path).
    """

    def __init__(
        self,
        parent,
        title,
        body_text,
        image_path="",
        *,
        source_path="",
        action_label="",
        action_cb=None,
        after_close_cb=None,
        on_media_kept=None,
        media_tools_parent=None,
        image_url="",
        page_url="",
        post_text="",
        image_index=0,
        image_count=0,
        offer_keep=False,
        save_stem="",
        save_dir="",
    ):
        # Ignora parent: top-level indipendente (non si chiude col dialogo padre)
        super(ImageInfoFrame, self).__init__(
            None,
            title=title,
            size=(720, 520),
            style=wx.DEFAULT_FRAME_STYLE,
        )
        self.image_path = image_path or ""
        self.source_path = source_path or ""
        self._offer_keep = bool(offer_keep)
        self._save_stem = (save_stem or "").strip()
        self._save_dir = (save_dir or "").strip()
        self.image_url = (image_url or "").strip()
        self.page_url = (page_url or "").strip()
        self.post_text = (post_text or "").strip()
        self.image_index = int(image_index or 0)
        self.image_count = int(image_count or 0)
        self.body_text = wrap_report_text(body_text or "")
        self._action_cb = action_cb
        self._after_close_cb = after_close_cb
        self._after_close_done = False
        self._on_media_kept = on_media_kept
        self._media_tools_parent = media_tools_parent
        self._kept_dest = ""

        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        label_path = self._save_ref_path() or self.image_path
        shown = os.path.basename(label_path) if label_path else "Immagine"
        notice = ""
        if rtad_ocr is not None:
            try:
                notice = rtad_ocr.image_name_notice(
                    self.post_text, self.page_url, self.image_url
                )
            except Exception:
                notice = ""
        if notice:
            shown = notice
        lbl = wx.StaticText(panel, label=shown)
        vbox.Add(lbl, 0, wx.ALL, 8)

        self.txt_display = wx.TextCtrl(
            panel,
            value=self.body_text,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
        )
        vbox.Add(self.txt_display, 1, wx.EXPAND | wx.ALL, 8)

        self.lbl_translate = wx.StaticText(panel, label="")
        try:
            self.lbl_translate.SetName("Stato traduzione")
        except Exception:
            pass
        vbox.Add(self.lbl_translate, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
        self._install_keep_file(panel, vbox)
        self._saved_text_path = ""
        self.lbl_report_edit = wx.StaticText(panel, label=self._report_edit_hint())
        self.lbl_report_edit.SetName("Resoconto")
        self.lbl_report_edit.Wrap(720)
        vbox.Add(self.lbl_report_edit, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)

        hbox = wx.BoxSizer(wx.HORIZONTAL)
        if self._keep_file_kind() == "image":
            keep_label, _hint, _keep_name, _companion = self._keep_names()
            btn_keep = wx.Button(panel, label=keep_label)
            try:
                btn_keep.SetName("Salva immagine")
            except Exception:
                pass
            btn_keep.Bind(wx.EVT_BUTTON, self.on_keep_file)
            hbox.Add(btn_keep, 0, wx.ALL, 5)
        btn_copy = wx.Button(panel, label="&Copia testo")
        btn_copy.Bind(wx.EVT_BUTTON, self.on_copy)
        hbox.Add(btn_copy, 0, wx.ALL, 5)
        btn_save = wx.Button(panel, label="&Salva testo…")
        btn_save.Bind(wx.EVT_BUTTON, self.on_save_text)
        hbox.Add(btn_save, 0, wx.ALL, 5)
        btn_print = wx.Button(panel, label="S&tampa testo…")
        btn_print.Bind(wx.EVT_BUTTON, self.on_print_text)
        hbox.Add(btn_print, 0, wx.ALL, 5)
        self.btn_translate = None
        if rtad_translate is not None:
            self.btn_translate = wx.Button(panel, label="Trad&uci…")
            self.btn_translate.Bind(wx.EVT_BUTTON, self.on_translate)
            hbox.Add(self.btn_translate, 0, wx.ALL, 5)
        file_ext = os.path.splitext(self.image_path or "")[1].lower()
        if rtad_ripresa is not None and rtad_ripresa.file_kind(self.image_path) in (
            "image",
            "video",
        ):
            hand_label = (
                "Com'è questa &foto…"
                if rtad_ripresa.file_kind(self.image_path) == "image"
                else "Com'è questo &video…"
            )
            btn_hand = wx.Button(panel, label=hand_label)
            btn_hand.Bind(wx.EVT_BUTTON, self.on_ripresa_file)
            hbox.Add(btn_hand, 0, wx.ALL, 5)
        if rtad_chat is not None and file_ext in IMG_EXTS + MEDIA_EXTS:
            btn_chat = wx.Button(panel, label="Chiedi a &Gemini…")
            btn_chat.Bind(wx.EVT_BUTTON, self.on_ask_gemini)
            hbox.Add(btn_chat, 0, wx.ALL, 5)
        if self._keep_file_kind() == "media" and self._media_tools_parent is not None:
            if rtad_clip is not None:
                btn_clip = wx.Button(panel, label="Taglia e &unisci…")
                btn_clip.Bind(wx.EVT_BUTTON, self.on_media_clip)
                hbox.Add(btn_clip, 0, wx.ALL, 5)
            if rtad_convert is not None:
                btn_conv = wx.Button(panel, label="Con&verti…")
                btn_conv.Bind(wx.EVT_BUTTON, self.on_media_convert)
                hbox.Add(btn_conv, 0, wx.ALL, 5)
        if action_label and callable(action_cb):
            btn_action = wx.Button(panel, label=action_label)
            btn_action.Bind(wx.EVT_BUTTON, self._on_action)
            hbox.Add(btn_action, 0, wx.ALL, 5)
        btn_edit = wx.Button(panel, label="Modifica testo")
        btn_edit.Bind(wx.EVT_BUTTON, self.on_edit_report_text)
        hbox.Add(btn_edit, 0, wx.ALL, 5)
        btn_gloss = wx.Button(panel, label="Glossario")
        btn_gloss.Bind(wx.EVT_BUTTON, self.on_open_glossary)
        hbox.Add(btn_gloss, 0, wx.ALL, 5)
        btn_close = wx.Button(panel, label="Chiudi (ESC)")
        btn_close.Bind(wx.EVT_BUTTON, lambda e: self.Close())
        hbox.Add(btn_close, 0, wx.ALL, 5)
        vbox.Add(hbox, 0, wx.ALIGN_CENTER | wx.ALL, 5)

        panel.SetSizer(vbox)
        self.Centre()
        self.txt_display.SetFocus()
        self.Bind(wx.EVT_CHAR_HOOK, self.on_char_hook)
        self.Bind(wx.EVT_CLOSE, self._on_close_frame)
        _trad = " Alt+U: traduci." if rtad_translate is not None else ""
        _name = f" {notice}" if notice else ""
        _keep = ""
        if self._keep_file_kind() == "image":
            _keep = (
                " Salva immagine è il primo pulsante. "
                "Invio, con Salva immagine attivo, e un clic salvano la copia."
            )
        rtad_speak(
            f"{title}. Usa le frecce per leggere.{_trad}{_name}{_keep} "
            + self._report_edit_hint()
        )

    def _media_work_path(self):
        """File da lavorare: la copia salvata, se c'è, altrimenti il temp."""
        kept = getattr(self, "_kept_dest", "") or ""
        if kept and os.path.isfile(kept):
            return kept
        return self.image_path or ""

    def on_ripresa_file(self, event=None):
        path = getattr(self, "_kept_dest", "") or self.image_path or ""
        if not path or not os.path.isfile(path):
            speak_accessible("Il file non c'è più.")
            return
        if rtad_ripresa is None:
            speak_accessible("Modulo fotocamera non disponibile.")
            return
        try:
            rtad_ripresa.open_file_report(self, speak_accessible, path)
        except Exception as exc:
            logging.exception("ImageInfoFrame.on_ripresa_file")
            speak_accessible(f"Errore nel giudizio: {exc}")

    def on_media_clip(self, event=None):
        parent = self._media_tools_parent
        path = self._media_work_path()
        if parent is None or not path or not os.path.isfile(path):
            rtad_speak("Il file non c'è più.")
            return
        if getattr(self, "_kept_dest", "") and path == self._kept_dest:
            rtad_speak("Apro Taglia e unisci sul file salvato.")
        parent.on_clip_dialog(path=path)

    def on_media_convert(self, event=None):
        parent = self._media_tools_parent
        path = self._media_work_path()
        if parent is None or not path or not os.path.isfile(path):
            rtad_speak("Il file non c'è più.")
            return
        if getattr(self, "_kept_dest", "") and path == self._kept_dest:
            rtad_speak("Apro Converti sul file salvato.")
        parent.on_convert_dialog(path=path)

    def _save_ref_path(self):
        """Percorso per stem/cartella: PDF/originale se valido, altrimenti image_path."""
        src = (self.source_path or "").strip()
        if src and (os.path.isfile(src) or os.path.isdir(src)):
            return src
        return (self.image_path or "").strip()

    def _keep_file_kind(self):
        path = self.image_path or ""
        base = os.path.basename(path).lower()
        if getattr(self, "_offer_keep", False) and path:
            return "image"
        if not path or not os.path.isfile(path):
            return ""
        if base.startswith("rtad_media_"):
            return "media"
        if base.startswith(("rtad_web_", "rtad_cap_", "rtad_clip_", "rtad_fig_")):
            return "image"
        return ""

    def _keep_save_kind(self):
        """video, audio o image. Ognuno ricorda la propria cartella."""
        file_kind = self._keep_file_kind()
        if file_kind == "image":
            return "image"
        if file_kind != "media":
            return ""
        path = self.image_path or ""
        ext = os.path.splitext(path)[1].lower()
        audio_exts = {
            ".mp3", ".m4a", ".m4b", ".aac", ".flac", ".ogg", ".opus",
            ".wav", ".wma", ".aif", ".aiff", ".mka",
        }
        is_audio = ext in audio_exts
        if rtad_media is not None:
            try:
                is_audio = rtad_media.media_kind(path) == "audio"
            except Exception:
                pass
        return "audio" if is_audio else "video"

    def _document_figure_dir(self):
        """Cartella del PDF o del libro, per la figura estratta."""
        folder = (getattr(self, "_save_dir", "") or "").strip()
        if folder and os.path.isdir(folder):
            return folder
        path = self.image_path or ""
        if not os.path.basename(path).lower().startswith("rtad_fig_"):
            return ""
        if rtad_media is None:
            return ""
        try:
            meta = rtad_media.read_media_source_meta(path)
        except Exception:
            return ""
        src = str(meta.get("pdf") or meta.get("epub") or "").strip()
        folder = os.path.dirname(os.path.abspath(src)) if src else ""
        if folder and os.path.isdir(folder):
            return folder
        return ""

    def _keep_default_dir(self):
        beside = self._document_figure_dir()
        if beside:
            return beside
        remembered = load_last_save_dir(self._keep_save_kind())
        if remembered:
            return remembered
        home = os.path.expanduser("~")
        desk = os.path.join(home, "Desktop")
        if os.path.isdir(desk):
            return desk
        return home

    def _keep_names(self):
        path = self.image_path or ""
        kind = self._keep_file_kind()
        ext = os.path.splitext(path)[1].lower()
        if not ext:
            ext = ".png" if kind == "image" else ".mp4"
        audio_exts = {".mp3", ".m4a", ".m4b", ".aac", ".flac", ".ogg", ".opus", ".wav", ".wma", ".aif", ".aiff", ".mka"}
        title = ""
        companion = ""
        is_audio = ext in audio_exts
        if kind == "media" and rtad_media is not None:
            try:
                meta = rtad_media.read_media_source_meta(path)
                title = (meta.get("title") or "").strip()
            except Exception:
                title = ""
            try:
                is_audio = rtad_media.media_kind(path) == "audio"
            except Exception:
                pass
            try:
                companion = rtad_media.media_companion_audio_path(path) or ""
            except Exception:
                companion = ""
        if kind == "image":
            label = "Salva &immagine…"
            hint = "Invio, con Salva immagine attivo, e un clic salvano la copia."
            stem = "immagine"
            if rtad_ocr is not None:
                try:
                    stem = rtad_ocr.suggest_image_save_stem(
                        getattr(self, "page_url", ""),
                        getattr(self, "image_url", ""),
                        getattr(self, "post_text", ""),
                        image_index=getattr(self, "image_index", 0) or 0,
                        image_count=getattr(self, "image_count", 0) or 0,
                    ) or stem
                except Exception:
                    pass
            if os.path.basename(path).lower().startswith("rtad_fig_") and rtad_media is not None:
                try:
                    meta = rtad_media.read_media_source_meta(path)
                    titled = str(meta.get("title") or meta.get("save_stem") or "").strip()
                    if titled:
                        stem = titled
                except Exception:
                    pass
            forced = (getattr(self, "_save_stem", "") or "").strip()
            if forced:
                stem = forced
            if ext in (".webp", ".bmp", ".png"):
                ext = ".jpg"
        elif is_audio:
            label = "Salva &audio…"
            hint = "Invio, con Salva audio attivo, e un clic salvano la copia."
            stem = "audio"
        else:
            label = "Salva &video…"
            if companion:
                hint = (
                    "Invio, con Salva video attivo, e un clic salvano il video "
                    "e la traccia audio accanto."
                )
            else:
                hint = "Invio, con Salva video attivo, e un clic salvano la copia."
            stem = "video"
        if not title:
            title = stem
        title = re.sub(r'[<>:"/\\|?*\r\n]+', " ", title).strip() or stem
        title = _safe_filename_stem(title, fallback=stem, max_len=240)
        if not title.lower().endswith(ext):
            title += ext
        hint = (
            hint
            + " Se quel nome c'è già, la finestra propone nome (1). "
            "Si può ancora scrivere il nome di prima e sostituirlo."
        )
        return label, hint, title, companion

    def _install_keep_file(self, panel, vbox):
        self.lbl_keep_hint = None
        self.lbl_keep_result = wx.StaticText(panel, label="")
        try:
            self.lbl_keep_result.SetName("Esito salvataggio")
        except Exception:
            pass
        if not self._keep_file_kind():
            vbox.Add(self.lbl_keep_result, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
            return
        _label, hint, _name, _companion = self._keep_names()
        self.lbl_keep_hint = wx.StaticText(panel, label=hint)
        try:
            self.lbl_keep_hint.SetName("Come salvare il file")
        except Exception:
            pass
        vbox.Add(self.lbl_keep_hint, 0, wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, 8)
        vbox.Add(self.lbl_keep_result, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
        if self._keep_file_kind() == "image":
            return
        btn = wx.Button(panel, label=_label)
        btn.Bind(wx.EVT_BUTTON, self.on_keep_file)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(btn, 0, wx.ALL, 5)
        vbox.Add(row, 0, wx.ALIGN_CENTER)

    def _say_keep(self, sentence):
        try:
            self.lbl_keep_result.SetLabel(sentence)
            self.lbl_keep_result.Wrap(680)
        except Exception:
            pass
        speak_accessible(sentence)

    def _keep_save_wildcard(self, ext):
        """Il tipo del file, come gli altri salvataggi. Tutti i file resta la seconda voce."""
        ext = (ext or "").lower()
        labels = {
            ".mp4": "Video MP4",
            ".mkv": "Video MKV",
            ".webm": "Video WebM",
            ".mov": "Video MOV",
            ".m4v": "Video M4V",
            ".mp3": "Audio MP3",
            ".m4a": "Audio M4A",
            ".aac": "Audio AAC",
            ".flac": "Audio FLAC",
            ".ogg": "Audio OGG",
            ".opus": "Audio Opus",
            ".wav": "Audio WAV",
            ".wma": "Audio WMA",
            ".m4b": "Audio M4B",
            ".aif": "Audio AIFF",
            ".aiff": "Audio AIFF",
            ".mka": "Audio MKA",
            ".flv": "Video FLV",
            ".mts": "Video MTS",
            ".m2ts": "Video M2TS",
            ".png": "Immagine PNG",
            ".jpg": "Immagine JPEG",
            ".jpeg": "Immagine JPEG",
            ".gif": "Immagine GIF",
            ".webp": "Immagine WebP",
            ".bmp": "Immagine BMP",
            ".tif": "Immagine TIFF",
            ".tiff": "Immagine TIFF",
        }
        if ext in (".jpg", ".jpeg"):
            return "Immagine JPEG (*.jpg;*.jpeg)|*.jpg;*.jpeg|Tutti i file (*.*)|*.*"
        if ext in (".tif", ".tiff"):
            return "Immagine TIFF (*.tif;*.tiff)|*.tif;*.tiff|Tutti i file (*.*)|*.*"
        label = labels.get(ext)
        if not label or not ext:
            return "Tutti i file (*.*)|*.*"
        pat = "*" + ext
        return f"{label} ({pat})|{pat}|Tutti i file (*.*)|*.*"

    def on_keep_file(self, event=None):
        path = self.image_path or ""
        kind = self._keep_file_kind()
        if not kind or not os.path.isfile(path):
            self._say_keep("Il file temporaneo non c'è più.")
            return
        label, _hint, name, companion = self._keep_names()
        folder = self._keep_default_dir()
        if rtad_chat is not None:
            try:
                name = rtad_chat.free_save_name(folder, name)
            except Exception:
                pass
        ext = os.path.splitext(name)[1].lower()
        dlg = wx.FileDialog(
            self,
            label.replace("&", "").replace("…", ""),
            defaultDir=folder,
            defaultFile=name,
            wildcard=self._keep_save_wildcard(ext),
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        )
        try:
            if dlg.ShowModal() != wx.ID_OK:
                self._say_keep("Salvataggio annullato.")
                return
            dest = _file_dialog_chosen_path(dlg)
        finally:
            dlg.Destroy()
        if ext and not os.path.splitext(dest)[1]:
            dest += ext
        src_ext = os.path.splitext(path)[1].lower()
        dest_ext = os.path.splitext(dest)[1].lower()
        jpeg_failed = False
        try:
            wrote_jpeg = False
            if (
                kind == "image"
                and src_ext in (".webp", ".bmp", ".png")
                and dest_ext in (".jpg", ".jpeg")
                and rtad_ocr is not None
            ):
                wrote_jpeg = bool(rtad_ocr.save_image_as_jpeg(path, dest))
            if not wrote_jpeg:
                if (
                    kind == "image"
                    and src_ext in (".webp", ".bmp", ".png")
                    and dest_ext in (".jpg", ".jpeg")
                ):
                    dest = os.path.splitext(dest)[0] + (src_ext or ".webp")
                    jpeg_failed = True
                shutil.copy2(path, dest)
        except Exception as exc:
            logging.warning(f"Salvataggio copia: {exc}")
            self._say_keep("Impossibile salvare il file.")
            return
        if not self._document_figure_dir():
            save_last_save_dir(self._keep_save_kind(), dest)
        self._kept_dest = dest
        if kind == "image":
            self._kept_image_dest = dest
        audio_dest = ""
        if companion and os.path.isfile(companion):
            base, _ext = os.path.splitext(dest)
            aext = os.path.splitext(companion)[1] or ".m4a"
            audio_dest = base + "_audio" + aext
            try:
                shutil.copy2(companion, audio_dest)
            except Exception as exc:
                logging.warning(f"Salvataggio traccia audio: {exc}")
                self._say_keep(
                    f"Video salvato in {dest}. La traccia audio non è stata salvata."
                )
                if kind == "media" and callable(self._on_media_kept):
                    try:
                        self._on_media_kept(path, dest)
                    except Exception:
                        pass
                return
        if kind == "media" and callable(self._on_media_kept):
            try:
                self._on_media_kept(path, dest)
            except Exception:
                pass
        if audio_dest:
            self._say_keep(f"Video salvato in {dest}. Audio salvato in {audio_dest}.")
            return
        if kind == "image":
            if jpeg_failed:
                self._say_keep(
                    f"Immagine salvata in {dest}. Il JPEG non è riuscito, resta il file originale."
                )
            else:
                self._say_keep(f"Immagine salvata in {dest}.")
            return
        if "audio" in label.lower():
            self._say_keep(f"Audio salvato in {dest}.")
            return
        self._say_keep(f"Video salvato in {dest}.")

    def _on_action(self, event=None):
        self._after_close_cb = None
        self._after_close_done = True
        cb = self._action_cb
        if callable(cb):
            try:
                cb()
            except Exception:
                pass

    def _run_after_close(self):
        if self._after_close_done:
            return
        self._after_close_done = True
        cb = self._after_close_cb
        self._after_close_cb = None
        if callable(cb):
            try:
                cb()
            except Exception:
                pass

    def _on_close_frame(self, event):
        if callable(self._after_close_cb):
            wx.CallLater(150, self._run_after_close)
        event.Skip()

    def on_translate(self, event=None):
        start_frame_translation(self, rtad_speak)

    def on_ask_gemini(self, event=None):
        body = self.txt_display.GetValue() or self.body_text
        kept = getattr(self, "_kept_dest", "") or ""
        if not kept:
            kept = getattr(self, "_kept_image_dest", "") or ""
        saved_as = kept if kept and os.path.isdir(os.path.dirname(kept)) else ""
        ext = os.path.splitext(self.image_path or "")[1].lower()
        if ext in IMG_EXTS:
            open_gemini_chat(
                "image",
                self.image_path,
                prior_report=body,
                source_path=self.source_path,
                parent=self,
                saved_as=saved_as,
            )
            return
        open_gemini_chat(
            "document",
            self.image_path,
            struct={
                "body": body,
                "plain": body,
                "outline": [],
                "message": "Report audio/video già prodotto in RTAD.",
            },
            displayed=body,
            parent=self,
            saved_as=saved_as,
        )

    def on_copy(self, event=None):
        text = self.txt_display.GetValue()
        if wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(text))
            wx.TheClipboard.Close()
            rtad_speak("Testo copiato negli appunti.")
        else:
            rtad_speak("Impossibile aprire gli appunti.")

    def _image_text_save_target(self):
        """Cartella e nome del testo, uguali al file appena salvato.

        Vale per immagine, audio e video. Anche una modifica di alcuni
        caratteri del nome: il testo prende quel nome, non quello della pagina.
        """
        kind = self._keep_file_kind()
        if kind not in ("image", "media"):
            return "", ""
        kept = getattr(self, "_kept_dest", "") or ""
        if not kept and kind == "image":
            kept = getattr(self, "_kept_image_dest", "") or ""
        if kept and os.path.isdir(os.path.dirname(kept)):
            folder = os.path.dirname(kept)
            stem = os.path.splitext(os.path.basename(kept))[0]
        else:
            folder = self._keep_default_dir()
            _label, _hint, name, _companion = self._keep_names()
            stem = os.path.splitext(name)[0]
        fallback = "immagine" if kind == "image" else "media"
        stem = _safe_filename_stem(stem, fallback=fallback, max_len=240)
        return folder, stem

    def _report_edit_hint(self):
        return (
            "Invio sul pulsante Modifica testo, o un clic, apre il testo nell'editor. "
            "Qui non si scrive. "
            "Invio sul pulsante Glossario, o un clic, apre il glossario, lo stesso di Strumenti. "
            "Una correzione nel glossario vale per le prossime trascrizioni. "
            "Una nota solo in questo testo resta nel file, quando salvi nell'editor. "
            "Questo resoconto resta com'è finché non lo riapri."
        )

    def _show_report_edit(self, phrase):
        try:
            self.lbl_report_edit.SetLabel(phrase)
            self.lbl_report_edit.Wrap(720)
        except Exception:
            pass
        speak_accessible(phrase)

    def _editable_report_path(self):
        saved = getattr(self, "_saved_text_path", "") or ""
        if saved and os.path.isfile(saved):
            return os.path.normpath(saved)
        candidates = []
        for attr in ("_kept_dest", "_kept_image_dest", "image_path", "source_path"):
            val = getattr(self, attr, "") or ""
            if val:
                candidates.append(val)
        for cand in candidates:
            low = str(cand).lower()
            if low.endswith(".rtad.txt") or low.endswith(".chat.txt"):
                if os.path.isfile(cand):
                    return os.path.normpath(cand)
            if rtad_media is None:
                continue
            try:
                side = rtad_media.resolve_media_sidecar_path(cand) or ""
            except Exception:
                side = ""
            if side and os.path.isfile(side):
                return os.path.normpath(side)
        folder, stem = self._image_text_save_target()
        if folder and stem:
            guess = os.path.join(folder, stem + ".rtad.txt")
            if os.path.isfile(guess):
                return os.path.normpath(guess)
        return ""

    def on_edit_report_text(self, event=None):
        path = self._editable_report_path()
        if rtad_textedit is None or not path:
            self._show_report_edit(
                "Prima salva il testo, con Invio su Salva testo, o un clic. "
                "Poi Modifica testo apre quel file. Questo resoconto resta com'è."
            )
            return
        phrase = rtad_textedit.MSG_EDIT_REPORT
        self._show_report_edit(phrase)
        target = os.path.normpath(path)
        existed = False
        for frame in list(rtad_textedit._frames):
            try:
                if frame and getattr(frame, "path", "") == target:
                    existed = True
                    break
            except Exception:
                continue
        frame = rtad_textedit.open_editor(self, speak_accessible, path)
        if existed and frame is not None:
            frame._say(phrase)

    def on_open_glossary(self, event=None):
        phrase = ""
        for win in wx.GetTopLevelWindows():
            fn = getattr(win, "on_transcript_glossary", None)
            if not callable(fn) or win is self:
                continue
            phrase = fn(parent=self) or ""
            break
        else:
            self._show_report_edit(
                "Glossario non disponibile. "
                "Resta in Strumenti, voce Glossario trascrizioni."
            )
            return
        phrase = (phrase or "").strip()
        if not phrase:
            return
        try:
            self.lbl_report_edit.SetLabel(phrase)
            self.lbl_report_edit.Wrap(720)
        except Exception:
            pass

    def on_save_text(self, event=None):
        text = self.txt_display.GetValue() or ""
        if not text.strip():
            rtad_speak("Niente da salvare.")
            return
        image_dir, image_stem = self._image_text_save_target()
        if image_dir and image_stem:
            default_file = f"{image_stem}.rtad.txt"
            try:
                default_file = rtad_chat.free_save_name(image_dir, default_file)
            except Exception:
                pass
            dlg = wx.FileDialog(
                self,
                "Salva testo report",
                defaultDir=image_dir,
                defaultFile=default_file,
                wildcard="Testo (*.txt)|*.txt|Tutti i file (*.*)|*.*",
                style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
            )
            try:
                if dlg.ShowModal() != wx.ID_OK:
                    return
                path = _file_dialog_chosen_path(dlg)
            finally:
                dlg.Destroy()
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                self._saved_text_path = path
                self._say_keep(f"Testo salvato in {path}.")
            except Exception as e:
                rtad_speak(f"Salvataggio non riuscito: {e}")
            return
        ref = self._save_ref_path()
        stem = report_save_stem_for_path(ref)
        # Locale: cartella del file. Figura EPUB: accanto al libro.
        # Temp senza libro: ultima cartella scelta.
        default_dir = (
            report_save_dir_for_path(ref)
            or load_last_save_dir("report")
            or os.path.expanduser("~")
        )
        default_file = f"{stem}.rtad.txt"
        try:
            default_file = rtad_chat.free_save_name(default_dir, default_file)
        except Exception:
            pass
        dlg = wx.FileDialog(
            self,
            "Salva testo report",
            defaultDir=default_dir,
            defaultFile=default_file,
            wildcard="Testo (*.txt)|*.txt|Tutti i file (*.*)|*.*",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        )
        try:
            if dlg.ShowModal() != wx.ID_OK:
                return
            path = _file_dialog_chosen_path(dlg)
        finally:
            dlg.Destroy()
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            save_last_media_report_dir(path)
            save_last_save_dir("report", path)
            self._saved_text_path = path
            self._say_keep(f"Testo salvato in {path}.")
        except Exception as e:
            rtad_speak(f"Salvataggio non riuscito: {e}")

    def on_print_text(self, event=None):
        """Stampa il report (Notepad /p → stampante predefinita o Print to PDF)."""
        text = self.txt_display.GetValue() or ""
        if not text.strip():
            rtad_speak("Niente da stampare.")
            return
        ref = self._save_ref_path()
        name = os.path.basename(ref) if ref else "report"
        temp_print_path = os.path.join(CONFIG_DIR, "stampa_report_immagine.txt")
        try:
            with open(temp_print_path, "w", encoding="utf-8") as f:
                f.write(f"=== {APP_TITLE} — Report immagine ===\n")
                f.write(f"Sorgente: {name}\n")
                f.write(
                    f"Data stampa: "
                    f"{datetime.datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n\n"
                )
                f.write(text)
            notepad_path = os.path.join(
                os.environ.get("WINDIR", "C:\\Windows"), "System32", "notepad.exe"
            )
            if not os.path.exists(notepad_path):
                notepad_path = "notepad.exe"
            subprocess.Popen([notepad_path, "/p", temp_print_path])
            rtad_speak(
                "Testo inviato alla stampante predefinita. "
                "Puoi scegliere «Microsoft Print to PDF» se serve un PDF."
            )
        except Exception as e:
            logging.error(f"Stampa report immagine fallita: {e}")
            rtad_speak(
                "Impossibile stampare. Assicurati di avere una stampante configurata."
            )

    def on_char_hook(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            self.Close()
        else:
            event.Skip()


class DocumentStructureFrame(wx.Frame):
    """Lettore documenti RTAD: sommario, link, testo, cerca e navigazione titoli."""

    _HEADING_MARK_RE = re.compile(r"\[H([1-9])\]\s*([^\n]*)")

    def __init__(self, parent, file_path, struct):
        name = os.path.basename(file_path) if file_path else "Documento"
        super(DocumentStructureFrame, self).__init__(
            None,
            title=f"Lettore documento — {name}",
            size=(780, 700),
            style=wx.DEFAULT_FRAME_STYLE,
        )
        self._rtad_frame = True
        self.file_path = file_path or ""
        self.struct = struct or {}
        self.outline = list(self.struct.get("outline") or [])
        self.links = list(self.struct.get("links") or [])
        self._find_needle = ""
        self._last_focus_ctrl = None
        self.lbl_save_result = None
        self._saved_insert = 0
        self._ignore_enter_until = 0.0
        report = ""
        if rtad_docstruct is not None:
            try:
                report = rtad_docstruct.format_structure_report(self.struct)
            except Exception:
                report = (self.struct.get("body") or self.struct.get("plain") or "")
        else:
            report = (self.struct.get("body") or self.struct.get("plain") or "")
        report = wrap_report_text(report)

        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        summary = (self.struct.get("message") or "").strip() or "Lettura documento."
        self.lbl_summary = wx.StaticText(panel, label=summary)
        vbox.Add(self.lbl_summary, 0, wx.ALL | wx.EXPAND, 8)

        if self.outline:
            vbox.Add(
                wx.StaticText(panel, label="S&ommario / titoli"),
                0,
                wx.LEFT | wx.RIGHT,
                8,
            )
            self.lst_outline = wx.ListBox(panel, style=wx.LB_SINGLE)
            try:
                self.lst_outline.SetName("Sommario titoli")
            except Exception:
                pass
            for i, item in enumerate(self.outline, 1):
                self.lst_outline.Append(self._outline_row_label(i, item))
            vbox.Add(self.lst_outline, 0, wx.EXPAND | wx.ALL, 8)
            self.lst_outline.Bind(wx.EVT_LISTBOX_DCLICK, self.on_outline_activate)
            self.lst_outline.Bind(wx.EVT_LISTBOX, self._sync_figure_page_from_selection)
        else:
            self.lst_outline = None

        self.txt_page_figure = None
        self.btn_page_figure = None
        self.btn_page_words = None
        self.btn_page_rows = None
        self.lbl_page_words = None
        self._page_hint_token = 0
        self.btn_print_pdf = None
        self.btn_print_choice = None
        self._figure_busy = False
        self._figure_page_auto = ""
        self.lst_pdf_figures = None
        self.lbl_pdf_figures = None
        self._pdf_figures = []
        self._pdf_figure_gen = 0
        if (self.file_path or "").lower().endswith(".pdf"):
            hint_fig = wx.StaticText(panel, label=self._figure_hint_sentence())
            try:
                hint_fig.SetName("Figura")
                hint_fig.Wrap(720)
            except Exception:
                pass
            vbox.Add(hint_fig, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
            row_fig = wx.BoxSizer(wx.HORIZONTAL)
            row_fig.Add(
                wx.StaticText(panel, label="Pagina"),
                0,
                wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
                6,
            )
            self.txt_page_figure = wx.TextCtrl(panel, size=(80, -1))
            try:
                self.txt_page_figure.SetName("Pagina")
            except Exception:
                pass
            if self._file_page_total() == 1:
                self._figure_page_auto = "1"
                self.txt_page_figure.ChangeValue("1")
            row_fig.Add(self.txt_page_figure, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
            self.btn_page_figure = wx.Button(panel, label="&Figura di questa pagina")
            btn_fig = self.btn_page_figure
            btn_fig.Bind(wx.EVT_BUTTON, self.on_page_figure)
            row_fig.Add(btn_fig, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
            self.btn_page_words = wx.Button(panel, label="Leggi le parole")
            self.btn_page_words.Bind(wx.EVT_BUTTON, self.on_page_words)
            row_fig.Add(self.btn_page_words, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
            self.btn_page_rows = wx.Button(panel, label="Leggi le righe")
            self.btn_page_rows.Bind(wx.EVT_BUTTON, self.on_page_rows)
            row_fig.Add(self.btn_page_rows, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
            self.txt_page_figure.Bind(wx.EVT_TEXT, self._on_page_field)
            self.btn_print_pdf = wx.Button(panel, label="Stampa il PDF (&Y)")
            self.btn_print_pdf.Bind(wx.EVT_BUTTON, self.on_print_pdf)
            row_fig.Add(self.btn_print_pdf, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
            self.btn_print_choice = wx.Button(panel, label="Stampa una scelta (&J)")
            self.btn_print_choice.Bind(wx.EVT_BUTTON, self.on_print_pdf_choice)
            row_fig.Add(self.btn_print_choice, 0, wx.ALIGN_CENTER_VERTICAL)
            vbox.Add(row_fig, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
            self.lbl_page_words = wx.StaticText(panel, label="")
            try:
                self.lbl_page_words.SetName("Parole della pagina")
                self.lbl_page_words.Wrap(720)
            except Exception:
                pass
            vbox.Add(self.lbl_page_words, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)
            hint_print = wx.StaticText(
                panel,
                label=(
                    "Invio sul pulsante Stampa il PDF, o un clic, oppure Alt+Y, "
                    "stampa tutto il file. "
                    "Invio sul pulsante Stampa una scelta, o un clic, oppure Alt+J, "
                    "apre pagine e sezioni. "
                    "Il file di partenza resta com'è."
                ),
            )
            try:
                hint_print.SetName("Stampa")
                hint_print.Wrap(720)
            except Exception:
                pass
            vbox.Add(hint_print, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)
            hint_pdf_fig = wx.StaticText(
                panel,
                label=(
                    "Le figure disegnate in questo PDF stanno nell'elenco. "
                    "Invio o doppio clic sulla riga apre Tutto sull'immagine. "
                    "Un clic solo seleziona."
                ),
            )
            try:
                hint_pdf_fig.SetName("Figure del PDF")
            except Exception:
                pass
            vbox.Add(hint_pdf_fig, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
            self.lbl_pdf_figures = wx.StaticText(
                panel,
                label=rtad_docstruct.MSG_PDF_FIGURES_WAIT
                if rtad_docstruct is not None
                else "Le figure di questo PDF non si sono lette. Il file di partenza resta com'è.",
            )
            try:
                self.lbl_pdf_figures.SetName("Stato figure")
            except Exception:
                pass
            vbox.Add(self.lbl_pdf_figures, 0, wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, 8)
            self.lst_pdf_figures = wx.ListBox(panel, style=wx.LB_SINGLE)
            try:
                self.lst_pdf_figures.SetName("Figure del PDF")
            except Exception:
                pass
            wait_row = (
                rtad_docstruct.MSG_PDF_FIGURES_WAIT
                if rtad_docstruct is not None
                else "Le figure di questo PDF non si sono lette. Il file di partenza resta com'è."
            )
            self.lst_pdf_figures.Append(wait_row)
            self.lst_pdf_figures.SetSelection(0)
            vbox.Add(self.lst_pdf_figures, 0, wx.EXPAND | wx.ALL, 8)
            self.lst_pdf_figures.Bind(wx.EVT_LISTBOX_DCLICK, self.on_pdf_figure)
            if rtad_docstruct is not None:
                self._start_pdf_figure_list()

        self.lbl_link_result = None
        if self.links:
            vbox.Add(
                wx.StaticText(panel, label="Lin&k nel documento"),
                0,
                wx.LEFT | wx.RIGHT,
                8,
            )
            self.lbl_link_hint = wx.StaticText(
                panel,
                label=(
                    "Invio o doppio clic: un link interno va a quel titolo, qui. "
                    "Un sito web si apre fuori. Un clic solo seleziona la riga."
                ),
            )
            try:
                self.lbl_link_hint.SetName("Come aprire un link")
            except Exception:
                pass
            vbox.Add(self.lbl_link_hint, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
            self.lbl_link_result = wx.StaticText(panel, label="")
            try:
                self.lbl_link_result.SetName("Esito link")
            except Exception:
                pass
            vbox.Add(self.lbl_link_result, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
            self.lst_links = wx.ListBox(panel, style=wx.LB_SINGLE)
            for i, item in enumerate(self.links, 1):
                dest = item.get("where") or item.get("href") or ""
                self.lst_links.Append(
                    f"{i}. {item.get('text') or ''} -> {dest}"
                )
            vbox.Add(self.lst_links, 0, wx.EXPAND | wx.ALL, 8)
            self.lst_links.Bind(wx.EVT_LISTBOX_DCLICK, self.on_link_activate)
        else:
            self.lst_links = None

        vbox.Add(
            wx.StaticText(panel, label="&Testo (con marcatori titolo [H1]…)"),
            0,
            wx.LEFT | wx.RIGHT,
            8,
        )
        self.txt_display = wx.TextCtrl(
            panel,
            value=report,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
        )
        try:
            self.txt_display.SetName("Testo del documento")
        except Exception:
            pass
        vbox.Add(self.txt_display, 1, wx.EXPAND | wx.ALL, 8)

        self.lbl_translate = wx.StaticText(panel, label="")
        try:
            self.lbl_translate.SetName("Stato traduzione")
        except Exception:
            pass
        vbox.Add(self.lbl_translate, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)

        self._pending_reading_pos = None
        self._reading_sentence = ""
        self._reading_rows = []
        self.lbl_reading = None
        self.lst_reading = None
        self.btn_mark_save = None
        if rtad_reading_mark is not None:
            idle = (
                rtad_reading_mark.MSG_NONE
                if (self.file_path or "").strip()
                else rtad_reading_mark.MSG_NOFILE
            )
            self.lbl_reading = wx.StaticText(panel, label=idle)
            try:
                self.lbl_reading.SetName("Segnalibro di lettura")
            except Exception:
                pass
            vbox.Add(self.lbl_reading, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
            vbox.Add(
                wx.StaticText(panel, label=rtad_reading_mark.HINT),
                0,
                wx.LEFT | wx.RIGHT | wx.EXPAND,
                8,
            )
            vbox.Add(
                wx.StaticText(panel, label="Punti di lettura"),
                0,
                wx.LEFT | wx.RIGHT,
                8,
            )
            self.lst_reading = wx.ListBox(panel, style=wx.LB_SINGLE)
            try:
                self.lst_reading.SetName("Punti di lettura")
                self.lst_reading.SetMinSize((-1, 80))
            except Exception:
                pass
            self.lst_reading.Bind(wx.EVT_LISTBOX_DCLICK, self.on_reading_mark_activate)
            vbox.Add(self.lst_reading, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
            hbox_mark = wx.BoxSizer(wx.HORIZONTAL)
            self.btn_mark_save = wx.Button(panel, label="Segna punto di lettura")
            self.btn_mark_save.Bind(wx.EVT_BUTTON, self.on_save_reading_mark)
            hbox_mark.Add(self.btn_mark_save, 0, wx.ALL, 5)
            btn_mark_go = wx.Button(panel, label="Riprendi ultimo punto")
            btn_mark_go.Bind(wx.EVT_BUTTON, self.on_resume_reading_mark)
            hbox_mark.Add(btn_mark_go, 0, wx.ALL, 5)
            btn_mark_del = wx.Button(panel, label="Elimina punto di lettura")
            btn_mark_del.Bind(wx.EVT_BUTTON, self.on_delete_reading_mark)
            hbox_mark.Add(btn_mark_del, 0, wx.ALL, 5)
            can_mark = bool((self.file_path or "").strip())
            self.btn_mark_save.Enable(can_mark)
            btn_mark_go.Enable(can_mark)
            btn_mark_del.Enable(can_mark)
            vbox.Add(hbox_mark, 0, wx.ALIGN_CENTER | wx.LEFT | wx.RIGHT, 5)
            self._reload_reading_list(report)
            self._arm_reading_resume(report)

        self.lbl_passage = wx.StaticText(
            panel,
            label=(
                "Salva la selezione scrive solo il testo selezionato nel riquadro. "
                "Shift e le frecce, oppure NVDA+F9 e poi NVDA+F10 una volta sola. "
                "Invio sul pulsante, o un clic."
            ),
        )
        self.lbl_passage.SetName("Selezione")
        vbox.Add(self.lbl_passage, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)

        self._report_file = (
            rtad_textedit is not None
            and rtad_textedit.is_kept_report(self.file_path)
        )
        if self._report_file:
            self.lbl_report_keys = wx.StaticText(
                panel, label=rtad_textedit.MSG_REPORT_KEYS
            )
            self.lbl_report_keys.SetName("Resoconto")
            self.lbl_report_keys.Wrap(720)
            vbox.Add(self.lbl_report_keys, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)

        hbox = wx.BoxSizer(wx.HORIZONTAL)
        if self.links:
            btn_open_link = wx.Button(panel, label="Apri &link selezionato")
            btn_open_link.Bind(wx.EVT_BUTTON, self.on_link_activate)
            hbox.Add(btn_open_link, 0, wx.ALL, 5)
        btn_find = wx.Button(panel, label="Ce&rca nel testo…")
        btn_find.Bind(wx.EVT_BUTTON, self.on_find)
        hbox.Add(btn_find, 0, wx.ALL, 5)
        btn_copy = wx.Button(panel, label="&Copia testo")
        btn_copy.Bind(wx.EVT_BUTTON, self.on_copy)
        hbox.Add(btn_copy, 0, wx.ALL, 5)
        btn_save = wx.Button(panel, label="&Salva testo…")
        btn_save.Bind(wx.EVT_BUTTON, self.on_save_text)
        hbox.Add(btn_save, 0, wx.ALL, 5)
        btn_passage = wx.Button(panel, label="Salva la selezione (&D)")
        btn_passage.Bind(wx.EVT_BUTTON, self.on_save_passage)
        hbox.Add(btn_passage, 0, wx.ALL, 5)
        self.btn_translate = None
        if rtad_translate is not None:
            self.btn_translate = wx.Button(panel, label="Trad&uci…")
            self.btn_translate.Bind(wx.EVT_BUTTON, self.on_translate)
            hbox.Add(self.btn_translate, 0, wx.ALL, 5)
        if rtad_chat is not None and self.file_path:
            btn_chat = wx.Button(panel, label="Chiedi a &Gemini…")
            btn_chat.Bind(wx.EVT_BUTTON, self.on_ask_gemini)
            hbox.Add(btn_chat, 0, wx.ALL, 5)
        self.lbl_ext_status = None
        office_ro = (
            self.file_path
            and os.path.isfile(self.file_path)
            and rtad_textedit is not None
            and rtad_textedit.is_office_readonly(self.file_path)
        )
        if office_ro:
            self.lbl_ext_status = wx.StaticText(panel, label=rtad_textedit.OFFICE_HINT)
            self.lbl_ext_status.SetName("Documento")
            self.lbl_ext_status.Wrap(720)
        if office_ro and rtad_textedit is not None:
            btn_edit_office = wx.Button(panel, label="Apri e modifica testo")
            btn_edit_office.Bind(wx.EVT_BUTTON, self.on_edit_office)
            hbox.Add(btn_edit_office, 0, wx.ALL, 5)
        if self.file_path and os.path.isfile(self.file_path):
            ext_label = (
                "Apri in sola lettura (&E)" if office_ro else "Apri file &esterno"
            )
            btn_ext = wx.Button(panel, label=ext_label)
            btn_ext.Bind(wx.EVT_BUTTON, self.on_open_external)
            hbox.Add(btn_ext, 0, wx.ALL, 5)
        if self._report_file:
            btn_edit = wx.Button(panel, label="Modifica testo")
            btn_edit.Bind(wx.EVT_BUTTON, self.on_edit_report)
            hbox.Add(btn_edit, 0, wx.ALL, 5)
            btn_gloss = wx.Button(panel, label="Glossario")
            btn_gloss.Bind(wx.EVT_BUTTON, self.on_open_glossary)
            hbox.Add(btn_gloss, 0, wx.ALL, 5)
        btn_close = wx.Button(panel, label="Chiudi (ESC)")
        btn_close.Bind(wx.EVT_BUTTON, lambda e: self.Close())
        hbox.Add(btn_close, 0, wx.ALL, 5)
        if self.lbl_ext_status is not None:
            vbox.Add(self.lbl_ext_status, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
        vbox.Add(hbox, 0, wx.ALIGN_CENTER | wx.ALL, 5)
        self.lbl_save_result = wx.StaticText(panel, label="")
        try:
            self.lbl_save_result.SetName("Esito salvataggio")
        except Exception:
            pass
        vbox.Add(self.lbl_save_result, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)

        panel.SetSizer(vbox)
        if self.lbl_reading is not None:
            try:
                self.lbl_reading.Wrap(720)
            except Exception:
                pass
        self.Centre()
        self.Bind(wx.EVT_CHAR_HOOK, self.on_char_hook)
        self.Bind(wx.EVT_ACTIVATE, self._on_reader_activate)
        self.Bind(wx.EVT_ICONIZE, self._on_reader_iconize)
        for ctrl in (
            self.lst_outline,
            self.lst_links,
            self.lst_reading,
            self.lst_pdf_figures,
            self.txt_display,
            self.txt_page_figure,
            self.btn_page_figure,
            self.btn_page_words,
            self.btn_page_rows,
        ):
            if ctrl is not None:
                ctrl.Bind(wx.EVT_SET_FOCUS, self._on_reader_child_focus)
        resume_lead = ""
        if self._pending_reading_pos is not None:
            self._apply_reading_pos(self._pending_reading_pos)
            wx.CallAfter(self._apply_reading_pos, self._pending_reading_pos)
            resume_lead = (self._reading_sentence or "").strip()
        elif self.lst_outline is not None and self.lst_outline.GetCount() > 0:
            self.lst_outline.SetSelection(0)
            self._sync_figure_page_from_selection()
            self.lst_outline.SetFocus()
        else:
            self.txt_display.SetFocus()
        summary, figure_tail = self._figure_open_parts(summary)
        words_hint = ""
        if (self.file_path or "").lower().endswith(".pdf"):
            words_hint = self._page_words_sentence()
            self._show_page_words_label(words_hint)
        rtad_speak(
            ((resume_lead + " ") if resume_lead else "")
            + summary
            + " Lettore documento RTAD. Tab: sommario, link e testo. "
            "Invio sul sommario: sezione qui in RTAD. "
            "Control+F: cerca. F3: ripeti (prossima occorrenza). "
            "Control+H / Control+Shift+H: titolo successivo o precedente. "
            "Control+B: segna un punto di lettura, quanti ne vuoi. "
            "Control+Shift+B: torna all'ultimo. Invio sull'elenco: scegli un altro. "
            "I link «Sito web» sono esterni. "
            "Invio o doppio clic: un link interno va a quel titolo, qui. "
            "Un sito web si apre fuori. Un clic solo seleziona la riga. "
            "Salva la selezione scrive solo il testo selezionato nel riquadro. "
            + figure_tail
            + ((" " + words_hint) if words_hint else "")
            + (" Alt+U: traduci." if rtad_translate is not None else "")
            + (
                " " + rtad_textedit.MSG_REPORT_KEYS
                if self._report_file
                else ""
            )
        )

    def _outline_text_needles(self, title, level=1):
        """Candidate di ricerca nel testo per una voce di sommario."""
        title = (title or "").strip()
        needles = []
        if title:
            needles.append(f"[H{int(level) or 1}] {title}")
            needles.append(title)
            short = re.sub(r"\s*\(p\.\s*\d+\)\s*$", "", title, flags=re.I).strip()
            if short and short != title:
                needles.append(short)
            short2 = re.sub(r"^\s*Pagina\s+\d+\s*$", "", title, flags=re.I).strip()
            if short2 and short2 not in needles:
                needles.append(short2)
            compact = re.sub(r"\s+", "", title)
            if compact and compact != title:
                needles.append(compact)
            if short:
                c2 = re.sub(r"\s+", "", short)
                if c2 and c2 not in needles:
                    needles.append(c2)
        return [n for n in needles if n]

    def _jump_outline_in_text(self, item):
        """Posiziona il cursore sul corpo sezione (es. «English 3»), non sull'indice a puntini.

        Ritorna: 'section' | 'index_only' | False
        """
        title = (item.get("title") or "").strip()
        level = int(item.get("level") or 1)
        content = self.txt_display.GetValue() or ""
        if not content:
            return False
        body_mark = "=== Testo ==="
        body_at = content.find(body_mark)
        search_from = body_at + len(body_mark) if body_at >= 0 else 0

        label = title
        printed = None
        m_tp = re.match(r"^(.*?)\s*\(p\.\s*(\d+)\)\s*$", title, flags=re.I)
        if m_tp:
            label = m_tp.group(1).strip() or title
            printed = m_tp.group(2)

        if label and printed:
            pat = re.compile(
                re.escape(label) + r"([^\w\n]{1,30})" + re.escape(printed) + r"\b",
                re.I,
            )
            for m in pat.finditer(content, search_from):
                if re.search(r"\.{2,}", m.group(1) or ""):
                    continue
                chosen = m.start()
                chosen_len = len(m.group(0))
                self.txt_display.SetFocus()
                self.txt_display.SetInsertionPoint(chosen)
                try:
                    self.txt_display.ShowPosition(chosen)
                    self.txt_display.SetSelection(chosen, chosen + chosen_len)
                except Exception:
                    pass
                return "section"

        index_hit = None
        index_len = 0
        for needle in self._outline_text_needles(title, level):
            start = search_from
            while True:
                p = content.find(needle, start)
                if p < 0:
                    break
                after = content[p + len(needle) : p + len(needle) + 40]
                is_index = bool(re.match(r"\s*\.{2,}\s*\d*", after))
                before = content[max(0, p - 12) : p]
                if re.search(r"\[H\d+\]\s*$", before):
                    is_index = True
                if is_index:
                    if index_hit is None:
                        index_hit, index_len = p, len(needle)
                else:
                    self.txt_display.SetFocus()
                    self.txt_display.SetInsertionPoint(p)
                    try:
                        self.txt_display.ShowPosition(p)
                        self.txt_display.SetSelection(p, p + len(needle))
                    except Exception:
                        pass
                    return "section"
                start = p + max(1, len(needle))

        if index_hit is not None:
            self.txt_display.SetFocus()
            self.txt_display.SetInsertionPoint(index_hit)
            try:
                self.txt_display.ShowPosition(index_hit)
                self.txt_display.SetSelection(index_hit, index_hit + index_len)
            except Exception:
                pass
            return "index_only"
        return False

    def _open_pdf_page_from_item(self, item):
        """Apre il PDF con l'app predefinita Windows (ritorna 'page'|'file'|'')."""
        if not item or not self.file_path:
            return ""
        if os.path.splitext(self.file_path)[1].lower() != ".pdf":
            return ""
        if rtad_docstruct is None:
            return ""
        page = item.get("page")
        if not page:
            href = str(item.get("href") or "")
            m = re.match(r"rtad-pdf-page:(\d+)$", href, re.I)
            if m:
                page = int(m.group(1))
        if not page:
            try:
                os.startfile(self.file_path)
                return "file"
            except Exception:
                return ""
        named = str(item.get("anchor") or "").strip()
        try:
            mode = rtad_docstruct.open_pdf_at_page(
                self.file_path, int(page), named_dest=named
            )
        except Exception:
            mode = ""
        return mode or ""

    def _refocus_doc_frame(self, prefer_text=False):
        """Riporta focus su RTAD dopo che Acrobat ha rubato la finestra."""
        try:
            self.Iconize(False)
            self.Raise()
            self.Show()
            if prefer_text and self.txt_display is not None:
                self.txt_display.SetFocus()
            elif self.lst_outline is not None:
                self.lst_outline.SetFocus()
            elif self.txt_display is not None:
                self.txt_display.SetFocus()
        except Exception:
            pass

    def _section_here_sentence(self, title, jumped, page):
        """Esito di una sezione: resta nel lettore. Stessa frase a schermo e a voce."""
        page_bit = ""
        try:
            if page:
                page_bit = f" È la pagina {int(page)} di questo file."
        except (TypeError, ValueError):
            page_bit = ""
        if self._file_page_total() == 1:
            external = " " + self._one_page_figure_sentence()
        else:
            external = (
                " La figura della pagina si apre con Invio sul pulsante Figura di questa pagina, o un clic."
            )
        if jumped == "section":
            return f"Testo sulla sezione «{title}».{page_bit}"
        if jumped == "index_only":
            return (
                f"Per «{title}» in questo testo c'è solo la riga dell'indice.{page_bit}"
                + external
            )
        return (
            f"Sezione «{title}». Il testo di questa sezione non è in questo lettore.{page_bit}"
            + external
        )

    def _show_section_result(self, sentence):
        try:
            if self.lbl_summary is not None:
                self.lbl_summary.SetLabel(sentence)
                self.lbl_summary.Wrap(680)
        except Exception:
            pass
        rtad_speak(sentence)

    def on_outline_activate(self, event=None):
        if self.lst_outline is None:
            return
        sel = self.lst_outline.GetSelection()
        if sel == wx.NOT_FOUND or sel < 0 or sel >= len(self.outline):
            return
        item = self.outline[sel]
        title = (item.get("title") or "").strip() or "sezione"
        jumped = self._jump_outline_in_text(item)
        page = self._outline_page(item)
        total = self._file_page_total()
        if page and total and page > total:
            self._sync_figure_page_from_selection()
            where = f"«{title}» indica la pagina {page} del volume. "
            if total == 1:
                where += self._one_page_figure_sentence()
            else:
                where += (
                    f"Questo file ha {total} pagine, dalla 1 alla {total}. "
                    f"Per la figura, scrivi un numero da 1 a {total} nel campo Pagina, "
                    "poi Invio sul pulsante Figura di questa pagina, o un clic."
                )
            if jumped == "section":
                where = f"Testo sulla sezione «{title}». " + where
            elif jumped == "index_only":
                where = (
                    f"Per «{title}» in questo testo c'è solo la riga dell'indice. "
                    + where
                )
            self._show_section_result(where)
            return
        self._sync_figure_page_from_selection()
        self._show_section_result(
            self._section_here_sentence(title, jumped, page)
        )

    def _one_page_figure_sentence(self):
        return (
            "Questo PDF ha una pagina sola. "
            "Invio sul pulsante Figura di questa pagina, o un clic, apre il disegno. "
            "Il numero è già 1."
        )

    def _figure_hint_sentence(self):
        if self._file_page_total() == 1:
            return self._one_page_figure_sentence()
        return (
            "La figura è una pagina di questo file. "
            "Scrivi il numero, da 1 all'ultima. "
            "Una voce del sommario che indica una pagina del volume, "
            "se non è in questo file, non la apre. "
            "Invio sul pulsante Figura di questa pagina, o un clic."
        )

    def _figure_open_parts(self, summary):
        """Con una pagina sola, la frase in cima è la stessa del campo Pagina."""
        generic = (
            "La figura della pagina si apre con Invio sul pulsante "
            "Figura di questa pagina, o un clic."
        )
        if self._file_page_total() != 1:
            return summary, " " + generic
        one = self._one_page_figure_sentence()
        if generic in (summary or ""):
            summary = summary.replace(generic, one)
            try:
                if self.lbl_summary is not None:
                    self.lbl_summary.SetLabel(summary)
                    self.lbl_summary.Wrap(680)
                self.Layout()
            except Exception:
                pass
            return summary, ""
        return summary, " " + one

    def _file_page_total(self):
        cached = getattr(self, "_file_page_total_cache", None)
        if cached is None:
            total = 0
            path = self.file_path or ""
            if path.lower().endswith(".pdf") and rtad_docstruct is not None:
                try:
                    total = int(rtad_docstruct.pdf_file_page_count(path) or 0)
                except Exception:
                    total = 0
            self._file_page_total_cache = total if total > 0 else 0
        return self._file_page_total_cache

    def _page_in_this_file(self, page):
        try:
            page = int(page)
        except (TypeError, ValueError):
            return False
        if page < 1:
            return False
        total = self._file_page_total()
        if total and page > total:
            return False
        return True

    def _outline_row_label(self, index, item):
        title = (item.get("title") or "").strip() or "sezione"
        page = self._outline_page(item)
        total = self._file_page_total()
        if page and total and page > total:
            return (
                f"Voce {index}. {title}. Nel volume è la pagina {page}. "
                f"In questo file le pagine vanno da 1 a {total}."
            )
        if page and self._page_in_this_file(page):
            return f"Pagina {page} di questo file. {title}."
        return f"Voce {index}. {title}."

    def _outline_page(self, item):
        if rtad_docstruct is not None:
            return rtad_docstruct.outline_file_page(item)
        return None

    def _sync_figure_page_from_selection(self, event=None):
        """Il numero della sezione selezionata entra nel campo Pagina."""
        if self.txt_page_figure is None:
            return
        if self._file_page_total() == 1:
            current = (self.txt_page_figure.GetValue() or "").strip()
            auto = getattr(self, "_figure_page_auto", "")
            if current and current != auto:
                return
            self._figure_page_auto = "1"
            if current != "1":
                self.txt_page_figure.ChangeValue("1")
            return
        page = None
        if self.lst_outline is not None and self.outline:
            sel = self.lst_outline.GetSelection()
            if sel != wx.NOT_FOUND and 0 <= sel < len(self.outline):
                page = self._outline_page(self.outline[sel])
                if not self._page_in_this_file(page):
                    page = None
        current = (self.txt_page_figure.GetValue() or "").strip()
        auto = getattr(self, "_figure_page_auto", "")
        if current and current != auto:
            return
        shown = str(page) if page else ""
        self._figure_page_auto = shown
        if current != shown:
            self.txt_page_figure.ChangeValue(shown)

    def _figure_page_number(self):
        raw = ""
        if self.txt_page_figure is not None:
            raw = (self.txt_page_figure.GetValue() or "").strip()
        if raw:
            if not raw.isdigit():
                return None, "La pagina non è un numero."
            return int(raw), ""
        if self._file_page_total() == 1:
            if self.txt_page_figure is not None:
                self._figure_page_auto = "1"
                if (self.txt_page_figure.GetValue() or "").strip() != "1":
                    self.txt_page_figure.ChangeValue("1")
            return 1, ""
        if self.lst_outline is not None and self.outline:
            sel = self.lst_outline.GetSelection()
            if sel != wx.NOT_FOUND and 0 <= sel < len(self.outline):
                page = self._outline_page(self.outline[sel])
                if page:
                    return page, ""
        return None, (
            "Scrivi il numero della pagina, oppure seleziona una sezione che indica la pagina, "
            "poi Invio sul pulsante Figura di questa pagina, o un clic."
        )

    def _set_pdf_figure_status(self, sentence):
        sentence = (sentence or "").strip()
        try:
            if self.lbl_pdf_figures is not None:
                self.lbl_pdf_figures.SetLabel(sentence)
                self.lbl_pdf_figures.Wrap(680)
        except Exception:
            pass
        speak_accessible(sentence)

    def _start_pdf_figure_list(self):
        if rtad_docstruct is None or self.lst_pdf_figures is None:
            return
        self._pdf_figure_gen += 1
        gen = self._pdf_figure_gen
        pdf_path = self.file_path

        def _work():
            try:
                rows, sentence = rtad_docstruct.list_pdf_figures(pdf_path)
            except Exception:
                rows, sentence = [], rtad_docstruct.MSG_PDF_FIGURES_FAIL

            def _done():
                if gen != getattr(self, "_pdf_figure_gen", 0):
                    return
                self._fill_pdf_figures(rows, sentence)

            wx.CallAfter(_done)

        threading.Thread(target=_work, daemon=True).start()

    def _fill_pdf_figures(self, rows, sentence):
        if self.lst_pdf_figures is None:
            return
        self._pdf_figures = list(rows or [])
        sentence = (sentence or "").strip() or rtad_docstruct.MSG_NO_PDF_FIGURE
        self.lst_pdf_figures.Clear()
        if self._pdf_figures:
            for item in self._pdf_figures:
                self.lst_pdf_figures.Append(item.get("label") or rtad_docstruct.MSG_NO_PDF_FIGURE)
        else:
            self.lst_pdf_figures.Append(sentence)
        self.lst_pdf_figures.SetSelection(0)
        self._set_pdf_figure_status(sentence)

    def _open_image_all(self, path, item_data=None):
        for window in wx.GetTopLevelWindows():
            opener = getattr(window, "show_image_all_dialog", None)
            if callable(opener) and window is not self:
                opener(path, item_data)
                return False
        return True

    def on_pdf_figure(self, event=None):
        if self.lst_pdf_figures is None or rtad_docstruct is None:
            return
        label = self.lst_pdf_figures.GetStringSelection() or ""
        if label in (
            rtad_docstruct.MSG_PDF_FIGURES_WAIT,
            rtad_docstruct.MSG_NO_PDF_FIGURE,
            rtad_docstruct.MSG_PDF_FIGURES_FAIL,
        ) or not self._pdf_figures:
            self._set_pdf_figure_status(label or rtad_docstruct.MSG_NO_PDF_FIGURE)
            return
        sel = self.lst_pdf_figures.GetSelection()
        if sel == wx.NOT_FOUND or sel < 0 or sel >= len(self._pdf_figures):
            self._set_pdf_figure_status(rtad_docstruct.MSG_NO_PDF_FIGURE)
            return
        item = self._pdf_figures[sel]
        sentence = (item.get("label") or "").strip() or rtad_docstruct.MSG_NO_PDF_FIGURE
        page_i = int(item.get("page") or 0)
        index = int(item.get("index") or 0)
        if index == 0:
            self._set_pdf_figure_status(
                f"{sentence} Disegno la pagina. Attendere prego."
            )
            try:
                self.Update()
            except Exception:
                pass
        dest = rtad_docstruct.materialize_pdf_figure(
            self.file_path, page_i, index
        )
        if not dest:
            self._set_pdf_figure_status(f"{sentence} {rtad_docstruct.MSG_PDF_FIGURE_MISS}")
            return
        stem = ""
        folder = ""
        try:
            stem = rtad_docstruct.page_figure_stem(self.file_path, page_i) + f"-figura-{index}"
            folder = os.path.dirname(os.path.abspath(self.file_path))
        except Exception:
            stem = ""
            folder = ""
        self._set_pdf_figure_status(f"{sentence} {rtad_docstruct.MSG_PDF_FIGURE_OPEN}")
        if self._open_image_all(
            dest,
            {
                "source_path": self.file_path,
                "save_stem": stem,
                "save_dir": folder,
                "offer_keep": True,
            },
        ):
            self._set_pdf_figure_status(
                f"{sentence} Tutto sull'immagine non è in questa finestra."
            )

    def on_print_pdf(self, event=None):
        """Tutto il PDF, com'è l'originale. Nessuna scelta di pagina."""
        if rtad_docstruct is None or not self.file_path:
            self._show_section_result(
                "Impossibile stampare. Assicurati di avere una stampante configurata."
            )
            return
        def _wait(phrase):
            self._show_section_result(phrase)
            try:
                self.Update()
            except Exception:
                pass

        _ok, msg = rtad_docstruct.print_pdf_file(
            self.file_path, parent=self, on_wait=_wait
        )
        self._show_section_result(msg)

    def on_print_pdf_choice(self, event=None):
        """Pagine, sezioni o capitoli che questo file ha davvero."""
        if rtad_docstruct is None or not self.file_path:
            self._show_section_result(
                "Impossibile stampare. Assicurati di avere una stampante configurata."
            )
            return
        rtad_docstruct.open_pdf_print_choice(
            self,
            self.file_path,
            self.outline,
            lambda phrase: self._show_section_result(phrase),
        )

    def on_page_figure(self, event=None):
        if getattr(self, "_figure_busy", False):
            self._show_section_result("Disegno la pagina. Attendere prego.")
            return
        page, err = self._figure_page_number()
        if not page:
            self._show_section_result(err or "La pagina non è un numero.")
            return
        if rtad_docstruct is None:
            self._show_section_result(
                "Questa pagina non si è disegnata. Il file di partenza resta com'è."
            )
            return
        total = rtad_docstruct.pdf_file_page_count(self.file_path)
        if total == -1:
            self._show_section_result(
                "Questo PDF è protetto. Il file di partenza resta com'è."
            )
            return
        if total == 1 and page != 1:
            if self.txt_page_figure is not None:
                self._figure_page_auto = "1"
                self.txt_page_figure.ChangeValue("1")
            self._show_section_result(
                f"La pagina {page} non è in questo file. "
                + self._one_page_figure_sentence()
            )
            return
        if total and (page < 1 or page > total):
            self._show_section_result(
                f"La pagina {page} non è in questo file: ne ha {total}, dalla 1 alla {total}. "
                f"Scrivi un numero da 1 a {total} nel campo Pagina, "
                "poi Invio sul pulsante Figura di questa pagina, o un clic."
            )
            return
        name = os.path.basename(self.file_path)
        self._show_section_result(
            f"Disegno la pagina {page} di {name}. Attendere prego."
        )
        self._figure_busy = True
        pdf_path = self.file_path

        def _work():
            fd, dest = tempfile.mkstemp(suffix=".png", prefix="rtad_pagina_")
            os.close(fd)
            try:
                ok, msg = rtad_docstruct.render_pdf_page(pdf_path, page, dest)
            except Exception:
                ok, msg = False, ""
            ocr = ""
            if ok and rtad_ocr is not None:
                try:
                    ocr = (rtad_ocr.ocr_image_file(dest) or "").strip()
                except Exception:
                    ocr = ""

            def _done():
                self._figure_busy = False
                if not ok:
                    self._show_section_result(
                        msg
                        or "Questa pagina non si è disegnata. Il file di partenza resta com'è."
                    )
                    try:
                        os.remove(dest)
                    except OSError:
                        pass
                    return
                sentence = f"Pagina {page} di {name}. La figura è in questa finestra. "
                if ocr:
                    sentence += "Il testo disegnato è nel riquadro sotto. "
                else:
                    sentence += "Nessun testo disegnato in questa pagina. "
                sentence += (
                    "Salva testo e Salva immagine scrivono accanto a questo PDF: "
                    "Invio sul pulsante, o un clic. "
                    "Stampa testo e Stampa immagine mandano alla stampante: "
                    "Invio sul pulsante, o un clic. "
                    "Invio sul pulsante Tutto sull'immagine, o un clic, la descrive."
                )

                def _full(path):
                    for window in wx.GetTopLevelWindows():
                        opener = getattr(window, "show_image_all_dialog", None)
                        if callable(opener) and window is not self:
                            opener(path)
                            return
                    rtad_speak("Tutto sull'immagine non è in questa finestra.")

                rtad_docstruct.show_pdf_page_figure(
                    dest,
                    f"Pagina {page} — {name}",
                    sentence,
                    ocr,
                    rtad_speak,
                    _full,
                    pdf_path=pdf_path,
                    page=page,
                )

            wx.CallAfter(_done)

        threading.Thread(target=_work, daemon=True).start()

    def _show_page_words_label(self, sentence):
        label = getattr(self, "lbl_page_words", None)
        if label is None:
            return
        try:
            label.SetLabel(sentence or "")
            label.Wrap(720)
            self.Layout()
        except Exception:
            pass

    def _page_words_sentence(self):
        if rtad_docstruct is None or not (self.file_path or "").lower().endswith(".pdf"):
            return ""
        page, _err = self._figure_page_number()
        if not page:
            return ""
        try:
            return rtad_docstruct.page_words_hint(self.file_path, page) or ""
        except Exception:
            return ""

    def _on_page_field(self, event):
        event.Skip()
        token = int(getattr(self, "_page_hint_token", 0) or 0) + 1
        self._page_hint_token = token

        def later(kept=token):
            if kept != getattr(self, "_page_hint_token", 0):
                return
            sentence = self._page_words_sentence()
            self._show_page_words_label(sentence)
            if sentence:
                rtad_speak(sentence)

        wx.CallLater(400, later)

    def _put_reader_text(self, text):
        shown = (text or "").strip()
        if not shown:
            return
        try:
            self.txt_display.SetValue(shown)
            self.txt_display.SetInsertionPoint(0)
            self.txt_display.SetFocus()
        except Exception:
            pass

    def _checked_reader_page(self):
        """(pagina, errore). Stessi confini del campo Pagina."""
        if getattr(self, "_figure_busy", False):
            return None, "Disegno la pagina. Attendere prego."
        page, err = self._figure_page_number()
        if not page:
            return None, err or "La pagina non è un numero."
        if rtad_docstruct is None:
            return None, "Le parole di questa pagina non si sono lette. Il file di partenza resta com'è."
        total = rtad_docstruct.pdf_file_page_count(self.file_path)
        if total == -1:
            return None, "Questo PDF è protetto. Il file di partenza resta com'è."
        if total == 1 and page != 1:
            if self.txt_page_figure is not None:
                self._figure_page_auto = "1"
                self.txt_page_figure.ChangeValue("1")
            return None, (
                f"La pagina {page} non è in questo file. "
                + self._one_page_figure_sentence()
            )
        if total and (page < 1 or page > total):
            return None, (
                f"La pagina {page} non è in questo file: ne ha {total}, dalla 1 alla {total}. "
                f"Scrivi un numero da 1 a {total} nel campo Pagina."
            )
        return page, ""

    def _speak_page(self, sentence):
        """La riga è subito. La voce aspetta quattro decimi, e la precedente non parte.

        «Leggo le righe» non resta attaccata a «non è una tabella».
        """
        sentence = (sentence or "").strip()
        if not sentence:
            return
        try:
            if self.lbl_summary is not None:
                self.lbl_summary.SetLabel(sentence)
                self.lbl_summary.Wrap(680)
        except Exception:
            pass
        token = int(getattr(self, "_page_say_token", 0) or 0) + 1
        self._page_say_token = token

        def later(expected=token, text=sentence):
            if expected != getattr(self, "_page_say_token", 0):
                return
            rtad_speak(text, delay_ms=0)

        wx.CallLater(400, later)

    def on_page_words(self, event=None):
        self._load_page_into_reader(rows=False)

    def on_page_rows(self, event=None):
        self._load_page_into_reader(rows=True)

    def _load_page_into_reader(self, rows: bool):
        page, err = self._checked_reader_page()
        if not page:
            self._show_section_result(err or "La pagina non è un numero.")
            return
        self._figure_busy = True
        wait = (
            rtad_docstruct.MSG_PAGE_ROWS_WAIT
            if rows
            else rtad_docstruct.MSG_PAGE_WORDS_WAIT
        )
        self._speak_page(wait)
        pdf_path = self.file_path

        def _work():
            try:
                result = rtad_docstruct.read_page_for_reader(pdf_path, page, rows=rows)
            except Exception:
                result = {
                    "sentence": rtad_docstruct.MSG_PAGE_WORDS_FAIL,
                    "text": "",
                    "replace": False,
                }

            def _done():
                self._figure_busy = False
                sentence = (result.get("sentence") or "").strip()
                loaded = (result.get("text") or "").strip()
                if result.get("replace") and loaded:
                    self._put_reader_text(loaded)
                self._show_page_words_label(sentence)
                spoken = sentence
                if result.get("replace") and loaded:
                    lines = loaded.splitlines()
                    if len(loaded) <= 1800 and len(lines) <= 30:
                        spoken = (sentence + " " + loaded).strip()
                    else:
                        spoken = f"{sentence} Righe: {len(lines)}."
                self._speak_page(spoken or rtad_docstruct.MSG_PAGE_WORDS_FAIL)

            wx.CallAfter(_done)

        threading.Thread(target=_work, daemon=True).start()

    def _say_link(self, sentence):
        try:
            if self.lbl_link_result is not None:
                self.lbl_link_result.SetLabel(sentence)
                self.lbl_link_result.Wrap(680)
        except Exception:
            pass
        speak_accessible(sentence)

    def _activate_internal_link(self, item):
        title = str((item or {}).get("target_title") or "").strip()
        if not title:
            self._say_link("Link interno. Il titolo di destinazione non c'è.")
            return
        level = int((item or {}).get("target_level") or 1) or 1
        jumped = self._jump_outline_in_text({"title": title, "level": level})
        if jumped:
            self._say_link(f"Titolo «{title}», qui nel testo.")
            return
        self._say_link(f"Il titolo «{title}» non è in questo testo.")

    def on_link_activate(self, event=None):
        if not self.links:
            rtad_speak("Nessun link in questo documento.")
            return
        sel = 0
        if self.lst_links is not None:
            sel = self.lst_links.GetSelection()
            if sel == wx.NOT_FOUND:
                sel = 0
                self.lst_links.SetSelection(0)
        if sel < 0 or sel >= len(self.links):
            return
        item = self.links[sel]
        href = (item.get("href") or "").strip()
        text = (item.get("text") or "").strip()
        if href.lower().startswith("rtad-pdf-page:") or item.get("page"):
            page = item.get("page")
            m_page = re.match(r"rtad-pdf-page:(\d+)$", href, re.I)
            if not page and m_page:
                page = int(m_page.group(1))
            title = (text or str(item.get("target_title") or "")).strip() or "sezione"
            jumped = self._jump_outline_in_text({"title": title, "level": 1})
            self._show_section_result(
                self._section_here_sentence(title, jumped, page)
            )
            return
        if href.lower().startswith(("http://", "https://")):
            opened = False
            try:
                if sys.platform.startswith("win"):
                    os.startfile(href)
                    opened = True
                else:
                    opened = bool(webbrowser.open(href))
            except Exception:
                try:
                    opened = bool(webbrowser.open(href))
                except Exception:
                    opened = False
            if opened:
                rtad_speak(f"Apertura sito web esterno: {text or href}")
                return
            rtad_speak(f"Impossibile aprire il link. Destinazione: {href}")
            return
        if href.lower().startswith("mailto:"):
            try:
                webbrowser.open(href)
                rtad_speak(f"Apertura link: {text or href}")
                return
            except Exception:
                pass
        where = str(item.get("where") or "")
        if (
            item.get("target_title")
            or href.startswith("#")
            or href == "(destinazione interna)"
            or where.startswith("titolo ")
            or where.startswith("destinazione interna")
        ):
            self._activate_internal_link(item)
            return
        if wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(href or text))
            wx.TheClipboard.Close()
            rtad_speak(f"Link copiato: {href or text}")
        else:
            rtad_speak(f"Link: {href or text}")

    def _select_in_text(self, start, end, announce=""):
        """Focus sul testo, seleziona [start, end) e annuncia."""
        try:
            self.txt_display.SetFocus()
            self.txt_display.SetInsertionPoint(start)
            self.txt_display.ShowPosition(start)
            self.txt_display.SetSelection(start, end)
            self._saved_insert = start
            self._last_focus_ctrl = self.txt_display
        except Exception:
            pass
        if announce:
            rtad_speak(announce)

    def _on_reader_child_focus(self, event):
        try:
            self._last_focus_ctrl = event.GetEventObject()
            if self._last_focus_ctrl is self.txt_display:
                self._saved_insert = self.txt_display.GetInsertionPoint()
        except Exception:
            pass
        event.Skip()

    def _remember_text_pos(self):
        try:
            focus = self.FindFocus()
        except Exception:
            focus = None
        if focus in self._reader_known_ctrls():
            self._last_focus_ctrl = focus
        if self.txt_display is not None:
            try:
                self._saved_insert = self.txt_display.GetInsertionPoint()
            except Exception:
                pass

    def _reader_known_ctrls(self):
        known = set()
        for c in (
            self.txt_display,
            self.lst_outline,
            self.lst_links,
            self.lst_reading,
            self.lst_pdf_figures,
            self.txt_page_figure,
            getattr(self, "btn_page_figure", None),
            getattr(self, "btn_print_pdf", None),
        ):
            if c is not None:
                known.add(c)
        return known

    def _kick_text_caret(self, pos):
        """Secondo passaggio focus: dopo iconizza le frecce a volte restano mute."""
        try:
            if self.IsIconized() or not self.IsShown():
                return
            if self.txt_display is None:
                return
            self.txt_display.SetFocus()
            end = self.txt_display.GetLastPosition()
            pos = max(0, min(int(pos or 0), end))
            self.txt_display.SetInsertionPoint(pos)
            self.txt_display.SetSelection(pos, pos)
            try:
                self.txt_display.ShowPosition(pos)
            except Exception:
                pass
        except Exception:
            pass

    def _restore_reader_focus(self):
        """Dopo iconizza/Alt-Tab: torna sul controllo e sulla posizione testo.

        Dopo ripristino da iconizza, SetFocus da solo non basta sempre perché
        le frecce riprendano (serve Tab/Shift+Tab): Raise + caret kick.
        Non richiamare Raise se siamo già in primo piano: altrimenti
        EVT_ACTIVATE riparte in loop e NVDA balbetta «Lelelelettore…».
        """
        if getattr(self, "_reader_restoring_focus", False):
            return
        self._reader_restoring_focus = True
        try:
            if _yield_to_modal(self):
                return
            if not self.IsShown() or self.IsIconized():
                return
            try:
                active = wx.GetActiveWindow()
            except Exception:
                active = None
            if active is not self:
                try:
                    self.Raise()
                except Exception:
                    pass
            known = self._reader_known_ctrls()
            ctrl = self._last_focus_ctrl
            if ctrl not in known:
                ctrl = self.txt_display
            try:
                if active is not self:
                    self.SetFocus()
            except Exception:
                pass
            try:
                ctrl.SetFocus()
            except Exception:
                if self.txt_display is not None:
                    self.txt_display.SetFocus()
                    ctrl = self.txt_display
            if ctrl is self.txt_display and self.txt_display is not None:
                pos = max(0, int(self._saved_insert or 0))
                end = self.txt_display.GetLastPosition()
                if pos > end:
                    pos = end
                self.txt_display.SetInsertionPoint(pos)
                self.txt_display.SetSelection(pos, pos)
                try:
                    self.txt_display.ShowPosition(pos)
                except Exception:
                    pass
                wx.CallLater(50, self._kick_text_caret, pos)
            elif ctrl is not None:
                try:
                    sel = ctrl.GetSelection()
                    if sel != wx.NOT_FOUND:
                        ctrl.SetSelection(sel)
                except Exception:
                    pass
                try:
                    ctrl.SetFocus()
                except Exception:
                    pass
        except Exception:
            pass
        finally:
            def _clear_restore_guard():
                self._reader_restoring_focus = False

            try:
                wx.CallLater(250, _clear_restore_guard)
            except Exception:
                self._reader_restoring_focus = False

    def _on_reader_activate(self, event):
        if event.GetActive():
            # Solo al rientro (dopo una disattivazione), non alla prima apertura:
            # Raise+SetFocus a ogni Activate faceva ripartire il titolo NVDA in loop.
            if getattr(self, "_reader_restoring_focus", False):
                event.Skip()
                return
            if getattr(self, "_reader_had_deactivate", False):
                self._reader_had_deactivate = False
                wx.CallLater(100, self._restore_reader_focus)
        else:
            self._reader_had_deactivate = True
            self._remember_text_pos()
        event.Skip()

    def _on_reader_iconize(self, event):
        if event.IsIconized():
            self._remember_text_pos()
        else:
            wx.CallLater(220, self._restore_reader_focus)
        event.Skip()

    def on_find(self, event=None):
        dlg = wx.TextEntryDialog(
            self,
            "Parola o frase da cercare nel testo del documento:\n"
            "(OK = prossima occorrenza dalla posizione del cursore; F3 ripete)",
            "Cerca nel testo",
            self._find_needle or "",
        )
        try:
            if dlg.ShowModal() != wx.ID_OK:
                return
            needle = (dlg.GetValue() or "").strip()
        finally:
            dlg.Destroy()
        self._ignore_enter_until = time.monotonic() + 0.4
        try:
            self.txt_display.SetFocus()
        except Exception:
            pass
        if not needle:
            rtad_speak("Ricerca annullata.")
            return
        self._find_needle = needle
        if not self._find_in_text(needle, forward=True, from_start=False):
            rtad_speak(f"Nessuna occorrenza di «{needle}».")

    def _find_in_text(self, needle, forward=True, from_start=False):
        content = self.txt_display.GetValue() or ""
        if not needle or not content:
            return False
        needle_l = needle.lower()
        content_l = content.lower()
        sel_start, sel_end = self.txt_display.GetSelection()
        if from_start:
            pos = 0
        elif forward:
            pos = sel_end if sel_end > sel_start else self.txt_display.GetInsertionPoint()
            if sel_end > sel_start and content[sel_start:sel_end].lower() == needle_l:
                pos = sel_end
        else:
            pos = sel_start if sel_end > sel_start else self.txt_display.GetInsertionPoint()
            if sel_end > sel_start and content[sel_start:sel_end].lower() == needle_l:
                pos = sel_start
        if forward:
            p = content_l.find(needle_l, pos)
            if p < 0:
                p = content_l.find(needle_l)  # wrap
            if p < 0:
                return False
        else:
            p = content_l.rfind(needle_l, 0, max(0, pos))
            if p < 0:
                p = content_l.rfind(needle_l)  # wrap
            if p < 0:
                return False
        self._select_in_text(
            p, p + len(needle), announce=f"Trovato: {content[p:p + len(needle)]}"
        )
        return True

    def on_find_next(self, event=None):
        if not self._find_needle:
            self.on_find()
            return
        if not self._find_in_text(self._find_needle, forward=True):
            rtad_speak(f"Nessuna altra occorrenza di «{self._find_needle}».")

    def on_find_prev(self, event=None):
        if not self._find_needle:
            self.on_find()
            return
        if not self._find_in_text(self._find_needle, forward=False):
            rtad_speak(f"Nessuna altra occorrenza di «{self._find_needle}».")

    def on_next_heading(self, event=None):
        self._goto_heading(forward=True)

    def on_prev_heading(self, event=None):
        self._goto_heading(forward=False)

    def _goto_heading(self, forward=True):
        content = self.txt_display.GetValue() or ""
        matches = list(self._HEADING_MARK_RE.finditer(content))
        if not matches:
            rtad_speak("Nessun titolo [H] nel testo.")
            return
        pos = self.txt_display.GetInsertionPoint()
        sel_start, sel_end = self.txt_display.GetSelection()
        if sel_end > sel_start:
            pos = sel_start
        chosen = None
        if forward:
            for m in matches:
                if m.start() > pos:
                    chosen = m
                    break
            if chosen is None:
                chosen = matches[0]
        else:
            for m in reversed(matches):
                if m.start() < pos:
                    chosen = m
                    break
            if chosen is None:
                chosen = matches[-1]
        level = chosen.group(1)
        title = (chosen.group(2) or "").strip() or f"H{level}"
        line_end = content.find("\n", chosen.start())
        if line_end < 0:
            line_end = chosen.end()
        self._select_in_text(
            chosen.start(),
            line_end,
            announce=f"Titolo livello {level}: {title}",
        )

    def on_edit_office(self, event=None):
        """Apre Word, RTF, DOC o ODT nell'editor. Il file resta com'è finché non salvi."""
        if not self.file_path or not os.path.isfile(self.file_path) or rtad_textedit is None:
            rtad_speak("File non disponibile.")
            return
        rtad_textedit.open_editor(self, rtad_speak, self.file_path)

    def on_open_external(self, event=None):
        """Apre il file con l'app predefinita Windows (azione secondaria).

        Word, RTF e simili: una copia in sola lettura. Il file di partenza resta.
        La modifica del testo è Apri e modifica testo.
        """
        if not self.file_path or not os.path.isfile(self.file_path):
            rtad_speak("File non disponibile.")
            return
        if rtad_textedit is not None and rtad_textedit.is_office_readonly(self.file_path):
            _ok, msg = rtad_textedit.open_readonly_default(self.file_path)
            try:
                if self.lbl_ext_status is not None:
                    self.lbl_ext_status.SetLabel(msg)
                    self.lbl_ext_status.Wrap(720)
            except Exception:
                pass
            rtad_speak(msg)
            return
        try:
            os.startfile(self.file_path)
            rtad_speak(
                f"Aperto con l'app predefinita: {os.path.basename(self.file_path)}"
            )
        except Exception as e:
            rtad_speak(f"Apertura esterna non riuscita: {e}")

    def on_translate(self, event=None):
        start_frame_translation(self, rtad_speak)

    def on_ask_gemini(self, event=None):
        open_gemini_chat(
            "document",
            self.file_path,
            struct=self.struct,
            displayed=self.txt_display.GetValue(),
            parent=self,
        )

    def on_copy(self, event=None):
        text = self.txt_display.GetValue()
        if wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(text))
            wx.TheClipboard.Close()
            rtad_speak("Testo copiato negli appunti.")
        else:
            rtad_speak("Impossibile aprire gli appunti.")

    def _say_saved(self, sentence):
        """La riga è subito a schermo. La voce aspetta quattro decimi.

        rtad_speak parte già dopo quattro decimi: la chiusura di Salva
        rimette il focus sul pulsante e ne dice il nome. Quel nome copre
        «salvato in» se la frase parte subito.
        """
        sentence = (sentence or "").strip()
        if not sentence:
            return
        try:
            if self.lbl_save_result is not None:
                self.lbl_save_result.SetLabel(sentence)
                self.lbl_save_result.Wrap(720)
                self.Layout()
        except Exception:
            pass
        rtad_speak(sentence)

    def on_save_text(self, event=None):
        text = self.txt_display.GetValue() or ""
        if not text.strip():
            self._say_saved("Niente da salvare.")
            return
        stem = report_save_stem_for_path(self.file_path)
        default_dir = ""
        if self.file_path:
            cand = os.path.dirname(os.path.abspath(self.file_path))
            if cand and os.path.isdir(cand) and not _looks_like_temp_dir(cand):
                default_dir = cand
        if not default_dir:
            default_dir = load_last_save_dir("document") or os.path.expanduser("~")
        default_file = f"{stem}.rtad.txt"
        try:
            default_file = rtad_chat.free_save_name(default_dir, default_file)
        except Exception:
            pass
        dlg = wx.FileDialog(
            self,
            "Salva testo documento",
            defaultDir=default_dir,
            defaultFile=default_file,
            wildcard="Testo (*.txt)|*.txt|Tutti i file (*.*)|*.*",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        )
        try:
            if dlg.ShowModal() != wx.ID_OK:
                return
            path = _file_dialog_chosen_path(dlg)
        finally:
            dlg.Destroy()
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            save_last_media_report_dir(path)
            save_last_save_dir("document", path)
            self._say_saved(f"Testo salvato in {path}.")
        except Exception as e:
            self._say_saved(f"Salvataggio non riuscito: {e}")

    def on_save_passage(self, event=None):
        """Scrive solo il testo selezionato, accanto al file."""
        if rtad_pdfdoc is None:
            self._show_passage("Modulo PDF e testo non disponibile.")
            return
        try:
            chosen = self.txt_display.GetStringSelection() or ""
        except Exception:
            chosen = ""
        stem = report_save_stem_for_path(self.file_path)
        folder = ""
        if self.file_path:
            cand = os.path.dirname(os.path.abspath(self.file_path))
            if cand and os.path.isdir(cand) and not _looks_like_temp_dir(cand):
                folder = cand
        if not folder:
            folder = load_last_save_dir("document") or os.path.expanduser("~")
        ok, sentence, path = rtad_pdfdoc.save_passage(chosen, folder, stem)
        if ok and path:
            save_last_media_report_dir(path)
            save_last_save_dir("document", path)
        self._show_passage(sentence)

    def _show_passage(self, sentence):
        sentence = (sentence or "").strip()
        if getattr(self, "lbl_passage", None) is not None and sentence:
            self.lbl_passage.SetLabel(sentence)
            try:
                self.lbl_passage.Wrap(720)
            except Exception:
                pass
            try:
                self.Layout()
            except Exception:
                pass
        if sentence:
            rtad_speak(sentence)

    def _show_reading_status(self, sentence, speak=True):
        sentence = (sentence or "").strip()
        if self.lbl_reading is not None and sentence:
            self.lbl_reading.SetLabel(sentence)
            try:
                self.lbl_reading.Wrap(720)
            except Exception:
                pass
            try:
                self.Layout()
            except Exception:
                pass
        if speak and sentence:
            rtad_speak(sentence)

    def _reading_caret(self):
        try:
            start, end = self.txt_display.GetSelection()
        except Exception:
            return 0
        if start != end:
            return min(start, end)
        try:
            return self.txt_display.GetInsertionPoint()
        except Exception:
            return min(start, end)

    def _apply_reading_pos(self, pos, focus=True):
        try:
            if self.txt_display is None:
                return
            end = self.txt_display.GetLastPosition()
            pos = max(0, min(int(pos or 0), end))
            self._saved_insert = pos
            self._last_focus_ctrl = self.txt_display
            if focus:
                self.txt_display.SetFocus()
            self.txt_display.SetInsertionPoint(pos)
            self.txt_display.SetSelection(pos, pos)
            try:
                self.txt_display.ShowPosition(pos)
            except Exception:
                pass
        except Exception:
            pass

    def _reload_reading_list(self, text=None, select_id=None):
        if self.lst_reading is None or rtad_reading_mark is None:
            self._reading_rows = []
            return []
        if text is None and self.txt_display is not None:
            text = self.txt_display.GetValue() or ""
        text = text or ""
        self.lst_reading.Clear()
        self._reading_rows = []
        if not (self.file_path or "").strip():
            self.lst_reading.Append(rtad_reading_mark.MSG_NOFILE)
            self.lst_reading.SetSelection(0)
            return []
        group = rtad_reading_mark.get_group(CONFIG_DIR, self.file_path)
        rows = rtad_reading_mark.describe_items(text, group)
        if not rows:
            self.lst_reading.Append(rtad_reading_mark.MSG_NONE)
            self.lst_reading.SetSelection(0)
            return []
        want = str(select_id or group.get("resume_id") or "")
        selected = 0
        for index, row in enumerate(rows):
            self.lst_reading.Append(row["label"])
            if row["id"] == want:
                selected = index
        self._reading_rows = rows
        self.lst_reading.SetSelection(selected)
        return rows

    def _arm_reading_resume(self, text):
        rows = self._reading_rows or []
        chosen = None
        for row in rows:
            if row.get("resume"):
                chosen = row
                break
        if chosen is None and rows:
            chosen = rows[-1]
        if not chosen or chosen.get("kind") == "empty":
            return
        self._pending_reading_pos = chosen["pos"]
        self._saved_insert = chosen["pos"]
        sentence = rtad_reading_mark.resume_sentence(
            chosen["kind"],
            text or "",
            chosen["pos"],
            chosen["index"],
            chosen["total"],
        )
        self._reading_sentence = sentence
        if self.lbl_reading is not None:
            self.lbl_reading.SetLabel(sentence)

    def _selected_reading_row(self):
        rows = self._reading_rows or []
        if not rows or self.lst_reading is None:
            return None
        sel = self.lst_reading.GetSelection()
        if sel == wx.NOT_FOUND or sel < 0 or sel >= len(rows):
            return None
        return rows[sel]

    def on_reading_mark_activate(self, event=None):
        if rtad_reading_mark is None:
            return
        if not (self.file_path or "").strip():
            self._show_reading_status(rtad_reading_mark.MSG_NOFILE)
            return
        row = self._selected_reading_row()
        if row is None:
            self._show_reading_status(rtad_reading_mark.MSG_NONE)
            return
        try:
            rtad_reading_mark.touch_resume(CONFIG_DIR, self.file_path, row["id"])
        except Exception:
            pass
        self._apply_reading_pos(row["pos"])
        text = self.txt_display.GetValue() or ""
        self._show_reading_status(
            rtad_reading_mark.resume_sentence(
                row["kind"], text, row["pos"], row["index"], row["total"]
            )
        )

    def on_save_reading_mark(self, event=None):
        if rtad_reading_mark is None:
            return
        if not (self.file_path or "").strip():
            self._show_reading_status(rtad_reading_mark.MSG_NOFILE)
            return
        text = self.txt_display.GetValue() or ""
        if not text.strip():
            self._show_reading_status(rtad_reading_mark.MSG_EMPTY)
            return
        pos = self._reading_caret()
        try:
            result = rtad_reading_mark.add_mark(CONFIG_DIR, self.file_path, text, pos)
        except Exception:
            self._show_reading_status("Segnalibro di lettura non salvato.")
            return
        status = result.get("status")
        if status == "full":
            self._show_reading_status(rtad_reading_mark.MSG_FULL)
            return
        item = result.get("item") or {}
        self._reload_reading_list(text, select_id=item.get("id"))
        self._saved_insert = pos
        excerpt = rtad_reading_mark.excerpt_at(text, pos)
        self._show_reading_status(
            rtad_reading_mark.saved_sentence(
                result.get("total") or 0,
                excerpt,
                already=(status == "already"),
            )
        )

    def on_resume_reading_mark(self, event=None):
        if rtad_reading_mark is None:
            return
        if not (self.file_path or "").strip():
            self._show_reading_status(rtad_reading_mark.MSG_NOFILE)
            return
        text = self.txt_display.GetValue() or ""
        rows = self._reload_reading_list(text)
        chosen = None
        for row in rows:
            if row.get("resume"):
                chosen = row
                break
        if chosen is None:
            self._show_reading_status(rtad_reading_mark.MSG_NONE)
            return
        self._apply_reading_pos(chosen["pos"])
        self._show_reading_status(
            rtad_reading_mark.resume_sentence(
                chosen["kind"], text, chosen["pos"], chosen["index"], chosen["total"]
            )
        )

    def on_delete_reading_mark(self, event=None):
        if rtad_reading_mark is None:
            return
        if not (self.file_path or "").strip():
            self._show_reading_status(rtad_reading_mark.MSG_NOFILE)
            return
        row = self._selected_reading_row()
        if row is None:
            self._show_reading_status(rtad_reading_mark.MSG_NONE)
            return
        try:
            remaining = rtad_reading_mark.delete_item(
                CONFIG_DIR, self.file_path, row["id"]
            )
        except Exception:
            remaining = -1
        if remaining < 0:
            self._show_reading_status(rtad_reading_mark.MSG_NONE)
            return
        self._reload_reading_list(self.txt_display.GetValue() or "")
        self._show_reading_status(
            rtad_reading_mark.removed_sentence(remaining, row.get("excerpt") or "")
        )

    def on_edit_report(self, event=None):
        path = self.file_path or ""
        if rtad_textedit is None or not path or not os.path.isfile(path):
            phrase = "File non trovato. Il resoconto resta com'è."
            try:
                self.lbl_summary.SetLabel(phrase)
                self.lbl_summary.Wrap(720)
            except Exception:
                pass
            rtad_speak(phrase)
            return
        phrase = rtad_textedit.MSG_EDIT_REPORT
        try:
            self.lbl_summary.SetLabel(phrase)
            self.lbl_summary.Wrap(720)
        except Exception:
            pass
        target = os.path.normpath(path)
        existed = False
        for frame in list(rtad_textedit._frames):
            try:
                if frame and getattr(frame, "path", "") == target:
                    existed = True
                    break
            except Exception:
                continue
        frame = rtad_textedit.open_editor(
            self, lambda m: speak_accessible(m, force=True), path
        )
        if existed and frame is not None:
            frame._say(phrase)

    def on_open_glossary(self, event=None):
        phrase = ""
        for win in wx.GetTopLevelWindows():
            fn = getattr(win, "on_transcript_glossary", None)
            if not callable(fn) or win is self:
                continue
            phrase = fn(parent=self) or ""
            break
        else:
            phrase = (
                "Glossario non disponibile. "
                "Resta in Strumenti, voce Glossario trascrizioni."
            )
            rtad_speak(phrase)
        phrase = (phrase or "").strip()
        if not phrase:
            return
        try:
            self.lbl_summary.SetLabel(phrase)
            self.lbl_summary.Wrap(720)
        except Exception:
            pass

    def on_char_hook(self, event):
        key = event.GetKeyCode()
        if key == wx.WXK_ESCAPE:
            self.Close()
            return
        if (
            event.ControlDown()
            and not event.AltDown()
            and not event.ShiftDown()
            and key in (ord("T"), ord("t"))
            and rtad_textedit is not None
        ):
            rtad_textedit.open_editor(
                self, lambda m: speak_accessible(m, force=True), ""
            )
            return
        if event.ControlDown() and not event.AltDown():
            if key in (ord("b"), ord("B")):
                if event.ShiftDown():
                    self.on_resume_reading_mark()
                else:
                    self.on_save_reading_mark()
                return
            if key in (ord("f"), ord("F")):
                self.on_find()
                return
            if key in (ord("h"), ord("H")):
                if event.ShiftDown():
                    self.on_prev_heading()
                else:
                    self.on_next_heading()
                return
        if key == wx.WXK_F3:
            if event.ShiftDown():
                self.on_find_prev()
            else:
                self.on_find_next()
            return
        if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            if time.monotonic() < float(self._ignore_enter_until or 0):
                return
            focused = self.FindFocus()
            if self.lst_reading is not None and focused is self.lst_reading:
                self.on_reading_mark_activate()
                return
            if self.lst_links is not None and focused is self.lst_links:
                self.on_link_activate()
                return
            if self.lst_outline is not None and focused is self.lst_outline:
                self.on_outline_activate()
                return
            if self.txt_page_figure is not None and focused is self.txt_page_figure:
                self.on_page_figure()
                return
            if self.lst_pdf_figures is not None and focused is self.lst_pdf_figures:
                self.on_pdf_figure()
                return
            if getattr(self, "btn_print_pdf", None) is not None and focused is self.btn_print_pdf:
                self.on_print_pdf()
                return
            if (
                getattr(self, "btn_print_choice", None) is not None
                and focused is self.btn_print_choice
            ):
                self.on_print_pdf_choice()
                return
        if (
            event.AltDown()
            and not event.ControlDown()
            and not event.ShiftDown()
            and getattr(self, "btn_print_pdf", None) is not None
        ):
            if key in (ord("Y"), ord("y")):
                self.on_print_pdf()
                return
            if key in (ord("J"), ord("j")):
                self.on_print_pdf_choice()
                return
        event.Skip()


class WhatsNewFrame(wx.Frame):
    def __init__(self, parent):
        super(WhatsNewFrame, self).__init__(
            parent,
            title=f"Novità della Versione {APP_VERSION}",
            size=(700, 500),
            style=wx.DEFAULT_FRAME_STYLE,
        )

        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        text_content = (
            f"Benvenuto nella versione {APP_VERSION} dell'Add-on per NVDA!\n\n"
            "Ecco le principali novità di questo aggiornamento:\n"
            "--------------------------------------------------\n"
            "• Nel registratore audio, Registrazione programmata: data, ora di inizio e ora di fine, in ore, minuti e secondi. La durata la calcola RTAD. Spazio sulla casella Ogni giorno, o un clic, la accende o la spegne. Invio sul pulsante Programma, o un clic, la mette in elenco e in attesa. Si possono mettere più programmazioni. L'elenco le mostra. Il riepilogo dice ciò che è già avvenuto, quella in corso e ciò che è ancora in attesa. Se c'è già qualcosa in elenco, dopo dice solo: Per aggiungerne un'altra. Completa data, ora di inizio e ora di fine. In attesa, lo Stato dice quanto manca alla prossima, e si aggiorna da solo. Alt+P, oppure la lettera S, oppure un clic sullo Stato, lo dice a voce. All'ora detta parte da sola. All'ora di fine ferma e salva, senza la finestra Salva. A schermo e a voce: «Audio salvato in …», con tutto il percorso. Nella Standalone la voce parte dopo quattro decimi di secondo. Le registrazioni programmate si chiamano Prima Programmazione, Seconda Programmazione, e così via, nell'ordine in cui si salvano. Poi la data e l'ora. Il conto riparte ogni giorno. Il Nome del file vale per la registrazione a mano. Poi chiede se ascoltare subito. La domanda dice il nome e il percorso di quel file. Invio su Ascolta subito, o un clic, apre il file nel riproduttore. Invio su Dopo, o un clic, resta sul registratore. Invio su Chiudi, o un clic, chiude questa domanda. Esc chiude questa domanda. Il file resta salvato. Se finisce un'altra registrazione, si apre un'altra domanda, con il nome e il percorso di quel file. La domanda di prima resta aperta. Le programmazioni in attesa restano anche se chiudi RTAD o riavvii Windows. Alla riapertura RTAD le riprende. La Standalone deve essere aperta all'ora detta. Nell'Add-on NVDA deve essere aperto. Se Ogni giorno è acceso, dopo il salvataggio la stessa programmazione torna per il giorno dopo. Se chiudi solo il registratore, Invio su Lascia in attesa e chiudi, o un clic, lascia l'attesa. Il salvataggio lungo ha il tempo che serve, più dei 10 minuti di prima. Il file temporaneo può andare oltre le 6 ore. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.3. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.33: Se il commento di un post è una sola emoji, come 🫂 o 🎯, il nome del file è quell'emoji. Prima un testo di un carattere restava il nome dell'indirizzo, e a schermo e a voce: «La pagina non consegna il testo del post. Il nome resta quello dell'indirizzo.» Vale per Salva immagine e per il video. I due post di prova sono https://x.com/ilbianconerocom/status/2134381744115872037 (commento 🫂) e https://x.com/juventusfc/status/2134423545513951557 (commento 🎯). Un nome di sito o un invito ad accedere non diventa il nome. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.33: In Strumenti, Invio sulla voce Registratore audio, o un clic, apre la finestra. Da dove: Microfono, oppure Ciò che senti, come la dettatura. Ciò che senti usa il Missaggio stereo degli altoparlanti, non le cuffie. Il microfono, gli altoparlanti o le cuffie si scelgono nell'elenco Dispositivo. Formato: MP3 è già scelto. Freccia su e freccia giù scelgono anche M4A, WAV, FLAC, OGG, Opus o WMA. Per un formato diverso da WAV serve ffmpeg. Alt+O, oppure Invio sul pulsante Registra, o un clic, inizia. In registrazione il pulsante Pausa è già pronto, in cima. Spazio, oppure Invio su Pausa, o un clic, mette in pausa. Un Tab porta a Ferma. In pausa il pulsante è Riprendi: Spazio, Invio, o un clic, riparte. In pausa, Da dove e Dispositivo restano disponibili. Freccia su e freccia giù, oppure un clic, cambiano il microfono, Ciò che senti, o il dispositivo. Riprendi continua la stessa registrazione da lì. Mentre registri, senza pausa, Da dove e Dispositivo restano fermi. Pausa non apre il salvataggio. Invio su Ferma, un doppio clic, o un clic, ferma del tutto e apre la finestra per salvare. Mentre registri, le altre finestre di RTAD restano utilizzabili. Dopo il salvataggio il registratore resta aperto e i pulsanti restano. Il riproduttore può restare aperto. Se la finestra è ridotta a icona, Alt+Tab, oppure Invio sull'icona Registratore audio, o un clic, la riporta. Invio su Registra, o un clic, inizia un'altra registrazione. La lettera S, o un clic sullo Stato, dice il tempo. Invio sul pulsante Metti segnalibro, o un clic, salva il punto. Pausa e Ferma non lo creano. Alt+X, oppure Invio su Salva, o un clic, scrive il file. A schermo, subito: «Audio salvato in …», con tutto il percorso. Nella Standalone la voce parte dopo quattro decimi di secondo. Se quel nome c'è già, la finestra propone nome (1). Il nome resta entro 255 caratteri. La cartella è l'ultima usata dal registratore. Al salvataggio il livello sale verso -1 dB, dal microfono e da Ciò che senti, senza arrivare al taglio. Poi chiede se ascoltare subito. Invio su Ascolta subito, o un clic, apre il file nel riproduttore. Invio su Dopo, o un clic, resta sul registratore. Invio su Chiudi, o un clic, chiude la domanda. Esc resta sul registratore. Il file resta salvato e in elenco. La dettatura resta quella che scrive il testo. Nella Standalone installata, in Esplora file, sul vuoto o su una cartella: Registra con RTAD. Invia a ha Registratore RTAD. Portable e Add-on: niente menu di Esplora file automatico. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.32: Dalla notte tra il 18 e il 19 dicembre 2026 la pagina normale di un post di X non consegna più la foto. Con Ctrl+Alt+V, o Descrivi da URL, si incolla l'indirizzo del post. RTAD chiede la pagina come l'anteprima di un link. Le foto tornano, fino a 40, con le caselle, come dalla 2.0.3. Spazio sulla casella, o un clic, accende o spegne. Invio sul pulsante Scarica e descrivi, o un clic, prende le selezionate. Il nome del file è il commento del post, anche se è corto, come dalla 2.0.31. Un post con solo il video consegna anche la copertina, l'immagine che si vede accanto al video. A schermo e a voce: «Il post ha un video e un'immagine. L'indirizzo resta in elenco, come per un video: dopo lo scarico il menu del tasto applicazioni o del tasto destro ha tutte le voci, compreso Audio/video e Tutto sull'audio/video. Ora la descrizione dell'immagine.» Se il post non ha una foto sua né la copertina del video, e la pagina consegna l'immagine del collegamento, si prende quella. Se la pagina non consegna ancora la foto, a schermo e a voce: «La pagina non consegna un'immagine.» L'indirizzo resta in elenco. Il nome del video è il commento intero. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Salva immagine, Salva video, Salva audio e gli altri scarichi: se quel nome c'è già nella cartella, la finestra propone nome (1), poi (2). Vale anche quando un'immagine o un video nuovo torna con lo stesso nome. Invio sul pulsante Salva immagine, Salva video o Salva audio, o un clic, salva con il nome proposto. Si può ancora scrivere il nome di prima e sostituirlo. Se il nome ha già (1), il successivo è (2). Il testo resta accanto al file appena salvato. Nella finestra: «Se quel nome c'è già, la finestra propone nome (1). Si può ancora scrivere il nome di prima e sostituirlo.» Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.31: Se la pagina di un post consegna un testo corto, come «#RomaJuve 🔜», il nome del file è quel testo. Prima un testo più corto di 12 caratteri restava il nome dell'indirizzo. Un nome di sito o un invito ad accedere non diventa il nome. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.31: Nell'editor, la prima volta che riapri un testo già salvato e, con Ctrl+Fine, sei già in fondo, Invio va a capo. Prima il primo Invio restava fermo e il secondo andava a capo. In mezzo al testo Invio va a capo, come già fa. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.31: Nel lettore PDF, se la pagina non ha un testo suo, a schermo e a voce: «Questa pagina non ha un testo suo. Invio sul pulsante Leggi le parole, o un clic, mette nel lettore le parole del disegno.» Le parole stanno nel riquadro: Cerca nel testo le trova, Copia testo le copia, il punto di lettura ci si può posare. Se accanto al PDF c'è già nome-pagina-N.rtad.txt, si usano quelle parole, senza rileggere il disegno. Se la pagina ha già un testo suo, si sente «Questa pagina ha già un testo suo.» Il pulsante non ha una lettera Alt. L'elenco Figure del PDF resta quello della 2.0.21. Il PDF sul disco resta com'è. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.31: In Scrivi nel PDF, la casella compare sulla riga dov'è il quadrato. Sul reso del 28/11, la casella a metà pagina accanto ai 30 euro, Spazio sulla riga la accende o la spegne, e un clic sulla casella fa la stessa cosa. A schermo e a voce: «Casella accesa, accanto a «…».» oppure «Casella spenta, accanto a «…».» Nella 2.0.13 restava spenta, perché il nome del campo non è quella riga. Una casella già accesa dalla 2.0.13, accanto alla sua frase, resta così. Un quadrato lontano da ogni riga non compare. Il file di partenza resta com'è. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.31: Nel lettore PDF, se la pagina è una tabella, a schermo e a voce: «Questa pagina è una tabella. Invio sul pulsante Leggi le righe, o un clic, legge le righe.» La prima riga è l'intestazione, poi ogni riga con le colonne separate da « | ». Cerca nel testo trova una cella. Salva testo scrive quelle righe. Se le parole non stanno in colonne, si sente «Questa pagina non è una tabella.» Il pulsante non ha una lettera Alt e sta accanto a Leggi le parole. Il PDF sul disco resta com'è. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.31: Nel lettore PDF, Invio sul pulsante Salva testo, o un clic, scrive il testo del riquadro. A schermo, subito: «Testo salvato in …», con tutto il percorso. La voce parte dopo quattro decimi di secondo, nella Standalone e nell'Add-on, così il nome del pulsante non la copre. Se quel nome c'è già, la finestra propone nome (1).rtad.txt. Si può ancora scrivere il nome di prima e sostituirlo. Vale anche per le parole messe nel lettore da Leggi le parole e da Leggi le righe. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.30: Nel lettore PDF, se il file ha una pagina sola, il campo Pagina mostra già 1. A schermo e a voce: «Questo PDF ha una pagina sola. Invio sul pulsante Figura di questa pagina, o un clic, apre il disegno. Il numero è già 1.» Se si scrive un altro numero, si sente che quella pagina non è nel file. Con più pagine si scrive il numero, oppure si sceglie una sezione che indica la pagina, come dalla 2.0.10. Se il sommario indica una pagina di un volume e questo file ne ha una sola, si apre la 1. L'elenco Figure del PDF resta quello della 2.0.21. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.29: Nel lettore di pagina, se il file è un .html o uno .htm sul disco, Invio sul pulsante Modifica il testo com'è, o un clic, apre quel file nell'editor, con i tag. Il lettore resta aperto e non scrive il file. Nell'editor, Invio su Salva, o un clic, oppure Ctrl+S, scrive il file. Poi, nel lettore, Invio su Ricarica, o un clic, mostra il testo nuovo. Il pulsante non ha una lettera Alt. Una pagina Internet, un capitolo EPUB, il corpo di un messaggio e un articolo di un feed non hanno questo pulsante: i loro link si aprono già nel lettore, con Invio o con un doppio clic. Un link che è un altro .html sul disco, una volta aperto, ha il pulsante. Invio sul file .html nell'elenco, o un doppio clic, resta il lettore di pagina. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.28: Con più finestre dello stesso tipo, per esempio più editor, più lettori di pagina o più riproduttori, Ctrl+Tab passa alla successiva. Ctrl+Maiusc+Tab torna alla precedente. Vale solo mentre sei già in RTAD. A schermo, nel titolo della finestra, e a voce, si legge il nome e quante sono, per esempio «Editor di testo — nome — 2 di 3.». Se ce n'è una sola, si sente «C'è solo questa finestra.» Un clic sulla finestra, o sulla sua icona nella barra di Windows, porta davanti quella. Alt+Tab resta quello di Windows. Dalla finestra principale, da un editor e dal lettore del documento, Ctrl+T resta l'editor vuoto. Ctrl+Tab non è Ctrl+T e non è Alt+Tab. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.28: Dalla finestra in cui stai, Ctrl+T apre un'altra finestra vuota dello stesso tipo. Invio sulla stessa voce in Strumenti, o un clic, fa la stessa cosa. Vale per il riproduttore, Taglia e unisci audio/video, Taglia e unisci immagini, Converti audio e video, PDF e testo, Scrivi nel PDF e Confronta file. Quella in cui stai resta com'è. Nel riproduttore, quello che suonava va in pausa. In Converti, Alt+T resta Converti tutti. In Taglia e unisci audio/video, Alt+T resta Tieni. In Taglia e unisci immagini, Alt+T resta Tieni questo taglio. In PDF e testo, Alt+T resta Tieni queste pagine. Ctrl+T non è Alt+T. Nella dettatura, Ctrl+T dice «La dettatura è già aperta.» La fotocamera resta da sola, finché la si chiude. Tutto sull'audio/video e Tutto sull'immagine si avviano una alla volta: finché scegli, le altre finestre aspettano; dopo Avvia la principale torna libera, e una seconda analisi dice «Analisi già in corso. Attendi il risultato, poi potrai avviarne un'altra.» Alt+T, sulla finestra principale, resta Tutto il PC. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.28: In Confronta file, Alt+C chiude. Alt+C, oppure Invio sul pulsante Chiudi, o un clic, chiude. Anche Esc chiude. Alt+O, oppure Invio sul pulsante Confronta, o un clic, confronta. Nella scelta dei file, Alt+C cambia cartella: lì non chiude. Alt+C non è Alt+O. Alt+A aggiunge e Alt+L toglie, come prima. Copia non ha una lettera: Invio sul pulsante, o un clic. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.27: Nel lettore di pagina, il testo dice i titoli, il grassetto e gli elenchi, a schermo e a voce. Un titolo è «Titolo 1.» con il suo livello, poi le parole. Un grassetto è «grassetto:» e le parole. Un elenco è «Elenco.» e ogni riga «Voce.». Un elenco numerato è «Elenco numerato.» e le righe 1., 2., 3. Vale per una pagina Internet, un file .html sul disco, un capitolo EPUB, il corpo HTML di un messaggio e un articolo di un feed. Invio sul file .html, o un clic, non apre l'editor. Il tetto della pagina è 8 MB. Sopra, si sente «La pagina supera 8 MB. Aprila nel browser di Windows.» Le parti che il sito disegna solo dopo restano in quel browser. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.26: Invio su una voce, o un clic, apre la finestra e la porta in primo piano una volta. Il focus va sul primo controllo, e solo se non c'è già una domanda. Vale per l'editor, le immagini, i file, l'audio e il video, e per le altre finestre di lavoro. Il ritorno sulla chat resta com'è. Lo scarico e la stampa, che si aggiornano da soli, non si alzano. Se a scarico finito un'altra finestra trattiene il resoconto, si sente «Il resoconto è dietro. Alt+Tab, o un clic sulla barra che lampeggia, lo porta davanti.» La stessa frase resta scritta nel resoconto. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.26: Nel resoconto di audio, video e immagini, Invio sul pulsante Modifica testo, o un clic, apre quel testo nell'editor. Qui non si scrive. Invio sul pulsante Glossario, o un clic, apre Glossario trascrizioni, lo stesso di Strumenti. Una correzione nel glossario vale per le prossime trascrizioni. Una nota solo in questo testo resta nel file, quando salvi nell'editor. Questo resoconto resta com'è finché non lo riapri. I due pulsanti non hanno una lettera Alt. Nel lettore del file .rtad.txt questi pulsanti c'erano già dalla 2.0.23. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.26: Nel riproduttore, la lettera B, o un clic sulla scheda, dice il nome del file, sempre. Se nel file ci sono titolo e autore, li dice anche. Non dice «Cerco il brano.» da sola. Invio sul pulsante Riconosci il brano, o un clic, prova a dire titolo e autore, se ci sono la chiave AcoustID, fpcalc e la rete. Di solito resta spento. Il pulsante non ha una lettera Alt. La lettera S, o un clic sullo stato, dice il punto in cui sei e il nome del file. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.26: Nel riproduttore, Invio sul pulsante Metti segnalibro, o un clic, salva il punto in cui sei. Pausa e Ferma non lo creano da soli. Si può mettere mentre ascolti, in pausa, o dopo Ferma. L'ascolto, se è in corso, non si interrompe. I segnalibri restano se chiudi e esci. Dopo Ferma, Invio su Riprendi, o un clic, riparte da quel punto. Il pulsante non ha una lettera Alt. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.25: Aprendo un file che c'è già, testo o Word, RTF, DOC, ODT, la cartella proposta è quella del file. Invio su Sfoglia, o un clic, ne propone un'altra. L'ultima cartella ricordata resta il punto di partenza per un file nuovo e per Salva con nome senza un file sotto. Salvare sul posto non la sostituisce. Salvare in un'altra cartella sì. Immagini, audio, video e dettatura tengono le loro cartelle. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.25: In chat, Invio su un file .eml, o un clic, lo allega. Gemini riceve il testo del messaggio, intestazioni e corpo, come nel lettore. Non il MIME grezzo. Se non c'è testo, si dice «non c'è testo da leggere.» Non entrano le caselle Thunderbird senza estensione, i file .mbox interi e i .msg di Outlook. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.25: Tutti i file, nel nome. Nell'elenco Estensione, la voce Tutti i file si sceglie con le frecce, o con un clic. Salvando, il nome può finire con l'estensione scritta, anche .html o .htm. Si salva il testo, con i tag. Il .html e lo .htm aperti dall'elenco restano il lettore di pagina: Invio sul file non apre l'editor. I resoconti .rtad.txt e .chat.txt restano nel lettore. Esegui resta solo su .cmd, .bat, .ps1 e .py. L'elenco delle estensioni non guadagna una voce HTML. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.24: Modifica Word, RTF, DOC e ODT nell'editor, come i file di testo. Invio sul file, o un doppio clic con RTAD predefinito, li apre qui. Nel menu del risultato, Invio sulla voce Apri e modifica testo, o un clic, fa la stessa cosa. La cartella è in vista e ricorda l'ultima usata. Invio su Sfoglia, o un clic, ne sceglie un'altra. Il nome resta entro 255 caratteri: se è più lungo, lo Stato dice «Il nome resta entro 255 caratteri.» Invio su Salva, o un clic, oppure Ctrl+S, scrive in quella cartella. Se il file c'è già, si può salvare lì. Invio su Salva con nome, o un clic, cambia nome e cartella e scrive una copia. La codifica non si sceglie. Il file di partenza resta com'è finché non salvi su quel percorso. Un vecchio .doc si salva come .docx accanto; il .doc resta com'è. Se chiudi il programma e un testo è cambiato, anche uno solo, la domanda chiede: Salva e chiudi, Non salvare, oppure Annulla. Se sono più di uno, li elenca tutti, poi si chiede uno per uno. Invio sul pulsante, o un clic. Stili, link, allineamento e giustificazione non sono il Word completo: al salvataggio i paragrafi si riscrivono. L'operatore integrato viene dopo. La voce Apri in sola lettura con l'app predefinita resta a parte: Invio, o un clic, apre una copia e non scrive qui. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.24: Al ritorno sulla chat, dopo Alt+Tab o dopo l'icona, il cursore torna nel campo «La tua domanda», nel punto in cui stavi scrivendo. Le lettere si scrivono subito. Il lettore e la dettatura restano come sono. Se tornando sulla chat NVDA dice riquadro, o le lettere non si scrivono, Tab e poi Maiusc+Tab, oppure prima Maiusc+Tab e poi Tab, rimettono il cursore nel campo della domanda. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.24: Nel lettore PDF, Invio sul pulsante Stampa il PDF, o un clic, oppure Alt+Y, stampa tutto il file, com'è l'originale, con il giro che il PDF ha già. Non si sceglie una pagina. Anche dal menu del risultato, su un PDF, Invio sulla voce Stampa il PDF, o un clic, stampa tutto il file. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale, su un PDF c'è Stampa il PDF. Invio sulla voce, o un clic, stampa tutto il file. Portable e Add-on: niente menu di Esplora file. Il menu dentro RTAD, sull'elenco, resta. Invio sul pulsante Stampa una scelta, o un clic, oppure Alt+J, apre la finestra: si scelgono pagine, sezioni o capitoli, ciò che il file ha davvero. Invio sul pulsante Stampa questa scelta, o un clic, stampa solo quella scelta, dal file originale. Se si chiede qualcosa che non c'è, a voce e a schermo si dice che cosa c'è e che cosa non c'è. Stampa immagine resta la figura, dalla 2.0.10. Il file di partenza resta com'è. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.24: Nel riproduttore, un file di sole parole, lungo e senza titolo né autore nel file, non viene cercato come brano a ogni pausa. La lettera S, oppure un clic sullo Stato, dice il punto in cui sei e il nome del file. Alt+P, o Invio sul pulsante Pausa, o un clic, mette in pausa o riprende: in questa finestra non è lo Stato della finestra principale. In pausa il pulsante diventa Riprendi. La lettera B, o un clic sulla scheda, dice il nome del file e non cerca il brano. Il file di partenza resta com'è. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.23: Ctrl+T apre un editor vuoto, dalla finestra principale, da un editor già aperto e dal lettore del documento. Quello in cui stai resta com'è. Il nuovo dice «Nuovo testo, senza nome.» Invio sulla voce Editor di testo in Strumenti, o un clic, fa la stessa cosa. Alt+T resta Tutto il PC. Ctrl+T non è Alt+T. Esc chiude solo la finestra che ha il focus: se il testo non è cambiato, il file resta com'è; se è cambiato, resta la domanda Salva e chiudi, Non salvare, oppure Annulla. Invio sul pulsante, o un clic. L'applicazione resta aperta. Vale per la Standalone e per l'Add-on.\n"
            "• Un doppio clic su un file .rtad.txt, o su un file .chat.txt, apre il resoconto, con la trascrizione. A schermo e a voce: «Apro il resoconto, con la trascrizione. Il file sul disco resta com'è.» Il file sul disco resta intero. Vale per la Standalone e per l'Add-on.\n"
            "• Nel resoconto, Invio sul pulsante Modifica testo, o un clic, apre quel testo nell'editor. Qui non si scrive. Invio su Salva, o un clic, scrive il file. Se annulli, il file resta com'è. Il resoconto che stai leggendo resta com'è finché non lo riapri. Invio sul pulsante Glossario, o un clic, apre Glossario trascrizioni, lo stesso di Strumenti. I due pulsanti non hanno una lettera Alt. Se chiudi il programma e un editor ha il testo cambiato, la domanda è la stessa di Esc: Salva e chiudi, Non salvare, oppure Annulla. Invio sul pulsante, o un clic. Il nome del file è nella domanda. Salva e chiudi apre nome e cartella, anche se il file c'è già. Il nome si può lasciare o cambiare. Invio su Sfoglia, o un clic, cambia la cartella. Poi Invio, oppure Invio su Salva, o un clic, scrive il file. Annulla resta nel programma. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.22: In Strumenti, Invio sulla voce Editor di testo, o un clic, apre l'editor, come il Blocco note. La finestra principale resta utilizzabile. Puoi tenere aperti due testi. Scrivi nel riquadro. Invio va a capo. Ctrl+Z annulla l'ultima scrittura nel riquadro. La cartella ricorda l'ultima usata. Invio su Sfoglia, o un clic, ne sceglie un'altra. Il nome del file resta entro 255 caratteri: se è più lungo, lo Stato dice «Il nome resta entro 255 caratteri.» Invio su Salva, o un clic, oppure Ctrl+S, scrive in quella cartella, con la codifica e l'estensione scelte. Codifica: UTF-8, UTF-8 con BOM, ANSI (Windows), UTF-16. Se ANSI non tiene un carattere, lo Stato lo dice e il file si salva in UTF-8. Estensione: testo, log, csv, md, ini, cmd, bat, ps1, json, xml, py. Il .html resta il lettore di pagina. I resoconti .rtad.txt e .chat.txt restano nel lettore. Invio sul file, in elenco, lo apre qui e non lo lancia. Invio su Esegui, o un clic, lancia un comando .cmd, .bat, .ps1, oppure uno script .py. Prima chiede. Il pulsante già pronto è Annulla. Tab su Esegui, poi Invio, oppure un clic, lo lancia. Resta aperta la finestra, così leggi l'esito. Invio su Salva con nome, o un clic, porta sul nome: si può cambiare, poi Salva. Il file di prima resta com'è. I punti di lettura sono quelli del lettore, nella cartella comune. Si possono segnare anche prima di salvare: Ctrl+B, oppure Invio su Segna punto di lettura, o un clic. Si scrivono sul file con Salva. Alla riapertura riprendi dall'ultimo. Ctrl+Maiusc+B torna all'ultimo. Nell'elenco, frecce e Invio, oppure un doppio clic, vanno a quel punto. Un clic solo seleziona. Se il nome del file cambia in Windows, i punti restano sul nome di prima. Salva con nome li porta sul nome nuovo. Invio su Copia testo, o un clic, copia il testo. Se c'è una selezione, copia quella. Invio su Incolla, o un clic, incolla gli appunti. Invio su Cerca, o un clic, oppure Ctrl+F, cerca nel testo. F3, oppure Invio su Trova successivo, o un clic, trova la parola dopo. Maiusc+F3, oppure Invio su Trova precedente, o un clic, trova la parola prima. Invio su Stampa, o un clic, oppure Ctrl+P, manda il testo alla stampante predefinita. Puoi scegliere «Microsoft Print to PDF» se serve un PDF. Ctrl+P sulla finestra principale resta la stampa dei risultati. Alt+P legge lo Stato. Due volte di seguito lo copia. Un clic sull'etichetta Stato fa la stessa cosa. Chiudi, se il testo è cambiato, chiede: Salva e chiudi, Non salvare, oppure Annulla. Invio sul pulsante, o un clic. In Strumenti, Imposta RTAD predefinito per i testi e i documenti… apre le app predefinite di Windows: con il Setup installato RTAD compare per i .txt e per i documenti Word e RTF. Il .txt si modifica qui. Word, RTF e simili si aprono in sola lettura: Invio sul pulsante Apri in sola lettura, o un clic, apre una copia con l'app predefinita. Il file di partenza resta com'è. Sempre lo scegli tu. Portable e Add-on aprono le impostazioni e non registrano. Modificarli come Word viene dopo. Vale per la Standalone e per l'Add-on.\n"
            "• Un corso si scarica con Firefox aperto, dalla lezione che stai guardando. Ctrl+Alt+V, oppure incolla, oppure trascina l'indirizzo: «L'indirizzo è in elenco» e lo scarico non parte. Invio sulla voce Audio/video da questo URL, o un clic, apre Tutto sull'audio/video. Lo scarico parte con Invio su Avvia analisi, o un clic. Se il corso ha più lezioni: «Il corso ha più lezioni. In Firefox apri la lezione da scaricare, poi Avvia di nuovo.» Se Firefox non consegna il video: «Il corso non ha consegnato il video. In Firefox la pagina del corso deve essere aperta, poi Autorizza di nuovo.» Chrome, Edge, Brave, Opera e Vivaldi non usano questo metodo. «Contenuto protetto (DRM). Resta non scaricabile.» Annulla resta sulla finestra anche mentre Gemini sale. Nella dettatura, dopo Alt+Tab il focus torna sul controllo dov'eri. Con Pause e punteggiatura, una pausa chiude la frase e una pausa lunga va a capo. Se un tratto non è stato letto, lo Stato lo dice: «Un tratto non è stato letto.» Alt+P lo ridice. A testo finito: «Il testo è arrivato in fondo. L'audio resta finché non salvi.» Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.21: Nel lettore PDF, sotto il pulsante Figura di questa pagina, l'elenco Figure del PDF elenca le figure disegnate nel file, nell'ordine delle pagine. Dopo qualche secondo senti quante ce ne sono, per esempio Figure: 98. Invio o doppio clic sulla riga apre Tutto sull'immagine. Un clic solo seleziona. Salva immagine è il primo pulsante dopo il report, quando arrivi dall'elenco: Invio, con Salva immagine attivo, e un clic salvano la copia accanto al PDF, con nome PDF-pagina-N-figura-M. Salva testo propone lo stesso nome con .rtad.txt. La riga Esito salvataggio e la voce, nella Standalone dopo quattro decimi di secondo, dicono «salvato in» con tutto il percorso. Nell'Add-on la frase è detta subito. Alt+Tab dal lettore torna sull'elenco figure, sul campo Pagina o su Figura di questa pagina, non sul riquadro del testo. Figura di questa pagina resta com'era dalla 2.0.10: pagina intera, Salva testo e Salva immagine accanto al PDF, con Salva testo prima di Salva immagine in quella finestra. Anche la copertina a tavolozza entra nell'elenco, in grigio o a colori. I segni più piccoli di 48 pixel restano fuori: per quelli, e per la pagina intera, resta Figura di questa pagina. Nella finestra Salva della Standalone, l'etichetta Tipo di file sta prima della casella, e Maiusc+Tab dal tipo di file torna sul nome del file. In Strumenti, Imposta RTAD predefinito per i PDF… apre le app predefinite di Windows: con il Setup installato RTAD compare tra le app PDF; Sempre lo scegli tu. Portable e Add-on aprono le impostazioni e non registrano il programma. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.20: In Strumenti, Invio sulla voce Dettatura vocale, o un clic, apre la finestra e la lascia aperta, come il riproduttore e i documenti. La finestra principale resta utilizzabile: mentre il testo finisce di scriversi puoi cercare, leggere e scaricare. Invio sulla voce un'altra volta, o un clic, riporta sulla dettatura già aperta. Ctrl+F porta al campo Cerca nel testo. Invio, o Alt+Y, oppure Invio sul pulsante Trova ancora, o un clic, trova la parola dopo. Alt+Maiusc+Y, oppure Invio sul pulsante Trova precedente, o un clic, trova la parola prima. Alt+Y resta Trova ancora. Alt+Maiusc+Y non è Alt+Y. Ciò che senti prende il Missaggio stereo degli altoparlanti, non le cuffie. La lezione resta sugli altoparlanti. In NVDA imposti l'uscita audio sulle cuffie: i comandi li senti tu, e non entrano nel testo. Non c'è un secondo mixer. Dopo Ferma la registrazione è già chiusa: anche con NVDA sugli altoparlanti, quello che dici da lì in poi non entra. I minuti di attesa sono solo la scrittura del testo, e con la finestra libera li usi per il resto. Salva video ricorda la cartella dei video. Salva audio ricorda la cartella degli audio. Salva immagine ricorda la cartella delle immagini. La dettatura ricorda la sua, e non cambia le altre. Un documento già sul PC propone la cartella del file. Un allegato PDF ricorda la sua. Una conversazione ricorda la sua. Nell'Add-on il microfono si apre senza gli effetti di Windows: la voce di NVDA non prende il posto del parlato. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.19: In Strumenti, Invio sulla voce Dettatura vocale, o un clic, apre la finestra. Nell'elenco Da dove: Microfono, oppure Ciò che senti. Ciò che senti usa il Missaggio stereo: registra ciò che sta suonando, senza prendere gli altoparlanti, così il video può continuare e la lezione si può scrivere mentre la si ascolta. Il microfono si sceglie nell'elenco Dispositivo. Con Ciò che senti quell'elenco non si usa. Ascolta, con Invio o un clic, parte subito. La prima volta Windows chiede il microfono: nell'Add-on compare NVDA, nella Standalone installata il programma. Python lo chiede solo a chi avvia dal sorgente. Dopo Consenti si è già in ascolto. Durante l'ascolto Precisione è spenta e torna dopo Ferma. Whisper non è dentro l'Add-on: sta sul PC, insieme alla Standalone. Se c'è già, non chiede. Se manca, chiede prima di scaricarlo. Nell'elenco Lingua: Italiano, English, oppure Rileva da solo. Parole della lezione, separate da virgole: il modello le tiene presenti. Per esempio irisina, ippocampo, ufficio. Al primo ascolto il campo può restare vuoto: il modello indovina da solo e non lo riempie. Serve quando si riascolta, o quando i termini si sanno già. La casella Pause e punteggiatura, con Spazio o un clic, accende o spegne: una pausa nel parlato chiude la frase, una pausa lunga va a capo. Per correggere una parola: parmigiano = Parmisano. Si cambia solo quella coppia, anche nel testo già scritto: sessuale da sola non diventa testuale. Le coppie stanno nello stesso campo, separate da virgola, punto e virgola o a capo. Il campo è una riga sola. Restano su questo PC per le dettature successive, nella Standalone e nell'Add-on, e non dentro il file salvato. Il tempo dell'avanzamento parte da Ascolta, non è il punto del video. Salva si può premere anche mentre scrive: il file tiene il testo di quel momento, e si salva di nuovo al 100 per cento. La casella Segna l'ora, con Spazio o un clic, mette l'orario all'inizio di un tratto. L'orario parte da quando inizi ad ascoltare e non conta la pausa. Nome del file: il titolo va prima della data, giorno, mese, anno e ora, per esempio Lezione spalla-05-12-2026-1156. Il titolo arriva a 234 caratteri. Data e .txt restano, e il nome intero resta entro i 255 di Windows. Se il campo resta vuoto, il file si chiama Dettatura. Alt+O, oppure Invio sul pulsante Ascolta, o un clic, inizia. Alt+U mette in pausa. Alt+D riprende. Alt+E ferma e chiede: Salva e azzera, oppure Tieni il testo. Invio sul pulsante, o un clic. Salva e azzera lo archivia e il prossimo ascolto parte vuoto. Tieni il testo lo conserva anche se chiudi: alla riapertura resta qui. Esc, oppure Annulla, continua. Nel testo si scrive e si corregge. Ctrl+F porta al campo Cerca nel testo: Invio, o Alt+Y, trova la parola dopo. Alt+X salva il testo. Alt+J copia tutto il testo. Alt+W cancella il testo, dopo la domanda. Avanzamento: la frase e la barra dicono la percentuale. 100 per cento vuol dire che il testo è arrivato dove è arrivato l'audio. Alt+P legge lo Stato e l'avanzamento. Due volte di seguito lo copia e lo rilegge. Un clic sullo Stato, o sull'avanzamento, fa la stessa cosa. Con Ciò che senti, per quel momento la cattura si ferma, così quella voce non entra nel testo. Invio sul pulsante Chiudi, o un clic, chiude. Esc fa lo stesso. Se il testo non è salvato, lo chiede. Nell'elenco Precisione: Veloce, oppure Grande. Veloce pesa circa 487 MB. Grande pesa circa 3 GB e si scarica solo se si dice sì. Se il modello scelto è già sul PC, si usa quello e non si scarica di nuovo. Se manca, si chiede prima. La voce di questo programma, e quella di NVDA, se escono dagli altoparlanti, possono finire nel testo, anche dal microfono. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.18: In Confronta file, un audio o un video si trascrive e poi si confrontano le frasi, come già per i testi dalla 1.8.9. Invio sul pulsante Confronta, o un clic, mostra e dice solo le parti diverse, con il nome del file davanti. Se accanto al file c'è già la trascrizione, si usa quella. Se Whisper è già sul PC, si usa quello. Se c'è la chiave Gemini, a schermo e a voce: «Trascrizione con Gemini di nome. Attendere.» Se non c'è né Whisper né la chiave: «Per confrontare il parlato serve Whisper sul PC, oppure la chiave Gemini, da Strumenti.» e su quel file «Nessun parlato letto.» Un'immagine resta con l'OCR già scelto. Se non ci sono lettere: «Nessun testo letto.» Vale per la Standalone e per l'Add-on.\n"
            "• L'audio o il video scaricati restano finché il resoconto è aperto. Sfoglia, il trascinamento, «Apri con» di un altro file, o una ricerca nuova, non li cancellano. Invio sul pulsante Salva audio, o un clic, e Invio sul pulsante Salva Video, o un clic, li trovano. Quando il resoconto si chiude, se il file non è più in elenco, il temporaneo si toglie. Un documento o un'immagine già sul PC non rientrano: aprirne un altro non li toglie. Vale per la Standalone e per l'Add-on.\n"
            "• Nella Standalone, l'aggiornamento può durare quanto serve. Invio su Sì nella domanda, o un clic, scarica la Portable o il Setup anche se il file è grosso: non si ferma più a due minuti. Se la rete si interrompe, a schermo e a voce: «Errore download.» e il file a metà viene tolto. L'Add-on apre la pagina di download, come prima.\n"
            "• Nella cronologia di Gemini, dopo che la conversazione ha il nome nuovo, se riguarda un'immagine ancora sul PC, una finestra chiede il nome del file. La stessa frase è a schermo e a voce. Invio sul pulsante Il file resta com'è, o un clic, lascia il nome dell'immagine. Invio sul pulsante Il file prende il nome della conversazione, o un clic, rinomina anche il file, nella stessa cartella. Se quel nome c'è già, si aggiunge (1). Esc lascia il nome dell'immagine. Il contenuto della conversazione resta com'è. La stessa finestra si apre anche quando la stessa immagine riprende una conversazione che ha già un nome suo, diverso da quello del file. Invio sul pulsante Salva, o un clic, propone quel nome per il testo della chat. Se il testo della chat ha già quel nome, si aggiunge (1). Vale per la Standalone e per l'Add-on.\n"
            "• In Confronta file, Invio sul pulsante Salva testo, o un clic, propone un nome con i file confrontati, nella cartella del primo file. Con due file: Confronto-nome1-e-nome2. Da tre file in su restano i primi due nomi e si aggiunge e-N: N è quanti file sono. Se i nomi sono lunghi, resta il principio di entrambi. Se quel nome c'è già, si aggiunge (1). Vale per audio, video, immagini e testi, nella Standalone e nell'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.17: Se nel file non ci sono titolo né autore, il servizio può darti titolo e autore, quando quel brano è nel suo catalogo. In Strumenti, Invio sulla voce Chiave AcoustID…, o un clic, apre la finestra dove si incolla la chiave. Anche il pulsante Chiave AcoustID…: Invio, o un clic. Nel riproduttore, un'unione fatta in Taglia e unisci tiene il titolo e l'autore di ogni pezzo. Mentre quel pezzo suona, la scheda dice «Adesso: …. Autore: ….». La lettera B, fuori dai campi di testo, oppure un clic su quella riga, dice la scheda. La lettera S dice il punto in cui sei e, se ci sono, titolo e autore. La lettera B due volte, o un secondo clic sulla scheda, copia il brano. La lettera S due volte, o un secondo clic sullo stato, copia lo Stato. Se nel file c'è già un titolo, la scheda inizia con «Titolo:»: quelle parole sono scritte nel file, e il servizio non è chiamato. Se titolo e autore non ci sono, la scheda dice il nome del file. Invio sul pulsante Riconosci il brano, o un clic, se ci sono la chiave AcoustID, fpcalc e la rete, fa ascoltare il tratto in cui sei. Di solito resta spento. Il pulsante non ha una lettera Alt. Se lo trova, dice «Il servizio dice: …. Autore: …. Nel file non è scritto un titolo né un autore. Nome del file: ….». Se non lo conosce: «Questo brano non è nel servizio.» e poi la stessa frase sul file. Senza chiave, o senza fpcalc, resta «Questo file non ha titolo né autore. Nome del file: ….». Un file unito prima di questa versione ha una scheda sola, finché non lo riunisci qui: gli originali restano com'erano. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.17: La chiave da incollare è una sola, la chiave dell'utente. La chiave dell'applicazione è già nel programma. In Strumenti, Invio sulla voce Chiave AcoustID…, o un clic, apre la finestra. Anche il pulsante Chiave AcoustID…: Invio, o un clic. Si incolla la chiave. Invio su Salva, o un clic, la tiene. Esc annulla. Se il campo è vuoto, Invio su Salva, o un clic, la toglie. La chiave sta sul PC, in %AppData%\\Roaming\\RTAD, la stessa per la Standalone e per l'Add-on. Su https://acoustid.org/login si scrive il proprio indirizzo e-mail. Il sito manda un link e un codice: si apre il link, oppure si incolla il codice. Poi, nella pagina della chiave API, si copia la prima, la chiave dell'utente. Non si crea un'applicazione. fpcalc non è dentro il programma: si scarica https://github.com/acoustid/chromaprint/releases/download/v1.6.2/chromaprint-fpcalc-1.6.2-windows-x86_64.zip , si apre lo zip e si copia fpcalc.exe nella stessa cartella di ffmpeg.exe. Se ffmpeg sta in C:\\ffmpeg\\bin, fpcalc.exe sta lì. Il servizio gratuito è per un uso non commerciale. Dal 1° gennaio 2027 la chiave dell'utente è obbligatoria. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.17: Conversazioni Gemini resta aperta, come il lettore del documento, Scrivi nel PDF, il riproduttore, Taglia e unisci, Converti, le immagini e PDF e testo. Si possono tenere insieme: la finestra principale resta utilizzabile. Esc, oppure Invio sul pulsante Annulla o un clic, chiude solo Conversazioni. Una domanda breve resta davanti finché si risponde; poi le altre finestre tornano utilizzabili. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.16: Nel riproduttore, sotto il nome del file, la scheda dice titolo, autore, album, anno e genere, se il file li ha. La lettera B, fuori dai campi di testo, oppure un clic su quella riga, la dice. La lettera S dice il punto in cui sei e, se ci sono, titolo e autore. Se il file ha dei capitoli, mentre suona la scheda diventa il capitolo in cui sei, a schermo e a voce. Se titolo e autore non ci sono: «Questo file non ha titolo né autore. Nome del file: ….» La lettera S due volte, o un secondo clic sullo stato, copia lo Stato. La lettera B due volte, o un secondo clic sulla scheda, copia il brano. Un secondo riproduttore si apre accanto: quello che suonava va in pausa, e lo dice. Per passare all'altro, Ctrl+Tab passa al successivo. Ctrl+Maiusc+Tab torna al precedente. Vale solo mentre sei già in RTAD. Un clic sulla finestra, o sulla sua icona nella barra di Windows, porta davanti quella. Alt+Tab resta quello di Windows. La domanda Riprendere la riproduzione resta aperta: le altre finestre si usano. Vale per la Standalone e per l'Add-on.\n"
            "• Sulla scelta delle immagini di una pagina o di un post, la casella Deseleziona tutto. Spazio, o un clic, le spegne tutte. Spazio di nuovo, o un clic, le riaccende. Il resto resta: tutte accese all'apertura, Solo la prima, Scarica e descrivi. Invio sul pulsante Annulla, o un clic, chiude e l'indirizzo resta in elenco. Esc fa lo stesso. Da quell'indirizzo, nel menu del tasto destro o del tasto applicazioni: Audio/video da questo URL. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.1. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.15: Una ricevuta PDF con le lettere in una lista, come quella di Yoast del 30/11/2026, si legge: Invoice, Yoast, Torino e €101.46. Invio sul pulsante Leggi documento, o un clic, apre il lettore, e Salva testo scrive quelle parole. Prima il testo salvato iniziava con opqrstu. La stessa lista, in un altro PDF scritto allo stesso modo, si legge senza un intervento nuovo. L'euro e le lettere accentate escono da quella lista. Una pagina che è solo una scansione resta una scansione: lì serve l'OCR. Vale per la Standalone e per l'Add-on.\n"
            "• In Confronta file, già dalla 1.8.9, un'immagine si legge con l'OCR già scelto. Invio sul pulsante Confronta, o un clic, mostra e dice solo le parti diverse, con il nome del file davanti. Se sull'immagine non ci sono lettere, a schermo e a voce: «Nessun testo letto.» Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.1. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.14: Nella ricerca, un PDF e un EPUB elencano ogni punto in cui stanno le parole, come già fa un documento. In un PDF la riga dell'elenco dice «Testo PDF, riga N». In un EPUB dice «Testo EPUB, paragrafo N». Invio o un doppio clic apre il file nel lettore. Un clic solo seleziona la riga. Nel lettore, Ctrl+F, oppure Invio sul pulsante Cerca nel testo, o un clic, scorre il testo già aperto, un punto alla volta. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.14: Nel riproduttore, la lettera S, fuori dai campi di testo, oppure un clic sull'etichetta Stato, dice il punto in cui sei adesso. Mentre il file suona, è l'orario vero. Quando l'audio arriva in fondo da solo, a schermo e a voce: «Fermo. La riproduzione è finita. Sei a …, su ….» I due tempi sono la durata del file. La S lo ridice. Pausa e Ferma non creano il segnalibro. Dalla 2.0.26, Invio sul pulsante Metti segnalibro, o un clic, lo salva. A file finito, il punto è la durata. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.1. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.13: Un PDF con un byte vuoto tra le lettere, come una ricevuta, ha le righe nel lettore. Invio sul pulsante Leggi documento, o un clic, lo apre. Prima le righe erano zero. A schermo e a voce ci sono le parole, la data e il numero. Descrivi immagine resta sul marchio. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.13: Il riproduttore, Scrivi nel PDF, Taglia e unisci, Converti, le immagini e PDF e testo restano finestre a sé. La musica continua. Alt+Tab torna alla finestra principale, oppure un clic su di essa. NVDA non dice che non è disponibile. Non c'è un numero massimo di finestre. Il programma è uno solo, dalla 1.7.4: un secondo avvio consegna il file a quello già aperto. Una sola analisi alla volta: «Analisi già in corso. Attendi il risultato, poi potrai avviarne un'altra.» Una domanda breve ferma le altre finestre solo finché si risponde. La fotocamera resta da sola, finché la si chiude. Nel riproduttore, la lettera S, fuori dai campi di testo, oppure un clic sull'etichetta Stato, dice a che punto sei, sulla durata: «In riproduzione. Sei a …, su ….» Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.13: In Scrivi nel PDF, se a destra della voce c'è un riquadro vuoto, la prima lettera lo dice subito, a voce e a schermo: «Il dato è nel riquadro a destra della voce.» Il dato va in quel riquadro. Due scritte distanti pochi punti restano due righe. Se la riga esce dalla pagina, due bip e lo Stato dice: «La riga esce dalla pagina. Non si vede: «…».» Alt+P lo ridice, due volte di seguito lo copia. Un clic sull'etichetta Stato fa la stessa cosa. Se accorci finché entra: «Ora la riga entra nella pagina.» oppure «Ora il dato entra nel riquadro a destra della voce.» Il conto dei caratteri arriva dopo Firma o Riscrivi, non mentre si scrive. La misura è quella scelta nell'elenco Misura. Alt+E, oppure Invio sul pulsante Riscrivi, o un clic, salva la pagina e non accende le caselle. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.13: Se la casella di un modulo sta accanto alla sua frase, compare come casella. Tab dalla pagina in sola lettura ci arriva. Maiusc+Tab dalla pagina in modifica ci arriva, poi alla pagina in sola lettura. Spazio sulla riga della frase, nella pagina in sola lettura e in quella in modifica, la accende o la spegne e non scrive uno spazio. Un clic sulla casella fa la stessa cosa. Lo Stato dice «Casella accesa, accanto a «…».» oppure «Casella spenta, accanto a «…».» Se il quadrato non sta accanto alla frase, non compare e resta spento. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.1. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.12: In Strumenti, Invio sulla voce Scrivi nel PDF, o un clic, apre la finestra. Anche dal menu del risultato, su un PDF: Scrivi nel PDF. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale, su un PDF c'è Scrivi nel PDF. Invia a ha Scrivi nel PDF RTAD. Portable e Add-on: niente menu di Esplora file automatico. Pagina 1 è la prima del file. La pagina, in sola lettura, mostra il testo di questa pagina. Le frecce e un clic scelgono la riga. Pagina su e Pagina giù cambiano pagina. Invio sul pulsante Pagina precedente o Pagina successiva, o un clic, fa la stessa cosa. Invio o doppio clic sulla pagina porta sulla pagina in modifica. Tab fa la stessa cosa. La pagina in modifica è la stessa pagina, tutta. Invio va a capo: si può scrivere tra una riga e l'altra. Backspace cancella il carattere prima del cursore, Canc quello dopo. Le frecce e un clic si muovono nel testo. Pagina, riga e carattere non si dicono da soli. La lettera S, fuori dalla pagina in modifica, oppure Alt+P, li legge. Un clic sull'etichetta Stato fa la stessa cosa di Alt+P. Nella pagina in modifica la lettera S scrive la esse. La pagina in sola lettura si aggiorna subito, a schermo. Maiusc+Tab torna sulla pagina. Se la pagina è modificata e non ancora scritta, lo Stato lo dice. Nell'elenco Posto, freccia su e giù scelgono dove scrivere: sotto la riga, in alto a sinistra, in alto al centro, a metà pagina a sinistra, in basso a sinistra, in basso a destra, oppure su una pagina bianca nuova. Nell'elenco Carattere: Helvetica normale o grassetto, Times normale o grassetto, Courier a spaziatura fissa. Nell'elenco Misura: piccolo 10, normale 12, grande 16, titolo 22. Alt+E, oppure Invio sul pulsante Riscrivi, o un clic, salva sempre questa pagina. Lo Stato dice Salvato, e il nome del file. C'è tutto quello che è in questa pagina. Dopo una nota, un segno o la firma, il cursore resta dove hai finito. Lo Stato dice prima quello che hai appena fatto, poi la pagina e la riga. Chiudi non scrive: se c'è qualcosa da scrivere, la prima volta lo dice. Se il carattere del PDF lo permette, la riga di prima viene sostituita. Altrimenti un rettangolo bianco la copre e sopra resta la scritta nuova: lo Stato lo dice, perché un lettore potrebbe ancora leggere la riga di prima sotto il bianco. Invio sul pulsante Scritta nuova, o un clic, oppure Alt+U, aggiunge la riga del cursore nel posto scelto nell'elenco Posto. Il posto di partenza è sotto la riga selezionata. Invio sul pulsante Collegamento web, o un clic, oppure Alt+W, mette il nome del sito dove sta il cursore, nella pagina in modifica. Se quel nome è già sulla riga, resta lì e diventa il collegamento. Nel campo Nome del sito si scrive il nome, per esempio Juventus. Nel campo Indirizzo si scrive l'http. Sono il collegamento, non la firma. Nel PDF salvato quelle parole sono cliccabili. Invio sul pulsante Apri collegamento, o un clic, apre l'indirizzo nel browser e questa finestra resta aperta. Alt+J, oppure Invio sul pulsante Annotazione, o un clic, scrive Nota dove sta il cursore, davanti al testo già scritto. Se il cursore è su una riga vuota, Nota sta prima di quel testo, e non spezza una parola. Alt+J un'altra volta, senza spostarsi, oppure Invio sul pulsante Annotazione, o un clic, scrive Fine nota in fondo a questa riga. Se la frase continua, si va sull'ultimo carattere da includere, anche più sotto, anche sul punto, e Alt+J, oppure Invio sul pulsante Annotazione, o un clic, scrive Fine nota dopo quel carattere. Il cursore resta dopo Fine nota. Alt+Maiusc+M, oppure Invio sul pulsante Nota mia, o un clic, apre una finestra. Invio va a capo, così la nota sta su più righe e con le frecce si scorre. L'ultima riga è Fine nota. Invio sul pulsante Inserisci, o un clic, la mette dove sta il cursore. È una nota tua, senza segnare il testo che segue. Nella pagina in modifica si può cambiare, poi Alt+E la riscrive. Alt+M resta Strumenti, nella finestra principale. Questa combinazione vale solo in questa finestra. Il collegamento, la nota, la firma, evidenzia, sottolinea e barra usano il punto dove hai lasciato il cursore nella pagina in modifica, anche dopo Tab o un clic su un pulsante. Se tra due righe non c'è spazio per una riga a sé, il testo sta all'inizio della riga dopo, prima di ciò che c'era, e lo Stato lo dice. Alt+X, oppure Invio sul pulsante Evidenzia, o un clic, segna l'inizio dove sta il cursore. Alt+X un'altra volta, sul carattere dove vuoi arrivare, anche più sotto, colora di giallo da quella parola fino a quel carattere, incluso. Se non ti sposti, il giallo arriva in fondo a questa riga. Il carattere dopo resta fuori. Per escludere il punto, fermati sulla lettera prima del punto. Alt+Y Sottolinea e Alt+Maiusc+Z Barra fanno lo stesso. Alt+Z la prende NVIDIA, la sovrapposizione. Lo Stato dice la prima parola e l'ultimo carattere. La lettera S, o Alt+P, lo ridice. Nella pagina in sola lettura la stessa parola sta in fondo alla riga, così si legge anche scorrendo. Nel campo Nome e cognome si scrive la firma, per esempio Maurizio Barra. Non è il collegamento. Invio sul pulsante Firma, o un clic, oppure Alt+D, la scrive dove sta il cursore, in corsivo. Nell'elenco Posto, se si sceglie un punto, per esempio in basso a sinistra, la firma va lì. Se una firma c'è già, lo Stato la dice. Nella Standalone, Tab sul pulsante Scegli immagine, poi Invio, o un clic, sceglie un'immagine della firma e la mette in basso a destra. Sull'Add-on l'immagine non entra: manca Pillow. Il nome scritto entra lo stesso. La firma elettronica p7m resta di Aruba Sign. Se il PDF di partenza ha una firma elettronica, il file nuovo non la porta. Il file si chiama nome-scritto. Se c'è già, si aggiorna quello: non ne nasce un altro. Esc non scrive. Il file di partenza resta com'è. Lo Stato, la barra di stato e la frase detta sono la stessa. Alt+P legge lo Stato: premuto due volte di seguito lo copia. Nella finestra, Alt e la lettera del pulsante fa la stessa cosa: O Apri documento, E Riscrivi, U Scritta nuova, W Collegamento web, J Annotazione, X Evidenzia, Y Sottolinea, D Firma. Alt+Maiusc+Z è Barra. Alt+Z la prende NVIDIA. In Esplora, Control+C sul PDF, poi qui Control+Alt+V. Trascinare il PDF sulla finestra fa la stessa cosa. Esc chiude. Una scansione senza testo non ha righe: si scrive lo stesso, nel posto scelto o su una pagina bianca. Se un carattere non entra nel font scelto, lo Stato dice quale e non lo scrive. Vale per la Standalone e per l'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.1. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.12: Con Ctrl+Alt+V, o Descrivi da URL, se il post ha più immagini, l'elenco con le caselle mostra tutte le foto che la pagina consegna. Dalla 2.0.3 il post si fermava a quattro: il 26/11/2026 un post ne aveva 6 e ne entravano 4. Dalla 2.0.12 entrano tutte, nello stesso elenco delle pagine web, fino a 40. Spazio sulla casella, o un clic, accende o spegne. Invio sul pulsante Scarica e descrivi, o un clic, prende le selezionate una dopo l'altra. Invio su Solo la prima, o un clic, prende solo la prima. Il nome resta il testo del post, con 1, 2, 3… Il navigatore dell'Add-on resta per la figura sotto il focus. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.11: In Strumenti, Invio sulla voce Fotocamera, o un clic, apre la fotocamera. La mano dice luce, contrasto, colore, nitidezza, volto, distanza e stabilità, e parla solo quando qualcosa cambia. Spazio sulla lista Misure, o Invio sul pulsante Com'è ora, o un clic, ripete tutto. Quando è pronto dice: «Pronto. Luce giusta, nitido, volto al centro. Puoi scattare o registrare.» Se non c'è un volto: «Pronto. Luce giusta, nitido. Nessun volto. Puoi scattare o registrare.» Se l'immagine è pronta e la ripresa no: «Pronto. Luce giusta, nitido, volto al centro. Puoi scattare. Per registrare, fermo.» Se l'audio non va: «Puoi scattare. Per registrare, non sento l'audio.» La casella Suono quando è pronto è spuntata: un breve suono quando diventa pronto. Alt+S, oppure Invio sul pulsante Scatta, o un clic, salva nome-scatto. Alt+V, oppure Invio sul pulsante Registra video, o un clic, registra. Alt+V di nuovo, oppure Invio sul pulsante Ferma video, o un clic, chiude e dice com'è la ripresa. Durante la ripresa la mano non parla da sola: Alt+O dice dov'è il volto. Con la finestra davanti, il centro stretto dice «Il volto è proprio al centro.» Un piccolo spostamento dice «un filo». Il file si chiama nome-ripresa. Il giudizio sta accanto, stesso nome, testo. Se il nome c'è già, arriva il -2. L'originale resta. Senza fotocamera: «Nessuna fotocamera. Collega la webcam e riapri.» Se è occupata: «La fotocamera è già in uso.» Se si stacca: «La fotocamera si è staccata.» Senza FFmpeg: «Per la fotocamera serve ffmpeg.» Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale: su una foto c'è Com'è questa foto; su un video, Com'è questo video. Sul vuoto del desktop o di una cartella: Fotocamera (Accesso Digitale). Invia a ha Mano sulla foto o video RTAD e Fotocamera RTAD. Portable e Add-on: niente menu di Esplora file automatico. Vale per la Standalone e per l'Add-on.\n"
            "• Nella lista Parametri, su e giù scelgono. Freccia a destra alza, freccia a sinistra abbassa, e la mano dice il valore nuovo. Home rimette automatico, se la fotocamera lo consegna. Agli estremi: «Sei al massimo.» «Sei al minimo.» Se il valore è fisso: «Questo valore è fisso.» Se un parametro non arriva: «Questa fotocamera non consegna il fuoco.» Stessa frase per gli altri, con l'articolo. Vale per la Standalone e per l'Add-on.\n"
            "• Nel menu del risultato, Invio sulla voce Com'è questa foto, o un clic, giudica la foto già salvata. Com'è questo video fa lo stesso sul video: campiona i fotogrammi e l'audio, e dice se è fermo, se si muove o se traballa, se la luce cala o sfarfalla, se l'audio è silenzio, basso, giusto, troppo alto o saturo. Se il video è muto, la riga lo dice. Gli stessi pulsanti stanno in Tutto sull'immagine e in Tutto sull'audio/video. Non spende la chiave. Tutto sull'immagine resta il racconto di che cosa c'è. Vale per la Standalone e per l'Add-on.\n"
            "• Resta dalla 2.0.10: In PDF e testo, Invio sul pulsante Scrivi il PDF, o un clic, scrive le pagine da-a del PDF selezionato. Pagina 1 è la prima del file. Se scrivi solo A, parte dalla prima. Se scrivi solo Da, arriva fino all'ultima. Il file si chiama nome-pagine-3-8. Con almeno due PDF, Invio sul pulsante Unisci i PDF, o un clic, li mette nell'ordine dell'elenco: il file si chiama nome1-pagine-1-13-unione-nome2-pagine-1-8-9-20. Da tre file in su: i primi due, con le loro pagine, e e-N. Se su una riga tieni più intervalli, restano tutti: Invio sul pulsante Tieni queste pagine, o un clic, aggiunge il blocco e non cancella i precedenti. Unisci i PDF e Unisci i testi usano tutti gli intervalli della riga, nell'ordine in cui li hai tenuti. Nell'elenco PDF, nell'ordine, il nome resta quello del file caricato, intero. Dopo Scrivi o Unisci, le pagine tenute si staccano da quella riga. Il nome nuovo sta solo in Fatti. Invio o doppio clic su un fatto lo rimette nell'elenco, se vuoi unire quel file nuovo. Invio sul pulsante Metti da parte, o un clic, toglie la riga dall'elenco di lavoro e la lascia in Da parte. Il file sul disco resta. Invio o doppio clic su una riga di Da parte la rimette nell'elenco. Un clic solo seleziona la riga. Invio sul pulsante Unisci i testi, o un clic, scrive un testo: ogni file è un titolo, sotto ci sono le pagine tenute, per esempio pagine 9-20 di 115. Lo Stato dice le stesse pagine. Vale anche con un solo PDF. Se la pagina non c'è: «La pagina 40 non c'è: questo file ne ha 12.» Un PDF di sole scansioni resta un PDF di quelle pagine. Il testo si crea lo stesso, e dentro c'è solo: «Nessun testo in queste pagine.» Se il PDF di partenza ha una firma, lo Stato dice che il file nuovo non la porta. Il file di partenza resta com'è. Se il nome c'è già, si aggiunge -2. Lo Stato, la barra di stato e Fatti dicono la stessa frase. Nella finestra, Control+Alt+V, oppure Invio sul pulsante Incolla, o un clic, mette il file o la cartella copiati. Le cartelle dentro non si aprono. Sul risultato PDF, nel menu: PDF e testo…. Invio sulla voce, o un clic. Vale nella Standalone e nell'Add-on. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale, su un PDF c'è PDF e testo. Invia a ha PDF e testo RTAD. Portable e Add-on: niente Invia a automatico. Nella Standalone installata, in Apri con, c’è Ricerca Testuale Accesso Digitale: Sempre lo rende il lettore predefinito dei PDF. Lo scegli tu, nelle app predefinite di Windows. Portable e Add-on non possono.\n"
            "• Resta dalla 2.0.10: Nel lettore, Invio sul pulsante Salva la selezione, o un clic, scrive solo il testo selezionato: nome-selezione. Nel riquadro, Shift e le frecce, oppure NVDA+F9 e poi NVDA+F10 una volta sola. Se non c'è una selezione: «Nessun testo selezionato. Nel riquadro, Shift e le frecce, oppure NVDA+F9 e poi NVDA+F10 una volta sola. Poi Invio sul pulsante Salva la selezione, o un clic.» Salva testo resta tutto il documento. Vale per ogni documento aperto con Leggi documento, nella Standalone e nell'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.1. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.10: Nel lettore, Invio o doppio clic su una sezione del sommario resta qui: va al testo di quella sezione. Non apre l'app predefinita. A schermo e a voce dice la sezione e, se c'è, la pagina di questo file. La figura della pagina si apre qui: con più pagine, scrivi il numero, oppure seleziona una sezione che indica la pagina, poi Invio sul pulsante Figura di questa pagina, o un clic. Se il PDF ha una pagina sola, dalla 2.0.30, il campo Pagina mostra già 1. La pagina si vede nella finestra e il testo disegnato è nel riquadro sotto. Invio sul pulsante Tutto sull'immagine, o un clic, la descrive. Salva testo e Salva immagine scrivono accanto a questo PDF, con il nome del PDF e il numero di pagina: Invio sul pulsante, o un clic. Stampa testo e Stampa immagine mandano alla stampante: Invio sul pulsante, o un clic. Vale per ogni PDF aperto con Leggi documento, nella Standalone e nell'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.1. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.9: In Taglia e unisci immagini, Invio sul pulsante In un PDF, o un clic, scrive le immagini dell'elenco in un solo PDF, una per pagina, nell'ordine. Se sulla riga c'è un taglio o un giro, nel PDF entra quello. Con una immagine il file si chiama nome-pdf. Con più immagini si chiama Unito-pdf. Se il nome c'è già, si aggiunge -2. Il file di partenza resta com'è. Lo Stato, la barra di stato e Fatti dicono la stessa frase, con il nome e quante pagine. Nella finestra, Control+Alt+V, oppure Invio sul pulsante Incolla, o un clic, mette il file o la cartella copiati. Le cartelle dentro non si aprono. Sul risultato immagine, nel menu: In un PDF…. Invio sulla voce, o un clic. Vale nella Standalone e nell'Add-on. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale: su un'immagine c'è In un PDF; su una cartella, In un PDF (Accesso Digitale). Invia a ha In un PDF RTAD. Portable e Add-on: niente Invia a automatico.\n"
            "• Nel capitolo EPUB, l'elenco Figure sta sotto i link. Invio o doppio clic sulla riga apre Tutto sull'immagine. Un clic solo seleziona. Una figura a sé dice Figura, oppure Figura senza didascalia. Una formula dentro la frase dice formula; in elenco, Formula oppure Formula senza didascalia. Un segno ripetuto dice simbolo e non entra in elenco. Senza figure: Nessuna figura in questo capitolo. Lo stato del capitolo dice anche quante figure. Il report salvato prende il nome dell'immagine nel libro e sta accanto al libro. Vale nella Standalone e nell'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.1. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Resta dalla 2.0.8: Strumenti, Riproduttore audio/video. Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un audio o un video: Riproduci con RTAD. Invio sulla voce, o un clic. Vale nella Standalone e nell'Add-on.\n"
            "• Resta dalla 2.0.8: Nel riproduttore: mentre suona, freccia destra e sinistra avanti e indietro di 5 secondi; freccia su e giù regolano il volume fino a 200 percento. Invio sul pulsante Pausa, o un clic, oppure Spazio fuori dall'elenco segnalibri, mette in pausa: il pulsante diventa Riprendi. Invio su Riprendi, o un clic, oppure Spazio, riparte da lì. Invio sul pulsante Ferma, o un clic, ferma. Se è già fermo: a schermo e a voce «Già fermo».\n"
            "• Resta dalla 2.0.8: Segnalibri di posizione del file: dalla 2.0.26, Invio sul pulsante Metti segnalibro, o un clic, salva il punto in cui sei. Il nome è l'orario. Pausa e Ferma non lo creano. Si può mettere mentre ascolti, in pausa, o dopo Ferma. L'ascolto, se è in corso, non si interrompe. I segnalibri restano se chiudi e esci. Il pulsante non ha una lettera Alt. Non se ne creano andando a un segnalibro già presente, né con Tab o Alt+V sul pulsante Vai al segnalibro. Sull'elenco, freccia su e giù scelgono. Alt+V, oppure Tab sul pulsante Vai al segnalibro e poi Invio o un clic, oppure Spazio o Invio sull'elenco, riparte da quel punto. Invio sul pulsante Rinomina, o un clic, cambia il nome: in elenco restano orario e nome. I segnalibri stanno in %AppData%\\Roaming\\RTAD\\media_marks.json. Vale nella Standalone e nell'Add-on.\n"
            "• Resta dalla 2.0.8: Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale, su un audio o un video: in cima c'è Riproduci con RTAD; restano Apri/analizza, Tutto sull'audio/video, Riassunto, Scheda, Taglia e unisci, Converti. Invio sulla voce Riproduci con RTAD, o un clic, apre il riproduttore su quel file. L'Add-on non aggiunge voci in Esplora file.\n"
            "• Resta dalla 2.0.8: Nella Standalone installata, Invia a ha anche Riproduttore RTAD: sul file audio o video apre il riproduttore. Resta il collegamento Ricerca Testuale Accesso Digitale per analizzare. Portable e Add-on: niente Invia a automatico.\n"
            "• Resta dalla 2.0.8: Nella Standalone installata, Apri con e la finestra «Come vuoi aprire questo file?» mostrano Riproduttore RTAD: puoi scegliere Sempre o Solo una volta. Da Strumenti, Imposta riproduttore predefinito in Windows: Invio sulla voce, o un clic, apre le impostazioni di Windows sulle app predefinite. L'Add-on non registra associazioni di Windows.\n"
            "• Resta dalla 2.0.7: In Taglia e unisci audio/video, con un video e un audio in elenco, Invio sul pulsante Audio sul video, o un clic, apre le scelte: Sostituisci (come nella 2.0.6) oppure Mix con volumi da 0 a 200 percento, in modo pulito. Due caselle indipendenti, Tutto il video e Tutto l'audio: Spazio sulla casella, o un clic, le accende o le spegne. Se una casella è spenta, subito sotto ci sono ore, minuti e secondi di quel pezzo, regolabili con le frecce su e giù. A fine lavoro, a schermo e a voce, dice le durate del video e dell'audio scelti e del risultato. Il file si chiama nomevideo-con-audio-nomeaudio. Il file di partenza resta com'è. Vale nella Standalone e nell'Add-on.\n"
            "• Resta dalla 2.0.7: In Taglia e unisci audio/video, Spazio sull'elenco di lavoro o sui Fatti ascolta il pezzo; Spazio di nuovo mette in pausa e dice l'orario a schermo e a voce; Spazio ancora riparte da lì. Mentre suona o in pausa, freccia destra e sinistra avanti e indietro di 5 secondi; mentre suona, freccia su e giù regolano il volume fino a 200 percento, senza strappi. Ogni file ricorda punto e volume finché la finestra resta aperta. Spazio sulla casella Ascolto solo i primi 20 secondi, o un clic, oppure Alt+S, accende o spegne l'anteprima corta; disattivata, si ascolta tutto il pezzo. Vale nella Standalone e nell'Add-on.\n"
            "• Resta dalla 2.0.6: Con Ctrl+Alt+V, o Descrivi da URL, se il post o la pagina ha un video e anche immagini, RTAD riconosce entrambi. Si apre la descrizione dell'immagine come prima. L'indirizzo resta in elenco con lo scarico, come per YouTube: dopo, il menu del tasto applicazioni o del tasto destro ha tutte le voci, compreso Audio/video e Tutto sull'audio/video. Non si apre da solo l'hub. Vale nella Standalone e nell'Add-on.\n"
            "• Resta dalla 2.0.6: In Taglia e unisci audio/video, con un video e un audio in elenco, Invio sul pulsante Audio sul video, o un clic, scrive un video nuovo con quell'audio al posto di quello del video (sostituzione). Utile anche se il video è muto. Una copertina dentro un mp3 non conta come video. Il file di partenza resta com'è. Vale nella Standalone e nell'Add-on.\n"
            "• Resta dalla 2.0.6: In Taglia e unisci audio/video, Spazio sull'elenco di lavoro o sui Fatti ascolta il pezzo; se sta già suonando, Spazio di nuovo ferma. Invio o doppio clic su un fatto lo rimette nell'elenco di lavoro, come prima. Vale nella Standalone e nell'Add-on.\n"
            "• Resta dalla 2.0.5: Con Ctrl+Alt+V, o Descrivi da URL, su una pagina qualsiasi con più immagini appare l'elenco con una casella accanto a ciascuna. Spazio sulla casella Nascondi icone piccole, o un clic, la spegne e mostra anche le icone; se è accesa, le lascia fuori. Spazio sulla casella di ciascuna immagine, o un clic, accende o spegne. Invio sul pulsante Scarica e descrivi, o un clic, prende le selezionate una dopo l'altra: ogni foto ha il suo report in una finestra a parte. Alt+Tab passa da una all'altra. Invio sul pulsante Solo la prima, o un clic, prende solo la prima. Se la pagina consegna titolo o commento, il nome del file usa quel testo; con più foto si aggiunge 1, 2, 3… I post con più immagini restano come nella 2.0.3. Vale nella Standalone e nell'Add-on. Il navigatore dell'Add-on resta per la figura sotto il focus.\n"
            "• Resta dalla 2.0.4: Salva immagine e le descrizioni da post: se la pagina consegna il testo del post, il nome del file usa quel testo il più lungo possibile, fino a circa 240 caratteri, come già per i video. Prima era un pezzo breve a 80. Se nel testo c'è un URL insieme alle parole, può restare. Un testo che è solo un indirizzo non diventa il nome. Con più foto dello stesso post restano 1, 2, 3 o 4. Vale nella Standalone e nell'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.1. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "• Dopo Salva video o Salva audio, Taglia e unisci, o Converti, dal risultato usano il file già salvato: stessa cartella e stesso titolo, non il file temporaneo in Temp. Sul report, Invio sul pulsante Taglia e unisci, o un clic, oppure Invio sul pulsante Converti, o un clic, apre quella finestra sul file salvato. Il file tagliato si chiama titolo-taglio. Se il risultato resta in Temp, Stato e Fatti dicono il percorso intero.\n"
            "• Unione audio o video: con due file, Invio sul pulsante Unisci, o un clic, scrive nome1-unione-nome2. Se i titoli sono lunghi, resta il principio di entrambi. Da tre file in su: i primi due nomi e e-N. Se il nome c'è già, si aggiunge -2. Il file di partenza resta com'è.\n"
            "• Nella Standalone installata, l'Installer mette il collegamento in Invia a (shell:sendto). Punta all'exe installato e segue gli aggiornamenti. Non è la copia dell'exe intero. Portable e Add-on: niente Invia a automatico.\n"
            "• Resta dalla 2.0.3: Con Ctrl+Alt+V, o Descrivi da URL, se il post ha più immagini (su X fino a quattro), appare l'elenco con una casella accanto a ciascuna, tutte accese. Spazio sulla casella, o un clic, accende o spegne. Invio sul pulsante Scarica e descrivi, o un clic, prende le selezionate una dopo l'altra: ogni foto ha il suo report in una finestra a parte. Alt+Tab passa da una all'altra; sul titolo si sente «Descrizione immagine (2 di 4)». Invio sul pulsante Solo la prima, o un clic, prende solo la prima. Il nome del file resta il testo del post; con più foto si aggiunge 1, 2, 3 o 4. Vale nella Standalone e nell'Add-on. Il navigatore dell'Add-on resta per la figura sotto il focus.\n"
            "• Resta dalla 2.0.2: Salva immagine, se la pagina consegna il testo del post, propone il testo del post come nome del file. Invio sul pulsante Salva immagine, o un clic, salva con quel nome. Se la pagina non consegna il testo, il nome resta quello di oggi. Il testo disegnato dentro la foto resta fuori. Con Ctrl+Alt+V, o Descrivi da URL, puoi incollare l'indirizzo del post oppure l'indirizzo della foto: con il post, il nome è il commento; con solo la foto, se l'hai già descritta con la pagina, il nome resta quello del post. Vale per X e per le altre pagine che consegnano il commento, nella Standalone e nell'Add-on.\n"
            "• Resta dalla 2.0.2: Le chat di Gemini, i punti di lettura e i profili di ricerca della Standalone e dell'Add-on stanno nella cartella comune %AppData%\\Roaming\\RTAD. Portable, Installer e Add-on leggono la stessa cartella. Se la stessa conversazione è stata cambiata in tutte e due, a schermo e a voce: «Questa conversazione è stata cambiata anche nell'altra copia. Non l'ho sovrascritta. Restano tutte e due.» Se all'avvio le due copie erano diverse, a schermo e a voce: «Due copie di una conversazione sono diverse. Le tengo tutte e due. Non ne ho sovrascritta una.»\n"
            "• Resta dalla 2.0.1: Taglia e unisci immagini: l'anteprima è più alta, così la foto si vede meglio mentre si lavora. Il file scritto resta a misura intera: una foto 900 per 900 resta 900 per 900. Invio sul pulsante Un quarto a destra, o un clic, gira l'immagine di un quarto verso destra. Invio sul pulsante Un quarto a sinistra, o un clic, la gira dall'altra parte. Invio sul pulsante Mezzo giro, o un clic, la capovolge. Il file di partenza resta com'è. Invio sul pulsante Esegui, o un clic, scrive il file nuovo: si chiama nome-giro-un-quarto-a-destra, nome-giro-un-quarto-a-sinistra o nome-giro-mezzo-giro. Il file unito si chiama Unito-uno-sotto-l-altro oppure Unito-uno-accanto-all-altro. Se il nome c'è già, si aggiunge -2. Dall'elenco, Alt e la lettera: B un quarto a destra, J un quarto a sinistra, N mezzo giro. Nella Standalone installata, in Esplora file, tasto destro o tasto Applicazioni, Cerca con Accesso Digitale: su un'immagine c'è Taglia e unisci; su un audio o un video ci sono Taglia e unisci e Converti. Invio sulla voce, o un clic, apre la finestra con quel file già in elenco. L'Add-on non aggiunge voci in Esplora file. Nella cronologia di Gemini, Invio sul pulsante Rinomina, o un clic, dà un nome nuovo alla conversazione. Il contenuto resta com'è. Vale nella Standalone e nell'Add-on. Nell'Add-on, ultima versione NVDA testata: 2026.3.1. Le chat dell'Add-on restano nel profilo NVDA.\n"
            "• Resta dalla 2.0.0: Strumenti, Taglia e unisci audio/video. Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un audio o un video: Taglia e unisci. Invio sul pulsante Aggiungi, o un clic, mette i file in elenco. Invio sul pulsante Aggiungi cartella, o un clic, mette gli audio e i video di quella cartella. Le cartelle dentro non si aprono. L'ordine dell'elenco è l'ordine del risultato. Invio sul pulsante Sposta su o Sposta giù, o un clic, cambia l'ordine. Invio o doppio clic su una riga ascolta quel pezzo. Un clic solo seleziona la riga. Due numeri, 1:20, sono un minuto e 20 secondi. Tre numeri, 01:20:50, sono un'ora, 20 minuti e 50 secondi. Se scrivi solo la Fine, il tratto parte dall'inizio. Se scrivi solo l'Inizio, il tratto arriva fino alla fine del file. Il file unito si chiama nome1-unione-nome2. Da tre file in su: i primi due e e-N. Se il nome c'è già, si aggiunge -2. Lo Stato, la barra di stato e Fatti dicono la stessa frase, con il nome di ogni file. Dall'elenco, Alt e la lettera del pulsante fa la stessa cosa: A Aggiungi, K Aggiungi cartella, S Sposta su, G Sposta giù, M Rimuovi, C Ascolta, F Ferma, T Tieni, O Togli, L Altro tratto, E Esegui, U Unisci. Invio sul pulsante Tieni da qui a qui, o un clic, tiene quel tratto. Invio sul pulsante Togli questo tratto, o un clic, toglie quel tratto e tiene il prima e il dopo. Invio sul pulsante Ferma, o un clic, ferma l'ascolto o il lavoro. Invio sul pulsante Altro tratto, o un clic, aggiunge quel tratto senza cambiare la riga. Con un file solo, Invio sul pulsante Esegui, o un clic, taglia la riga selezionata e scrive un file nuovo. Con almeno due file, Invio sul pulsante Unisci, o un clic, unisce l'elenco: il file intero, oppure il tratto già scelto. I file creati restano nell'elenco Fatti. Invio o doppio clic su un fatto lo rimette nell'elenco di lavoro. Un clic solo seleziona la riga. Il file di partenza resta com'è. Se i file non sono uguali, a schermo e a voce: «I file non sono uguali: li converto, ci vuole più tempo.» Se manca ffmpeg: «Per questo formato serve ffmpeg». A schermo e a voce: «Creato nome, durata, nella stessa cartella.»\n• Resta dalla 2.0.0: Strumenti, Taglia e unisci immagini. Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un'immagine: Taglia e unisci. Invio sul pulsante Aggiungi file, o un clic, mette le immagini in elenco. Invio sul pulsante Aggiungi cartella, o un clic, mette le immagini di quella cartella. Le cartelle dentro non si aprono. L'ordine dell'elenco è l'ordine del risultato. Invio sul pulsante Sposta su o Sposta giù, o un clic, cambia l'ordine. Invio o doppio clic su una riga dice quel taglio. Un clic solo seleziona la riga. I quattro numeri sono sinistra, alto, larghezza e altezza. Invio sul pulsante Metà sinistra, Metà destra, Metà sopra, Metà sotto o Centro, o un clic, scrive quei numeri e li tiene sulla riga. Col mouse, trascina un rettangolo sull'immagine: al rilascio i quattro numeri si riempiono e il taglio è sulla riga. Invio sul pulsante Tieni questo taglio, o un clic, tiene i quattro numeri sulla riga selezionata. Invio sul pulsante Esegui, o un clic, scrive il taglio di quella riga. Il file si chiama nome-taglio, poi nome-taglio-2. Con almeno due immagini, Invio sul pulsante Uno sotto l'altro, o un clic, le mette una sotto l'altra. Invio sul pulsante Uno accanto all'altro, o un clic, le mette una accanto all'altra. Si unisce l'immagine intera, oppure il taglio già scelto. Il file unito si chiama nome1-unione-nome2. Da tre file in su: i primi due e e-N. Se il nome c'è già, si aggiunge -2. I file creati restano nell'elenco Fatti. Invio o doppio clic su un fatto lo rimette nell'elenco di lavoro. Dall'elenco, Alt e la lettera del pulsante fa la stessa cosa: A Aggiungi file, K Aggiungi cartella, S Sposta su, G Sposta giù, M Rimuovi, I metà sinistra, D metà destra, P metà sopra, O metà sotto, C centro, T tieni questo taglio, E esegui, V uno sotto l'altro, Q uno accanto all'altro. Il file di partenza resta com'è. A schermo e a voce: «Creato nome, nella stessa cartella.»\n• Resta dalla 2.0.0: Strumenti, Converti audio e video. Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un audio o un video: Converti. Invio sul pulsante Aggiungi file, o un clic, mette i file in elenco. Invio sul pulsante Aggiungi cartella, o un clic, mette gli audio e i video di quella cartella. Le cartelle dentro non si aprono. In lettura entrano anche M4B, AIFF, MKA, FLV, MTS e M2TS. Invio o doppio clic su una riga dice quel file. Un clic solo seleziona la riga. Nell'elenco Formato, freccia su e freccia giù scelgono: MP3, M4A, WAV, FLAC, OGG, Opus, WMA, MP4 e MKV. Vale per Converti la riga e per Converti tutti. Invio sul pulsante Converti la riga, o un clic, scrive il file selezionato. Invio sul pulsante Converti tutti, o un clic, scrive ogni riga. Da un video a un formato audio si tiene solo l'audio. Un audio non diventa un video. Il file di partenza resta com'è. Il file nuovo sta nella stessa cartella, con la nuova estensione. Se il nome c'è già, si chiama nome-2. I file creati restano nell'elenco Fatti. Invio o doppio clic su un fatto lo rimette nell'elenco di lavoro. Un clic solo seleziona la riga. Dall'elenco, Alt e la lettera del pulsante fa la stessa cosa: A Aggiungi file, K Aggiungi cartella, M Rimuovi, C Converti la riga, T Converti tutti, F Ferma. Invio sul pulsante Ferma, o un clic, ferma il lavoro. A schermo e a voce: «Creato nome, durata, nella stessa cartella.» Se manca ffmpeg: «Per questo formato serve ffmpeg».\n• Resta dalla 1.9.10: Ctrl+E, oppure Invio sul pulsante Esporta Risultati, o un clic, apre la finestra. Spazio sulla casella, o un clic, sceglie il formato: testo, pagina web, tabella. Puoi accenderne più di una. Invio sul pulsante Esporta, o un clic, scrive tutti i file scelti, con lo stesso nome, nella cartella. Invio sul pulsante Sfoglia cartella, o un clic, cambia la cartella. Nella Standalone, con la voce di RTAD accesa, Salva e Sfoglia sono finestre di RTAD. Con la voce di RTAD spenta, sono le finestre di Windows, come nell'Add-on: le legge NVDA. La cartella proposta è quella da cui hai preso i file. La ricerca successiva non rilegge quei file di risultati: in elenco restano i documenti. Se quei file ci sono già, una domanda ha tre pulsanti. Invio sul pulsante Sì a tutti, o un clic, li sostituisce. Invio sul pulsante No a tutti, o un clic, torna alla finestra. A schermo e a voce: «Niente è stato scritto. I file già presenti restano.» Invio sul pulsante Scegli uno per uno, o un clic, chiede per ogni file: Invio sul pulsante Sì, o un clic, lo sostituisce; Invio sul pulsante No, o un clic, lo lascia. Esc annulla. Con la voce di RTAD, sull'elenco si sente il posto, per esempio «1 di 65». Su un pulsante si sente la parola Pulsante. Con la voce di RTAD, Ctrl+E dice «Esporta risultati, finestra di dialogo». La tabella si apre in Excel con lettere e simboli al loro posto. Esc annulla. A schermo e a voce: «Esportati 3 file: testo, pagina web e tabella. Cartella: nome.»\n"
            "• Nell'Add-on, se la finestra di ricerca è ridotta a icona, Alt+Tab la riapre e il focus torna sul campo.\n"
            "• Resta dalla 1.9.9, con la voce di RTAD accesa: Nella Standalone, Salva e Sfoglia sono finestre di RTAD, al posto di quelle di Windows. L'elenco Unità scorre solo i dischi, con freccia su e freccia giù oppure con la lettera iniziale. Invio o un doppio clic apre il disco e il focus resta su quell'elenco. Tab mostra solo le cartelle di quel disco: la lettera iniziale porta alla cartella, Invio o un doppio clic la apre. Shift+Tab torna all'elenco delle unità. I file della cartella aperta sono i più recenti in cima: Home va al primo, la lettera iniziale porta al file, Invio o un doppio clic lo sceglie. Il tipo di file si sente col nome prima: Immagini casella combinata. Freccia giù cambia. Alt+freccia giù apre l'elenco e le frecce restano sui tipi. Su Solo Audio e Video, il campo in cui incollare l'URL si apre dopo 4 secondi: se prima scegli un altro tipo, non si apre. Invio sul filtro già su Audio e Video lo apre subito. Invio sul pulsante Indietro, o un clic, oppure Alt+freccia sinistra, torna al percorso precedente. Invio sul pulsante Apri, Salva o Seleziona, o un clic, conferma. Alt+P legge lo stato: premuto due volte di seguito lo copia. Un clic sull'etichetta Stato porta allo stato. Con la voce di RTAD le dice RTAD. Con NVDA acceso e la voce di RTAD spenta, le dice NVDA. Nell'Add-on, Salva e Sfoglia restano le finestre di Windows. I 4 secondi su Solo Audio e Video ci sono anche lì: Freccia su o freccia giù, prima, sceglie un altro tipo e il campo non si apre. Invio sul filtro già su Audio e Video lo apre subito.\n"
            "• Nella Standalone, Alt+P e la lettera S dicono lo stato per intero, anche con «Pronuncia i tasti di spostamento» acceso: il nome del tasto non copre la frase. Dopo una copia, la frase resta circa 2 secondi, a schermo e a voce, poi la barra torna alla riga della ricerca. S, F8 e Alt+P rileggono quella riga. Nell'Add-on la lettera S e Alt+P restano come nella 1.9.8.\n"
            "• Nella Standalone, se esci con Alt+Tab, la voce dice «Non sei nel programma?». Quando torni e rilasci Alt, già sulla finestra di ricerca, dice il controllo, per esempio Elenco. Se ti fermi sul lettore, quello resta davanti. La casella Stato riprende la riga di prima: il download, la ricerca o l'ultimo esito. Se Alt+Tab si ferma sull'Add-on aperto accanto, dice «Add-on di NVDA, versione» e il numero di quella finestra. Nell'Add-on, se la finestra di ricerca resta aperta e ferma per alcuni minuti, al ritorno con Alt+Tab il focus torna su un campo.\n"
            "• Nella Standalone, Invio su un risultato, o un doppio clic, resta nel programma quando RTAD può aprirlo. Un documento: «Apro «nome» nel lettore di Ricerca Testuale. La voce resta qui.» Se c'è un numero di riga, il cursore va lì. Un'immagine: «Apro «nome» in Tutto sull'immagine. La voce di RTAD resta in questa finestra.» Se accanto al testo c'è un video, la domanda dice Apri testo, che resta nel lettore, oppure Apri nel lettore di Windows, che fa partire il video: da lì segue NVDA. Esc chiude la domanda. Nell'Add-on, Invio apre il file come prima: l'editor, Word, il lettore di Windows, e NVDA segue quella finestra. Se accanto al testo c'è un video, la domanda dice Apri testo, che apre il testo come prima, oppure Apri nel lettore di Windows, che fa partire il video: da lì segue NVDA. Esc chiude la domanda.\n"
            "• Nella Standalone, Apri cartella apre i file in RTAD: «Cartella di «nome». I file sono nell'elenco Elementi, i più recenti in cima. Freccia su e freccia giù scorrono. Invio o un doppio clic apre il file. Esc o Annulla torna ai risultati. La voce resta qui.» Nell'Add-on, Apri Cartella Contenitore apre Esplora file, come prima.\n"
            "• Nella Standalone, Ordinamento è una voce del menu. Invio sulla voce, o un clic, apre l'elenco: Dal più recente, Dal meno recente, Alfabeticamente (A-Z). «Ordinamento dei risultati. Freccia su e freccia giù scelgono. Invio o un doppio clic applica. Esc chiude.» Nell'Add-on, Ordinamento Risultati resta il sottomenù di prima: lo legge NVDA.\n"
            "• Resta dalla 1.9.8: In «Tutto sull'audio/video», Spazio sulla casella «Usa il login del browser», o un clic, la accende. All'avvio, Invio o un clic su «Autorizza» legge i cookie, solo per questo download. I cookie restano sul tuo PC. Su Windows la chiave di Edge, Chrome, Brave, Opera e Vivaldi spesso non si decifra, anche a programma chiuso. Firefox, se è aperto e sei entrato nel sito, si legge con la finestra aperta. Se il sito consegna video e audio separati, ffmpeg li unisce. Un flusso con protezione DRM resta non scaricabile: Netflix, Sky, DAZN, Prime e gli altri con Widevine, PlayReady o FairPlay restano chiusi.\n"
            "• Una pagina audio di RaiPlay Sound, come il GR1, porta al file e lo mette in elenco. Il file resta nel formato consegnato da Rai, anche se il nome finisce in .mp4 e dentro c'è solo l'audio. A schermo e a voce si dice che è l'audio.\n"
            "• Resta dalla 1.9.7: In «Tutto sull'audio/video», il riassunto breve è già scelto.\n"
            "  Freccia giù, o un clic, passa alla descrizione dettagliata:\n"
            "  in cima resta il riassunto e sotto il racconto scena per scena,\n"
            "  una sola richiesta a Gemini. I timestamp del racconto sono spenti.\n"
            "  Spazio sulla casella, o un clic, li accende. Se accesi, avanzano\n"
            "  con le scene, sullo stesso orologio del video.\n"
            "  Solo ciò che si vede o si sente. A schermo e a voce.\n"
            "  Su una pagina che tiene video e audio separati, per esempio RaiPlay,\n"
            "  si scaricano entrambi e ffmpeg li unisce.\n"
            "  Il file scaricato da un indirizzo resta in vista nell'elenco.\n"
            "  Insert+Tab dice quella riga, senza «invisibile» e senza «fuori schermo».\n"
            "• Resta dalla 1.9.6: Nella Standalone, menu Voce, «Solo la voce di questo programma»:\n"
            "  Ctrl+Shift+S, oppure Invio sulla voce, o un clic, accende o spegne la modalità. Tab e Shift li dice la voce in uso.\n"
            "  Dentro RTAD questa voce dice anche dove sei: la casella, il pulsante,\n"
            "  la riga dell'elenco con le frecce, la casella combinata, la voce di menu, e il simbolo che scrivi. Con Alt e le frecce dice il menu: Menu File, Menu Segnalibri, Menu Cronologia, Menu Profili, Menu Voce, Menu Strumenti, Menu Aiuto. «Pronuncia i tasti di spostamento» è spento. Invio sulla voce, o un clic, lo accende: allora dice anche Tab, Shift Tab, Shift, Control, Control A, Alt, le frecce, Inizio, Fine, Pagina su, Pagina giù, Insert, Canc, Backspace, Esc, Invio, i tasti da F1 a F12, e il tastierino numerico. Blocca maiuscole e Num Lock dicono attivato o disattivato. Se esci con Alt+Tab, o con un clic fuori dalla finestra, oppure un comando apre un'altra finestra, la voce dice: Non sei nel programma? Tieni premuto Alt e premi Tab: lo ripete a ogni finestra. Quando Tab torna sul programma, dice dove eri. Lo ripete anche a ogni clic fuori, finché non torni. Stampa schermo, Blocco scorrimento e Pausa si dicono se arrivano al programma. Stampa schermo spesso resta a Windows. Con le frecce sul menu, insieme al nome dice la scorciatoia scritta accanto. Invio sulla voce, o un clic, esegue quel comando. F8, oppure menu Voce, Dove sei: Invio sulla voce, o un clic. Dice la finestra in primo piano e il controllo: pulsante, campo di testo, elenco. «Pronuncia le lettere mentre scrivi» è spento. Invio sulla voce, o un clic, lo accende. I simboli si dicono lo stesso: punto, virgola, punto interrogativo.\n"
            "  Se NVDA è acceso, spegni il sintetizzatore con NVDA+S, altrimenti senti due voci. Se la spegni con Ctrl+Shift+S, oppure Invio sulla voce, o un clic, Spazio, F4 e gli esiti li dice NVDA. F7, oppure Invio sulla voce, o un clic, mette in pausa la voce di RTAD: quelle frasi le dice NVDA. F7 di nuovo, oppure Invio sulla voce, o un clic, la riaccende.\n"
            "  Le domande del programma, come Sì e No e le copie sul PC, le dice questa voce: il testo, i pulsanti, e su quale sei. Se la finestra è già aperta, Ctrl+Shift+S accende la voce e legge la domanda. Invio sul pulsante, o un clic, risponde. Tab passa all'altro. Esc chiude e viene detto. Nel menu del tasto applicazioni, insieme al nome dice il posto, per esempio 1 di 15. Esc, uscendo da un menu, viene detto. Nella Standalone, Salva e Sfoglia sono finestre di RTAD, dall'elenco Unità. Alt+P legge lo stato: premuto due volte di seguito lo copia. Un clic sull'etichetta Stato porta allo stato. Nell'Add-on, Salva e Sfoglia restano le finestre di Windows.\n"
            "  L'Add-on resta sulla voce di NVDA.\n"
            "• Nella Standalone, menu Voce, «Scegli voce»: Invio sulla voce, o un clic,\n"
            "  oppure Ctrl+Shift+V, apre l'elenco. Ci sono le voci di Windows (OneCore)\n"
            "  e quelle già registrate come SAPI. Invio sul pulsante OK, o un clic,\n"
            "  imposta la voce. Doppio clic sulla riga fa la stessa cosa.\n"
            "  Un clic solo seleziona la riga. Velocità e tono del menu valgono\n"
            "  anche per le voci di Windows. L'Add-on resta sulla voce di NVDA.\n"
            "• Resta dalla 1.9.5: La ricerca, se incontra un DVD video (VIDEO_TS), lo dice a schermo e a voce:\n"
            "  «La ricerca ha incontrato un DVD video (VIDEO_TS).\n"
            "  RTAD cerca i file dati sul disco (mp3, pdf, foto), non copia il film.»\n"
            "  I file dati nelle altre cartelle restano.\n"
            "• La conversazione di Gemini usa il nome del file già salvato.\n"
            "  Salva conversazione propone quello stesso nome.\n"
            "  Invio sul pulsante, e un clic.\n"
            "• Salva Immagine sull'elenco ricorda l'ultima cartella,\n"
            "  la stessa della finestra di analisi.\n"
            "  Invio sul pulsante, e un clic.\n"
            "• Nella Standalone, aprendo Salva video o Salva immagine, a volte il nome\n"
            "  non viene letto subito. Tab e poi Shift+Tab lo legge sempre:\n"
            "  la voce si riattiva. Salva testo di solito lo legge da solo.\n"
            "  Nell'Add-on il nome si sente subito.\n"
            "• Nel menu Aiuto, «Apri le guide»: Invio sulla voce, o un clic,\n"
            "  apre le guide sul web, la pagina con i due link.\n"
            "  L'indirizzo è\n"
            "  https://barramaurizio.github.io/ricerca_testuale_accesso_digitale/guida/\n"
            "• Resta dalla 1.9.4: In Word, Invio o doppio clic su un link interno va a quel titolo, qui.\n"
            "  A schermo e a voce: «Titolo “nome”, qui nel testo.»\n"
            "  Se il titolo non c'è: «Il titolo di destinazione non c'è.»\n"
            "  Un clic solo seleziona la riga.\n"
            "• In un file ODT, Leggi documento mostra i titoli e i link, come in Word.\n"
            "  Invio o doppio clic su un titolo del sommario, o su un link interno,\n"
            "  va a quel titolo, qui. Un clic solo seleziona la riga.\n"
            "  Un sito web si apre fuori.\n"
            "• Salva immagine, se la pagina consegna il testo del post, propone un pezzo breve di quel testo. Se non lo consegna, propone il nome della pagina, il più lungo che Windows accetta. Con Ctrl+Alt+V, o Descrivi da URL, l'indirizzo del post oppure l'indirizzo della foto: con il post, il nome è il commento; con solo la foto, se l'hai già descritta con la pagina, il nome resta quello del post. Salva audio o Salva video propone il nome della pagina,\n"
            "  il più lungo che Windows accetta per un file.\n"
            "  Se lo cambi, anche solo qualche carattere, Salva testo propone\n"
            "  lo stesso nome, con .rtad.txt. Invio sul pulsante, e un clic.\n"
            "• La guida del menu e la guida pratica sono anche sul web,\n"
            "  lo stesso testo di chi ha il programma, aggiornate a ogni versione.\n"
            "  L'indirizzo è\n"
            "  https://barramaurizio.github.io/ricerca_testuale_accesso_digitale/guida/\n"
            "• Resta dalla 1.9.3: Il corpo HTML di un'e-mail, l'articolo di un feed e una fonte\n"
            "  della chat si aprono nel lettore di pagina.\n"
            "  Invio o doppio clic su un'intestazione o su un link\n"
            "  della stessa pagina va a quel punto, qui.\n"
            "  Invio su Apri nel browser di Windows apre la pagina anche lì,\n"
            "  e un clic sullo stesso pulsante.\n"
            "  Word e PDF restano sul lettore di prima.\n"
            "• Se l'immagine viene da Internet, la scheda tecnica\n"
            "  e la descrizione avanzata dicono\n"
            "  «Indirizzo immagine: https://….».\n"
            "  Se la pagina è un altro indirizzo, anche «Pagina: https://….».\n"
            "  Solo un'area dello schermo:\n"
            "  «Immagine dallo schermo. Un indirizzo non c'è.»\n"
            "  Invio su Salva immagine, e un clic, tengono la copia.\n"
            "  A schermo e a voce il punto in cui il file è stato scritto.\n"
            "• Salva video, o Salva audio se è arrivata solo la traccia,\n"
            "  tiene il file già scaricato per l'analisi.\n"
            "  Se video e audio sono due tracce, salva entrambi.\n"
            "  Invio sul pulsante, e un clic.\n"
            "  A schermo e a voce il punto in cui il file è stato scritto.\n"
            "  Un link diretto scrive «Indirizzo file: https://….».\n"
            "  Su YouTube, X e le altre pagine l'indirizzo temporaneo\n"
            "  non si scrive. Ogni pagina passa da yt-dlp,\n"
            "  anche una playlist .m3u8 o .mpd.\n"
            "  Un contenuto protetto resta non scaricabile.\n"
            "• Resta dalla 1.9.2: Leggi documento su un EPUB apre un capitolo nel lettore\n"
            "  dentro RTAD. A schermo e a voce:\n"
            "  «Capitolo: titolo. N intestazioni, M link. Passo 1 di 1.»\n"
            "  Il sommario del libro è nella finestra:\n"
            "  Invio apre quel capitolo, qui.\n"
            "  Invio su un'intestazione va a quel punto, qui.\n"
            "  Invio su un link interno resta nel libro.\n"
            "  Indietro e Avanti tornano al capitolo di prima.\n"
            "  Anche Alt+freccia sinistra e Alt+freccia destra.\n"
            "  Un link http esce nel browser di Windows:\n"
            "  «Apertura sito web esterno: titolo.»\n"
            "  Senza intestazioni: «Nessuna intestazione in questa pagina.»\n"
            "  Senza link: «Nessun link in questa pagina.»\n"
            "  Senza sommario: «Nessuna voce di sommario.»\n"
            "  Word e PDF restano sul lettore di prima.\n"
            "• Leggi documento su una pagina HTML, o su un indirizzo\n"
            "  Internet già scaricato come pagina, apre il lettore\n"
            "  dentro RTAD. A schermo e a voce:\n"
            "  «Pagina: titolo. N intestazioni, M link. Passo 1 di 1.»\n"
            "  Invio su un'intestazione va a quel punto, qui.\n"
            "  Invio su un link della stessa pagina va a quel punto.\n"
            "  Invio su un link di un altro sito apre quella pagina, qui.\n"
            "  Indietro e Avanti tornano al punto di prima:\n"
            "  un'altra intestazione della stessa pagina, o un altro sito.\n"
            "  Anche Alt+freccia sinistra e Alt+freccia destra.\n"
            "  «Apri nel browser di Windows» apre il link selezionato.\n"
            "  Per un'intestazione, prima Invio nel lettore, poi lo stesso pulsante:\n"
            "  il browser si apre su quel punto. Invio resta nel lettore.\n"
            "  Senza intestazioni: «Nessuna intestazione in questa pagina.»\n"
            "  Senza link: «Nessun link in questa pagina.»\n"
            "  Word e PDF restano sul lettore di prima.\n"
            "• Nelle guide, il procedimento per FFmpeg (un file già\n"
            "  sul computer), per yt-dlp (un indirizzo Internet)\n"
            "  e per i crediti prepagati di Gemini.\n"
            "• Resta dalla 1.9.0: Chiedi a Gemini… su ogni risultato che ha un file,\n"
            "  un messaggio o un estratto: anche un messaggio dentro\n"
            "  una casella Thunderbird, un .eml, un vecchio .doc,\n"
            "  uno zip, un feed. In chat, a schermo e a voce:\n"
            "  «Punto della ricerca: … Estratto: …».\n"
            "  Gemini riceve lo stesso punto.\n"
            "  Un messaggio della casella è una chat sua,\n"
            "  non tutta la casella. Un allegato PDF già estratto\n"
            "  apre la chat su quel PDF.\n"
            "  Una riga che è solo un indirizzo dice, a schermo e a voce:\n"
            "  «Questa riga è solo un indirizzo. Aprilo nel browser.»\n"
            "  Senza la chiave resta:\n"
            "  «Per conversare con Gemini serve la chiave personale, da Strumenti.»\n"
            "• Ctrl+H e Ctrl+Shift+H ricordano fino a 200 testi\n"
            "  e 200 percorsi. L'ultimo usato sta in cima.\n"
            "  I venti già salvati restano: il ventunesimo si aggiunge\n"
            "  quando cerchi o scegli un percorso nuovo.\n"
            "• Ctrl+Alt+V, se negli Appunti non c'è un file,\n"
            "  prende il testo di un messaggio, lo mette in elenco\n"
            "  e lo apre nel lettore di pagina.\n"
            "  A schermo e a voce:\n"
            "  «Messaggio incollato. È in elenco: titolo.\n"
            "  Si apre ora. Invio o doppio clic sulla riga lo riapre.»\n"
            "  Da lì, Chiedi a Gemini.\n"
            "  Un file .eml copiato o trascinato resta un file, come gli altri:\n"
            "  «Il file è in elenco: nome. Da qui puoi fare altre operazioni.»\n"
            "  Poi chiede: «Apri ora questo messaggio nel lettore di pagina?»\n"
            "  Invio sul pulsante Sì, oppure un clic.\n"
            "  Se non ha un corpo HTML resta il lettore della posta.\n"
            "  Nel menu del tasto destro, o del tasto applicazioni:\n"
            "  «Apri nel lettore di pagina». Invio sulla voce, oppure un clic.\n"
            "• Resta dalla 1.8.9: Confronta file… e i PDF firmati\n"
            "  con DocuSign. «trascriv iamo» resta con lo spazio.\n"
            "• Resta dalla 1.8.8: scheda video, glossario nel lettore,\n"
            "  pagine HTML, indirizzo Internet in elenco.\n"
            "• Resta dalla 1.8.7: punti di lettura, cifre nei PDF, lettere EPUB.\n"
            "• Resta dalla 1.8.6: Whisper sul mio PC, casella spenta.\n"
            "• Ultima versione NVDA testata: 2026.3.2. Le chat stanno nella cartella comune, insieme alla Standalone.\n"
            "--------------------------------------------------\n"
            "Grazie per usare Ricerca Testuale Accesso Digitale!\n"
        )

        lbl_info = wx.StaticText(panel, label="Leggi tutte le novità dell'ultimo aggiornamento:")
        vbox.Add(lbl_info, 0, wx.ALL, 8)

        self.txt_display = wx.TextCtrl(panel, value=text_content, style=wx.TE_MULTILINE | wx.TE_READONLY)
        try:
            self.txt_display.SetName("Novità della versione")
        except Exception:
            pass
        vbox.Add(self.txt_display, 1, wx.EXPAND | wx.ALL, 8)

        hbox_btns = wx.BoxSizer(wx.HORIZONTAL)
        btn_close = wx.Button(panel, label="Chiudi e Continua (ESC)")
        btn_close.Bind(wx.EVT_BUTTON, lambda e: self.Destroy())
        hbox_btns.Add(btn_close, 0, wx.ALL, 5)

        vbox.Add(hbox_btns, 0, wx.ALIGN_CENTER | wx.ALL, 5)
        panel.SetSizer(vbox)
        self._saved_insert = 0
        self._had_deactivate = False
        self._restoring_focus = False
        self._icon_pending = False
        self._icon_tries = 0
        self.Centre()
        self.txt_display.SetFocus()
        wx.CallAfter(self.txt_display.SetFocus)
        self.Bind(wx.EVT_CHAR_HOOK, self.on_char_hook)
        self.Bind(wx.EVT_ACTIVATE, self._on_activate)
        self.Bind(wx.EVT_ICONIZE, self._on_iconize)

        rtad_speak("Finestra delle novità aperta. Usa le frecce per leggere.")

    def _remember_pos(self):
        try:
            self._saved_insert = self.txt_display.GetInsertionPoint()
        except Exception:
            pass

    def _kick_caret(self, pos):
        """Secondo passaggio sul testo delle novità. Non sul riquadro."""
        try:
            if self.IsIconized() or not self.IsShown():
                return
            self.txt_display.SetFocus()
            end = self.txt_display.GetLastPosition()
            pos = max(0, min(int(pos or 0), end))
            self.txt_display.SetInsertionPoint(pos)
            self.txt_display.SetSelection(pos, pos)
            try:
                self.txt_display.ShowPosition(pos)
            except Exception:
                pass
        except Exception:
            pass

    def _focus_news_field(self):
        """Solo il testo delle novità, poi il punto di inserimento. Mai il riquadro."""
        try:
            if not self.IsShown() or self.IsIconized():
                return False
            pos = max(0, int(getattr(self, "_saved_insert", 0) or 0))
            end = self.txt_display.GetLastPosition()
            pos = min(pos, end)
            self.txt_display.SetFocus()
            self.txt_display.SetInsertionPoint(pos)
            self.txt_display.SetSelection(pos, pos)
            wx.CallLater(80, self._kick_caret, pos)
            wx.CallLater(260, self._kick_caret, pos)
            return True
        except Exception:
            return False

    def _restore_focus(self):
        """Alt+Tab con la finestra già visibile."""
        if getattr(self, "_icon_pending", False):
            return
        if getattr(self, "_restoring_focus", False):
            return
        try:
            if not self.IsShown() or self.IsIconized():
                return
        except Exception:
            return
        self._restoring_focus = True
        self._focus_news_field()
        try:
            wx.CallLater(300, lambda: setattr(self, "_restoring_focus", False))
        except Exception:
            self._restoring_focus = False

    def _restore_from_icon(self, last=False):
        if not getattr(self, "_icon_pending", False):
            return
        try:
            ready = bool(self.IsShown()) and not bool(self.IsIconized())
        except Exception:
            ready = False
        if not ready:
            if last:
                self._icon_tries = int(getattr(self, "_icon_tries", 0) or 0) + 1
                if self._icon_tries < 4:
                    wx.CallLater(400, self._restore_from_icon, True)
            return
        self._focus_news_field()
        if last:
            self._icon_pending = False

    def _on_activate(self, event):
        if event.GetActive():
            try:
                iconic = bool(self.IsIconized())
            except Exception:
                iconic = False
            if iconic or getattr(self, "_icon_pending", False):
                event.Skip()
                return
            if getattr(self, "_restoring_focus", False):
                event.Skip()
                return
            if getattr(self, "_had_deactivate", False):
                self._had_deactivate = False
                wx.CallLater(100, self._restore_focus)
        else:
            self._had_deactivate = True
            self._remember_pos()
        event.Skip()

    def _on_iconize(self, event):
        if event.IsIconized():
            self._remember_pos()
            self._icon_pending = True
            self._icon_tries = 0
        else:
            self._icon_pending = True
            self._icon_tries = 0
            wx.CallLater(280, self._restore_from_icon, False)
            wx.CallLater(560, self._restore_from_icon, False)
            wx.CallLater(900, self._restore_from_icon, True)
        event.Skip()

    def on_char_hook(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            self.Destroy()
        else:
            event.Skip()


class PracticalGuideFrame(wx.Frame):
    """Guida in linguaggio semplice (parallela alla guida tecnica F1)."""

    def __init__(self, parent):
        title = (
            rtad_guida_pratica.get_guide_title()
            if rtad_guida_pratica is not None
            else "Guida pratica"
        )
        super(PracticalGuideFrame, self).__init__(
            parent,
            title=title,
            size=(760, 560),
            style=wx.DEFAULT_FRAME_STYLE,
        )

        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        if rtad_guida_pratica is not None:
            text_content = rtad_guida_pratica.get_guide_text()
        else:
            text_content = (
                "Guida pratica non disponibile in questa build.\n"
                "Usa Aiuto → Guida ai Comandi (F1)."
            )

        lbl_info = wx.StaticText(
            panel,
            label="Guida semplice per conoscere il programma. Le frecce scorrono il testo.",
        )
        vbox.Add(lbl_info, 0, wx.ALL, 8)

        self.txt_display = wx.TextCtrl(
            panel,
            value=text_content,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
        )
        vbox.Add(self.txt_display, 1, wx.EXPAND | wx.ALL, 8)

        hbox_btns = wx.BoxSizer(wx.HORIZONTAL)
        btn_close = wx.Button(panel, label="Chiudi (ESC)")
        btn_close.Bind(wx.EVT_BUTTON, lambda e: self.Destroy())
        hbox_btns.Add(btn_close, 0, wx.ALL, 5)
        vbox.Add(hbox_btns, 0, wx.ALIGN_CENTER | wx.ALL, 5)

        panel.SetSizer(vbox)
        self._saved_insert = 0
        self._had_deactivate = False
        self._restoring_focus = False
        self._icon_pending = False
        self._icon_tries = 0
        self.Centre()
        self.txt_display.SetFocus()
        self.Bind(wx.EVT_CHAR_HOOK, self.on_char_hook)
        self.Bind(wx.EVT_ACTIVATE, self._on_activate)
        self.Bind(wx.EVT_ICONIZE, self._on_iconize)
        rtad_speak(
            "Guida pratica aperta. Usa le frecce per leggere. Esc per chiudere."
        )

    def _remember_pos(self):
        try:
            self._saved_insert = self.txt_display.GetInsertionPoint()
        except Exception:
            pass

    def _kick_caret(self, pos):
        try:
            if self.IsIconized() or not self.IsShown():
                return
            self.txt_display.SetFocus()
            end = self.txt_display.GetLastPosition()
            pos = max(0, min(int(pos or 0), end))
            self.txt_display.SetInsertionPoint(pos)
            self.txt_display.SetSelection(pos, pos)
        except Exception:
            pass

    def _focus_guide_field(self):
        try:
            if not self.IsShown() or self.IsIconized():
                return False
            pos = max(0, int(getattr(self, "_saved_insert", 0) or 0))
            end = self.txt_display.GetLastPosition()
            pos = min(pos, end)
            self.txt_display.SetFocus()
            self.txt_display.SetInsertionPoint(pos)
            self.txt_display.SetSelection(pos, pos)
            wx.CallLater(80, self._kick_caret, pos)
            wx.CallLater(260, self._kick_caret, pos)
            return True
        except Exception:
            return False

    def _restore_focus(self):
        if getattr(self, "_icon_pending", False) or getattr(self, "_restoring_focus", False):
            return
        try:
            if not self.IsShown() or self.IsIconized():
                return
        except Exception:
            return
        self._restoring_focus = True
        self._focus_guide_field()
        try:
            wx.CallLater(300, lambda: setattr(self, "_restoring_focus", False))
        except Exception:
            self._restoring_focus = False

    def _restore_from_icon(self, last=False):
        if not getattr(self, "_icon_pending", False):
            return
        try:
            ready = bool(self.IsShown()) and not bool(self.IsIconized())
        except Exception:
            ready = False
        if not ready:
            if last and int(getattr(self, "_icon_tries", 0) or 0) < 4:
                self._icon_tries = int(getattr(self, "_icon_tries", 0) or 0) + 1
                wx.CallLater(400, self._restore_from_icon, True)
            return
        self._focus_guide_field()
        if last:
            self._icon_pending = False

    def _on_activate(self, event):
        if event.GetActive():
            try:
                iconic = bool(self.IsIconized())
            except Exception:
                iconic = False
            if iconic or getattr(self, "_icon_pending", False):
                event.Skip()
                return
            if getattr(self, "_had_deactivate", False):
                self._had_deactivate = False
                wx.CallLater(100, self._restore_focus)
        else:
            self._had_deactivate = True
            self._remember_pos()
        event.Skip()

    def _on_iconize(self, event):
        if event.IsIconized():
            self._remember_pos()
            self._icon_pending = True
            self._icon_tries = 0
        else:
            self._icon_pending = True
            self._icon_tries = 0
            wx.CallLater(280, self._restore_from_icon, False)
            wx.CallLater(560, self._restore_from_icon, False)
            wx.CallLater(900, self._restore_from_icon, True)
        event.Skip()

    def on_char_hook(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            self.Destroy()
        else:
            event.Skip()


class ShortcutsFrame(wx.Frame):
    def __init__(self, parent):
        super(ShortcutsFrame, self).__init__(
            parent,
            title=f"{APP_TITLE} v{APP_VERSION} - Comandi e Info",
            size=(680, 560),
            style=wx.DEFAULT_FRAME_STYLE,
        )

        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        self.text_content = (
            f"{APP_TITLE} v{APP_VERSION}\n"
            "Autore e Sviluppatore: Maurizio Barra (Accesso Digitale)\n\n"
            "--------------------------------------------------\n"
            "COMANDI E SCORCIATOIE DA TASTIERA:\n"
            "--------------------------------------------------\n"
            "Comandi Globali NVDA:\n"
            "  - NVDA + Shift + Control + F : Apri la finestra principale di ricerca\n"
            "  - NVDA + Shift + Control + S : Apri questa finestra comandi\n"
            "  - NVDA + Shift + Control + D : Apri la pagina per le Donazioni PayPal\n"
            "  - NVDA + Shift + G : Descrivi grafica web (lettera g) oppure file immagine\n"
            "    selezionato in Esplora file / Desktop (senza aprirlo)\n"
            "  - (Per la Guida in formato Web, usa Gestione Componenti Aggiuntivi -> Guida)\n\n"
            "Comandi Finestra di Ricerca:\n"
            "  - Alt + T : Imposta la scansione su TUTTO IL PC (tutte le unità attive)\n"
            "  - Alt + N : Annulla ricerca in corso e mantieni i risultati\n"
            "  - Alt + I : Mostra Info Versione e Autore\n"
            "  - Alt + P : Annuncia lo stato (due volte velocemente per copiare negli appunti)\n"
            "  - Pulsante Copia Stato : copia i dettagli della ricerca negli appunti\n"
            "  - Ctrl + Shift + G : Conversazioni Gemini già salvate\n"
            "  - Alt + B : Conversazioni Gemini (finestra principale)\n"
            "  - Alt + Q : Nuova conversazione Gemini, anche senza un file\n"
            "  - Alt + A : Allega file. Elenco per data, i più recenti in cima\n"
            "  - Strumenti, Confronta file… : da due a dodici file. Anche nel menu del risultato\n"
            "  - Strumenti, Registratore audio… : Invio sulla voce, o un clic, apre la finestra. Da dove: Microfono, oppure Ciò che senti. Alt+O registra, Spazio o Alt+U pausa, Alt+D riprende, Alt+E ferma. S dice il tempo. Alt+X salva. Poi chiede se ascoltare subito. La dettatura resta quella che scrive il testo. Nella Standalone installata: sul vuoto o su una cartella, Registra con RTAD; Invia a → Registratore RTAD. Vale per la Standalone e per l'Add-on.\n  - Strumenti, Dettatura vocale… : Invio sulla voce, o un clic, apre la finestra. Da dove: Microfono, oppure Ciò che senti. Alt+O ascolta, Alt+U pausa, Alt+D riprende, Alt+E ferma. Ctrl+F cerca nel testo. Alt+Y trova la parola dopo. Alt+Maiusc+Y trova la parola prima. Alt+X salva. La finestra resta aperta. Vale per la Standalone e per l'Add-on.\n  - Strumenti, Fotocamera… : Invio sulla voce, o un clic, apre la fotocamera. La mano parla quando cambia luce, contrasto, colore, nitidezza, volto, distanza o stabilità. Spazio sulla lista Misure, o Invio sul pulsante Com'è ora, o un clic, ripete tutto. Quando è pronto dice la frase e, se la casella è spuntata, fa un breve suono. Alt+S, oppure Invio su Scatta, o un clic, salva nome-scatto. Alt+V registra e ferma. Nella Standalone installata, in Esplora file, Cerca con Accesso Digitale: Com'è questa foto, Com'è questo video, e sul vuoto Fotocamera (Accesso Digitale). Nella lista Parametri, su e giù scelgono; freccia destra alza, freccia sinistra abbassa; Home rimette automatico. Sul risultato: Com'è questa foto, oppure Com'è questo video.\n"
            "  - Strumenti, Taglia e unisci audio/video… : Invio sulla voce, o un clic, apre la finestra. Due numeri, 1:20, sono un minuto e 20 secondi. Tre numeri, 01:20:50, sono un'ora, 20 minuti e 50 secondi. Se scrivi solo la Fine, il tratto parte dall'inizio. Se scrivi solo l'Inizio, il tratto arriva fino alla fine del file. Il file unito si chiama nome1-unione-nome2. Da tre file in su: i primi due e e-N. Se il nome c'è già, si aggiunge -2. Lo Stato, la barra di stato e Fatti dicono la stessa frase, con il nome di ogni file. Dall'elenco, Alt e la lettera del pulsante fa la stessa cosa: A Aggiungi, K Aggiungi cartella, S Sposta su, G Sposta giù, M Rimuovi, C Ascolta, F Ferma, T Tieni, O Togli, L Altro tratto, E Esegui, U Unisci. Invio sul pulsante Aggiungi cartella, o un clic, mette gli audio e i video di quella cartella. Le cartelle dentro non si aprono. Invio sul pulsante Esegui, o un clic, taglia la riga selezionata. Invio sul pulsante Unisci, o un clic, unisce almeno due file. Il file di partenza resta com'è.\n"
            "  - Strumenti, Taglia e unisci immagini… : Invio sulla voce, o un clic, apre la finestra. L'anteprima è più alta. Il file scritto resta a misura intera. Invio sul pulsante Un quarto a destra, Un quarto a sinistra o Mezzo giro, o un clic, gira l'immagine. Invio sul pulsante Esegui, o un clic, scrive nome-giro-un-quarto-a-destra, nome-giro-un-quarto-a-sinistra o nome-giro-mezzo-giro. Anche dal menu del risultato, su un'immagine: Taglia e unisci. Invio sul pulsante Metà sinistra, Metà destra, Metà sopra, Metà sotto o Centro, o un clic, tiene quel taglio. Col mouse, trascina un rettangolo sull'immagine: al rilascio i quattro numeri, sinistra, alto, larghezza e altezza, si riempiono. Invio sul pulsante Esegui, o un clic, scrive il taglio. Invio sul pulsante Uno sotto l'altro o Uno accanto all'altro, o un clic, unisce almeno due immagini. Invio sul pulsante Aggiungi cartella, o un clic, mette le immagini di quella cartella. Le cartelle dentro non si aprono. Il file di partenza resta com'è.\n"
            "  - Strumenti, Scrivi nel PDF… : Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un PDF: Scrivi nel PDF. Pagina 1 è la prima del file. Lo Stato dice la riga e il carattere del cursore. Invio sul pulsante, o un clic, fa la stessa cosa di Alt e la lettera. Il file nuovo si chiama nome-scritto. Il file di partenza resta com'è. La firma elettronica p7m resta di Aruba Sign. Nella Standalone installata, in Esplora file: Scrivi nel PDF. Invia a: Scrivi nel PDF RTAD. Portable e Add-on: niente menu di Esplora file automatico.\n  - Strumenti, PDF e testo… : Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un PDF: PDF e testo. Da e A sono le pagine. Pagina 1 è la prima del file. Invio sul pulsante Scrivi il PDF, o un clic, scrive nome-pagine-3-8. Invio sul pulsante Unisci i PDF, o un clic, unisce almeno due PDF: nome1-unione-nome2. Invio sul pulsante Unisci i testi, o un clic, scrive un testo con il nome di ogni file come titolo. Nel lettore, Invio sul pulsante Salva la selezione, o un clic, scrive solo il testo selezionato: nome-selezione. Nella Standalone installata, in Esplora file: PDF e testo. Invia a: PDF e testo RTAD. Portable e Add-on: niente Invia a automatico. Nella Standalone installata, in Apri con, c’è Ricerca Testuale Accesso Digitale: Sempre lo rende il lettore predefinito dei PDF. Lo scegli tu, nelle app predefinite di Windows. Portable e Add-on non possono.\n"
            "  - Strumenti, Converti audio e video… : Invio sulla voce, o un clic, apre la finestra. Anche dal menu del risultato, su un audio o un video: Converti. Invio sul pulsante Aggiungi cartella, o un clic, mette gli audio e i video di quella cartella. Le cartelle dentro non si aprono. Nell'elenco Formato, freccia su e freccia giù scelgono. Invio sul pulsante Converti la riga, o un clic, scrive il file selezionato. Invio sul pulsante Converti tutti, o un clic, scrive ogni riga. Da un video a un formato audio si tiene solo l'audio. Un audio non diventa un video. Il file di partenza resta com'è.\n"
            "  - Nella finestra Confronta: Alt + A aggiunge, Alt + L toglie, anche prima di Invio. Canc sull'elenco toglie\n"
            "  - Nella scelta: Shift + freccia giù, Control + freccia, Control + Spazio, Alt + C cambia cartella\n"
            "  - Sotto i file già scelti: Alt + L ne toglie uno prima di Invio. Sulla finestra principale Alt + L resta la chiave Google\n"
            "  - Nella scelta allegati di Gemini, la lista sotto si chiama Allegati: Alt + L toglie prima di Invio\n"
            "  - Sulla conversazione, Alt + L toglie un allegato già messo, prima della domanda\n"
            "  - Shift + Invio : nella domanda della chat, va a capo\n"
            "  - Alt + L : Chiave Google Vision\n"
            "  - Alt + H : Chiave Gemini\n"
            "  - Alt + G : Chiedi a Gemini (sul report o nel lettore documento)\n"
            "  - Alt + U : Traduci il testo già aperto (report o lettore)\n"
            "  - Sul file .rtad.txt: Chiedi a Gemini usa il resoconto già salvato\n"
            "  - Alt + F : Apri la fonte selezionata (anche se sei sull'elenco)\n"
            "  - Ctrl + H : Cronologia testi cercati (riprendi una ricerca precedente)\n"
            "  - Ctrl + Shift + H : Cronologia percorsi usati\n"
            "  - Ctrl + F : Salta alla casella per filtrare i risultati trovati\n"
            "  - TAB oppure Alt+S / S : Raggiunge anche il campo 'Stato avanzamento' leggibile dallo screen reader\n"
            "  - Alt + K : Scatta uno screenshot salvato in 'Catture di schermata'\n"
            "  - Alt + Shift + K : Cattura schermo e descrivi l'immagine\n"
            "  - Ctrl + Shift + U : Descrivi immagine da URL\n"
            "  - Ctrl + Shift + I : Descrivi immagine dagli Appunti (o URL)\n"
            "  - Ctrl + P : Stampa rapida dei risultati di ricerca in lista\n"
            "  - Ctrl + E : Esporta Risultati\n"
            "  - Ctrl + D : Aggiunge percorso attuale ai Segnalibri\n"
            "  - Nel lettore, Ctrl + B: aggiunge un punto di lettura, quanti ne vuoi. Ctrl + Shift + B: ultimo. Invio sull'elenco: scegli. Non è Ctrl + D.\n"            "  - Ctrl + Shift + P : Salva profilo di ricerca attuale\n"            "  - Ctrl + Shift + L : Carica un profilo di ricerca\n"
            "  - INVIO (su campo testo) : Avvia subito la ricerca\n"
            "  - INVIO (sui risultati) : Apri file alla riga esatta, oppure articolo feed nel browser\n"
            "  - SPAZIO / F4 : Anteprima vocale immediata del contesto\n"
            "  - F7 : Attiva / Disattiva annunci RTAD (Mute)\n"
            "  - Menu Voce : Mute RTAD (velocità/voce = impostazioni NVDA)\n"
            "  - Tasto APPLICAZIONI : Menu contestuale del file selezionato\n"
            "  - ESC : Chiudi la finestra\n\n"
            "Feed RSS e Thunderbird:\n"
            "  - Pulsante 'Feed Thunderbird' : trova le cartelle Mail\\Feeds del profilo\n"
            "  - Nel percorso puoi incollare URL http(s) o più percorsi separati da ; o ,\n"
            "  - Casella 'occorrenze grezze' : aggiunge anche risultati [FEED-RIGA] nel file\n"
            "  - [RSS] / [FEED] : Invio apre l'articolo nel browser\n"
            "  - [FEED-RIGA] : Invio salta alla riga nel file (Notepad++ se disponibile)\n\n"
            "--------------------------------------------------\n"
            "SOSTIENI IL PROGETTO:\n"
            f"{DONATION_URL}\n"
            "--------------------------------------------------"
        )

        lbl_info = wx.StaticText(
            panel,
            label="Usa le frecce Su/Giù e Sinistra/Destra per navigare nel testo:",
        )
        vbox.Add(lbl_info, 0, wx.ALL, 8)

        self.txt_display = wx.TextCtrl(
            panel,
            value=self.text_content,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
        )
        vbox.Add(self.txt_display, 1, wx.EXPAND | wx.ALL, 8)

        hbox_btns = wx.BoxSizer(wx.HORIZONTAL)
        btn_copy = wx.Button(panel, label="&Copia Testo Comandi")
        btn_copy.Bind(wx.EVT_BUTTON, self.on_copy_text)
        hbox_btns.Add(btn_copy, 0, wx.ALL, 5)

        btn_donate = wx.Button(panel, label="Apri Link &Donazione...")
        btn_donate.Bind(wx.EVT_BUTTON, lambda e: webbrowser.open(DONATION_URL))
        hbox_btns.Add(btn_donate, 0, wx.ALL, 5)

        btn_close = wx.Button(panel, label="Chiudi (ESC)")
        btn_close.Bind(wx.EVT_BUTTON, lambda e: self.Destroy())
        hbox_btns.Add(btn_close, 0, wx.ALL, 5)

        vbox.Add(hbox_btns, 0, wx.ALIGN_CENTER | wx.ALL, 5)
        panel.SetSizer(vbox)
        self.Centre()
        self.txt_display.SetFocus()
        self.Bind(wx.EVT_CHAR_HOOK, self.on_char_hook)

    def on_copy_text(self, event):
        if wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(self.text_content))
            wx.TheClipboard.Close()
            rtad_speak("Testo dei comandi copiato negli appunti!")

    def on_char_hook(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            self.Destroy()
        else:
            event.Skip()


class SearchFrame(wx.Frame):

    def __init__(self):
        super(SearchFrame, self).__init__(
            None,
            title=f"{APP_TITLE} v{APP_VERSION} - Maurizio Barra",
            size=(860, 780),
            style=wx.DEFAULT_FRAME_STYLE,
        )
        self._rtad_frame = True

        self._stop_search = False
        self.current_percent = 0
        self.scanned_count = 0
        self.current_matches = []
        self._results_ready = False
        self.file_map = {}
        self.current_query = ""
        self.live_matches_count = 0
        self.bookmark_items = []
        self.profile_items = []
        self.history_query_items = []
        self.last_alt_p_time = 0
        self.last_feed_raw_occurrences = 0
        self.current_sort = load_sort_preference()
        try:
            load_rtad_speech_settings()
        except Exception:
            pass

        self._init_menu_bar()
        self._last_focus_ctrl = None
        self.Bind(wx.EVT_ACTIVATE, self._on_search_activate)
        self.Bind(wx.EVT_ICONIZE, self._on_search_iconize)

        panel = wx.Panel(self)
        panel.SetName("Ricerca testuale")
        vbox = wx.BoxSizer(wx.VERTICAL)

        lbl_query = wx.StaticText(panel, label="Testo o frase da cercare (supporta più termini e dialetti):")
        vbox.Add(lbl_query, 0, wx.ALL, 5)
        hbox_query = wx.BoxSizer(wx.HORIZONTAL)
        self.txt_query = wx.TextCtrl(panel, style=wx.TE_PROCESS_ENTER)
        self.txt_query.Bind(wx.EVT_TEXT_ENTER, lambda e: self.start_search_thread())
        hbox_query.Add(self.txt_query, 1, wx.EXPAND | wx.ALL, 5)
        btn_query_hist = wx.Button(panel, label="Cronologia")
        btn_query_hist.Bind(wx.EVT_BUTTON, self.on_recall_query_history)
        hbox_query.Add(btn_query_hist, 0, wx.ALL, 5)
        vbox.Add(hbox_query, 0, wx.EXPAND)

        hbox_filter = wx.BoxSizer(wx.HORIZONTAL)
        vbox_filter_choice = wx.BoxSizer(wx.VERTICAL)
        lbl_filter = wx.StaticText(panel, label="Tipo di file da cercare:")
        vbox_filter_choice.Add(lbl_filter, 0, wx.ALL, 5)
        self.combo_filter = wx.Choice(
            panel,
            choices=_filter_choice_labels(),
        )
        self.combo_filter.SetSelection(0)
        self.combo_filter.Bind(wx.EVT_CHOICE, self.on_filter_changed)
        self.combo_filter.Bind(wx.EVT_KEY_DOWN, self.on_filter_key_down)
        vbox_filter_choice.Add(self.combo_filter, 1, wx.EXPAND | wx.ALL, 5)
        hbox_filter.Add(vbox_filter_choice, 1, wx.EXPAND)

        self.vbox_custom_ext = wx.BoxSizer(wx.VERTICAL)
        lbl_custom_ext = wx.StaticText(panel, label="Estensione specifica (es. .ini o .srt):")
        self.vbox_custom_ext.Add(lbl_custom_ext, 0, wx.ALL, 5)
        self.txt_custom_ext = wx.TextCtrl(panel, value=".txt")
        self.txt_custom_ext.Enable(False)
        self.vbox_custom_ext.Add(self.txt_custom_ext, 1, wx.EXPAND | wx.ALL, 5)
        hbox_filter.Add(self.vbox_custom_ext, 1, wx.EXPAND)
        vbox.Add(hbox_filter, 0, wx.EXPAND)

        lbl_path = wx.StaticText(
            panel,
            label=(
                "Percorso di ricerca (cartella, unità, singolo file, o URL Feed RSS; "
                "memoria automatica):"
            ),
        )
        vbox.Add(lbl_path, 0, wx.ALL, 5)

        hbox_path = wx.BoxSizer(wx.HORIZONTAL)
        self.txt_path = wx.TextCtrl(panel, value=load_last_path())
        hbox_path.Add(self.txt_path, 1, wx.EXPAND | wx.ALL, 5)

        btn_browse = wx.Button(panel, label="Pulsante Sfoglia...")
        btn_browse.Bind(wx.EVT_BUTTON, self.on_browse)
        hbox_path.Add(btn_browse, 0, wx.ALL, 5)

        btn_paste_path = wx.Button(panel, label="Incolla…")
        btn_paste_path.SetToolTip(
            "Incolla dagli Appunti un file, un percorso o il testo di un messaggio "
            "(Ctrl+Alt+V)"
        )
        btn_paste_path.Bind(wx.EVT_BUTTON, self.on_paste_path_from_clipboard)
        hbox_path.Add(btn_paste_path, 0, wx.ALL, 5)

        btn_all_pc = wx.Button(panel, label="&Tutto il PC")
        btn_all_pc.Bind(wx.EVT_BUTTON, self.on_search_all_pc)
        hbox_path.Add(btn_all_pc, 0, wx.ALL, 5)

        btn_tb_feeds = wx.Button(panel, label="Feed Thunderbird")
        btn_tb_feeds.Bind(wx.EVT_BUTTON, self.on_detect_thunderbird_feeds)
        hbox_path.Add(btn_tb_feeds, 0, wx.ALL, 5)
        vbox.Add(hbox_path, 0, wx.EXPAND)

        self.chk_feed_raw = wx.CheckBox(
            panel,
            label="Nei feed, elenca anche le occorrenze grezze (oltre agli articoli)",
        )
        self.chk_feed_raw.SetValue(False)
        vbox.Add(self.chk_feed_raw, 0, wx.ALL, 5)

        self.chk_ocr = wx.CheckBox(
            panel,
            label="Includi testo in immagini e PDF scansionati (OCR, più lento)",
        )
        try:
            self.chk_ocr.SetValue(load_include_ocr_preference())
        except Exception:
            self.chk_ocr.SetValue(False)
        self.chk_ocr.Bind(wx.EVT_CHECKBOX, self.on_ocr_checkbox)
        vbox.Add(self.chk_ocr, 0, wx.ALL, 5)

        self.chk_visual = wx.CheckBox(
            panel,
            label="Includi contenuto visivo delle immagini (etichette/scene, richiede Google Vision)",
        )
        try:
            self.chk_visual.SetValue(load_include_visual_preference())
        except Exception:
            self.chk_visual.SetValue(False)
        self.chk_visual.Bind(wx.EVT_CHECKBOX, self.on_visual_checkbox)
        vbox.Add(self.chk_visual, 0, wx.ALL, 5)

        self.chk_zip = wx.CheckBox(
            panel,
            label="Includi contenuti negli archivi ZIP (opt-in, più lento)",
        )
        try:
            self.chk_zip.SetValue(load_include_zip_preference())
        except Exception:
            self.chk_zip.SetValue(False)
        self.chk_zip.Bind(wx.EVT_CHECKBOX, self.on_zip_checkbox)
        vbox.Add(self.chk_zip, 0, wx.ALL, 5)

        hbox_ocr_eng = wx.BoxSizer(wx.HORIZONTAL)
        lbl_ocr_eng = wx.StaticText(panel, label="Motore OCR:")
        hbox_ocr_eng.Add(lbl_ocr_eng, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.choice_ocr_engine = wx.Choice(
            panel,
            choices=[
                "Windows (predefinito, incluso)",
                "EasyOCR (opzionale, se installato nell'ambiente Python)",
                "Google Cloud Vision (chiave API personale)",
            ],
        )
        self.choice_ocr_engine.SetName("Motore OCR")
        try:
            eng = load_ocr_engine_preference()
        except Exception:
            eng = "windows"
        try:
            gkey = load_google_vision_api_key()
            if rtad_ocr is not None:
                rtad_ocr.set_google_api_key(gkey)
        except Exception:
            pass
        try:
            gemkey = load_gemini_api_key()
            if rtad_ocr is not None:
                rtad_ocr.set_gemini_api_key(gemkey)
        except Exception:
            pass
        self.choice_ocr_engine.SetSelection(ocr_choice_index_from_engine(eng))
        if rtad_ocr is not None:
            try:
                rtad_ocr.set_engine_preference(eng)
            except Exception:
                pass
        self.choice_ocr_engine.Bind(wx.EVT_CHOICE, self.on_ocr_engine_choice)
        hbox_ocr_eng.Add(self.choice_ocr_engine, 1, wx.EXPAND)
        btn_gkey = wx.Button(panel, label="Chiave Goog&le…")
        btn_gkey.SetName("Chiave API Google Vision")
        btn_gkey.Bind(wx.EVT_BUTTON, self.on_set_google_vision_key)
        hbox_ocr_eng.Add(btn_gkey, 0, wx.LEFT, 8)
        btn_gem = wx.Button(panel, label="C&hiave Gemini…")
        btn_gem.SetName("Chiave API Gemini")
        btn_gem.Bind(wx.EVT_BUTTON, self.on_set_gemini_api_key)
        hbox_ocr_eng.Add(btn_gem, 0, wx.LEFT, 8)
        btn_acoust = wx.Button(panel, label="Chiave AcoustID…")
        btn_acoust.SetName("Chiave AcoustID")
        btn_acoust.Bind(wx.EVT_BUTTON, self.on_set_acoustid_keys)
        hbox_ocr_eng.Add(btn_acoust, 0, wx.LEFT, 8)
        vbox.Add(hbox_ocr_eng, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 5)

        hbox_actions = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_search = wx.Button(panel, label="Avvia Ricerca")
        self.btn_search.Bind(wx.EVT_BUTTON, lambda e: self.start_search_thread())
        hbox_actions.Add(self.btn_search, 0, wx.ALL, 5)
        self.btn_gemini_chats = wx.Button(panel, label="Conversazioni Gemini (Alt+&B)…")
        self.btn_gemini_chats.SetName("Conversazioni Gemini")
        self.btn_gemini_chats.Bind(wx.EVT_BUTTON, self.on_gemini_conversations)
        hbox_actions.Add(self.btn_gemini_chats, 0, wx.ALL, 5)
        self.btn_gemini_new = wx.Button(panel, label="Nuova conversazione (&Q)…")
        self.btn_gemini_new.SetName("Nuova conversazione Gemini")
        self.btn_gemini_new.Bind(wx.EVT_BUTTON, lambda e: open_free_gemini_chat(self))
        hbox_actions.Add(self.btn_gemini_new, 0, wx.ALL, 5)

        self.btn_media_hub = wx.Button(panel, label="Analisi &audio/video…")
        self.btn_media_hub.SetToolTip(
            "Apre l'hub per URL o file (scheda, riassunto, trascrizione). "
            "Visibile con filtro Solo Audio e Video."
        )
        self.btn_media_hub.Bind(wx.EVT_BUTTON, self.on_media_hub_button)
        hbox_actions.Add(self.btn_media_hub, 0, wx.ALL, 5)
        self.btn_media_hub.Enable(False)

        self.btn_cancel = wx.Button(panel, label="A&nnulla Ricerca")
        self.btn_cancel.Bind(wx.EVT_BUTTON, self.on_cancel_search)
        self.btn_cancel.Disable()
        hbox_actions.Add(self.btn_cancel, 0, wx.ALL, 5)

        btn_info = wx.Button(panel, label="&Info Versione")
        btn_info.Bind(wx.EVT_BUTTON, self.on_show_info)
        hbox_actions.Add(btn_info, 0, wx.ALL, 5)

        btn_progress_now = wx.Button(panel, label="&Percentuale (Alt+P)")
        btn_progress_now.Bind(wx.EVT_BUTTON, lambda e: self.announce_progress())
        hbox_actions.Add(btn_progress_now, 0, wx.ALL, 5)

        btn_copy_status = wx.Button(panel, label="Copia Stato")
        btn_copy_status.Bind(wx.EVT_BUTTON, lambda e: self.copy_status_to_clipboard())
        hbox_actions.Add(btn_copy_status, 0, wx.ALL, 5)

        btn_screenshot = wx.Button(panel, label="Cattura Schermo (Alt+K)")
        btn_screenshot.Bind(wx.EVT_BUTTON, self.on_take_screenshot)
        hbox_actions.Add(btn_screenshot, 0, wx.ALL, 5)

        vbox.Add(hbox_actions, 0, wx.ALIGN_CENTER)

        lbl_status_progress = wx.StaticText(
            panel,
            label="&Stato avanzamento ricerca (S, oppure un clic sull'etichetta):",
        )
        lbl_status_progress.Bind(wx.EVT_LEFT_DOWN, self.focus_status_progress)
        vbox.Add(lbl_status_progress, 0, wx.ALL, 5)

        self.txt_status_progress = wx.TextCtrl(
            panel,
            value="Pronto per la ricerca. Premi Alt+P, Tab oppure S per lo stato.",
            style=wx.TE_READONLY,
        )
        self.txt_status_progress.SetName("Stato avanzamento ricerca")
        vbox.Add(self.txt_status_progress, 0, wx.EXPAND | wx.ALL, 5)

        self.gauge = wx.Gauge(panel, range=100)
        vbox.Add(self.gauge, 0, wx.EXPAND | wx.ALL, 5)

        lbl_filter_res = wx.StaticText(panel, label="Filtra i risultati nella lista (Ctrl+F):")
        vbox.Add(lbl_filter_res, 0, wx.ALL, 5)
        self.txt_filter = wx.TextCtrl(panel)
        self.txt_filter.Bind(wx.EVT_TEXT, self.on_filter_text)
        vbox.Add(self.txt_filter, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 5)

        lbl_results = wx.StaticText(
            panel,
            label="Risultati trovati (INVIO per riga esatta, SPAZIO/F4 anteprima audio, APPLICAZIONI opzioni):",
        )
        vbox.Add(lbl_results, 0, wx.ALL, 5)
        self.lst_results = wx.ListBox(panel, style=wx.LB_SINGLE)
        self.lst_results.Append("Nessuna ricerca avviata.")
        self.lst_results.SetSelection(0)
        self.lst_results.Bind(wx.EVT_CHAR_HOOK, self.on_list_char_hook)
        self.lst_results.Bind(wx.EVT_LISTBOX_DCLICK, self.on_open_file_event)
        self.lst_results.Bind(wx.EVT_CONTEXT_MENU, self.on_context_menu)
        vbox.Add(self.lst_results, 1, wx.EXPAND | wx.ALL, 5)

        hbox_bottom = wx.BoxSizer(wx.HORIZONTAL)
        btn_open = wx.Button(panel, label="Apri File (Alla Riga)")
        btn_open.Bind(wx.EVT_BUTTON, self.on_open_file_event)
        hbox_bottom.Add(btn_open, 0, wx.ALL, 5)

        btn_preview = wx.Button(panel, label="Anteprima Voce (F4)")
        btn_preview.Bind(wx.EVT_BUTTON, lambda e: self.speak_selected_preview())
        hbox_bottom.Add(btn_preview, 0, wx.ALL, 5)
        
        btn_export = wx.Button(panel, label="Esporta Risultati...")
        btn_export.Bind(wx.EVT_BUTTON, self.on_export_results)
        hbox_bottom.Add(btn_export, 0, wx.ALL, 5)
        
        btn_print = wx.Button(panel, label="Stampa Risultati...")
        btn_print.Bind(wx.EVT_BUTTON, self.on_print_results)
        hbox_bottom.Add(btn_print, 0, wx.ALL, 5)

        btn_github = wx.Button(panel, label="Pagina GitHub")
        btn_github.Bind(wx.EVT_BUTTON, lambda e: webbrowser.open(GITHUB_URL))
        hbox_bottom.Add(btn_github, 0, wx.ALL, 5)

        btn_close = wx.Button(panel, label="Chiudi")
        btn_close.Bind(wx.EVT_BUTTON, self.on_close)
        hbox_bottom.Add(btn_close, 0, wx.ALL, 5)

        vbox.Add(hbox_bottom, 0, wx.EXPAND)
        panel.SetSizer(vbox)
        self.Centre()
        self.Bind(wx.EVT_CHAR_HOOK, self.on_general_char_hook)
        self.Bind(wx.EVT_CLOSE, self.on_close)
        self._quitting = False

    def show_whats_new_dialog(self):
        dlg = WhatsNewFrame(self)
        dlg.Show()
        dlg.Raise()

    def show_practical_guide_dialog(self):
        dlg = PracticalGuideFrame(self)
        dlg.Show()
        dlg.Raise()

    def on_open_html_guide(self, event=None):
        """Aiuto → Guida completa HTML (indice, Vision/Gemini)."""
        if rtad_guida_html is None:
            wx.CallLater(
                200,
                lambda: rtad_speak("Guida HTML non disponibile in questa build."),
            )
            return
        try:
            path = os.path.join(CONFIG_DIR, "guida_ricerca_testuale.html")
            rtad_guida_html.write_guida_html(
                path,
                app_title=APP_TITLE,
                app_version=APP_VERSION,
                donation_url=DONATION_URL,
                github_url="https://github.com/barramaurizio/ricerca_testuale_accesso_digitale",
            )
            webbrowser.open("file:///" + path.replace("\\", "/"))
            wx.CallLater(
                200,
                lambda: rtad_speak(
                    "Guida completa aperta nel browser. "
                    "Con NVDA: NVDA Control F per cercare; altrimenti Control F."
                ),
            )
        except Exception:
            wx.CallLater(
                200, lambda: rtad_speak("Impossibile aprire la guida HTML.")
            )

    def show_shortcuts_dialog(self):
        dlg = ShortcutsFrame(self)
        dlg.Show()
        dlg.Raise()

    def on_send_feedback(self, event):
        try:
            sys_info = f"{platform.system()} {platform.release()} ({platform.version()})"
            subject = urllib.parse.quote(f"Feedback {APP_TITLE} Add-on v{APP_VERSION}")
            body = urllib.parse.quote(
                f"Ciao Maurizio,\n\nTi scrivo per segnalarti un suggerimento o un problema riscontrato "
                f"con l'Add-on NVDA...\n\n"
                f"[SE SEGNALI UN ERRORE, ALLEGA SE POSSIBILE IL LOG DI NVDA "
                f"(NVDA+F1 oppure Strumenti -> Visualizza log)]\n\n"
                f"----------------------------------------\n"
                f"Dati Tecnici per Assistenza (non eliminare):\n"
                f"Versione Add-on: {APP_VERSION}\n"
                f"Sistema Operativo: {sys_info}\n"
                f"----------------------------------------\n"
            )
            url = f"mailto:{EMAIL_DESTINATARIO}?subject={subject}&body={body}"
            webbrowser.open(url)
            rtad_speak("Apertura client di posta per la segnalazione...")
        except Exception:
            rtad_speak("Impossibile aprire il programma di posta.")

    def on_export_diagnostic(self, event):
        try:
            desktop = get_dynamic_desktop_path()
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            dest = os.path.join(desktop, f"Diagnostica_RTAD_Addon_{timestamp}.txt")
            sys_info = f"{platform.system()} {platform.release()} ({platform.version()})"
            content = (
                f"{APP_TITLE} - Scheda Diagnostica Add-on\n"
                f"Versione: {APP_VERSION}\n"
                f"Data: {datetime.datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n"
                f"Sistema: {sys_info}\n"
                f"Config locale: {CONFIG_DIR}\n"
                f"GitHub: {GITHUB_URL}\n\n"
                f"Nota: per errori NVDA allega anche il log completo "
                f"(NVDA+F1 o Strumenti -> Visualizza log).\n"
            )
            with open(dest, "w", encoding="utf-8") as f:
                f.write(content)
            rtad_speak("Scheda diagnostica esportata sul Desktop.")
            wx.MessageBox(
                f"File salvato:\n{dest}",
                "Esportazione riuscita",
                wx.OK | wx.ICON_INFORMATION,
            )
        except Exception:
            rtad_speak("Errore nell'esportazione della scheda diagnostica.")

    def on_print_guide(self, event):
        try:
            guide = (
                f"{APP_TITLE} v{APP_VERSION} - Guida comandi Add-on\n"
                "Autore: Maurizio Barra (Accesso Digitale)\n\n"
                "NVDA+Shift+Control+F : Apri ricerca\n"
                "NVDA+Shift+Control+S : Comandi\n"
                "NVDA+Shift+Control+D : Donazioni\n"
                "Ctrl+H : Cronologia testi\n"
                "Ctrl+Shift+H : Cronologia percorsi\n"
                "Ctrl+F : Filtra risultati\n"
                "Alt+P : Stato (due volte = copia)\n"
                "Alt+S / S : Campo stato avanzamento\n"
                "Ctrl+U : Verifica aggiornamenti\n"
                "Ctrl+E / Ctrl+P / Ctrl+D : Esporta / Stampa / Segnalibro\n"
                "F7 : Mute annunci RTAD (velocità/voce = NVDA)\n"
            )
            temp = os.path.join(CONFIG_DIR, "stampa_guida_addon.txt")
            with open(temp, "w", encoding="utf-8") as f:
                f.write(guide)
            notepad = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "System32", "notepad.exe")
            if not os.path.exists(notepad):
                notepad = "notepad.exe"
            subprocess.Popen([notepad, "/p", temp])
            rtad_speak("Guida inviata alla stampante predefinita.")
        except Exception:
            rtad_speak("Impossibile stampare la guida.")

    def on_check_updates(self, event=None, silent=False):
        """Verifica aggiornamenti Add-on dalla release v* (non app-v Standalone)."""
        def _check():
            try:
                if not silent:
                    wx.CallAfter(rtad_speak, "Verifica aggiornamenti in corso...")
                req = urllib.request.Request(
                    GITHUB_API_RELEASES,
                    headers={"User-Agent": "RTAD-Addon-Updater"},
                )
                with urllib.request.urlopen(req, timeout=12) as response:
                    releases = json.loads(response.read().decode("utf-8"))
                if not isinstance(releases, list):
                    if not silent:
                        wx.CallAfter(rtad_speak, "Nessuna informazione di versione online.")
                    return

                best = None
                best_ver = None
                for rel in releases:
                    if not isinstance(rel, dict):
                        continue
                    if rel.get("draft") or rel.get("prerelease"):
                        continue
                    tag = str(rel.get("tag_name", "")).strip()
                    # Solo tag Add-on vX.Y.Z (non app-v…)
                    if not tag.startswith("v") or tag.startswith("app-"):
                        continue
                    ver_s = tag[1:].strip()
                    try:
                        ver_t = tuple(int(x) for x in ver_s.split("."))
                    except Exception:
                        continue
                    if best_ver is not None and ver_t <= best_ver:
                        continue
                    addon_url = None
                    addon_name = None
                    for asset in rel.get("assets") or []:
                        if not isinstance(asset, dict):
                            continue
                        name = str(asset.get("name", ""))
                        if name.endswith(".nvda-addon"):
                            addon_url = asset.get("browser_download_url")
                            addon_name = name
                            break
                    best_ver = ver_t
                    best = {
                        "version": ver_s,
                        "html_url": rel.get("html_url") or GITHUB_URL,
                        "addon_url": addon_url,
                        "addon_name": addon_name,
                    }

                if not best:
                    if not silent:
                        wx.CallAfter(rtad_speak, "Nessuna release Add-on trovata online.")
                    return

                latest_tag = best["version"]
                html_url = best["html_url"]
                try:
                    v_online = [int(x) for x in latest_tag.split(".")]
                    v_local = [int(x) for x in APP_VERSION.split(".")]
                    is_newer = v_online > v_local
                except Exception:
                    is_newer = latest_tag != APP_VERSION

                if is_newer:
                    addon_url = best.get("addon_url")

                    def _prompt():
                        dlg = wx.MessageDialog(
                            self,
                            f"Nuova versione {latest_tag} disponibile!\n\n"
                            f"Apro la pagina di download?",
                            "Aggiornamento Add-on",
                            wx.YES_NO | wx.ICON_QUESTION,
                        )
                        if dlg.ShowModal() == wx.ID_YES:
                            webbrowser.open(addon_url or html_url)
                            rtad_speak("Apertura pagina download aggiornamento...")
                        dlg.Destroy()

                    wx.CallAfter(_prompt)
                else:
                    if not silent:
                        wx.CallAfter(rtad_speak, "Versione aggiornata.")
            except Exception:
                if not silent:
                    wx.CallAfter(rtad_speak, "Impossibile verificare la connessione.")

        threading.Thread(target=_check, daemon=True).start()

    def _init_menu_bar(self):
        menubar = wx.MenuBar()

        # Menu File
        file_menu = wx.Menu()
        item_export = file_menu.Append(wx.ID_ANY, "Esporta &Risultati...\tCtrl+E")
        item_print = file_menu.Append(wx.ID_ANY, "Stam&pa Risultati...\tCtrl+P")
        file_menu.AppendSeparator()
        item_exit = file_menu.Append(wx.ID_EXIT, "E&sci\tCtrl+Q")
        menubar.Append(file_menu, "&File")

        # Menu Segnalibri
        self.bookmarks_menu = wx.Menu()
        item_add_bm = self.bookmarks_menu.Append(wx.ID_ANY, "Aggiungi percorso attuale ai Segnalibri\tCtrl+D")
        item_manage_bm = self.bookmarks_menu.Append(wx.ID_ANY, "Gestisci Segnalibri...")
        self.bookmarks_menu.AppendSeparator()
        menubar.Append(self.bookmarks_menu, "Se&gnalibri")
        
        self.Bind(wx.EVT_MENU, self.on_add_bookmark, item_add_bm)
        self.Bind(wx.EVT_MENU, self.on_manage_bookmarks, item_manage_bm)
        self.update_bookmarks_menu()

        # Menu Cronologia
        self.history_menu = wx.Menu()
        item_hist_query = self.history_menu.Append(wx.ID_ANY, "Richiama &testo cercato...\tCtrl+H")
        item_hist_path = self.history_menu.Append(wx.ID_ANY, "Richiama &percorso...\tCtrl+Shift+H")
        self.history_menu.AppendSeparator()
        item_clear_queries = self.history_menu.Append(wx.ID_ANY, "S&vuota cronologia testi")
        item_clear_paths = self.history_menu.Append(wx.ID_ANY, "Svuota cronologia p&ercorsi")
        self.history_menu.AppendSeparator()
        menubar.Append(self.history_menu, "&Cronologia")

        self.Bind(wx.EVT_MENU, self.on_recall_query_history, item_hist_query)
        self.Bind(wx.EVT_MENU, self.on_recall_path_history, item_hist_path)
        self.Bind(wx.EVT_MENU, self.on_clear_query_history, item_clear_queries)
        self.Bind(wx.EVT_MENU, self.on_clear_path_history, item_clear_paths)
        self.update_history_menu()

        # Menu Profili
        self.profiles_menu = wx.Menu()
        item_save_profile = self.profiles_menu.Append(
            wx.ID_ANY, "Salva profilo &attuale...\tCtrl+Shift+P"
        )
        item_load_profile = self.profiles_menu.Append(
            wx.ID_ANY, "&Carica profilo...\tCtrl+Shift+L"
        )
        item_manage_profiles = self.profiles_menu.Append(
            wx.ID_ANY, "&Gestisci profili..."
        )
        self.profiles_menu.AppendSeparator()
        menubar.Append(self.profiles_menu, "P&rofili")

        self.Bind(wx.EVT_MENU, self.on_save_search_profile, item_save_profile)
        self.Bind(wx.EVT_MENU, self.on_load_search_profile_dialog, item_load_profile)
        self.Bind(wx.EVT_MENU, self.on_manage_search_profiles, item_manage_profiles)
        self.update_profiles_menu()

        # Menu Voce (Add-on: Mute RTAD; velocità/voce = NVDA)
        voice_menu = wx.Menu()
        item_toggle_speech = voice_menu.Append(
            wx.ID_ANY, "Attiva / Disattiva annunci RTAD (Mute)\tF7"
        )
        voice_menu.AppendSeparator()
        item_voice_help = voice_menu.Append(
            wx.ID_ANY, "Velocità e voce: usa le impostazioni &NVDA..."
        )
        menubar.Append(voice_menu, "&Voce")

        self.Bind(wx.EVT_MENU, self.on_toggle_rtad_speech, item_toggle_speech)
        self.Bind(wx.EVT_MENU, self.on_nvda_voice_help, item_voice_help)

        # Menu Strumenti
        tools_menu = wx.Menu()
        item_update = tools_menu.Append(wx.ID_ANY, "Verifica &Aggiornamenti...\tCtrl+U")
        item_paste_path = tools_menu.Append(
            wx.ID_ANY, "Incolla pe&rcorso dagli Appunti…\tCtrl+Alt+V"
        )
        self.Bind(wx.EVT_MENU, self.on_paste_path_from_clipboard, item_paste_path)
        item_compare = tools_menu.Append(wx.ID_ANY, "Confronta &file…")
        self.Bind(wx.EVT_MENU, lambda e: self.on_compare_files(), item_compare)
        tools_menu.AppendSeparator()
        item_gkey = tools_menu.Append(
            wx.ID_ANY, "Chiave API Goog&le Vision…"
        )
        self.Bind(wx.EVT_MENU, self.on_set_google_vision_key, item_gkey)
        item_gemkey = tools_menu.Append(
            wx.ID_ANY, "C&hiave API Gemini (descrizione avanzata)…"
        )
        self.Bind(wx.EVT_MENU, self.on_set_gemini_api_key, item_gemkey)
        item_acoust = tools_menu.Append(wx.ID_ANY, "Chiave AcoustID…")
        self.Bind(wx.EVT_MENU, self.on_set_acoustid_keys, item_acoust)
        item_gemini_new = tools_menu.Append(
            wx.ID_ANY, "Nuova conversazione Gemini (&Q)…"
        )
        self.Bind(wx.EVT_MENU, lambda e: open_free_gemini_chat(self), item_gemini_new)
        item_gemini_chats = tools_menu.Append(
            wx.ID_ANY, "Conversazioni Gemini (Alt+&B)…\tCtrl+Shift+G"
        )
        self.Bind(wx.EVT_MENU, self.on_gemini_conversations, item_gemini_chats)
        item_glossary = tools_menu.Append(
            wx.ID_ANY, "&Glossario trascrizioni…"
        )
        self.Bind(wx.EVT_MENU, self.on_transcript_glossary, item_glossary)
        item_clear_ocr = tools_menu.Append(
            wx.ID_ANY, "S&vuota cache OCR…"
        )
        self.Bind(wx.EVT_MENU, self.on_clear_ocr_cache, item_clear_ocr)
        tools_menu.AppendSeparator()
        item_desc_url = tools_menu.Append(
            wx.ID_ANY, "Descrivi immagine da &URL…\tCtrl+Shift+U"
        )
        self.Bind(wx.EVT_MENU, self.on_describe_from_url, item_desc_url)
        item_desc_clip = tools_menu.Append(
            wx.ID_ANY, "Descrivi &immagine dagli Appunti\tCtrl+Shift+I"
        )
        self.Bind(wx.EVT_MENU, self.on_describe_from_clipboard, item_desc_clip)
        item_desc_cap = tools_menu.Append(
            wx.ID_ANY, "Cattura schermo e &descrivi\tAlt+Shift+K"
        )
        self.Bind(wx.EVT_MENU, self.on_describe_from_screenshot, item_desc_cap)
        item_desc_pdf = tools_menu.Append(
            wx.ID_ANY, "Descrivi immagine da PD&F…"
        )
        self.Bind(wx.EVT_MENU, self.on_describe_pdf_dialog, item_desc_pdf)
        item_all_img = tools_menu.Append(
            wx.ID_ANY, "&Tutto sull'immagine…"
        )
        self.Bind(wx.EVT_MENU, self.on_image_all_dialog, item_all_img)
        item_ocr_img = tools_menu.Append(
            wx.ID_ANY, "Leggi testo nell'immagine (&OCR)…"
        )
        self.Bind(wx.EVT_MENU, self.on_image_ocr_dialog, item_ocr_img)
        item_batch_img = tools_menu.Append(
            wx.ID_ANY, "Analizza cartella i&mmagini…"
        )
        self.Bind(wx.EVT_MENU, self.on_batch_images_folder, item_batch_img)
        item_all_media = tools_menu.Append(
            wx.ID_ANY, "Tutto sull'audio/video (&J)…"
        )
        self.Bind(wx.EVT_MENU, self.on_media_all_dialog, item_all_media)
        item_player = tools_menu.Append(
            wx.ID_ANY, "&Riproduttore audio/video…"
        )
        self.Bind(wx.EVT_MENU, self.on_player_dialog, item_player)
        item_camera = tools_menu.Append(wx.ID_ANY, "F&otocamera…")
        self.Bind(wx.EVT_MENU, self.on_camera_dialog, item_camera)
        item_dictate = tools_menu.Append(wx.ID_ANY, "Dettatura vocale…")
        self.Bind(wx.EVT_MENU, self.on_dictate_dialog, item_dictate)
        item_record = tools_menu.Append(wx.ID_ANY, "Registratore audio…")
        self.Bind(wx.EVT_MENU, self.on_record_dialog, item_record)
        item_player_default = tools_menu.Append(
            wx.ID_ANY, "Imposta riproduttore predefinito in &Windows…"
        )
        self.Bind(
            wx.EVT_MENU, self.on_player_windows_default, item_player_default
        )
        item_pdf_default = tools_menu.Append(
            wx.ID_ANY, "Imposta RTAD predefinito per i PDF…"
        )
        self.Bind(wx.EVT_MENU, self.on_pdf_windows_default, item_pdf_default)
        item_text_edit = tools_menu.Append(wx.ID_ANY, "Editor di testo…\tCtrl+T")
        self.Bind(wx.EVT_MENU, self.on_text_editor, item_text_edit)
        item_doc_default = tools_menu.Append(
            wx.ID_ANY, "Imposta RTAD predefinito per i testi e i documenti…"
        )
        self.Bind(wx.EVT_MENU, self.on_text_windows_default, item_doc_default)
        item_clip = tools_menu.Append(
            wx.ID_ANY, "Taglia e unisci audio/&video…"
        )
        self.Bind(wx.EVT_MENU, self.on_clip_dialog, item_clip)
        item_image = tools_menu.Append(
            wx.ID_ANY, "Taglia e unisci &immagini…"
        )
        self.Bind(wx.EVT_MENU, self.on_image_dialog, item_image)
        item_convert = tools_menu.Append(
            wx.ID_ANY, "Co&nverti audio e video…"
        )
        self.Bind(wx.EVT_MENU, self.on_convert_dialog, item_convert)
        item_pdfdoc = tools_menu.Append(wx.ID_ANY, "PDF e &testo…")
        self.Bind(wx.EVT_MENU, self.on_pdfdoc_dialog, item_pdfdoc)
        item_pdfedit = tools_menu.Append(wx.ID_ANY, "Scrivi nel PDF (&X)…")
        self.Bind(wx.EVT_MENU, self.on_pdfedit_dialog, item_pdfedit)
        item_batch_media = tools_menu.Append(
            wx.ID_ANY, "Anali&zza cartella audio/video…"
        )
        self.Bind(wx.EVT_MENU, self.on_batch_media_folder, item_batch_media)
        item_tr_search = tools_menu.Append(
            wx.ID_ANY, "Trascrivi e c&erca…\tCtrl+Shift+T"
        )
        self.Bind(wx.EVT_MENU, self.on_transcribe_and_search, item_tr_search)
        item_media_url = tools_menu.Append(
            wx.ID_ANY, "Audio/video da &web (URL)…\tCtrl+Shift+M"
        )
        self.Bind(wx.EVT_MENU, self.on_media_from_url, item_media_url)
        item_ytdlp = tools_menu.Append(
            wx.ID_ANY, "Verifica / aggiorna &yt-dlp…"
        )
        self.Bind(wx.EVT_MENU, self.on_ytdlp_tools, item_ytdlp)
        tools_menu.AppendSeparator()
        self.item_notify_end = tools_menu.AppendCheckItem(
            wx.ID_ANY, "&Notifica a fine ricerca (Centro notifiche Windows)"
        )
        try:
            self.item_notify_end.Check(load_notify_search_end_preference())
        except Exception:
            self.item_notify_end.Check(True)
        self.Bind(wx.EVT_MENU, self.on_toggle_notify_search_end, self.item_notify_end)
        self.item_auto_save = tools_menu.AppendCheckItem(
            wx.ID_ANY, "&Salva automaticamente i risultati a fine ricerca"
        )
        try:
            self.item_auto_save.Check(load_auto_save_results_preference())
        except Exception:
            self.item_auto_save.Check(False)
        self.Bind(wx.EVT_MENU, self.on_toggle_auto_save_results, self.item_auto_save)
        item_auto_save_dir = tools_menu.Append(
            wx.ID_ANY, "Cartella salvataggio automatico risultati (Alt+&K)…"
        )
        self.Bind(wx.EVT_MENU, self.on_choose_auto_save_dir, item_auto_save_dir)
        self.item_escape_closes = tools_menu.AppendCheckItem(
            wx.ID_ANY, "Esc chiude l'a&pplicazione (altrimenti Alt+F4 / Ctrl+Q / Chiudi)"
        )
        try:
            self.item_escape_closes.Check(load_escape_closes_preference())
        except Exception:
            self.item_escape_closes.Check(False)
        menubar.Append(tools_menu, "Stru&menti")

        # Menu Aiuto
        help_menu = wx.Menu()
        item_whatsnew = help_menu.Append(wx.ID_ANY, "&Novità della Versione")
        item_practical = help_menu.Append(
            wx.ID_ANY, "Guida &pratica (per avvicinarsi al programma)"
        )
        item_html = help_menu.Append(
            wx.ID_ANY, "Guida completa (&HTML, cercabile)…"
        )
        item_web_guides = help_menu.Append(wx.ID_ANY, "&Apri le guide")
        item_guide = help_menu.Append(wx.ID_ANY, "&Guida ai Comandi\tF1")
        item_print_guide = help_menu.Append(wx.ID_ANY, "Stampa guida ai co&mandi")
        item_github = help_menu.Append(wx.ID_ANY, "Pagina &ufficiale GitHub")
        item_info = help_menu.Append(wx.ID_ANY, "&Info Versione\tAlt+I")
        help_menu.AppendSeparator()
        item_diag = help_menu.Append(wx.ID_ANY, "Esporta Info &Diagnostica sul Desktop")
        item_feedback = help_menu.Append(wx.ID_ANY, "Segnala un Problema / Invia &Feedback")
        menubar.Append(help_menu, "Aiuto")

        self.SetMenuBar(menubar)
        self.Bind(wx.EVT_MENU, self.on_export_results, item_export)
        self.Bind(wx.EVT_MENU, self.on_print_results, item_print)
        self.Bind(wx.EVT_MENU, self.on_close, item_exit)
        self.Bind(wx.EVT_MENU, self.on_check_updates, item_update)
        self.Bind(wx.EVT_MENU, self.on_toggle_escape_closes, self.item_escape_closes)
        self.Bind(wx.EVT_MENU, lambda e: self.show_whats_new_dialog(), item_whatsnew)
        self.Bind(wx.EVT_MENU, lambda e: self.show_practical_guide_dialog(), item_practical)
        self.Bind(wx.EVT_MENU, self.on_open_html_guide, item_html)
        self.Bind(wx.EVT_MENU, self.on_open_web_guides, item_web_guides)
        self.Bind(wx.EVT_MENU, lambda e: self.show_shortcuts_dialog(), item_guide)
        self.Bind(wx.EVT_MENU, self.on_print_guide, item_print_guide)
        self.Bind(wx.EVT_MENU, lambda e: webbrowser.open(GITHUB_URL), item_github)
        self.Bind(wx.EVT_MENU, self.on_show_info, item_info)
        self.Bind(wx.EVT_MENU, self.on_export_diagnostic, item_diag)
        self.Bind(wx.EVT_MENU, self.on_send_feedback, item_feedback)
        self._announce_shared_store()

    def _announce_shared_store(self):
        """Se due copie erano diverse, la stessa frase sta nello stato e in voce."""
        if getattr(self, "_shared_said", False) or rtad_chat is None:
            return
        self._shared_said = True
        try:
            load_search_profiles()
        except Exception:
            pass
        try:
            notes = rtad_chat.take_pending()
        except Exception:
            notes = []
        if not notes:
            return
        text = " ".join(notes)
        try:
            self.txt_status_progress.SetValue(text)
        except Exception:
            pass
        speak_accessible(text)

    def on_open_web_guides(self, event=None):
        """Menu Aiuto: la pagina sul web con i due link. Invio sulla voce, o un clic."""
        msg = "Apro le guide sul web. La pagina con i due link."
        try:
            self.txt_status_progress.SetValue(msg)
        except Exception:
            pass
        rtad_speak(msg)
        webbrowser.open(GUIDES_WEB_URL)

    def on_add_bookmark(self, event=None):
        path = self.txt_path.GetValue().strip()
        if not path:
            wx.CallLater(200, lambda: rtad_speak("Nessun percorso da salvare."))
            return
        bms = load_bookmarks()
        if path not in bms:
            bms.append(path)
            save_bookmarks(bms)
            self.update_bookmarks_menu()
            wx.CallLater(200, lambda: rtad_speak("Percorso salvato nei segnalibri."))
        else:
            wx.CallLater(200, lambda: rtad_speak("Percorso già presente nei segnalibri."))

    def on_manage_bookmarks(self, event=None):
        bms = load_bookmarks()
        if not bms:
            wx.CallLater(200, lambda: rtad_speak("Nessun segnalibro salvato."))
            return
        dlg = wx.SingleChoiceDialog(self, "Seleziona il segnalibro da ELIMINARE:", "Gestione Segnalibri", bms)
        if dlg.ShowModal() == wx.ID_OK:
            sel = dlg.GetStringSelection()
            if sel in bms:
                bms.remove(sel)
                save_bookmarks(bms)
                self.update_bookmarks_menu()
                wx.CallLater(200, lambda: rtad_speak("Segnalibro eliminato correttamente."))
        dlg.Destroy()

    def on_select_bookmark(self, path):
        self.txt_path.SetValue(path)
        save_last_path(path)
        wx.CallLater(200, lambda: rtad_speak(f"Segnalibro caricato: {path}"))

    def update_bookmarks_menu(self):
        for item_id in self.bookmark_items:
            self.bookmarks_menu.Remove(item_id)
        self.bookmark_items.clear()
        
        bms = load_bookmarks()
        for bm in bms:
            item = self.bookmarks_menu.Append(wx.ID_ANY, bm)
            self.bookmark_items.append(item.GetId())
            self.Bind(wx.EVT_MENU, lambda e, p=bm: self.on_select_bookmark(p), item)

    def on_recall_query_history(self, event=None):
        hist = load_query_history()
        if not hist:
            wx.CallLater(200, lambda: rtad_speak("Nessun testo nella cronologia."))
            return
        dlg = wx.SingleChoiceDialog(
            self,
            "Seleziona un testo già cercato da riprendere:",
            "Cronologia testi",
            hist,
        )
        if dlg.ShowModal() == wx.ID_OK:
            sel = dlg.GetStringSelection()
            if sel:
                self.on_apply_history_query(sel)
        dlg.Destroy()

    def on_recall_path_history(self, event=None):
        hist = load_path_history()
        if not hist:
            wx.CallLater(200, lambda: rtad_speak("Nessun percorso nella cronologia."))
            return
        dlg = wx.SingleChoiceDialog(
            self,
            "Seleziona un percorso già usato da riprendere:",
            "Cronologia percorsi",
            hist,
        )
        if dlg.ShowModal() == wx.ID_OK:
            sel = dlg.GetStringSelection()
            if sel:
                self.txt_path.SetValue(sel)
                save_last_path(sel)
                self.txt_path.SetFocus()
                self.txt_path.SetInsertionPointEnd()
                wx.CallLater(200, lambda: rtad_speak(f"Percorso ripreso: {sel}"))
        dlg.Destroy()

    def on_apply_history_query(self, query):
        self.txt_query.SetValue(query)
        self.txt_query.SetFocus()
        self.txt_query.SetInsertionPointEnd()
        wx.CallLater(200, lambda: rtad_speak(f"Testo ripreso: {query}"))

    def on_clear_query_history(self, event=None):
        if not load_query_history():
            wx.CallLater(200, lambda: rtad_speak("La cronologia testi è già vuota."))
            return
        clear_query_history()
        self.update_history_menu()
        wx.CallLater(200, lambda: rtad_speak("Cronologia testi svuotata."))

    def on_clear_path_history(self, event=None):
        if not load_path_history():
            wx.CallLater(200, lambda: rtad_speak("La cronologia percorsi è già vuota."))
            return
        clear_path_history()
        wx.CallLater(200, lambda: rtad_speak("Cronologia percorsi svuotata."))


    def update_profiles_menu(self):
        for item_id in self.profile_items:
            self.profiles_menu.Remove(item_id)
        self.profile_items.clear()
        for profile in load_search_profiles():
            label = profile["name"]
            if profile.get("query"):
                label = f"{label}  [con testo]"
            item = self.profiles_menu.Append(wx.ID_ANY, label)
            self.profile_items.append(item.GetId())
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=profile: self.apply_search_profile(p),
                item,
            )

    def _collect_current_profile_fields(self):
        path = self.txt_path.GetValue().strip()
        filter_mode = self.combo_filter.GetSelection()
        if filter_mode < 0:
            filter_mode = 0
        custom_ext = self.txt_custom_ext.GetValue().strip()
        if custom_ext and not custom_ext.startswith("."):
            custom_ext = "." + custom_ext
        return {
            "path": path,
            "filter_mode": filter_mode,
            "custom_ext": custom_ext if filter_mode == 4 else "",
            "include_feed_raw": bool(self.chk_feed_raw.GetValue()),
            "include_ocr": bool(self.chk_ocr.GetValue()),
            "include_visual": bool(
                getattr(self, "chk_visual", None) and self.chk_visual.GetValue()
            ),
            "include_zip": bool(self.chk_zip.GetValue()),
            "ocr_engine": ocr_engine_from_choice_index(
                self.choice_ocr_engine.GetSelection()
                if getattr(self, "choice_ocr_engine", None)
                else 0
            ),
            "query": self.txt_query.GetValue().strip(),
        }

    def on_set_google_vision_key(self, event=None):
        current = ""
        try:
            current = load_google_vision_api_key()
        except Exception:
            current = ""
        dlg = wx.TextEntryDialog(
            self,
            "Incolla qui la TUA chiave API di Google Cloud Vision.\n"
            "Vale solo per te, su questo PC. Gli altri utenti inseriscono la loro.\n"
            "Lascia vuoto e conferma per rimuovere la chiave salvata.\n\n"
            "Console Google Cloud → API e servizi → Credenziali → Chiave API\n"
            "(abilita anche «Cloud Vision API»).",
            "Chiave API Google Vision",
            current,
        )
        try:
            if dlg.ShowModal() != wx.ID_OK:
                return
            new_key = (dlg.GetValue() or "").strip()
        finally:
            dlg.Destroy()
        try:
            save_google_vision_api_key(new_key)
        except Exception as e:
            rtad_speak(f"Impossibile salvare la chiave: {e}", force=True)
            return
        if new_key:
            try:
                self.choice_ocr_engine.SetSelection(2)
                save_ocr_engine_preference("google")
                if rtad_ocr is not None:
                    rtad_ocr.set_engine_preference("google")
            except Exception:
                pass
            rtad_speak(
                "Chiave Google Vision salvata in locale. "
                "Motore OCR impostato su Google Cloud Vision.",
                force=True,
            )
        else:
            rtad_speak("Chiave Google Vision rimossa.", force=True)

    def on_set_gemini_api_key(self, event=None):
        current = ""
        try:
            current = load_gemini_api_key()
        except Exception:
            current = ""
        dlg = wx.TextEntryDialog(
            self,
            "Incolla qui la TUA chiave API Gemini (Google AI Studio).\n"
            "Serve per la descrizione avanzata delle immagini.\n"
            "Consigliata una chiave dedicata a RTAD (non quella di altri programmi).\n"
            "Vale solo per te, su questo PC. Gli altri utenti inseriscono la loro.\n"
            "Lascia vuoto e conferma per rimuovere la chiave salvata.\n\n"
            "Crea la chiave su: https://aistudio.google.com/apikey\n"
            "(L’abbonamento Gemini Plus/Pro dell’app chat NON serve per l’API.)",
            "Chiave API Gemini",
            current,
        )
        try:
            if dlg.ShowModal() != wx.ID_OK:
                return
            new_key = (dlg.GetValue() or "").strip()
        finally:
            dlg.Destroy()
        try:
            save_gemini_api_key(new_key)
        except Exception as e:
            rtad_speak(f"Impossibile salvare la chiave Gemini: {e}", force=True)
            return
        if new_key:
            rtad_speak(
                "Chiave Gemini salvata in locale. "
                "Ora «Descrivi immagine» userà la descrizione avanzata.",
                force=True,
            )
        else:
            rtad_speak("Chiave Gemini rimossa.", force=True)

    def on_set_acoustid_keys(self, event=None):
        try:
            import rtad_acoustid
        except Exception:
            rtad_speak("Modulo AcoustID non disponibile.", force=True)
            return
        phrase = rtad_acoustid.edit_keys(self)
        if phrase:
            rtad_speak(phrase, force=True)

    def on_transcript_glossary(self, event=None, parent=None):
        """Strumenti → Glossario trascrizioni (correzioni post-Gemini)."""
        if rtad_media is None:
            phrase = "Modulo media non disponibile."
            rtad_speak(phrase)
            return phrase
        dlg = TranscriptGlossaryDialog(parent or self)
        try:
            if dlg.ShowModal() != wx.ID_OK:
                phrase = "Glossario non modificato."
                rtad_speak(phrase)
                return phrase
            enabled, rules = dlg.result()
        finally:
            dlg.Destroy()
        try:
            save_transcript_glossary(enabled, rules)
        except Exception as e:
            phrase = f"Impossibile salvare il glossario: {e}"
            rtad_speak(phrase, force=True)
            return phrase
        n = len(rules or [])
        if enabled and n:
            phrase = (
                f"Glossario attivo: {n} regole. "
                "Si applicherà alle prossime analisi audio/video."
            )
        elif enabled:
            phrase = "Glossario attivo ma senza regole. Aggiungine almeno una."
        else:
            phrase = "Glossario disattivato."
        rtad_speak(phrase)
        return phrase

    def on_ocr_engine_choice(self, event=None):
        eng = ocr_engine_from_choice_index(self.choice_ocr_engine.GetSelection())
        try:
            save_ocr_engine_preference(eng)
        except Exception:
            pass
        if eng == "google" and not load_google_vision_api_key():
            rtad_speak(
                "Per Google Vision serve la tua chiave API. "
                "Apro la finestra per inserirla.",
                force=True,
            )
            self.on_set_google_vision_key()
            if not load_google_vision_api_key():
                try:
                    self.choice_ocr_engine.SetSelection(0)
                    save_ocr_engine_preference("windows")
                except Exception:
                    pass
                return
        if rtad_ocr is None:
            rtad_speak("Modulo OCR non disponibile.", force=True)
            return
        try:
            rtad_ocr.set_engine_preference(eng)
            msg = rtad_ocr.engine_status_message()
        except Exception as e:
            msg = f"Impossibile impostare il motore OCR: {e}"
        rtad_speak(msg, force=True)

    def on_ocr_checkbox(self, event=None):
        enabled = bool(self.chk_ocr.GetValue())
        try:
            save_include_ocr_preference(enabled)
        except Exception:
            pass
        if enabled:
            if rtad_ocr is None:
                rtad_speak("Modulo OCR non disponibile in questa build.", force=True)
                try:
                    self.chk_ocr.SetValue(False)
                    save_include_ocr_preference(False)
                except Exception:
                    pass
                return
            try:
                eng = ocr_engine_from_choice_index(
                    self.choice_ocr_engine.GetSelection()
                )
                if eng == "google":
                    save_google_vision_api_key(load_google_vision_api_key())
                rtad_ocr.set_engine_preference(eng)
                save_ocr_engine_preference(eng)
            except Exception:
                pass
            ok = False
            try:
                ok = bool(rtad_ocr.engine_available(force_recheck=True))
            except Exception:
                ok = False
            if not ok:
                rtad_speak(rtad_ocr.engine_status_message(), force=True)
            else:
                try:
                    status = rtad_ocr.engine_status_message()
                except Exception:
                    status = ""
                rtad_speak(
                    "OCR attivato: cercherà il testo dentro immagini e PDF scansionati. "
                    "Può richiedere più tempo. "
                    + (status or ""),
                    force=True,
                )
        else:
            rtad_speak("OCR disattivato: solo nomi file e documenti con testo.", force=True)

    def on_visual_checkbox(self, event=None):
        enabled = bool(self.chk_visual.GetValue())
        try:
            save_include_visual_preference(enabled)
        except Exception:
            pass
        if enabled:
            if rtad_ocr is None:
                rtad_speak("Modulo immagini non disponibile in questa build.", force=True)
                try:
                    self.chk_visual.SetValue(False)
                    save_include_visual_preference(False)
                except Exception:
                    pass
                return
            has_key = False
            try:
                has_key = bool(load_google_vision_api_key())
            except Exception:
                has_key = False
            if not has_key:
                rtad_speak(
                    "Per il contenuto visivo serve la chiave API Google Vision. "
                    "Apro la finestra per inserirla.",
                    force=True,
                )
                self.on_set_google_vision_key()
                try:
                    has_key = bool(load_google_vision_api_key())
                except Exception:
                    has_key = False
                if not has_key:
                    try:
                        self.chk_visual.SetValue(False)
                        save_include_visual_preference(False)
                    except Exception:
                        pass
                    rtad_speak(
                        "Contenuto visivo non attivato: manca la chiave Google.",
                        force=True,
                    )
                    return
            if rtad_ocr is not None:
                try:
                    rtad_ocr.set_google_api_key(load_google_vision_api_key())
                except Exception:
                    pass
            status = ""
            try:
                status = rtad_ocr.vision_status_message()
            except Exception:
                status = ""
            rtad_speak(
                "Contenuto visivo attivato: la ricerca userà anche etichette e scene "
                "nelle immagini (più lento, con cache). "
                + (status or ""),
                force=True,
            )
        else:
            rtad_speak("Contenuto visivo disattivato.", force=True)

    def on_zip_checkbox(self, event=None):
        enabled = bool(self.chk_zip.GetValue())
        try:
            save_include_zip_preference(enabled)
        except Exception:
            pass
        if enabled:
            if rtad_zip is None:
                rtad_speak(
                    "Modulo ZIP non disponibile in questa build.",
                    force=True,
                )
                try:
                    self.chk_zip.SetValue(False)
                    save_include_zip_preference(False)
                except Exception:
                    pass
                return
            rtad_speak(
                "Ricerca dentro gli archivi ZIP attivata.",
                force=True,
            )
        else:
            rtad_speak("Ricerca dentro ZIP disattivata.", force=True)

    def on_toggle_escape_closes(self, event=None):
        enabled = False
        try:
            enabled = bool(self.item_escape_closes.IsChecked())
        except Exception:
            enabled = not load_escape_closes_preference()
        try:
            save_escape_closes_preference(enabled)
        except Exception:
            pass
        if enabled:
            rtad_speak(
                "Esc chiude l'applicazione. Durante la ricerca Esc annulla comunque.",
                force=True,
            )
        else:
            rtad_speak(
                "Esc non chiude più l'applicazione: usa Alt+F4, Ctrl+Q o Chiudi. "
                "Durante la ricerca Esc annulla solo la scansione.",
                force=True,
            )

    def on_toggle_notify_search_end(self, event=None):
        enabled = False
        try:
            enabled = bool(self.item_notify_end.IsChecked())
        except Exception:
            enabled = not load_notify_search_end_preference()
        try:
            save_notify_search_end_preference(enabled)
        except Exception:
            pass
        if enabled:
            rtad_speak(
                "Notifica di sistema a fine ricerca attivata. "
                "Resta nel Centro notifiche Windows finché non la apri.",
                force=True,
            )
        else:
            rtad_speak(
                "Notifica di sistema a fine ricerca disattivata. Restano bip e annuncio vocale.",
                force=True,
            )

    def on_toggle_auto_save_results(self, event=None):
        enabled = False
        try:
            enabled = bool(self.item_auto_save.IsChecked())
        except Exception:
            enabled = not load_auto_save_results_preference()
        dest_note = ""
        if enabled and not load_last_export_dir():
            chosen = self._prompt_auto_save_dir()
            dest_note = f" Cartella: {chosen}." if chosen else ""
        try:
            save_auto_save_results_preference(enabled)
        except Exception:
            pass
        if enabled:
            rtad_speak(
                "Salvataggio automatico dei risultati a fine ricerca attivato."
                + dest_note
                + " Per cambiare cartella: Strumenti, Cartella salvataggio automatico risultati.",
                force=True,
            )
        else:
            rtad_speak(
                "Salvataggio automatico dei risultati disattivato.",
                force=True,
            )

    def _prompt_auto_save_dir(self):
        """Chiede/aggiorna la cartella di auto-salvataggio. Ritorna il path o ''."""
        start = load_last_export_dir() or get_dynamic_desktop_path()
        dlg = wx.DirDialog(
            self,
            "Cartella per il salvataggio automatico dei risultati",
            defaultPath=start,
            style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
        )
        try:
            if dlg.ShowModal() == wx.ID_OK:
                save_last_export_dir(dlg.GetPath())
        finally:
            dlg.Destroy()
        if not load_last_export_dir():
            save_last_export_dir(start)
        return load_last_export_dir() or start

    def on_choose_auto_save_dir(self, event=None):
        chosen = self._prompt_auto_save_dir()
        if chosen:
            rtad_speak(
                f"Cartella salvataggio automatico: {chosen}.",
                force=True,
            )

    def on_clear_ocr_cache(self, event=None):
        if rtad_ocr is None:
            rtad_speak("Modulo OCR non disponibile.")
            return
        try:
            count = int(rtad_ocr.get_ocr_cache_count() or 0)
        except Exception:
            count = 0
        cache_dir = ""
        try:
            cache_dir = rtad_ocr.get_ocr_cache_dir() or OCR_CACHE_DIR
        except Exception:
            cache_dir = OCR_CACHE_DIR
        if count <= 0:
            wx.MessageBox(
                f"La cache OCR è già vuota.\n\nCartella:\n{cache_dir}",
                "Svuota cache OCR",
                wx.OK | wx.ICON_INFORMATION,
            )
            rtad_speak("Cache OCR già vuota.")
            return
        ask = wx.MessageDialog(
            self,
            f"Eliminare {count} file dalla cache OCR?\n\n"
            f"Cartella:\n{cache_dir}\n\n"
            "Utile dopo un aggiornamento o se un’immagine non viene "
            "rilettà correttamente. La prossima ricerca rifarà l’OCR.",
            "Svuota cache OCR",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        )
        if ask.ShowModal() != wx.ID_YES:
            ask.Destroy()
            rtad_speak("Operazione annullata.")
            return
        ask.Destroy()
        try:
            removed = int(rtad_ocr.clear_ocr_cache() or 0)
        except Exception as e:
            wx.MessageBox(
                f"Impossibile svuotare la cache OCR.\n{e}",
                "Errore",
                wx.OK | wx.ICON_ERROR,
            )
            return
        msg = f"Cache OCR svuotata: rimossi {removed} file."
        rtad_speak(msg, force=True)
        wx.MessageBox(msg, "Svuota cache OCR", wx.OK | wx.ICON_INFORMATION)

    def _notify_search_end(self, matches, stopped=False):
        """Notifica Windows a fine ricerca (toast breve; non ruba il lettore documento)."""
        try:
            if not load_notify_search_end_preference():
                return
        except Exception:
            return
        if stopped:
            body = f"Ricerca interrotta. Conservati {matches} risultati."
        elif matches > 0:
            body = f"Ricerca completata: {matches} risultati."
        else:
            body = "Ricerca completata: nessun risultato."

        reader_active = False
        try:
            for w in wx.GetTopLevelWindows():
                if isinstance(w, DocumentStructureFrame) and w.IsShown():
                    reader_active = True
                    break
        except Exception:
            reader_active = False
        if reader_active:
            try:
                rtad_speak(body)
            except Exception:
                pass
            return

        try:
            self.RequestUserAttention(wx.USER_ATTENTION_INFO)
        except Exception:
            pass

        def _refocus():
            try:
                for w in wx.GetTopLevelWindows():
                    if isinstance(w, DocumentStructureFrame) and w.IsShown():
                        return
                self.Raise()
                if self.lst_results.GetCount() > 0:
                    if self.lst_results.GetSelection() == wx.NOT_FOUND:
                        self.lst_results.SetSelection(0)
                    self.lst_results.SetFocus()
            except Exception:
                pass

        wx.CallLater(350, _refocus)
        wx.CallLater(1200, _refocus)

        def _fallback_wx():
            try:
                import wx.adv
                n = wx.adv.NotificationMessage(APP_TITLE, body, parent=self)
                try:
                    n.SetFlags(wx.ICON_INFORMATION)
                except Exception:
                    pass
                n.Show(timeout=5)
            except Exception:
                pass

        def _worker():
            ok = False
            try:
                ok = show_persistent_windows_notification(APP_TITLE, body)
            except Exception:
                ok = False
            if not ok:
                wx.CallAfter(_fallback_wx)

        threading.Thread(target=_worker, daemon=True).start()

    def on_save_search_profile(self, event=None):
        fields = self._collect_current_profile_fields()
        if not fields["path"] and fields["filter_mode"] == 0 and not fields["query"]:
            _announce(
                "Imposta almeno un percorso o un testo di ricerca prima di salvare un profilo."
            )
            return
        dlg = wx.TextEntryDialog(
            self,
            "Nome del profilo (es. Documenti Desktop, Feed Thunderbird):",
            "Salva profilo di ricerca",
            "",
        )
        if dlg.ShowModal() != wx.ID_OK:
            dlg.Destroy()
            return
        name = dlg.GetValue().strip()
        dlg.Destroy()
        if not name:
            _announce("Nome profilo non valido.")
            return

        include_query = False
        auto_start = False
        if fields["query"]:
            ask = wx.MessageDialog(
                self,
                f"Includere anche il testo di ricerca attuale?\n«{fields['query']}»",
                "Testo nel profilo",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            )
            include_query = ask.ShowModal() == wx.ID_YES
            ask.Destroy()
            if include_query:
                ask2 = wx.MessageDialog(
                    self,
                    "All'apertura di questo profilo, avviare subito la ricerca?",
                    "Avvio automatico",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                )
                auto_start = ask2.ShowModal() == wx.ID_YES
                ask2.Destroy()

        profile = {
            "name": name,
            "path": fields["path"],
            "filter_mode": fields["filter_mode"],
            "custom_ext": fields["custom_ext"],
            "query": fields["query"] if include_query else "",
            "include_feed_raw": fields["include_feed_raw"],
            "include_ocr": fields["include_ocr"],
            "include_visual": fields.get("include_visual", False),
            "include_zip": fields.get("include_zip", False),
            "ocr_engine": fields.get("ocr_engine", "windows"),
            "auto_start": bool(auto_start and include_query),
        }
        replaced = upsert_search_profile(profile)
        self.update_profiles_menu()
        if replaced:
            _announce(f"Profilo aggiornato: {name}.")
        else:
            _announce(f"Profilo salvato: {name}.")

    def on_load_search_profile_dialog(self, event=None):
        profiles = load_search_profiles()
        if not profiles:
            _announce("Nessun profilo di ricerca salvato.")
            return
        names = []
        for p in profiles:
            extra = []
            extra.append(filter_mode_label(p["filter_mode"]))
            if p.get("query"):
                extra.append("con testo")
            if p.get("auto_start"):
                extra.append("avvio automatico")
            names.append(f"{p['name']} — {', '.join(extra)}")
        dlg = wx.SingleChoiceDialog(
            self,
            "Seleziona il profilo da caricare:",
            "Carica profilo di ricerca",
            names,
        )
        if dlg.ShowModal() == wx.ID_OK:
            idx = dlg.GetSelection()
            if 0 <= idx < len(profiles):
                self.apply_search_profile(profiles[idx])
        dlg.Destroy()

    def apply_search_profile(self, profile, announce=True):
        path = profile.get("path", "") or ""
        self.txt_path.SetValue(path)
        if path:
            try:
                save_last_path(path)
            except Exception:
                pass
        mode = int(profile.get("filter_mode", 0) or 0)
        if mode < 0 or mode > 4:
            mode = 0
        self._suppress_media_hub = True
        try:
            self.combo_filter.SetSelection(mode)
        finally:
            self._suppress_media_hub = False
        self._update_media_hub_button()
        custom = profile.get("custom_ext", "") or ""
        self.txt_custom_ext.SetValue(custom)
        self.txt_custom_ext.Enable(mode == 4)
        self.chk_feed_raw.SetValue(bool(profile.get("include_feed_raw", False)))
        ocr_on = bool(profile.get("include_ocr", False))
        self.chk_ocr.SetValue(ocr_on)
        try:
            save_include_ocr_preference(ocr_on)
        except Exception:
            pass
        vis_on = bool(profile.get("include_visual", False))
        try:
            if getattr(self, "chk_visual", None):
                self.chk_visual.SetValue(vis_on)
            save_include_visual_preference(vis_on)
        except Exception:
            pass
        zip_on = bool(profile.get("include_zip", False))
        try:
            self.chk_zip.SetValue(zip_on)
            save_include_zip_preference(zip_on)
        except Exception:
            pass
        eng = str(profile.get("ocr_engine", "windows") or "windows").strip().lower()
        if eng in ("google-vision", "google_vision", "vision", "gcv"):
            eng = "google"
        if eng not in ("windows", "easyocr", "google"):
            eng = "windows"
        try:
            self.choice_ocr_engine.SetSelection(ocr_choice_index_from_engine(eng))
            save_ocr_engine_preference(eng)
        except Exception:
            pass
        query = profile.get("query", "") or ""
        if query:
            self.txt_query.SetValue(query)
        if announce:
            bits = [f"Profilo caricato: {profile.get('name', '')}"]
            bits.append(filter_mode_label(mode))
            if path:
                bits.append(f"percorso {path}")
            if query:
                bits.append(f"testo {query}")
            if ocr_on:
                bits.append("OCR attivo")
            if zip_on:
                bits.append("ZIP attivo")
            _announce(". ".join(bits) + ".")
        if profile.get("auto_start") and query:
            wx.CallLater(350, self.start_search_thread)

    def on_manage_search_profiles(self, event=None):
        profiles = load_search_profiles()
        if not profiles:
            _announce("Nessun profilo di ricerca salvato.")
            return
        names = [p["name"] for p in profiles]
        dlg = wx.SingleChoiceDialog(
            self,
            "Seleziona un profilo, poi scegli Rinomina o Elimina:",
            "Gestisci profili",
            names,
        )
        if dlg.ShowModal() != wx.ID_OK:
            dlg.Destroy()
            return
        sel_name = dlg.GetStringSelection()
        dlg.Destroy()
        if not sel_name:
            return
        action = wx.SingleChoiceDialog(
            self,
            f"Azione per «{sel_name}»:",
            "Gestisci profilo",
            ["Rinomina", "Elimina"],
        )
        if action.ShowModal() != wx.ID_OK:
            action.Destroy()
            return
        choice = action.GetStringSelection()
        action.Destroy()
        if choice == "Elimina":
            confirm = wx.MessageDialog(
                self,
                f"Eliminare il profilo «{sel_name}»?",
                "Conferma eliminazione",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
            )
            if confirm.ShowModal() == wx.ID_YES:
                if delete_search_profile(sel_name):
                    self.update_profiles_menu()
                    _announce(f"Profilo eliminato: {sel_name}.")
                else:
                    _announce("Impossibile eliminare il profilo.")
            confirm.Destroy()
        elif choice == "Rinomina":
            rename_dlg = wx.TextEntryDialog(
                self,
                "Nuovo nome del profilo:",
                "Rinomina profilo",
                sel_name,
            )
            if rename_dlg.ShowModal() == wx.ID_OK:
                new_name = rename_dlg.GetValue().strip()
                if not new_name:
                    _announce("Nome non valido.")
                elif rename_search_profile(sel_name, new_name):
                    self.update_profiles_menu()
                    _announce(f"Profilo rinominato in {new_name}.")
                else:
                    _announce(
                        "Impossibile rinominare: nome già in uso o non trovato."
                    )
            rename_dlg.Destroy()


    def update_history_menu(self):
        for item_id in self.history_query_items:
            try:
                self.history_menu.Remove(item_id)
            except Exception:
                pass
        self.history_query_items.clear()
        for query in load_query_history()[:10]:
            label = query if len(query) <= 60 else query[:57] + "..."
            item = self.history_menu.Append(wx.ID_ANY, label)
            self.history_query_items.append(item.GetId())
            self.Bind(wx.EVT_MENU, lambda e, q=query: self.on_apply_history_query(q), item)

    def on_cancel_search(self, event):
        if not self.btn_search.IsEnabled():
            self._stop_search = True
            self.btn_cancel.Disable()
            rtad_speak("Ricerca interrotta dall'utente. Salvataggio risultati parziali in corso...")

    def on_toggle_rtad_speech(self, evt=None):
        global _rtad_speech_active
        _rtad_speech_active = not _rtad_speech_active
        try:
            save_rtad_speech_settings()
        except Exception:
            pass
        if _rtad_speech_active:
            rtad_speak("Annunci RTAD attivati.", force=True)
        else:
            rtad_speak("Annunci RTAD disattivati.", force=True)

    def on_nvda_voice_help(self, evt=None):
        msg = (
            "Nell'Add-on la velocità e la voce sono quelle di NVDA. "
            "Apri le impostazioni NVDA, NVDA+N, Preferenze, Impostazioni, Voce, "
            "per regolare voce, velocità e tono. "
            "Il menu Voce di RTAD controlla solo il Mute, F7, degli annunci dell'Add-on. "
            "Invio sul pulsante OK, o un clic, chiude questo avviso. "
            "Nella Standalone, menu Voce, Scegli voce: ci sono le voci di Windows (OneCore) "
            "e quelle SAPI. Invio sul pulsante OK, o un clic, imposta la voce. "
            "Nella Standalone, menu Voce, Solo la voce di questo programma: "
            "Invio sulla voce, o un clic. Dentro RTAD quella voce dice anche dove sei. "
            "Con Alt dice Menu File, Menu Strumenti, Menu Aiuto. "
            "Pronuncia i tasti di spostamento è spento: Invio sulla voce, o un clic, lo accende. Pronuncia le lettere mentre scrivi è spento: Invio sulla voce, o un clic, lo accende. I simboli si dicono lo stesso. "
            "Nell'Add-on, Salva e Sfoglia restano le finestre di Windows. Su Solo Audio e Video, il campo per incollare l'URL aspetta 4 secondi. Freccia su o freccia giù, prima, sceglie un altro tipo e il campo non si apre. Invio sul filtro già su Audio e Video lo apre subito. Se la finestra di ricerca resta aperta e ferma per alcuni minuti, al ritorno con Alt+Tab il focus torna su un campo. "
            "L'Add-on resta sulla voce di NVDA."
        )
        rtad_speak(msg, force=True)
        wx.MessageBox(msg, "Voce e NVDA", wx.OK | wx.ICON_INFORMATION)

    def on_show_info(self, event):
        msg = f"{APP_TITLE}\nVersione: {APP_VERSION}\nAutore: Maurizio Barra\nLicenza: GPL v2"
        rtad_speak(f"Versione installata {APP_VERSION}. Autore Maurizio Barra.")
        wx.MessageBox(msg, "Informazioni Versione", wx.OK | wx.ICON_INFORMATION)

    def _update_media_hub_button(self):
        """Abilita «Analisi audio/video…» solo col filtro media."""
        btn = getattr(self, "btn_media_hub", None)
        if btn is None:
            return
        try:
            btn.Enable(self.combo_filter.GetSelection() == 2)
        except Exception:
            pass

    def on_media_hub_button(self, event=None):
        """Pulsante principale → hub; se il percorso è un URL http, lo riusa."""
        path_val = (self.txt_path.GetValue() or "").strip()
        url = ""
        low = path_val.lower()
        if low.startswith("http://") or low.startswith("https://"):
            url = path_val
        self.open_media_hub_dialog(
            initial_url=url, clear_source=True
        )

    def _cancel_media_hub_delay(self):
        timer = getattr(self, "_media_hub_delay", None)
        if timer is None:
            return
        try:
            timer.Stop()
        except Exception:
            pass
        self._media_hub_delay = None

    def _schedule_media_hub_from_filter(self):
        """Su Audio e Video aspetta 4 secondi: le frecce possono cambiare tipo."""
        self._cancel_media_hub_delay()
        if getattr(self, "_suppress_media_hub", False) or getattr(self, "_media_hub_open", False):
            return
        try:
            if self.combo_filter.GetSelection() != 2:
                return
        except Exception:
            return
        msg = (
            "Solo Audio e Video. Il campo per incollare l'URL si apre fra 4 secondi. "
            "Freccia su o freccia giù sceglie un altro tipo, prima. Invio lo apre subito."
        )
        try:
            self.txt_status_progress.SetValue(msg)
        except Exception:
            pass
        speak_accessible(msg, force=True)
        self._media_hub_delay = wx.CallLater(4000, self._open_media_hub_after_delay)

    def _open_media_hub_after_delay(self):
        self._media_hub_delay = None
        if getattr(self, "_suppress_media_hub", False) or getattr(self, "_media_hub_open", False):
            return
        try:
            if self.combo_filter.GetSelection() != 2:
                return
        except Exception:
            return
        self.open_media_hub_dialog()

    def on_filter_changed(self, event):
        sel = self.combo_filter.GetSelection()
        self.txt_custom_ext.Enable(sel == 4)
        if sel != 4:
            self.txt_custom_ext.SetValue("")
        self._update_media_hub_button()
        # Index 2 = Solo Audio e Video. Il campo aspetta 4 secondi.
        if sel == 2 and not getattr(self, "_suppress_media_hub", False):
            self._schedule_media_hub_from_filter()
        else:
            pending = getattr(self, "_media_hub_delay", None) is not None
            self._cancel_media_hub_delay()
            if pending:
                label = ""
                try:
                    label = self.combo_filter.GetStringSelection()
                except Exception:
                    label = ""
                if label:
                    speak_accessible(f"{label}.", force=True)
        if event is not None:
            event.Skip()

    def on_filter_key_down(self, event):
        """Invio/Spazio sul filtro già «Audio e Video» → riapre l'hub."""
        key = event.GetKeyCode()
        if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER, wx.WXK_SPACE):
            if (
                self.combo_filter.GetSelection() == 2
                and not getattr(self, "_suppress_media_hub", False)
                and not getattr(self, "_media_hub_open", False)
            ):
                self._cancel_media_hub_delay()
                wx.CallAfter(self.open_media_hub_dialog)
                return
        event.Skip()

    def on_search_all_pc(self, event):
        drives = get_real_ready_drives()
        drives_str = ";".join(drives)
        self.txt_path.SetValue(drives_str)
        save_last_path(drives_str)
        rtad_speak(f"Tutto il PC impostato: {len(drives)} unità attive. Premi Invio per avviare.")
        self.btn_search.SetFocus()

    def on_detect_thunderbird_feeds(self, event):
        dirs = find_thunderbird_feeds_dirs()
        if not dirs:
            rtad_speak(
                "Nessuna cartella Feed Thunderbird trovata. "
                "Verifica che Thunderbird sia installato e che esistano i Feed RSS nel profilo."
            )
            return
        joined = ";".join(dirs)
        self.txt_path.SetValue(joined)
        save_last_path(joined)
        n = len(dirs)
        rtad_speak(
            f"Trovate {n} cartelle Feed Thunderbird. Percorso aggiornato. "
            "Inserisci la parola da cercare e premi Avvia Ricerca."
        )
        self.txt_query.SetFocus()

    def _remember_search_focus(self):
        try:
            focus = wx.Window.FindFocus()
            if focus is not None and focus.GetTopLevelParent() is self:
                if not isinstance(focus, (wx.Frame, wx.Panel)):
                    self._last_focus_ctrl = focus
        except Exception:
            pass

    def _search_frame_is_foreground(self):
        """Vero solo se davanti c'è questa finestra, non Sfoglia o Salva."""
        try:
            hwnd = int(self.GetHandle() or 0)
            if not hwnd:
                return False
            front = int(ctypes.windll.user32.GetForegroundWindow() or 0)
            return front == hwnd
        except Exception:
            return False

    def _cancel_search_wake(self):
        self._search_wake_token = getattr(self, "_search_wake_token", 0) + 1
        timers = getattr(self, "_search_wake_timers", None) or []
        self._search_wake_timers = []
        for timer in timers:
            try:
                timer.Stop()
            except Exception:
                pass
        kick = getattr(self, "_search_focus_kick", None)
        self._search_focus_kick = None
        if kick is not None:
            try:
                kick.Stop()
            except Exception:
                pass
        icon_check = getattr(self, "_search_icon_check", None)
        self._search_icon_check = None
        if icon_check is not None:
            try:
                icon_check.Stop()
            except Exception:
                pass

    def _arm_search_wake(self, delays, force=False, restore=False):
        self._cancel_search_wake()
        token = self._search_wake_token
        timers = []
        for delay in delays:
            try:
                timers.append(
                    wx.CallLater(delay, self._wake_search_frame, restore, force, token)
                )
            except Exception:
                pass
        self._search_wake_timers = timers

    def _search_window_is_iconic(self):
        try:
            if self.IsIconized():
                return True
        except Exception:
            pass
        try:
            hwnd = int(self.GetHandle() or 0)
            if hwnd and ctypes.windll.user32.IsIconic(hwnd):
                return True
        except Exception:
            pass
        return False

    def _search_focus_target(self):
        target = getattr(self, "_last_focus_ctrl", None)
        try:
            if (
                target is None
                or not target
                or target.GetTopLevelParent() is not self
                or isinstance(target, (wx.Frame, wx.Panel))
            ):
                target = self.txt_query
        except Exception:
            target = getattr(self, "txt_query", None)
        return target

    def _search_focus_is_usable(self):
        """Vero se il cursore è su un campo, non sul riquadro della finestra."""
        try:
            focus = wx.Window.FindFocus()
            return (
                focus is not None
                and focus.GetTopLevelParent() is self
                and not isinstance(focus, (wx.Frame, wx.Panel))
            )
        except Exception:
            return False

    def _kick_search_focus(self, target):
        """Secondo passaggio, dopo il ripristino: il primo SetFocus a volte non basta."""
        try:
            if self.IsBeingDeleted() or self._search_window_is_iconic() or not self.IsShown():
                return
            if not self._search_frame_is_foreground():
                return
            for window in list(wx.GetTopLevelWindows()):
                if window is self:
                    continue
                if isinstance(window, wx.Dialog) and window.IsShown():
                    return
            if self._search_focus_is_usable():
                return
            if target is None or not target or target.GetTopLevelParent() is not self:
                target = self.txt_query
            if target is not None:
                target.SetFocus()
        except Exception:
            pass

    def _schedule_search_focus_kick(self, target):
        prev = getattr(self, "_search_focus_kick", None)
        if prev is not None:
            try:
                prev.Stop()
            except Exception:
                pass
        try:
            self._search_focus_kick = wx.CallLater(220, self._kick_search_focus, target)
        except Exception:
            self._search_focus_kick = None

    def _wake_search_frame(self, restore=False, force=False, token=None):
        """Al ritorno il focus torna su un campo. Se è iconizzata, la riapre chi l'ha attivata."""
        try:
            if self.IsBeingDeleted():
                return
        except Exception:
            return
        if token is not None and token != getattr(self, "_search_wake_token", None):
            return
        try:
            for window in list(wx.GetTopLevelWindows()):
                if window is self:
                    continue
                if isinstance(window, wx.Dialog) and window.IsShown():
                    return
        except Exception:
            return
        if restore:
            self._search_wake_hold = False
        iconic = self._search_window_is_iconic()
        held = bool(getattr(self, "_search_wake_hold", False))
        if (iconic or held) and not restore:
            return
        if not restore and not self._search_frame_is_foreground():
            return
        focus_real = False
        try:
            focus = wx.Window.FindFocus()
            if (
                focus is not None
                and focus.GetTopLevelParent() is self
                and not isinstance(focus, (wx.Frame, wx.Panel))
            ):
                focus_real = True
        except Exception:
            focus_real = False
        tiny = False
        try:
            if not self.IsMaximized():
                width, height = self.GetSize()
                tiny = width < 240 or height < 180
        except Exception:
            tiny = False
        if focus_real and not iconic and not tiny and not force and not restore:
            return
        if iconic and restore:
            self._restore_iconic_search_window()
            iconic = self._search_window_is_iconic()
        if (
            restore
            and token is not None
            and not iconic
            and not self._search_frame_is_foreground()
        ):
            return
        try:
            if restore and not self.IsShown():
                self.Show()
            if restore:
                iconic = self._search_window_is_iconic()
            if not iconic:
                self.Raise()
                if not self.IsMaximized():
                    width, height = self.GetSize()
                    if width < 240 or height < 180:
                        self.SetSize((860, 780))
                        self.Centre()
                    elif force or restore:
                        self.SetSize((width, height + 1))
                        self.SetSize((width, height))
                self.SendSizeEvent()
                self.Layout()
        except Exception:
            pass
        target = self._search_focus_target()
        try:
            if target is not None and not iconic and not self._search_focus_is_usable():
                target.SetFocus()
                if force or restore:
                    self._schedule_search_focus_kick(target)
        except Exception:
            pass

    def _restore_iconic_search_window(self):
        """Riapre la finestra solo quando non è più dentro il messaggio di Windows.

        Riduci a icona le toglie lo schermo e, se il focus resta su di lei,
        i tasti finiscono sul riquadro vuoto. Metterla davanti mentre è ancora
        icona la lascia lì. Il ripristino parte un attimo dopo.
        """
        if getattr(self, "_search_restoring", False):
            return False
        self._search_restoring = True
        try:
            try:
                for window in list(wx.GetTopLevelWindows()):
                    if window is self:
                        continue
                    if isinstance(window, wx.Dialog) and window.IsShown():
                        return False
            except Exception:
                return False
            try:
                hwnd = int(self.GetHandle() or 0)
            except Exception:
                hwnd = 0
            if not self._search_window_is_iconic():
                return True
            if hwnd:
                try:
                    ctypes.windll.user32.ShowWindow(hwnd, 9)
                except Exception:
                    pass
            try:
                if self.IsIconized():
                    self.Iconize(False)
            except Exception:
                pass
            if hwnd and self._search_window_is_iconic():
                try:
                    ctypes.windll.user32.SendMessageW(hwnd, 0x0112, 0xF120, 0)
                except Exception:
                    pass
            if hwnd and self._search_window_is_iconic():
                try:
                    ctypes.windll.user32.SwitchToThisWindow(hwnd, True)
                except Exception:
                    pass
            opened = not self._search_window_is_iconic()
            if opened:
                self._search_wake_hold = False
            return opened
        finally:
            self._search_restoring = False

    def _schedule_icon_poll(self):
        prev = getattr(self, "_search_icon_poll", None)
        if prev is not None:
            try:
                prev.Stop()
            except Exception:
                pass
        try:
            self._search_icon_poll = wx.CallLater(50, self._poll_iconic_search_window)
        except Exception:
            self._search_icon_poll = None

    def _stop_icon_poll(self):
        prev = getattr(self, "_search_icon_poll", None)
        self._search_icon_poll = None
        if prev is not None:
            try:
                prev.Stop()
            except Exception:
                pass

    def _icon_grace(self):
        """Il Riduci a icona stesso manda un attimo di attivazione: non riaprire lì."""
        icon_at = getattr(self, "_search_iconized_at", 0) or 0
        return bool(icon_at) and (time.monotonic() - icon_at) < 0.35

    def _poll_iconic_search_window(self):
        """Alt+Tab la attiva e la lascia icona, poi toglie l'attivazione.

        Il timer chiesto in quel momento veniva annullato. Qui, finché è icona,
        se l'hai scelta la riapre anche se l'attivazione è già finita.
        """
        self._search_icon_poll = None
        try:
            if self.IsBeingDeleted() or not self._search_window_is_iconic():
                self._search_want_restore = False
                return
        except Exception:
            return
        try:
            if self._search_frame_is_foreground() and not getattr(self, "_search_want_restore", False):
                self._search_want_restore = True
                logging.info("RTAD wake: icona in primo piano")
        except Exception:
            pass
        if getattr(self, "_search_want_restore", False) and not self._icon_grace():
            opened = self._restore_iconic_search_window()
            if not opened and not getattr(self, "_search_restore_logged", False):
                self._search_restore_logged = True
                logging.info("RTAD wake: ancora icona dopo il comando di ripristino")
            if opened:
                self._search_want_restore = False
                self._search_wake_hold = False
                self._wake_search_frame(restore=True, force=True)
                return
        self._schedule_icon_poll()

    def _on_search_activate(self, event):
        try:
            active = bool(event.GetActive())
        except Exception:
            active = False
        if active and not getattr(self, "_search_restoring", False):
            if self._search_window_is_iconic():
                if not self._icon_grace():
                    self._search_want_restore = True
                    logging.info("RTAD wake: scelta mentre è icona")
                self._schedule_icon_poll()
            elif not getattr(self, "_search_wake_hold", False):
                left = getattr(self, "_search_left_at", 0) or 0
                away = bool(left) and (time.monotonic() - left) >= 20
                self._arm_search_wake((80, 350), force=away)
        elif not active:
            self._search_left_at = time.monotonic()
            if not (
                self._search_window_is_iconic()
                and getattr(self, "_search_want_restore", False)
            ):
                self._search_want_restore = False
                self._cancel_search_wake()
            self._remember_search_focus()
        event.Skip()

    def _on_search_iconize(self, event):
        try:
            iconized = bool(event.IsIconized())
        except Exception:
            iconized = False
        if not getattr(self, "_search_restoring", False):
            if iconized:
                self._search_wake_hold = True
                now = time.monotonic()
                self._search_iconized_at = now
                self._search_left_at = now
                self._search_want_restore = False
                self._search_restore_logged = False
                self._cancel_search_wake()
                self._remember_search_focus()
                self._schedule_icon_poll()
            else:
                self._search_wake_hold = False
                self._search_iconized_at = 0
                self._search_want_restore = False
                self._stop_icon_poll()
                self._arm_search_wake((80, 250), force=True, restore=True)
        event.Skip()

    def copy_status_to_clipboard(self):
        if not self.btn_search.IsEnabled():
            found = getattr(self, "live_matches_count", 0)
            msg = (
                f"Avanzamento {self.current_percent} percento. "
                f"File esaminati {self.scanned_count}. Risultati trovati {found}."
            )
        else:
            found = self.lst_results.GetCount()
            shown = self.txt_status_progress.GetValue().strip() or "Stato avanzamento non disponibile."
            msg = (
                f"Stato: {shown} "
                f"Risultati in lista filtrata: {found}."
            )
        try:
            if wx.TheClipboard.Open():
                try:
                    wx.TheClipboard.SetData(wx.TextDataObject(msg))
                finally:
                    wx.TheClipboard.Close()
                rtad_speak("Stato copiato negli appunti.")
            else:
                rtad_speak("Impossibile copiare negli appunti.")
        except Exception:
            rtad_speak("Impossibile copiare negli appunti.")

    def focus_status_progress(self, event=None):
        try:
            self.txt_status_progress.SetFocus()
            self.txt_status_progress.SetInsertionPoint(0)
            msg = self.txt_status_progress.GetValue().strip() or "Stato avanzamento non disponibile."
            wx.CallLater(50, rtad_speak, msg)
        except Exception:
            wx.CallLater(50, rtad_speak, "Impossibile raggiungere lo stato di avanzamento.")

    def announce_progress(self):
        current_time = time.time()
        is_double_tap = (current_time - getattr(self, "last_alt_p_time", 0)) < 0.6
        self.last_alt_p_time = current_time
        if is_double_tap:
            self.copy_status_to_clipboard()
            return
        if not self.btn_search.IsEnabled():
            found = getattr(self, "live_matches_count", 0)
            msg = (
                f"Avanzamento ricerca: {self.current_percent} percento. "
                f"File esaminati: {self.scanned_count}. Trovati: {found}."
            )
        else:
            found = self.lst_results.GetCount()
            shown = self.txt_status_progress.GetValue().strip() or "Stato avanzamento non disponibile."
            msg = (
                f"Stato: {shown}. "
                f"Risultati in lista: {found}."
            )
        rtad_speak(msg)

    def on_filter_text(self, event):
        # Durante la ricerca non svuotare «Ricerca in corso…» (NVDA: «sconosciuto»)
        try:
            if not self.btn_search.IsEnabled():
                if event:
                    event.Skip()
                return
        except Exception:
            pass
        self.update_list_display()

    def on_general_char_hook(self, event):
        key = event.GetKeyCode()
        ctrl = event.ControlDown()
        alt = event.AltDown()
        
        if ctrl and key in (ord("F"), ord("f")):
            self.txt_filter.SetFocus()
            rtad_speak("Filtra risultati")
            return
        elif ctrl and key in (ord("H"), ord("h")) and event.ShiftDown():
            self.on_recall_path_history()
            return
        elif ctrl and key in (ord("H"), ord("h")):
            self.on_recall_query_history()
            return
        elif ctrl and event.ShiftDown() and key in (ord("U"), ord("u")):
            self.on_describe_from_url(None)
            return
        elif ctrl and event.ShiftDown() and key in (ord("M"), ord("m")):
            self.on_media_from_url(None)
            return
        elif ctrl and key in (ord("U"), ord("u")):
            self.on_check_updates(None)
            return
        elif ctrl and event.ShiftDown() and key in (ord("I"), ord("i")):
            self.on_describe_from_clipboard(None)
            return
        elif key == wx.WXK_F1:
            self.show_shortcuts_dialog()
            return
        elif key == wx.WXK_F7:
            self.on_toggle_rtad_speech()
            return
        elif ctrl and event.ShiftDown() and key in (ord("P"), ord("p")):
            self.on_save_search_profile(None)
            return
        elif ctrl and event.ShiftDown() and key in (ord("L"), ord("l")):
            self.on_load_search_profile_dialog(None)
            return
        elif ctrl and key in (ord("P"), ord("p")):
            self.on_print_results(None)
            return
        elif ctrl and key in (ord("E"), ord("e")):
            self.on_export_results(None)
            return
        elif ctrl and key in (ord("D"), ord("d")):
            self.on_add_bookmark(None)
            return
        elif alt and key in (ord("K"), ord("k")) and event.ShiftDown():
            self.on_describe_from_screenshot(None)
            return
        elif alt and key in (ord("K"), ord("k")):
            self.on_take_screenshot(None)
            return
        elif alt and key in (ord("T"), ord("t")):
            self.on_search_all_pc(None)
            return
        elif (
            ctrl
            and not alt
            and not event.ShiftDown()
            and key in (ord("T"), ord("t"))
        ):
            self.on_text_editor()
            return
        elif ctrl and alt and key in (ord("V"), ord("v")):
            self.on_paste_path_from_clipboard(None)
            return
        elif alt and key in (ord("P"), ord("p")):
            self.announce_progress()
            return
        elif alt and key in (ord("S"), ord("s")):
            self.focus_status_progress()
            return
        elif key in (ord("S"), ord("s")) and not ctrl and not alt and not event.ShiftDown():
            focus = wx.Window.FindFocus()
            if isinstance(focus, (wx.CheckBox, wx.Choice, wx.ComboBox, wx.RadioButton)):
                event.Skip()
                return
            text_ctrls = (self.txt_query, self.txt_path, self.txt_custom_ext, self.txt_filter)
            if focus not in text_ctrls and not isinstance(focus, wx.TextCtrl):
                self.focus_status_progress()
                return
            event.Skip()
            return
        elif alt and key in (ord("N"), ord("n")):
            self.on_cancel_search(None)
            return
        elif alt and key in (ord("I"), ord("i")):
            self.on_show_info(None)
            return
        elif key == wx.WXK_ESCAPE:
            if not self.btn_search.IsEnabled():
                self.on_cancel_search(None)
                return
            if load_escape_closes_preference():
                self.Close()
                return
            rtad_speak(
                "Esc non chiude l'applicazione. Usa Alt+F4, Ctrl+Q oppure Chiudi. "
                "Opzione in Strumenti se preferisci Esc per uscire.",
                force=True,
            )
            return
        elif alt and key == wx.WXK_F4:
            self.Close()
            return
        else:
            event.Skip()

    def on_close(self, event):
        if getattr(self, "_quitting", False):
            event.Skip()
            return
        if getattr(self, "_asking_quit", False):
            try:
                event.Veto()
            except Exception:
                pass
            return
        self._asking_quit = True
        stay = True
        try:
            stay = rtad_textedit is not None and not rtad_textedit.confirm_quit()
            if not stay and rtad_record is not None:
                try:
                    stay = not rtad_record.confirm_close_dialogs()
                except Exception:
                    stay = True
        finally:
            self._asking_quit = False
        if stay:
            try:
                event.Veto()
            except Exception:
                pass
            return
        self._quitting = True
        self._stop_search = True
        if rtad_dictate is not None:
            try:
                rtad_dictate.force_close_dialogs()
            except Exception:
                pass
        if rtad_record is not None:
            try:
                rtad_record.force_close_dialogs()
            except Exception:
                pass
        self._stop_icon_poll()
        for attr in (
            "_rtad_player_dialogs",
            "_rtad_pdf_dialogs",
            "_rtad_image_dialogs",
            "_rtad_clip_dialogs",
            "_rtad_convert_dialogs",
            "_rtad_pdfdoc_dialogs",
        ):
            for dlg in list(getattr(self, attr, None) or []):
                try:
                    dlg.Close()
                except Exception:
                    pass
        self.Destroy()

    def on_browse(self, event):
        """Sfoglia: cartella/unità OPPURE singolo file (qualsiasi tipo)."""
        choice_dlg = wx.SingleChoiceDialog(
            self,
            "Cosa vuoi impostare come percorso di ricerca?\n"
            "(Per un solo file — PDF, immagine, audio/video o altro — "
            "scegli «Singolo file».)",
            "Sfoglia percorso",
            [
                "Cartella o unità (cerca in tutta la cartella)",
                "Singolo file (qualsiasi tipo: documenti, immagini, audio/video, …)",
            ],
        )
        try:
            choice_dlg.SetSelection(0)
            if choice_dlg.ShowModal() != wx.ID_OK:
                return
            mode = choice_dlg.GetSelection()
        finally:
            choice_dlg.Destroy()

        start = browse_start_dir(self.txt_path.GetValue())
        selected_path = ""
        if mode == 1:
            fd = wx.FileDialog(
                self,
                "Seleziona un file (documenti, immagini, audio/video, …)",
                defaultDir=start,
                wildcard=(
                    "Tutti i file (*.*)|*.*|"
                    "Documenti|*.pdf;*.docx;*.doc;*.odt;*.xlsx;*.epub;*.txt;*.md;"
                    "*.html;*.htm;*.rtf;*.csv;*.log|"
                    "Immagini|*.jpg;*.jpeg;*.png;*.gif;*.bmp;*.tif;*.tiff;*.webp;*.jfif|"
                    "Audio e video|*.mp3;*.m4a;*.wav;*.flac;*.ogg;*.mp4;*.mkv;"
                    "*.webm;*.avi;*.mov;*.m4v|"
                    "PDF (*.pdf)|*.pdf|"
                    "Word (*.docx;*.doc)|*.docx;*.doc|"
                    "Excel (*.xlsx)|*.xlsx|"
                    "EPUB (*.epub)|*.epub"
                ),
                style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
            )
            try:
                if fd.ShowModal() != wx.ID_OK:
                    return
                selected_path = fd.GetPath()
            finally:
                fd.Destroy()
        else:
            dd = wx.DirDialog(
                self,
                "Seleziona cartella o unità",
                defaultPath=start,
                style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
            )
            try:
                if dd.ShowModal() != wx.ID_OK:
                    return
                selected_path = dd.GetPath()
            finally:
                dd.Destroy()

        if not selected_path:
            return
        if selected_path.lower().startswith("file:"):
            norms = normalize_search_targets(selected_path)
            if norms:
                selected_path = norms[0]
        self.apply_search_path(
            selected_path, offer_open=(mode == 1 and os.path.isfile(selected_path))
        )

    def show_shell_target_in_list(
        self, file_path, announce=True, source_url="", keep_fetch_gen=False,
        take_focus=True,
    ):
        """Il file scelto con Sfoglia resta una riga dell'elenco, come in Standalone."""
        if not keep_fetch_gen:
            self._url_fetch_gen = getattr(self, "_url_fetch_gen", 0) + 1
        if not file_path or not os.path.exists(file_path):
            return False
        if hasattr(self, "_release_listed_url_media"):
            self._release_listed_url_media(keep_path=file_path)
        file_path = os.path.normpath(file_path)
        is_dir = os.path.isdir(file_path)
        name = os.path.basename(file_path.rstrip("\\/")) or file_path
        ext = "" if is_dir else os.path.splitext(name)[1].lower()
        shown_path = source_url or file_path
        self.txt_path.SetValue(shown_path)
        save_last_path(shown_path)
        try:
            mtime = os.path.getmtime(file_path)
        except Exception:
            mtime = 0
        try:
            sz = os.path.getsize(file_path)
        except Exception:
            sz = 0
        if is_dir:
            size_s = "cartella"
        elif sz >= 1024 * 1024:
            size_s = f"{sz / (1024 * 1024):.1f} MB"
        elif sz >= 1024:
            size_s = f"{sz / 1024:.0f} KB"
        else:
            size_s = f"{sz} byte"
        date_lbl = format_file_date_label(mtime)
        date_suffix = f" {date_lbl}" if date_lbl else ""
        if is_dir:
            prefix = "[CARTELLA]"
            kind = "cartella"
        else:
            prefix = f"[{(ext or '.file').lstrip('.').upper() or 'FILE'}]"
            kind = "file"
        item = {
            "file_path": file_path,
            "file_name": name,
            "prefix": prefix,
            "mtime": mtime,
            "line_number": None,
            "paragraph_index": None,
            "location_info": f"Scelto con Sfoglia{date_suffix}",
            "snippet": f"{kind.capitalize()} scelto con Sfoglia · {size_s}",
        }
        if source_url:
            item["source_url"] = source_url
            item["location_info"] = "Indirizzo Internet"
            item["snippet"] = source_url
        self.current_matches = [item]
        self.current_query = "(Indirizzo Internet)" if source_url else "(File scelto)"
        self._results_ready = True
        try:
            self.txt_filter.ChangeValue("")
        except Exception:
            pass
        self.update_list_display()
        if self.lst_results.GetCount() > 0:
            self.lst_results.SetSelection(0)
            if take_focus:
                self.lst_results.SetFocus()
        if not announce:
            return True
        if source_url and not is_dir:
            msg = (
                f"L'indirizzo è in elenco: {name}. "
                "Nel menu del tasto destro, o del tasto applicazioni: "
                "Audio/video da questo URL, Descrivi immagine da questo URL, "
                "Apri nel lettore di pagina. Invio sulla voce, oppure un clic."
            )
        elif is_dir:
            msg = (
                f"La cartella è in elenco: {name}. "
                "Da qui puoi fare altre operazioni."
            )
        else:
            msg = (
                f"Il file è in elenco: {name}. "
                "Da qui puoi fare altre operazioni."
            )
        try:
            self.txt_status_progress.SetValue(msg)
        except Exception:
            pass
        rtad_speak(msg)
        return True

    def show_internet_url_in_list(
        self, url, announce=True, fetch=True, *, course_passthrough=False
    ):
        """Qualunque URL http(s) resta una riga dell'elenco, come un file scelto."""
        url = (url or "").strip().strip('"').strip("'")
        low = url.lower()
        if not (low.startswith("http://") or low.startswith("https://")):
            return False
        if (
            fetch
            and not course_passthrough
            and self._open_course_page_url(url)
        ):
            return True
        try:
            parsed = urllib.parse.urlparse(url)
            name = urllib.parse.unquote(os.path.basename(parsed.path or "") or "")
            if not name or name in ("/", "."):
                name = parsed.netloc or url
        except Exception:
            name = url
        if len(name) > 80:
            name = name[:77] + "…"
        self.txt_path.SetValue(url)
        save_last_path(url)
        if fetch:
            self._url_fetch_gen = getattr(self, "_url_fetch_gen", 0) + 1
            gen = self._url_fetch_gen
            snippet = "Scaricamento in corso, attendere."
            pending = True
        else:
            gen = 0
            snippet = url
            pending = False
        item = {
            "file_path": url,
            "file_name": name,
            "prefix": "[URL]",
            "mtime": 0,
            "line_number": None,
            "paragraph_index": None,
            "location_info": "Indirizzo Internet",
            "snippet": snippet,
            "internet_url": True,
            "pending_fetch": pending,
            "source_url": url,
        }
        self.current_matches = [item]
        self.current_query = "(Indirizzo Internet)"
        self._results_ready = True
        try:
            self.txt_filter.ChangeValue("")
        except Exception:
            pass
        self.update_list_display()
        if self.lst_results.GetCount() > 0:
            self.lst_results.SetSelection(0)
            self.lst_results.SetFocus()
        if fetch:
            wait = f"Scarico la pagina: {name}. Attendere."
            try:
                self.txt_status_progress.SetValue(wait)
            except Exception:
                pass
            if announce:
                rtad_speak(wait)
            threading.Thread(
                target=self._fetch_internet_url_worker,
                args=(gen, url),
                daemon=True,
            ).start()
            return True
        if not announce:
            return True
        msg = (
            f"L'indirizzo è in elenco: {name}. "
            "Nel menu del tasto destro, o del tasto applicazioni: "
            "Audio/video da questo URL, Descrivi immagine da questo URL, "
            "Apri nel lettore di pagina. Invio sulla voce, oppure un clic."
        )
        try:
            self.txt_status_progress.SetValue(msg)
        except Exception:
            pass
        rtad_speak(msg)
        return True

    def _fetch_internet_url_worker(self, gen, url):
        path, err = save_internet_url_locally(url)
        wx.CallAfter(self._finish_internet_url, gen, url, path, err)

    def _finish_internet_url(self, gen, url, path, err):
        if gen != getattr(self, "_url_fetch_gen", 0):
            return
        if not path or not os.path.isfile(path):
            course = False
            try:
                course = (
                    rtad_media is not None and rtad_media.course_page_url(url)
                )
            except Exception:
                course = False
            if course:
                self.show_internet_url_in_list(url, announce=True, fetch=False)
                return
            self.show_internet_url_in_list(url, announce=False, fetch=False)
            msg = err or "Impossibile scaricare la pagina. Puoi aprirla nel browser."
            try:
                self.txt_status_progress.SetValue(msg)
            except Exception:
                pass
            rtad_speak(msg)
            return
        self.show_shell_target_in_list(
            path, announce=True, source_url=url, keep_fetch_gen=True
        )

    def apply_search_path(self, selected_path, *, offer_open=True):
        """Imposta il percorso (Sfoglia / Appunti) e offre apertura se file."""
        if not selected_path:
            return
        if isinstance(selected_path, (list, tuple)):
            paths = [p for p in selected_path if p]
            if not paths:
                return
            if len(paths) == 1:
                selected_path = paths[0]
            else:
                joined = ";".join(paths)
                self.txt_path.SetValue(joined)
                save_last_path(joined)
                rtad_speak(
                    f"Impostati {len(paths)} percorsi dagli Appunti."
                )
                return
        if isinstance(selected_path, str) and selected_path.lower().startswith("file:"):
            norms = normalize_search_targets(selected_path)
            if norms:
                selected_path = norms[0]
        if isinstance(selected_path, str) and selected_path.lower().startswith(
            ("http://", "https://")
        ):
            self.show_internet_url_in_list(selected_path)
            return
        if isinstance(selected_path, str) and os.path.isfile(selected_path):
            jumped = internet_shortcut_target(selected_path)
            if str(jumped).lower().startswith(("http://", "https://")):
                self.show_internet_url_in_list(jumped)
                return
            sniffed = copy_with_sniffed_extension(selected_path)
            if sniffed and sniffed != selected_path:
                selected_path = sniffed
        self.txt_path.SetValue(selected_path)
        save_last_path(selected_path)
        kind = "file" if os.path.isfile(selected_path) else "cartella"
        rtad_speak(f"Percorso impostato ({kind}): {selected_path}.")
        if os.path.isfile(selected_path):
            self.show_shell_target_in_list(selected_path, announce=True)

        ext = (
            os.path.splitext(selected_path)[1].lower()
            if os.path.isfile(selected_path)
            else ""
        )
        if ext == ".cda":
            msg = message_for_cda_path(selected_path)
            rtad_speak(msg)
            dlg = wx.MessageDialog(
                self, msg, "Traccia CD audio (.cda)", wx.OK | wx.ICON_INFORMATION
            )
            dlg.ShowModal()
            dlg.Destroy()
            return

        if _path_looks_like_video_ts(selected_path):
            msg = (
                "Questa cartella sembra un DVD video (VIDEO_TS). "
                "In questa versione RTAD cerca i file dati sul disco "
                "(mp3, pdf, foto, ecc.), non estrae i film dal DVD commerciale."
            )
            rtad_speak(msg)
            dlg = wx.MessageDialog(
                self, msg, "DVD video", wx.OK | wx.ICON_INFORMATION
            )
            dlg.ShowModal()
            dlg.Destroy()
            return

        if not offer_open or not os.path.isfile(selected_path):
            return
        ask = None
        if ext in IMG_EXTS:
            ask = ("image", "Apri ora «Tutto sull'immagine» per questo file?")
        elif ext in MEDIA_EXTS:
            ask = ("media", "Apri ora «Tutto sull'audio/video» per questo file?")
        elif ext == ".eml":
            ask = (
                "eml",
                "Apri ora questo messaggio nel lettore di pagina? "
                "Se non ha un corpo HTML resta il lettore della posta. "
                "Invio sul pulsante Sì, oppure un clic.",
            )
        elif rtad_textedit is not None and rtad_textedit.is_plain_editable(selected_path):
            ask = (
                "edit",
                "Apri ora questo testo nell'editor? "
                "Si può scrivere, come nel Blocco note. "
                "Invio sul pulsante Sì, oppure un clic.",
            )
        elif ext in DOC_EXTS:
            ask = ("doc", "Apri ora la lettura di questo documento?")
        if not ask:
            return
        action, msg = ask
        dlg = wx.MessageDialog(
            self, msg, "File selezionato", wx.YES_NO | wx.ICON_QUESTION
        )
        if dlg.ShowModal() == wx.ID_YES:
            dlg.Destroy()
            if action == "image":
                self.show_image_all_dialog(selected_path)
            elif action == "media":
                self.show_media_all_dialog(selected_path)
            elif action == "eml":
                self._open_message_html_or_viewer(
                    selected_path, None, "", "", "[EML]"
                )
            else:
                self.read_document_file(selected_path)
        else:
            dlg.Destroy()

    def show_pasted_message_in_list(self, text):
        """Un messaggio copiato, senza percorso, diventa una riga dell'elenco."""
        body = pasted_message_text(text)
        path = write_pasted_message_file(text)
        if not body or not path:
            return False
        title = pasted_message_title(body)
        snippet = " ".join(body.split())[:200]
        try:
            mtime = os.path.getmtime(path)
        except Exception:
            mtime = 0
        item = {
            "file_path": path,
            "file_name": title,
            "prefix": "[EML]",
            "mtime": mtime,
            "line_number": None,
            "paragraph_index": None,
            "location_info": "Messaggio incollato",
            "snippet": snippet,
            "viewer_text": body,
        }
        self.current_matches = [item]
        self.current_query = "(Messaggio incollato)"
        self._results_ready = True
        try:
            self.txt_filter.ChangeValue("")
        except Exception:
            try:
                self.txt_filter.SetValue("")
            except Exception:
                pass
        self.update_list_display()
        if self.lst_results.GetCount() > 0:
            self.lst_results.SetSelection(0)
            self.lst_results.SetFocus()
        msg = (
            f"Messaggio incollato. È in elenco: {title}. "
            "Si apre ora. Invio o doppio clic sulla riga lo riapre."
        )
        try:
            self.txt_status_progress.SetValue(msg)
        except Exception:
            pass
        rtad_speak(msg)
        self._open_message_html_or_viewer(path, None, "", "", "[EML]")
        return True

    def _choose_post_images(self, image_urls, kind="post", image_infos=None):
        """Caselle sulle foto. Restituisce gli URL scelti, o [].

        kind=post: come nella 2.0.3. kind=page: filtro Nascondi icone piccole.
        """
        kind_l = (kind or "post").strip().lower() or "post"
        infos = [
            row
            for row in (image_infos or [])
            if isinstance(row, dict) and (row.get("url") or "").strip()
        ]
        urls = [u for u in (image_urls or []) if (u or "").strip()]
        if kind_l != "page":
            if not urls:
                return []
            if len(urls) == 1:
                return list(urls)
            hint = rtad_ocr.post_images_choice_hint(len(urls))
            dlg = wx.Dialog(
                self,
                title="Immagini del post",
                style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            )
            panel = wx.Panel(dlg)
            vbox = wx.BoxSizer(wx.VERTICAL)
            text = wx.StaticText(panel, label=hint)
            text.Wrap(520)
            vbox.Add(text, 0, wx.ALL | wx.EXPAND, 12)
            clear_box = wx.CheckBox(panel, label="Deseleziona tutto")
            clear_box.SetName("Deseleziona tutto")
            clear_box.SetValue(False)
            vbox.Add(clear_box, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
            boxes = []
            for i in range(1, len(urls) + 1):
                label = f"Immagine {i}"
                box = wx.CheckBox(panel, label=label)
                box.SetName(label)
                box.SetValue(True)
                boxes.append(box)
                vbox.Add(box, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
            row = wx.BoxSizer(wx.HORIZONTAL)
            btn_go = wx.Button(panel, wx.ID_OK, "Scarica e descrivi")
            btn_first = wx.Button(panel, wx.ID_ANY, "Solo la prima")
            btn_cancel = wx.Button(panel, wx.ID_CANCEL, "Annulla")
            row.Add(btn_go, 0, wx.ALL, 5)
            row.Add(btn_first, 0, wx.ALL, 5)
            row.Add(btn_cancel, 0, wx.ALL, 5)
            vbox.Add(row, 0, wx.ALIGN_CENTER | wx.ALL, 8)
            panel.SetSizer(vbox)
            outer = wx.BoxSizer(wx.VERTICAL)
            outer.Add(panel, 1, wx.EXPAND)
            dlg.SetSizerAndFit(outer)
            btn_go.SetDefault()
            first_only = {"value": False}

            def _only_first(event=None):
                first_only["value"] = True
                dlg.EndModal(wx.ID_OK)

            def _say_all(on):
                rtad_speak(
                    "Tutte le immagini sono accese."
                    if on
                    else "Tutte le immagini sono spente."
                )

            def _on_clear(event=None):
                on = not bool(clear_box.GetValue())
                for box in boxes:
                    box.SetValue(on)
                _say_all(on)

            def _on_one(event=None):
                all_off = bool(boxes) and not any(box.GetValue() for box in boxes)
                if clear_box.GetValue() != all_off:
                    clear_box.SetValue(all_off)

            clear_box.Bind(wx.EVT_CHECKBOX, _on_clear)
            for box in boxes:
                box.Bind(wx.EVT_CHECKBOX, _on_one)
            btn_first.Bind(wx.EVT_BUTTON, _only_first)
            try:
                dlg.CentreOnParent()
            except Exception:
                pass
            rtad_speak(hint)
            first_box = boxes[0] if boxes else btn_go
            wx.CallAfter(first_box.SetFocus)
            code = dlg.ShowModal()
            selected = []
            if code == wx.ID_OK:
                if first_only["value"]:
                    selected = [urls[0]]
                else:
                    selected = [
                        urls[i] for i, box in enumerate(boxes) if box.GetValue()
                    ]
            dlg.Destroy()
            if code != wx.ID_OK:
                return []
            if not selected:
                msg = (
                    "Nessuna immagine selezionata. "
                    "Spazio sulla casella, o un clic, ne accende almeno una."
                )
                try:
                    self.txt_status_progress.SetValue(msg)
                except Exception:
                    pass
                rtad_speak(msg)
                return []
            return selected

        # Pagina qualsiasi: filtro + caselle vere (wx.CheckBox).
        # Non usare CheckListBox: in NVDA spesso non espone le caselle.
        if not infos and urls:
            infos = [
                {"url": u, "width": 0, "height": 0, "alt": ""} for u in urls
            ]
        if not infos:
            return []
        state = {
            "hide_icons": True,
            "rows": [],
            "first_only": False,
            "clear_all": False,
            "checked_urls": set(),
            "loaded": False,
            "boxes": [],
        }

        def _visible_rows():
            rows = rtad_ocr.filter_page_image_infos(
                infos, hide_icons=bool(state["hide_icons"])
            )
            if not rows and infos:
                return []
            return rows

        state["rows"] = _visible_rows()
        if len(state["rows"]) == 1 and len(infos) == 1:
            return [state["rows"][0]["url"]]

        dlg = wx.Dialog(
            self,
            title="Immagini della pagina",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        panel = wx.Panel(dlg)
        vbox = wx.BoxSizer(wx.VERTICAL)
        hint_text = wx.StaticText(panel, label="")
        hint_text.Wrap(560)
        vbox.Add(hint_text, 0, wx.ALL | wx.EXPAND, 12)
        filter_box = wx.CheckBox(panel, label="Nascondi icone piccole")
        filter_box.SetName("Nascondi icone piccole")
        filter_box.SetValue(True)
        vbox.Add(filter_box, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        clear_box = wx.CheckBox(panel, label="Deseleziona tutto")
        clear_box.SetName("Deseleziona tutto")
        clear_box.SetValue(False)
        vbox.Add(clear_box, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        scroll = wx.ScrolledWindow(panel, style=wx.VSCROLL)
        scroll.SetScrollRate(0, 20)
        scroll.SetMinSize((520, 240))
        scroll.SetName("Immagini della pagina")
        scroll_sizer = wx.BoxSizer(wx.VERTICAL)
        scroll.SetSizer(scroll_sizer)
        vbox.Add(scroll, 1, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)
        empty_label = wx.StaticText(panel, label="")
        empty_label.Wrap(520)
        vbox.Add(empty_label, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        btn_go = wx.Button(panel, wx.ID_OK, "Scarica e descrivi")
        btn_first = wx.Button(panel, wx.ID_ANY, "Solo la prima")
        btn_cancel = wx.Button(panel, wx.ID_CANCEL, "Annulla")
        row.Add(btn_go, 0, wx.ALL, 5)
        row.Add(btn_first, 0, wx.ALL, 5)
        row.Add(btn_cancel, 0, wx.ALL, 5)
        vbox.Add(row, 0, wx.ALIGN_CENTER | wx.ALL, 8)
        panel.SetSizer(vbox)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        dlg.SetSizer(outer)
        dlg.SetMinSize((580, 420))
        dlg.Fit()
        btn_go.SetDefault()

        def _remember_checks():
            kept = set(state.get("checked_urls") or set())
            rows_now = state.get("rows") or []
            boxes = state.get("boxes") or []
            for i, info in enumerate(rows_now):
                url = (info.get("url") or "").strip()
                if not url or i >= len(boxes):
                    continue
                if boxes[i].GetValue():
                    kept.add(url)
                else:
                    kept.discard(url)
            state["checked_urls"] = kept

        def _refresh(speak=False):
            if state.get("loaded"):
                _remember_checks()
            state["hide_icons"] = bool(filter_box.GetValue())
            state["rows"] = _visible_rows()
            rows = state["rows"]
            hint = rtad_ocr.page_images_choice_hint(
                len(rows), hide_icons=state["hide_icons"]
            )
            hint_text.SetLabel(hint)
            hint_text.Wrap(560)
            scroll_sizer.Clear(True)
            boxes = []
            if not state.get("loaded"):
                state["checked_urls"] = {
                    (info.get("url") or "").strip() for info in rows if info.get("url")
                }
                state["loaded"] = True
            chosen = state.get("checked_urls") or set()
            for i, info in enumerate(rows, start=1):
                label = rtad_ocr.page_image_label(i, info)
                box = wx.CheckBox(scroll, label=label)
                box.SetName(label)
                url = (info.get("url") or "").strip()
                box.SetValue(bool(url and url in chosen) and not state.get("clear_all"))
                box.Bind(wx.EVT_CHECKBOX, _on_one)
                boxes.append(box)
                scroll_sizer.Add(box, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 6)
            state["boxes"] = boxes
            scroll.FitInside()
            if rows:
                empty_label.SetLabel("")
                btn_go.Enable(True)
                btn_first.Enable(True)
            else:
                empty_msg = (
                    "Nessuna immagine con questo filtro. "
                    "Spazio sulla casella Nascondi icone piccole, o un clic, la spegne."
                )
                empty_label.SetLabel(empty_msg)
                btn_go.Enable(False)
                btn_first.Enable(False)
            dlg.Layout()
            if speak:
                rtad_speak(hint if rows else empty_label.GetLabel())

        def _on_filter(event=None):
            _refresh(speak=True)

        def _say_all(on):
            rtad_speak(
                "Tutte le immagini sono accese."
                if on
                else "Tutte le immagini sono spente."
            )

        def _on_one(event=None):
            boxes_now = state.get("boxes") or []
            all_off = bool(boxes_now) and not any(
                box.GetValue() for box in boxes_now
            )
            state["clear_all"] = all_off
            if clear_box.GetValue() != all_off:
                clear_box.SetValue(all_off)

        def _on_clear(event=None):
            state["clear_all"] = bool(clear_box.GetValue())
            images_on = not state["clear_all"]
            if state["clear_all"]:
                state["checked_urls"] = set()
            else:
                state["checked_urls"] = {
                    (info.get("url") or "").strip()
                    for info in (state.get("rows") or [])
                    if info.get("url")
                }
            for box in state.get("boxes") or []:
                box.SetValue(images_on)
            _say_all(images_on)

        def _only_first(event=None):
            state["first_only"] = True
            dlg.EndModal(wx.ID_OK)

        filter_box.Bind(wx.EVT_CHECKBOX, _on_filter)
        clear_box.Bind(wx.EVT_CHECKBOX, _on_clear)
        btn_first.Bind(wx.EVT_BUTTON, _only_first)
        _refresh(speak=False)
        try:
            dlg.CentreOnParent()
        except Exception:
            pass
        rtad_speak(hint_text.GetLabel())
        boxes = state.get("boxes") or []
        focus = boxes[0] if boxes else filter_box
        wx.CallAfter(focus.SetFocus)
        code = dlg.ShowModal()
        selected = []
        if code == wx.ID_OK:
            rows = state["rows"]
            boxes = state.get("boxes") or []
            if state["first_only"]:
                if rows:
                    selected = [rows[0]["url"]]
            else:
                selected = [
                    rows[i]["url"]
                    for i, box in enumerate(boxes)
                    if i < len(rows) and box.GetValue()
                ]
        dlg.Destroy()
        if code != wx.ID_OK:
            return []
        if not selected:
            msg = (
                "Nessuna immagine selezionata. "
                "Spazio sulla casella, o un clic, ne accende almeno una."
            )
            try:
                self.txt_status_progress.SetValue(msg)
            except Exception:
                pass
            rtad_speak(msg)
            return []
        return selected

    def _keep_pasted_page_url(self, page_url):
        """Annulla sulla scelta immagini: l'indirizzo resta in elenco."""
        page = (page_url or "").strip()
        if not page:
            return
        already = False
        try:
            matches = list(self.current_matches or [])
        except Exception:
            matches = []
        for item in matches:
            if not isinstance(item, dict):
                continue
            fp = (item.get("file_path") or "").strip()
            src = (item.get("source_url") or "").strip()
            if page in (fp, src):
                already = True
                break
        if not already:
            self.show_internet_url_in_list(page, announce=False, fetch=False)
        msg = ""
        try:
            msg = rtad_ocr.pasted_url_kept_notice()
        except Exception:
            msg = "Nessuna immagine scaricata. L'indirizzo resta in elenco."
        try:
            self.txt_status_progress.SetValue(msg)
        except Exception:
            pass
        rtad_speak(msg)

    def _keep_page_url_for_video(
        self, page_url, kind="post", image_count=1, video_only=False
    ):
        """Se c'è un video, l'indirizzo va in elenco con scarico (menu completo, non URL secco)."""
        page = (page_url or "").strip()
        if not page or rtad_ocr is None:
            return ""
        # Come YouTube fino alla 2.0.4: fetch=True → file locale → menu ~21 voci.
        # fetch=False lascia solo le 4 voci dell'URL secco (buco da non ripetere).
        self.show_internet_url_in_list(page, announce=False, fetch=True)
        if video_only:
            msg = rtad_ocr.page_video_only_notice(kind=kind)
        else:
            msg = rtad_ocr.page_video_with_images_notice(
                kind=kind, image_count=image_count
            )
        try:
            self.txt_status_progress.SetValue(msg)
        except Exception:
            pass
        rtad_speak(msg)
        return msg

    def _describe_post_image_urls(
        self,
        urls,
        page_url="",
        post_text="",
        source_url="",
        keep_page_url=False,
    ):
        """Scarica e descrive le foto scelte, una dopo l'altra."""
        selected = [u for u in (urls or []) if (u or "").strip()]
        if not selected or rtad_ocr is None:
            return
        page = (page_url or "").strip()
        found = (post_text or "").strip()
        total = len(selected)
        queue = list(enumerate(selected, start=1))
        # Con video già in elenco (fetch): non toccare l'elenco, altrimenti torna URL secco.
        keep_url = bool(keep_page_url and page)

        def _announce(msg):
            try:
                self.txt_status_progress.SetValue(msg)
            except Exception:
                pass
            rtad_speak(msg)

        def _next():
            if not queue:
                if total > 1:
                    fin = (
                        f"Fine. {total} immagini descritte. "
                        "Ogni report resta aperto finché non lo chiudi."
                    )
                    if keep_url:
                        fin = (
                            fin
                            + " L'indirizzo del post resta in elenco, "
                            "con il menu completo per Audio/video."
                        )
                    _announce(fin)
                return
            index, image_url = queue.pop(0)
            if total > 1:
                _announce(
                    f"Scarico e descrivo l'immagine {index} di {total}. Attendere."
                )
            else:
                _announce(rtad_ocr.pasted_image_wait(page or image_url or source_url))

            def _work():
                try:
                    res = rtad_ocr.materialize_image_from_url(image_url)
                except Exception as exc:
                    res = {"ok": False, "error": str(exc), "path": "", "url": image_url}

                def _done():
                    if not res.get("ok") or not res.get("path"):
                        err = (
                            res.get("error") or "Download immagine non riuscito."
                        ).strip()
                        if total > 1:
                            err = f"Immagine {index} di {total}: {err}"
                        _announce(err)
                        _next()
                        return
                    final_url = (res.get("url") or image_url).strip()
                    try:
                        rtad_ocr.remember_image_post(final_url, page, found)
                    except Exception:
                        pass
                    if not keep_url:
                        self.show_shell_target_in_list(
                            res["path"],
                            announce=False,
                            source_url=page or final_url or source_url,
                        )
                        if self.current_matches:
                            item = self.current_matches[0]
                            item["image_url"] = final_url
                            item["page_url"] = page
                            item["post_text"] = found
                    self.show_image_analysis(
                        res["path"],
                        "describe",
                        delete_after=False,
                        image_url=final_url,
                        page_url=page,
                        post_text=found,
                        image_index=index if total > 1 else 0,
                        image_count=total if total > 1 else 0,
                        on_done_cb=_next,
                    )

                wx.CallAfter(_done)

            threading.Thread(target=_work, daemon=True).start()

        _next()

    def _open_course_page_url(self, url):
        """Pagina di un corso: resta in elenco come le altre URL.

        Ctrl+Alt+V, incolla e trascinamento non aprono «Tutto sull'audio/video»
        e non scaricano il video. True se l'indirizzo è una pagina di corso.
        La pagina entra in elenco come le altre URL: se si salva, il menu
        del tasto destro è quello del file. Se non si salva, la frase resta
        «L'indirizzo è in elenco», senza «Risposta vuota» e senza Firefox.
        Lo scarico Firefox parte solo da Avvia analisi.
        """
        raw = (url or "").strip()
        if rtad_media is None or not hasattr(rtad_media, "course_page_url"):
            return False
        try:
            if not rtad_media.course_page_url(raw):
                return False
        except Exception:
            return False
        try:
            if rtad_media.url_is_drm_service(raw):
                self._say_status(rtad_media.DRM_CLOSED_MESSAGE)
                return True
        except Exception:
            pass
        self.show_internet_url_in_list(raw, course_passthrough=True)
        return True

    def _is_av_web_url(self, url):
        """True se l'indirizzo è audio/video (YouTube, file diretto, stream), non una pagina foto."""
        raw = (url or "").strip()
        if not raw.lower().startswith(("http://", "https://")):
            return False
        if rtad_media is None:
            return False
        try:
            return bool(
                rtad_media.is_page_media_url(raw)
                or rtad_media.is_likely_direct_media_url(raw)
                or rtad_media.is_stream_manifest_url(raw)
            )
        except Exception:
            return False

    def _open_av_from_pasted_url(self, url):
        """YouTube e simili: restano in elenco come prima (2.0.4), senza passare dalle immagini."""
        url = (url or "").strip()
        if not self._is_av_web_url(url):
            return False
        # I post social con foto (X, Instagram…) restano sul percorso immagini.
        if rtad_ocr is not None:
            try:
                if rtad_ocr.is_social_post_url(url) or rtad_ocr.is_likely_image_url(url):
                    return False
            except Exception:
                pass
        # Come Ctrl+Alt+V fino alla 2.0.4: indirizzo in elenco; l'hub si apre dal menu.
        self.show_internet_url_in_list(url)
        return True

    def _open_image_from_pasted_url(self, url):
        """Ctrl+Alt+V su post, pagina o foto: descrizione, e il nome se la pagina lo dà."""
        url = (url or "").strip()
        if rtad_ocr is None:
            return False
        try:
            image = rtad_ocr.is_likely_image_url(url)
            post = rtad_ocr.is_social_post_url(url)
        except Exception:
            return False
        http = url.lower().startswith("http://") or url.lower().startswith("https://")
        # YouTube, Vimeo, Shorts… non sono pagine di foto: restano in elenco come prima.
        av = (not image) and (not post) and http and self._is_av_web_url(url)
        if av:
            return False
        page_url = (not image) and (not post) and http
        if not image and not post and not page_url:
            return False
        kind = "image" if image else ("post" if post else "page")
        msg = rtad_ocr.pasted_image_wait(url, kind=kind)
        try:
            self.txt_status_progress.SetValue(msg)
        except Exception:
            pass
        rtad_speak(msg)

        def _work():
            try:
                if post or page_url:
                    res = rtad_ocr.resolve_pasted_image(url, download=False)
                else:
                    res = rtad_ocr.resolve_pasted_image(url)
            except Exception as exc:
                res = {
                    "ok": False,
                    "error": str(exc),
                    "kind": kind,
                    "image_urls": [],
                    "image_infos": [],
                }

            def _done():
                urls = [
                    u
                    for u in (res.get("image_urls") or [])
                    if (u or "").strip()
                ]
                if not urls and (res.get("image_url") or "").strip():
                    urls = [(res.get("image_url") or "").strip()]
                infos = [
                    row
                    for row in (res.get("image_infos") or [])
                    if isinstance(row, dict) and (row.get("url") or "").strip()
                ]
                page = (res.get("page_url") or "").strip()
                found = (res.get("post_text") or "").strip()
                res_kind = (res.get("kind") or kind or "").strip().lower()
                has_video = bool(res.get("has_video"))
                # Solo video: indirizzo in elenco per Audio/video, senza forzare le foto.
                if (
                    res_kind in ("post", "page")
                    and has_video
                    and not urls
                    and not infos
                ):
                    self._keep_page_url_for_video(
                        page or url, kind=res_kind, video_only=True
                    )
                    return
                if res_kind in ("post", "page") and (
                    len(urls) > 1 or (res_kind == "page" and len(infos) > 1)
                ):
                    if not res.get("ok") and not urls and not infos:
                        err = (
                            res.get("error") or "Download immagine non riuscito."
                        ).strip()
                        self.show_internet_url_in_list(
                            url, announce=False, fetch=False
                        )
                        err = err + " L'indirizzo resta in elenco."
                        try:
                            self.txt_status_progress.SetValue(err)
                        except Exception:
                            pass
                        rtad_speak(err)
                        return
                    if has_video:
                        self._keep_page_url_for_video(
                            page or url,
                            kind=res_kind,
                            image_count=len(urls) or len(infos) or 1,
                        )
                    chosen = self._choose_post_images(
                        urls,
                        kind=res_kind,
                        image_infos=infos,
                    )
                    if not chosen:
                        self._keep_pasted_page_url(page or url)
                        return
                    self._describe_post_image_urls(
                        chosen,
                        page_url=page or url,
                        post_text=found,
                        source_url=url,
                        keep_page_url=has_video,
                    )
                    return
                if not res.get("ok") or not res.get("path"):
                    err = (res.get("error") or "Download immagine non riuscito.").strip()
                    if res_kind in ("post", "page"):
                        if has_video:
                            self._keep_page_url_for_video(
                                page or url, kind=res_kind, video_only=True
                            )
                            return
                        self.show_internet_url_in_list(url, announce=False, fetch=False)
                        err = err + " L'indirizzo resta in elenco."
                    try:
                        self.txt_status_progress.SetValue(err)
                    except Exception:
                        pass
                    rtad_speak(err)
                    return
                image_url = (res.get("image_url") or "").strip()
                if has_video and res_kind in ("post", "page"):
                    self._keep_page_url_for_video(
                        page or url, kind=res_kind, image_count=1
                    )
                else:
                    self.show_shell_target_in_list(
                        res["path"],
                        announce=False,
                        source_url=page or image_url or url,
                    )
                    if self.current_matches:
                        item = self.current_matches[0]
                        item["image_url"] = image_url
                        item["page_url"] = page
                        item["post_text"] = found
                self.show_image_analysis(
                    res["path"],
                    "describe",
                    delete_after=False,
                    image_url=image_url,
                    page_url=page,
                    post_text=found,
                )

            wx.CallAfter(_done)

        threading.Thread(target=_work, daemon=True).start()
        return True

    def on_paste_path_from_clipboard(self, event=None):
        """Strumenti / Incolla… / Ctrl+Alt+V: file, percorso o testo di un messaggio."""
        paths = paths_from_windows_clipboard()
        real = [p for p in paths if os.path.isfile(p) or os.path.isdir(p)]
        if real:
            paths = real
        elif self.show_pasted_message_in_list(clipboard_unicode_text()):
            return
        if not paths:
            msg = (
                "Negli Appunti non c’è un file, un percorso o un messaggio. "
                "In Esplora seleziona un file e premi Ctrl+C, copia il percorso, "
                "oppure copia il testo del messaggio."
            )
            try:
                self.txt_status_progress.SetValue(msg)
            except Exception:
                pass
            rtad_speak(msg)
            return
        if len(paths) == 1:
            one = paths[0]
            if isinstance(one, str) and one.lower().startswith(("http://", "https://")):
                if self._open_course_page_url(one):
                    return
                if self._open_av_from_pasted_url(one):
                    return
                if self._open_image_from_pasted_url(one):
                    return
            self.apply_search_path(one, offer_open=os.path.isfile(one))
        else:
            self.apply_search_path(paths, offer_open=False)

    def on_take_screenshot(self, event):
        try:
            screen = wx.ScreenDC()
            size = screen.GetSize()
            bmp = wx.Bitmap(size.width, size.height)
            mem = wx.MemoryDC(bmp)
            mem.Blit(0, 0, size.width, size.height, screen, 0, 0)
            mem.SelectObject(wx.NullBitmap)

            pictures_dir = os.path.expanduser("~\\Pictures\\Catture di schermata")
            if not os.path.exists(pictures_dir):
                pictures_dir = os.path.expanduser("~\\OneDrive\\Immagini\\Catture di schermata")
                if not os.path.exists(pictures_dir):
                    os.makedirs(pictures_dir, exist_ok=True)

            filename = f"Screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            full_path = os.path.join(pictures_dir, filename)
            bmp.SaveFile(full_path, wx.BITMAP_TYPE_PNG)
            rtad_speak("Screenshot salvato con successo in Catture di schermata.")
        except Exception:
            rtad_speak("Impossibile salvare lo screenshot.")

    def _write_results_export_txt(self, export_file):
        """Scrive l'elenco risultati in testo (export manuale e auto-salvataggio)."""
        with open(export_file, "w", encoding="utf-8") as f:
            f.write(f"=== {APP_TITLE} v{APP_VERSION} - Risultati Ricerca ===\n")
            f.write(f"Data: {datetime.datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
            f.write(f"Parola cercata: {self.current_query}\n")
            f.write(f"Totale risultati: {len(self.current_matches)}\n\n")
            for idx, item in enumerate(self.current_matches, 1):
                loc = f" [{item.get('location_info', '')}]" if item.get("location_info") else ""
                f.write(f"{idx}. {item['file_name']}{loc}\n    Percorso: {item['file_path']}\n")
                if item.get("snippet"):
                    f.write(f"    Estratto: {item['snippet']}\n")
                f.write("-" * 50 + "\n")

    def _auto_save_results_if_enabled(self):
        """A fine ricerca completa: salva elenco se l'opzione è attiva. Ritorna il path o ''."""
        if self._stop_search or not load_auto_save_results_preference():
            return ""
        dest_dir = load_last_export_dir() or get_dynamic_desktop_path()
        if not dest_dir or not os.path.isdir(dest_dir):
            dest_dir = get_dynamic_desktop_path()
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
        qstem = _safe_filename_stem(
            self.current_query or "ricerca", fallback="ricerca", max_len=40
        )
        path = os.path.join(dest_dir, f"RTAD_risultati_{stamp}_{qstem}.txt")
        if os.path.exists(path):
            stamp2 = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            path = os.path.join(dest_dir, f"RTAD_risultati_{stamp2}_{qstem}.txt")
        try:
            self._write_results_export_txt(path)
            save_last_export_dir(path)
            return path
        except Exception:
            return ""

    def _write_results_export_file(self, export_file, kind):
        if kind == "csv":
            with open(export_file, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(["Numero", "Nome File", "Percorso", "Informazione Posizione", "Estratto"])
                for idx, item in enumerate(self.current_matches, 1):
                    writer.writerow([
                        idx,
                        item["file_name"],
                        item["file_path"],
                        item.get("location_info", ""),
                        item.get("snippet", ""),
                    ])
            return
        if kind == "html":
            with open(export_file, "w", encoding="utf-8") as f:
                f.write("<!DOCTYPE html><html lang='it'><head><meta charset='utf-8'><title>Risultati Ricerca</title></head><body>\n")
                f.write(f"<h1>Risultati Ricerca - {APP_TITLE}</h1>\n")
                f.write(f"<p>Parola cercata: <strong>{self.current_query}</strong></p>\n")
                f.write(f"<p>Totale risultati trovati: <strong>{len(self.current_matches)}</strong></p><hr>\n")
                for idx, item in enumerate(self.current_matches, 1):
                    f.write(f"<h2>{idx}. {item['file_name']}</h2>\n<ul>\n")
                    f.write(f"<li><strong>Percorso Completo:</strong> {item['file_path']}</li>\n")
                    if item.get("location_info"):
                        f.write(f"<li><strong>Posizione:</strong> {item['location_info']}</li>\n")
                    if item.get("snippet"):
                        f.write(f"<li><strong>Estratto:</strong> {item['snippet']}</li>\n")
                    f.write("</ul>\n<hr>\n")
                f.write("</body></html>")
            return
        self._write_results_export_txt(export_file)

    def on_export_results(self, event):
        if not self.current_matches:
            rtad_speak("Nessun risultato da esportare.")
            return
        dlg = ExportResultsDialog(
            self,
            _export_origin_dir(self),
            _export_default_stem(self.current_query),
            load_export_formats(),
            rtad_speak,
        )
        try:
            if dlg.ShowModal() != wx.ID_OK or not dlg.result():
                self.txt_status_progress.SetValue("Esportazione annullata.")
                rtad_speak("Esportazione annullata.")
                return
            keys, folder, stem = dlg.result()
        finally:
            dlg.Destroy()
        written = []
        failed = []
        for key in keys:
            path = os.path.join(folder, stem + "." + key)
            try:
                self._write_results_export_file(path, key)
                written.append(key)
            except Exception:
                failed.append(key)
        if written:
            save_last_export_dir(folder)
            save_export_formats(keys)
        if written and not failed:
            msg = _export_done_sentence(written, folder)
        elif written:
            msg = (
                _export_done_sentence(written, folder)
                + " Non scritto: "
                + _export_kind_phrase(failed)
                + "."
            )
        else:
            msg = "Errore durante l'esportazione dei risultati."
        self.txt_status_progress.SetValue(msg)
        rtad_speak(msg)

    def on_print_results(self, event):
        total_matches = len(self.current_matches)
        if total_matches == 0:
            rtad_speak("Nessun risultato da stampare.")
            return

        dlg = wx.TextEntryDialog(
            self,
            f"Hai trovato {total_matches} risultati.\nQuanti vuoi stamparne partendo dal primo?\n(Lascia vuoto e premi Invio per stamparli tutti)",
            "Opzioni di Stampa"
        )
        
        if dlg.ShowModal() == wx.ID_OK:
            val = dlg.GetValue().strip()
            limit = total_matches
            if val.isdigit():
                limit = int(val)
                if limit <= 0:
                    limit = total_matches
                elif limit > total_matches:
                    limit = total_matches
            
            dlg.Destroy()
            
            temp_print_path = os.path.join(CONFIG_DIR, "stampa_temporanea.txt")
            try:
                with open(temp_print_path, "w", encoding="utf-8") as f:
                    f.write(f"=== {APP_TITLE} - Risultati Ricerca ===\n")
                    f.write(f"Data Stampa: {datetime.datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
                    f.write(f"Parola cercata: {self.current_query}\n")
                    f.write(f"Risultati stampati: {limit} di {total_matches}\n\n")
                    
                    for idx, item in enumerate(self.current_matches[:limit], 1):
                        loc = f" [{item.get('location_info', '')}]" if item.get("location_info") else ""
                        f.write(f"{idx}. {item['file_name']}{loc}\n    Percorso: {item['file_path']}\n")
                        if item.get("snippet"):
                            f.write(f"    Estratto: {item['snippet']}\n")
                        f.write("-" * 40 + "\n")
                
                notepad_path = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "System32", "notepad.exe")
                if not os.path.exists(notepad_path):
                    notepad_path = "notepad.exe"
                    
                subprocess.Popen([notepad_path, "/p", temp_print_path])
                
                if limit == total_matches:
                    rtad_speak("Inviati tutti i risultati alla stampante predefinita.")
                else:
                    rtad_speak(f"Inviati i primi {limit} risultati alla stampante predefinita.")
            except Exception:
                rtad_speak("Impossibile stampare. Assicurati di avere una stampante configurata.")
        else:
            dlg.Destroy()
            rtad_speak("Stampa annullata.")


    def speak_selected_preview(self):
        sel = self.lst_results.GetSelection()
        if sel == wx.NOT_FOUND:
            rtad_speak("Nessun elemento selezionato nella lista.")
            return
        if sel not in self.file_map:
            rtad_speak(self.lst_results.GetString(sel))
            return
        item = self.file_map[sel]
        snippet = item.get("snippet", "")
        loc = item.get("location_info", "")
        if snippet:
            rtad_speak(f"{loc}: {snippet}")
        else:
            rtad_speak(f"{item['file_name']} - Nessuna anteprima di testo disponibile.")

    def start_search_thread(self):
        query = self.txt_query.GetValue().strip()
        target_input = self.txt_path.GetValue().strip()
        filter_mode = self.combo_filter.GetSelection()
        # URL YouTube/social nel percorso: non è una cartella → hub, non ricerca file
        low_path = target_input.lower()
        if low_path.startswith("http://") or low_path.startswith("https://"):
            is_media_page = False
            try:
                if rtad_media is not None:
                    is_media_page = bool(rtad_media.is_page_media_url(target_input))
            except Exception:
                is_media_page = False
            if filter_mode == 2 or is_media_page:
                self.show_internet_url_in_list(target_input, fetch=False)
                rtad_speak(
                    "Questo URL non va nel percorso di ricerca. "
                    "Apro l'hub analisi audio/video."
                )
                self.open_media_hub_dialog(
                    initial_url=target_input, clear_source=True
                )
                return
            self.show_internet_url_in_list(target_input)
            return
        custom_ext = self.txt_custom_ext.GetValue().strip().lower()
        if not custom_ext.startswith(".") and custom_ext:
            custom_ext = "." + custom_ext
        include_feed_raw = bool(self.chk_feed_raw.GetValue())
        include_ocr = bool(self.chk_ocr.GetValue())
        try:
            save_include_ocr_preference(include_ocr)
        except Exception:
            pass
        include_visual = bool(
            getattr(self, "chk_visual", None) and self.chk_visual.GetValue()
        )
        try:
            save_include_visual_preference(include_visual)
        except Exception:
            pass
        include_zip = bool(self.chk_zip.GetValue())
        try:
            save_include_zip_preference(include_zip)
        except Exception:
            pass
        try:
            eng = ocr_engine_from_choice_index(self.choice_ocr_engine.GetSelection())
            if eng == "google" or include_visual:
                save_google_vision_api_key(load_google_vision_api_key())
            save_ocr_engine_preference(eng)
        except Exception:
            pass

        if not query:
            if include_ocr and filter_mode in (0, 1):
                rtad_speak(
                    "Nessun testo di ricerca: OCR completo sulle immagini del percorso. "
                    "Poi puoi usare Copia Testo o Salva Immagine sul risultato."
                )
            elif filter_mode in (1, 2, 3, 4):
                tipo = FILTER_MODE_LABELS[filter_mode] if filter_mode < len(FILTER_MODE_LABELS) else "tipo scelto"
                rtad_speak(
                    f"Nessun testo di ricerca: elenco dei file ({tipo}) "
                    f"nella cartella indicata. Poi puoi aprirli o analizzarli dal menu."
                )
            else:
                rtad_speak(
                    "Inserire un testo da cercare, oppure scegli un tipo di file "
                    "(documenti, immagini…) per elencarli, oppure attiva OCR "
                    "per leggere tutte le immagini senza parola chiave."
                )
                return

        self._stop_search = False
        if query:
            self.current_query = query
        elif include_ocr and filter_mode in (0, 1):
            self.current_query = "(OCR completo)"
        else:
            self.current_query = "(Elenco per tipo)"
        self.current_percent = 0
        self.scanned_count = 0
        self.live_matches_count = 0
        self.last_feed_raw_occurrences = 0
        self.last_video_ts_hits = []
        save_last_path(target_input)
        if query:
            add_query_to_history(query)
        add_path_to_history(target_input)
        self.update_history_menu()

        try:
            # ChangeValue non genera EVT_TEXT (evita lista vuota → «sconosciuto»)
            self.txt_filter.ChangeValue("")
        except Exception:
            try:
                self.txt_filter.SetValue("")
            except Exception:
                pass
        self._results_ready = False
        self.lst_results.Clear()
        # Evita che NVDA dica "sconosciuto" sulla lista vuota durante la scansione
        self.lst_results.Append("Ricerca in corso... attendere prego.")
        self.file_map.clear()
        self._release_listed_url_media()
        self.current_matches = []
        self.gauge.SetValue(0)
        if include_ocr and not query and filter_mode in (0, 1):
            self.txt_status_progress.SetValue("OCR completo sulle immagini: 0%...")
        elif not query and filter_mode in (1, 2, 3, 4):
            self.txt_status_progress.SetValue("Elenco file per tipo: 0%...")
        elif include_ocr or include_visual:
            bits = []
            if include_ocr:
                bits.append("OCR")
            if include_visual:
                bits.append("visivo")
            self.txt_status_progress.SetValue(
                f"Ricerca in corso ({'+'.join(bits)}): 0%..."
            )
        else:
            self.txt_status_progress.SetValue("Ricerca in corso: 0%...")
        
        self.btn_search.Disable()
        self.btn_cancel.Enable()

        if include_ocr and not query and filter_mode in (0, 1):
            rtad_speak("OCR completo avviato sulle immagini.")
        elif not query and filter_mode in (1, 2, 3, 4):
            rtad_speak("Elenco file per tipo avviato.")
        elif include_ocr or include_visual:
            extras = []
            if include_ocr:
                extras.append("OCR")
            if include_visual:
                extras.append("contenuto visivo")
            rtad_speak(
                f"Ricerca avviata per '{query}', con {' e '.join(extras)}."
            )
        else:
            rtad_speak(f"Ricerca avviata per '{query}'.")
        
        # --- INIZIO EARCONS NVDA (Avvio) ---
        if tones:
            try:
                wx.CallLater(100, lambda: tones.beep(800, 150))
            except Exception:
                pass
        # --- FINE EARCONS ---

        targets = normalize_search_targets(target_input)
        threading.Thread(
            target=self.run_search,
            args=(
                query, targets, filter_mode, custom_ext,
                include_feed_raw, include_ocr, include_zip, include_visual,
            ),
            daemon=True,
        ).start()

    def run_search(
        self,
        query,
        targets,
        filter_mode,
        custom_ext,
        include_feed_raw=False,
        include_ocr=False,
        include_zip=False,
        include_visual=False,
    ):
        raw_matches = []
        ignored = [
            "$recycle.bin",
            "system volume information",
            "appdata\\local\\temp",
            "appdata\\roaming\\rtad_standalone",
            "appdata\\roaming\\cursor",
            "appdata\\roaming\\code",
            "rtad_data",
            "\\windows\\winsxs",
            "\\windows\\installer",
            "\\windows\\servicing",
            "\\windows\\logs",
            "\\windows\\panther",
        ]

        norm_query = normalize_search_text(query) if query else ""
        terms = norm_query.split() if norm_query else []
        # Glossario attivo → anche la ricerca nei .rtad.txt (Vlahović ↔ Woltemade)
        try:
            sync_transcript_glossary_to_media()
        except Exception:
            pass
        ocr_dump_all = bool(include_ocr and not terms and filter_mode in (0, 1))
        list_files_only = bool(
            not terms and not ocr_dump_all and filter_mode in (1, 2, 3, 4)
        )
        img_exts = list(IMG_EXTS)
        media_exts = list(MEDIA_EXTS)
        doc_exts = list(DOC_EXTS)
        feed_file_exts = {".rss", ".xml", ".atom"}
        # B0: con filtro Solo AV (o estensione media personalizzata) cerca nei
        # .rtad.txt già salvati accanto ai media, e anche negli orfani
        # (report salvato con altro nome / media assente). Su «Tutti» i
        # .rtad.txt sono già file di testo → evita doppioni.
        b0_wanted = filter_mode == 2 or (
            filter_mode == 4 and custom_ext in media_exts
        )
        b0_reported_sidecars = set()
        # Estensione personalizzata .pdf: scansiona anche allegati nelle caselle posta
        mail_pdf_only = filter_mode == 4 and custom_ext == ".pdf"

        file_list = []
        rss_sources = []
        opml_files = []
        walked_dirs = 0
        video_ts_hits = []

        wx.CallAfter(
            self.txt_status_progress.SetValue,
            "Indicizzazione cartelle in corso… (Alt+P per lo stato)",
        )

        missing_targets = []
        for folder in targets:
            if self._stop_search:
                break
            if folder.startswith("http://") or folder.startswith("https://"):
                rss_sources.append(folder)
                continue

            if not os.path.exists(folder):
                missing_targets.append(folder)
                continue

            if os.path.isfile(folder):
                ext = os.path.splitext(folder)[1].lower()
                if is_rtad_noise_file(folder):
                    continue
                if _remember_video_ts_file(folder, video_ts_hits):
                    continue
                if ext == ".opml":
                    opml_files.append(os.path.normpath(folder))
                elif ext in feed_file_exts:
                    rss_sources.append(os.path.normpath(folder))
                else:
                    file_list.append(os.path.normpath(folder))
                continue

            for root, dirs, files in os.walk(folder):
                if self._stop_search:
                    break
                dirs[:] = [
                    d for d in dirs
                    if not any(ign in os.path.join(root, d).lower() for ign in ignored)
                ]
                root_lower = root.lower()
                if any(ign in root_lower for ign in ignored):
                    continue
                if _walk_skips_video_ts(root, dirs, video_ts_hits):
                    continue
                walked_dirs += 1
                if walked_dirs == 1 or walked_dirs % 25 == 0:
                    wx.CallAfter(
                        self.txt_status_progress.SetValue,
                        f"Indicizzazione… {walked_dirs} cartelle, {len(file_list)} file in coda",
                    )

                for file in files:
                    ext = os.path.splitext(file)[1].lower()
                    full = os.path.normpath(os.path.join(root, file))
                    if is_thunderbird_junk_file(full):
                        continue
                    if is_rtad_noise_file(full):
                        continue
                    is_tb = is_thunderbird_mail_container(full)
                    # Filtro .pdf: le caselle posta/.eml/.mbox non hanno estensione .pdf,
                    # ma contengono allegati PDF — includile comunque.
                    mail_for_pdf = (
                        custom_ext == ".pdf"
                        and (is_tb or ext in (".eml", ".mbox", ".mbx"))
                    )

                    is_rtad_sidecar = (file or "").lower().endswith(".rtad.txt")
                    if filter_mode == 1 and ext not in img_exts:
                        continue
                    elif filter_mode == 2 and ext not in media_exts:
                        # P1: Solo AV include anche .rtad.txt orfani (B0)
                        if not (b0_wanted and is_rtad_sidecar):
                            continue
                    elif filter_mode == 3 and ext not in doc_exts and not is_tb:
                        if not (include_zip and ext == ".zip"):
                            continue
                    elif filter_mode == 4 and ext != custom_ext and not mail_for_pdf:
                        # Estensione media: anche .rtad.txt orfani per B0
                        if not (b0_wanted and is_rtad_sidecar):
                            continue
                    elif ocr_dump_all and filter_mode == 0 and ext not in img_exts:
                        continue

                    if ext == ".opml":
                        opml_files.append(full)
                    elif ext in feed_file_exts and not is_thunderbird_feeds_path(full):
                        rss_sources.append(full)
                    else:
                        file_list.append(full)

        for opml_path in opml_files:
            if self._stop_search:
                break
            for url in parse_opml_urls(opml_path):
                if url not in rss_sources:
                    rss_sources.append(url)

        wx.CallAfter(
            self.txt_status_progress.SetValue,
            f"Scansione contenuti: {len(file_list)} file…",
        )
        work_units = len(file_list) + len(rss_sources)
        if work_units <= 0:
            work_units = 1
        units_done = 0
        last_spoken_percent = -1
        feed_raw_total = 0
        skipped_large_files = 0
        mail_messages_scanned = 0
        pdf_attachment_hits = 0
        pdf_attachment_empty = 0
        pdf_attachment_seen = 0
        if rtad_ocr is not None:
            try:
                rtad_ocr.reset_stats()
            except Exception:
                pass
        ocr_unavailable_announced = False

        def bump_progress():
            nonlocal units_done, last_spoken_percent
            units_done += 1
            self.scanned_count = units_done
            self.live_matches_count = len(raw_matches)
            percent = int((units_done / work_units) * 100)
            if percent > 100:
                percent = 100
            self.current_percent = percent
            if percent % 5 == 0 and percent != last_spoken_percent:
                last_spoken_percent = percent
                wx.CallAfter(self.update_progress, percent, units_done, work_units, len(raw_matches))

        missing_feedparser_announced = False
        for source in rss_sources:
            if self._stop_search:
                break
            if feedparser is None:
                if not missing_feedparser_announced:
                    missing_feedparser_announced = True
                    wx.CallAfter(
                        rtad_speak,
                        "Modulo feedparser non installato: ricerca RSS non disponibile.",
                    )
                bump_progress()
                continue
            try:
                raw_matches.extend(search_online_or_local_feed(source, terms))
            except Exception:
                pass
            bump_progress()

        # === Scansione file locali (+ arrivi dell'ultimo minuto a fine coda) ===
        file_queue = list(file_list)
        seen_local_files = set(file_queue)
        queue_i = 0
        late_pass_done = False
        late_arrivals_count = 0

        while not self._stop_search:
            if queue_i >= len(file_queue):
                if late_pass_done:
                    break
                late_pass_done = True
                late_new = []
                for folder in targets:
                    if self._stop_search:
                        break
                    if folder.startswith("http://") or folder.startswith("https://"):
                        continue
                    if not os.path.exists(folder):
                        continue
                    if os.path.isfile(folder):
                        full = os.path.normpath(folder)
                        if full in seen_local_files or is_rtad_noise_file(full):
                            continue
                        if _remember_video_ts_file(full, video_ts_hits):
                            continue
                        ext = os.path.splitext(full)[1].lower()
                        is_tb = is_thunderbird_mail_container(full)
                        mail_for_pdf = (
                            custom_ext == ".pdf"
                            and (is_tb or ext in (".eml", ".mbox", ".mbx"))
                        )
                        is_rtad_sidecar = full.lower().endswith(".rtad.txt")
                        if filter_mode == 1 and ext not in img_exts:
                            continue
                        elif filter_mode == 2 and ext not in media_exts:
                            if not (b0_wanted and is_rtad_sidecar):
                                continue
                        elif filter_mode == 3 and ext not in doc_exts and not is_tb:
                            if not (include_zip and ext == ".zip"):
                                continue
                        elif filter_mode == 4 and ext != custom_ext and not mail_for_pdf:
                            if not (b0_wanted and is_rtad_sidecar):
                                continue
                        elif ocr_dump_all and filter_mode == 0 and ext not in img_exts:
                            continue
                        if ext == ".opml" or (ext in feed_file_exts and not is_thunderbird_feeds_path(full)):
                            continue
                        late_new.append(full)
                        continue
                    for root, dirs, files in os.walk(folder):
                        if self._stop_search:
                            break
                        dirs[:] = [
                            d for d in dirs
                            if not any(ign in os.path.join(root, d).lower() for ign in ignored)
                        ]
                        if any(ign in root.lower() for ign in ignored):
                            continue
                        if _walk_skips_video_ts(root, dirs, video_ts_hits):
                            continue
                        for file in files:
                            ext = os.path.splitext(file)[1].lower()
                            full = os.path.normpath(os.path.join(root, file))
                            if full in seen_local_files:
                                continue
                            if is_thunderbird_junk_file(full) or is_rtad_noise_file(full):
                                continue
                            is_tb = is_thunderbird_mail_container(full)
                            mail_for_pdf = (
                                custom_ext == ".pdf"
                                and (is_tb or ext in (".eml", ".mbox", ".mbx"))
                            )
                            is_rtad_sidecar = (file or "").lower().endswith(".rtad.txt")
                            if filter_mode == 1 and ext not in img_exts:
                                continue
                            elif filter_mode == 2 and ext not in media_exts:
                                if not (b0_wanted and is_rtad_sidecar):
                                    continue
                            elif filter_mode == 3 and ext not in doc_exts and not is_tb:
                                if not (include_zip and ext == ".zip"):
                                    continue
                            elif filter_mode == 4 and ext != custom_ext and not mail_for_pdf:
                                if not (b0_wanted and is_rtad_sidecar):
                                    continue
                            elif ocr_dump_all and filter_mode == 0 and ext not in img_exts:
                                continue
                            if ext == ".opml":
                                continue
                            if ext in feed_file_exts and not is_thunderbird_feeds_path(full):
                                continue
                            late_new.append(full)
                if late_new:
                    late_arrivals_count = len(late_new)
                    work_units += late_arrivals_count
                    file_queue.extend(late_new)
                    seen_local_files.update(late_new)
                    logging.info(
                        f"Arrivi dell'ultimo minuto: {late_arrivals_count} file aggiunti in coda"
                    )
                    wx.CallAfter(
                        self.txt_status_progress.SetValue,
                        f"Arrivi dell'ultimo minuto: {late_arrivals_count} file nuovi…",
                    )
                    wx.CallAfter(
                        rtad_speak,
                        f"Trovati {late_arrivals_count} file aggiunti durante la ricerca. Li esamino.",
                    )
                continue

            file_path = file_queue[queue_i]
            queue_i += 1
            file_name = os.path.basename(file_path)
            ext = os.path.splitext(file_name)[1].lower()
            is_feed = is_thunderbird_feeds_path(file_path)
            prefix = f"[{ext.replace('.', '').upper()}]" if ext else "[FILE]"

            try:
                mtime = os.path.getmtime(file_path)
            except Exception:
                mtime = 0
            file_date_label = format_file_date_label(mtime)
            file_date_suffix = f" {file_date_label}" if file_date_label else ""

            if list_files_only:
                try:
                    sz = os.path.getsize(file_path)
                except Exception:
                    sz = 0
                if sz >= 1024 * 1024:
                    size_s = f"{sz / (1024 * 1024):.1f} MB"
                elif sz >= 1024:
                    size_s = f"{sz / 1024:.0f} KB"
                else:
                    size_s = f"{sz} byte"
                raw_matches.append({
                    "file_path": file_path,
                    "file_name": file_name,
                    "prefix": "[ELENCO]",
                    "mtime": mtime,
                    "line_number": None,
                    "paragraph_index": None,
                    "location_info": f"Elenco per tipo{file_date_suffix}",
                    "snippet": f"{(ext or 'file').lstrip('.').upper() or 'FILE'} · {size_s}",
                })
                bump_progress()
                continue

            try:
                name_matched = text_matches_terms(file_name, terms)
                found_in_content = False
                img_ocr_text = ""
                allow_content = content_scan_allowed(file_path)
                is_rtad_sidecar = (file_name or "").lower().endswith(".rtad.txt")
                # B0: i video grandi non vanno letti, ma il sidecar .rtad.txt sì
                b0_candidate = bool(
                    b0_wanted
                    and terms
                    and ext in media_exts
                    and rtad_media is not None
                )
                # P1 orfani: .rtad.txt in coda Solo AV (nome diverso dal media / media assente)
                if (
                    b0_wanted
                    and terms
                    and is_rtad_sidecar
                    and rtad_media is not None
                    and hasattr(rtad_media, "search_rtad_txt_file")
                ):
                    side_key = os.path.normcase(os.path.normpath(file_path))
                    if side_key not in b0_reported_sidecars:
                        try:
                            orphan_hits = rtad_media.search_rtad_txt_file(
                                file_path,
                                terms,
                                text_matches_fn=text_matches_terms,
                            )
                        except Exception as e:
                            logging.debug(f"B0 orfano fallito su {file_path}: {e}")
                            orphan_hits = []
                        for h in orphan_hits or []:
                            loc = h.get("location_label") or "Report media"
                            raw_matches.append({
                                "file_path": file_path,
                                "file_name": file_name,
                                "prefix": "[AV]",
                                "mtime": mtime,
                                "line_number": h.get("line_number"),
                                "paragraph_index": None,
                                "location_info": f"{loc}{file_date_suffix}",
                                "snippet": h.get("snippet") or "",
                            })
                            found_in_content = True
                        if found_in_content:
                            b0_reported_sidecars.add(side_key)
                    if name_matched and not found_in_content:
                        raw_matches.append({
                            "file_path": file_path,
                            "file_name": file_name,
                            "prefix": "[AV]",
                            "mtime": mtime,
                            "line_number": None,
                            "paragraph_index": None,
                            "location_info": f"Nome File{file_date_suffix}",
                            "snippet": f"Corrispondenza: '{file_name}'",
                        })
                    bump_progress()
                    continue
                if not allow_content and not name_matched and not b0_candidate:
                    # Le caselle di posta non arrivano qui (content_scan_allowed=True)
                    skipped_large_files += 1
                    logging.info(
                        f"File troppo grande per scansione contenuto "
                        f"({safe_file_size(file_path)} byte): {file_path}"
                    )
                    bump_progress()
                    continue
                if not allow_content and not b0_candidate:
                    skipped_large_files += 1
                    logging.info(
                        f"File troppo grande per scansione contenuto "
                        f"({safe_file_size(file_path)} byte): {file_path}"
                    )

                if ext in img_exts and allow_content:
                    ocr_match = False
                    visual_match = False
                    img_text = ""
                    vis_labels = []
                    if include_ocr and rtad_ocr is not None:
                        if not rtad_ocr.engine_available():
                            if not ocr_unavailable_announced:
                                ocr_unavailable_announced = True
                                wx.CallAfter(
                                    rtad_speak,
                                    rtad_ocr.engine_status_message(),
                                )
                        else:
                            img_text = rtad_ocr.ocr_image_file(
                                file_path,
                                should_abort=lambda: self._stop_search,
                                hint_terms=terms or None,
                            )
                            img_ocr_text = img_text or ""
                            if ocr_dump_all:
                                ocr_match = bool((img_text or "").strip())
                            else:
                                try:
                                    ocr_match = rtad_ocr.ocr_text_matches_terms(img_text, terms)
                                except Exception:
                                    ocr_match = text_matches_terms(img_text, terms)
                    if (
                        include_visual
                        and terms
                        and not ocr_dump_all
                        and rtad_ocr is not None
                        and hasattr(rtad_ocr, "get_image_label_strings")
                        and not self._stop_search
                    ):
                        try:
                            if not rtad_ocr.has_google_api_key():
                                gkey = load_google_vision_api_key()
                                if gkey:
                                    rtad_ocr.set_google_api_key(gkey)
                            vis_labels = rtad_ocr.get_image_label_strings(
                                file_path,
                                should_abort=lambda: self._stop_search,
                            ) or []
                            visual_match = rtad_ocr.visual_labels_match_terms(
                                vis_labels, terms
                            )
                        except Exception as e:
                            logging.debug(f"Analisi visiva fallita su {file_path}: {e}")
                            visual_match = False
                    if ocr_match or visual_match:
                        if ocr_match:
                            if ocr_dump_all:
                                try:
                                    snip = rtad_ocr.ocr_text_for_clipboard(img_text) or img_text
                                except Exception:
                                    snip = img_text
                                snip = " ".join((snip or "").split())[:200] or file_name
                            else:
                                snip = (
                                    rtad_ocr.snippet_from_ocr_text(img_text, terms)
                                    if img_text and rtad_ocr is not None
                                    else ""
                                ) or query
                            loc = (
                                f"OCR completo{file_date_suffix}"
                                if ocr_dump_all
                                else (
                                    f"Testo OCR + contenuto visivo{file_date_suffix}"
                                    if visual_match
                                    else f"Testo OCR{file_date_suffix}"
                                )
                            )
                            prefix_img = "[IMG-OCR]"
                        else:
                            shown = []
                            for L in vis_labels:
                                if L and L not in shown:
                                    shown.append(L)
                                if len(shown) >= 6:
                                    break
                            snip = ", ".join(shown) if shown else query
                            loc = f"Contenuto visivo{file_date_suffix}"
                            prefix_img = "[IMG-VIS]"
                        raw_matches.append({
                            "file_path": file_path,
                            "file_name": file_name,
                            "prefix": prefix_img,
                            "mtime": mtime,
                            "line_number": None,
                            "location_info": loc,
                            "snippet": snip,
                            "ocr_text": img_text or "",
                            "visual_labels": vis_labels,
                        })
                        found_in_content = True

                elif is_feed and allow_content:
                    if is_thunderbird_junk_file(file_path):
                        bump_progress()
                        continue
                    feed_hits, raw_occ = search_thunderbird_feed_file(
                        file_path, terms, mtime, include_raw_lines=include_feed_raw
                    )
                    feed_raw_total += raw_occ
                    if feed_hits:
                        raw_matches.extend(feed_hits)
                        found_in_content = True

                elif allow_content and (ext in [".mbox", ".mbx"] or (is_thunderbird_mail_container(file_path) and not is_feed)):
                    # Come Standalone: un risultato per messaggio (prima riga body o intestazione)
                    try:
                        for msg_idx, msg in iter_mbox_like_messages(
                            file_path,
                            prefer_from_split=True,
                            should_abort=lambda: self._stop_search,
                        ):
                            if self._stop_search:
                                break
                            mail_messages_scanned += 1
                            subject = decode_email_header(str(msg.get("subject", "")))
                            sender = decode_email_header(str(msg.get("from", "")))
                            msg_ts = message_date_timestamp(msg, fallback=mtime)
                            date_label = format_email_date_label(msg, fallback_ts=msg_ts)
                            date_suffix = f" {date_label}" if date_label else ""
                            msg_found = False
                            # Con filtro solo .pdf: non cercare in corpo/oggetto, solo allegati PDF
                            if not mail_pdf_only:
                                body = get_clean_email_text(msg)
                                if body:
                                    lines = body.split("\n")
                                    for line_idx, line in enumerate(lines):
                                        if text_matches_terms(line, terms):
                                            start_i = max(0, line_idx - 1)
                                            end_i = min(len(lines), line_idx + 2)
                                            snip = " ".join(
                                                [l.strip() for l in lines[start_i:end_i]]
                                            ).strip()
                                            raw_matches.append({
                                                "file_path": file_path,
                                                "file_name": file_name,
                                                "prefix": "[MBOX]",
                                                "mtime": msg_ts,
                                                "line_number": msg_idx,
                                                "location_info": f"Testo Msg {msg_idx + 1}{date_suffix}",
                                                "snippet": snip[:200],
                                                "viewer_text": _format_email_viewer_text(msg),
                                            })
                                            found_in_content = True
                                            msg_found = True
                                            break
                                if not msg_found and (
                                    text_matches_terms(subject, terms)
                                    or text_matches_terms(sender, terms)
                                ):
                                    raw_matches.append({
                                        "file_path": file_path,
                                        "file_name": file_name,
                                        "prefix": "[MBOX]",
                                        "mtime": msg_ts,
                                        "line_number": msg_idx,
                                        "location_info": f"Oggetto Msg {msg_idx + 1}{date_suffix}",
                                        "snippet": f"Trovato nell'intestazione: {subject} da {sender}",
                                        "viewer_text": _format_email_viewer_text(msg),
                                    })
                                    found_in_content = True
                                    msg_found = True
                            if not msg_found:
                                for att_name, pdf_raw, att_meta in iter_pdf_attachments(msg):
                                    if self._stop_search:
                                        break
                                    pdf_attachment_seen += 1
                                    if att_meta.get("empty"):
                                        pdf_attachment_empty += 1
                                        if text_matches_terms(att_name, terms):
                                            raw_matches.append({
                                                "file_path": file_path,
                                                "file_name": file_name,
                                                "prefix": "[MBOX]",
                                                "mtime": msg_ts,
                                                "line_number": msg_idx,
                                                "location_info": f"Allegato PDF (non scaricato) Msg {msg_idx + 1}{date_suffix}",
                                                "snippet": f"nome allegato (corpo assente in locale): {att_name}",
                                                "viewer_text": _format_email_viewer_text(msg),
                                            })
                                            found_in_content = True
                                            msg_found = True
                                            pdf_attachment_hits += 1
                                            break
                                        continue
                                    hit = match_pdf_attachment_hit(
                                        terms,
                                        att_name,
                                        pdf_raw,
                                        deadline=time.monotonic() + FILE_CONTENT_SOFT_TIMEOUT_PDF_SEC,
                                    )
                                    if not hit:
                                        continue
                                    snip, via = hit
                                    cached_pdf = cache_extracted_pdf_attachment(
                                        pdf_raw, att_name, f"{file_name}-{msg_idx}"
                                    )
                                    raw_matches.append({
                                        "file_path": file_path,
                                        "file_name": file_name,
                                        "prefix": "[MBOX]",
                                        "mtime": msg_ts,
                                        "line_number": msg_idx,
                                        "location_info": f"Allegato PDF Msg {msg_idx + 1}{date_suffix}",
                                        "snippet": f"{via}: {snip}",
                                        "viewer_text": _format_email_viewer_text(msg),
                                        "attachment_name": att_name or "allegato.pdf",
                                        "attachment_export_path": cached_pdf,
                                    })
                                    found_in_content = True
                                    msg_found = True
                                    pdf_attachment_hits += 1
                                    break
                    except Exception:
                        pass

                elif ext == ".eml" and allow_content:
                    # Come Standalone: parse email, un risultato per file (non ogni riga grezza)
                    try:
                        try:
                            with open(file_path, "rb") as f:
                                raw_eml = f.read(MAX_EML_READ_BYTES)
                            try:
                                msg = email.message_from_bytes(raw_eml, policy=policy.default)
                            except Exception:
                                msg = email.message_from_string(
                                    raw_eml.decode("utf-8", errors="ignore"),
                                    policy=policy.default,
                                )
                        except Exception:
                            with open(file_path, "r", encoding="latin1", errors="ignore") as f:
                                msg = email.message_from_file(f, policy=policy.default)

                        subject = decode_email_header(str(msg.get("subject", "")))
                        sender = decode_email_header(str(msg.get("from", "")))
                        msg_ts = message_date_timestamp(msg, fallback=mtime)
                        date_label = format_email_date_label(msg, fallback_ts=msg_ts)
                        date_suffix = f" {date_label}" if date_label else ""

                        if not mail_pdf_only:
                            body = get_clean_email_text(msg)
                            if body:
                                lines = body.split("\n")
                                for line_idx, line in enumerate(lines):
                                    if text_matches_terms(line, terms):
                                        start_i = max(0, line_idx - 1)
                                        end_i = min(len(lines), line_idx + 2)
                                        snippet = " ".join(
                                            [l.strip() for l in lines[start_i:end_i]]
                                        ).strip()
                                        raw_matches.append({
                                            "file_path": file_path,
                                            "file_name": file_name,
                                            "prefix": prefix,
                                            "mtime": msg_ts,
                                            "line_number": line_idx + 1,
                                            "location_info": f"Testo Email{date_suffix}",
                                            "snippet": snippet,
                                            "viewer_text": _format_email_viewer_text(msg),
                                        })
                                        found_in_content = True
                                        break

                            if not found_in_content and (
                                text_matches_terms(subject, terms)
                                or text_matches_terms(sender, terms)
                            ):
                                raw_matches.append({
                                    "file_path": file_path,
                                    "file_name": file_name,
                                    "prefix": prefix,
                                    "mtime": msg_ts,
                                    "line_number": 1,
                                    "location_info": f"Intestazione Email{date_suffix}",
                                    "snippet": f"Trovato nell'intestazione: {subject} da {sender}",
                                    "viewer_text": _format_email_viewer_text(msg),
                                })
                                found_in_content = True

                        if not found_in_content:
                            for att_name, pdf_raw, att_meta in iter_pdf_attachments(msg):
                                pdf_attachment_seen += 1
                                if att_meta.get("empty"):
                                    pdf_attachment_empty += 1
                                    if text_matches_terms(att_name, terms):
                                        raw_matches.append({
                                            "file_path": file_path,
                                            "file_name": file_name,
                                            "prefix": prefix,
                                            "mtime": msg_ts,
                                            "line_number": 1,
                                            "location_info": f"Allegato PDF (non scaricato) Email{date_suffix}",
                                            "snippet": f"nome allegato (corpo assente in locale): {att_name}",
                                            "viewer_text": _format_email_viewer_text(msg),
                                        })
                                        found_in_content = True
                                        pdf_attachment_hits += 1
                                        break
                                    continue
                                hit = match_pdf_attachment_hit(
                                    terms,
                                    att_name,
                                    pdf_raw,
                                    deadline=time.monotonic() + FILE_CONTENT_SOFT_TIMEOUT_PDF_SEC,
                                )
                                if not hit:
                                    continue
                                snip, via = hit
                                cached_pdf = cache_extracted_pdf_attachment(
                                    pdf_raw, att_name, f"{file_name}-eml"
                                )
                                raw_matches.append({
                                    "file_path": file_path,
                                    "file_name": file_name,
                                    "prefix": prefix,
                                    "mtime": msg_ts,
                                    "line_number": 1,
                                    "location_info": f"Allegato PDF Email{date_suffix}",
                                    "snippet": f"{via}: {snip}",
                                    "viewer_text": _format_email_viewer_text(msg),
                                    "attachment_name": att_name or "allegato.pdf",
                                    "attachment_export_path": cached_pdf,
                                })
                                found_in_content = True
                                pdf_attachment_hits += 1
                                break
                    except Exception:
                        pass

                elif (ext in TEXT_LIKE_EXTS or ext == custom_ext) and allow_content:
                    try:
                        with open(file_path, "rb") as f:
                            raw_data = f.read()
                        if raw_data.startswith(b"\xff\xfe") or raw_data.startswith(b"\xfe\xff"):
                            text_data = raw_data.decode("utf-16", errors="ignore")
                        else:
                            try:
                                text_data = raw_data.decode("utf-8")
                            except UnicodeDecodeError:
                                text_data = raw_data.decode("latin1", errors="ignore")
                        text_data = text_data.replace("\x00", "")
                        if ext in (".html", ".htm"):
                            text_data = strip_html_to_text(text_data)
                        lines = text_data.split("\n")
                        use_glossary = bool(
                            (file_name or "").lower().endswith(".rtad.txt")
                            and rtad_media is not None
                            and hasattr(rtad_media, "text_matches_with_glossary")
                        )
                        for idx, line in enumerate(lines):
                            if use_glossary:
                                line_hit = rtad_media.text_matches_with_glossary(
                                    line, terms, text_matches_terms
                                )
                            else:
                                line_hit = text_matches_terms(line, terms)
                            if line_hit:
                                start_i = max(0, idx - 2)
                                end_i = min(len(lines), idx + 3)
                                snippet = "".join(lines[start_i:end_i]).strip()
                                loc_info = f"Riga {idx + 1}{file_date_suffix}"
                                if use_glossary:
                                    try:
                                        glossed_snip = rtad_media.apply_transcript_glossary(
                                            snippet
                                        )
                                        if glossed_snip != snippet:
                                            snippet = glossed_snip
                                            loc_info = (
                                                f"Riga {idx + 1} (glossario)"
                                                f"{file_date_suffix}"
                                            )
                                    except Exception:
                                        pass
                                raw_matches.append({
                                    "file_path": file_path,
                                    "file_name": file_name,
                                    "prefix": prefix,
                                    "mtime": mtime,
                                    "line_number": idx + 1,
                                    "location_info": loc_info,
                                    "snippet": snippet,
                                })
                                found_in_content = True
                    except Exception:
                        pass
                elif ext in [".docx", ".doc"] and allow_content:
                    magic = _read_file_magic(file_path, 4)
                    paragraphs = []
                    if ext == ".docx" or _is_ooxml_zip_magic(magic):
                        paragraphs, timed_out = run_with_timeout(
                            lambda: extract_paragraphs_from_docx(file_path),
                            FILE_CONTENT_SOFT_TIMEOUT_SEC,
                            default=[],
                        )
                        if timed_out:
                            paragraphs = []
                    found_doc = False
                    for idx, p_text in enumerate(paragraphs):
                        if text_matches_terms(p_text, terms):
                            found_doc = True
                            start_i = max(0, idx - 1)
                            end_i = min(len(paragraphs), idx + 2)
                            snippet = " \n".join(paragraphs[start_i:end_i])
                            raw_matches.append({
                                "file_path": file_path,
                                "file_name": file_name,
                                "prefix": prefix,
                                "mtime": mtime,
                                "line_number": None,
                                "paragraph_index": idx + 1,
                                "location_info": f"Paragrafo {idx + 1}{file_date_suffix}",
                                "snippet": snippet,
                            })
                            found_in_content = True
                    if not found_doc and ext == ".doc":
                        try:
                            with open(file_path, "rb") as f:
                                raw_data = normalize_search_text(f.read(4194304).decode("latin1", errors="ignore"))
                                if text_matches_terms(raw_data, terms):
                                    raw_matches.append({
                                        "file_path": file_path,
                                        "file_name": file_name,
                                        "prefix": prefix,
                                        "mtime": mtime,
                                        "line_number": None,
                                        "location_info": f"Documento Word{file_date_suffix}",
                                        "snippet": f"Trovato testo nel file Word: '{query}'.",
                                    })
                                    found_in_content = True
                        except Exception:
                            pass
                elif ext == ".xlsx" and allow_content:
                    rows, timed_out = run_with_timeout(
                        lambda: extract_rows_from_xlsx(file_path),
                        FILE_CONTENT_SOFT_TIMEOUT_SEC,
                        default=[],
                    )
                    if timed_out:
                        rows = []
                    for row in rows or []:
                        p_text = (row.get("text") or "").strip()
                        if not p_text or not text_matches_terms(p_text, terms):
                            continue
                        sheet = (row.get("sheet") or "Foglio").strip() or "Foglio"
                        row_n = int(row.get("row") or 0) or None
                        if row_n:
                            loc = f"Foglio «{sheet}» riga {row_n}{file_date_suffix}"
                        else:
                            loc = f"Foglio «{sheet}»{file_date_suffix}"
                        raw_matches.append({
                            "file_path": file_path,
                            "file_name": file_name,
                            "prefix": "[XLSX]",
                            "mtime": mtime,
                            "line_number": row_n,
                            "paragraph_index": row_n,
                            "xlsx_sheet": sheet,
                            "location_info": loc,
                            "snippet": p_text[:400],
                        })
                        found_in_content = True
                elif ext == ".epub" and allow_content and rtad_epub is not None:
                    paragraphs, timed_out = run_with_timeout(
                        lambda: rtad_epub.extract_paragraphs_from_epub(file_path),
                        FILE_CONTENT_SOFT_TIMEOUT_SEC,
                        default=[],
                    )
                    if timed_out:
                        paragraphs = []
                    for idx, p_text in enumerate(paragraphs):
                        if not text_matches_terms(p_text, terms):
                            continue
                        start_i = max(0, idx - 1)
                        end_i = min(len(paragraphs), idx + 2)
                        snippet = " \n".join(paragraphs[start_i:end_i])
                        raw_matches.append({
                            "file_path": file_path,
                            "file_name": file_name,
                            "prefix": "[EPUB]",
                            "mtime": mtime,
                            "line_number": None,
                            "paragraph_index": idx + 1,
                            "location_info": f"Testo EPUB, paragrafo {idx + 1}{file_date_suffix}",
                            "snippet": snippet,
                        })
                        found_in_content = True
                elif ext == ".zip" and include_zip and allow_content and rtad_zip is not None:
                    zip_hits, timed_out = run_with_timeout(
                        lambda: rtad_zip.search_zip_text_members(
                            file_path,
                            terms,
                            text_matches_terms=text_matches_terms,
                            should_abort=lambda: self._stop_search,
                        ),
                        FILE_CONTENT_SOFT_TIMEOUT_SEC,
                        default=[],
                    )
                    if timed_out:
                        zip_hits = []
                    for zh in zip_hits or []:
                        member = zh.get("member") or "?"
                        line_no = zh.get("line_number")
                        snip = zh.get("snippet") or member
                        loc = f"ZIP {member}"
                        if line_no:
                            loc = f"ZIP {member} riga {line_no}"
                        raw_matches.append({
                            "file_path": file_path,
                            "file_name": file_name,
                            "prefix": "[ZIP]",
                            "mtime": mtime,
                            "line_number": line_no,
                            "location_info": f"{loc}{file_date_suffix}",
                            "snippet": snip,
                            "zip_member": member,
                        })
                        found_in_content = True

                elif ext == ".pdf" and allow_content:
                    def _pdf_job():
                        ts = pdf_info_date_timestamp(file_path, fallback=0)
                        lines = extract_lines_from_pdf(file_path)
                        return ts, lines

                    pdf_result, timed_out = run_with_timeout(
                        _pdf_job,
                        FILE_CONTENT_SOFT_TIMEOUT_PDF_SEC,
                        default=(0, []),
                    )
                    if timed_out:
                        pdf_doc_ts, pdf_lines = 0, []
                    else:
                        pdf_doc_ts, pdf_lines = pdf_result
                    sort_ts = mtime or pdf_doc_ts or 0
                    doc_label = format_file_date_label(pdf_doc_ts) if pdf_doc_ts else ""
                    file_label = format_file_date_label(mtime) if mtime else ""
                    if file_label and doc_label and file_label != doc_label:
                        date_suffix = f" file {file_label} (doc {doc_label})"
                    elif file_label:
                        date_suffix = f" {file_label}"
                    elif doc_label:
                        date_suffix = f" {doc_label}"
                    else:
                        date_suffix = ""
                    pdf_hit = False
                    for idx, line in enumerate(pdf_lines):
                        if not text_matches_terms(line, terms):
                            continue
                        start_i = max(0, idx - 1)
                        end_i = min(len(pdf_lines), idx + 2)
                        snippet = " ".join(pdf_lines[start_i:end_i])
                        raw_matches.append({
                            "file_path": file_path,
                            "file_name": file_name,
                            "prefix": prefix,
                            "mtime": sort_ts,
                            "line_number": None,
                            "paragraph_index": idx + 1,
                            "location_info": f"Testo PDF, riga {idx + 1}{date_suffix}",
                            "snippet": snippet,
                        })
                        found_in_content = True
                        pdf_hit = True
                    if not pdf_hit and pdf_lines:
                        hay = "\n".join(pdf_lines)
                        if text_matches_terms(hay, terms):
                            snippet = ""
                            for line in pdf_lines:
                                if any(t in normalize_search_text(line, False) for t in terms):
                                    snippet = line.strip()
                                    break
                            if not snippet:
                                snippet = " ".join(hay.split())[:200]
                            raw_matches.append({
                                "file_path": file_path,
                                "file_name": file_name,
                                "prefix": prefix,
                                "mtime": sort_ts,
                                "line_number": None,
                                "location_info": f"Testo PDF{date_suffix}",
                                "snippet": snippet[:200],
                            })
                            found_in_content = True
                            pdf_hit = True
                    if not pdf_hit and not pdf_lines and allow_content:
                        try:
                            with open(file_path, "rb") as f:
                                raw_pdf = f.read(PDF_READ_MAX_BYTES)
                            raw_txt = raw_pdf.decode("latin1", errors="ignore")
                            if text_matches_terms(raw_txt, terms):
                                n = normalize_search_text(raw_txt, False)
                                pos = n.find(terms[0]) if terms else -1
                                if pos >= 0:
                                    a, b = max(0, pos - 40), min(len(raw_txt), pos + 80)
                                    snip = " ".join(raw_txt[a:b].split())
                                else:
                                    snip = file_name
                                raw_matches.append({
                                    "file_path": file_path,
                                    "file_name": file_name,
                                    "prefix": prefix,
                                    "mtime": sort_ts,
                                    "line_number": None,
                                    "location_info": f"Testo PDF{date_suffix}",
                                    "snippet": snip[:200],
                                })
                                found_in_content = True
                                pdf_hit = True
                        except Exception:
                            pass
                    if (
                        include_ocr
                        and not pdf_hit
                        and allow_content
                        and rtad_ocr is not None
                        and (not pdf_lines or len("".join(pdf_lines).strip()) < 40)
                    ):
                        if rtad_ocr.engine_available():
                            ocr_txt = ocr_text_from_pdf_file(
                                file_path,
                                should_abort=lambda: self._stop_search,
                            )
                            if text_matches_terms(ocr_txt, terms) or (
                                hasattr(rtad_ocr, "ocr_text_matches_terms")
                                and rtad_ocr.ocr_text_matches_terms(ocr_txt, terms)
                            ):
                                snip = rtad_ocr.snippet_from_ocr_text(ocr_txt, terms) or query
                                raw_matches.append({
                                    "file_path": file_path,
                                    "file_name": file_name,
                                    "prefix": "[PDF-OCR]",
                                    "mtime": sort_ts,
                                    "line_number": None,
                                    "location_info": f"Testo OCR PDF{date_suffix}",
                                    "snippet": snip,
                                    "ocr_text": ocr_txt,
                                })
                                found_in_content = True
                                pdf_hit = True
                        elif not ocr_unavailable_announced:
                            ocr_unavailable_announced = True
                            wx.CallAfter(
                                rtad_speak,
                                rtad_ocr.engine_status_message(),
                            )
                    if name_matched and not found_in_content:
                        raw_matches.append({
                            "file_path": file_path,
                            "file_name": file_name,
                            "prefix": prefix,
                            "mtime": sort_ts,
                            "line_number": None,
                            "location_info": f"Nome File{date_suffix}",
                            "snippet": f"Corrispondenza nel nome: '{file_name}'",
                        })
                        found_in_content = True

                # B0 (1.7.2+): parole dette già trascritte nel .rtad.txt accanto al media
                if (
                    not found_in_content
                    and b0_candidate
                ):
                    try:
                        media_hits = rtad_media.search_media_sidecar(
                            file_path,
                            terms,
                            text_matches_fn=text_matches_terms,
                        )
                    except Exception as e:
                        logging.debug(f"B0 sidecar fallito su {file_path}: {e}")
                        media_hits = []
                    for h in media_hits or []:
                        side = h.get("sidecar_path") or ""
                        if not side:
                            continue
                        side_key = os.path.normcase(os.path.normpath(side))
                        if side_key in b0_reported_sidecars:
                            continue
                        loc = h.get("location_label") or "Report media"
                        raw_matches.append({
                            "file_path": side,
                            "file_name": file_name,
                            "prefix": "[AV]",
                            "mtime": mtime,
                            "line_number": h.get("line_number"),
                            "paragraph_index": None,
                            "location_info": f"{loc}{file_date_suffix}",
                            "snippet": h.get("snippet") or "",
                            "media_path": file_path,
                        })
                        b0_reported_sidecars.add(side_key)
                        found_in_content = True

                if name_matched and not found_in_content:
                    entry = {
                        "file_path": file_path,
                        "file_name": file_name,
                        "prefix": prefix,
                        "mtime": mtime,
                        "line_number": None,
                        "location_info": f"Nome File{file_date_suffix}",
                        "snippet": f"Corrispondenza nel nome: '{file_name}'",
                    }
                    if ext in img_exts and (img_ocr_text or "").strip():
                        entry["ocr_text"] = img_ocr_text
                        entry["prefix"] = "[IMG-OCR]"
                        entry["location_info"] = (
                            f"Nome File + OCR{file_date_suffix}"
                        )
                        try:
                            snip = " ".join(img_ocr_text.split())[:200]
                            if snip:
                                entry["snippet"] = (
                                    f"Nome file; anteprima OCR: {snip}"
                                )
                        except Exception:
                            pass
                    raw_matches.append(entry)

            except Exception:
                pass

            bump_progress()
            if units_done % 5 == 0:
                time.sleep(0)

        self.current_matches = raw_matches
        self.last_video_ts_hits = video_ts_hits
        self.last_feed_raw_occurrences = feed_raw_total
        self.last_skipped_large_files = skipped_large_files
        self.last_mail_messages_scanned = mail_messages_scanned
        self.last_pdf_attachment_hits = pdf_attachment_hits
        self.last_pdf_attachment_empty = pdf_attachment_empty
        self.last_pdf_attachment_seen = pdf_attachment_seen
        self.last_mail_pdf_only = mail_pdf_only
        self.last_include_ocr = bool(include_ocr)
        self.last_include_visual = bool(include_visual)
        self.last_include_zip = bool(include_zip)
        self.last_late_arrivals = int(late_arrivals_count)
        self.last_missing_targets = list(missing_targets)
        try:
            self.last_ocr_stats = rtad_ocr.get_stats() if rtad_ocr is not None else {}
        except Exception:
            self.last_ocr_stats = {}
        wx.CallAfter(self.finish_search, len(raw_matches))

    def _apply_results_sort(self, sort_type=None):
        """Ordina current_matches come in lista (stesso criterio dell'auto-salvataggio)."""
        if sort_type is None:
            sort_type = getattr(self, "current_sort", None) or "recent_first"
        self.current_sort = sort_type
        if sort_type == "recent_first":
            self.current_matches.sort(
                key=lambda x: (x.get("mtime") or 0, x.get("line_number") or 0),
                reverse=True,
            )
        elif sort_type == "oldest_first":
            self.current_matches.sort(
                key=lambda x: (x.get("mtime") or 0, x.get("line_number") or 0),
                reverse=False,
            )
        elif sort_type == "name":
            self.current_matches.sort(key=lambda x: (x.get("file_name") or "").lower())

    def sort_and_display_matches(self, sort_type="recent_first"):
        self._apply_results_sort(sort_type)
        self.update_list_display()

    def update_list_display(self):
        filter_text = ""
        try:
            filter_text = self.txt_filter.GetValue().lower().strip()
        except Exception:
            filter_text = ""
        searching = False
        try:
            searching = not self.btn_search.IsEnabled()
        except Exception:
            searching = False
        self.lst_results.Clear()
        self.file_map.clear()
        for item in self.current_matches:
            loc = f" ({item['location_info']})" if item.get("location_info") else ""
            display_str = f"{item['prefix']} {item['file_name']}{loc} -- ({item['file_path']})"
            if filter_text:
                searchable = f"{display_str} {item.get('snippet', '')}".lower()
                if filter_text not in searchable:
                    continue
            idx = self.lst_results.Append(display_str)
            self.file_map[idx] = item
        # Lista vuota: una riga vera, così NVDA non dice «sconosciuto».
        if self.lst_results.GetCount() == 0:
            if searching:
                msg = "Ricerca in corso... attendere prego."
            elif not getattr(self, "_results_ready", False):
                msg = "Nessuna ricerca avviata."
            elif filter_text:
                msg = "Nessun risultato con questo filtro."
            elif self._stop_search:
                msg = "Ricerca interrotta: nessun risultato conservato."
            else:
                msg = "Nessun risultato trovato."
            self.lst_results.Append(msg)
            self.lst_results.SetSelection(0)
        self._reveal_results_list()

    def _reveal_results_list(self):
        """Riporta la riga in vista: NVDA non deve dire «fuori schermo»."""
        lst = getattr(self, "lst_results", None)
        if lst is None:
            return
        try:
            count = lst.GetCount()
        except Exception:
            return
        if count <= 0:
            return
        sel = lst.GetSelection()
        if sel in (wx.NOT_FOUND, -1):
            sel = 0
        try:
            lst.SetFirstItem(sel)
        except Exception:
            pass
        try:
            hwnd = lst.GetHandle()
        except Exception:
            hwnd = 0
        if not hwnd:
            return
        try:
            rect = ctypes.wintypes.RECT()
            get_rect = ctypes.WinDLL("user32", use_last_error=True).GetClientRect
            get_rect.argtypes = [
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.wintypes.RECT),
            ]
            get_rect.restype = ctypes.c_int
            width = 0
            if get_rect(hwnd, ctypes.byref(rect)):
                width = max(0, int(rect.right) - int(rect.left))
            if width:
                _rtad_send_message(hwnd, 0x0194, width, 0)  # LB_SETHORIZONTALEXTENT
            _rtad_send_message(hwnd, 0x0114, 6, 0)  # WM_HSCROLL, SB_LEFT
            _rtad_send_message(hwnd, 0x0197, int(sel), 0)  # LB_SETTOPINDEX
        except Exception:
            pass

    def update_progress(self, percent, current, total, matches, announce=False):
        self.gauge.SetValue(percent)
        text = f"Avanzamento: {percent}% ({current}/{total} file, {matches} risultati)"
        self.txt_status_progress.SetValue(text)
        if announce or percent in (25, 50, 75):
            rtad_speak(f"Ricerca al {percent} percento")

    def finish_search(self, matches):
        self.gauge.SetValue(100)
        self.current_percent = 100
        feed_raw = getattr(self, "last_feed_raw_occurrences", 0) or 0
        skipped_large = getattr(self, "last_skipped_large_files", 0) or 0
        mail_msgs = getattr(self, "last_mail_messages_scanned", 0) or 0
        pdf_att_hits = getattr(self, "last_pdf_attachment_hits", 0) or 0
        pdf_att_empty = getattr(self, "last_pdf_attachment_empty", 0) or 0
        pdf_att_seen = getattr(self, "last_pdf_attachment_seen", 0) or 0
        ocr_stats = getattr(self, "last_ocr_stats", {}) or {}
        ocr_note = ""
        if getattr(self, "last_include_ocr", False):
            ocr_note = (
                f" OCR: {ocr_stats.get('images_ocr', 0)} immagini, "
                f"{ocr_stats.get('pdf_pages_ocr', 0)} pagine PDF, "
                f"{ocr_stats.get('cache_hits', 0)} da cache."
            )
        late_n = getattr(self, "last_late_arrivals", 0) or 0
        late_note = ""
        if late_n > 0:
            late_note = f" Arrivi dell'ultimo minuto esaminati: {late_n}."
        feed_note = ""
        feed_speak = ""
        if feed_raw > 0 and feed_raw != matches:
            feed_note = (
                f" Nei feed: {matches} articoli distinti "
                f"(nel file grezzo la parola compare circa {feed_raw} volte, come in Notepad++)."
            )
            feed_speak = (
                f" Nei feed sono {matches} articoli. "
                f"Nel testo grezzo la parola compare circa {feed_raw} volte."
            )
        large_note = ""
        if skipped_large > 0:
            large_note = (
                f" Saltati {skipped_large} file non-posta oltre ~40 MB "
                f"(ricerca solo sul nome; le caselle di posta restano complete)."
            )
        mail_note = ""
        if mail_msgs > 0:
            if getattr(self, "last_mail_pdf_only", False):
                mail_note = (
                    f" Messaggi posta esaminati: {mail_msgs} "
                    f"(filtro PDF: solo allegati PDF nelle caselle, non corpo/oggetto)."
                )
            else:
                mail_note = (
                    f" Messaggi posta esaminati: {mail_msgs} "
                    f"(un risultato per messaggio che contiene il testo, non una riga per ogni occorrenza)."
                )
            if pdf_att_seen > 0 or pdf_att_hits > 0 or pdf_att_empty > 0:
                mail_note += (
                    f" Allegati PDF visti: {pdf_att_seen}, hit: {pdf_att_hits}."
                )
            if pdf_att_empty > 0:
                mail_note += (
                    f" Dichiarati ma non scaricati in locale: {pdf_att_empty} "
                    f"(apri il messaggio in Thunderbird, poi ripeti)."
                )

        missing_targets = getattr(self, "last_missing_targets", None) or []
        # Ordina prima del salvataggio: il .txt replica l'ordine della lista risultati
        try:
            self._apply_results_sort(getattr(self, "current_sort", None) or "recent_first")
        except Exception:
            pass
        saved_note = ""
        if not self._stop_search:
            try:
                saved_path = self._auto_save_results_if_enabled()
                if saved_path:
                    saved_note = f" Risultati salvati in {saved_path}."
            except Exception:
                pass
        video_ts_note = ""
        if getattr(self, "last_video_ts_hits", None):
            video_ts_note = " " + VIDEO_TS_SEARCH_NOTICE
        if self._stop_search:
            text = (
                f"Ricerca interrotta al {self.current_percent}% ({self.scanned_count} file). "
                f"Salvati {matches} risultati.{mail_note}{feed_note}{large_note}{ocr_note}{late_note}"
                f"{video_ts_note}"
            )
            rtad_speak(
                f"Ricerca annullata. Conservati {matches} risultati.{feed_speak}{video_ts_note}"
            )
            if tones:
                try:
                    wx.CallLater(100, lambda: tones.beep(400, 300))
                except Exception:
                    pass
        else:
            text = (
                f"Ricerca completata: 100% ({self.scanned_count} file). "
                f"Trovati {matches} risultati.{mail_note}{feed_note}{large_note}{ocr_note}{late_note}"
                f"{saved_note}"
            )
            if self.scanned_count == 0 and missing_targets:
                text += (
                    " Nessun percorso valido trovato: controlla che la cartella o il file "
                    "esistano (senza virgolette nel campo percorso)."
                )
            elif self.scanned_count == 0 and matches == 0:
                text += (
                    " Nessun file in coda con questi filtri: verifica testo da cercare, "
                    "tipo di file e percorso."
                )
            text += video_ts_note
            rtad_speak(
                f"Ricerca completata. Trovati {matches} risultati ordinati dal più recente."
                f"{feed_speak}{saved_note}{video_ts_note}"
            )
            if tones:
                try:
                    if matches > 0:
                        wx.CallLater(100, lambda: tones.beep(1000, 150))
                        wx.CallLater(300, lambda: tones.beep(1500, 200))
                    else:
                        wx.CallLater(100, lambda: tones.beep(600, 300))
                except Exception:
                    pass

        try:
            self._notify_search_end(matches, stopped=bool(self._stop_search))
        except Exception:
            pass
            
        self.txt_status_progress.SetValue(text)
        self.btn_search.Enable()
        self.btn_cancel.Disable()
        self._results_ready = True

        self.sort_and_display_matches(sort_type=self.current_sort)

        # Se non ci sono match, lascia un messaggio leggibile (non «Ricerca in corso…»)
        if self.lst_results.GetCount() == 0:
            empty_msg = (
                "Ricerca interrotta: nessun risultato conservato."
                if self._stop_search
                else "Nessun risultato trovato."
            )
            self.lst_results.Append(empty_msg)

        if self.lst_results.GetCount() > 0:
            self.lst_results.SetSelection(0)
            self.lst_results.SetFocus()

    def on_list_char_hook(self, event):
        key = event.GetKeyCode()
        if event.AltDown() and key == wx.WXK_F4:
            self.Close()
            return
        if key == wx.WXK_RETURN:
            self.open_selected_file()
        elif key in [wx.WXK_SPACE, wx.WXK_F4]:
            if event.AltDown():
                event.Skip()
                return
            self.speak_selected_preview()
        elif key == wx.WXK_WINDOWS_MENU:
            self.on_context_menu(None)
        elif key == wx.WXK_ESCAPE:
            if not self.btn_search.IsEnabled():
                self.on_cancel_search(None)
            elif load_escape_closes_preference():
                self.Close()
            else:
                rtad_speak(
                    "Esc non chiude l'applicazione. Usa Alt+F4, Ctrl+Q oppure Chiudi.",
                    force=True,
                )
        else:
            event.Skip()

    def on_open_file_event(self, event):
        self.open_selected_file()

    def on_gemini_conversations(self, event=None):
        """Elenco di tutte le chat Gemini, anche a programma appena aperto."""
        if rtad_chat is None:
            speak_accessible("Modulo conversazione non disponibile.")
            return
        try:
            rows = rtad_chat.list_all_saved(CONFIG_DIR)
        except Exception as exc:
            speak_accessible(f"Cronologia non disponibile: {exc}")
            return
        if not rows:
            speak_accessible(
                "Nessuna conversazione Gemini salvata. "
                "Alt+Q ne apre una senza file, oppure Chiedi a Gemini su un file."
            )
            return
        _present_gemini_history(
            self,
            rows,
            "Conversazioni Gemini",
            self._open_listed_gemini_chat,
            self._delete_listed_gemini_chat,
        )

    def _open_listed_gemini_chat(self, row):
        open_saved_gemini_chat(row.get("path") or "", parent=self)

    def _delete_listed_gemini_chat(self, row):
        try:
            rtad_chat.delete_saved(row.get("path") or "")
        except Exception as exc:
            speak_accessible(f"Eliminazione non riuscita: {exc}")
            return False
        speak_accessible("Conversazione eliminata.")
        return True

    def on_result_gemini(self, item):
        """Dal risultato: chat sul file, sul messaggio o sul punto trovato."""
        if rtad_chat is None:
            speak_accessible("Modulo conversazione non disponibile.")
            return
        item = _result_item(item)
        path = (item.get("file_path") or "").strip()
        viewer = (item.get("viewer_text") or "").strip()
        if not path and not viewer:
            return
        try:
            notice = rtad_chat.format_hit_notice(
                item.get("location_info") or "",
                item.get("snippet") or "",
            )
        except Exception:
            notice = ""
        if path.lower().endswith(".chat.txt") and os.path.isfile(path):
            found = ""
            try:
                found = rtad_chat.find_export(CONFIG_DIR, path)
            except Exception:
                found = ""
            if found:
                open_saved_gemini_chat(found, parent=self)
                return
            msg = (
                "Nessuna conversazione collegata a questo testo. "
                "Apri Conversazioni Gemini dal menù Strumenti."
            )
            try:
                self.txt_status_progress.SetValue(msg)
            except Exception:
                pass
            speak_accessible(msg)
            return
        if path.lower().endswith(".rtad.txt") and os.path.isfile(path):
            open_gemini_chat_from_report(path, parent=self, hit_notice=notice)
            return
        att = (item.get("attachment_export_path") or "").strip()
        if att and os.path.isfile(att):
            open_gemini_chat("document", att, parent=self, hit_notice=notice)
            return
        prefix = str(item.get("prefix") or "")
        use_viewer = bool(viewer) and (
            prefix.startswith(("[MBOX]", "[FEED]", "[RSS]", "[FEED-RIGA]", "[EML]"))
            or path.lower().endswith(".eml")
        )
        if use_viewer:
            key = ""
            try:
                key = rtad_chat.result_message_key(path, prefix, item.get("line_number"), viewer, "")
            except Exception:
                key = ""
            open_gemini_chat(
                "document",
                path,
                parent=self,
                hit_notice=notice,
                material_text=viewer,
                stable_key=key,
                title=(item.get("file_name") or "").strip(),
            )
            return
        if path.lower().startswith(("http://", "https://")) and not os.path.isfile(path):
            snip = " ".join((item.get("snippet") or "").split())
            if not snip or snip == path or snip.lower().startswith(("http://", "https://")):
                msg = "Questa riga è solo un indirizzo. Aprilo nel browser."
                try:
                    self.txt_status_progress.SetValue(msg)
                except Exception:
                    pass
                speak_accessible(msg)
                return
            open_gemini_chat(
                "document",
                path,
                parent=self,
                hit_notice=notice,
                material_text=snip,
                stable_key=rtad_chat.text_result_key(path),
                title=(item.get("file_name") or "").strip(),
            )
            return
        if not path or not os.path.isfile(path):
            speak_accessible("File non trovato. La conversazione resta sul file aperto.")
            return
        ext = os.path.splitext(path)[1].lower()
        if ext in IMG_EXTS:
            open_gemini_chat("image", path, parent=self, hit_notice=notice)
            return
        if ext in MEDIA_EXTS:
            open_gemini_chat(
                "document",
                path,
                struct={
                    "body": "",
                    "plain": "",
                    "outline": [],
                    "message": (
                        "Nessuna trascrizione già aperta. "
                        "Per il parlato, genera prima il report audio/video "
                        "e poi chiedi da quella finestra."
                    ),
                },
                parent=self,
                hit_notice=notice,
            )
            return
        open_gemini_chat("document", path, parent=self, hit_notice=notice)

    def _linked_media_beside_text(self, file_path, item=None):
        """Il video o l'audio accanto a un .rtad.txt, se c'è sul disco."""
        media = ""
        if item:
            media = item.get("media_path") or ""
        if media and os.path.isfile(media):
            return media
        if not file_path or not str(file_path).lower().endswith(".rtad.txt"):
            return ""
        if not os.path.isfile(file_path):
            return ""
        folder = os.path.dirname(file_path)
        stem = os.path.basename(file_path)[: -len(".rtad.txt")]
        if os.path.splitext(stem)[1].lower() in MEDIA_EXTS:
            cand = os.path.join(folder, stem)
            if os.path.isfile(cand):
                return cand
        for cand_ext in MEDIA_EXTS:
            cand = os.path.join(folder, stem + cand_ext)
            if os.path.isfile(cand):
                return cand
        return ""

    def _show_linked_choice(self, text_path, media_path, line_number=None):
        """La scelta resta aperta. Si può aprire il testo e anche il video."""
        video = os.path.basename(media_path)
        text_path = text_path if text_path and os.path.isfile(text_path) else ""
        sentence = (
            f"C'è il video «{video}» accanto a questo testo. "
            "Invio su Apri testo, o un clic, apre il lettore e questa finestra resta aperta. "
            "Invio su Apri nel lettore di Windows, o un clic, fa partire il video e questa finestra resta aperta. "
            "Esc, oppure Invio su Chiudi, o un clic, chiude solo questa scelta."
        )
        frames = getattr(self, "_linked_choice_frames", None)
        if frames is None:
            frames = {}
            self._linked_choice_frames = frames
        key = os.path.normcase(os.path.normpath(media_path))
        old = frames.get(key)
        try:
            if old:
                speak_accessible(sentence)
                import rtad_foreground
                rtad_foreground.present_opened(old, _yield_to_modal)
                return
        except Exception:
            frames.pop(key, None)

        owner = self

        class _Choice(wx.Frame):
            def __init__(self):
                super().__init__(
                    None,
                    title="Video collegato",
                    size=(680, 320),
                    style=wx.DEFAULT_FRAME_STYLE,
                )
                self._rtad_frame = True
                panel = wx.Panel(self)
                box = wx.BoxSizer(wx.VERTICAL)
                label = wx.StaticText(panel, label=sentence)
                label.Wrap(620)
                box.Add(label, 0, wx.ALL | wx.EXPAND, 12)
                self.btn_text = wx.Button(panel, label="Apri testo")
                self.btn_player = wx.Button(panel, label="Apri nel lettore di Windows")
                self.btn_close = wx.Button(panel, label="Chiudi")
                box.Add(self.btn_text, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
                box.Add(self.btn_player, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
                box.Add(self.btn_close, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
                panel.SetSizer(box)
                box.Fit(panel)
                self.Fit()
                self.btn_text.Bind(wx.EVT_BUTTON, self._on_text)
                self.btn_player.Bind(wx.EVT_BUTTON, self._on_player)
                self.btn_close.Bind(wx.EVT_BUTTON, lambda e: self.Close())
                self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
                self.Bind(wx.EVT_CLOSE, self._on_close)
                self.Show()
                self.btn_text.SetFocus()
                speak_accessible(sentence)
                _present_later(self)

            def _on_key(self, event):
                if event.GetKeyCode() == wx.WXK_ESCAPE and not event.ControlDown() and not event.AltDown():
                    self.Close()
                    return
                event.Skip()

            def _on_close(self, event):
                frames.pop(key, None)
                event.Skip()

            def _on_text(self, event):
                if not text_path or not os.path.isfile(text_path):
                    speak_accessible("File non trovato.")
                    return
                try:
                    apply_glossary_to_rtad_txt_file(text_path)
                except Exception:
                    pass
                name = os.path.basename(text_path)
                where = f"Alla riga {line_number}. " if line_number else ""
                speak_accessible(
                    f"Apro «{name}» nel lettore di Ricerca Testuale. {where}"
                    "La scelta del video resta aperta."
                )
                owner.read_document_file(
                    text_path, line_number=line_number, quiet=True
                )

            def _on_player(self, event):
                owner._open_in_windows_player(media_path, keep_choice=True)

        frames[key] = _Choice()

    def _open_in_windows_player(self, media_path, keep_choice=False):
        name = os.path.basename(media_path)
        stay = " La scelta del video resta aperta." if keep_choice else ""
        rtad_speak(f"Apro «{name}» nel lettore di Windows. Da lì segue NVDA.{stay}")
        try:
            ctypes.windll.shell32.ShellExecuteW(
                None, "open", media_path, None, None, 1
            )
        except Exception as exc:
            logging.error(f"Lettore esterno {media_path}: {exc}")
            rtad_speak("Impossibile aprire il lettore di Windows.")

    def open_selected_file(self):
        sel = self.lst_results.GetSelection()
        if sel == wx.NOT_FOUND or sel not in self.file_map:
            if sel != wx.NOT_FOUND:
                speak_accessible(self.lst_results.GetString(sel))
            return
        if sel != wx.NOT_FOUND and sel in self.file_map:
            item = self.file_map[sel]
            if item.get("pending_download"):
                rtad_speak(item.get("file_name") or "Download audio/video in corso…")
                return
            file_to_open = item["file_path"]
            line_num = item.get("line_number")
            prefix_open = item.get("prefix") or ""
            if prefix_open in ("[RSS]", "[FEED]"):
                url = item.get("article_url") or file_to_open
                if url and (
                    str(url).startswith("http://") or str(url).startswith("https://")
                ):
                    sentence = (
                        rtad_html_page.MSG_FEED_PAGE
                        if rtad_html_page is not None
                        else "Pagina aperta nel browser di Windows."
                    )
                    self._open_http_page(url, sentence)
                    return
                if prefix_open == "[FEED]":
                    if line_num is not None and isinstance(line_num, int) and line_num >= 0:
                        self._open_message_html_or_viewer(
                            file_to_open,
                            line_num,
                            self.current_query,
                            item.get("viewer_text"),
                            "[MBOX]",
                        )
                        return
                    if line_num:
                        rtad_speak(
                            f"Apertura alla riga {line_num}: "
                            f"{os.path.basename(file_to_open)}"
                        )
                        jump_to_line_in_editor(file_to_open, line_num)
                        return
                rtad_speak("Collegamento articolo non disponibile.")
                return
            if item.get("internet_url") or str(file_to_open).lower().startswith(
                ("http://", "https://")
            ):
                try:
                    webbrowser.open(file_to_open)
                    rtad_speak("Pagina aperta nel browser.")
                except Exception:
                    rtad_speak("Impossibile aprire la pagina nel browser.")
                return
            line_num = item.get("line_number")
            ext = os.path.splitext(file_to_open)[1].lower()
            prefix = item.get("prefix", "")

            if (
                file_to_open.lower().endswith(".chat.txt")
                and rtad_chat is not None
            ):
                found = ""
                try:
                    found = rtad_chat.find_export(CONFIG_DIR, file_to_open)
                except Exception:
                    found = ""
                if found:
                    open_saved_gemini_chat(found, parent=self)
                    return

            if prefix == "[FEED-RIGA]":
                if line_num:
                    rtad_speak(f"Apertura alla riga {line_num} nel file feed")
                    jump_to_line_in_editor(file_to_open, line_num)
                else:
                    rtad_speak("Riga non disponibile.")
                return

            if prefix == "[MBOX]":
                att_path = item.get("attachment_export_path") or ""
                if att_path and os.path.isfile(att_path):
                    att_label = item.get("attachment_name") or os.path.basename(att_path)
                    try:
                        ctypes.windll.shell32.ShellExecuteW(None, "open", att_path, None, None, 1)
                        rtad_speak(f"Apertura allegato PDF: {att_label}")
                    except Exception:
                        rtad_speak("Errore apertura allegato PDF.")
                    return
                self._open_message_html_or_viewer(
                    file_to_open,
                    line_num,
                    self.current_query,
                    item.get("viewer_text"),
                    "[MBOX]",
                )
                return

            if ext == ".eml" and item.get("attachment_export_path"):
                att_path = item.get("attachment_export_path") or ""
                if att_path and os.path.isfile(att_path):
                    att_label = item.get("attachment_name") or os.path.basename(att_path)
                    try:
                        ctypes.windll.shell32.ShellExecuteW(None, "open", att_path, None, None, 1)
                        rtad_speak(f"Apertura allegato PDF: {att_label}")
                    except Exception:
                        rtad_speak("Errore apertura allegato PDF.")
                    return

            if ext in [".docx", ".doc"]:
                rtad_speak(f"Apertura file Word: {os.path.basename(file_to_open)}")
                try:
                    ctypes.windll.shell32.ShellExecuteW(None, "open", file_to_open, None, None, 1)
                except Exception:
                    pass
                return

            if ext == ".xlsx":
                loc = item.get("location_info") or "foglio Excel"
                sheet = (item.get("xlsx_sheet") or "").strip()
                row_n = item.get("line_number") or item.get("paragraph_index")
                rtad_speak(
                    f"Apertura Excel su {loc}: {os.path.basename(file_to_open)}"
                )
                open_excel_at_row(file_to_open, row_n, sheet)
                return

            if ext == ".eml":
                self._open_message_html_or_viewer(
                    file_to_open,
                    None,
                    self.current_query,
                    "",
                    "[EML]",
                )
                return

            # Testo con un video accanto: due pulsanti. Il resto dell'apertura resta com'era.
            if (file_to_open or "").lower().endswith(".rtad.txt"):
                linked = self._linked_media_beside_text(file_to_open, item)
                if linked:
                    self._show_linked_choice(file_to_open, linked, line_num)
                    return

            # Report media: con glossario attivo corregge il .rtad.txt prima di aprirlo
            gloss_note = ""
            if (file_to_open or "").lower().endswith(".rtad.txt"):
                try:
                    if apply_glossary_to_rtad_txt_file(file_to_open):
                        gloss_note = " File aggiornato con il glossario."
                except Exception as e:
                    logging.debug(f"Glossario in apertura: {e}")

            if rtad_textedit is not None and rtad_textedit.is_plain_editable(file_to_open):
                self.read_document_file(file_to_open, line_number=line_num)
                return
            if line_num:
                rtad_speak(
                    f"Apertura alla riga {line_num}: "
                    f"{os.path.basename(file_to_open)}.{gloss_note}"
                )
                jump_to_line_in_editor(file_to_open, line_num)
            else:
                try:
                    ctypes.windll.shell32.ShellExecuteW(None, "open", file_to_open, None, None, 1)
                    rtad_speak(
                        f"Apertura file: {os.path.basename(file_to_open)}.{gloss_note}"
                    )
                except Exception:
                    rtad_speak("Impossibile aprire il file selezionato.")

    def open_page_in_browser(self, url):
        try:
            webbrowser.open(url)
            rtad_speak("Pagina aperta nel browser.")
        except Exception:
            rtad_speak("Impossibile aprire la pagina nel browser.")

    def on_compare_files(self, event=None, initial_path=""):
        if rtad_compare is None:
            speak_accessible("Confronto non disponibile.")
            return
        path = (initial_path or "").strip()
        if path and not os.path.isfile(path):
            path = ""
        rtad_compare.open_compare_frame(
            speak_accessible,
            extract_document_text,
            lambda text: open_gemini_on_compare(self, text),
            initial_path=path,
            config_dir=CONFIG_DIR,
        )

    def _print_result_pdf(self, path):
        """Tutto il PDF, come il pulsante del lettore. Il file di partenza resta com'è."""
        if rtad_docstruct is None or not path:
            self._say_status(
                "Impossibile stampare. Assicurati di avere una stampante configurata."
            )
            return

        def _wait(phrase):
            self._say_status(phrase)
            try:
                self.Update()
            except Exception:
                pass

        _ok, msg = rtad_docstruct.print_pdf_file(
            path, parent=self, on_wait=_wait
        )
        self._say_status(msg)

    def on_context_menu(self, event):
        sel = self.lst_results.GetSelection()
        if sel == wx.NOT_FOUND or sel not in self.file_map:
            if sel != wx.NOT_FOUND:
                speak_accessible(self.lst_results.GetString(sel))
            return

        item_data = self.file_map[sel]
        if item_data.get("pending_download"):
            rtad_speak(item_data.get("file_name") or "Download audio/video in corso…")
            return
        if item_data.get("pending_fetch"):
            rtad_speak("Scaricamento in corso, attendere.")
            return
        file_path = item_data["file_path"]
        prefix_menu = str(item_data.get("prefix") or "")
        if prefix_menu not in ("[RSS]", "[FEED]") and (
            item_data.get("internet_url")
            or str(file_path).lower().startswith(("http://", "https://"))
        ):
            menu = wx.Menu()
            item_open = menu.Append(wx.ID_ANY, "Apri pagina nel browser\tINVIO")
            menu.Bind(wx.EVT_MENU, lambda e: self.open_selected_file(), item_open)
            row_url = ""
            for key in ("source_url", "article_url", "file_path"):
                cand = str(item_data.get(key) or "").strip()
                if cand.lower().startswith(("http://", "https://")):
                    row_url = cand
                    break
            if row_url and rtad_html_page is not None:
                item_reader = menu.Append(wx.ID_ANY, "Apri nel lettore di pagina")
                menu.Bind(
                    wx.EVT_MENU,
                    lambda e, u=row_url: self._open_http_page(
                        u, rtad_html_page.MSG_ANY_PAGE
                    ),
                    item_reader,
                )
            if row_url:
                item_img_url = menu.Append(
                    wx.ID_ANY, "Descrivi immagine da questo URL"
                )
                menu.Bind(
                    wx.EVT_MENU,
                    lambda e, u=row_url: describe_image_from_url_dialog(
                        self, speak=rtad_speak, url=u
                    ),
                    item_img_url,
                )
                item_av_url = menu.Append(
                    wx.ID_ANY, "Audio/video da questo URL"
                )
                menu.Bind(
                    wx.EVT_MENU,
                    lambda e, u=row_url: self.open_media_hub_dialog(
                        initial_url=u, clear_source=True
                    ),
                    item_av_url,
                )
            if _result_asks_gemini(item_data):
                if _result_gemini_saved(item_data):
                    label_g = "Riprendi conversazione &Gemini…"
                else:
                    label_g = "Chiedi a &Gemini…"
                item_gemini = menu.Append(wx.ID_ANY, label_g)
                menu.Bind(
                    wx.EVT_MENU,
                    lambda e, item=item_data: self.on_result_gemini(item),
                    item_gemini,
                )
            self.PopupMenu(menu)
            menu.Destroy()
            return
        snippet = item_data["snippet"]

        menu = wx.Menu()
        ext_menu = os.path.splitext(str(file_path))[1].lower()
        page_reader_row = (
            prefix_menu in ("[EML]", "[MBOX]", "[RSS]", "[FEED]")
            or ext_menu == ".eml"
        )
        open_label = (
            "Apri nel lettore di pagina\tINVIO"
            if page_reader_row
            else "Apri File (alla riga esatta)\tINVIO"
        )
        item_open = menu.Append(wx.ID_ANY, open_label)
        item_compare = menu.Append(wx.ID_ANY, "Confronta &file…")
        menu.Bind(
            wx.EVT_MENU,
            lambda e, p=file_path: self.on_compare_files(initial_path=p),
            item_compare,
        )
        item_browser = None
        item_reader_url = None
        item_img_url = None
        item_av_url = None
        source_url = item_data.get("source_url") or ""
        if source_url.lower().startswith(("http://", "https://")):
            item_browser = menu.Append(wx.ID_ANY, "Apri pagina nel browser")
            if rtad_html_page is not None:
                item_reader_url = menu.Append(wx.ID_ANY, "Apri nel lettore di pagina")
            item_img_url = menu.Append(wx.ID_ANY, "Descrivi immagine da questo URL")
            item_av_url = menu.Append(wx.ID_ANY, "Audio/video da questo URL")
        item_gemini = None
        if _result_asks_gemini(item_data):
            path_g = item_data.get("file_path") or ""
            if str(path_g).lower().endswith(".chat.txt"):
                linked = ""
                try:
                    linked = rtad_chat.find_export(CONFIG_DIR, path_g)
                except Exception:
                    linked = ""
                if linked:
                    item_gemini = menu.Append(
                        wx.ID_ANY, "Apri conversazione &Gemini…"
                    )
            elif _result_gemini_saved(item_data):
                item_gemini = menu.Append(
                    wx.ID_ANY, "Riprendi conversazione &Gemini…"
                )
            else:
                item_gemini = menu.Append(wx.ID_ANY, "Chiedi a &Gemini…")
        att_path = item_data.get("attachment_export_path") or ""
        has_att = bool(att_path and os.path.isfile(att_path))
        item_open_msg = None
        item_save_att = None
        if has_att:
            att_label = item_data.get("attachment_name") or os.path.basename(att_path)
            item_open.SetItemLabel(f"Apri allegato PDF ({att_label})")
            item_open_msg = menu.Append(
                wx.ID_ANY, "Apri messaggio nel lettore di pagina"
            )
            item_save_att = menu.Append(wx.ID_ANY, "Salva allegato PDF...")
        item_preview = menu.Append(wx.ID_ANY, "Ascolta Anteprima Vocale\tSPAZIO")
        item_copy_snippet = menu.Append(wx.ID_ANY, "Copia Blocco Notizia / Frase con parola chiave")
        item_copy_path = menu.Append(wx.ID_ANY, "Copia Percorso Completo")
        item_copy_text = menu.Append(wx.ID_ANY, "Copia Testo pulito")
        item_copy_ocr_full = menu.Append(wx.ID_ANY, "Copia OCR completo")
        item_describe = None
        item_alt = None
        item_alt_long = None
        item_labels = None
        item_tech = None
        item_pdf_describe = None
        ext_sel = os.path.splitext(file_path)[1].lower()
        is_img_result = (
            ext_sel in IMG_EXTS
            or str(item_data.get("prefix", "")).startswith("[IMG")
        )
        is_pdf_result = (
            ext_sel == ".pdf"
            or str(item_data.get("prefix", "")).startswith("[PDF")
        )
        item_all = None
        item_ocr = None
        item_media_all = None
        item_player = None
        item_clip = None
        item_convert = None
        item_image_clip = None
        item_image_pdf = None
        item_hand = None
        item_hand_video = None
        item_pdfdoc = None
        item_pdfedit = None
        item_print_pdf = None
        item_media_tech = None
        item_media_desc = None
        media_for_actions = (
            item_data.get("media_path")
            if item_data.get("media_path")
            and os.path.isfile(item_data.get("media_path") or "")
            else file_path
        )
        media_ext_for_actions = os.path.splitext(media_for_actions)[1].lower()
        is_media_result = (
            ext_sel in MEDIA_EXTS
            or media_ext_for_actions in MEDIA_EXTS
            or str(item_data.get("prefix", "")).startswith("[MEDIA")
            or str(item_data.get("prefix", "")) == "[AV]"
        )
        if is_img_result:
            menu.AppendSeparator()
            item_all = menu.Append(wx.ID_ANY, "Tutto sull'immagine…")
            item_ocr = menu.Append(wx.ID_ANY, "Leggi testo nell'immagine (OCR)")
            item_alt = menu.Append(wx.ID_ANY, "Alt-text breve")
            item_describe = menu.Append(wx.ID_ANY, "Descrivi immagine (dettagliata)")
            item_alt_long = menu.Append(wx.ID_ANY, "Alt-text + descrizione")
            item_labels = menu.Append(wx.ID_ANY, "Etichette e oggetti")
            item_tech = menu.Append(wx.ID_ANY, "Scheda tecnica immagine")
            item_image_clip = menu.Append(wx.ID_ANY, "Taglia e unisci…")
            item_image_pdf = menu.Append(wx.ID_ANY, "In un PDF…")
            if rtad_ripresa is not None:
                item_hand = menu.Append(wx.ID_ANY, "Com'è questa foto…")
        elif is_media_result:
            menu.AppendSeparator()
            item_media_all = menu.Append(wx.ID_ANY, "Tutto sull'audio/video…")
            item_player = menu.Append(wx.ID_ANY, "Riproduci con RTAD")
            if (
                rtad_ripresa is not None
                and rtad_ripresa.file_kind(media_for_actions) == "video"
            ):
                item_hand_video = menu.Append(wx.ID_ANY, "Com'è questo video…")
            item_clip = menu.Append(wx.ID_ANY, "Taglia e unisci…")
            item_convert = menu.Append(wx.ID_ANY, "Converti…")
            item_media_desc = menu.Append(wx.ID_ANY, "Riassunto audio/video")
            item_media_tech = menu.Append(wx.ID_ANY, "Scheda tecnica audio/video")
        elif is_pdf_result:
            menu.AppendSeparator()
            item_pdf_describe = menu.Append(
                wx.ID_ANY, "Descrivi immagine da PDF"
            )
            item_pdfdoc = menu.Append(wx.ID_ANY, "PDF e testo…")
            item_pdfedit = menu.Append(wx.ID_ANY, "Scrivi nel PDF…")
            item_print_pdf = menu.Append(wx.ID_ANY, "Stampa il PDF (&Y)")
        item_read_doc = None
        item_copy_doc = None
        item_office_ro = None
        is_shell_doc = ext_sel in (
            ".pdf",
            ".docx",
            ".odt",
            ".txt",
            ".md",
            ".csv",
            ".log",
            ".rtf",
            ".html",
            ".htm",
            ".epub",
            ".doc",
        ) or is_pdf_result
        plain_edit = (
            rtad_textedit is not None
            and rtad_textedit.is_plain_editable(file_path)
        )
        office_edit = (
            rtad_textedit is not None
            and rtad_textedit.is_office_editable(file_path)
        )
        if is_shell_doc and not is_img_result:
            if not is_pdf_result:
                menu.AppendSeparator()
            if plain_edit:
                item_read_doc = menu.Append(wx.ID_ANY, "Modifica questo testo")
            elif office_edit:
                item_read_doc = menu.Append(wx.ID_ANY, "Apri e modifica testo")
            else:
                item_read_doc = menu.Append(
                    wx.ID_ANY, "Leggi documento (struttura e testo)"
                )
            item_copy_doc = menu.Append(
                wx.ID_ANY, "Copia testo del documento"
            )
            if (
                rtad_textedit is not None
                and rtad_textedit.is_office_readonly(file_path)
            ):
                item_office_ro = menu.Append(
                    wx.ID_ANY, "Apri in sola lettura con l'app predefinita"
                )
        if (
            item_read_doc is None
            and rtad_textedit is not None
            and rtad_textedit.is_plain_editable(file_path)
        ):
            item_read_doc = menu.Append(wx.ID_ANY, "Modifica questo testo")
        item_copy_image = menu.Append(wx.ID_ANY, "Copia Immagine")
        item_save_image = menu.Append(wx.ID_ANY, "Salva Immagine...")
        if has_att:
            item_copy_to = menu.Append(wx.ID_ANY, "Copia allegato PDF altrove...")
        else:
            item_copy_to = menu.Append(wx.ID_ANY, "Invia / Copia File in un'altra cartella...")
        item_open_folder = menu.Append(wx.ID_ANY, "Apri Cartella Contenitore")

        menu.AppendSeparator()
        sort_submenu = wx.Menu()
        item_sort_recent = sort_submenu.Append(wx.ID_ANY, "Dal Più Recente al Meno Recente")
        item_sort_oldest = sort_submenu.Append(wx.ID_ANY, "Dal Meno Recente al Più Recente")
        item_sort_name = sort_submenu.Append(wx.ID_ANY, "Alfabeticamente per Nome (A-Z)")
        menu.AppendSubMenu(sort_submenu, "Ordinamento Risultati")

        self.Bind(wx.EVT_MENU, lambda e: self.open_selected_file(), item_open)
        if item_browser is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, u=source_url: self.open_page_in_browser(u),
                item_browser,
            )
        if item_reader_url is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, u=source_url: self._open_http_page(
                    u, rtad_html_page.MSG_ANY_PAGE
                ),
                item_reader_url,
            )
        if item_img_url is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, u=source_url: describe_image_from_url_dialog(
                    self, speak=rtad_speak, url=u
                ),
                item_img_url,
            )
        if item_av_url is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, u=source_url: self.open_media_hub_dialog(
                    initial_url=u, clear_source=True
                ),
                item_av_url,
            )
        if item_gemini is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, item=item_data: self.on_result_gemini(item),
                item_gemini,
            )
        if item_open_msg is not None:
            self.Bind(wx.EVT_MENU, lambda e: self.open_selected_mail_message(), item_open_msg)
        if item_save_att is not None:
            self.Bind(wx.EVT_MENU, lambda e: self.save_attachment_pdf(item_data), item_save_att)
        self.Bind(wx.EVT_MENU, lambda e: wx.CallLater(250, self.speak_selected_preview), item_preview)
        self.Bind(wx.EVT_MENU, lambda e: self.copy_snippet_to_clipboard(snippet), item_copy_snippet)
        path_to_copy = source_url or file_path
        self.Bind(wx.EVT_MENU, lambda e: self.copy_path_to_clipboard(path_to_copy), item_copy_path)
        self.Bind(wx.EVT_MENU, lambda e: self.copy_text_to_clipboard(item_data, mode="clean"), item_copy_text)
        self.Bind(wx.EVT_MENU, lambda e: self.copy_text_to_clipboard(item_data, mode="full"), item_copy_ocr_full)
        if item_all is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=file_path, item=item_data: self.show_image_all_dialog(
                    p, item_data=item
                ),
                item_all,
            )
        if item_ocr is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e: self.show_image_analysis(file_path, mode="ocr"),
                item_ocr,
            )
        if item_alt is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e: self.show_image_analysis(file_path, mode="alt"),
                item_alt,
            )
        if item_describe is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e: self.show_image_analysis(file_path, mode="describe"),
                item_describe,
            )
        if item_alt_long is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e: self.show_image_analysis(file_path, mode="alt-long"),
                item_alt_long,
            )
        if item_labels is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e: self.show_image_analysis(file_path, mode="labels"),
                item_labels,
            )
        if item_tech is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e: self.show_image_analysis(file_path, mode="tech"),
                item_tech,
            )
        if item_media_all is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=media_for_actions: self.show_media_all_dialog(p),
                item_media_all,
            )
        if item_player is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=media_for_actions: self.on_player_dialog(path=p),
                item_player,
            )
        if item_hand is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=file_path: self.on_ripresa_file(path=p),
                item_hand,
            )
        if item_hand_video is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=media_for_actions: self.on_ripresa_file(path=p),
                item_hand_video,
            )
        if item_clip is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=media_for_actions: self.on_clip_dialog(path=p),
                item_clip,
            )
        if item_convert is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=media_for_actions: self.on_convert_dialog(path=p),
                item_convert,
            )
        if item_image_clip is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=file_path: self.on_image_dialog(path=p),
                item_image_clip,
            )
        if item_image_pdf is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=file_path: self.on_image_pdf(path=p),
                item_image_pdf,
            )
        if item_media_desc is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=media_for_actions: self.show_media_analysis(
                    p, mode="describe"
                ),
                item_media_desc,
            )
        if item_media_tech is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=media_for_actions: self.show_media_analysis(
                    p, mode="tech"
                ),
                item_media_tech,
            )
        if item_pdf_describe is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e: self.describe_image_from_pdf(file_path),
                item_pdf_describe,
            )
        if item_pdfdoc is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=file_path: self.on_pdfdoc_dialog(path=p),
                item_pdfdoc,
            )
        if item_pdfedit is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=file_path: self.on_pdfedit_dialog(path=p),
                item_pdfedit,
            )
        if item_print_pdf is not None:
            menu.Bind(
                wx.EVT_MENU,
                lambda e, p=file_path: wx.CallAfter(self._print_result_pdf, p),
                item_print_pdf,
            )
        if item_read_doc is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e: self.read_document_file(file_path),
                item_read_doc,
            )
        if item_copy_doc is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=file_path: self.copy_document_text_file(p),
                item_copy_doc,
            )
        if item_office_ro is not None:
            self.Bind(
                wx.EVT_MENU,
                lambda e, p=file_path: self.on_office_readonly(p),
                item_office_ro,
            )
        self.Bind(wx.EVT_MENU, lambda e: self.copy_image_to_clipboard(item_data), item_copy_image)
        self.Bind(wx.EVT_MENU, lambda e: self.save_image_to_file(item_data), item_save_image)
        if has_att:
            self.Bind(wx.EVT_MENU, lambda e: self.copy_file_to_destination(att_path), item_copy_to)
        else:
            self.Bind(wx.EVT_MENU, lambda e: self.copy_file_to_destination(file_path), item_copy_to)
        self.Bind(wx.EVT_MENU, lambda e: self.open_containing_folder(file_path), item_open_folder)

        self.Bind(wx.EVT_MENU, lambda e: self.change_sort_order("recent_first"), item_sort_recent)
        self.Bind(wx.EVT_MENU, lambda e: self.change_sort_order("oldest_first"), item_sort_oldest)
        self.Bind(wx.EVT_MENU, lambda e: self.change_sort_order("name"), item_sort_name)

        self.PopupMenu(menu)
        menu.Destroy()

    def _show_document_structure_frame(self, file_path, struct):
        """Mostra il lettore strutturato (tiene riferimento anti-GC)."""
        if not hasattr(self, "_doc_struct_frames") or self._doc_struct_frames is None:
            self._doc_struct_frames = []
        frm = DocumentStructureFrame(None, file_path, struct)

        def _cleanup(evt, frame=frm):
            try:
                if frame in self._doc_struct_frames:
                    self._doc_struct_frames.remove(frame)
            except Exception:
                pass
            evt.Skip()

        frm.Bind(wx.EVT_CLOSE, _cleanup)
        self._doc_struct_frames.append(frm)
        frm._rtad_frame = True
        frm.Show()
        if not _yield_to_modal(frm):
            frm.Raise()
        _present_later(frm)

    def _page_frames(self):
        if not hasattr(self, "_doc_struct_frames") or self._doc_struct_frames is None:
            self._doc_struct_frames = []
        return self._doc_struct_frames

    def _say_status(self, sentence):
        try:
            self.txt_status_progress.SetValue(sentence)
        except Exception:
            pass
        speak_accessible(sentence)

    def _open_http_page(self, url, sentence):
        url = (url or "").strip()
        if not url:
            self._say_status("Collegamento articolo non disponibile.")
            return
        if rtad_html_page is None:
            try:
                webbrowser.open(url)
            except Exception:
                self._say_status("Impossibile aprire la pagina.")
                return
            self._say_status("Pagina aperta nel browser di Windows.")
            return
        rtad_html_page.open_browser(
            speak_accessible, url, keep=self._page_frames()
        )
        self._say_status(sentence)

    def _open_message_html_or_viewer(self, path, index, query, cached_text, prefix):
        self._say_status("Apertura del messaggio. Attendere.")

        def work():
            msg = None
            try:
                if prefix == "[MBOX]":
                    msg = load_mbox_message_by_index(path, index)
                else:
                    try:
                        with open(path, "r", encoding="utf-8", errors="ignore") as handle:
                            msg = email.message_from_file(handle, policy=policy.default)
                    except Exception:
                        with open(path, "r", encoding="latin1", errors="ignore") as handle:
                            msg = email.message_from_file(handle, policy=policy.default)
            except Exception as exc:
                logging.warning(f"Lettura messaggio: {exc}")
                msg = None

            def show():
                opened = None
                if msg is not None and rtad_html_page is not None:
                    try:
                        opened = rtad_html_page.open_message_html(
                            speak_accessible, msg, keep=self._page_frames()
                        )
                    except Exception as exc:
                        logging.warning(f"Lettore HTML del messaggio: {exc}")
                        opened = None
                if opened is not None:
                    self._say_status(rtad_html_page.MSG_MAIL_HTML)
                    return
                if prefix == "[MBOX]":
                    viewer = MboxViewerFrame(
                        self, path, index, query, cached_text=cached_text
                    )
                    viewer.Show()
                    self._say_status("Messaggio aperto nel lettore della posta.")
                    return
                viewer = EmlViewerFrame(self, path, query)
                viewer.Show()
                self._say_status("Messaggio aperto nel lettore della posta.")

            wx.CallAfter(show)

        threading.Thread(target=work, daemon=True).start()

    def _listed_source_url(self, file_path):
        """Indirizzo Internet della riga in elenco, se il file è stato scaricato da lì."""
        try:
            norm = os.path.normpath(file_path or "")
        except Exception:
            return ""
        for item in list(getattr(self, "current_matches", None) or []):
            fp = (item or {}).get("file_path") or ""
            if not fp:
                continue
            try:
                if os.path.normpath(fp) == norm:
                    return ((item or {}).get("source_url") or "").strip()
            except Exception:
                continue
        return ""

    def _show_html_browser(self, file_path, page_url=""):
        """Pagina HTML: intestazioni e link, dentro RTAD."""
        if rtad_html_page is None:
            rtad_speak("Lettore pagina non disponibile.")
            return
        if not hasattr(self, "_doc_struct_frames") or self._doc_struct_frames is None:
            self._doc_struct_frames = []
        rtad_html_page.open_browser(
            rtad_speak,
            file_path,
            keep=self._doc_struct_frames,
            page_url=page_url or "",
        )

    def _show_epub_reader(self, file_path):
        """Un capitolo EPUB nella stessa finestra della pagina HTML."""
        if rtad_html_page is None:
            rtad_speak("Lettore capitolo non disponibile.")
            return
        if not hasattr(self, "_doc_struct_frames") or self._doc_struct_frames is None:
            self._doc_struct_frames = []
        rtad_html_page.open_epub(
            rtad_speak,
            file_path,
            keep=self._doc_struct_frames,
            on_figure=self.show_image_all_dialog,
        )

    def _offer_pdf_scan_describe(self, file_path, struct=None):
        """PDF senza testo ma con immagini: proponi Descrivi, altrimenti lettore."""
        name = os.path.basename(file_path) if file_path else "PDF"
        extra = ""
        if struct and (struct.get("message") or "").strip():
            extra = (struct.get("message") or "").strip() + "\n\n"
        dlg = wx.MessageDialog(
            self,
            f"{extra}"
            f"«{name}» non contiene testo estraibile ma contiene immagini "
            f"(probabile scansione).\n\n"
            f"Vuoi descrivere ora l'immagine principale?\n"
            f"Sì = Descrivi immagine da PDF\n"
            f"No = apri comunque il lettore documento",
            "PDF scansione",
            wx.YES_NO | wx.ICON_QUESTION,
        )
        try:
            dlg.SetYesNoLabels("&Descrivi immagine", "&Apri lettore")
        except Exception:
            pass
        try:
            choice = dlg.ShowModal()
        finally:
            dlg.Destroy()
        if choice == wx.ID_YES:
            self.describe_image_from_pdf(file_path, mode="describe")
            return
        if struct is not None:
            self._show_document_structure_frame(file_path, struct)
            rtad_speak(
                "Lettore aperto senza testo. "
                "Puoi usare Strumenti → Descrivi immagine da PDF in qualsiasi momento."
            )
        else:
            rtad_speak(
                "Nessun testo estraibile. "
                "Usa Strumenti → Descrivi immagine da PDF."
            )

    def read_document_file(self, file_path, line_number=None, quiet=False):
        """Apre lettore strutturato (DOCX/EPUB/PDF) o testo piano (altro)."""
        if not file_path or not os.path.isfile(file_path):
            rtad_speak("File non trovato.")
            return
        if rtad_textedit is not None and rtad_textedit.is_office_editable(file_path):
            rtad_textedit.open_editor(
                self,
                lambda m: speak_accessible(m, force=True),
                file_path,
                line_number=line_number,
            )
            return
        if rtad_textedit is not None and rtad_textedit.is_plain_editable(file_path):
            rtad_textedit.open_editor(
                self,
                lambda m: speak_accessible(m, force=True),
                file_path,
                line_number=line_number,
            )
            return
        name = os.path.basename(file_path)
        if not quiet:
            if rtad_textedit is not None and rtad_textedit.is_kept_report(file_path):
                rtad_speak(rtad_textedit.report_open_sentence())
            else:
                rtad_speak(f"Lettura di «{name}» in corso…")

        def _work():
            if file_path.lower().endswith(".rtad.txt"):
                apply_glossary_to_rtad_txt_file(file_path)
            ext = os.path.splitext(file_path)[1].lower()
            if ext in (".html", ".htm") and rtad_html_page is not None:
                page_url = self._listed_source_url(file_path)
                wx.CallAfter(self._show_html_browser, file_path, page_url)
                return
            if ext == ".epub" and rtad_html_page is not None:
                wx.CallAfter(self._show_epub_reader, file_path)
                return
            if rtad_docstruct is not None and ext in (".docx", ".odt", ".epub", ".doc", ".pdf"):
                try:
                    struct = rtad_docstruct.extract_document_structure(file_path)
                except Exception as e:
                    struct = {
                        "ok": False,
                        "has_structure": False,
                        "outline": [],
                        "links": [],
                        "body": "",
                        "plain": "",
                        "message": f"Errore analisi struttura: {e}",
                    }
                body = (struct.get("body") or struct.get("plain") or "").strip()
                if not body and ext in (".docx", ".odt", ".epub", ".pdf"):
                    plain = extract_document_text(file_path)
                    if plain:
                        struct["body"] = plain
                        struct["plain"] = plain
                        struct["ok"] = True
                        body = plain
                if ext == ".pdf" and body and hasattr(
                    rtad_docstruct, "enrich_pdf_structure_with_text"
                ):
                    try:
                        struct = rtad_docstruct.enrich_pdf_structure_with_text(
                            struct, body
                        )
                        body = (
                            struct.get("body") or struct.get("plain") or body
                        ).strip()
                    except Exception:
                        pass
                if body or struct.get("has_structure") or (
                    struct.get("message") and ext in (".doc", ".pdf")
                ):
                    if (
                        not body
                        and not struct.get("has_structure")
                        and ext == ".pdf"
                        and get_best_pdf_page_image(file_path)
                    ):
                        wx.CallAfter(
                            self._offer_pdf_scan_describe, file_path, struct
                        )
                        return
                    wx.CallAfter(
                        self._show_document_structure_frame, file_path, struct
                    )
                    if not body and not struct.get("has_structure"):
                        wx.CallAfter(
                            rtad_speak,
                            struct.get("message") or "Nessun testo estraibile.",
                        )
                    return

            text = extract_document_text(file_path)
            if not (text or "").strip():
                if ext == ".pdf" and get_best_pdf_page_image(file_path):
                    wx.CallAfter(self._offer_pdf_scan_describe, file_path, None)
                    return
                msg = (
                    "Nessun testo estraibile da questo file "
                    "(formato non supportato, protetto o vuoto)."
                )
                wx.CallAfter(rtad_speak, msg)
                return

            def _show():
                self._show_document_structure_frame(
                    file_path,
                    {
                        "ok": True,
                        "has_structure": False,
                        "outline": [],
                        "links": [],
                        "body": text,
                        "plain": text,
                        "message": (
                            rtad_textedit.report_open_sentence()
                            if rtad_textedit is not None
                            and rtad_textedit.is_kept_report(file_path)
                            else "Testo del documento."
                        ),
                    },
                )

            wx.CallAfter(_show)

        threading.Thread(target=_work, daemon=True).start()

    def copy_document_text_file(self, file_path):
        """Copia negli appunti il testo estratto dal documento."""
        if not file_path or not os.path.isfile(file_path):
            rtad_speak("File non trovato.")
            return
        name = os.path.basename(file_path)
        rtad_speak(f"Estrazione testo da «{name}»…")

        def _work():
            if file_path.lower().endswith(".rtad.txt"):
                apply_glossary_to_rtad_txt_file(file_path)
            text = extract_document_text(file_path)
            if rtad_docstruct is not None and hasattr(
                rtad_docstruct, "format_document_copy"
            ):
                try:
                    text = rtad_docstruct.format_document_copy(file_path, text)
                except Exception:
                    pass
            if not (text or "").strip():
                ext = os.path.splitext(file_path)[1].lower()
                if ext == ".pdf" and get_best_pdf_page_image(file_path):
                    msg = (
                        "PDF scansionato: nessun testo da copiare. "
                        "Usa «Descrivi immagini del PDF» o Copia Immagine dai risultati."
                    )
                else:
                    msg = "Nessun testo da copiare da questo file."

                def _say(m=msg):
                    try:
                        self.txt_status_progress.SetValue(m)
                    except Exception:
                        pass
                    rtad_speak(m)

                wx.CallAfter(_say)
                return

            def _copy():
                if wx.TheClipboard.Open():
                    wx.TheClipboard.SetData(wx.TextDataObject(text))
                    wx.TheClipboard.Close()
                    done = "Testo del documento copiato negli appunti."
                    try:
                        self.txt_status_progress.SetValue(done)
                    except Exception:
                        pass
                    rtad_speak(done)
                else:
                    fail = "Impossibile aprire gli appunti."
                    try:
                        self.txt_status_progress.SetValue(fail)
                    except Exception:
                        pass
                    rtad_speak(fail)

            wx.CallAfter(_copy)

        threading.Thread(target=_work, daemon=True).start()

    def show_image_analysis(
        self,
        file_path,
        mode="describe",
        copy_only=False,
        delete_after=False,
        sections=None,
        *,
        source_path="",
        image_url="",
        page_url="",
        from_screen=False,
        post_text="",
        image_index=0,
        image_count=0,
        on_done_cb=None,
        offer_keep=False,
        save_stem="",
        save_dir="",
    ):
        """Descrivi / etichette / scheda tecnica su un file immagine."""
        run_image_analysis(
            self,
            file_path,
            mode=mode,
            copy_only=copy_only,
            delete_after=delete_after,
            speak=rtad_speak,
            sections=sections,
            source_path=source_path,
            image_url=image_url,
            page_url=page_url,
            from_screen=from_screen,
            post_text=post_text,
            image_index=image_index,
            image_count=image_count,
            on_done_cb=on_done_cb,
            offer_keep=offer_keep,
            save_stem=save_stem,
            save_dir=save_dir,
        )

    def show_image_all_dialog(self, file_path, item_data=None):
        """Dialogo unico «Tutto sull'immagine» → subito analisi dopo Avvia."""
        if not file_path or not os.path.isfile(file_path):
            rtad_speak("File immagine non trovato.")
            return
        label = os.path.basename(file_path)
        if rtad_ocr is not None:
            try:
                label = rtad_ocr.image_report_name(file_path) or label
            except Exception:
                pass
        dlg = ImageSectionsDialog(
            self,
            title="Tutto sull'immagine",
            context_label=label,
        )
        try:
            if dlg.ShowModal() != wx.ID_OK:
                return
            sel = dlg.selections()
        finally:
            dlg.Destroy()
        # Solo OCR → stessa finestra dedicata (gemello SA / percorso papà)
        only_ocr = bool(sel.get("include_ocr")) and not any(
            [
                sel.get("include_alt"),
                sel.get("include_describe"),
                sel.get("include_labels"),
                sel.get("include_tech"),
            ]
        )
        item = item_data or {}
        image_url = (item.get("image_url") or "").strip()
        page_url = (item.get("page_url") or "").strip()
        source = (item.get("source_url") or "").strip()
        found = (item.get("post_text") or "").strip()
        if rtad_ocr is not None and source:
            try:
                if rtad_ocr.is_likely_image_url(source):
                    if not image_url:
                        image_url = source
                elif not page_url:
                    page_url = source
            except Exception:
                pass
        keep_source = (item.get("source_path") or "").strip()
        keep_stem = (item.get("save_stem") or "").strip()
        keep_dir = (item.get("save_dir") or "").strip()
        keep_offer = bool(item.get("offer_keep"))
        if only_ocr:
            self.show_image_analysis(
                file_path,
                mode="ocr",
                image_url=image_url,
                page_url=page_url,
                post_text=found,
                source_path=keep_source,
                offer_keep=keep_offer,
                save_stem=keep_stem,
                save_dir=keep_dir,
            )
        else:
            self.show_image_analysis(
                file_path,
                mode="all",
                sections=sel,
                source_path=keep_source,
                offer_keep=keep_offer,
                save_stem=keep_stem,
                save_dir=keep_dir,
                image_url=image_url,
                page_url=page_url,
                post_text=found,
            )

    def _pick_image_path_for_tools(self):
        """Risultato selezionato se immagine, altrimenti FileDialog."""
        path = ""
        sel = self.lst_results.GetSelection()
        if sel != wx.NOT_FOUND and sel in self.file_map:
            cand = self.file_map[sel].get("file_path") or ""
            ext = os.path.splitext(cand)[1].lower()
            if cand and os.path.isfile(cand) and ext in IMG_EXTS:
                path = cand
        if path:
            return path
        with wx.FileDialog(
            self,
            "Scegli un'immagine",
            wildcard=(
                "Immagini|"
                "*.jpg;*.jpeg;*.png;*.gif;*.bmp;*.tif;*.tiff;*.webp;*.jfif|"
                "Tutti i file|*.*"
            ),
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as fd:
            if fd.ShowModal() != wx.ID_OK:
                return ""
            return fd.GetPath()

    def on_image_all_dialog(self, event=None):
        """Strumenti → Tutto sull'immagine."""
        path = self._pick_image_path_for_tools()
        if not path:
            return
        item = None
        sel = self.lst_results.GetSelection()
        if sel != wx.NOT_FOUND and sel in self.file_map:
            cand = self.file_map[sel]
            if (cand.get("file_path") or "") == path:
                item = cand
        self.show_image_all_dialog(path, item_data=item)

    def on_image_ocr_dialog(self, event=None):
        """Strumenti → Leggi testo nell'immagine (OCR) — gemello SA."""
        path = self._pick_image_path_for_tools()
        if path:
            self.show_image_analysis(path, mode="ocr")

    def open_media_hub_dialog(
        self,
        initial_path="",
        initial_url="",
        preset_sections=None,
        *,
        clear_source=False,
        notice="",
    ):
        """Hub unificato: filtro Audio/Video, Strumenti, scorciatoia URL."""
        if getattr(self, "_media_hub_open", False):
            return
        path = "" if clear_source else (initial_path or "").strip()
        if not clear_source and not path:
            sel = self.lst_results.GetSelection()
            if sel != wx.NOT_FOUND and sel in self.file_map:
                cand = self.file_map[sel].get("file_path") or ""
                ext = os.path.splitext(cand)[1].lower()
                if cand and os.path.isfile(cand) and ext in MEDIA_EXTS:
                    path = cand
        presets = preset_sections
        if presets is None:
            presets = getattr(self, "_last_media_sections", None)
        self.show_media_all_dialog(
            path if path and os.path.isfile(path) else "",
            delete_after=False,
            initial_url=initial_url,
            show_source=True,
            preset_sections=presets,
            notice=notice,
        )

    def _download_should_abort(self, token):
        if int(getattr(self, "_media_download_gen", 0) or 0) != int(token):
            return True
        return bool(getattr(self, "_media_download_cancel", False))

    def _close_download_frame(self):
        frame = getattr(self, "_media_download_frame", None)
        self._media_download_frame = None
        if frame is None:
            return
        try:
            frame.finish_cancel()
        except Exception:
            pass
        try:
            frame.allow_close()
        except Exception:
            pass
        try:
            frame.Destroy()
        except Exception:
            pass

    def _open_download_frame(self):
        self._close_download_frame()
        frame = MediaDownloadFrame(self._on_download_cancel)
        self._media_download_frame = frame
        frame.present()

    def _ensure_media_progress_frame(self):
        """La stessa finestra, con Annulla, per lo scarico e per l'analisi."""
        frame = getattr(self, "_media_download_frame", None)
        alive = False
        if frame is not None:
            try:
                alive = not frame.IsBeingDeleted()
            except Exception:
                alive = False
        if not alive:
            self._media_download_frame = None
            frame = MediaDownloadFrame(self._on_download_cancel)
            self._media_download_frame = frame
            frame.present()
            return frame
        try:
            frame.arm_cancel(self._on_download_cancel)
        except Exception:
            pass
        return frame

    def _release_download_flag(self):
        self._media_download_busy = False
        if not getattr(self, "_media_analysis_path", ""):
            self._media_analysis_busy = False
            self._media_abort = False

    def _say_exact_status(self, message):
        msg = (message or "").strip()
        if not msg:
            return
        try:
            self._set_media_progress(0, msg)
        except Exception:
            pass
        try:
            if self.txt_status_progress:
                self.txt_status_progress.SetValue(msg)
        except Exception:
            pass
        frame = getattr(self, "_media_download_frame", None)
        if frame is not None:
            try:
                frame.set_status(msg)
            except Exception:
                pass
        rtad_speak(msg)

    def _on_download_cancel(self):
        """Annulla lo scarico o l'analisi in corso. RTAD resta aperto."""
        if getattr(self, "_media_download_busy", False):
            self._media_download_cancel = True
            self._release_download_flag()
            self._media_analysis_busy = False
            self._media_abort = False
            self._media_cancel_spoken = True
            msg = (
                rtad_media.DOWNLOAD_CANCELLED_MESSAGE
                if rtad_media is not None
                else "Scaricamento annullato."
            )
            self._say_exact_status(msg)
            frame = getattr(self, "_media_download_frame", None)
            if frame is not None:
                try:
                    frame.finish_cancel()
                except Exception:
                    pass
            return
        if getattr(self, "_media_analysis_busy", False):
            self._media_abort = True
            self._media_analysis_gen = int(
                getattr(self, "_media_analysis_gen", 0) or 0
            ) + 1
            self._media_analysis_busy = False
            self._media_analysis_path = ""
            self._media_cancel_spoken = True
            self._say_exact_status("Analisi annullata.")
            frame = getattr(self, "_media_download_frame", None)
            if frame is not None:
                try:
                    frame.finish_cancel()
                except Exception:
                    pass
            return
        self._close_download_frame()

    def _begin_url_media_download(self, url, sections, browser=""):
        """Scarica l'indirizzo. Il login si chiede solo col consenso."""
        if rtad_media is None:
            rtad_speak("Modulo media non disponibile.")
            return
        sections = sections if isinstance(sections, dict) else {}

        def _exact_status(message):
            text = (message or "").strip()
            try:
                if text == rtad_media.COURSE_SESSION_MISSING or text.startswith(
                    rtad_media.COURSE_MANY_LESSONS
                ):
                    self.txt_status_progress.SetValue(text)
            except Exception:
                pass

        def _back_to_hub(message, keep_login=False, end_download=True):
            if end_download:
                self._release_download_flag()
                self._close_download_frame()
            self._set_media_progress(0, message)
            _exact_status(message)
            logging.warning("RTAD download da pagina: %s", message)
            preset = dict(self._last_media_sections or {})
            if keep_login and browser:
                preset["use_browser_login"] = True
            self.open_media_hub_dialog(
                initial_url=url, preset_sections=preset, notice=message
            )

        if getattr(self, "_media_analysis_busy", False) or getattr(
            self, "_media_download_busy", False
        ):
            rtad_speak(
                "Analisi già in corso. Attendi il risultato, "
                "poi potrai avviarne un'altra."
            )
            return
        if rtad_media.url_is_drm_service(url):
            _back_to_hub(rtad_media.DRM_CLOSED_MESSAGE)
            return
        self._media_download_gen = int(getattr(self, "_media_download_gen", 0) or 0) + 1
        token = self._media_download_gen
        self._media_download_cancel = False
        self._media_cancel_spoken = False
        self._media_download_busy = True
        rtad_speak("Download audio/video in corso…")
        self._open_download_frame()
        self._set_media_progress(3, "Download audio/video…")

        def _work(browser=browser, token=token):
            def _still():
                return int(getattr(self, "_media_download_gen", 0) or 0) == int(token)

            res = rtad_media.materialize_media_from_url(
                url,
                on_progress=self._media_progress_cb,
                browser=browser,
                should_abort=lambda token=token: self._download_should_abort(token),
            )
            cancelled = bool(res.get("cancelled")) or (
                (res.get("error") or "").strip()
                == rtad_media.DOWNLOAD_CANCELLED_MESSAGE
            )
            if cancelled or not _still():
                path = res.get("path") or ""

                def _stopped(path=path, token=token):
                    if path and rtad_media is not None:
                        try:
                            rtad_media.cleanup_temp_media(path)
                        except Exception:
                            pass
                    if int(getattr(self, "_media_download_gen", 0) or 0) != int(token):
                        return
                    self._release_download_flag()
                    self._media_analysis_busy = False
                    self._media_abort = False
                    if not getattr(self, "_media_cancel_spoken", False):
                        self._say_exact_status(rtad_media.DOWNLOAD_CANCELLED_MESSAGE)
                        frame = getattr(self, "_media_download_frame", None)
                        if frame is not None:
                            try:
                                frame.finish_cancel()
                            except Exception:
                                pass

                wx.CallAfter(_stopped)
                return
            if not res.get("ok") or not res.get("path"):
                if res.get("needs_browser_login") and not browser:
                    def _ask():
                        self._release_download_flag()
                        self._close_download_frame()
                        chosen, blocked = rtad_media.prepare_browser_cookies(
                            self, rtad_speak
                        )
                        if not chosen:
                            err = (
                                blocked
                                or res.get("error")
                                or rtad_media.CONSENT_REFUSED_MESSAGE
                            )
                            _back_to_hub(err)
                            return
                        self._begin_url_media_download(
                            url, sections, browser=chosen
                        )

                    wx.CallAfter(_ask)
                    return
                err = (res.get("error") or "").strip()
                try:
                    if rtad_media.course_page_url(url) and (
                        not err
                        or "risposta vuota" in err.lower()
                    ) and not err.startswith(rtad_media.COURSE_MANY_LESSONS):
                        err = rtad_media.COURSE_SESSION_MISSING
                except Exception:
                    pass
                if not err:
                    err = "Download media non riuscito."

                def _fail(err=err, keep=bool(browser), token=token):
                    if int(getattr(self, "_media_download_gen", 0) or 0) != int(token):
                        return
                    _back_to_hub(err, keep_login=keep)

                wx.CallAfter(_fail)
                return

            def _open_downloaded(path=res["path"], sections=sections, token=token):
                if int(getattr(self, "_media_download_gen", 0) or 0) != int(token):
                    if path and rtad_media is not None:
                        try:
                            rtad_media.cleanup_temp_media(path)
                        except Exception:
                            pass
                    return
                if getattr(self, "_media_download_cancel", False):
                    if path and rtad_media is not None:
                        try:
                            rtad_media.cleanup_temp_media(path)
                        except Exception:
                            pass
                    self._release_download_flag()
                    return
                self._release_download_flag()
                self.show_media_analysis(
                    path, mode="all", sections=sections, delete_after=True
                )

            wx.CallAfter(_open_downloaded)

        threading.Thread(target=_work, daemon=True).start()

    def show_media_all_dialog(
        self,
        file_path,
        delete_after=False,
        initial_url="",
        show_source=True,
        preset_sections=None,
        notice="",
    ):
        """Dialogo hub «Tutto sull'audio/video» → analisi dopo Avvia."""
        if getattr(self, "_media_hub_open", False):
            return
        self._media_hub_open = True
        spoken = (notice or "").strip()
        dlg = MediaSectionsDialog(
            self,
            title="Tutto sull'audio/video",
            context_label=os.path.basename(file_path) if file_path else "",
            show_source=show_source,
            initial_path=file_path or "",
            initial_url=initial_url or "",
            preset_sections=preset_sections,
            notice=spoken,
        )
        if spoken:
            wx.CallAfter(rtad_speak, spoken)
        try:
            if dlg.ShowModal() != wx.ID_OK:
                if delete_after and file_path and rtad_media is not None:
                    try:
                        rtad_media.cleanup_temp_media(file_path)
                    except Exception:
                        pass
                if self.combo_filter.GetSelection() == 2:
                    rtad_speak(
                        "Hub chiuso. Per riaprirlo: Strumenti → "
                        "Tutto sull'audio/video, oppure Invio sul filtro."
                    )
                return
            sel = dlg.selections()
        finally:
            dlg.Destroy()
            self._media_hub_open = False

        self._last_media_sections = {
            "include_tech": bool(sel.get("include_tech", True)),
            "include_describe": bool(sel.get("include_describe", True)),
            "describe_detail": bool(sel.get("describe_detail", False)),
            "describe_timestamps": bool(sel.get("describe_timestamps", False)),
            "include_transcript": bool(sel.get("include_transcript", False)),
            "transcript_engine": sel.get("transcript_engine") or "gemini",
            "include_timestamps": bool(sel.get("include_timestamps", False)),
            "translate_transcript": bool(sel.get("translate_transcript", False)),
            "translate_lang": sel.get("translate_lang") or "it",
        }
        url = (sel.get("url") or "").strip()
        path = (sel.get("file_path") or file_path or "").strip()
        if url:
            browser = ""
            if sel.get("use_browser_login"):
                if rtad_media is not None and rtad_media.url_is_drm_service(url):
                    msg = rtad_media.DRM_CLOSED_MESSAGE
                    self._set_media_progress(0, msg)
                    rtad_speak(msg)
                    self.open_media_hub_dialog(
                        initial_url=url,
                        preset_sections=self._last_media_sections,
                    )
                    return
                browser, blocked = (
                    rtad_media.prepare_browser_cookies(self, rtad_speak)
                    if rtad_media is not None
                    else ("", "Consenso non dato. I cookie non si leggono.")
                )
                if not browser:
                    msg = blocked or (
                        rtad_media.CONSENT_REFUSED_MESSAGE
                        if rtad_media is not None
                        else "Consenso non dato. I cookie non si leggono."
                    )
                    self._set_media_progress(0, msg)
                    rtad_speak(msg)
                    self.open_media_hub_dialog(
                        initial_url=url,
                        preset_sections=self._last_media_sections,
                    )
                    return
            self._begin_url_media_download(url, sel, browser=browser)
            return

        if not path or not os.path.isfile(path):
            rtad_speak("File audio/video non trovato.")
            self.open_media_hub_dialog(
                initial_url=url, preset_sections=self._last_media_sections
            )
            return
        if getattr(self, "_media_analysis_busy", False):
            rtad_speak(
                "Analisi già in corso. Attendi il risultato, "
                "poi potrai avviarne un'altra."
            )
            self.open_media_hub_dialog(preset_sections=self._last_media_sections)
            return
        self.show_media_analysis(
            path, mode="all", sections=sel, delete_after=delete_after
        )

    def on_media_all_dialog(self, event=None):
        """Strumenti → hub audio/video (file e/o URL + sezioni)."""
        self.open_media_hub_dialog()

    def _prefer_kept_media_path(self, path=""):
        """Se c'è la copia salvata del temp, usa quella (cartella e titolo)."""
        path = (path or "").strip()
        if not path:
            return path
        try:
            key = os.path.normcase(os.path.abspath(path))
        except Exception:
            return path
        for frm in getattr(self, "_image_info_frames", None) or []:
            kept = getattr(frm, "_kept_dest", "") or ""
            if not kept or not os.path.isfile(kept):
                continue
            try:
                img = os.path.normcase(os.path.abspath(frm.image_path or ""))
                kept_n = os.path.normcase(os.path.abspath(kept))
            except Exception:
                continue
            if key in (img, kept_n):
                return kept
        return path

    def _on_media_file_kept(self, src_path, dest_path):
        """Dopo Salva audio/video: elenco e Taglia usano la copia salvata."""
        src = os.path.normpath(src_path or "")
        dest = os.path.normpath(dest_path or "")
        if not src or not dest or not os.path.isfile(dest):
            return
        try:
            src_key = os.path.normcase(src)
        except Exception:
            return
        listed = getattr(self, "_listed_url_media_path", "") or ""
        if listed:
            try:
                if os.path.normcase(os.path.normpath(listed)) == src_key:
                    self._listed_url_media_path = dest
            except Exception:
                pass
        any_changed = False
        for item in getattr(self, "current_matches", None) or []:
            if not isinstance(item, dict):
                continue
            item_changed = False
            for key in ("file_path", "media_path"):
                cur = item.get(key) or ""
                if not cur:
                    continue
                try:
                    if os.path.normcase(os.path.normpath(cur)) == src_key:
                        item[key] = dest
                        item_changed = True
                        any_changed = True
                except Exception:
                    continue
            if item_changed:
                item["file_name"] = os.path.splitext(os.path.basename(dest))[0]
        if any_changed:
            try:
                self.update_list_display()
            except Exception:
                pass

    def on_dictate_dialog(self, event=None):
        """Strumenti → dettatura vocale (2.0.19)."""
        if rtad_dictate is None:
            speak_accessible("Modulo dettatura non disponibile.")
            return
        try:
            opened = rtad_dictate.open_dialog(self, speak_accessible)
            _yield_to_modal(opened)
        except Exception as exc:
            logging.exception("on_dictate_dialog")
            speak_accessible(f"Errore nella dettatura: {exc}")

    def on_record_dialog(self, event=None):
        """Strumenti → registratore audio (2.0.33)."""
        if rtad_record is None:
            speak_accessible("Modulo registratore non disponibile.", force=True)
            return
        try:
            opened = rtad_record.open_dialog(
                self,
                lambda text: speak_accessible(text, force=True),
                config_dir=CONFIG_DIR,
                on_saved=self._record_saved,
                open_player=self._record_open_player,
                delay_save_voice=False,
            )
            _yield_to_modal(opened)
        except Exception as exc:
            logging.exception("on_record_dialog")
            speak_accessible(f"Errore nel registratore: {exc}", force=True)

    def _record_saved(self, path):
        if not path or not os.path.isfile(path):
            return
        try:
            self.show_shell_target_in_list(path, announce=False, take_focus=False)
        except Exception:
            logging.exception("record in elenco")

    def _record_open_player(self, path):
        if path and os.path.isfile(path):
            self.on_player_dialog(path=path)

    def on_camera_dialog(self, event=None):
        """Strumenti → fotocamera (2.0.11)."""
        if rtad_ripresa is None:
            speak_accessible("Modulo fotocamera non disponibile.")
            return
        try:
            rtad_ripresa.open_camera(self, speak_accessible)
        except Exception as exc:
            logging.exception("on_camera_dialog")
            speak_accessible(f"Errore nella fotocamera: {exc}")

    def on_ripresa_file(self, event=None, path=""):
        """Com'è questa foto, oppure Com'è questo video (2.0.11)."""
        if rtad_ripresa is None:
            speak_accessible("Modulo fotocamera non disponibile.")
            return
        path = path or ""
        if not path or not os.path.isfile(path):
            speak_accessible("Il file non c'è più.")
            return
        try:
            rtad_ripresa.open_file_report(self, speak_accessible, path)
        except Exception as exc:
            logging.exception("on_ripresa_file")
            speak_accessible(f"Errore nel giudizio: {exc}")

    def on_player_dialog(self, event=None, path=""):
        """Strumenti → riproduttore audio/video (2.0.8)."""
        if rtad_player is None:
            speak_accessible("Modulo riproduttore non disponibile.", force=True)
            return
        path = self._prefer_kept_media_path(path) if path else ""
        try:
            opened = rtad_player.open_dialog(
                self,
                lambda text: speak_accessible(text, force=True),
                path=path or "",
                config_dir=CONFIG_DIR,
                clipboard_paths=paths_from_windows_clipboard,
            )
            _yield_to_modal(opened)
        except Exception as exc:
            logging.exception("on_player_dialog")
            speak_accessible(f"Errore nel riproduttore: {exc}", force=True)

    def on_player_windows_default(self, event=None):
        """Strumenti → apre le impostazioni Windows sulle app predefinite.

        L'Add-on non registra associazioni: le mette la Standalone installata.
        Da qui si apre comunque la finestra di Windows per sceglierle.
        """
        msg = (
            "Apro le impostazioni di Windows per le app predefinite. "
            "Lì puoi scegliere Riproduttore RTAD per audio e video, "
            "se hai la Standalone installata: "
            "Sempre, oppure Solo una volta da Apri con."
        )
        speak_accessible(msg, force=True)
        try:
            os.startfile("ms-settings:defaultapps")
        except Exception:
            try:
                subprocess.Popen(
                    ["cmd", "/c", "start", "", "ms-settings:defaultapps"],
                    shell=False,
                )
            except Exception as exc:
                logging.exception("on_player_windows_default")
                speak_accessible(
                    f"Non riesco ad aprire le impostazioni di Windows: {exc}",
                    force=True,
                )

    def on_pdf_windows_default(self, event=None):
        """Strumenti → apre le impostazioni Windows sulle app predefinite, per i PDF.

        L'Add-on non registra associazioni: le mette la Standalone installata.
        """
        msg = (
            "Apro le impostazioni di Windows per le app predefinite. "
            "Lì puoi scegliere Ricerca Testuale Accesso Digitale per i PDF, "
            "se hai la Standalone installata: "
            "Sempre, oppure Solo una volta da Apri con. "
            "Portable e Add-on non registrano l'associazione."
        )
        speak_accessible(msg, force=True)
        try:
            os.startfile("ms-settings:defaultapps")
        except Exception:
            try:
                subprocess.Popen(
                    ["cmd", "/c", "start", "", "ms-settings:defaultapps"],
                    shell=False,
                )
            except Exception as exc:
                logging.exception("on_pdf_windows_default")
                speak_accessible(
                    f"Non riesco ad aprire le impostazioni di Windows: {exc}",
                    force=True,
                )

    def _show_status(self, phrase):
        phrase = (phrase or "").strip()
        try:
            self.txt_status_progress.SetValue(phrase)
        except Exception:
            pass
        speak_accessible(phrase, force=True)

    def on_operator(self, event=None):
        """Strumenti → operatore. Legge la finestra che non è RTAD."""
        if rtad_operator is None:
            self._show_status("Operatore non disponibile.")
            return
        rtad_operator.open_operator(
            self, lambda m: speak_accessible(m, force=True)
        )

    def on_text_editor(self, event=None, path=""):
        """Strumenti → editor di testi semplici, come il Blocco note."""
        if rtad_textedit is None:
            self._show_status("Editor di testo non disponibile.")
            return
        target = path or ""
        if not target:
            now = time.monotonic()
            if now - getattr(self, "_blank_editor_at", 0.0) < 0.05:
                return
            self._blank_editor_at = now
        if target and rtad_textedit.is_kept_report(target):
            self._open_kept_report(target)
            return
        if (
            target
            and not rtad_textedit.is_plain_editable(target)
            and not rtad_textedit.is_office_editable(target)
        ):
            target = ""
        if target and os.path.isfile(target):
            try:
                self.show_shell_target_in_list(target, announce=False)
            except Exception:
                pass
        rtad_textedit.open_editor(self, lambda m: speak_accessible(m, force=True), target)

    def _open_kept_report(self, path):
        """Un .rtad.txt o .chat.txt arriva come .txt. Si apre il resoconto."""
        try:
            self.show_shell_target_in_list(path, announce=False, take_focus=False)
        except Exception:
            pass
        linked = ""
        try:
            linked = self._linked_media_beside_text(path)
        except Exception:
            linked = ""
        if linked:
            self._show_linked_choice(path, linked)
            return
        phrase = rtad_textedit.report_open_sentence()
        self._show_status(phrase)
        self.read_document_file(path, quiet=True)

    def on_text_windows_default(self, event=None):
        """Strumenti → app predefinite, per i .txt e per i documenti."""
        if rtad_textedit is None:
            self._show_status(
                "Non riesco ad aprire le impostazioni di Windows."
            )
            return
        _ok, msg = rtad_textedit.open_default_apps()
        self._show_status(msg)

    def on_office_readonly(self, path):
        """Apre Word, RTF e simili in sola lettura, con l'app predefinita."""
        if rtad_textedit is None:
            self._show_status("Apertura in sola lettura non disponibile.")
            return
        _ok, msg = rtad_textedit.open_readonly_default(path)
        self._show_status(msg)

    def on_clip_dialog(self, event=None, path=""):
        """Strumenti → taglia e unisci audio o video."""
        if rtad_clip is None:
            speak_accessible("Modulo taglia e unisci non disponibile.", force=True)
            return
        path = self._prefer_kept_media_path(path)
        paths = [path] if path else []
        _yield_to_modal(
            rtad_clip.open_dialog(
                self,
                lambda text: speak_accessible(text, force=True),
                paths,
            )
        )

    def on_image_dialog(self, event=None, path=""):
        if rtad_image is None:
            speak_accessible(
                "Modulo taglia e unisci immagini non disponibile.",
                force=True,
            )
            return
        paths = [path] if path else []
        _yield_to_modal(
            rtad_image.open_dialog(
                self,
                lambda text: speak_accessible(text, force=True),
                paths,
            )
        )

    def on_image_pdf(self, event=None, path="", paths=None):
        if rtad_image is None:
            speak_accessible(
                "Modulo taglia e unisci immagini non disponibile.",
                force=True,
            )
            return
        items = [p for p in (paths or []) if p]
        if path:
            items.insert(0, path)
        _yield_to_modal(
            rtad_image.open_dialog(
                self,
                lambda text: speak_accessible(text, force=True),
                items,
                make_pdf=True,
            )
        )

    def _selected_pdf_path(self):
        """Il PDF della riga selezionata, se è un file PDF."""
        try:
            sel = self.lst_results.GetSelection()
        except Exception:
            return ""
        if sel == wx.NOT_FOUND or sel not in getattr(self, "file_map", {}):
            return ""
        item = self.file_map[sel]
        cand = item.get("file_path") if isinstance(item, dict) else ""
        cand = (cand or "").strip()
        if (
            cand
            and os.path.isfile(cand)
            and os.path.splitext(cand)[1].lower() == ".pdf"
        ):
            return cand
        return ""

    def on_pdfdoc_dialog(self, event=None, path="", paths=None):
        """Strumenti → PDF e testo."""
        if rtad_pdfdoc is None:
            speak_accessible("Modulo PDF e testo non disponibile.", force=True)
            return
        items = [p for p in (paths or []) if p]
        if path:
            items.insert(0, path)
        if not items:
            picked = self._selected_pdf_path()
            if picked:
                items.append(picked)
        _yield_to_modal(
            rtad_pdfdoc.open_dialog(
                self,
                lambda text: speak_accessible(text, force=True),
                items,
                extract_text=extract_lines_from_pdf,
            )
        )

    def on_pdfedit_dialog(self, event=None, path="", paths=None):
        """Strumenti → Scrivi nel PDF."""
        if rtad_pdfedit is None:
            speak_accessible("Modulo Scrivi nel PDF non disponibile.", force=True)
            return
        items = [p for p in (paths or []) if p]
        if path:
            items.insert(0, path)
        if not items:
            picked = self._selected_pdf_path()
            if picked:
                items.append(picked)
        _yield_to_modal(
            rtad_pdfedit.open_dialog(
                self,
                lambda text: speak_accessible(text, force=True),
                items,
            )
        )

    def on_convert_dialog(self, event=None, path=""):
        if rtad_convert is None:
            speak_accessible(
                "Modulo converti audio e video non disponibile.",
                force=True,
            )
            return
        path = self._prefer_kept_media_path(path)
        paths = [path] if path else []
        _yield_to_modal(
            rtad_convert.open_dialog(
                self,
                lambda text: speak_accessible(text, force=True),
                paths,
            )
        )

    def on_ytdlp_tools(self, event=None):
        """Strumenti → verifica / aggiorna yt-dlp."""
        if rtad_media is None:
            rtad_speak("Modulo media non disponibile.")
            return
        st = rtad_media.check_ytdlp_status()
        msg = st.get("message") or "Stato yt-dlp sconosciuto."
        buttons = wx.YES_NO | wx.CANCEL | wx.ICON_INFORMATION
        dlg = wx.MessageDialog(
            self,
            msg
            + "\n\nSì = aggiorna ora (yt-dlp -U)\n"
            "No = chiudi senza aggiornare\n"
            "Annulla = chiudi",
            "yt-dlp",
            buttons,
        )
        dlg.SetYesNoLabels("&Aggiorna", "&Chiudi")
        choice = dlg.ShowModal()
        dlg.Destroy()
        if choice != wx.ID_YES:
            rtad_speak(msg)
            return
        rtad_speak("Aggiornamento yt-dlp in corso…")

        def _work():
            res = rtad_media.update_ytdlp()
            wx.CallAfter(rtad_speak, res.get("message") or "Fatto.")

        threading.Thread(target=_work, daemon=True).start()

    def on_media_from_url(self, event=None):
        """Scorciatoia → stesso hub, focus sul campo URL."""
        self.open_media_hub_dialog()

    def _media_progress_cb(self, percent, message):
        """Callback thread-safe da rtad_media → UI principale."""
        wx.CallAfter(self._set_media_progress, percent, message)

    def _set_media_progress(self, percent, message):
        """Aggiorna gauge + stato (come la ricerca); annuncia solo le fasi chiave."""
        if (
            getattr(self, "_media_cancel_spoken", False)
            and not getattr(self, "_media_download_busy", False)
            and not getattr(self, "_media_analysis_busy", False)
        ):
            return
        try:
            pct = int(max(0, min(100, int(percent or 0))))
        except Exception:
            pct = 0
        msg = (message or "").strip() or "In corso…"
        text = f"Audio/video: {msg} ({pct}%)"
        try:
            if hasattr(self, "gauge") and self.gauge:
                self.gauge.SetValue(pct)
            if hasattr(self, "txt_status_progress") and self.txt_status_progress:
                self.txt_status_progress.SetValue(text)
        except Exception:
            pass
        frame = getattr(self, "_media_download_frame", None)
        if frame is not None:
            try:
                frame.set_status(f"{msg} ({pct}%)")
            except Exception:
                pass
        quiet = False
        try:
            if rtad_media is not None and (
                msg == rtad_media.DOWNLOAD_CANCELLED_MESSAGE
                or msg.startswith(rtad_media.COURSE_MANY_LESSONS)
            ):
                quiet = True
        except Exception:
            quiet = False
        if quiet:
            return
        key = msg.split("…")[0].split("(")[0].strip().lower()
        last = getattr(self, "_media_progress_announced", "")
        milestones = (
            "download",
            "scheda tecnica",
            "riassunto",
            "trascrizione",
            "traduzione",
            "upload file api",
            "analisi gemini",
            "ripresa trascrizione",
            "analisi audio/video completata",
            "download completato",
            "scaricamento",
            "programma whisper",
            "modello whisper",
            "preparazione audio",
            "trascrizione whisper",
        )
        if key != last and any(m in key for m in milestones):
            self._media_progress_announced = key
            rtad_speak(f"{msg}, {pct} percento")

    def _report_still_uses_media(self, path):
        """Il resoconto, o l'analisi ancora aperta, tiene questo audio o video."""
        if not path:
            return False
        try:
            key = os.path.normcase(os.path.normpath(path))
        except Exception:
            return False
        busy = getattr(self, "_media_analysis_path", "") or ""
        if busy:
            try:
                if os.path.normcase(os.path.normpath(busy)) == key:
                    return True
            except Exception:
                pass
        for frm in getattr(self, "_image_info_frames", None) or []:
            for attr in ("image_path", "_kept_dest"):
                cur = getattr(frm, attr, "") or ""
                if not cur:
                    continue
                try:
                    if os.path.normcase(os.path.normpath(cur)) == key:
                        return True
                except Exception:
                    continue
        return False

    def _release_listed_url_media(self, keep_path=""):
        """Toglie il file temp di un URL precedente, se nessuno lo usa più.

        Finché il resoconto è aperto, Sfoglia, il trascinamento, «Apri con»
        e una ricerca nuova non cancellano l'audio o il video scaricati.
        """
        prev = getattr(self, "_listed_url_media_path", "") or ""
        if not prev:
            return
        keep = os.path.normcase(os.path.normpath(keep_path)) if keep_path else ""
        prev_n = os.path.normcase(os.path.normpath(prev))
        if keep and prev_n == keep:
            return
        self._listed_url_media_path = ""
        if self._report_still_uses_media(prev):
            return
        if rtad_media is not None:
            try:
                rtad_media.cleanup_temp_media(prev)
            except Exception:
                pass

    def _log_url_list(self, line):
        text = str(line)
        try:
            from logHandler import log
            log.info("RTAD %s", text)
        except Exception:
            pass
        try:
            folder = os.environ.get("TEMP") or os.environ.get("TMP") or "."
            path = os.path.join(folder, "rtad_url_list.log")
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(text.rstrip() + "\n")
        except Exception:
            pass

    def _url_download_item(self, url, file_name, location_info):
        shown = (url or "").strip()
        if len(shown) > 120:
            shown = shown[:117] + "..."
        return {
            "file_path": url,
            "file_name": file_name,
            "prefix": "[URL]",
            "mtime": 0,
            "line_number": None,
            "paragraph_index": None,
            "location_info": location_info,
            "snippet": shown,
            "media_path": "",
            "pending_download": True,
        }

    def _force_results_row(self, item, take_focus=False):
        """Sostituisce l'elenco con una riga sola. Non lascia «Nessuna ricerca avviata»."""
        self.current_matches = [item]
        self.current_query = "(File da URL)"
        self._results_ready = True
        loc = f" ({item['location_info']})" if item.get("location_info") else ""
        display = (
            f"{item.get('prefix', '')} {item.get('file_name', '')}{loc}"
            f" -- ({item.get('file_path', '')})"
        )
        lst = self.lst_results
        try:
            lst.SetSelection(wx.NOT_FOUND)
        except Exception:
            pass
        try:
            lst.Clear()
        except Exception:
            pass
        safety = 0
        while lst.GetCount() > 0 and safety < 30:
            safety += 1
            try:
                lst.Delete(0)
            except Exception:
                break
        idx = lst.Append(display)
        self.file_map.clear()
        if idx is None or idx < 0:
            idx = 0
        self.file_map[idx] = item
        safety = 0
        while lst.GetCount() > 1 and safety < 10:
            safety += 1
            try:
                first = lst.GetString(0) or ""
            except Exception:
                break
            if "Nessuna ricerca avviata" in first:
                lst.Delete(0)
                continue
            break
        if lst.GetCount() >= 1:
            self.file_map.clear()
            self.file_map[0] = item
            try:
                lst.SetSelection(0)
            except Exception:
                pass
        shown = ""
        try:
            if lst.GetCount() > 0:
                sel = lst.GetSelection()
                shown = lst.GetString(0 if sel in (wx.NOT_FOUND, -1) else sel) or ""
        except Exception:
            shown = ""
        self._log_url_list(f"riga elenco: {shown}")
        if take_focus:
            try:
                self.Raise()
                if lst.GetCount() > 0:
                    lst.SetSelection(0)
                lst.SetFocus()
            except Exception:
                pass
        self._reveal_results_list()
        try:
            self._nvda_drop_list_cache(lst)
        except Exception:
            pass
        return shown

    def _clear_pending_url_row(self):
        """Hub chiuso senza Avvia: togli la riga di attesa."""
        try:
            matches = getattr(self, "current_matches", None) or []
            if len(matches) != 1 or not matches[0].get("pending_download"):
                return
            self.current_matches = []
            self._results_ready = False
            self.current_query = ""
            self.update_list_display()
        except Exception:
            pass

    def _list_contains_path(self, file_path):
        try:
            count = self.lst_results.GetCount()
        except Exception:
            return False
        for index in range(count):
            try:
                text = self.lst_results.GetString(index) or ""
            except Exception:
                continue
            if "Nessuna ricerca avviata" in text:
                continue
            if file_path and file_path in text:
                return True
        return False

    def _renew_results_list(self):
        """Nuovo ListBox: NVDA, nello stesso processo, conserva la riga iniziale."""
        old = getattr(self, "lst_results", None)
        if old is None:
            return None
        try:
            parent = old.GetParent()
        except Exception:
            return None
        sizer = None
        try:
            sizer = old.GetContainingSizer()
        except Exception:
            sizer = None
        new = wx.ListBox(parent, style=wx.LB_SINGLE)
        new.Bind(wx.EVT_CHAR_HOOK, self.on_list_char_hook)
        new.Bind(wx.EVT_LISTBOX_DCLICK, self.on_open_file_event)
        new.Bind(wx.EVT_CONTEXT_MENU, self.on_context_menu)
        replaced = False
        if sizer is not None:
            try:
                replaced = bool(sizer.Replace(old, new))
            except Exception:
                replaced = False
            if not replaced:
                try:
                    sizer.Add(new, 1, wx.EXPAND | wx.ALL, 5)
                    replaced = True
                except Exception:
                    replaced = False
        self.lst_results = new
        try:
            old.Hide()
        except Exception:
            pass
        try:
            wx.CallLater(0, old.Destroy)
        except Exception:
            try:
                old.Destroy()
            except Exception:
                pass
        try:
            parent.Layout()
            self.Layout()
        except Exception:
            pass
        return new

    def _nvda_drop_list_cache(self, lst):
        try:
            import winUser
            from NVDAObjects.IAccessible import getNVDAObjectFromEvent
            import eventHandler
            hwnd = lst.GetHandle()
            obj = getNVDAObjectFromEvent(hwnd, winUser.OBJID_CLIENT, 0)
            if obj is None:
                return
            obj.invalidateCache()
            try:
                for child in list(getattr(obj, "children", None) or []):
                    try:
                        child.invalidateCache()
                    except Exception:
                        pass
            except Exception:
                pass
            eventHandler.queueEvent("reorder", obj)
        except Exception:
            pass

    def show_url_media_in_list(self, file_path, take_focus=True):
        """Il file scaricato da un URL resta una riga dell'elenco, come gli altri."""
        if not file_path or not os.path.isfile(file_path):
            self._log_url_list(f"skip missing {file_path!r}")
            return False
        file_path = os.path.normpath(file_path)
        self._release_listed_url_media(keep_path=file_path)
        self._listed_url_media_path = file_path
        meta = {}
        if rtad_media is not None and hasattr(rtad_media, "read_media_source_meta"):
            try:
                meta = rtad_media.read_media_source_meta(file_path) or {}
            except Exception:
                meta = {}
        url = str(meta.get("webpage_url") or meta.get("url") or "").strip()
        title = str(meta.get("title") or "").strip()
        ext = os.path.splitext(file_path)[1].lower()
        name = title
        if not name and url:
            name = urllib.parse.unquote(
                os.path.basename(urllib.parse.urlparse(url).path) or ""
            )
        if not name or name.lower().startswith("rtad_media_"):
            name = f"File da URL{ext or ''}"
        try:
            mtime = os.path.getmtime(file_path)
        except Exception:
            mtime = 0
        try:
            sz = os.path.getsize(file_path)
        except Exception:
            sz = 0
        if sz >= 1024 * 1024:
            size_s = f"{sz / (1024 * 1024):.1f} MB"
        elif sz >= 1024:
            size_s = f"{sz / 1024:.0f} KB"
        else:
            size_s = f"{sz} byte"
        date_lbl = format_file_date_label(mtime)
        date_suffix = f" {date_lbl}" if date_lbl else ""
        kind = str(meta.get("content_kind") or "").strip()
        if (
            not kind
            and rtad_media is not None
            and hasattr(rtad_media, "file_is_audio_only")
        ):
            try:
                if rtad_media.file_is_audio_only(file_path) or (
                    rtad_media.is_raiplay_sound_url(url)
                ):
                    kind = "audio"
            except Exception:
                kind = ""
        prefix = f"[{(ext or '.file').lstrip('.').upper() or 'FILE'}]"
        if kind == "audio":
            snippet = f"È l'audio. File scaricato da URL · {size_s}"
            location = f"È l'audio. Scaricato da URL{date_suffix}"
        else:
            snippet = f"File scaricato da URL · {size_s}"
            location = f"Scaricato da URL{date_suffix}"
        if url:
            snippet = f"{snippet} · {url}"
        item = {
            "file_path": file_path,
            "file_name": name,
            "prefix": prefix,
            "mtime": mtime,
            "line_number": None,
            "paragraph_index": None,
            "location_info": location,
            "snippet": snippet,
            "media_path": file_path,
        }
        try:
            self.txt_filter.ChangeValue("")
        except Exception:
            try:
                self.txt_filter.SetValue("")
            except Exception:
                pass
        shown = self._force_results_row(item, take_focus=False)
        row_ok = bool(shown) and "Nessuna ricerca avviata" not in shown
        if rtad_media is not None and hasattr(rtad_media, "list_sentence_for_download"):
            msg = rtad_media.list_sentence_for_download(name, kind)
        elif kind == "audio":
            msg = (
                f"È l'audio: {name}. Il file è in elenco, nel formato consegnato. "
                "Da qui puoi fare altre operazioni."
            )
        else:
            msg = (
                f"Il file è in elenco: {name}. "
                "Da qui puoi fare altre operazioni."
            )
        try:
            self.txt_status_progress.SetValue(msg)
        except Exception:
            pass
        if not take_focus:
            return row_ok
        if row_ok:
            rtad_speak(msg)
            try:
                self.lst_results.SetSelection(0)
                self.lst_results.SetFocus()
            except Exception:
                pass
        else:
            rtad_speak(
                "Elenco non aggiornato. La riga del file non è comparsa.",
                force=True,
            )
        return row_ok

    def show_media_analysis(
        self, file_path, mode="describe", sections=None, delete_after=False
    ):
        """Scheda / riassunto / report completo su audio-video."""
        if not file_path or not os.path.isfile(file_path):
            rtad_speak("File audio/video non trovato.")
            return
        if rtad_media is None:
            rtad_speak("Modulo media non disponibile.")
            return
        if getattr(self, "_media_analysis_busy", False):
            self._media_abort = True
            self._set_media_progress(
                0, "Interruzione richiesta. Attendi la chiusura."
            )
            rtad_speak("Interruzione richiesta. Attendi la chiusura.")
            return
        self._media_abort = False
        self._media_analysis_busy = True
        self._media_analysis_path = file_path
        self._media_analysis_gen = int(getattr(self, "_media_analysis_gen", 0) or 0) + 1
        gen = self._media_analysis_gen
        self._media_progress_announced = ""
        if isinstance(sections, dict):
            self._last_media_sections = {
                "include_tech": bool(sections.get("include_tech", True)),
            "include_describe": bool(sections.get("include_describe", True)),
            "describe_detail": bool(sections.get("describe_detail", False)),
            "describe_timestamps": bool(sections.get("describe_timestamps", False)),
            "include_transcript": bool(sections.get("include_transcript", False)),
                "transcript_engine": sections.get("transcript_engine") or "gemini",
                "include_timestamps": bool(sections.get("include_timestamps", False)),
                "translate_transcript": bool(sections.get("translate_transcript", False)),
                "translate_lang": sections.get("translate_lang") or "it",
            }
        _ensure_ocr_keys()
        sec0 = sections if isinstance(sections, dict) else {}
        engine0 = sec0.get("transcript_engine") or "gemini"
        need_gemini = mode == "describe" or bool(sec0.get("include_describe")) or (
            bool(sec0.get("include_transcript")) and engine0 != "whisper"
        ) or bool(sec0.get("translate_transcript"))
        if mode == "transcript" and engine0 != "whisper":
            need_gemini = True
        tech_only = mode == "tech" or (
            mode == "all"
            and sec0.get("include_tech")
            and not sec0.get("include_describe")
            and not sec0.get("include_transcript")
        )
        if tech_only:
            rtad_speak("Scheda tecnica audio/video in corso…")
        elif need_gemini and not load_gemini_api_key():
            rtad_speak(
                "Per riassunto o trascrizione serve la chiave Gemini "
                "(Strumenti). Procedo comunque con le sezioni possibili."
            )
        else:
            rtad_speak("Analisi audio/video in corso…")
        self._media_cancel_spoken = False
        self._ensure_media_progress_frame()
        self._set_media_progress(8, "Analisi audio/video…")
        from_url = bool(delete_after) or os.path.basename(file_path).lower().startswith(
            "rtad_media_"
        )
        if from_url:
            try:
                self.show_url_media_in_list(file_path)
            except Exception as exc:
                try:
                    self._log_url_list(f"show_url failed {exc!r}")
                except Exception:
                    pass
                rtad_speak(
                    "Elenco non aggiornato. La riga del file non è comparsa.",
                    force=True,
                )

        def _abort():
            if bool(getattr(self, "_media_abort", False)):
                return True
            return int(getattr(self, "_media_analysis_gen", 0) or 0) != int(gen)

        def _progress(percent, message, _gen=gen):
            if int(getattr(self, "_media_analysis_gen", 0) or 0) != int(_gen):
                return
            if getattr(self, "_media_abort", False):
                return
            self._media_progress_cb(percent, message)

        def _work():
            title = "Audio/video"
            body = ""
            try:
                if mode == "all":
                    title = "Tutto sull'audio/video"
                    sec = sections or {}
                    body = rtad_media.format_full_media_report(
                        file_path,
                        include_tech=sec.get("include_tech", True),
                        include_describe=sec.get("include_describe", True),
                        include_transcript=sec.get("include_transcript", False),
                        include_timestamps=sec.get("include_timestamps", False),
                        transcript_engine=sec.get("transcript_engine") or "gemini",
                        describe_detail=bool(sec.get("describe_detail", False)),
                        describe_timestamps=bool(
                            sec.get("describe_timestamps", False)
                        ),
                        should_abort=_abort,
                        on_progress=_progress,
                    )
                elif mode == "tech":
                    title = "Scheda tecnica audio/video"
                    _progress(20, "Scheda tecnica…")
                    body = rtad_media.format_media_tech_sheet(
                        rtad_media.get_media_tech_info(file_path)
                    )
                    _progress(100, "Analisi audio/video completata.")
                elif mode == "transcript":
                    title = "Trascrizione audio/video"
                    sec = sections or {}
                    if (sec.get("transcript_engine") or "gemini") == "whisper":
                        tr = rtad_media._transcribe_with_whisper(
                            file_path,
                            include_timestamps=bool(sec.get("include_timestamps", False)),
                            should_abort=_abort,
                            on_progress=_progress,
                        )
                    else:
                        tr = rtad_media.transcribe_media_gemini(
                            file_path,
                            include_timestamps=bool(sec.get("include_timestamps", False)),
                            should_abort=_abort,
                            on_progress=_progress,
                        )
                    if tr.get("ok") and (tr.get("text") or "").strip():
                        body = (tr.get("text") or "").strip()
                    else:
                        body = tr.get("error") or "Trascrizione non disponibile."
                    _progress(100, "Analisi audio/video completata.")
                else:
                    title = "Riassunto audio/video"
                    sec = sections or {}
                    desc = rtad_media.describe_media_gemini(
                        file_path,
                        should_abort=_abort,
                        on_progress=_progress,
                        detail=bool(sec.get("describe_detail", False)),
                        include_timestamps=bool(sec.get("describe_timestamps", False)),
                    )
                    if desc.get("ok") and (
                        (desc.get("text") or "").strip()
                        or (desc.get("detail_text") or "").strip()
                    ):
                        body = rtad_media.format_describe_blocks(desc)
                        if sec.get("describe_detail"):
                            title = "Descrizione dettagliata audio/video"
                    else:
                        body = desc.get("error") or "Riassunto non disponibile."
                    _progress(100, "Analisi audio/video completata.")
            except Exception as e:
                title = "Errore analisi audio/video"
                body = str(e)

            if (
                mode == "all"
                and isinstance(sections, dict)
                and sections.get("translate_transcript")
                and not str(title).startswith("Errore")
            ):
                body = _translate_report_body(
                    body,
                    sections.get("translate_lang") or "it",
                    on_progress=_progress,
                )

            saved_msg = ""
            if (
                mode == "all"
                and isinstance(sections, dict)
                and (sections.get("transcript_engine") or "") == "whisper"
                and sections.get("include_transcript")
                and body
                and not str(title).startswith("Errore")
            ):
                try:
                    import rtad_whisper
                    body, saved_msg = rtad_whisper.attach_sidecar(
                        body, file_path, delete_after=delete_after
                    )
                except Exception:
                    saved_msg = ""

            def _show():
                if gen != getattr(self, "_media_analysis_gen", 0):
                    return
                if getattr(self, "_media_abort", False):
                    self._media_analysis_busy = False
                    self._media_abort = False
                    self._media_analysis_path = ""
                    return
                self._media_analysis_busy = False
                if not hasattr(self, "_image_info_frames") or self._image_info_frames is None:
                    self._image_info_frames = []
                # Solo pulsante esplicito: niente hub automatico (rubava focus dopo Avvia)
                frm = ImageInfoFrame(
                    None,
                    title,
                    body,
                    image_path=file_path,
                    action_label="&Nuova analisi…",
                    action_cb=self._reopen_media_hub_ready_for_next,
                    after_close_cb=None,
                    on_media_kept=self._on_media_file_kept,
                    media_tools_parent=self,
                )

                def _cleanup_and_list(evt, frame=frm, path=file_path, do_del=delete_after):
                    try:
                        if frame in self._image_info_frames:
                            self._image_info_frames.remove(frame)
                    except Exception:
                        pass
                    if do_del and rtad_media is not None:
                        listed = getattr(self, "_listed_url_media_path", "") or ""
                        same = False
                        if listed:
                            try:
                                same = (
                                    os.path.normcase(os.path.normpath(listed))
                                    == os.path.normcase(os.path.normpath(path))
                                )
                            except Exception:
                                same = False
                        if not same and not self._report_still_uses_media(path):
                            try:
                                rtad_media.cleanup_temp_media(path)
                            except Exception:
                                pass
                    evt.Skip()

                frm.Bind(wx.EVT_CLOSE, _cleanup_and_list)
                self._image_info_frames.append(frm)
                if gen == getattr(self, "_media_analysis_gen", 0):
                    self._media_analysis_path = ""
                if from_url:
                    try:
                        self.show_url_media_in_list(file_path, take_focus=False)
                    except Exception:
                        pass
                self._close_download_frame()

                def _bring(frame=frm):
                    try:
                        if not frame:
                            return
                    except Exception:
                        return
                    frame.Show()
                    frame.Raise()
                    try:
                        import rtad_foreground
                        rtad_foreground.present_opened(frame, _yield_to_modal)
                    except Exception:
                        pass
                    _present_later(frame, delay=400)

                    def _if_behind(frame=frame):
                        try:
                            import rtad_foreground
                            behind = rtad_foreground.still_behind(frame)
                        except Exception:
                            return
                        if not behind:
                            return
                        msg = "Il resoconto è dietro. Alt+Tab, o un clic sulla barra che lampeggia, lo porta davanti."
                        try:
                            old = frame.lbl_report_edit.GetLabel() or ""
                            if msg not in old:
                                frame.lbl_report_edit.SetLabel(msg + " " + old)
                                frame.lbl_report_edit.Wrap(720)
                        except Exception:
                            pass
                        rtad_speak(msg)

                    try:
                        wx.CallLater(1200, _if_behind)
                    except Exception:
                        pass

                wx.CallAfter(_bring)
                rtad_speak("Report pronto. Per un altro URL: Nuova analisi.")
                if saved_msg:
                    rtad_speak(saved_msg)
                try:
                    import rtad_whisper
                    for phrase in rtad_whisper.SPOKEN_RESULTS:
                        if phrase and phrase in (body or "") and phrase != saved_msg:
                            rtad_speak(phrase)
                except Exception:
                    pass

            wx.CallAfter(_show)

        threading.Thread(target=_work, daemon=True).start()

    def _reopen_media_hub_ready_for_next(self):
        """Hub di nuovo: stesse opzioni, sorgente vuota (nuovo URL)."""
        if getattr(self, "_media_hub_open", False):
            return
        if getattr(self, "_media_analysis_busy", False):
            rtad_speak(
                "Analisi ancora in corso. Attendi, poi Nuova analisi."
            )
            return
        rtad_speak(
            "Hub audio/video: stesse opzioni, incolla un nuovo URL oppure Annulla."
        )
        self.open_media_hub_dialog(
            initial_url="",
            preset_sections=getattr(self, "_last_media_sections", None),
            clear_source=True,
        )

    def on_batch_images_folder(self, event=None, folder=None):
        """Strumenti → Analizza cartella immagini (batch 1.6.6)."""
        if rtad_ocr is None:
            rtad_speak("Modulo immagini non disponibile.")
            return
        if not folder or not os.path.isdir(folder):
            start_dir = ""
            try:
                cur = (self.txt_path.GetValue() or "").strip()
                if cur and os.path.isdir(cur):
                    start_dir = cur
                elif cur and os.path.isfile(cur):
                    start_dir = os.path.dirname(cur)
            except Exception:
                pass
            with wx.DirDialog(
                self,
                "Scegli la cartella con le immagini da analizzare",
                defaultPath=start_dir or "",
                style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
            ) as dd:
                if dd.ShowModal() != wx.ID_OK:
                    return
                folder = dd.GetPath()
        self.start_batch_images_folder(folder)

    def on_batch_media_folder(self, event=None, folder=None):
        """Strumenti → Analizza cartella audio/video (batch 1.7.2)."""
        if rtad_media is None:
            rtad_speak("Modulo media non disponibile.")
            return
        if not folder or not os.path.isdir(folder):
            start_dir = ""
            try:
                cur = (self.txt_path.GetValue() or "").strip()
                if cur and os.path.isdir(cur):
                    start_dir = cur
                elif cur and os.path.isfile(cur):
                    start_dir = os.path.dirname(cur)
            except Exception:
                pass
            with wx.DirDialog(
                self,
                "Scegli la cartella con i file audio/video da analizzare",
                defaultPath=start_dir or "",
                style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
            ) as dd:
                if dd.ShowModal() != wx.ID_OK:
                    return
                folder = dd.GetPath()
        self.start_batch_media_folder(folder)

    def start_batch_media_folder(self, folder):
        """Mostra sezioni (con conteggio) e avvia il batch media."""
        if rtad_media is None:
            rtad_speak("Modulo media non disponibile.")
            return
        if getattr(self, "_media_analysis_busy", False):
            self._media_abort = True
            self._set_media_progress(
                0, "Interruzione richiesta. Attendi la chiusura."
            )
            rtad_speak("Interruzione richiesta. Attendi la chiusura.")
            return
        folder = os.path.abspath(folder or "")
        if not folder or not os.path.isdir(folder):
            rtad_speak("Cartella non trovata.")
            return
        preview = rtad_media.list_media_files_in_folder(folder, recursive=False)
        dlg = MediaSectionsDialog(
            self,
            title="Analizza cartella audio/video",
            batch_mode=True,
            context_label=folder,
            media_count=len(preview),
            preset_sections={
                "include_tech": True,
                "include_describe": True,
                "include_transcript": False,
                "include_timestamps": False,
            },
        )
        try:
            if dlg.ShowModal() != wx.ID_OK:
                return
            sel = dlg.selections()
        finally:
            dlg.Destroy()
        files = rtad_media.list_media_files_in_folder(
            folder, recursive=sel.get("recursive", False)
        )
        if not files:
            rtad_speak("Nessun file audio/video trovato in questa cartella.")
            return
        engine = sel.get("transcript_engine") or "gemini"
        if (
            sel.get("include_transcript")
            and engine == "whisper"
            and len(files) > 5
        ):
            try:
                import rtad_whisper
                cap_msg = rtad_whisper.msg_folder_cap(5, len(files))
            except Exception:
                cap_msg = (
                    f"Whisper: 5 file su {len(files)}. "
                    f"Non entrati: {len(files) - 5}."
                )
            rtad_speak(cap_msg)
        elif (
            sel.get("include_transcript")
            and engine != "whisper"
            and len(files) >= 5
        ):
            ask = wx.MessageDialog(
                self,
                (
                    f"Hai selezionato la trascrizione su {len(files)} file.\n"
                    "Può richiedere molto tempo e consumare quota Gemini.\n"
                    + (
                        "È accesa anche la traduzione della trascrizione.\n"
                        if sel.get("translate_transcript")
                        else ""
                    )
                    + "\nContinuare?"
                ),
                "Conferma batch con trascrizione",
                wx.YES_NO | wx.ICON_WARNING,
            )
            choice = ask.ShowModal()
            ask.Destroy()
            if choice != wx.ID_YES:
                rtad_speak("Batch annullato.")
                return
        if engine == "whisper" and sel.get("include_transcript"):
            rtad_speak(
                f"Avvio analisi: {min(len(files), 5)} file audio/video. "
                "Whisper sul mio PC."
            )
        else:
            rtad_speak(
                f"Avvio analisi: {len(files)} file audio/video. "
                "Può richiedere tempo se usi Gemini."
            )
        _ensure_ocr_keys()
        self._media_abort = False
        self._media_analysis_busy = True
        self._set_media_progress(2, "Batch audio/video…")

        def _work():
            def _prog(i, total, path, ok):
                name = os.path.basename(path)
                wx.CallAfter(
                    rtad_speak,
                    f"Media {i} di {total}: {name}. "
                    + ("Ok." if ok else "Problema."),
                )
                try:
                    pct = int(max(2, min(99, round(100.0 * i / max(1, total)))))
                except Exception:
                    pct = 50
                wx.CallAfter(
                    self._set_media_progress,
                    pct,
                    f"Batch {i}/{total}: {name}",
                )

            try:
                summary = rtad_media.batch_analyze_folder(
                    folder,
                    include_tech=sel.get("include_tech", True),
                    include_describe=sel.get("include_describe", True),
                    include_transcript=sel.get("include_transcript", False),
                    include_timestamps=sel.get("include_timestamps", False),
                    transcript_engine=sel.get("transcript_engine") or "gemini",
                    describe_detail=bool(sel.get("describe_detail", False)),
                    describe_timestamps=bool(sel.get("describe_timestamps", False)),
                    save_txt=sel.get("save_txt", True),
                    recursive=sel.get("recursive", False),
                    should_abort=lambda: bool(getattr(self, "_media_abort", False)),
                    on_progress=_prog,
                    translate_transcript=bool(sel.get("translate_transcript")),
                    translate_lang=sel.get("translate_lang") or "it",
                    translate_key=load_gemini_api_key() or "",
                    on_translate=lambda message: wx.CallAfter(
                        self._set_media_progress, 90, message
                    ),
                )
            except Exception as e:
                summary = {"total": 0, "ok": 0, "results": [], "error": str(e)}

            lines = []
            if summary.get("whisper_note"):
                lines.append(summary["whisper_note"])
            lines.extend([
                f"Cartella: {folder}",
                f"File media trovati: {summary.get('total', 0)}",
                f"Completati: {summary.get('ok', 0)}",
            ])
            if summary.get("error"):
                lines.append(f"Errore: {summary['error']}")
            if sel.get("save_txt"):
                lines.append(
                    "Accanto a ogni media è stato creato un file .rtad.txt "
                    "(stesso stem del file, se l'analisi è riuscita)."
                )
            fails = [
                r for r in (summary.get("results") or []) if not r.get("ok")
            ]
            if fails:
                lines.append("")
                lines.append("Con problemi:")
                for r in fails[:30]:
                    lines.append(
                        f"- {os.path.basename(r.get('path') or '')}: "
                        f"{r.get('error') or 'sconosciuto'}"
                    )
            body = "\n".join(lines)

            def _show():
                self._media_analysis_busy = False
                self._set_media_progress(100, "Batch audio/video completato.")
                if not hasattr(self, "_image_info_frames") or self._image_info_frames is None:
                    self._image_info_frames = []
                frm = ImageInfoFrame(
                    None, "Batch cartella audio/video", body, image_path=folder
                )
                self._image_info_frames.append(frm)
                frm.Show()
                frm.Raise()
                done_n = summary.get("analyzed")
                if done_n is None:
                    done_n = summary.get("total", 0)
                end_msg = (
                    f"Batch terminato: {summary.get('ok', 0)} di "
                    f"{done_n} completati."
                )
                if summary.get("whisper_note"):
                    end_msg = summary["whisper_note"] + " " + end_msg
                rtad_speak(end_msg)

            wx.CallAfter(_show)

        threading.Thread(target=_work, daemon=True).start()

    def on_transcribe_and_search(self, event=None):
        """Strumenti → Trascrivi e cerca (B0 + Gemini solo senza sidecar)."""
        if rtad_media is None:
            rtad_speak("Modulo media non disponibile.")
            return
        if getattr(self, "_media_analysis_busy", False):
            rtad_speak(
                "Analisi audio/video già in corso. Attendi il risultato."
            )
            return
        start = ""
        try:
            start = (self.txt_path.GetValue() or "").strip()
        except Exception:
            start = ""
        if start and os.path.isfile(start):
            start = os.path.dirname(os.path.abspath(start))
        if not start or not os.path.isdir(start):
            start = load_last_media_report_dir() or os.path.expanduser("~")
        dd = wx.DirDialog(
            self,
            "Cartella audio/video per Trascrivi e cerca",
            defaultPath=start,
            style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
        )
        try:
            if dd.ShowModal() != wx.ID_OK:
                return
            folder = dd.GetPath()
        finally:
            dd.Destroy()
        self.start_transcribe_and_search(folder)

    def start_transcribe_and_search(self, folder):
        """Chiede termini e avvia Trascrivi e cerca sulla cartella."""
        if rtad_media is None:
            rtad_speak("Modulo media non disponibile.")
            return
        folder = os.path.abspath(folder or "")
        if not folder or not os.path.isdir(folder):
            rtad_speak("Cartella non trovata.")
            return
        files = rtad_media.list_media_files_in_folder(folder, recursive=False)
        rtad_txts = []
        if hasattr(rtad_media, "list_rtad_txt_files_in_folder"):
            rtad_txts = rtad_media.list_rtad_txt_files_in_folder(
                folder, recursive=False
            )
        missing = sum(
            1 for p in files if not rtad_media.resolve_media_sidecar_path(p)
        )
        q_default = ""
        try:
            q_default = (self.txt_query.GetValue() or "").strip()
        except Exception:
            q_default = ""
        dlg = wx.TextEntryDialog(
            self,
            (
                f"Cartella: {folder}\n"
                f"Media: {len(files)} (senza .rtad.txt: {missing}); "
                f"report testo già presenti: {len(rtad_txts)}.\n\n"
                "Parole da cercare nel parlato.\n"
                "Se c’è già il .rtad.txt (anche da solo): ricerca a zero costo.\n"
                "Se c’è solo audio/video senza testo: trascrizione Gemini.\n"
                "Massimo 30 nuove trascrizioni per avvio."
            ),
            "Trascrivi e cerca",
            q_default,
        )
        try:
            if dlg.ShowModal() != wx.ID_OK:
                return
            query = (dlg.GetValue() or "").strip()
        finally:
            dlg.Destroy()
        if not query:
            rtad_speak("Serve almeno una parola da cercare.")
            return
        recursive = False
        if files or rtad_txts:
            ask_rec = wx.MessageDialog(
                self,
                "Includere anche le sottocartelle?",
                "Trascrivi e cerca",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            )
            recursive = ask_rec.ShowModal() == wx.ID_YES
            ask_rec.Destroy()
            if recursive:
                files = rtad_media.list_media_files_in_folder(
                    folder, recursive=True
                )
                if hasattr(rtad_media, "list_rtad_txt_files_in_folder"):
                    rtad_txts = rtad_media.list_rtad_txt_files_in_folder(
                        folder, recursive=True
                    )
                missing = sum(
                    1
                    for p in files
                    if not rtad_media.resolve_media_sidecar_path(p)
                )
        if not files and not rtad_txts:
            rtad_speak(
                "Nella cartella non ci sono audio/video né file .rtad.txt."
            )
            return
        if missing:
            ask = wx.MessageDialog(
                self,
                (
                    f"Verranno trascritti fino a {min(missing, 30)} file "
                    f"senza .rtad.txt (su {missing} senza sidecar).\n"
                    "Serve la chiave Gemini e consuma quota API.\n\n"
                    "Continuare?"
                ),
                "Conferma Trascrivi e cerca",
                wx.YES_NO | wx.ICON_WARNING,
            )
            choice = ask.ShowModal()
            ask.Destroy()
            if choice != wx.ID_YES:
                rtad_speak("Operazione annullata.")
                return
        _ensure_ocr_keys()
        try:
            sync_transcript_glossary_to_media()
        except Exception:
            pass
        norm_query = normalize_search_text(query)
        terms = norm_query.split() if norm_query else []
        if not terms:
            rtad_speak("Serve almeno una parola da cercare.")
            return
        rtad_speak(
            f"Trascrivi e cerca: {len(files)} media, "
            f"{len(rtad_txts)} report testo. "
            "Può richiedere tempo se serve Gemini."
        )
        self._media_analysis_busy = True
        self._stop_search = False
        self._set_media_progress(2, "Trascrivi e cerca…")
        try:
            self.txt_query.SetValue(query)
        except Exception:
            pass

        def _work():
            def _prog(i, total, path, phase):
                name = os.path.basename(path)
                if phase == "transcribe":
                    msg = f"{i}/{total}: trascrivo {name}…"
                elif phase == "cache":
                    msg = f"{i}/{total}: cache {name}"
                elif phase == "skip":
                    msg = f"{i}/{total}: salto (limite) {name}"
                else:
                    msg = f"{i}/{total}: {name}"
                try:
                    pct = int(max(2, min(99, round(100.0 * i / max(1, total)))))
                except Exception:
                    pct = 50
                wx.CallAfter(self._set_media_progress, pct, msg)

            try:
                summary = rtad_media.transcribe_and_search_folder(
                    folder,
                    terms,
                    text_matches_fn=text_matches_terms,
                    recursive=recursive,
                    max_transcribe=30,
                    should_abort=lambda: self._stop_search,
                    on_progress=_prog,
                )
            except Exception as e:
                summary = {
                    "total": 0,
                    "hits": [],
                    "errors": [{"error": str(e)}],
                    "cache_hits": 0,
                    "transcribed": 0,
                    "skipped_limit": 0,
                    "aborted": False,
                }

            def _show():
                self._media_analysis_busy = False
                self._set_media_progress(100, "Trascrivi e cerca completato.")
                raw = []
                for h in summary.get("hits") or []:
                    side = h.get("sidecar_path") or ""
                    media = h.get("media_path") or ""
                    try:
                        mtime = os.path.getmtime(side or media) if (side or media) else 0
                    except Exception:
                        mtime = 0
                    date_suffix = ""
                    try:
                        lab = format_file_date_label(mtime)
                        date_suffix = f" {lab}" if lab else ""
                    except Exception:
                        pass
                    via = h.get("via") or ""
                    loc = h.get("location_label") or "Report media"
                    if via == "transcript":
                        loc = f"{loc} (nuova trascrizione)"
                    raw.append({
                        "file_path": side or media,
                        "file_name": h.get("file_name") or os.path.basename(media),
                        "prefix": "[AV]",
                        "mtime": mtime,
                        "line_number": h.get("line_number"),
                        "paragraph_index": None,
                        "location_info": f"{loc}{date_suffix}",
                        "snippet": h.get("snippet") or "",
                        "media_path": media,
                    })
                self.current_matches = raw
                self.current_query = query
                self.update_list_display()
                n_hit = len(raw)
                n_tr = int(summary.get("transcribed") or 0)
                n_cache = int(summary.get("cache_hits") or 0)
                parts = [
                    f"Trascrivi e cerca: {n_hit} occorrenze.",
                    f"Sidecar già presenti con match: {n_cache}.",
                    f"Nuove trascrizioni: {n_tr}.",
                ]
                if summary.get("skipped_limit"):
                    parts.append(
                        f"Saltati per limite: {summary.get('skipped_limit')}."
                    )
                if summary.get("aborted"):
                    parts.append("Interrotto.")
                errs = summary.get("errors") or []
                if errs:
                    parts.append(f"Problemi: {len(errs)}.")
                rtad_speak(" ".join(parts))
                if self.lst_results.GetCount() > 0:
                    self.lst_results.SetSelection(0)
                    self.lst_results.SetFocus()

            wx.CallAfter(_show)

        threading.Thread(target=_work, daemon=True).start()

    def start_batch_images_folder(self, folder):
        """Mostra sezioni (con conteggio) e avvia subito il batch."""
        if rtad_ocr is None:
            rtad_speak("Modulo immagini non disponibile.")
            return
        folder = os.path.abspath(folder or "")
        if not folder or not os.path.isdir(folder):
            rtad_speak("Cartella non trovata.")
            return
        preview = rtad_ocr.list_image_files_in_folder(folder, recursive=False)
        dlg = ImageSectionsDialog(
            self,
            title="Analizza cartella immagini",
            batch_mode=True,
            default_labels=False,
            context_label=folder,
            image_count=len(preview),
        )
        try:
            if dlg.ShowModal() != wx.ID_OK:
                return
            sel = dlg.selections()
        finally:
            dlg.Destroy()
        files = rtad_ocr.list_image_files_in_folder(
            folder, recursive=sel.get("recursive", False)
        )
        if not files:
            rtad_speak("Nessuna immagine trovata in questa cartella.")
            return
        rtad_speak(
            f"Avvio analisi: {len(files)} immagini. "
            "Può richiedere tempo se usi Gemini."
        )
        _ensure_ocr_keys()

        def _work():
            def _prog(i, total, path, ok):
                name = os.path.basename(path)
                wx.CallAfter(
                    rtad_speak,
                    f"Immagine {i} di {total}: {name}. "
                    + ("Ok." if ok else "Problema."),
                )

            try:
                summary = rtad_ocr.batch_describe_folder(
                    folder,
                    include_alt=sel["include_alt"],
                    include_describe=sel["include_describe"],
                    include_labels=sel["include_labels"],
                    include_tech=sel["include_tech"],
                    save_txt=sel.get("save_txt", True),
                    recursive=sel.get("recursive", False),
                    on_progress=_prog,
                )
            except Exception as e:
                summary = {"total": 0, "ok": 0, "results": [], "error": str(e)}

            lines = [
                f"Cartella: {folder}",
                f"Immagini trovate: {summary.get('total', 0)}",
                f"Completate: {summary.get('ok', 0)}",
            ]
            if summary.get("error"):
                lines.append(f"Errore: {summary['error']}")
            if sel.get("save_txt"):
                lines.append(
                    "Accanto a ogni immagine è stato creato un file .rtad.txt "
                    "(se l'analisi è riuscita)."
                )
            fails = [
                r for r in (summary.get("results") or []) if not r.get("ok")
            ]
            if fails:
                lines.append("")
                lines.append("Con problemi:")
                for r in fails[:30]:
                    lines.append(
                        f"- {os.path.basename(r.get('path') or '')}: "
                        f"{r.get('error') or 'sconosciuto'}"
                    )
            body = "\n".join(lines)

            def _show():
                if not hasattr(self, "_image_info_frames") or self._image_info_frames is None:
                    self._image_info_frames = []
                frm = ImageInfoFrame(
                    None, "Batch cartella immagini", body, image_path=folder
                )
                self._image_info_frames.append(frm)
                frm.Show()
                frm.Raise()
                rtad_speak(
                    f"Batch terminato: {summary.get('ok', 0)} di "
                    f"{summary.get('total', 0)} ok."
                )

            wx.CallAfter(_show)

        threading.Thread(target=_work, daemon=True).start()

    def materialize_pdf_image_temp(self, file_path):
        """Estrae la migliore immagine da un PDF su file temp. Path o ''."""
        if not file_path or not os.path.isfile(file_path):
            return ""
        record = get_best_pdf_page_image(file_path)
        if not record:
            logos = extract_images_from_pdf(file_path)
            record = logos[0] if logos else None
        if not record:
            return ""
        suffix = ".jpg" if record.get("kind") == "jpeg" else ".png"
        try:
            fd, tmp = tempfile.mkstemp(suffix=suffix, prefix="rtad_pdf_")
            os.close(fd)
        except Exception:
            return ""
        if save_pdf_image_record_to_path(record, tmp) and os.path.isfile(tmp):
            return tmp
        try:
            os.remove(tmp)
        except Exception:
            pass
        return ""

    def describe_image_from_pdf(self, file_path, mode="describe"):
        """Estrae immagine dal PDF e avvia analisi (temp + delete_after).

        Passa source_path=PDF originale così «Salva testo» usa stem/cartella del PDF.
        """
        if not file_path or not os.path.isfile(file_path):
            rtad_speak("File PDF non trovato.")
            return
        rtad_speak("Estrazione immagine dal PDF…")
        pdf_path = os.path.normpath(file_path)

        def _work():
            tmp = self.materialize_pdf_image_temp(pdf_path)
            if not tmp:
                wx.CallAfter(
                    rtad_speak,
                    "Nessuna immagine utilizzabile in questo PDF "
                    "(solo loghi piccoli o nessuna grafica).",
                )
                return

            def _go(p=tmp, m=mode, src=pdf_path):
                self.show_image_analysis(
                    p, mode=m, delete_after=True, source_path=src
                )

            wx.CallAfter(_go)

        threading.Thread(target=_work, daemon=True).start()

    def on_describe_pdf_dialog(self, event=None):
        """Scegli un PDF e descrivi la sua immagine principale."""
        dlg = wx.FileDialog(
            self,
            "Scegli un PDF con immagine da descrivere",
            wildcard="PDF (*.pdf)|*.pdf",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        )
        if dlg.ShowModal() != wx.ID_OK:
            dlg.Destroy()
            return
        path = dlg.GetPath()
        dlg.Destroy()
        self.describe_image_from_pdf(path, mode="describe")

    def on_describe_from_url(self, event=None):
        describe_image_from_url_dialog(self, speak=rtad_speak)

    def on_describe_from_clipboard(self, event=None):
        describe_image_from_clipboard(self, speak=rtad_speak)

    def on_describe_from_screenshot(self, event=None):
        describe_image_from_screenshot(self, speak=rtad_speak)

    def change_sort_order(self, sort_type):
        self.sort_and_display_matches(sort_type)
        save_sort_preference(sort_type)
        if sort_type == "recent_first":
            _announce("Risultati ordinati dal più recente al meno recente.")
        elif sort_type == "oldest_first":
            _announce("Risultati ordinati dal meno recente al più recente.")
        elif sort_type == "name":
            _announce("Risultati ordinati alfabeticamente per nome.")

    def open_selected_mail_message(self):
        """Apre il testo del messaggio posta (non l'allegato PDF)."""
        sel = self.lst_results.GetSelection()
        if sel == wx.NOT_FOUND or sel not in self.file_map:
            return
        item = self.file_map[sel]
        file_to_open = item["file_path"]
        line_num = item.get("line_number")
        prefix = item.get("prefix", "")
        if prefix == "[MBOX]":
            self._open_message_html_or_viewer(
                file_to_open,
                line_num,
                self.current_query,
                item.get("viewer_text"),
                "[MBOX]",
            )
            return
        if os.path.splitext(file_to_open)[1].lower() == ".eml":
            self._open_message_html_or_viewer(
                file_to_open,
                None,
                self.current_query,
                "",
                "[EML]",
            )

    def save_attachment_pdf(self, item_data):
        """Salva l'allegato PDF estratto in una cartella scelta dall'utente."""
        att_path = (item_data or {}).get("attachment_export_path") or ""
        if not att_path or not os.path.isfile(att_path):
            _announce("Allegato PDF non disponibile per questo risultato.")
            return
        default_name = item_data.get("attachment_name") or os.path.basename(att_path)
        if not str(default_name).lower().endswith(".pdf"):
            default_name = f"{default_name}.pdf"
        default_dir = load_last_save_dir("pdf") or os.path.expanduser("~\\Desktop")
        if rtad_chat is not None:
            try:
                default_name = rtad_chat.free_save_name(default_dir, default_name)
            except Exception:
                pass
        dlg = wx.FileDialog(
            self,
            "Salva allegato PDF",
            defaultDir=default_dir,
            defaultFile=default_name,
            wildcard="PDF (*.pdf)|*.pdf",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        )
        if dlg.ShowModal() == wx.ID_OK:
            dest = dlg.GetPath()
            try:
                shutil.copy2(att_path, dest)
                save_last_save_dir("pdf", dest)
                _announce(f"Allegato PDF salvato: {os.path.basename(dest)}")
            except Exception as e:
                logging.error(f"Errore salvataggio allegato PDF: {e}")
                _announce("Errore nel salvataggio dell'allegato PDF.")
        dlg.Destroy()

    def copy_snippet_to_clipboard(self, snippet):
        if wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(snippet))
            wx.TheClipboard.Close()
            _announce("Blocco notizia / frase copiata negli appunti!")

    def copy_path_to_clipboard(self, file_path):
        if wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(file_path))
            wx.TheClipboard.Close()
            _announce("Percorso copiato negli appunti!")

    def copy_text_to_clipboard(self, item_data, mode="clean"):
        if isinstance(item_data, str):
            file_path = item_data
            prefix = ""
            item_data = {"file_path": file_path, "prefix": ""}
        else:
            file_path = item_data["file_path"]
            prefix = item_data.get("prefix", "")
        ext = os.path.splitext(file_path)[1].lower()
        mode = (mode or "clean").strip().lower()

        if ext in [".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tif", ".tiff", ".webp"]:
            ocr_txt = (item_data.get("ocr_text") or "").strip()
            if ocr_txt:
                if hasattr(rtad_ocr, "ocr_text_for_clipboard"):
                    hint = None
                    try:
                        q = (getattr(self, "current_query", None) or "").strip()
                        if q and q != "(OCR completo)":
                            hint = normalize_search_text(q).split() or None
                    except Exception:
                        hint = None
                    try:
                        ocr_txt = (
                            rtad_ocr.ocr_text_for_clipboard(
                                ocr_txt, mode=mode, hint_terms=hint
                            )
                            or ocr_txt
                        )
                    except TypeError:
                        ocr_txt = rtad_ocr.ocr_text_for_clipboard(ocr_txt) or ocr_txt
                if wx.TheClipboard.Open():
                    wx.TheClipboard.SetData(wx.TextDataObject(ocr_txt))
                    wx.TheClipboard.Close()
                    if mode == "full":
                        _announce("OCR completo dell'immagine copiato negli appunti!")
                    else:
                        _announce("Testo pulito dell'immagine copiato negli appunti!")
                else:
                    _announce("Impossibile copiare il testo OCR negli appunti.")
                return
            _announce(
                "Questo risultato è un’immagine: il match è sul nome file e "
                "l’OCR non ha restituito testo da copiare "
                "(grafica/loghi difficili, oppure cache vuota — prova Strumenti → Svuota cache OCR)."
            )
            return

        if prefix in ("[RSS]", "[FEED]"):
            url = item_data.get("article_url") or file_path
            text_content = (
                f"{item_data.get('file_name', '')}\n"
                f"{item_data.get('snippet', '')}\n"
                f"Link: {url}"
            )
            if wx.TheClipboard.Open():
                wx.TheClipboard.SetData(wx.TextDataObject(text_content))
                wx.TheClipboard.Close()
                _announce("Testo copiato negli appunti!")
            return

        text_content = ""
        if ext in [".docx", ".doc"]:
            paragraphs = extract_paragraphs_from_docx(file_path)
            text_content = "\n".join(paragraphs)
        elif ext == ".xlsx":
            text_content = "\n".join(
                (row.get("text") or "") for row in extract_rows_from_xlsx(file_path)
            )
        elif ext == ".pdf":
            ocr_txt = (item_data.get("ocr_text") or "").strip()
            lines = extract_lines_from_pdf(file_path)
            text_content = "\n".join(lines)
            if not text_content.strip() and ocr_txt:
                text_content = ocr_txt
                if hasattr(rtad_ocr, "ocr_text_for_clipboard"):
                    text_content = rtad_ocr.ocr_text_for_clipboard(text_content) or text_content
            if not text_content.strip():
                if get_best_pdf_page_image(file_path):
                    _announce(
                        "Questo PDF è una scansione: non c’è testo da copiare. "
                        "Usa Copia Immagine o Salva Immagine."
                    )
                else:
                    _announce(
                        "Nessun testo estraibile da questo PDF. "
                        "Prova Copia Immagine oppure Apri file."
                    )
                return
        elif ext in [".txt", ".eml", ".log", ".csv"] or prefix == "[FEED-RIGA]":
            try:
                with open(file_path, "rb") as f:
                    raw_data = f.read()
                if raw_data.startswith(b'\xff\xfe') or raw_data.startswith(b'\xfe\xff'):
                    text_content = raw_data.decode("utf-16", errors="ignore")
                else:
                    try:
                        text_content = raw_data.decode("utf-8")
                    except UnicodeDecodeError:
                        text_content = raw_data.decode("latin1", errors="ignore")
                text_content = text_content.replace('\x00', '')
                if ext == ".eml":
                    text_content = clean_eml_text(text_content)
            except Exception:
                pass

        if text_content:
            if wx.TheClipboard.Open():
                wx.TheClipboard.SetData(wx.TextDataObject(text_content))
                wx.TheClipboard.Close()
                _announce("Testo copiato negli appunti!")
        else:
            _announce("Impossibile copiare il testo da questo formato.")

    def copy_image_to_clipboard(self, item_data):
        if isinstance(item_data, str):
            file_path = item_data
            prefix = ""
        else:
            file_path = item_data["file_path"]
            prefix = item_data.get("prefix", "")
        ext = os.path.splitext(file_path)[1].lower()

        if prefix in ("[RSS]", "[FEED]", "[MBOX]", "[FEED-RIGA]"):
            _announce("Nessuna immagine da copiare per questo risultato.")
            return

        if ext in [".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tif", ".tiff", ".webp"]:
            try:
                img = (
                    rtad_ocr.load_wx_image_silent(file_path)
                    if rtad_ocr is not None
                    else None
                )
                if img is not None and img.IsOk() and wx.TheClipboard.Open():
                    wx.TheClipboard.SetData(wx.BitmapDataObject(wx.Bitmap(img)))
                    wx.TheClipboard.Close()
                    _announce("Immagine copiata negli appunti!")
                    return
            except Exception:
                pass
            _announce("Impossibile copiare l’immagine.")
            return

        if ext == ".pdf":
            try:
                record = get_best_pdf_page_image(file_path)
                if record is None:
                    logos = extract_images_from_pdf(file_path)
                    if logos:
                        top = logos[0]
                        _announce(
                            f"Trovato solo logo o icona "
                            f"({top['w']} per {top['h']} pixel), "
                            f"non una pagina intera. "
                            f"Prova Copia Testo oppure Apri file."
                        )
                    else:
                        _announce(
                            "Nessuna pagina grafica in questo PDF. "
                            "Prova Copia Testo oppure Apri file."
                        )
                    return
                img = pdf_image_record_to_wx_image(record)
                if img is not None and img.IsOk():
                    bmp = wx.Bitmap(img)
                    if bmp.IsOk() and wx.TheClipboard.Open():
                        wx.TheClipboard.SetData(wx.BitmapDataObject(bmp))
                        wx.TheClipboard.Close()
                        _announce(
                            f"Pagina grafica copiata negli appunti, "
                            f"{img.GetWidth()} per {img.GetHeight()} pixel. "
                            f"Originale {record['w']} per {record['h']}."
                        )
                        return
            except Exception:
                pass
            _announce(
                "Impossibile copiare l’immagine da questo PDF. "
                "Puoi usare Copia File altrove oppure Apri file."
            )
            return

        _announce("Nessuna immagine da copiare in questo formato.")

    def save_image_to_file(self, item_data):
        if isinstance(item_data, str):
            file_path = item_data
            prefix = ""
        else:
            file_path = item_data["file_path"]
            prefix = item_data.get("prefix", "")
        ext = os.path.splitext(file_path)[1].lower()
        base_name = os.path.splitext(os.path.basename(file_path))[0] or "immagine"

        if prefix in ("[RSS]", "[FEED]", "[MBOX]", "[FEED-RIGA]"):
            _announce("Nessuna immagine da salvare per questo risultato.")
            return

        default_dir = load_last_save_dir("image") or get_dynamic_desktop_path()
        wildcard = (
            "JPEG (*.jpg)|*.jpg|"
            "PNG (*.png)|*.png|"
            "Bitmap (*.bmp)|*.bmp|"
            "Tutti i file (*.*)|*.*"
        )

        if ext in [".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tif", ".tiff", ".webp"]:
            default_name = os.path.basename(file_path)
            if rtad_chat is not None:
                try:
                    default_name = rtad_chat.free_save_name(default_dir, default_name)
                except Exception:
                    pass
            dlg = wx.FileDialog(
                self,
                "Salva immagine",
                defaultDir=default_dir,
                defaultFile=default_name,
                wildcard=wildcard,
                style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
            )
            try:
                if dlg.ShowModal() != wx.ID_OK:
                    return
                dest = _file_dialog_chosen_path(dlg)
            finally:
                dlg.Destroy()
            try:
                shutil.copy2(file_path, dest)
                save_last_save_dir("image", dest)
                _announce(f"Immagine salvata in {dest}")
            except Exception:
                _announce("Impossibile salvare l’immagine.")
            return

        if ext == ".pdf":
            record = get_best_pdf_page_image(file_path)
            if record is None:
                logos = extract_images_from_pdf(file_path)
                if logos:
                    _announce(
                        "Trovato solo logo o icona, non una pagina da salvare. "
                        "Prova Copia Testo oppure Apri file."
                    )
                else:
                    _announce("Nessuna pagina grafica da salvare in questo PDF.")
                return
            default_ext = ".jpg" if record["kind"] == "jpeg" else ".png"
            default_name = base_name + default_ext
            if rtad_chat is not None:
                try:
                    default_name = rtad_chat.free_save_name(default_dir, default_name)
                except Exception:
                    pass
            dlg = wx.FileDialog(
                self,
                "Salva immagine dal PDF",
                defaultDir=default_dir,
                defaultFile=default_name,
                wildcard=wildcard,
                style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
            )
            try:
                if dlg.ShowModal() != wx.ID_OK:
                    return
                dest = _file_dialog_chosen_path(dlg)
            finally:
                dlg.Destroy()
            if not os.path.splitext(dest)[1]:
                dest = dest + default_ext
            if save_pdf_image_record_to_path(record, dest):
                save_last_save_dir("image", dest)
                _announce(
                    f"Immagine salvata, "
                    f"{record['w']} per {record['h']} pixel, in {dest}"
                )
            else:
                _announce("Impossibile salvare l’immagine dal PDF.")
            return

        _announce("Nessuna immagine da salvare in questo formato.")

    def copy_content_or_image_to_clipboard(self, item_data):
        """Compatibilità: reindirizza a Copia Testo."""
        self.copy_text_to_clipboard(item_data)

    def copy_file_to_destination(self, file_path):
        dlg = wx.DirDialog(
            self,
            "Seleziona la cartella dove copiare il file",
            defaultPath=get_dynamic_desktop_path(),
        )
        if dlg.ShowModal() == wx.ID_OK:
            dest_dir = dlg.GetPath()
            try:
                shutil.copy(file_path, dest_dir)
                _announce(f"File copiato con successo in {dest_dir}!")
            except Exception:
                _announce("Impossibile copiare il file nella destinazione.")
        dlg.Destroy()

    def open_containing_folder(self, file_path):
        try:
            subprocess.Popen(f'explorer /select,"{file_path}"')
            _announce("Apertura cartella contenitore in corso...")
        except Exception:
            _announce("Impossibile aprire la cartella contenitore.")


try:
    import controlTypes
    from NVDAObjects.IAccessible import IAccessible as _RTADIacc
except Exception:
    controlTypes = None
    _RTADIacc = object


def _rtad_send_message(hwnd, msg, wparam, lparam):
    send = ctypes.WinDLL("user32", use_last_error=True).SendMessageW
    send.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint,
        ctypes.c_void_p,
        ctypes.c_void_p,
    ]
    send.restype = ctypes.c_ssize_t
    return send(hwnd, msg, wparam, lparam)


def _rtad_list_item_vertically_visible(obj) -> bool:
    """True se la riga cade nel rettangolo verticale dell'elenco."""
    try:
        hwnd = int(obj.windowHandle)
        child = int(getattr(obj, "IAccessibleChildID", 0) or 0)
    except Exception:
        return False
    if hwnd <= 0 or child <= 0:
        return False
    rect = ctypes.wintypes.RECT()
    item = ctypes.wintypes.RECT()
    get_rect = ctypes.WinDLL("user32", use_last_error=True).GetClientRect
    get_rect.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.wintypes.RECT)]
    get_rect.restype = ctypes.c_int
    if not get_rect(hwnd, ctypes.byref(rect)):
        return False
    got = _rtad_send_message(hwnd, 0x0198, child - 1, ctypes.byref(item))
    if int(got) < 0:
        return False
    return item.bottom > rect.top and item.top < rect.bottom


class RTADResultsListItem(_RTADIacc):
    """Nell'Add-on NVDA è nello stesso processo.

    Una riga più larga dello schermo veniva detta invisibile e fuori schermo
    anche se era evidenziata. Il testo della riga resta intero.
    """

    def _get_states(self):
        states = set(super().states)
        if controlTypes is None:
            return states
        if (
            controlTypes.State.FOCUSED in states
            or controlTypes.State.SELECTED in states
        ):
            states.discard(controlTypes.State.OFFSCREEN)
            states.discard(controlTypes.State.INVISIBLE)
        return states

    def _get_location(self):
        try:
            loc = super().location
        except Exception:
            loc = None
        clipped = _rtad_clip_location_to_list(self, loc)
        return loc if clipped is None else clipped


def _rtad_results_list_hwnds():
    found = set()
    try:
        windows = list(wx.GetTopLevelWindows())
    except Exception:
        return found
    for window in windows:
        try:
            if not isinstance(window, SearchFrame):
                continue
            lst = getattr(window, "lst_results", None)
            if lst is None:
                continue
            found.add(int(lst.GetHandle()))
        except Exception:
            continue
    return found


def _rtad_user32():
    lib = ctypes.WinDLL("user32", use_last_error=True)
    lib.GetParent.argtypes = [ctypes.c_void_p]
    lib.GetParent.restype = ctypes.c_void_p
    lib.GetClassNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    lib.GetClassNameW.restype = ctypes.c_int
    lib.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    lib.GetWindowTextW.restype = ctypes.c_int
    lib.IsWindowVisible.argtypes = [ctypes.c_void_p]
    lib.IsWindowVisible.restype = ctypes.c_int
    lib.GetClientRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.wintypes.RECT)]
    lib.GetClientRect.restype = ctypes.c_int
    lib.ClientToScreen.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.wintypes.POINT)]
    lib.ClientToScreen.restype = ctypes.c_int
    return lib


def _rtad_hwnd_is_results_list(hwnd) -> bool:
    if not hwnd:
        return False
    if hwnd in _rtad_results_list_hwnds():
        return True
    try:
        lib = _rtad_user32()
        cls_buf = ctypes.create_unicode_buffer(64)
        if lib.GetClassNameW(hwnd, cls_buf, 64) <= 0:
            return False
        if cls_buf.value != "ListBox":
            return False
        cur = hwnd
        title = ctypes.create_unicode_buffer(256)
        for _step in range(10):
            if lib.GetWindowTextW(cur, title, 256) > 0 and APP_TITLE in title.value:
                return True
            parent = lib.GetParent(cur)
            if not parent:
                break
            cur = int(parent)
    except Exception:
        return False
    return False


def _rtad_clip_location_to_list(obj, loc):
    """Il rettangolo della riga resta dentro l'elenco, così non esce dallo schermo."""
    try:
        hwnd = int(obj.windowHandle or 0)
    except Exception:
        return None
    if not _rtad_hwnd_is_results_list(hwnd):
        return None
    try:
        import locationHelper
        lib = _rtad_user32()
        rect = ctypes.wintypes.RECT()
        if not lib.GetClientRect(hwnd, ctypes.byref(rect)):
            return None
        origin = ctypes.wintypes.POINT(0, 0)
        if not lib.ClientToScreen(hwnd, ctypes.byref(origin)):
            return None
        width = max(1, int(rect.right) - int(rect.left))
        client_h = max(1, int(rect.bottom) - int(rect.top))
        top = int(origin.y)
        item_h = 24
        if loc is not None and getattr(loc, "height", 0):
            item_h = max(1, int(loc.height))
            item_top = int(loc.top)
            if origin.y <= item_top < origin.y + client_h:
                top = item_top
        if item_h > client_h:
            item_h = client_h
        return locationHelper.RectLTWH(int(origin.x), top, width, item_h)
    except Exception:
        return None


class GlobalPlugin(globalPluginHandler.GlobalPlugin):

    def __init__(self):
        super(GlobalPlugin, self).__init__()
        self._image_info_frames = []
        try:
            import rtad_cycle

            rtad_cycle.install(speak_accessible, hook_keys=True)
        except Exception:
            pass
        try:
            wx.CallLater(1200, self._resume_record_schedules)
        except Exception:
            pass

    def _rtad_search_frame(self):
        for window in list(wx.GetTopLevelWindows()):
            try:
                if isinstance(window, SearchFrame) and not window.IsBeingDeleted():
                    return window
            except Exception:
                continue
        return None

    def _record_saved_now(self, path):
        frame = self._rtad_search_frame()
        if frame is not None:
            frame._record_saved(path)

    def _record_open_player_now(self, path):
        if not path or not os.path.isfile(path):
            speak_accessible("Il file non c'è più.", force=True)
            return
        frame = self._rtad_search_frame()
        if frame is not None:
            frame._record_open_player(path)
            return
        if rtad_player is None:
            speak_accessible("Modulo riproduttore non disponibile.", force=True)
            return
        opened = rtad_player.open_dialog(
            None,
            lambda text: speak_accessible(text, force=True),
            path=path,
            config_dir=CONFIG_DIR,
            clipboard_paths=paths_from_windows_clipboard,
        )
        _yield_to_modal(opened)

    def _resume_record_schedules(self):
        if rtad_record is None:
            return
        try:
            speak = lambda text: speak_accessible(text, force=True)
            frame = self._rtad_search_frame()
            rtad_record.start_watch(
                speak,
                CONFIG_DIR,
                self._record_saved_now,
                self._record_open_player_now,
                False,
            )
            if rtad_record.load_schedules():
                rtad_record.resume_pending(
                    frame,
                    speak,
                    CONFIG_DIR,
                    self._record_saved_now,
                    self._record_open_player_now,
                    False,
                )
        except Exception:
            logging.exception("resume record schedules")

    def chooseNVDAObjectOverlayClasses(self, obj, clsList):
        """La riga evidenziata dell'elenco non si dice fuori schermo."""
        if controlTypes is None or _RTADIacc is object:
            return
        try:
            role = obj.role
        except Exception:
            return
        if role != controlTypes.Role.LISTITEM:
            return
        try:
            hwnd = int(obj.windowHandle or 0)
        except Exception:
            return
        if not _rtad_hwnd_is_results_list(hwnd):
            return
        clsList.insert(0, RTADResultsListItem)

    @scriptHandler.script(
        description="Apri la finestra principale di Ricerca Testuale",
        category="Ricerca Testuale Accesso Digitale",
        gesture="kb:NVDA+shift+control+f",
    )
    def script_openSearch(self, gesture):
        try:
            wx.CallAfter(self.open_search_window)
        except Exception as e:
            rtad_speak(f"Errore avvio ricerca: {e}")

    @scriptHandler.script(
        description="Mostra la finestra dei comandi rapidi",
        category="Ricerca Testuale Accesso Digitale",
        gesture="kb:NVDA+shift+control+s",
    )
    def script_showShortcuts(self, gesture):
        try:
            wx.CallAfter(self.show_shortcuts_dialog)
        except Exception as e:
            rtad_speak(f"Errore apertura comandi: {e}")

    @scriptHandler.script(
        description="Apri la pagina delle Donazioni PayPal",
        category="Ricerca Testuale Accesso Digitale",
        gesture="kb:NVDA+shift+control+d",
    )
    def script_openDonation(self, gesture):
        webbrowser.open(DONATION_URL)
        rtad_speak("Apertura pagina donazioni...")

    @scriptHandler.script(
        description=(
            "Descrivi la grafica sotto il navigatore (web) "
            "oppure il file immagine selezionato in Esplora file"
        ),
        category="Ricerca Testuale Accesso Digitale",
        gesture="kb:NVDA+shift+g",
    )
    def script_describeCurrentGraphic(self, gesture):
        # Esegui subito sul thread NVDA (non CallAfter): altrimenti si perde il navigatore.
        try:
            self.describe_current_graphic()
        except Exception as e:
            rtad_speak(f"Errore descrizione grafica: {e}")

    def describe_current_graphic(self):
        """Snapshot navigatore/file (thread NVDA) poi analisi in background."""
        if rtad_ocr is None:
            rtad_speak("Modulo immagini non disponibile.")
            return
        # 1) Leggi navigatore / selezione file QUI (thread principale)
        snap = snapshot_navigator_image_source()
        if not snap.get("ok_source"):
            rtad_speak(
                snap.get("error")
                or "Nessuna figura o file immagine utilizzabile."
            )
            return
        if snap.get("file_path"):
            rtad_speak("Analisi file immagine in corso…")
        else:
            rtad_speak("Preparazione immagine dal navigatore…")

        def _work():
            res = materialize_image_from_snapshot(snap)
            if not res.get("ok") or not res.get("path"):
                wx.CallAfter(
                    rtad_speak,
                    res.get("error")
                    or "Impossibile ottenere l'immagine dal navigatore.",
                )
                return
            method = res.get("method") or ""
            delete_after = method in ("url", "capture")
            base = os.path.basename(res.get("path") or "") or "immagine"
            nav_name = (snap.get("name") or "").strip()
            if method == "file":
                msg = f"Analisi file locale: {base}."
            elif method == "url":
                # Se il nome accessibile differisce dal file CDN, lo diciamo
                if nav_name and nav_name.lower() not in base.lower():
                    msg = (
                        f"Immagine web scaricata ({base}). "
                        f"Figura: {nav_name[:80]}. Analisi in corso…"
                    )
                else:
                    msg = f"Immagine web scaricata ({base}). Analisi in corso…"
            elif method == "capture":
                wh = ""
                try:
                    w, h = rtad_ocr._read_image_dimensions(res.get("path") or "")
                    if w and h:
                        wh = f", {w} per {h} pixel"
                except Exception:
                    wh = ""
                msg = f"Area schermo catturata{wh}. Analisi in corso…"
            else:
                msg = "Analisi immagine in corso…"
            wx.CallAfter(rtad_speak, msg)
            wx.CallAfter(
                run_image_analysis,
                self,
                res["path"],
                "describe",
                False,
                delete_after,
                rtad_speak,
                None,
                image_url=res.get("image_url") or "",
                page_url=res.get("page_url") or "",
                from_screen=bool(res.get("from_screen")),
            )

        threading.Thread(target=_work, daemon=True).start()

    def open_search_window(self):
        try:
            live = None
            for window in list(wx.GetTopLevelWindows()):
                try:
                    if isinstance(window, SearchFrame) and not window.IsBeingDeleted():
                        live = window
                        break
                except Exception:
                    continue
            if live is not None:
                live._wake_search_frame(restore=True, force=True)
                return
            frame = SearchFrame()
            frame.Show()
            frame.Raise()
            frame.txt_query.SetFocus()
            wx.CallAfter(_release_foreign_owned)
            if check_first_run_update():
                wx.CallLater(600, frame.show_whats_new_dialog)
        except Exception as e:
            rtad_speak(f"Impossibile aprire la finestra di ricerca: {e}")

    def show_shortcuts_dialog(self):
        try:
            frame = ShortcutsFrame(None)
            frame.Show()
            frame.Raise()
        except Exception as e:
            rtad_speak(f"Impossibile aprire i comandi: {e}")
