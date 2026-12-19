#!/usr/bin/env python3
"""Neuer Dirigent (#1150): `dirigent_herdr.py <Repo> '#<Epic>'` arbeitet ein Epic als eigenes
Terminal der Herdr-App ab, ohne Sprachmodell, mit einem Platz je Epic. Was gestartet wird, steht
nur in `start_befehl`, wann eine Sitzung fertig ist, nur in `fertig`; siehe docs/dirigent.md."""
import contextlib
import json
import os
import re
import select
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent  # noqa: E402
import dirigent_dienst as dd  # noqa: E402
import dirigent_herdr_plaetze as dhp  # noqa: E402
import dirigent_herdr_abnahme as dha  # noqa: E402
import dirigent_herdr_epic as dhe  # noqa: E402
import dirigent_herdr_limit as dhl  # noqa: E402
import dirigent_herdr_schritte as dhs  # noqa: E402
import dirigent_meldung as dm  # noqa: E402
import dirigent_rechner as dr  # noqa: E402
import herdr_app  # noqa: E402
import herdr_env  # noqa: E402
import lage_uebersicht  # noqa: E402

START_FRIST_S, RUHE_S, STARTS_MAX = 180, 60, 2  # Startfrist, Ruhe vor dem Beenden, Starts je Aufgabe
LAGEBILD_MAX_S, TAKT_S, TAKT_MIN_S = dhp.LAGEBILD_MAX_S, 60, 5
L_TICKET, L_EPIC, L_FUEHRT = "openspec.dirigent_ticket", "openspec.epic", "openspec.dirigent"
WORKFLOW_LABELS = ("openspec.phase", "openspec.step", "openspec.next")
_HANDOFF_RE = re.compile(r"^OPENSPEC_HANDOFF_PREV_PANE=(\S+)$")
_NR_RE = re.compile(r"^t([0-9a-z]+)$")


def _hc(argv: list) -> "tuple[int, str, str] | None":
    """Einziger Zugang zu `hc`: (Exit, stdout, stderr) oder None (Zeitlimit, kein hc)."""
    hc = herdr_env.hc_binary()
    return herdr_app._call(hc, argv, herdr_app.CALL_TIMEOUT_S) if hc else None


def _aufgaben(repo: str, epic: int) -> "list | None":
    """Aufgaben des Epics wie `dirigent._soll`; None, wenn GitHub nicht lesbar (oder leer).
    #1164: eine nicht lesbare Voraussetzung ausserhalb des Epics gilt als offen."""
    try:
        return dirigent._soll(dd.repo_ordner(repo), epic, unbekannt_offen=True) or None
    except Exception:
        return None


def _json_aus(res):
    if res is None or res[0] != 0:
        return None
    try:
        return json.loads(res[1])
    except ValueError:
        return None


def _bild() -> "tuple[list | None, list | None]":
    """(`hc get`-Daten aller lebenden Terminals, `machines` aus `hc ls`); (None, None), wenn
    irgendetwas unlesbar ist. Terminals anderer Rechner haben die Adresse `<Rechner>/tN`."""
    ls = _json_aus(_hc(["ls"]))
    liste = ls.get("terminals") if isinstance(ls, dict) else None
    if not isinstance(liste, list):
        return None, None
    out = []
    for t in liste:
        adr = t.get("address") if isinstance(t, dict) else None
        if not isinstance(adr, str):
            return None, None
        res = _hc(["get", adr]) if t.get("state") == "live" else (1, "", "not_found")
        if res is not None and res[0] != 0 and "not_found" in res[1] + res[2]:
            continue  # nicht lebend oder inzwischen weg
        info = _json_aus(res)
        if not isinstance(info, dict) or not isinstance(info.get("labels"), dict):
            return None, None
        out += [info] if info.get("state") == "live" else []
    return out, ls.get("machines")


def _terminals() -> "list | None":
    return _bild()[0]


