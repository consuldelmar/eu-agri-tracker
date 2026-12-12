"""Short feed for El Parte (the daily digest): what moved in the tracker in the last days and what is
coming up. Written to _site/parte.md (for reading with a web fetch) and _site/data/parte.json.

Kept small on purpose (a few KB): El Parte reads it every weekday morning.
"""

from __future__ import annotations

import os
import re

from .common import days_ago, now_iso, today

DAYS_BACK = 4          # covers Friday morning to Monday morning
DAYS_AHEAD = 14
MAX_FILES = 25

# Calendar bodies worth a line even when no tracked file is on the agenda
KEY_BODIES = ("AGRIFISH", "Comisión AGRI", "Comisión PECH", "Comité Especial de Agricultura")


def _keep(change: dict) -> bool:
    imp = change.get("importance")
    if imp == "high":
        return True
    if imp != "normal":
        return False
    if change.get("kind") == "people":
        # Only a new or changed lead rapporteur; opinion/shadow reshuffles and group "?" flaps are noise
        text = change.get("text", "")
        return text.startswith("Ponente:") and "?" not in text
    return True


def _date_from_ts(ts: str) -> str:
    return (ts or "")[:10]


def build(records: dict, calendar: list, changes_log: list, site_url: str) -> tuple[dict, str]:
    since = days_ago(DAYS_BACK)
    until = days_ago(-DAYS_AHEAD)
    by_ref = {r["ref"]: r for r in records.values()}

    groups: dict[str, dict] = {}
    for c in changes_log:
        seen = c.get("seen") or c.get("date") or ""
        if seen < since or not _keep(c):
            continue
        ref = c.get("ref") or ""
        rec = by_ref.get(ref)
        if ref and not rec:
            continue
        g = groups.setdefault(ref, {
            "ref": ref,
            "title": (rec or {}).get("title") or (rec or {}).get("title_en") or "",
            "stage": ((rec or {}).get("progress") or {}).get("current_label") or (rec or {}).get("stage") or "",
            "tags": (rec or {}).get("tags", []),
            "followed": bool((rec or {}).get("followed")),
            "tracker_url": f"{site_url}#/expediente/{rec['id']}" if rec and site_url else "",
            "high": False,
            "last_seen": "",
            "changes": [],
        })
        g["high"] = g["high"] or c.get("importance") == "high"
        g["last_seen"] = max(g["last_seen"], seen)
        line = {"seen": seen, "importance": c.get("importance"), "text": re.sub(r"\s+", " ", c.get("text", "")),
                "url": c.get("url", "")}
        if line["text"] not in {x["text"] for x in g["changes"]}:
            g["changes"].append(line)

    # Followed first, then important, newest first within each group (two stable sorts)
    files = sorted(groups.values(), key=lambda g: g["last_seen"], reverse=True)
    files = sorted(files, key=lambda g: (not g["followed"], not g["high"]))[:MAX_FILES]
    for g in files:
        g["changes"] = sorted(g["changes"], key=lambda x: x["seen"], reverse=True)[:6]

    upcoming = []
    for e in sorted(calendar, key=lambda e: (e.get("date") or "", e.get("body", ""))):
        d = e.get("date") or ""
        if not (today() <= d <= until):
            continue
        refs = [r for r in e.get("refs", []) if r in by_ref]
        if not refs and not any(k in e.get("body", "") for k in KEY_BODIES):
            continue
        upcoming.append({"date": d, "body": e.get("body", ""), "title": e.get("title", ""),
                         "url": e.get("url", ""),
                         "files": [{"ref": r, "title": by_ref[r].get("title", "")} for r in refs][:8]})

    data = {"generated": now_iso(), "window": {"from": since, "to": today()}, "files": files,
            "upcoming": upcoming, "tracker": site_url}
    return data, _markdown(data)


def _markdown(d: dict) -> str:
    out = [
        "# EU Agri Tracker — resumen para El Parte",
        "",
        f"Generado: {d['generated']} (UTC). Cambios vistos desde {d['window']['from']}. "
        f"Web: {d['tracker']}",
        "",
        "Datos públicos del Parlamento Europeo y del Consejo, recogidos automáticamente. "
        "Cada línea lleva el enlace al documento original.",
        "",
        "## Cambios recientes por expediente",
        "",
    ]
    if not d["files"]:
        out.append("Sin cambios relevantes en estos días.")
    for g in d["files"]:
        marks = []
        if g["followed"]:
            marks.append("SEGUIDO")
        if g["high"]:
            marks.append("IMPORTANTE")
        head = f"### {g['ref']} — {g['title']}"
        out.append(head + (f" [{', '.join(marks)}]" if marks else ""))
        meta = []
        if g["stage"]:
            meta.append(f"Etapa: {g['stage']}")
        if g["tags"]:
            meta.append("Etiquetas: " + ", ".join(g["tags"]))
        if g["tracker_url"]:
            meta.append(f"Ficha: {g['tracker_url']}")
        if meta:
            out.append(" · ".join(meta))
        for c in g["changes"]:
            link = f" — {c['url']}" if c["url"] else ""
            out.append(f"- {c['seen']}: {c['text']}{link}")
        out.append("")
    out += ["## Próximos 14 días", ""]
    if not d["upcoming"]:
        out.append("Nada anunciado.")
    for e in d["upcoming"]:
        files = "; ".join(f"{f['ref']} ({f['title']})" for f in e["files"])
        link = f" — {e['url']}" if e["url"] else ""
        out.append(f"- {e['date']} · {e['body']}: {e['title']}{link}" + (f". Expedientes: {files}" if files else ""))
    out.append("")
    return "\n".join(out)


def write(out_dir: str, records: dict, calendar: list, changes_log: list, site_url: str) -> None:
    import json
    data, md = build(records, calendar, changes_log, site_url)
    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    with open(os.path.join(out_dir, "data", "parte.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(out_dir, "parte.md"), "w", encoding="utf-8") as fh:
        fh.write(md)
