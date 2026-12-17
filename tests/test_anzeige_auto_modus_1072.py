"""#1072: Der Auto-Modus verlangt vom PO keinen Befehl, den Claude selbst ausfuehrt.

Spec: docs/specs/modules/anzeige-auto-modus-fehlschlag.md (AC-1 bis AC-12).

`end_state`/`render_plan` laufen im Prozess (reine Funktionen). `build_report` und
`workflow.py` laufen als Unterprozess in einem Projekt unter tmp_path; die Seitenleiste
wird ueber eine Attrappe fuer `herdr_bridge._launch` mitgeschrieben (kein echtes herdr,
kein Netz, Fake-`gh` endet immer mit Exit 1). Nur erfundene Namen und Nummern.
"""

import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
sys.path.insert(0, str(HOOKS_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _protokoll, _umgebung  # noqa: E402
from test_dirigent_stoerung_897 import _fragen, _starts  # noqa: E402

ISSUE = "10720"
WF = f"fix-{ISSUE}-anzeige"
NAMELESS = "demo-anzeige"  # Workflow ohne Issue-Nummer
NEXT_ISSUE = 10721
NOTE = "Claude wartet auf den zweiten Versuch"

FAILED_AT = "2026-01-02T10:00:00+00:00"
OLDER = "2026-01-02T09:00:00+00:00"
NEWER = "2026-01-02T11:00:00+00:00"

WAIT_TAIL = ". Du musst nichts tun, ich melde mich."
SLASH_RE = re.compile(r"/\d\d-[a-z-]+")

# (Notiz, Grund in der Zeile); None = Grund samt Doppelpunkt entfaellt
NOTES = [
    ("CI rot (tests)", "eine automatische Prüfung ist fehlgeschlagen"),
    ("Push fehlgeschlagen: remote abgelehnt", "das Hochladen ist fehlgeschlagen"),
    ("PR konnte nicht angelegt werden",
     "die Änderung ließ sich nicht zur Prüfung einreichen"),
    ("Merge-Konflikt mit main", "die Änderung passt nicht mehr zum aktuellen Hauptstand"),
    ("Schließ-Vermerk fehlt im PR-Text", "der Verweis auf die Aufgabe fehlt"),
    ("Merge nicht möglich: Branch protection", "das Zusammenführen wurde abgelehnt"),
    ("AC-7 live nicht erfüllt", "eine Anforderung ist live nicht erfüllt"),
    ("CI rot nach Merge-Konflikt", "eine automatische Prüfung ist fehlgeschlagen"),
    ("AC-Liste unklar", None),
    ("seltsamer Zustand xyz", None),
    (None, None),
    (502, None),
]

GH_STUB = "#!/bin/bash\nexit 1\n"

DEPLOY_CFG = "deploy:\n  command: echo deploy\n  verify: echo verify\n"
CONFIGS = {
    "auto": "autonomy:\n  mode: auto\n" + DEPLOY_CFG + "  autonomous: true\n",
    "auto-gesperrt": "autonomy:\n  mode: auto\n" + DEPLOY_CFG,
    "manual": DEPLOY_CFG + "  autonomous: true\n",
}

SIDEBAR_PY = f"""
import json, sys
sys.path.insert(0, {str(HOOKS_DIR)!r})
import herdr_bridge
print(json.dumps([herdr_bridge.build_report(d) for d in json.loads(sys.stdin.read())]))
"""

# workflow.py mit mitgeschriebener Seitenleiste; argv: Logdatei, workflow-Argumente
RECORD_PY = f"""
import json, sys
sys.path.insert(0, {str(HOOKS_DIR)!r})
import herdr_bridge
log = sys.argv[1]
def launch(binary, args, wait, timeout):
    with open(log, "a") as f:
        f.write(json.dumps([str(a) for a in args]) + "\\n")
herdr_bridge._pane = lambda: "p1"
herdr_bridge._binary = lambda: "/nirgends/herdr"
herdr_bridge._launch = launch
import workflow
sys.argv = ["workflow.py"] + sys.argv[2:]
workflow.main()
"""


# --- Helfer ------------------------------------------------------------------

def _wf():
    import workflow  # noqa: PLC0415
    return workflow


@pytest.fixture(autouse=True)
def _isoliert(tmp_path, monkeypatch):
    """Kein Zugriff auf Config, Register oder herdr der laufenden Sitzung."""
    for key in list(os.environ):
        if key.startswith(("HERDR_", "OPENSPEC_", "GH_", "CLAUDE_")):
            monkeypatch.delenv(key)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))


