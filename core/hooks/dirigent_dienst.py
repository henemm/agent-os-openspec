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
    """Auftrag anlegen (gleicher Auftrag zweimal = ein Eintrag); ValueError bei Unsinn.
    #1095: `bereich` = herdr-Bereich der aufrufenden (fuehrenden) Sitzung, auch nachgetragen;
    Rueckgabe: der gespeicherte Eintrag."""
    neu, bereich = _neuer_auftrag(repo, glieder), os.environ.get("HERDR_WORKSPACE_ID")

    def tun(liste):
        alt = next((a for a in liste if a.get("schluessel") == neu["schluessel"]), None)
        if alt is None:
            neu.update({"bereich": bereich} if bereich else {})
            return liste + [neu], neu
        if bereich and alt.get("bereich") != bereich:
            alt["bereich"] = bereich
            return liste, alt
        return None, alt
    return _aendern(tun)


def auftrag_list() -> list:
    daten = _lesen("auftraege.json", [])
    return [a for a in daten if isinstance(a, dict) and a.get("schluessel")] \
        if isinstance(daten, list) else []


def auftrag_remove(schluessel: str) -> bool:
    """#1098: auch `<Repo>#<N>`; unbekannt -> False, mehrdeutig -> ValueError."""
    def tun(liste):
        try:
            key = vorhaben_finden(schluessel, liste)["schluessel"]
        except Unbekannt:
            return None, False
        return [a for a in liste if a.get("schluessel") != key], True
    return _aendern(tun)


# --- Steuerung (#1098) --------------------------------------------------------

class Unbekannt(ValueError):
    """Kein Vorhaben zu diesem Text."""


@contextlib.contextmanager
def auftraege_sperre():
    """#1098: kurze Sperre `auftraege.lock` (blockierend, nicht verschachteln) um
    Lesen-Aendern-Schreiben der Auftragsliste und um Aufbau und Schreiben des Lagebilds.
    Nicht `dirigent.lock`: die haelt ein Lauf oft ueber eine Minute. Schliessen gibt frei."""
    ordner().mkdir(parents=True, exist_ok=True)
    with open(ordner() / "auftraege.lock", "a") as fd:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield


def _aendern(tun):
    """`tun(liste)` -> (neue Liste oder None = unveraendert, Ergebnis), unter der Sperre."""
    with auftraege_sperre():
        neu, ergebnis = tun(auftrag_list())
        if neu is not None:
            _schreiben("auftraege.json", neu)
        return ergebnis


def vorhaben_finden(text: str, liste: list) -> dict:
    """Voller Schluessel oder `<Repo>#<N>`: das Epic, sonst die einzige Kette mit diesem Glied."""
    text = str(text).strip()
    treffer = [a for a in liste if a.get("schluessel") == text]
    if treffer:  # F005: voller Schluessel (auch doppelt eingetragen) ist nie mehrdeutig
        return treffer[0]
    m = _GLIED_RE.match(text)
    if m and m.group(1):
        glied = f"{m.group(1)}#{int(m.group(2))}"
        treffer = [a for a in liste if a.get("schluessel") == f"epic:{glied}"] or [
            a for a in liste if a.get("art") == "kette" and glied in
            {f"{g.get('repo')}#{g.get('n')}" for g in a.get("glieder") or []}]
    if not treffer:
        raise Unbekannt(f"kein Auftrag {text}")
    if len(treffer) > 1:
        raise ValueError(f"mehrdeutig: {text} gehört zu "
                         f"{', '.join(a['schluessel'] for a in treffer)}; vollen Schlüssel angeben")
    return treffer[0]


def auftrag_anhalten(text: str, an: bool = True) -> str:
    """`angehalten` setzen bzw. entfernen; zweimal ist wirkungslos. Rueckgabe: Schluessel."""
    def tun(liste):
        a = vorhaben_finden(text, liste)
        if bool(a.get("angehalten")) == an:
            return None, a["schluessel"]
        if an:
            a["angehalten"] = True
        else:
            a.pop("angehalten", None)
            import dirigent_po  # F003: nach `weiter` beginnt die Stillstandsfrist neu
            dirigent_po.frist_neu(a["schluessel"])
        return liste, a["schluessel"]
    return _aendern(tun)


