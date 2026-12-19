"""Neuer Dirigent 1/6 (#1150): ein Epic in der Herdr-App abarbeiten, ohne Sprachmodell.

Ersatz-`hc` (FakeHc, ersetzt `dirigent_herdr._hc`) und Ersatz-Aufgabenliste (ersetzt
`dirigent_herdr._aufgaben`). Angenommene Schnittstelle von `core/hooks/dirigent_herdr.py`:

- `_hc(argv) -> (rc, stdout, stderr) | None`: einziger Zugang zu `hc` (None = nicht lesbar).
- `_aufgaben(repo, epic) -> list | None`: Soll-Liste wie `dirigent._soll` (None = GitHub unlesbar).
- `start_befehl(repo, epic, n, space) -> list`: die `hc`-Argumente, mit denen die Sitzung fuer
  Aufgabe #n gestartet wird (EINE Stelle fuer "was wird gestartet").
- `fertig(eintrag, info, jetzt) -> bool`: EINE Stelle fuer "Sitzung ist fertig und darf weg"
  (`eintrag` = Soll-Eintrag ihres Issues, `info` = `hc get`-Daten).
- `pruefen(repo, epic, jetzt) -> str | None`: Grund, warum das Programm nicht laufen darf.
- `runde(repo, epic, zustand, jetzt) -> list[str]`: eine Planungsrunde, Meldungszeilen zurueck;
  `zustand` (dict) lebt nur im Prozess und ist nach einem Neustart leer.
- `main(argv) -> int`: `dirigent_herdr.py <Repo> '#<Epic>'`.
"""
import importlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / "core" / "hooks"
if str(HOOKS) not in sys.path:
    sys.path.insert(0, str(HOOKS))

REPO = "kassenbuch"
EPIC = 10
T0 = 1_800_000_000.0
EIGEN = "t1"
SPACE = "sp-eigen"


# --- Ersatz-hc ----------------------------------------------------------------

class FakeHc:
    """Simuliert die benutzten `hc`-Befehle; `ls` liefert wie das echte hc keine Labels."""

    def __init__(self, home: Path):
        self.jetzt = T0
        self.home = home
        self.terminals = {}
        self.aufrufe = []
        self.kaputt = set()  # Befehle, die None liefern (Zeitlimit)
        self.muell = set()  # Befehle, die unlesbare Ausgabe liefern
        self.run_fehler = False  # `hc run` meldet Exit 1
        self._next = 100
        self.neu(EIGEN, cwd=str(home), labels={"herdr.space": SPACE}, status="working",
                 argv=["python3", "dirigent_herdr.py", REPO, f"#{EPIC}"])

    # Testhilfen
    def neu(self, adresse=None, cwd=None, labels=None, status=None, argv=None, seit=0.0,
            foreground=None):
        if adresse is None:
            self._next += 1
            adresse = f"t{self._next}"
        self.terminals[adresse] = {
            "address": adresse, "argv": list(argv or ["claude"]), "cwd": cwd or str(self.home),
            "created_ms": int(self.jetzt * 1000), "state": "live", "labels": dict(labels or {}),
            "status": {"app": "claude-code", "state": status} if status else None,
            "status_ms": int((self.jetzt - seit) * 1000) if status else None,
            "foreground": foreground,
        }
        return adresse

    def status(self, adresse, state, seit=0.0):
        t = self.terminals[adresse]
        t["status"] = {"app": "claude-code", "state": state}
        t["status_ms"] = int((self.jetzt - seit) * 1000)

    def beenden(self, adresse):
        self.terminals[adresse]["state"] = "exited"

    def runs(self):
        return [a for a in self.aufrufe if a[0] == "run"]

    def kills(self):
        return [a[1] for a in self.aufrufe if a[0] == "kill"]

    def gestartet(self):
        """Ticket-Labels der per `run` gestarteten Terminals, in Startreihenfolge."""
        return [self.terminals[a]["labels"].get("openspec.dirigent_ticket") for a in self.run_ids]

    @property
    def run_ids(self):
        return [t["address"] for t in self.terminals.values() if t.get("_run")]

    def live(self, adresse):
        return self.terminals[adresse]["state"] == "live"

    # hc
    def __call__(self, argv):
        argv = [a for a in argv if a != "--json"]
        self.aufrufe.append(list(argv))
        cmd = argv[0] if argv else ""
        if cmd in self.kaputt:
            return None
        if cmd in self.muell:
            return 0, "kein json <<<", ""
        if cmd == "ls":
            return self._ls(argv[1:])
        if cmd == "get":
            t = self.terminals.get(argv[1])
            if t is None:
                return 1, "", json.dumps({"error": {"kind": "not_found", "message": "not_found"}})
            return 0, json.dumps({k: v for k, v in t.items() if not k.startswith("_")}), ""
        if cmd == "run":
            if self.run_fehler:
                return 1, "", json.dumps({"error": {"kind": "spawn"}})
            return self._run(argv[1:])
        if cmd == "kill":
            t = self.terminals.get(argv[1])
            if t is None:
                return 1, "", json.dumps({"error": {"kind": "not_found"}})
            t["state"] = "exited"
            return 0, "{}", ""
        if cmd == "label":
            t = self.terminals.get(argv[1])
            if t is None:
                return 1, "", json.dumps({"error": {"kind": "not_found"}})
            for kv in argv[2:]:
                k, _, v = kv.partition("=")
                if v:
                    t["labels"][k] = v
                else:
                    t["labels"].pop(k, None)
            return 0, "{}", ""
        if cmd == "events":
            return 0, "", ""
        return 2, "", json.dumps({"error": {"kind": "usage"}})

    def _ls(self, args):
        filt = [args[i + 1] for i, a in enumerate(args) if a == "--label" and i + 1 < len(args)]
        out = []
        for t in self.terminals.values():
            if t["state"] != "live":
                continue
            if any(t["labels"].get(k) != v for k, _, v in (f.partition("=") for f in filt)):
                continue
            st = t["status"] or {}
            out.append({"address": t["address"], "agent": st.get("app"), "cwd": t["cwd"],
                        "state": t["state"], "status": st.get("state"), "turn": 0})
        return 0, json.dumps({"terminals": out}), ""

    def _run(self, args):
        labels, cwd, optionen, i = {}, None, [], 0
        while i < len(args):
            a = args[i]
            if a == "--":
                i += 1
                break
            if a in ("--label", "--cwd", "--name", "--on", "--parent", "--timeout"):
                if a == "--label":
                    k, _, v = args[i + 1].partition("=")
                    labels[k] = v
                elif a == "--cwd":
                    cwd = args[i + 1]
                optionen.append(a)
                i += 2
                continue
            if a.startswith("--"):
                optionen.append(a)
                i += 1
                continue
            break
        programm = args[i:]
        adresse = self.neu(cwd=cwd, labels=labels, argv=programm)
        self.terminals[adresse]["_run"] = True
        self.terminals[adresse]["_optionen"] = optionen
        return 0, json.dumps({"address": adresse, "first_message": {"sent": True}}), ""


