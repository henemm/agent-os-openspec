"""scripts/token_report.py — Tokenverbrauch je Phase und Akteur (Issue #250, Teil 0).

Eigenstaendiges Messwerkzeug (kein Hook, kein Gate). Getestet wird, worauf die
Auswertung sich verlaesst: Streaming-Duplikate nur einmal zaehlen, Phasenzuordnung
per Zeitstempel je Sitzung, Akteur aus der meta.json, Zweig-Filter (inkl. Erbe
der Elternsitzung) und Robustheit gegen kaputte Zeilen.
"""
import ast
import importlib.util
import json
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "token_report.py"
_spec = importlib.util.spec_from_file_location("token_report", SCRIPT)
token_report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(token_report)

BASE = datetime(2026, 10, 1, 9, 0, tzinfo=timezone.utc)


def _msg(mid, minute, inp=0, cc=0, cr=0, out=0, branch="feat-x", session="S1", command=None,
         commands=None):
    content = [{"type": "text", "text": "hi"}]
    for cmd in ([command] if command else []) + list(commands or []):
        content.append({"type": "tool_use", "name": "Bash", "input": {"command": cmd}})
    line = {
        "type": "assistant",
        "sessionId": session,
        "timestamp": (BASE + timedelta(minutes=minute)).isoformat().replace("+00:00", "Z"),
        "message": {
            "id": mid,
            "model": "claude-test",
            "usage": {"input_tokens": inp, "cache_creation_input_tokens": cc,
                      "cache_read_input_tokens": cr, "output_tokens": out},
            "content": content,
        },
    }
    if branch is not None:
        line["gitBranch"] = branch
    return line


def _write(path: Path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for ln in lines:
            fh.write(ln if isinstance(ln, str) else json.dumps(ln))
            fh.write("\n")


def _subagent(project: Path, parent: str, name: str, agent_type, lines):
    sub = project / parent / "subagents"
    _write(sub / f"agent-{name}.jsonl", lines)
    if agent_type is not None:
        (sub / f"agent-{name}.meta.json").write_text(json.dumps({"agentType": agent_type}))


def test_duplicate_message_id_counted_once_with_max_output(tmp_path):
    _write(tmp_path / "S1.jsonl", [
        _msg("m1", 0, inp=10, out=1),
        _msg("m1", 0, inp=10, out=50),
        _msg("m1", 0, inp=10, out=7),
        _msg("m2", 1, inp=5, out=5),
    ])
    agg = token_report.collect([tmp_path])
    total = sum((c for c in agg.values()), token_report.Counter())
    assert total["msgs"] == 2
    assert total["output"] == 55
    assert total["input"] == 15


def test_phase_assignment_by_timestamp(tmp_path):
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, out=1),
        _msg("b", 10, out=2, command="python3 .claude/hooks/workflow.py phase phase5_tdd_red"),
        _msg("c", 20, out=4),
        _msg("d", 30, out=8, command="OPENSPEC_ACTIVE_WORKFLOW=x python3 workflow.py phase phase6_implement"),
        _msg("e", 40, out=16),
    ])
    agg = token_report.collect([tmp_path])
    assert agg[("vor-workflow", "main")]["output"] == 1
    assert agg[("phase5_tdd_red", "main")]["output"] == 2 + 4
    assert agg[("phase6_implement", "main")]["output"] == 8 + 16


def test_phase_boundaries_not_mixed_between_sessions(tmp_path):
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, out=1, session="S1", command="workflow.py phase phase6_implement"),
        _msg("b", 30, out=2, session="S1"),
    ])
    _write(tmp_path / "S2.jsonl", [
        _msg("c", 10, out=4, session="S2"),
        _msg("d", 40, out=8, session="S2"),
    ])
    agg = token_report.collect([tmp_path])
    assert agg[("phase6_implement", "main")]["output"] == 3
    assert agg[("vor-workflow", "main")]["output"] == 12


def test_subagent_actor_from_meta_and_parent_phase(tmp_path):
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, out=1, command="workflow.py phase phase3_spec"),
    ])
    _subagent(tmp_path, "S1", "x1", "agent-os-openspec:po-briefer", [
        _msg("s1", 5, inp=100, cc=20, cr=999, out=30, branch=None),
    ])
    _subagent(tmp_path, "S1", "x2", None, [_msg("s2", 6, out=3)])
    agg = token_report.collect([tmp_path])
    po = agg[("phase3_spec", "agent-os-openspec:po-briefer")]
    assert (po["msgs"], po["input"], po["cache_create"], po["cache_read"], po["output"]) == (1, 100, 20, 999, 30)
    assert agg[("phase3_spec", "subagent")]["output"] == 3


def test_branch_filter_with_inherited_parent_branch(tmp_path):
    _write(tmp_path / "S1.jsonl", [_msg("a", 0, out=1, branch="feat-x", session="S1")])
    _write(tmp_path / "S2.jsonl", [_msg("b", 0, out=2, branch="other", session="S2")])
    _subagent(tmp_path, "S1", "x1", "general-purpose", [_msg("s1", 1, out=4, branch=None)])
    agg = token_report.collect([tmp_path], branch="feat-x")
    total = sum((c for c in agg.values()), token_report.Counter())
    assert total["output"] == 5
    assert agg[("vor-workflow", "general-purpose")]["output"] == 4


