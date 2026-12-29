"""Auto-Modus: Claude erstellt PR, wartet auf CI und mergt (Issue #525) — AC-1 bis AC-14.

Spec: docs/specs/feat-525-auto-ship.md

Vertraege, die diese Tests festlegen (zusaetzlich zur Spec):
- CLI `workflow.py auto-ship` laeuft als Subprozess in einem tmp-Projekt mit
  `config.yaml` (Plugin-Block `autonomy`, #372); alle OPENSPEC_*/HERDR_*-Variablen
  werden gestrippt und je Fall gezielt gesetzt; HOME zeigt ins Testverzeichnis.
- Ausgabe: stdout besteht aus genau einer Zeile `AUTO_SHIP=on|off`, Exit 0.
- Command-Text-Tests prüfen Token (`auto-ship`, `AUTO_SHIP=on|off`, `ship.py`,
  `--force`, `deploy.autonomous`) im Gesamttext von Befehl + docs/befehle, ohne
  Schnitt über Prosa-Überschriften (#824).

Kein Mock der Entscheidungsregel: jeder CLI-Fall laeuft gegen das echte workflow.py.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_PY = REPO_ROOT / "core" / "hooks" / "workflow.py"
SYNC = REPO_ROOT / "scripts" / "sync_skills.py"
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)
COMMAND = REPO_ROOT / "core" / "commands" / "60-validate.md"
SKILL = REPO_ROOT / "skills" / "60-validate" / "SKILL.md"
# #740 Regel (b): der Abschnitt ist wörtlich nach docs/befehle/60-validate.md umgezogen;
# geprüft wird Befehl + Hintergrund-Doku zusammen (tests/_befehl_doku.py).
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _befehl_doku import befehl_und_doku  # noqa: E402
BEFEHL_DOKU = Path("60-validate (Befehl + docs/befehle)")

ON = "AUTO_SHIP=on"
OFF = "AUTO_SHIP=off"
ENV_VAR = "OPENSPEC_AUTONOMY"
NO_SECTION = "project:\n  name: x\n"


# --- Helpers: CLI ----------------------------------------------------------

def _sandbox(tmp_path: Path, config: "str | None") -> "tuple[Path, Path]":
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    proj = proj.resolve()
    home = (tmp_path / "home").resolve()
    (home / ".claude").mkdir(parents=True)
    if config is not None:
        (proj / "config.yaml").write_text(config)
    return proj, home


def _env(proj: Path, home: Path, switch: "str | None" = None) -> dict:
    env = {k: v for k, v in os.environ.items()
           if k not in {"CLAUDE_TOOL_INPUT", "CLAUDE_PLUGIN_ROOT", "PYTHONPATH"}
           and not k.startswith(("OPENSPEC_", "HERDR_", "GIT_"))}
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(home)
    if switch is not None:
        env[ENV_VAR] = switch
    return env


def _auto_ship(proj: Path, home: Path, switch: "str | None" = None):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), "auto-ship"],
                          capture_output=True, text=True,
                          env=_env(proj, home, switch), cwd=str(proj), timeout=60)


def _check(label: str, res, want: str) -> list:
    lines = res.stdout.splitlines()
    if res.returncode != 0 or lines != [want]:
        return [f"  {label}: rc={res.returncode}, stdout={res.stdout!r} "
                f"(soll genau eine Zeile {want!r}), stderr={res.stderr.strip()[:200]!r}"]
    return []


def _fail(ac: str, wrong: list) -> None:
    assert not wrong, f"{ac}: {len(wrong)} Abweichungen:\n" + "\n".join(wrong)


# --- Helpers: Command-Text --------------------------------------------------

def _read(path: Path) -> str:
    if path == BEFEHL_DOKU:
        return befehl_und_doku("60-validate")
    return path.read_text(encoding="utf-8")


def _full() -> str:
    """Gesamttext Befehl + docs/befehle (#824: kein Abschnittsschnitt)."""
    return _read(BEFEHL_DOKU)


def _on_parts(text: str, width: int = 4000) -> "list[str]":
    """Fliesstext ab jedem `AUTO_SHIP=on` bis zum nächsten `AUTO_SHIP=off` (höchstens `width`)."""
    flat = _flat(text)
    parts = []
    for m in re.finditer(re.escape(ON), flat):
        end = m.start() + width
        off = flat.find(OFF, m.end())
        if off != -1:
            end = min(end, off)
        parts.append(flat[m.start():end])
    return parts


def _flat(text: str) -> str:
    """Zeilenumbrueche und Mehrfach-Leerzeichen zu einem Leerzeichen (Fliesstext-Suche)."""
    return re.sub(r"\s+", " ", text)


OFF_MARKER = "**Bei `AUTO_SHIP=off`**"


def _on_windows(text: str, width: int = 4000) -> "list[str]":
    """Textfenster ab jeder Erwaehnung von `AUTO_SHIP=on` (der `on`-Fall).

    Jedes Fenster endet am naechsten off-Marker `**Bei `AUTO_SHIP=off`**`, falls er
    dahinter steht (und naeher liegt als `width`), sonst nach `width` Zeichen. So
    erfuellt der off-Absatz die Regeln des on-Falls nicht mit (#528, Fund F002).
    """
    flat = _flat(text)
    windows = []
    for m in re.finditer(re.escape(ON), flat):
        end = m.start() + width
        off = flat.find(OFF_MARKER, m.end())
        if off != -1:
            end = min(end, off)
        windows.append(flat[m.start(): end])
    return windows


# --- AC-1 bis AC-6: CLI -----------------------------------------------------


# --- AC-13: Skill-Sync ---------------------------------------------------------

def test_skills_in_sync():
    """AC-13: skills/60-validate/SKILL.md ist aus core/commands/60-validate.md generiert."""
    res = subprocess.run([sys.executable, str(SYNC), "--check"], capture_output=True,
                         text=True, cwd=str(REPO_ROOT), timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr


# --- AC-14: CHANGELOG ----------------------------------------------------------

def test_changelog_mentions_525():
    """AC-14: CHANGELOG.md nennt #525 (release-fest, ohne Anker; #817)."""
    assert_changelog_mentions(525)