def aufgabe(n, status="open", vorgaenger=(), **extra):
    return dict({"n": n, "status": status, "titel": f"Aufgabe {n}", "labels": [],
                 "pr_offen": False, "grund": None, "vorgaenger": list(vorgaenger)}, **extra)


class Liste:
    """Ersatz-Aufgabenliste: veraenderbar, `kaputt` liefert None (GitHub nicht lesbar)."""

    def __init__(self, *eintraege):
        self.eintraege = list(eintraege)
        self.kaputt = False

    def __call__(self, repo, epic):
        assert (repo, int(epic)) == (REPO, EPIC)
        return None if self.kaputt else [dict(e) for e in self.eintraege]

    def schliessen(self, n):
        for e in self.eintraege:
            if e["n"] == n:
                e["status"] = "closed"


# --- Fixtures -----------------------------------------------------------------

def lagebild(ordner: Path, zeitpunkt=T0, vorhaben=()):
    (ordner / "lagebild.json").write_text(json.dumps(
        {"version": 1, "zeitpunkt": zeitpunkt, "rechner": [], "ereignisse": [],
         "vorhaben": [{"schluessel": s, "zeitpunkt": zeitpunkt, "zeilen": []} for s in vorhaben]}),
        encoding="utf-8")


@pytest.fixture
def umgebung(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / "Developer" / REPO).mkdir(parents=True)
    (home / "Developer" / "anderes").mkdir(parents=True)
    dienst = tmp_path / "dirigent"
    dienst.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(dienst))
    monkeypatch.setenv("HC_TERMINAL_ID", EIGEN)
    lagebild(dienst)
    dh = importlib.import_module("dirigent_herdr")
    hc = FakeHc(home)
    liste = Liste(aufgabe(11), aufgabe(12, vorgaenger=[11]), aufgabe(13))
    monkeypatch.setattr(dh, "_hc", hc)
    monkeypatch.setattr(dh, "_aufgaben", liste)
    return dh, hc, liste, dienst, home


def runde(dh, hc, zustand, jetzt):
    hc.jetzt = jetzt
    return dh.runde(REPO, EPIC, zustand, jetzt)


def repo_cwd(home, n):
    return str(home / "Developer" / REPO / ".claude" / "worktrees" / f"issue-{n}")


# --- AC-1: erste bereite Aufgabe, eine Sitzung, naechste erst nach Abschluss ---------

def test_ac1_startet_genau_eine_sitzung_fuer_erste_bereite_aufgabe(umgebung):
    dh, hc, liste, _, home = umgebung
    runde(dh, hc, {}, T0)
    assert len(hc.runs()) == 1, hc.runs()
    t = hc.terminals[hc.run_ids[0]]
    assert t["labels"].get("openspec.dirigent_ticket") == f"{REPO}#11"
    assert t["labels"].get("openspec.epic") == f"{REPO}#{EPIC}"
    assert t["labels"].get("openspec.ticket") == "11"
    assert t["labels"].get("herdr.space") == SPACE
    assert t["argv"][0] == "claude", "ohne Shell direkt claude starten"
    assert "/agent-os-openspec:klaeren #11" in " ".join(t["argv"])  # #1110/#1174/#1159
    assert t["cwd"] == str(home / "Developer" / REPO)