def test_since_until_filter(tmp_path):
    _write(tmp_path / "S1.jsonl", [_msg("a", 0, out=1), _msg("b", 10, out=2), _msg("c", 20, out=4)])
    since = BASE + timedelta(minutes=5)
    until = BASE + timedelta(minutes=15)
    agg = token_report.collect([tmp_path], since=since, until=until)
    total = sum((c for c in agg.values()), token_report.Counter())
    assert total["output"] == 2


def test_broken_lines_and_missing_fields(tmp_path):
    no_usage = _msg("z", 2)
    del no_usage["message"]["usage"]
    _write(tmp_path / "S1.jsonl", [
        "{kaputt",
        json.dumps({"type": "user", "message": {"content": "x"}}),
        _msg("a", 0, inp=3, out=1),
        no_usage,
        "",
    ])
    agg = token_report.collect([tmp_path])
    total = sum((c for c in agg.values()), token_report.Counter())
    assert total["msgs"] == 2
    assert total["input"] == 3


def test_cli_table_has_new_tokens_sum_and_top(tmp_path, capsys):
    _write(tmp_path / "S1.jsonl", [_msg("a", 0, inp=10, cc=20, cr=500, out=5)])
    rc = token_report.main([str(tmp_path), "--md"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "Neu-Tokens" in out
    assert "| Summe |" in out
    assert "35" in out  # 10 + 20 + 5, cache_read nicht enthalten
    assert "teuerst" in out.lower()


def test_cli_empty_input_exit_zero(tmp_path, capsys):
    rc = token_report.main([str(tmp_path)])
    assert rc == 0
    assert "Keine" in capsys.readouterr().out


def _total(agg):
    return sum((c for c in agg.values()), token_report.Counter())


def test_same_id_in_two_files_counted_once_with_max_output(tmp_path):
    """#581 AC-1/AC-2: fortgesetzte Sitzung enthaelt dieselbe Antwort erneut."""
    _write(tmp_path / "S1.jsonl", [_msg("m1", 0, inp=10, cc=1, out=5, session="S1")])
    _write(tmp_path / "S2.jsonl", [_msg("m1", 0, inp=20, cc=2, out=40, session="S2")])
    total = _total(token_report.collect([tmp_path]))
    assert total["msgs"] == 1
    assert total["output"] == 40
    assert total["input"] == 20
    assert total["cache_create"] == 2


def test_same_id_across_project_dirs_counted_once(tmp_path):
    """#581 AC-3: dieselbe ID in zwei uebergebenen Projektordnern."""
    a, b = tmp_path / "proj-a", tmp_path / "proj-b"
    _write(a / "S1.jsonl", [_msg("m1", 0, inp=10, out=5)])
    _write(b / "S1.jsonl", [_msg("m1", 0, inp=10, out=5)])
    total = _total(token_report.collect([a, b]))
    assert total["msgs"] == 1
    assert total["input"] == 10
    assert total["output"] == 5


def test_rows_without_id_in_two_files_both_counted(tmp_path):
    """#581 AC-4: Zeilen ohne message.id kollidieren nicht ueber Dateien."""
    for name in ("S1", "S2"):
        row = _msg("x", 0, inp=3, out=1, session=name)
        del row["message"]["id"]
        _write(tmp_path / f"{name}.jsonl", [row])
    total = _total(token_report.collect([tmp_path]))
    assert total["msgs"] == 2
    assert total["input"] == 6


# --- #738: Token je Issue -------------------------------------------------------

REPO = Path(__file__).resolve().parent.parent
UNASSIGNED = "nicht zuordenbar"


def _section(out: str, title: str) -> list[str]:
    """Zeilen der Tabelle unter einer Ueberschrift (bis zur naechsten Leerzeile)."""
    lines = out.splitlines()
    start = next(i for i, ln in enumerate(lines) if title in ln)
    rows, i = [], start + 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    while i < len(lines) and lines[i].strip() and not lines[i].lstrip().startswith("## "):
        rows.append(lines[i])
        i += 1
    return rows


def _row(rows, label):
    pat = re.compile(r"^[\s|]*" + re.escape(label) + r"(?![\w])")
    return next(r for r in rows if pat.search(r))


def _run_main(argv, capsys):
    try:
        rc = token_report.main(argv)
    except SystemExit as exc:  # argparse-Fehler enden mit SystemExit(2)
        rc = exc.code
    cap = capsys.readouterr()
    return rc, cap.out, cap.err


def test_issue_from_issue_flag(tmp_path):
    """AC-1: --issue N / --issue=N / --issue #N / --issue N,M (erstes zaehlt)."""
    variants = ["python3 workflow.py claim --issue 12",
                "python3 workflow.py claim --issue=12",
                "$WF start feat-x --issue #12",
                "$WF start feat-x --issue 12,15"]
    for n, cmd in enumerate(variants):
        d = tmp_path / f"v{n}"
        _write(d / "S1.jsonl", [
            _msg(f"a{n}", 0, out=1, branch="main"),
            _msg(f"b{n}", 10, out=2, branch="main", command=cmd),
            _msg(f"c{n}", 20, out=4, branch="main"),
        ])
        agg = token_report.collect_issues([d])
        assert set(agg) == {"#12"}, (cmd, agg)
        assert agg["#12"]["output"] == 7
        assert agg["#12"]["msgs"] == 3


def test_issue_from_workflow_name_with_wf_variable(tmp_path):
    """AC-2: `$WF start fix-12-x` und `$WF switch fix-15-y` ohne das Wort workflow.py."""
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, out=1, branch="main", session="S1", command='"$WF" start fix-12-x'),
        _msg("b", 5, out=2, branch="main", session="S1"),
    ])
    _write(tmp_path / "S2.jsonl", [
        _msg("c", 0, out=4, branch="main", session="S2", command="$WF switch fix-15-y"),
    ])
    agg = token_report.collect_issues([tmp_path])
    assert agg["#12"]["output"] == 3
    assert agg["#15"]["output"] == 4
    assert UNASSIGNED not in agg


