#!/usr/bin/env python3
"""Abnahme jedes geschlossenen Issues gegen sein eigentliches Ziel (#915).

Der Dienst (`dirigent_dienst.run`) ruft je Auftrag `markieren` (Statusuebergaenge aus dem
Soll, Feld `abnahme` je Soll-Eintrag fuer `dirigent.plan()`) und am Ende des Laufs einmal
`lauf` (Vorpruefung, Abnahmesitzung, Ergebnis, Oeffnen, Schliessen). Ablage `abnahmen.json`
im Datenordner: `repo#n` -> {status, versuche, seit, pane, rechner, befund, ...}.

Status: `offen` -> `geschlossen` -> `laeuft` -> `erreicht` | `nicht_erreicht` | `po`.
Abnahmepflichtig ist nur, was der Dienst selbst offen gesehen hat.

Austauschbare I/O-Stellen (Modulattribute): `verknuepfte_prs`, `hat_release_workflow`,
`letztes_release`, `kommentare`, `issue_oeffnen`; Kommentare ueber
`dirigent_dienst.issue_kommentar`, Sitzungen ueber `herdr_bridge`.
"""

import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ABLAGE = "abnahmen.json"
MAX_SITZUNGEN = 2
RELEASE_WARTEN_S = 30 * 60
IDLE_S = 30 * 60
SCHREIBRECHT = ("OWNER", "MEMBER", "COLLABORATOR")
STEHEND = ("idle", "done")
STOERUNG = "abnahme_ohne_ergebnis"
HG_FELDER = ("hg_seit", "hg_zuletzt", "hg_ende")  # #979: Hintergrundlauf der Ruhephase
_KEY_RE = re.compile(r"^([A-Za-z0-9_.-]+)#(\d+)$")
_SPEC_RE = re.compile(r"^docs/specs/.+\.md$")
_KASTEN_OFFEN_RE = re.compile(r"^\s*[-*]\s+\[ \]")
_ERGEBNIS = {"abnahme: erreicht": "erreicht", "abnahme: nicht erreicht": "nicht_erreicht"}
_LOG_AUFTRAG = {"schluessel": "abnahme"}
_PRS_QUERY = (
    "query($owner:String!,$name:String!,$n:Int!){repository(owner:$owner,name:$name){"
    "issue(number:$n){closedByPullRequestsReferences(first:20,includeClosedPrs:true){"
    "nodes{number state merged mergedAt files(first:100){nodes{path changeType}}}}}}}")


def _dd():
    import dirigent_dienst
    return dirigent_dienst


def _log(aktion: dict, ergebnis: str, jetzt: float) -> None:
    _dd()._log(_LOG_AUFTRAG, aktion, ergebnis, jetzt)


def _kurz(exc: Exception) -> str:
    return f"{type(exc).__name__}: {str(exc)[:150]}"


# --- Ablage ------------------------------------------------------------------

def ablage() -> dict:
    daten = _dd()._lesen(ABLAGE, {})
    return {k: v for k, v in daten.items() if isinstance(v, dict)} \
        if isinstance(daten, dict) else {}


def ablage_pfad() -> Path:
    return _dd().ordner() / ABLAGE


def _speichern(daten: dict, jetzt: float) -> bool:
    try:
        _dd()._schreiben(ABLAGE, daten)
        return True
    except Exception as exc:
        _log({"art": "abnahme_ablage"}, f"fehler: {_kurz(exc)}", jetzt)
        return False


def offene_panes() -> set:
    """`rechner|pane` aller Abnahmesitzungen (belegen keinen Platz, erhalten keine Aktion)."""
    return {f"{v.get('rechner')}|{v.get('pane')}" for v in ablage().values() if v.get("pane")}


def _teile(key: str) -> "tuple[str, int]":
    m = _KEY_RE.match(str(key).strip())
    if not m:
        raise ValueError(f"ungueltiges Issue: {key} (erwartet <repo>#<n>)")
    return m.group(1), int(m.group(2))


# --- Statusuebergaenge aus dem Soll -------------------------------------------

