"""Übergabe im eigenen Herdr-Tab, Nachfolgerin räumt auf (Issue #694, Epic #649).

Spec: docs/specs/feat-694-handoff-tab.md (AC-1 bis AC-14; AC-15 in tests/test_handoff_667.py).

Schnittstellen, gegen die diese Tests prüfen (Spec, Implementation Details):
- `workflow.py handoff --start` startet seit #1385 nur noch über die neue Herdr-App (Stub aus
  tests/test_herdr_app_uebergabe_1116.py); die Tests zum entfernten Tab-/Split-Startweg des
  alten herdr sind mit ihm entfallen.
- Name des neuen Bereichs `#M <Titel>` aus `.claude/issue_briefs.json`, sonst `#M`; höchstens
  40 Zeichen, keine Steuerzeichen (< 0x20, 0x7f), Leerraum zusammengezogen.
- `herdr_bridge.start_predecessor_cleanup()` (ohne Argumente; liest `OPENSPEC_HANDOFF_PREV_PANE`,
  `HERDR_PANE_ID`, `HERDR_ENV`, `HERDR_BIN_PATH`) startet detacht
  `herdr_bridge.py handoff-cleanup <prev>`.
- Runner `herdr_bridge.py handoff-cleanup <prev> [--timeout-ms N] [--grace S]`: `agent wait` ->
  `pane get` (idle/done) -> `pane read --source recent-unwrapped` (letzte Marke ⏳) ->
  `pane list --workspace W` -> `tab close <tab>` bzw. einzelne `pane close`. Exit 0, stumm.
- Annahme Sperre (AC-11): Datei `.claude/herdr_handoff_cleanup_<pane>.lock` im Projekt, das
  Pane bereinigt wie in `_pp_pane_lock` (`[^A-Za-z0-9_-]` -> `_`), Inhalt PID, frisch
  (Muster `_pp_take_lock`: O_EXCL + Alter). Für `pane-prev` bleibt der Name unverändert.

Kein Netz: `herdr` ist ein Fake-Binary, das jeden Aufruf als JSON-Zeile in `FAKE_HERDR_LOG`
protokolliert und per Env gesteuert wird.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import (  # noqa: E402
    COMMANDS_DIR, NEW_PANE, REPO_ROOT, SKILLS_DIR,
    _env, _handoff, _kv, _parse, _project,
)

WS = "w9"
PREV = "pane-prev"
PREV_TAB = "w9:t1"
NEW_TAB = "w9:t2"
OWN_TAB = "w9:t3"
PLAN = "pane-plan"
SHELL = "pane-shell"
ENV_KEY = "OPENSPEC_HANDOFF_PREV_PANE"

WAIT = "⏳ Läuft noch: Claude startet #548 aus deinem Auftrag. Du musst nichts tun."
YOU = "❗ Du: /60-validate — Tests rot"
DONE = "✅ Erledigt: #547 ausgeliefert."
ALERT = "‼️ Störung: Gate blockiert"

FAKE_HERDR = """#!{py}
import json, os, sys, time
args = sys.argv[1:]
with open(os.environ["FAKE_HERDR_LOG"], "a") as f:
    f.write(json.dumps(args) + "\\n")
kind = args[:2]
if kind == ["workspace", "create"]:  # #743: Standard scheitert (aeltere herdr) -> Tab
    print(os.environ.get("FAKE_WS_OUT", ""))
    sys.exit(int(os.environ.get("FAKE_WS_EXIT", "1")))
if kind == ["tab", "create"]:
    time.sleep(float(os.environ.get("FAKE_TAB_SLEEP", "0")))
    out = os.environ.get("FAKE_TAB_OUT") or json.dumps(
        {{"result": {{"tab": {{"tab_id": "{new_tab}"}}, "root_pane": {{"pane_id": "{new}"}}}}}})
    print(out)
    sys.exit(int(os.environ.get("FAKE_TAB_EXIT", "0")))
if kind == ["pane", "split"]:
    out = os.environ.get("FAKE_SPLIT_OUT") or json.dumps(
        {{"result": {{"pane": {{"pane_id": "{new}"}}}}}})
    print(out)
    sys.exit(int(os.environ.get("FAKE_SPLIT_EXIT", "0")))
if kind == ["pane", "run"]:
    sys.exit(int(os.environ.get("FAKE_RUN_EXIT", "0")))
if kind == ["agent", "wait"]:
    time.sleep(float(os.environ.get("FAKE_WAIT_SLEEP", "0")))
    sys.exit(int(os.environ.get("FAKE_WAIT_EXIT", "0")))
