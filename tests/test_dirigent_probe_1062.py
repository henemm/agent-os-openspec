"""#1062: Probelauf `dirigent.py probe <Repo> '#<Epic>'` (Epic #1060).

Spec: docs/specs/modules/dirigent_probe.md (AC-1 bis AC-14).

Vertraege, die diese Tests festlegen:
- `dirigent.main(["dirigent.py", "probe", <Repo>, "#<Epic>"])` leitet an den Probelauf
  (`core/hooks/dirigent_probe.py`) weiter; Rueckgabe = Exit-Code, Text auf der
  Standardausgabe (Wortlaut aus Abschnitt 5 der Spec). Der Probelauf nimmt die Zeit selbst
  (`time.time()`); die Tests rechnen deshalb mit der echten Uhr.
- Der Probelauf holt das Soll ueber `dirigent_dienst.epic_soll`, das Ist ueber
  `dirigent_dienst.ist_sammeln(..., nur_lesen=True)` (darunter `dirigent._ist` und
  `lage_uebersicht`) und plant ueber `dirigent.plan` (zur Laufzeit am Modul nachgeschlagen).
- Handeln ist verboten: `herdr_bridge.start_session_remote`, `close_pane_workspace`,
  `prompt_pane`, `dirigent_dienst.issue_kommentar` und `dirigent_dienst._ausfuehren` sind
  Attrappen, die jeden Aufruf zaehlen und scheitern.

Alles mit erfundenen Daten (Repo "demo", Rechner "alpha", "beta", ...); HOME, Dirigent-Ordner
und Repo liegen unter `tmp_path`; kein echtes herdr, gh, ssh oder Netz.
"""