def _data(phase: str = "phase8_complete", name: str = WF, wtype: str = "bugfix",
          **fields) -> dict:
    data = {"name": name, "workflow_type": wtype, "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _ship_failed(note="CI rot (tests)", **fields) -> dict:
    if note is not None:
        fields["ship_note"] = note
    fields.setdefault("ship_at", FAILED_AT)
    return _data(ship_status="failed", **fields)


def _deploy_failed(note="CI rot (tests)", **fields) -> dict:
    if note is not None:
        fields["deploy_note"] = note
    fields.setdefault("deploy_at", FAILED_AT)
    fields.setdefault("ship_status", "done")
    return _data(deploy_status="failed", **fields)


def _fix_line(what: str, head: str, reason: "str | None") -> str:
    tail = f": {reason}" if reason else ""
    return f"⏳ Läuft noch: Claude behebt {what} von {head}{tail}{WAIT_TAIL}"


def _note_line(note: str) -> str:
    return f"⏳ Läuft noch: {note}{WAIT_TAIL}"


def _project(tmp_path: Path, mode: str):
    root = tmp_path / f"case-{mode}"
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_archive").mkdir(parents=True)
    (proj / "_home").mkdir()
    (proj / "openspec.yaml").write_text(CONFIGS[mode])
    bindir = root / "bin"
    bindir.mkdir()
    stub = bindir / "gh"
    stub.write_text(GH_STUB)
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "GH_", "CLAUDE_"))}
    env.update({
        "CLAUDE_PROJECT_DIR": str(proj),
        "HOME": str(proj / "_home"),
        "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}",
        "OPENSPEC_ISSUE_CLAIM": "0",
    })
    return proj, env


def _reports(tmp_path: Path, mode: str, datas: list) -> list:
    """`build_report` je State in einem Projekt mit der Config `mode`."""
    if not (tmp_path / f"case-{mode}").exists():
        _project(tmp_path, mode)
    proj = tmp_path / f"case-{mode}" / "proj"
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "GH_", "CLAUDE_"))}
    env.update({"CLAUDE_PROJECT_DIR": str(proj), "HOME": str(proj / "_home"),
                "OPENSPEC_ISSUE_CLAIM": "0"})
    res = subprocess.run([sys.executable, "-c", SIDEBAR_PY], input=json.dumps(datas),
                         capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])