def test_issue_from_branch_name_and_release_excluded(tmp_path):
    """AC-3: Zweig feat-444-x -> #444, worktree-issue-461 -> #461; release-/v-Zweige keine Marke."""
    _write(tmp_path / "S1.jsonl", [_msg("a", 0, out=1, branch="feat-444-x", session="S1")])
    _write(tmp_path / "S2.jsonl", [_msg("b", 0, out=2, branch="worktree-issue-461", session="S2")])
    _write(tmp_path / "S3.jsonl", [_msg("c", 0, out=4, branch="release-4.30", session="S3")])
    _write(tmp_path / "S4.jsonl", [_msg("d", 0, out=8, branch="v4.30.1", session="S4")])
    agg = token_report.collect_issues([tmp_path])
    assert agg["#444"]["output"] == 1
    assert agg["#461"]["output"] == 2
    assert agg[UNASSIGNED]["output"] == 12
    assert set(agg) == {"#444", "#461", UNASSIGNED}


def test_issue_switch_within_session(tmp_path):
    """AC-4: Wechsel #12 -> #15; Nachrichten vor der ersten Marke zum ersten Issue."""
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, out=1, branch="main"),
        _msg("b", 10, out=2, branch="main", command="python3 workflow.py claim --issue 12"),
        _msg("c", 20, out=4, branch="main"),
        _msg("d", 30, out=8, branch="main", command="$WF start fix-15-y"),
        _msg("e", 40, out=16, branch="main"),
    ])
    agg = token_report.collect_issues([tmp_path])
    assert agg["#12"]["output"] == 1 + 2 + 4
    assert agg["#15"]["output"] == 8 + 16
    assert UNASSIGNED not in agg


def test_subagent_inherits_parent_issue(tmp_path):
    """AC-5: Subagent faellt per Zeitstempel in das Issue der Elternsitzung."""
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, out=1, branch="main", command="python3 workflow.py claim --issue 12"),
        _msg("b", 20, out=2, branch="main", command="python3 workflow.py claim --issue 15"),
    ])
    _subagent(tmp_path, "S1", "x0", "general-purpose", [_msg("s0", 5, out=4, branch=None)])
    _subagent(tmp_path, "S1", "x1", "developer-agent", [_msg("s1", 25, out=8, branch=None)])
    agg = token_report.collect_issues([tmp_path])
    assert agg["#12"]["output"] == 1 + 4
    assert agg["#15"]["output"] == 2 + 8


def test_fallback_gh_issue_view(tmp_path):
    """AC-6: Rueckfall auf meistgelesenes Issue nur ohne Marke; Gleichstand -> zuerst gelesen."""
    # S1: 7 zweimal, 9 einmal -> #7
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, out=1, branch="main", session="S1", command="gh issue view 7 --json body"),
        _msg("b", 1, out=2, branch="main", session="S1", command="gh issue view 9"),
        _msg("c", 2, out=4, branch="main", session="S1", command="gh issue view 7"),
    ])
    # S2: Gleichstand 9/7, 9 zuerst gelesen -> #9
    _write(tmp_path / "S2.jsonl", [
        _msg("d", 0, out=8, branch="main", session="S2", command="gh issue view 9"),
        _msg("e", 1, out=16, branch="main", session="S2", command="gh issue view 7"),
    ])
    # S3: gar kein Signal -> nicht zuordenbar
    _write(tmp_path / "S3.jsonl", [_msg("f", 0, out=32, branch="main", session="S3")])
    # S4: starke Marke #12 schlaegt mehrfach gelesenes #7
    _write(tmp_path / "S4.jsonl", [
        _msg("g", 0, out=64, branch="main", session="S4",
             commands=["gh issue view 7", "gh issue view 7", "gh issue view 7"]),
        _msg("h", 1, out=128, branch="main", session="S4",
             command="python3 workflow.py claim --issue 12"),
    ])
    agg = token_report.collect_issues([tmp_path])
    assert agg["#7"]["output"] == 1 + 2 + 4
    assert agg["#9"]["output"] == 8 + 16
    assert agg[UNASSIGNED]["output"] == 32
    assert agg["#12"]["output"] == 64 + 128


def _report_fixture(tmp_path):
    # #12: 300 Neu-Tokens, nicht zuordenbar: 100 -> 25 %
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, inp=100, cc=100, out=100, branch="main", session="S1",
             command="python3 workflow.py claim --issue 12"),
    ])
    _write(tmp_path / "S2.jsonl", [_msg("b", 0, inp=50, cc=25, cr=9000, out=25,
                                        branch="main", session="S2")])