import copy
import fcntl
import inspect
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
DIRIGENT_PY = HOOKS_DIR / "dirigent.py"
sys.path.insert(0, str(HOOKS_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent  # noqa: E402
import dirigent_dienst  # noqa: E402

from test_dirigent_dienst_895 import _protokoll  # noqa: E402
from test_dirigent_stand_936 import _welt  # noqa: E402

ECHTER_PLAN = dirigent.plan
ECHTES_IST_SAMMELN = dirigent_dienst.ist_sammeln
ECHTES_AUSFUEHREN = dirigent_dienst._ausfuehren
ECHTES_IST = dirigent._ist

REPO = "demo"
EPIC = 85
HINWEIS = ("Nichts wurde ausgeführt oder geändert. Nicht gezeigt werden: Abnahmen, die "
           "Epic-Abnahme, der Abschluss, Fragesitzungen bei Störungen, das Schließen von "
           "Fenstern ohne Kennung und die Wirkung anderer Aufträge.")
FOLGT = "(folgt in einem der nächsten Läufe, sobald ein Platz frei ist)"
ZWEI_RECHNER = {"alpha": {"plaetze": 2, "zugang": "lokal"},
                "beta": {"plaetze": 2, "ssh": "beta"}}
ALT_NS = 1_600_000_000 * 10**9
_START_RE = re.compile(r"^  würde #(\d+) auf (.+) starten$")


# --- Attrappen-Welt ---------------------------------------------------------

def _iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat()


def _teil(n, status="open", **extra):
    return dict({"n": n, "status": status, "labels": [], "pr_offen": False, "grund": None,
                 "vorgaenger": []}, **extra)


def _agent(pane, n=None, status="working", repo=REPO, label=None, **tokens):
    """herdr-Agent; `n` = Token `issue`, `label` = Name des Bereichs."""
    tok = dict(tokens)
    if n is not None:
        tok["issue"] = str(n)
    a = {"agent_status": status, "pane_id": pane, "cwd": f"~/{repo}", "tokens": tok,
         "workspace_id": f"ws-{pane}"}
    if label:
        a["_label"] = label
    return a


class Welt:
    """Dirigent-Ordner, Repo, HOME, Rechnerdatei, herdr-Sitzungen und gh als Attrappen."""

    def __init__(self, basis, monkeypatch, soll, rechner=None):
        import dirigent_rechner
        import herdr_bridge
        import lage_uebersicht as lu
        basis.mkdir(parents=True, exist_ok=True)
        self.home = basis / "home"
        self.home.mkdir()
        monkeypatch.setenv("HOME", str(self.home))
        monkeypatch.setenv("PATH", "/usr/bin:/bin")  # kein gh im Suchpfad
        dd, ordner, *_ = _welt(basis, monkeypatch)
        self.dd, self.ordner, self.mp, self.lu = dd, ordner, monkeypatch, lu
        monkeypatch.setattr(dirigent, "plan", ECHTER_PLAN)
        monkeypatch.setattr(dd, "ist_sammeln", ECHTES_IST_SAMMELN)
        monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", "alpha")
        monkeypatch.delenv("HERDR_PANE_ID", raising=False)
        monkeypatch.setattr(dd, "eigener_rechner", lambda: "alpha")
        self.repos = basis / "repos"
        self.repo = self.repos / REPO
        self.repo.mkdir(parents=True)
        monkeypatch.setattr(dd, "repo_ordner", lambda repo: str(self.repos / repo))
        self.soll = list(soll)
        monkeypatch.setattr(dd, "epic_soll", self._epic_soll)
        self.cfg = {}
        self.rechner(rechner or ZWEI_RECHNER)
        self.fenster, self.weg, self.claims, self.kapazitaet = {}, set(), set(), None
        monkeypatch.setattr(lu, "_binary", lambda: "herdr")
        monkeypatch.setattr(lu, "_machines", lambda: [])
        monkeypatch.setattr(lu, "_herdr_agents", self._agents)
        monkeypatch.setattr(lu, "_github_info", lambda numbers, cwd: ({}, set(self.claims)))
        monkeypatch.setattr(lu, "bildschirm", lambda *a, **k: None)
        monkeypatch.setattr(herdr_bridge, "pane_lesen", lambda *a, **k: None)
        monkeypatch.setattr(herdr_bridge, "kein_agent", lambda *a, **k: False)
        monkeypatch.setattr(dirigent_rechner, "maschinen_text", self._maschinen)
        monkeypatch.setattr(dirigent_rechner, "kapazitaet_holen",
                            lambda lauf=None: copy.deepcopy(self.kapazitaet))
        monkeypatch.setattr(dirigent, "_tabelle_text", lambda: None)
        self.handlungen, self.starts = [], []
        for name in ("start_session_remote", "close_pane_workspace", "prompt_pane"):
            monkeypatch.setattr(herdr_bridge, name, self._verboten(name))
        monkeypatch.setattr(dd, "issue_kommentar", self._verboten("issue_kommentar"))
        monkeypatch.setattr(dd, "_ausfuehren", self._verboten("_ausfuehren"))
        echt = subprocess.run

        def waechter(argv, *a, **k):
            erstes = argv[0] if isinstance(argv, (list, tuple)) else str(argv).split()[0]
            if os.path.basename(str(erstes)) in ("gh", "ssh"):
                raise RuntimeError(f"Test: {erstes} ist gesperrt")
            return echt(argv, *a, **k)
        monkeypatch.setattr(subprocess, "run", waechter)

    # Einstellungen
    def rechner(self, cfg):
        self.cfg = dict(cfg)
        self.ordner.mkdir(parents=True, exist_ok=True)
        (self.ordner / "rechner.json").write_text(json.dumps(cfg), encoding="utf-8")

    def sitzung(self, rechner, *agents):
        self.fenster.setdefault(rechner, []).extend(agents)

    def datei(self, name, daten):
        self.ordner.mkdir(parents=True, exist_ok=True)
        (self.ordner / name).write_text(json.dumps(daten), encoding="utf-8")

    def seit(self, daten):
        pfad = self.repo / ".claude" / "auftrag" / "dirigent-seit.state"
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(json.dumps(daten), encoding="utf-8")
        return pfad

    def dienst_erlauben(self):
        """Fuer den Vergleich mit dem Dienstlauf: Starts gelingen und werden gezaehlt."""
        import herdr_bridge

        def start(prompt, cwd, label, machine, model=None, info=None, track=True):
            self.starts.append((label, machine))
            return True, "ok"
        self.mp.setattr(herdr_bridge, "start_session_remote", start)
        self.mp.setattr(herdr_bridge, "close_pane_workspace", lambda *a, **k: (True, "ok"))
        self.mp.setattr(herdr_bridge, "prompt_pane", lambda *a, **k: (True, "ok"))
        self.mp.setattr(self.dd, "issue_kommentar", lambda *a, **k: (True, "ok"))
        self.mp.setattr(self.dd, "_ausfuehren", ECHTES_AUSFUEHREN)

    # Attrappen
    def _epic_soll(self, repo, epic):
        assert (repo, int(epic)) == (REPO, EPIC)
        return copy.deepcopy(self.soll)

    def _agents(self, binary, machine):
        import lage_uebersicht as lu
        m = machine or "alpha"
        if m in self.weg:
            raise RuntimeError(f"{m} nicht erreichbar")
        agents = self.fenster.get(m, [])
        labels = {a["workspace_id"]: a["_label"] for a in agents if a.get("_label")}
        text = json.dumps({"result": {"agents": [{k: v for k, v in a.items() if k != "_label"}
                                                 for a in agents]}})
        return lu.parse_agents(text, m, labels=labels)

    def _maschinen(self):
        return "".join(f"x\t{r}\t-\t-\tenabled\n" for r in self.cfg)

    def _verboten(self, name):
        def aufruf(*a, **k):
            self.handlungen.append(name)
            raise AssertionError(f"Probelauf darf {name} nicht aufrufen")
        return aufruf


def _probe(capsys, *args):
    """`dirigent.py probe ...` im Prozess; (Exit, stdout, stderr)."""
    args = args or (REPO, f"#{EPIC}")
    code = dirigent.main(["dirigent.py", "probe", *args])
    erfasst = capsys.readouterr()
    return code, erfasst.out, erfasst.err


def _abschnitt(out, titel):
    zeilen = out.splitlines()
    assert titel in zeilen, f"Abschnitt {titel!r} fehlt:\n{out}"
    i, rest = zeilen.index(titel) + 1, []
    while i < len(zeilen) and zeilen[i].startswith("  "):
        rest.append(zeilen[i])
        i += 1
    return rest


def _starts(out):
    return sorted((int(m.group(1)), m.group(2))
                  for m in map(_START_RE.match, _abschnitt(out, "Geplant im nächsten Lauf")) if m)


def _altern(*wurzeln):
    """Aenderungszeiten zuruecksetzen, damit jedes Neuschreiben auffaellt."""
    for w in wurzeln:
        if not w.exists():
            continue
        for p in sorted(w.rglob("*"), key=lambda x: len(x.parts), reverse=True):
            os.utime(p, ns=(ALT_NS, ALT_NS), follow_symlinks=False)
        os.utime(w, ns=(ALT_NS, ALT_NS))


def _abbild(*wurzeln):
    """Dateibaum (auch versteckte Dateien und Ordner): Pfad -> (Inhalt, Aenderungszeit)."""
    out = {}
    for w in wurzeln:
        if not w.exists():
            out[str(w)] = None
            continue
        for p in [w] + sorted(w.rglob("*")):
            st = p.lstat()
            out[str(p)] = (None if p.is_dir() else p.read_bytes(), st.st_mtime_ns)
    return out


def _lage_voll(w, jetzt):
    """Lage, in der der Dienst starten, schliessen, anstossen, wecken und melden wuerde."""
    w.soll = [_teil(86, "closed"), _teil(87), _teil(88), _teil(89), _teil(90)]
    w.sitzung("alpha",
              _agent("p86", 86, "working"),                                  # schliessen
              _agent("p87", 87, "idle", next="/50-implement"),               # anstossen
              _agent("p88", 88, "idle", wartet="Freigabe",
                     wartet_bis=_iso(jetzt - 600)),                          # wecken
              _agent("p89", 89, "blocked"))                                  # melden_wartet
    alt = jetzt - 1200
    w.seit({"alpha|p87": ["arbeitet", None, alt, "idle|/50-implement", alt, "|", "87",
                          "ruht"]})


# --- AC-1 / AC-2: schreibfrei -------------------------------------------------

def test_ac1_kein_schreiben(tmp_path, monkeypatch, capsys):
    jetzt = time.time()
    w = Welt(tmp_path, monkeypatch, [])
    _lage_voll(w, jetzt)
    w.dd.auftrag_add(REPO, [f"#{EPIC}"])
    w.datei("zustand.json", {"angestossen": {"alpha|p86": {"next": "/x", "ts": jetzt - 100}},
                             "gestartet": {}})
    w.datei("fehlstart.json", {"demo#90": {"repo": REPO, "n": 90, "rechner": "alpha",
                                           "pane": "pz", "ts": jetzt - 2 * 86400}})
    w.datei("wiederholungen.json", {})
    (w.ordner / ".versteckt").write_text("x")
    _altern(w.ordner, w.repo)
    vorher = _abbild(w.ordner, w.repo)
    code, out, _err = _probe(capsys)
    assert code == 0, out
    assert out.splitlines()[0] == f"Probelauf für {REPO} #{EPIC}"
    assert _abbild(w.ordner, w.repo) == vorher


def test_ac2_ordner_wird_nicht_angelegt(tmp_path, monkeypatch, capsys):
    w = Welt(tmp_path, monkeypatch, [_teil(86)])
    fehlt = tmp_path / "fehlt"
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(fehlt))
    home_vorher = _abbild(w.home)
    code, out, _err = _probe(capsys)
    assert code == 0, out
    assert out.splitlines()[0] == f"Probelauf für {REPO} #{EPIC}"
    assert not fehlt.exists()
    assert _abbild(w.home) == home_vorher


# --- AC-3 / AC-4: nichts ausfuehren, dieselbe Entscheidung -------------------

def test_ac3_nichts_wird_ausgefuehrt(tmp_path, monkeypatch, capsys):
    jetzt = time.time()
    w = Welt(tmp_path, monkeypatch, [])
    _lage_voll(w, jetzt)
    code, out, _err = _probe(capsys)
    assert w.handlungen == []
    assert code == 0, out
    geplant = _abschnitt(out, "Geplant im nächsten Lauf")
    assert "  würde #90 auf alpha starten" in geplant
    assert "  würde das Fenster von #86 auf alpha schließen (Aufgabe erledigt)" in geplant
    assert "  würde die ruhende Sitzung zu #87 auf alpha anstoßen" in geplant
    assert any(z.startswith("  würde die Sitzung zu #88 auf alpha wecken (Frist ")
               for z in geplant), geplant
    assert "  würde melden: Sitzung zu #89 auf alpha wartet auf dich" in geplant


def _fall_fehlstart(w, jetzt):
    w.soll = [_teil(86), _teil(87)]
    w.datei("fehlstart.json", {"demo#86": {"repo": REPO, "n": 86, "rechner": "alpha",
                                           "pane": "pf", "ts": jetzt - 7200, "fehl": 2,
                                           "gesperrt": True}})
    return lambda starts: all(n != 86 for n, _r in starts)


def _fall_ort(w, jetzt):
    w.soll = [_teil(86, labels=["ort:beta"]), _teil(87)]
    return lambda starts: (86, "beta") in starts


def _fall_voll(w, jetzt):
    w.rechner({"alpha": {"plaetze": 1, "zugang": "lokal"}, "beta": {"plaetze": 1, "ssh": "b"}})
    w.sitzung("alpha", _agent("po", 5, "working", repo="anderes"))
    w.soll = [_teil(86), _teil(87)]
    return lambda starts: all(r != "alpha" for _n, r in starts)


def _fall_auslastung(w, jetzt):
    w.kapazitaet = {"alpha": {"erreichbar": True, "load": 9.0, "kerne": 4},
                    "beta": {"erreichbar": True, "load": 0.5, "kerne": 4}}
    w.soll = [_teil(86), _teil(87)]
    return lambda starts: all(r != "alpha" for _n, r in starts)


@pytest.mark.parametrize("fall", [_fall_fehlstart, _fall_ort, _fall_voll, _fall_auslastung],
                         ids=["fehlstart", "ort", "voller-rechner", "auslastung"])
def test_ac4_gleiche_startentscheidung_wie_dienstlauf(tmp_path, monkeypatch, capsys, fall):
    w = Welt(tmp_path, monkeypatch, [])
    pruefung = fall(w, time.time())
    code, out, _err = _probe(capsys)
    assert code == 0, out
    probe = _starts(out)
    w.dienst_erlauben()
    w.dd.auftrag_add(REPO, [f"#{EPIC}"])
    w.dd.run(jetzt=time.time())
    dienst = sorted((int(label[1:]), machine or "alpha") for label, machine in w.starts
                    if re.fullmatch(r"#\d+", str(label)))
    assert probe == dienst, out
    assert probe and pruefung(probe), probe


# --- AC-5 / AC-6: Abschnitte, Zustaende, nachrueckende Aufgaben ---------------

def test_ac5_abschnitte_und_zustaende(tmp_path, monkeypatch, capsys):
    w = Welt(tmp_path / "eins", monkeypatch, [
        _teil(86), _teil(87), _teil(88, "closed"), _teil(89, labels=["status:deferred"]),
        _teil(90, vorgaenger=[86]), _teil(91, pr_offen=True), _teil(92)])
    w.rechner({"alpha": {"plaetze": 3, "zugang": "lokal"}, "beta": {"plaetze": 1, "ssh": "b"},
               "gamma": {"plaetze": 2, "ssh": "g"}, "delta": {"plaetze": 2, "ssh": "d"}})
    w.sitzung("alpha", _agent("p87", 87, "working"),
              _agent("px", None, "idle", label="Fundament #92"))
    w.sitzung("beta", _agent("pb", 5, "working", repo="anderes"))
    w.weg = {"delta"}
    w.kapazitaet = {"gamma": {"erreichbar": True, "load": 9.0, "kerne": 4}}
    code, out, _err = _probe(capsys)
    assert code == 0, out
    zeilen = out.splitlines()
    assert zeilen[0] == f"Probelauf für {REPO} #{EPIC}" and zeilen[1] == ""
    titel = ["Aufgaben", "Erkannte Sitzungen", "Plätze", "Geplant im nächsten Lauf"]
    assert [zeilen.index(t) for t in titel] == sorted(zeilen.index(t) for t in titel)
    aufgaben = _abschnitt(out, "Aufgaben")
    for zeile in ("  #86  offen", "  #87  in Arbeit", "  #88  erledigt", "  #89  zurückgestellt",
                  "  #90  wartet auf Vorgänger", "  #91  offener PR"):
        assert zeile in aufgaben, aufgaben
    sitzungen = _abschnitt(out, "Erkannte Sitzungen")
    assert "  #87 auf alpha: arbeitet" in sitzungen
    assert ("  Fenster px auf alpha ohne Kennung (gehört offenbar zu #92): ruht"
            in sitzungen), sitzungen
    plaetze = _abschnitt(out, "Plätze")
    for zeile in ("  alpha: 2 von 3 frei", "  beta: 0 von 1 frei",
                  "  gamma: gesperrt (Auslastung zu hoch)", "  delta: nicht erreichbar"):
        assert zeile in plaetze, plaetze
    geplant = _abschnitt(out, "Geplant im nächsten Lauf")
    assert "  würde #86 auf alpha starten" in geplant
    assert "  würde melden: Rechner delta ist nicht erreichbar" in geplant

    Welt(tmp_path / "zwei", monkeypatch, [_teil(86, "closed")],
         rechner={"alpha": {"plaetze": 2, "zugang": "lokal"}})
    code, out, _err = _probe(capsys)
    assert code == 0, out
    assert _abschnitt(out, "Geplant im nächsten Lauf") == ["  keine"]
    assert _abschnitt(out, "Erkannte Sitzungen") == ["  keine"]


def test_ac6_nachrueckende_aufgaben(tmp_path, monkeypatch, capsys):
    allein = {"alpha": {"plaetze": 3, "zugang": "lokal"}}
    Welt(tmp_path / "drei", monkeypatch, [_teil(86), _teil(87), _teil(88)], rechner=allein)
    code, out, _err = _probe(capsys)
    assert code == 0, out
    geplant = _abschnitt(out, "Geplant im nächsten Lauf")
    assert [z for z in geplant if _START_RE.match(z)] == ["  würde #86 auf alpha starten"]
    assert _abschnitt(out, "Danach an der Reihe") == [f"  #87 {FOLGT}", f"  #88 {FOLGT}"]

    w = Welt(tmp_path / "voll", monkeypatch, [_teil(86)],
             rechner={"alpha": {"plaetze": 1, "zugang": "lokal"}})
    w.sitzung("alpha", _agent("po", 5, "working", repo="anderes"))
    code, out, _err = _probe(capsys)
    assert code == 0, out
    assert not [z for z in _abschnitt(out, "Geplant im nächsten Lauf") if "#86" in z]
    assert _abschnitt(out, "Danach an der Reihe") == [f"  #86 {FOLGT}"]

    Welt(tmp_path / "keine", monkeypatch, [_teil(86, "closed")], rechner=allein)
    code, out, _err = _probe(capsys)
    assert code == 0, out
    assert "Geplant im nächsten Lauf" in out.splitlines()
    assert "Danach an der Reihe" not in out.splitlines()


# --- AC-7 / AC-8: Sperren, ohne Auftrag ---------------------------------------

def test_ac7_gesperrte_starts_mit_grund(tmp_path, monkeypatch, capsys):
    jetzt = time.time()
    w = Welt(tmp_path, monkeypatch, [_teil(86), _teil(87), _teil(88)])
    w.datei("fehlstart.json", {"demo#86": {"repo": REPO, "n": 86, "rechner": "alpha",
                                           "pane": "pf", "ts": jetzt - 7200, "fehl": 2,
                                           "gesperrt": True}})
    w.datei("wiederholungen.json", {"starten|demo#87": {
        "anzahl": 2, "beginn": jetzt - 600, "zuletzt": jetzt - 60,
        "aktion": {"art": "starten", "issue": 87, "repo": REPO, "rechner": "alpha"}}})
    _altern(w.ordner)
    vorher = _abbild(w.ordner / "fehlstart.json", w.ordner / "wiederholungen.json")
    code, out, _err = _probe(capsys)
    assert code == 0, out
    geplant = _abschnitt(out, "Geplant im nächsten Lauf")
    assert "  würde #86 nicht starten (zwei Fehlstarts, Start gesperrt)" in geplant
    assert ("  würde #87 nicht starten (zu viele Starts kurz hintereinander, Start gesperrt)"
            in geplant), geplant
    assert not [n for n, _r in _starts(out) if n in (86, 87)]
    assert "  #86  gesperrt nach zwei Fehlstarts" in _abschnitt(out, "Aufgaben")
    assert _abbild(w.ordner / "fehlstart.json", w.ordner / "wiederholungen.json") == vorher


def test_ac8_ohne_auftrag_und_bei_laufendem_dienst(tmp_path, monkeypatch, capsys):
    w = Welt(tmp_path, monkeypatch, [_teil(86), _teil(87)])
    assert not (w.ordner / "auftraege.json").exists()
    code, out, _err = _probe(capsys)
    assert code == 0, out
    assert out.splitlines()[0] == f"Probelauf für {REPO} #{EPIC}"
    assert "  #86  offen" in _abschnitt(out, "Aufgaben")
    assert "  würde #86 auf alpha starten" in _abschnitt(out, "Geplant im nächsten Lauf")
    assert not (w.ordner / "auftraege.json").exists()

    w.dd.auftrag_add(REPO, [f"#{EPIC}"])
    auftraege = (w.ordner / "auftraege.json").read_bytes()
    with open(w.ordner / "dirigent.lock", "a") as sperre:
        fcntl.flock(sperre, fcntl.LOCK_EX | fcntl.LOCK_NB)
        code, out, _err = _probe(capsys)
    assert code == 0, out
    assert "läuft schon" not in out
    assert "  würde #86 auf alpha starten" in _abschnitt(out, "Geplant im nächsten Lauf")
    assert (w.ordner / "auftraege.json").read_bytes() == auftraege


# --- AC-9: Fehlerfaelle -------------------------------------------------------

def _cli_fehler(tmp_path, args):
    """Falsche Argumente ueber die echte Kommandozeile: Exit 1, Hilfezeile, nichts geschrieben."""
    home = tmp_path / "home"
    home.mkdir()
    fehlt = tmp_path / "fehlt"
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "OPENSPEC_DIRIGENT_DIR": str(fehlt),
           "HERDR_BIN_PATH": "", "OPENSPEC_KAPAZITAET": "0", "OPENSPEC_DIRIGENT_RECHNER": "alpha",
           "OPENSPEC_DIRIGENT_MELDEN": os.environ.get("OPENSPEC_DIRIGENT_MELDEN", "")}
    r = subprocess.run([sys.executable, str(DIRIGENT_PY), "probe", *args], capture_output=True,
                       text=True, env=env, cwd=str(tmp_path), timeout=60)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "Traceback" not in r.stdout + r.stderr
    assert "probe" in r.stdout + r.stderr  # Hilfezeile nennt die Form
    assert not fehlt.exists()
    assert list(home.iterdir()) == []