def _record(proj: Path, env: dict, *args) -> list:
    """`workflow.py <args>`; Rueckgabe: Seitenleisten-Meldungen dieses Aufrufs."""
    log = proj.parent / "leiste.log"
    log.write_text("")
    res = subprocess.run([sys.executable, "-c", RECORD_PY, str(log), *args],
                         capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr
    return [json.loads(z) for z in log.read_text().splitlines()]


def _parse_report(args: list) -> dict:
    tokens = {}
    for i, arg in enumerate(args):
        if arg == "--token":
            key, _, value = args[i + 1].partition("=")
            tokens[key] = value
    title = args[args.index("--title") + 1] if "--title" in args else None
    return {"title": title, "tokens": tokens}


def _dirigent_mit(tmp_path, monkeypatch, tokens: dict):
    """Dienst mit einer ruhenden Sitzung, deren Ist aus den echten Tokens entsteht."""
    import dirigent
    import lage_uebersicht as lu
    text = json.dumps({"result": {"agents": [
        {"agent_status": "idle", "pane_id": "p1", "cwd": "/x/agent-os-openspec",
         "tokens": tokens}]}})
    roh = lu.parse_agents(text, "iMac")
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch,
                                 status={int(ISSUE): "open", NEXT_ISSUE: "open"})
    monkeypatch.setattr(lu, "collect_sessions", lambda repo, **kw: (list(roh), []))
    monkeypatch.setattr(lu, "hintergrund_laeuft", lambda pane, machine: False)
    root = tmp_path / "dirigent-root"
    root.mkdir()
    d = {"repo": "agent-os-openspec", "plaetze": {"iMac": 1}, "gestartet_um": {}}
    monkeypatch.setattr(dd, "ist_sammeln",
                        lambda auftrag, soll, jetzt: dirigent._ist(root, d, soll, jetzt))
    prompts = []

    def prompt(pane, text, machine=None):
        prompts.append({"pane": pane, "text": text})
        return True, "gesendet"
    import herdr_bridge
    monkeypatch.setattr(herdr_bridge, "prompt_pane", prompt)
    starts = _starts(monkeypatch)
    dd.auftrag_add("henemm-infra", [f"#{ISSUE}", f"#{NEXT_ISSUE}"])
    return dd, ordner, prompts, starts


def _assert_einmal_angestossen(dd, ordner, prompts, starts, befehl: str) -> None:
    for offset in (0, 240):
        assert dd.run(jetzt=JETZT + offset) == 0
    assert prompts == [], "vor fuenf Minuten kein Anstoss"
    assert dd.run(jetzt=JETZT + 300) == 0
    assert prompts == [{"pane": "p1", "text": befehl}]
    for offset in (360, 700, 1300):
        assert dd.run(jetzt=JETZT + offset) == 0
    assert prompts == [{"pane": "p1", "text": befehl}], "genau ein Anstoss"
    arten = [z["aktion"].get("art") for z in _protokoll(ordner)]
    assert arten.count("anstossen") == 1, arten
    assert "melden_haenger" in arten, arten
    assert len(_fragen(starts)) == 1, starts


# --- AC-1 --------------------------------------------------------------------

def test_ac1_keine_du_zeile_mit_slash_befehl():
    wf = _wf()
    phases = list(wf.NEXT_STEP) + ["phase_unbekannt"]  # Rueckfall ohne Schritt
    variants = [{}, {"spec_file": "docs/specs/demo.md"}, {"red_test_done": True},
                {"no_build_reason": "doppelt"}, {"workflow_type": "direct"},
                {"workflow_type": "feature-fast"},
                {"adversary_results": [{"verdict": "BROKEN"}, {"verdict": "BROKEN"}]},
                {"waiting_on": NOTE}]
    queues = [{}, {"queue_next": NEXT_ISSUE}, {"queue_next": NEXT_ISSUE, "autark": True}]
    funde, du_zeilen = set(), 0
    for name in (WF, NAMELESS):
        for phase in phases:
            for extra in variants:
                for ship in (None, "open", "running", "failed", "done", "skipped"):
                    for status in (None, "running", "done", "failed"):
                        fields = dict(extra)
                        if ship:
                            fields["ship_status"] = ship
                        if status:
                            fields["deploy_status"] = status
                        data = _data(phase, name=name, **fields)
                        for autonomous in (False, True):
                            for deploy in ("configured", "off"):
                                for queue in queues:
                                    es = wf.end_state(data, deploy=deploy,
                                                      autonomous=autonomous,
                                                      auto_mode=True, **queue)
                                    if not es["line"].startswith("❗"):
                                        continue
                                    du_zeilen += 1
                                    befehle = set(SLASH_RE.findall(es["line"]))
                                    if not autonomous:
                                        befehle -= {"/70-deploy"}
                                    if befehle:
                                        funde.add((phase, ship, status, autonomous,
                                                   es["line"]))
    assert du_zeilen, "Matrix ohne eine einzige ❗-Zeile prueft nichts"
    assert not funde, f"{len(funde)} ❗-Zeilen mit Befehl, z. B. {sorted(map(str, funde))[:5]}"


