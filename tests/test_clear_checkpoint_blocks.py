"""Phasenende der fünf Phasen-Commands (Issue #107, umgestellt mit #740).

Bis 4.37.0 endeten 10/20/30/40/50 mit einem /clear-Checkpoint-Gerüst
(Anweisung, Positiv-Block ✅, Negativ-Block ⚠️). Seit #662/#663 ist es ohne
Wirkung, den Stand trägt die Übergabe-Datei aus #739. #740 (Regel c der Spec
docs/specs/feat-740-texte-kuerzen.md) entfernt das Gerüst ersatzlos; das
Phasenende ist ein Aufruf `workflow.py chain <nächster-skill>`.

Diese Tests stellen sicher, dass das Gerüst nicht zurückkehrt, die alten
pauschalen Behauptungen nicht wieder auftauchen und jeder Phasen-Command den
Folge-Befehl als ❗Du-Zeile für den Fall `CHAIN=stop` nennt.
"""

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
COMMANDS_DIR = REPO_ROOT / "core" / "commands"

FOLLOW_COMMAND = {
    "10-context.md": "20-analyse",
    "20-analyse.md": "30-write-spec",
    "30-write-spec.md": "40-tdd-red",
    "40-tdd-red.md": "50-implement",
    "50-implement.md": "60-validate",
}

SCAFFOLD_MARKERS = [
    "**Gesichert auf der Platte:**",
    "✅ **`/clear` ist jetzt gefahrlos**",
    "⚠️ **`/clear` jetzt NICHT**",
    "### Checkpoint prüfen (Anweisung an dich — nicht ausgeben)",
    "### Ausgabe A: Positiv-Block",
    "### Ausgabe B: Negativ-Block",
]
LEGACY_MARKERS = [
    "liegt sicher auf der Platte",
    "Bei kleinem Kontext optional",
]


def _read(name: str) -> str:
    return (COMMANDS_DIR / name).read_text(encoding="utf-8")


# Wortlaut bewusst festgeschrieben (#817): Regressionssperre gegen Rueckkehr genau dieses Geruests (Ausgabeblock beim PO)
@pytest.mark.parametrize("name", list(FOLLOW_COMMAND) + ["60-validate.md"])
def test_no_checkpoint_scaffold(name):
    text = _read(name)
    found = [m for m in SCAFFOLD_MARKERS + LEGACY_MARKERS if m in text]
    assert not found, f"{name}: Checkpoint-Gerüst ist zurück: {found}"


@pytest.mark.parametrize("name,follow", list(FOLLOW_COMMAND.items()))
def test_phase_end_calls_chain_with_follow_command(name, follow):
    text = _read(name)
    assert re.search(rf"workflow\.py chain {re.escape(follow)}\b", text), (
        f"{name}: Phasenende ruft `workflow.py chain {follow}` nicht auf")
    for state in ("CHAIN=call", "`stop`", "`handoff`"):
        assert state in text, f"{name}: Zustand {state} am Phasenende nicht behandelt"
    assert f"❗ Du: `/{follow} #<N>`" in text, (
        f"{name}: ❗Du-Zeile `/{follow} #<N>` für `CHAIN=stop` fehlt")


# Wortlaut bewusst festgeschrieben (#817): Ausgabeblock-Überschrift an den PO; der Parser aus #597 (test_vorlagen_klartext_597.output_blocks) erkennt Ausgabeblöcke an „Ausgabe“ in der Überschrift
@pytest.mark.parametrize("name", list(FOLLOW_COMMAND))
def test_summary_stays_single_and_last(name):
    """Die fachliche Zusammenfassung an den PO bleibt, genau ein `---`-Block davon."""
    text = _read(name)
    heading = "### Freigabe-Ausgabe" if name == "30-write-spec.md" else "### Ausgabe: Zusammenfassung"
    assert text.count(heading) == 1, f"{name}: Zusammenfassung „{heading}“ fehlt oder doppelt"
