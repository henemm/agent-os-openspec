"""#966: Dirigent gibt verwaiste Registrierungen frei.

Spec: docs/specs/fast/dirigent-verwaiste-registrierung-966.md (AC-1 bis AC-6, plus
"ohne Vermerk keine zusaetzliche GitHub-Abfrage").

Alle Tests laufen ueber den echten Dienstlauf `dirigent_dienst.run()`. Gefaelscht wird nur an
der Prozessgrenze:
- `gh` ist ein Test-Programm im PATH (Zustand der Issues und Kommentare in einer JSON-Datei,
  jeder Aufruf mit argv und Arbeitsordner protokolliert, Fehler per Muster einstellbar);
- `herdr` ist das Test-Programm aus #895 (HERDR_BIN_PATH), erweitert um Sitzungslisten je
  Rechner aus einer JSON-Datei, `machine list` und nicht erreichbare Rechner (#963);
- Konfiguration: `lage_uebersicht._machines`, `dirigent._tabelle_text`,
  `dirigent_rechner.kapazitaet_holen` (wie in #963).

Vertraege, die diese Tests festlegen:
- Vormerken nach erfolgreichem `gh issue reopen` der Abnahme (#915) bzw. erfolgreichem
  Schliessen einer Sitzung durch den Dienst; Zeitpunkt = `jetzt` des Laufs.
- Freigeben im naechsten Lauf vor der Planung: Eintraege per `gh api
  repos/{owner}/{repo}/issues/<N>/comments` lesen (wie `issue_claim.read_claims`), aktive
  OWNER-Eintraege mit `Erreichbar: herdr`, angelegt vor dem Vormerken, per `gh api -X PATCH
  .../issues/comments/<id>` auf `Status: freigegeben` setzen, `gh` im Ordner des Repos.
- Jeder Lauf ist im Betrieb ein eigener Prozess: der Test leert den gh-Cache von
  `lage_uebersicht` vor jedem Lauf.

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import FAKE_HERDR, JETZT, _creates, _protokoll  # noqa: E402

REPO = "beispiel-repo"
MIN = 60
STUNDE = 3600
MASCHINEN = "8fc8a1\tiMac\timac\tdefault\tenabled\n"
CLAIM_ID, ERGEBNIS_ID, FREMD_ID, SPAETER_ID = 501, 502, 503, 504

# --- Test-gh ---------------------------------------------------------------------------

FAKE_GH = r'''
import fcntl, json, os, sys
args = sys.argv[1:]
pfad = os.environ["FAKE_GH_WELT"]
eingabe = sys.stdin.read() if "--body-file" in args else ""
sperre = open(pfad + ".lock", "w")
fcntl.flock(sperre, fcntl.LOCK_EX)
with open(pfad) as f:
    welt = json.load(f)
with open(os.environ["FAKE_GH_LOG"], "a") as f:
    f.write(json.dumps({"args": args, "cwd": os.getcwd()}) + "\n")
zeile = " ".join(args)
for muster in welt.get("fehler") or []:
    if muster in zeile:
        sys.stderr.write("HTTP 502: Bad Gateway (Attrappe)\n")
        sys.exit(1)


def speichern():
    with open(pfad + ".tmp", "w") as f:
        json.dump(welt, f)
    os.replace(pfad + ".tmp", pfad)


def raus(obj):
    sys.stdout.write(json.dumps(obj))
    sys.exit(0)


def nicht_da():
    sys.stderr.write("gh: Not Found (HTTP 404)\n")
    sys.exit(1)


def issue(n):
    d = welt["issues"].get(str(int(n)))
    if d is None:
        nicht_da()
    return d


if args[:1] == ["api"]:
    methode, felder, ziel, i = "GET", {}, None, 1
    while i < len(args):
        a = args[i]
        if a in ("-X", "--method"):
            methode = args[i + 1].upper()
            i += 2
        elif a in ("-f", "-F", "--raw-field", "--field"):
            k, _, v = args[i + 1].partition("=")
            felder[k] = v
            i += 2
        elif a in ("-H", "--header", "--jq", "-q", "--input"):
            i += 2
        elif a.startswith("-"):
            i += 1
        else:
            ziel = a if ziel is None else ziel
            i += 1
    rest = (ziel or "").split("?")[0].split("/")[3:]
    if rest[:1] == ["pulls"]:
        raus([])
    if rest[:2] == ["issues", "comments"] and len(rest) == 3:
        for d in welt["issues"].values():
            for c in d["comments"]:
                if str(c["id"]) == rest[2]:
                    if methode == "PATCH" and "body" in felder:
                        c["body"] = felder["body"]
                        speichern()
                    raus(c)
        nicht_da()
    if rest[:1] == ["issues"] and len(rest) == 2:
        d = issue(rest[1])
        raus({"number": int(rest[1]), "title": d["title"], "state": d["state"],
              "state_reason": None, "labels": [], "body": ""})
    if rest[:1] == ["issues"] and len(rest) == 3 and rest[2] == "comments":
        d = issue(rest[1])
        if methode == "POST":
            c = {"id": welt["naechste_id"], "body": felder.get("body", ""),
                 "created_at": welt.get("zeit"), "author_association": "OWNER"}
            welt["naechste_id"] += 1
            d["comments"].append(c)
            speichern()
            raus(c)
        raus(d["comments"])
    raus({})
if args[:2] == ["issue", "view"]:
    d = issue(args[2])
    raus({"title": d["title"], "state": d["state"].upper(),
          "comments": [{"body": c["body"], "authorAssociation": c["author_association"],
                        "createdAt": c["created_at"]} for c in d["comments"]]})
if args[:2] == ["issue", "reopen"]:
    issue(args[2])["state"] = "open"
    speichern()
    sys.exit(0)
if args[:2] == ["issue", "comment"]:
    d = issue(args[2])
    d["comments"].append({"id": welt["naechste_id"], "body": eingabe,
                          "created_at": welt.get("zeit"), "author_association": "OWNER"})
    welt["naechste_id"] += 1
    speichern()
    sys.exit(0)
raus({})
'''

# --- Test-herdr: Sitzungen je Rechner, machine list, nicht erreichbare Rechner -------------

HERDR_ZUSATZ = r'''
import pathlib
_weg = [m for m in os.environ.get("FAKE_WEG", "").split(",") if m]
_maschine = args[1] if args[:1] == ["--machine"] else "Server"
if _maschine in _weg:
    sys.stderr.write("unknown or unreachable machine\n")
    sys.exit(1)
if rest[:2] == ["machine", "list"]:
    sys.stdout.write(os.environ.get("FAKE_MASCHINEN", ""))
    sys.exit(0)
_pfad = pathlib.Path(os.environ["FAKE_AGENTS"])
_welt = json.loads(_pfad.read_text())
if rest[:2] == ["workspace", "close"]:
    _welt[_maschine] = [a for a in _welt.get(_maschine, [])
                        if "ws-" + str(a.get("pane_id")) != rest[2]]
    _pfad.write_text(json.dumps(_welt))
if rest[:2] == ["agent", "list"]:
    with open(os.environ["FAKE_HERDR_LOG"]) as f:
        _alle = [json.loads(z) for z in f if z.strip()]
    _neu = [{"pane_id": "pnew-" + (a[a.index("--label") + 1].lstrip("#") or "x"),
             "agent": "claude", "agent_status": "working"}
            for a in _alle if "create" in a and "workspace" in a and "--label" in a
            and (a[1] if a[:1] == ["--machine"] else "Server") == _maschine]
    print(json.dumps({"result": {"agents": list(_welt.get(_maschine, [])) + _neu}}))
    sys.exit(0)
'''


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sitzung(n, pane, phase="phase6_implement", status="working"):
    """herdr-Agent mit Kennung (Token `issue`)."""
    return {"agent_status": status, "pane_id": pane, "cwd": f"~/{REPO}",
            "tokens": {"issue": str(n), "phase": phase}}


def _ohne_kennung(n, pane):
    """herdr-Agent ohne Token im Worktree `issue-<n>` (#938)."""
    return {"agent_status": "working", "pane_id": pane,
            "cwd": f"~/{REPO}/.claude/worktrees/issue-{n}", "tokens": {}}


class Welt:
    """Datenordner des Dienstes, Test-gh und Test-herdr; der Dienst laeuft auf dem Server,
    der iMac ist ein bekannter, fester Rechner."""

    def __init__(self, tmp_path, monkeypatch):
        import dirigent
        import dirigent_dienst
        import dirigent_rechner
        import herdr_bridge
        import lage_uebersicht as lu
        self.dd, self.mp = dirigent_dienst, monkeypatch
        self.ordner = tmp_path / "dirigent-daten"
        monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(self.ordner))
        from conftest import bisherige_rechner
        bisherige_rechner(self.ordner)  # #1049: bisherige Rechnerliste als Einstellungsdatei
        monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", "Server")
        home = tmp_path / "home"
        self.repo_pfad = home / REPO
        self.repo_pfad.mkdir(parents=True)
        monkeypatch.setenv("HOME", str(home))  # repo_ordner, kein echtes rechner.json
        bin_ = tmp_path / "bin"
        bin_.mkdir()
        # herdr
        herdr = bin_ / "herdr"
        text = FAKE_HERDR.format(python=sys.executable)
        herdr.write_text(text.replace("def out(obj):", HERDR_ZUSATZ + "def out(obj):", 1))
        herdr.chmod(0o755)
        self.herdr_log = tmp_path / "herdr.log"
        self.herdr_log.write_text("")
        self.agents_pfad = tmp_path / "agents.json"
        self.agents_pfad.write_text(json.dumps({"Server": [], "iMac": []}))
        for k, v in (("HERDR_BIN_PATH", str(herdr)), ("FAKE_HERDR_LOG", str(self.herdr_log)),
                     ("FAKE_AGENTS", str(self.agents_pfad)), ("FAKE_MASCHINEN", MASCHINEN),
                     ("FAKE_WEG", "")):
            monkeypatch.setenv(k, v)
        for var in ("HERDR_PANE_ID", "HERDR_WORKSPACE_ID", "FAKE_FAIL_LABEL", "FAKE_GONE",
                    "FAKE_FAIL_CLOSE"):
            monkeypatch.delenv(var, raising=False)
        monkeypatch.setattr(herdr_bridge, "SS_VERIFY_DELAY_S", 0)
        # gh
        gh = bin_ / "gh"
        gh.write_text(f"#!{sys.executable}\n" + FAKE_GH)
        gh.chmod(0o755)
        self.gh_welt = tmp_path / "gh.json"
        self.gh_log = tmp_path / "gh.log"
        self.gh_log.write_text("")
        self._gh_schreiben({"issues": {}, "fehler": [], "naechste_id": 900,
                            "zeit": _iso(JETZT)})
        monkeypatch.setenv("FAKE_GH_WELT", str(self.gh_welt))
        monkeypatch.setenv("FAKE_GH_LOG", str(self.gh_log))
        monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ.get('PATH', '')}")
        # Konfiguration (wie #963)
        monkeypatch.setattr(lu, "_machines", lambda: ["iMac"])
        monkeypatch.setattr(lu, "_gh_cache", {})
        monkeypatch.setattr(dirigent, "_tabelle_text", lambda: None)
        monkeypatch.setattr(dirigent_rechner, "kapazitaet_holen", lambda *a, **k: None)

    # --- gh-Zustand
    def _gh_lesen(self) -> dict:
        return json.loads(self.gh_welt.read_text())

    def _gh_schreiben(self, welt: dict) -> None:
        self.gh_welt.write_text(json.dumps(welt))

    def issue(self, n, state="open"):
        welt = self._gh_lesen()
        welt["issues"][str(n)] = {"title": f"Beispielaufgabe {n}", "state": state,
                                  "comments": []}
        self._gh_schreiben(welt)

    def kommentar(self, n, cid, body, erstellt, assoc="OWNER"):
        welt = self._gh_lesen()
        welt["issues"][str(n)]["comments"].append(
            {"id": cid, "body": body, "created_at": _iso(erstellt), "author_association": assoc})
        self._gh_schreiben(welt)

    def claim(self, n, cid, erstellt=JETZT - 2 * STUNDE, reach="herdr", place="Mac",
              assoc="OWNER"):
        import issue_claim
        body = issue_claim.build_comment({
            "token": f"t{cid}", "status": issue_claim.ACTIVE, "session": f"beispiel-{n}",
            "place": place, "reach": reach, "began": "1970-01-12 11:00 UTC",
            "phase": "phase6_implement"})
        self.kommentar(n, cid, body, erstellt, assoc)

    def body(self, n, cid) -> str:
        return next(c["body"] for c in self._gh_lesen()["issues"][str(n)]["comments"]
                    if c["id"] == cid)

    def status(self, n, cid) -> str:
        import issue_claim
        return issue_claim.parse_comment(self.body(n, cid))["status"]

    def state(self, n) -> str:
        return self._gh_lesen()["issues"][str(n)]["state"]

    def fehler(self, *muster):
        welt = self._gh_lesen()
        welt["fehler"] = list(muster)
        self._gh_schreiben(welt)

    def gh_aufrufe(self) -> list:
        return [json.loads(z) for z in self.gh_log.read_text().splitlines() if z.strip()]

    # --- herdr-Zustand
    def agents(self, rechner, liste):
        welt = json.loads(self.agents_pfad.read_text())
        welt[rechner] = list(liste)
        self.agents_pfad.write_text(json.dumps(welt))

    def agents_von(self, rechner) -> list:
        return json.loads(self.agents_pfad.read_text()).get(rechner, [])

    def starts(self, label) -> list:
        return [a for a in _creates(self.herdr_log)
                if "--label" in a and a[a.index("--label") + 1] == label]

    # --- Dienst
    def ablage(self, daten: dict):
        self.ordner.mkdir(parents=True, exist_ok=True)
        (self.ordner / "abnahmen.json").write_text(json.dumps(daten))

    def zustand_start(self, n, rechner, ts):
        pfad = self.ordner / "zustand.json"
        daten = json.loads(pfad.read_text()) if pfad.exists() else {}
        daten.setdefault("gestartet", {})[f"{REPO}#{n}"] = {"repo": REPO, "n": n,
                                                           "rechner": rechner, "ts": ts}
        pfad.write_text(json.dumps(daten))

    def lauf(self, t) -> int:
        """Ein Dienstlauf; im Betrieb ein eigener Prozess (Cron): gh-Cache leer."""
        import lage_uebersicht as lu
        lu._gh_cache.clear()
        welt = self._gh_lesen()
        welt["zeit"] = _iso(t)
        self._gh_schreiben(welt)
        return self.dd.run(jetzt=t)

    def kette(self, n):
        """Kette `#970 > #n` (ein einzelnes Glied waere ein Epic); #970 ist erledigt."""
        if "970" not in self._gh_lesen()["issues"]:
            self.issue(970, state="closed")
        self.dd.auftrag_add(REPO, ["#970", f"#{n}"])

    def protokoll(self) -> list:
        return _protokoll(self.ordner)


