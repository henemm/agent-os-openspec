"""#1631: adversary_dialog.py tick — Abhaken der Pruefliste nur mit Beleg aus ## Dialog."""
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import adversary_dialog as ad  # noqa: E402

BELEG = "pytest zeigt 3 passed fuer tick"

PROTOKOLL = f"""# Adversary Dialog — wf
Spec: docs/specs/fast/x.md

## Checkliste
- [ ] AC-1: Erster Punkt mit genug Text
- [ ] AC-2: Zweiter Punkt mit genug Text
- [ ] AC-3: Spaeter Punkt — NACHGELAGERT

## Dialog

### Runde 1
**Adversary:** Beweis fuer AC-2?
**Implementierer:** {BELEG}, Code reference: a.py:1

### Runde 2
**Adversary:** ok
**Implementierer:** ok
"""


def _cli(path, *args):
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "adversary_dialog.py"), "tick", str(path), *args],
        capture_output=True, text=True)


def _prot(tmp_path, text=PROTOKOLL):
    p = tmp_path / "adversary-dialog.md"
    p.write_text(text)
    return p


def test_ac1_tick_mit_beleg_hakt_ab(tmp_path):
    p = _prot(tmp_path)
    r = _cli(p, "AC-2", "--beleg", BELEG)
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"- [x] AC-2: Zweiter Punkt mit genug Text — Beleg: {BELEG}" in p.read_text()
    assert "- [ ] AC-1" in p.read_text()


def test_ac1_leerraum_normalisiert(tmp_path):
    p = _prot(tmp_path)
    assert _cli(p, "AC-2", "--beleg", "pytest  zeigt\n3 passed fuer tick").returncode == 0


def test_ac2_beleg_nicht_im_dialog_abgelehnt(tmp_path):
    p = _prot(tmp_path)
    vorher = p.read_text()
    for args in (["AC-2", "--beleg", "Erster Punkt mit genug Text"],  # nur in Checkliste
                 ["AC-2", "--beleg", "  "], ["AC-2"]):
        assert _cli(p, *args).returncode == 1
    assert p.read_text() == vorher


def test_ac3_kein_oder_mehrdeutiger_punkt(tmp_path):
    p = _prot(tmp_path)
    vorher = p.read_text()
    assert _cli(p, "AC-9", "--beleg", BELEG).returncode == 1
    assert _cli(p, "Punkt mit genug", "--beleg", BELEG).returncode == 1  # trifft zwei
    assert p.read_text() == vorher
    assert _cli(p, "Zweiter Punkt", "--beleg", BELEG).returncode == 0  # eindeutiger Textteil


def test_ac4_nachgelagert_abgelehnt(tmp_path):
    p = _prot(tmp_path)
    vorher = p.read_text()
    assert _cli(p, "AC-3", "--beleg", BELEG).returncode == 1
    assert p.read_text() == vorher


def test_ac5_idempotent(tmp_path):
    p = _prot(tmp_path)
    assert _cli(p, "AC-2", "--beleg", BELEG).returncode == 0
    nachher = p.read_text()
    assert _cli(p, "AC-2", "--beleg", BELEG).returncode == 0
    assert p.read_text() == nachher


def test_ac6_validate_akzeptiert_checkliste(tmp_path):
    text = PROTOKOLL.replace(" — NACHGELAGERT", "")
    p = _prot(tmp_path, text)
    for ac in ("AC-1", "AC-2", "AC-3"):
        assert _cli(p, ac, "--beleg", BELEG).returncode == 0
    _ok, msg = ad.validate_dialog_artifact(str(p))
    assert "noch offen" not in msg and "Keine Checklisten" not in msg


def test_ac7_befehlstexte_nennen_tick():
    for rel in ("core/commands/50-implement.md", "core/agents/implementation-validator.md"):
        t = (REPO_ROOT / rel).read_text()
        assert "adversary_dialog.py tick" in t, rel


SCAFFOLD = PROTOKOLL.replace(
    "- [ ] AC-1: Erster Punkt mit genug Text\n",
    "- [ ] **AC-1:** Erster Punkt mit genug Text\n"
    "- [ ] **AC-10:** Zehnter Punkt mit genug Text\n")


def test_f001_scaffold_kennung_fett_und_grenze(tmp_path):
    p = _prot(tmp_path, SCAFFOLD)
    assert _cli(p, "AC-1", "--beleg", BELEG).returncode == 0
    t = p.read_text()
    assert f"- [x] **AC-1:** Erster Punkt mit genug Text — Beleg: {BELEG}" in t
    assert "- [ ] **AC-10:** Zehnter Punkt mit genug Text\n" in t
    # erneut AC-1: bereits abgehakt, AC-10 darf nicht abgehakt werden
    assert _cli(p, "AC-1", "--beleg", BELEG).returncode == 0
    assert p.read_text() == t


def test_f002_crlf_bleibt_erhalten(tmp_path):
    p = tmp_path / "adversary-dialog.md"
    p.write_bytes(PROTOKOLL.replace("\n", "\r\n").encode())
    assert _cli(p, "AC-2", "--beleg", BELEG).returncode == 0
    raw = p.read_bytes()
    assert b"\r\n" in raw and b"\n" not in raw.replace(b"\r\n", b"")
    assert f"- [x] AC-2: Zweiter Punkt mit genug Text — Beleg: {BELEG}\r\n".encode() in raw


def test_f003_marker_nur_zitiert_ist_abhakbar(tmp_path):
    text = PROTOKOLL.replace(
        "- [ ] AC-3: Spaeter Punkt — NACHGELAGERT\n",
        "- [ ] AC-3: Spaeter Punkt — NACHGELAGERT\n"
        "- [ ] AC-4: Zeile mit — NACHGELAGERT wird abgelehnt\n")
    p = _prot(tmp_path, text)
    assert _cli(p, "AC-4", "--beleg", BELEG).returncode == 0
    assert "- [x] AC-4: Zeile mit — NACHGELAGERT wird abgelehnt — Beleg:" in p.read_text()
    assert _cli(p, "AC-3", "--beleg", BELEG).returncode == 1
