#!/usr/bin/env python3
"""Dirigent als Dienst ohne Modell (#895): Auftragsliste, Lauf, Ausfuehrung, Sperre, Protokoll.

`dirigent.plan()` bleibt die einzige Entscheidungsstelle; dieses Modul sammelt Soll/Ist je
Auftrag und fuehrt `starten`/`schliessen` selbst aus (herdr-Fernstart-Weg, ohne eigene Pane).
Daten in `$OPENSPEC_DIRIGENT_DIR` (Standard `~/.openspec/dirigent/`): `auftraege.json`,
`zustand.json`, `dirigent.log`, Sperre `dirigent.lock`. Takt und Heartbeat folgen in #896.
#936: kein eigener herdr-Bereich mehr; Stand je Auftrag in `stand.json`, erledigte Auftraege
melden sich selbst ab.

Austauschbare I/O-Stellen (Modulattribute, zur Laufzeit nachgeschlagen): `issue_status`,
`epic_soll`, `ist_sammeln`, `eigener_rechner`, `repo_ordner`,
`issue_kommentar` (#917).
"""

import contextlib
import fcntl
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

LOG_MAX_ZEILEN = 5000  # #967: bei ~190 Zeilen je Stunde rund 26 Stunden
STARTS_S = 7 * 24 * 3600  # #943: gemerkte Start-Panes so lange mitpruefen
_GLIED_RE = re.compile(r"^([A-Za-z0-9_.-]+)?#(\d+)$")


# --- Ablage -----------------------------------------------------------------

def ordner() -> Path:
    return Path(os.environ.get("OPENSPEC_DIRIGENT_DIR") or "~/.openspec/dirigent").expanduser()