if kind == ["pane", "get"]:
    time.sleep(float(os.environ.get("FAKE_GET_SLEEP", "0")))
    pid = args[2] if len(args) > 2 else ""
    out = os.environ.get("FAKE_GET_OUT") or json.dumps({{"result": {{"pane": {{
        "pane_id": pid, "tab_id": os.environ.get("FAKE_PREV_TAB", "{prev_tab}"),
        "workspace_id": "{ws}", "agent": "claude",
        "agent_status": os.environ.get("FAKE_PREV_STATUS", "idle")}}}}}})
    print(out)
    sys.exit(int(os.environ.get("FAKE_GET_EXIT", "0")))
if kind == ["pane", "read"]:
    sys.stdout.write(os.environ.get("FAKE_SCREEN", ""))
    sys.exit(int(os.environ.get("FAKE_READ_EXIT", "0")))
if kind == ["pane", "list"]:
    print(os.environ.get("FAKE_PANES") or json.dumps({{"result": {{"panes": []}}}}))
    sys.exit(int(os.environ.get("FAKE_LIST_EXIT", "0")))
sys.exit(0)
"""


# --- Helpers ---------------------------------------------------------------

def _fake(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    exe = root / "herdr-fake-694"
    exe.write_text(FAKE_HERDR.format(py=sys.executable, new=NEW_PANE, new_tab=NEW_TAB,
                                     prev_tab=PREV_TAB, ws=WS))
    exe.chmod(0o755)
    return exe


def _hooks(proj: Path) -> Path:
    return proj / ".claude" / "hooks"


def _briefs(proj: Path, entries: dict) -> None:
    data = {str(n): {"title": t, "problem": "", "goal": "", "source": "issue"}
            for n, t in entries.items()}
    (proj / ".claude" / "issue_briefs.json").write_text(json.dumps(data))


def _assert_clean_label(label: str) -> None:
    assert len(label) <= 40, (len(label), label)
    assert not any(ord(c) < 0x20 or ord(c) == 0x7f for c in label), repr(label)
    assert "  " not in label and label == label.strip(), repr(label)


def _assert_silent_ok(res, label="") -> None:
    assert res.returncode == 0, (label, res.returncode, res.stdout, res.stderr)
    assert res.stdout == "" and res.stderr == "", (label, res.stdout, res.stderr)


# --- AC-2 -------------------------------------------------------------------

def test_tab_label_cache_fallback_truncate_sanitize(tmp_path):
    """AC-2 (#1385: Start ueber die neue Herdr-App, Name des neuen Bereichs): `#M Titel` bzw.
    `#M`, hoechstens 40 Zeichen, keine Steuerzeichen."""
    from test_herdr_app_uebergabe_1116 import App  # noqa: PLC0415
    long_title = "Sehr langer Titel für die Übergabe an eine frische Sitzung im Tab"
    cases = {
        "cached": {548: "Kurzer Titel"},
        "missing": {549: "Anderes Issue"},
        "long": {548: long_title},
        "control": {548: "Zeile\neins\tzwei\x1bdrei\x7fvier"},
    }
    labels = {}
    for name, entries in cases.items():
        app = App(tmp_path / name, phase="phase8_complete")
        _briefs(app.proj, entries)
        res = _handoff(app.proj, "--start", env=app.umwelt())
        assert res.returncode == 0, (name, res.stdout, res.stderr)
        assert _kv(_parse(res.stdout)[0], "STARTED") == "yes", (name, res.stdout, res.stderr)
        starts = app.calls("herdr-app")
        assert len(starts) == 1, (name, app.calls())
        labels[name] = json.loads(starts[0][3])["name"]
        _assert_clean_label(labels[name])

    assert labels["cached"] == "#548 Kurzer Tite", labels  # #1073: 16 Zeichen
    assert labels["missing"] == "#548", labels
    assert labels["long"].startswith("#548 Sehr langer"), labels
    assert ("#548 " + long_title).startswith(labels["long"].rstrip()), labels
    assert len(labels["long"]) == 16, labels  # #1073: gekappt, nicht verworfen
    ctl = labels["control"]
    assert ctl.startswith("#548 Zeile"), repr(ctl)
    assert "eins" in ctl, repr(ctl)


# --- AC-6 bis AC-12 im Weg der neuen App (#1386) ------------------------------
# Das alte herdr (`agent wait`, `pane get`, `tab close`/`pane close`) ist entfernt; der
# Laeufer beobachtet per `hc get`/`hc read` und beendet nur das Terminal der Vorgaengerin
# per `hc kill`. Stub und Terminal-Welt aus tests/test_herdr_app_uebergabe_1116.py.

VOR, NEU = "t4", "t77"
# #706: ohne Schließgrund beobachtet der Runner bis zur Frist weiter; hier verkürzt.
SHORT = ("--timeout-ms", "900", "--retry", "0.05")


def _app_world(root: Path, *, status="idle", text=f"Fertig.\n\n{WAIT}\n"):
    from test_herdr_app_uebergabe_1116 import CLAUDE, App  # noqa: PLC0415
    app = App(root, auftrag=False)
    vor = dict(CLAUDE, status={"state": status} if status else None, text=text)
    app.welt({VOR: vor, NEU: CLAUDE})
    return app


def _app_env(app, path: "str | None", **env) -> dict:
    out = app.umwelt(NEU, **env)
    if path is not None:  # `umwelt` stellt den Stub-Ordner sonst immer voran
        out["PATH"] = path
    return out


def _app_runner(app, *extra: str, path: "str | None" = None, **env):
    return subprocess.run(
        [sys.executable, str(_hooks(app.proj) / "herdr_bridge.py"), "handoff-cleanup", VOR,
         "--grace", "0", *extra],
        capture_output=True, text=True, env=_app_env(app, path, **env), cwd=str(app.proj),
        timeout=60)


def _kills(app) -> list:
    return [c[2] for c in app.calls("hc", "kill")]


def _app_starter(app, path: "str | None" = None, **env):
    code = ("import sys; sys.path.insert(0, %r); import herdr_bridge; "
            "print(herdr_bridge.start_predecessor_cleanup())" % str(_hooks(app.proj)))
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                          env=_app_env(app, path, **env), cwd=str(app.proj), timeout=30)


def test_cleanup_starter_only_with_foreign_prev_env(tmp_path):
    """AC-6: Env fehlt/leer/eigenes Terminal -> kein Runner, stumm; fremd -> Runner startet."""
    for name, value in {"unset": None, "empty": "", "own": NEU}.items():
        app = _app_world(tmp_path / name, status="working")
        res = _app_starter(app, **({} if value is None else {ENV_KEY: value}))
        assert (res.returncode, res.stdout.strip(), res.stderr) == (0, "False", ""), (name, res)
    app = _app_world(tmp_path / "foreign", status="working")
    res = _app_starter(app, **{ENV_KEY: VOR})
    assert (res.returncode, res.stdout.strip(), res.stderr) == (0, "True", ""), res
    deadline = time.monotonic() + 10
    while not app.calls("hc", "get") and time.monotonic() < deadline:
        time.sleep(0.1)
    assert VOR in [c[-1] for c in app.calls("hc", "get")], app.calls()
    assert _kills(app) == [], app.calls()  # sie arbeitet noch


def test_cleanup_marker_matrix_last_wins(tmp_path):
    """AC-9: Schließen ohne Beleg nur, wenn die zuletzt vorkommende Endzustandsmarke ⏳ ist."""
    cases = {
        "you": (f"x\n{YOU}\n", False),
        "done": (f"x\n{DONE}\n", False),
        "alert": (f"x\n{ALERT}\n", False),
        "none": ("Fertig, keine Marke.\n", False),
        "you_then_wait": (f"{YOU}\nweiter\n{WAIT}\n", True),
        "wait_then_you": (f"{WAIT}\nweiter\n{YOU}\n", False),
        "wait_then_alert": (f"{WAIT}\n{ALERT}\n", False),
        "done_then_wait": (f"{DONE}\n{WAIT}\nNachlauf", True),
    }
    for name, (text, closes) in cases.items():
        app = _app_world(tmp_path / name, text=text)
        res = _app_runner(app, *(() if closes else SHORT))
        _assert_silent_ok(res, name)
        assert app.calls("hc", "read"), (name, "Bildschirm nicht gelesen", app.calls())
        assert _kills(app) == ([VOR] if closes else []), (name, app.calls())


def test_cleanup_no_close_when_not_idle_or_timeout(tmp_path):
    """AC-10: blocked, working, ohne gemeldeten Zustand oder Frist abgelaufen -> nichts;
    der Runner prueft bis zur (verkuerzten) Frist wiederholt nach."""
    for status in ("blocked", "working", None):
        app = _app_world(tmp_path / str(status), status=status)
        res = _app_runner(app, *SHORT)
        _assert_silent_ok(res, str(status))
        assert len([c for c in app.calls("hc", "get") if c[-1] == VOR]) >= 2, app.calls()
        assert _kills(app) == [], (status, app.calls())


def _lock_file(proj: Path, pane: str) -> Path:
    return proj / ".claude" / f"herdr_handoff_cleanup_{pane}.lock"


def test_cleanup_lock_per_predecessor_pane(tmp_path):
    """AC-11: frische Sperre für dieselbe Vorgängerin -> kein Aufruf; Sperre für eine andere
    -> Runner läuft normal. `.claude/herdr_handoff_cleanup_<terminal>.lock`."""
    app = _app_world(tmp_path / "same")
    _lock_file(app.proj, VOR).write_text(str(os.getpid()))
    _assert_silent_ok(_app_runner(app), "same")
    assert app.calls("hc") == [], app.calls()
    assert _lock_file(app.proj, VOR).exists(), "fremde Sperre darf nicht entfernt werden"

    app = _app_world(tmp_path / "other")
    _lock_file(app.proj, "t9").write_text(str(os.getpid()))
    _assert_silent_ok(_app_runner(app), "other")
    assert _kills(app) == [VOR], app.calls()


def test_cleanup_fail_open_silent(tmp_path):
    """AC-12: kein `hc` -> Starter und Runner Exit 0, stumm, nichts aufgerufen."""
    app = _app_world(tmp_path / "nobin")
    res = _app_starter(app, path="/usr/bin:/bin", **{ENV_KEY: VOR})
    assert (res.returncode, res.stdout.strip(), res.stderr) == (0, "False", ""), res
    _assert_silent_ok(_app_runner(app, *SHORT, path="/usr/bin:/bin"), "nobin")
    assert app.calls() == [], app.calls()


# --- AC-13 ------------------------------------------------------------------

def test_prompt_has_predecessor_result_sentence(tmp_path):
    """AC-13: Startauftrag nennt den Ein-Satz-Bericht zu #547 plus alle #667-Bausteine."""
    proj = _project(tmp_path / "p")
    res = _handoff(proj, env=_env(proj, remote=True))
    assert res.returncode == 0, (res.stdout, res.stderr)
    _, prompt = _parse(res.stdout)
    assert prompt, res.stdout
    lines = [l for l in prompt.splitlines() if "ersten Meldung" in l]
    assert len(lines) == 1, prompt
    sentence = lines[0]
    assert "#547" in sentence and "Abschlusskommentar" in sentence, sentence
    assert "einem Satz" in sentence, sentence
    for needle in ("#548", "00-intake", "queue add", "--autark", "PO-Punkten",
                   "AskUserQuestion", "frisch", "#667", "CONTEXT_TOKENS", "workflow.py context"):
        assert needle in prompt, (needle, prompt)


# --- AC-14 ------------------------------------------------------------------

def _herdr_bullet(text: str) -> str:
    start = text.find("- `herdr`:")
    assert start >= 0, "Abschnitt zum Weg herdr fehlt"
    end = text.find("- `inline`", start)
    return text[start:end if end > 0 else start + 600]


def test_command_texts_say_tab_and_skills_in_sync():
    """AC-14: 80-workflow/60-validate (+ Skills) sprechen von „neuem Tab“, nicht „neuem Pane“;
    sync_skills.py --check und sync_cloud_agents.py --check ohne Drift."""
    for name in ("80-workflow", "60-validate"):
        for path in (COMMANDS_DIR / f"{name}.md", SKILLS_DIR / name / "SKILL.md"):
            text = path.read_text(encoding="utf-8")
            for bad in ("neuen Pane", "neuem Pane", "neuer Pane"):
                assert bad not in text, (str(path), bad)
            if name == "80-workflow":
                line = next((l for l in text.splitlines() if "handoff --start" in l), "")
                # #1387: kein Tab-Rueckfall mehr, nur der eigene Arbeitsbereich.
                assert "Arbeitsbereich" in line and "Tab" not in line, (str(path), line)
            else:
                bullet = _herdr_bullet(text)
                assert "Arbeitsbereich" in bullet and "Tab" not in bullet, (str(path), bullet)

    for script in ("sync_skills.py", "sync_cloud_agents.py"):
        res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / script), "--check"],
                             capture_output=True, text=True, cwd=str(REPO_ROOT), timeout=60)
        assert res.returncode == 0, (script, res.stdout, res.stderr)