def auftrag_reihenfolge(texte: list) -> list:
    """Die genannten Vorhaben zuerst, der Rest behaelt seine Folge; doppelt -> ValueError."""
    def tun(liste):
        if not texte:
            raise ValueError("mindestens ein Vorhaben nötig")
        vorn = [vorhaben_finden(t, liste) for t in texte]
        keys = [a["schluessel"] for a in vorn]
        doppelt = sorted({k for k in keys if keys.count(k) > 1})
        if doppelt:
            raise ValueError(f"doppelt genannt: {', '.join(doppelt)}")
        return vorn + [a for a in liste if a["schluessel"] not in keys], keys
    return _aendern(tun)


def angehalten(auftrag: dict) -> bool:
    """Frisch aus der Auftragsliste (Befehl mitten im Lauf)."""
    return any(a.get("schluessel") == auftrag.get("schluessel") and a.get("angehalten")
               for a in auftrag_list())


# --- Austauschbare I/O-Stellen ----------------------------------------------

def eigener_rechner() -> str:
    """Name dieses Rechners (#1049: `OPENSPEC_DIRIGENT_RECHNER`, sonst laut Rechnerdatei)."""
    import dirigent_rechner
    return dirigent_rechner.eigener()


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
            "titel": str(issue.get("title") or ""),  # #1095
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


def ist_sammeln(auftrag: dict, soll: list, jetzt: float, nur_lesen: bool = False) -> dict:
    """Ist je beteiligtem Repo ueber `dirigent._ist`, zusammengefuehrt (Ausfall gewinnt).
    #963: Sitzungen aller bekannten Rechner; `plaetze` laut rechner.json, unbekannte und
    mobile, ausgeschaltete Rechner ohne Plaetze und ohne Ausfall (`ausgeschlossen`).
    #1062: `nur_lesen` (Probelauf) schreibt `dirigent-seit.state` nicht."""
    import dirigent
    import dirigent_rechner
    cfg, bekannt = dirigent_rechner.laden(), dirigent_rechner.bekannte_holen()
    plaetze = dirigent_rechner.plaetze(cfg)
    repos = list(dict.fromkeys([s.get("repo") for s in soll if not s.get("fremd")]  # #982
                               + [auftrag.get("repo")]))
    out: dict = {"sitzungen": [], "claims": [], "erreichbar": {}, "besetzt": [],
                 "arbeitend": [], "erkannt": [], "ruhend": []}
    for repo in [r for r in repos if r]:
        teil = [s for s in soll if s.get("repo") == repo]
        d = {"repo": repo, "plaetze": dict(plaetze), "gestartet_um": {},
             "rechner": dirigent_rechner.zusatz(bekannt, cfg)}
        ist = dirigent._ist(repo_ordner(repo), d, teil, jetzt,
                            **({"nur_lesen": True} if nur_lesen else {}))
        out["sitzungen"] += [dict(s, repo=repo) for s in ist.get("sitzungen") or []]
        for k in ("arbeitend", "erkannt", "ruhend"):  # #969, #1012: alle Projekte, je Pane einmal
            da = {(a.get("rechner"), a.get("pane")) for a in out[k]}
            out[k] += [a for a in ist.get(k) or [] if (a.get("rechner"), a.get("pane")) not in da]
        out["besetzt"] += [dict(b, repo=repo)  # #938: ohne Token; #1075: mit Repo
                           for b in ist.get("besetzt") or []]
        out["claims"] += list(ist.get("claims") or [])
        for r, ok in (ist.get("erreichbar") or {}).items():
            out["erreichbar"][r] = out["erreichbar"].get(r, True) and ok
    zuordnung = dirigent_rechner.arbeitsordner_zuordnung(cfg)  # #1046 AC-7: Plugin-Datei
    zugeordnet = {r for z in zuordnung.values() for r in z.values()}
    eigene = {s.get("repo") for s in soll if not s.get("fremd") and s.get("status") == "open"
              and "status:deferred" not in (s.get("labels") or [])}  # F002
    out["arbeitsordner"] = bool(eigene) and eigene <= zugeordnet  # #1046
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
def _sperre(warten_s: float = 0):
    """`flock` nicht blockierend auf `dirigent.lock`; liefert False, wenn belegt.
    #1035: `warten_s` > 0 versucht es so lange erneut (halbsekuendlich)."""
    ordner().mkdir(parents=True, exist_ok=True)
    ende = time.monotonic() + float(warten_s)
    with open(ordner() / "dirigent.lock", "a") as fd:
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= ende:
                    yield False
                    return
                time.sleep(min(0.5, max(0.0, ende - time.monotonic())))
        try:
            yield True
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)


