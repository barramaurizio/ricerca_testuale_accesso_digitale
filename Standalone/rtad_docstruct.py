# -*- coding: utf-8 -*-
"""RTAD — struttura documenti (outline/TOC + link) per DOCX, ODT, EPUB e PDF.

Gemello SA/Add-on. Solo stdlib (zipfile + xml.etree + zlib per PDF).
PDF: sommario (/Outlines) e link URI (/Annot /Link); il testo piano
resta spesso riempito dal chiamante (estrattore PDF di app_gui / add-on).
"""

from __future__ import annotations

import html
import logging
import os
import shutil
import threading
import pathlib
import re
import subprocess
import sys
import tempfile
import webbrowser
import zipfile
import zlib
import xml.etree.ElementTree as ET
from urllib.parse import unquote

MAX_DOCX_XML_BYTES = 25 * 1024 * 1024
MAX_EPUB_BYTES = 80 * 1024 * 1024
MAX_EPUB_CHAPTERS = 80
MAX_EPUB_CHAPTER_XML_BYTES = 4 * 1024 * 1024
MAX_PDF_BYTES = 80 * 1024 * 1024
MAX_PDF_OBJ_INFLATE = 4 * 1024 * 1024
MAX_OUTLINE = 500
MAX_LINKS = 500
MAX_BODY_CHARS = 2_000_000
MAX_PDF_OUTLINE_WALK = 2000

_HEADING_STYLE_RE = re.compile(
    r"^(?:Heading|Titolo|Title|heading|titolo|title)\s*(\d+)$",
    re.I,
)
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"[ \t\f\v]+")
_HREF_RE = re.compile(
    r'(?is)<a\b[^>]*\bhref\s*=\s*["\']([^"\']+)["\'][^>]*>(.*?)</a>'
)
_HEADING_HTML_RE = re.compile(
    r"(?is)<h([1-6])\b[^>]*>(.*?)</h\1>"
)


def _local(tag: str) -> str:
    if not tag:
        return ""
    if "}" in tag:
        return tag.rsplit("}", 1)[-1]
    return tag


def _empty_result(fmt: str = "", message: str = "") -> dict:
    return {
        "ok": False,
        "format": fmt or "",
        "title": "",
        "outline": [],
        "links": [],
        "body": "",
        "plain": "",
        "has_structure": False,
        "message": message or "Nessuna struttura disponibile.",
    }


def _strip_html_text(raw: str) -> str:
    text = _TAG_RE.sub(" ", raw or "")
    text = html.unescape(text)
    return _WS_RE.sub(" ", text).strip()


def _docx_rels_map(zf: zipfile.ZipFile) -> dict:
    """rId -> Target URL/path da word/_rels/document.xml.rels."""
    out = {}
    try:
        raw = zf.read("word/_rels/document.xml.rels")
    except KeyError:
        return out
    try:
        root = ET.fromstring(raw)
    except Exception:
        return out
    for el in root.iter():
        if _local(el.tag) != "Relationship":
            continue
        rid = el.attrib.get("Id") or ""
        target = el.attrib.get("Target") or ""
        if rid and target:
            out[rid] = target.strip()
    return out


def _docx_heading_level(p_el) -> int | None:
    """Livello titolo 1..9 da pStyle o outlineLvl, altrimenti None."""
    for child in list(p_el):
        if _local(child.tag) != "pPr":
            continue
        for sub in child.iter():
            ln = _local(sub.tag)
            if ln == "outlineLvl":
                val = sub.attrib.get(
                    "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val"
                ) or sub.attrib.get("val")
                try:
                    n = int(val) + 1
                    if 1 <= n <= 9:
                        return n
                except (TypeError, ValueError):
                    pass
            if ln == "pStyle":
                style = (
                    sub.attrib.get(
                        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val"
                    )
                    or sub.attrib.get("val")
                    or ""
                )
                m = _HEADING_STYLE_RE.match(style.strip())
                if m:
                    try:
                        n = int(m.group(1))
                        if 1 <= n <= 9:
                            return n
                    except ValueError:
                        pass
                low = style.strip().lower()
                if low in ("title", "titolo"):
                    return 1
    return None


def _docx_para_text(p_el) -> str:
    parts = []
    for el in p_el.iter():
        if _local(el.tag) == "t" and el.text:
            parts.append(el.text)
        if _local(el.tag) == "tab":
            parts.append("\t")
    return "".join(parts).strip()


_W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_HYPERLINK_L_RE = re.compile(r'HYPERLINK\s+\\l\s+"([^"]+)"', re.I)


def _w_attr(el, name: str) -> str:
    return (el.attrib.get(f"{_W_NS}{name}") or el.attrib.get(name) or "").strip()


def _docx_bookmark_names(p_el) -> list[str]:
    names = []
    for el in p_el.iter():
        if _local(el.tag) != "bookmarkStart":
            continue
        name = _w_attr(el, "name")
        if not name or name == "_GoBack":
            continue
        if name not in names:
            names.append(name)
    return names


def _docx_field_anchors(p_el) -> list[str]:
    parts = []
    for el in p_el.iter():
        if _local(el.tag) == "instrText" and el.text:
            parts.append(el.text)
    blob = "".join(parts)
    if "HYPERLINK" not in blob.upper():
        return []
    found = []
    for match in _HYPERLINK_L_RE.finditer(blob):
        name = (match.group(1) or "").strip()
        if name and name not in found:
            found.append(name)
    return found


def _link_title_keys(text: str) -> list[str]:
    raw = re.sub(r"\s+", " ", (text or "").strip())
    if not raw:
        return []
    keys: list[str] = []

    def add(value: str) -> None:
        value = re.sub(r"\s+", " ", (value or "").strip())
        folded = value.casefold()
        if value and folded not in keys:
            keys.append(folded)

    add(raw)
    head = raw.split("\t", 1)[0]
    add(head)
    add(re.sub(r"\s+\d+\s*$", "", head))
    add(re.sub(r"\s*\.+\s*\d+\s*$", "", head))
    return keys


def _resolve_internal_links(links: list, bookmarks: dict, outline: list) -> None:
    """Un link interno punta al titolo del segnalibro, o al titolo con lo stesso testo."""
    by_title: dict[str, dict] = {}
    for item in outline:
        for key in _link_title_keys(item.get("title") or ""):
            by_title.setdefault(key, item)
    for link in links:
        href = str(link.get("href") or "")
        low = href.lower()
        if low.startswith(("http://", "https://", "mailto:")):
            continue
        anchor = str(link.get("anchor") or "").strip()
        if href.startswith("#") and not anchor:
            anchor = href[1:].strip()
        target = bookmarks.get(anchor) if anchor else None
        if not target:
            for key in _link_title_keys(link.get("text") or ""):
                item = by_title.get(key)
                if item:
                    target = {
                        "title": item.get("title") or "",
                        "level": int(item.get("level") or 1),
                    }
                    break
        title = str((target or {}).get("title") or "").strip()
        if title:
            link["target_title"] = title
            link["target_level"] = int((target or {}).get("level") or 1) or 1
            link["where"] = f"titolo «{title}»"
        else:
            link["where"] = "destinazione interna, titolo non trovato"


def _docx_collect_links(p_el, rels: dict, links: list, seen: set) -> None:
    before = len(links)
    for el in p_el.iter():
        if _local(el.tag) != "hyperlink":
            continue
        rid = el.attrib.get(
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        ) or el.attrib.get("id")
        anchor = _w_attr(el, "anchor")
        href = ""
        if rid and rid in rels:
            href = rels[rid]
            if anchor and "#" not in href:
                href = f"{href}#{anchor}"
        elif anchor:
            href = f"#{anchor}"
        text = "".join(
            (t.text or "")
            for t in el.iter()
            if _local(t.tag) == "t"
        ).strip()
        if not text and not href:
            continue
        if not href:
            href = "(destinazione interna)"
        key = (text, href)
        if key in seen:
            continue
        seen.add(key)
        links.append({"text": text or href, "href": href, "anchor": anchor})
        if len(links) >= MAX_LINKS:
            return
    if len(links) >= MAX_LINKS:
        return
    para_anchors = {
        str(item.get("anchor") or "")
        for item in links[before:]
    }
    for anchor in _docx_field_anchors(p_el):
        if anchor in para_anchors:
            continue
        text = _docx_para_text(p_el)
        href = f"#{anchor}"
        key = (text, href)
        if key in seen:
            continue
        seen.add(key)
        links.append({"text": text or href, "href": href, "anchor": anchor})
        if len(links) >= MAX_LINKS:
            return


def extract_structure_from_docx(file_path: str) -> dict:
    """Outline (titoli) + hyperlink da DOCX OOXML."""
    res = _empty_result("docx")
    try:
        if not file_path or not os.path.isfile(file_path):
            res["message"] = "File non trovato."
            return res
        with open(file_path, "rb") as f:
            magic = f.read(4)
        if magic[:2] != b"PK":
            res["message"] = (
                "Questo .doc non è OOXML (formato Word vecchio). "
                "Convertilo in .docx per la struttura, oppure apri con Word."
            )
            return res
        with zipfile.ZipFile(file_path, "r") as zf:
            try:
                info = zf.getinfo("word/document.xml")
            except KeyError:
                res["message"] = "DOCX senza document.xml leggibile."
                return res
            if info.file_size > MAX_DOCX_XML_BYTES:
                res["message"] = "Documento troppo grande per l'analisi struttura."
                return res
            raw = zf.read("word/document.xml")
            if len(raw) > MAX_DOCX_XML_BYTES:
                raw = raw[:MAX_DOCX_XML_BYTES]
            try:
                tree = ET.fromstring(raw)
            except Exception as e:
                res["message"] = f"XML DOCX non valido: {e}"
                return res
            rels = _docx_rels_map(zf)
            outline = []
            links = []
            seen_links: set = set()
            bookmarks: dict[str, dict] = {}
            body_lines = []
            plain_lines = []
            for p in tree.iter():
                if _local(p.tag) != "p":
                    continue
                text = _docx_para_text(p)
                names = _docx_bookmark_names(p)
                level = _docx_heading_level(p) if text else None
                if text and level:
                    outline.append(
                        {
                            "level": level,
                            "title": text,
                            "anchor": names[0] if names else "",
                        }
                    )
                    body_lines.append(f"[H{level}] {text}")
                elif text:
                    body_lines.append(text)
                if text:
                    plain_lines.append(text)
                    for name in names:
                        bookmarks.setdefault(
                            name,
                            {"title": text, "level": int(level or 0)},
                        )
                _docx_collect_links(p, rels, links, seen_links)
                if len(outline) >= MAX_OUTLINE and len(links) >= MAX_LINKS:
                    break
            _resolve_internal_links(links, bookmarks, outline)
            body = "\n".join(body_lines)
            if len(body) > MAX_BODY_CHARS:
                body = body[:MAX_BODY_CHARS] + "\n…"
            plain = "\n".join(plain_lines)
            has_struct = bool(outline or links)
            res.update(
                {
                    "ok": True,
                    "title": os.path.basename(file_path),
                    "outline": outline[:MAX_OUTLINE],
                    "links": links[:MAX_LINKS],
                    "body": body,
                    "plain": plain,
                    "has_structure": has_struct,
                    "message": (
                        f"DOCX: {len(outline)} titoli, {len(links)} link."
                        if has_struct
                        else (
                            "DOCX senza titoli/stile Heading né link rilevati. "
                            "Mostro il testo piano."
                        )
                    ),
                }
            )
            return res
    except Exception as e:
        logging.debug(f"extract_structure_from_docx: {e}")
        res["message"] = f"Errore lettura DOCX: {e}"
        return res


def _find_opf_path(zf: zipfile.ZipFile) -> str | None:
    try:
        raw = zf.read("META-INF/container.xml")
    except KeyError:
        for name in zf.namelist():
            if name.lower().endswith(".opf"):
                return name
        return None
    try:
        root = ET.fromstring(raw)
    except Exception:
        return None
    for el in root.iter():
        if _local(el.tag) == "rootfile":
            full = el.attrib.get("full-path")
            if full:
                return full.replace("\\", "/")
    return None


def _join_opf(opf_path: str, href: str) -> str:
    href = (href or "").replace("\\", "/").split("#", 1)[0]
    if not href:
        return ""
    opf_dir = opf_path.rsplit("/", 1)[0] if "/" in opf_path else ""
    full = f"{opf_dir}/{href}" if opf_dir else href
    parts = []
    for p in full.split("/"):
        if p in ("", "."):
            continue
        if p == "..":
            if parts:
                parts.pop()
            continue
        parts.append(p)
    return "/".join(parts)


def _opf_spine_hrefs(zf: zipfile.ZipFile, opf_path: str) -> list[str]:
    try:
        root = ET.fromstring(zf.read(opf_path))
    except Exception:
        return []
    id_to_href = {}
    for el in root.iter():
        if _local(el.tag) != "item":
            continue
        iid = el.attrib.get("id")
        href = el.attrib.get("href")
        if not iid or not href:
            continue
        media = (el.attrib.get("media-type") or "").lower()
        low = href.lower()
        if media and not any(x in media for x in ("xhtml", "html", "xml", "dtbook")):
            if not low.endswith((".xhtml", ".html", ".htm", ".xml")):
                continue
        id_to_href[iid] = href.replace("\\", "/")
    hrefs = []
    for el in root.iter():
        if _local(el.tag) != "itemref":
            continue
        href = id_to_href.get(el.attrib.get("idref") or "")
        if not href:
            continue
        hrefs.append(_join_opf(opf_path, href))
        if len(hrefs) >= MAX_EPUB_CHAPTERS:
            break
    return hrefs


def _opf_nav_ncx_paths(zf: zipfile.ZipFile, opf_path: str) -> tuple[str, str]:
    """Ritorna (nav_xhtml, ncx_path) se presenti nell'OPF."""
    nav = ""
    ncx = ""
    try:
        root = ET.fromstring(zf.read(opf_path))
    except Exception:
        return "", ""
    for el in root.iter():
        if _local(el.tag) != "item":
            continue
        href = el.attrib.get("href") or ""
        props = (el.attrib.get("properties") or "").lower()
        media = (el.attrib.get("media-type") or "").lower()
        full = _join_opf(opf_path, href)
        if "nav" in props and not nav:
            nav = full
        if "ncx" in media or href.lower().endswith(".ncx"):
            if not ncx:
                ncx = full
    return nav, ncx


def _parse_ncx_outline(zf: zipfile.ZipFile, ncx_path: str) -> tuple[str, list]:
    title = ""
    outline = []
    try:
        raw = zf.read(ncx_path)
        root = ET.fromstring(raw)
    except Exception:
        return title, outline

    def walk(el, level: int):
        for child in list(el):
            if _local(child.tag) == "navPoint":
                label = ""
                for sub in child:
                    if _local(sub.tag) == "navLabel":
                        label = "".join(sub.itertext()).strip()
                        break
                if label:
                    outline.append({"level": level, "title": label, "anchor": ""})
                if len(outline) < MAX_OUTLINE:
                    walk(child, level + 1)

    for el in root.iter():
        if _local(el.tag) == "docTitle" and not title:
            title = "".join(el.itertext()).strip()
        if _local(el.tag) == "navMap":
            walk(el, 1)
            break
    return title, outline


def _parse_nav_xhtml_outline(zf: zipfile.ZipFile, nav_path: str) -> list:
    outline = []
    try:
        raw = zf.read(nav_path).decode("utf-8", errors="ignore")
    except Exception:
        return outline
    # Lista toc: <li><a …>titolo</a> — livello grezzo da nesting ol/ul non necessario
    for m in re.finditer(r"(?is)<a\b[^>]*>(.*?)</a>", raw):
        label = _strip_html_text(m.group(1))
        if label:
            outline.append({"level": 1, "title": label, "anchor": ""})
        if len(outline) >= MAX_OUTLINE:
            break
    return outline


def _read_zip_member(zf: zipfile.ZipFile, href: str) -> bytes:
    try:
        return zf.read(href)
    except KeyError:
        low = href.lower()
        match = next((n for n in zf.namelist() if n.lower() == low), None)
        if not match:
            return b""
        return zf.read(match)


def extract_structure_from_epub(file_path: str) -> dict:
    """TOC (NCX/nav) + titoli HTML + link da EPUB."""
    res = _empty_result("epub")
    try:
        if not file_path or not os.path.isfile(file_path):
            res["message"] = "File non trovato."
            return res
        try:
            size = os.path.getsize(file_path)
        except OSError:
            size = 0
        if size > MAX_EPUB_BYTES:
            res["message"] = "EPUB troppo grande per l'analisi struttura."
            return res
        with zipfile.ZipFile(file_path, "r") as zf:
            opf = _find_opf_path(zf)
            if not opf:
                res["message"] = "EPUB senza OPF leggibile."
                return res
            nav_path, ncx_path = _opf_nav_ncx_paths(zf, opf)
            title = ""
            outline: list = []
            if ncx_path:
                title, outline = _parse_ncx_outline(zf, ncx_path)
            if not outline and nav_path:
                outline = _parse_nav_xhtml_outline(zf, nav_path)
            # Fallback: cerca toc.ncx nel package
            if not outline:
                for name in zf.namelist():
                    if name.lower().endswith("toc.ncx"):
                        title, outline = _parse_ncx_outline(zf, name)
                        break

            hrefs = _opf_spine_hrefs(zf, opf)
            if not hrefs:
                hrefs = [
                    n
                    for n in zf.namelist()
                    if n.lower().endswith((".xhtml", ".html", ".htm"))
                ][:MAX_EPUB_CHAPTERS]

            links = []
            body_lines = []
            plain_lines = []
            heading_from_html = []
            for href in hrefs:
                raw_b = _read_zip_member(zf, href)
                if not raw_b:
                    continue
                if len(raw_b) > MAX_EPUB_CHAPTER_XML_BYTES:
                    raw_b = raw_b[:MAX_EPUB_CHAPTER_XML_BYTES]
                raw = raw_b.decode("utf-8", errors="ignore")
                for hm in _HEADING_HTML_RE.finditer(raw):
                    level = int(hm.group(1))
                    htxt = _strip_html_text(hm.group(2))
                    if htxt:
                        heading_from_html.append(
                            {"level": level, "title": htxt, "anchor": ""}
                        )
                        body_lines.append(f"[H{level}] {htxt}")
                        plain_lines.append(htxt)
                for am in _HREF_RE.finditer(raw):
                    href_u = unquote((am.group(1) or "").strip())
                    atxt = _strip_html_text(am.group(2))
                    if href_u.startswith("#") and not atxt:
                        continue
                    if href_u.lower().startswith("javascript:"):
                        continue
                    links.append({"text": atxt or href_u, "href": href_u})
                    if len(links) >= MAX_LINKS:
                        break
                # Paragrafi residuali (senza ridoppiare i soli heading già presi)
                chunk = re.sub(
                    r"(?i)</(p|div|li|tr|br\s*/?)>",
                    "\n",
                    raw,
                )
                chunk = re.sub(r"(?is)<h[1-6]\b[^>]*>.*?</h[1-6]>", "\n", chunk)
                chunk = _TAG_RE.sub(" ", chunk)
                chunk = html.unescape(chunk)
                chunk = _WS_RE.sub(" ", chunk)
                for line in chunk.splitlines():
                    s = line.strip()
                    if s:
                        body_lines.append(s)
                        plain_lines.append(s)
                if len(body_lines) > 20000:
                    break

            if not outline and heading_from_html:
                outline = heading_from_html[:MAX_OUTLINE]

            body = "\n".join(body_lines)
            if len(body) > MAX_BODY_CHARS:
                body = body[:MAX_BODY_CHARS] + "\n…"
            plain = "\n".join(plain_lines)
            has_struct = bool(outline or links)
            if not title:
                title = os.path.basename(file_path)
            res.update(
                {
                    "ok": True,
                    "title": title,
                    "outline": outline[:MAX_OUTLINE],
                    "links": links[:MAX_LINKS],
                    "body": body,
                    "plain": plain,
                    "has_structure": has_struct,
                    "message": (
                        f"EPUB: {len(outline)} voci di sommario/titoli, {len(links)} link."
                        if has_struct
                        else (
                            "EPUB senza sommario/titoli né link rilevati. "
                            "Mostro il testo piano."
                        )
                    ),
                }
            )
            return res
    except Exception as e:
        logging.debug(f"extract_structure_from_epub: {e}")
        res["message"] = f"Errore lettura EPUB: {e}"
        return res