def _nicht_geplant(s: dict) -> bool:
    return str(s.get("grund") or "").strip().lower().replace(" ", "_") == "not_planned"


def markieren(soll: list, jetzt: float, nur_lesen: bool = False) -> list:
    """Uebergaenge aus dem Soll fortschreiben; Soll-Kopie mit `abnahme` (Status) zurueck.
    Mehrfach im selben Lauf (Issue in mehreren Auftraegen) ohne weitere Wirkung.
    #1062: `nur_lesen` (Probelauf) rechnet den Status, speichert und protokolliert nichts."""
    daten, neu, geaendert = ablage(), [], False
    for s in soll:
        if s.get("fremd"):  # #982: Teil aus fremdem Repo: keine Abnahme, unveraendert
            neu.append(dict(s))
            continue
        key = f"{s.get('repo')}#{int(s['n'])}"
        e = daten.get(key)
        vorher = None if e is None else e.get("status")
        if s.get("status") != "closed":
            if e is None:
                daten[key] = e = {"status": "offen", "versuche": 0, "seit": jetzt}
            elif vorher in ("geschlossen", "laeuft", "erreicht"):
                e.update(status="offen", seit=jetzt)
        elif e is not None and vorher in ("offen", "nicht_erreicht"):
            if _nicht_geplant(s):
                del daten[key]
                e = None
            else:
                e.update(status="geschlossen", seit=jetzt)
                for feld in ("gestartet", "ohne_ergebnis", "befund_kommentiert", "vorpruefung"):
                    e.pop(feld, None)
        elif e is not None and vorher == "po":
            e.update(status="erreicht", seit=jetzt, befund="vom PO geschlossen")
        nachher = None if e is None else e.get("status")
        if nachher != vorher and not nur_lesen:
            geaendert = True
            _log({"art": "abnahme_status", "issue": key, "status": nachher or "entfernt"},
                 "ok", jetzt)
        neu.append(dict(s, abnahme=nachher) if nachher is not None else dict(s))
    if geaendert:
        _speichern(daten, jetzt)
    return neu


# --- Reine Pruefungen -----------------------------------------------------------

def _dod_offen(text: str) -> list:
    """Wortlaut der offenen Kaestchen `- [ ]` unter `## Definition of Done`
    (bis zur naechsten `## `); leer, wenn keins offen ist."""
    drin, offen = False, []
    for zeile in str(text or "").splitlines():
        if zeile.startswith("## "):
            drin = zeile[3:].strip().lower() == "definition of done"
            continue
        m = _KASTEN_OFFEN_RE.match(zeile) if drin else None
        if m:
            offen.append(zeile[m.end():].strip())
    return offen


def vorpruefung(prs: list, release_yml: bool, letztes, jetzt: float) -> "tuple[str, str]":
    """Rein: (`kein_pr` | `befund` | `warten` | `hinweis` | `ok`, Text).

    Nicht gemergt zaehlt fuer offene PRs und, wenn keiner gemergt ist, fuer jeden PR
    (ein verworfener PR neben dem gemergten ist kein Befund). Offene Kaestchen unter
    `## Definition of Done` sind kein Befund, sondern ein `hinweis` an die Abnahme-Sitzung
    (#944); echte Befunde und `warten` gehen vor."""
    if not prs:
        return "kein_pr", "kein verknuepfter PR"
    gemergt = [p for p in prs if p.get("gemergt")]
    offen = [p for p in prs if not p.get("gemergt") and (p.get("offen") or not gemergt)]
    if offen:
        nummern = ", ".join(f"#{p.get('nummer')}" for p in offen)
        return "befund", f"verknuepfter PR {nummern} ist nicht gemergt"
    hinweise = []
    for p in gemergt:
        for pfad, text in sorted((p.get("specs") or {}).items()):
            kaestchen = _dod_offen(text)
            if kaestchen:
                hinweise.append(f"Spec {pfad} (PR #{p.get('nummer')}): Definition of Done hat "
                                "offene Kaestchen: " + "; ".join(kaestchen))
    if release_yml:
        merge = max(float(p.get("gemergt_um") or 0) for p in gemergt)
        if letztes is None or float(letztes) <= merge:
            if jetzt - merge < RELEASE_WARTEN_S:
                return "warten", "Release nach dem Merge steht noch aus"
            return "befund", "kein Release nach dem Merge (release.yml vorhanden, 30 Minuten)"
    if hinweise:
        return "hinweis", " | ".join(hinweise)
    return "ok", ""