# --- AC-2 --------------------------------------------------------------------

@pytest.mark.parametrize("note,reason", NOTES)
def test_ac2_auslieferung_rot_claude_behebt(note, reason):
    wf = _wf()
    for name, head, cmd in ((WF, f"#{ISSUE}", f"/60-validate #{ISSUE}"),
                            (NAMELESS, NAMELESS, "/60-validate")):
        data = _ship_failed(note, name=name)
        line = _fix_line("die Auslieferung", head, reason)
        for archived in (False, True):
            es = wf.end_state(data, archived=archived, auto_mode=True)
            assert es == {"kind": "waiting", "line": line, "cmd": cmd}
            out = wf.render_plan(data, archived=archived, queue={"auto_mode": True})
            assert out.splitlines()[-1] == line, out


# --- AC-3 --------------------------------------------------------------------

@pytest.mark.parametrize("ship_at,waiting_at", [
    (FAILED_AT, NEWER), (FAILED_AT, FAILED_AT), (None, OLDER)])
def test_ac3_neuer_vermerk_geht_vor(ship_at, waiting_at):
    wf = _wf()
    data = _ship_failed(ship_at=ship_at, waiting_on=NOTE, waiting_at=waiting_at)
    for archived in (False, True):
        es = wf.end_state(data, archived=archived, auto_mode=True)
        assert es == {"kind": "waiting", "line": _note_line(NOTE), "cmd": None}


# --- AC-4 --------------------------------------------------------------------

@pytest.mark.parametrize("waiting_at", [None, "gestern", OLDER],
                         ids=["ohne", "unlesbar", "aelter"])
def test_ac4_alter_vermerk_verdeckt_nichts(tmp_path, waiting_at):
    wf = _wf()
    fields = {"waiting_on": NOTE,
              "waiting_until": {"fuer": NOTE, "bis": "2099-01-01T10:00:00+00:00"}}
    if waiting_at:
        fields["waiting_at"] = waiting_at
    reason = "eine automatische Prüfung ist fehlgeschlagen"
    cases = [
        (_ship_failed(**fields), "die Auslieferung", f"/60-validate #{ISSUE}"),
        (_deploy_failed(**fields), "das Deploy", f"/70-deploy #{ISSUE}"),
    ]
    for data, what, cmd in cases:
        es = wf.end_state(data, deploy="configured", autonomous=True, auto_mode=True)
        assert es == {"kind": "waiting", "line": _fix_line(what, f"#{ISSUE}", reason),
                      "cmd": cmd}
    for (_data_, _what, cmd), report in zip(cases, _reports(tmp_path, "auto",
                                                            [c[0] for c in cases])):
        assert report is not None, cmd
        tokens = report["tokens"]
        assert tokens["next"] == cmd, tokens
        assert tokens["wartet"] == "" and tokens["wartet_bis"] == "", tokens
        assert tokens["state"] == "läuft", tokens


# --- AC-5 --------------------------------------------------------------------

def test_ac5_deploy_rot_claude_behebt():
    wf = _wf()
    kw = {"deploy": "configured", "autonomous": True, "auto_mode": True}
    for note, reason in (("CI rot (tests)", "eine automatische Prüfung ist fehlgeschlagen"),
                         ("Healthcheck 502", None), (None, None)):
        for name, head, cmd in ((WF, f"#{ISSUE}", f"/70-deploy #{ISSUE}"),
                                (NAMELESS, NAMELESS, "/70-deploy")):
            for archived in (False, True):
                es = wf.end_state(_deploy_failed(note, name=name), archived=archived, **kw)
                assert es == {"kind": "waiting",
                              "line": _fix_line("das Deploy", head, reason), "cmd": cmd}
    for deploy_at, waiting_at in ((FAILED_AT, NEWER), (FAILED_AT, FAILED_AT), (None, OLDER)):
        es = wf.end_state(_deploy_failed(deploy_at=deploy_at, waiting_on=NOTE,
                                         waiting_at=waiting_at), **kw)
        assert es == {"kind": "waiting", "line": _note_line(NOTE), "cmd": None}


