#!/usr/bin/env python3
"""Token-Verbrauch je Tag und Ticket, alle Projekte dieses Rechners (#1249; Regeln, kein Modell).

Baut auf token_report.load auf (gleiche Zaehlung: je message.id einmal, Teilagenten inklusive).
Einheit "gew." = gewichtete Eingabe-Token: input x1, cache_create x1,25, cache_read x0,1,
output x5 (wie in der Analyse #1112). Je Tag: gew. Summe, Anteile Opus/Teilagenten/
Cache-Lesen, Sitzungen, Sitzungen ueber der Lang-Schwelle (Kontext-Richtwert), Anteil der Hauptsitzungen mit ueber 160k Kontext (#1766). Je Ticket
(Marke aus token_report) die gew. Summe. Mit --geliefert N: Tag-Summe geteilt durch N
geschlossene Tickets = gew. je geliefertem Ticket. Mit --log DATEI: Tageszeilen als JSONL
anhaengen (Vorher/Nachher). Nur Standardbibliothek.

Aufruf: python3 token_tag.py [--tage 7] [--geliefert N] [--log DATEI] [--md] [PFAD ...]
PFAD = Projektordner (Default: alle unter ~/.claude/projects).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

_spec = importlib.util.spec_from_file_location("token_report", Path(__file__).with_name("token_report.py"))
tr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tr)

LANG = 150  # Modellaufrufe je Hauptsitzung (ohne `<synthetic>`); darueber = "lange Sitzung" (Richtwert: frisch ab ~40 % Kontext)


GROSS = 160_000  # Kontext je Anfrage (input + cache_create + cache_read), Messgroesse #1766


def gew(c) -> float:
    return c["input"] + 1.25 * c["cache_create"] + 0.1 * c["cache_read"] + 5 * c["output"]


def je_tag(records: list[dict], tage: int | None = None) -> dict:
    """{'YYYY-MM-DD' (Ortszeit): Kennzahlen}"""
    days: dict = defaultdict(lambda: {"gew": 0.0, "opus": 0.0, "agent": 0.0, "cr": 0.0,
                                       "sessions": set(), "msgs": Counter(), "ctx": Counter()})
    for r in records:
        d = r["ts"].astimezone().date().isoformat()
        v, w = days[d], gew(r)
        v["gew"] += w
        v["opus"] += w if "opus" in r["model"] else 0
        v["agent"] += w if r["actor"] != "main" else 0
        v["cr"] += 0.1 * r["cache_read"]
        v["sessions"].add(r["session"])
        # `<synthetic>` = Eintrag ohne Modellaufruf (z. B. Werkzeugaufrufe im REPL), kein Kontext (#1582)
        if r["actor"] == "main" and r["model"] != "<synthetic>":
            v["msgs"][r["session"]] += 1
            kontext = r["input"] + r["cache_create"] + r["cache_read"]
            v["ctx"][r["session"]] = max(v["ctx"][r["session"]], kontext)
    keep = sorted(days)[-tage:] if tage else sorted(days)
    out = {}
    for d in keep:
        v = days[d]
        t = v["gew"] or 1
        out[d] = {"gew": round(v["gew"]), "opus": round(v["opus"] / t, 3),
                  "agent": round(v["agent"] / t, 3), "cache_read": round(v["cr"] / t, 3),
                  "sitzungen": len(v["sessions"]),
                  "lang": sum(1 for n in v["msgs"].values() if n >= LANG),
                  "ueber160k": round(sum(c > GROSS for c in v["ctx"].values())
                                     / max(len(v["ctx"]), 1), 3)}
    return out


def render(tage: dict, issues: dict, geliefert: int | None, md: bool) -> str:
    pct = lambda x: f"{x * 100:.0f} %"
    head = ["Tag", "gew. (Mio)", "Opus", "Teilagenten", "Cache-Lesen", "Sitzungen", f"lang (>={LANG})", "Kontext >160k"]
    rows = [[d, f"{v['gew'] / 1e6:.1f}", pct(v["opus"]), pct(v["agent"]), pct(v["cache_read"]),
             str(v["sitzungen"]), str(v["lang"]), pct(v["ueber160k"])] for d, v in tage.items()]
    top = sorted(((k, gew(c)) for k, c in issues.items()), key=lambda x: -x[1])[:10]
    lines = _tab(head, rows, md) + [""] + _tab(["Ticket", "gew. (Mio)"],
                                                [[k, f"{w / 1e6:.2f}"] for k, w in top], md)
    if geliefert:
        last = list(tage.values())[-1]["gew"] if tage else 0
        lines += ["", f"Letzter Tag: {last / 1e6:.1f} Mio gew. / {geliefert} geliefert = "
                      f"{last / geliefert / 1e6:.2f} Mio je Ticket"]
    return "\n".join(lines) + "\n"


def _tab(head, rows, md):
    if md:
        return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + \
               ["| " + " | ".join(r) + " |" for r in rows]
    return ["  ".join(head)] + ["  ".join(r) for r in rows]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--tage", type=int, default=7)
    ap.add_argument("--geliefert", type=int)
    ap.add_argument("--log")
    ap.add_argument("--md", action="store_true")
    a = ap.parse_args(argv)
    dirs = [Path(p) for p in a.paths] or sorted(p for p in (Path.home() / ".claude/projects").iterdir() if p.is_dir())
    recs = tr.load(dirs)
    since = datetime.now(timezone.utc) - timedelta(days=a.tage)
    recs = [r for r in recs if r["ts"] >= since]
    tage = je_tag(recs)
    issues = tr.collect_issues(dirs, since=since)
    sys.stdout.write(render(tage, issues, a.geliefert, a.md))
    if a.log:
        with open(a.log, "a", encoding="utf-8") as fh:
            for d, v in tage.items():
                fh.write(json.dumps({"tag": d, **v}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