def start_befehl(repo: str, epic: int, n: int, space, on=None, cwd=None, plan=None) -> list:
    """`hc run`-Argumente fuer die Sitzung zu Aufgabe #n (ohne Shell, ueberlebt das Programm);
    mit `on` auf dem Rechner mit diesem hc-Namen im Ordner `cwd` (#1153). #1110: voller
    Befehlsname mit Vorsilbe des Plugins. #1159: mit `plan` der Schritt laut Workflow-Stand
    (Schrittlabel, Rollenbefehl oder `ship.py`), ohne `plan` der Start wie bisher."""
    labels = [f"{L_TICKET}={repo}#{n}", f"{L_EPIC}={repo}#{epic}", f"openspec.ticket={n}"]
    if space:
        labels.append(f"herdr.space={space}")
    if plan:
        labels.append(f"{dhs.L_SCHRITT}={plan['schritt']}")
    auftrag = (f"/agent-os-openspec:00-intake #{n} - Aufgabe aus Epic #{epic}. Bearbeite nur diese Aufgabe "
               "bis zum Abschluss; starte keine weiteren Aufgaben oder Sitzungen.")
    return ["--bg", "--no-parent", "--outlive-parent", "--no-notify", *(["--on", on] if on else []),
            "--cwd", cwd or dd.repo_ordner(repo), *[x for lab in labels for x in ("--label", lab)],
            "--", *(dhs.programm(epic, n, plan) if plan else ["claude", auftrag])]


def _eigene_eintraege(soll: list) -> dict:
    """{Nummer: Eintrag} nur der Aufgaben dieses Repos (#1090: fremde Teile gleicher Nummer)."""
    return {s["n"]: s for s in soll if not s.get("fremd")}


def fertig(eintrag, info: dict, jetzt: float) -> bool:
    """Issue erledigt und die Sitzung steht seit mindestens RUHE_S auf `idle` oder `done`."""
    st = info.get("status") if isinstance(info.get("status"), dict) else {}
    ms = info.get("status_ms")
    return (isinstance(eintrag, dict) and dirigent._erledigt(eintrag)
            and st.get("state") in ("idle", "done") and isinstance(ms, (int, float))
            and jetzt - ms / 1000 >= RUHE_S)


def _nummer(adresse) -> float:
    m = _NR_RE.match(str(adresse or ""))
    return int(m.group(1), 36) if m else float("inf")


def _sperre(repo: str, epic: int, soll: list, terms: list, jetzt: float) -> "str | None":
    """Grund (eine Zeile), warum dieses Programm das Epic nicht fuehren darf."""
    lage = dd._lesen("lagebild.json", None)
    zeit = lage.get("zeitpunkt") if isinstance(lage, dict) else None
    frisch = isinstance(zeit, (int, float)) and jetzt - zeit < LAGEBILD_MAX_S
    if frisch and not isinstance(lage.get("vorhaben"), list):
        return "Lagebild des alten Dirigenten unbrauchbar (`vorhaben` keine Liste): nicht pruefbar"
    teile = {f"{repo}#{s['n']}" for s in soll if not s.get("fremd")}
    # Fehlt das Lagebild oder ist es veraltet, gilt der alte Dirigent als aus (#1154).
    vorhaben = [v.get("schluessel") for v in lage["vorhaben"] if isinstance(v, dict)] if frisch else []
    for key in vorhaben + [a.get("schluessel") for a in dd.auftrag_list()]:
        key = str(key or "")
        glieder = key[len("kette:"):].split(">") if key.startswith("kette:") else []
        if key == f"epic:{repo}#{epic}" or teile & set(glieder):
            return f"Der alte Dirigent fuehrt {repo}#{epic} ({key}); hier startet nichts"
    eigen = os.environ.get("HC_TERMINAL_ID", "")
    for t in terms:
        fg = t.get("foreground") if isinstance(t.get("foreground"), dict) else {}
        laeuft = "argv" not in fg or "dirigent_herdr.py" in " ".join(map(str, fg["argv"] or []))
        if (t.get("address") != eigen and t["labels"].get(L_FUEHRT) == f"{repo}#{epic}"
                and laeuft and _nummer(t.get("address")) < _nummer(eigen)):
            return f"Terminal {t.get('address')} fuehrt {repo}#{epic} bereits"
    return None


def _soll(repo: str, epic: int, zustand: dict) -> "list | None":
    """Soll-Liste: bei `--aufgabe` (#1159) nur dieses Issue, sonst die Aufgaben des Epics."""
    return dhs.soll_einzeln(repo, epic) if zustand.get("aufgabe") else _aufgaben(repo, epic)


