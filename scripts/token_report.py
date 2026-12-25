#!/usr/bin/env python3
"""Tokenverbrauch je Workflow-Phase und Akteur (eigenstaendiges Werkzeug, KEIN Hook/Gate).

Quelle sind die Claude-Code-Transcripts unter ~/.claude/projects/<projekt>/:
Hauptsitzungen als <sessionId>.jsonl, Subagenten als
<sessionId>/subagents/agent-*.jsonl mit Nachbardatei agent-*.meta.json (agentType).

Gezaehlt werden assistant-Zeilen; je message.id nur einmal, ueber alle Dateien hinweg
(Streaming-Duplikate und fortgesetzte Sitzungen, es gilt die Zeile mit dem hoechsten
output_tokens). Phasen (#792) stammen aus dem `phase_log` der Workflow-Zustaende
(`--workflows`, s. u.): jede Nachricht (auch von Subagenten) faellt per Zeitstempel in
die Phase des Issues ihrer (Eltern-)Sitzung (vor dem ersten Eintrag: "vor-workflow").
`entered_at` ohne Zeitzone gilt als Lokalzeit des Rechners (so schreibt es workflow.py).
Hat das Issue keinen Zustand, gilt der Bash-Aufruf `workflow.py phase phaseN_...` der
Hauptsitzung; ohne solchen heisst die Zeile "ohne Workflow" (keine Vorarbeit).

Je Issue (#738): Marken aus der Hauptsitzung (`start|claim --issue N`,
`start|switch <wort>-N-...` und `find N` nur direkt nach `workflow.py` oder
`$WF`/`${WF}` (#745), Zweigwechsel auf `<wort>-N-...`/`...issue-N`,
Uebergabe-Auftrag „Bitte den laufenden Workflow `<name>` [für Issue #N] …“ als
Nutzer-Nachricht (#802, Nachfolge-Sitzung von `workflow.py handoff`);
release-/v-Zweige nicht). Kommandoteile mit fremdem Repo (`--repo X`, `--repo=X`,
`-R X`) liefern weder Marke noch Rueckfall (#745). Jede Nachricht gehoert zum Issue
der letzten Marke davor (vor der ersten Marke: erstes Issue). Sitzungen ohne Marke:
meistgelesenes `gh issue view N` (Anteil dieser Rueckfall-Zuordnung steht als Zeile
unter "Je Issue", #745), sonst Zeile "nicht zuordenbar" mit Prozentanteil.
Spalte "Weg" (#781): Direkt, Fast, Direkt→Fast oder Voll aus den Workflow-Zustaenden
(`--workflows DIR`, mehrfach; Default `.claude/workflows` samt `_archive`), sonst "–".
--baseline N,N,... nennt Median und Maximum der Neu-Tokens dieser Issues; Issues
ohne Messdaten werden genannt, nicht als 0 gerechnet. Nur ASCII-Ziffern
(optional mit `#`); alles andere bricht mit Exit 2 ab (#745).

Grundgesamtheit (#745): nur Sitzungen dieses Rechners. Cloud-Sitzungen legen ihre
Protokolle nicht hier ab und fehlen; Vorher/Nachher bleibt vergleichbar, solange
beide Messungen auf demselben Rechner laufen.

Aufruf:
    python3 token_report.py [PFAD ...] [--branch NAME] [--since ISO] [--until ISO] [--md]
                            [--baseline N,N,...] [--workflows DIR]

PFAD = Projektordner (Default: alle unter ~/.claude/projects mit 'agent-os-openspec'
im Namen). "Neu-Tokens" = input + cache_create + output; cache_read steht separat,
weil er billig ist. Nur Standardbibliothek.
"""
from __future__ import annotations

import argparse
import bisect
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

PRE = "vor-workflow"
NO_WORKFLOW = "ohne Workflow"
_PHASE = re.compile(r"workflow\.py\s+phase\s+(phase\d\w*)")
COLS = ("msgs", "input", "cache_create", "cache_read", "output")
_USAGE = {"input": "input_tokens", "cache_create": "cache_creation_input_tokens",
          "cache_read": "cache_read_input_tokens", "output": "output_tokens"}


