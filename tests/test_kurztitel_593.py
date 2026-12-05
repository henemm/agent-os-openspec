"""Kurztitel des naechsten Vorschlags haerten (Issue #593).

Spec: docs/specs/fix-593-kurztitel.md (AC-1 bis AC-9; AC-8 ist der unveraenderte
Testsatz tests/test_naechster_vorschlag_589.py).

Code unter Test: `core/hooks/next_suggestion.py` (`short_title`, `_git_free`,
`_open_pr_numbers`, `choose`) und `core/hooks/klartext_gate.py` (`MUSTER`,
`treffer`). Module werden erst im Testkoerper importiert, damit fehlende
Funktionen als Test-FAIL erscheinen, nicht als Collection-Error.
"""

import json
import re
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_naechster_vorschlag_589 import (  # noqa: E402
    DONE, HOOKS_DIR, REPO_ROOT, _base_raw, _data, _iss, _ns, _wf,
)

VERSION = "4.32.4"
MARKERS = ("❗", "✅", "⏳", "‼️", "ℹ️", "⚙")
GIT_WOERTER = ("Branch", "Commit", "gemergt", "mergen", "Pull Request", "PR",
               "Worktree", "Push", "gepusht", "Rebase", "Checkout", "Stash", "CI")


def _kg():
    sys.path.insert(0, str(HOOKS_DIR))
    import klartext_gate  # noqa: PLC0415
    return klartext_gate


def _pr(title="Doku", body="", ref="docs-update", state="open") -> dict:
    return {"state": state, "title": title, "body": body, "head": {"ref": ref}}


# --- AC-1 ------------------------------------------------------------------------------

def test_marker_zeichen_entfernt():
    ns = _ns()
    title = "❗ Du: Plan prüfen ✅ erledigt ⏳ wartet ‼️ wichtig ℹ️ Hinweis ⚙ Einstellung"
    out = ns.short_title(title, limit=200)
    for ch in ("❗", "✅", "⏳", "‼", "ℹ", "⚙", "️", "‍"):
        assert ch not in out, (ch, out)
    for word in ("Plan prüfen", "erledigt", "wartet", "wichtig", "Hinweis", "Einstellung"):
        assert word in out, (word, out)


# --- AC-2 ------------------------------------------------------------------------------

def test_slash_befehl_neutralisiert_pfad_bleibt():
    ns = _ns()
    out = ns.short_title("Nach /50-implement dann /clear in core/hooks prüfen", limit=200)
    assert not re.search(r"(?:^|\s)/[A-Za-z0-9]", out), out
    assert "core/hooks" in out, out
    assert "50-implement" in out and "clear" in out, out


# --- AC-3 ------------------------------------------------------------------------------

def test_git_woerter_werden_ersetzt():
    ns = _ns()
    kg = _kg()
    out = ns.short_title("Branch mergen und Worktree aufräumen")
    assert "Arbeitsstand" in out, out
    assert "Arbeitsordner" in out, out
    assert len(out.split()) >= 5, out  # Ersatz statt Luecke
    assert kg.treffer(out) == [], out


# --- AC-4 ------------------------------------------------------------------------------

def test_ersatzwoerter_klartext_sauber_und_fail_open(monkeypatch):
    ns = _ns()
    kg = _kg()
    # Jedes Git-Wort wird durch ein Ersatzwort ersetzt, das MUSTER nicht trifft.
    for wort in GIT_WOERTER:
        out = ns.short_title(f"Alpha {wort} Omega", limit=200)
        assert out.startswith("Alpha ") and out.endswith(" Omega"), (wort, out)
        assert out != "Alpha Omega", (wort, out)  # Ersatzwort statt Luecke
        assert kg.treffer(out) == [], (wort, out)

    # Unbekannter Treffer (ohne Tabelleneintrag) entfaellt wie bisher.
    fake = types.ModuleType("klartext_gate")
    fake.MUSTER = re.compile(r"(Zauberwort)")
    monkeypatch.setitem(sys.modules, "klartext_gate", fake)
    assert ns._git_free("Alpha Zauberwort Omega") == "Alpha Omega"

    # Fail-open: klartext_gate nicht importierbar -> Text unveraendert.
    monkeypatch.setitem(sys.modules, "klartext_gate", None)
    text = "Alpha Branch Omega"
    assert ns._git_free(text) == text


# --- AC-5 ------------------------------------------------------------------------------

def test_body_querverweis_schliesst_nicht_aus():
    ns = _ns()
    out = ns._open_pr_numbers([_pr(body="Folge zu #589, siehe auch #12")])
    assert 589 not in out, out
    assert 12 not in out, out


# --- AC-6 ------------------------------------------------------------------------------

def test_schliesswort_titel_und_branch_zaehlen():
    ns = _ns()
    pulls = [_pr(body="closes #5"), _pr(body="Fixes: #6"), _pr(body="RESOLVED #7"),
             _pr(title="fix(#8): x"), _pr(ref="feat-9-x")]
    out = ns._open_pr_numbers(pulls)
    assert {5, 6, 7, 8, 9} <= out, out


# --- AC-7 ------------------------------------------------------------------------------

def test_leer_fallback_und_laenge():
    ns = _ns()
    wf = _wf()
    leer = ns.choose(_base_raw([_iss(700, title="❗ ✅ ⏳ ‼️ ℹ️ ⚙")]), DONE, [])
    assert leer is not None
    assert leer["n"] == 700
    assert leer["title"] == "Aufgabe #700", leer

    lang = ns.choose(_base_raw([_iss(701, title="Sehr langer Titel " * 20)]), DONE, [])
    assert lang is not None and lang["n"] == 701
    assert 0 < len(lang["title"]) <= 60, lang

    for sug in (leer, lang):
        line = wf.end_state(_data(), suggest=sug)["line"]
        assert "\n" not in line, line
        assert line.startswith("✅ Erledigt"), line


# --- AC-9 ------------------------------------------------------------------------------

def test_version_und_changelog():
    # Seit 4.32.5 (#437) nicht mehr festgenagelt: spaetere Versionen erlaubt,
    # der Abschnitt 4.32.4 muss #593 weiter nennen.
    plugin = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())
    current = plugin["version"]
    as_tuple = lambda v: tuple(int(x) for x in v.split("."))  # noqa: E731
    assert as_tuple(current) >= as_tuple(VERSION), current
    assert f"**Version**: {current}" in (REPO_ROOT / "CLAUDE.md").read_text()
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text()
    m = re.search(rf"^## \[?{re.escape(VERSION)}\]?.*?(?=^## |\Z)", changelog, re.M | re.S)
    assert m, "kein 4.32.4-Abschnitt im CHANGELOG"
    assert "#593" in m.group(0), m.group(0)