def _lage_fehler(tmp_path, monkeypatch, capsys, fall):
    """Soll-, Ist- oder Rechnerdatei-Fehler: Exit 1, eine Zeile ohne Rohtext, nichts geschrieben."""
    w = Welt(tmp_path, monkeypatch, [_teil(86)])
    w.datei("zustand.json", {})
    w.seit({})
    roh = "rohtext-" + fall

    def kaputt(*a, **k):
        raise RuntimeError(f"HTTP 502 {roh}")
    if fall == "rechnerdatei":
        (w.ordner / "rechner.json").write_text("{kaputt", encoding="utf-8")
        roh = None
    else:
        monkeypatch.setattr(w.dd, {"soll": "epic_soll", "ist": "ist_sammeln"}[fall], kaputt)
    _altern(w.ordner, w.repo)
    vorher = _abbild(w.ordner, w.repo)
    code, out, err = _probe(capsys)
    assert code == 1, out
    zeilen = [z for z in out.splitlines() if z.strip()]
    assert len(zeilen) == 1 and zeilen[0].startswith("Probelauf nicht möglich: "), out
    assert "Traceback" not in out + err
    if roh:
        assert roh not in out
    assert not (w.ordner / "dirigent.log").exists()
    assert _abbild(w.ordner, w.repo) == vorher