def test_ac1_waehrend_sitzung_laeuft_kein_weiterer_start(umgebung):
    dh, hc, liste, _, _ = umgebung
    z = {}
    runde(dh, hc, z, T0)
    hc.status(hc.run_ids[0], "working")
    for k in range(1, 4):
        runde(dh, hc, z, T0 + 60 * k)
    assert hc.gestartet() == [f"{REPO}#11"]
    assert hc.kills() == []


def test_ac1_nach_abschluss_folgt_die_wartende_aufgabe(umgebung):
    dh, hc, liste, _, _ = umgebung
    z = {}
    runde(dh, hc, z, T0)
    erste = hc.run_ids[0]
    hc.status(erste, "working")
    runde(dh, hc, z, T0 + 60)
    liste.schliessen(11)
    hc.jetzt = T0 + 200
    hc.status(erste, "done", seit=61)
    runde(dh, hc, z, T0 + 200)
    runde(dh, hc, z, T0 + 260)
    assert erste in hc.kills()
    # #12 wartet auf #11 und steht im Epic vor #13: jetzt bereit und zuerst
    assert hc.gestartet() == [f"{REPO}#11", f"{REPO}#12"]
    assert hc.aufrufe.index(["kill", erste]) < max(
        i for i, a in enumerate(hc.aufrufe) if a[0] == "run")


def test_ac1_ueberspringt_nicht_bereite_aufgaben(umgebung):
    dh, hc, liste, _, _ = umgebung
    liste.eintraege = [aufgabe(11, status="closed"), aufgabe(12, pr_offen=True),
                       aufgabe(13, vorgaenger=[12]), aufgabe(14)]
    runde(dh, hc, {}, T0)
    assert hc.gestartet() == [f"{REPO}#14"]


def test_ac1_start_laeuft_ueber_start_befehl(umgebung, monkeypatch):
    """Was gestartet wird, steht an genau einer Stelle (spaeter mehrere Sitzungen, #1159)."""
    dh, hc, liste, _, _ = umgebung
    echt = dh.start_befehl
    gesehen = []

    plaene = []

    def ersatz(repo, epic, n, space, plan=None):
        gesehen.append((repo, int(epic), n, space))
        plaene.append(plan)
        return echt(repo, epic, n, space, plan=plan)

    monkeypatch.setattr(dh, "start_befehl", ersatz)
    runde(dh, hc, {}, T0)
    assert gesehen == [(REPO, EPIC, 11, SPACE)]
    assert hc.runs()[0] == ["run", *echt(REPO, EPIC, 11, SPACE, plan=plaene[0])]


# --- AC-2: lebendes Terminal mit der Aufgabe belegt sie ------------------------------

def test_ac2_fremde_nachfolgerin_mit_openspec_ticket_belegt(umgebung):
    dh, hc, liste, _, home = umgebung
    liste.eintraege = [aufgabe(11), aufgabe(12, vorgaenger=[11])]
    fremd = hc.neu(cwd=repo_cwd(home, 11), labels={"openspec.ticket": "11"}, status="working")
    z = {}
    runde(dh, hc, z, T0)
    assert hc.runs() == []
    hc.beenden(fremd)
    runde(dh, hc, z, T0 + 60)
    assert hc.gestartet() == [f"{REPO}#11"]


def test_ac2_fremd_belegte_bereite_aufgabe_belegt_den_platz(umgebung):
    """Ein Platz je Epic: fremde Sitzung auf einer bereiten Aufgabe -> nichts Zweites starten."""
    dh, hc, liste, _, home = umgebung
    fremd = hc.neu(cwd=repo_cwd(home, 11), labels={"openspec.ticket": "11"}, status="working")
    z = {}
    runde(dh, hc, z, T0)
    assert hc.runs() == [], "#13 waere bereit, der Platz ist aber durch #11 belegt"
    hc.beenden(fremd)
    runde(dh, hc, z, T0 + 60)
    assert hc.gestartet() == [f"{REPO}#11"]


def test_ac2_eigenes_label_belegt(umgebung):
    dh, hc, liste, _, home = umgebung
    liste.eintraege = [aufgabe(11), aufgabe(12, vorgaenger=[11])]
    hc.neu(cwd=str(home / "Developer" / REPO),
           labels={"openspec.dirigent_ticket": f"{REPO}#11"}, status="working")
    runde(dh, hc, {}, T0)
    assert hc.runs() == []