_NAV_TOC_RE = re.compile(
    r'(?is)<nav\b[^>]*\btype\s*=\s*["\'][^"\']*\btoc\b[^"\']*["\'][^>]*>(.*?)</nav>'
)
_NAV_A_RE = re.compile(r"(?is)<a\b([^>]*)>(.*?)</a>")
_NAV_HREF_RE = re.compile(
    r"""(?is)\bhref\s*=\s*(?:"([^"]*)"|'([^']*)')"""
)
MSG_EPUB_NO_CHAPTER = "Questo EPUB non ha capitoli."
MSG_EPUB_CHAPTER_MISS = "Questo capitolo non c'è nel libro."


def _zip_norm(path: str) -> str:
    parts = []
    for piece in (path or "").replace("\\", "/").split("/"):
        if piece in ("", "."):
            continue
        if piece == "..":
            if parts:
                parts.pop()
            continue
        parts.append(piece)
    return "/".join(parts)


def _resolve_member(base_member: str, href: str) -> tuple[str, str]:
    """Percorso nel libro e punto #, a partire dal file che contiene il link."""
    raw = unquote((href or "").replace("\\", "/").strip())
    if not raw:
        return "", ""
    low = raw.lower()
    if low.startswith(("http://", "https://", "mailto:", "javascript:", "data:")):
        return "", ""
    path, frag = (raw.split("#", 1) + [""])[:2]
    frag = unquote(frag)
    if not path:
        member = (base_member or "").split("#", 1)[0]
        return member, frag
    path = path.lstrip("/")
    directory = base_member.rsplit("/", 1)[0] if "/" in (base_member or "") else ""
    full = f"{directory}/{path}" if directory else path
    return _zip_norm(full), frag


def _toc_from_nav(zf: zipfile.ZipFile, nav_path: str) -> list:
    try:
        raw = zf.read(nav_path).decode("utf-8", errors="ignore")
    except Exception:
        return []
    found = _NAV_TOC_RE.search(raw)
    if not found:
        return []
    items = []
    for match in _NAV_A_RE.finditer(found.group(1)):
        href_m = _NAV_HREF_RE.search(match.group(1) or "")
        if not href_m:
            continue
        href = href_m.group(1) if href_m.group(1) is not None else href_m.group(2)
        label = _strip_html_text(match.group(2))
        member, frag = _resolve_member(nav_path, href or "")
        if not label or not member:
            continue
        if not member.lower().endswith((".xhtml", ".html", ".htm", ".xml")):
            continue
        items.append(
            {"level": 1, "title": label, "member": member, "fragment": frag}
        )
        if len(items) >= MAX_OUTLINE:
            break
    return items


def _toc_from_ncx(zf: zipfile.ZipFile, ncx_path: str) -> tuple[str, list]:
    title = ""
    items = []
    try:
        root = ET.fromstring(zf.read(ncx_path))
    except Exception:
        return title, items

    def walk(el, level: int):
        for child in list(el):
            if _local(child.tag) != "navPoint":
                continue
            label = ""
            src = ""
            for sub in child:
                if _local(sub.tag) == "navLabel" and not label:
                    label = "".join(sub.itertext()).strip()
                if _local(sub.tag) == "content" and not src:
                    src = (sub.attrib.get("src") or "").strip()
            label = _strip_html_text(label)
            member, frag = _resolve_member(ncx_path, src)
            if label and member.lower().endswith((".xhtml", ".html", ".htm", ".xml")):
                items.append(
                    {
                        "level": level,
                        "title": label,
                        "member": member,
                        "fragment": frag,
                    }
                )
            if len(items) < MAX_OUTLINE:
                walk(child, level + 1)

    for el in root.iter():
        if _local(el.tag) == "docTitle" and not title:
            title = _strip_html_text("".join(el.itertext()))
        if _local(el.tag) == "navMap":
            walk(el, 1)
            break
    return title, items


def epub_book(file_path: str) -> dict:
    """Sommario e primo capitolo. Non legge il testo di tutto il libro."""
    res = {
        "ok": False,
        "message": "File non trovato.",
        "title": "",
        "start": "",
        "toc": [],
    }
    try:
        if not file_path or not os.path.isfile(file_path):
            return res
        try:
            size = os.path.getsize(file_path)
        except OSError:
            size = 0
        if size > MAX_EPUB_BYTES:
            res["message"] = "EPUB troppo grande per l'analisi struttura."
            return res
        with zipfile.ZipFile(file_path, "r") as zf:
            opf = _find_opf_path(zf)
            if not opf:
                res["message"] = "EPUB senza OPF leggibile."
                return res
            nav_path, ncx_path = _opf_nav_ncx_paths(zf, opf)
            title = ""
            toc = _toc_from_nav(zf, nav_path) if nav_path else []
            if not toc and ncx_path:
                title, toc = _toc_from_ncx(zf, ncx_path)
            elif ncx_path and not title:
                title, _ignored = _toc_from_ncx(zf, ncx_path)
            hrefs = _opf_spine_hrefs(zf, opf)
            start = ""
            for href in hrefs:
                if href.lower().endswith((".xhtml", ".html", ".htm", ".xml")):
                    start = href
                    break
            if not start and toc:
                start = toc[0].get("member") or ""
            if not start:
                res["message"] = MSG_EPUB_NO_CHAPTER
                return res
            if not title:
                title = os.path.splitext(os.path.basename(file_path))[0]
            res.update(
                {
                    "ok": True,
                    "message": f"EPUB: {len(toc)} voci di sommario.",
                    "title": title,
                    "start": start,
                    "toc": toc,
                }
            )
            return res
    except Exception as e:
        logging.debug(f"epub_book: {e}")
        res["message"] = f"Errore lettura EPUB: {e}"
        return res


def read_epub_chapter(file_path: str, member: str) -> tuple[str, str]:
    """HTML di un capitolo. (testo, errore)."""
    member = (member or "").replace("\\", "/").split("#", 1)[0]
    if not file_path or not os.path.isfile(file_path):
        return "", "File non trovato."
    if not member:
        return "", MSG_EPUB_CHAPTER_MISS
    try:
        size = os.path.getsize(file_path)
    except OSError:
        size = 0
    if size > MAX_EPUB_BYTES:
        return "", "EPUB troppo grande per l'analisi struttura."
    try:
        with zipfile.ZipFile(file_path, "r") as zf:
            raw = _read_zip_member(zf, member)
    except Exception as e:
        logging.debug(f"read_epub_chapter: {e}")
        return "", MSG_EPUB_CHAPTER_MISS
    if not raw:
        return "", MSG_EPUB_CHAPTER_MISS
    if len(raw) > MAX_EPUB_CHAPTER_XML_BYTES:
        raw = raw[:MAX_EPUB_CHAPTER_XML_BYTES]
    if raw.startswith(b"\xef\xbb\xbf"):
        text = raw.decode("utf-8-sig", errors="ignore")
    else:
        text = raw.decode("utf-8", errors="ignore")
    if not text.strip():
        return "", "La pagina è vuota."
    return text, ""


# Molti PDF (anche 1.4 linearizzati) usano solo \r come fine riga: (?m)^ non basta.
_PDF_OBJ_RE = re.compile(br"(?:[\r\n]|^)(\d+)\s+(\d+)\s+obj\b")
_PDF_STRING_AFTER = br"\s*(\((?:\\.|[^\\)])*\)|<([0-9A-Fa-f\s]+)>)"
_PDF_URI_RE = re.compile(br"/URI" + _PDF_STRING_AFTER, re.I)
_PDF_TITLE_RE = re.compile(br"/Title" + _PDF_STRING_AFTER, re.I)
_PDF_INDEX_DOTS_RE = re.compile(
    r"([^\d\n\r]{2,60}?)\s*\.{2,}\s*(\d{1,4})\b"
)
_PDF_PAGE_DEST_RE = re.compile(r"^p(\d+)$", re.I)


def _pdf_inflate(data: bytes, max_out: int = MAX_PDF_OBJ_INFLATE) -> bytes:
    if not data:
        return b""
    for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
        try:
            dec = zlib.decompressobj(wbits)
            out = dec.decompress(data, max_out)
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
    return data


def _pdf_unescape_literal(raw: bytes) -> bytes:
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
                out.append(0x0C)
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


def _pdf_text_bytes_to_str(data: bytes) -> str:
    """Testo PDF: UTF-16 solo con BOM, oppure con i null tipici del UTF-16.

    Senza BOM la stringa è PDFDocEncoding / Latin-1. Un hex pari come
    <53706574742e6c65> è «Spett.le», non quattro caratteri cinesi.
    """
    if not data:
        return ""
    if data.startswith(b"\xfe\xff"):
        return data[2:].decode("utf-16-be", errors="ignore")
    if data.startswith(b"\xff\xfe"):
        return data[2:].decode("utf-16-le", errors="ignore")
    if len(data) >= 4 and len(data) % 2 == 0:
        evens = data[0::2]
        odds = data[1::2]
        if evens.count(0) >= max(2, int(len(evens) * 0.6)):
            return data.decode("utf-16-be", errors="ignore")
        if odds.count(0) >= max(2, int(len(odds) * 0.6)):
            return data.decode("utf-16-le", errors="ignore")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin1", errors="ignore")


def _pdf_decode_string_token(token: bytes) -> str:
    """Decodifica stringa PDF letterale `(...)` o hex `<...>`. """
    token = (token or b"").strip()
    if not token:
        return ""
    if token.startswith(b"(") and token.endswith(b")"):
        return _pdf_text_bytes_to_str(_pdf_unescape_literal(token[1:-1]))
    if token.startswith(b"<") and token.endswith(b">"):
        hx = re.sub(br"[^0-9A-Fa-f]", b"", token[1:-1])
        if len(hx) % 2:
            hx = hx[:-1]
        if not hx:
            return ""
        try:
            data = bytes.fromhex(hx.decode("ascii"))
        except Exception:
            return ""
        return _pdf_text_bytes_to_str(data)
    return ""


def _pdf_read_string_after(blob: bytes, key: bytes) -> str:
    """Legge /Key (string) o /Key <hex> subito dopo la chiave."""
    m = re.search(
        re.escape(key) + br"\s*(\((?:\\.|[^\\)])*\)|<([0-9A-Fa-f\s]+)>)",
        blob,
        re.I,
    )
    if not m:
        return ""
    return _pdf_decode_string_token(m.group(1)).strip()


def _pdf_ref_after(blob: bytes, key: bytes) -> int | None:
    m = re.search(re.escape(key) + br"\s+(\d+)\s+\d+\s+R\b", blob)
    if not m:
        return None
    try:
        return int(m.group(1))
    except ValueError:
        return None


def _pdf_build_obj_index(raw: bytes) -> dict[int, tuple[int, int]]:
    """obj_num -> (start_after_obj_header, end_before_endobj)."""
    index: dict[int, tuple[int, int]] = {}
    for m in _PDF_OBJ_RE.finditer(raw):
        try:
            num = int(m.group(1))
        except ValueError:
            continue
        start = m.end()
        end = raw.find(b"endobj", start)
        if end < 0:
            continue
        index[num] = (start, end)
    return index


def _pdf_stream_bytes(body: bytes) -> bytes:
    """Estrae e decomprime lo stream di un oggetto (se FlateDecode)."""
    if not body:
        return b""
    head = body[:1200]
    if b"stream" not in head:
        return b""
    m_at = body.find(b"stream")
    after = m_at + 6
    if after + 1 < len(body) and body[after : after + 2] == b"\r\n":
        s0 = after + 2
    elif after < len(body) and body[after : after + 1] in (b"\n", b"\r"):
        s0 = after + 1
    else:
        return b""
    s1 = body.find(b"endstream", s0)
    if s1 < 0:
        return b""
    stream = body[s0:s1]
    if stream.endswith(b"\r\n"):
        stream = stream[:-2]
    elif stream.endswith(b"\n") or stream.endswith(b"\r"):
        stream = stream[:-1]
    if b"/FlateDecode" in head or b"/Fl" in head:
        return _pdf_inflate(stream)
    return stream


def _pdf_expand_objstms(
    raw: bytes, index: dict[int, tuple[int, int]]
) -> dict[int, bytes]:
    """Espande /Type/ObjStm in un dizionario obj_num -> body (PDF 1.5+)."""
    extra: dict[int, bytes] = {}
    for num, (start, end) in index.items():
        body = raw[start:end]
        head = body[:400]
        if b"/ObjStm" not in head:
            continue
        if b"/Type/ObjStm" not in head and b"/Type /ObjStm" not in head:
            continue
        n_m = re.search(br"/N\s+(\d+)", head)
        f_m = re.search(br"/First\s+(\d+)", head)
        if not n_m or not f_m:
            continue
        try:
            n_count = int(n_m.group(1))
            first = int(f_m.group(1))
        except ValueError:
            continue
        data = _pdf_stream_bytes(body)
        if not data or n_count <= 0 or first <= 0 or first > len(data):
            continue
        header = data[:first]
        pairs = re.findall(br"(\d+)\s+(\d+)", header)
        n_count = min(n_count, len(pairs))
        for i in range(n_count):
            try:
                onum = int(pairs[i][0])
                off = int(pairs[i][1])
            except ValueError:
                continue
            ostart = first + off
            if ostart > len(data):
                continue
            oend = first + int(pairs[i + 1][1]) if i + 1 < n_count else len(data)
            if oend < ostart:
                oend = len(data)
            extra[onum] = data[ostart:oend]
    return extra


def pdf_object_stream_bodies(raw: bytes) -> dict[int, bytes]:
    """Oggetti tenuti in uno stream /ObjStm compresso (PDF 1.5+).

    I PDF firmati da DocuSign mettono qui il collegamento /ToUnicode e /Font.
    Le tabelle delle lettere restano stream normali, fuori da questo dizionario.
    """
    if not raw or b"ObjStm" not in raw:
        return {}
    index = _pdf_build_obj_index(raw)
    if not index:
        return {}
    return _pdf_expand_objstms(raw, index)


def _pdf_get(
    raw: bytes,
    index: dict[int, tuple[int, int]],
    extra: dict[int, bytes],
    num: int,
) -> bytes:
    if num in extra:
        return extra[num]
    span = index.get(num)
    if not span:
        return b""
    return raw[span[0] : span[1]]


def _pdf_file_page_from_dest_blob(
    blob: bytes, obj_to_idx: dict[int, int]
) -> int:
    """Da `[pageObj 0 R /XYZ …]` o `<< /D […] >>` → pagina file 1-based."""
    if not blob or not obj_to_idx:
        return 0
    m = re.search(br"\[\s*(\d+)\s+\d+\s+R\b", blob)
    if not m:
        return 0
    try:
        return int(obj_to_idx.get(int(m.group(1)), 0) or 0)
    except ValueError:
        return 0


def _pdf_resolve_outline_dest(
    raw: bytes,
    index: dict[int, tuple[int, int]],
    extra: dict[int, bytes],
    body: bytes,
    dest_to_page: dict[str, int],
    obj_to_idx: dict[int, int],
) -> tuple[str, int]:
    """(/Dest nome|array|ref oppure /A GoTo) → (anchor, page file)."""
    anchor = ""
    page = 0

    # /Dest (NomeDest)
    dname = _pdf_read_string_after(body, b"/Dest")
    if dname:
        anchor = dname
        page = int(dest_to_page.get(dname.lower()) or 0)

    # /Dest [pageObj 0 R /XYZ …]
    if not page:
        m = re.search(br"/Dest\s*\[(.*?)\]", body, re.S)
        if m:
            page = _pdf_file_page_from_dest_blob(
                b"[" + m.group(1) + b"]", obj_to_idx
            )

    # /Dest N 0 R → oggetto destinazione
    if not page:
        dref = _pdf_ref_after(body, b"/Dest")
        if dref:
            db = _pdf_get(raw, index, extra, dref)
            if not anchor:
                anchor = _pdf_read_string_after(db, b"/D") or ""
                if anchor:
                    page = int(dest_to_page.get(anchor.lower()) or 0)
            if not page:
                page = _pdf_file_page_from_dest_blob(db, obj_to_idx)

    # /A << /S /GoTo /D (…) >> oppure ref ad azione
    if not page:
        act_ref = _pdf_ref_after(body, b"/A")
        act = _pdf_get(raw, index, extra, act_ref) if act_ref else b""
        if b"/GoTo" in body or b"/GoTo" in act or b"/D" in body:
            blob = act if act else body
            d2 = _pdf_read_string_after(blob, b"/D")
            if d2:
                anchor = anchor or d2
                page = int(dest_to_page.get(d2.lower()) or 0)
            if not page:
                page = _pdf_file_page_from_dest_blob(blob, obj_to_idx)

    return anchor, page


