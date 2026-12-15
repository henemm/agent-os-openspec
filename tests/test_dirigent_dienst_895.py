"""#895: Dirigent als Dienst ohne Modell (`dirigent.py run`, `dirigent.py auftrag`).

Spec: docs/specs/fast/dirigent-dienst-895.md (AC-1 bis AC-9).

Vertraege, die diese Tests festlegen (Spec laesst die Formen offen):
- Neues Modul `core/hooks/dirigent_dienst.py`; Datenordner `$OPENSPEC_DIRIGENT_DIR`
  (Standard `~/.openspec/dirigent/`) mit `auftraege.json`, `zustand.json`, `dirigent.log`,
  Sperrdatei `dirigent.lock` (flock).
- `auftrag_add(repo: str, glieder: list[str]) -> dict` (`["#894"]` = Epic, mehrere = Kette,
  Glied `"#N"` oder `"<repo>#N"`; Nummern doppelt ueber Repos -> `ValueError`),
  `auftrag_list() -> list[dict]` (je Eintrag `schluessel`), `auftrag_remove(schluessel) -> bool`.
- `run(jetzt: float | None = None) -> int` (Exit-Code). Austauschbare I/O-Stellen (Modul-
  attribute, zur Laufzeit nachgeschlagen): `issue_status(repo, n) -> {"status", "pr_offen",
  "labels"}` (Kettenglied per gh), `epic_soll(repo, epic) -> list` (Soll eines Epics),
  `ist_sammeln(auftrag, soll, jetzt) -> dict` (Ist ohne Dienst-Zustand), `eigener_rechner()
  -> str`, `repo_ordner(repo) -> str` (lokaler Pfad), `seitenleiste_skript() -> Path | None`;
  Ortsregel ueber `dirigent._tabelle_text()`.
- Protokollzeile: JSON mit `zeit`, `auftrag`, `aktion` (Aktions-Dict mit `art`), `ergebnis`
  (`"ok"` bei Erfolg, sonst ein anderer Text).
- CLI: `dirigent.py auftrag add|list|remove`, `dirigent.py run` (Exit-Code = `run()`).

Module werden erst im Testkoerper importiert: fehlende Funktionen sind Test-FAIL,
kein Collection-Fehler.
"""

import fcntl
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
DIRIGENT_PY = HOOKS_DIR / "dirigent.py"
sys.path.insert(0, str(HOOKS_DIR))

JETZT = 1_000_000.0

FAKE_HERDR = textwrap.dedent('''\
    #!{python}
    """Test-herdr: protokolliert argv, antwortet wie herdr (JSON)."""
    import json, os, sys
    args = sys.argv[1:]
    with open(os.environ["FAKE_HERDR_LOG"], "a") as f:
        f.write(json.dumps(args) + "\\n")
    rest = args[2:] if args[:1] == ["--machine"] else args
    def out(obj):
        print(json.dumps(obj))
    if rest[:2] == ["workspace", "create"]:
        label = rest[rest.index("--label") + 1] if "--label" in rest else ""
        if label and label in os.environ.get("FAKE_FAIL_LABEL", "").split(","):
            sys.exit(3)
        nr = label.lstrip("#") or "x"
        out({{"result": {{"workspace": {{"workspace_id": "ws-new-" + nr}},
                         "root_pane": {{"pane_id": "pnew-" + nr}}}}}})
    elif rest[:2] == ["pane", "get"]:
        pane = rest[2]
        if pane in os.environ.get("FAKE_GONE", "").split(","):
            sys.exit(1)
        out({{"result": {{"pane": {{"pane_id": pane, "workspace_id": "ws-" + pane}}}}}})
    elif rest[:2] == ["pane", "run"]:
        out({{"result": {{}}}})
    elif rest[:2] == ["agent", "list"]:  # #918: Agent in jeder angelegten Pane
        with open(os.environ["FAKE_HERDR_LOG"]) as f:
            made = [json.loads(z) for z in f if z.strip()]
        made = [a[a.index("--label") + 1].lstrip("#") or "x" if "--label" in a else "x"
                for a in made if "create" in a and "workspace" in a]
        out({{"result": {{"agents": [{{"pane_id": "pnew-" + nr, "agent": "claude"}}
                                     for nr in made]}}}})
    elif rest[:2] == ["workspace", "close"]:
        if os.environ.get("FAKE_FAIL_CLOSE"):
            sys.exit(4)
        out({{"result": {{}}}})
    else:
        out({{"result": {{}}}})
''')


