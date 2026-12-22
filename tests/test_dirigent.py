"""Dirigentenmodus, Plugin-Kern (Issue #881).

Spec: docs/specs/feat-881-dirigent-kern.md (AC-1 bis AC-12).

Vertraege, die diese Tests festlegen (Spec laesst die Formen offen):
- `dirigent.plan(soll, ist, plaetze, jetzt) -> list[dict]`, ohne I/O. Jede Aktion hat `art`
  in {starten, schliessen, melden_wartet, melden_steht, melden_haenger, melden_rechner}
  sowie `issue` bzw. `rechner`. Zeiten sind Sekunden (float).
- soll: `[{"n": int, "status": "open"|"closed", "labels": [str], "pr_offen": bool,
  "vorgaenger": [int]}]` in Plan-Reihenfolge des Epics.
- ist: `{"sitzungen": [{"issue", "rechner", "zustand": "arbeitet"|"wartet_auf_dich",
  "phase": "phase2_analyse"|..., "seit": ts}], "claims": [issue],
  "gestartet": {issue: {"rechner", "ts"}}, "erreichbar": {rechner: bool}}`.
- plaetze: `{rechner: anzahl}`.
- `dirigent.warten(quelle, uhr, schlaf, poll=10) -> dict` mit `ereignis` in
  {"aenderung", "zeitlimit"} und `t`; CLI `dirigent.py plan|warten` endet mit Exit 0.
- hook_utils: `dirigent_uebernehmen(root, repo, epic, plaetze) -> bool` (False, wenn eine
  andere Sitzung das Epic haelt); Feld `dirigent` im Auftrag (`epic`, `repo`, `plaetze`,
  `gestartet_um`) ueberlebt `read_auftrag`.

Module werden erst im Testkoerper importiert: fehlende Funktionen sind Test-FAIL,
kein Collection-Error.
"""

import copy
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

MIN = 60.0
JETZT = 1_000_000.0
PLAETZE = {"iMac": 5, "Server": 2, "MacBook Pro": 4, "MacBook Air": 0}
ALLE_DA = {r: True for r in PLAETZE}


def _dirigent():
    import dirigent
    return dirigent


def _soll(*nummern, extra=None):
    extra = extra or {}
    return [dict({"n": n, "status": "open", "labels": [], "pr_offen": False,
                  "vorgaenger": []}, **extra.get(n, {})) for n in nummern]


def _ist(sitzungen=(), claims=(), gestartet=None, erreichbar=None):
    return {"sitzungen": list(sitzungen), "claims": list(claims),
            "gestartet": gestartet or {}, "erreichbar": erreichbar or dict(ALLE_DA)}


def _sitz(issue, rechner="iMac", zustand="arbeitet", phase="phase6_implement", seit=JETZT):
    return {"issue": issue, "rechner": rechner, "zustand": zustand, "phase": phase,
            "seit": seit}


def _arten(aktionen, art):
    return [a for a in aktionen if a["art"] == art]


def _starts(aktionen):
    return [(a["issue"], a["rechner"]) for a in _arten(aktionen, "starten")]


# --- AC-1 ------------------------------------------------------------------

def test_plaetze_und_ein_start_je_rechner():
    d = _dirigent()
    aktionen = d.plan(_soll(*range(1, 20)), _ist(), PLAETZE, JETZT)
    starts = _starts(aktionen)
    assert starts, "bei genug bereiten Issues muss gestartet werden"
    assert all(r != "MacBook Air" for _, r in starts)
    rechner = [r for _, r in starts]
    assert len(rechner) == len(set(rechner)), "hoechstens ein Start je Rechner und Runde"


# --- AC-2 ------------------------------------------------------------------

def test_nicht_erreichbar_null_plaetze_meldung():
    d = _dirigent()
    erreichbar = dict(ALLE_DA, iMac=False)
    aktionen = d.plan(_soll(1, 2, 3), _ist(erreichbar=erreichbar), PLAETZE, JETZT)
    assert all(r != "iMac" for _, r in _starts(aktionen))
    meldungen = _arten(aktionen, "melden_rechner")
    assert [m["rechner"] for m in meldungen] == ["iMac"]
    assert not [a for a in aktionen if "telegram" in a["art"].lower()]
    assert not hasattr(d, "telegram") and not hasattr(d, "send_telegram")


# --- AC-3 ------------------------------------------------------------------

