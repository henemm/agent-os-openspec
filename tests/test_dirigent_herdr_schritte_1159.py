"""Dirigent schaltet die Schritte einer Aufgabe weiter (#1159, Spec feat-1159-dirigent-schritte).

Ersatz-`hc` (FakeHc aus `test_dirigent_herdr_1150`) und Ersatz-Aufgabenliste. Angenommene
Schnittstelle (neu: `core/hooks/dirigent_herdr_schritte.py`, importiert als `dhs`):

- `naechster_schritt(stand, ...) -> (schritt, grund)`: reine Funktion ueber den Workflow-Stand
  (dict oder None). Schritte: klaeren, bauen, pruefen, ausliefern, validate, needs_you, fertig,
  nichts. Die Tests pruefen sie nur mittelbar ueber `dirigent_herdr.runde`.
- `schritt(dh, repo, epic, soll, terms, eigen, belegt, zustand, jetzt, out)`: Einhaengepunkt,
  den `dirigent_herdr.runde` (ueber `_planen`) statt des bisherigen `00-intake`-Starts nutzt;
  schreibt Meldungszeilen in `out`, zustand["starts"] beginnt bei Schrittwechsel neu.
- `_stand_lesen(repo, n, ort=None) -> dict | None`: eigenstaendige, nur lesende Funktion;
  None = unlesbar (Rechner antwortet nicht, kaputte Datei), sonst
  `{"stand": dict | None, "cwd": Arbeitsordner | None (nicht eindeutig), "ship": Pfad zu ship.py,
  "pfad": Pfad der Stand-Datei}`. Im Test per monkeypatch ersetzt.
- `kommentare_lesen(repo, n) -> [{"rolle", "text", "zeit"}]` und `kommentieren(repo, n, text)
  -> bool`: Marker `Ausliefern: Start <Zeit>` / `Ausliefern: neu` im Issue. Im Test ersetzt.
- `soll_einzeln(repo, n) -> list | None`: Soll-Liste fuer `--aufgabe` (nur dieses Issue). Der
  Modus steht in `zustand["aufgabe"] = n`; dann ruft `runde` die Epic-Pruefung (`dhe.schritt`)
  nie auf und setzt nach der Abnahme `zustand["epic_ende"]`. `main` nimmt `--aufgabe` an.
- Schrittlabel der Sitzungen: `openspec.dirigent_schritt=<schritt>`. Ausliefern: `hc run --bg`
  mit `python3 <ship.py> --merge squash`, `--cwd` = Arbeitsordner, Aufgaben-Labels.
- "Needs you" ist eine Meldungszeile aus `runde` mit dem Text `Needs you` und `#<n>`.
"""
import importlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from test_dirigent_herdr_1150 import (  # noqa: E402
    EIGEN, EPIC, REPO, T0, FakeHc, Liste, aufgabe, lagebild)

ROOT = Path(__file__).resolve().parents[1]
L_TICKET, L_EPIC, L_SCHRITT = ("openspec.dirigent_ticket", "openspec.epic",
                               "openspec.dirigent_schritt")
SHIP = "/plugin/scripts/ship.py"
UNLESBAR = object()