@pytest.mark.parametrize("fall", [[], [REPO], [REPO, "#85", "#86"], [REPO, "#85", "anderes#86"],
                                  [REPO, "anderes#85"], [REPO, "85"],
                                  "soll", "ist", "rechnerdatei"],
                         ids=["keines", "nur-repo", "zwei-epics", "kette", "kettenglied",
                              "ohne-raute", "soll-fehler", "ist-fehler", "rechnerdatei-kaputt"])
def test_ac9_fehlerfaelle_exit_1_ohne_schreiben(tmp_path, monkeypatch, capsys, fall):
    if isinstance(fall, list):
        _cli_fehler(tmp_path, fall)
    else:
        _lage_fehler(tmp_path, monkeypatch, capsys, fall)


# --- AC-10 / AC-11: Wortlaute -------------------------------------------------

BIS = "2026-12-17T08:00:00+01:00"
OHNE_KENNUNG = "Sitzung ohne Kennung auf alpha: Erfundener Meldetext."
AKTIONEN = [
    ({"art": "starten", "issue": 86, "rechner": "alpha"}, "würde #86 auf alpha starten"),
    ({"art": "schliessen", "issue": 87, "rechner": "alpha", "pane": "p87"},
     "würde das Fenster von #87 auf alpha schließen (Aufgabe erledigt)"),
    ({"art": "anstossen", "issue": 88, "rechner": "alpha", "pane": "p88", "befehl": "/x"},
     "würde die ruhende Sitzung zu #88 auf alpha anstoßen"),
    ({"art": "wecken", "issue": 89, "rechner": "beta", "pane": "p89", "bis": BIS},
     f"würde die Sitzung zu #89 auf beta wecken (Frist {BIS} ist um)"),
    ({"art": "melden_rechner", "rechner": "beta"},
     "würde melden: Rechner beta ist nicht erreichbar"),
    ({"art": "melden_wartet", "issue": 90, "rechner": "alpha", "pane": "p90"},
     "würde melden: Sitzung zu #90 auf alpha wartet auf dich"),
    ({"art": "melden_geplant", "issue": 91, "rechner": "alpha", "pane": "p91", "bis": BIS},
     f"würde melden: Sitzung zu #91 auf alpha wartet planmäßig bis {BIS}"),
    ({"art": "melden_steht", "issue": 92, "rechner": "alpha", "pane": "p92", "minuten": 12},
     "würde melden: Sitzung zu #92 auf alpha steht seit 12 Minuten"),
    ({"art": "melden_haenger", "issue": 93, "rechner": "alpha", "pane": "p93", "minuten": 45},
     "würde melden: Sitzung zu #93 auf alpha hängt seit 45 Minuten"),
    ({"art": "melden_pausiert", "issue": 94, "rechner": "beta", "pane": "p94", "bis": BIS},
     f"würde nichts tun: Sitzung zu #94 auf beta pausiert wegen Nutzungslimit bis {BIS}"),
    ({"art": "melden_ohne_kennung", "issue": 95, "rechner": "alpha", "pane": "p95",
      "text": OHNE_KENNUNG}, f"würde melden: {OHNE_KENNUNG}"),
    ({"art": "xyz", "issue": 96}, "würde etwas tun, das der Probelauf nicht kennt: xyz"),
]


