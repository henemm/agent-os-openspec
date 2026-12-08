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

class TestAutoShipCli:

    def test_auto_mode_without_ship_key_is_on(self, tmp_path):
        """AC-1: autonomy.mode: auto ohne ship-Schluessel -> genau `AUTO_SHIP=on`, Exit 0."""
        proj, home = _sandbox(tmp_path, "autonomy:\n  mode: auto\n")
        _fail("AC-1", _check("mode auto, kein ship", _auto_ship(proj, home), ON))

    def test_ship_false_is_off(self, tmp_path):
        """AC-2: autonomy.mode: auto + autonomy.ship: false -> `AUTO_SHIP=off`."""
        proj, home = _sandbox(tmp_path, "autonomy:\n  mode: auto\n  ship: false\n")
        wrong = _check("mode auto, ship false", _auto_ship(proj, home), OFF)
        # Auch die Umgebungsvariable schaltet den Projekt-Schalter nicht wieder an.
        wrong += _check("mode auto, ship false, OPENSPEC_AUTONOMY=auto",
                        _auto_ship(proj, home, "auto"), OFF)
        _fail("AC-2", wrong)

    def test_manual_and_missing_config_are_off(self, tmp_path):
        """AC-3: manual bzw. ohne Config-Eintrag (ohne OPENSPEC_AUTONOMY) -> off."""
        wrong = []
        cases = [
            ("mode manual", "autonomy:\n  mode: manual\n"),
            ("mode manual, ship true", "autonomy:\n  mode: manual\n  ship: true\n"),
            ("kein autonomy-Abschnitt", NO_SECTION),
            ("keine Config-Datei", None),
        ]
        for i, (label, config) in enumerate(cases):
            proj, home = _sandbox(tmp_path / f"c{i}", config)
            wrong += _check(label, _auto_ship(proj, home), OFF)
        _fail("AC-3", wrong)

    def test_env_auto_without_project_entry_is_on(self, tmp_path):
        """AC-4: kein autonomy-Eintrag + OPENSPEC_AUTONOMY=auto -> on."""
        proj, home = _sandbox(tmp_path, NO_SECTION)
        wrong = _check("kein Abschnitt, OPENSPEC_AUTONOMY=auto",
                       _auto_ship(proj, home, "auto"), ON)
        # Gegenprobe: ein Projekteintrag manual hat Vorrang vor der Variablen.
        proj2, home2 = _sandbox(tmp_path / "manual", "autonomy:\n  mode: manual\n")
        wrong += _check("mode manual, OPENSPEC_AUTONOMY=auto",
                        _auto_ship(proj2, home2, "auto"), OFF)
        _fail("AC-4", wrong)

    def test_ship_false_only_in_settings_local_does_not_disable(self, tmp_path):
        """AC-5: ship: false nur in settings.local.json schaltet nicht ab."""
        proj, home = _sandbox(tmp_path, "autonomy:\n  mode: auto\n")
        local = json.dumps({"autonomy": {"ship": False}})
        (proj / ".claude" / "settings.local.json").write_text(local)
        (proj / "settings.local.json").write_text(local)
        (home / ".claude" / "settings.local.json").write_text(local)
        _fail("AC-5", _check("ship false nur lokal", _auto_ship(proj, home), ON))

    def test_always_exit_zero_single_line(self, tmp_path):
        """AC-6: beliebige Zustaende -> Exit 0, genau eine Zeile; nur echtes false schaltet ab."""
        wrong = []
        exact = [
            ("ship als String 'false'", "autonomy:\n  mode: auto\n  ship: 'false'\n", ON),
            ("ship als String 'off'", "autonomy:\n  mode: auto\n  ship: 'off'\n", ON),
            ("ship null", "autonomy:\n  mode: auto\n  ship: null\n", ON),
            ("ship 0", "autonomy:\n  mode: auto\n  ship: 0\n", ON),
            ("ship true", "autonomy:\n  mode: auto\n  ship: true\n", ON),
            ("ship false", "autonomy:\n  mode: auto\n  ship: false\n", OFF),
        ]
        for i, (label, config, want) in enumerate(exact):
            proj, home = _sandbox(tmp_path / f"e{i}", config)
            wrong += _check(label, _auto_ship(proj, home), want)

        # Kein Workflow (kein active_workflow, kein State) und keine Config -> off.
        proj, home = _sandbox(tmp_path / "nowf", None)
        wrong += _check("kein Workflow, keine Config", _auto_ship(proj, home), OFF)

        # Kaputte Config: Exit 0 und genau eine gueltige Zeile (fail-closed ueber
        # autonomy_mode ergibt off, die Spec verlangt nur Form + Exit).
        broken = "autonomy: [unclosed\n  mode: : auto\n\t- x"
        proj, home = _sandbox(tmp_path / "broken", broken)
        for switch in (None, "auto"):
            res = _auto_ship(proj, home, switch)
            if res.returncode != 0 or res.stdout.splitlines() not in ([ON], [OFF]):
                wrong.append(f"  kaputte Config ({ENV_VAR}={switch!r}): "
                             f"rc={res.returncode}, stdout={res.stdout!r}, "
                             f"stderr={res.stderr.strip()[:200]!r}")

        # Verwaister Workflow-Zeiger: Auskunft braucht keinen Workflow.
        proj, home = _sandbox(tmp_path / "dangling", "autonomy:\n  mode: auto\n")
        (proj / ".claude" / "active_workflow").write_text("gibt-es-nicht")
        wrong += _check("verwaister active_workflow", _auto_ship(proj, home), ON)
        _fail("AC-6", wrong)