# --- AC-6 --------------------------------------------------------------------

def test_ac6_deploy_ohne_autonomous_fragt(tmp_path):
    wf = _wf()
    cmd = f"/70-deploy #{ISSUE}"
    offen = f"❗ Du: {cmd} — der Code ist fertig, das Deploy steht noch aus"
    rot = f"❗ Du: {cmd} — Deploy fehlgeschlagen (Healthcheck 502), bitte neu anstoßen"
    kw = {"deploy": "configured", "autonomous": False, "auto_mode": True}
    cases = [(_data(), offen), (_data(ship_status="done"), offen),
             (_deploy_failed("Healthcheck 502"), rot),
             (_deploy_failed("Healthcheck 502", waiting_on=NOTE, waiting_at=NEWER), rot)]
    for data, line in cases:
        for archived in (False, True):
            es = wf.end_state(data, archived=archived, **kw)
            assert es == {"kind": "you", "line": line, "cmd": cmd}
    assert _reports(tmp_path, "auto-gesperrt", [c[0] for c in cases]) == [None] * len(cases)


# --- AC-7 --------------------------------------------------------------------

def test_ac7_uebrige_zeilen_im_auto_modus():
    wf = _wf()

    def closing(head):
        return (f"⏳ Läuft noch: Claude schließt {head} ab (ausgeliefert, aber noch nicht "
                f"abgeschlossen){WAIT_TAIL}")

    # ausgeliefert, nicht abgeschlossen
    for phase, step in (("phase7_validate", "/60-validate"),
                        ("phase6_implement", "/50-implement")):
        es = wf.end_state(_data(phase, ship_status="done"), auto_mode=True)
        assert es == {"kind": "waiting", "line": closing(f"#{ISSUE}"),
                      "cmd": f"{step} #{ISSUE}"}
    es = wf.end_state(_data("phase6_implement", wtype="direct", ship_status="done"),
                      auto_mode=True)
    assert es == {"kind": "waiting", "line": closing(f"#{ISSUE}"),
                  "cmd": f"/00-intake #{ISSUE}"}
    es = wf.end_state(_data("phase7_validate", name=NAMELESS, ship_status="done"),
                      auto_mode=True)
    assert es["line"] == closing(NAMELESS), es

    # naechstes Issue, Auftrag nicht autark
    es = wf.end_state(_data(ship_status="done"), queue_next=NEXT_ISSUE, autark=False,
                      auto_mode=True)
    assert es == {"kind": "you", "cmd": None,
                  "line": f"❗ Du: Soll ich mit #{NEXT_ISSUE} weitermachen? — nächstes Issue "
                          "aus deinem Auftrag"}

    # /00-intake und Rueckfall ohne bekannten Schritt
    for phase, why in (("phase0_idle", "die Aufgabe muss zuerst eingeordnet werden"),
                       ("phase_unbekannt", "der nächste Schritt liegt bei dir")):
        for name, question in ((WF, f"Soll ich #{ISSUE} jetzt angehen?"),
                               (NAMELESS, "Welche Aufgabe soll ich angehen?")):
            es = wf.end_state(_data(phase, name=name), auto_mode=True)
            assert es == {"kind": "you", "cmd": None,
                          "line": f"❗ Du: {question} — {why}"}


# --- AC-8 --------------------------------------------------------------------