def iso(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def stand(phase, approved=True, by="po", verdicts=(), ablauf="rollen", **extra):
    d = {"name": "feat-11-x", "current_phase": phase, "spec_file": "docs/specs/x.md",
         "spec_approved": approved,
         "approvals": [{"gate": "spec", "by": by}] if approved else [],
         "adversary_results": [{"verdict": v} for v in verdicts]}
    if ablauf:
        d["ablauf"] = ablauf
    return dict(d, **extra)


def ausliefer_stand(status="open", **extra):
    return stand("phase8_complete", verdicts=["VERIFIED"], ship_status=status, **extra)


def marker(text, zeit, rolle="OWNER"):
    return {"rolle": rolle, "text": text, "zeit": zeit}


def start_marker(zeit):
    return marker(f"Ausliefern: Start {iso(zeit)}", zeit)


class Umg:
    """Alles, was die Tests brauchen: dh, dhs, Fake-hc, Listen, Staende und Kommentare."""

    def __init__(self, dh, dhs, hc, liste, home, wt):
        self.dh, self.dhs, self.hc, self.liste, self.home, self.wt = dh, dhs, hc, liste, home, wt
        self.staende, self.cwds, self.komm = {}, {}, {}
        self.abnahme_aufrufe, self.epic_aufrufe, self.z = [], [], {}

    def lesen(self, repo, n, *a, **k):
        s = self.staende.get(n)
        if s is UNLESBAR:
            return None
        return {"stand": s, "cwd": self.cwds.get(n, str(self.wt)), "ship": SHIP,
                "pfad": str(self.wt / "state.json")}

    def kommentare(self, repo, n):
        return [dict(c) for c in self.komm.get(n, [])]

    def kommentieren(self, repo, n, text):
        self.komm.setdefault(n, []).append(marker(text, self.hc.jetzt))
        self.hc.aufrufe.append(["KOMMENTAR", n, text])
        return True

    def runde(self, jetzt=T0, z=None):
        self.hc.jetzt = jetzt
        lagebild(Path(os.environ["OPENSPEC_DIRIGENT_DIR"]), zeitpunkt=jetzt)
        return self.dh.runde(REPO, EPIC, self.z if z is None else z, jetzt)

    def sitzung(self, n, schritt, status="working", seit=0.0):
        labels = {L_TICKET: f"{REPO}#{n}", L_EPIC: f"{REPO}#{EPIC}", "openspec.ticket": str(n)}
        if schritt:
            labels[L_SCHRITT] = schritt
        return self.hc.neu(labels=labels, status=status, seit=seit)

    def runs_fuer(self, n):
        return [self.hc.terminals[a] for a in self.hc.run_ids
                if self.hc.terminals[a]["labels"].get(L_TICKET) == f"{REPO}#{n}"]

    def texte(self, n):
        return [c["text"] for c in self.komm.get(n, [])]


def argv(t):
    return " ".join(t["argv"])


def needs(out, n=11):
    return [z for z in out if "Needs you" in z and f"#{n}" in z]


@pytest.fixture
def umg(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / "Developer" / REPO).mkdir(parents=True)
    wt = tmp_path / "wt-11"
    wt.mkdir()
    dienst = tmp_path / "dirigent"
    dienst.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(dienst))
    monkeypatch.setenv("HC_TERMINAL_ID", EIGEN)
    lagebild(dienst)
    dh = importlib.import_module("dirigent_herdr")
    dhs = importlib.import_module("dirigent_herdr_schritte")
    dha = importlib.import_module("dirigent_herdr_abnahme")
    dhe = importlib.import_module("dirigent_herdr_epic")
    hc = FakeHc(home)
    liste = Liste(aufgabe(11))
    u = Umg(dh, dhs, hc, liste, home, wt)
    monkeypatch.setattr(dh, "_hc", hc)
    monkeypatch.setattr(dh, "_aufgaben", liste)
    monkeypatch.setattr(dhs, "_stand_lesen", u.lesen)
    monkeypatch.setattr(dhs, "kommentare_lesen", u.kommentare)
    monkeypatch.setattr(dhs, "kommentieren", u.kommentieren)

    def abnahme(*a, **k):
        u.abnahme_aufrufe.append(a)
        return False

    def epic(*a, **k):
        u.epic_aufrufe.append(a)

    monkeypatch.setattr(dha, "schritt", abnahme)
    monkeypatch.setattr(dhe, "schritt", epic)
    return u


# --- AC-1 ---------------------------------------------------------------------------------

def test_ac1_ohne_stand_startet_klaeren(umg):
    umg.runde()
    runs = umg.runs_fuer(11)
    assert len(runs) == 1, umg.hc.aufrufe
    text = argv(runs[0])
    assert "/agent-os-openspec:klaeren #11" in text
    assert "00-intake" not in text
    assert runs[0]["labels"].get(L_SCHRITT) == "klaeren"


# --- AC-2 ---------------------------------------------------------------------------------

def test_ac2_spec_ohne_freigabe_needs_you(umg):
    umg.staende[11] = stand("phase3_spec", approved=False)
    umg.sitzung(11, "klaeren", status="idle", seit=300)
    out = umg.runde()
    assert needs(out), out
    assert umg.hc.runs() == [] and umg.hc.kills() == [], umg.hc.aufrufe


# --- AC-3 ---------------------------------------------------------------------------------

def test_ac3_uebergang_bauen(umg):
    umg.staende[11] = stand("phase5_tdd_red")
    umg.runde()
    runs = umg.runs_fuer(11)
    assert len(runs) == 1, umg.hc.aufrufe
    assert "/agent-os-openspec:bauen #11" in argv(runs[0])
    assert runs[0]["labels"].get(L_SCHRITT) == "bauen"
    assert runs[0]["cwd"] == str(umg.wt)