# --- AC-7 bis AC-12: Command-Text --------------------------------------------

class TestCommandText:
    """#824: Token im Gesamttext von Befehl + docs/befehle, kein Schnitt über
    Prosa-Überschriften. Das Ausliefer-Verhalten selbst prüft tests/test_ship_verhalten_824.py."""

    def test_calls_auto_ship_and_documents_switch(self):
        """AC-7: Aufruf `workflow.py auto-ship`, Marker `AUTO_SHIP=on`/`off`, Schalter `autonomy.ship`."""
        text = _full()
        wrong = []
        if not re.search(r"(?:workflow\.py|\$WF) auto-ship\b", text):
            wrong.append("  kein Aufruf `workflow.py auto-ship`")
        wrong += [f"  Token {tok!r} fehlt" for tok in (ON, OFF, "autonomy.ship")
                  if tok not in text]
        _fail("AC-7", wrong)

    def test_describes_pr_ci_merge_chain_and_red_ci(self):
        """AC-8: im on-Teil steht der Ausliefer-Aufruf `ship.py` (PR, CI, Merge in einem Aufruf)."""
        windows = _on_parts(_full())
        assert windows, f"kein `{ON}`-Teil im Text"
        assert any(re.search(r"\bship\.py\b", w) for w in windows), \
            f"AC-8: kein `ship.py`-Aufruf im `{ON}`-Teil"

    def test_protection_rules_no_force_and_no_ci_fallback(self):
        """AC-9: Sicherheitsregel als Token: `--force` mit `nie` davor im on-Teil."""
        windows = _on_parts(_full())
        assert any(re.search(r"\bnie\b[^.]{0,20}`?--force", w, re.IGNORECASE) for w in windows), \
            f"AC-9: im `{ON}`-Teil fehlt „nie `--force`“"

    # test_du_line_never_names_git_step_when_on: gestrichen (#824); Git-Wörter in der
    # Fußzeile prüft klartext_gate per Verhalten (test_klartext_gate_582, test_vorlagen_klartext_597).

    def test_off_case_keeps_git_policy_text(self):
        """AC-11: der Git-Policy-Bezug steht nur nach `AUTO_SHIP=off` (nächster Marker davor ist off)."""
        flat = _flat(_full())
        hits = [m.start() for m in re.finditer(r"Git-Policy", flat)]
        assert hits, "AC-11: kein Git-Policy-Bezug im Text"
        wrong = []
        for at in hits:
            before = flat[:at]
            if before.rfind(OFF) <= before.rfind(ON):
                wrong.append(f"  Git-Policy nicht an {OFF!r} gebunden: {flat[max(0, at - 120):at + 40]!r}")
        _fail("AC-11", wrong)

    def test_deploy_stays_separate(self):
        """AC-12: Deploy-Schalter `deploy.autonomous` und Befehl `/70-deploy` bleiben benannt
        (Deploy-Sperre selbst: skill_gate-Tests in test_deploy_selbst_707)."""
        text = _full()
        _fail("AC-12", [f"  Token {tok!r} fehlt" for tok in ("deploy.autonomous", "/70-deploy")
                        if tok not in text])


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
