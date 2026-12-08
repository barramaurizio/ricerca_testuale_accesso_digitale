# -*- coding: utf-8 -*-
"""Segnalibri di lettura: più punti nel testo di uno stesso documento.

Sono distinti dai Segnalibri di percorso (Ctrl+D), che stanno in settings.json.
Qui il file è reading_marks.json. Per ogni documento se ne tengono quanti se ne
segnano, fino a un tetto. Alla riapertura si torna sull'ultimo usato.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from datetime import datetime

MSG_NONE = "Nessun segnalibro di lettura per questo documento."
MSG_SAVED = "Segnalibro di lettura salvato. Alla riapertura riprendi da questo."
MSG_REMOVED = "Segnalibro di lettura rimosso."
MSG_EMPTY = "Nessun testo su cui segnare il punto di lettura."
MSG_NOFILE = "Segnalibro di lettura disponibile solo su un file salvato."
MSG_RESUMED = "Segnalibro di lettura: ripreso da qui."
MSG_MOVED = "Segnalibro di lettura: il testo è cambiato, ripreso il punto più vicino."
MSG_ALREADY = "Questo punto di lettura c'è già."
MSG_FULL = (
    "Segnalibri di lettura: massimo 100. Eliminane uno per segnarne un altro."
)
HINT = (
    "Punti di lettura: Control+B ne aggiunge uno, quanti ne vuoi. "
    "Control+Shift+B torna all'ultimo. "
    "Nell'elenco, frecce e Invio scelgono un altro. "
    "Elimina punto di lettura toglie quello selezionato. "
    "Non è il Segnalibro Ctrl+D, che salva un percorso."
)

ANCHOR_LEN = 80
PREFIX_LEN = 40
EXCERPT_LEN = 90
MAX_MARKS = 200
MAX_PER_FILE = 100
SAME_SPOT = 15
_STORE_NAME = "reading_marks.json"
NOTICE_MARKS_KEPT = (
    "I punti di lettura c'erano in tutte e due le copie. "
    "Li ho tenuti tutti. Non ne ho cancellato uno."
)
_shared = False


def store_path(config_dir: str) -> str:
    if _shared:
        root = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "RTAD")
        os.makedirs(root, exist_ok=True)
        return os.path.join(root, _STORE_NAME)
    return os.path.join(config_dir, _STORE_NAME)


def _merge_groups(base: dict, extra: dict) -> tuple:
    """Unisce i punti. Se lo stesso punto è diverso, li tiene tutti e due."""
    left = _as_group(base)
    right = _as_group(extra)
    items = [dict(item) for item in left.get("items") or []]
    by_id = {str(item.get("id") or ""): item for item in items}
    conflict = False
    for item in right.get("items") or []:
        if not isinstance(item, dict):
            continue
        ident = str(item.get("id") or "")
        current = by_id.get(ident)
        if current is None:
            items.append(dict(item))
            by_id[ident] = item
            continue
        same = (
            str(current.get("anchor") or "") == str(item.get("anchor") or "")
            and int(current.get("pos") or 0) == int(item.get("pos") or 0)
        )
        if same:
            continue
        copy = dict(item)
        number = len(items) + 1
        copy["id"] = f"{ident}-altra-{number}"
        items.append(copy)
        conflict = True
    resume = str(left.get("resume_id") or "") or str(right.get("resume_id") or "")
    return {"resume_id": resume, "items": items[:MAX_PER_FILE]}, conflict


def enable_shared(local_dir: str) -> list:
    """I punti di lettura vanno nella cartella comune. Le copie diverse restano."""
    global _shared
    notices = []
    local = os.path.join(local_dir or "", _STORE_NAME)
    root = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "RTAD")
    os.makedirs(root, exist_ok=True)
    shared = os.path.join(root, _STORE_NAME)
    _shared = True
    if not os.path.isfile(local):
        return notices
    try:
        if os.path.normcase(os.path.abspath(local)) == os.path.normcase(
            os.path.abspath(shared)
        ):
            return notices
    except Exception:
        pass
    if not os.path.isfile(shared):
        try:
            shutil.copy2(local, shared)
        except Exception:
            pass
        return notices
    try:
        with open(local, "r", encoding="utf-8") as handle:
            extra = json.load(handle)
        with open(shared, "r", encoding="utf-8") as handle:
            base = json.load(handle)
    except Exception:
        return notices
    if not isinstance(base, dict):
        base = {"marks": {}}
    if not isinstance(extra, dict):
        return notices
    marks = dict(base.get("marks") or {})
    conflict = False
    changed = False
    for key, group in (extra.get("marks") or {}).items():
        if key not in marks:
            marks[key] = group
            changed = True
            continue
        merged, clash = _merge_groups(marks[key], group)
        if clash:
            conflict = True
        if merged != _as_group(marks[key]):
            marks[key] = merged
            changed = True
    if conflict:
        notices.append(NOTICE_MARKS_KEPT)
    if changed:
        try:
            _save(root, {"marks": marks})
        except Exception:
            pass
    return notices


def mark_key(file_path: str) -> str:
    raw = (file_path or "").strip()
    if not raw:
        return ""
    try:
        return os.path.normcase(os.path.abspath(raw))
    except Exception:
        return os.path.normcase(raw)


def sentence_with_excerpt(base: str, excerpt: str) -> str:
    excerpt = (excerpt or "").strip()
    if excerpt:
        return f"{base} «{excerpt}»"
    return base


def excerpt_at(text: str, pos: int, limit: int = EXCERPT_LEN) -> str:
    text = text or ""
    if not text:
        return ""
    pos = max(0, min(int(pos or 0), len(text)))
    line_start = text.rfind("\n", 0, pos) + 1
    line_end = text.find("\n", pos)
    if line_end < 0:
        line_end = len(text)
    line = text[line_start:line_end]
    if not line.strip() and pos < len(text):
        line = text[pos : pos + limit]
    line = re.sub(r"\s+", " ", line).strip()
    if len(line) > limit:
        line = line[: limit - 1].rstrip() + "…"
    return line


def _load(config_dir: str) -> dict:
    path = store_path(config_dir)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict) and isinstance(data.get("marks"), dict):
            return data
    except Exception:
        pass
    return {"marks": {}}


def _save(config_dir: str, data: dict) -> None:
    os.makedirs(config_dir, exist_ok=True)
    path = store_path(config_dir)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(tmp, path)


def _stamp(value) -> str:
    if not isinstance(value, dict):
        return ""
    items = value.get("items")
    if isinstance(items, list):
        times = [
            str(item.get("saved") or "")
            for item in items
            if isinstance(item, dict)
        ]
        return max(times) if times else ""
    return str(value.get("saved") or "")


def _trim(marks: dict) -> dict:
    if len(marks) <= MAX_MARKS:
        return marks
    ordered = sorted(marks.items(), key=lambda item: _stamp(item[1]))
    keep = ordered[-MAX_MARKS:]
    return {key: value for key, value in keep}


def _as_group(raw) -> dict:
    """Il formato vecchio era un solo punto. Resta valido e diventa il primo."""
    if not isinstance(raw, dict):
        return {"resume_id": "", "items": []}
    items = raw.get("items")
    if isinstance(items, list):
        clean = []
        for item in items:
            if isinstance(item, dict) and str(item.get("id") or "").strip():
                clean.append(item)
        return {"resume_id": str(raw.get("resume_id") or ""), "items": clean}
    if "pos" in raw or "anchor" in raw:
        item = {
            "id": "1",
            "pos": raw.get("pos") or 0,
            "anchor": raw.get("anchor") or "",
            "prefix": raw.get("prefix") or "",
            "saved": raw.get("saved") or "",
            "excerpt": raw.get("excerpt") or "",
        }
        return {"resume_id": "1", "items": [item]}
    return {"resume_id": "", "items": []}


def get_group(config_dir: str, file_path: str) -> dict:
    key = mark_key(file_path)
    if not key:
        return {"resume_id": "", "items": []}
    return _as_group(_load(config_dir).get("marks", {}).get(key))


def get_mark(config_dir: str, file_path: str):
    """L'ultimo punto usato, per chi riapre il documento."""
    group = get_group(config_dir, file_path)
    items = group.get("items") or []
    if not items:
        return None
    resume = str(group.get("resume_id") or "")
    for item in items:
        if str(item.get("id") or "") == resume:
            return item
    return items[-1]