def _zustand_lesen(jetzt: float) -> dict:
    """Frische Starts (`repo#n` -> {repo, n, rechner, ts}), aeltere fallen heraus;
    #913: `angestossen` (`rechner|pane` -> {next, ts}); #922: `leisten` (Auftragsschluessel ->
    {ws, pane, label} alter Leisten-Bereiche, #936: werden einmal geschlossen);
    #943: `starts` (`rechner|pane` -> {ts}) gestarteter Sitzungen, juenger als 7 Tage;
    #902: `geweckt` (`rechner|pane` -> {bis, ts}); #1012: `limit` (`rechner|pane` -> {bis,
    rechner, ...}) und `limit_alt` (`rechner|pane` -> alte Meldung), siehe dirigent_limit;
    #1061: `ohne_kennung` (`rechner|pane` -> {issue, ts}) gemeldeter Sitzungen ohne Kennung."""
    import dirigent
    roh = _lesen("zustand.json", {})
    roh = roh if isinstance(roh, dict) else {}
    gestartet, angestossen, leisten, starts, geweckt, limit, alt, ohne = (roh.get(k) for k in (
        "gestartet", "angestossen", "leisten", "starts", "geweckt", "limit", "limit_alt",
        "ohne_kennung"))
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
            if isinstance(geweckt, dict) else {},
            "limit": {k: e for k, e in limit.items() if isinstance(e, dict)}
            if isinstance(limit, dict) else {},
            "limit_alt": {k: z for k, z in alt.items() if isinstance(z, str)}
            if isinstance(alt, dict) else {},
            "ohne_kennung": {k: e for k, e in ohne.items() if isinstance(e, dict)}
            if isinstance(ohne, dict) else {}}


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
                     "grund": st.get("grund"), "titel": st.get("titel") or "",
                     "vorgaenger": [] if vorher is None else [vorher]})
        offen = _vorgaenger_offen(g["repo"], st.get("text")) \
            if soll[-1]["status"] == "open" else []
        if offen:
            soll[-1]["vorgaenger_extern_offen"], soll[-1]["vorgaenger_extern"] = True, offen
        vorher = int(g["n"])
    return soll


def _vorgaenger_offen(repo: str, text) -> list:
    """#938: offene Issues (`repo#n`, #1095), auf die `wartet auf <Ref>` / `blocked by <Ref>`
    im Issue-Text zeigt. gh-Fehler blockieren nicht (wie beim Epic)."""
    import shutil
    import dirigent
    refs = dirigent._VORGAENGER_RE.findall(str(text or ""))
    if not refs:
        return []
    gh = shutil.which("gh") or "gh"  # fehlt gh: _extern_offen faengt den Fehler ab
    root, deadline = repo_ordner(repo), time.monotonic() + 30
    return [f"{r.split('/')[-1] or repo}#{int(v)}" for r, v in refs
            if dirigent._extern_offen(gh, root, r, int(v), deadline)]


def _eigen_paare(soll: list) -> set:
    """(Repo, Issue) der eigenen Teile; #982: fremde Teile zaehlen nur im Soll mit."""
    return {(s.get("repo"), int(s["n"])) for s in soll if not s.get("fremd")}