def test_ac3_uebergang_pruefen(umg):
    umg.staende[11] = stand("phase6b_adversary")
    umg.runde()
    runs = umg.runs_fuer(11)
    assert len(runs) == 1, umg.hc.aufrufe
    assert "/agent-os-openspec:pruefen #11" in argv(runs[0])
    assert runs[0]["labels"].get(L_SCHRITT) == "pruefen"


# --- AC-4 ---------------------------------------------------------------------------------

def test_ac4_auto_freigabe_schaltet_nicht_weiter(umg):
    umg.staende[11] = stand("phase5_tdd_red", by="auto")
    out = umg.runde()
    assert needs(out), out
    assert umg.hc.runs() == []


# --- AC-5 ---------------------------------------------------------------------------------

def test_ac5_ruecksprung_einmal(umg):
    umg.staende[11] = stand("phase6_implement", verdicts=["BROKEN: Test rot"])
    umg.runde()
    runs = umg.runs_fuer(11)
    assert len(runs) == 1, umg.hc.aufrufe
    assert "/agent-os-openspec:bauen #11" in argv(runs[0])


def test_ac5_drittes_broken_needs_you(umg):
    # #1081: Eskalation erst ab dem dritten BROKEN (vorher: zweites)
    umg.staende[11] = stand("phase6_implement",
                            verdicts=["BROKEN: a", "BROKEN: b", "BROKEN: c"])
    out = umg.runde()
    assert needs(out), out
    assert umg.hc.runs() == []


def test_ac5_zweites_broken_enge_nachpruefung(umg):
    umg.staende[11] = stand("phase6_implement", verdicts=["BROKEN: a", "BROKEN: b"])
    out = umg.runde()
    assert not needs(out), out
    assert len(umg.runs_fuer(11)) == 1, umg.hc.aufrufe


# --- AC-6 ---------------------------------------------------------------------------------

def test_ac6_ausliefern_nur_nach_verified_und_freigabe(umg):
    umg.staende[11] = ausliefer_stand("open")
    umg.runde()
    runs = umg.runs_fuer(11)
    assert len(runs) == 1, umg.hc.aufrufe
    t = runs[0]
    assert t["argv"] == ["python3", SHIP, "--merge", "squash"]
    assert "--bg" in t["_optionen"] and t["cwd"] == str(umg.wt)
    assert t["labels"].get(L_EPIC) == f"{REPO}#{EPIC}" and t["labels"].get(L_SCHRITT) == "ausliefern"
    marken = [i for i, a in enumerate(umg.hc.aufrufe)
              if a[0] == "KOMMENTAR" and a[2].startswith("Ausliefern: Start ")]
    start = next(i for i, a in enumerate(umg.hc.aufrufe) if a[0] == "run")
    assert len(marken) == 1 and marken[0] < start, umg.hc.aufrufe  # Marker vor dem Start
    # ohne VERIFIED (BROKEN zuletzt) oder ohne Freigabe: kein ship.py
    for st in (stand("phase8_complete", verdicts=["BROKEN: x"], ship_status="open"),
               stand("phase8_complete", verdicts=[], ship_status="open"),
               stand("phase8_complete", approved=False, verdicts=["VERIFIED"],
                     ship_status="open")):
        u2 = umg
        u2.hc.terminals = {k: v for k, v in u2.hc.terminals.items() if not v.get("_run")}
        u2.hc.aufrufe.clear()
        u2.komm.clear()
        u2.staende[11] = st
        u2.runde(T0 + 10, z={})
        assert not any(SHIP in argv(t) for t in u2.runs_fuer(11)), (st, u2.hc.aufrufe)


# --- AC-7 ---------------------------------------------------------------------------------

def test_ac7_erster_fehlschlag_validate(umg):
    umg.staende[11] = ausliefer_stand("failed", ship_note="CI rot: Test x")
    umg.komm[11] = [start_marker(T0 - 120)]
    umg.runde()
    runs = umg.runs_fuer(11)
    assert len(runs) == 1, umg.hc.aufrufe
    text = argv(runs[0])
    assert "/agent-os-openspec:60-validate #11" in text and "CI rot: Test x" in text
    assert runs[0]["labels"].get(L_SCHRITT) == "validate"
    assert SHIP not in text