def parse_ts(value) -> datetime | None:
    try:
        ts = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)


def parse_local_ts(value) -> datetime | None:
    """`entered_at` aus phase_log: naiv = Lokalzeit (wie workflow.py schreibt), Ergebnis UTC."""
    try:
        ts = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return (ts if ts.tzinfo else ts.astimezone()).astimezone(timezone.utc)


def _num(value) -> int:
    return value if isinstance(value, int) else 0


UNKNOWN_MODEL = "unbekannt"


def _read_file(path: Path) -> dict[str, dict]:
    """Assistant-Zeilen einer Datei, je message.id die mit dem hoechsten output."""
    best: dict[str, dict] = {}
    pending: list = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for n, line in enumerate(fh):
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict) and row.get("type") == "user":
                pending += _handoff_issues(row)
                continue
            if not isinstance(row, dict) or row.get("type") != "assistant":
                continue
            msg = row.get("message") if isinstance(row.get("message"), dict) else {}
            ts = parse_ts(row.get("timestamp"))
            if ts is None:
                continue
            usage = msg.get("usage") if isinstance(msg.get("usage"), dict) else {}
            rec = {k: _num(usage.get(v)) for k, v in _USAGE.items()}
            content = msg.get("content") if isinstance(msg.get("content"), list) else []
            model = msg.get("model")
            rec.update(ts=ts, branch=row.get("gitBranch") or "",
                       model=model if isinstance(model, str) and model else UNKNOWN_MODEL,
                       commands=[
                str((b.get("input") or {}).get("command", "")) for b in content
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Bash"])
            rec["prompt_issues"], pending = pending, []
            key = msg.get("id") or f"_line:{path}:{n}"
            if key in best:
                rec["prompt_issues"] = best[key]["prompt_issues"] + rec["prompt_issues"]
            if key not in best or rec["output"] > best[key]["output"]:
                best[key] = rec
            else:
                best[key]["prompt_issues"] = rec["prompt_issues"]
    return best


def _handoff_issues(row: dict) -> list[str]:
    """Issue-Marke aus einem Uebergabe-Auftrag am Anfang einer Nutzer-Nachricht (#802)."""
    msg = row.get("message") if isinstance(row.get("message"), dict) else {}
    content = msg.get("content")
    if isinstance(content, list):
        content = "\n".join(b.get("text", "") for b in content
                            if isinstance(b, dict) and b.get("type") == "text"
                            and isinstance(b.get("text"), str))
    m = _HANDOFF.match(content.lstrip()) if isinstance(content, str) else None
    if not m:
        return []
    num = m.group(2) or _name_issue(m.group(1))
    return [f"#{int(num)}"] if num else []


def _actor(path: Path) -> str:
    try:
        meta = json.loads(path.with_name(path.stem + ".meta.json").read_text(encoding="utf-8"))
        return str(meta.get("agentType") or "subagent")
    except (OSError, ValueError, AttributeError):
        return "subagent"


def load(dirs: list[Path]) -> list[dict]:
    """Alle Nachrichten mit session (Hauptsitzung bzw. Elternsitzung) und actor.

    Je message.id ueber alle Dateien und Ordner ein Datensatz (hoechstes output,
    bei Gleichstand der zuerst eingelesene); er behaelt session/actor seiner Datei."""
    best: dict[str, dict] = {}
    for d in dirs:
        for path in sorted(Path(d).rglob("*.jsonl")):
            sub = path.parent.name == "subagents"
            session = path.parent.parent.name if sub else path.stem
            actor = _actor(path) if sub else "main"
            for key, rec in _read_file(path).items():
                if key not in best or rec["output"] > best[key]["output"]:
                    rec.update(session=(str(d), session), actor=actor)
                    best[key] = rec
    return list(best.values())


def phase_index(records: list[dict]) -> dict:
    """Je Hauptsitzung sortierte Phasenwechsel [(ts, phase), ...]."""
    marks = defaultdict(list)
    for rec in records:
        if rec["actor"] != "main":
            continue
        for cmd in rec["commands"]:
            for phase in _PHASE.findall(cmd):
                marks[rec["session"]].append((rec["ts"], phase))
    return {s: sorted(m) for s, m in marks.items()}


def phase_of(index: dict, session, ts: datetime) -> str:
    marks = index.get(session, [])
    pos = bisect.bisect_right([m[0] for m in marks], ts)
    return marks[pos - 1][1] if pos else PRE


def _filtered(records: list[dict], branch=None, since=None, until=None) -> list[dict]:
    """Nachrichten im Filter (Zweig der Elternsitzung fuer Teilagenten ohne Zweig)."""
    parent_branch = {}
    for rec in records:
        if rec["actor"] == "main" and rec["branch"]:
            parent_branch.setdefault(rec["session"], rec["branch"])
    out = []
    for rec in records:
        eff = rec["branch"] or parent_branch.get(rec["session"], "")
        if (branch and eff != branch) or (since and rec["ts"] < since) or (until and rec["ts"] > until):
            continue
        out.append(rec)
    return out


def collect(dirs, branch=None, since=None, until=None, workflow_dirs=None) -> dict:
    """Aggregat {(phase, actor): Counter(msgs, input, cache_create, cache_read, output)}.

    Mit workflow_dirs (#792): Phase aus dem phase_log des Issues der Nachricht; ohne
    Phasenverlauf Rueckfall auf die Kommandotext-Erkennung, dort heisst "vor-workflow"
    dann "ohne Workflow". Ohne workflow_dirs das bisherige Ergebnis."""
    records = load([Path(d) for d in dirs])
    index = phase_index(records)
    logs = phase_log_index(workflow_dirs) if workflow_dirs is not None else None
    issues = _issue_index_full(records)[0] if logs is not None else None
    agg: dict = defaultdict(Counter)
    for rec in _filtered(records, branch, since, until):
        phase = phase_of(index, rec["session"], rec["ts"])
        if logs is not None:
            phase = _logged_phase(logs, issue_of(issues, rec["session"], rec["ts"]), rec["ts"], phase)
        c = agg[(phase, rec["actor"])]
        c["msgs"] += 1
        for k in _USAGE:
            c[k] += rec[k]
    return dict(agg)


def collect_models(dirs, branch=None, since=None, until=None) -> dict:
    """Aggregat je Modell (#759): {message.model: Counter}, fehlendes Modell "unbekannt"."""
    agg: dict = defaultdict(Counter)
    for rec in _filtered(load([Path(d) for d in dirs]), branch, since, until):
        c = agg[rec.get("model") or UNKNOWN_MODEL]
        c["msgs"] += 1
        for k in _USAGE:
            c[k] += rec[k]
    return dict(agg)


UNASSIGNED = "nicht zuordenbar"
# Marken (#738): `--issue N` bei start|claim ohne Praefix; start|switch|find nur
# direkt nach `workflow.py` oder `$WF`/`${WF}` (#745, sonst trifft `systemctl start`).
_ISSUE_FLAG = re.compile(r"\b(?:start|claim)\b[^\n;&|]*?--issue(?:=|\s+)#?(\d+)")
_WF_PREFIX = r"(?:workflow\.py|\$(?:WF\b|\{WF\}))[\"']?\s+"
_WF_NAME = re.compile(_WF_PREFIX + r"(?:start|switch)\s+[\"']?[A-Za-z]+-(\d+)(?=[-\s\"']|$)")
_FIND = re.compile(_WF_PREFIX + r"find\s+#?(\d+)(?![\w.-])")
_FOREIGN_REPO = re.compile(r"(?<!\S)(?:--repo|-R)(?:=|\s+)\S")
_SEGMENT = re.compile(r"[^\n;&|]+")
_HANDOFF = re.compile(r"Bitte den laufenden Workflow `([^`\n]+)`(?: für Issue #(\d+))?")
_GH_VIEW = re.compile(r"\bgh\s+issue\s+view\s+#?(\d+)")
_BRANCH_WORD = re.compile(r"^[A-Za-z]+-(\d+)(?:-|$)")
_BRANCH_ISSUE = re.compile(r"issue-(\d+)$")


def _branch_issue(branch: str) -> str | None:
    if not branch or branch.startswith("release") or re.match(r"v\d", branch):
        return None
    m = _BRANCH_WORD.match(branch) or _BRANCH_ISSUE.search(branch)
    return f"#{m.group(1)}" if m else None


def _own_segments(cmd: str) -> list[str]:
    """Kommandoteile (getrennt an ; & | Zeilenumbruch) ohne fremdes Repo (#745)."""
    return [s for s in _SEGMENT.findall(cmd) if not _FOREIGN_REPO.search(s)]


def _command_issues(cmd: str) -> list[str]:
    """Issue-Marken eines Bash-Kommandos in Textreihenfolge."""
    labels = []
    for seg in _own_segments(cmd):
        hits = []
        for pat in (_ISSUE_FLAG, _WF_NAME, _FIND):
            hits += [(m.start(), f"#{m.group(1)}") for m in pat.finditer(seg)]
        labels += [label for _, label in sorted(hits)]
    return labels


def issue_index(records: list[dict]) -> dict:
    """Je Hauptsitzung sortierte Issue-Marken [(ts, '#N'), ...]; ohne Marke der
    Rueckfall auf das meistgelesene `gh issue view N` (Gleichstand: zuerst gelesen)."""
    return _issue_index_full(records)[0]


def _issue_index_full(records: list[dict]) -> tuple[dict, set]:
    """Wie issue_index, dazu die Menge der per Rueckfall zugeordneten Sitzungen (#745)."""
    fallback = set()
    mains = defaultdict(list)
    for rec in records:
        if rec["actor"] == "main":
            mains[rec["session"]].append(rec)
    index = {}
    for session, recs in mains.items():
        recs.sort(key=lambda r: r["ts"])
        marks, last_branch, views = [], None, []
        for rec in recs:
            if rec["branch"] and rec["branch"] != last_branch:
                last_branch = rec["branch"]
                label = _branch_issue(rec["branch"])
                if label:
                    marks.append((rec["ts"], label))
            marks += [(rec["ts"], label) for label in rec.get("prompt_issues", [])]
            for cmd in rec["commands"]:
                marks += [(rec["ts"], label) for label in _command_issues(cmd)]
                views += [f"#{n}" for seg in _own_segments(cmd) for n in _GH_VIEW.findall(seg)]
        if not marks and views:
            counts = Counter(views)
            top = max(counts.values())
            marks = [(recs[0]["ts"], next(v for v in views if counts[v] == top))]
            fallback.add(session)
        if marks:
            index[session] = marks
    return index, fallback


def issue_of(index: dict, session, ts: datetime) -> str:
    marks = index.get(session)
    if not marks:
        return UNASSIGNED
    pos = bisect.bisect_right([m[0] for m in marks], ts)
    return marks[pos - 1][1] if pos else marks[0][1]


def collect_issues(dirs, branch=None, since=None, until=None) -> dict:
    """Aggregat {'#N' | 'nicht zuordenbar': Counter(msgs, input, cache_create,
    cache_read, output, sessions, fallback)}; fallback = Neu-Tokens aus Sitzungen, die
    per `gh issue view` zugeordnet wurden (#745). Marken gelten unabhaengig von den Filtern."""
    records = load([Path(d) for d in dirs])
    index, fallback = _issue_index_full(records)
    parent_branch = {}
    for rec in records:
        if rec["actor"] == "main" and rec["branch"]:
            parent_branch.setdefault(rec["session"], rec["branch"])
    agg: dict = defaultdict(Counter)
    seen = defaultdict(set)
    for rec in records:
        eff = rec["branch"] or parent_branch.get(rec["session"], "")
        if (branch and eff != branch) or (since and rec["ts"] < since) or (until and rec["ts"] > until):
            continue
        label = issue_of(index, rec["session"], rec["ts"])
        c = agg[label]
        c["msgs"] += 1
        for k in _USAGE:
            c[k] += rec[k]
        c["fallback"] += _new(rec) if rec["session"] in fallback else 0
        seen[label].add(rec["session"])
    for label, sessions in seen.items():
        agg[label]["sessions"] = len(sessions)
    return dict(agg)


_WAY_LABELS = {"direct": "Direkt", "feature-fast": "Fast", "feature": "Voll"}
_NAME_PREFIXES = {"fix", "feat", "feature", "bug", "issue", "gh"}


def _name_issue(name) -> str | None:
    """Issue-Nummer aus dem Workflow-Namen (Regel wie hook_utils.issue_number_from_name)."""
    parts = [p for p in re.split(r"[-_]", name) if p] if isinstance(name, str) else []
    num = lambda p: p.isascii() and p.isdigit()
    if not parts:
        return None
    if num(parts[0]):
        return parts[0]
    if len(parts) >= 2 and parts[0].lower() in _NAME_PREFIXES and num(parts[1]):
        return parts[1]
    if num(parts[-1]) and (len(parts) < 2 or not num(parts[-2])):
        return parts[-1]
    return None


def _way_of(data: dict) -> str | None:
    way = _WAY_LABELS.get(data.get("workflow_type"))
    if way == "Fast" and data.get("upgraded_from") == "direct":
        return "Direkt→Fast"
    return way


def issue_ways(workflow_dirs) -> dict:
    """Weg je Issue (#781) aus Workflow-Zustaenden inkl. `_archive`; unlesbare Dateien uebersprungen."""
    ways = defaultdict(set)
    for base in workflow_dirs:
        base = Path(base)
        for path in sorted(base.glob("*.json")) + sorted(base.glob("_archive/*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(data, dict):
                continue
            num = str(data.get("issue_number") or "").lstrip("#") or _name_issue(
                data.get("name") or path.stem)
            way = _way_of(data)
            if num and num.isascii() and num.isdigit() and way:
                ways[f"#{int(num)}"].add(way)
    return {k: "/".join(sorted(v)) for k, v in ways.items()}


def _workflow_states(workflow_dirs):
    """(Pfad, Daten) aller lesbaren Workflow-Zustaende inkl. `_archive` (#792)."""
    for base in workflow_dirs:
        base = Path(base)
        for path in sorted(base.glob("*.json")) + sorted(base.glob("_archive/*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(data, dict):
                yield path, data


def phase_log_index(workflow_dirs) -> dict:
    """Je Issue '#N' sortierte [(entered_at, phase), ...] aus `phase_log` (#792).

    Issue aus `issue_number`, sonst aus dem Namen; fremde/kaputte Dateien und Eintraege
    ohne gueltigen Zeitstempel oder Phase werden uebersprungen."""
    out = defaultdict(list)
    for path, data in _workflow_states(workflow_dirs or []):
        num = str(data.get("issue_number") or "").lstrip("#") or _name_issue(
            data.get("name") or path.stem)
        log = data.get("phase_log")
        if not (num and num.isascii() and num.isdigit()) or not isinstance(log, list):
            continue
        for entry in log:
            if not isinstance(entry, dict):
                continue
            phase, ts = entry.get("phase"), parse_local_ts(entry.get("entered_at"))
            if isinstance(phase, str) and phase and ts is not None:
                out[f"#{int(num)}"].append((ts, phase))
    return {k: sorted(v, key=lambda m: m[0]) for k, v in out.items()}


def _logged_phase(logs: dict, issue: str, ts: datetime, text_phase: str) -> str:
    """Phase laut phase_log des Issues; sonst Kommandotext, "vor-workflow" -> "ohne Workflow"."""
    marks = logs.get(issue)
    if not marks:
        return NO_WORKFLOW if text_phase == PRE else text_phase
    pos = bisect.bisect_right([m[0] for m in marks], ts)
    return marks[pos - 1][1] if pos else PRE


def _pct(part: int, whole: int) -> str:
    return f"{(100 * part / whole if whole else 0):.1f} %".replace(".", ",")


def _issue_table(issues: dict, md: bool, ways: dict | None = None) -> list[str]:
    head = ["Issue", "Weg", "Neu-Tokens", "Cache-Lesen", "Output", "Sitzungen", "Anteil"]
    total_new = sum(_new(c) for c in issues.values())
    row = lambda name, c: [name, (ways or {}).get(name, "–"), str(_new(c)), str(c["cache_read"]),
                           str(c["output"]), str(c["sessions"]), _pct(_new(c), total_new)]
    ranked = sorted(((k, c) for k, c in issues.items() if k != UNASSIGNED),
                    key=lambda kv: (-_new(kv[1]), kv[0]))
    rows = [row(k, c) for k, c in ranked]
    rows.append(row(UNASSIGNED, issues.get(UNASSIGNED, Counter())))
    share = ("Davon per Rückfall (gh issue view) zugeordnet: "
             + _pct(sum(c["fallback"] for c in issues.values()), total_new))
    if md:
        out = ["\n## Je Issue\n", "| " + " | ".join(head) + " |", "|---|---" + "|---:" * 5 + "|"]
        return out + ["| " + " | ".join(r) + " |" for r in rows] + ["", share]
    widths = [max(len(r[i]) for r in rows + [head]) for i in range(len(head))]
    fmt = lambda r: "  ".join(v.ljust(widths[i]) if i < 2 else v.rjust(widths[i]) for i, v in enumerate(r))
    return ["\nJe Issue", fmt(head)] + [fmt(r) for r in rows] + [share]


def _baseline(issues: dict, wanted: list[int], md: bool) -> list[str]:
    data = [(n, _new(issues[f"#{n}"])) for n in wanted if f"#{n}" in issues]
    missing = [f"#{n}" for n in wanted if f"#{n}" not in issues]
    out = ["\n## Basiswert (Neu-Tokens je Issue)\n" if md else "\nBasiswert (Neu-Tokens je Issue)",
           "Hinweis: nur Sitzungen dieses Rechners; Cloud-Sitzungen fehlen.",
           f"Angefragte Issues: {len(wanted)}", f"Issues mit Messdaten: {len(data)}"]
    if data:
        values = sorted(v for _, v in data)
        mid = len(values) // 2
        med = values[mid] if len(values) % 2 else (values[mid - 1] + values[mid]) / 2
        med_s = str(int(med)) if med == int(med) else f"{med:.1f}".replace(".", ",")
        top_n, top_v = max(data, key=lambda d: d[1])
        out += [f"Median: {med_s}", f"Maximum: {top_v} (#{top_n})"]
    else:
        out.append("Keine Messdaten zu den angefragten Issues; kein Median/Maximum.")
    out.append("Issues ohne Messdaten: " + (", ".join(missing) if missing else "keine"))
    return out


def _new(c: Counter) -> int:
    return c["input"] + c["cache_create"] + c["output"]


def _table(title: str, groups: dict, md: bool) -> list[str]:
    head = ["Gruppe", "Nachrichten", "input", "cache_create", "cache_read", "output", "Neu-Tokens"]
    rows = [[name] + [str(c[k]) for k in COLS] + [str(_new(c))]
            for name, c in sorted(groups.items(), key=lambda kv: -_new(kv[1]))]
    total = sum(groups.values(), Counter())
    rows.append(["Summe"] + [str(total[k]) for k in COLS] + [str(_new(total))])
    if md:
        out = [f"\n## {title}\n", "| " + " | ".join(head) + " |", "|---" + "|---:" * 6 + "|"]
        return out + ["| " + " | ".join(r) + " |" for r in rows]
    widths = [max(len(r[i]) for r in rows + [head]) for i in range(len(head))]
    fmt = lambda r: "  ".join(v.ljust(widths[0]) if i == 0 else v.rjust(widths[i]) for i, v in enumerate(r))
    return [f"\n{title}", fmt(head)] + [fmt(r) for r in rows]


def report(agg: dict, md: bool, issues: dict | None = None, baseline: list[int] | None = None,
           models: dict | None = None, ways: dict | None = None) -> str:
    if not agg:
        tail = _baseline({}, baseline, md) if baseline else []
        return "\n".join(["Keine Nachrichten im gewaehlten Filter gefunden."] + tail) + "\n"
    by_phase, by_actor = defaultdict(Counter), defaultdict(Counter)
    for (phase, actor), c in agg.items():
        by_phase[phase] += c
        by_actor[actor] += c
    out = ["# Token-Report" if md else "Token-Report"]
    out += _table("Je Phase", by_phase, md) + _table("Je Akteur", by_actor, md)
    if models:
        out += _table("Modell", models, md)
    if issues:
        out += _issue_table(issues, md, ways)
    out.append("\n## Die drei teuersten Kombinationen (Akteur / Phase)\n" if md
               else "\nDie drei teuersten Kombinationen (Akteur / Phase)")
    top = sorted(agg.items(), key=lambda kv: -_new(kv[1]))[:3]
    for i, ((phase, actor), c) in enumerate(top, 1):
        out.append(f"{i}. {actor} / {phase}: {_new(c)} Neu-Tokens ({c['msgs']} Nachrichten)")
    if baseline:
        out += _baseline(issues or {}, baseline, md)
    return "\n".join(out) + "\n"


def _parse_baseline(value: str) -> list[int] | None:
    parts = [p.strip().lstrip("#") for p in value.split(",") if p.strip()]
    if not parts or not all(p.isascii() and p.isdigit() for p in parts):
        return None
    return list(dict.fromkeys(int(p) for p in parts))


def _git_common_dir(start: Path) -> "Path | None":
    """Gemeinsames Git-Verzeichnis ohne Git-Aufruf (#781 F004): `.git`-Datei -> `commondir`."""
    for folder in (start, *start.parents):
        dot_git = folder / ".git"
        if dot_git.is_dir():
            return dot_git.resolve()
        if dot_git.is_file():
            text = dot_git.read_text(encoding="utf-8", errors="replace").strip()
            if not text.startswith("gitdir:"):
                return None
            gitdir = (folder / text[len("gitdir:"):].strip()).resolve()
            common = gitdir / "commondir"
            if common.is_file():
                return (gitdir / common.read_text(encoding="utf-8").strip()).resolve()
            return gitdir
    return None


def _default_workflows() -> list:
    """`.claude/workflows` im cwd, aus einem Worktree das des Hauptrepos (#781 F004).

    Fehlt beides: Hinweis auf stderr, leere Liste (Spalte Weg zeigt „–“).
    """
    local = Path.cwd() / ".claude" / "workflows"
    if local.is_dir():
        return [local]
    try:
        common = _git_common_dir(Path.cwd())
    except OSError:
        common = None
    main_wf = common.parent / ".claude" / "workflows" if common else None
    if main_wf is not None and main_wf.is_dir():
        return [main_wf]
    print(f"Hinweis: kein Ordner .claude/workflows gefunden ({local}); Spalte Weg bleibt „–“. "
          "Mit --workflows angeben.", file=sys.stderr)
    return []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--branch", help="nur Nachrichten dieses gitBranch")
    ap.add_argument("--since", help="ab ISO-Zeitpunkt (UTC, falls ohne Zone)")
    ap.add_argument("--until", help="bis ISO-Zeitpunkt (UTC, falls ohne Zone)")
    ap.add_argument("--md", action="store_true", help="Markdown-Tabellen")
    ap.add_argument("--baseline", metavar="N,N,...",
                    help="Issue-Nummern fuer Median/Maximum der Neu-Tokens (z. B. aus gh issue list)")
    ap.add_argument("--workflows", metavar="DIR", action="append",
                    help="Workflow-Zustaende fuer Phasen und Spalte Weg (mehrfach; Default .claude/workflows)")
    args = ap.parse_args(argv)
    since, until = parse_ts(args.since) if args.since else None, parse_ts(args.until) if args.until else None
    if (args.since and since is None) or (args.until and until is None):
        print("--since/--until erwarten ISO-Zeitpunkte", file=sys.stderr)
        return 2
    baseline = None
    if args.baseline is not None:
        baseline = _parse_baseline(args.baseline)
        if baseline is None:
            print("--baseline erwartet Issue-Nummern, z. B. 12,15,20", file=sys.stderr)
            return 2
    dirs = [Path(p) for p in args.paths] or sorted(
        p for p in (Path.home() / ".claude" / "projects").glob("*agent-os-openspec*") if p.is_dir())
    issues = collect_issues(dirs, args.branch, since, until)
    models = collect_models(dirs, args.branch, since, until)
    workflow_dirs = args.workflows or _default_workflows()
    ways = issue_ways(workflow_dirs)
    sys.stdout.write(report(collect(dirs, args.branch, since, until, workflow_dirs), args.md,
                            issues, baseline, models, ways))
    return 0


if __name__ == "__main__":
    sys.exit(main())