def test_report_unassigned_row_with_percent(tmp_path, capsys):
    """AC-7: Rest-Zeile `nicht zuordenbar` mit Prozentanteil an allen Neu-Tokens."""
    _report_fixture(tmp_path)
    rc, out, _ = _run_main([str(tmp_path)], capsys)
    assert rc == 0
    rows = _section(out, "Je Issue")
    rest = _row(rows, UNASSIGNED)
    assert re.search(r"\b25([,.]0+)?\s?%", rest), rest
    assert re.search(r"\b100\b", rest)
    assert re.search(r"\b300\b", _row(rows, "#12"))


def test_report_issue_table_sorted_with_columns(tmp_path, capsys):
    """AC-8: Spalten Neu-Tokens, Cache-Lesen, Output, Sitzungen; absteigend nach Neu-Tokens."""
    for sess, issue, new in (("S1", 12, 10), ("S2", 15, 300), ("S3", 20, 50)):
        _write(tmp_path / f"{sess}.jsonl", [
            _msg(f"m{sess}", 0, inp=new, cr=7, out=0, branch="main", session=sess,
                 command=f"python3 workflow.py claim --issue {issue}"),
        ])
    rc, out, _ = _run_main([str(tmp_path)], capsys)
    assert rc == 0
    rows = _section(out, "Je Issue")
    header = next(r for r in rows if "Sitzungen" in r)
    for col in ("Neu-Tokens", "Cache-Lesen", "Output", "Sitzungen"):
        assert col in header, header
    order = [next(i for i, r in enumerate(rows) if re.search(r"^[\s|]*" + lab + r"\b", r))
             for lab in ("#15", "#20", "#12")]
    assert order == sorted(order), rows


def test_report_issue_table_markdown(tmp_path, capsys):
    """AC-9: mit --md erscheint „Je Issue“ als Markdown-Tabelle mit Rest-Zeile und Prozent."""
    _report_fixture(tmp_path)
    rc, out, _ = _run_main([str(tmp_path), "--md"], capsys)
    assert rc == 0
    title = next(ln for ln in out.splitlines() if "Je Issue" in ln)
    assert title.lstrip().startswith("#"), title
    rows = _section(out, "Je Issue")
    assert all(r.lstrip().startswith("|") for r in rows), rows
    assert any(re.match(r"^\|[\s:|-]+\|$", r.strip()) for r in rows), rows
    rest = _row(rows, UNASSIGNED)
    assert rest.lstrip().startswith("|")
    assert re.search(r"\b25([,.]0+)?\s?%", rest), rest


def test_session_count_per_issue(tmp_path):
    """AC-10: sessions zaehlt verschiedene Hauptsitzungen, Subagenten nicht eigens."""
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, out=1, branch="main", session="S1", command="python3 workflow.py claim --issue 12"),
    ])
    _subagent(tmp_path, "S1", "x1", "general-purpose", [_msg("s1", 5, out=2, branch=None)])
    _write(tmp_path / "S2.jsonl", [
        _msg("b", 0, out=4, branch="main", session="S2", command="$WF switch fix-12-x"),
        _msg("c", 1, out=8, branch="main", session="S2"),
    ])
    _write(tmp_path / "S3.jsonl", [
        _msg("d", 0, out=16, branch="main", session="S3", command="python3 workflow.py claim --issue 15"),
    ])
    agg = token_report.collect_issues([tmp_path])
    assert agg["#12"]["sessions"] == 2
    assert agg["#15"]["sessions"] == 1
    assert agg["#12"]["msgs"] == 4


def test_filters_apply_to_issue_view(tmp_path):
    """AC-11: --branch, --since, --until wirken auf die Summen je Issue."""
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, out=1, branch="feat-12-a", session="S1"),
        _msg("b", 10, out=2, branch="feat-12-a", session="S1"),
        _msg("c", 20, out=4, branch="feat-12-a", session="S1"),
    ])
    _write(tmp_path / "S2.jsonl", [_msg("d", 10, out=8, branch="feat-15-b", session="S2")])
    _subagent(tmp_path, "S1", "x1", "general-purpose", [_msg("s1", 10, out=16, branch=None)])

    agg = token_report.collect_issues([tmp_path], branch="feat-12-a")
    assert "#15" not in agg
    assert agg["#12"]["output"] == 1 + 2 + 4 + 16

    since, until = BASE + timedelta(minutes=5), BASE + timedelta(minutes=15)
    agg = token_report.collect_issues([tmp_path], since=since, until=until)
    assert agg["#12"]["output"] == 2 + 16
    assert agg["#15"]["output"] == 8
    assert sum(c["output"] for c in agg.values()) == 2 + 16 + 8


def _baseline_fixture(tmp_path, data):
    for n, (issue, new) in enumerate(data):
        _write(tmp_path / f"S{n}.jsonl", [
            _msg(f"m{n}", 0, inp=new, branch="main", session=f"S{n}",
                 command=f"python3 workflow.py claim --issue {issue}"),
        ])


def _lines_with(out, word):
    return [ln for ln in out.splitlines() if word in ln]


