"""Auto-Modus: Ausliefer-Pfad bei Checkout auf dem Default-Branch (Issue #528) — AC-1 bis AC-10.

Spec: docs/specs/fix-528-ship-default-branch.md

Vertraege, die diese Tests festlegen (zusaetzlich zur Spec, umgestellt mit #824):
- Kein Schnitt über Prosa-Überschriften oder fette Punkt-Titel. Die Auto-Modus-Liste
  ist die nummerierte Liste, die den Aufruf `workflow.py auto-ship` enthält (Befehl und
  docs/befehle je für sich); ein Listenpunkt ist eine Zeile `<n>. ` samt eingerückter
  Folgezeilen, die Liste endet an der ersten nicht eingerückten Textzeile.
- Geprüft werden Token (`auto-ship`, `git commit`/`ship.py`, `git switch -c`,
  Marker `AUTO_SHIP=on`/`off`); das Verhalten von `scripts/ship.py` (Exit 2 auf dem
  Default-Branch, Suffix `-2`, nie `reset`/`--force`) prüft tests/test_ship_verhalten_824.py.
"""

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_auto_ship_525 import OFF_MARKER, _on_windows  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
SYNC = REPO_ROOT / "scripts" / "sync_skills.py"
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)

ON = "AUTO_SHIP=on"
OFF = "AUTO_SHIP=off"
AUTO_SHIP_CALL = r"(?:workflow\.py|\$WF) auto-ship\b"


# --- Helpers -------------------------------------------------------------------

def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _fail(ac: str, wrong: list) -> None:
    assert not wrong, f"{ac}: {len(wrong)} Abweichungen:\n" + "\n".join(wrong)


def _list_with(text: str, pattern: str) -> "list[tuple[int, str]]":
    """Nummerierte Liste, deren Punkt eine Zeile mit `pattern` enthält, als (Nummer, Fliesstext)."""
    lines = text.splitlines()
    hit = next((i for i, line in enumerate(lines) if re.search(pattern, line)), None)
    assert hit is not None, f"kein Treffer für /{pattern}/"
    head = re.compile(r"^(\d+)\.\s")
    i = hit
    while i >= 0 and not head.match(lines[i]):
        i -= 1
    assert i >= 0, f"/{pattern}/ steht in keinem Listenpunkt"
    start = i
    for k in range(i - 1, -1, -1):
        if head.match(lines[k]):
            start = k
        elif lines[k].strip() and not lines[k].startswith((" ", "\t")):
            break
    items, current = [], None
    for line in lines[start:]:
        m = head.match(line)
        if m:
            if current:
                items.append(current)
            current = [int(m.group(1)), [line]]
        elif line.strip() and not line.startswith((" ", "\t")):
            break
        else:
            current[1].append(line)
    if current:
        items.append(current)
    return [(num, _flat("\n".join(body)).strip()) for num, body in items]


# --- AC-6: Auto-Ship schaltet das Deploy nicht frei --------------

class TestOrder:

    def test_deploy_point_has_no_ship_text(self, tmp_path):
        """AC-6 (Verhalten, #824): `workflow.py auto-ship` gibt nur `AUTO_SHIP=on` aus und
        schaltet das Deploy nicht frei — `deploy-config` meldet weiter `autonomous: false`."""
        from test_auto_ship_525 import _auto_ship, _env, _sandbox, WORKFLOW_PY
        config = ("autonomy:\n  mode: auto\n"
                  "deploy:\n  command: ./deploy.sh\n  verify: ./verify.sh\n")
        proj, home = _sandbox(tmp_path, config)
        res = _auto_ship(proj, home)
        assert res.returncode == 0 and res.stdout.splitlines() == [ON], res.stdout + res.stderr
        dep = subprocess.run([sys.executable, str(WORKFLOW_PY), "deploy-config"],
                             capture_output=True, text=True, env=_env(proj, home),
                             cwd=str(proj), timeout=60)
        assert dep.returncode == 0, dep.stderr
        assert "DEPLOY_CONFIGURED=yes" in dep.stdout.splitlines(), dep.stdout
        assert "autonomous: false" in dep.stdout.splitlines(), dep.stdout


