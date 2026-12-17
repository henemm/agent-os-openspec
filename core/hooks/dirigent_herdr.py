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
import herdr_app  # noqa: E402
import herdr_env  # noqa: E402
import lage_uebersicht  # noqa: E402

START_FRIST_S, RUHE_S, STARTS_MAX = 180, 60, 2  # Startfrist, Ruhe vor dem Beenden, Starts je Aufgabe
LAGEBILD_MAX_S, TAKT_S, TAKT_MIN_S = 15 * 60, 60, 5
L_TICKET, L_EPIC, L_FUEHRT = "openspec.dirigent_ticket", "openspec.epic", "openspec.dirigent"
WORKFLOW_LABELS = ("openspec.phase", "openspec.step", "openspec.next")
_HANDOFF_RE = re.compile(r"^OPENSPEC_HANDOFF_PREV_PANE=(\S+)$")
_NR_RE = re.compile(r"^t([0-9a-z]+)$")


def _hc(argv: list) -> "tuple[int, str, str] | None":
    """Einziger Zugang zu `hc`: (Exit, stdout, stderr) oder None (Zeitlimit, kein hc)."""
    hc = herdr_env.hc_binary()
    return herdr_app._call(hc, argv, herdr_app.CALL_TIMEOUT_S) if hc else None


def _aufgaben(repo: str, epic: int) -> "list | None":
    """Aufgaben des Epics wie `dirigent._soll`; None, wenn GitHub nicht lesbar (oder leer)."""
    try:
        return dirigent._soll(dd.repo_ordner(repo), epic) or None
    except Exception:
        return None


def _json_aus(res):
    if res is None or res[0] != 0:
        return None
    try:
        return json.loads(res[1])
    except ValueError:
        return None


def _terminals() -> "list | None":
    """`hc get`-Daten aller lebenden Terminals; None, wenn irgendetwas unlesbar ist."""
    ls = _json_aus(_hc(["ls"]))
    liste = ls.get("terminals") if isinstance(ls, dict) else None
    if not isinstance(liste, list):
        return None
    out = []
    for t in liste:
        adr = t.get("address") if isinstance(t, dict) else None
        if not isinstance(adr, str):
            return None
        res = _hc(["get", adr]) if t.get("state") == "live" else (1, "", "not_found")
        if res is not None and res[0] != 0 and "not_found" in res[1] + res[2]:
            continue  # nicht lebend oder inzwischen weg
        info = _json_aus(res)
        if not isinstance(info, dict) or not isinstance(info.get("labels"), dict):
            return None
        out += [info] if info.get("state") == "live" else []
    return out


def start_befehl(repo: str, epic: int, n: int, space) -> list:
    """`hc run`-Argumente fuer die Sitzung zu Aufgabe #n (ohne Shell, ueberlebt das Programm)."""
    labels = [f"{L_TICKET}={repo}#{n}", f"{L_EPIC}={repo}#{epic}", f"openspec.ticket={n}"]
    if space:
        labels.append(f"herdr.space={space}")
    auftrag = (f"/00-intake #{n} - Aufgabe aus Epic #{epic}. Bearbeite nur diese Aufgabe "
               "bis zum Abschluss; starte keine weiteren Aufgaben oder Sitzungen.")
    return ["--bg", "--no-parent", "--outlive-parent", "--no-notify",
            "--cwd", dd.repo_ordner(repo), *[x for lab in labels for x in ("--label", lab)],
            "--", "claude", auftrag]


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
    if not isinstance(zeit, (int, float)) or jetzt - zeit >= LAGEBILD_MAX_S:
        return "Lagebild des alten Dirigenten fehlt oder ist veraltet: nicht pruefbar, ob er das Epic fuehrt"
    if not isinstance(lage.get("vorhaben"), list):
        return "Lagebild des alten Dirigenten unbrauchbar (`vorhaben` keine Liste): nicht pruefbar"
    teile = {f"{repo}#{s['n']}" for s in soll if not s.get("fremd")}
    vorhaben = [v.get("schluessel") for v in lage["vorhaben"] if isinstance(v, dict)]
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


def pruefen(repo: str, epic: int, jetzt: float) -> "str | None":
    soll, terms = _aufgaben(repo, epic), _terminals()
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
    return not meldet and isinstance(start, (int, float)) and jetzt - start / 1000 >= START_FRIST_S


def _eigene_pruefen(eigen: list, soll: list, jetzt: float, out: list) -> bool:
    """Fertige und stumme eigene Sitzungen beenden; True, wenn danach noch eine den Platz haelt."""
    nach_n = {s["n"]: s for s in soll}
    platz = False
    for info, n in eigen:
        adr = info.get("address")
        grund = ("fertig" if fertig(nach_n.get(n), info, jetzt)
                 else "stumm" if _stumm(info, jetzt) else None)
        res = _hc(["kill", adr]) if grund else None
        if res is None or res[0] != 0:
            platz = True
            continue
        out.append(f"#{n}: Sitzung {adr} beendet ({grund})")
    return platz