def test_ac7_running_ohne_terminal_gilt_als_fehlschlag(umg):
    umg.staende[11] = ausliefer_stand("running", ship_note="haengt")
    umg.komm[11] = [start_marker(T0 - 400)]  # mehr als 5 Minuten, kein lebendes Terminal
    umg.runde()
    runs = umg.runs_fuer(11)
    assert len(runs) == 1 and "/agent-os-openspec:60-validate #11" in argv(runs[0])


def test_ac7_zweiter_fehlschlag_needs_you(umg):
    umg.staende[11] = ausliefer_stand("failed", ship_note="CI rot")
    umg.komm[11] = [start_marker(T0 - 900), start_marker(T0 - 300)]
    out = umg.runde()
    zeilen = needs(out)
    assert zeilen and umg.hc.runs() == [], (out, umg.hc.aufrufe)
    assert not re.search(r"\bgit\b|ship\.py|merge", " ".join(zeilen).lower())


def test_ac7_neu_setzt_zurueck(umg):
    umg.staende[11] = ausliefer_stand("failed", ship_note="CI rot")
    umg.komm[11] = [start_marker(T0 - 900), start_marker(T0 - 600),
                    marker("Ausliefern: neu", T0 - 300)]
    out = umg.runde()
    assert not needs(out), out
    runs = umg.runs_fuer(11)
    assert len(runs) == 1 and runs[0]["argv"] == ["python3", SHIP, "--merge", "squash"]


# --- AC-8 ---------------------------------------------------------------------------------

def test_ac8_neustart_kein_doppelstart(umg):
    umg.liste.eintraege = [aufgabe(11), aufgabe(12)]
    umg.staende[11] = ausliefer_stand("running")
    umg.komm[11] = [start_marker(T0 - 60)]
    umg.sitzung(11, "ausliefern", status="working")  # lebender ship.py-Lauf
    umg.staende[12] = stand("phase6_implement")
    umg.sitzung(12, "bauen", status="working")  # lebende Sitzung mit passendem Label
    umg.runde(z={})  # frischer Zustand wie nach einem Neustart
    assert umg.hc.runs() == [] and umg.hc.kills() == [], umg.hc.aufrufe


# --- AC-9 ---------------------------------------------------------------------------------

def test_ac9_unlesbarer_stand_startet_nicht(umg):
    umg.liste.eintraege = [aufgabe(11), aufgabe(12)]
    umg.staende[11] = UNLESBAR
    umg.staende[12] = stand("phase6_implement")
    umg.runde()
    assert umg.runs_fuer(11) == [], umg.hc.aufrufe
    runs = umg.runs_fuer(12)
    assert len(runs) == 1 and "/agent-os-openspec:bauen #12" in argv(runs[0])


# --- AC-10 --------------------------------------------------------------------------------

def test_ac10_arbeitsordner_uneindeutig(umg):
    umg.liste.eintraege = [aufgabe(11), aufgabe(12)]
    umg.cwds = {11: None, 12: None}
    umg.staende[11] = stand("phase6_implement")
    umg.staende[12] = ausliefer_stand("open")
    out = umg.runde()
    bauen = umg.runs_fuer(11)
    assert len(bauen) == 1 and bauen[0]["cwd"] == str(umg.home / "Developer" / REPO)
    assert umg.runs_fuer(12) == [] and needs(out, 12), (out, umg.hc.aufrufe)


# --- AC-11 --------------------------------------------------------------------------------

def test_ac11_einzelne_aufgabe_ohne_epic(umg, monkeypatch):
    dh, dhs = umg.dh, umg.dhs
    umg.liste.eintraege = [aufgabe(11), aufgabe(12), aufgabe(13)]  # Epic-Liste: nicht benutzen
    einzel = [aufgabe(11)]
    monkeypatch.setattr(dhs, "soll_einzeln", lambda repo, n: [dict(e) for e in einzel])
    z = {"aufgabe": 11}
    umg.hc.jetzt = T0
    dh.runde(REPO, 11, z, T0)
    assert [t["labels"][L_TICKET] for t in umg.runs_fuer(11)] == [f"{REPO}#11"]
    assert umg.runs_fuer(12) == [] and umg.runs_fuer(13) == []
    assert umg.abnahme_aufrufe, "Abnahme bleibt"
    assert not z.get("epic_ende")
    # Aufgabe abgeschlossen und abgenommen: Ende, ohne Epic-Pruefung
    einzel[:] = [aufgabe(11, status="closed")]
    umg.hc.terminals = {k: v for k, v in umg.hc.terminals.items() if k == EIGEN}
    dh.runde(REPO, 11, z, T0 + 120)
    assert z.get("epic_ende"), z
    assert umg.epic_aufrufe == []
    # main nimmt --aufgabe an
    gerufen = []
    monkeypatch.setattr(dh, "pruefen", lambda *a, **k: None)
    monkeypatch.setattr(dh, "_schleife", lambda *a, **k: gerufen.append((a, k)) or 0)
    monkeypatch.setattr(dh.dm, "zeile_abwarten", lambda *a, **k: True)
    assert dh.main([REPO, "#11", "--aufgabe"]) == 0 and gerufen