def _next_id(items) -> str:
    nums = []
    for item in items:
        try:
            nums.append(int(item.get("id")))
        except (TypeError, ValueError):
            continue
    return str((max(nums) if nums else 0) + 1)


def _same_spot(text: str, pos: int, item: dict) -> bool:
    found, kind = resolve_mark(text, item)
    if kind == "empty":
        return False
    left = excerpt_at(text, found)
    right = excerpt_at(text, pos)
    if left and left == right:
        return True
    return abs(int(found) - int(pos)) <= SAME_SPOT


def _write_group(config_dir: str, file_path: str, group: dict) -> None:
    key = mark_key(file_path)
    if not key:
        raise ValueError("Percorso vuoto")
    data = _load(config_dir)
    marks = data.setdefault("marks", {})
    if group.get("items"):
        marks[key] = {
            "resume_id": str(group.get("resume_id") or ""),
            "items": list(group.get("items") or []),
        }
    elif key in marks:
        del marks[key]
    data["marks"] = _trim(marks)
    _save(config_dir, data)


def _copy_group(group: dict) -> dict:
    base = _as_group(group)
    return {
        "resume_id": str(base.get("resume_id") or ""),
        "items": [dict(item) for item in base.get("items") or []],
    }


def add_to_group(group: dict, text: str, pos: int) -> dict:
    """Come add_mark, sul gruppo in memoria. Non scrive il file dei punti."""
    group = _copy_group(group)
    text = text or ""
    pos = max(0, min(int(pos or 0), len(text)))
    items = group["items"]
    for item in items:
        if _same_spot(text, pos, item):
            group["resume_id"] = str(item.get("id") or "")
            return {
                "status": "already",
                "item": item,
                "total": len(items),
                "group": group,
            }
    if len(items) >= MAX_PER_FILE:
        return {"status": "full", "item": None, "total": len(items), "group": group}
    record = {
        "id": _next_id(items),
        "pos": pos,
        "anchor": text[pos : pos + ANCHOR_LEN],
        "prefix": text[max(0, pos - PREFIX_LEN) : pos],
        "saved": datetime.now().isoformat(timespec="seconds"),
        "excerpt": excerpt_at(text, pos),
    }
    items.append(record)
    group["resume_id"] = record["id"]
    return {"status": "added", "item": record, "total": len(items), "group": group}


