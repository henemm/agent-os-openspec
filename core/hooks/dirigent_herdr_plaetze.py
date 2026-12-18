"""Plaetze des neuen Dirigenten auf allen Rechnern (#1153): Rechner-Zuordnung der Terminals,
Belegung, Ortswahl und Start unter einer Dateisperre. Rechner und Plaetze kommen aus
`dirigent_rechner` (Reihenfolge von `rechner.json`); der eigene Rechner ist immer lokal."""
import fcntl
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent_dienst as dd  # noqa: E402
import dirigent_rechner as dr  # noqa: E402

L_TICKET, L_PRUEF = "openspec.dirigent_ticket", "openspec.dirigent_pruefung"
RUHEND = ("idle", "done", "blocked")
LAGEBILD_MAX_S = 15 * 60  # ab diesem Alter gilt der alte Dirigent als aus (#1154)


def hc_namen(cfg: dict) -> dict:
    """{hc-Name: Rechner} der anderen Rechner: Feld `hc`, sonst `ssh`."""
    eigen = dr.eigener(cfg)
    return {w.get("hc") or w.get("ssh"): r for r, w in cfg.items()
            if r != eigen and isinstance(w, dict) and (w.get("hc") or w.get("ssh"))}


def rechner_von(adr, cfg: dict) -> "str | None":
    """Rechner eines Terminals: ohne Vorsilbe der eigene, sonst laut hc-Name (unbekannt: None)."""
    adr = str(adr or "")
    return hc_namen(cfg).get(adr.split("/", 1)[0]) if "/" in adr else dr.eigener(cfg)


def lesbar(cfg: dict, maschinen) -> set:
    """Rechner, deren Terminals `hc ls` gerade zeigt: der eigene und alle `connected`."""
    da = {m.get("name") for m in maschinen or [] if isinstance(m, dict)
          and m.get("state") == "connected"}
    return {dr.eigener(cfg)} | {r for h, r in hc_namen(cfg).items() if h in da}


def _alt_belegt(name: str) -> int:
    """`plaetze - frei` des alten Dirigenten laut Lagebild, nur erreichbare Rechner und nur
    aus einem frischen Lagebild (fehlt es oder ist es veraltet: 0, #1154)."""
    lage = dd._lesen("lagebild.json", None)
    zeit = lage.get("zeitpunkt") if isinstance(lage, dict) else None
    if not isinstance(zeit, (int, float)) or time.time() - zeit >= LAGEBILD_MAX_S:
        return 0
    for x in (lage.get("rechner") if isinstance(lage, dict) else None) or []:
        p, f = (x.get("plaetze"), x.get("frei")) if isinstance(x, dict) else (None, None)
        if (x.get("name") == name and x.get("erreichbar") and isinstance(p, int)
                and isinstance(f, int)):
            return max(0, p - f)
    return 0


def frei(repo: str, cfg: dict, terms: list, gemerkt=()) -> dict:
    """{Rechner: freie Plaetze}: Dirigenten-Sitzungen, sonstige arbeitende Claude-Terminals,
    in dieser Runde gestartete (solange `hc ls` sie noch nicht fuehrt) und der alte Dirigent.
    Ohne `rechner.json` (nur der eigene Rechner mit 1 Platz) gilt wie in #1150 der Platz des
    Epics: sonstige Claude-Terminals und das Lagebild zaehlen dann nicht."""
    ich, belegt = os.environ.get("HC_TERMINAL_ID"), dict.fromkeys(cfg, 0)
    sonstige = cfg != {dr.systemname(): {"plaetze": 1}}
    adressen = {t.get("address") for t in terms}
    for info in terms:
        r, lab = rechner_von(info.get("address"), cfg), info["labels"]
        st = info.get("status") if isinstance(info.get("status"), dict) else {}
        claude = sonstige and st.get("app") and st.get("state") not in RUHEND
        if r in belegt and info.get("address") != ich and (
                lab.get(L_TICKET) or lab.get(L_PRUEF) or claude):
            belegt[r] += 1
    for adr, r in gemerkt:
        belegt[r] += adr is None or adr not in adressen
    return {r: n - belegt[r] - (sonstige and _alt_belegt(r))
            for r, n in dr.repo_plaetze(repo, cfg).items()}