# --- Hilfen -----------------------------------------------------------------

def _dienst():
    import dirigent_dienst
    return dirigent_dienst


def _ordner(tmp_path, monkeypatch) -> Path:
    d = tmp_path / "dirigent-daten"
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(d))
    return d


def _herdr(tmp_path, monkeypatch) -> Path:
    """Test-herdr in HERDR_BIN_PATH, keine eigene Pane; Rueckgabe: argv-Log."""
    skript = tmp_path / "herdr"
    skript.write_text(FAKE_HERDR.format(python=sys.executable))
    skript.chmod(0o755)
    log = tmp_path / "herdr.log"
    log.write_text("")
    monkeypatch.setenv("HERDR_BIN_PATH", str(skript))
    monkeypatch.setenv("FAKE_HERDR_LOG", str(log))
    for var in ("HERDR_PANE_ID", "HERDR_WORKSPACE_ID", "FAKE_FAIL_LABEL", "FAKE_GONE",
                "FAKE_FAIL_CLOSE"):
        monkeypatch.delenv(var, raising=False)
    import herdr_bridge
    monkeypatch.setattr(herdr_bridge, "SS_VERIFY_DELAY_S", 0)
    return log


def _aufrufe(log: Path) -> list:
    return [json.loads(z) for z in log.read_text().splitlines() if z.strip()]


def _creates(log: Path) -> list:
    return [a for a in _aufrufe(log) if "create" in a and "workspace" in a]


def _ist_leer(sitzungen=None):
    return lambda auftrag, soll, jetzt: {"sitzungen": list(sitzungen or []), "claims": [],
                                         "erreichbar": {}}


def _status(tabelle: dict):
    """issue_status-Faelschung: {n: "open"|"closed"}."""
    def abfrage(repo, n):
        return {"status": tabelle[int(n)], "pr_offen": False, "labels": []}
    return abfrage


def _umgebung(tmp_path, monkeypatch, status=None, sitzungen=None, rechner="iMac"):
    """Standard: der Dienst laeuft auf dem iMac (erste Wahl der Ortswahl), Start lokal."""
    # Datenordner, Test-herdr und alle I/O-Stellen des Dienstes gefaelscht.
    import dirigent
    dd = _dienst()
    ordner = _ordner(tmp_path, monkeypatch)
    log = _herdr(tmp_path, monkeypatch)
    monkeypatch.setattr(dirigent, "_tabelle_text", lambda: None)
    monkeypatch.setattr(dd, "issue_status", _status(status or {}))
    monkeypatch.setattr(dd, "ist_sammeln", _ist_leer(sitzungen))
    monkeypatch.setattr(dd, "eigener_rechner", lambda: rechner)
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: f"/home/hem/{repo}")
    monkeypatch.setattr(dd, "seitenleiste_skript", lambda: None)
    # #915: Abnahme-Abfragen nie gegen echtes gh (Abfragefehler = nichts passiert)
    import dirigent_abnahme as da

    def kein_gh(*a, **k):
        raise RuntimeError("kein gh im Test")
    for name in ("verknuepfte_prs", "hat_release_workflow", "letztes_release", "kommentare",
                 "issue_oeffnen"):
        monkeypatch.setattr(da, name, kein_gh)
    return dd, ordner, log


def _protokoll(ordner: Path) -> list:
    pfad = ordner / "dirigent.log"
    if not pfad.exists():
        return []
    return [json.loads(z) for z in pfad.read_text().splitlines() if z.strip()]