# --- AC-12 --------------------------------------------------------------------------------

def test_ac12_schrittwechsel_beendet_ruhende_sitzung(umg):
    dh = umg.dh
    umg.staende[11] = stand("phase6_implement")  # Stand sagt: bauen
    alt = umg.sitzung(11, "klaeren", status="idle", seit=dh.RUHE_S + 10)
    z = {"starts": {11: dh.STARTS_MAX}}  # waere sonst "startet nicht mehr"
    umg.runde(z=z)
    umg.runde(T0 + 30, z=z)
    assert alt in umg.hc.kills(), umg.hc.aufrufe
    runs = umg.runs_fuer(11)
    neu = [t for t in runs if t["labels"].get(L_SCHRITT) == "bauen"]
    assert len(neu) == 1 and "/agent-os-openspec:bauen #11" in argv(neu[0]), umg.hc.aufrufe
    assert z["starts"][11] == 1  # beginnt bei Schrittwechsel neu


def test_ac12_alter_ablauf_unveraendert(umg, monkeypatch):
    # zwei Plaetze auf dem eigenen Rechner: #11 belegt einen, #12 startet auf dem zweiten
    dienst = Path(os.environ["OPENSPEC_DIRIGENT_DIR"])
    (dienst / "rechner.json").write_text(
        json.dumps({"Testrechner": {"plaetze": 2, "zugang": "lokal"}}), encoding="utf-8")
    monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", "Testrechner")
    umg.liste.eintraege = [aufgabe(11), aufgabe(12)]
    umg.staende[11] = stand("phase6_implement", ablauf=None)
    umg.staende[12] = stand("phase6_implement", ablauf="klassisch")
    alt = umg.sitzung(11, "klaeren", status="idle", seit=umg.dh.RUHE_S + 120)
    umg.runde()
    assert alt not in umg.hc.kills(), umg.hc.aufrufe
    runs = [t for t in umg.runs_fuer(11) + umg.runs_fuer(12)]
    texte = " ".join(argv(t) for t in runs)
    assert "bauen" not in texte and "pruefen" not in texte, texte
    assert [argv(t).split()[1] for t in umg.runs_fuer(12)] == ["/agent-os-openspec:00-intake"]


# --- AC-13 --------------------------------------------------------------------------------

def test_ac13_fertig_und_neuer_anlauf(umg):
    """#1306: ausgeliefert und noch offen startet nie von selbst neu; nur ein wieder geöffnetes
    Issue (Marker „Abnahme: wieder geöffnet“ nach der Lieferung) läuft wieder an."""
    umg.liste.eintraege = [aufgabe(11), aufgabe(12, status="closed"), aufgabe(13), aufgabe(14)]
    for n, vor in ((11, 20 * 60), (12, 20 * 60), (13, 5 * 60), (14, 20 * 60)):
        umg.staende[n] = ausliefer_stand("done", ship_at=iso(T0 - vor))
    umg.komm[13] = [marker("Abnahme: wieder geöffnet", T0 - 60)]
    umg.komm[14] = [marker("Abnahme: wieder geöffnet", T0 - 30 * 60)]  # vor der Lieferung
    out = umg.runde()
    assert umg.runs_fuer(11) == [], umg.hc.aufrufe  # offen, 20 min, nicht wieder geöffnet
    assert umg.runs_fuer(12) == [] and not needs(out, 12)  # geschlossen: fertig
    assert umg.runs_fuer(14) == []  # Marker ist älter als die Lieferung
    erste = umg.runs_fuer(13)  # wieder geöffnet nach der Lieferung
    assert len(erste) == 1 and "/agent-os-openspec:klaeren #13" in argv(erste[0]), umg.hc.aufrufe