def ergebnis(kommentare: list, seit: float) -> "tuple[str, str] | None":
    """Rein: juengster gueltiger Ergebnis-Kommentar nach `seit` von Autoren mit
    Schreibrecht; erste Zeile `Abnahme: erreicht` / `Abnahme: nicht erreicht`."""
    best = None
    for k in kommentare or []:
        if str(k.get("rolle") or "").upper() not in SCHREIBRECHT:
            continue
        try:
            zeit = float(k.get("zeit"))
        except (TypeError, ValueError):
            continue
        if zeit <= float(seit):
            continue
        text = str(k.get("text") or "").strip()
        erste = text.splitlines()[0] if text else ""
        wert = _ERGEBNIS.get(erste.strip().strip("*_").strip().rstrip(".").strip().lower())
        if wert and (best is None or zeit >= best[2]):
            best = (wert, text, zeit)
    return None if best is None else (best[0], best[1])


# --- Austauschbare I/O-Stellen (gh) ---------------------------------------------

def _gh(args: list, repo: str) -> subprocess.CompletedProcess:
    import shutil
    gh = shutil.which("gh")
    if not gh:
        raise RuntimeError("gh fehlt")
    return subprocess.run([gh] + args, cwd=_dd().repo_ordner(repo), capture_output=True,
                          text=True, timeout=30)


def _gh_json(args: list, repo: str):
    res = _gh(args, repo)
    if res.returncode != 0:
        zeile = next((z.strip() for z in (res.stderr or "").splitlines() if z.strip()), "")
        raise RuntimeError(f"gh Exit {res.returncode}: {zeile[:150]}")
    return json.loads(res.stdout or "null")


def _ts(text) -> "float | None":
    if not text:
        return None
    return datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()


def _spec_text(repo: str, pfad: str) -> str:
    res = _gh(["api", "-H", "Accept: application/vnd.github.raw+json",
               f"repos/{{owner}}/{{repo}}/contents/{pfad}"], repo)
    if res.returncode != 0:
        raise RuntimeError(f"gh Exit {res.returncode}: Spec {pfad}")
    return res.stdout


def verknuepfte_prs(repo: str, n: int) -> list:
    """PRs, die das Issue schliessen (Closes), mit Merge-Zeit und Text geaenderter Specs."""
    daten = _gh_json(["api", "graphql", "-f", f"query={_PRS_QUERY}", "-F", "owner={owner}",
                      "-F", "name={repo}", "-F", f"n={int(n)}"], repo)
    knoten = ((((daten or {}).get("data") or {}).get("repository") or {}).get("issue") or {})
    knoten = (knoten.get("closedByPullRequestsReferences") or {}).get("nodes") or []
    out = []
    for p in knoten:
        gemergt = bool(p.get("merged"))
        specs = {}
        if gemergt:
            for f in ((p.get("files") or {}).get("nodes") or []):
                pfad = str(f.get("path") or "")
                if _SPEC_RE.match(pfad) and str(f.get("changeType")).upper() != "DELETED":
                    specs[pfad] = _spec_text(repo, pfad)
        out.append({"nummer": p.get("number"), "gemergt": gemergt,
                    "offen": str(p.get("state")).upper() == "OPEN",
                    "gemergt_um": _ts(p.get("mergedAt")), "specs": specs})
    return out


def hat_release_workflow(repo: str) -> bool:
    res = _gh(["api", "--silent", "repos/{owner}/{repo}/contents/.github/workflows/release.yml"],
              repo)
    if res.returncode == 0:
        return True
    if "404" in (res.stderr or "") or "Not Found" in (res.stderr or ""):
        return False
    raise RuntimeError(f"gh Exit {res.returncode}: release.yml")