def _cli(args, ordner, extra_env=None):
    env = dict(os.environ, OPENSPEC_DIRIGENT_DIR=str(ordner))
    env.update(extra_env or {})
    return subprocess.run([sys.executable, str(DIRIGENT_PY)] + args, capture_output=True,
                          text=True, env=env, timeout=60, cwd=str(REPO_ROOT))


# --- AC-1: Auftragsliste ------------------------------------------------------

def test_ac1_auftrag_add_list_remove_api(tmp_path, monkeypatch):
    dd = _dienst()
    ordner = _ordner(tmp_path, monkeypatch)
    dd.auftrag_add("agent-os-openspec", ["#894"])
    dd.auftrag_add("henemm-infra", ["#888", "#891"])
    dd.auftrag_add("agent-os-openspec", ["#894"])  # doppelt -> kein zweiter Eintrag
    liste = dd.auftrag_list()
    assert len(liste) == 2
    assert (ordner / "auftraege.json").exists()
    text = json.dumps(liste)
    assert "894" in text and "888" in text and "891" in text
    epic = next(a for a in liste if "894" in json.dumps(a))
    assert dd.auftrag_remove(epic["schluessel"]) is True
    rest = dd.auftrag_list()
    assert len(rest) == 1 and "888" in json.dumps(rest)
    assert dd.auftrag_remove("gibt-es-nicht") is False


def test_ac1_kette_mit_doppelter_nummer_abgelehnt(tmp_path, monkeypatch):
    import pytest
    dd = _dienst()
    _ordner(tmp_path, monkeypatch)
    with pytest.raises(ValueError):
        dd.auftrag_add("henemm-infra", ["#888", "agent-os-openspec#888"])
    assert dd.auftrag_list() == []


def test_ac1_cli_auftrag(tmp_path):
    ordner = tmp_path / "daten"
    r1 = _cli(["auftrag", "add", "agent-os-openspec", "#894"], ordner)
    r2 = _cli(["auftrag", "add", "henemm-infra", "#888", "#891"], ordner)
    r3 = _cli(["auftrag", "add", "henemm-infra", "#888", "#891"], ordner)
    assert r1.returncode == 0 and r2.returncode == 0 and r3.returncode == 0
    liste = _cli(["auftrag", "list"], ordner)
    assert liste.returncode == 0
    zeilen = [json.loads(z) for z in liste.stdout.splitlines() if z.strip()]
    assert len(zeilen) == 2, liste.stdout
    kette = next(z for z in zeilen if "891" in json.dumps(z))
    weg = _cli(["auftrag", "remove", kette["schluessel"]], ordner)
    assert weg.returncode == 0
    rest = [json.loads(z) for z in _cli(["auftrag", "list"], ordner).stdout.splitlines()
            if z.strip()]
    assert len(rest) == 1 and "894" in json.dumps(rest)


# --- AC-2: Kette ------------------------------------------------------------

def test_ac2_kette_startet_der_reihe_nach_ueber_repos(tmp_path, monkeypatch):
    status = {888: "open", 891: "open"}
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status=status)
    dd.auftrag_add("henemm-infra", ["#888", "agent-os-openspec#891"])
    assert dd.run(jetzt=JETZT) == 0
    labels = [a[a.index("--label") + 1] for a in _creates(log)]
    assert labels == ["#888"]
    assert "/home/hem/henemm-infra" in _creates(log)[0]

    status[888] = "closed"
    # #915: Nachfolger erst nach der Abnahme; hier gilt #888 als abgenommen
    (ordner / "abnahmen.json").write_text(json.dumps(
        {"henemm-infra#888": {"status": "erreicht", "versuche": 0, "seit": JETZT}}))
    log.write_text("")
    assert dd.run(jetzt=JETZT + 3600) == 0
    creates = _creates(log)
    assert [a[a.index("--label") + 1] for a in creates] == ["#891"]
    assert "/home/hem/agent-os-openspec" in creates[0]  # Ordner des Glied-Repos


