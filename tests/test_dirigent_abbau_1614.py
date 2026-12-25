"""#1614: neuer Dirigent (dirigent_herdr*) ist entfernt, keine Verweise mehr."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODULE = [
    "dirigent_herdr", "dirigent_herdr_abnahme", "dirigent_herdr_epic",
    "dirigent_herdr_limit", "dirigent_herdr_plaetze", "dirigent_herdr_schritte",
    "dirigent_meldung",
]
MUSTER = re.compile(r"dirigent_herdr|dirigent_meldung|_abnahme_ohne_gh_1152")
SELF = Path(__file__).resolve()


def test_ac1_module_gelöscht():
    # GIVEN Framework nach Abbau WHEN core/hooks geprüft THEN keine der 7 Dateien
    übrig = [m for m in MODULE if (ROOT / "core" / "hooks" / f"{m}.py").exists()]
    assert not übrig, f"noch vorhanden: {übrig}"


def test_ac2_tests_und_fixture_entfernt():
    tests = list((ROOT / "tests").glob("test_dirigent_herdr_*.py"))
    assert not tests, f"alte Testdateien: {[t.name for t in tests]}"
    assert "_abnahme_ohne_gh_1152" not in (ROOT / "tests" / "conftest.py").read_text()


def test_ac3_keine_verweise():
    dateien = [p for d in ("core", "tests", "hooks") for p in (ROOT / d).rglob("*")
               if p.is_file() and p.suffix in {".py", ".json", ".md", ".sh", ".yaml", ".yml"}
               and p.resolve() != SELF and "__pycache__" not in p.parts]
    dateien += [ROOT / "docs" / "architektur.md", ROOT / "docs" / "bedienung.md"]
    treffer = [str(p.relative_to(ROOT)) for p in dateien if MUSTER.search(p.read_text(errors="ignore"))]
    assert not treffer, f"Verweise in: {treffer}"


def test_ac3_leitstand_label_vertrag_bleibt():
    text = (ROOT / "docs" / "bedienung.md").read_text()
    assert "openspec.rolle" in text and "openspec.stand" in text