_RELEASES_QUERY = (
    "query($owner: String!, $name: String!) { repository(owner: $owner, name: $name) { "
    "releases(first: 100, orderBy: {field: CREATED_AT, direction: DESC}) { "
    "nodes { publishedAt isDraft } } } }"
)


def letztes_release(repo: str) -> "float | None":
    # #1026: die REST-Liste ist nicht nach Zeit sortiert; GraphQL nach Erstellzeit absteigend.
    daten = _gh_json(["api", "graphql", "-f", f"query={_RELEASES_QUERY}", "-F", "owner={owner}",
                      "-F", "name={repo}"], repo) or {}
    if daten.get("errors"):
        meldung = str((daten["errors"][0] or {}).get("message") or "GraphQL-Fehler")
        raise RuntimeError(f"GraphQL: {meldung[:150]}")
    knoten = ((((daten.get("data") or {}).get("repository") or {}).get("releases") or {})
              .get("nodes") or [])
    zeiten = [_ts(r.get("publishedAt")) for r in knoten
              if isinstance(r, dict) and not r.get("isDraft")]
    zeiten = [z for z in zeiten if z is not None]
    return max(zeiten) if zeiten else None


def kommentare(repo: str, n: int) -> list:
    daten = _gh_json(["issue", "view", str(int(n)), "--json", "comments"], repo) or {}
    return [{"rolle": c.get("authorAssociation"), "text": c.get("body") or "",
             "zeit": _ts(c.get("createdAt"))} for c in daten.get("comments") or []]


def issue_oeffnen(repo: str, n: int) -> "tuple[bool, str]":
    res = _gh(["issue", "reopen", str(int(n))], repo)
    if res.returncode == 0:
        return True, "ok"
    zeile = next((z.strip() for z in (res.stderr or "").splitlines() if z.strip()), "")
    return False, f"gh Exit {res.returncode}: {zeile[:150]}"


# --- Schritte -----------------------------------------------------------------------

def auftrag_text(repo: str, n: int, kein_pr: bool, hinweis: str = "") -> str:
    """Einzeiliger Auftrag der Abnahmesitzung."""
    text = (f"Abnahme von {repo}#{n} im Auftrag des Dirigenten. Lies Problem, "
            f"Akzeptanzkriterien und Definition of Done des Issues (gh issue view {n} "
            "--comments) und pruefe, ob das eigentliche Ziel am laufenden Zustand erreicht ist "
            "(Dienst laeuft, Eintrag wirkt, Verhalten unter echten Bedingungen wie Cron), nicht "
            "an Phase oder Testlauf. Setze nichts um, oeffne oder schliesse das Issue nicht, "
            "keine Aktion auf Geraeten des PO. Ergebnis: genau ein Kommentar im Issue "
            f"(gh issue comment {n}), dessen erste Zeile genau 'Abnahme: erreicht' oder "
            "'Abnahme: nicht erreicht' lautet, darunter der Beleg. Bei 'Abnahme: nicht "
            "erreicht' zusaetzlich eine eigene Zeile 'Fehlt: Nachweis' (Code ausgeliefert, nur "
            "der Beleg im echten Betrieb fehlt) oder 'Fehlt: Code' (fehlt beides: 'Fehlt: Code').")
    if kein_pr:
        text += (" Hinweis: Zum Issue gibt es keinen verknuepften PR (etwa eine Betriebs- oder "
                 "Messaufgabe); entscheide allein am laufenden Zustand.")
    if hinweis:
        text += (f" Hinweis der Vorpruefung (formale Luecke): {hinweis}. Pruefe das Ziel "
                 "trotzdem am laufenden Stand und trage die Kaestchen mit Beleg im "
                 "Ergebniskommentar nach; formale Luecken allein sind kein Grund fuer "
                 "'Abnahme: nicht erreicht'.")
    return text