def test_ac2_epic_auftrag_nutzt_epic_soll(tmp_path, monkeypatch):
    dd, ordner, log = _umgebung(tmp_path, monkeypatch)
    gesehen = {}

    def epic_soll(repo, epic):
        gesehen["arg"] = (repo, epic)
        return [{"n": 900, "status": "open", "labels": [], "pr_offen": False,
                 "vorgaenger": []}]
    monkeypatch.setattr(dd, "epic_soll", epic_soll)
    dd.auftrag_add("agent-os-openspec", ["#894"])
    assert dd.run(jetzt=JETZT) == 0
    assert gesehen["arg"] == ("agent-os-openspec", 894)
    assert [a[a.index("--label") + 1] for a in _creates(log)] == ["#900"]


# --- AC-3: Start ueber den Fernstart-Weg --------------------------------------

def test_ac3_start_lokal_ohne_machine_und_ohne_pfaduebersetzung(tmp_path, monkeypatch):
    # Dienst auf dem iMac, Repo-Ordner ein Server-Pfad: lokal bleibt er unuebersetzt.
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    assert "HERDR_PANE_ID" not in os.environ
    dd.auftrag_add("henemm-infra", ["#888", "#889"])  # Kette (ein Glied allein = Epic)
    assert dd.run(jetzt=JETZT) == 0
    creates = _creates(log)
    assert len(creates) == 1
    create = creates[0]
    assert "--machine" not in create
    assert create[create.index("--cwd") + 1] == "/home/hem/henemm-infra"
    assert create[create.index("--label") + 1] == "#888"
    assert "--env" not in create  # handoff=False: kein Uebergabe-Vermerk
    runs = [a for a in _aufrufe(log) if "run" in a and "pane" in a]
    assert runs and "/00-intake #888" in runs[0][-1]


def test_ac3_start_auf_mac_mit_machine(tmp_path, monkeypatch):
    # Der Dienst laeuft auf dem Server; die Ortswahl nimmt zuerst den iMac (Fernstart).
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                rechner="Server")
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    creates = _creates(log)
    assert len(creates) == 1
    create = creates[0]
    assert create[:2] == ["--machine", "iMac"]
    assert create[create.index("--cwd") + 1] == "/Users/hem/Developer/henemm-infra"
    runs = [a for a in _aufrufe(log) if "run" in a and "pane" in a]
    assert runs and runs[0][:2] == ["--machine", "iMac"]


def test_ac3_ohne_herdr_binary_fehler_statt_absturz(tmp_path, monkeypatch):
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    monkeypatch.delenv("HERDR_BIN_PATH")
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 1
    zeilen = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "starten"]
    assert zeilen and zeilen[0]["ergebnis"] != "ok"


# --- AC-4: Schliessen -------------------------------------------------------

def _sitzung(n, rechner, pane):
    return {"issue": n, "rechner": rechner, "phase": "phase6_implement", "zustand": "arbeitet",
            "seit": JETZT, "pane": pane}


def test_ac4_schliessen_lokal_und_auf_mac(tmp_path, monkeypatch):
    sitzungen = [_sitzung(888, "iMac", "pA"), _sitzung(889, "Server", "pB")]  # iMac = eigen
    dd, ordner, log = _umgebung(tmp_path, monkeypatch,
                                status={888: "closed", 889: "closed", 890: "closed"},
                                sitzungen=sitzungen)
    dd.auftrag_add("henemm-infra", ["#888", "#889", "#890"])
    assert dd.run(jetzt=JETZT) == 0
    aufrufe = _aufrufe(log)
    assert ["workspace", "close", "ws-pA"] in aufrufe
    assert ["--machine", "Server", "workspace", "close", "ws-pB"] in aufrufe
    zeilen = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "schliessen"]
    assert len(zeilen) == 2 and all(z["ergebnis"] == "ok" for z in zeilen)


def test_ac4_pane_schon_weg_ist_erfolg(tmp_path, monkeypatch):
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status={888: "closed", 889: "closed"},
                                sitzungen=[_sitzung(888, "iMac", "pGone")])
    monkeypatch.setenv("FAKE_GONE", "pGone")
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    zeilen = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "schliessen"]
    assert len(zeilen) == 1 and zeilen[0]["ergebnis"] == "ok"


