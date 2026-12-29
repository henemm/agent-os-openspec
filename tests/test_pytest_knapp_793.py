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
    for rel in ("core/agents/implementation-validator.md", "docs/arbeitsweise.md"):
        assert KNAPP in _read(rel), rel


