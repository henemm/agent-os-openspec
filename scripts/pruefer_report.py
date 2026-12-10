#!/usr/bin/env python3
"""Tokenverbrauch der Gegenpruefung aufschluesseln (#871; eigenstaendiges Werkzeug, KEIN Hook/Gate).

Quelle: Subagent-Protokolle <sitzung>/subagents/agent-*.jsonl mit Nachbardatei
agent-*.meta.json; nur Laeufe, deren agentType 'implementation-validator' enthaelt.

Je Lauf und gesamt: Nachrichten, Neu-Tokens (input + output + cache_creation; je
message.id einmal, die Zeile mit dem hoechsten output_tokens gilt), Anteil Ausgabe,
Anteil Neuaufbau des Zwischenspeichers nach Pause > 300 s (Zeitluecke zwischen zwei
aufeinanderfolgenden Assistent-Nachrichten) und Ergebnisvolumen (Zeichen) je
Werkzeugklasse.

Aufruf:
    python3 pruefer_report.py [PFAD ...] [--since ISO]

PFAD = Projektordner (Default: alle unter ~/.claude/projects mit 'agent-os-openspec'
im Namen). Nur Standardbibliothek.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

GAP_S = 300
CLASSES = ("git", "lesen", "tests", "dialog", "suche", "Read", "sonst")
AGENT = "implementation-validator"


def tool_class(name: str, cmd: str) -> str:
    """Werkzeugklasse eines tool_use."""
    if name == "Read":
        return "Read"
    if name != "Bash":
        return "sonst"
    if "qa_gate" in cmd and "--run" in cmd:
        return "tests"
    if re.search(r"pytest|npm test|xcodebuild|go test|cargo test", cmd):
        return "tests"
    if "adversary_dialog" in cmd:
        return "dialog"
    if re.search(r"git (diff|log|show|status)", cmd):
        return "git"
    if re.search(r"\b(cat|sed|head|tail)\b", cmd):
        return "lesen"
    if re.search(r"\b(grep|rg)\b", cmd):
        return "suche"
    return "sonst"


def parse_ts(s: str):
    """ISO-Zeitpunkt -> Unix-Sekunden (ohne Zone: UTC); None bei Fehler."""
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def find_runs(paths) -> list[Path]:
    """Protokolle der Prueferlaeufe unter den Projektordnern."""
    out = []
    for base in paths:
        for meta in sorted(Path(base).glob("*/subagents/agent-*.meta.json")):
            try:
                agent = str(json.loads(meta.read_text()).get("agentType", ""))
            except (OSError, ValueError):
                continue
            log = meta.with_name(meta.name.replace(".meta.json", ".jsonl"))
            if AGENT in agent and log.exists():
                out.append(log)
    return out


def _rows(log: Path):
    for line in log.read_text(errors="replace").splitlines():
        try:
            yield json.loads(line)
        except ValueError:
            continue


def _tool_results(msg: dict, tids: dict, chars: dict) -> None:
    """Ergebnisvolumen der tool_result-Bloecke der passenden Klasse zuschlagen."""
    content = msg.get("content")
    if not isinstance(content, list):
        return
    for c in content:
        if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("tool_use_id") in tids:
            body = c.get("content")
            # Text zaehlt roh, Blocklisten als JSON
            chars[tids[c["tool_use_id"]]] += len(body) if isinstance(body, str) else len(json.dumps(body))


def analyse_run(log: Path, since=None) -> dict:
    """Ein Prueferlauf: Nachrichten je id (mit Pause davor), Ergebnisvolumen je Klasse."""
    seen, tids, last = {}, {}, None
    chars = dict.fromkeys(CLASSES, 0)
    for o in _rows(log):
        msg = o.get("message") or {}
        t = parse_ts(o.get("timestamp") or "")
        if since is not None and (t is None or t < since):
            continue
        if o.get("type") == "user":
            _tool_results(msg, tids, chars)
            continue
        if o.get("type") != "assistant":
            continue
        gap = (t - last) if (t is not None and last is not None) else 0
        if t is not None:
            last = t
        for c in msg.get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                inp = c.get("input") or {}
                tids[c.get("id")] = tool_class(c.get("name", ""), str(inp.get("command", "")))
        mid, usage = msg.get("id"), msg.get("usage") or {}
        prev = seen.get(mid)
        if prev is None or usage.get("output_tokens", 0) > prev[0].get("output_tokens", 0):
            seen[mid] = (usage, gap if prev is None else prev[1])
    return _sum_run(seen, chars)


def _sum_run(seen: dict, chars: dict) -> dict:
    """Summen eines Laufs aus den Nachrichten je id."""
    res = {"messages": len(seen), "output": 0, "create": 0, "new": 0,
           "gap_create": 0, "gap_messages": 0, "result_chars": chars}
    for usage, gap in seen.values():
        out = usage.get("output_tokens", 0)
        create = usage.get("cache_creation_input_tokens", 0)
        res["output"] += out
        res["create"] += create
        res["new"] += usage.get("input_tokens", 0) + out + create
        if gap > GAP_S:
            res["gap_create"] += create
            res["gap_messages"] += 1
    return res


def analyse(paths, since=None) -> dict:
    """Alle Prueferlaeufe unter den Pfaden: Summen gesamt plus Liste je Lauf."""
    total = {"runs": 0, "messages": 0, "output": 0, "create": 0, "new": 0,
             "gap_create": 0, "gap_messages": 0, "result_chars": dict.fromkeys(CLASSES, 0),
             "per_run": []}
    for log in find_runs(paths):
        run = analyse_run(log, since)
        if not run["messages"]:
            continue
        total["runs"] += 1
        total["per_run"].append((log.stem, run))
        for k in ("messages", "output", "create", "new", "gap_create", "gap_messages"):
            total[k] += run[k]
        for k, v in run["result_chars"].items():
            total["result_chars"][k] += v
    return total


def _pct(part, whole) -> str:
    return f"{round(100 * part / whole) if whole else 0} %"


def _block(res: dict) -> list[str]:
    """Kennzahlen eines Laufs oder der Gesamtsumme."""
    new = res["new"]
    chars = res["result_chars"]
    all_chars = sum(chars.values())
    lines = [f"Nachrichten: {res['messages']}",
             f"Neu-Tokens: {new}",
             f"Ausgabe: {res['output']} ({_pct(res['output'], new)})",
             f"Neuaufbau nach Pause (>{GAP_S} s): {res['gap_messages']} Nachrichten, "
             f"{res['gap_create']} ({_pct(res['gap_create'], new)})",
             "Ergebnisvolumen (Zeichen):"]
    lines += [f"  {k}: {chars[k]} ({_pct(chars[k], all_chars)})" for k in CLASSES if chars[k]]
    return lines


def render(res: dict) -> str:
    """Textbericht: Gesamt, dann je Lauf (absteigend nach Neu-Tokens)."""
    lines = [f"Prueferlaeufe: {res['runs']}", "", "== Gesamt"] + _block(res)
    for name, run in sorted(res.get("per_run", []), key=lambda r: -r[1]["new"]):
        lines += ["", f"== {name}"] + _block(run)
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", help="Projektordner (Default: ~/.claude/projects/*agent-os-openspec*)")
    ap.add_argument("--since", help="ab ISO-Zeitpunkt (UTC, falls ohne Zone)")
    args = ap.parse_args(argv)
    since = parse_ts(args.since) if args.since else None
    if args.since and since is None:
        print("--since erwartet einen ISO-Zeitpunkt", file=sys.stderr)
        return 2
    paths = args.paths or sorted((Path.home() / ".claude" / "projects").glob("*agent-os-openspec*"))
    sys.stdout.write(render(analyse(paths, since)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
