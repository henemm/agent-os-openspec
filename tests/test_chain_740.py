"""Phasenende als Code: `workflow.py chain <nächster-skill>` (Issue #740, AC-11, AC-12).

Spec: docs/specs/feat-740-texte-kuerzen.md, Implementation Details Punkt 1.

Schnittstelle (vom Implementierer zu erfüllen):

    python3 .claude/hooks/workflow.py chain <nächster-skill>     # z. B. 50-implement

- Fasst `autonomy`, `context` und `handoff --same --start` zusammen. Exit immer 0.
- Gibt die bisherigen Felder aus: die Zeile `AUTONOMY=auto|manual` (wie `autonomy`) und
  die Zeilen von `context` (`CONTEXT_TOKENS=`, `CONTEXT_CUT=`, …, `CONTEXT_HANDOFF=`,
  `CONTEXT_STOP=`). Nur im Fall `handoff` zusätzlich die Ausgabe von
  `handoff --same --start` (`HANDOFF=`, `NEXT=`, `STARTED=`, ggf. `REASON=`/`WARN=`/
  `FOOTER=`, Startauftrag zwischen `PROMPT_BEGIN`/`PROMPT_END`).
- Genau eine Zeile `CHAIN=call|stop|handoff|wait`, und zwar als ERSTE Zeile der Ausgabe
  (#774: `… | head -N` darf die Entscheidung nicht abschneiden):
    * `handoff` — `CONTEXT_HANDOFF=on` und `handoff --same --start` meldet
      `STARTED=yes` oder `already` (die frische Sitzung setzt fort, Turn mit ⏳ beenden);
      bei `STARTED=no` gilt die Entscheidung unten.
    * `stop`    — `CONTEXT_STOP=on` (Modus manual, Kontext über der Schwelle).
    * `call`    — `AUTONOMY=auto` (auch bei `CONTEXT_REASON=AUTO_NO_CLEAR`): den Skill
      `<nächster-skill>` sofort selbst aufrufen.
    * `wait`    — sonst (Modus manual): auf den PO warten.
- Die alten Unterkommandos `autonomy`, `context`, `handoff` bleiben unverändert.

Isolation und Zustände wie in tests/test_feat_696_handoff_same.py (tmp-Projekt mit
Hook-Kopie, eigenes HOME, Fake-herdr, Messdatei unter `.claude/context_usage/`).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_feat_696_handoff_same import (  # noqa: E402
    BUDGET, OVER, SID, _calls, _ctx_env, _fake, _full_env, _kv, _of, _parse, _same,
    _wf_project, _write_usage,
)

NEXT_SKILL = "50-implement"   # Zustand der Projekte: RED fertig -> /50-implement


def _wf(proj: Path, *args: str, env: dict) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(proj / ".claude" / "hooks" / "workflow.py"),
                           *args], cwd=str(proj), env=env, capture_output=True, text=True,
                          timeout=60)


def _chain(proj: Path, env: dict) -> "tuple[list[str], str | None, str]":
    res = _wf(proj, "chain", NEXT_SKILL, env=env)
    out = res.stdout + res.stderr
    assert "Unknown command: chain" not in res.stderr, \
        "Unterkommando `workflow.py chain` fehlt (#740)"
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "Traceback" not in res.stderr, res.stderr
    lines, prompt = _parse(res.stdout)
    return lines, prompt, out


def _assert_chain(lines: "list[str]", expected: str, label: str) -> None:
    chain = [l for l in lines if l.startswith("CHAIN=")]
    assert len(chain) == 1, (label, "genau eine CHAIN=-Zeile erwartet", lines)
    assert chain[0] == f"CHAIN={expected}", (label, lines)
    assert lines[0] == f"CHAIN={expected}", (label, "CHAIN= muss die erste Zeile sein (#774)",
                                             lines)
    for key in ("AUTONOMY", "CONTEXT_HANDOFF", "CONTEXT_STOP"):
        assert _kv(lines, key) is not None, (label, f"bisheriges Feld {key}= fehlt", lines)


def test_chain_outputs(tmp_path):
    """AC-11: Auto -> call, manual -> wait, manual über Schwelle -> stop,
    Auto mit frischer Sitzung (herdr) -> handoff; genau eine CHAIN=-Zeile."""
    # Auto-Modus, keine Messung -> call
    proj = _wf_project(tmp_path / "auto", config=BUDGET)
    lines, prompt, _ = _chain(proj, _ctx_env(proj, autonomy="auto"))
    _assert_chain(lines, "call", "auto")
    assert _kv(lines, "AUTONOMY") == "auto", lines
    assert _kv(lines, "CONTEXT_STOP") == "off", lines
    assert prompt is None and _calls(proj) == [], (lines, _calls(proj))

    # Auto-Modus über der Schwelle ohne herdr -> weiter call (kein Halt im Auto-Modus)
    proj = _wf_project(tmp_path / "auto_over", config=BUDGET)
    _write_usage(proj, OVER)
    lines, _, _ = _chain(proj, _ctx_env(proj, autonomy="auto"))
    _assert_chain(lines, "call", "auto_over")
    assert _kv(lines, "CONTEXT_CUT") == "on", lines
    assert _kv(lines, "CONTEXT_HANDOFF") == "off", lines

    # Modus manual ohne Kontext-Stopp -> wait
    proj = _wf_project(tmp_path / "manual", config=BUDGET)
    lines, _, _ = _chain(proj, _ctx_env(proj, autonomy="manual"))
    _assert_chain(lines, "wait", "manual")
    assert _kv(lines, "AUTONOMY") == "manual", lines
    assert _kv(lines, "CONTEXT_STOP") == "off", lines

    # Modus manual über der Schwelle -> stop
    proj = _wf_project(tmp_path / "stop", config=BUDGET)
    _write_usage(proj, OVER)
    lines, _, _ = _chain(proj, _ctx_env(proj, autonomy="manual"))
    _assert_chain(lines, "stop", "stop")
    assert _kv(lines, "CONTEXT_STOP") == "on", lines

    # Auto-Modus, herdr, eigene Messung über der Schwelle -> handoff (frische Sitzung)
    proj = _wf_project(tmp_path / "handoff", config=BUDGET)
    herdr = _fake(tmp_path / "handoff")
    _write_usage(proj, OVER)
    lines, prompt, _ = _chain(proj, _full_env(proj, herdr))
    _assert_chain(lines, "handoff", "handoff")
    assert _kv(lines, "CONTEXT_HANDOFF") == "on", lines
    assert _kv(lines, "HANDOFF") == "herdr", lines
    assert _kv(lines, "STARTED") == "yes", lines
    assert prompt, "Startauftrag zwischen PROMPT_BEGIN/PROMPT_END fehlt"
    assert len(_of(_calls(proj), "tab create")) == 1, _calls(proj)


def test_legacy_subcommands_unchanged(tmp_path):
    """AC-12: `autonomy`, `context`, `handoff` arbeiten weiter mit ihren Schlüsselzeilen."""
    proj = _wf_project(tmp_path / "p", config=BUDGET)

    for mode in ("auto", "manual"):
        res = _wf(proj, "autonomy", env=_ctx_env(proj, autonomy=mode))
        assert res.returncode == 0, res.stderr
        assert res.stdout.splitlines() == [f"AUTONOMY={mode}"], res.stdout

    res = _wf(proj, "context", env=_ctx_env(proj, autonomy="manual"))
    assert res.returncode == 0, res.stderr
    keys = [l.split("=", 1)[0] for l in res.stdout.splitlines() if l.strip()]
    assert keys == ["CONTEXT_TOKENS", "CONTEXT_CUT", "CONTEXT_THRESHOLD",
                    "CONTEXT_HANDOFF", "CONTEXT_STOP"], res.stdout
    assert "CHAIN=" not in res.stdout, res.stdout

    _write_usage(proj, OVER)
    res = _wf(proj, "context", env=_ctx_env(proj, autonomy="manual"))
    lines = res.stdout.splitlines()
    assert lines[-1] == "CONTEXT_STOP=on", lines
    assert _kv(lines, "CONTEXT_TOKENS") == str(OVER), lines

    res = _wf(proj, "handoff", env=_ctx_env(proj, autonomy="manual", session=SID))
    assert res.returncode == 0, res.stderr
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "HANDOFF") is not None and _kv(lines, "NEXT") is not None, lines
    assert "CHAIN=" not in res.stdout, res.stdout

    herdr = _fake(tmp_path / "p")
    res = _same(proj, env=_full_env(proj, herdr))
    assert res.returncode == 0, res.stderr
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "HANDOFF") == "herdr", lines
    assert _kv(lines, "NEXT") == "/50-implement #547", lines
    assert _kv(lines, "STARTED") is None, lines
    assert "CHAIN=" not in res.stdout, res.stdout