def test_belegt_durch_sitzung_claim_oder_frischen_start():
    d = _dirigent()
    soll = _soll(1, 2, 3, 4)
    ist = _ist(sitzungen=[_sitz(1)], claims=[2],
               gestartet={3: {"rechner": "Server", "ts": JETZT - 4 * MIN}})
    assert [n for n, _ in _starts(d.plan(soll, ist, PLAETZE, JETZT))] == [4]
    alt = _ist(sitzungen=[], claims=[],
               gestartet={3: {"rechner": "Server", "ts": JETZT - 5 * MIN}})
    assert 3 in [n for n, _ in _starts(d.plan(_soll(3), alt, PLAETZE, JETZT))]


# --- AC-4 ------------------------------------------------------------------

def test_bereit_filter_und_vorgaenger():
    d = _dirigent()
    soll = _soll(10, 11, 12, 13, extra={
        10: {"labels": ["status:deferred"]},
        11: {"pr_offen": True},
        12: {"vorgaenger": [13]},
    })
    gestartet = [n for n, _ in _starts(d.plan(soll, _ist(), PLAETZE, JETZT))]
    assert gestartet == [13]
    soll[3]["status"] = "closed"
    gestartet = [n for n, _ in _starts(d.plan(soll, _ist(), PLAETZE, JETZT))]
    assert gestartet == [12]


# --- AC-5 ------------------------------------------------------------------

def test_reihenfolge_und_ortswahl():
    d = _dirigent()
    starts = _starts(d.plan(_soll(7, 8, 9, 10, 11), _ist(), PLAETZE, JETZT))
    assert starts == [(7, "iMac"), (8, "Server"), (9, "MacBook Pro")]


# --- AC-6 ------------------------------------------------------------------

def test_steht_und_haenger_schwellen_je_phase():
    d = _dirigent()
    schwellen = {"phase2_analyse": 20, "phase3_spec": 20, "phase5_tdd_red": 20,
                 "phase6_implement": 30, "phase6b_adversary": 25,
                 "phase7_validate": 25, None: 10}
    for phase, minuten in schwellen.items():
        def lauf(dauer):
            ist = _ist(sitzungen=[_sitz(5, phase=phase, seit=JETZT - dauer * MIN)])
            return d.plan(_soll(5), ist, PLAETZE, JETZT)
        a = lauf(minuten - 1)
        assert not _arten(a, "melden_steht") and not _arten(a, "melden_haenger"), phase
        a = lauf(minuten + 1)
        assert _arten(a, "melden_steht") and not _arten(a, "melden_haenger"), phase
        a = lauf(2 * minuten + 1)
        assert _arten(a, "melden_haenger"), phase


# --- AC-7 ------------------------------------------------------------------

def test_wartet_auf_dich_sofort():
    d = _dirigent()
    ist = _ist(sitzungen=[_sitz(5, zustand="wartet_auf_dich", seit=JETZT)])
    a = d.plan(_soll(5), ist, PLAETZE, JETZT)
    assert [x["issue"] for x in _arten(a, "melden_wartet")] == [5]
    assert not _arten(a, "melden_steht")


# --- AC-8 ------------------------------------------------------------------

def test_fertige_sitzung_schliessen():
    d = _dirigent()
    soll = _soll(5, 6, extra={5: {"status": "closed"}})
    ist = _ist(sitzungen=[_sitz(5, rechner="Server"), _sitz(6)])
    a = d.plan(soll, ist, PLAETZE, JETZT)
    schliessen = _arten(a, "schliessen")
    assert [(x["issue"], x["rechner"]) for x in schliessen] == [(5, "Server")]


# --- AC-9 ------------------------------------------------------------------

def test_plan_idempotent():
    d = _dirigent()
    soll = _soll(1, 2, 3, 4)
    ist = _ist(sitzungen=[_sitz(1, seit=JETZT - 50 * MIN)], claims=[2])
    vorher = (copy.deepcopy(soll), copy.deepcopy(ist))
    assert d.plan(soll, ist, PLAETZE, JETZT) == d.plan(soll, ist, PLAETZE, JETZT)
    assert (soll, ist) == vorher, "plan darf Eingaben nicht veraendern"
    # gestartet, aber noch unsichtbar: kein zweiter Start in der naechsten Runde
    runde1 = d.plan(_soll(1), _ist(), PLAETZE, JETZT)
    (n, rechner), = _starts(runde1)
    ist2 = _ist(gestartet={n: {"rechner": rechner, "ts": JETZT}})
    assert not _starts(d.plan(_soll(1), ist2, PLAETZE, JETZT + MIN))


