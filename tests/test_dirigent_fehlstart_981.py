"""#981: Nicht angenommener Start gilt als gescheitert.

Spec: docs/specs/fast/fix-981-dirigent-start-angenommen.md (AC-1 bis AC-5).

AC-1 prueft den Startbefehl (`herdr_bridge._ssr_command`) mit einer Plugin-Registry in einem
Test-HOME. AC-2 bis AC-5 laufen ueber den echten Dienstlauf `dirigent_dienst.run()` mit der
Test-Welt aus #966 (Test-gh, Test-herdr je Rechner). Das Test-herdr ist hier erweitert um
`pane read` (Bildschirm aus `FAKE_BILDSCHIRM`) und `workspace list` (Labels der angelegten
Bereiche, wie herdr sie liefert: daran erkennt der Dienst die Nummer einer frisch gestarteten
Sitzung ohne Token).

Vertraege, die diese Tests festlegen:
- Protokollzeile eines Fehlstarts: Aktion `{"art": "fehlstart", "issue": <n>, ...}`, Ergebnis
  beginnt mit `fehler`.
- Stoerung `start_gescheitert` in `stoerungen.json`; die Fragesitzung bekommt den
  Bildschirmauszug (letzte Zeilen, hoechstens 600 Zeichen) im Beleg.
- Aufheben: `dirigent.py fehlstart frei <repo>#<n>` (Exit 0).

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import json
import shlex
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_registrierung_966 import CLAIM_ID, JETZT, MIN, REPO, Welt  # noqa: E402

NR = 4711
PANE = f"pnew-{NR}"
TAG = 24 * 3600
MELDUNG = "Unknown command: /00-intake"
BILDSCHIRM = "\n".join([f"zeile {i:03d} beispielausgabe" for i in range(1, 101)] + [MELDUNG])

HERDR_BILDSCHIRM = r'''
if rest[:2] == ["pane", "read"]:
    sys.stdout.write(os.environ.get("FAKE_BILDSCHIRM", ""))
    sys.exit(0)
if rest[:2] == ["workspace", "list"]:
    with open(os.environ["FAKE_HERDR_LOG"]) as f:
        _alle = [json.loads(z) for z in f if z.strip()]
    _ws = [{"workspace_id": "ws-new-" + (a[a.index("--label") + 1].lstrip("#") or "x"),
            "label": a[a.index("--label") + 1]}
           for a in _alle if "create" in a and "workspace" in a and "--label" in a]
    print(json.dumps({"result": {"workspaces": _ws}}))
    sys.exit(0)
'''


# --- Hilfen ------------------------------------------------------------------------------

def _welt(tmp_path, monkeypatch) -> Welt:
    tmp_path.mkdir(parents=True, exist_ok=True)
    w = Welt(tmp_path, monkeypatch)
    herdr = tmp_path / "bin" / "herdr"
    herdr.write_text(herdr.read_text().replace("def out(obj):",
                                               HERDR_BILDSCHIRM + "def out(obj):", 1))
    monkeypatch.setenv("FAKE_BILDSCHIRM", BILDSCHIRM)
    w.issue(NR)
    w.kette(NR)
    return w


def _rechner(w: Welt) -> str:
    """Rechner des letzten Starts von #NR."""
    a = w.starts(f"#{NR}")[-1]
    return a[1] if a[:1] == ["--machine"] else "Server"


def _sitzung(w: Welt, status="idle", tokens=None):
    """Die gestartete Sitzung im Repo-Ordner, wie herdr sie zeigt (ohne Token: frisch)."""
    w.agents(_rechner(w), [{"agent_status": status, "pane_id": PANE,
                            "workspace_id": f"ws-new-{NR}", "cwd": f"~/{REPO}",
                            "tokens": dict(tokens or {})}])


def _offen(w: Welt) -> bool:
    return any(a.get("pane_id") == PANE for a in w.agents_von(_rechner(w)))


def _fehlstarts(w: Welt) -> list:
    return [z for z in w.protokoll() if (z.get("aktion") or {}).get("art") == "fehlstart"]