def arbeitsordner(repo: str, r: str, cfg: dict) -> "str | None":
    """#1111: Ordner des Repos auf Rechner `r` laut `ordner` in rechner.json, nie ersatzweise
    der Repo-Ordner; nur der eigene Rechner ganz ohne `ordner` nimmt den Standardordner."""
    pfad = dr.ordner(repo, r, cfg)
    if r != dr.eigener(cfg):
        return pfad
    if pfad is None and (cfg.get(r) or {}).get("ordner") is None:
        return dd.repo_ordner(repo)
    return os.path.expanduser(pfad) if pfad else None


def _ziel(repo: str, r: str, cfg: dict) -> "tuple | None":
    """() lokal im Standardordner, (None, Ordner) lokal sonst, (hc-Name, Ordner) remote; None,
    wenn der Rechner nichts aufnehmen kann (#1111: kein Ordner fuer das Repo)."""
    if r == dr.eigener(cfg):
        pfad = arbeitsordner(repo, r, cfg)
        return None if not pfad else () if pfad == dd.repo_ordner(repo) else (None, pfad)
    name = (cfg.get(r) or {}).get("hc") or (cfg.get(r) or {}).get("ssh")
    pfad = dr.ordner(repo, r, cfg)
    return (name, pfad) if name and pfad else None


def waehlen(repo: str, s: dict, cfg: dict, frei_: dict, lesbar_: set, gesperrt: set,
            ort: "str | None") -> "tuple[str | None, str]":
    """(Rechner, Grund): erster passender Rechner in Dateireihenfolge, sonst None und warum."""
    labels = s.get("labels") or []
    erlaubt = [r for r in cfg if (ort or r) == r and (
        not any(str(x).startswith("ort:") for x in labels) or dr.ort_label(r) in labels)]
    moeglich = [r for r in erlaubt if dr.repo_plaetze(repo, cfg).get(r, 0) > 0
                and _ziel(repo, r, cfg) is not None]
    weg = [r for r in moeglich if r not in lesbar_ and (ort or not cfg[r].get("mobil"))]
    if weg:
        return None, f"Rechner {', '.join(weg)} nicht lesbar"
    for r in moeglich:
        if r in lesbar_ and r not in gesperrt and frei_.get(r, 0) > 0:
            return r, ""
    if not moeglich:
        return None, "kein erlaubter Rechner mit Ordner und Plaetzen"
    return None, "kein Platz frei auf " + ", ".join(moeglich)


def _sperre():
    pfad = dd.ordner() / "plaetze.lock"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    f = open(pfad, "a")
    fcntl.flock(f, fcntl.LOCK_EX)
    return f  # schliessen gibt die Sperre frei


def starten(dh, repo: str, epic: int, s: dict, cfg: dict, gesperrt: set, zustand: dict,
            gemerkt: list) -> str:
    """Unter `plaetze.lock`: frisch zaehlen, Rechner waehlen, `hc run` (#1153)."""
    n = s["n"]
    with _sperre():
        terms, maschinen = dh._bild()
        if terms is None:
            return f"#{n}: hc nicht lesbar, kein Start"
        ort = zustand.setdefault("ort", {})
        r, grund = waehlen(repo, s, cfg, frei(repo, cfg, terms, gemerkt),
                           lesbar(cfg, maschinen), gesperrt, ort.get(n))
        if r is None:
            return f"#{n}: startet nicht ({grund})"
        ort[n] = r  # vor dem Start: gilt auch bei „Start unklar“
        zeile, adr = dh._starten(repo, epic, n, terms, zustand, _ziel(repo, r, cfg))
        gemerkt.append((adr, r))
    return zeile


def lokal_frei(dh, repo: str, cfg: dict, gesperrt: set) -> bool:
    """Frische Zaehlung: ist auf dem eigenen Rechner ein Platz frei (Pruefsitzung, #1152)?"""
    terms = dh._bild()[0]
    eigen = dr.eigener(cfg)
    return terms is not None and eigen not in gesperrt and frei(repo, cfg, terms).get(eigen, 0) > 0
