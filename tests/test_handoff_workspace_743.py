"""Übergabe des nächsten Auftrags-Issues als eigener Arbeitsbereich in der herdr-Seitenleiste
(Issue #743, Epic #734).

Spec: docs/specs/feat-743-uebergabe-seitenleiste.md (AC-1 bis AC-18; AC-15 liegt in
tests/test_handoff_tab_694.py).

Schnittstellen, gegen die diese Tests prüfen (Spec, Implementation Details):
- `workflow.py handoff --start` startet seit #1385 nur noch über die neue Herdr-App
  (Stub aus tests/test_herdr_app_uebergabe_1116.py); die Tests zum entfernten Startweg des
  alten herdr (workspace create, Rückfall Tab, dann Split) sind mit ihm entfallen.
- Runner `herdr_bridge.py handoff-cleanup <prev>`: Arbeitsbereich der Vorgängerin per
  `pane get <prev>` (`result.pane.workspace_id`); fremd und leer (nur Vorgängerin + Plan-Panes
  mit `owner=<prev>`) -> `workspace close`; danach `<root>/.claude/auftrag/herdr-<alt>.json`
  löschen, wenn sie einen Übergabe-Vermerk `handoff` trägt. `_hc_settled` prüft wiederholt
  nach, bis idle/done bleibt oder `--timeout-ms` abläuft.

Kein Netz: `herdr` ist ein Fake-Binary, das jeden Aufruf als JSON-Zeile in `FAKE_HERDR_LOG`
protokolliert und per Env gesteuert wird (Muster tests/test_handoff_tab_694.py).
"""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import (  # noqa: E402
    COMMANDS_DIR, NEW_PANE, REPO_ROOT, SKILLS_DIR,
    _calls, _env, _handoff, _kv, _parse, _project,
)
from test_handoff_tab_694 import PREV_TAB, WS  # noqa: E402

NEW_WS = "w10"
NEW_WS_TAB = "w10:t1"
NEW_TAB = "w9:t2"

FAKE_HERDR = """#!{py}
import json, os, sys, time
args = sys.argv[1:]
with open(os.environ["FAKE_HERDR_LOG"], "a") as f:
    f.write(json.dumps(args) + "\\n")
kind = args[:2]
def code(name):
    return int(os.environ.get(name, "0"))
if kind == ["workspace", "create"]:
    time.sleep(float(os.environ.get("FAKE_WS_SLEEP", "0")))
    out = os.environ.get("FAKE_WS_OUT") or json.dumps({{"result": {{
        "type": "workspace_created",
        "workspace": {{"workspace_id": "{new_ws}", "label": "x"}},
        "tab": {{"tab_id": "{new_ws_tab}"}},
        "root_pane": {{"pane_id": "{new}", "workspace_id": "{new_ws}"}}}}}})
    print(out)
    sys.exit(code("FAKE_WS_EXIT"))
if kind == ["workspace", "close"]:
    print(json.dumps({{"result": {{"type": "ok"}}}}))
    sys.exit(code("FAKE_WSCLOSE_EXIT"))
if kind == ["tab", "create"]:
    out = os.environ.get("FAKE_TAB_OUT") or json.dumps(
        {{"result": {{"tab": {{"tab_id": "{new_tab}"}}, "root_pane": {{"pane_id": "{new}"}}}}}})
    print(out)
    sys.exit(code("FAKE_TAB_EXIT"))
if kind == ["pane", "split"]:
    out = os.environ.get("FAKE_SPLIT_OUT") or json.dumps(
        {{"result": {{"pane": {{"pane_id": os.environ.get("FAKE_SPLIT_ID", "{new}")}}}}}})
    print(out)
    sys.exit(code("FAKE_SPLIT_EXIT"))
if kind == ["pane", "run"]:
    sys.exit(code("FAKE_RUN_EXIT"))
if kind == ["agent", "wait"]:
    sys.exit(code("FAKE_WAIT_EXIT"))
if kind == ["pane", "get"]:
    pid = args[2] if len(args) > 2 else ""
    status = os.environ.get("FAKE_PREV_STATUS", "idle")
    seq = os.environ.get("FAKE_STATUS_SEQ", "")
    if seq:
        items = [s for s in seq.split(",") if s]
        cpath = os.environ["FAKE_GET_COUNT"]
        try:
            n = int(open(cpath).read())
        except Exception:
            n = 0
        with open(cpath, "w") as fh:
            fh.write(str(n + 1))
        status = items[n] if n < len(items) else items[-1]
    pane = {{"pane_id": pid, "tab_id": os.environ.get("FAKE_PREV_TAB", "{prev_tab}"),
            "agent": "claude", "agent_status": status}}
    ws = os.environ.get("FAKE_PREV_WS", "{ws}")
    if ws != "-":
        pane["workspace_id"] = ws
    print(json.dumps({{"result": {{"pane": pane}}}}))
    sys.exit(0)
if kind == ["pane", "read"]:
    sys.stdout.write(os.environ.get("FAKE_SCREEN", ""))
    sys.exit(0)
if kind == ["pane", "list"]:
    ws = args[args.index("--workspace") + 1] if "--workspace" in args else None
    by_ws = json.loads(os.environ.get("FAKE_PANES_BY_WS") or "{{}}")
    panes = by_ws.get(ws, []) if ws is not None else [p for v in by_ws.values() for p in v]
    print(json.dumps({{"result": {{"panes": panes}}}}))
    sys.exit(0)
if kind == ["pane", "process-info"]:
    pid = args[args.index("--pane") + 1] if "--pane" in args else ""
    fg = int(os.environ.get("FAKE_FG_PID", "0"))
    print(json.dumps({{"result": {{"process_info": {{
        "pane_id": pid, "foreground_processes": [{{"pid": fg, "name": "claude"}}]}}}}}}))
    sys.exit(0)
sys.exit(0)
"""