def _rechner(repo: str, erreichbar: dict) -> "str | None":
    """Erster erreichbarer Rechner laut Ortsregel (#888); #963: nur mit eingetragenem Ordner."""
    import dirigent
    import dirigent_rechner
    cfg = dirigent_rechner.laden()  # #963/#1049: Rechnerdatei, deren Reihenfolge gilt
    basis = dirigent_rechner.ordnerplaetze(repo, dirigent_rechner.plaetze(cfg), cfg)
    plaetze = dirigent.ortsregel(repo, basis, cfg)
    return next((r for r, n in plaetze.items() if n > 0 and erreichbar.get(r, True)), None)


def _ordner(repo: str, rechner) -> str:
    """#963: eingetragener Ordner des Repos auf dem Rechner (rechner.json), sonst lokal."""
    import dirigent_rechner
    return (dirigent_rechner.ordner(repo, rechner, dirigent_rechner.laden())
            or _dd().repo_ordner(repo))


def _machine(rechner):
    return None if not rechner or rechner == _dd().eigener_rechner() else rechner


def _starten(key, repo, n, e, daten, erreichbar, kein_pr, jetzt, hinweis="") -> bool:
    import herdr_bridge
    if sum(1 for v in daten.values() if v.get("pane")) >= MAX_SITZUNGEN:
        return True
    rechner = _rechner(repo, erreichbar)
    if rechner is None:
        _log({"art": "abnahme_starten", "issue": key}, "wartet: kein Rechner erreichbar", jetzt)
        return True
    info: dict = {}
    try:
        ok, grund = herdr_bridge.start_session_remote(
            auftrag_text(repo, n, kein_pr, hinweis), _ordner(repo, rechner), f"Abnahme #{n}",
            _machine(rechner), model="opus", info=info, track=False)
    except Exception as exc:
        ok, grund = False, f"Fehler {_kurz(exc)}"
    _log({"art": "abnahme_starten", "issue": key, "rechner": rechner},
         "ok" if ok else f"fehler: {grund}", jetzt)
    if not ok:
        return False
    e.update(status="laeuft", gestartet=jetzt, rechner=rechner, pane=info.get("pane"),
             workspace=info.get("workspace"))
    for feld in ("idle_seit", "ohne_ergebnis") + HG_FELDER:
        e.pop(feld, None)
    return True


def _kommentieren(key, repo, n, text, zweck, jetzt) -> bool:
    try:
        ok, grund = _dd().issue_kommentar(repo, n, text)
    except Exception as exc:
        ok, grund = False, f"Fehler {_kurz(exc)}"
    _log({"art": "abnahme_kommentar", "issue": key, "zweck": zweck},
         "ok" if ok else f"fehler: {grund}", jetzt)
    return bool(ok)


def _po_kommentar(key, repo, n, e, jetzt) -> bool:
    if e.get("po_kommentiert"):
        return True
    text = ("Abnahme zweimal nicht erreicht. Der Dirigent startet dieses Issue nicht erneut; "
            "der PO entscheidet. Neuer Anlauf: `dirigent.py abnahme neu "
            f"{key}`. Wird das Issue geschlossen, gilt es ohne weitere Abnahme als fertig.")
    if _kommentieren(key, repo, n, text, "po", jetzt):
        e["po_kommentiert"] = True
        return True
    return False


def _nicht_erreicht(key, repo, n, e, befund, selbst, jetzt) -> bool:
    """Wieder oeffnen (bei der Vorpruefung zuerst eigener Befund-Kommentar); beim zweiten
    Mal Status `po` mit Kommentar. False, wenn Kommentar oder Oeffnen scheiterte."""
    if selbst and not e.get("befund_kommentiert"):
        text = f"Abnahme: nicht erreicht\n\nVorpruefung des Dirigenten: {befund}"
        if not _kommentieren(key, repo, n, text, "befund", jetzt):
            return False
        e["befund_kommentiert"] = True
    try:
        ok, grund = issue_oeffnen(repo, n)
    except Exception as exc:
        ok, grund = False, f"Fehler {_kurz(exc)}"
    _log({"art": "abnahme_oeffnen", "issue": key}, "ok" if ok else f"fehler: {grund}", jetzt)
    if not ok:
        return False
    import dirigent_registrierung  # #966: Registrierung im naechsten Lauf freigeben
    dirigent_registrierung.vormerken(repo, n, jetzt)
    versuche = int(e.get("versuche") or 0) + 1
    e.update(status="po" if versuche >= 2 else "nicht_erreicht", versuche=versuche,
             befund=str(befund)[:500], seit=jetzt)
    for feld in ("befund_kommentiert", "ohne_ergebnis", "po_kommentiert", "vorpruefung"):
        e.pop(feld, None)
    if e["status"] == "po":
        _po_kommentar(key, repo, n, e, jetzt)
    return True