def test_baseline_median_and_max(tmp_path, capsys):
    """AC-12: --baseline nennt Anzahl, Median und Maximum (mit Issue-Nummer)."""
    _baseline_fixture(tmp_path, [(12, 100), (15, 300), (20, 200)])
    rc, out, _ = _run_main([str(tmp_path), "--baseline", "12,15,20"], capsys)
    assert rc == 0
    median = _lines_with(out, "Median")
    maximum = _lines_with(out, "Maximum")
    assert median and any(re.search(r"\b200\b", ln) for ln in median), out
    assert maximum and any(re.search(r"\b300\b", ln) and "#15" in ln for ln in maximum), out
    block = [ln for ln in out.splitlines()
             if any(w in ln for w in ("Anzahl", "Messdaten", "Basiswert", "Median"))]
    assert any(re.search(r"\b3\b", ln) for ln in block), out


def test_baseline_missing_issues_not_counted_as_zero(tmp_path, capsys):
    """AC-13: Issues ohne Daten werden genannt, nicht als 0 gerechnet; ungueltige Liste -> Exit 2."""
    _baseline_fixture(tmp_path, [(12, 100)])
    rc, out, _ = _run_main([str(tmp_path), "--baseline", "12,99"], capsys)
    assert rc == 0
    missing = _lines_with(out, "ohne Messdaten")
    assert missing and any(re.search(r"#?99\b", ln) for ln in missing), out
    median = _lines_with(out, "Median")
    assert median and all(re.search(r"\b100\b", ln) for ln in median), out
    assert not any(re.search(r"\b50\b", ln) for ln in median), out

    rc, out, err = _run_main([str(tmp_path), "--baseline", "a,b"], capsys)
    assert rc == 2
    assert err.strip()


def test_collect_shape_unchanged(tmp_path):
    """AC-14: collect() liefert weiter {(phase, actor): Counter} ohne neue Schluessel."""
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, out=1, branch="feat-12-x", command="python3 workflow.py claim --issue 12"),
        _msg("b", 10, out=2, command="python3 workflow.py phase phase6_implement"),
    ])
    _subagent(tmp_path, "S1", "x1", "general-purpose", [_msg("s1", 11, out=4, branch=None)])
    agg = token_report.collect([tmp_path])
    assert set(agg) == {("vor-workflow", "main"), ("phase6_implement", "main"),
                        ("phase6_implement", "general-purpose")}
    for key, c in agg.items():
        assert isinstance(key, tuple) and len(key) == 2
        assert set(c) <= set(token_report.COLS), c
        assert "sessions" not in c


def test_standalone_no_hook_no_network():
    """AC-15: nur Standardbibliothek, keine Netzaufrufe, kein Hook verweist darauf."""
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            mods.add(node.module.split(".")[0])
    assert mods <= set(sys.stdlib_module_names), mods - set(sys.stdlib_module_names)
    assert not mods & {"urllib", "http", "socket", "ssl", "subprocess", "ftplib", "smtplib"}, mods
    hooks_json = REPO / "hooks" / "hooks.json"
    if hooks_json.exists():
        assert "token_report" not in hooks_json.read_text(encoding="utf-8")
    for path in (REPO / "core" / "hooks").rglob("*"):
        if path.is_file():
            assert "token_report" not in path.read_text(encoding="utf-8", errors="replace"), path


def test_version_bump_and_changelog_738():
    """AC-16: Version 4.34.0 in plugin.json und CLAUDE.md, CHANGELOG-Eintrag zu #738."""
    plugin = json.loads((REPO / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    # Seit 4.35.0 (#743) nicht mehr festgenagelt: spaetere Versionen erlaubt.
    as_tuple = lambda v: tuple(int(x) for x in v.split("."))  # noqa: E731
    assert as_tuple(plugin["version"]) >= (4, 34, 0), plugin["version"]
    match = re.search(r"\*\*Version\*\*:\s*(\d+\.\d+\.\d+)\b",
                      (REPO / "CLAUDE.md").read_text(encoding="utf-8"))
    assert match and match.group(1) == plugin["version"], match
    changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [4.34.0]" in changelog and "#738" in changelog


# --- #745: Messluecken und Haertungen ----------------------------------------------


def _single_session(tmp_path, cmd, branch="main"):
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, out=1, branch=branch, session="S1", command=cmd),
        _msg("b", 5, out=2, branch=branch, session="S1"),
    ])
    return token_report.collect_issues([tmp_path])


def test_foreign_repo_no_mark_no_fallback_745(tmp_path):
    """AC-2: Kommandos mit fremdem Repo liefern weder Marke noch Rueckfall."""
    cmds = ["gh issue view 1042 -R x/y",
            "gh issue view 1042 --repo=x/y",
            "gh issue view 1042 --repo x/y --json body",
            "$WF start fix-12 --issue 12 --repo x/y",
            "$WF start fix-12-a --repo=x/y",
            "python3 workflow.py find 12 -R x/y"]
    for n, cmd in enumerate(cmds):
        agg = _single_session(tmp_path / f"v{n}", cmd)
        assert set(agg) == {UNASSIGNED}, (cmd, agg)
    assert token_report._command_issues("$WF start fix-12 --issue 12 --repo x/y") == []