def pruefen(repo: str, epic: int, jetzt: float, aufgabe: bool = False) -> "str | None":
    soll, terms = _soll(repo, epic, {"aufgabe": aufgabe}), _terminals()
    if soll is None or terms is None:
        return "hc oder GitHub nicht lesbar: nicht pruefbar, wer das Epic fuehrt"
    return _sperre(repo, epic, soll, terms, jetzt)


def _traeger(info: dict, repo: str) -> "int | None":
    """Aufgabe, die das Terminal belegt: eigenes Label oder `openspec.ticket` im Repo."""
    lab = info["labels"]
    m = re.fullmatch(rf"{re.escape(repo)}#(\d+)", str(lab.get(L_TICKET) or ""))
    if m:
        return int(m.group(1))
    t = str(lab.get("openspec.ticket") or "")
    return int(t) if t.isdigit() and _im_repo(info, repo) else None


def _im_repo(info: dict, repo: str) -> bool:
    """Start- oder aktueller Ordner (`foreground.cwd`) liegt im Repo."""
    fg = info.get("foreground") if isinstance(info.get("foreground"), dict) else {}
    return any(lage_uebersicht.repo_from_path(o) == repo for o in (info.get("cwd"), fg.get("cwd"))
               if o)


def _belegung(terms: list, repo: str, epic: int, zustand: dict) -> "tuple[list, set]":
    """(eigene Sitzungen [(info, n)], fremd belegte Aufgaben); eine Uebergabe-Nachfolgerin
    einer eigenen Sitzung (`OPENSPEC_HANDOFF_PREV_PANE`) wird per Label uebernommen."""
    bekannt = zustand.setdefault("bekannt", {})
    eigen, fremd = [], set()
    for info in terms:
        adr, lab, n = info.get("address"), info["labels"], _traeger(info, repo)
        vorg = [m.group(1) for a in info.get("argv") or [] if (m := _HANDOFF_RE.match(str(a)))]
        ist_eigen = lab.get(L_EPIC) == f"{repo}#{epic}" and bool(lab.get(L_TICKET)) and n is not None
        if (not ist_eigen and vorg and vorg[0] in bekannt and _im_repo(info, repo)
                and n in (None, bekannt[vorg[0]])):
            n, ist_eigen = bekannt[vorg[0]], True
            _hc(["label", adr, f"{L_TICKET}={repo}#{n}", f"{L_EPIC}={repo}#{epic}"])
        if ist_eigen:
            eigen.append((info, n))
            bekannt[adr] = n
        elif n is not None:
            fremd.add(n)
    return eigen, fremd


def _stumm(info: dict, jetzt: float) -> bool:
    st = info.get("status") if isinstance(info.get("status"), dict) else {}
    meldet = st.get("state") not in (None, "", "unknown") or any(
        info["labels"].get(k) for k in WORKFLOW_LABELS)
    start = info.get("created_ms")
    if info["labels"].get(dhs.L_SCHRITT) == "ausliefern":
        return False  # ship.py meldet keinen Status (#1159)
    return not meldet and isinstance(start, (int, float)) and jetzt - start / 1000 >= START_FRIST_S


def _eigene_pruefen(eigen: list, soll: list, jetzt: float, out: list, ort: dict) -> set:
    """Fertige und stumme eigene Sitzungen beenden, auch auf anderen Rechnern (`hc kill
    <Rechner>/tN`); Aufgaben, deren Sitzung danach noch den Platz haelt."""
    nach_n = _eigene_eintraege(soll)  # #1090: nie der Eintrag eines fremden Repos
    platz = set()
    for info, n in eigen:
        adr = info.get("address")
        grund = ("fertig" if fertig(nach_n.get(n), info, jetzt)
                 else "stumm" if _stumm(info, jetzt) else None)
        res = _hc(["kill", adr]) if grund else None
        if res is None or res[0] != 0:
            platz.add(n)
            continue
        if grund == "fertig":
            ort.pop(n, None)
        out.append(f"#{n}: Sitzung {adr} beendet ({grund})")
    return platz