def _pane(key, e, schliessen, jetzt) -> "tuple[bool, str | None]":
    """Pane der Abnahmesitzung pruefen; mit `schliessen` (Ergebnis liegt vor) bei idle/done
    den Arbeitsbereich schliessen. (ok, Status | None)."""
    import herdr_bridge
    if not e.get("pane"):
        return True, None
    gelesen = herdr_bridge.pane_lesen(e["pane"], _machine(e.get("rechner")))
    if gelesen is None:
        return True, None
    status = gelesen[0]
    if status == "weg":
        _log({"art": "abnahme_schliessen", "issue": key, "grund": "Pane weg"}, "ok", jetzt)
        for feld in ("pane", "workspace", "idle_seit"):
            e.pop(feld, None)
        return True, status
    if status not in STEHEND:
        e.pop("idle_seit", None)
        return True, status
    e.setdefault("idle_seit", jetzt)
    if not schliessen:
        return True, status
    try:
        ok, grund = herdr_bridge.close_pane_workspace(e["pane"], _machine(e.get("rechner")))
    except Exception as exc:
        ok, grund = False, f"Fehler {_kurz(exc)}"
    _log({"art": "abnahme_schliessen", "issue": key, "grund": "Ergebnis liegt vor"},
         "ok" if ok else f"fehler: {grund}", jetzt)
    if ok:
        for feld in ("pane", "workspace", "idle_seit"):
            e.pop(feld, None)
    return bool(ok), status


def _wartend(key, e, status) -> list:
    if status == "blocked":
        return [{"issue": key, "rechner": e.get("rechner")}]
    return []


def _hintergrund(e) -> bool:
    try:
        import lage_uebersicht
        return bool(lage_uebersicht.hintergrund_laeuft(e.get("pane"), _machine(e.get("rechner"))))
    except Exception:
        return False


def ohne_ergebnis(e: dict, status, jetzt: float) -> bool:
    """#979: gemeinsame Pruefung fuer Abnahme und Epic-Abnahme (Status aus `_pane`). Weg:
    ergebnislos. Ruht mit Hintergrundlauf: erst ueber `dirigent.OBERGRENZE_S` ab erster
    Erkennung (`hg_seit`, Luecken verlaengern nicht); endet er darunter (Dauer bis zur
    letzten Sichtung `hg_zuletzt`), 30 min Ruhe ab erster Beobachtung ohne Lauf (`hg_ende`).
    Nur Arbeiten setzt das zurueck; blockiert pausiert; unbekannter Status: wie zuvor."""
    import dirigent
    if status == "weg":
        return True
    if status == "working":
        for feld in HG_FELDER:
            e.pop(feld, None)
        return False
    if status == "blocked":
        return False
    if status not in STEHEND:
        return bool(e.get("ohne_ergebnis"))
    ruhe_ab = float(e.get("idle_seit") or jetzt)
    if _hintergrund(e):
        e.setdefault("hg_seit", jetzt)
        e["hg_zuletzt"] = jetzt
        e.pop("hg_ende", None)
        if jetzt - float(e["hg_seit"]) < dirigent.OBERGRENZE_S:
            return False
    elif "hg_seit" in e:
        e.setdefault("hg_ende", jetzt)
        dauer = float(e.get("hg_zuletzt") or e["hg_seit"]) - float(e["hg_seit"])
        if dauer < dirigent.OBERGRENZE_S:
            ruhe_ab = max(ruhe_ab, float(e["hg_ende"]))
    return jetzt - ruhe_ab >= IDLE_S