def test_own_repo_marks_still_work_745(tmp_path):
    """AC-2 (Gegenprobe): ohne fremdes Repo bleiben Marke und Rueckfall."""
    assert set(_single_session(tmp_path / "a", "gh issue view 1042 --json body")) == {"#1042"}
    assert set(_single_session(tmp_path / "b", "$WF start fix-12 --issue 12")) == {"#12"}


def test_baseline_non_ascii_digits_exit_2_745(tmp_path, capsys):
    """AC-3: --baseline mit Ziffern ausserhalb ASCII -> Exit 2, Meldung, kein Traceback."""
    for value in ("²", "12,³", "١٢"):
        rc, out, err = _run_main([str(tmp_path), "--baseline", value], capsys)
        assert rc == 2, (value, rc)
        assert "--baseline" in err and "Traceback" not in err, err
    assert token_report._parse_baseline("²") is None


def test_marks_need_workflow_prefix_745(tmp_path):
    """AC-4: start/switch/find nur mit `workflow.py` oder `$WF`/`${WF}` direkt davor."""
    for cmd in ("systemctl start nginx-2-foo", "find 3 -name x", "git switch fix-15-y",
                "docker start web-4", "cd /x && find 3"):
        assert token_report._command_issues(cmd) == [], cmd
    positive = {"$WF start fix-12-x": "#12",
                '"$WF" start fix-12-x': "#12",
                "python3 workflow.py find 12": "#12",
                "${WF} switch fix-15-y": "#15",
                "$WF find #15": "#15",
                "python3 /p/core/hooks/workflow.py switch feat-20-z": "#20",
                "python3 workflow.py claim --issue 7": "#7"}
    for cmd, label in positive.items():
        assert token_report._command_issues(cmd) == [label], cmd


def test_fallback_share_in_report_745(tmp_path, capsys):
    """AC-5: Rueckfall-Anteil erscheint unter „Je Issue“ (Text und --md)."""
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, inp=100, branch="main", session="S1", command="gh issue view 7"),
    ])
    _write(tmp_path / "S2.jsonl", [
        _msg("b", 0, inp=300, branch="main", session="S2",
             command="python3 workflow.py claim --issue 12"),
    ])
    agg = token_report.collect_issues([tmp_path])
    assert agg["#7"]["fallback"] == 100
    assert agg["#12"]["fallback"] == 0
    for argv in ([str(tmp_path)], [str(tmp_path), "--md"]):
        rc, out, _ = _run_main(argv, capsys)
        assert rc == 0
        line = next(ln for ln in out.splitlines() if "Rückfall" in ln)
        assert "gh issue view" in line and re.search(r"\b25,0 %", line), line


def test_fallback_share_zero_with_marks_745(tmp_path, capsys):
    """AC-5: nur Sitzungen mit Marke -> Rueckfall-Anteil 0,0 %."""
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, inp=100, branch="main", session="S1",
             command="python3 workflow.py claim --issue 12"),
    ])
    rc, out, _ = _run_main([str(tmp_path)], capsys)
    line = next(ln for ln in out.splitlines() if "Rückfall" in ln)
    assert re.search(r"\b0,0 %", line), line


def test_baseline_cloud_hint_745(tmp_path, capsys):
    """AC-1: Basiswert-Abschnitt nennt, dass Cloud-Sitzungen fehlen; Docstring ebenso."""
    _baseline_fixture(tmp_path, [(12, 100)])
    for argv in ([str(tmp_path), "--baseline", "12"], [str(tmp_path), "--baseline", "12", "--md"]):
        rc, out, _ = _run_main(argv, capsys)
        assert rc == 0
        rows = _section(out, "Basiswert")
        assert any("Cloud-Sitzungen fehlen" in r and "dieses Rechners" in r for r in rows), rows
    assert "Cloud-Sitzungen" in token_report.__doc__


# --- #792: Phasen aus dem phase_log der Workflow-Zustaende ---------------------------


def _iso(minute):
    """Zeitstempel mit +00:00, damit die Tests unabhaengig von der Rechner-Zeitzone sind
    (workflow.py schreibt entered_at naiv in Lokalzeit, s. test_naive_entered_at_is_local_time_792)."""
    return (BASE + timedelta(minutes=minute)).isoformat()