# --- AC-5: Zustand und Sperre -----------------------------------------------

def test_ac5_zweiter_lauf_startet_nicht_doppelt(tmp_path, monkeypatch):
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert len(_creates(log)) == 1
    assert "888" in (ordner / "zustand.json").read_text()
    assert dd.run(jetzt=JETZT + 60) == 0  # Sitzung noch nicht sichtbar, Zustand haelt
    assert len(_creates(log)) == 1


def test_ac5_gleichzeitiger_lauf_meldet_laeuft_schon(tmp_path):
    ordner = tmp_path / "daten"
    ordner.mkdir()
    _cli(["auftrag", "add", "henemm-infra", "#888", "#889"], ordner)
    with open(ordner / "dirigent.lock", "a") as sperre:
        fcntl.flock(sperre, fcntl.LOCK_EX | fcntl.LOCK_NB)
        r = _cli(["run"], ordner, {"HERDR_BIN_PATH": ""})
    assert r.returncode == 0
    assert "läuft schon" in r.stdout


def test_ac5_cli_run_ohne_auftrag(tmp_path):
    r = _cli(["run"], tmp_path / "leer", {"HERDR_BIN_PATH": ""})
    assert r.returncode == 0
    assert "kein Auftrag" in r.stdout


# --- AC-6: Plaetze ueber Auftraege ------------------------------------------

def test_ac6_start_in_a_belegt_platz_fuer_b(tmp_path, monkeypatch):
    # Nur ein Platz frei (Server); iMac und MacBook Pro voll.
    voll = ([_sitzung(700 + i, "iMac", f"pi{i}") for i in range(5)]
            + [_sitzung(710 + i, "MacBook Pro", f"pm{i}") for i in range(4)]
            + [_sitzung(720, "Server", "ps0")])
    dd, ordner, log = _umgebung(tmp_path, monkeypatch,
                                status={1: "open", 2: "open", 3: "open", 4: "open"},
                                sitzungen=voll)
    dd.auftrag_add("repo-a", ["#1", "#2"])
    dd.auftrag_add("repo-b", ["#3", "#4"])
    assert dd.run(jetzt=JETZT) == 0
    labels = [a[a.index("--label") + 1] for a in _creates(log)]
    assert len(labels) == 1 and labels[0] in ("#1", "#3")


# --- AC-7: Exit-Codes -------------------------------------------------------

def test_ac7_gescheiterter_start_andere_laufen_weiter_exit_1(tmp_path, monkeypatch):
    dd, ordner, log = _umgebung(tmp_path, monkeypatch,
                                status={7: "open", 70: "open", 8: "open", 80: "open"})
    monkeypatch.setenv("FAKE_FAIL_LABEL", "#7")
    dd.auftrag_add("repo-a", ["#7", "#70"])
    dd.auftrag_add("repo-b", ["#8", "#80"])
    assert dd.run(jetzt=JETZT) == 1
    labels = [a[a.index("--label") + 1] for a in _creates(log)]
    assert "#8" in labels  # Auftrag B lief trotz Fehler in A
    starts = {z["aktion"]["issue"]: z["ergebnis"] for z in _protokoll(ordner)
              if z["aktion"].get("art") == "starten"}
    assert starts[7] != "ok" and starts[8] == "ok"


def test_ac7_gescheitertes_schliessen_exit_1(tmp_path, monkeypatch):
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status={888: "closed", 889: "closed"},
                                sitzungen=[_sitzung(888, "iMac", "pA")])
    monkeypatch.setenv("FAKE_FAIL_CLOSE", "1")
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 1
    zeilen = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "schliessen"]
    assert zeilen and zeilen[0]["ergebnis"] != "ok"