def _vorbereiten(auftrag: dict, soll: list, ist: dict, zustand: dict) -> tuple:
    """(ist mit frischen Starts, begrenzte Plaetze, freie Plaetze). #969: frische Starts
    anderer Auftraege (`gestartet_fremd`) belegen nur Plaetze, keine Issue-Nummern."""
    import dirigent
    import dirigent_rechner
    gestartet, fremd = _starts(soll, zustand)
    ist = dict(ist, gestartet=gestartet, gestartet_fremd=fremd,
               angestossen=dict(zustand.get("angestossen") or {}),
               geweckt=dict(zustand.get("geweckt") or {}),
               ohne_kennung=dict(zustand.get("ohne_kennung") or {}))  # #1061
    offen = next((s for s in soll if s.get("status") == "open" and not s.get("fremd")), None)
    ort_repo = (offen or {}).get("repo") or auftrag.get("repo")
    cfg = ist.get("rechner_cfg") or dirigent_rechner.laden()
    basis = dict(ist.get("plaetze") or dirigent_rechner.plaetze(cfg))  # #963: ist_sammeln
    basis = dirigent_rechner.ordnerplaetze(ort_repo, basis, cfg)
    begrenzt = dirigent.ortsregel(ort_repo, basis, cfg)  # #1049
    return ist, begrenzt, basis


def _starts(soll: list, zustand: dict) -> "tuple[dict, list]":
    """Frische Starts: eigene ({Issue: {rechner, ts, repo}}) und die anderer Auftraege."""
    eigen = _eigen_paare(soll)
    alle = list(zustand["gestartet"].values())
    gestartet = {int(g["n"]): {"rechner": g.get("rechner"), "ts": g.get("ts"),
                               "repo": g.get("repo")}
                 for g in alle if (g.get("repo"), int(g.get("n") or 0)) in eigen}
    return gestartet, [dict(g) for g in alle if (g.get("repo"), int(g.get("n") or 0)) not in eigen]


def _starten(aktion: dict, repos: dict, zustand: dict, jetzt: float) -> "tuple[bool, str]":
    import dirigent_rechner
    import herdr_bridge
    n, rechner = int(aktion["issue"]), aktion.get("rechner")
    repo = repos.get(n)
    machine = None if rechner == eigener_rechner() else rechner
    info: dict = {}
    cwd = dirigent_rechner.ordner(repo, rechner, dirigent_rechner.laden()) or repo_ordner(repo)
    key = herdr_bridge._plugin_key()  # #981: voller Name, Kurzbefehl fehlt mancherorts
    import dirigent_fehlstart  # #1035 F011: Kurzbefehl nach "Unknown command"
    kurz = dirigent_fehlstart.kurzbefehl(repo, n)
    befehl = f"/{key.split('@')[0]}:00-intake" if key and not kurz else "/00-intake"
    ok, grund = herdr_bridge.start_session_remote(f"{befehl} #{n}", cwd,
                                                  f"#{n}", machine, info=info, track=False)
    if ok:
        zustand["gestartet"][f"{repo}#{n}"] = {"repo": repo, "n": n, "rechner": rechner,
                                               "ts": jetzt}
        if info.get("pane"):  # #943: Pane merken, verwaiste() prueft sie mit
            zustand.setdefault("starts", {})[f"{rechner}|{info['pane']}"] = {"ts": jetzt}
            # #981: Annahme des Starts pruefen
            dirigent_fehlstart.merken(repo, n, rechner, info["pane"], jetzt)
            import dirigent_fenster  # #1071: Fenster und Aufgabe fuer den Schliesslauf
            dirigent_fenster.merken(repo, n, rechner, info["pane"])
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
    if art == "melden_pausiert":  # #1012: nicht protokolliert
        return True, False
    if art not in ("starten", "schliessen", "anstossen", "wecken"):
        _log(auftrag, aktion, "ok", jetzt)  # melden_*, fehler: Stoerungen in #897
        if art == "melden_ohne_kennung":  # #1061: einmal je Fenster und Aufgabe
            zustand.setdefault("ohne_kennung", {})[
                f"{aktion.get('rechner')}|{aktion.get('pane')}"] = {
                "issue": aktion.get("issue"), "ts": jetzt}
        return True, False
    if art == "starten":  # #960: Repo in Aktion, Schluessel `starten|<repo>#<n>`
        aktion["repo"] = repos.get(int(aktion["issue"])) or auftrag.get("repo")
    if art == "starten" and angehalten(auftrag):  # #1098: frisch vor jedem Start
        return True, False
    if art == "starten" and _fehlstart_gesperrt(aktion):
        return True, False  # #981: ohne Protokoll (sonst zaehlte die Wiederholung mit)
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