def test_ac2_gleiche_nummer_in_anderem_repo_belegt_nicht(umgebung):
    dh, hc, liste, _, home = umgebung
    liste.eintraege = [aufgabe(11)]
    hc.neu(cwd=str(home / "Developer" / "anderes"), labels={"openspec.ticket": "11"},
           status="working")
    runde(dh, hc, {}, T0)
    assert hc.gestartet() == [f"{REPO}#11"]


def test_ac2_beendetes_terminal_belegt_nicht(umgebung):
    dh, hc, liste, _, home = umgebung
    liste.eintraege = [aufgabe(11)]
    alt = hc.neu(cwd=repo_cwd(home, 11), labels={"openspec.ticket": "11"}, status="idle")
    hc.beenden(alt)
    runde(dh, hc, {}, T0)
    assert hc.gestartet() == [f"{REPO}#11"]


# --- AC-3: Sitzung ueberlebt das Programm, wird wiedergefunden -----------------------

def test_ac3_start_mit_outlive_parent(umgebung):
    dh, hc, liste, _, _ = umgebung
    runde(dh, hc, {}, T0)
    t = hc.terminals[hc.run_ids[0]]
    assert "--outlive-parent" in t["_optionen"]
    assert "--bg" in t["_optionen"]


def test_ac3_nach_neustart_kein_doppelter_start(umgebung):
    dh, hc, liste, _, _ = umgebung
    runde(dh, hc, {}, T0)
    erste = hc.run_ids[0]
    hc.status(erste, "working")
    # Neustart: Prozesszustand leer, die Sitzung lebt weiter
    runde(dh, hc, {}, T0 + 30)
    runde(dh, hc, {}, T0 + 90)
    assert hc.gestartet() == [f"{REPO}#11"]
    assert hc.kills() == []


def test_ac3_nach_neustart_wiedergefundene_sitzung_wird_abgeschlossen(umgebung):
    dh, hc, liste, _, _ = umgebung
    runde(dh, hc, {}, T0)
    erste = hc.run_ids[0]
    liste.schliessen(11)
    hc.jetzt = T0 + 300
    hc.status(erste, "idle", seit=120)
    z = {}
    runde(dh, hc, z, T0 + 300)
    runde(dh, hc, z, T0 + 330)
    assert erste in hc.kills()
    assert hc.gestartet() == [f"{REPO}#11", f"{REPO}#12"]


# --- AC-4: Verweigern, wenn der alte Dirigent oder ein anderes Terminal fuehrt -------

def test_ac4_frei_wenn_niemand_fuehrt(umgebung):
    dh, hc, *_ = umgebung
    assert dh.pruefen(REPO, EPIC, T0 + 60) is None


@pytest.mark.parametrize("schluessel", [f"epic:{REPO}#{EPIC}",
                                        f"kette:{REPO}#12>{REPO}#13"])
def test_ac4_alter_dirigent_im_lagebild(umgebung, schluessel):
    dh, hc, liste, dienst, _ = umgebung
    lagebild(dienst, vorhaben=[schluessel])
    grund = dh.pruefen(REPO, EPIC, T0 + 60)
    assert isinstance(grund, str) and grund.strip()
    assert "\n" not in grund.strip()


def test_ac4_kette_mit_gleicher_nummer_in_anderem_repo_stoert_nicht(umgebung):
    dh, hc, liste, dienst, _ = umgebung
    lagebild(dienst, vorhaben=["kette:anderes#11>anderes#12"])
    assert dh.pruefen(REPO, EPIC, T0 + 60) is None


def test_ac4_alter_dirigent_in_lokalen_auftraegen(umgebung):
    dh, hc, liste, dienst, _ = umgebung
    (dienst / "auftraege.json").write_text(json.dumps(
        [{"schluessel": f"epic:{REPO}#{EPIC}", "art": "epic", "repo": REPO}]), encoding="utf-8")
    assert dh.pruefen(REPO, EPIC, T0 + 60)


def test_ac4_lagebild_fehlt(umgebung):
    dh, hc, liste, dienst, _ = umgebung
    (dienst / "lagebild.json").unlink()
    assert dh.pruefen(REPO, EPIC, T0 + 60) is None, "#1154: ohne Lagebild gilt der alte als aus"


def test_ac4_lagebild_veraltet(umgebung):
    dh, hc, liste, dienst, _ = umgebung
    lagebild(dienst, zeitpunkt=T0 - 16 * 60)
    assert dh.pruefen(REPO, EPIC, T0) is None, "#1154: veraltetes Lagebild sperrt nicht"


@pytest.mark.parametrize("eigen,anderes,verweigert", [("t10", "t9", True), ("t9", "t10", False),
                                                       ("t9z", "t0a", True)])
def test_ac4_anderes_terminal_fuehrt_dasselbe_epic(umgebung, monkeypatch, eigen, anderes,
                                                   verweigert):
    """Bei zweien gewinnt die kleinere Terminalnummer, numerisch verglichen (t9 < t10)."""
    dh, hc, liste, dienst, _ = umgebung
    hc.neu(anderes, labels={"openspec.dirigent": f"{REPO}#{EPIC}"}, status="working")
    monkeypatch.setenv("HC_TERMINAL_ID", eigen)
    hc.neu(eigen, labels={"herdr.space": SPACE, "openspec.dirigent": f"{REPO}#{EPIC}"},
           status="working")
    assert bool(dh.pruefen(REPO, EPIC, T0 + 60)) is verweigert