def melden(e: dict, ohne: bool, art: str, key: str, status, jetzt: float, log) -> None:
    """#979: `ohne_ergebnis` je Lauf neu setzen (False pausiert die Stoerung); Protokoll
    nur beim Wechsel auf ergebnislos."""
    if ohne and not e.get("ohne_ergebnis"):
        log({"art": art, "issue": key, "grund": status}, "ok", jetzt)
    if ohne:
        e["ohne_ergebnis"] = True
    else:
        e.pop("ohne_ergebnis", None)


def _geschlossen(key, repo, n, e, daten, erreichbar, jetzt) -> bool:
    try:
        prs = verknuepfte_prs(repo, n)
        mit_merge = any(p.get("gemergt") for p in prs)
        release_yml = hat_release_workflow(repo) if mit_merge else False
        letztes = letztes_release(repo) if release_yml else None
    except Exception as exc:
        _log({"art": "abnahme_vorpruefung", "issue": key}, f"fehler: {_kurz(exc)}", jetzt)
        return True
    art, text = vorpruefung(prs, release_yml, letztes, jetzt)
    if art != "warten" or e.get("vorpruefung") != text:
        _log({"art": "abnahme_vorpruefung", "issue": key, "befund": text}, art, jetzt)
        e["vorpruefung"] = text
    if art == "befund":
        return _nicht_erreicht(key, repo, n, e, text, True, jetzt)
    if art == "warten":
        return True
    return _starten(key, repo, n, e, daten, erreichbar, art == "kein_pr", jetzt,
                    text if art == "hinweis" else "")


def _schritt(key, e, daten, erreichbar, jetzt, wartend) -> bool:
    repo, n = _teile(key)
    status = e.get("status")
    if status == "geschlossen":
        return _geschlossen(key, repo, n, e, daten, erreichbar, jetzt)
    if status == "laeuft":
        try:
            erg = ergebnis(kommentare(repo, n), float(e.get("gestartet") or 0))
        except Exception as exc:
            _log({"art": "abnahme_ergebnis", "issue": key}, f"fehler: {_kurz(exc)}", jetzt)
            return True
        if erg is None:
            ok, pane_status = _pane(key, e, False, jetzt)
            wartend += _wartend(key, e, pane_status)
            melden(e, ohne_ergebnis(e, pane_status, jetzt), STOERUNG, key, pane_status, jetzt,
                   _log)
            return ok
        wert, text = erg
        _log({"art": "abnahme_ergebnis", "issue": key, "ergebnis": wert}, "ok", jetzt)
        if wert == "erreicht":
            e.update(status="erreicht", befund=text[:500], seit=jetzt)
            e.pop("ohne_ergebnis", None)
        elif not _nicht_erreicht(key, repo, n, e, text, False, jetzt):
            return False
    ok = True
    if e.get("status") == "po":
        ok = _po_kommentar(key, repo, n, e, jetzt)
        wartend.append({"issue": key, "rechner": None, "grund": "abnahme_po"})
    pane_ok, pane_status = _pane(key, e, True, jetzt)
    wartend += _wartend(key, e, pane_status)
    return ok and pane_ok


def _stoerungen(daten: dict, schluessel: set, jetzt: float) -> bool:
    """Stoerung `abnahme_ohne_ergebnis` je Repo an `dirigent_stoerung` (Fragesitzung #897,
    Pseudo-Auftrag `abnahme:<repo>`)."""
    je_repo: dict = {}
    roh: dict = {}
    for key, e in daten.items():
        try:
            repo, n = _teile(key)
        except ValueError:
            continue
        if key in schluessel:
            je_repo.setdefault(repo, [])
        if e.get("status") == "laeuft":
            aktion = {"art": STOERUNG, "issue": n}
            if e.get("ohne_ergebnis"):
                je_repo.setdefault(repo, []).append(aktion)
            else:
                roh.setdefault(repo, []).append((aktion, e.get("gestartet")))
    return stoerungen_melden("abnahme", je_repo, roh, jetzt)