def runde(repo: str, epic: int, zustand: dict, jetzt: float) -> list:
    """Eine Planungsrunde; Meldungszeilen zurueck. `zustand` lebt nur im Prozess."""
    soll, (terms, maschinen) = _soll(repo, epic, zustand), _bild()
    unlesbar = soll is None or terms is None
    if dm.abgelaufen(zustand, "unlesbar", unlesbar, jetzt):
        zustand["gruende"] = ["hc oder GitHub seit 15 Minuten nicht lesbar"]
    if unlesbar:
        return ["hc oder GitHub nicht lesbar: diese Runde startet und beendet nichts"]
    grund = _sperre(repo, epic, soll, terms, jetzt)
    zustand["gruende"] = [f"Epic nicht führbar: {grund}"] if grund else []
    if grund:
        return [grund]
    eigen, fremd = _belegung(terms, repo, epic, zustand)
    out = []
    ort = zustand.setdefault("ort", {})
    laufend = _eigene_pruefen(eigen, soll, jetzt, out, ort)  # erst danach `abnahme` (#1152)
    cfg, ich = dr.laden(), sys.modules[__name__]
    lesbar = dhp.lesbar(cfg, maschinen)
    laufend |= {n for n, r in ort.items() if r not in lesbar}  # Platz haelt bei Abriss (#1153)
    dhl.beobachten(ich, eigen, soll, cfg, zustand, jetzt, out)  # setzt zustand["limit"]
    gesperrt = dr.sperren(dr.kapazitaet_holen()) | set(zustand.get("limit") or {})
    belegt, frei = ({n for _i, n in eigen} | fremd | laufend,
                    lambda: dhp.lokal_frei(ich, repo, cfg, gesperrt))
    pruef = dha.schritt(ich, repo, epic, soll, terms, belegt, frei, zustand, jetzt, out)
    vorher = sum(zustand.get("starts", {}).values())
    zustand["epic_gruende"] = []
    if pruef is not None:  # gh-Fehler der Abnahme: diese Runde startet nichts
        out += _planen(repo, epic, soll, eigen, (fremd, laufend), zustand, (cfg, gesperrt),
                       (terms, jetzt))
        if zustand.get("fertig") and zustand.get("aufgabe"):  # --aufgabe: Ende (#1159)
            zustand["epic_ende"] = "Aufgabe abgenommen"
        elif zustand.get("fertig"):  # alle Aufgaben abgenommen: Epic pruefen (#1188)
            dhe.schritt(ich, repo, epic, soll, terms, belegt, frei, zustand, jetzt, out)
    gestartet = sum(zustand.get("starts", {}).values()) > vorher or bool(pruef)
    zustand["gruende"] = _gruende(repo, soll, terms, eigen, gestartet, zustand, jetzt)
    return out


def _gruende(repo, soll, terms, eigen, gestartet, zustand, jetzt) -> list:
    """Sitzungen zu Aufgaben des Epics (eigene und fremd belegende) fuer dm.gruende."""
    nach_n = _eigene_eintraege(soll)  # #1090
    eigene = {i.get("address"): n for i, n in eigen}
    sitz = [(eigene.get(i.get("address"), _traeger(i, repo)), i, i.get("address") in eigene)
            for i in terms if i.get("address") in eigene or _traeger(i, repo) in nach_n]
    sitz = [(n, i, e, nach_n.get(n, {}).get("status") == "open") for n, i, e in sitz]
    aufgegeben = sorted(n for n in zustand.get("aufgegeben") or ()
                        if nach_n.get(n, {}).get("status") == "open")
    traegt = [1 for n, i, e, offen in sitz if e or (offen and (i.get("status") or {}).get(
        "state") not in ("idle", "done"))]  # nur das haelt "keine Aufgabe startbar" auf
    leer = not traegt and not gestartet and not zustand.get("fertig") and not [
        1 for s in soll if s.get("abnahme") == "wartet"]  # #1189: wartet zaehlt als offen
    return (dm.gruende(zustand, jetzt, sitz, aufgegeben, leer)
            + zustand.get("abnahme_gruende", []) + zustand.get("epic_gruende", [])
            + zustand.get("schritt_gruende", [])
            + dhl.gruende(zustand, jetzt))


