"""Prüfbasis je Datei im eigenen Git-Repo (Issue #1598).

Liegt ein geprüfter Prüfling in einem ANDEREN Git-Repo als dem Bau-Repo des
Workflows, muss #289 (Aufsetzen auf main) und die Nachprüfung (#1006) für ihn
gelten: Prüfbasis und Blob entstehen im Repo der Datei, validate erkennt ein
konfliktfreies Aufsetzen, und eine Abweichung, die #289 nicht überlebt, öffnet
die Nachprüfung (statt der Sackgasse „ohne Prüfbasis nie“ + Limit #578).
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_adversary_nachpruefung_1006 as t  # noqa: E402
from test_adversary_nachpruefung_1006 import inproc  # noqa: E402,F401  (Fixture)

KB_REL = "katalog/befehle.yaml"


def _kb(root: Path) -> Path:
    """Fremdes Repo `kb` (nicht unter dem Bau-Repo) mit eigener Änderung an Zeile 30."""
    kb = root / "kb"
    kb.mkdir(parents=True)
    t._git(kb, "init", "-q", "-b", "main")
    t._write_lines(kb, KB_REL, t.LINES)
    base = t._commit(kb, "base")
    t._git(kb, "update-ref", "refs/remotes/origin/main", base)
    t._git(kb, "checkout", "-q", "-b", "feature")
    own = list(t.LINES)
    own[29] = t.OWN_LINE
    t._write_lines(kb, KB_REL, own)
    t._commit(kb, "eigene Aenderung")
    return kb


def _project(root: Path, results=("VERIFIED",)):
    """Bau-Repo wie in #1006, der Dialog verweist zusätzlich auf die Datei im Fremdrepo."""
    kb = _kb(root)
    kbfile = str(kb / KB_REL)
    orig = t._dialog_body

    def body(verdict: str = "VERIFIED") -> str:
        return orig(verdict).replace(
            "## Dialog", f"- [x] AC-9: Fremdrepo belegt — Beweis: Testlauf\n"
            f"  Code reference: {kbfile}:30\n\n## Dialog", 1)

    t._dialog_body = body
    try:
        proj = t._project(root, results)
    finally:
        t._dialog_body = orig
    return proj, kb, kbfile


def _advance_kb(kb: Path, change) -> None:
    t._git(kb, "checkout", "-q", "main")
    change(kb)
    sha = t._commit(kb, "upstream")
    t._git(kb, "update-ref", "refs/remotes/origin/main", sha)
    t._git(kb, "checkout", "-q", "feature")


def _same_line(kb: Path) -> None:
    lines = list(t.LINES)
    lines[29] = "line_30 = 'upstream'"
    t._write_lines(kb, KB_REL, lines)


def _far(kb: Path) -> None:
    lines = list(t.LINES)
    lines[2] = "line_3 = 'upstream'"
    t._write_lines(kb, KB_REL, lines)


def _rebase_resolved(kb: Path) -> None:
    res = t._git(kb, "rebase", "main", check=False)
    assert res.returncode != 0
    resolved = list(t.LINES)
    resolved[29] = "line_30 = 'eigene Aenderung + upstream'"
    t._write_lines(kb, KB_REL, resolved)
    t._git(kb, "add", KB_REL)
    t._git(kb, "rebase", "--continue")


def test_stempel_schreibt_pruefbasis_fuer_fremdrepo_datei(tmp_path):
    proj, kb, kbfile = _project(tmp_path)
    text = (proj / t.DIALOG_REL).read_text()
    assert f"{kbfile}" in text.split("## Prüfbasis", 1)[1], text


def test_konfliktfreies_aufsetzen_im_fremdrepo_gilt_weiter(tmp_path):
    proj, kb, _ = _project(tmp_path)
    _advance_kb(kb, _far)
    t._git(kb, "rebase", "-q", "main")
    ok, msg = t._valid(proj)
    assert ok, f"#289 muss auch im Fremdrepo gelten: {msg}"


def test_konflikt_im_fremdrepo_oeffnet_nachpruefung(tmp_path):
    # zwei VERIFIED: Nacharbeit (#1081) öffnet nichts, nur der neue Hauptstand (#1006)
    proj, kb, kbfile = _project(tmp_path, ("VERIFIED", "VERIFIED"))
    t._assert_blocked(t._gate(proj))  # Kontrolle: Limit #578 sperrt
    _advance_kb(kb, _same_line)
    _rebase_resolved(kb)
    ok, msg = t._valid(proj)
    assert not ok and "befehle.yaml" in msg, msg
    t._assert_allowed(t._gate(proj))


def test_eigene_nacharbeit_im_fremdrepo_bleibt_gesperrt(tmp_path):
    proj, kb, _ = _project(tmp_path, ("VERIFIED", "VERIFIED"))
    t._write_lines(kb, KB_REL, t.LINES[:-1] + ["line_40 = 'heimlich'"])
    t._git(kb, "add", "-A")
    ok, msg = t._valid(proj)
    assert not ok
    t._assert_blocked(t._gate(proj))


# --- Altdialog ohne Prüfbasis (#1598, 4.118.8 stempelte erst später) -----------------

def _strip_base(proj: Path) -> None:
    art = proj / t.DIALOG_REL
    art.write_text(art.read_text().rsplit("## Prüfbasis", 1)[0])
    assert "## Prüfbasis" not in art.read_text()


def test_altdialog_ohne_pruefbasis_mit_abweichung_oeffnet_nachpruefung(tmp_path, inproc):
    proj = t._due_project(tmp_path / "alt")
    _strip_base(proj)
    ad, _ = inproc(proj)
    assert t._recheck(ad)(t._read_state(proj)) is True
    t._assert_allowed(t._gate(proj))


def test_altdialog_ohne_abweichung_bleibt_zu(tmp_path, inproc):
    proj = t._project(tmp_path / "alt-ok", ("VERIFIED",))
    _strip_base(proj)
    ad, _ = inproc(proj)
    assert t._recheck(ad)(t._read_state(proj)) is False
    t._assert_blocked(t._gate(proj))


def test_altdialog_mit_zwei_verified_bleibt_zu(tmp_path, inproc):
    proj = t._due_project(tmp_path / "alt-zwei", results=("VERIFIED", "VERIFIED"))
    _strip_base(proj)
    ad, _ = inproc(proj)
    assert t._recheck(ad)(t._read_state(proj)) is False
    t._assert_blocked(t._gate(proj))