def _stoerungen(w: Welt) -> dict:
    pfad = w.ordner / "stoerungen.json"
    return json.loads(pfad.read_text()) if pfad.exists() else {}


def _gestartet(w: Welt, t) -> None:
    w.lauf(t)
    assert len(w.starts(f"#{NR}")) == 1, "Vorbedingung: der Dienst hat #NR gestartet"


# --- AC-1: Startbefehl schaltet das Plugin fuer die Sitzung ein ---------------------------

def test_startbefehl_schaltet_plugin_ein(tmp_path, monkeypatch):
    import herdr_bridge
    monkeypatch.setenv("HOME", str(tmp_path))
    registry = tmp_path / ".claude" / "plugins" / "installed_plugins.json"
    registry.parent.mkdir(parents=True)
    registry.write_text(json.dumps({"plugins": {
        "agent-os-openspec@beispiel-markt": [{"installPath": "/nirgends/beispiel"}]}}))
    auftrag = f"/00-intake #{NR}"
    teile = shlex.split(herdr_bridge._ssr_command(auftrag, None, True))
    assert teile[:3] == ["taskpolicy", "-b", "claude"], teile
    assert "--settings" in teile, teile
    einstellung = json.loads(teile[teile.index("--settings") + 1])
    assert einstellung == {"enabledPlugins": {"agent-os-openspec@beispiel-markt": True}}
    assert teile[-1] == auftrag, "Auftrag unveraendert als letztes Argument"
    # ohne eindeutigen Schluessel bleibt der Befehl wie bisher
    registry.write_text(json.dumps({"plugins": {}}))
    assert shlex.split(herdr_bridge._ssr_command(auftrag, None, True)) == \
        ["taskpolicy", "-b", "claude", auftrag]


# --- AC-2: erster Fehlstart -> fehler, schliessen, neu starten ----------------------------