def _pdf_walk_outlines(
    raw: bytes,
    index: dict[int, tuple[int, int]],
    extra: dict[int, bytes],
    first_num: int,
    level: int,
    outline: list,
    seen: set,
    dest_to_page: dict[str, int] | None = None,
    obj_to_idx: dict[int, int] | None = None,
) -> None:
    dest_to_page = dest_to_page or {}
    obj_to_idx = obj_to_idx or {}
    num = first_num
    steps = 0
    while (
        num
        and num not in seen
        and len(outline) < MAX_OUTLINE
        and steps < MAX_PDF_OUTLINE_WALK
    ):
        steps += 1
        seen.add(num)
        body = _pdf_get(raw, index, extra, num)
        if not body:
            break
        title = _pdf_read_string_after(body, b"/Title")
        if title:
            anchor, page = _pdf_resolve_outline_dest(
                raw, index, extra, body, dest_to_page, obj_to_idx
            )
            item = {
                "level": max(1, min(level, 9)),
                "title": title,
                "anchor": anchor or "",
            }
            if page:
                item["page"] = page
            outline.append(item)
        child = _pdf_ref_after(body, b"/First")
        if child:
            _pdf_walk_outlines(
                raw,
                index,
                extra,
                child,
                level + 1,
                outline,
                seen,
                dest_to_page=dest_to_page,
                obj_to_idx=obj_to_idx,
            )
        nxt = _pdf_ref_after(body, b"/Next")
        num = nxt or 0


def _pdf_page_tree_order(
    raw: bytes,
    index: dict[int, tuple[int, int]],
    extra: dict[int, bytes],
) -> list[int]:
    """Elenco obj_num delle pagine in ordine (1ª = indice 0)."""
    root = None
    for num, body in list(extra.items()) + [
        (n, raw[s:e]) for n, (s, e) in index.items()
    ]:
        if b"/Catalog" in body[:400] and b"/Type" in body[:400]:
            root = _pdf_ref_after(body, b"/Pages")
            if root:
                break
    if not root:
        m = re.search(br"/Pages\s+(\d+)\s+\d+\s+R\b", raw)
        if m:
            try:
                root = int(m.group(1))
            except ValueError:
                root = None
    if not root:
        return []
    pages: list[int] = []
    stack = [root]
    seen: set[int] = set()
    while stack and len(pages) < 20000:
        num = stack.pop()
        if num in seen:
            continue
        seen.add(num)
        body = _pdf_get(raw, index, extra, num)
        if not body:
            continue
        is_pages = b"/Kids" in body and (
            b"/Type/Pages" in body
            or b"/Type /Pages" in body
            or (b"/Count" in body and b"/Type/Page" not in body[:120])
        )
        if is_pages:
            kids = re.search(br"/Kids\s*\[(.*?)\]", body, re.S)
            if not kids:
                continue
            refs = [int(x) for x in re.findall(br"(\d+)\s+\d+\s+R", kids.group(1))]
            # Kids in ordine: append reverse for stack LIFO → pop preserves order
            for ref in reversed(refs):
                stack.append(ref)
            continue
        if b"/Type/Page" in body or b"/Type /Page" in body:
            pages.append(num)
    return pages


def _pdf_dest_name_to_file_page(
    raw: bytes,
    index: dict[int, tuple[int, int]],
    extra: dict[int, bytes],
    page_objs: list[int],
) -> dict[str, int]:
    """Nome destinazione (p339, G3.763940, …) → pagina file 1-based."""
    if not page_objs:
        return {}
    obj_to_idx = {obj: i + 1 for i, obj in enumerate(page_objs)}
    out: dict[str, int] = {}

    def remember(name: str, page: int) -> None:
        name = (name or "").strip()
        if not name or not page:
            return
        out[name.lower()] = page

    for _num, body in list(extra.items()) + [
        (n, raw[s:e]) for n, (s, e) in index.items()
    ]:
        if b"/Names" not in body:
            continue
        # (nome) [pageObj 0 R /XYZ …]
        for m in re.finditer(
            br"\(((?:\\.|[^\\)])+)\)\s*\[\s*(\d+)\s+\d+\s+R\b", body
        ):
            try:
                name = _pdf_decode_string_token(b"(" + m.group(1) + b")")
                page = obj_to_idx.get(int(m.group(2)), 0)
            except Exception:
                continue
            remember(name, page)
        # (nome) destObj 0 R  →  << /D [pageObj 0 R /XYZ …] >>
        for m in re.finditer(
            br"\(((?:\\.|[^\\)])+)\)\s*(\d+)\s+\d+\s+R\b", body
        ):
            try:
                name = _pdf_decode_string_token(b"(" + m.group(1) + b")")
                dest_obj = int(m.group(2))
            except Exception:
                continue
            if name.lower() in out:
                continue
            db = _pdf_get(raw, index, extra, dest_obj)
            page = _pdf_file_page_from_dest_blob(db, obj_to_idx)
            if not page:
                # destObj è direttamente una pagina
                page = obj_to_idx.get(dest_obj, 0)
            remember(name, page)
    return out


def _pdf_collect_annots_and_dests(
    raw: bytes,
    index: dict[int, tuple[int, int]],
    extra: dict[int, bytes],
) -> tuple[list, list[int], list, dict[str, int]]:
    """URI + GoTo interni, pagine stampate, outline grezzo, mappa dest→pagina file."""
    page_objs = _pdf_page_tree_order(raw, index, extra)
    dest_to_page = _pdf_dest_name_to_file_page(raw, index, extra, page_objs)

    uri_links: list = []
    internal_links: list = []
    seen_href: set[str] = set()
    printed_pages: set[int] = set()

    def add_uri(href: str) -> None:
        href = (href or "").strip()
        if not href:
            return
        key = "uri:" + href.lower()
        if key in seen_href:
            return
        seen_href.add(key)
        uri_links.append(
            {
                "text": f"Sito web (esterno): {href}",
                "href": href,
            }
        )

    def add_internal(dest_name: str) -> None:
        name = (dest_name or "").strip()
        if not name:
            return
        m = _PDF_PAGE_DEST_RE.match(name)
        printed = None
        if m:
            try:
                printed = int(m.group(1))
                printed_pages.add(printed)
            except ValueError:
                printed = None
        file_page = dest_to_page.get(name.lower())
        if not file_page and printed is not None:
            # fallback grezzo: etichetta ≈ pagina file (spesso off-by-N)
            file_page = printed
        if not file_page:
            return
        key = f"rtad-pdf-page:{file_page}"
        if key in seen_href:
            return
        seen_href.add(key)
        label = (
            f"Sezione p. {printed} (pagina file {file_page})"
            if printed is not None
            else f"Pagina file {file_page}"
        )
        internal_links.append(
            {
                "text": label,
                "href": key,
                "page": file_page,
                "anchor": name.lower(),
            }
        )

    # Named dests in /Names
    for _num, body in list(extra.items()) + [
        (n, raw[s:e]) for n, (s, e) in index.items()
    ]:
        if b"/Names" not in body or b"(p" not in body:
            continue
        for m in re.finditer(br"\((p\d+)\)\s*\[", body):
            try:
                add_internal(m.group(1).decode("ascii", errors="ignore"))
            except Exception:
                continue

    # Link annots → /A
    for _num, body in list(extra.items()) + [
        (n, raw[s:e]) for n, (s, e) in index.items()
    ]:
        if b"/Subtype/Link" not in body and b"/Subtype /Link" not in body:
            continue
        act_ref = _pdf_ref_after(body, b"/A")
        act = _pdf_get(raw, index, extra, act_ref) if act_ref else body
        href = _pdf_read_string_after(act, b"/URI")
        if href:
            add_uri(href)
            continue
        dname = _pdf_read_string_after(act, b"/D")
        if not dname and b"/D(" in act:
            m = re.search(br"/D\s*(\([^)]+\))", act)
            if m:
                dname = _pdf_decode_string_token(m.group(1)).strip()
        if dname:
            add_internal(dname)

    # Interni prima (sezioni PDF), URI esterni dopo — evita Tab sul solo samsung.com
    links = (internal_links + uri_links)[:MAX_LINKS]

    dest_outline: list = []
    for p in sorted(printed_pages):
        anchor = f"p{p}"
        file_page = dest_to_page.get(anchor)
        dest_outline.append(
            {
                "level": 1,
                "title": f"Pagina {p}",
                "anchor": anchor,
                "page": file_page,
            }
        )
        if len(dest_outline) >= MAX_OUTLINE:
            break

    return links, sorted(printed_pages), dest_outline[:MAX_OUTLINE], dest_to_page


def _pdf_outline_from_index_text(plain: str, prefer_pages: list[int] | None = None) -> list:
    """Ricostruisce voci tipo «English ...... 3» dall'indice testuale."""
    text = plain or ""
    if len(text) > 120_000:
        # L'indice lingue/capitoli sta di solito all'inizio
        text = text[:120_000]
    hits = _PDF_INDEX_DOTS_RE.findall(text)
    if not hits:
        return []
    prefer = set(prefer_pages or [])
    outline = []
    seen_pages: set[int] = set()
    for label, page_s in hits:
        try:
            page = int(page_s)
        except ValueError:
            continue
        if page in seen_pages:
            continue
        if prefer and page not in prefer:
            continue
        title = re.sub(r"\s+", " ", (label or "").strip(" .\t"))
        if not title or len(title) < 2:
            continue
        # Scarta residui numerici / troppo corti inutili
        if title.replace(".", "").strip().isdigit():
            continue
        seen_pages.add(page)
        outline.append(
            {
                "level": 1,
                "title": f"{title} (p. {page})",
                "anchor": f"p{page}",
            }
        )
        if len(outline) >= MAX_OUTLINE:
            break
    # Se il filtro prefer_pages ha vuotato tutto, riprova senza filtro
    if prefer and len(outline) < 3:
        return _pdf_outline_from_index_text(plain, prefer_pages=None)
    return outline


def _pdf_find_title_in_body(body: str, title: str, start: int = 0):
    """Trova titolo nel corpo; anche senza spazi (Tj attaccati: Batteriainterna).

    Ritorna (pos, matched_len) oppure None.
    """
    title = (title or "").strip()
    if not title or not body:
        return None
    p = body.find(title, start)
    if p >= 0:
        return p, len(title)
    compact = re.sub(r"\s+", "", title)
    if compact and compact != title:
        p = body.find(compact, start)
        if p >= 0:
            return p, len(compact)
    return None


def _pdf_deglue_with_phrases(text: str, phrases) -> str:
    """Sostituisce «Batteriainterna» con «Batteria interna» usando frasi note (TOC).

    Utile quando il gap TJ non c'è e il titolo nel sommario ha già gli spazi.
    """
    if not text or not phrases:
        return text
    items = []
    for ph in phrases:
        ph = (ph or "").strip()
        if not ph or " " not in ph or len(ph) < 4:
            continue
        # Solo etichetta, senza « (p. 12)»
        ph = re.sub(r"\s*\(p\.\s*\d+\)\s*$", "", ph, flags=re.I).strip()
        if not ph or " " not in ph:
            continue
        compact = re.sub(r"\s+", "", ph)
        if len(compact) < 4 or compact == ph:
            continue
        items.append((len(compact), compact, ph))
    if not items:
        return text
    items.sort(key=lambda x: x[0], reverse=True)
    for _, compact, spaced in items:
        out = []
        i = 0
        while True:
            p = text.find(compact, i)
            if p < 0:
                out.append(text[i:])
                break
            before_ok = p == 0 or not text[p - 1].isalpha()
            after = p + len(compact)
            after_ok = after >= len(text) or not text[after].isalpha()
            out.append(text[i:p])
            out.append(spaced if (before_ok and after_ok) else compact)
            i = after
        text = "".join(out)
    return text


def _pdf_annotate_body_with_outline_headings(body: str, outline: list) -> str:
    """Inserisce «\\n[Hn] Titolo» sulle occorrenze nel corpo (non sull'indice a puntini).

    Così Invio sul sommario atterra sul titolo, non sulla coda della riga precedente.
    Gestisce anche testo PDF senza spazi tra parole (font CID).
    """
    if not body or not outline:
        return body
    # (pos, level, title_display, matched_len)
    hits: list[tuple[int, int, str, int]] = []
    seen_pos: set[int] = set()
    for item in outline:
        title = (item.get("title") or "").strip()
        if len(title) < 3:
            continue
        level = max(1, min(int(item.get("level") or 1), 9))
        start = 0
        while True:
            found = _pdf_find_title_in_body(body, title, start)
            if not found:
                break
            p, mlen = found
            after = body[p + mlen : p + mlen + 48]
            if re.match(r"\s*\.{2,}\s*\d*", after):
                start = p + max(1, mlen)
                continue
            before = body[max(0, p - 16) : p]
            if re.search(r"\[H\d+\]\s*$", before):
                start = p + max(1, mlen)
                continue
            if p not in seen_pos:
                hits.append((p, level, title, mlen))
                seen_pos.add(p)
            break
    if not hits:
        return body
    hits.sort(key=lambda x: x[0])
    parts: list[str] = []
    last = 0
    for pos, level, title, mlen in hits:
        if pos < last:
            continue
        parts.append(body[last:pos])
        # Paragrafo proprio sul titolo: NVDA/copia non ripartono dalla coda precedente
        prev = parts[-1] if parts else ""
        if prev and not prev.endswith("\n\n"):
            if prev.endswith("\n"):
                parts.append("\n")
            else:
                parts.append("\n\n")
        parts.append(f"[H{level}] {title}\n")
        last = pos + mlen
    parts.append(body[last:])
    return "".join(parts)


def enrich_pdf_structure_with_text(struct: dict, plain: str) -> dict:
    """Dopo l'estrazione testo: completa il sommario da indice «Nome… pagina»."""
    if not struct or (struct.get("format") or "") != "pdf":
        return struct
    plain = (plain or "").strip()
    if not plain:
        return struct
    struct = dict(struct)
    outline = list(struct.get("outline") or [])
    # Prima: spazi dai titoli TOC (Batteriainterna → Batteria interna)
    plain = _pdf_deglue_with_phrases(
        plain, [it.get("title") for it in outline if isinstance(it, dict)]
    )
    plain = _pdf_annotate_body_with_outline_headings(plain, outline)
    struct["body"] = plain
    struct["plain"] = plain
    pages = list(struct.get("_pdf_pages") or [])
    dest_to_page = dict(struct.get("_pdf_dest_to_page") or {})
    # Se c'è solo outline grezzo «Pagina N», preferisci etichette dall'indice
    only_page_labels = outline and all(
        str(it.get("title") or "").startswith("Pagina ") for it in outline
    )
    if (not outline or only_page_labels) and plain:
        synthesized = _pdf_outline_from_index_text(plain, prefer_pages=pages or None)
        if synthesized:
            by_page = {}
            for it in synthesized:
                m = _PDF_PAGE_DEST_RE.match(str(it.get("anchor") or ""))
                if m:
                    by_page[int(m.group(1))] = it
            if pages:
                merged = []
                for p in pages:
                    if p in by_page:
                        item = dict(by_page[p])
                    else:
                        item = {
                            "level": 1,
                            "title": f"Pagina {p}",
                            "anchor": f"p{p}",
                        }
                    anchor = str(item.get("anchor") or f"p{p}").lower()
                    item["page"] = dest_to_page.get(anchor) or item.get("page")
                    merged.append(item)
                outline = merged
            else:
                outline = synthesized
    # Assicura page file su ogni voce outline
    for item in outline:
        anchor = str(item.get("anchor") or "").lower()
        if not item.get("page") and anchor in dest_to_page:
            item["page"] = dest_to_page[anchor]
    struct["outline"] = outline[:MAX_OUTLINE]

    # Solo link web in elenco «Link»: le sezioni stanno nel sommario (Invio = apri pagina).
    # Evita di dover ritrovare due volte la stessa voce (sommario + lista link).
    uri_links = [
        ln
        for ln in (struct.get("links") or [])
        if str(ln.get("href") or "").lower().startswith(("http://", "https://"))
    ]
    struct["links"] = uri_links[:MAX_LINKS]
    links = struct["links"]
    has_struct = bool(outline or links)
    struct["has_structure"] = has_struct
    struct["ok"] = True
    if has_struct:
        n_ext = len(uri_links)
        struct["message"] = (
            f"PDF: {len(outline)} voci di sommario"
            + (f", {n_ext} link web." if n_ext else ".")
            + " Invio o doppio clic sul sommario va al testo della sezione, qui in RTAD."
            " La figura della pagina si apre con Invio sul pulsante Figura di questa pagina, o un clic."
            " I link «Sito web» sono esterni."
        )
    elif not (struct.get("message") or "").strip():
        struct["message"] = (
            "PDF senza sommario/TOC né link rilevati. Mostro il testo piano."
        )
    struct.pop("_pdf_pages", None)
    struct.pop("_pdf_dest_to_page", None)
    return struct