# --- AC-8: Mutationstest zur Fenster-Verengung (F002) -----------------------------

RULES_525 = {
    "Schutzregeln nie umgehen": r"Schutzregeln[^.]{0,80}nie[^.]{0,40}umg"
                                r"|nie[^.]{0,40}Schutzregeln[^.]{0,40}umg",
    "nie --force": r"nie[^.]{0,20}`?--force",
    "❗Du-Zeile nie Git-Schritt": r"❗Du-Zeile[^.]{0,60}\bnie\b[^.]{0,40}Git-Schritt",
}

RULES_TEXT = ("Schutzregeln (Pflicht-Reviews, Branch-Protection) werden nie umgangen, "
              "nie `--force`, rote CI nie überbrücken. "
              "Die ❗Du-Zeile nennt nie einen Git-Schritt (PR, Merge, Push).")


def _found(windows: "list[str]") -> "list[str]":
    joined = " ".join(windows)
    return [label for label, pat in RULES_525.items()
            if re.search(pat, joined, re.IGNORECASE)]


class TestWindowNarrowing:

    def test_rules_only_in_off_paragraph_not_found(self):
        """AC-8: Regeln nur im off-Absatz -> kein Fenster findet sie; im on-Absatz -> gefunden."""
        off_only = (f"**Bei `{ON}` liefert Claude selbst aus:** PR anlegen, CI abwarten, mergen.\n"
                    f"{OFF_MARKER} gilt unverändert:\n{RULES_TEXT}\n")
        on_has = (f"**Bei `{ON}` liefert Claude selbst aus:** PR anlegen, CI abwarten, mergen. "
                  f"{RULES_TEXT}\n{OFF_MARKER} gilt unverändert: Git-Policy des Projekts.\n")
        wrong = []
        # Gegenprobe: das alte, breite Fenster (4000 Zeichen ohne Marker-Ende) haette
        # die Regeln im off-Absatz gefunden — sonst belegt der Mutationstest nichts.
        flat = _flat(off_only)
        wide = [flat[m.start(): m.start() + 4000] for m in re.finditer(re.escape(ON), flat)]
        if _found(wide) != list(RULES_525):
            wrong.append(f"  Gegenprobe kaputt: breites Fenster findet nur {_found(wide)}")
        windows = _on_windows(off_only)
        if not windows:
            wrong.append("  off-only-Text: kein Fenster ab `AUTO_SHIP=on`")
        leaked = _found(windows)
        if leaked:
            wrong.append(f"  Regeln nur im off-Absatz, trotzdem im on-Fenster gefunden: {leaked}")
        if any(OFF_MARKER in w for w in windows):
            wrong.append("  on-Fenster reicht über den off-Marker hinaus")
        kept = _found(_on_windows(on_has))
        if kept != list(RULES_525):
            missing = [r for r in RULES_525 if r not in kept]
            wrong.append(f"  Regeln im on-Absatz nicht mehr gefunden: {missing}")
        # Ohne off-Marker gilt weiter die Breite.
        no_marker = f"Bei `{ON}`: " + "x " * 10 + RULES_TEXT
        if _found(_on_windows(no_marker)) != list(RULES_525):
            wrong.append("  ohne off-Marker greift die bisherige Fensterbreite nicht mehr")
        _fail("AC-8", wrong)


# --- AC-9: Skill-Sync -------------------------------------------------------------

def test_skills_in_sync():
    """AC-9: skills/60-validate/SKILL.md ist aus core/commands/60-validate.md generiert."""
    res = subprocess.run([sys.executable, str(SYNC), "--check"], capture_output=True,
                         text=True, cwd=str(REPO_ROOT), timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr


# --- AC-10: CHANGELOG -------------------------------------------------------------

def test_changelog_mentions_528():
    """AC-10: CHANGELOG.md nennt #528 (release-fest, ohne Anker; #817)."""
    assert_changelog_mentions(528)