def test_ac4_beendetes_terminal_fuehrt_nicht(umgebung):
    dh, hc, liste, dienst, _ = umgebung
    alt = hc.neu(labels={"openspec.dirigent": f"{REPO}#{EPIC}"}, status="idle")
    hc.beenden(alt)
    assert dh.pruefen(REPO, EPIC, T0 + 60) is None


def test_ac4_main_verweigert_und_startet_nichts(umgebung, capsys):
    dh, hc, liste, dienst, _ = umgebung
    lagebild(dienst, vorhaben=[f"epic:{REPO}#{EPIC}"])
    rc = dh.main([REPO, f"#{EPIC}"])
    assert rc != 0
    aus = capsys.readouterr()
    assert (aus.out + aus.err).strip()
    assert hc.runs() == []
    assert hc.kills() == []


def test_ac4_runde_startet_nichts_wenn_alter_dirigent_uebernimmt(umgebung):
    dh, hc, liste, dienst, _ = umgebung
    lagebild(dienst, vorhaben=[f"epic:{REPO}#{EPIC}"])
    runde(dh, hc, {}, T0 + 60)
    assert hc.runs() == []


# --- AC-5: Startfrist 3 Minuten, einmal neu, dann aufgeben ---------------------------

def test_ac5_stumme_sitzung_wird_nach_frist_neu_gestartet(umgebung):
    dh, hc, liste, _, _ = umgebung
    z = {}
    runde(dh, hc, z, T0)
    erste = hc.run_ids[0]
    runde(dh, hc, z, T0 + 120)  # Frist laeuft noch
    assert hc.kills() == [] and len(hc.runs()) == 1
    runde(dh, hc, z, T0 + 181)
    assert hc.kills() == [erste]
    assert hc.gestartet() == [f"{REPO}#11", f"{REPO}#11"]


def test_ac5_nach_zweitem_fehlstart_aufgeben_mit_einer_zeile(umgebung):
    dh, hc, liste, _, _ = umgebung
    liste.eintraege = [aufgabe(11)]
    z = {}
    runde(dh, hc, z, T0)
    runde(dh, hc, z, T0 + 181)
    zweite = hc.run_ids[1]
    meldungen = runde(dh, hc, z, T0 + 362)
    assert zweite in hc.kills()
    zeilen = [m for m in meldungen if "#11" in m]
    assert zeilen, meldungen
    assert all("\n" not in m.strip() for m in zeilen)
    for k in range(1, 4):
        runde(dh, hc, z, T0 + 362 + 60 * k)
    assert len(hc.runs()) == 2


def test_ac5_nach_aufgeben_weiter_mit_naechster_bereiter(umgebung):
    dh, hc, liste, _, _ = umgebung
    z = {}
    runde(dh, hc, z, T0)
    runde(dh, hc, z, T0 + 181)
    runde(dh, hc, z, T0 + 362)
    runde(dh, hc, z, T0 + 422)
    # #12 wartet auf #11 (aufgegeben, offen) -> naechste bereite ist #13
    assert hc.gestartet() == [f"{REPO}#11", f"{REPO}#11", f"{REPO}#13"]


def test_ac5_status_meldende_sitzung_bleibt(umgebung):
    dh, hc, liste, _, _ = umgebung
    z = {}
    runde(dh, hc, z, T0)
    erste = hc.run_ids[0]
    hc.jetzt = T0 + 30
    hc.status(erste, "working")
    runde(dh, hc, z, T0 + 400)
    assert hc.kills() == []
    assert len(hc.runs()) == 1


def test_ac5_workflow_label_genuegt(umgebung):
    dh, hc, liste, _, _ = umgebung
    z = {}
    runde(dh, hc, z, T0)
    erste = hc.run_ids[0]
    hc.terminals[erste]["labels"]["openspec.phase"] = "1/8"
    runde(dh, hc, z, T0 + 400)
    assert hc.kills() == []


# --- AC-6: fertige eigene Sitzungen beenden, fremde nie ------------------------------

def _laufend_geschlossen(dh, hc, liste, ruhe, state="idle"):
    z = {}
    runde(dh, hc, z, T0)
    erste = hc.run_ids[0]
    hc.jetzt = T0 + 20
    hc.status(erste, "working")
    runde(dh, hc, z, T0 + 20)
    liste.schliessen(11)
    hc.jetzt = T0 + 300
    hc.status(erste, state, seit=ruhe)
    runde(dh, hc, z, T0 + 300)
    return z, erste