def extract_structure_from_pdf(file_path: str) -> dict:
    """Sommario PDF (/Outlines o destinazioni) + link URI; body lasciato al chiamante."""
    res = _empty_result("pdf")
    try:
        size = os.path.getsize(file_path)
        if size > MAX_PDF_BYTES:
            res["message"] = (
                f"PDF troppo grande per l'analisi struttura (>{MAX_PDF_BYTES // (1024 * 1024)} MB). "
                "Il testo piano può restare disponibile da «Leggi testo»."
            )
            return res
        with open(file_path, "rb") as f:
            raw = f.read(MAX_PDF_BYTES)
    except Exception as e:
        res["message"] = f"Errore lettura PDF: {e}"
        return res
    if not raw.startswith(b"%PDF"):
        res["message"] = "File non riconosciuto come PDF."
        return res

    index = _pdf_build_obj_index(raw)
    extra = _pdf_expand_objstms(raw, index)
    outline: list = []

    # Pagine + mappa destinazioni PRIMA del walk outlines (serve per /Dest)
    page_objs = _pdf_page_tree_order(raw, index, extra)
    obj_to_idx = {obj: i + 1 for i, obj in enumerate(page_objs)}
    dest_to_page = _pdf_dest_name_to_file_page(raw, index, extra, page_objs)

    # Catalog → /Outlines (anche in ObjStm)
    outlines_ref = None
    for num, body in list(extra.items()) + [
        (n, raw[s:e]) for n, (s, e) in index.items()
    ]:
        if b"/Catalog" in body[:300] and b"/Type" in body[:300]:
            outlines_ref = _pdf_ref_after(body, b"/Outlines")
            if outlines_ref:
                break
    if outlines_ref is None:
        m = re.search(br"/Outlines\s+(\d+)\s+\d+\s+R\b", raw)
        if m:
            try:
                outlines_ref = int(m.group(1))
            except ValueError:
                outlines_ref = None

    if outlines_ref:
        root_body = _pdf_get(raw, index, extra, outlines_ref)
        first = _pdf_ref_after(root_body, b"/First") if root_body else None
        if first:
            _pdf_walk_outlines(
                raw,
                index,
                extra,
                first,
                1,
                outline,
                set(),
                dest_to_page=dest_to_page,
                obj_to_idx=obj_to_idx,
            )

    # Fallback Title in oggetti outline compressi
    if not outline:
        seen_t: set[str] = set()
        for _num, body in extra.items():
            for m in _PDF_TITLE_RE.finditer(body):
                title = _pdf_decode_string_token(m.group(1)).strip()
                if not title or len(title) > 300:
                    continue
                low = title.lower()
                if low in seen_t:
                    continue
                start = max(0, m.start() - 80)
                ctx = body[start : m.end() + 80]
                if (
                    b"/Parent" not in ctx
                    and b"/First" not in ctx
                    and b"/Next" not in ctx
                ):
                    continue
                seen_t.add(low)
                outline.append({"level": 1, "title": title, "anchor": ""})
                if len(outline) >= MAX_OUTLINE:
                    break
            if len(outline) >= MAX_OUTLINE:
                break

    links, pages, dest_outline, dest_to_page2 = _pdf_collect_annots_and_dests(
        raw, index, extra
    )
    # Unisci mappe (collect può aggiungere pN; walk già usa dest_to_page)
    if dest_to_page2:
        dest_to_page.update(dest_to_page2)
    if not outline and dest_outline:
        outline = dest_outline
    for item in outline:
        anchor = str(item.get("anchor") or "").lower()
        if not item.get("page") and anchor in dest_to_page:
            item["page"] = dest_to_page[anchor]
    # In UI i salti pagina stanno nel sommario; in «Link» solo http(s)
    uri_only = [
        ln
        for ln in links
        if str(ln.get("href") or "").lower().startswith(("http://", "https://"))
    ]

    has_struct = bool(outline or uri_only)
    res.update(
        {
            "ok": True,
            "title": os.path.basename(file_path),
            "outline": outline[:MAX_OUTLINE],
            "links": uri_only[:MAX_LINKS],
            "body": "",
            "plain": "",
            "has_structure": has_struct,
            "_pdf_pages": pages,
            "_pdf_dest_to_page": dest_to_page,
            "message": (
                f"PDF: {len(outline)} voci di sommario"
                + (f", {len(uri_only)} link web." if uri_only else ".")
                + " Invio o doppio clic sul sommario va al testo della sezione, qui in RTAD."
                " La figura della pagina si apre con Invio sul pulsante Figura di questa pagina, o un clic."
                " I link «Sito web» sono esterni."
                if has_struct
                else (
                    "PDF senza sommario. Mostro il testo piano. "
                    "La figura della pagina si apre con Invio sul pulsante Figura di questa pagina, o un clic."
                )
            ),
        }
    )
    return res


def _windows_msedge_exe() -> str:
    for p in (
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%LocalAppData%\Microsoft\Edge\Application\msedge.exe"),
    ):
        if p and os.path.isfile(p):
            return p
    return ""


def _windows_acrobat_exe() -> str:
    for p in (
        os.path.expandvars(r"%ProgramFiles%\Adobe\Acrobat DC\Acrobat\Acrobat.exe"),
        os.path.expandvars(
            r"%ProgramFiles%\Adobe\Acrobat Reader DC\Reader\Acrobat.exe"
        ),
        os.path.expandvars(
            r"%ProgramFiles(x86)%\Adobe\Acrobat Reader DC\Reader\Acrobat.exe"
        ),
        os.path.expandvars(
            r"%ProgramFiles%\Adobe\Acrobat Reader DC\Reader\AcroRd32.exe"
        ),
        os.path.expandvars(
            r"%ProgramFiles(x86)%\Adobe\Acrobat Reader DC\Reader\AcroRd32.exe"
        ),
        os.path.expandvars(
            r"%ProgramFiles(x86)%\Adobe\Acrobat Reader\Reader\AcroRd32.exe"
        ),
    ):
        if p and os.path.isfile(p):
            return p
    # App Paths / predefinita se è Acrobat
    try:
        import winreg

        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for name in ("Acrobat.exe", "AcroRd32.exe"):
                try:
                    with winreg.OpenKey(
                        root,
                        rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{name}",
                    ) as k:
                        val, _ = winreg.QueryValueEx(k, None)
                        if val and os.path.isfile(str(val)):
                            return str(val)
                except OSError:
                    pass
    except Exception:
        pass
    return ""


def _windows_exe_from_command(cmd: str) -> str:
    """Estrae il .exe da una command line di registro («"C:\\App\\x.exe" "%1"»)."""
    cmd = (cmd or "").strip()
    if not cmd:
        return ""
    if cmd.startswith('"'):
        end = cmd.find('"', 1)
        if end > 1:
            return cmd[1:end]
    return cmd.split(" ", 1)[0]


def _windows_assoc_query_pdf_exe() -> str:
    """App reale per .pdf via AssocQueryString (Windows 10/11)."""
    try:
        import ctypes
        from ctypes import wintypes

        # ASSOCSTR_EXECUTABLE = 2
        buf = ctypes.create_unicode_buffer(1024)
        pcch = wintypes.DWORD(1024)
        hr = ctypes.windll.shlwapi.AssocQueryStringW(
            0, 2, ".pdf", "open", buf, ctypes.byref(pcch)
        )
        if hr == 0 and buf.value and os.path.isfile(buf.value):
            return buf.value
    except Exception as e:
        logging.debug(f"_windows_assoc_query_pdf_exe: {e}")
    return ""


def _windows_pdf_progid() -> str:
    """ProgId dell'app predefinita .pdf (UserChoiceLatest / UserChoice / HKCR)."""
    try:
        import winreg

        base = r"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.pdf"
        # Win11: UserChoiceLatest\ProgId\ProgId
        for path in (
            base + r"\UserChoiceLatest\ProgId",
            base + r"\UserChoice",
        ):
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
                    try:
                        val, _ = winreg.QueryValueEx(k, "ProgId")
                        if val:
                            return str(val)
                    except OSError:
                        pass
                    try:
                        val, _ = winreg.QueryValueEx(k, None)
                        if val:
                            return str(val)
                    except OSError:
                        pass
            except OSError:
                continue
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r".pdf") as k:
            val, _ = winreg.QueryValueEx(k, None)
            return str(val or "")
    except Exception as e:
        logging.debug(f"_windows_pdf_progid: {e}")
        return ""


def _windows_default_pdf_exe() -> str:
    """Eseguibile dell'app predefinita per .pdf (quella che usa davvero Windows)."""
    if not sys.platform.startswith("win"):
        return ""
    # 1) API ufficiale (affidabile su Win11 anche se HKCR\.pdf è ancora Sonarpad)
    exe = _windows_assoc_query_pdf_exe()
    if exe:
        return exe
    try:
        import winreg

        progid = _windows_pdf_progid()
        if not progid:
            return ""
        with winreg.OpenKey(
            winreg.HKEY_CLASSES_ROOT, rf"{progid}\shell\open\command"
        ) as k:
            cmd, _ = winreg.QueryValueEx(k, None)
        exe = _windows_exe_from_command(str(cmd or ""))
        return exe if exe and os.path.isfile(exe) else ""
    except Exception as e:
        logging.debug(f"_windows_default_pdf_exe: {e}")
        return ""


def _windows_sumatra_exe() -> str:
    candidates = [
        os.path.expandvars(r"%LOCALAPPDATA%\SumatraPDF\SumatraPDF.exe"),
        os.path.expandvars(r"%ProgramFiles%\SumatraPDF\SumatraPDF.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\SumatraPDF\SumatraPDF.exe"),
    ]
    # App Paths
    try:
        import winreg

        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(
                    root,
                    r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\SumatraPDF.exe",
                ) as k:
                    val, _ = winreg.QueryValueEx(k, None)
                    if val:
                        candidates.insert(0, str(val))
            except OSError:
                pass
    except Exception:
        pass
    # App predefinita .pdf se è Sumatra
    default_exe = _windows_default_pdf_exe()
    if default_exe and "sumatra" in default_exe.lower():
        candidates.insert(0, default_exe)
    for p in candidates:
        if p and os.path.isfile(p):
            return p
    try:
        import shutil

        w = shutil.which("SumatraPDF") or shutil.which("SumatraPDF.exe")
        if w and os.path.isfile(w):
            return w
    except Exception:
        pass
    return ""


def _pdf_launch_ok(cmd: list) -> bool:
    try:
        subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=False,
        )
        return True
    except Exception as e:
        logging.debug(f"open_pdf_at_page cmd fallito {cmd[:2]}: {e}")
        return False


def _pdf_exe_kind(exe: str) -> str:
    """'acrobat' | 'sumatra' | '' in base al percorso dell'eseguibile."""
    low = (exe or "").replace("/", "\\").lower()
    if not low:
        return ""
    if "sumatra" in low:
        return "sumatra"
    base = os.path.basename(low)
    if base in ("acrobat.exe", "acrord32.exe", "acrobat_sl.exe"):
        return "acrobat"
    if "adobe\\acrobat" in low or "acrobat reader" in low:
        return "acrobat"
    return ""


def pdf_external_page_jump_reliable() -> bool:
    """True se l'app predefinita .pdf è Sumatra o Acrobat (salto pagina noto)."""
    if not sys.platform.startswith("win"):
        return False
    return bool(_pdf_exe_kind(_windows_default_pdf_exe()))


def open_pdf_at_page(
    file_path: str, page: int, named_dest: str = ""
) -> str:
    """Apre un PDF con l'app predefinita Windows; salto pagina solo se supportato.

    Ritorna: 'page' (salto riuscito), 'file' (aperto senza garanzia pagina), ''.

    Non forza Sumatra/Acrobat se non sono l'app predefinita: ognuno sceglie
    il lettore in Windows. Se la predefinita è Acrobat → /A page=;
    se Sumatra → -page; altrimenti os.startfile (senza pagina).
    """
    if not file_path or not os.path.isfile(file_path):
        return ""
    try:
        page_i = int(page)
    except (TypeError, ValueError):
        page_i = 0
    path = os.path.abspath(file_path)
    dest = (named_dest or "").strip().lstrip("#")
    if dest.lower().startswith("nameddest="):
        dest = dest.split("=", 1)[-1].strip()

    if sys.platform.startswith("win"):
        default_exe = _windows_default_pdf_exe()
        kind = _pdf_exe_kind(default_exe)

        if page_i > 0 and kind == "acrobat" and default_exe:
            open_params = f"page={page_i}"
            if dest:
                open_params = f"page={page_i}|nameddest={dest}"
            if _pdf_launch_ok([default_exe, "/A", open_params, path]):
                return "page"

        if page_i > 0 and kind == "sumatra" and default_exe:
            if _pdf_launch_ok([default_exe, "-page", str(page_i), path]):
                return "page"

        # Qualunque app predefinita (Edge, Acrobat, Sumatra, Foxit, …)
        try:
            os.startfile(path)  # type: ignore[attr-defined]
            return "file"
        except Exception as e:
            logging.debug(f"open_pdf_at_page startfile: {e}")
            return ""

    try:
        uri = pathlib.Path(path).as_uri()
        webbrowser.open(uri + (f"#page={page_i}" if page_i else ""))
        return "page" if page_i else "file"
    except Exception:
        return ""


def outline_file_page(item) -> int | None:
    """Pagina del file indicata da una voce di sommario. None se non c'è."""
    if not isinstance(item, dict):
        return None
    raw = item.get("page")
    try:
        if raw:
            number = int(raw)
            if number > 0:
                return number
    except (TypeError, ValueError):
        pass
    title = str(item.get("title") or "")
    match = re.search(r"\(\s*p\.\s*(\d+)\s*\)", title, re.I)
    if not match:
        match = re.match(r"^\s*Pagina\s+(\d+)\b", title, re.I)
    if not match:
        return None
    try:
        number = int(match.group(1))
    except ValueError:
        return None
    return number if number > 0 else None


def pdf_file_page_count(path: str) -> int:
    """Pagine del file. -1 se è protetto, 0 se non si conta."""
    try:
        from pypdf import PdfReader

        reader = PdfReader(path)
        if getattr(reader, "is_encrypted", False):
            try:
                reader.decrypt("")
            except Exception:
                return -1
        return len(reader.pages)
    except Exception as exc:
        logging.debug(f"pdf_file_page_count: {exc}")
        return 0


def _pdf_render_script() -> str:
    """Disegna una pagina PDF in PNG con Windows.Data.Pdf. Nessun programma esterno."""
    return r"""
param(
  [Parameter(Mandatory=$true)][string]$PdfPath,
  [Parameter(Mandatory=$true)][int]$Page,
  [Parameter(Mandatory=$true)][string]$DestPath,
  [int]$MaxWidth = 1600
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime | Out-Null
$null = [Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null = [Windows.Storage.StorageFolder,Windows.Storage,ContentType=WindowsRuntime]
$null = [Windows.Storage.CreationCollisionOption,Windows.Storage,ContentType=WindowsRuntime]
$null = [Windows.Storage.FileAccessMode,Windows.Storage,ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$null = [Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime]
$null = [Windows.Data.Pdf.PdfPageRenderOptions,Windows.Data.Pdf,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapEncoder,Windows.Graphics,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics,ContentType=WindowsRuntime]

function Await-Op {
  param($Async, [Type]$ResultType)
  $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1
  })[0]
  $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
  $task = $asTask.Invoke($null, @($Async))
  if (-not $task.Wait(120000)) { throw 'Timeout' }
  if ($task.IsFaulted) { throw $task.Exception.GetBaseException().Message }
  return $task.Result
}
function Await-Act {
  param($Async)
  $asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and -not $_.IsGenericMethod -and $_.GetParameters().Count -eq 1
  })[0]
  $task = $asTask.Invoke($null, @($Async))
  if (-not $task.Wait(120000)) { throw 'Timeout' }
  if ($task.IsFaulted) { throw $task.Exception.GetBaseException().Message }
}

$path = [System.IO.Path]::GetFullPath($PdfPath)
if (-not [System.IO.File]::Exists($path)) { Write-Error "File assente"; exit 2 }
$file = Await-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
$doc = Await-Op ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
$count = [int]$doc.PageCount
if ($Page -lt 1 -or $Page -gt $count) {
  Write-Output "PAGE $Page $count"
  exit 4
}
$pdfPage = $doc.GetPage([uint32]($Page - 1))
$opts = [Windows.Data.Pdf.PdfPageRenderOptions]::new()
$w = [double]$pdfPage.Size.Width
if ($w -lt 1) { $w = 800 }
$destW = [int][Math]::Round($w * 2.0)
if ($destW -gt $MaxWidth) { $destW = $MaxWidth }
if ($destW -lt 600) { $destW = 600 }
$opts.DestinationWidth = [uint32]$destW
$mem = [Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
Await-Act ($pdfPage.RenderToStreamAsync($mem, $opts))
$mem.Seek(0)
$decoder = Await-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($mem)) ([Windows.Graphics.Imaging.BitmapDecoder])
$soft = Await-Op ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$dest = [System.IO.Path]::GetFullPath($DestPath)
$folderPath = [System.IO.Path]::GetDirectoryName($dest)
$name = [System.IO.Path]::GetFileName($dest)
$folder = Await-Op ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync($folderPath)) ([Windows.Storage.StorageFolder])
$outFile = Await-Op ($folder.CreateFileAsync($name, [Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])
$outStream = Await-Op ($outFile.OpenAsync([Windows.Storage.FileAccessMode]::ReadWrite)) ([Windows.Storage.Streams.IRandomAccessStream])
$encoder = Await-Op ([Windows.Graphics.Imaging.BitmapEncoder]::CreateAsync([Windows.Graphics.Imaging.BitmapEncoder]::PngEncoderId, $outStream)) ([Windows.Graphics.Imaging.BitmapEncoder])
$encoder.SetSoftwareBitmap($soft)
Await-Act ($encoder.FlushAsync())
$outStream.Dispose()
Write-Output "OK $count"
"""


def render_pdf_page(pdf_path: str, page: int, dest_png: str) -> tuple:
    """(ok, errore). Disegna la pagina in un PNG, qui, senza un altro lettore."""
    if not pdf_path or not os.path.isfile(pdf_path):
        return False, "File non trovato."
    if os.name != "nt":
        return False, "La figura della pagina si disegna su Windows."
    try:
        page_i = int(page)
    except (TypeError, ValueError):
        return False, "La pagina non è un numero."
    if page_i < 1:
        return False, "La pagina non è un numero."
    fd, script = tempfile.mkstemp(suffix=".ps1", prefix="rtad_pdf_page_")
    os.close(fd)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    try:
        with open(script, "w", encoding="utf-8") as handle:
            handle.write(_pdf_render_script())
        proc = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-WindowStyle",
                "Hidden",
                "-File",
                script,
                "-PdfPath",
                os.path.abspath(pdf_path),
                "-Page",
                str(page_i),
                "-DestPath",
                os.path.abspath(dest_png),
            ],
            capture_output=True,
            timeout=120,
            check=False,
            creationflags=flags,
        )
    except subprocess.TimeoutExpired:
        return False, "Il disegno della pagina ha impiegato troppo tempo."
    except Exception as exc:
        logging.debug(f"render_pdf_page: {exc}")
        return False, "Questa pagina non si è disegnata. Il file di partenza resta com'è."
    finally:
        try:
            os.remove(script)
        except OSError:
            pass
    out = (proc.stdout or b"").decode("utf-8", errors="replace").strip()
    err = (proc.stderr or b"").decode("utf-8", errors="replace").strip()
    if out.upper().startswith("PAGE "):
        parts = out.split()
        have = parts[-1] if parts else "?"
        return False, f"La pagina {page_i} non c'è: questo file ne ha {have}."
    if proc.returncode != 0 or not os.path.isfile(dest_png) or os.path.getsize(dest_png) < 32:
        logging.debug(f"render_pdf_page rc={proc.returncode} out={out!r} err={err[:400]!r}")
        low = (err + " " + out).lower()
        if "password" in low or "encrypt" in low or "protected" in low:
            return False, "Questo PDF è protetto. Il file di partenza resta com'è."
        return False, "Questa pagina non si è disegnata. Il file di partenza resta com'è."
    return True, ""