def _fehlstart_gesperrt(aktion: dict) -> bool:
    """#981: nach zwei Fehlstarts kein Start, bis die Sperre endet."""
    import dirigent_fehlstart
    return dirigent_fehlstart.gesperrt(aktion.get("repo"), aktion.get("issue"))


def _anstoss_verfall(ist: dict, zustand: dict) -> None:
    """#913: Vermerke sichtbarer Sitzungen fallen weg, sobald sie nicht mehr stehen oder
    `next` anders ist (nur diese Sitzungen; andere Auftraege bleiben unberuehrt).
    #967: auch, solange ein Hintergrundlauf laeuft."""
    if not anstoss_verfall_rein(ist, zustand):
        return
    try:
        _schreiben("zustand.json", zustand)
    except OSError:
        pass


def anstoss_verfall_rein(ist: dict, zustand: dict) -> bool:
    """Reiner Teil von `_anstoss_verfall` (#1062): Vermerke nur in `zustand` entfernen,
    nichts schreiben; True, wenn sich etwas aenderte."""
    import dirigent
    angestossen = zustand.setdefault("angestossen", {})
    weg = [dirigent.anstoss_key(s) for s in ist.get("sitzungen") or []
           if dirigent.anstoss_key(s) in angestossen
           and (not dirigent.stehend(s) or s.get("hintergrund")
                or angestossen[dirigent.anstoss_key(s)].get("next") != s.get("next"))]
    for key in weg:
        angestossen.pop(key, None)
    return bool(weg)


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