T1, T2, T3 = JETZT, JETZT + MIN, JETZT + 10 * MIN


def _wiedergeoeffnet(w: Welt, n=971, reach="herdr", place="Mac", fremd=False):
    """Issue n ist geschlossen, hat einen aktiven Eintrag einer herdr-Sitzung und eine
    laufende Abnahme mit Ergebnis `nicht erreicht`. Lauf T1: die Abnahme oeffnet es wieder."""
    w.issue(n, state="closed")
    w.claim(n, CLAIM_ID, reach=reach, place=place)
    if fremd:  # Eintrag eines Fremden (nicht Eigentuemer), sonst gleich
        w.claim(n, FREMD_ID, assoc="CONTRIBUTOR")
    w.kommentar(n, ERGEBNIS_ID, "Abnahme: nicht erreicht\n\nLuecke: Beispielbefund",
                JETZT - 5 * MIN)
    w.ablage({f"{REPO}#{n}": {"status": "laeuft", "versuche": 0, "seit": JETZT - 10 * MIN,
                              "gestartet": JETZT - 10 * MIN, "rechner": "Server"}})
    w.kette(n)
    w.lauf(T1)
    assert w.state(n) == "open", "Vorbedingung: Abnahme hat das Issue wieder geoeffnet"
    assert w.status(n, CLAIM_ID) == "aktiv"
    assert w.starts(f"#{n}") == []