def test_ac10_alle_aktionsarten_und_unbekannte_art(tmp_path, monkeypatch, capsys):
    Welt(tmp_path, monkeypatch, [_teil(86)])
    monkeypatch.setattr(dirigent, "plan",
                        lambda *a, **k: [copy.deepcopy(a) for a, _z in AKTIONEN])
    code, out, err = _probe(capsys)
    assert code == 0, out + err
    geplant = _abschnitt(out, "Geplant im nächsten Lauf")
    for _aktion, zeile in AKTIONEN:
        assert f"  {zeile}" in geplant, (zeile, geplant)


def test_ac11_schlusshinweis_wortlaut(tmp_path, monkeypatch, capsys):
    Welt(tmp_path / "leer", monkeypatch, [_teil(86, "closed")],
         rechner={"alpha": {"plaetze": 1, "zugang": "lokal"}})
    ausgaben = [_probe(capsys)]
    w = Welt(tmp_path / "voll", monkeypatch, [])
    _lage_voll(w, time.time())
    ausgaben.append(_probe(capsys))
    for code, out, _err in ausgaben:
        assert code == 0, out
        zeilen = out.rstrip("\n").splitlines()
        assert zeilen[-1] == HINWEIS, out
        assert zeilen[-2] == ""


# --- AC-12: Limit und Auslastung ----------------------------------------------