def _stand_eintrag(auftrag: dict, soll: list, zeilen: list, jetzt: float) -> dict:
    """#936: Stand eines Auftrags: erledigte/alle Teile, laufende (Sitzung, auch ohne Token,
    oder frischer Start), naechste; #1095: beides aus der Zuordnung `zeilen` des Lagebilds
    (#988: gesperrte Issues dort schon `wartet`). Wartende traegt `_stand_wartet` nach."""
    import dirigent
    laeuft = [f"{z['repo']}#{z['n']}" for z in zeilen if z["pane"] or z["rechner"]]
    naechste = [f"{z['repo']}#{z['n']}" for z in zeilen if z["zustand"] == "als_naechstes"]
    return {"vorhaben": _vorhaben(auftrag), "fertig": sum(1 for s in soll if dirigent._erledigt(s)),
            "von": len(soll), "laeuft": laeuft,
            "als_naechstes": naechste,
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
    for key, anker in (wartend.get("anker_ausfall") or {}).items():  # #1144: Ausfall
        if key in stand:
            stand[key]["wartet_auf_po"] = list(dict.fromkeys(
                list(stand[key].get("wartet_auf_po") or []) + list(anker)))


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


def _auftrag_ende(auftrag: dict, soll: list, ist: dict, stand: dict, jetzt: float,
                  zustand: dict, lage: dict) -> None:
    """#936: Stand eintragen oder, wenn erledigt, Auftrag abmelden. #1095: Zuordnung mit den
    Starts dieses Laufs; dieselbe Zeilen gehen in `stand.json` und ins Lagebild (`lage`)."""
    import dirigent_fehlstart
    import dirigent_lagebild
    auftrag = _mit_abschluss(auftrag)  # #919: offene Abschluss-Sitzung haelt den Auftrag
    ist = dict(ist, gestartet=_starts(soll, zustand)[0])
    zeilen = dirigent_lagebild.zeilen(soll, ist, ist["gestartet"])
    if _auftrag_erledigt(auftrag, soll):
        _abmelden(auftrag, stand, jetzt)  # Schlusszeilen nur fuer die Ereignisse (F007)
        lage.setdefault("abgemeldet", {})[auftrag["schluessel"]] = {
            "schluessel": auftrag["schluessel"], "zeilen": zeilen}
        return
    for z in zeilen:  # #988: gesperrte Issues starten nicht
        if z["zustand"] == "als_naechstes" and dirigent_fehlstart.gesperrt(z["repo"], z["n"]):
            z["zustand"], z["grund"] = "wartet", "Startsperre nach Fehlstarts"
    stand[auftrag["schluessel"]] = _stand_eintrag(auftrag, soll, zeilen, jetzt)
    lage.setdefault("vorhaben", {})[auftrag["schluessel"]] = dirigent_lagebild.vorhaben(
        auftrag, zeilen, jetzt, lage, ist)
    lage["ist"] = ist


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


def _auftrag_lauf(auftrag: dict, zustand: dict, jetzt: float,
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
        dirigent_stoerung.anker_eintragen(auftrag, wartend, liste=False)  # #1144
        wartend["ausfall"] = True  # #1095: Lagebild behaelt die letzten Zeilen (`ausfall`)
        return False
    import dirigent_ausfall  # #983: Erreichbarkeit fuer die Ausfall-Meldung am Laufende
    dirigent_ausfall.sammeln(wartend, ist.get("erreichbar"))
    wartend.setdefault("teile", {})[auftrag.get("schluessel")] = _teile(auftrag, soll)  # #958
    soll, abnahme_ok = _abnahme_markieren(auftrag, soll, ist, jetzt, abnahme)
    if auftrag.get("art") == "epic" and abnahme_ok:  # #916: Epic-Abnahme am Laufende
        abnahme.setdefault("epics", {})[f"{auftrag['repo']}#{int(auftrag['epic'])}"] = {
            "repo": auftrag["repo"], "n": int(auftrag["epic"]), "soll": list(soll)}
    ist = _ohne_fragesitzungen(ist)
    import dirigent_fehlstart  # #981: nicht angenommene Starts vor der Planung
    ist, fehlstarts = dirigent_fehlstart.pruefen(auftrag, soll, ist, jetzt)
    import dirigent_lagebild  # #1095 F002: Aufgaben auf nicht erreichbaren Rechnern halten
    ist = dirigent_lagebild.halten(auftrag, ist, wartend.setdefault("lagebild", {}))
    ist = dict(ist, angehalten=angehalten(auftrag))  # #1098: keine Starts, kein Stillstand
    _anstoss_verfall(ist, zustand)
    ist, begrenzt, frei = _vorbereiten(auftrag, soll, ist, zustand)
    eigene = _eigene(auftrag, soll, wartend.setdefault("zustaendig", {}))  # #968
    ist_plan = dict(ist, **_limit_ist(ist, zustand, jetzt, wartend, gesperrt))  # #1012
    roh = dirigent.plan(soll, ist_plan, begrenzt, jetzt, frei=frei)  # #968: ungefiltert
    aktionen = dirigent.plan(soll, dict(ist_plan, eigene=eigene), begrenzt, jetzt, frei=frei)
    ist = dict(ist, ohne_platz=dirigent.ohne_platz(soll, ist_plan, begrenzt, jetzt,
                                                   frei=frei))  # #969: volle Rechner
    repos = _nr_repos(soll)
    alles_ok = abnahme_ok
    sitz_repos = {(s.get("rechner"), s.get("pane")): s.get("repo")  # #966
                  for s in ist.get("sitzungen") or [] if s.get("pane")}
    for aktion in aktionen:
        alles_ok = _ausfuehren(auftrag, aktion, repos, zustand, jetzt,
                               sitz_repos)[0] and alles_ok
    still, still_ok = dirigent_po.stillstand(auftrag, soll, ist, roh, jetzt)  # #943, #968
    unklar = aktionen + still + fehlstarts
    alles_ok = dirigent_stoerung.aufraeumen(auftrag, unklar, jetzt, repos, roh) and alles_ok
    alles_ok = (dirigent_stoerung.behandeln(auftrag, unklar, jetzt, repos, roh=roh)
                and alles_ok and still_ok)
    wartend["liste"] += dirigent_stoerung.wartend(aktionen, repos, auftrag)
    dirigent_stoerung.anker_eintragen(auftrag, wartend)  # #1144
    _auftrag_ende(auftrag, soll, ist, {} if stand is None else stand, jetzt, zustand,
                  wartend.setdefault("lagebild", {}))
    return alles_ok


def _limit_beobachten(ist: dict, zustand: dict, jetzt: float, wartend: dict) -> set:
    """#1012: Bildschirme dieses Ist pruefen; Rechner am Nutzungslimit. Wirft nie."""
    import dirigent_limit
    lauf = wartend.setdefault("limit", {"gesehen": set(), "repos": set()})
    try:
        dirigent_limit.beobachten(dirigent_limit.kandidaten(ist, lauf["repos"]), zustand,
                                  jetzt, lauf["gesehen"])
        _zustand_sichern(zustand)
        return dirigent_limit.gesperrt(zustand.get("limit"), jetzt)
    except Exception as exc:
        _log({"schluessel": "limit"}, {"art": "limit"},
             f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return set()


def _limit_ist(ist: dict, zustand: dict, jetzt: float, wartend: dict, gesperrt) -> dict:
    """#1012: Bildschirme pruefen; `gesperrt` samt Limit-Rechnern und `limit` fuer `plan`.
    Der Zustand ist danach gesichert (Stoerungen lesen die Sperre von dort)."""
    limit_gesperrt = _limit_beobachten(ist, zustand, jetzt, wartend)
    return {"gesperrt": set(gesperrt or ()) | limit_gesperrt,
            "limit": dict(zustand.get("limit") or {})}


def _limit_vorab(auftraege: list, zustand: dict, jetzt: float, wartend: dict) -> None:
    """#1012: Sitzungen je Repo nur zur Limit-Erkennung lesen, damit die Sperre feststeht,
    bevor ein Auftrag handelt (Soll leer: keine gh-Abfragen; die Runde holt frisch)."""
    for repo in dict.fromkeys(a.get("repo") for a in auftraege):
        auftrag = next(a for a in auftraege if a.get("repo") == repo)
        try:
            ist = ist_sammeln(auftrag, [], jetzt)
        except Exception:
            continue  # Ausfall meldet die Runde des Auftrags selbst
        _limit_beobachten(_ohne_fragesitzungen(ist), zustand, jetzt, wartend)


def _limit_lauf(zustand: dict, jetzt: float, wartend: dict, auftraege: list,
                ende: bool) -> bool:
    """#1012: Laufbeginn: eigene Sondersitzungen pruefen; Laufende: fortsetzen,
    `limit.json`. Wirft nie; False bei Sendefehler."""
    import dirigent_limit
    try:
        if not ende:
            wartend["limit"] = {"gesehen": set(),
                                "repos": {a.get("repo") for a in auftraege}
                                | {g.get("repo") for a in auftraege
                                   for g in a.get("glieder") or []}}
            dirigent_limit.beobachten(dirigent_limit.sonder_kandidaten(), zustand, jetzt,
                                      wartend["limit"]["gesehen"])
            _zustand_sichern(zustand)
            _limit_vorab(auftraege, zustand, jetzt, wartend)
            return True
        ok = dirigent_limit.abschluss(zustand, jetzt)
        _zustand_sichern(zustand)
        return ok
    except Exception as exc:
        _log({"schluessel": "limit"}, {"art": "limit"},
             f"fehler: {type(exc).__name__}: {str(exc)[:150]}", jetzt)
        return True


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
        if not _rechner_pruefen(jetzt):  # #1049: kaputte Rechnerdatei -> nichts tun
            return 1
        auftraege, zustand = auftrag_list(), _zustand_lesen(jetzt)
        _leisten_schliessen(zustand, jetzt)  # #936: alte Bereiche einmal zu
        import dirigent_registrierung  # #966: vor der Planung, auch ohne Auftrag
        frei_ok = dirigent_registrierung.lauf(zustand, jetzt)
        stand = _stand_lesen({a.get("schluessel") for a in auftraege})
        wartend, abnahme = {"liste": [], "ausfall": False}, _neue_abnahme()
        wartend["bekannt"] = {a.get("schluessel") for a in auftraege}  # #1098
        _limit_lauf(zustand, jetzt, wartend, auftraege, ende=False)  # #1012
        import dirigent_fenster  # #1071: Fenster ohne Token, auch ohne Auftrag
        frei_ok = dirigent_fenster.lauf(jetzt, auftraege) and frei_ok
        if not auftraege:
            frei_ok = _limit_lauf(zustand, jetzt, wartend, [], ende=True) and frei_ok
            _stand_schreiben(stand, jetzt)
            _lagebild_schreiben(wartend, zustand, jetzt)
            print("kein Auftrag")
            return 0 if frei_ok else 1
        import dirigent_stoerung
        alles_ok, gesperrt = frei_ok, _gesperrt(jetzt)
        for auftrag in auftraege:
            alles_ok = _auftrag_lauf(auftrag, zustand, jetzt, wartend,
                                     abnahme, stand, gesperrt) and alles_ok
        alles_ok = _limit_lauf(zustand, jetzt, wartend, auftraege, ende=True) and alles_ok
        import dirigent_limit
        for r in set(gesperrt) | dirigent_limit.gesperrt(zustand.get("limit"), jetzt):
            # #963: auch Abnahme-/Epic-Starts nicht auf gesperrte Rechner; #1012: Limit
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
            _lagebild_schreiben(wartend, zustand, jetzt)
        alles_ok = po_ok and alles_ok
        import dirigent_ausfall  # #983: Rechner-Ausfall an den PO
        alles_ok = dirigent_ausfall.lauf(wartend.get("rechner"), jetzt) and alles_ok
        alles_ok = dirigent_po.verwaiste(jetzt) and alles_ok
        if not wartend["ausfall"]:
            dirigent_stoerung.wartet_schreiben(wartend["liste"])
        else:  # #1144: alter Stand bleibt, wartende Anker kommen dazu
            dirigent_stoerung.wartet_ergaenzen(wartend.get("anker") or [])
        alles_ok = _wiederholung_lauf(jetzt, auftraege) and alles_ok
        return 0 if alles_ok else 1


def _lagebild_schreiben(wartend: dict, zustand: dict, jetzt: float) -> None:
    """#1095: `lagebild.json` aus den Zuordnungen dieses Laufs; wirft nie."""
    import dirigent_lagebild
    dirigent_lagebild.schreiben(wartend.get("lagebild") or {}, wartend,
                                list(zustand.get("gestartet", {}).values()), jetzt)


def _rechner_pruefen(jetzt: float) -> bool:
    """#1049: kaputte Rechnerdatei -> Protokollzeile mit Pfad und Grund, False. Im Uebergang
    (#1050) einmal am Tag ein Hinweis mit dem neuen Pfad."""
    import dirigent_rechner
    grund = dirigent_rechner.fehler()
    if grund:
        _log({"schluessel": "rechner"}, {"art": "rechner"}, f"fehler: {grund}", jetzt)
        print(grund)
        return False
    tag = time.strftime("%Y-%m-%d", time.localtime(jetzt))
    if dirigent_rechner.uebergang() and _lesen("rechner_hinweis.json", {}) != {"tag": tag}:
        _log({"schluessel": "rechner"}, {"art": "rechner_hinweis"},
             f"Hinweis: Rechner bitte in {dirigent_rechner.datei()} eintragen "
             "(docs/dirigent.md); bis dahin gelten die alten Dateien", jetzt)
        _schreiben("rechner_hinweis.json", {"tag": tag})
    return True


def _gesperrt(jetzt: float) -> set:
    """#963: Auslastung einmal je Lauf; gescheiterte Messung: Protokollzeile, keine Sperre."""
    import dirigent_rechner
    try:
        kapazitaet = dirigent_rechner.kapazitaet_holen()
    except Exception:
        kapazitaet = None
    if kapazitaet is None:
        _log({"schluessel": "kapazitaet"}, {"art": "kapazitaet"},
             "Auslastung nicht gemessen (kein Rechner messbar), keine Sperre", jetzt)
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