_PAGE_ONLY_RE = re.compile(r"^\s*Pagina\s+\d+\s*$", re.I)
_PAGE_NUM_RE = re.compile(r"(?:pagina\s+|p\.\s*)?(\d+)", re.I)
_PAGE_RANGE_RE = re.compile(
    r"(?:pagina\s+|p\.\s*)?(\d+)\s*[-–]\s*(\d+)",
    re.I,
)
MSG_NO_PRINTER = "Impossibile stampare. Assicurati di avere una stampante configurata."
MSG_PRINT_NOT_STARTED = (
    "La stampante c'è, ma la stampa non è partita. Il file di partenza resta com'è."
)
MSG_PRINT_CANCELLED = "Stampa annullata. Il file di partenza resta com'è."
MSG_PRINT_WAIT = "Sto stampando il PDF. Attendere prego."
MSG_PRINT_CHOICE_WAIT = "Sto stampando la scelta. Attendere prego."
MSG_PRINT_SENT = (
    "Tutto il PDF è stato inviato alla stampante, com'è l'originale, "
    "con il giro che il file ha già. Il file di partenza resta com'è."
)


def pdf_real_sections(outline) -> list:
    """Voci di sommario che non sono solo «Pagina N»."""
    rows = []
    for item in outline or []:
        if not isinstance(item, dict):
            continue
        title = re.sub(r"\s+", " ", str(item.get("title") or "")).strip()
        if not title or _PAGE_ONLY_RE.match(title):
            continue
        rows.append({"title": title, "page": outline_file_page(item)})
    return rows


def _section_page_span(section, sections, page_count: int) -> list:
    start = int(section.get("page") or 0)
    if start < 1 or start > page_count:
        return []
    later = sorted(
        int(other["page"])
        for other in sections
        if other.get("page") and int(other["page"]) > start
    )
    end = (later[0] - 1) if later else page_count
    if end < start:
        end = start
    if end > page_count:
        end = page_count
    return list(range(start, end + 1))


def _join_titles(sections, limit: int = 12) -> str:
    names = [row["title"] for row in sections[:limit]]
    if len(sections) > limit:
        names.append(f"e altre {len(sections) - limit}")
    return "; ".join(names)


def resolve_pdf_print_choice(
    typed: str,
    section_indexes,
    page_numbers,
    outline,
    page_count: int,
) -> tuple:
    """Pagine scelte. (pagine, ok, frase). Se manca qualcosa, non stampa."""
    sections = pdf_real_sections(outline)
    pages = []
    missing_pages = []
    missing_names = []

    def _keep(number: int) -> None:
        if number < 1 or number > page_count:
            if number not in missing_pages:
                missing_pages.append(number)
            return
        if number not in pages:
            pages.append(number)

    for number in page_numbers or []:
        try:
            _keep(int(number))
        except (TypeError, ValueError):
            missing_names.append(str(number))
    for index in section_indexes or []:
        try:
            section = sections[int(index)]
        except (TypeError, ValueError, IndexError):
            continue
        span = _section_page_span(section, sections, page_count)
        if not span:
            missing_names.append(section["title"])
            continue
        for number in span:
            _keep(number)
    for token in re.split(r"[,;\n]+", typed or ""):
        token = token.strip()
        if not token:
            continue
        range_match = _PAGE_RANGE_RE.fullmatch(token)
        number_match = _PAGE_NUM_RE.fullmatch(token)
        if range_match or number_match:
            if range_match:
                start = int(range_match.group(1))
                end = int(range_match.group(2))
                if end < start:
                    start, end = end, start
                for number in range(start, end + 1):
                    _keep(number)
            else:
                _keep(int(number_match.group(1)))
            continue
        exact = [
            row for row in sections if row["title"].casefold() == token.casefold()
        ]
        if exact:
            chosen = exact
        else:
            partial = [
                row
                for row in sections
                if token.casefold() in row["title"].casefold()
            ]
            chosen = partial if len(partial) == 1 else []
            if not chosen:
                missing_names.append(token)
                continue
        for section in chosen:
            span = _section_page_span(section, sections, page_count)
            if not span:
                missing_names.append(section["title"])
                continue
            for number in span:
                _keep(number)
    if page_count < 1:
        return [], False, "Questo file non ha pagine da stampare. Il file di partenza resta com'è."
    if missing_pages or missing_names:
        bits = []
        if missing_pages:
            shown = ", ".join(str(number) for number in missing_pages)
            bits.append(
                f"La pagina {shown} non c'è: questo file ne ha {page_count}, "
                f"dalla 1 alla {page_count}."
            )
        if missing_names:
            asked = ", ".join(f"«{name}»" for name in missing_names)
            if sections:
                bits.append(
                    f"Non c'è: {asked}. In questo file ci sono: {_join_titles(sections)}."
                )
            else:
                bits.append(
                    f"Non c'è: {asked}. In questo file non ci sono sezioni. "
                    f"Ci sono le pagine, dalla 1 alla {page_count}."
                )
        return [], False, " ".join(bits)
    if not pages:
        lead = (
            f"Scegli una pagina o una sezione. "
            f"Questo file ne ha {page_count}, dalla 1 alla {page_count}."
        )
        if sections:
            lead += f" Ci sono: {_join_titles(sections)}."
        else:
            lead += " In questo file non ci sono sezioni."
        return [], False, lead
    return sorted(pages), True, ""


def _printer_is_pdf(name: str) -> bool:
    return "pdf" in (name or "").lower()


def _pdf_reader(pdf_path: str):
    from pypdf import PdfReader

    reader = PdfReader(pdf_path)
    if getattr(reader, "is_encrypted", False):
        try:
            reader.decrypt("")
        except Exception:
            return None, "Questo PDF è protetto. Il file di partenza resta com'è."
    return reader, ""


def write_pdf_pages(pdf_path: str, dest: str, pages) -> tuple:
    """Scrive solo le pagine scelte in un altro file. L'originale non si tocca."""
    if not pdf_path or not os.path.isfile(pdf_path):
        return False, "File non trovato."
    wanted = []
    for number in pages or []:
        try:
            value = int(number)
        except (TypeError, ValueError):
            continue
        if value not in wanted:
            wanted.append(value)
    if not wanted:
        return False, "Scegli una pagina o una sezione."
    try:
        from pypdf import PdfWriter

        reader, err = _pdf_reader(pdf_path)
        if reader is None:
            return False, err or MSG_NO_PRINTER
        total = len(reader.pages)
        missing = [number for number in wanted if number < 1 or number > total]
        if missing:
            shown = ", ".join(str(number) for number in missing)
            return False, (
                f"La pagina {shown} non c'è: questo file ne ha {total}, "
                f"dalla 1 alla {total}."
            )
        writer = PdfWriter()
        for number in wanted:
            writer.add_page(reader.pages[number - 1])
        folder = os.path.dirname(dest)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(dest, "wb") as handle:
            writer.write(handle)
    except Exception as exc:
        logging.debug(f"write_pdf_pages: {exc}")
        return False, MSG_NO_PRINTER
    if not os.path.isfile(dest) or os.path.getsize(dest) < 32:
        return False, MSG_NO_PRINTER
    return True, ""


def _drop_files(paths) -> None:
    for path in paths or []:
        try:
            if path and os.path.isfile(path):
                os.remove(path)
        except OSError:
            pass


def _drop_later(path: str, delay: float = 120.0) -> None:
    def _drop(target=path):
        _drop_files([target])

    threading.Timer(delay, _drop).start()


def _notify_wait(on_wait, phrase: str) -> None:
    if not callable(on_wait):
        return
    try:
        on_wait(phrase)
    except Exception:
        logging.debug("stampa: avviso non detto", exc_info=True)


def _shell_print(path: str) -> bool:
    """Verbo print di Windows. False se nessuna app stampa quel file."""
    if os.name != "nt" or not path or not os.path.isfile(path):
        return False
    try:
        import ctypes
        from ctypes import wintypes

        shell32 = ctypes.WinDLL("shell32", use_last_error=True)
        execute = shell32.ShellExecuteW
        execute.argtypes = [
            wintypes.HWND,
            wintypes.LPCWSTR,
            wintypes.LPCWSTR,
            wintypes.LPCWSTR,
            wintypes.LPCWSTR,
            ctypes.c_int,
        ]
        execute.restype = ctypes.c_void_p
        code = execute(None, "print", os.path.abspath(path), None, None, 1) or 0
        try:
            code = int(code)
        except (TypeError, ValueError):
            code = 0
        if code > 32:
            return True
        logging.debug(f"shell print code={code} path={path!r}")
        return False
    except Exception as exc:
        logging.debug(f"shell print: {exc}")
        return False


def _all_pages(pdf_path: str):
    total = pdf_file_page_count(pdf_path)
    if total == -1:
        return [], "Questo PDF è protetto. Il file di partenza resta com'è."
    if total < 1:
        return [], "Questo file non ha pagine da stampare. Il file di partenza resta com'è."
    return list(range(1, total + 1)), ""


def _render_pages(pdf_path: str, pages):
    """PNG delle pagine, col giro di Windows.Data.Pdf. L'originale non si tocca."""
    import wx

    bitmaps = []
    temps = []
    try:
        for number in pages:
            fd, png = tempfile.mkstemp(suffix=".png", prefix="rtad_stampa_pag_")
            os.close(fd)
            temps.append(png)
            ok, err = render_pdf_page(pdf_path, int(number), png)
            if not ok:
                return [], temps, err or MSG_PRINT_NOT_STARTED
            bitmap = wx.Bitmap(png, wx.BITMAP_TYPE_PNG)
            if bitmap is None or not bitmap.IsOk():
                return [], temps, MSG_PRINT_NOT_STARTED
            bitmaps.append(bitmap)
        return bitmaps, temps, ""
    except Exception as exc:
        logging.debug(f"render pages: {exc}")
        return [], temps, MSG_PRINT_NOT_STARTED


def _print_bitmaps(bitmaps, title: str, printer_name: str, parent=None):
    """Stessa strada di Stampa immagine: wx.Printer, senza dialogo."""
    import wx

    if not bitmaps or wx.GetApp() is None:
        return False, MSG_PRINT_NOT_STARTED

    class _PagesPrintout(wx.Printout):
        def __init__(self, images, job_title):
            super().__init__(job_title or "PDF")
            self.images = images

        def GetPageInfo(self):
            count = len(self.images)
            return (1, count, 1, count)

        def HasPage(self, page):
            return 1 <= page <= len(self.images)

        def OnPrintPage(self, page):
            image = self.images[page - 1]
            dc = self.GetDC()
            if dc is None or image is None or not image.IsOk():
                return False
            width, height = image.GetWidth(), image.GetHeight()
            area_w, area_h = dc.GetSize()
            if width < 1 or height < 1 or area_w < 1 or area_h < 1:
                return False
            scale = min(area_w / float(width), area_h / float(height)) * 0.92
            if scale <= 0:
                return False
            dc.SetUserScale(scale, scale)
            x = int((area_w / scale - width) / 2)
            y = int((area_h / scale - height) / 2)
            dc.DrawBitmap(image, x, y, True)
            return True

    try:
        data = wx.PrintData()
        if printer_name:
            data.SetPrinterName(printer_name)
        first = bitmaps[0]
        if first.IsOk() and first.GetWidth() > first.GetHeight():
            data.SetOrientation(wx.LANDSCAPE)
        else:
            data.SetOrientation(wx.PORTRAIT)
        printer = wx.Printer(wx.PrintDialogData(data))
        ok = bool(printer.Print(parent, _PagesPrintout(bitmaps, title), False))
    except Exception as exc:
        logging.debug(f"wx print: {exc}")
        return False, MSG_PRINT_NOT_STARTED
    if ok:
        return True, ""
    try:
        cancelled = printer.GetLastError() != wx.PRINTER_ERROR
    except Exception:
        cancelled = False
    if cancelled:
        return False, MSG_PRINT_CANCELLED
    return False, MSG_PRINT_NOT_STARTED


def _print_pdf_rendered(pdf_path, printer_name, parent, pages):
    bitmaps, temps, err = _render_pages(pdf_path, pages)
    try:
        if err or not bitmaps:
            return False, err or MSG_PRINT_NOT_STARTED
        title = os.path.basename(pdf_path) or "PDF"
        return _print_bitmaps(bitmaps, title, printer_name, parent)
    finally:
        _drop_files(temps)


def _dispatch_print(
    pdf_path, printer, parent, on_wait, success, wait_phrase, delete_after
):
    """Manda alla stampante un PDF già pronto. delete_after solo su una copia."""
    if _shell_print(pdf_path):
        if delete_after:
            _drop_later(pdf_path)
        return True, success
    pages, err = _all_pages(pdf_path)
    if not pages:
        if delete_after:
            _drop_files([pdf_path])
        return False, err or MSG_PRINT_NOT_STARTED
    _notify_wait(on_wait, wait_phrase)
    ok, fail = _print_pdf_rendered(pdf_path, printer, parent, pages)
    if delete_after:
        _drop_files([pdf_path])
    if ok:
        return True, success
    return False, fail or MSG_PRINT_NOT_STARTED


def _truthful_print_error(err: str) -> str:
    if err == MSG_NO_PRINTER:
        return MSG_PRINT_NOT_STARTED
    return err or MSG_PRINT_NOT_STARTED


def print_pdf_file(pdf_path: str, parent=None, on_wait=None) -> tuple:
    """Stampa tutto il PDF originale, con il giro già nel file."""
    if not pdf_path or not os.path.isfile(pdf_path):
        return False, "File non trovato."
    if os.name != "nt":
        return False, "La stampa del PDF si fa su Windows."
    printer = default_printer_name()
    if not printer:
        return False, MSG_NO_PRINTER
    folder = os.path.dirname(os.path.abspath(pdf_path)) or tempfile.gettempdir()
    stem = os.path.splitext(os.path.basename(pdf_path))[0] or "documento"
    if _printer_is_pdf(printer):
        dest = _unique_beside(folder, stem + "-stampa", ".pdf")
        try:
            shutil.copy2(pdf_path, dest)
        except Exception as exc:
            logging.debug(f"print_pdf_file copy: {exc}")
            return False, MSG_PRINT_NOT_STARTED
        return True, (
            f"Tutto il PDF è in {os.path.basename(dest)}, nella stessa cartella. "
            "Il file di partenza resta com'è."
        )
    return _dispatch_print(
        os.path.abspath(pdf_path),
        printer,
        parent,
        on_wait,
        MSG_PRINT_SENT,
        MSG_PRINT_WAIT,
        False,
    )


def print_pdf_pages(pdf_path: str, pages, parent=None, on_wait=None) -> tuple:
    """Stampa solo le pagine scelte, da una copia. L'originale non si tocca."""
    if not pdf_path or not os.path.isfile(pdf_path):
        return False, "File non trovato."
    if os.name != "nt":
        return False, "La stampa del PDF si fa su Windows."
    printer = default_printer_name()
    if not printer:
        return False, MSG_NO_PRINTER
    folder = os.path.dirname(os.path.abspath(pdf_path)) or tempfile.gettempdir()
    stem = os.path.splitext(os.path.basename(pdf_path))[0] or "documento"
    if _printer_is_pdf(printer):
        dest = _unique_beside(folder, stem + "-scelta", ".pdf")
        ok, err = write_pdf_pages(pdf_path, dest, pages)
        if not ok:
            _drop_files([dest])
            return False, _truthful_print_error(err)
        shown = ", ".join(str(number) for number in pages)
        return True, (
            f"Scelta in PDF: {os.path.basename(dest)}, nella stessa cartella del PDF. "
            f"Pagine: {shown}. Il file di partenza resta com'è."
        )
    fd, tmp = tempfile.mkstemp(suffix=".pdf", prefix="rtad_stampa_scelta_")
    os.close(fd)
    ok, err = write_pdf_pages(pdf_path, tmp, pages)
    if not ok:
        _drop_files([tmp])
        return False, _truthful_print_error(err)
    shown = ", ".join(str(number) for number in pages)
    success = (
        f"Pagine {shown} inviate alla stampante, dal file originale. "
        "Il file di partenza resta com'è."
    )
    return _dispatch_print(
        tmp,
        printer,
        parent,
        on_wait,
        success,
        MSG_PRINT_CHOICE_WAIT,
        True,
    )