def runde(repo: str, epic: int, zustand: dict, jetzt: float) -> list:
    """Eine Planungsrunde; Meldungszeilen zurueck. `zustand` lebt nur im Prozess."""
    soll, terms = _aufgaben(repo, epic), _terminals()
    if soll is None or terms is None:
        return ["hc oder GitHub nicht lesbar: diese Runde startet und beendet nichts"]
    grund = _sperre(repo, epic, soll, terms, jetzt)
    if grund:
        return [grund]
    eigen, fremd = _belegung(terms, repo, epic, zustand)
    out = []
    platz = _eigene_pruefen(eigen, soll, jetzt, out)
    aufgegeben = zustand.setdefault("aufgegeben", set())
    if platz or set(dirigent._bereit(soll, aufgegeben)) & fremd:  # ein Platz je Epic
        return out
    starts = zustand.setdefault("starts", {})
    for n in dirigent._bereit(soll, fremd | aufgegeben):
        if starts.get(n, 0) < STARTS_MAX:  # jeder Start ohne Abschluss zaehlt
            return out + [_starten(repo, epic, n, terms, zustand)]
        aufgegeben.add(n)
        out.append(f"#{n}: startet nach {STARTS_MAX} Starts ohne Abschluss nicht mehr")
    zustand["fertig"] = not eigen and not [s for s in soll if s.get("status") == "open"
                                           and not s.get("fremd")]
    return out


def _starten(repo: str, epic: int, n: int, terms: list, zustand: dict) -> str:
    ich = next((t for t in terms if t.get("address") == os.environ.get("HC_TERMINAL_ID")), {})
    res = _hc(["run", *start_befehl(repo, epic, n, ich.get("labels", {}).get("herdr.space"))])
    starts = zustand.setdefault("starts", {})
    starts[n] = starts.get(n, 0) + 1  # auch bei unklarem Ausgang: nie endlos neu
    adr = herdr_app._json(res[1]).get("address") if res and res[0] == 0 else None
    if not isinstance(adr, str):
        return f"#{n}: Start unklar ({'Zeitlimit' if res is None else 'Exit ' + str(res[0])})"
    zustand["bekannt"][adr] = n
    return f"#{n}: Sitzung {adr} gestartet"


def _warten(repo: str, epic: int) -> None:
    """Bis ein Ereignis eigener Sitzungen kommt, hoechstens TAKT_S (mindestens TAKT_MIN_S)."""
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
        if not proc or not _ereignis(proc.stdout.fileno(), frist):
            time.sleep(max(0.0, frist - time.monotonic()))
    finally:
        with contextlib.suppress(Exception):
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=1)


def _ereignis(fd: int, frist: float) -> bool:
    """True bei einer Ereigniszeile vor der Frist; die erste Zeile (Ist-Stand) und
    Heartbeats zaehlen nicht. Ende der Ausgabe: False."""
    puffer, erste = b"", True
    while (rest := frist - time.monotonic()) > 0:
        if not select.select([fd], [], [], rest)[0]:
            return False
        stueck = os.read(fd, 65536)
        if not stueck:
            return False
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
    m = re.fullmatch(r"#?(\d+)", argv[1]) if len(argv) == 2 else None
    if not m:
        print("Aufruf: dirigent_herdr.py <Repo> '#<Epic>'", file=sys.stderr)
        return 2
    repo, epic = argv[0], int(m.group(1))
    grund = pruefen(repo, epic, time.time())
    if grund:
        print(f"Verweigert: {grund}", file=sys.stderr)
        return 1
    ich = os.environ.get("HC_TERMINAL_ID")
    vorher = {s: signal.signal(s, _abbruch) for s in (signal.SIGTERM, signal.SIGHUP)}
    try:
        if ich:
            _hc(["label", ich, f"{L_FUEHRT}={repo}#{epic}"])
        return _schleife(repo, epic)
    finally:
        if ich:
            _hc(["label", ich, f"{L_FUEHRT}="])
        for s, h in vorher.items():
            signal.signal(s, h)


def _schleife(repo: str, epic: int) -> int:
    zustand, letzte = {}, None
    while True:
        for zeile in runde(repo, epic, zustand, time.time()):
            if zeile != letzte:
                print(time.strftime("%H:%M:%S"), zeile, flush=True)
            letzte = zeile
        if zustand.get("fertig"):
            print(f"{repo}#{epic}: alle Aufgaben erledigt, Ende.", flush=True)
            return 0
        _warten(repo, epic)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
