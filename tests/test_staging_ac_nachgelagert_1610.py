"""#1610: Weg für Staging-AC (Nachweis erst nach Deploy) auffindbar machen."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import test_ci_nachweis_444 as t444  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def test_sperrmeldung_nennt_nachgelagert_weg(tmp_path):
    """AC-1: offener Punkt ohne Markierung -> Meldung nennt den vorgesehenen Weg."""
    ad = t444._adversary_dialog()
    spec = t444._write(tmp_path, "spec.md", t444.SPEC_VALIDATOR)
    art = t444._write(tmp_path, "dialog.md",
                      t444._deferred_dialog(spec.name, [t444.CHECKED_AC1, "- [ ] AC-9 offen ohne Marker"]))
    valid, msg, _kind = ad.validate_dialog_artifact_ex(str(art), file_check=t444._no_hash_check)
    assert valid is False
    assert "(nachgelagert)" in msg and "workflow.py nachweis" in msg, msg


def test_spec_anleitung_nennt_nachgelagert():
    """AC-3: Befehl und Agent nennen das Label für Nach-Deploy-ACs."""
    for rel in ("core/commands/30-write-spec.md", "core/agents/spec-writer.md"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "(nachgelagert)" in text and "Deploy" in text, rel