# --- AC-10 -----------------------------------------------------------------

class _Uhr:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def schlaf(self, s):
        self.t += s


def test_warten_aendert_entprellt_und_zeitlimit():
    d = _dirigent()
    uhr = _Uhr()
    quelle = lambda: ["a"] if uhr.t < 100 else ["a", "b"]
    erg = d.warten(quelle, uhr, uhr.schlaf)
    assert erg["ereignis"] == "aenderung"
    assert 160 <= erg["t"] < 20 * MIN, "Entprellen: erst 60 s nach der Aenderung"

    uhr2 = _Uhr()
    erg = d.warten(lambda: ["a"], uhr2, uhr2.schlaf)
    assert erg["ereignis"] == "zeitlimit"
    assert 20 * MIN <= erg["t"] <= 20 * MIN + 10

    uhr3 = _Uhr()
    flackern = lambda: ["b"] if 100 <= uhr3.t < 130 else ["a"]
    erg = d.warten(flackern, uhr3, uhr3.schlaf)
    assert erg["ereignis"] == "zeitlimit", "Flackern unter 60 s loest nichts aus"


# --- AC-11 -----------------------------------------------------------------

def test_sperre_ein_dirigent_je_epic(tmp_path, monkeypatch):
    import hook_utils as hu
    plaetze = {"iMac": 5, "Server": 2}
    monkeypatch.delenv("CLAUDE_PID", raising=False)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "sA")
    assert hu.dirigent_uebernehmen(tmp_path, "henemm/x", 881, plaetze) is True
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "sB")
    assert hu.dirigent_uebernehmen(tmp_path, "henemm/x", 881, plaetze) is False
    assert hu.dirigent_uebernehmen(tmp_path, "henemm/x", 900, plaetze) is True
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "sA")  # gleiche Kennung
    assert hu.dirigent_uebernehmen(tmp_path, "henemm/x", 881, plaetze) is True
    data = hu.read_auftrag(tmp_path)
    assert data is not None and data["dirigent"]["epic"] == 881
    assert data["dirigent"]["repo"] == "henemm/x"
    assert data["dirigent"]["plaetze"] == plaetze
    assert "gestartet_um" in data["dirigent"]


# --- AC-12 -----------------------------------------------------------------

def test_befehl_und_skill_vorhanden():
    import subprocess
    quelle = REPO_ROOT / "core" / "commands" / "dirigent.md"
    assert quelle.is_file()
    text = quelle.read_text(encoding="utf-8")
    assert "dirigent.py plan" in text
    assert "dirigent.py warten" in text and "Hintergrund" in text
    r = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"), "--check"],
                       capture_output=True, text=True, cwd=REPO_ROOT)
    skill = REPO_ROOT / "skills" / "dirigent" / "SKILL.md"
    assert skill.is_file(), "skills/dirigent/SKILL.md fehlt (sync_skills.py)"
    assert r.returncode == 0, r.stdout + r.stderr


# --- Regression Gegenpruefung (F001-F005) ------------------------------------

def test_phase_aus_realer_herdr_anzeige():
    """F001: lage_uebersicht liefert `<n>/<m> <SCHRITT>` (herdr_bridge), nicht den Schluessel."""
    d = _dirigent()
    faelle = {"2/8 ANALYSE": "phase2_analyse", "3/8 SPEC": "phase3_spec",
              "5/8 TDD-RED": "phase5_tdd_red", "6/8 IMPLEMENT": "phase6_implement",
              "6/8 ADVERSARY": "phase6b_adversary", "7/8 VALIDATE": "phase7_validate",
              "6/9 Implementierung": "phase6_implement", "6/8 SHIP": "phase6_implement",
              "phase7_validate": "phase7_validate", "": None, None: None, "1/8 CONTEXT": None}
    for text, erwartet in faelle.items():
        assert d.phase_schluessel(text) == erwartet, text
    # Implementierung nach 15 min steht noch nicht (Schwelle 30, nicht 10)
    ist = _ist(sitzungen=[_sitz(5, phase=d.phase_schluessel("6/8 IMPLEMENT"),
                                seit=JETZT - 15 * MIN)])
    assert not _arten(d.plan(_soll(5), ist, PLAETZE, JETZT), "melden_steht")