@pytest.mark.parametrize("state", ["idle", "done"])
def test_ac6_ruhende_sitzung_zu_geschlossenem_issue_wird_beendet(umgebung, state):
    dh, hc, liste, _, _ = umgebung
    _, erste = _laufend_geschlossen(dh, hc, liste, ruhe=61, state=state)
    assert hc.kills() == [erste]


def test_ac6_kurz_ruhende_sitzung_bleibt(umgebung):
    dh, hc, liste, _, _ = umgebung
    _laufend_geschlossen(dh, hc, liste, ruhe=30)
    assert hc.kills() == []


def test_ac6_arbeitende_sitzung_zu_geschlossenem_issue_bleibt(umgebung):
    dh, hc, liste, _, _ = umgebung
    _laufend_geschlossen(dh, hc, liste, ruhe=600, state="working")
    assert hc.kills() == []
    assert len(hc.runs()) == 1, "arbeitende Sitzung haelt den Platz"


def test_ac6_offenes_issue_ruhende_sitzung_bleibt(umgebung):
    dh, hc, liste, _, _ = umgebung
    z = {}
    runde(dh, hc, z, T0)
    erste = hc.run_ids[0]
    hc.jetzt = T0 + 600
    hc.status(erste, "idle", seit=500)
    runde(dh, hc, z, T0 + 600)
    assert hc.kills() == []


def test_ac6_fremdes_terminal_wird_nie_beendet(umgebung):
    dh, hc, liste, _, home = umgebung
    liste.eintraege = [aufgabe(11, status="closed"), aufgabe(12)]
    fremd = hc.neu(cwd=repo_cwd(home, 11), labels={"openspec.ticket": "11"}, status="idle",
                   seit=3600)
    z = {}
    runde(dh, hc, z, T0)
    runde(dh, hc, z, T0 + 60)
    assert fremd not in hc.kills()
    assert hc.live(fremd)


def test_ac6_uebergabe_nachfolgerin_wird_uebernommen_und_beendet(umgebung):
    dh, hc, liste, _, home = umgebung
    z = {}
    runde(dh, hc, z, T0)
    erste = hc.run_ids[0]
    hc.jetzt = T0 + 20
    hc.status(erste, "working")
    runde(dh, hc, z, T0 + 20)
    # Uebergabe: Nachfolgerin startet mit Verweis auf die Vorgaengerin, die geht danach
    hc.jetzt = T0 + 100
    nach = hc.neu(cwd=repo_cwd(home, 11), labels={"openspec.ticket": "11"}, status="working",
                  argv=["/bin/zsh", "-lic", '"$@"', "/bin/zsh", "env",
                        f"OPENSPEC_HANDOFF_PREV_PANE={erste}", "claude", "weiter"])
    hc.beenden(erste)
    runde(dh, hc, z, T0 + 100)
    assert len(hc.runs()) == 1, "Nachfolgerin belegt die Aufgabe"
    assert hc.terminals[nach]["labels"].get("openspec.dirigent_ticket") == f"{REPO}#11"
    liste.schliessen(11)
    hc.jetzt = T0 + 400
    hc.status(nach, "done", seit=90)
    runde(dh, hc, z, T0 + 400)
    assert nach in hc.kills()


def test_ac6_abschluss_laeuft_ueber_fertig(umgebung, monkeypatch):
    """Wann eine Sitzung fertig ist, steht an genau einer Stelle (#1159)."""
    dh, hc, liste, _, _ = umgebung
    z = {}
    runde(dh, hc, z, T0)
    erste = hc.run_ids[0]
    hc.jetzt = T0 + 20
    hc.status(erste, "working")
    monkeypatch.setattr(dh, "fertig", lambda eintrag, info, jetzt: True)
    runde(dh, hc, z, T0 + 20)
    assert erste in hc.kills()


def test_ac6_fertig_regel(umgebung):
    dh, *_ = umgebung
    info = {"state": "live", "status": {"app": "claude-code", "state": "idle"},
            "status_ms": int((T0 - 60) * 1000)}
    assert dh.fertig(aufgabe(11, status="closed"), info, T0) is True
    assert dh.fertig(aufgabe(11, status="open"), info, T0) is False
    assert dh.fertig(aufgabe(11, status="closed"), dict(info, status_ms=int((T0 - 59) * 1000)),
                     T0) is False
    assert dh.fertig(aufgabe(11, status="closed"),
                     dict(info, status={"app": "claude-code", "state": "working"}), T0) is False


# --- AC-7: hc oder GitHub unlesbar -> nichts starten, nichts beenden -----------------

@pytest.mark.parametrize("befehl,art", [("ls", "kaputt"), ("ls", "muell"),
                                        ("get", "kaputt"), ("get", "muell")])
def test_ac7_hc_unlesbar_kein_start(umgebung, befehl, art):
    dh, hc, liste, _, _ = umgebung
    getattr(hc, art).add(befehl)
    runde(dh, hc, {}, T0)
    assert hc.runs() == []
    assert hc.kills() == []