def test_ac7_nur_melden_und_ohne_aktionen_exit_0(tmp_path, monkeypatch):
    wartet = dict(_sitzung(888, "Server", "pA"), zustand="wartet_auf_dich")
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                sitzungen=[wartet])
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    arten = [z["aktion"].get("art") for z in _protokoll(ordner)]
    assert "melden_wartet" in arten
    assert _creates(log) == []
    # ohne Aktionen: alles geschlossen, keine Sitzungen
    monkeypatch.setattr(dd, "ist_sammeln", _ist_leer())
    monkeypatch.setattr(dd, "issue_status", _status({888: "closed", 889: "closed"}))
    assert dd.run(jetzt=JETZT + 60) == 0


# --- AC-8: Protokoll und Seitenleiste ----------------------------------------

def test_ac8_protokoll_json_zeilen_auf_1000_begrenzt(tmp_path, monkeypatch):
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    ordner.mkdir(parents=True, exist_ok=True)
    alt = json.dumps({"zeit": 1, "auftrag": "alt", "aktion": {"art": "alt"}, "ergebnis": "ok"})
    (ordner / "dirigent.log").write_text((alt + "\n") * 1100)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    zeilen = (ordner / "dirigent.log").read_text().splitlines()
    assert len(zeilen) == 1000
    neu = [json.loads(z) for z in zeilen if json.loads(z)["auftrag"] != "alt"]
    assert neu and all({"zeit", "auftrag", "aktion", "ergebnis"} <= set(z) for z in neu)
    starts = [z for z in neu if z["aktion"]["art"] == "starten"]
    assert len(starts) == 1 and starts[0]["aktion"]["issue"] == 888
    assert starts[0]["ergebnis"] == "ok"
    # fehlendes Seitenleisten-Skript (Standard in _umgebung) steht nur im Protokoll
    assert any(z["aktion"]["art"] == "seitenleiste" for z in neu)


def _leisten_skript(tmp_path, exit_code=0) -> "tuple[Path, Path]":
    aufrufe = tmp_path / "leiste.log"
    skript = tmp_path / "unteraufgaben-seitenleiste.sh"
    skript.write_text(f'#!/bin/sh\necho "$@" >> "{aufrufe}"\nexit {exit_code}\n')
    skript.chmod(0o755)
    return skript, aufrufe


def test_ac8_seitenleiste_einmal_nach_start(tmp_path, monkeypatch):
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    skript, aufrufe = _leisten_skript(tmp_path)
    monkeypatch.setattr(dd, "seitenleiste_skript", lambda: skript)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert aufrufe.exists() and len(aufrufe.read_text().splitlines()) == 1
    # Lauf ohne Start/Schliessen: keine Aktualisierung
    assert dd.run(jetzt=JETZT + 60) == 0
    assert len(aufrufe.read_text().splitlines()) == 1


def test_ac8_seitenleiste_fehlt_oder_scheitert_bricht_nicht_ab(tmp_path, monkeypatch):
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    skript, aufrufe = _leisten_skript(tmp_path, exit_code=2)
    monkeypatch.setattr(dd, "seitenleiste_skript", lambda: skript)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert aufrufe.exists()
    # fehlendes Skript (None, Standard in _umgebung) bei weiterem Start
    monkeypatch.setattr(dd, "seitenleiste_skript", lambda: None)
    dd.auftrag_add("repo-b", ["#5", "#6"])
    monkeypatch.setattr(dd, "issue_status", _status({888: "open", 889: "open",
                                                     5: "open", 6: "open"}))
    assert dd.run(jetzt=JETZT + 60) == 0
    assert any("#5" in a for a in _creates(log))


# --- AC-9: Doku -------------------------------------------------------------

def test_ac9_befehlstext_beschreibt_run_und_auftrag():
    text = (REPO_ROOT / "core" / "commands" / "dirigent.md").read_text()
    assert "dirigent.py run" in text
    assert "dirigent.py auftrag" in text
    assert "#896" in text


def test_ac9_skill_ist_generat_des_befehlstexts():
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import sync_skills
    ziel = REPO_ROOT / "skills" / "dirigent" / "SKILL.md"
    soll = sync_skills.expected_skills()[ziel]
    assert ziel.read_text() == soll
    assert "dirigent.py run" in ziel.read_text()