def test_warten_quelle_fehler_keine_heissschleife():
    """F002: wirft die Quelle (gh-Ausfall), wartet `warten` bis zum Zeitlimit."""
    d = _dirigent()
    uhr = _Uhr()

    def kaputt():
        raise RuntimeError("gh api Exit 1")
    erg = d.warten(kaputt, uhr, uhr.schlaf)
    assert erg["ereignis"] == "zeitlimit" and erg["t"] >= 20 * MIN
    uhr2 = _Uhr()

    def zeitweise():
        if 100 <= uhr2.t < 200:
            raise RuntimeError("Netz weg")
        return ["a"]
    assert d.warten(zeitweise, uhr2, uhr2.schlaf)["ereignis"] == "zeitlimit"


def test_seit_null_und_string_schluessel():
    """F003: seit=0 ist ein Zeitpunkt; `gestartet` mit String-Schluesseln (aus JSON) zaehlt."""
    d = _dirigent()
    ist = _ist(sitzungen=[_sitz(5, seit=0.0)])
    assert _arten(d.plan(_soll(5), ist, PLAETZE, JETZT), "melden_haenger")
    ist = _ist(gestartet={"3": {"rechner": "iMac", "ts": JETZT - MIN}})
    assert not _starts(d.plan(_soll(3), ist, PLAETZE, JETZT))


def test_sperre_ohne_herdr_nach_clear(tmp_path, monkeypatch):
    """F004: ohne herdr wechselt die Sitzungs-ID nach /clear, der Claude-Prozess bleibt."""
    import os
    import hook_utils as hu
    monkeypatch.delenv("HERDR_WORKSPACE_ID", raising=False)
    monkeypatch.setenv("CLAUDE_PID", str(os.getpid()))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")
    assert hu.dirigent_uebernehmen(tmp_path, "henemm/x", 9, {"iMac": 5}) is True
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s2")  # /clear, gleicher Prozess
    assert hu.dirigent_uebernehmen(tmp_path, "henemm/x", 9, {"iMac": 5}) is True
    assert hu.read_auftrag(tmp_path)["dirigent"]["epic"] == 9
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s3")  # andere lebende Sitzung
    monkeypatch.setenv("CLAUDE_PID", str(os.getppid()))
    assert hu.dirigent_uebernehmen(tmp_path, "henemm/x", 9, {"iMac": 5}) is False


def test_gestartet_ohne_dirigent_meldet_fehler(tmp_path, monkeypatch):
    """F005: kein stiller No-op; unbekannter Rechner wird abgelehnt."""
    import hook_utils as hu
    d = _dirigent()
    monkeypatch.setenv("HERDR_WORKSPACE_ID", "wA")
    assert d._gestartet(tmp_path, 7, "iMac")
    assert hu.dirigent_uebernehmen(tmp_path, "henemm/x", 881, dict(PLAETZE)) is True
    assert d._gestartet(tmp_path, 7, "Toaster")
    assert d._gestartet(tmp_path, 7, "iMac") is None
    assert "7" in hu.read_auftrag(tmp_path)["dirigent"]["gestartet_um"]


# --- #882: Abstimmung mit dem Aufraeumer, Rechner-Ausfall --------------------

def _fake_pane(monkeypatch, zustaende, beleg=False):
    """herdr_bridge mit Zustandsfolge einer Pane; `_hc_close` setzt sie auf 'gone'."""
    import herdr_bridge as hb
    folge = list(zustaende)
    geschlossen = []

    def zustand(binary, pane):
        return folge[0] if len(folge) == 1 else folge.pop(0)

    def schliessen(binary, pane, me):
        geschlossen.append(pane)
        folge[:] = ["gone"]
    # #1386: nur noch die neue App; Aufruf per ssh ohne eigene Sitzung (`OPENSPEC_HC_BIN`)
    monkeypatch.setattr(hb, "_app_target", lambda: None)
    monkeypatch.setattr(hb, "_hc_bin_env", lambda: "/x/hc")
    monkeypatch.setattr(hb, "_hc_state", zustand)
    monkeypatch.setattr(hb, "_hc_marker_for", lambda prev: beleg)
    monkeypatch.setattr(hb, "_hc_close", schliessen)
    monkeypatch.setattr(hb.time, "sleep", lambda s: None)
    return hb, geschlossen


def test_882_fertig_schliesst_ohne_beleg(monkeypatch):
    hb, zu = _fake_pane(monkeypatch, ["idle"])
    ok, grund = hb.close_predecessor("p1", 1000, 0, 0, fertig=True)
    assert ok, grund
    assert zu == ["p1"]


