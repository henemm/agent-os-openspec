"""Gegenprüfung alt/neu der Ablaufschritte (Issue #740, AC-13 und AC-14).

Spec: docs/specs/feat-740-texte-kuerzen.md.

Die Baseline `tests/fixtures/ablauf_740.json` hält je Befehl die Ablaufschritte vom
Stand 4.37.0 (erzeugt mit `tests/_ablauf_740.py`, derselben Extraktion wie hier):
`workflow.py`-Unterkommandos, `Agent(subagent_type=…)`-Typen, Skill-Selbstaufrufe und
weitere Skript-Aufrufe. Die gekürzten Befehle müssen je Befehl eine Obermenge sein.
Einzige erlaubte Lücken stehen in `EXCEPTIONS`: das Phasenende von 10/20/30/40/50
ruft statt `autonomy`, `context` und `handoff --same --start` nur noch
`workflow.py chain <nächster-skill>` auf.

`test_new_is_superset_of_baseline` ist schon auf dem Ist-Stand grün
(Selbstkonsistenz, Test Plan Punkt 4) und muss nach der Kürzung grün bleiben.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ablauf_740 as ablauf  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_PY = REPO_ROOT / "core" / "hooks" / "workflow.py"

_CHAIN_GRUND = ("Phasenende als Code (#740): `workflow.py chain <nächster-skill>` bündelt "
                "Autonomie-Abfrage, Kontext-Prüfung und Übergabe an eine frische Sitzung "
                "(`handoff --same --start`); das alte Unterkommando bleibt bestehen.")


def _exc(befehl: str, wert: str) -> dict:
    return {"befehl": befehl, "art": "workflow", "wert": wert, "ersatz": "chain",
            "grund": _CHAIN_GRUND}


EXCEPTIONS = [
    _exc("10-context", "autonomy"), _exc("10-context", "context"),
    _exc("10-context", "handoff"),
    _exc("20-analyse", "autonomy"), _exc("20-analyse", "context"),
    _exc("20-analyse", "handoff"),
    _exc("30-write-spec", "context"), _exc("30-write-spec", "handoff"),
    _exc("40-tdd-red", "context"), _exc("40-tdd-red", "handoff"),
    _exc("50-implement", "context"), _exc("50-implement", "handoff"),
    # #1491: Step 6 ruft `auto-green` in jedem Modus, die Autonomie-Abfrage entfällt.
    {"befehl": "50-implement", "art": "workflow", "wert": "autonomy", "ersatz": "auto-green",
     "grund": ("GREEN-Freigabe ohne PO (#1491): `workflow.py auto-green` gilt in jedem "
               "Modus, eine Verzweigung nach `autonomy` gibt es in Step 6 nicht mehr.")},
    # #803: Strukturprüfung der Spec als Code statt Haiku-Agent.
    {"befehl": "30-write-spec", "art": "agent", "wert": "spec-validator",
     "ersatz": "spec-check",
     "grund": ("Spec-Prüfung als Code (#803): `workflow.py spec-check` nutzt "
               "`check_spec_content`, dieselbe Regel wie Freigabe- und CI-Spec-Gate, "
               "ohne Agent; der Agent bleibt für direkte Aufrufe bestehen.")},
]


def _excepted(befehl: str, art: str, wert: str) -> bool:
    return any(e["befehl"] == befehl and e["art"] == art and e["wert"] == wert
               for e in EXCEPTIONS)


def test_new_is_superset_of_baseline():
    """AC-13: je Befehl und Art enthält der neue Stand alle Ablaufschritte der Baseline."""
    baseline = ablauf.load_baseline()
    current = ablauf.extract_all()
    assert baseline, "Baseline tests/fixtures/ablauf_740.json ist leer"
    missing = []
    for befehl, kinds in baseline.items():
        if befehl not in current:
            missing.append(f"{befehl}: Befehl fehlt ganz")
            continue
        for art in ablauf.KINDS:
            for wert in kinds.get(art, []):
                if wert in current[befehl].get(art, []) or _excepted(befehl, art, wert):
                    continue
                missing.append(f"{befehl}: {art} `{wert}`")
    assert not missing, (
        "Ablaufschritte gegenüber Stand 4.37.0 verloren (weder im Befehl noch in "
        "EXCEPTIONS):\n  " + "\n  ".join(missing))


def test_exceptions_justified():
    """AC-14: jede Ausnahme ist begründet, betrifft einen echten Baseline-Schritt und
    verweist auf einen vorhandenen Ersatz (`workflow.py chain`)."""
    assert EXCEPTIONS, "Ausnahmeliste ist leer"
    baseline = ablauf.load_baseline()
    current = ablauf.extract_all()
    problems = []
    for e in EXCEPTIONS:
        assert set(e) == {"befehl", "art", "wert", "ersatz", "grund"}, e
        label = f"{e['befehl']}: {e['art']} `{e['wert']}`"
        if not str(e["grund"]).strip():
            problems.append(f"{label}: Begründung fehlt")
        if e["wert"] not in baseline.get(e["befehl"], {}).get(e["art"], []):
            problems.append(f"{label}: steht gar nicht in der Baseline")
        # Der Ersatz ist immer ein `workflow.py`-Unterkommando (#803: auch für art "agent").
        if e["ersatz"] not in current.get(e["befehl"], {}).get("workflow", []):
            problems.append(f"{label}: Ersatz `workflow.py {e['ersatz']}` fehlt im "
                            f"Befehlstext core/commands/{e['befehl']}.md")
    sys.path.insert(0, str(WORKFLOW_PY.parent))
    import workflow  # noqa: PLC0415
    for ersatz in sorted({e["ersatz"] for e in EXCEPTIONS}):
        if ersatz not in workflow.COMMANDS:
            problems.append(f"Unterkommando `workflow.py {ersatz}` fehlt in workflow.COMMANDS")
    assert not problems, "Ausnahmeliste nicht gedeckt:\n  " + "\n  ".join(problems)