def test_erster_fehlstart_schliesst_und_gibt_frei(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _gestartet(w, JETZT)
    _sitzung(w, status="idle")
    w.lauf(JETZT + 6 * MIN)
    zeilen = _fehlstarts(w)
    assert len(zeilen) == 1 and zeilen[0]["ergebnis"].startswith("fehler"), zeilen
    assert zeilen[0]["aktion"].get("issue") == NR
    assert not _offen(w), "der Bereich der nicht angenommenen Sitzung ist geschlossen"
    assert len(w.starts(f"#{NR}")) == 2, "das Issue darf neu starten"
    assert not any("start_gescheitert" in k for k in _stoerungen(w)), \
        "der erste Fehlstart ist noch keine Stoerung"


# --- AC-3: zweiter Fehlstart -> Stoerung, kein dritter Start bis zur Freigabe -------------

def test_zweiter_fehlstart_meldet_stoerung(tmp_path, monkeypatch):
    import dirigent
    w = _welt(tmp_path, monkeypatch)
    _gestartet(w, JETZT)
    _sitzung(w, status="idle")
    w.lauf(JETZT + 6 * MIN)
    assert len(w.starts(f"#{NR}")) == 2, "Vorbedingung: zweiter Start"
    _sitzung(w, status="idle")
    w.lauf(JETZT + 12 * MIN)
    assert len(_fehlstarts(w)) == 2
    assert not _offen(w)
    assert any("start_gescheitert" in k for k in _stoerungen(w)), _stoerungen(w)
    aufrufe = [json.loads(z) for z in w.herdr_log.read_text().splitlines() if z.strip()]
    fragen = [" ".join(a) for a in aufrufe if "pane" in a and "run" in a]
    beleg = [f for f in fragen if "start_gescheitert" in f]
    assert beleg, "eine Fragesitzung mit der Stoerung im Beleg"
    assert MELDUNG in beleg[0], "Bildschirmauszug im Beleg"
    assert "zeile 001" not in beleg[0], "nur die letzten Zeilen (hoechstens 600 Zeichen)"
    for t in (JETZT + 13 * MIN, JETZT + 2 * TAG, JETZT + 3 * TAG):
        w.lauf(t)
    assert len(w.starts(f"#{NR}")) == 2, "auch nach Tagen kein dritter Start"
    assert dirigent.main(["dirigent.py", "fehlstart", "frei", f"{REPO}#{NR}"]) == 0
    w.lauf(JETZT + 3 * TAG + MIN)
    assert len(w.starts(f"#{NR}")) == 3, "nach dem Aufheben startet der Dienst wieder"


# --- AC-4: Sitzung, die schon ein Token trug, bleibt --------------------------------------

def test_sitzung_nach_getaner_arbeit_bleibt(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _gestartet(w, JETZT)
    _sitzung(w, status="working", tokens={"issue": str(NR), "phase": "phase6_implement"})
    w.lauf(JETZT + MIN)
    _sitzung(w, status="idle", tokens={})
    w.lauf(JETZT + 6 * MIN)
    w.lauf(JETZT + 30 * MIN)
    assert _offen(w), "die Sitzung wird nicht geschlossen"
    assert _fehlstarts(w) == []
    assert not any("start_gescheitert" in k for k in _stoerungen(w))


# --- AC-5: Frist, Arbeit, Warten und Registrierung schuetzen ------------------------------

def test_frist_arbeit_und_registrierung_schuetzen(tmp_path, monkeypatch):
    faelle = [("frist", "idle", 2 * MIN, False), ("arbeitet", "working", 6 * MIN, False),
              ("wartet", "blocked", 6 * MIN, False), ("registriert", "idle", 6 * MIN, True)]
    for name, status, nach, registriert in faelle:
        w = _welt(tmp_path / name, monkeypatch)
        _gestartet(w, JETZT)
        _sitzung(w, status=status)
        if registriert:
            w.claim(NR, CLAIM_ID, erstellt=JETZT + MIN)
        w.lauf(JETZT + nach)
        assert _offen(w), f"{name}: Sitzung bleibt offen"
        assert _fehlstarts(w) == [], f"{name}: kein Fehlstart"
        assert len(w.starts(f"#{NR}")) == 1, f"{name}: kein neuer Start"


# --- Befunde der Gegenpruefung (F001 bis F005) --------------------------------------------

def _zweimal(w: Welt) -> None:
    """Zwei Fehlstarts von #NR: Sperre und Stoerung."""
    _gestartet(w, JETZT)
    _sitzung(w, status="idle")
    w.lauf(JETZT + 6 * MIN)
    _sitzung(w, status="idle")
    w.lauf(JETZT + 12 * MIN)
    assert any("start_gescheitert" in k for k in _stoerungen(w)), "Vorbedingung: Sperre"


def _beleg(w: Welt) -> str:
    aufrufe = [json.loads(z) for z in w.herdr_log.read_text().splitlines() if z.strip()]
    return " ".join(" ".join(a) for a in aufrufe
                    if "pane" in a and "run" in a and "start_gescheitert" in " ".join(a))


def test_f001_gesperrtes_issue_haelt_andere_nicht_auf(tmp_path, monkeypatch):
    # Epic mit #NR und #NR+1; #NR ist nach zwei Fehlstarts gesperrt, der iMac ist voll:
    # der eine freie Platz (Server) geht an #NR+1.
    w = _welt(tmp_path, monkeypatch)
    _zweimal(w)
    w.dd.auftrag_remove(w.dd.auftrag_list()[0]["schluessel"])
    w.issue(4700)
    w.issue(NR + 1)
    teile = [{"n": n, "status": "open", "labels": [], "vorgaenger": [], "pr_offen": False}
             for n in (NR, NR + 1)]
    monkeypatch.setattr(w.dd, "epic_soll", lambda repo, epic: [dict(t) for t in teile])
    w.dd.auftrag_add(REPO, ["#4700"])
    w.agents("iMac", [{"agent_status": "working", "pane_id": f"pi{i}", "workspace_id": f"wi{i}",
                       "cwd": f"~/{REPO}", "tokens": {"issue": str(100 + i),
                                                      "phase": "phase6_implement"}}
                      for i in range(20)])
    w.agents("Server", [])
    for t in (JETZT + 2 * TAG, JETZT + 2 * TAG + MIN):
        w.lauf(t)
    assert len(w.starts(f"#{NR + 1}")) == 1, "das bereite Issue bekommt den Platz"
    assert len(w.starts(f"#{NR}")) == 2


def test_f002_sitzung_mit_token_hebt_sperre_auf(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _zweimal(w)
    w.agents(_rechner(w), [{"agent_status": "working", "pane_id": "manuell-1",
                            "workspace_id": "ws-manuell", "cwd": f"~/{REPO}",
                            "tokens": {"issue": str(NR), "phase": "phase6_implement"}}])
    w.lauf(JETZT + 20 * MIN)
    w.lauf(JETZT + 25 * MIN)
    # (der Eintrag in stoerungen.json bleibt, solange die Fragesitzung offen ist, #917)
    w.agents(_rechner(w), [])
    w.lauf(JETZT + 3 * TAG)
    assert len(w.starts(f"#{NR}")) == 3, "nach der angenommenen Sitzung wieder startbar"


def test_f003_fremde_sitzung_in_gleicher_pane_bleibt(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _gestartet(w, JETZT)
    # dieselbe Pane-ID, aber Bereich einer anderen Aufgabe (#5000)
    with w.herdr_log.open("a") as f:
        f.write(json.dumps(["workspace", "create", "--label", "#5000"]) + "\n")
    w.agents(_rechner(w), [{"agent_status": "idle", "pane_id": PANE, "workspace_id": "ws-new-5000",
                            "cwd": f"~/{REPO}", "tokens": {}}])
    w.lauf(JETZT + 6 * MIN)
    assert _offen(w), "eine fremde Sitzung wird nie geschlossen"
    assert _fehlstarts(w) == []


def test_f003_alter_vermerk_verfaellt(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _gestartet(w, JETZT)
    _sitzung(w, status="working")
    w.lauf(JETZT + 2 * MIN)
    _sitzung(w, status="idle")
    w.lauf(JETZT + 2 * TAG)
    assert _offen(w), "ein Vermerk ohne Sperre gilt nicht ewig"
    assert _fehlstarts(w) == []


def test_f004_stoerung_nennt_rechner_des_dienstes(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _zweimal(w)
    beleg = _beleg(w)
    assert f"fehlstart frei {REPO}#{NR}" in beleg
    assert "Rechner des Dienstes (Server)" in beleg, beleg[-400:]


def test_f005_registrierung_unlesbar_schliesst_nicht(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _gestartet(w, JETZT)
    _sitzung(w, status="idle")
    w.claim(NR, CLAIM_ID, erstellt=JETZT + MIN)
    w.fehler("comments")
    w.lauf(JETZT + 6 * MIN)
    assert _offen(w), "unbekannte Antwort: Vermerk bleibt, naechster Lauf"
    assert _fehlstarts(w) == []


# --- Nachbesserung: voller Befehlsname mit Plugin-Schluessel -----------------------------

def _start_auftrag(tmp_path, monkeypatch, key) -> str:
    """Auftrag, den `_starten` an herdr uebergibt; Plugin-Schluessel fest vorgegeben."""
    import herdr_bridge
    w = Welt(tmp_path, monkeypatch)
    gesehen = []
    monkeypatch.setattr(herdr_bridge, "_plugin_key", lambda: key)
    monkeypatch.setattr(herdr_bridge, "start_session_remote",
                        lambda prompt, *a, **k: (gesehen.append(prompt), (False, "test"))[1])
    ok, _ = w.dd._starten({"issue": NR, "rechner": "Server"}, {NR: REPO},
                          {"gestartet": {}}, JETZT)
    assert not ok and len(gesehen) == 1, gesehen
    return gesehen[0]


def test_start_mit_schluessel_nutzt_vollen_namen(tmp_path, monkeypatch):
    auftrag = _start_auftrag(tmp_path, monkeypatch, "agent-os-openspec@beispiel-markt")
    assert auftrag == f"/agent-os-openspec:00-intake #{NR}", auftrag


def test_start_ohne_schluessel_nutzt_kurzform(tmp_path, monkeypatch):
    assert _start_auftrag(tmp_path, monkeypatch, None) == f"/00-intake #{NR}"


def test_started_issue_erkennt_beide_formen():
    import herdr_bridge
    assert herdr_bridge.started_issue(f"/00-intake #{NR}", "") == NR
    assert herdr_bridge.started_issue(f"/agent-os-openspec:00-intake #{NR}", "") == NR
    assert herdr_bridge.started_issue("/agent-os-openspec:01-feature #5", "") is None


# --- Nachbesserung Runde 3: Nutzungslimit (F009) und Freigabe ohne Startsperre (F010) -----

LIMIT = "You've hit your 5-hour limit · resets 3:40pm (Europe/Berlin)"  # JETZT + 53 min


def _limit_json(w: Welt) -> list:
    pfad = w.ordner / "limit.json"
    return json.loads(pfad.read_text()) if pfad.exists() else []


def _vermerk(w: Welt) -> dict:
    pfad = w.ordner / "fehlstart.json"
    return (json.loads(pfad.read_text()) if pfad.exists() else {}).get(f"{REPO}#{NR}") or {}


def test_f009_frischer_start_am_nutzungslimit_bleibt(tmp_path, monkeypatch):
    # Frisch gestartete Sitzung ohne Token ruht am Nutzungslimit: weder schliessen noch
    # zaehlen; der Rechner pausiert, nach der Ruecksetzzeit wird fortgesetzt; auch wenn die
    # Meldung danach noch dasteht, entsteht keine Sperre.
    w = _welt(tmp_path, monkeypatch)
    monkeypatch.setenv("FAKE_BILDSCHIRM", f"> /00-intake #{NR}\n{LIMIT}\n")
    _gestartet(w, JETZT)
    _sitzung(w, status="idle")
    for t in (JETZT + 6 * MIN, JETZT + 12 * MIN, JETZT + 30 * MIN):
        w.lauf(t)
        assert _offen(w), f"Minute {(t - JETZT) / MIN:.0f}: Sitzung am Limit bleibt offen"
        assert _fehlstarts(w) == [], "Warten am Limit ist kein Fehlstart"
    assert [e.get("rechner") for e in _limit_json(w)] == [_rechner(w)], \
        "die tokenlose Sitzung wird von der Limit-Beobachtung erfasst"
    w.lauf(JETZT + 55 * MIN)
    fort = [z for z in w.protokoll() if (z.get("aktion") or {}).get("art") == "fortsetzen"]
    assert fort and fort[-1]["ergebnis"] == "ok", "nach der Ruecksetzzeit fortgesetzt"
    for t in (JETZT + 61 * MIN, JETZT + 70 * MIN, JETZT + 2 * 3600, JETZT + 3 * 3600):
        w.lauf(t)  # Meldung steht noch da
    assert _offen(w), "Ruecksetzzeit vorbei, Meldung noch da: nicht schliessen"
    assert _fehlstarts(w) == []
    assert not _vermerk(w).get("gesperrt") and not int(_vermerk(w).get("fehl") or 0)
    assert not any("start_gescheitert" in k for k in _stoerungen(w))
    assert len(w.starts(f"#{NR}")) == 1


def test_f010_frei_hebt_auch_startsperre_auf(tmp_path, monkeypatch):
    import dirigent
    w = _welt(tmp_path, monkeypatch)
    _zweimal(w)
    assert dirigent.main(["dirigent.py", "fehlstart", "frei", f"{REPO}#{NR}"]) == 0
    zaehler = json.loads((w.ordner / "wiederholungen.json").read_text()) \
        if (w.ordner / "wiederholungen.json").exists() else {}
    assert f"starten|{REPO}#{NR}" not in zaehler, zaehler
    w.lauf(JETZT + 14 * MIN)
    assert len(w.starts(f"#{NR}")) == 3, "nach dem Aufheben startet der Dienst sofort"
    assert not any("wiederholung" in k for k in _stoerungen(w)), _stoerungen(w)