def test_ac8_manual_unveraendert(tmp_path):
    wf = _wf()
    n = f"#{ISSUE}"
    note = {"waiting_on": NOTE, "waiting_at": NEWER}
    dep = {"deploy": "configured", "autonomous": True}
    ship_line = (f"❗ Du: /60-validate {n} — Auslieferung fehlgeschlagen (CI rot (tests)), "
                 "bitte neu anstoßen")
    deploy_line = (f"❗ Du: /70-deploy {n} — Deploy fehlgeschlagen (CI rot (tests)), "
                   "bitte neu anstoßen")
    open_line = f"❗ Du: /70-deploy {n} — der Code ist fertig, das Deploy steht noch aus"
    cases = [  # (State, kwargs, Art, Zeile, cmd)
        (_ship_failed(), {}, "you", ship_line, f"/60-validate {n}"),
        (_ship_failed(**note), {}, "you", ship_line, f"/60-validate {n}"),
        (_deploy_failed(), dep, "you", deploy_line, f"/70-deploy {n}"),
        (_deploy_failed(**note), dep, "you", deploy_line, f"/70-deploy {n}"),
        (_data(ship_status="done"), {"deploy": "configured"}, "you", open_line,
         f"/70-deploy {n}"),
        (_data("phase7_validate", ship_status="done"), {}, "you",
         f"❗ Du: /60-validate {n} — als Nächstes wird die Umsetzung geprüft",
         f"/60-validate {n}"),
        (_data("phase7_validate", ship_status="done", **note), {}, "waiting",
         _note_line(NOTE), None),
        (_data(ship_status="done"), {"queue_next": NEXT_ISSUE}, "you",
         f"❗ Du: /00-intake #{NEXT_ISSUE} — nächstes Issue aus deinem Auftrag",
         f"/00-intake #{NEXT_ISSUE}"),
        (_data("phase0_idle"), {}, "you",
         f"❗ Du: /00-intake {n} — die Aufgabe muss zuerst eingeordnet werden",
         f"/00-intake {n}"),
        (_data("phase_unbekannt"), {}, "you",
         "❗ Du: /00-intake — der nächste Schritt liegt bei dir", None),
    ]
    for data, kw, kind, line, cmd in cases:
        for mode in ({}, {"auto_mode": False}):
            es = wf.end_state(data, **kw, **mode)
            assert es == {"kind": kind, "line": line, "cmd": cmd}

    ship, deploy = _reports(tmp_path, "manual",
                            [_ship_failed(**note), _deploy_failed()])
    assert ship["tokens"]["state"] == "du", ship
    assert ship["tokens"]["next"] == "", ship
    assert ship["tokens"]["wartet"] == NOTE, ship
    assert deploy is None, deploy

    proj = tmp_path / "case-manual" / "proj"
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "GH_", "CLAUDE_"))}
    env.update({"CLAUDE_PROJECT_DIR": str(proj), "HOME": str(proj / "_home"),
                "OPENSPEC_ISSUE_CLAIM": "0"})
    (proj / ".claude" / "workflows" / "_archive" / f"{WF}.json").write_text(
        json.dumps(_data(ship_status="done")))
    for status in ("running", "failed", "done"):
        assert _record(proj, env, "deploy-status", status, ISSUE) == [], status


# --- AC-9 --------------------------------------------------------------------

def test_ac9_dirigent_stoesst_auslieferung_einmal_an(tmp_path, monkeypatch):
    [report] = _reports(tmp_path, "auto", [_ship_failed()])
    befehl = f"/60-validate #{ISSUE}"
    assert report["tokens"]["next"] == befehl, report
    dd, ordner, prompts, starts = _dirigent_mit(tmp_path, monkeypatch, report["tokens"])
    _assert_einmal_angestossen(dd, ordner, prompts, starts, befehl)


# --- AC-10 -------------------------------------------------------------------