def test_ac12_limit_und_auslastung_ohne_schreiben(tmp_path, monkeypatch, capsys):
    jetzt = time.time()
    w = Welt(tmp_path, monkeypatch, [_teil(86), _teil(87), _teil(88), _teil(89)],
             rechner={"alpha": {"plaetze": 1, "zugang": "lokal"},
                      "beta": {"plaetze": 2, "ssh": "b"}, "gamma": {"plaetze": 2, "ssh": "g"}})
    bis = _iso(jetzt + 3600)
    w.sitzung("beta", _agent("pb", 89, "idle"))
    w.datei("zustand.json", {"limit": {"beta|pb": {"bis": bis, "rechner": "beta", "eigen": True,
                                                   "zeile": "Limit erreicht"}}})
    w.datei("limit.json", [{"rechner": "beta", "bis": bis}])
    w.kapazitaet = {"gamma": {"erreichbar": True, "load": 9.0, "kerne": 4},
                    "beta": {"erreichbar": True, "load": 0.5, "kerne": 4}}
    _altern(w.ordner)
    vorher = _abbild(w.ordner / "zustand.json", w.ordner / "limit.json")
    code, out, _err = _probe(capsys)
    assert code == 0, out
    plaetze = _abschnitt(out, "Plätze")
    assert "  beta: gesperrt (Nutzungslimit erreicht)" in plaetze, plaetze
    assert "  gamma: gesperrt (Auslastung zu hoch)" in plaetze, plaetze
    starts = _starts(out)
    assert (86, "alpha") in starts  # Gegenprobe: freie Rechner bekommen Starts
    assert all(r not in ("beta", "gamma") for _n, r in starts), starts
    assert _abbild(w.ordner / "zustand.json", w.ordner / "limit.json") == vorher


# --- AC-13: Standardaufrufe und Dienstlauf unveraendert -----------------------