def _planen(repo, epic, soll, eigen, belegt, zustand, platz, lauf=((), 0.0)) -> list:
    """Starten, solange Plaetze frei sind (#1153): `belegt` = (fremd, laufend), `platz` =
    (Rechner-cfg, gesperrte Rechner), `lauf` = (Terminals, jetzt); jeder Start zaehlt in
    `dhp.starten` frisch. #1159: der Schritt je Aufgabe kommt aus `dhs.schritt`."""
    (fremd, laufend), out, gemerkt = belegt, [], []
    aufgegeben, nach_n = zustand.setdefault("aufgegeben", set()), _eigene_eintraege(soll)
    if set(dirigent._bereit(soll, aufgegeben | laufend)) & fremd:
        return out
    terms, jetzt = lauf
    plaene = dhs.schritt(sys.modules[__name__], repo, epic, soll, terms, eigen, laufend, zustand,
                         jetzt, out)
    zustand["plaene"] = {n: p for n, p in plaene.items() if p and p.get("schritt")}
    starts, wartend = zustand.setdefault("starts", {}), zustand.setdefault("wartend", [])
    wartend.clear()
    for n in dirigent._bereit(dhs.bereit_soll(soll, plaene), fremd | aufgegeben | laufend):
        if n in plaene and plaene[n] is None:
            continue  # Needs you, wartet, fertig oder Stand unlesbar
        if (vorher := starts.get(n, 0)) < STARTS_MAX:  # jeder Start ohne Abschluss zaehlt
            out.append(dhp.starten(sys.modules[__name__], repo, epic, nach_n[n], *platz, zustand,
                                   gemerkt))
            wartend += [n] if starts.get(n, 0) == vorher else []
            continue
        aufgegeben.add(n)
        out.append(f"#{n}: startet nach {STARTS_MAX} Starts ohne Abschluss nicht mehr")
    zustand["fertig"] = not eigen and not laufend and not [
        s for s in soll if s.get("status") == "open" and not s.get("fremd")
        or s.get("abnahme") in ("pruefen", "laeuft", "wartet", "po")]
    return out


def _starten(repo: str, epic: int, n: int, terms: list, zustand: dict, ziel=()) -> tuple:
    """(Zeile, Adresse oder None); `ziel` = () lokal im Standardordner, sonst
    (hc-Name oder None lokal, Ordner) (#1111)."""
    ich = next((t for t in terms if t.get("address") == os.environ.get("HC_TERMINAL_ID")), {})
    space = ich.get("labels", {}).get("herdr.space")
    plan = (zustand.get("plaene") or {}).get(n)
    if not dhs.vor_start(repo, n, plan):
        return f"#{n}: Ausliefern-Marker nicht geschrieben, kein Start", None
    if plan and plan.get("cwd"):
        ziel = (ziel[0] if ziel else None, plan["cwd"])
    extra = {"plan": plan} if plan else {}
    res = _hc(["run", *start_befehl(repo, epic, n, space, *ziel, **extra)])
    starts = zustand.setdefault("starts", {})
    starts[n] = starts.get(n, 0) + 1  # auch bei unklarem Ausgang: nie endlos neu
    adr = herdr_app._json(res[1]).get("address") if res and res[0] == 0 else None
    if not isinstance(adr, str):
        return f"#{n}: Start unklar ({'Zeitlimit' if res is None else 'Exit ' + str(res[0])})", None
    zustand["bekannt"][adr] = n
    return f"#{n}: Sitzung {adr} gestartet", adr


def _warten(repo: str, epic: int) -> bool:
    """Bis ein Ereignis eigener Sitzungen kommt, hoechstens TAKT_S (mindestens TAKT_MIN_S).
    True, wenn der PO im Terminal eine Zeile getippt hat (#1151)."""
    time.sleep(TAKT_MIN_S)
    frist = time.monotonic() + TAKT_S - TAKT_MIN_S
    hc = herdr_env.hc_binary() if herdr_env.hc_socket_da() else None
    try:
        proc = hc and subprocess.Popen([hc, "events", "--label", f"{L_EPIC}={repo}#{epic}"],
                                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        proc = None
    try:
        erg = _ereignis(proc.stdout.fileno() if proc else None, frist, dm.eingabe_fd())
        return erg == "eingabe"
    finally:
        with contextlib.suppress(Exception):
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=1)