def _aus_dieser_runde(ds, auftrag: dict, roh: list) -> list:
    """#979 (F001): pausiert wird nur eine Stoerung dieser Runde; ein Eintrag von vor dem
    Start (`seit` < `gestartet`) wird nicht gehalten, die neue Runde beginnt frisch."""
    ablage, out = ds._ablage(), []
    for aktion, gestartet in roh:
        eintrag = ablage.get(ds.stoerung_schluessel(auftrag, aktion))
        try:
            seit = float(eintrag.get("seit")) if isinstance(eintrag, dict) else None
        except (TypeError, ValueError):
            seit = None
        if seit is not None and seit >= float(gestartet or 0):
            out.append(aktion)
    return out


def stoerungen_melden(praefix: str, je_repo: dict, roh: dict, jetzt: float) -> bool:
    """Je Repo an `dirigent_stoerung`; #979: `roh` ({repo: [(Aktion, gestartet)]}: laufend,
    gerade nicht ergebnislos) pausiert eine gemeldete Stoerung dieser Runde ueber den Weg
    aus #968: Eintrag und Zaehler bleiben, keine neue Fragesitzung."""
    import dirigent_stoerung
    for repo in roh:
        je_repo.setdefault(repo, [])
    ok = True
    for repo, aktionen in sorted(je_repo.items()):
        auftrag = {"schluessel": f"{praefix}:{repo}", "repo": repo}
        eigene_roh = _aus_dieser_runde(dirigent_stoerung, auftrag, roh.get(repo, []))
        repos = {a["issue"]: repo for a in aktionen + eigene_roh}
        ok = dirigent_stoerung.aufraeumen(auftrag, aktionen, jetzt, repos, eigene_roh) and ok
        ok = dirigent_stoerung.behandeln(auftrag, aktionen, jetzt, repos, roh=eigene_roh) and ok
    return ok


def lauf(schluessel, erreichbar: dict, jetzt: float) -> "tuple[bool, list, set]":
    """Abnahme-Schritte fuer die im Lauf gesehenen Issues. (Erfolg, wartende Eintraege fuer
    `wartet.json`, Issues mit Statuswechsel). Erfolg False bei gescheitertem Start, Oeffnen,
    Schliessen oder Kommentar; Abfragefehler nie."""
    daten, alles_ok, wartend, gewechselt = ablage(), True, [], set()
    for key in sorted(set(schluessel)):
        e = daten.get(key)
        if e is None:
            continue
        vorher = dict(e)
        try:
            alles_ok = _schritt(key, e, daten, erreichbar, jetzt, wartend) and alles_ok
        except Exception as exc:
            _log({"art": "abnahme", "issue": key}, f"fehler: {_kurz(exc)}", jetzt)
            alles_ok = False
        if e.get("status") != vorher.get("status"):
            gewechselt.add(key)
        if e != vorher:
            alles_ok = _speichern(daten, jetzt) and alles_ok
    try:
        alles_ok = _stoerungen(daten, set(schluessel), jetzt) and alles_ok
    except Exception as exc:
        _log({"art": STOERUNG}, f"fehler: {_kurz(exc)}", jetzt)
        alles_ok = False
    return alles_ok, wartend, gewechselt


def neu(key: str, jetzt: "float | None" = None) -> bool:
    """`abnahme neu <repo>#<n>`: Status `po` -> `offen` (neuer Anlauf). ValueError bei
    ungueltigem Issue; False, wenn kein Eintrag im Status `po`."""
    jetzt = time.time() if jetzt is None else float(jetzt)
    repo, n = _teile(key)
    key = f"{repo}#{n}"
    daten = ablage()
    e = daten.get(key)
    if e is None or e.get("status") != "po":
        return False
    e.update(status="offen", versuche=0, seit=jetzt)
    for feld in ("befund", "po_kommentiert", "vorpruefung"):
        e.pop(feld, None)
    _dd()._schreiben(ABLAGE, daten)
    _log({"art": "abnahme_neu", "issue": key}, "ok", jetzt)
    return True