def test_882_ohne_fertig_bleibt_verweigerung(monkeypatch):
    hb, zu = _fake_pane(monkeypatch, ["idle"])
    ok, grund = hb.close_predecessor("p1", 1000, 0, 0)
    assert not ok and "kein Beleg" in grund
    assert zu == []


def test_882_schon_weg_ist_erfolg_mit_und_ohne_fertig(monkeypatch):
    for fertig in (False, True):
        hb, zu = _fake_pane(monkeypatch, ["gone"])
        ok, _ = hb.close_predecessor("p1", 1000, 0, 0, fertig=fertig)
        assert ok and zu == []


def test_882_wettlauf_zweiter_schliesser_meldet_erfolg(monkeypatch):
    hb, zu = _fake_pane(monkeypatch, ["idle"], beleg=True)
    assert hb.close_predecessor("p1", 1000, 0, 0, fertig=True)[0]
    assert hb.close_predecessor("p1", 1000, 0, 0, fertig=True)[0]
    assert zu == ["p1"]


def test_882_fertig_schliesst_nie_arbeitende_oder_eigene_pane(monkeypatch):
    hb, zu = _fake_pane(monkeypatch, ["working"])
    ok, _ = hb.close_predecessor("p1", 50, 0, 0.01, fertig=True)
    assert not ok and zu == []
    monkeypatch.setattr(hb, "_app_target", lambda: ("/x/hc", "p1"))  # eigene Sitzung
    ok, _ = hb.close_predecessor("p1", 1000, 0, 0, fertig=True)
    assert not ok and zu == []


def test_882_cli_reicht_fertig_durch(monkeypatch, capsys):
    import workflow
    import herdr_bridge as hb
    aufrufe = []
    monkeypatch.setattr(hb, "close_predecessor",
                        lambda *a, **k: aufrufe.append((a, k)) or (True, "weg"))
    try:
        workflow._cmd_handoff_close_prev(["p1", "--fertig"])
    except SystemExit as e:
        assert e.code == 0
    assert aufrufe and aufrufe[0][1].get("fertig") is True
    assert aufrufe[0][0][0] == "p1"
    assert "CLOSED=yes" in capsys.readouterr().out


def test_882_cli_unbekanntes_flag_bleibt_ungueltig(monkeypatch):
    import workflow
    import pytest
    with pytest.raises(SystemExit) as e:
        workflow._cmd_handoff_close_prev(["p1", "--quatsch"])
    assert e.value.code not in (0, None)


def _ausfall(zustand, down):
    d = _dirigent()
    return d.ausfall_pruefen(zustand, down)


def test_882_ausfall_erst_nach_zwei_runden_und_einmal():
    z = {}
    assert _ausfall(z, ["iMac"]) == []
    assert _ausfall(z, ["iMac"]) == ["iMac"]
    assert _ausfall(z, ["iMac"]) == []
    assert _ausfall(z, ["iMac"]) == []


def test_882_ausfall_zuruecksetzen_und_neue_stoerung():
    z = {}
    _ausfall(z, ["iMac"])
    assert _ausfall(z, ["iMac"]) == ["iMac"]
    assert _ausfall(z, []) == []
    assert z == {}
    assert _ausfall(z, ["iMac"]) == []
    assert _ausfall(z, ["iMac"]) == ["iMac"]


def test_882_ausfall_kurzer_aussetzer_meldet_nichts():
    z = {}
    assert _ausfall(z, ["Server"]) == []
    assert _ausfall(z, []) == []
    assert _ausfall(z, ["Server"]) == []


# --- #891: Belegung ohne eigene Pane und ohne fertige Sitzungen --------------
# Spec: docs/specs/fast/dirigent-belegung-891.md (AC-1 bis AC-5).