def test_ac10_deploy_rot_sichtbar_und_einmal_angestossen(tmp_path, monkeypatch):
    import dirigent
    proj, env = _project(tmp_path, "auto")
    state_file = proj / ".claude" / "workflows" / "_archive" / f"{WF}.json"
    state_file.write_text(json.dumps(_data(ship_status="done")))
    befehl = f"/70-deploy #{ISSUE}"

    calls = _record(proj, env, "deploy-status", "failed", ISSUE, "--note", "CI rot")
    assert len(calls) == 1, calls
    report = _parse_report(calls[0])
    assert report["title"] == f"#{ISSUE} 8/8 DEPLOY", report
    tokens = report["tokens"]
    assert tokens["step"] == "DEPLOY" and tokens["next"] == befehl, tokens
    assert tokens["state"] == "läuft" and tokens["wartet"] == "", tokens
    assert dirigent.phase_schluessel("8/8 DEPLOY") != dirigent.PHASE8

    # neuerer Vermerk: `wartet` statt Befehl
    [report] = _record(proj, env, "waiting", NOTE, ISSUE)
    noted = _parse_report(report)["tokens"]
    assert noted["wartet"] == NOTE and noted["next"] == "", noted

    [report] = _record(proj, env, "deploy-status", "running", ISSUE)
    running = _parse_report(report)
    assert running["title"] == f"#{ISSUE} 8/8 DEPLOY", running
    assert running["tokens"]["next"] == "", running

    [report] = _record(proj, env, "deploy-status", "done", ISSUE)
    assert "--clear-title" in report, report

    # anderer Workflow aktiv: dessen Leiste bleibt stehen
    other = "feat-10729-anderes"
    (proj / ".claude" / "workflows" / f"{other}.json").write_text(
        json.dumps(_data("phase6_implement", name=other)))
    pointer = proj / ".claude" / "active_workflow"
    pointer.write_text(other)
    assert _record(proj, env, "deploy-status", "failed", ISSUE) == []

    dd, ordner, prompts, starts = _dirigent_mit(tmp_path, monkeypatch, tokens)
    _assert_einmal_angestossen(dd, ordner, prompts, starts, befehl)


# --- AC-11 -------------------------------------------------------------------

def test_ac11_vermerk_verhindert_anstoss(tmp_path, monkeypatch):
    [report] = _reports(tmp_path, "auto",
                        [_ship_failed(waiting_on=NOTE, waiting_at=NEWER)])
    assert report["tokens"]["wartet"] == NOTE, report
    dd, ordner, prompts, _fragen_starts = _dirigent_mit(tmp_path, monkeypatch,
                                                       report["tokens"])
    for offset in (0, 300, 700, 1300):
        assert dd.run(jetzt=JETZT + offset) == 0
    assert prompts == []
    assert not [z for z in _protokoll(ordner) if z["aktion"].get("art") == "anstossen"]


# --- AC-12 -------------------------------------------------------------------

def _absatz_mit(path: str, *woerter: str) -> bool:
    text = (REPO_ROOT / path).read_text(encoding="utf-8").lower()
    return any(all(w.lower() in absatz for w in woerter)
               for absatz in re.split(r"\n\s*\n", text))


@pytest.mark.parametrize("path,woerter", [
    ("core/commands/60-validate.md", ("Auto-Modus", "Auslieferung", "selbst", "waiting")),
    ("skills/60-validate/SKILL.md", ("Auto-Modus", "Auslieferung", "selbst", "waiting")),
    ("core/commands/70-deploy.md", ("Auto-Modus", "deploy.autonomous", "behebt", "selbst")),
    ("skills/70-deploy/SKILL.md", ("Auto-Modus", "deploy.autonomous", "behebt", "selbst")),
    ("docs/bedienung.md", ("Auto-Modus", "Auslieferung", "behebt")),
    ("docs/dirigent.md", ("Auto-Modus", "Auslieferung", "Deploy")),
])
def test_ac12_befehlstexte_und_anleitung(path, woerter):
    assert _absatz_mit(path, *woerter), f"{path}: kein Absatz mit {woerter}"