# --- Helpers ---------------------------------------------------------------

def _fake(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    exe = root / "herdr-fake-743"
    exe.write_text(FAKE_HERDR.format(py=sys.executable, new=NEW_PANE, new_ws=NEW_WS,
                                     new_ws_tab=NEW_WS_TAB, new_tab=NEW_TAB,
                                     prev_tab=PREV_TAB, ws=WS))
    exe.chmod(0o755)
    return exe


# --- AC-7 bis AC-11, AC-17, AC-18 (#1386) -------------------------------------
# Das Schliessen im alten herdr (`workspace close`, `tab close`, `pane close` samt Plan-Panes und
# `.claude/auftrag/herdr-<ws>.json`) ist entfernt. Die neue App beendet nur das Terminal der
# Vorgaengerin per `hc kill` und raeumt deren Auftragsdatei mit Uebergabe-Vermerk: siehe
# tests/test_herdr_app_uebergabe_1116.py und tests/test_handoff_tab_694.py.


# --- AC-12 ------------------------------------------------------------------

def test_without_herdr_cloud_inline_unchanged(tmp_path):
    """AC-12: ohne herdr, Cloud, inline -> kein herdr-Aufruf, Ausgabe wie 4.34.0."""
    variants = {
        "no_herdr": (dict(claude=True), "inline"),
        "inline_no_claude": (dict(claude=False), "inline"),
        "cloud": (dict(remote=True, claude=True), "cloud"),
    }
    for name, (kw, route) in variants.items():
        proj = _project(tmp_path / name)
        herdr = _fake(tmp_path / name)
        env = _env(proj, herdr=None if name == "no_herdr" else herdr, **kw)
        if name == "no_herdr":
            env["FAKE_HERDR_LOG"] = str(proj.parent / "herdr.log")
            env["HERDR_BIN_PATH"] = str(herdr)
        res = _handoff(proj, "--start", env=env)
        assert res.returncode == 0, (name, res.stdout, res.stderr)
        lines, prompt = _parse(res.stdout)
        expected = [f"HANDOFF={route}", "NEXT=548"]
        if route == "cloud":
            expected.append("REPO_URL=none")
        expected += ["STARTED=no", f"REASON=Weg {route}"]
        assert lines == expected, (name, res.stdout)
        assert prompt and "#548" in prompt, (name, res.stdout)
        assert _calls(proj) == [], (name, _calls(proj))


# --- AC-13 ------------------------------------------------------------------

def test_start_prompt_still_contains_queue_add(tmp_path):
    """AC-13 (#1385: Start ueber die neue Herdr-App): Startauftrag der Nachfolgerin enthaelt
    queue add und alle #667/#694-Bausteine und steht unveraendert im Startbefehl."""
    from test_herdr_app_uebergabe_1116 import App  # noqa: PLC0415
    app = App(tmp_path / "p", phase="phase8_complete")
    res = _handoff(app.proj, "--start", env=app.umwelt())
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    assert prompt, res.stdout
    for needle in ("#548", "00-intake", "queue add", "--autark", "PO-Punkten",
                   "AskUserQuestion", "frisch", "#667", "CONTEXT_TOKENS", "workflow.py context",
                   "#547", "Abschlusskommentar", "einem Satz"):
        assert needle in prompt, (needle, prompt)
    starts = app.calls("herdr-app")
    assert len(starts) == 1, app.calls()
    argv = json.loads(starts[0][3])["argv"]
    assert argv[argv.index("claude"):] == ["claude", prompt], argv


# --- AC-14 ------------------------------------------------------------------

def test_command_texts_say_workspace_and_skills_in_sync():
    """AC-14, #825 reduziert auf Schnittstellen: die Befehlstexte nennen `handoff --start`
    bzw. `handoff --same`; sync_skills.py --check ohne Drift. Das Arbeitsbereich-Verhalten
    (Seitenleiste, Rückfall Tab, dann Split) belegen die herdr-Fake-Tests dieser Datei."""
    for path in (COMMANDS_DIR / "60-validate.md", SKILLS_DIR / "60-validate" / "SKILL.md"):
        assert "handoff --start" in path.read_text(encoding="utf-8"), str(path)
    for path in (COMMANDS_DIR / "80-workflow.md", SKILLS_DIR / "80-workflow" / "SKILL.md"):
        text = path.read_text(encoding="utf-8")
        for needle in ("handoff --start", "handoff --same"):
            assert needle in text, (str(path), needle)
    doc = (REPO_ROOT / "docs" / "befehle" / "80-workflow.md").read_text(encoding="utf-8")
    assert "handoff --same" in doc, "docs/befehle/80-workflow.md nennt `handoff --same` nicht"

    res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                          "--check"], capture_output=True, text=True, cwd=str(REPO_ROOT),
                         timeout=60)
    assert res.returncode == 0, (res.stdout, res.stderr)


# --- AC-16 ------------------------------------------------------------------

def test_changelog_mentions_743():
    """AC-16: CHANGELOG nennt #743 (#817: ohne Versionsabschnitt; Versionen prueft
    zentral tests/test_readme_version_195.py)."""
    from _changelog import assert_changelog_mentions  # #817: lokal, Datei sonst unberuehrt
    assert_changelog_mentions(743)