def open_pdf_print_choice(parent, pdf_path: str, outline, speak) -> None:
    """Finestra: pagine, sezioni o capitoli che il file ha davvero."""
    import wx

    total = pdf_file_page_count(pdf_path)
    if total == -1:
        phrase = "Questo PDF è protetto. Il file di partenza resta com'è."
        try:
            speak(phrase)
        except Exception:
            pass
        return
    if total < 1:
        phrase = "Questo file non ha pagine da stampare. Il file di partenza resta com'è."
        try:
            speak(phrase)
        except Exception:
            pass
        return
    sections = pdf_real_sections(outline)
    if sections:
        intro = (
            f"Questo file ha {total} pagine, dalla 1 alla {total}. "
            "Le sezioni sono le caselle. Spazio sulla casella, o un clic, la accende. "
        )
    else:
        intro = (
            f"Questo file ha {total} pagine, dalla 1 alla {total}. "
            "In questo file non ci sono sezioni. "
        )
    intro += (
        "Nel campo Pagine si scrivono i numeri, per esempio 1, 3, 5-7. "
        "Invio sul pulsante Stampa questa scelta, o un clic, stampa solo quella scelta. "
        "Il file di partenza resta com'è."
    )
    dlg = wx.Dialog(
        parent,
        title="Stampa una scelta",
        style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
    )
    panel = wx.Panel(dlg)
    box = wx.BoxSizer(wx.VERTICAL)
    label = wx.StaticText(panel, label=intro)
    label.SetName("Stato")
    label.Wrap(520)
    box.Add(label, 0, wx.ALL | wx.EXPAND, 10)
    section_boxes = []
    page_boxes = []
    if sections or total <= 24:
        scroll = wx.ScrolledWindow(panel, style=wx.VSCROLL)
        scroll.SetScrollRate(0, 16)
        scroll.SetName("Scelta")
        inner = wx.BoxSizer(wx.VERTICAL)
        for row in sections:
            caption = row["title"]
            if row.get("page"):
                caption = f"{caption}, pagina {row['page']}"
            check = wx.CheckBox(scroll, label=caption)
            check.SetName(caption)
            inner.Add(check, 0, wx.ALL, 2)
            section_boxes.append(check)
        if total <= 24:
            for number in range(1, total + 1):
                check = wx.CheckBox(scroll, label=f"Pagina {number}")
                check.SetName(f"Pagina {number}")
                inner.Add(check, 0, wx.ALL, 2)
                page_boxes.append(check)
        scroll.SetSizer(inner)
        scroll.SetMinSize((-1, min(240, 28 * max(1, len(section_boxes) + len(page_boxes)))))
        box.Add(scroll, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
    field_row = wx.BoxSizer(wx.HORIZONTAL)
    field_row.Add(
        wx.StaticText(panel, label="Pagine"),
        0,
        wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
        6,
    )
    field = wx.TextCtrl(panel)
    field.SetName("Pagine")
    field_row.Add(field, 1, wx.EXPAND)
    box.Add(field_row, 0, wx.EXPAND | wx.ALL, 10)
    buttons = wx.BoxSizer(wx.HORIZONTAL)
    btn_print = wx.Button(panel, label="Stampa questa scelta")
    btn_cancel = wx.Button(panel, wx.ID_CANCEL, label="Annulla")

    def _say(phrase: str) -> None:
        phrase = (phrase or "").strip()
        try:
            label.SetLabel(phrase)
            label.Wrap(520)
            dlg.Layout()
            dlg.Update()
        except Exception:
            pass
        try:
            speak(phrase)
        except Exception:
            pass

    def _print(_event=None):
        indexes = [index for index, check in enumerate(section_boxes) if check.GetValue()]
        numbers = [
            index + 1 for index, check in enumerate(page_boxes) if check.GetValue()
        ]
        pages, ok, msg = resolve_pdf_print_choice(
            field.GetValue(), indexes, numbers, outline, total
        )
        if not ok:
            _say(msg)
            return
        _ok, printed = print_pdf_pages(
            pdf_path, pages, parent=dlg, on_wait=_say
        )
        _say(printed)
        if _ok:
            dlg.EndModal(wx.ID_OK)

    btn_print.Bind(wx.EVT_BUTTON, _print)
    btn_print.SetDefault()
    buttons.Add(btn_print, 0, wx.ALL, 5)
    buttons.Add(btn_cancel, 0, wx.ALL, 5)
    box.Add(buttons, 0, wx.ALIGN_CENTER | wx.BOTTOM, 8)
    panel.SetSizer(box)
    outer = wx.BoxSizer(wx.VERTICAL)
    outer.Add(panel, 1, wx.EXPAND)
    dlg.SetSizerAndFit(outer)
    dlg.SetMinSize((560, 360))
    dlg.CentreOnParent()
    field.SetFocus()
    try:
        speak(intro)
    except Exception:
        pass
    dlg.ShowModal()
    dlg.Destroy()


def print_pdf_page(pdf_path: str, page: int) -> tuple[bool, str]:
    """Stampa una pagina del PDF com'è nel file, con il giro già impostato."""
    if not pdf_path or not os.path.isfile(pdf_path):
        return False, "File non trovato."
    try:
        page_i = int(page)
    except (TypeError, ValueError):
        return False, "La pagina non è un numero."
    if page_i < 1:
        return False, "La pagina non è un numero."
    return print_pdf_pages(pdf_path, [page_i])


_PDF_FIGURE_MIN_SIDE = 48
MSG_NO_PDF_FIGURE = "Nessuna figura in questo PDF."
MSG_PDF_FIGURES_WAIT = "Elenco figure in corso... attendere prego."
MSG_PDF_FIGURE_OPEN = "Apro Tutto sull'immagine."
MSG_PDF_FIGURE_MISS = "Questa figura non si è letta. Il file di partenza resta com'è."
MSG_PDF_FIGURES_FAIL = "Le figure di questo PDF non si sono lette. Il file di partenza resta com'è."
_PDF_FIGURE_CAP = 300


def pdf_figure_label(page: int, index: int, alt: str = "") -> str:
    """Riga dell'elenco: pagina, numero, didascalia se c'è."""
    caption = re.sub(r"\s+", " ", str(alt or "")).strip()
    head = f"Pagina {int(page)}, figura {int(index)}."
    if caption:
        return f"{head} {caption}"
    return f"{head} Figura senza didascalia."


def _pdf_name(value) -> str:
    try:
        return str(value or "")
    except Exception:
        return ""


def _pdf_color_name(obj) -> str:
    """DeviceGray o DeviceRGB, anche se il PDF indica il colore con un profilo ICC."""
    space = obj.get("/ColorSpace")
    try:
        space = space.get_object()
    except Exception:
        pass
    if isinstance(space, (list, tuple)) and space:
        kind = _pdf_name(space[0])
        if kind == "/ICCBased" and len(space) > 1:
            try:
                icc = space[1].get_object()
            except Exception:
                icc = None
            alt = _pdf_name(icc.get("/Alternate")) if icc is not None else ""
            if "Gray" in alt:
                return "/DeviceGray"
            if "RGB" in alt or alt in ("/DeviceRGB", "/RGB"):
                return "/DeviceRGB"
            try:
                channels = int(icc.get("/N") or 0) if icc is not None else 0
            except Exception:
                channels = 0
            if channels == 1:
                return "/DeviceGray"
            if channels == 3:
                return "/DeviceRGB"
        return ""
    return _pdf_name(space)


def _pdf_lookup_bytes(lookup) -> bytes:
    try:
        lookup = lookup.get_object()
    except Exception:
        pass
    if isinstance(lookup, (bytes, bytearray)):
        return bytes(lookup)
    try:
        data = lookup.get_data()
    except Exception:
        data = b""
    if isinstance(data, str):
        data = data.encode("latin1", errors="ignore")
    return bytes(data or b"")


def _pdf_base_components(base) -> int:
    """1 grigio, 3 RGB, 4 quadricromia. 0 se il colore non si traduce qui."""
    try:
        base = base.get_object()
    except Exception:
        pass
    if isinstance(base, (list, tuple)) and base:
        kind = _pdf_name(base[0])
        if kind == "/ICCBased" and len(base) > 1:
            try:
                return int(base[1].get_object().get("/N") or 0)
            except Exception:
                return 0
        return 0
    name = _pdf_name(base)
    if "Gray" in name:
        return 1
    if "RGB" in name:
        return 3
    if "CMYK" in name:
        return 4
    return 0


def _pdf_components_to_rgb(comp: bytes) -> bytes:
    ncomp = len(comp)
    if ncomp == 1:
        gray = comp[0]
        return bytes((gray, gray, gray))
    if ncomp == 3:
        return bytes(comp[:3])
    if ncomp == 4:
        cyan, magenta, yellow, black = comp[:4]
        red = (255 - cyan) * (255 - black) // 255
        green = (255 - magenta) * (255 - black) // 255
        blue = (255 - yellow) * (255 - black) // 255
        return bytes((red, green, blue))
    return b""


def _pdf_index_samples(raw: bytes, width: int, height: int, bpc: int) -> bytes:
    if bpc == 8:
        need = width * height
        if len(raw) < need:
            return b""
        return raw[:need]
    if bpc not in (1, 2, 4):
        return b""
    stride = (width * bpc + 7) // 8
    if len(raw) < stride * height:
        return b""
    mask = (1 << bpc) - 1
    out = bytearray(width * height)
    n = 0
    for y in range(height):
        row = y * stride
        for x in range(width):
            bit = x * bpc
            shift = 8 - bpc - (bit % 8)
            out[n] = (raw[row + bit // 8] >> shift) & mask
            n += 1
    return bytes(out)


def _pdf_indexed_rgb(obj, raw: bytes, width: int, height: int, bpc: int) -> bytes:
    """Tavolozza: ogni punto è un numero, il colore sta nella tabella."""
    space = obj.get("/ColorSpace")
    try:
        space = space.get_object()
    except Exception:
        pass
    if not isinstance(space, (list, tuple)) or len(space) < 4:
        return b""
    if _pdf_name(space[0]) != "/Indexed":
        return b""
    ncomp = _pdf_base_components(space[1])
    if ncomp not in (1, 3, 4):
        return b""
    try:
        hival = int(space[2])
    except Exception:
        return b""
    if hival < 0 or hival > 255:
        return b""
    lookup = _pdf_lookup_bytes(space[3])
    if len(lookup) < (hival + 1) * ncomp:
        return b""
    samples = _pdf_index_samples(raw, width, height, bpc)
    if len(samples) < width * height:
        return b""
    table = []
    for i in range(hival + 1):
        start = i * ncomp
        table.append(_pdf_components_to_rgb(lookup[start:start + ncomp]))
    if any(len(item) != 3 for item in table):
        return b""
    pieces = [table[idx if idx <= hival else hival] for idx in samples[: width * height]]
    return b"".join(pieces)


def _pdf_figure_bytes(obj) -> tuple[str, bytes]:
    """JPEG o BMP, senza Pillow. Vuoto se il formato non si legge qui."""
    width = int(obj.get("/Width") or 0)
    height = int(obj.get("/Height") or 0)
    if width < _PDF_FIGURE_MIN_SIDE or height < _PDF_FIGURE_MIN_SIDE:
        return "", b""
    if obj.get("/ImageMask"):
        return "", b""
    filt = _pdf_name(obj.get("/Filter"))
    try:
        raw = obj.get_data() or b""
    except Exception:
        return "", b""
    if isinstance(raw, str):
        raw = raw.encode("latin1", errors="ignore")
    if "DCT" in filt or raw[:2] == b"\xff\xd8":
        if raw[:2] != b"\xff\xd8":
            return "", b""
        return ".jpg", bytes(raw)
    if "Flate" not in filt and filt not in ("", "/"):
        return "", b""
    bpc = int(obj.get("/BitsPerComponent") or 8)
    indexed = _pdf_indexed_rgb(obj, raw, width, height, bpc)
    if indexed:
        return ".bmp", _rgb_to_bmp(width, height, indexed)
    if bpc != 8:
        return "", b""
    space = _pdf_color_name(obj)
    if "Gray" in space or space in ("/DeviceGray", "/G"):
        need = width * height
        if len(raw) < need:
            return "", b""
        rgb = bytearray()
        for byte in raw[:need]:
            rgb += bytes((byte, byte, byte))
        return ".bmp", _rgb_to_bmp(width, height, bytes(rgb))
    if "RGB" in space or space in ("/DeviceRGB", "/RGB", ""):
        need = width * height * 3
        if len(raw) < need:
            return "", b""
        return ".bmp", _rgb_to_bmp(width, height, raw[:need])
    return "", b""


def _rgb_to_bmp(width: int, height: int, rgb: bytes) -> bytes:
    import struct

    stride = (width * 3 + 3) & ~3
    pixels = bytearray()
    pad = b"\x00" * (stride - width * 3)
    for y in range(height - 1, -1, -1):
        start = y * width * 3
        row = bytearray()
        for x in range(width):
            i = start + x * 3
            row += bytes((rgb[i + 2], rgb[i + 1], rgb[i]))
        row += pad
        pixels += row
    header = struct.pack("<2sIHHI", b"BM", 54 + len(pixels), 0, 0, 54)
    info = struct.pack("<IIIHHIIIIII", 40, width, height, 1, 24, 0, len(pixels), 0, 0, 0, 0)
    return header + info + bytes(pixels)


def _pdf_xobjects(container):
    try:
        resources = container.get("/Resources")
        if resources is not None:
            resources = resources.get_object()
        xobj = resources.get("/XObject") if resources is not None else None
        if xobj is not None:
            xobj = xobj.get_object()
    except Exception:
        return None
    return xobj


def _iter_pdf_figure_images(reader):
    for page_i, page in enumerate(reader.pages, 1):
        xobj = _pdf_xobjects(page)
        if xobj is None:
            continue
        kept = 0
        try:
            names = list(xobj.keys())
        except Exception:
            continue
        masks = set()
        for name in names:
            try:
                obj = xobj[name].get_object()
                smask = obj.get("/SMask")
                if smask is not None:
                    masks.add(id(smask.get_object()))
            except Exception:
                continue
        for name in names:
            try:
                obj = xobj[name].get_object()
            except Exception:
                continue
            if _pdf_name(obj.get("/Subtype")) != "/Image":
                continue
            if id(obj) in masks:
                continue
            ext, data = _pdf_figure_bytes(obj)
            if not ext or len(data) < 32:
                continue
            kept += 1
            alt = ""
            try:
                alt = str(obj.get("/Alt") or "").strip()
            except Exception:
                alt = ""
            yield page_i, kept, alt, ext, data


def list_pdf_figures(pdf_path: str) -> tuple[list, str]:
    """Figure disegnate, nell'ordine delle pagine. Senza i byte: si rileggono all'Invio."""
    if not pdf_path or not os.path.isfile(pdf_path):
        return [], MSG_PDF_FIGURES_FAIL
    try:
        from pypdf import PdfReader

        reader = PdfReader(pdf_path)
        if getattr(reader, "is_encrypted", False):
            try:
                reader.decrypt("")
            except Exception:
                return [], "Questo PDF è protetto. Il file di partenza resta com'è."
    except Exception as exc:
        logging.debug(f"list_pdf_figures: {exc}")
        return [], MSG_PDF_FIGURES_FAIL

    rows = []
    capped = False
    try:
        for page_i, index, alt, _ext, _data in _iter_pdf_figure_images(reader):
            if len(rows) >= _PDF_FIGURE_CAP:
                capped = True
                break
            rows.append(
                {
                    "page": page_i,
                    "index": index,
                    "label": pdf_figure_label(page_i, index, alt),
                }
            )
    except Exception as exc:
        logging.debug(f"list_pdf_figures walk: {exc}")
        if not rows:
            return [], MSG_PDF_FIGURES_FAIL
    if not rows:
        try:
            for page_i in _image_pages(reader):
                rows.append(
                    {
                        "page": page_i,
                        "index": 0,
                        "label": pdf_figure_label(page_i, 1),
                    }
                )
        except Exception as exc:
            logging.debug(f"list_pdf_figures scan: {exc}")
    if not rows:
        return [], MSG_NO_PDF_FIGURE
    count = len(rows)
    if count == 1:
        sentence = "Una figura in questo PDF."
    else:
        sentence = f"Figure: {count}."
    if capped:
        sentence = f"{sentence} Mostro le prime {_PDF_FIGURE_CAP} figure."
    return rows, sentence


def _image_pages(reader) -> list:
    """Pagine con una foto, anche se il formato non si estrae come JPEG."""
    found = []
    for page_i, page in enumerate(reader.pages, 1):
        xobj = _pdf_xobjects(page)
        if not xobj:
            continue
        for name in list(xobj.keys()):
            try:
                obj = xobj[name].get_object()
            except Exception:
                continue
            if _pdf_name(obj.get("/Subtype")) != "/Image":
                continue
            if obj.get("/ImageMask"):
                continue
            found.append(page_i)
            break
    return found


def _materialize_rendered_page(pdf_path: str, page: int) -> str:
    """Disegna la pagina intera. Serve alle scansioni in formato fax."""
    fd, dest = tempfile.mkstemp(suffix=".png", prefix="rtad_figura_")
    os.close(fd)
    try:
        ok, _msg = render_pdf_page(pdf_path, int(page), dest)
    except Exception:
        ok = False
    if not ok or not os.path.isfile(dest) or os.path.getsize(dest) < 32:
        try:
            os.remove(dest)
        except OSError:
            pass
        return ""
    stem = page_figure_stem(pdf_path, int(page)) + "-figura-1"
    try:
        import json

        with open(dest + ".rtad_src.json", "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "pdf": os.path.abspath(pdf_path),
                    "page": int(page),
                    "index": 1,
                    "name": stem,
                    "title": stem,
                    "save_stem": stem,
                },
                handle,
                ensure_ascii=False,
            )
    except Exception:
        pass
    return dest


def materialize_pdf_figure(pdf_path: str, page: int, index: int) -> str:
    """Scrive la figura in un file temporaneo. Vuoto se non si legge."""
    if not pdf_path or not os.path.isfile(pdf_path):
        return ""
    if int(index or 0) == 0:
        return _materialize_rendered_page(pdf_path, int(page))
    try:
        from pypdf import PdfReader

        reader = PdfReader(pdf_path)
        if getattr(reader, "is_encrypted", False):
            try:
                reader.decrypt("")
            except Exception:
                return ""
        for page_i, kept, _alt, ext, data in _iter_pdf_figure_images(reader):
            if page_i != int(page) or kept != int(index):
                continue
            fd, dest = tempfile.mkstemp(suffix=ext, prefix="rtad_figura_")
            os.close(fd)
            with open(dest, "wb") as handle:
                handle.write(data)
            stem = page_figure_stem(pdf_path, page_i) + f"-figura-{kept}"
            try:
                import json

                with open(dest + ".rtad_src.json", "w", encoding="utf-8") as handle:
                    json.dump(
                        {
                            "pdf": os.path.abspath(pdf_path),
                            "page": int(page_i),
                            "index": int(kept),
                            "name": stem,
                            "title": stem,
                            "save_stem": stem,
                        },
                        handle,
                        ensure_ascii=False,
                    )
            except Exception:
                pass
            return dest
    except Exception as exc:
        logging.debug(f"materialize_pdf_figure: {exc}")
    return ""


def page_figure_stem(pdf_path: str, page: int) -> str:
    """Nome file: il PDF e la pagina, per esempio Manuale-pagina-1."""
    stem = os.path.splitext(os.path.basename(pdf_path or ""))[0]
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", stem)
    stem = re.sub(r"\s+", " ", stem).strip(" .") or "documento"
    suffix = f"-pagina-{int(page)}"
    if len(stem) + len(suffix) > 180:
        stem = stem[: 180 - len(suffix)].rstrip(" .") or "documento"
    return stem + suffix


MSG_PAGE_NO_TEXT = (
    "Questa pagina non ha un testo suo. "
    "Invio sul pulsante Leggi le parole, o un clic, mette nel lettore le parole del disegno."
)
MSG_PAGE_SAVED = (
    "Le parole di questa pagina sono già salvate accanto al file. "
    "Invio sul pulsante Leggi le parole, o un clic, le mette nel lettore."
)
MSG_PAGE_HAS_TEXT = "Questa pagina ha già un testo suo."
MSG_PAGE_TABLE = (
    "Questa pagina è una tabella. "
    "Invio sul pulsante Leggi le righe, o un clic, legge le righe."
)
MSG_PAGE_NOT_TABLE = "Questa pagina non è una tabella."
MSG_PAGE_WORDS_WAIT = "Leggo le parole di questa pagina. Attendere prego."
MSG_PAGE_ROWS_WAIT = "Leggo le righe di questa pagina. Attendere prego."
MSG_PAGE_WORDS_IN = "Le parole di questa pagina sono nel lettore."
MSG_PAGE_ROWS_IN = "Le righe di questa pagina sono nel lettore."
MSG_PAGE_WORDS_FAIL = (
    "Le parole di questa pagina non si sono lette. Il file di partenza resta com'è."
)
MSG_PAGE_NO_DRAWING = "Nessun testo disegnato in questa pagina."

# Sotto questa misura la pagina non ha un testo suo: un numero di pagina non basta.
_PAGE_TEXT_MIN = 15


def saved_page_words_path(pdf_path: str, page: int) -> str:
    """nome-pagina-N.rtad.txt accanto al PDF, se c'è e non è vuoto."""
    folder = os.path.dirname(os.path.abspath(pdf_path or ""))
    if not folder or not os.path.isdir(folder):
        return ""
    path = os.path.join(folder, page_figure_stem(pdf_path, int(page)) + ".rtad.txt")
    try:
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return path
    except OSError:
        return ""
    return ""


def saved_page_words(pdf_path: str, page: int) -> str:
    path = saved_page_words_path(pdf_path, page)
    if not path:
        return ""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return (handle.read() or "").strip()
    except OSError:
        return ""


def _explode_spaced_piece(text: str, x: float, y: float, size: float) -> list:
    """Una scritta con spazi larghi diventa più parole, ciascuna col suo x."""
    size = size or 12.0
    char_w = max(size * 0.45, 3.0)
    parts = re.split(r"(\s{3,})", text or "")
    found = []
    cursor = 0
    for part in parts:
        if not part:
            continue
        if not part.strip():
            cursor += len(part)
            continue
        shown = " ".join(part.split())
        if shown:
            found.append(
                {
                    "t": shown,
                    "x": x + cursor * char_w,
                    "y": y,
                    "w": max(len(shown) * char_w, char_w),
                    "h": size,
                }
            )
        cursor += len(part)
    return found


def page_text_boxes(pdf_path: str, page: int) -> list:
    """Parole della pagina con la posizione. Lista vuota se non c'è un testo suo."""
    if not pdf_path or not os.path.isfile(pdf_path):
        return []
    try:
        page_i = int(page)
    except (TypeError, ValueError):
        return []
    if page_i < 1:
        return []
    try:
        from pypdf import PdfReader

        reader = PdfReader(pdf_path)
        if getattr(reader, "is_encrypted", False):
            try:
                if reader.decrypt("") == 0:
                    return []
            except Exception:
                return []
        pages = list(reader.pages)
    except Exception as exc:
        logging.debug(f"page_text_boxes: {exc}")
        return []
    if page_i > len(pages):
        return []
    page_obj = pages[page_i - 1]
    boxes = []

    def visitor(text, _cm, tm, _font_dict, font_size):
        piece = text or ""
        if not piece.strip():
            return
        try:
            x = float(tm[4])
            y = float(tm[5])
        except (TypeError, ValueError, IndexError):
            return
        try:
            size = float(font_size or 12) or 12.0
        except (TypeError, ValueError):
            size = 12.0
        if re.search(r"\s{3,}", piece):
            boxes.extend(_explode_spaced_piece(piece, x, y, size))
            return
        shown = " ".join(piece.split())
        if not shown:
            return
        char_w = max(size * 0.45, 3.0)
        boxes.append(
            {
                "t": shown,
                "x": x,
                "y": y,
                "w": max(len(shown) * char_w, char_w),
                "h": size,
            }
        )

    try:
        page_obj.extract_text(visitor_text=visitor)
    except Exception as exc:
        logging.debug(f"page_text_boxes pagina {page_i}: {exc}")
        return []
    return boxes


def _letters_in_boxes(boxes) -> int:
    count = 0
    for box in boxes or []:
        for ch in str(box.get("t") or ""):
            if ch.isalnum():
                count += 1
    return count


def page_has_own_text(pdf_path: str, page: int, boxes=None) -> bool:
    """Vero se la pagina ha già parole sue, non solo un numero di pagina."""
    if boxes is None:
        boxes = page_text_boxes(pdf_path, page)
    return _letters_in_boxes(boxes) >= _PAGE_TEXT_MIN


def _cluster_word_rows(items, y_down: bool):
    ordered = sorted(
        items,
        key=lambda item: (item["y"] if y_down else -item["y"], item["x"]),
    )
    heights = sorted(item["h"] for item in ordered if item["h"] > 0)
    med_h = heights[len(heights) // 2] if heights else 12.0
    y_tol = max(med_h * 0.55, 3.0)
    rows = []
    cur = []
    cur_y = None
    for word in ordered:
        if cur_y is None or abs(word["y"] - cur_y) <= y_tol:
            cur.append(word)
            cur_y = sum(item["y"] for item in cur) / float(len(cur))
        else:
            rows.append(sorted(cur, key=lambda item: item["x"]))
            cur = [word]
            cur_y = word["y"]
    if cur:
        rows.append(sorted(cur, key=lambda item: item["x"]))
    return rows, med_h


def table_lines_from_words(words, y_down: bool = True) -> tuple:
    """(testo, è una tabella). La prima riga è l'intestazione. Colonne con « | ».

    y_down vero: l'OCR, la Y cresce verso il basso. Falso: il PDF, la Y cresce verso l'alto.
    """
    items = []
    for raw in words or []:
        if not isinstance(raw, dict):
            continue
        text = str(raw.get("t") or raw.get("text") or "").strip()
        if not text:
            continue
        try:
            x = float(raw.get("x", 0) or 0)
            y = float(raw.get("y", 0) or 0)
        except (TypeError, ValueError):
            continue
        try:
            height = float(raw.get("h") or raw.get("height") or 0)
        except (TypeError, ValueError):
            height = 0.0
        try:
            width = float(raw.get("w") or raw.get("width") or 0)
        except (TypeError, ValueError):
            width = 0.0
        if height <= 0:
            height = 12.0
        if width <= 0:
            width = max(height * 0.45 * len(text), height * 0.45)
        items.append({"t": text, "x": x, "y": y, "w": width, "h": height})
    if len(items) < 4:
        return "", False
    rows, med_h = _cluster_word_rows(items, y_down)
    if len(rows) < 2:
        return "", False
    gaps = []
    for row in rows:
        for left, right in zip(row, row[1:]):
            gap = right["x"] - (left["x"] + left["w"])
            if gap > 0:
                gaps.append(gap)
    if not gaps:
        return "", False
    small = [gap for gap in gaps if gap < med_h * 1.15]
    if small:
        small.sort()
        space = small[len(small) // 2]
        min_col = max(space * 2.8, med_h * 0.9, 6.0)
    else:
        min_col = max(med_h * 1.1, 8.0)

    def split_row(row):
        groups = [[row[0]]]
        for prev, word in zip(row, row[1:]):
            gap = word["x"] - (prev["x"] + prev["w"])
            if gap >= min_col:
                groups.append([word])
            else:
                groups[-1].append(word)
        return groups

    split = [split_row(row) for row in rows]
    multi = [groups for groups in split if len(groups) >= 2]
    if len(multi) < 2:
        return "", False
    seconds = []
    for groups in multi:
        seconds.append(groups[1][0]["x"])
    seconds.sort()
    mid = seconds[len(seconds) // 2]
    near = [value for value in seconds if abs(value - mid) <= max(med_h * 2.4, 16.0)]
    if len(near) < 2:
        return "", False
    lines = []
    for groups in split:
        cells = [" ".join(word["t"] for word in group).strip() for group in groups]
        cells = [cell for cell in cells if cell]
        if cells:
            lines.append(" | ".join(cells))
    text = "\n".join(lines).strip()
    if text.count("\n") < 1 or " | " not in text:
        return "", False
    return text, True


def page_words_hint(pdf_path: str, page: int) -> str:
    """Frase della pagina, senza leggere il disegno. Vuota se non c'è nulla da dire."""
    boxes = page_text_boxes(pdf_path, page)
    if not page_has_own_text(pdf_path, page, boxes):
        if saved_page_words(pdf_path, page):
            return MSG_PAGE_SAVED
        return MSG_PAGE_NO_TEXT
    _text, is_table = table_lines_from_words(boxes, y_down=False)
    if is_table:
        return MSG_PAGE_TABLE
    return ""


def drawing_words(pdf_path: str, page: int) -> dict:
    """Legge il disegno con Windows OCR. Non scrive il PDF."""
    fd, dest = tempfile.mkstemp(suffix=".png", prefix="rtad_parole_")
    os.close(fd)
    try:
        ok, msg = render_pdf_page(pdf_path, int(page), dest)
    except Exception:
        ok, msg = False, ""
    if not ok:
        try:
            os.remove(dest)
        except OSError:
            pass
        return {
            "ok": False,
            "text": "",
            "words": [],
            "error": msg or MSG_PAGE_WORDS_FAIL,
        }
    text = ""
    words = []
    try:
        import rtad_ocr

        text, words = rtad_ocr.windows_ocr_words(dest)
    except Exception as exc:
        logging.debug(f"drawing_words: {exc}")
        text, words = "", []
    finally:
        try:
            os.remove(dest)
        except OSError:
            pass
    text = (text or "").strip()
    return {"ok": bool(text or words), "text": text, "words": list(words or []), "error": ""}


def read_page_for_reader(pdf_path: str, page: int, rows: bool = False) -> dict:
    """Cosa mettere nel lettore. replace falso: il testo che c'è resta.

    Il PDF sul disco non si tocca.
    """
    boxes = page_text_boxes(pdf_path, page)
    own = page_has_own_text(pdf_path, page, boxes)
    if not rows:
        if own:
            return {"sentence": MSG_PAGE_HAS_TEXT, "text": "", "replace": False}
        saved = saved_page_words(pdf_path, page)
        if saved:
            return {"sentence": MSG_PAGE_WORDS_IN, "text": saved, "replace": True}
        drawn = drawing_words(pdf_path, page)
        if drawn.get("error") and not drawn.get("text"):
            return {
                "sentence": drawn.get("error") or MSG_PAGE_WORDS_FAIL,
                "text": "",
                "replace": False,
            }
        if not (drawn.get("text") or "").strip():
            return {"sentence": MSG_PAGE_NO_DRAWING, "text": "", "replace": False}
        return {
            "sentence": MSG_PAGE_WORDS_IN,
            "text": drawn.get("text") or "",
            "replace": True,
        }
    if own:
        text, is_table = table_lines_from_words(boxes, y_down=False)
        if not is_table:
            return {"sentence": MSG_PAGE_NOT_TABLE, "text": "", "replace": False}
        return {"sentence": MSG_PAGE_TABLE, "text": text, "replace": True}
    drawn = drawing_words(pdf_path, page)
    if drawn.get("error") and not drawn.get("words") and not drawn.get("text"):
        return {
            "sentence": drawn.get("error") or MSG_PAGE_WORDS_FAIL,
            "text": "",
            "replace": False,
        }
    words = drawn.get("words") or []
    text, is_table = table_lines_from_words(words, y_down=True)
    if not is_table:
        return {"sentence": MSG_PAGE_NOT_TABLE, "text": "", "replace": False}
    return {"sentence": MSG_PAGE_TABLE, "text": text, "replace": True}


def write_page_figure_sidecar(png_path: str, pdf_path: str, page: int) -> None:
    """Accanto al PNG temporaneo: così Salva testo trova PDF e pagina."""
    import json

    if not png_path or not pdf_path:
        return
    payload = {
        "pdf": pdf_path,
        "page": int(page),
        "save_stem": page_figure_stem(pdf_path, page),
    }
    try:
        with open(png_path + ".rtad_src.json", "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False)
    except Exception:
        pass


def _unique_beside(folder: str, stem: str, ext: str) -> str:
    candidate = os.path.join(folder, stem + ext)
    n = 2
    while os.path.exists(candidate):
        candidate = os.path.join(folder, f"{stem}-{n}{ext}")
        n += 1
    return candidate


def default_printer_name() -> str:
    """Nome della stampante predefinita di Windows."""
    if os.name != "nt":
        return ""
    name = ""
    try:
        import win32print

        name = str(win32print.GetDefaultPrinter() or "").strip()
    except Exception:
        name = ""
    if name:
        return name
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows NT\CurrentVersion\Windows",
        ) as key:
            device, _ = winreg.QueryValueEx(key, "Device")
        return str(device or "").split(",", 1)[0].strip()
    except Exception:
        return ""


def print_png_to_pdf(png_path: str, pdf_path: str, printer_name: str) -> bool:
    """Scrive la figura in un PDF, nella cartella scelta, senza «Salva con nome»."""
    if not png_path or not os.path.isfile(png_path) or not printer_name:
        return False
    folder = os.path.dirname(pdf_path)
    if not folder or not os.path.isdir(folder):
        return False
    script = r"""
param(
  [string]$ImagePath,
  [string]$PdfPath,
  [string]$PrinterName
)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$script:img = [System.Drawing.Image]::FromFile($ImagePath)
$doc = New-Object System.Drawing.Printing.PrintDocument
$doc.PrinterSettings.PrinterName = $PrinterName
$doc.PrinterSettings.PrintToFile = $true
$doc.PrinterSettings.PrintFileName = $PdfPath
$doc.PrintController = New-Object System.Drawing.Printing.StandardPrintController
$doc.add_PrintPage({
  param($sender, $e)
  $bounds = $e.MarginBounds
  $iw = [double]$script:img.Width
  $ih = [double]$script:img.Height
  if ($iw -lt 1 -or $ih -lt 1) { return }
  $ratio = [Math]::Min($bounds.Width / $iw, $bounds.Height / $ih)
  $w = [Math]::Max(1, [int]($iw * $ratio))
  $h = [Math]::Max(1, [int]($ih * $ratio))
  $x = $bounds.X + [int](($bounds.Width - $w) / 2)
  $y = $bounds.Y + [int](($bounds.Height - $h) / 2)
  $rect = New-Object System.Drawing.Rectangle $x, $y, $w, $h
  $e.Graphics.DrawImage($script:img, $rect)
  $e.HasMorePages = $false
})
$doc.Print()
$script:img.Dispose()
$doc.Dispose()
"""
    fd, path = tempfile.mkstemp(suffix=".ps1", prefix="rtad_stampa_figura_")
    os.close(fd)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    proc = None
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(script)
        proc = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-WindowStyle",
                "Hidden",
                "-File",
                path,
                "-ImagePath",
                os.path.abspath(png_path),
                "-PdfPath",
                os.path.abspath(pdf_path),
                "-PrinterName",
                printer_name,
            ],
            capture_output=True,
            timeout=60,
            check=False,
            creationflags=flags,
        )
    except Exception as exc:
        logging.debug(f"print_png_to_pdf: {exc}")
        return False
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    return (
        proc is not None
        and proc.returncode == 0
        and os.path.isfile(pdf_path)
        and os.path.getsize(pdf_path) > 32
    )


def print_text_to_printer(
    text: str, printer_name: str, pdf_path: str = "", title: str = "Testo"
) -> bool:
    """Manda il testo alla stampante. Se è «Print to PDF», scrive il file indicato."""
    if not (text or "").strip() or not printer_name:
        return False
    if pdf_path:
        folder = os.path.dirname(pdf_path)
        if not folder or not os.path.isdir(folder):
            return False
    script = r"""
param(
  [string]$TextPath,
  [string]$PdfPath,
  [string]$PrinterName,
  [string]$Title
)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$script:text = [System.IO.File]::ReadAllText($TextPath, [System.Text.Encoding]::UTF8)
$doc = New-Object System.Drawing.Printing.PrintDocument
$doc.PrinterSettings.PrinterName = $PrinterName
$doc.DocumentName = $Title
if ($PdfPath) {
  $doc.PrinterSettings.PrintToFile = $true
  $doc.PrinterSettings.PrintFileName = $PdfPath
}
$doc.PrintController = New-Object System.Drawing.Printing.StandardPrintController
$font = New-Object System.Drawing.Font "Segoe UI", 11
$script:start = 0
$doc.add_PrintPage({
  param($sender, $e)
  $bounds = $e.MarginBounds
  $rect = New-Object System.Drawing.RectangleF $bounds.X, $bounds.Y, $bounds.Width, $bounds.Height
  $fmt = New-Object System.Drawing.StringFormat
  $remaining = $script:text.Substring($script:start)
  $chars = 0
  $lines = 0
  [void]$e.Graphics.MeasureString($remaining, $font, $rect.Size, $fmt, [ref]$chars, [ref]$lines)
  if ($chars -lt 1) { $chars = [Math]::Min(1, $remaining.Length) }
  $chunk = $remaining.Substring(0, [Math]::Min($chars, $remaining.Length))
  $e.Graphics.DrawString($chunk, $font, [System.Drawing.Brushes]::Black, $rect, $fmt)
  $script:start += $chunk.Length
  $e.HasMorePages = $script:start -lt $script:text.Length
})
$doc.Print()
$font.Dispose()
$doc.Dispose()
"""
    fd_script, script_path = tempfile.mkstemp(suffix=".ps1", prefix="rtad_stampa_testo_")
    os.close(fd_script)
    fd_text, text_path = tempfile.mkstemp(suffix=".txt", prefix="rtad_stampa_testo_")
    os.close(fd_text)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    proc = None
    try:
        with open(text_path, "w", encoding="utf-8") as handle:
            handle.write(text)
        with open(script_path, "w", encoding="utf-8") as handle:
            handle.write(script)
        args = [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-WindowStyle",
            "Hidden",
            "-File",
            script_path,
            "-TextPath",
            os.path.abspath(text_path),
            "-PdfPath",
            os.path.abspath(pdf_path) if pdf_path else "",
            "-PrinterName",
            printer_name,
            "-Title",
            title or "Testo",
        ]
        proc = subprocess.run(
            args,
            capture_output=True,
            timeout=60,
            check=False,
            creationflags=flags,
        )
    except Exception as exc:
        logging.debug(f"print_text_to_printer: {exc}")
        return False
    finally:
        for path in (script_path, text_path):
            try:
                os.remove(path)
            except OSError:
                pass
    if proc is None or proc.returncode != 0:
        return False
    if pdf_path:
        return os.path.isfile(pdf_path) and os.path.getsize(pdf_path) > 32
    return True


def show_pdf_page_figure(
    png_path,
    title,
    sentence,
    body,
    speaker,
    on_full=None,
    pdf_path="",
    page=0,
):
    """Finestra della pagina: la figura si vede, il testo disegnato si legge."""
    import wx

    frame = wx.Frame(
        None,
        title=title or "Figura della pagina",
        size=(860, 780),
        style=wx.DEFAULT_FRAME_STYLE,
    )
    panel = wx.Panel(frame)
    vbox = wx.BoxSizer(wx.VERTICAL)
    lbl = wx.StaticText(panel, label=sentence)
    try:
        lbl.SetName("Stato")
        lbl.Wrap(800)
    except Exception:
        pass
    vbox.Add(lbl, 0, wx.ALL | wx.EXPAND, 8)

    scroll = wx.ScrolledWindow(panel, style=wx.VSCROLL | wx.HSCROLL)
    try:
        scroll.SetName("Figura della pagina")
    except Exception:
        pass
    scroll.SetScrollRate(20, 20)
    try:
        img = wx.Image(png_path, wx.BITMAP_TYPE_PNG)
    except Exception:
        img = None
    if img is not None and img.IsOk():
        width, height = img.GetWidth(), img.GetHeight()
        max_w = 800
        if width > max_w and width > 0:
            height = max(1, int(height * max_w / float(width)))
            width = max_w
            img = img.Scale(width, height, wx.IMAGE_QUALITY_HIGH)
        bitmap = wx.StaticBitmap(scroll, bitmap=wx.Bitmap(img))
        try:
            bitmap.SetName("Figura della pagina")
        except Exception:
            pass
        inner = wx.BoxSizer(wx.VERTICAL)
        inner.Add(bitmap, 0, wx.ALL, 4)
        scroll.SetSizer(inner)
        scroll.SetVirtualSize((width + 8, height + 8))
    vbox.Add(scroll, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

    shown = (body or "").strip() or "Nessun testo disegnato in questa pagina."
    box = wx.TextCtrl(panel, value=shown, style=wx.TE_MULTILINE | wx.TE_READONLY)
    try:
        box.SetName("Testo della figura")
    except Exception:
        pass
    vbox.Add(box, 1, wx.EXPAND | wx.ALL, 8)

    handed = {"yes": False}
    if pdf_path and page:
        write_page_figure_sidecar(png_path, pdf_path, int(page))

    def _say(msg):
        try:
            lbl.SetLabel(msg)
            lbl.Wrap(800)
        except Exception:
            pass
        try:
            speaker(msg)
        except Exception:
            pass

    def _dest_folder():
        folder = os.path.dirname(os.path.abspath(pdf_path)) if pdf_path else ""
        if folder and os.path.isdir(folder):
            return folder
        return ""

    def _save_text(_event):
        text = (body or "").strip()
        folder = _dest_folder()
        if not folder or not page:
            _say("La cartella del PDF non c'è più. Il file di partenza resta com'è.")
            return
        if not text:
            _say("Niente da salvare. In questa pagina non c'è testo disegnato.")
            return
        dest = _unique_beside(folder, page_figure_stem(pdf_path, int(page)), ".rtad.txt")
        try:
            with open(dest, "w", encoding="utf-8") as handle:
                handle.write(text)
        except Exception:
            _say("Salvataggio non riuscito. Il file di partenza resta com'è.")
            return
        _say(
            f"Testo salvato: {os.path.basename(dest)}, nella stessa cartella del PDF."
        )

    def _save_image(_event):
        import shutil

        folder = _dest_folder()
        if not folder or not page or not os.path.isfile(png_path):
            _say("La cartella del PDF non c'è più. Il file di partenza resta com'è.")
            return
        dest = _unique_beside(folder, page_figure_stem(pdf_path, int(page)), ".png")
        try:
            shutil.copy2(png_path, dest)
        except Exception:
            _say("Salvataggio non riuscito. Il file di partenza resta com'è.")
            return
        _say(
            f"Immagine salvata: {os.path.basename(dest)}, nella stessa cartella del PDF."
        )

    def _print_text(_event):
        text = (body or "").strip()
        if not text:
            _say("Niente da stampare. In questa pagina non c'è testo disegnato.")
            return
        printer_name = default_printer_name()
        if not printer_name:
            _say("Impossibile stampare. Assicurati di avere una stampante configurata.")
            return
        payload = f"Pagina {int(page)} di {os.path.basename(pdf_path)}\n\n{text}"
        if "pdf" in printer_name.lower():
            folder = _dest_folder()
            if not folder or not page:
                _say("La cartella del PDF non c'è più. Il file di partenza resta com'è.")
                return
            dest = _unique_beside(
                folder, page_figure_stem(pdf_path, int(page)) + "-testo", ".pdf"
            )
            ok = print_text_to_printer(
                payload, printer_name, dest, os.path.basename(dest)
            )
            if ok:
                _say(
                    f"Testo in PDF: {os.path.basename(dest)}, nella stessa cartella del PDF. "
                    "L'editor resta chiuso."
                )
            else:
                _say("Impossibile stampare. Assicurati di avere una stampante configurata.")
            return
        if print_text_to_printer(payload, printer_name, "", "Testo della figura"):
            _say("Testo inviato alla stampante predefinita. L'editor resta chiuso.")
        else:
            _say("Impossibile stampare. Assicurati di avere una stampante configurata.")

    def _print_image(_event):
        if not os.path.isfile(png_path):
            _say("L'immagine non c'è più. Il file di partenza resta com'è.")
            return
        try:
            bitmap = wx.Bitmap(png_path, wx.BITMAP_TYPE_PNG)
        except Exception:
            bitmap = None
        if bitmap is None or not bitmap.IsOk():
            _say("Impossibile stampare. Assicurati di avere una stampante configurata.")
            return
        printer_name = default_printer_name()
        if "pdf" in printer_name.lower():
            folder = _dest_folder()
            if not folder or not page:
                _say("La cartella del PDF non c'è più. Il file di partenza resta com'è.")
                return
            dest = _unique_beside(
                folder, page_figure_stem(pdf_path, int(page)), ".pdf"
            )
            if print_png_to_pdf(png_path, dest, printer_name):
                _say(
                    f"Figura in PDF: {os.path.basename(dest)}, nella stessa cartella del PDF. "
                    "Sul foglio c'è l'immagine."
                )
            else:
                _say("Impossibile stampare. Assicurati di avere una stampante configurata.")
            return

        class _PagePrintout(wx.Printout):
            def __init__(self, image):
                super().__init__(os.path.basename(png_path))
                self.image = image

            def GetPageInfo(self):
                return (1, 1, 1, 1)

            def HasPage(self, page):
                return page == 1

            def OnPrintPage(self, page):
                dc = self.GetDC()
                if dc is None:
                    return False
                width, height = self.image.GetWidth(), self.image.GetHeight()
                area_w, area_h = dc.GetSize()
                if width < 1 or height < 1 or area_w < 1 or area_h < 1:
                    return False
                scale = min(area_w / float(width), area_h / float(height)) * 0.92
                if scale <= 0:
                    return False
                dc.SetUserScale(scale, scale)
                x = int((area_w / scale - width) / 2)
                y = int((area_h / scale - height) / 2)
                dc.DrawBitmap(self.image, x, y, True)
                return True

        try:
            printer = wx.Printer()
            ok = printer.Print(frame, _PagePrintout(bitmap), False)
        except Exception:
            _say("Impossibile stampare. Assicurati di avere una stampante configurata.")
            return
        if not ok:
            try:
                cancelled = printer.GetLastError() != wx.PRINTER_ERROR
            except Exception:
                cancelled = False
            if cancelled:
                _say("Stampa annullata. L'immagine resta com'è.")
            else:
                _say("Impossibile stampare. Assicurati di avere una stampante configurata.")
            return
        _say("Immagine inviata alla stampante predefinita. Paint resta chiuso.")

    def _close(event):
        if not handed["yes"]:
            for path in (png_path, png_path + ".rtad_src.json"):
                try:
                    os.remove(path)
                except OSError:
                    pass
        event.Skip()

    def _key(event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            frame.Close()
            return
        event.Skip()

    row_save = wx.BoxSizer(wx.HORIZONTAL)
    btn_text = wx.Button(panel, label="&Salva testo")
    btn_text.Bind(wx.EVT_BUTTON, _save_text)
    row_save.Add(btn_text, 0, wx.ALL, 5)
    btn_image = wx.Button(panel, label="Salva &immagine")
    btn_image.Bind(wx.EVT_BUTTON, _save_image)
    row_save.Add(btn_image, 0, wx.ALL, 5)
    btn_print_text = wx.Button(panel, label="Stam&pa testo")
    btn_print_text.Bind(wx.EVT_BUTTON, _print_text)
    row_save.Add(btn_print_text, 0, wx.ALL, 5)
    btn_print_image = wx.Button(panel, label="Stampa imma&gine")
    btn_print_image.Bind(wx.EVT_BUTTON, _print_image)
    row_save.Add(btn_print_image, 0, wx.ALL, 5)
    vbox.Add(row_save, 0, wx.ALIGN_CENTER)

    hbox = wx.BoxSizer(wx.HORIZONTAL)
    if callable(on_full):
        btn = wx.Button(panel, label="&Tutto sull'immagine")

        def _full(_event, path=png_path):
            handed["yes"] = True
            on_full(path)

        btn.Bind(wx.EVT_BUTTON, _full)
        hbox.Add(btn, 0, wx.ALL, 5)
    close = wx.Button(panel, label="Chiudi (ESC)")
    close.Bind(wx.EVT_BUTTON, lambda _e: frame.Close())
    hbox.Add(close, 0, wx.ALL, 5)
    vbox.Add(hbox, 0, wx.ALIGN_CENTER | wx.BOTTOM, 4)
    panel.SetSizer(vbox)
    frame.Bind(wx.EVT_CLOSE, _close)
    frame.Bind(wx.EVT_CHAR_HOOK, _key)
    frame.Centre()
    frame.Show()
    frame.Raise()
    box.SetFocus()
    try:
        speaker(sentence)
        text = (body or "").strip()
        if text and len(text) <= 1500:
            speaker(text)
    except Exception:
        pass
    return frame


def _odt_attr(el, local_name: str) -> str:
    for key, value in el.attrib.items():
        if key.rsplit("}", 1)[-1] == local_name:
            return (value or "").strip()
    return ""


def extract_structure_from_odt(file_path: str) -> dict:
    """Titoli (text:h) e link (text:a) da un ODT. Il testo piano c'era già."""
    res = _empty_result("odt")
    try:
        if not file_path or not os.path.isfile(file_path):
            res["message"] = "File non trovato."
            return res
        with open(file_path, "rb") as handle:
            magic = handle.read(4)
        if magic[:2] != b"PK":
            res["message"] = "Questo .odt non è un archivio leggibile."
            return res
        with zipfile.ZipFile(file_path, "r") as zf:
            try:
                info = zf.getinfo("content.xml")
            except KeyError:
                res["message"] = "ODT senza content.xml leggibile."
                return res
            if info.file_size > MAX_DOCX_XML_BYTES:
                res["message"] = "Documento troppo grande per l'analisi struttura."
                return res
            raw = zf.read("content.xml")
        if len(raw) > MAX_DOCX_XML_BYTES:
            raw = raw[:MAX_DOCX_XML_BYTES]
        try:
            tree = ET.fromstring(raw)
        except Exception as exc:
            res["message"] = f"XML ODT non valido: {exc}"
            return res
        outline = []
        links = []
        seen_links: set = set()
        bookmarks: dict[str, dict] = {}
        body_lines = []
        plain_lines = []
        for el in tree.iter():
            tag = _local(el.tag)
            if tag not in ("h", "p"):
                continue
            text = re.sub(r"\s+", " ", "".join(el.itertext())).strip()
            level = None
            if tag == "h":
                try:
                    level = int(_odt_attr(el, "outline-level") or "1")
                except ValueError:
                    level = 1
                if not 1 <= level <= 9:
                    level = 1
            names = []
            for sub in el.iter():
                if _local(sub.tag) not in ("bookmark", "bookmark-start"):
                    continue
                name = _odt_attr(sub, "name")
                if name and name not in names:
                    names.append(name)
            if text and level:
                if len(outline) < MAX_OUTLINE:
                    outline.append(
                        {
                            "level": level,
                            "title": text,
                            "anchor": names[0] if names else "",
                        }
                    )
                body_lines.append(f"[H{level}] {text}")
            elif text:
                body_lines.append(text)
            if text:
                plain_lines.append(text)
                for name in names:
                    if len(bookmarks) < 4000:
                        bookmarks.setdefault(
                            name,
                            {"title": text, "level": int(level or 0)},
                        )
            for sub in el.iter():
                if _local(sub.tag) != "a":
                    continue
                href = _odt_attr(sub, "href")
                link_text = re.sub(r"\s+", " ", "".join(sub.itertext())).strip()
                anchor = ""
                if href.startswith("#"):
                    anchor = unquote(href[1:].strip())
                    href = f"#{anchor}" if anchor else href
                if not link_text and not href:
                    continue
                if not href:
                    href = "(destinazione interna)"
                key = (link_text, href)
                if key in seen_links:
                    continue
                seen_links.add(key)
                if len(links) < MAX_LINKS:
                    links.append(
                        {
                            "text": link_text or href,
                            "href": href,
                            "anchor": anchor,
                        }
                    )
        _resolve_internal_links(links, bookmarks, outline)
        body = "\n".join(body_lines)
        if len(body) > MAX_BODY_CHARS:
            body = body[:MAX_BODY_CHARS] + "\n…"
        plain = "\n".join(plain_lines)
        has_struct = bool(outline or links)
        res.update(
            {
                "ok": True,
                "title": os.path.basename(file_path),
                "outline": outline[:MAX_OUTLINE],
                "links": links[:MAX_LINKS],
                "body": body,
                "plain": plain,
                "has_structure": has_struct,
                "message": (
                    f"ODT: {len(outline)} titoli, {len(links)} link."
                    if has_struct
                    else "ODT senza titoli né link rilevati. Mostro il testo piano."
                ),
            }
        )
        return res
    except Exception as exc:
        logging.debug(f"extract_structure_from_odt: {exc}")
        res["message"] = f"Errore lettura ODT: {exc}"
        return res


def extract_document_structure(file_path: str) -> dict:
    """Facade: struttura DOCX/ODT/EPUB/PDF; altri formati con messaggio onesto."""
    if not file_path or not os.path.isfile(file_path):
        return _empty_result(message="File non trovato.")
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".docx":
        return extract_structure_from_docx(file_path)
    if ext == ".doc":
        res = _empty_result("doc")
        res["message"] = (
            "Il formato .doc (Word vecchio) non espone titoli/link in RTAD. "
            "Salva come .docx oppure apri con Word."
        )
        return res
    if ext == ".epub":
        return extract_structure_from_epub(file_path)
    if ext == ".pdf":
        return extract_structure_from_pdf(file_path)
    if ext == ".odt":
        return extract_structure_from_odt(file_path)
    return _empty_result(
        message="Formato non supportato per la lettura strutturata (DOCX, ODT, EPUB, PDF)."
    )


def format_document_copy(file_path: str, plain_text: str) -> str:
    """Testo da copiare: sommario e link del lettore, poi i capitoli."""
    plain = (plain_text or "").strip()
    ext = os.path.splitext(file_path or "")[1].lower()
    if ext not in (".docx", ".odt", ".epub", ".pdf", ".doc"):
        return plain
    try:
        struct = extract_document_structure(file_path)
    except Exception:
        return plain
    if not struct or not (struct.get("outline") or struct.get("links")):
        return plain
    merged = dict(struct)
    if plain:
        merged["body"] = plain
        merged["plain"] = plain
    report = format_structure_report(merged).strip()
    return report or plain


def format_structure_report(struct: dict) -> str:
    """Testo unico accessibile: messaggio + sommario + link + corpo."""
    if not struct:
        return "Nessun dato."
    lines = []
    msg = (struct.get("message") or "").strip()
    if msg:
        lines.append(msg)
        lines.append("")
    outline = struct.get("outline") or []
    links = struct.get("links") or []
    if outline:
        lines.append("=== Sommario / titoli ===")
        for i, item in enumerate(outline, 1):
            level = int(item.get("level") or 1)
            indent = "  " * max(0, level - 1)
            lines.append(f"{i}. {indent}[H{level}] {item.get('title') or ''}")
        lines.append("")
    if links:
        lines.append("=== Link ===")
        for i, item in enumerate(links, 1):
            dest = item.get("where") or item.get("href") or ""
            lines.append(f"{i}. {item.get('text') or ''} -> {dest}")
        lines.append("")
    body = (struct.get("body") or struct.get("plain") or "").strip()
    if body:
        lines.append("=== Testo ===")
        lines.append(body)
    elif not outline and not links:
        lines.append("(Nessun testo strutturato da mostrare.)")
    return "\n".join(lines).strip()