@pytest.mark.parametrize("befehl", ["ls", "get"])
def test_ac7_hc_unlesbar_kein_beenden(umgebung, befehl):
    dh, hc, liste, _, _ = umgebung
    z = {}
    runde(dh, hc, z, T0)
    erste = hc.run_ids[0]
    liste.schliessen(11)
    hc.jetzt = T0 + 300
    hc.status(erste, "idle", seit=120)
    hc.kaputt.add(befehl)
    runde(dh, hc, z, T0 + 300)  # waere ohne Stoerung Abschluss + Start von #12
    assert hc.kills() == []
    assert len(hc.runs()) == 1


def test_ac7_hc_unlesbar_keine_startfrist_beenden(umgebung):
    dh, hc, liste, _, _ = umgebung
    z = {}
    runde(dh, hc, z, T0)
    hc.kaputt.add("get")
    runde(dh, hc, z, T0 + 400)
    assert hc.kills() == []
    assert len(hc.runs()) == 1


def test_ac7_github_unlesbar_nichts_tun(umgebung):
    dh, hc, liste, _, _ = umgebung
    z = {}
    runde(dh, hc, z, T0)
    erste = hc.run_ids[0]
    hc.jetzt = T0 + 300
    hc.status(erste, "idle", seit=120)
    liste.kaputt = True
    runde(dh, hc, z, T0 + 300)
    assert hc.kills() == []
    assert len(hc.runs()) == 1


def test_ac7_github_unlesbar_von_anfang_an(umgebung):
    dh, hc, liste, _, _ = umgebung
    liste.kaputt = True
    meldungen = runde(dh, hc, {}, T0)
    assert hc.runs() == [] and hc.kills() == []
    assert isinstance(meldungen, list)


def test_main_endet_bei_erledigtem_epic_mit_einer_zeile(umgebung, capsys, monkeypatch):
    dh, hc, liste, _, _ = umgebung
    liste.eintraege = [aufgabe(11, status="closed"), aufgabe(12, status="closed")]
    monkeypatch.setattr(dh, "_warten", lambda *a: pytest.fail("darf nicht warten"))
    assert dh.main([REPO, f"#{EPIC}"]) == 0
    zeilen = [z for z in capsys.readouterr().out.splitlines() if z.strip()]
    assert len(zeilen) == 1 and f"#{EPIC}" in zeilen[0]
    assert ["label", EIGEN, f"openspec.dirigent={REPO}#{EPIC}"] in hc.aufrufe
    assert "openspec.dirigent" not in hc.terminals[EIGEN]["labels"], "Label beim Ende entfernen"
    assert hc.runs() == []


@pytest.mark.parametrize("abbruch", ["interrupt", "sigterm", "sighup"])
def test_f005_label_wird_bei_abbruch_entfernt(umgebung, monkeypatch, abbruch):
    import os
    import signal
    dh, hc, liste, _, _ = umgebung

    def warten(*a):
        assert hc.terminals[EIGEN]["labels"].get("openspec.dirigent") == f"{REPO}#{EPIC}"
        if abbruch == "interrupt":
            raise KeyboardInterrupt
        os.kill(os.getpid(), signal.SIGTERM if abbruch == "sigterm" else signal.SIGHUP)

    monkeypatch.setattr(dh, "_warten", warten)
    monkeypatch.setattr(dh.time, "time", lambda: T0 + 30)
    with pytest.raises((KeyboardInterrupt, SystemExit)):
        dh.main([REPO, f"#{EPIC}"])
    # #1255: nur Strg-C räumt ab; bei SIGTERM/SIGHUP bleibt das Label als Ausfall-Spur stehen
    if abbruch == "interrupt":
        assert "openspec.dirigent" not in hc.terminals[EIGEN]["labels"]
    else:
        assert hc.terminals[EIGEN]["labels"].get("openspec.dirigent") == f"{REPO}#{EPIC}"


def test_f005_label_ohne_laufendes_programm_fuehrt_nicht(umgebung, monkeypatch):
    dh, hc, liste, _, _ = umgebung
    hc.neu("t9", labels={"openspec.dirigent": f"{REPO}#{EPIC}"}, status="idle",
           foreground={"argv": ["/bin/zsh", "-l"], "cwd": "/"})
    monkeypatch.setenv("HC_TERMINAL_ID", "t10")
    hc.neu("t10", labels={"herdr.space": SPACE}, status="working")
    assert dh.pruefen(REPO, EPIC, T0 + 60) is None
    hc.terminals["t9"]["foreground"] = {"argv": ["python3", "/x/core/hooks/dirigent_herdr.py",
                                                 REPO, f"#{EPIC}"], "cwd": "/"}
    assert dh.pruefen(REPO, EPIC, T0 + 60)


# --- Gegenpruefung F001-F007 --------------------------------------------------------