def test_ac13_abandoned_und_no_build(umg):
    umg.liste.eintraege = [aufgabe(11), aufgabe(12)]
    umg.staende[11] = stand("phase3_spec", approved=False, status="abandoned")
    umg.staende[12] = stand("phase1_context", approved=False, no_build_reason="nur Doku")
    out = umg.runde()
    runs = umg.runs_fuer(11)
    assert len(runs) == 1 and "/agent-os-openspec:klaeren #11" in argv(runs[0])
    assert umg.runs_fuer(12) == [] and needs(out, 12), (out, umg.hc.aufrufe)


# --- AC-14 --------------------------------------------------------------------------------

def test_ac14_lieferstand_sichtbar(umg):
    umg.liste.eintraege = [aufgabe(11), aufgabe(12), aufgabe(13)]
    umg.staende[11] = ausliefer_stand("running", ship_note="PR 5: CI laeuft")
    umg.komm[11] = [start_marker(T0 - 60)]
    umg.sitzung(11, "ausliefern", status="working")
    umg.staende[12] = ausliefer_stand("failed", ship_note="CI rot")
    umg.komm[12] = [start_marker(T0 - 900), start_marker(T0 - 300)]
    umg.staende[13] = ausliefer_stand("done", ship_at=iso(T0 - 60), deploy_status="running")
    out = umg.runde()
    assert [z for z in out if "#11" in z and "usliefer" in z and "Needs you" not in z], out
    assert needs(out, 12), out
    assert [z for z in out if "#13" in z and "eploy" in z], out


def test_ac14_plan_ohne_aktiven_workflow(tmp_path):
    projekt = tmp_path / "projekt"
    archiv = projekt / ".claude" / "workflows" / "_archive"
    archiv.mkdir(parents=True)
    (projekt / ".git").mkdir()

    def archiviert(name, nummer, ship, zeit):
        d = {"name": name, "workflow_name": name, "issue_number": nummer,
             "current_phase": "phase8_complete", "spec_approved": True, "status": "completed",
             "ship_status": ship, "ship_note": "PR 5: CI rot", "ship_at": iso(zeit),
             "phases_completed": [], "phase_log": [], "approvals": [], "adversary_results": []}
        p = archiv / f"{name}.json"
        p.write_text(json.dumps(d), encoding="utf-8")
        os.utime(p, (zeit, zeit))

    archiviert("feat-60-alt", 60, "failed", T0 - 7200)
    archiviert("feat-77-neu", 77, "failed", T0 - 3600)
    archiviert("feat-88-fertig", 88, "done", T0 - 60)  # juengster, aber kein offener Stand
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("OPENSPEC_", "CLAUDE_", "HERDR", "HC_"))}
    env.update(CLAUDE_PROJECT_DIR=str(projekt), HOME=str(tmp_path))
    res = subprocess.run([sys.executable, str(ROOT / "core" / "hooks" / "workflow.py"), "plan"],
                         cwd=projekt, env=env, capture_output=True, text=True, timeout=60)
    text = res.stdout + res.stderr
    assert re.search(r"\b77\b", text), text  # juengster archivierter Stand mit offener Lieferung
    assert not re.search(r"#(60|88)\b|feat-(60|88)-", text), text


# --- AC-15 --------------------------------------------------------------------------------

def test_ac15_befehlszusatz_in_befehlen_und_skills():
    zusatz = "Auftraggeber dirigent"
    for rolle in ("klaeren", "bauen", "pruefen"):
        for pfad in (ROOT / "core" / "commands" / f"{rolle}.md",
                     ROOT / "skills" / rolle / "SKILL.md"):
            text = pfad.read_text(encoding="utf-8")
            assert zusatz in text, f"{pfad}: Zusatz fehlt"
            rest = text.split(zusatz, 1)[1]
            assert "hc send" in rest, f"{pfad}: nennt kein `hc send`-Verbot"
            if rolle == "klaeren":
                assert "auto-approve" in rest, f"{pfad}: nennt kein auto-approve-Verbot"
    rollen = (ROOT / "docs" / "befehle" / "rollen.md").read_text(encoding="utf-8")
    assert zusatz in rollen


# --- Adversary-Befunde (F001, F002) --------------------------------------------------------