def test_891_ist_ohne_eigene_pane(tmp_path, monkeypatch):
    """AC-1: eigene Pane (HERDR_PANE_ID, lokaler Rechner) faellt aus `_ist`."""
    import lage_uebersicht as lu
    d = _dirigent()
    lokal = lu.LOCAL_MACHINE
    anderer = next(r for r in PLAETZE if r != lokal)
    roh = [{"issue": 5, "machine": lokal, "pane": "p-eigen", "phase": "6/8 IMPLEMENT",
            "status": "working"},
           {"issue": 6, "machine": lokal, "pane": "p-fremd", "phase": "6/8 IMPLEMENT",
            "status": "working"},
           {"issue": 7, "machine": anderer, "pane": "p-eigen", "phase": "6/8 IMPLEMENT",
            "status": "working"}]
    monkeypatch.setattr(lu, "collect_sessions", lambda repo, **kw: (copy.deepcopy(roh), []))
    monkeypatch.setenv("HERDR_PANE_ID", "p-eigen")
    auftrag = {"repo": "henemm/x", "plaetze": {lokal: 1, anderer: 1}}
    ist = d._ist(tmp_path, auftrag, [], JETZT)
    assert sorted((s["issue"], s["rechner"]) for s in ist["sitzungen"]) == \
        [(6, lokal), (7, anderer)]
    # nur die eigene Pane sichtbar: der lokale Platz bleibt frei
    def nur_eigen(repo, alle=None, **kw):  # #969: auch in der Liste aller Agenten
        if alle is not None:
            alle.append(dict(roh[0]))
        return [dict(roh[0])], []
    monkeypatch.setattr(lu, "collect_sessions", nur_eigen)
    ist = d._ist(tmp_path, auftrag, [], JETZT)
    assert ist["sitzungen"] == [] and ist["arbeitend"] == []
    assert d._freie_rechner(ist, {lokal: 1}, {}) == [lokal]


def test_891_phase8_schluessel():
    """AC-2: abgeschlossene Phase 8 wird erkannt, '8/8 SHIP' liefert noch aus."""
    d = _dirigent()
    for text in ("8 abgeschlossen", "8/8", "phase8_complete"):
        assert d.phase_schluessel(text) == "phase8_complete", text
    assert d.phase_schluessel("8/8 SHIP") is None


def test_891_phase8_belegt_keinen_platz_aber_issue():
    """AC-3: Phase-8-Sitzung zaehlt nicht als Platz, ihr Issue startet nicht erneut."""
    d = _dirigent()
    ist = _ist(sitzungen=[_sitz(5, rechner="Server", phase="phase8_complete")])
    assert d._freie_rechner(ist, {"Server": 1}, {}) == ["Server"]
    starts = _starts(d.plan(_soll(5, 6), ist, {"Server": 1}, JETZT))
    assert starts == [(6, "Server")]
    assert not _starts(d.plan(_soll(5), ist, {"Server": 1}, JETZT))


def test_891_phase8_nur_schliessen_nie_melden():
    """AC-4: Phase-8-Sitzung: nie melden_*, bei geschlossenem Issue nur schliessen."""
    d = _dirigent()
    melden = ("melden_wartet", "melden_steht", "melden_haenger")
    for zustand in ("arbeitet", "wartet_auf_dich"):
        for dauer in (0, 15, 100):
            s = _sitz(5, zustand=zustand, phase="phase8_complete", seit=JETZT - dauer * MIN)
            a = d.plan(_soll(5), _ist(sitzungen=[s]), PLAETZE, JETZT)
            assert not [x for x in a if x["art"] in melden], (zustand, dauer, a)
            zu = d.plan(_soll(5, extra={5: {"status": "closed"}}), _ist(sitzungen=[s]),
                        PLAETZE, JETZT)
            assert [x["art"] for x in zu if x.get("issue") == 5] == ["schliessen"]


def test_891_uebernehmen_nicht_im_plugin_cache(tmp_path, monkeypatch):
    """AC-5: root=None im Plugin-Ordner (ohne .git) schreibt nichts, gibt False."""
    import hook_utils as hu
    cache = tmp_path / "cache"
    (cache / ".claude-plugin").mkdir(parents=True)
    (cache / ".claude-plugin" / "plugin.json").write_text('{"name": "x"}', encoding="utf-8")
    vorher = sorted(p.relative_to(cache) for p in cache.rglob("*"))
    monkeypatch.setenv("HERDR_WORKSPACE_ID", "wA")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(cache))
    monkeypatch.chdir(cache)
    assert hu.dirigent_uebernehmen(None, "henemm/x", 881, {"iMac": 5}) is False
    assert sorted(p.relative_to(cache) for p in cache.rglob("*")) == vorher


def test_891_uebernehmen_normales_projekt_unveraendert(tmp_path, monkeypatch):
    """AC-5 Gegentest: normales Projekt (mit .git) arbeitet wie bisher."""
    import hook_utils as hu
    projekt = tmp_path / "projekt"
    (projekt / ".git").mkdir(parents=True)
    monkeypatch.setenv("HERDR_WORKSPACE_ID", "wA")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(projekt))
    monkeypatch.chdir(projekt)
    assert hu.dirigent_uebernehmen(None, "henemm/x", 881, {"iMac": 5}) is True
    assert hu.read_auftrag(projekt)["dirigent"]["epic"] == 881
