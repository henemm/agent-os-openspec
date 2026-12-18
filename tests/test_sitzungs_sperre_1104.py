"""Sitzungs-Sperre: Sitzungen sehen nur Sitzungen des eigenen Projekts (#1104).

Spec: docs/specs/hooks/sitzungs-sperre-1104.md (AC-1 bis AC-16).

Aufbau: der echte `core/hooks/bash_gate.py` als Unterprozess, Hook-Eingabe ueber stdin
(mit `session_id`); nachgestellte `herdr`, `hc` und `herdr-app` in einem temporaeren
PATH-Ordner, die ihre Antworten aus `welt.json` lesen und jeden Aufruf in `aufrufe.log`
protokollieren. Projekte sind temporaere Git-Repos (`alpha-app` = eigenes Projekt A,
`beta-app` = fremdes Projekt B, `gamma-app` = weiteres fremdes Projekt C). HOME, Dirigent-
Ordner und alle HERDR_*/HC_*/OPENSPEC_*/CLAUDE_*-Variablen sind isoliert, damit nichts vom
echten Rechner einfliesst. Nutzernachrichten laufen ueber den echten
`core/hooks/phase_listener.py` (AC-3, AC-4).

"Erlaubt"-Faelle haben im selben Test eine Gegenprobe (gleicher Aufbau, fremdes Ziel wird
abgelehnt), damit sie ohne die Sperre nicht leer gruen sind.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
BASH_GATE = HOOKS_DIR / "bash_gate.py"
PHASE_LISTENER = HOOKS_DIR / "phase_listener.py"

SPERRE = "Sitzungs-Sperre"
SCHALTER = "sitzungs_sperre.enabled"
PLUGIN_BLOCK = "qa_gate:\n  enabled: true\n"  # macht die Root-config.yaml zur Plugin-Config (#372)

EIGENER_PANE, EIGENER_BEREICH, EIGENES_TERMINAL = "wA1:p1", "wA1", "t11"
FREMDER_PANE, FREMDES_TERMINAL = "wB9:p2", "t21"


# --------------------------------------------------------------------------- #
# Nachgestellte Programme
# --------------------------------------------------------------------------- #

_FAKE_KOPF = '''#!{python}
import json, sys, time
from pathlib import Path
D = Path(__file__).resolve().parent
with open(D / "aufrufe.log", "a", encoding="utf-8") as f:
    f.write({prog!r} + " " + json.dumps(sys.argv[1:]) + "\\n")
W = json.loads((D / "welt.json").read_text(encoding="utf-8"))
a = sys.argv[1:]
if W.get("hang"):
    time.sleep(15)
def out(x):
    print(json.dumps(x))
    sys.exit(0)
def such(tabelle, ziel):
    if ziel in tabelle:
        return tabelle[ziel]
    return next((v for v in tabelle.values() if v.get("name") == ziel), None)
'''

_FAKE_HERDR = '''
if a[:1] == ["--machine"]:
    print(json.dumps({"error": {"code": "machine_unreachable"}}), file=sys.stderr)
    sys.exit(1)
if len(a) >= 3 and a[0] in ("pane", "agent") and a[1] == "get":
    p = such(W["panes"], a[2])
    if p is None:
        print(json.dumps({"error": {"code": "not_found", "message": "not found"}}))
        sys.exit(1)
    key = a[0]
    out({"id": "cli:%s:get" % key, "result": {key: p, "type": key + "_info"}})
if a[:2] == ["agent", "list"]:
    out({"id": "cli:agent:list", "result": {"agents": list(W["panes"].values()),
                                              "type": "agent_list"}})
if a[:2] == ["pane", "list"]:
    out({"id": "cli:pane:list", "result": {"panes": list(W["panes"].values()),
                                             "type": "pane_list"}})
if a[:2] == ["workspace", "list"]:
    ws = sorted({p["workspace_id"] for p in W["panes"].values()})
    out({"id": "cli:workspace:list", "result": {"workspaces": [
        {"workspace_id": w, "label": w} for w in ws], "type": "workspace_list"}})
out({"id": "cli:ok", "result": {}})
'''

_FAKE_HC = '''
if len(a) >= 2 and a[0] == "get":
    t = such(W["terminals"], a[1])
    if t is None:
        print("not_found: " + a[1], file=sys.stderr)
        sys.exit(1)
    out(t)
if a[:1] == ["ls"]:  # wie echtes `hc ls` (gepipt): eine JSON-Zeile
    out({"terminals": [dict(t, status="idle") for t in W["terminals"].values()]})
if a[:1] == ["run"]:
    out({"terminal": "t99", "id": "t99"})
out({})
'''

_FAKE_HERDR_APP = '''
if a[:1] == ["ls"]:  # wie echtes `herdr-app ls`: mehrzeiliges JSON
    print(json.dumps({"spaces": W["spaces"]}, indent=2))
    sys.exit(0)
if a[:2] == ["do", "space.new"]:
    out({"terminal": "t98", "space": "s98"})
out({})
'''


def _pane(pane_id: str, cwd, name: str = "") -> dict:
    """Wie `herdr pane get`/`agent get` (result.pane bzw. result.agent)."""
    ws = pane_id.split(":")[0]
    p = {"agent": "claude", "agent_status": "idle", "pane_id": pane_id,
         "workspace_id": ws, "tab_id": f"{ws}:t1", "terminal_id": f"term_{ws}",
         "focused": False, "revision": 1, "state_change_seq": 1, "title": "", "tokens": {}}
    if cwd is not None:
        p["cwd"] = str(cwd)
        p["foreground_cwd"] = str(cwd)
    if name:
        p["name"] = name
    return p


def _terminal(tid: str, cwd, name: str = "") -> dict:
    """Wie `hc get <t>`: `address`, `cwd` = Startordner, `foreground.cwd` = aktueller Ordner."""
    return {"address": tid, "name": name or tid, "state": "live", "cwd": str(cwd),
            "foreground": {"argv": ["claude"], "cwd": str(cwd)},
            "status": {"state": "idle"}}


# --------------------------------------------------------------------------- #
# Aufbau
# --------------------------------------------------------------------------- #

def _git_init(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(path)], check=True, capture_output=True)
    return path


def _space(sid: str, folder, tabs: dict) -> dict:
    """Wie ein Eintrag aus `herdr-app ls`: {Tab-ID: [(Terminal, Pane, Name)]}."""
    return {"id": sid, "name": sid, "folder": str(folder), "machine": None, "tabs": [
        {"id": tid, "name": "1", "terminals": [
            {"terminal": t, "pane": p, "status": "idle", "app": "claude-code", "name": n}
            for t, p, n in terms]} for tid, terms in tabs.items()]}


def _welt(tmp_path: Path, name: str = "w", *, config: str = "", hang: bool = False,
          umgebung: str = "herdr", session_in: str = "A", rechner=None,
          auftraege=None, plugin_block: bool = True) -> dict:
    root = tmp_path / name
    dev = root / "dev"
    a = _git_init(dev / "alpha-app")
    b = _git_init(dev / "beta-app")
    c = _git_init(dev / "gamma-app")
    z = (dev / "alpha-zusatz")
    z.mkdir(parents=True)
    (b / ".claude" / "worktrees" / "issue-7").mkdir(parents=True)
    (a / "src").mkdir()
    lose = root / "lose"  # weder ~/Developer/<name> noch Git-Repo
    lose.mkdir(parents=True)
    (a / "config.yaml").write_text((PLUGIN_BLOCK if plugin_block else "") + config,
                                   encoding="utf-8")
    home, dirigent, fake = root / "home", root / "dirigent", root / "bin"
    for d in (home, dirigent, fake):
        d.mkdir(parents=True)
    if rechner is not None:
        (dirigent / "rechner.json").write_text(json.dumps(rechner), encoding="utf-8")
    if auftraege is not None:
        (dirigent / "auftraege.json").write_text(json.dumps(auftraege), encoding="utf-8")
    panes = {
        EIGENER_PANE: _pane(EIGENER_PANE, a, "alpha-lead"),
        "wA1:p2": _pane("wA1:p2", a, "alpha-zwei"),
        FREMDER_PANE: _pane(FREMDER_PANE, b, "beta-eins"),
        "wB9:p3": _pane("wB9:p3", b / ".claude" / "worktrees" / "issue-7"),
        "wB9:p5": _pane("wB9:p5", b, "helfer"),
        "wC1:p1": _pane("wC1:p1", c, "gamma-eins"),
        "wZ1:p1": _pane("wZ1:p1", z),
        "wX1:p1": _pane("wX1:p1", None),
        "wN1:p1": _pane("wN1:p1", lose),
    }
    terminals = {
        EIGENES_TERMINAL: _terminal(EIGENES_TERMINAL, a),
        "t12": _terminal("t12", a),
        FREMDES_TERMINAL: _terminal(FREMDES_TERMINAL, b, "beta-term"),
        "t31": _terminal("t31", b, "helfer2"),
        "t32": _terminal("t32", b, "helfer3"),
        "t41": _terminal("t41", c),
    }
    spaces = [_space("spA", a, {"tbA": [(EIGENES_TERMINAL, "pA1", None), ("t12", "pA2", None)]}),
              _space("spB", b, {"tbB": [(FREMDES_TERMINAL, "pB1", "beta-term")]}),
              _space("helfer3", b, {"tbH": [("t32", "pH1", None)]})]
    (fake / "welt.json").write_text(json.dumps(
        {"panes": panes, "terminals": terminals, "spaces": spaces, "hang": hang}),
        encoding="utf-8")
    (fake / "aufrufe.log").write_text("", encoding="utf-8")
    for prog, body in (("herdr", _FAKE_HERDR), ("hc", _FAKE_HC),
                       ("herdr-app", _FAKE_HERDR_APP)):
        f = fake / prog
        f.write_text(_FAKE_KOPF.format(python=sys.executable, prog=prog) + body,
                     encoding="utf-8")
        f.chmod(0o755)
    socket = root / "socket"
    socket.write_text("", encoding="utf-8")

    cwd = {"A": a, "Z": z, "A_sub": a / "src"}[session_in]
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "HC_", "OPENSPEC_", "CLAUDE_", "GIT_"))}
    env.update(
        HOME=str(home),
        PATH=os.pathsep.join([str(fake), str(Path(sys.executable).parent),
                              "/usr/bin", "/bin", "/usr/sbin", "/sbin"]),
        CLAUDE_PROJECT_DIR=str(cwd), CLAUDE_PLUGIN_ROOT=str(REPO_ROOT),
        OPENSPEC_DIRIGENT_DIR=str(dirigent), OPENSPEC_DIRIGENT_RECHNER="testrechner",
        OPENSPEC_KAPAZITAET="0", HERDR_BIN_PATH=str(fake / "herdr"),
    )
    if umgebung == "herdr":
        env.update(HERDR_ENV="1", HERDR_PANE_ID=EIGENER_PANE,
                   HERDR_WORKSPACE_ID=EIGENER_BEREICH, HERDR_TAB_ID=f"{EIGENER_BEREICH}:t1",
                   HERDR_SOCKET_PATH=str(socket))
    else:  # neue Herdr-App
        env.update(HC_TERMINAL_ID=EIGENES_TERMINAL, HC_TERMINAL_SOCKET=str(socket))
    return {"root": root, "A": a, "B": b, "C": c, "Z": z, "cwd": cwd, "env": env,
            "bin": fake, "log": fake / "aufrufe.log", "sid": f"sess-{name}"}


def _gate(w: dict, command: str, *, hooks: Path = HOOKS_DIR, timeout: float = 20):
    payload = {"session_id": w["sid"], "transcript_path": "", "cwd": str(w["cwd"]),
               "hook_event_name": "PreToolUse", "tool_name": "Bash",
               "tool_input": {"command": command}}
    return subprocess.run([sys.executable, str(hooks / "bash_gate.py")],
                          input=json.dumps(payload), cwd=str(w["cwd"]), env=w["env"],
                          capture_output=True, text=True, timeout=timeout)


def _nachricht(w: dict, prompt: str) -> None:
    """Nutzernachricht ueber den echten phase_listener (UserPromptSubmit)."""
    payload = {"session_id": w["sid"], "transcript_path": "", "cwd": str(w["cwd"]),
               "hook_event_name": "UserPromptSubmit", "prompt": prompt}
    subprocess.run([sys.executable, str(PHASE_LISTENER)], input=json.dumps(payload),
                   cwd=str(w["cwd"]), env=w["env"], capture_output=True, text=True,
                   timeout=60)


def _text(proc) -> str:
    return (proc.stderr or "") + (proc.stdout or "")


def _gesperrt(w: dict, cmds, needles=(SPERRE, SCHALTER)) -> list:
    wrong = []
    for cmd in cmds:
        proc = _gate(w, cmd)
        fehlt = [n for n in needles if n not in _text(proc)]
        if proc.returncode != 2 or fehlt:
            wrong.append(f"  abgelehnt erwartet {cmd!r}: rc={proc.returncode}, fehlt={fehlt}, "
                         f"stderr={proc.stderr.strip()[:200]!r}")
    return wrong


def _frei(w: dict, cmds) -> list:
    wrong = []
    for cmd in cmds:
        proc = _gate(w, cmd)
        if proc.returncode != 0:
            wrong.append(f"  erlaubt erwartet {cmd!r}: rc={proc.returncode}, "
                         f"stderr={proc.stderr.strip()[:200]!r}")
    return wrong


def _fail(ac: str, wrong) -> None:
    assert not wrong, f"{ac}: {len(wrong)} Abweichungen:\n" + "\n".join(wrong)


# --------------------------------------------------------------------------- #
# AC-1 bis AC-16
# --------------------------------------------------------------------------- #

def test_fremdes_fenster_lesen_abgelehnt_mit_meldung(tmp_path):
    """AC-1: Fenster in Projekt B lesen -> Ablehnung mit Name, Schalter, richtigem Befehl."""
    w = _welt(tmp_path)
    proc = _gate(w, f"herdr pane read {FREMDER_PANE} --lines 50")
    msg = _text(proc)
    assert proc.returncode == 2, f"AC-1: rc={proc.returncode}, stderr={proc.stderr[:300]!r}"
    assert SPERRE in msg, msg
    assert SCHALTER in msg, msg
    assert "Lagebild" in msg or ("herdr agent list" in msg and "alpha-app" in msg), \
        f"AC-1: richtiger Befehl (Lagebild bzw. gefilterte Liste) fehlt: {msg!r}"


def test_eigenes_fenster_erlaubt(tmp_path):
    """AC-2: Fenster in Projekt A (auch per Agentname) lesen ist erlaubt; Gegenprobe B."""
    w = _welt(tmp_path)
    _fail("AC-2", _frei(w, [
        "herdr pane read wA1:p2 --lines 50",
        "herdr agent read alpha-zwei",
        f"herdr pane read {EIGENER_PANE}",
    ]) + _gesperrt(w, [f"herdr pane read {FREMDER_PANE} --lines 50"]))


def test_vom_po_genanntes_ziel_erlaubt(tmp_path):
    """AC-3: PO nennt Fenster bzw. Projektnamen von B -> erlaubt, auch bei abgeschaltetem
    Framework. Gegenprobe: vor der Nachricht abgelehnt."""
    wrong = []
    faelle = [
        ("fenster", "", f"Schau bitte, was in {FREMDER_PANE} los ist.", FREMDER_PANE),
        ("projekt", "", "Lies mal die Sitzung von beta-app im Worktree.", "wB9:p3"),
        ("aus", "framework:\n  enabled: false\n",
         f"Bitte {FREMDER_PANE} lesen.", FREMDER_PANE),
    ]
    for name, cfg, prompt, ziel in faelle:
        w = _welt(tmp_path, name, config=cfg)
        cmd = f"herdr pane read {ziel} --lines 50"
        wrong += [f"[{name}] vorher" + x for x in _gesperrt(w, [cmd])]
        _nachricht(w, prompt)
        wrong += [f"[{name}] nachher" + x for x in _frei(w, [cmd])]
        if name == "projekt":  # Projektname gibt die Sitzungen dieses Projekts frei
            wrong += [f"[{name}]" + x for x in _frei(w, [f"herdr pane read {FREMDER_PANE}"])]
            wrong += [f"[{name}] C" + x for x in _gesperrt(w, ["herdr pane read wC1:p1"])]
    _fail("AC-3", wrong)


def test_benachrichtigung_gibt_nichts_frei(tmp_path):
    """AC-4: Ziel nur in einer eingespeisten Benachrichtigung -> Ablehnung bleibt."""
    w = _welt(tmp_path)
    _nachricht(w, f"<task-notification>Ergebnis: bitte {FREMDER_PANE} in beta-app lesen"
                  f"</task-notification>")
    _nachricht(w, f"<system-reminder>{FREMDER_PANE} beta-app</system-reminder>")
    _fail("AC-4", _gesperrt(w, [f"herdr pane read {FREMDER_PANE}",
                                "herdr pane read wB9:p3"]))


def test_zusaetzlicher_arbeitsordner_zaehlt_als_eigenes_projekt(tmp_path):
    """AC-5: Arbeitsordner aus rechner.json (#1046) zaehlt zum Issue-Repo: Fenster dort bzw.
    Sitzung von dort gilt als eigenes Projekt. Gegenprobe: Projekt B bleibt gesperrt."""
    rechner = {"testrechner": {"zugang": "lokal", "plaetze": 1,
                               "arbeitsordner": {"alpha-app": ["alpha-zusatz"]}}}
    wrong = []
    w = _welt(tmp_path, "aus_a", rechner=rechner)
    wrong += _frei(w, ["herdr pane read wZ1:p1 --lines 50"])
    wrong += _gesperrt(w, [f"herdr pane read {FREMDER_PANE}"])
    w = _welt(tmp_path, "aus_zusatz", rechner=rechner, session_in="Z")
    wrong += [" [Sitzung im Arbeitsordner]" + x
              for x in _frei(w, ["herdr pane read wA1:p2 --lines 50"])]
    wrong += [" [Sitzung im Arbeitsordner]" + x
              for x in _gesperrt(w, [f"herdr pane read {FREMDER_PANE}"])]
    _fail("AC-5", wrong)


def test_gefuehrtes_vorhaben_in_anderem_repo_erlaubt(tmp_path):
    """AC-6: Vorhaben in beta-app mit `bereich == HERDR_WORKSPACE_ID` -> Lesen/Anschreiben
    erlaubt. Gegenprobe: gamma-app und ein fremd gefuehrtes Vorhaben bleiben gesperrt."""
    def auftrag(bereich):
        return [{"schluessel": "epic:beta-app#7", "art": "epic", "repo": "beta-app",
                 "epic": 7, "bereich": bereich}]
    w = _welt(tmp_path, "eigen", auftraege=auftrag(EIGENER_BEREICH))
    wrong = _frei(w, [f"herdr pane read {FREMDER_PANE} --lines 50",
                      f"herdr pane send-text {FREMDER_PANE} \"weiter\"",
                      f"herdr agent prompt {FREMDER_PANE} \"Stand?\""])
    wrong += _gesperrt(w, ["herdr pane read wC1:p1"])
    w = _welt(tmp_path, "fremd", auftraege=auftrag("wQ7"))
    wrong += [" [fremder Leitstand]" + x
              for x in _gesperrt(w, [f"herdr pane read {FREMDER_PANE}"])]
    _fail("AC-6", wrong)


def test_weitere_herdr_befehle_abgelehnt(tmp_path):
    """AC-7: send-text, send-keys, agent prompt, pane close auf B -> abgelehnt;
    Einzelabfragen (`get`) bleiben frei."""
    w = _welt(tmp_path)
    _fail("AC-7", _gesperrt(w, [
        f"herdr pane send-text {FREMDER_PANE} \"hallo\"",
        f"herdr pane send-keys {FREMDER_PANE} enter",
        f"herdr agent prompt {FREMDER_PANE} \"hallo\"",
        "herdr agent prompt beta-eins \"hallo\"",
        f"herdr pane close {FREMDER_PANE}",
    ]) + _frei(w, [f"herdr pane get {FREMDER_PANE}", f"herdr agent get {FREMDER_PANE}",
                   "herdr pane send-text wA1:p2 \"hallo\""]))


def test_hc_und_herdr_app_befehle_abgelehnt(tmp_path):
    """AC-8: hc read|send|keys|interrupt|kill und `herdr-app do` mit Ziel (Schliessen,
    Tasten) auf ein Terminal in B -> abgelehnt; `hc get` und eigenes Terminal frei."""
    w = _welt(tmp_path, umgebung="hc")
    t = FREMDES_TERMINAL
    _fail("AC-8", _gesperrt(w, [
        f"hc read --lines 100 {t}", f"hc send {t} \"hallo\"", f"hc keys {t} enter",
        f"hc interrupt {t}", f"hc kill {t}", "hc send beta-term \"hallo\"",
        f"herdr-app do terminal.kill --terminal {t}",
        f"herdr-app do terminal.send_key --terminal {t} --keys enter",
    ]) + _frei(w, [f"hc get {t}", "hc send t12 \"hallo\"", "hc read --lines 100 t12"]))


def test_ungefilterte_liste_abgelehnt_gefilterte_erlaubt(tmp_path):
    """AC-9: ungefilterte Listen -> abgelehnt mit fertigem gefilterten Befehl; mit Namen
    des eigenen Projekts (oder eigener Bereichs-ID) erlaubt (altes herdr und Herdr-App)."""
    wrong = []
    w = _welt(tmp_path, "herdr")
    for cmd in ("herdr agent list", "herdr pane list", "herdr workspace list",
                "herdr agent list | jq '.result.agents[].pane_id'"):
        proc = _gate(w, cmd)
        msg = _text(proc)
        if proc.returncode != 2 or SPERRE not in msg or SCHALTER not in msg \
                or "herdr agent list | jq" not in msg \
                or not ("alpha-app" in msg or EIGENER_BEREICH in msg):
            wrong.append(f"  [herdr] {cmd!r}: rc={proc.returncode}, msg={msg.strip()[:240]!r}")
    wrong += _frei(w, [
        "herdr agent list | jq -r --arg p \"/alpha-app\" "
        "'.result.agents[] | select(.cwd | contains($p)) | .pane_id'",
        "herdr agent list | jq --arg w \"$HERDR_WORKSPACE_ID\" "
        "'.result.agents[] | select(.workspace_id == $w)'",
    ])
    # F003: herdr liefert EINE JSON-Zeile, `| grep` filtert dort nichts.
    wrong += _gesperrt(w, ["herdr agent list | grep alpha-app",
                           f"herdr pane list | grep {EIGENER_BEREICH}"])
    w = _welt(tmp_path, "hc", umgebung="hc")
    for cmd in ("hc ls", "hc ls --all", "herdr-app ls"):
        proc = _gate(w, cmd)
        msg = _text(proc)
        lst = cmd.split(" --")[0]
        vorschlag = "hc ls --table | grep alpha-app" if lst == "hc ls" else lst
        if proc.returncode != 2 or SPERRE not in msg or SCHALTER not in msg \
                or vorschlag not in msg or "alpha-app" not in msg:
            wrong.append(f"  [hc] {cmd!r}: rc={proc.returncode}, msg={msg.strip()[:240]!r}")
    wrong += _frei(w, ["hc ls --table | grep alpha-app", "herdr-app ls | grep alpha-app"])
    # F003: `hc ls` gepipt = eine JSON-Zeile; grep ohne --table filtert nichts.
    wrong += _gesperrt(w, ["hc ls | grep alpha-app"])
    _fail("AC-9", wrong)


def test_selbst_gestartete_untersitzung_in_fremdem_repo_erlaubt(tmp_path):
    """AC-10: selbst gestartete Untersitzung in beta-app (herdr agent start, hc run --name,
    herdr-app do space.new --name) bleibt lesbar/anschreibbar. Gegenprobe: andere
    Sitzung in beta-app bleibt gesperrt."""
    wrong = []
    w = _welt(tmp_path, "herdr")
    wrong += _frei(w, ["herdr agent start helfer --kind claude --pane wB9:p5"])
    wrong += _frei(w, ["herdr agent prompt helfer \"weiter\"", "herdr pane read wB9:p5",
                       "herdr agent read helfer"])
    wrong += _gesperrt(w, [f"herdr pane read {FREMDER_PANE}"])
    w = _welt(tmp_path, "hc", umgebung="hc")
    b = w["B"]
    wrong += _frei(w, [f"hc run --bg --no-parent --name helfer2 --cwd {b} claude \"Auftrag\"",
                       f"herdr-app do space.new --name helfer3 --folder {b} "
                       f"--argv '[\"claude\"]' --task \"Auftrag\" --focus false"])
    wrong += _frei(w, ["hc send helfer2 \"weiter\"", "hc read --lines 100 helfer2",
                       "hc send helfer3 \"weiter\"", "hc read --lines 100 helfer3"])
    wrong += _gesperrt(w, [f"hc send {FREMDES_TERMINAL} \"weiter\""])
    _fail("AC-10", wrong)


def test_ziel_nicht_bestimmbar_erlaubt(tmp_path):
    """AC-11: Variable als Ziel, `--machine`, herdr haengt, kein Projektordner -> erlaubt;
    die Aufloesung hat ein kurzes Zeitlimit. Gegenprobe: bestimmbares fremdes Ziel."""
    wrong = []
    w = _welt(tmp_path, "normal")
    wrong += _frei(w, [
        "herdr pane read \"$ZIEL\" --lines 50",
        "herdr pane send-text $P \"hallo\"",
        f"herdr --machine vps pane read {FREMDER_PANE}",
        "herdr pane read wX1:p1",
    ])
    wrong += _gesperrt(w, [f"herdr pane read {FREMDER_PANE}"])
    w = _welt(tmp_path, "haengt", hang=True)
    start = time.monotonic()
    try:
        proc = _gate(w, f"herdr pane read {FREMDER_PANE}", timeout=12)
        dauer = time.monotonic() - start
        if proc.returncode != 0:
            wrong.append(f"  [haengt] rc={proc.returncode}, stderr={proc.stderr[:200]!r}")
        if dauer > 8:
            wrong.append(f"  [haengt] Gate brauchte {dauer:.1f}s (Zeitlimit zu lang)")
    except subprocess.TimeoutExpired:
        wrong.append("  [haengt] Gate wartet auf herdr ohne Zeitlimit (>12s)")
    _fail("AC-11", wrong)


def test_schalter_aus_erlaubt_alles(tmp_path):
    """AC-12: `sitzungs_sperre.enabled: false` -> fremde Fenster und ungefilterte Listen
    frei. Gegenprobe: derselbe Aufbau mit `enabled: true` sperrt."""
    cmds_herdr = [f"herdr pane read {FREMDER_PANE}", f"herdr agent prompt {FREMDER_PANE} \"x\"",
                  "herdr agent list"]
    cmds_hc = [f"hc read {FREMDES_TERMINAL}", "hc ls"]
    wrong = []
    w = _welt(tmp_path, "aus", config="sitzungs_sperre:\n  enabled: false\n")
    wrong += _frei(w, cmds_herdr)
    w = _welt(tmp_path, "aus_hc", config="sitzungs_sperre:\n  enabled: false\n", umgebung="hc")
    wrong += _frei(w, cmds_hc)
    w = _welt(tmp_path, "an", config="sitzungs_sperre:\n  enabled: true\n")
    wrong += [" [an]" + x for x in _gesperrt(w, cmds_herdr)]
    _fail("AC-12", wrong)


def test_befehlstext_nur_als_zeichenkette_loest_nichts_aus(tmp_path):
    """AC-13: `herdr pane read …` nur als Zeichenkette oder im Heredoc-Body -> nichts
    abgelehnt, kein Aufruf von herdr/hc. Gegenprobe: echter Aufruf wird abgelehnt."""
    w = _welt(tmp_path)
    wrong = _frei(w, [
        f"echo \"herdr pane read {FREMDER_PANE}\"",
        f"echo 'hc send {FREMDES_TERMINAL} hallo; herdr agent list'",
        f"grep -rn \"herdr pane read {FREMDER_PANE}\" .",
        f"cat <<'EOF'\nherdr pane read {FREMDER_PANE}\nherdr agent list\nhc ls\nEOF",
    ])
    log = w["log"].read_text(encoding="utf-8")
    if log.strip():
        wrong.append(f"  Zusatzaufrufe ausgeloest: {log.strip()[:300]!r}")
    wrong += _gesperrt(w, [f"herdr pane read {FREMDER_PANE}"])
    _fail("AC-13", wrong)


_KAPUTT_IMPORT = 'raise RuntimeError("Sitzungs-Sperre kaputt beim Import")\n'
_KAPUTT_AUFRUF = '''
def pruefe(*args, **kwargs):
    raise RuntimeError("Sitzungs-Sperre kaputt im Aufruf")


def __getattr__(name):
    raise RuntimeError("Sitzungs-Sperre kaputt: " + name)
'''


def test_ohne_workflow_aktiv_und_fehler_fuehrt_zu_erlaubt(tmp_path):
    """AC-14: ohne aktiven Workflow gilt die Sperre (echtes Gate sperrt); ein Fehler im
    Pruefmodul (Import oder Aufruf) fuehrt zu 'erlaubt'."""
    w = _welt(tmp_path)
    assert "OPENSPEC_ACTIVE_WORKFLOW" not in w["env"]
    assert not (w["A"] / ".claude" / "active_workflow").exists()
    wrong = _gesperrt(w, [f"herdr pane read {FREMDER_PANE}", "herdr agent list"])
    for name, inhalt in (("import", _KAPUTT_IMPORT), ("aufruf", _KAPUTT_AUFRUF)):
        hooks = tmp_path / f"hooks_{name}"
        shutil.copytree(HOOKS_DIR, hooks, ignore=shutil.ignore_patterns("__pycache__"))
        (hooks / "sitzungs_sperre.py").write_text(inhalt, encoding="utf-8")
        for cmd in (f"herdr pane read {FREMDER_PANE}", "herdr agent list"):
            proc = _gate(w, cmd, hooks=hooks)
            if proc.returncode != 0:
                wrong.append(f"  [Modulfehler {name}] {cmd!r}: rc={proc.returncode}, "
                             f"stderr={proc.stderr.strip()[:200]!r}")
    _fail("AC-14", wrong)


_LISTE = re.compile(r"\b(herdr (agent|pane|workspace) list|hc ls|herdr-app ls)\b")
_FILTER = ("|", "grep", "jq", "--arg", "HERDR_WORKSPACE_ID", "<")


@pytest.mark.parametrize("env,erwartet_liste", [
    ({"HC_TERMINAL_ID": "t" * 128}, True),
    ({"HERDR_ENV": "1", "HERDR_PANE_ID": "w" * 128}, True),
    ({}, False),
], ids=["hc", "herdr", "terminal"])
def test_start_hinweis_nennt_gefilterte_listen_und_bleibt_kurz(monkeypatch, env,
                                                                erwartet_liste):
    """AC-15: start_hinweis() nennt nur gefilterte Listen und hat hoechstens 600 Zeichen."""
    for var in ("HERDR_ENV", "HERDR_PANE_ID", "HERDR_WORKSPACE_ID", "HC_TERMINAL_ID",
                "HC_TERMINAL_SOCKET"):
        monkeypatch.delenv(var, raising=False)
    for var, wert in env.items():
        monkeypatch.setenv(var, wert)
    monkeypatch.syspath_prepend(str(HOOKS_DIR))
    sys.modules.pop("herdr_env", None)
    import herdr_env
    text = herdr_env.start_hinweis()
    assert 0 < len(text) <= 600, len(text)
    spans = [s for s in re.findall(r"`([^`]*)`", text) if _LISTE.search(s)]
    ungefiltert = [s for s in spans if not any(f in s for f in _FILTER)]
    assert not ungefiltert, f"ungefilterte Liste im Start-Hinweis: {ungefiltert}\n{text}"
    nackt = _LISTE.sub("", re.sub(r"`[^`]*`", "", text))
    assert nackt == re.sub(r"`[^`]*`", "", text), f"Listenbefehl ausserhalb `…`: {text}"
    if erwartet_liste:
        assert spans, f"keine (gefilterte) Liste genannt:\n{text}"
        # F003: herdr filtert per jq, hc per Tabelle (JSON ist eine Zeile).
        assert all(("jq" in sp) if sp.startswith("herdr agent") else ("--table" in sp)
                   for sp in spans if not sp.startswith("herdr-app")), spans


def test_bedienung_erklaert_sperre_ausnahme_und_schalter():
    """AC-16: docs/bedienung.md hat einen Abschnitt zur Sitzungs-Sperre mit Sperre,
    Ausnahme (PO nennt Ziel) und Schalter `sitzungs_sperre.enabled`."""
    text = (REPO_ROOT / "docs" / "bedienung.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines)
                  if re.match(r"^#+ .*Sitzungs-Sperre", l)), None)
    assert start is not None, "AC-16: kein Abschnitt mit 'Sitzungs-Sperre' in der Ueberschrift"
    ebene = len(lines[start]) - len(lines[start].lstrip("#"))
    ende = next((i for i in range(start + 1, len(lines))
                 if re.match(r"^#{1,%d} " % ebene, lines[i])), len(lines))
    abschnitt = "\n".join(lines[start:ende])
    assert SCHALTER in abschnitt, "AC-16: Schalter sitzungs_sperre.enabled fehlt"
    assert re.search(r"nenn|genannt", abschnitt, re.I), "AC-16: Ausnahme (PO nennt Ziel) fehlt"
    assert re.search(r"Projekt", abschnitt), "AC-16: Sperre (eigenes Projekt) nicht erklaert"
    assert re.search(r"fremd|anderen? Projekt", abschnitt, re.I), \
        "AC-16: was gesperrt wird (fremde Sitzungen) fehlt"


# --------------------------------------------------------------------------- #
# Nacharbeit aus der Gegenpruefung (F001-F012)
# --------------------------------------------------------------------------- #

def test_f001_schalter_wirkt_ohne_weiteren_plugin_block(tmp_path):
    """F001/F002: Eine Projekt-config.yaml nur mit `sitzungs_sperre` gilt als Plugin-Config."""
    w = _welt(tmp_path, "nur", plugin_block=False, config="sitzungs_sperre:\n  enabled: false\n")
    _fail("F001", _frei(w, [f"herdr pane read {FREMDER_PANE}", "herdr agent list"]))


def test_f004_herdr_app_do_echte_zielargumente(tmp_path):
    """F004: pane.close --pane, tab.close --id, space.close --id, terminal.* als JSON-Objekt."""
    w = _welt(tmp_path, umgebung="hc")
    _fail("F004", _gesperrt(w, [
        "herdr-app do pane.close --pane pB1",
        "herdr-app do tab.close --id tbB",
        "herdr-app do space.close --id spB --confirmed true",
        "herdr-app do terminal.kill '{\"terminal\":\"t21\"}'",
        "herdr-app do terminal.send_key '{\"keys\":\"enter\",\"terminal\":\"t21\"}'",
    ]) + _frei(w, [
        "herdr-app do pane.close --pane pA2", "herdr-app do tab.close --id tbA",
        "herdr-app do space.close --id spA", "herdr-app do terminal.kill '{\"terminal\":\"t12\"}'",
        "herdr-app do space.close",
    ]))


def test_f005_wert_optionen_vor_dem_ziel(tmp_path):
    """F005: --source, --format, --timeout, --until, --if nehmen einen Wert, kein Ziel."""
    w = _welt(tmp_path)
    wrong = _gesperrt(w, [
        f"herdr pane read --source recent-unwrapped --lines 50 {FREMDER_PANE}",
        f"herdr pane read --format text {FREMDER_PANE}",
        f"herdr agent prompt --timeout 120000 {FREMDER_PANE} \"x\"",
        f"herdr agent read --until blocked {FREMDER_PANE}",
    ])
    w = _welt(tmp_path, "hc", umgebung="hc")
    wrong += _gesperrt(w, [f"hc send --if idle {FREMDES_TERMINAL} \"x\"",
                           f"hc interrupt --timeout 5 {FREMDES_TERMINAL}"])
    _fail("F005", wrong)


def test_f006_projekt_nur_aus_developer_ordner_oder_git_wurzel(tmp_path):
    """F006/F008: Ordner ohne Projekt -> erlaubt; Unterordner des eigenen Projekts sperrt nie."""
    w = _welt(tmp_path, "lose")
    wrong = _frei(w, ["herdr pane read wN1:p1"])
    w = _welt(tmp_path, "sub", session_in="A_sub")
    wrong += _frei(w, ["herdr pane read wA1:p2", f"herdr pane read {EIGENER_PANE}"])
    wrong += _gesperrt(w, [f"herdr pane read {FREMDER_PANE}"])
    _fail("F006", wrong)


def test_f007_listen_zaehlen_nur_zielfoermige_genannte_filter(tmp_path):
    """F007: aus PO-Nachrichten zaehlen bei Listen nur ID-/Projektnamen als Filterargument."""
    w = _welt(tmp_path)
    _nachricht(w, f"Schau in {FREMDER_PANE}, nimm head und json, 120 Zeilen.")
    _fail("F007", _gesperrt(w, [
        "herdr agent list | jq -c '.result.agents[]' | head -n 120",
        "herdr agent list | jq -c . | grep json",
    ]) + _frei(w, [f"herdr agent list | jq -c '.result.agents[]' | grep {FREMDER_PANE}"]))


def test_f009_vorspann_do_then_else_timeout(tmp_path):
    """F009: fuehrende do/then/else und `timeout N` verdecken den Befehl nicht."""
    w = _welt(tmp_path)
    _fail("F009", _gesperrt(w, [
        f"for i in 1; do herdr pane read {FREMDER_PANE}; done",
        f"if true; then herdr pane read {FREMDER_PANE}; fi",
        f"if false; then true; else herdr pane read {FREMDER_PANE}; fi",
        f"timeout 5 herdr pane read {FREMDER_PANE}",
        f"timeout -s KILL 5 herdr pane read {FREMDER_PANE}",
    ]))


def test_f010_home_in_tests_isoliert():
    """F010: Tests schreiben nie ins echte Home (Vermerke der Sitzungs-Sperre)."""
    import pwd
    echt = Path(pwd.getpwuid(os.getuid()).pw_dir).resolve()
    assert Path.home().resolve() != echt
    assert Path(os.environ["HOME"]).resolve() != echt


def test_f011_hilfe_ist_immer_frei(tmp_path):
    """F011: `--help` bzw. `-h` ist immer erlaubt."""
    w = _welt(tmp_path)
    _fail("F011", _frei(w, [f"herdr pane read {FREMDER_PANE} --help", "herdr agent list --help",
                            "hc ls -h", f"hc send --help {FREMDES_TERMINAL}"]))


def test_f012_genannte_adresse_gibt_namen_frei(tmp_path):
    """F012: Nennt der PO die Adresse (`t21`), ist auch der Name (`beta-term`) frei."""
    w = _welt(tmp_path, umgebung="hc")
    wrong = _gesperrt(w, ["hc send beta-term \"x\""])
    _nachricht(w, f"Bitte {FREMDES_TERMINAL} anschreiben.")
    _fail("F012", wrong + _frei(w, ["hc send beta-term \"x\""]))