def test_ac13_run_und_standardaufrufe_unveraendert(tmp_path, monkeypatch):
    import dirigent_abnahme
    jetzt = time.time()
    # Der Schalter `nur_lesen` ist da und steht standardmaessig aus.
    for fn in (dirigent._seit, dirigent._ist, ECHTES_IST_SAMMELN, dirigent_abnahme.markieren):
        param = inspect.signature(fn).parameters.get("nur_lesen")
        assert param is not None and param.default is False, fn.__name__

    # _seit schreibt im Standardaufruf weiter dirigent-seit.state
    root = tmp_path / "seit-repo"
    sitzung = {"issue": 86, "zustand": "arbeitet", "phase": None, "pane": "p1",
               "rechner": "alpha", "agent_status": "working", "next": ""}
    dirigent._seit(root, [sitzung], jetzt)
    assert (root / ".claude" / "auftrag" / "dirigent-seit.state").is_file()

    # markieren schreibt Abnahme-Ablage samt Protokollzeile
    abnahme = tmp_path / "abnahme-daten"
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(abnahme))
    dirigent_abnahme.markieren([{"repo": REPO, "n": 86, "status": "open"}], jetzt)
    assert f"{REPO}#86" in json.loads((abnahme / "abnahmen.json").read_text())
    assert any(z["aktion"].get("art") == "abnahme_status" for z in _protokoll(abnahme))

    # ist_sammeln schreibt im Standardaufruf weiter dirigent-seit.state
    w = Welt(tmp_path / "welt", monkeypatch, [_teil(86), _teil(87)])
    w.sitzung("alpha", _agent("p86", 86, "working"))
    w.dd.ist_sammeln({"repo": REPO}, [dict(s, repo=REPO) for s in w.soll], jetzt)
    assert (w.repo / ".claude" / "auftrag" / "dirigent-seit.state").is_file()

    # Attrappe von `_ist` mit alter Signatur: ohne den neuen Parameter aufgerufen
    monkeypatch.setattr(dirigent, "_ist", lambda root, d, soll, jetzt: {
        "sitzungen": [], "claims": [], "erreichbar": {}})
    w.dd.ist_sammeln({"repo": REPO}, [dict(s, repo=REPO) for s in w.soll], jetzt)
    monkeypatch.setattr(dirigent, "_ist", ECHTES_IST)

    # Dienstlauf schreibt sein Protokoll wie bisher
    w = Welt(tmp_path / "dienst", monkeypatch, [_teil(86), _teil(87)])
    w.dienst_erlauben()
    w.dd.auftrag_add(REPO, [f"#{EPIC}"])
    w.dd.run(jetzt=jetzt)
    zeilen = _protokoll(w.ordner)
    assert any(z["aktion"].get("art") == "starten" and z["ergebnis"] == "ok" for z in zeilen)
    assert (w.repo / ".claude" / "auftrag" / "dirigent-seit.state").is_file()

    # Attrappe von `ist_sammeln` mit alter Signatur: Dienstlauf ohne den neuen Parameter
    monkeypatch.setattr(w.dd, "ist_sammeln", lambda auftrag, soll, jetzt: {
        "sitzungen": [], "claims": [], "erreichbar": {}})
    w.dd.run(jetzt=jetzt + 60)
    assert not [z for z in _protokoll(w.ordner)
                if (z.get("aktion") or {}).get("text") == "Soll/Ist nicht ermittelt"]


# --- AC-14: Anleitung ---------------------------------------------------------

def test_ac14_anleitung_erklaert_den_probelauf():
    befehl = "dirigent.py probe <Repo> '#<Epic>'"
    doku = (REPO_ROOT / "docs" / "dirigent.md").read_text(encoding="utf-8")
    benutzen = doku[doku.index("## Benutzen"):]
    benutzen = benutzen[:benutzen.index("\n## ", 3)]
    assert befehl in benutzen
    assert "nichts" in benutzen.lower()
    assert "ausgeführt" in benutzen or "geändert" in benutzen

    quelle = (REPO_ROOT / "core" / "commands" / "dirigent.md").read_text(encoding="utf-8")
    assert befehl in quelle
    i = quelle.index(befehl)
    umfeld = quelle[max(0, i - 800):i + 800].lower()
    assert "nichts" in umfeld and ("ausgeführt" in umfeld or "geändert" in umfeld)

    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import sync_skills
    ziel = REPO_ROOT / "skills" / "dirigent" / "SKILL.md"
    assert ziel.read_text(encoding="utf-8") == sync_skills.expected_skills()[ziel]
    assert befehl in ziel.read_text(encoding="utf-8")


# --- Nachbesserung nach Gegenpruefung (F002 bis F004) -------------------------

def _mit_dienst(w, capsys, monkeypatch, pane=None):
    """Probe (optional aus einer herdr-Sitzung mit HERDR_PANE_ID), danach der Dienstlauf
    wie im Cron (ohne die Variable); (Ausgabe der Probe, Starts des Dienstes)."""
    if pane:
        monkeypatch.setenv("HERDR_PANE_ID", pane)
    _altern(w.ordner)
    vorher = _abbild(w.ordner)
    code, out, _err = _probe(capsys)
    assert code == 0, out
    assert _abbild(w.ordner) == vorher
    monkeypatch.delenv("HERDR_PANE_ID", raising=False)
    w.dienst_erlauben()
    w.dd.auftrag_add(REPO, [f"#{EPIC}"])
    w.dd.run(jetzt=time.time())
    capsys.readouterr()
    return out, sorted((int(label[1:]), machine or "alpha") for label, machine in w.starts
                       if re.fullmatch(r"#\d+", str(label)))