class ExecHc:
    """RechnerHc aus #1153 plus `hc exec --on <Rechner>`: Antwort je hc-Rechner aus `staende`
    (Stand-Dict wie `_stand_holen`, None = keine Antwort)."""

    @staticmethod
    def bauen(home, staende):
        from test_dirigent_herdr_1153 import RechnerHc

        class _Hc(RechnerHc):
            def __call__(self, argv):
                if argv and argv[0] == "exec":
                    self.aufrufe.append(list(argv[:5]))
                    antwort = staende.get(argv[argv.index("--on") + 1], {"stand": None})
                    return None if antwort is None else (0, json.dumps(antwort), "")
                return super().__call__(argv)
        return _Hc(home)


@pytest.fixture
def mehr(tmp_path, monkeypatch):
    """Drei Rechner laut #1153 (iMac, Server, eigener), echter `_stand_lesen`."""
    from test_dirigent_herdr_1153 import EIGENER_RECHNER, rechner_cfg
    home = tmp_path / "home"
    (home / "Developer" / REPO).mkdir(parents=True)
    dienst = tmp_path / "dirigent"
    dienst.mkdir()
    for k, v in (("HOME", str(home)), ("OPENSPEC_DIRIGENT_DIR", str(dienst)),
                 ("HC_TERMINAL_ID", EIGEN), ("OPENSPEC_DIRIGENT_RECHNER", EIGENER_RECHNER)):
        monkeypatch.setenv(k, v)
    (dienst / "rechner.json").write_text(json.dumps(rechner_cfg()), encoding="utf-8")
    lagebild(dienst)
    dh = importlib.import_module("dirigent_herdr")
    dhs = importlib.import_module("dirigent_herdr_schritte")
    monkeypatch.setattr(dh, "_aufgaben", Liste(aufgabe(11)))
    monkeypatch.setattr(importlib.import_module("dirigent_herdr_abnahme"), "schritt",
                        lambda *a, **k: False)
    monkeypatch.setattr(dhs, "kommentare_lesen", lambda repo, n: [])
    staende = {}

    def runde(z):
        hc = ExecHc.bauen(home, staende)
        monkeypatch.setattr(dh, "_hc", hc)
        return hc, dh.runde(REPO, EPIC, z, T0)
    return staende, runde


def test_f001_neustart_liest_alle_rechner_und_bleibt_dort(mehr):
    from test_dirigent_herdr_1153 import IMAC_ORDNER
    staende, runde = mehr
    wt = IMAC_ORDNER + "/.claude/worktrees/issue-11"
    staende["imac"] = {"stand": stand("phase6_implement"), "cwd": wt, "ship": SHIP,
                       "pfad": "x.json", "archiv": False, "zeit": T0 - 60}
    staende["rennwienix"] = {"stand": stand("phase3_spec", approved=False), "cwd": "/w",
                             "ship": SHIP, "pfad": "y.json", "archiv": True, "zeit": T0}
    z = {}
    hc, out = runde(z)  # frischer Zustand wie nach einem Neustart: kein ort[11]
    gefragt = sorted(a[2] for a in hc.aufrufe if a[0] == "exec")
    assert gefragt == ["imac", "rennwienix"], hc.aufrufe
    runs = [hc.terminals[a] for a in hc.run_ids]
    assert len(runs) == 1, (out, hc.aufrufe)
    assert runs[0].get("_on") == "imac" and runs[0]["cwd"] == wt
    assert "/agent-os-openspec:bauen #11" in argv(runs[0])  # laufend vor archiviert
    assert z["ort"][11] == "iMac"


def test_f001_unlesbarer_rechner_startet_nicht(mehr):
    staende, runde = mehr
    staende["imac"] = {"stand": stand("phase6_implement"), "cwd": "/wt", "ship": SHIP,
                       "pfad": "x.json", "archiv": False, "zeit": T0}
    staende["rennwienix"] = None  # Rechner antwortet nicht
    hc, out = runde({})
    assert hc.run_ids == [], (out, hc.aufrufe)
    assert [z for z in out if "#11" in z and "nicht lesbar" in z], out


def test_f002_geschlossen_mit_no_build_ist_fertig(umg):
    dhs = umg.dhs
    st = stand("phase1_context", approved=False, no_build_reason="nur Doku")
    assert dhs.naechster_schritt(st, offen=False)[0] == "fertig"
    assert dhs.naechster_schritt(st, offen=True)[0] == "needs_you"
    umg.liste.eintraege = [aufgabe(11, status="closed")]
    umg.staende[11] = st
    out = umg.runde()
    assert not needs(out) and umg.hc.runs() == [], out