# --- AC-1: wiedergeoeffnet -> freigegeben und im selben Lauf gestartet ------------------

def test_ac1_wiedergeoeffnet_eintrag_freigegeben_und_starten(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _wiedergeoeffnet(w)
    w.lauf(T2)
    assert w.status(971, CLAIM_ID) == "freigegeben"
    assert len(w.starts("#971")) == 1, "derselbe Lauf startet das Issue neu"
    patches = [a for a in w.gh_aufrufe() if "PATCH" in a["args"]]
    assert patches, "Freigabe per gh api -X PATCH"
    assert all(Path(a["cwd"]).resolve() == w.repo_pfad.resolve() for a in patches), \
        "gh laeuft im Ordner des Repos"


# --- AC-2: Dienst schliesst fertige Sitzung -> Eintrag frei, auch bei geschlossenem Issue --

def _ruhend(tmp_path, monkeypatch):
    """#1074: ruhende Sitzung `p41` mit Token #41 (phase8), Aufgabe geschlossen; der Dienst
    schliesst sie erst nach zehn Minuten Ruhe (Attrappe aus #1071)."""
    from test_dirigent_fenster_1071 import NR, Fenster
    f = Fenster(tmp_path, monkeypatch, status="closed",
                tokens={"issue": str(NR), "phase": "phase8_complete"})
    f.w.issue(NR, state="closed")
    return f, f.w, NR


def _bis_geschlossen(w: Welt):
    for t in (T1, T1 + MIN, T1 + 11 * MIN):
        w.lauf(t)
    assert w.agents_von("Server") == [], "Vorbedingung: der Dienst hat die Sitzung geschlossen"


def test_ac2_geschlossene_sitzung_eintrag_freigegeben_issue_geschlossen(tmp_path,
                                                                         monkeypatch):
    f, w, n = _ruhend(tmp_path, monkeypatch)
    w.claim(n, CLAIM_ID)
    w.issue(973)
    f.status[973] = "open"
    w.dd.auftrag_add(REPO, [f"#{n}", "#973"])
    _bis_geschlossen(w)
    assert w.status(n, CLAIM_ID) == "aktiv"
    w.lauf(T1 + 12 * MIN)
    assert w.state(n) == "closed"
    assert w.status(n, CLAIM_ID) == "freigegeben"


def test_ac2_freigabe_auch_ohne_verbliebenen_auftrag(tmp_path, monkeypatch):
    # Letzte Sitzung der Kette: der Auftrag ist erledigt und abgemeldet; der Schliesslauf
    # schliesst trotzdem, der folgende Lauf gibt frei.
    f, w, n = _ruhend(tmp_path, monkeypatch)
    w.issue(972, state="closed")
    f.status[972] = "closed"
    w.claim(972, CLAIM_ID)
    w.claim(n, SPAETER_ID)
    w.dd.auftrag_add(REPO, ["#972", f"#{n}"])
    w.lauf(T1)
    assert w.dd.auftrag_list() == [], "Vorbedingung: Auftrag abgemeldet"
    _bis_geschlossen(w)
    w.lauf(T1 + 12 * MIN)
    assert w.status(n, SPAETER_ID) == "freigegeben"
    assert w.status(972, CLAIM_ID) == "aktiv", "nur das Issue der geschlossenen Sitzung"


def test_f001_vormerken_im_repo_der_geschlossenen_sitzung(tmp_path, monkeypatch):
    # Kette ueber zwei Repos; die geschlossene Sitzung (#41) liegt in beispiel-repo, das
    # Kettenglied #41 in zweit-repo. Freigegeben wird im Repo der Sitzung.
    f, w, n = _ruhend(tmp_path, monkeypatch)
    zweit = w.repo_pfad.parent / "zweit-repo"
    zweit.mkdir()
    w.issue(970, state="closed")
    f.status[970] = "closed"
    w.claim(n, CLAIM_ID)
    w.dd.auftrag_add(REPO, ["#970", f"zweit-repo#{n}"])
    _bis_geschlossen(w)
    vorher = len(w.gh_aufrufe())
    w.lauf(T1 + 12 * MIN)
    lesen = [a for a in w.gh_aufrufe()[vorher:]
             if a["args"][:1] == ["api"] and any(f"issues/{n}/comments" in x for x in a["args"])]
    assert lesen, f"Eintraege von #{n} gelesen"
    assert all(Path(a["cwd"]).resolve() == w.repo_pfad.resolve() for a in lesen)
    assert w.status(n, CLAIM_ID) == "freigegeben"


def test_f002_rechnerliste_unlesbar_nichts_freigegeben(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _wiedergeoeffnet(w)
    monkeypatch.setenv("FAKE_MASCHINEN", "kein lesbares Format\n")
    w.lauf(T2)
    assert w.status(971, CLAIM_ID) == "aktiv"
    assert not [a for a in w.gh_aufrufe() if "PATCH" in a["args"]]
    zeilen = [z for z in w.protokoll() if z.get("zeit") == T2
              and str(z.get("aktion", {}).get("art", "")).startswith("registrierung")]
    assert zeilen, "Protokollzeile: Rechnerliste unlesbar"
    monkeypatch.setenv("FAKE_MASCHINEN", MASCHINEN)
    w.lauf(T3)
    assert w.status(971, CLAIM_ID) == "freigegeben", "Vermerk blieb"


# --- Verfall: der Vermerk gilt 24 Stunden ---------------------------------------------------

@pytest.mark.parametrize("abstand,erwartet", [(23 * STUNDE, "freigegeben"),
                                              (25 * STUNDE, "aktiv")])
def test_vermerk_verfaellt_nach_24_stunden(tmp_path, monkeypatch, abstand, erwartet):
    w = Welt(tmp_path, monkeypatch)
    _wiedergeoeffnet(w)
    monkeypatch.setenv("FAKE_WEG", "iMac")  # bis kurz vor dem Lauf blockiert
    w.lauf(T2)
    assert w.status(971, CLAIM_ID) == "aktiv"
    monkeypatch.setenv("FAKE_WEG", "")
    w.lauf(T1 + abstand)
    assert w.status(971, CLAIM_ID) == erwartet
    if erwartet == "aktiv":
        assert not [a for a in w.gh_aufrufe() if "PATCH" in a["args"]]
        assert not [a for a in w.gh_aufrufe()
                    if a["args"][:1] == ["api"] and any("/comments" in x for x in a["args"])]


# --- AC-3: Sitzung lebt noch oder frischer Start -> aktiv, Vermerk bleibt ----------------

@pytest.mark.parametrize("fall", ["mit_kennung", "ohne_kennung", "frischer_start"])
def test_ac3_lebende_sitzung_oder_frischer_start_bleibt_aktiv(tmp_path, monkeypatch, fall):
    w = Welt(tmp_path, monkeypatch)
    _wiedergeoeffnet(w)
    t3 = T3
    if fall == "mit_kennung":
        w.agents("iMac", [_sitzung(971, "p1")])
    elif fall == "ohne_kennung":
        w.agents("Server", [_ohne_kennung(971, "p2")])
    else:
        w.zustand_start(971, "iMac", T2 - MIN)
        t3 = T2 + 10 * MIN  # Start nicht mehr frisch (FRISCH_S = 5 min)
    w.lauf(T2)
    assert w.status(971, CLAIM_ID) == "aktiv"
    assert w.starts("#971") == []
    # Vermerk besteht weiter: ist die Sitzung weg, gibt der naechste Lauf frei
    w.agents("iMac", [])
    w.agents("Server", [])
    w.lauf(t3)
    assert w.status(971, CLAIM_ID) == "freigegeben"
    assert len(w.starts("#971")) == 1


# --- AC-4: fester Rechner nicht erreichbar -> nichts freigeben, Vermerk bleibt -----------

def test_ac4_fester_rechner_nicht_erreichbar_nichts_freigegeben(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _wiedergeoeffnet(w)
    monkeypatch.setenv("FAKE_WEG", "iMac")
    w.lauf(T2)
    assert w.status(971, CLAIM_ID) == "aktiv"
    assert w.starts("#971") == []
    assert not [a for a in w.gh_aufrufe() if "PATCH" in a["args"]]
    monkeypatch.setenv("FAKE_WEG", "")
    w.lauf(T3)
    assert w.status(971, CLAIM_ID) == "freigegeben"
    assert len(w.starts("#971")) == 1


# --- AC-5: Cloud/Terminal, fremd, nach dem Vormerken angelegt -> unveraendert -------------

@pytest.mark.parametrize("reach,place", [
    ("Sitzungsliste des Claude-Kontos, Antwort am Issue", "Cloud"),
    ("Terminal", "Mac"),
])
def test_ac5_cloud_oder_terminal_eintrag_bleibt_und_belegt(tmp_path, monkeypatch, reach,
                                                           place):
    w = Welt(tmp_path, monkeypatch)
    _wiedergeoeffnet(w, reach=reach, place=place)
    vorher = w.body(971, CLAIM_ID)
    w.lauf(T2)
    assert w.body(971, CLAIM_ID) == vorher
    assert w.starts("#971") == [], "das Issue gilt weiter als belegt"


def test_ac5_eintrag_nach_dem_vormerken_bleibt_und_belegt(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _wiedergeoeffnet(w)
    w.claim(971, SPAETER_ID, erstellt=T1 + 30)  # neue Sitzung nach dem Wiederoeffnen
    vorher = w.body(971, SPAETER_ID)
    w.lauf(T2)
    assert w.body(971, SPAETER_ID) == vorher
    assert w.status(971, CLAIM_ID) == "freigegeben"
    assert w.starts("#971") == [], "das Issue gilt weiter als belegt"


def test_ac5_fremder_eintrag_bleibt_unveraendert(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _wiedergeoeffnet(w, fremd=True)
    vorher = w.body(971, FREMD_ID)
    w.lauf(T2)
    assert w.body(971, FREMD_ID) == vorher
    assert w.status(971, CLAIM_ID) == "freigegeben"
    assert not [a for a in w.gh_aufrufe()
                if "PATCH" in a["args"] and any(str(FREMD_ID) in x for x in a["args"])]


# --- AC-6: Lesen/Aendern scheitert -> Protokollzeile, Vermerk bleibt, Lauf geht weiter -----

@pytest.mark.parametrize("muster", ["issues/971/comments", "PATCH"])
def test_ac6_gh_fehler_protokoll_vermerk_bleibt_lauf_geht_weiter(tmp_path, monkeypatch,
                                                                 muster):
    w = Welt(tmp_path, monkeypatch)
    _wiedergeoeffnet(w)
    w.issue(974)
    w.kette(974)  # zweiter Auftrag: der uebrige Lauf
    w.fehler(muster)
    w.lauf(T2)
    assert w.status(971, CLAIM_ID) == "aktiv"
    assert w.starts("#971") == []
    assert len(w.starts("#974")) == 1, "der uebrige Lauf geht normal weiter"
    zeilen = [z for z in w.protokoll() if z.get("zeit") == T2
              and "971" in json.dumps(z, ensure_ascii=False)
              and str(z.get("ergebnis") or "").startswith("fehler")]
    assert zeilen, "eine Protokollzeile zum gescheiterten Freigeben"
    w.fehler()
    w.lauf(T3)
    assert w.status(971, CLAIM_ID) == "freigegeben", "Vermerk blieb fuer den naechsten Lauf"
    assert len(w.starts("#971")) == 1


# --- Was sich nicht aendert: ohne Vermerk kein Eingriff, keine zusaetzliche Abfrage ------

def test_ohne_vermerk_kein_eingriff_keine_zusaetzliche_gh_abfrage(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    w.issue(971)
    w.claim(971, CLAIM_ID)
    w.kette(971)
    w.lauf(T1)
    w.lauf(T2)
    assert w.status(971, CLAIM_ID) == "aktiv"
    assert w.starts("#971") == []
    aufrufe = [a["args"] for a in w.gh_aufrufe()]
    assert not [a for a in aufrufe if "-X" in a or "--method" in a], "keine Aenderung"
    assert not [a for a in aufrufe if a[:1] == ["api"] and any("/comments" in x for x in a)], \
        "keine Abfrage der Eintraege"
    views = [a for a in aufrufe if a[:2] == ["issue", "view"]]
    assert len(views) == 2, "je Lauf genau die bisherige Abfrage (Titel/Registrierung)"