def test_f002_eigene_pane_zaehlt_wie_im_dienst(tmp_path, monkeypatch, capsys):
    w = Welt(tmp_path / "platz", monkeypatch, [_teil(86)],
             rechner={"alpha": {"plaetze": 1, "zugang": "lokal"}})
    w.sitzung("alpha", _agent("me", 5, "working", repo="anderes"))
    out, dienst = _mit_dienst(w, capsys, monkeypatch, pane="me")
    assert _starts(out) == dienst == [], out
    assert "  alpha: 0 von 1 frei" in _abschnitt(out, "Plätze")

    w = Welt(tmp_path / "issue", monkeypatch, [_teil(86)])
    w.sitzung("alpha", _agent("me", 86, "working"))
    out, dienst = _mit_dienst(w, capsys, monkeypatch, pane="me")
    assert _starts(out) == dienst == [], out
    assert "  #86  in Arbeit" in _abschnitt(out, "Aufgaben")
    assert "  #86 auf alpha: arbeitet" in _abschnitt(out, "Erkannte Sitzungen")


def _sperre_86(w, **extra):
    w.datei("fehlstart.json", {"demo#86": dict({
        "repo": REPO, "n": 86, "rechner": "alpha", "pane": "pf", "ts": time.time() - 7200,
        "fehl": 2, "gesperrt": True}, **extra)})


def test_f003_angenommene_sperre_wie_pruefen(tmp_path, monkeypatch, capsys):
    w = Welt(tmp_path / "token", monkeypatch, [_teil(86)])
    _sperre_86(w)
    w.sitzung("alpha", _agent("neu", 86, "working"))
    out, dienst = _mit_dienst(w, capsys, monkeypatch)
    assert _starts(out) == dienst
    assert "  #86  in Arbeit" in _abschnitt(out, "Aufgaben")
    assert not [z for z in out.splitlines() if "#86 nicht starten" in z], out

    w = Welt(tmp_path / "pane", monkeypatch, [_teil(86)])
    _sperre_86(w)
    w.sitzung("alpha", _agent("pf", 7, "working"))
    out, dienst = _mit_dienst(w, capsys, monkeypatch)
    assert _starts(out) == dienst and (86, "alpha") in dienst, (out, dienst)
    assert "  #86  offen" in _abschnitt(out, "Aufgaben")


def test_f004_faelliger_erster_fehlstart(tmp_path, monkeypatch, capsys):
    import dirigent_fehlstart
    import herdr_bridge
    w = Welt(tmp_path, monkeypatch, [_teil(86)])
    _sperre_86(w, fehl=0, gesperrt=False)
    w.sitzung("alpha", _agent("pf", None, "idle", label="#86"))
    monkeypatch.setattr(herdr_bridge, "pane_lesen", lambda *a, **k: ("idle", "> "))
    monkeypatch.setattr(dirigent_fehlstart, "_registriert", lambda *a: False)
    out, dienst = _mit_dienst(w, capsys, monkeypatch)
    assert _starts(out) == dienst == [(86, "alpha")], (out, dienst)
    assert ("  würde das Fenster von #86 auf alpha schließen (Start nicht angenommen, "
            "neuer Versuch)" in _abschnitt(out, "Geplant im nächsten Lauf")), out


def test_f005_limit_vor_der_fehlstart_vorschau(tmp_path, monkeypatch, capsys):
    import dirigent_fehlstart
    import herdr_bridge
    w = Welt(tmp_path, monkeypatch, [_teil(86)])
    _sperre_86(w, fehl=0, gesperrt=False)
    w.sitzung("alpha", _agent("pf", None, "idle", label="#86"),
              _agent("lim", 7, "idle", repo="anderes"))
    meldung = "You've hit your session limit · resets 11:59pm (Europe/Berlin)"
    monkeypatch.setattr(herdr_bridge, "pane_lesen",
                        lambda p, *a, **k: ("idle", meldung if p == "lim" else "> "))
    monkeypatch.setattr(dirigent_fehlstart, "_registriert", lambda *a: False)
    out, dienst = _mit_dienst(w, capsys, monkeypatch)
    assert _starts(out) == dienst, (out, dienst)
    assert "Start nicht angenommen" not in out, out


def test_f006_kaputter_vermerk_sperrt_wie_im_dienst(tmp_path, monkeypatch, capsys):
    w = Welt(tmp_path, monkeypatch, [_teil(86)])
    w.datei("fehlstart.json", {"demo#86": {"repo": REPO, "n": 86, "gesperrt": True, "ts": 1},
                               "demo#99": {"ts": "x"}})
    out, dienst = _mit_dienst(w, capsys, monkeypatch)
    assert _starts(out) == dienst == [], (out, dienst)
    assert ("  würde #86 nicht starten (zwei Fehlstarts, Start gesperrt)"
            in _abschnitt(out, "Geplant im nächsten Lauf")), out


def test_lagebild_haelt_aufgabe_auf_unerreichbarem_rechner(tmp_path, monkeypatch, capsys):
    """#1095 F002 im Dienst: lief eine Aufgabe zuletzt auf einem jetzt nicht erreichbaren
    Rechner, startet sie nicht anderswo neu; die Probe zeigt dieselbe Entscheidung."""
    w = Welt(tmp_path, monkeypatch, [_teil(86), _teil(87)])
    w.weg = {"beta"}
    w.datei("lagebild.json", {"version": 1, "zeitpunkt": time.time() - 120, "vorhaben": [
        {"schluessel": f"epic:{REPO}#{EPIC}", "zeitpunkt": time.time() - 120, "zeilen": [
            {"kennung": "A1", "repo": REPO, "n": 86, "zustand": "arbeitet",
             "rechner": "beta", "pane": "pb"}]}]})
    out, dienst = _mit_dienst(w, capsys, monkeypatch)
    assert _starts(out) == dienst, (out, dienst)
    assert 86 not in [n for n, _r in dienst], dienst
    assert "  #86  in Arbeit" in _abschnitt(out, "Aufgaben")