def _lesen(name: str, vorgabe):
    try:
        return json.loads((ordner() / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return vorgabe


def _schreiben(name: str, daten) -> None:
    """Atomar: temporaere Datei, dann `os.replace`."""
    ordner().mkdir(parents=True, exist_ok=True)
    ziel = ordner() / name
    tmp = ziel.with_name(f".{name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, ziel)


# --- Auftragsliste ----------------------------------------------------------

def _glied(text: str, repo: str) -> dict:
    m = _GLIED_RE.match(str(text).strip())
    if not m:
        raise ValueError(f"ungueltiges Glied: {text} (erwartet #N oder <repo>#N)")
    return {"repo": m.group(1) or repo, "n": int(m.group(2))}


def _neuer_auftrag(repo: str, glieder: list) -> dict:
    repo = Path(str(repo).rstrip("/")).name
    if not repo or not glieder:
        raise ValueError("Repo und mindestens eine Issue-Nummer noetig")
    teile = [_glied(g, repo) for g in glieder]
    if len(teile) == 1:
        if teile[0]["repo"] != repo:
            raise ValueError("Epic-Auftrag: Epic liegt im Repo des Auftrags")
        return {"schluessel": f"epic:{repo}#{teile[0]['n']}", "art": "epic", "repo": repo,
                "epic": teile[0]["n"]}
    nummern = [t["n"] for t in teile]
    if len(set(nummern)) != len(nummern):
        raise ValueError("Nummern einer Kette muessen ueber Repos eindeutig sein")
    schluessel = "kette:" + ">".join(f"{t['repo']}#{t['n']}" for t in teile)
    return {"schluessel": schluessel, "art": "kette", "repo": repo, "glieder": teile}


def auftrag_add(repo: str, glieder: list) -> dict:
    """Auftrag anlegen (gleicher Auftrag zweimal = ein Eintrag); ValueError bei Unsinn."""
    neu = _neuer_auftrag(repo, glieder)
    liste = auftrag_list()
    if all(a.get("schluessel") != neu["schluessel"] for a in liste):
        _schreiben("auftraege.json", liste + [neu])
    return neu


def auftrag_list() -> list:
    daten = _lesen("auftraege.json", [])
    return [a for a in daten if isinstance(a, dict) and a.get("schluessel")] \
        if isinstance(daten, list) else []


def auftrag_remove(schluessel: str) -> bool:
    liste = auftrag_list()
    rest = [a for a in liste if a.get("schluessel") != schluessel]
    if len(rest) == len(liste):
        return False
    _schreiben("auftraege.json", rest)
    return True


# --- Austauschbare I/O-Stellen ----------------------------------------------

def eigener_rechner() -> str:
    """Name dieses Rechners in herdr-Sitzungsdaten (`OPENSPEC_DIRIGENT_RECHNER`, sonst Server)."""
    import lage_uebersicht as lu
    return os.environ.get("OPENSPEC_DIRIGENT_RECHNER") or lu.LOCAL_MACHINE


def repo_ordner(repo: str) -> str:
    """Lokaler Ordner des Repos: `~/<repo>` (Server) oder `~/Developer/<repo>` (Mac)."""
    for basis in (Path.home(), Path.home() / "Developer"):
        if (basis / repo).is_dir():
            return str(basis / repo)
    return str(Path.home() / repo)


def issue_status(repo: str, n: int) -> dict:
    """Status, offener PR und Labels eines Issues per `gh` im Ordner des Repos."""
    import shutil
    import next_suggestion as ns
    gh = shutil.which("gh")
    if not gh:
        raise RuntimeError("gh fehlt")
    root, deadline = repo_ordner(repo), time.monotonic() + 30
    issue = ns._gh_json(gh, f"issues/{int(n)}", root, deadline)
    prs = ns._open_pr_numbers(ns._gh_json(gh, "pulls?state=open&per_page=100", root, deadline))
    return {"status": "closed" if issue.get("state") == "closed" else "open",
            "pr_offen": int(n) in prs, "labels": sorted(ns._labels(issue)),
            "grund": issue.get("state_reason"),  # #915: Schliessgrund
            "text": str(issue.get("body") or "")}  # #938: Vorgaenger-Vermerk


def issue_kommentar(repo: str, n: int, text: str) -> "tuple[bool, str]":
    """#917: Kommentar ins Issue per `gh issue comment` im Ordner des Repos."""
    import shutil
    gh = shutil.which("gh")
    if not gh:
        return False, "gh fehlt"
    res = subprocess.run([gh, "issue", "comment", str(int(n)), "--body-file", "-"],
                         input=text, cwd=repo_ordner(repo), capture_output=True, text=True,
                         timeout=30)
    if res.returncode == 0:
        return True, "ok"
    zeile = next((z.strip() for z in (res.stderr or "").splitlines() if z.strip()), "")
    return False, f"gh Exit {res.returncode}: {zeile[:150]}"


def epic_soll(repo: str, epic: int) -> list:
    import dirigent
    return dirigent._soll(repo_ordner(repo), epic)


def ist_sammeln(auftrag: dict, soll: list, jetzt: float) -> dict:
    """Ist je beteiligtem Repo ueber `dirigent._ist`, zusammengefuehrt (Ausfall gewinnt).
    #963: Sitzungen aller bekannten Rechner; `plaetze` laut rechner.json, unbekannte und
    mobile, ausgeschaltete Rechner ohne Plaetze und ohne Ausfall (`ausgeschlossen`)."""
    import dirigent
    import dirigent_rechner
    cfg, bekannt = dirigent_rechner.laden(), dirigent_rechner.bekannte_holen()
    plaetze = dirigent_rechner.plaetze(cfg)
    repos = list(dict.fromkeys([s.get("repo") for s in soll if not s.get("fremd")]  # #982
                               + [auftrag.get("repo")]))
    out: dict = {"sitzungen": [], "claims": [], "erreichbar": {}, "besetzt": []}
    for repo in [r for r in repos if r]:
        teil = [s for s in soll if s.get("repo") == repo]
        d = {"repo": repo, "plaetze": dict(plaetze), "gestartet_um": {},
             "rechner": dirigent_rechner.zusatz(bekannt, cfg)}
        ist = dirigent._ist(repo_ordner(repo), d, teil, jetzt)
        out["sitzungen"] += [dict(s, repo=repo) for s in ist.get("sitzungen") or []]
        out["besetzt"] += list(ist.get("besetzt") or [])  # #938: Sitzungen ohne Token
        out["claims"] += list(ist.get("claims") or [])
        for r, ok in (ist.get("erreichbar") or {}).items():
            out["erreichbar"][r] = out["erreichbar"].get(r, True) and ok
    p2, e2 = dirigent_rechner.anwenden(plaetze, out["erreichbar"], cfg, bekannt)
    weg = sorted(r for r in set(out["erreichbar"]) | set(plaetze) if r not in e2)
    return dict(out, plaetze=p2, erreichbar=e2, ausgeschlossen=weg, rechner_cfg=cfg)


# --- Protokoll, Sperre, Zustand ---------------------------------------------

def _log(auftrag: dict, aktion: dict, ergebnis: str, jetzt: float) -> None:
    """JSON-Zeile anhaengen, Datei auf LOG_MAX_ZEILEN begrenzen. Wirft nie."""
    zeile = json.dumps({"zeit": jetzt, "auftrag": auftrag.get("schluessel"), "aktion": aktion,
                        "ergebnis": ergebnis}, ensure_ascii=False)
    try:
        ordner().mkdir(parents=True, exist_ok=True)
        pfad = ordner() / "dirigent.log"
        alt = pfad.read_text(encoding="utf-8").splitlines() if pfad.exists() else []
        zeilen = (alt + [zeile])[-LOG_MAX_ZEILEN:]
        tmp = pfad.with_name(f".dirigent.log.{os.getpid()}.tmp")
        tmp.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
        os.replace(tmp, pfad)
    except OSError:
        pass


@contextlib.contextmanager
def _sperre():
    """`flock` nicht blockierend auf `dirigent.lock`; liefert False, wenn belegt."""
    ordner().mkdir(parents=True, exist_ok=True)
    with open(ordner() / "dirigent.lock", "a") as fd:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)


def _zustand_lesen(jetzt: float) -> dict:
    """Frische Starts (`repo#n` -> {repo, n, rechner, ts}), aeltere fallen heraus;
    #913: `angestossen` (`rechner|pane` -> {next, ts}); #922: `leisten` (Auftragsschluessel ->
    {ws, pane, label} alter Leisten-Bereiche, #936: werden einmal geschlossen);
    #943: `starts` (`rechner|pane` -> {ts}) gestarteter Sitzungen, juenger als 7 Tage;
    #902: `geweckt` (`rechner|pane` -> {bis, ts})."""
    import dirigent
    roh = _lesen("zustand.json", {})
    roh = roh if isinstance(roh, dict) else {}
    gestartet, angestossen, leisten, starts, geweckt = (roh.get(k) for k in (
        "gestartet", "angestossen", "leisten", "starts", "geweckt"))
    return {"gestartet": {k: g for k, g in (gestartet or {}).items()
                          if isinstance(g, dict)
                          and jetzt - float(g.get("ts") or 0) < dirigent.FRISCH_S},
            "angestossen": {k: a for k, a in (angestossen or {}).items()
                            if isinstance(a, dict)} if isinstance(angestossen, dict) else {},
            "leisten": {k: e for k, e in leisten.items() if isinstance(e, dict)}
            if isinstance(leisten, dict) else {},
            "starts": {k: e for k, e in starts.items()
                       if isinstance(e, dict) and jetzt - _ts(e) < STARTS_S}
            if isinstance(starts, dict) else {},
            "geweckt": {k: e for k, e in geweckt.items() if isinstance(e, dict)}
            if isinstance(geweckt, dict) else {}}


def _ts(eintrag: dict) -> float:
    try:
        return float(eintrag.get("ts") or 0)
    except (TypeError, ValueError):
        return 0.0


# --- Lauf -------------------------------------------------------------------

def _soll_von(auftrag: dict) -> list:
    """Soll eines Auftrags mit `repo` je Eintrag; Kette: Vorgaenger = Glied davor."""
    if auftrag.get("art") == "epic":
        return [{"repo": auftrag["repo"], **s}  # #982: Teile fremder Repos behalten ihr Repo
                for s in epic_soll(auftrag["repo"], int(auftrag["epic"]))]
    soll, vorher = [], None
    for g in auftrag.get("glieder") or []:
        st = issue_status(g["repo"], g["n"])
        soll.append({"n": int(g["n"]), "repo": g["repo"],
                     "status": "closed" if st.get("status") == "closed" else "open",
                     "pr_offen": bool(st.get("pr_offen")), "labels": list(st.get("labels") or []),
                     "grund": st.get("grund"),
                     "vorgaenger": [] if vorher is None else [vorher]})
        if soll[-1]["status"] == "open" and _vorgaenger_offen(g["repo"], st.get("text")):
            soll[-1]["vorgaenger_extern_offen"] = True
        vorher = int(g["n"])
    return soll


def _vorgaenger_offen(repo: str, text) -> bool:
    """#938: `wartet auf <Ref>` / `blocked by <Ref>` im Issue-Text zeigt auf ein offenes
    Issue? gh-Fehler blockieren nicht (wie beim Epic)."""
    import shutil
    import dirigent
    refs = dirigent._VORGAENGER_RE.findall(str(text or ""))
    if not refs:
        return False
    gh = shutil.which("gh") or "gh"  # fehlt gh: _extern_offen faengt den Fehler ab
    root, deadline = repo_ordner(repo), time.monotonic() + 30
    return any(dirigent._extern_offen(gh, root, r, int(v), deadline) for r, v in refs)


def _sitz_key(s: dict) -> tuple:
    return (s.get("rechner"), s.get("pane") or f"#{s.get('issue')}")


def _eigen_paare(soll: list) -> set:
    """(Repo, Issue) der eigenen Teile; #982: fremde Teile zaehlen nur im Soll mit."""
    return {(s.get("repo"), int(s["n"])) for s in soll if not s.get("fremd")}


def _fremd(ist: dict, soll: list, zustand: dict, gesehen: dict) -> dict:
    """Belegung je Rechner durch andere Auftraege: dort gesehene Sitzungen, die hier
    nicht sichtbar sind, und frische Starts, die nicht zu diesem Soll gehoeren und
    noch nirgends als Sitzung sichtbar sind. `gesehen`: Schluessel -> (Rechner, Issue)."""
    hier = {_sitz_key(s): (s.get("rechner"), s.get("issue")) for s in ist.get("sitzungen") or []}
    sichtbar = set(hier.values()) | set(gesehen.values())
    eigen = _eigen_paare(soll)
    zaehl: dict = {}
    for key, (rechner, _issue) in gesehen.items():
        if key not in hier:
            zaehl[rechner] = zaehl.get(rechner, 0) + 1
    for g in zustand["gestartet"].values():
        if ((g.get("repo"), int(g.get("n") or 0)) in eigen
                or (g.get("rechner"), int(g.get("n") or 0)) in sichtbar):
            continue
        zaehl[g.get("rechner")] = zaehl.get(g.get("rechner"), 0) + 1
    return zaehl


def _abzug(plaetze: dict, fremd: dict) -> dict:
    return {r: max(0, n - fremd.get(r, 0)) for r, n in plaetze.items()}


def _vorbereiten(auftrag: dict, soll: list, ist: dict, zustand: dict, gesehen: dict) -> tuple:
    """(ist mit eigenen frischen Starts, begrenzte Plaetze, freie Plaetze)."""
    import dirigent
    import dirigent_rechner
    eigen = _eigen_paare(soll)
    gestartet = {int(g["n"]): {"rechner": g.get("rechner"), "ts": g.get("ts")}
                 for g in zustand["gestartet"].values()
                 if (g.get("repo"), int(g.get("n") or 0)) in eigen}
    ist = dict(ist, gestartet=gestartet, angestossen=dict(zustand.get("angestossen") or {}),
               geweckt=dict(zustand.get("geweckt") or {}))
    offen = next((s for s in soll if s.get("status") == "open" and not s.get("fremd")), None)
    ort_repo = (offen or {}).get("repo") or auftrag.get("repo")
    basis = dict(ist.get("plaetze") or dirigent.PLAETZE)  # #963: aus ist_sammeln
    if ist.get("rechner_cfg"):
        basis = dirigent_rechner.ordnerplaetze(ort_repo, basis, ist["rechner_cfg"])
    begrenzt = dirigent.ortsplaetze(ort_repo, basis, dirigent._tabelle_text())
    fremd = _fremd(ist, soll, zustand, gesehen)
    return ist, _abzug(begrenzt, fremd), _abzug(basis, fremd)


def _starten(aktion: dict, repos: dict, zustand: dict, jetzt: float) -> "tuple[bool, str]":
    import dirigent_rechner
    import herdr_bridge
    n, rechner = int(aktion["issue"]), aktion.get("rechner")
    repo = repos.get(n)
    machine = None if rechner == eigener_rechner() else rechner
    info: dict = {}
    cwd = dirigent_rechner.ordner(repo, rechner, dirigent_rechner.laden()) or repo_ordner(repo)
    ok, grund = herdr_bridge.start_session_remote(f"/00-intake #{n}", cwd,
                                                  f"#{n}", machine, info=info, track=False)
    if ok:
        zustand["gestartet"][f"{repo}#{n}"] = {"repo": repo, "n": n, "rechner": rechner,
                                               "ts": jetzt}
        if info.get("pane"):  # #943: Pane merken, verwaiste() prueft sie mit
            zustand.setdefault("starts", {})[f"{rechner}|{info['pane']}"] = {"ts": jetzt}
        _schreiben("zustand.json", zustand)
    return ok, grund


def _schliessen(aktion: dict) -> "tuple[bool, str]":
    import herdr_bridge
    rechner = aktion.get("rechner")
    machine = None if rechner == eigener_rechner() else rechner
    return herdr_bridge.close_pane_workspace(aktion.get("pane"), machine)


def _anstossen(aktion: dict, zustand: dict, jetzt: float) -> "tuple[bool, str]":
    """#913: `next` an die stehende Sitzung senden; bei Erfolg `{next, ts}` vermerken."""
    import dirigent
    import herdr_bridge
    befehl, pane = str(aktion.get("befehl") or ""), aktion.get("pane")
    if not befehl.startswith("/"):
        return False, "kein Befehl"
    rechner = aktion.get("rechner")
    machine = None if rechner == eigener_rechner() else rechner
    ok, grund = herdr_bridge.prompt_pane(pane, befehl, machine)
    if ok:
        key = dirigent.anstoss_key({"rechner": rechner, "pane": pane})
        zustand.setdefault("angestossen", {})[key] = {"next": befehl, "ts": jetzt}
        _schreiben("zustand.json", zustand)
    return ok, grund


WECKSATZ = ("Die Wartefrist ist abgelaufen. Prüfe den Wartepunkt, hebe den Wartevermerk auf "
            "und setze die Arbeit fort.")


def _wecken(aktion: dict, zustand: dict, jetzt: float) -> "tuple[bool, str]":
    """#902: Frist abgelaufen -> festen Satz senden; bei Erfolg `{bis, ts}` vermerken."""
    import dirigent
    import herdr_bridge
    rechner, pane = aktion.get("rechner"), aktion.get("pane")
    machine = None if rechner == eigener_rechner() else rechner
    ok, grund = herdr_bridge.prompt_pane(pane, WECKSATZ, machine)
    if ok:
        key = dirigent.anstoss_key({"rechner": rechner, "pane": pane})
        zustand.setdefault("geweckt", {})[key] = {"bis": aktion.get("bis"), "ts": jetzt}
        _schreiben("zustand.json", zustand)
    return ok, grund


def _ausfuehren(auftrag, aktion, repos, zustand, jetzt,
                sitz_repos: "dict | None" = None) -> "tuple[bool, bool]":
    """(Erfolg, Start/Schliessen ausgefuehrt). Wirft nie; jede Aktion eine Protokollzeile.
    `sitz_repos` (#966): (Rechner, Pane) -> Repo der sichtbaren Sitzungen."""
    art = aktion.get("art")
    if art not in ("starten", "schliessen", "anstossen", "wecken"):
        _log(auftrag, aktion, "ok", jetzt)  # melden_*, fehler: Stoerungen in #897
        return True, False
    if art == "starten":  # #960: Repo in Aktion, Schluessel `starten|<repo>#<n>`
        aktion["repo"] = repos.get(int(aktion["issue"])) or auftrag.get("repo")
    if art == "starten" and _start_gesperrt(aktion, jetzt):
        _log(auftrag, aktion, "gesperrt", jetzt)  # #938: Zaehlung -> Stoerung `wiederholung`
        return True, False
    try:
        if art == "anstossen":
            ok, grund = _anstossen(aktion, zustand, jetzt)
        elif art == "wecken":
            ok, grund = _wecken(aktion, zustand, jetzt)
        else:
            ok, grund = (_starten(aktion, repos, zustand, jetzt) if art == "starten"
                         else _schliessen(aktion))
    except Exception as exc:
        ok, grund = False, f"Fehler {type(exc).__name__}: {str(exc)[:150]}"
    _log(auftrag, aktion, "ok" if ok else f"fehler: {grund}", jetzt)
    if ok and art == "schliessen":  # #966: Registrierung im naechsten Lauf freigeben
        import dirigent_registrierung
        repo = (sitz_repos or {}).get((aktion.get("rechner"), aktion.get("pane")))
        dirigent_registrierung.vormerken(repo or repos.get(aktion.get("issue")),
                                         aktion.get("issue"), jetzt)
    return ok, art not in ("anstossen", "wecken")


def _start_gesperrt(aktion: dict, jetzt: float) -> bool:
    """#938: Startsperre aus `wiederholungen.json`; Lesefehler sperren nicht."""
    try:
        import dirigent_wiederholung
        return dirigent_wiederholung.start_gesperrt(aktion, jetzt)
    except Exception:
        return False


def _anstoss_verfall(ist: dict, zustand: dict) -> None:
    """#913: Vermerke sichtbarer Sitzungen fallen weg, sobald sie nicht mehr stehen oder
    `next` anders ist (nur diese Sitzungen; andere Auftraege bleiben unberuehrt).
    #967: auch, solange ein Hintergrundlauf laeuft."""
    import dirigent
    angestossen = zustand.setdefault("angestossen", {})
    weg = [dirigent.anstoss_key(s) for s in ist.get("sitzungen") or []
           if dirigent.anstoss_key(s) in angestossen
           and (not dirigent.stehend(s) or s.get("hintergrund")
                or angestossen[dirigent.anstoss_key(s)].get("next") != s.get("next"))]
    if not weg:
        return
    for key in weg:
        angestossen.pop(key, None)
    try:
        _schreiben("zustand.json", zustand)
    except OSError:
        pass


def _zustand_sichern(zustand: dict) -> None:
    try:
        _schreiben("zustand.json", zustand)
    except OSError:
        pass


def _leisten_schliessen(zustand: dict, jetzt: float) -> None:
    """#936: alte Leisten-Bereiche (#922) einmal schliessen, nur Label `Dirigent `;
    `leisten` danach leer. Je geschlossenem Bereich eine Zeile."""
    import dirigent_leiste
    leisten = zustand.setdefault("leisten", {})
    if not leisten:
        return
    for key, ws, ergebnis in dirigent_leiste.schliessen(leisten, list(leisten)):
        _log({"schluessel": key}, {"art": "seitenleiste", "schliessen": ws}, ergebnis, jetzt)
    leisten.clear()
    _zustand_sichern(zustand)


def _issues(nummern, repos: dict) -> list:
    return [f"{repos.get(n)}#{n}" for n in nummern]


def _vorhaben(auftrag: dict) -> str:
    if auftrag.get("art") == "epic":
        return f"Epic {auftrag.get('repo')} #{auftrag.get('epic')}"
    return "Kette " + " > ".join(f"{g['repo']} #{g['n']}" for g in auftrag.get("glieder") or [])


def _nr_repos(soll: list) -> dict:
    """Nummer -> Repo der eigenen Teile; #982: fremde Teile (gleiche Nummer) ueberdecken nichts."""
    return {int(s["n"]): s.get("repo") for s in soll if not s.get("fremd")}


def _stand_eintrag(auftrag: dict, soll: list, ist: dict, jetzt: float) -> dict:
    """#936: Stand eines Auftrags: erledigte/alle Teile, laufende (offene oder frisch
    gestartete Sitzung), naechste (bereit ohne Sitzung, Plan-Reihenfolge); die wartenden
    traegt `_stand_wartet` am Laufende nach (#958)."""
    import dirigent
    repos = _nr_repos(soll)
    belegt = [s.get("issue") for s in ist.get("sitzungen") or []] + \
        [int(n) for n in ist.get("gestartet") or {}]
    laeuft = [n for n in dict.fromkeys(belegt) if n in repos]
    return {"vorhaben": _vorhaben(auftrag), "fertig": sum(1 for s in soll if dirigent._erledigt(s)),
            "von": len(soll), "laeuft": _issues(laeuft, repos),
            "als_naechstes": _issues(dirigent._bereit(soll, set(belegt)), repos),
            "wartet_auf_po": [],
            "abschluss": bool(auftrag.get("abschluss")), "zeitpunkt": jetzt}


def _teile(auftrag: dict, soll: list) -> list:
    """#958: alle Teile eines Auftrags als `repo#n`; beim Epic zuletzt das Epic selbst."""
    teile = [f"{s.get('repo')}#{int(s['n'])}" for s in soll]
    if auftrag.get("art") == "epic":
        teile.append(f"{auftrag.get('repo')}#{int(auftrag['epic'])}")
    return teile


def _stand_wartet(stand: dict, wartend: dict) -> None:
    """#958: `wartet_auf_po` jedes in diesem Lauf ermittelten Auftrags aus der vollstaendigen
    Warteliste; ein Auftrag ohne ermittelte Teile (Ausfall) behaelt seinen alten Stand."""
    offen = {w.get("issue") for w in wartend.get("liste") or []}
    for key, teile in (wartend.get("teile") or {}).items():
        if key in stand:
            stand[key]["wartet_auf_po"] = [t for t in dict.fromkeys(teile) if t in offen]


def _stand_lesen(schluessel: set) -> dict:
    daten = _lesen("stand.json", {})
    return {k: e for k, e in daten.items() if k in schluessel} if isinstance(daten, dict) else {}


def _stand_schreiben(stand: dict, jetzt: float) -> None:
    """#936: `stand.json` atomar schreiben; ein Fehler ist nur eine Protokollzeile."""
    try:
        _schreiben("stand.json", stand)
    except OSError as exc:
        _log({"schluessel": "stand"}, {"art": "stand"},
             f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        with contextlib.suppress(OSError):
            (ordner() / f".stand.json.{os.getpid()}.tmp").unlink()


def _auftrag_erledigt(auftrag: dict, soll: list) -> bool:
    """#936: Kette: alle Glieder erledigt; Epic: alle Teile erledigt, Epic geschlossen und
    keine Abschluss-Sitzung (#919) offen. Abfragefehler: nicht erledigt."""
    import dirigent
    if not soll or not all(dirigent._erledigt(s) for s in soll):
        return False
    if auftrag.get("art") != "epic":
        return True
    if auftrag.get("abschluss"):
        return False
    try:
        return issue_status(auftrag["repo"], int(auftrag["epic"])).get("status") == "closed"
    except Exception:
        return False


def _abmelden(auftrag: dict, stand: dict, jetzt: float) -> None:
    """#936: erledigten Auftrag aus Auftragsliste und Stand nehmen; eine Protokollzeile."""
    key = auftrag.get("schluessel")
    try:
        ergebnis = "ok" if auftrag_remove(key) else "nicht in der Auftragsliste"
        stand.pop(key, None)
    except OSError as exc:
        ergebnis = f"fehler: {type(exc).__name__}: {str(exc)[:150]}"
    _log(auftrag, {"art": "abmelden"}, ergebnis, jetzt)


def _auftrag_ende(auftrag: dict, soll: list, ist: dict, stand: dict, jetzt: float) -> None:
    """#936: Stand eintragen oder, wenn erledigt, Auftrag abmelden."""
    auftrag = _mit_abschluss(auftrag)  # #919: offene Abschluss-Sitzung haelt den Auftrag
    if _auftrag_erledigt(auftrag, soll):
        _abmelden(auftrag, stand, jetzt)
    else:
        stand[auftrag["schluessel"]] = _stand_eintrag(auftrag, soll, ist, jetzt)


def _ohne_fragesitzungen(ist: dict) -> dict:
    """#917: offene Fragesitzungen belegen keinen Platz und erhalten keine Aktion;
    #915: Abnahmesitzungen ebenso; #916: Epic-Abnahmesitzungen ebenso; #919: Abschluss-
    Sitzungen ebenso."""
    import dirigent_abnahme
    import dirigent_abschluss
    import dirigent_epic
    import dirigent_stoerung
    offen: set = set()
    for quelle in (dirigent_stoerung.offene_panes, dirigent_abnahme.offene_panes,
                   dirigent_epic.offene_panes, dirigent_abschluss.offene_panes):
        try:
            offen |= quelle()
        except Exception:
            pass
    if not offen:
        return ist
    return dict(ist, sitzungen=[s for s in ist.get("sitzungen") or []
                                if f"{s.get('rechner')}|{s.get('pane')}" not in offen],
                besetzt=[b for b in ist.get("besetzt") or []  # #938: Titel `#<N> ...`
                         if f"{b.get('rechner')}|{b.get('pane')}" not in offen])


def _neue_abnahme() -> dict:
    """#915: je Lauf gesammelt: gesehene Issues (`repo#n` -> Auftraege), Erreichbarkeit;
    #916: Epic-Auftraege mit ermitteltem Soll (`repo#epic` -> {repo, n, soll})."""
    return {"auftraege": {}, "erreichbar": {}, "epics": {}}


def _abnahme_markieren(auftrag: dict, soll: list, ist: dict, jetzt: float,
                       abnahme: dict) -> "tuple[list, bool]":
    """#915: Abnahme-Status ins Soll; Fehler: Protokoll, Soll unveraendert, False."""
    import dirigent_abnahme
    for r, ok in (ist.get("erreichbar") or {}).items():
        abnahme["erreichbar"][r] = abnahme["erreichbar"].get(r, True) and ok
    for r in ist.get("ausgeschlossen") or []:  # #963: unbekannt/mobil aus -> nie waehlen
        abnahme["erreichbar"][r] = False
    try:
        markiert = dirigent_abnahme.markieren(soll, jetzt)
    except Exception as exc:
        _log(auftrag, {"art": "abnahme"}, f"fehler: {type(exc).__name__}: {str(exc)[:150]}",
             jetzt)
        return soll, False
    for s in (s for s in markiert if not s.get("fremd")):  # #982: keine Abnahme fremder Teile
        liste = abnahme["auftraege"].setdefault(f"{s.get('repo')}#{int(s['n'])}", [])
        if auftrag not in liste:
            liste.append(auftrag)
    return markiert, True


def _abnahme_lauf(abnahme: dict, wartend: dict, jetzt: float) -> bool:
    """#915: Abnahme-Schritte einmal je Lauf. Wirft nie; False bei Fehlschritt."""
    import dirigent_abnahme
    try:
        ok, liste, _gewechselt = dirigent_abnahme.lauf(list(abnahme["auftraege"]),
                                                       abnahme["erreichbar"], jetzt)
    except Exception as exc:
        _log({"schluessel": "abnahme"}, {"art": "abnahme"},
             f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return False
    wartend["liste"] += list(liste)
    return ok


def _eigene(auftrag: dict, soll: list, zustaendig: dict) -> set:
    """#968: (Repo, Issue) des Solls (Epic-Auftrag: samt Epic), fuer die dieser Auftrag in
    diesem Lauf zustaendig ist; `zustaendig` (Paar -> Auftrag): wer zuerst kommt."""
    paare = _eigen_paare(soll)
    if auftrag.get("art") == "epic":
        paare.add((auftrag.get("repo"), int(auftrag["epic"])))
    for paar in paare:
        zustaendig.setdefault(paar, auftrag.get("schluessel"))
    return {p for p in paare if zustaendig[p] == auftrag.get("schluessel")}


def _auftrag_lauf(auftrag: dict, zustand: dict, gesehen: dict, jetzt: float,
                  wartend: "dict | None" = None, abnahme: "dict | None" = None,
                  stand: "dict | None" = None, gesperrt: "set | None" = None) -> bool:
    """Eine Runde fuer einen Auftrag; False, wenn etwas scheiterte. `wartend` sammelt
    `melden_wartet` ueber alle Auftraege (#897, `wartet.json`): {"liste", "ausfall"};
    nach einem Soll/Ist-Ausfall bleibt der letzte Stand von `wartet.json` stehen.
    `abnahme` (#915) sammelt die gesehenen Issues fuer den Abnahme-Schritt des Laufs;
    `stand` (#936) bekommt den Stand des Auftrags (nach einem Ausfall bleibt der alte);
    `gesperrt` (#963): Rechner ohne neuen Start wegen Auslastung."""
    import dirigent
    import dirigent_po
    import dirigent_stoerung
    wartend = {"liste": [], "ausfall": False} if wartend is None else wartend
    abnahme = _neue_abnahme() if abnahme is None else abnahme
    try:
        soll = _soll_von(auftrag)
        ist = ist_sammeln(auftrag, soll, jetzt)
    except Exception as exc:
        fehler = {"art": "fehler", "text": "Soll/Ist nicht ermittelt"}
        _log(auftrag, fehler, f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        dirigent_stoerung.behandeln(auftrag, [fehler], jetzt, bereinigen=False)
        wartend["ausfall"] = True
        return False
    wartend.setdefault("teile", {})[auftrag.get("schluessel")] = _teile(auftrag, soll)  # #958
    soll, abnahme_ok = _abnahme_markieren(auftrag, soll, ist, jetzt, abnahme)
    if auftrag.get("art") == "epic" and abnahme_ok:  # #916: Epic-Abnahme am Laufende
        abnahme.setdefault("epics", {})[f"{auftrag['repo']}#{int(auftrag['epic'])}"] = {
            "repo": auftrag["repo"], "n": int(auftrag["epic"]), "soll": list(soll)}
    ist = _ohne_fragesitzungen(ist)
    _anstoss_verfall(ist, zustand)
    ist, begrenzt, frei = _vorbereiten(auftrag, soll, ist, zustand, gesehen)
    eigene = _eigene(auftrag, soll, wartend.setdefault("zustaendig", {}))  # #968
    ist_plan = dict(ist, gesperrt=set(gesperrt or ()))
    roh = dirigent.plan(soll, ist_plan, begrenzt, jetzt, frei=frei)  # #968: ungefiltert
    aktionen = dirigent.plan(soll, dict(ist_plan, eigene=eigene), begrenzt, jetzt, frei=frei)
    for s in ist.get("sitzungen") or []:
        if s.get("phase") != dirigent.PHASE8:
            gesehen[_sitz_key(s)] = (s.get("rechner"), s.get("issue"))
    repos = _nr_repos(soll)
    alles_ok = abnahme_ok
    sitz_repos = {(s.get("rechner"), s.get("pane")): s.get("repo")  # #966
                  for s in ist.get("sitzungen") or [] if s.get("pane")}
    for aktion in aktionen:
        alles_ok = _ausfuehren(auftrag, aktion, repos, zustand, jetzt,
                               sitz_repos)[0] and alles_ok
    still, still_ok = dirigent_po.stillstand(auftrag, soll, ist, roh, jetzt)  # #943, #968
    unklar = aktionen + still
    alles_ok = dirigent_stoerung.aufraeumen(auftrag, unklar, jetzt, repos, roh) and alles_ok
    alles_ok = (dirigent_stoerung.behandeln(auftrag, unklar, jetzt, repos, roh=roh)
                and alles_ok and still_ok)
    wartend["liste"] += dirigent_stoerung.wartend(aktionen, repos, auftrag)
    _auftrag_ende(auftrag, soll, ist, {} if stand is None else stand, jetzt)
    return alles_ok


def _mit_abschluss(auftrag: dict) -> dict:
    """#919: Epic-Auftrag mit `abschluss=True`, solange seine Abschluss-Sitzung offen ist
    (#936: oder angefordert)."""
    if auftrag.get("art") != "epic":
        return auftrag
    import dirigent_abschluss
    key = f"{auftrag['repo']}#{int(auftrag['epic'])}"
    try:
        offen = dirigent_abschluss.offen(key) or _abschluss_angefordert(key)
    except Exception:
        offen = False
    return dict(auftrag, abschluss=True) if offen else auftrag


def _abschluss_angefordert(key: str) -> bool:
    """#936: ein angeforderter Abschluss (#919, Sitzung noch nicht gestartet) haelt den
    Auftrag ebenso, sonst meldete er sich vor dem Start der Abschluss-Sitzung ab."""
    import dirigent_epic
    a = (dirigent_epic.ablage().get(key) or {}).get("abschluss")
    return isinstance(a, dict) and a.get("status") == "angefordert"


def run(jetzt: "float | None" = None) -> int:
    """Ein Lauf: je Auftrag eine Runde. Exit 0 = alles erfolgreich (oder nichts zu tun,
    oder Lauf schon aktiv), 1 = mindestens eine Aktion bzw. Abfrage scheiterte."""
    jetzt = time.time() if jetzt is None else float(jetzt)
    with _sperre() as frei:
        if not frei:
            print("läuft schon")
            return 0
        auftraege, zustand = auftrag_list(), _zustand_lesen(jetzt)
        _leisten_schliessen(zustand, jetzt)  # #936: alte Bereiche einmal zu
        import dirigent_registrierung  # #966: vor der Planung, auch ohne Auftrag
        frei_ok = dirigent_registrierung.lauf(zustand, jetzt)
        stand = _stand_lesen({a.get("schluessel") for a in auftraege})
        if not auftraege:
            _stand_schreiben(stand, jetzt)
            print("kein Auftrag")
            return 0 if frei_ok else 1
        import dirigent_stoerung
        gesehen, alles_ok, gesperrt = {}, frei_ok, _gesperrt(jetzt)
        wartend, abnahme = {"liste": [], "ausfall": False}, _neue_abnahme()
        for auftrag in auftraege:
            alles_ok = _auftrag_lauf(auftrag, zustand, gesehen, jetzt, wartend,
                                     abnahme, stand, gesperrt) and alles_ok
        for r in gesperrt:  # #963: auch Abnahme-/Epic-Starts nicht auf gesperrte Rechner
            abnahme["erreichbar"][r] = False
        import dirigent_po  # #943: PO-Faelle an eine Sitzung, verwaiste Bereiche zu
        try:  # #958: stand.json erst mit der vollstaendigen Warteliste, auch bei Ausnahme
            alles_ok = _abnahme_lauf(abnahme, wartend, jetzt) and alles_ok
            alles_ok = _epic_lauf(abnahme, wartend, jetzt) and alles_ok
            alles_ok = _abschluss_lauf(abnahme, wartend, jetzt) and alles_ok
        finally:  # #970: po_lauf vor _stand_wartet, damit beide dieselbe Liste sehen
            po_ok = dirigent_po.po_lauf(wartend["liste"], wartend["ausfall"], jetzt,
                                        wartend.get("teile") or {})
            _stand_wartet(stand, wartend)
            _stand_schreiben(stand, jetzt)
        alles_ok = po_ok and alles_ok
        alles_ok = dirigent_po.verwaiste(jetzt) and alles_ok
        if not wartend["ausfall"]:
            dirigent_stoerung.wartet_schreiben(wartend["liste"])
        alles_ok = _wiederholung_lauf(jetzt, auftraege) and alles_ok
        return 0 if alles_ok else 1


def _gesperrt(jetzt: float) -> set:
    """#963: Auslastung einmal je Lauf; gescheiterte Messung: Protokollzeile, keine Sperre."""
    import dirigent_rechner
    try:
        kapazitaet = dirigent_rechner.kapazitaet_holen()
    except Exception:
        kapazitaet = None
    if kapazitaet is None:
        _log({"schluessel": "kapazitaet"}, {"art": "kapazitaet"},
             "Auslastung nicht gemessen (lage.py --kapazitaet), keine Sperre", jetzt)
        return set()
    gesperrt = dirigent_rechner.sperren(kapazitaet)
    if gesperrt:
        _log({"schluessel": "kapazitaet"}, {"art": "kapazitaet", "gesperrt": sorted(gesperrt)},
             "ok", jetzt)
    return gesperrt


def _epic_lauf(abnahme: dict, wartend: dict, jetzt: float) -> bool:
    """#916: Epic-Abnahme einmal je Lauf. Wirft nie; False bei Fehlschritt."""
    import dirigent_epic
    try:
        ok, liste = dirigent_epic.lauf(dict(abnahme.get("epics") or {}),
                                       abnahme["erreichbar"], jetzt)
    except Exception as exc:
        _log({"schluessel": "epic-abnahme"}, {"art": "epic_abnahme"},
             f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return False
    wartend["liste"] += list(liste)
    return ok


def _abschluss_lauf(abnahme: dict, wartend: dict, jetzt: float) -> bool:
    """#919: Abschlussbericht einmal je Lauf (nach der Epic-Abnahme). Wirft nie."""
    import dirigent_abschluss
    try:
        ok, liste = dirigent_abschluss.lauf(dict(abnahme.get("epics") or {}),
                                            abnahme["erreichbar"], jetzt)
    except Exception as exc:
        _log({"schluessel": "epic-abschluss"}, {"art": "abschluss"},
             f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return False
    wartend["liste"] += list(liste)
    return ok


def _wiederholung_lauf(jetzt: float, auftraege: list) -> bool:
    """#916: Wiederholung ohne Wirkung am Laufende. Wirft nie; False bei Fehlschritt."""
    import dirigent_wiederholung
    try:
        return dirigent_wiederholung.lauf(jetzt, (auftraege[0] if auftraege else {}).get("repo"))
    except Exception as exc:
        _log({"schluessel": "wiederholung"}, {"art": "wiederholung"},
             f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return False