def test_f001_verschwindende_sitzung_zaehlt_als_fehlstart(umgebung):
    dh, hc, liste, _, _ = umgebung
    z = {}
    runde(dh, hc, z, T0)
    hc.beenden(hc.run_ids[0])
    runde(dh, hc, z, T0 + 60)
    hc.beenden(hc.run_ids[1])
    meldungen = runde(dh, hc, z, T0 + 120)
    assert hc.gestartet() == [f"{REPO}#11", f"{REPO}#11", f"{REPO}#13"]
    assert [m for m in meldungen if "#11" in m]


def test_f001_gescheiterter_run_zaehlt_als_start(umgebung):
    dh, hc, liste, _, _ = umgebung
    liste.eintraege = [aufgabe(11)]
    hc.run_fehler = True
    z = {}
    for k in range(5):
        runde(dh, hc, z, T0 + 60 * k)
    assert len(hc.runs()) == 2


def test_f002_belegung_ueber_foreground_cwd(umgebung):
    dh, hc, liste, _, home = umgebung
    liste.eintraege = [aufgabe(11)]
    hc.neu(cwd=str(home), labels={"openspec.ticket": "11"}, status="working",
           foreground={"argv": ["claude"], "cwd": repo_cwd(home, 11)})
    runde(dh, hc, {}, T0)
    assert hc.runs() == []


def _mit_nachfolgerin(dh, hc, home, cwd, ticket):
    z = {}
    runde(dh, hc, z, T0)
    erste = hc.run_ids[0]
    hc.jetzt = T0 + 20
    hc.status(erste, "working")
    nach = hc.neu(cwd=cwd, labels={"openspec.ticket": ticket}, status="working",
                  argv=["env", f"OPENSPEC_HANDOFF_PREV_PANE={erste}", "claude", "weiter"])
    hc.beenden(erste)
    runde(dh, hc, z, T0 + 20)
    return z, nach


def test_f003_nachfolgerin_mit_anderer_aufgabe_wird_nicht_uebernommen(umgebung):
    dh, hc, liste, _, home = umgebung
    _, nach = _mit_nachfolgerin(dh, hc, home, repo_cwd(home, 13), "13")
    assert "openspec.dirigent_ticket" not in hc.terminals[nach]["labels"]
    # #13 fremd belegt und bereit -> Platz belegt, nichts starten
    assert len(hc.runs()) == 1


def test_f003_nachfolgerin_in_anderem_repo_wird_nicht_uebernommen(umgebung):
    dh, hc, liste, _, home = umgebung
    _, nach = _mit_nachfolgerin(dh, hc, home, str(home / "Developer" / "anderes"), "11")
    assert "openspec.dirigent_ticket" not in hc.terminals[nach]["labels"]


def test_f007_vorhaben_kein_liste_verweigert(umgebung):
    dh, hc, liste, dienst, _ = umgebung
    (dienst / "lagebild.json").write_text(json.dumps(
        {"zeitpunkt": T0, "vorhaben": {f"epic:{REPO}#{EPIC}": {}}}), encoding="utf-8")
    assert dh.pruefen(REPO, EPIC, T0 + 60)


def _ersatz_events(tmp_path, nachher):
    skript = tmp_path / "hc"
    skript.write_text("#!/bin/sh\n"
                      "echo '{\"channel\":null,\"seq\":1,\"terminals\":[]}'\n"
                      "echo '{\"jsonrpc\":\"2.0\",\"method\":\"heartbeat\",\"params\":{\"seq\":2}}'\n"
                      + nachher + "sleep 30\n")
    skript.chmod(0o755)
    return str(skript)


@pytest.mark.parametrize("nachher,mindestens,hoechstens", [
    ("", 1.4, 5.0),
    ("sleep 0.3; echo '{\"method\":\"terminal.changed\",\"params\":{}}'\n", 0.2, 1.2)])
def test_f004_warten_ueberspringt_iststand_und_heartbeat(umgebung, tmp_path, monkeypatch,
                                                         nachher, mindestens, hoechstens):
    import time
    dh, *_ = umgebung
    monkeypatch.delenv("HC_TERMINAL_SOCKET", raising=False)
    monkeypatch.setattr(dh.herdr_env, "hc_binary", lambda: _ersatz_events(tmp_path, nachher))
    monkeypatch.setattr(dh, "TAKT_S", 1.5)
    monkeypatch.setattr(dh, "TAKT_MIN_S", 0)
    t = time.monotonic()
    dh._warten(REPO, EPIC)
    dauer = time.monotonic() - t
    assert mindestens <= dauer <= hoechstens, dauer


def test_main_wartet_zwischen_runden(umgebung, monkeypatch):
    dh, hc, liste, _, _ = umgebung
    liste.eintraege = [aufgabe(11)]
    runden = []

    def warten(*a):
        runden.append(len(hc.runs()))
        liste.schliessen(11)
        for adr in hc.run_ids:
            hc.beenden(adr)
        if len(runden) > 3:
            pytest.fail("endet nicht")

    monkeypatch.setattr(dh, "_warten", warten)
    monkeypatch.setattr(dh.time, "time", lambda: T0 + 30)
    assert dh.main([REPO, f"#{EPIC}"]) == 0
    assert runden == [1]