def _ereignis(fd, frist: float, eingabe=None):
    """True bei einer Ereigniszeile vor der Frist, "eingabe" bei einer getippten Zeile; die erste
    Zeile (Ist-Stand) und Heartbeats zaehlen nicht. Sonst False, fruehestens zur Frist."""
    puffer, erste = b"", True
    while (rest := frist - time.monotonic()) > 0:
        quellen = [q for q in (fd, eingabe) if q is not None]
        bereit = select.select(quellen, [], [], rest)[0] if quellen else time.sleep(rest)
        if not bereit:
            return False
        if eingabe in bereit:
            if dm.zeile_lesen(eingabe):
                return "eingabe"
            eingabe = None  # Ende der Eingabe
            continue
        stueck = os.read(fd, 65536)
        if not stueck:
            fd = None  # Ende der Ereignisse: bis zur Frist nur noch auf Eingabe warten
            continue
        *zeilen, puffer = (puffer + stueck).split(b"\n")
        for zeile in zeilen:
            if erste:
                erste = False
            elif zeile.strip() and b'"heartbeat"' not in zeile:
                return True
    return False


def _abbruch(signum, _frame):
    raise SystemExit(128 + signum)


def main(argv: list) -> int:
    aufgabe = "--aufgabe" in argv  # #1159: nur dieses Issue, ohne Epic-Pruefung
    argv = [a for a in argv if a != "--aufgabe"]
    m = re.fullmatch(r"#?(\d+)", argv[1]) if len(argv) == 2 else None
    if not m:
        print("Aufruf: dirigent_herdr.py <Repo> '#<Epic>' | <Repo> '#<Aufgabe>' --aufgabe",
              file=sys.stderr)
        return 2
    repo, epic, melder = argv[0], int(m.group(1)), dm.Melder()
    while grund := pruefen(repo, epic, time.time(), aufgabe):
        print(f"Verweigert: {grund}", file=sys.stderr)
        if dm.eingabe_fd() is None:
            return 1
        melder.melden("blocked", f"{repo}#{epic} nicht führbar: {grund}. "
                                 "Eine Zeile hier prüft erneut.")
        if not dm.zeile_abwarten():
            return 1
    ich = os.environ.get("HC_TERMINAL_ID")
    vorher = {s: signal.signal(s, _abbruch) for s in (signal.SIGTERM, signal.SIGHUP)}
    # #1255: Label nur bei regulaerem Ende und Strg-C abraeumen; bei SIGTERM/SIGHUP
    # (SystemExit aus _abbruch) bleibt es als Ausfall-Spur fuer den Waechter stehen.
    abraeumen = False
    try:
        if ich:
            _hc(["label", ich, f"{L_FUEHRT}={repo}#{epic}"])
        try:
            rc = _schleife(repo, epic, melder, aufgabe)
        except KeyboardInterrupt:
            abraeumen = True
            raise
        abraeumen = True
    finally:
        if ich and abraeumen:
            _hc(["label", ich, f"{L_FUEHRT}="])
        for s, h in vorher.items():
            signal.signal(s, h)
    dm.zeile_abwarten()  # im Terminal offen halten, bis der PO eine Zeile tippt
    return rc


def _schleife(repo: str, epic: int, melder, aufgabe: bool = False) -> int:
    zustand, letzte = ({"aufgabe": epic} if aufgabe else {}), None
    while True:
        for zeile in runde(repo, epic, zustand, time.time()):
            if zeile != letzte:
                print(time.strftime("%H:%M:%S"), zeile, flush=True)
            letzte = zeile
        if ende := zustand.get("epic_ende"):  # erst nach der Epic-Pruefung (#1188)
            text = f"alle Aufgaben erledigt, {ende if isinstance(ende, str) else 'Epic fertig'}"
            print(f"{repo}#{epic}: {text}, Ende.", flush=True)
            melder.melden("done", f"{repo}#{epic}: {text}")
            return 0
        melder.melden(*dm.status(zustand.get("gruende") or [], repo, epic))
        if _warten(repo, epic):
            dm.quittieren(zustand, time.time())
            print(time.strftime("%H:%M:%S"), "Eingabe: Fristen und Startversuche neu",
                  flush=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
