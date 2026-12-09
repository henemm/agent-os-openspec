"""Issue #580: CLAUDE.md verschlanken — Groessenwaechter und Pinn-Tests.

CLAUDE.md wird in jedem Hauptzug und jedem Teilagenten-Start mitgelesen. Sie
behaelt nur, was in jedem Zug gelten muss; Nachschlagewissen steht in
docs/architektur.md.
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CLAUDE_MD = REPO_ROOT / "CLAUDE.md"
ARCHITEKTUR = REPO_ROOT / "docs" / "architektur.md"

BUDGET_BYTES = 12 * 1024

# #828: test_architektur_has_moved_sections gestrichen (AC #580 erfuellt; Begruendung
# docs/artifacts/wortlaut-doku-828/streichungen.md).


def _headings(text: str) -> list[str]:
    return [m.group(1) for m in re.finditer(r"^#{2,4} (.+)$", text, re.M)]


def test_claude_md_within_budget():
    size = len(CLAUDE_MD.read_bytes())
    assert size <= BUDGET_BYTES, (
        f"CLAUDE.md hat {size} Bytes, Budget {BUDGET_BYTES} (#580). "
        "Nachschlagewissen gehoert nach docs/architektur.md.")


def test_claude_md_links_architektur():
    assert "docs/architektur.md" in CLAUDE_MD.read_text(encoding="utf-8")
    assert ARCHITEKTUR.is_file()


# Wortlaut bewusst festgeschrieben (#817): PO verlangt den Abschnitt Rollen und Zusammenarbeit wortgleich in jedem Repo
def test_claude_md_keeps_core_rules():
    """#828: nur die festgeschriebene Ueberschrift plus Schnittstellen-Tokens
    (Versionszeile, Issue-Marker, Pfade, Skriptname); keine Prosa-Anker."""
    text = CLAUDE_MD.read_text(encoding="utf-8")
    heads = _headings(text)
    assert any("Rollen und Zusammenarbeit" in h for h in heads), \
        "CLAUDE.md ohne Abschnitt 'Rollen und Zusammenarbeit'"
    assert re.search(r"^\*\*Version\*\*: \d+\.\d+\.\d+", text, re.M)
    assert "#165" in text, "Regel Hook-Pfade (#165) fehlt"
    assert "core/hooks/" in text and "core/agents/" in text, "Regel Infrastruktur-Schutz fehlt"
    assert "skills/" in text and "sync_skills.py" in text, "Regel generierte skills/ fehlt"


def test_reference_facts_still_documented():
    """#828: nur Schnittstellen (Funktionsnamen der hook_utils.py-Zeile, Skript- und
    Ordnerpfade); Prosa-Marker und die Modell-Tabellenzeile entfallen."""
    both = CLAUDE_MD.read_text(encoding="utf-8") + "\n" + ARCHITEKTUR.read_text(encoding="utf-8")
    zeilen = [z for z in both.splitlines() if "core/hooks/hook_utils.py" in z]
    for fn in ("read_state_text", "atomic_write_text", "is_stop_locked"):
        assert any(fn in z for z in zeilen), fn
    assert "scripts/sync_cloud_agents.py" in both and ".claude/agents/" in both