def delete_from_group(group: dict, item_id: str) -> dict:
    """Toglie un punto dal gruppo in memoria. remaining -1 se non c'era."""
    group = _copy_group(group)
    items = group["items"]
    target = None
    kept = []
    for item in items:
        if str(item.get("id") or "") == str(item_id or ""):
            target = item
        else:
            kept.append(item)
    if target is None:
        return {"remaining": -1, "group": group, "excerpt": ""}
    resume = str(group.get("resume_id") or "")
    if resume == str(item_id or "") or resume not in {
        str(item.get("id") or "") for item in kept
    }:
        resume = ""
        if kept:
            try:
                origin = int(target.get("pos") or 0)
            except (TypeError, ValueError):
                origin = 0
            nearest = min(
                kept,
                key=lambda item: abs(int(item.get("pos") or 0) - origin),
            )
            resume = str(nearest.get("id") or "")
    group["items"] = kept
    group["resume_id"] = resume
    return {
        "remaining": len(kept),
        "group": group,
        "excerpt": str(target.get("excerpt") or ""),
    }


def touch_group(group: dict, item_id: str) -> dict:
    group = _copy_group(group)
    wanted = str(item_id or "")
    if any(str(item.get("id") or "") == wanted for item in group["items"]):
        group["resume_id"] = wanted
    return group


def add_mark(config_dir: str, file_path: str, text: str, pos: int) -> dict:
    key = mark_key(file_path)
    if not key:
        raise ValueError("Percorso vuoto")
    result = add_to_group(get_group(config_dir, file_path), text, pos)
    if result.get("status") != "full":
        _write_group(config_dir, file_path, result["group"])
    return {
        "status": result.get("status"),
        "item": result.get("item"),
        "total": result.get("total"),
    }


def write_group_marks(config_dir: str, file_path: str, group: dict, text: str) -> int:
    """Scrive sul file i punti tenuti in memoria. Ritorna quanti ce ne sono dopo."""
    base = _as_group(group)
    resume = str(base.get("resume_id") or "")
    mapped = {}
    for item in base.get("items") or []:
        pos, _kind = resolve_mark(text or "", item)
        result = add_mark(config_dir, file_path, text or "", pos)
        if result.get("status") == "full":
            break
        got = result.get("item") or {}
        mapped[str(item.get("id") or "")] = str(got.get("id") or "")
    new_resume = mapped.get(resume) or ""
    if new_resume:
        touch_resume(config_dir, file_path, new_resume)
    return len(get_group(config_dir, file_path).get("items") or [])


def put_mark(config_dir: str, file_path: str, text: str, pos: int) -> dict:
    result = add_mark(config_dir, file_path, text, pos)
    if result.get("item"):
        return result["item"]
    raise ValueError(result.get("status") or "full")


