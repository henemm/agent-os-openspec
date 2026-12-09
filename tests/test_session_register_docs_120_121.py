"""Dokument-ACs zu fix-120-121-session-register (AC-34, AC-35; AC-18 mit #825 gestrichen).

Der Issue-Claim (#121) lebt nicht im Code allein: er muss aus `/00-intake`
heraus aufgerufen werden, sobald die Issue-Nummer bekannt ist. Ohne den
Aufruf in den beiden Command-Dateien bleibt der neue `claim`-Modus toter Code.

`core/commands/00-intake.md` und `skills/00-intake/SKILL.md` sind bewusst zwei
unabhaengig gepflegte Kopien (Known Limitation der Spec) — beide werden hier
einzeln geprueft, damit ein Drift zwischen ihnen auffaellt.
"""

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

COMMAND_FILE = REPO_ROOT / "core" / "commands" / "00-intake.md"
SKILL_FILE = REPO_ROOT / "skills" / "00-intake" / "SKILL.md"
# Anker der Track-Bewertung (#825): der Kopf des Ausgabeblocks an den PO
# („## Intake-Bewertung: …“ im Codeblock), keine Prosa-Ueberschrift. Der Claim braucht
# keinen laufenden Workflow und gehoert daher vor die Track-Bewertung.
# Wortlaut bewusst festgeschrieben (#817): Ausgabeblock, der woertlich beim PO ankommt
TRACK_MARKER = "## Intake-Bewertung:"


def _read(path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(REPO_ROOT)} existiert nicht"
    return path.read_text(encoding="utf-8")


# AC-18 (feat-106 AC-11 als ueberholt markiert): Test mit #825 gestrichen — die
# historische Spec wurde einmalig ergaenzt, der Test prueft nur deren Prosa
# (Begruendung: docs/artifacts/wortlaut-tests-825/streichungen.md).


# ---------------------------------------------------------------------------
# AC-34 / AC-35 — Claim-Aufruf in beiden Intake-Dateien
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("path,invocation", [
    pytest.param(
        COMMAND_FILE,
        "python3 .claude/hooks/session_singleton_guard.py claim --issue",
        id="core/commands/00-intake.md",
    ),
    pytest.param(
        SKILL_FILE,
        "python3 ${_H}/session_singleton_guard.py claim --issue",
        id="skills/00-intake/SKILL.md",
    ),
])
def test_intake_claims_issue_before_track_assessment(path, invocation):
    """AC-34/AC-35: der Claim-Aufruf steht VOR der Track-Bewertung.

    Platzierung ist Teil der AC: erst beim Workflow-Start zu claimen waere zu
    spaet — im Fast Track entsteht nie ein Workflow, und genau dort will man
    trotzdem wissen, wer an Issue #N sitzt.
    """
    text = _read(path)

    assert invocation in text, (
        f"{path.name} ruft den Claim nicht auf (erwartet: {invocation!r})"
    )

    heading_pos = text.find(TRACK_MARKER)
    assert heading_pos != -1, f"{path.name}: Ausgabeblock {TRACK_MARKER!r} nicht gefunden"

    claim_pos = text.find(invocation)
    assert claim_pos < heading_pos, (
        f"{path.name}: Claim-Aufruf steht hinter der Track-Bewertung "
        f"(Position {claim_pos} vs. {heading_pos})"
    )
