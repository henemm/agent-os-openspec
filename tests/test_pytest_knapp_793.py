"""#793: Standard-Testaufrufe in Befehlstexten und Agenten-Briefs sind knapp."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core" / "hooks"))

KNAPP = "--no-header -rfE --tb=short"


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_kein_verboser_pytest_lauf_im_kontext():
    """Kein Befehlstext/Agenten-Brief ruft `pytest ... -v` ohne Umleitung in eine Datei auf."""
    offenders = []
    for path in list((ROOT / "core" / "commands").glob("*.md")) + list((ROOT / "core" / "agents").glob("*.md")):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for m in re.finditer(r"pytest[^`\n]*", line):
                call = m.group(0)
                if re.search(r"\s-v\b", call) and ">" not in call:
                    offenders.append(f"{path.name}:{n}: {call}")
                if re.search(r"\s-v\b", call) and ">" in call:
                    offenders.append(f"{path.name}:{n} (-v in Datei, knapp reicht): {call}")
    assert not offenders, offenders


def test_standardaufrufe_nennen_knappe_optionen():
    for rel in ("core/commands/40-tdd-red.md", "core/agents/implementation-validator.md",
                "core/agents/test-runner.md", "docs/arbeitsweise.md"):
        assert KNAPP in _read(rel), rel


def test_gesamtlauf_einmal_je_phase():
    """#823: statt Prosa „einmal je Phase“ steht der Gesamtlauf-Aufruf genau einmal (Step 8d)."""
    calls = _read("core/commands/50-implement.md").count("hooks/qa_gate.py --run")
    assert calls == 1, f"50-implement.md ruft qa_gate.py --run {calls}x auf, erwartet genau 1x"


def test_qa_gate_hinweis_nennt_knappen_aufruf():
    assert KNAPP in _read("core/hooks/qa_gate.py")


def test_qa_gate_urteil_auf_knapper_ausgabe(tmp_path):
    import qa_gate
    gruen = tmp_path / "g.txt"
    gruen.write_text("........                                [100%]\n8 passed in 0.12s\n")
    rot = tmp_path / "r.txt"
    rot.write_text(".F.\n=========================== short test summary info ============================\n"
                   "FAILED tests/test_x.py::test_a - assert 1 == 2\n1 failed, 2 passed in 0.10s\n")
    assert qa_gate.validate_test_output(str(gruen), trusted=True)[0] is True
    assert qa_gate.validate_test_output(str(rot), trusted=True)[0] is False