def _state(wf_dir: Path, name, log, issue=None, archive=False):
    folder = wf_dir / "_archive" if archive else wf_dir
    folder.mkdir(parents=True, exist_ok=True)
    data = {"name": name, "workflow_type": "feature-fast",
            "phase_log": [{"phase": p, "entered_at": _iso(m)} for p, m in log]}
    if issue is not None:
        data["issue_number"] = issue
    (folder / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")


def test_continuation_session_uses_phase_log_792(tmp_path):
    proj, wf = tmp_path / "p", tmp_path / "wf"
    _write(proj / "S1.jsonl", [
        _msg("a", 20, out=1, branch="fix-50-x"),
        _msg("b", 40, out=2, branch="fix-50-x"),
    ])
    _subagent(proj, "S1", "x1", "developer-agent", [_msg("s1", 41, out=4, branch=None)])
    _state(wf, "fix-50-x", [("phase5_tdd_red", 10), ("phase6_implement", 30)], archive=True)
    agg = token_report.collect([proj], workflow_dirs=[wf])
    assert agg[("phase5_tdd_red", "main")]["output"] == 1
    assert agg[("phase6_implement", "main")]["output"] == 2
    assert agg[("phase6_implement", "developer-agent")]["output"] == 4
    assert not any(k[0] == "vor-workflow" for k in agg)


def test_message_before_first_entered_at_is_pre_workflow_792(tmp_path):
    proj, wf = tmp_path / "p", tmp_path / "wf"
    _write(proj / "S1.jsonl", [
        _msg("a", 0, out=1, command="python3 workflow.py claim --issue 51"),
        _msg("b", 20, out=2),
    ])
    _state(wf, "feat-x", [("phase1_context", 10)], issue=51)
    agg = token_report.collect([proj], workflow_dirs=[wf])
    assert agg[("vor-workflow", "main")]["output"] == 1
    assert agg[("phase1_context", "main")]["output"] == 2


def test_session_without_issue_or_state_is_ohne_workflow_792(tmp_path):
    proj, wf = tmp_path / "p", tmp_path / "wf"
    _write(proj / "S1.jsonl", [_msg("a", 0, out=1, branch="main")])
    _write(proj / "S2.jsonl", [
        _msg("b", 0, out=2, branch="fix-77-y", session="S2"),
        _msg("c", 5, out=4, branch="fix-77-y", session="S2", command="workflow.py phase phase3_spec"),
    ])
    _state(wf, "fix-50-x", [("phase1_context", 0)])
    agg = token_report.collect([proj], workflow_dirs=[wf])
    assert agg[("ohne Workflow", "main")]["output"] == 1 + 2
    assert agg[("phase3_spec", "main")]["output"] == 4
    assert ("vor-workflow", "main") not in agg


def test_wf_variable_phase_session_with_state_792(tmp_path):
    proj, wf = tmp_path / "p", tmp_path / "wf"
    _write(proj / "S1.jsonl", [
        _msg("a", 0, out=1, branch="main", command='WF=x; $WF start fix-52-z --issue 52'),
        _msg("b", 10, out=2, branch="main", command="$WF phase phase6_implement"),
        _msg("c", 15, out=4, branch="main"),
    ])
    _state(wf, "fix-52-z", [("phase1_context", 0), ("phase6_implement", 10)])
    old = token_report.collect([proj])
    assert old[("vor-workflow", "main")]["output"] == 7
    agg = token_report.collect([proj], workflow_dirs=[wf])
    assert agg[("phase1_context", "main")]["output"] == 1
    assert agg[("phase6_implement", "main")]["output"] == 2 + 4


def test_without_workflow_dirs_old_result_and_same_sum_792(tmp_path):
    proj, wf = tmp_path / "p", tmp_path / "wf"
    _write(proj / "S1.jsonl", [
        _msg("a", 0, inp=3, cc=5, out=1, branch="fix-50-x"),
        _msg("b", 10, inp=7, out=2, branch="fix-50-x", command="workflow.py phase phase6_implement"),
        _msg("c", 20, cc=11, out=4, branch="main", session="S1"),
    ])
    _write(proj / "S2.jsonl", [_msg("d", 0, inp=13, out=8, branch="main", session="S2")])
    _state(wf, "fix-50-x", [("phase3_spec", 5)])
    old = token_report.collect([proj])
    assert old == token_report.collect([proj], workflow_dirs=None)
    assert set(old) == {("vor-workflow", "main"), ("phase6_implement", "main")}
    new = token_report.collect([proj], workflow_dirs=[wf])
    assert new != old
    assert _total(new) == _total(old)
    assert token_report._new(_total(new)) == token_report._new(_total(old))


def test_broken_or_foreign_state_files_skipped_792(tmp_path):
    proj, wf = tmp_path / "p", tmp_path / "wf"
    _write(proj / "S1.jsonl", [_msg("a", 20, out=1, branch="fix-50-x")])
    wf.mkdir()
    (wf / "kaputt.json").write_text("{nicht json", encoding="utf-8")
    (wf / "liste.json").write_text("[1, 2]", encoding="utf-8")
    (wf / "fremd-50.json").write_text(json.dumps({"phase_log": "x"}), encoding="utf-8")
    (wf / "fix-50-a.json").write_text(json.dumps({"phase_log": [
        "x", {"phase": "", "entered_at": _iso(0)}, {"phase": "phase2_analyse", "entered_at": "gestern"},
        {"phase": None, "entered_at": _iso(1)}]}), encoding="utf-8")
    _state(wf, "fix-50-x", [("phase7_validate", 10)])
    index = token_report.phase_log_index([wf])
    assert index == {"#50": [(BASE + timedelta(minutes=10), "phase7_validate")]}
    agg = token_report.collect([proj], workflow_dirs=[wf])
    assert agg == {("phase7_validate", "main"): agg[("phase7_validate", "main")]}


def test_main_passes_workflow_dirs_to_collect_792(tmp_path, capsys):
    proj, wf = tmp_path / "p", tmp_path / "wf"
    _write(proj / "S1.jsonl", [_msg("a", 20, out=1, branch="fix-50-x")])
    _state(wf, "fix-50-x", [("phase6_implement", 10)])
    assert token_report.main([str(proj), "--workflows", str(wf)]) == 0
    out = capsys.readouterr().out
    rows = _section(out, "Je Phase")
    assert _row(rows, "phase6_implement")
    assert not any("vor-workflow" in r or "ohne Workflow" in r for r in rows)


@pytest.fixture
def berlin_tz(monkeypatch):
    monkeypatch.setenv("TZ", "Europe/Berlin")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


def test_naive_entered_at_is_local_time_792(tmp_path, berlin_tz):
    proj, wf = tmp_path / "p", tmp_path / "wf"
    rows = [_msg("a", 0, out=1, branch="fix-60-x"), _msg("b", 0, out=2, branch="fix-60-x")]
    rows[0]["timestamp"] = "2026-12-08T07:30:00Z"
    rows[1]["timestamp"] = "2026-12-08T08:30:00Z"
    _write(proj / "S1.jsonl", rows)
    wf.mkdir()
    (wf / "fix-60-x.json").write_text(json.dumps({"name": "fix-60-x", "phase_log": [
        {"phase": "phase6_implement", "entered_at": "2026-12-08T09:00:00"}]}), encoding="utf-8")
    index = token_report.phase_log_index([wf])
    assert index == {"#60": [(datetime(2026, 12, 8, 8, 0, tzinfo=timezone.utc), "phase6_implement")]}
    agg = token_report.collect([proj], workflow_dirs=[wf])
    assert agg[("phase6_implement", "main")]["output"] == 2
    assert agg[("vor-workflow", "main")]["output"] == 1


# --- #802: Uebergabe-Auftrag der Nachfolge-Sitzung als Issue-Marke --------------------


def _user(minute, content, session="S1"):
    return {"type": "user", "sessionId": session,
            "timestamp": (BASE + timedelta(minutes=minute)).isoformat().replace("+00:00", "Z"),
            "message": {"role": "user", "content": content}}


HANDOFF = ("Bitte den laufenden Workflow `fix-756-kette-reisst` für Issue #756 in diesem "
           "Worktree fortsetzen.\n\nHebe dann den Wartevermerk der Vorgängerin auf: …")


def test_handoff_prompt_assigns_issue_and_phase_802(tmp_path):
    """Nachfolge-Sitzung im Zufalls-Worktree: Zuordnung zu #756 samt Phase statt „ohne Workflow“."""
    proj, wf = tmp_path / "p", tmp_path / "wf"
    _write(proj / "S1.jsonl", [
        _user(0, HANDOFF),
        _msg("a", 1, out=1, branch="worktree-stateless-greeting-liskov"),
        _msg("b", 40, out=2, branch="worktree-stateless-greeting-liskov"),
    ])
    _subagent(proj, "S1", "x1", "developer-agent", [_msg("s1", 41, out=4, branch=None)])
    _state(wf, "fix-756-kette-reisst", [("phase6_implement", 0), ("phase7_validate", 30)], issue=756)
    issues = token_report.collect_issues([proj])
    assert issues["#756"]["output"] == 7 and UNASSIGNED not in issues
    agg = token_report.collect([proj], workflow_dirs=[wf])
    assert agg[("phase6_implement", "main")]["output"] == 1
    assert agg[("phase7_validate", "developer-agent")]["output"] == 4
    assert not any(k[0] == "ohne Workflow" for k in agg)


def test_handoff_prompt_text_blocks_and_name_only_802(tmp_path):
    """Inhalt als Text-Bloecke; ohne „für Issue #N“ gilt die Nummer aus dem Workflow-Namen."""
    _write(tmp_path / "S1.jsonl", [
        _user(0, [{"type": "text", "text": "  Bitte den laufenden Workflow `feat-740-texte` in "
                                          "diesem Worktree fortsetzen."}]),
        _msg("a", 1, out=3, branch="worktree-zufall"),
    ])
    assert token_report.collect_issues([tmp_path])["#740"]["output"] == 3


def test_handoff_only_at_message_start_and_not_in_tool_results_802(tmp_path):
    """Zitat mitten im Text oder in einem Werkzeug-Ergebnis ist keine Marke."""
    _write(tmp_path / "S1.jsonl", [
        _user(0, "Schau dir an: Bitte den laufenden Workflow `fix-11-x` für Issue #11 fortsetzen."),
        _user(1, [{"type": "tool_result", "content": HANDOFF}]),
        _msg("a", 2, out=5, branch="worktree-zufall"),
    ])
    agg = token_report.collect_issues([tmp_path])
    assert agg[UNASSIGNED]["output"] == 5 and set(agg) == {UNASSIGNED}


def test_handoff_prompt_later_switches_issue_802(tmp_path):
    """Ein spaeterer Uebergabe-Auftrag wechselt das Issue ab der naechsten Antwort."""
    _write(tmp_path / "S1.jsonl", [
        _msg("a", 0, out=1, branch="main", command="$WF start fix-12-x"),
        _user(5, "Bitte den laufenden Workflow `fix-15-y` für Issue #15 in diesem Worktree fortsetzen."),
        _msg("b", 6, out=2, branch="main"),
    ])
    agg = token_report.collect_issues([tmp_path])
    assert agg["#12"]["output"] == 1 and agg["#15"]["output"] == 2