def delete_item(config_dir: str, file_path: str, item_id: str) -> int:
    """Toglie un punto. Ritorna quanti ne restano, oppure -1 se non c'era."""
    result = delete_from_group(get_group(config_dir, file_path), item_id)
    if result["remaining"] < 0:
        return -1
    _write_group(config_dir, file_path, result["group"])
    return result["remaining"]


def delete_mark(config_dir: str, file_path: str) -> bool:
    key = mark_key(file_path)
    if not key:
        return False
    data = _load(config_dir)
    marks = data.get("marks") or {}
    if key not in marks:
        return False
    del marks[key]
    data["marks"] = marks
    _save(config_dir, data)
    return True


def touch_resume(config_dir: str, file_path: str, item_id: str) -> bool:
    group = get_group(config_dir, file_path)
    wanted = str(item_id or "")
    if not any(str(item.get("id") or "") == wanted for item in group.get("items") or []):
        return False
    _write_group(config_dir, file_path, touch_group(group, item_id))
    return True


def resolve_mark(text: str, mark: dict):
    """Ritorna (posizione, esito). Esito: exact, found, nearest, empty."""
    text = text or ""
    if not text or not isinstance(mark, dict):
        return 0, "empty"
    try:
        pos = int(mark.get("pos") or 0)
    except (TypeError, ValueError):
        pos = 0
    anchor = str(mark.get("anchor") or "")
    prefix = str(mark.get("prefix") or "")
    length = len(text)
    if not anchor:
        return max(0, min(pos, length)), "exact"
    if 0 <= pos <= length and text[pos : pos + len(anchor)] == anchor:
        return pos, "exact"
    hits = []
    start = 0
    while len(hits) < 12:
        found = text.find(anchor, start)
        if found < 0:
            break
        hits.append(found)
        start = found + 1
    if hits:
        if prefix:
            for found in hits:
                before = text[max(0, found - len(prefix)) : found]
                if before == prefix:
                    return found, "found"
        if len(hits) == 1:
            return hits[0], "found"
        return min(hits, key=lambda found: abs(found - pos)), "found"
    return max(0, min(pos, length)), "nearest"


def describe_items(text: str, group: dict) -> list:
    """Punti in ordine di lettura, dal primo nel testo all'ultimo."""
    rows = []
    for item in (group or {}).get("items") or []:
        if not isinstance(item, dict):
            continue
        pos, kind = resolve_mark(text, item)
        excerpt = excerpt_at(text, pos) if text else str(item.get("excerpt") or "")
        rows.append(
            {
                "id": str(item.get("id") or ""),
                "pos": pos,
                "kind": kind,
                "excerpt": excerpt,
                "saved": str(item.get("saved") or ""),
            }
        )
    rows.sort(key=lambda row: (int(row["pos"]), row["id"]))
    resume = str((group or {}).get("resume_id") or "")
    total = len(rows)
    for index, row in enumerate(rows, 1):
        row["index"] = index
        row["total"] = total
        row["resume"] = row["id"] == resume
        shown = row["excerpt"] or "Punto di lettura"
        row["label"] = f"{index}. {shown}"
    return rows


def resume_sentence(kind: str, text: str, pos: int, index: int = 1, total: int = 1) -> str:
    if kind == "empty":
        return MSG_NONE
    if int(total or 1) > 1:
        if kind == "nearest":
            base = (
                f"Segnalibro di lettura {int(index)} di {int(total)}: "
                "il testo è cambiato, ripreso il punto più vicino."
            )
        else:
            base = f"Segnalibro di lettura {int(index)} di {int(total)}: ripreso da qui."
    else:
        base = MSG_MOVED if kind == "nearest" else MSG_RESUMED
    return sentence_with_excerpt(base, excerpt_at(text, pos))


def saved_sentence(total: int, excerpt: str, already: bool = False) -> str:
    total = int(total or 0)
    if already:
        base = MSG_ALREADY if total <= 1 else f"{MSG_ALREADY} Sono {total}."
        return sentence_with_excerpt(base, excerpt)
    if total <= 1:
        return sentence_with_excerpt(MSG_SAVED, excerpt)
    base = (
        f"Segnalibro di lettura salvato. Sono {total}. "
        "Alla riapertura riprendi da questo."
    )
    return sentence_with_excerpt(base, excerpt)


def removed_sentence(remaining: int, excerpt: str = "") -> str:
    remaining = int(remaining or 0)
    if remaining <= 0:
        return MSG_REMOVED
    base = f"{MSG_REMOVED} Ne restano {remaining}."
    return sentence_with_excerpt(base, excerpt)
