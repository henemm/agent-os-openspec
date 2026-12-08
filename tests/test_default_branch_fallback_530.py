"""Auto-Modus: Default-Branch ohne origin/HEAD, Namenskonflikt, Punkt-Verweise (Issue #530) — AC-1 bis AC-9.

Spec: docs/specs/fix-530-default-branch-fallback.md

Vertraege, die diese Tests festlegen (zusaetzlich zur Spec, umgestellt mit #824):
- Kein Schnitt über Prosa-Überschriften oder fette Punkt-Titel. Die Auto-Modus-Liste
  findet `_list_with` aus `tests/test_ship_default_branch_528.py` über den Aufruf
  `workflow.py auto-ship`.
- Das Verhalten (Fallback `ls-remote --symref`, beide Wege scheitern -> Exit 2 ohne
  Push, Suffix bei nur remote belegtem Namen) prüft tests/test_ship_verhalten_824.py;
  hier bleibt die Reihenfolge der beiden Befehls-Token im Text.
- Verweise `Punkt N` (und `Punkt N und M`) müssen auf einen existierenden Punkt der
  Auto-Modus-Liste derselben Datei zeigen; die Mutationsprobe läuft auf einem festen
  Fixture-Text.
"""

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _befehl_doku import befehl_und_doku  # noqa: E402
from test_ship_default_branch_528 import AUTO_SHIP_CALL, _fail, _list_with, _parts  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
SYNC = REPO_ROOT / "scripts" / "sync_skills.py"
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)

ON = "AUTO_SHIP=on"
OFF = "AUTO_SHIP=off"
SYMREF = "git symbolic-ref --short refs/remotes/origin/HEAD"
LS_REMOTE = "git ls-remote --symref origin HEAD"

REF_PAT = re.compile(r"\bPunkt\s+(\d+)(?:\s+und\s+(\d+))?\b")


# --- Helpers -------------------------------------------------------------------

def _reference_errors(text: str) -> "list[str]":
    """Jeder Verweis „Punkt N“ zeigt auf einen Punkt der Auto-Modus-Liste; leer = in Ordnung."""
    nums = {n for n, _ in _list_with(text, AUTO_SHIP_CALL)}
    errors = []
    for m in REF_PAT.finditer(text):
        for g in m.groups():
            if g is not None and int(g) not in nums:
                errors.append(f"Verweis {m.group(0)!r} zeigt auf keinen Listenpunkt "
                              f"(vorhanden: {sorted(nums)})")
    return errors


# --- AC-1 bis AC-3: Fallback `git ls-remote --symref origin HEAD` ---------------
# test_both_fail_reports_plainly_on_and_as_before_off: ersetzt durch
# tests/test_ship_verhalten_824.py (beide Wege scheitern -> None, Exit 2, kein Push).
# test_commit_point_refers_to_determination_in_push_point: gestrichen (#824), Verweise
# prüft test_every_reference_matches_item_title generisch.

class TestFallback:

    def test_ls_remote_fallback_after_symbolic_ref(self):
        """AC-1: `symbolic-ref` steht vor `ls-remote --symref` (Verhalten: test_ship_verhalten_824)."""
        text = befehl_und_doku("60-validate")
        missing = [s for s in (SYMREF, LS_REMOTE) if s not in text]
        assert not missing, f"AC-1: Befehls-Token fehlen: {missing}"
        assert text.index(SYMREF) < text.index(LS_REMOTE), \
            "AC-1: `ls-remote --symref` steht vor `symbolic-ref` (soll zweiter Weg sein)"


# --- AC-4: Namenskonflikt -------------------------------------------------------
# test_conflict_local_or_remote_gets_suffix: ersetzt durch
# tests/test_ship_verhalten_824.py::test_name_only_on_remote_gets_suffix (#824).


# --- AC-5, AC-6: Verweise „Punkt N“ -------------------------------------------

FIXTURE = """Bei `AUTONOMY=auto`:

1. **Prüfen** — `python3 .claude/hooks/workflow.py auto-ship`, davon hängt Punkt 2 ab.
2. **Sichern** — Default-Branch wie in Punkt 3 ermitteln.
3. **Senden** — Verbot aus Punkt 3 gilt; Nach Punkt 2 und 3 weiter.

Abschluss, siehe Punkt 3.
"""


class TestPointReferences:

    def test_every_reference_matches_item_title(self):
        """AC-5: jeder Verweis „Punkt N“ zeigt auf einen existierenden Punkt der Auto-Modus-Liste."""
        wrong = []
        for name, text in _parts():
            wrong += [f"  {name}: {e}" for e in _reference_errors(text)]
        _fail("AC-5", wrong)

    def test_wrong_reference_is_detected(self):
        """AC-6: Mutationsprobe auf festem Fixture-Text — Verweis ins Leere wird erkannt."""
        assert _reference_errors(FIXTURE) == []
        mutations = {
            "Verweis auf Punkt 7": FIXTURE.replace("Verbot aus Punkt 3", "Verbot aus Punkt 7"),
            "Punkt N und M ins Leere": FIXTURE.replace("Nach Punkt 2 und 3", "Nach Punkt 2 und 9"),
            "Liste gekürzt": FIXTURE.replace("3. **Senden** — Verbot aus Punkt 3 gilt; "
                                             "Nach Punkt 2 und 3 weiter.\n", ""),
        }
        wrong = []
        for label, mutated in mutations.items():
            if mutated == FIXTURE:
                wrong.append(f"  Mutation {label!r} hat den Text nicht verändert")
            elif not _reference_errors(mutated):
                wrong.append(f"  Mutation {label!r} wird nicht erkannt")
        _fail("AC-6", wrong)


# --- AC-7: 4000-Zeichen-Fenster aus #472/#489 ----------------------------------

class TestWindow:

    def test_deploy_sentence_within_4000_chars(self):
        """AC-7 (#824 Marker statt Satz): `AUTO_SHIP=off` liegt weniger als 4000 Zeichen nach dem
        ersten `AUTONOMY=auto`; Marker `AUTO_SHIP=on` und `AUTO_SHIP=off` vorhanden."""
        text = befehl_und_doku("60-validate")
        assert ON in text and OFF in text, "AC-7: Marker on/off fehlen"
        start = text.index("AUTONOMY=auto")
        at = text.find(OFF, start)
        assert at != -1, "AC-7: kein `AUTO_SHIP=off` nach `AUTONOMY=auto`"
        dist = at + len(OFF) - start
        assert dist < 4000, f"AC-7: `AUTO_SHIP=off` erst {dist} Zeichen nach `AUTONOMY=auto`"


# --- AC-8: Skill-Sync -----------------------------------------------------------

def test_skills_in_sync():
    """AC-8: skills/60-validate/SKILL.md ist aus core/commands/60-validate.md generiert."""
    res = subprocess.run([sys.executable, str(SYNC), "--check"], capture_output=True,
                         text=True, cwd=str(REPO_ROOT), timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr


# --- AC-9: CHANGELOG ------------------------------------------------------------

def test_changelog_mentions_530():
    """AC-9: CHANGELOG.md nennt #530 (release-fest, ohne Anker; #817)."""
    assert_changelog_mentions(530)
