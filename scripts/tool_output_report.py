#!/usr/bin/env python3
"""Werkzeug-Ausgaben von Subagent-Laeufen messen (#809).

Liest Subagent-Transcripts (`<root>/*/*/subagents/agent-X.meta.json` + `agent-X.jsonl`),
filtert nach Agent-Typ und Startdatum des Laufs und gruppiert die Zeichen der
Werkzeug-Ausgaben, die in den Kontext gehen (Read ganz/Bereich, Bash nach Befehl,
workflow.py/qa_gate, pytest).

Beispiel:
    python3 scripts/tool_output_report.py --since 2026-12-01
    python3 scripts/tool_output_report.py --agent developer --top 10
"""

import argparse
import glob
import json
import os
import re
from collections import defaultdict


def result_size(content) -> int:
    if isinstance(content, str):
        return len(content)
    if isinstance(content, list):
        return sum(len(x.get("text", "")) for x in content if isinstance(x, dict))
    return 0


def classify_bash(cmd: str) -> str:
    if re.search(r"workflow\.py|qa_gate", cmd):
        return "Bash workflow/qa_gate"
    if re.search(r"pytest|unittest", cmd):
        return "Bash pytest"
    seg = re.sub(r"^(cd [^;&]+(&&|;)\s*|export [^;&]+(&&|;)\s*|[A-Z_]+=\S+\s+)*", "",
                 cmd.strip())
    words = seg.split()
    if not words:
        return "Bash ?"
    if words[0] in ("python3", "python"):
        target = words[1] if len(words) > 1 else "?"
        if target.startswith("-"):
            return "Bash python -c/-"
        return "Bash python " + os.path.basename(target)
    return "Bash " + os.path.basename(words[0])


def classify(name: str, inp: dict) -> str:
    if name == "Read":
        if inp.get("limit") or inp.get("offset"):
            return "Read Bereich"
        return "Read ganz"
    if name == "Bash":
        return classify_bash(inp.get("command", ""))
    return name


def read_run(path: str):
    """Liefert (erster timestamp, {gruppe: [aufrufe, zeichen]}) eines Laufs."""
    stats = defaultdict(lambda: [0, 0])
    pending, first = {}, None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if first is None and rec.get("timestamp"):
                first = rec["timestamp"]
            content = (rec.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            for b in content:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "tool_use":
                    pending[b.get("id")] = classify(b.get("name", "?"), b.get("input") or {})
                elif b.get("type") == "tool_result" and b.get("tool_use_id") in pending:
                    key = pending.pop(b["tool_use_id"])
                    stats[key][0] += 1
                    stats[key][1] += result_size(b.get("content"))
    return first, stats


def agent_type(meta_path: str) -> str:
    try:
        with open(meta_path, encoding="utf-8") as fh:
            return str(json.load(fh).get("agentType", ""))
    except (OSError, ValueError):
        return ""


def collect(root: str, agent: str, since: str):
    total = defaultdict(lambda: [0, 0])
    runs = 0
    for meta in glob.glob(os.path.join(root, "*", "*", "subagents", "*.meta.json")):
        if agent not in agent_type(meta):
            continue
        jsonl = meta[: -len(".meta.json")] + ".jsonl"
        if not os.path.exists(jsonl):
            continue
        first, stats = read_run(jsonl)
        if since and (not first or first[:10] < since):
            continue
        runs += 1
        for key, (n, chars) in stats.items():
            total[key][0] += n
            total[key][1] += chars
    return runs, total


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("--agent", default="developer", help="Teilstring von agentType")
    ap.add_argument("--since", default="", help="YYYY-MM-DD, erster timestamp des Laufs")
    ap.add_argument("--top", type=int, default=25)
    args = ap.parse_args()
    runs, total = collect(args.root, args.agent, args.since)
    chars = sum(v[1] for v in total.values())
    print(f"Läufe: {runs} · Zeichen gesamt: {chars} · je Lauf: {chars // max(runs, 1)}")
    print(f"{'Zeichen':>10} {'Aufrufe':>7} {'Ø':>7}  Gruppe")
    rows = sorted(total.items(), key=lambda kv: -kv[1][1])[: args.top]
    for key, (n, c) in rows:
        print(f"{c:>10} {n:>7} {c // max(n, 1):>7}  {key}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
