#!/usr/bin/env python3
"""Terminals der neuen Herdr-App starten, lesen und beenden (Issue #1116, Epic #1112)

Kein Hook (nicht in hooks.json), sondern ein Utility fuer `herdr_bridge.py`: kapselt die
Befehle `hc` (get, read, run, kill) und `herdr-app` (do space.new). Ob ueberhaupt die neue
App gilt, entscheidet allein `herdr_env.umgebung()`. Nur Standardbibliothek, wirft nie.
"""

import json
import os
import re
import shutil
import subprocess
import time
import uuid

import herdr_env

START_TIMEOUT_S = 15.0  # Zeitlimit eines Startbefehls
READY_WAIT_S = 20.0  # Hoechstwartezeit auf Claude im neuen Terminal
READY_POLL_S = 0.25
CALL_TIMEOUT_S = 5.0
REST_POLL_S = 2.0
REST_WAIT_MS = 30 * 1000  # Obergrenze EINES Wartens auf idle/done
SHELLS = ("sh", "bash", "zsh", "fish", "dash", "ksh")


def _call(binary: str, argv, timeout: float) -> "tuple[int, str, str] | None":
    """Aufruf mit hartem Zeitlimit (Kill der Prozessgruppe): (Exit, stdout, stderr) oder
    None bei Zeitlimit/Fehler. Ohne Socket der App kein Aufruf: `hc` koennte sie starten."""
    if not herdr_env.hc_socket_da():
        return None
    try:
        proc = subprocess.Popen([binary, *argv], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, close_fds=True, start_new_session=True)
    except Exception:
        return None
    try:
        out, err = proc.communicate(timeout=max(0.05, timeout))
        return proc.returncode, out or "", err or ""
    except Exception:
        try:
            os.killpg(proc.pid, 9)
            proc.wait(timeout=0.2)
        except Exception:
            pass
        return None


def _json(text: str) -> dict:
    """JSON-Objekt aus einer Ausgabe, {} wenn unbrauchbar."""
    try:
        data = json.loads(text)
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def info(hc: str, ident: str) -> "dict | None":
    """`hc get <id>`: Daten des Terminals, {} wenn unbekannt, None wenn nicht lesbar."""
    res = _call(hc, ["get", ident], CALL_TIMEOUT_S)
    if res is None:
        return None
    if res[0] != 0:
        return {} if "not_found" in res[1] + res[2] else None
    return _json(res[1]) or None


def _status(data: dict) -> str:
    """Gemeldeter Zustand von Claude oder ""."""
    status = data.get("status")
    state = status.get("state") if isinstance(status, dict) else None
    return state if isinstance(state, str) else ""


def _vordergrund(data: dict) -> str:
    """Programmname im Vordergrund (ohne Pfad und Login-Strich) oder ""."""
    try:
        return os.path.basename(str(data["foreground"]["argv"][0])).lstrip("-")
    except Exception:
        return ""


def zustand(hc: str, ident: str) -> str:
    """"gone", "unreadable", der gemeldete Zustand (idle, working, done, blocked, error),
    "ended" (nur noch eine Shell) oder "unknown" (Programm ohne gemeldeten Status)."""
    data = info(hc, ident)
    if data is None:
        return "unreadable"
    if not data:
        return "gone"
    if not isinstance(data.get("state"), str):
        return "unreadable"
    if data["state"] != "live":
        return "gone"
    return _status(data) or ("ended" if _vordergrund(data) in SHELLS else "unknown")


def ruht_abwarten(hc: str, ident: str, wait_ms: int, grace: float) -> bool:
    """Auf idle/done warten, hoechstens `wait_ms` bzw. REST_WAIT_MS; bei Erfolg `grace`
    Sekunden Abstand zur Nachpruefung. False = Frist oder ein Zustand ohne Aussicht."""
    deadline = time.monotonic() + min(wait_ms, REST_WAIT_MS) / 1000.0
    while True:
        state = zustand(hc, ident)
        if state in ("idle", "done"):
            time.sleep(grace)
            return True
        left = deadline - time.monotonic()
        if state not in ("working", "unknown") or left <= 0:
            return False
        time.sleep(min(REST_POLL_S, left))


def bildschirm(hc: str, ident: str) -> "str | None":
    """Letzte 100 Zeilen des Terminals oder None."""
    res = _call(hc, ["read", "--lines", "100", ident], CALL_TIMEOUT_S)
    return res[1] if res is not None and res[0] == 0 else None


def beenden(hc: str, ident: str) -> bool:
    """`hc kill <id>`; Tab und leeren Bereich entfernt die App selbst."""
    res = _call(hc, ["kill", ident], CALL_TIMEOUT_S)
    return res is not None and res[0] == 0


def _neue_id(res, feld: str, weg: str) -> "tuple[str | None, str]":
    """(Terminal-ID, "") aus dem Ergebnis eines Startbefehls oder (None, Grund)."""
    if res is None:
        return None, f"{weg}: Zeitlimit oder Aufruffehler"
    if res[0] != 0:
        return None, f"{weg}: Exit {res[0]}"
    ident = _json(res[1]).get(feld)
    if isinstance(ident, str) and herdr_env._ID_RE.fullmatch(ident):
        return ident, ""
    return None, f"{weg}: keine Terminal-ID in der Ausgabe"


def _schon_angelegt(hc: str, cwd, argv: list, t0_ms: int) -> "str | None":
    """#1504: Terminal, das `space.new` trotz gemeldetem Fehler angelegt hat (lebend, selber
    Ordner, ab `t0_ms` angelegt, Auftrag im Startbefehl), oder None."""
    res = _call(hc, ["ls", "--json"], CALL_TIMEOUT_S)
    terms = _json(res[1]).get("terminals") if res is not None and res[0] == 0 else None
    ziel = os.path.realpath(str(cwd))
    for t in terms if isinstance(terms, list) else []:
        if not isinstance(t, dict) or t.get("state") != "live":
            continue
        ident = t.get("address")
        if not isinstance(ident, str) or not herdr_env._ID_RE.fullmatch(ident):
            continue
        if not isinstance(t.get("cwd"), str) or os.path.realpath(t["cwd"]) != ziel:
            continue
        data = info(hc, ident) or {}
        created, t_argv = data.get("created_ms"), data.get("argv")
        if (isinstance(created, int) and created >= t0_ms and isinstance(t_argv, list)
                and argv[-1] in t_argv):
            return ident
    return None


def beschriften(hc: str, ident: str, labels: list) -> None:
    """`hc label <id> k=v …` (#1652). Ein Fehlschlag verhindert nie den Start."""
    _call(hc, ["label", ident, *labels], CALL_TIMEOUT_S)


def _mit_vollem_pfad(argv: list) -> list:
    """#1673: Sitzung ohne Fenster bekommt einen vollständigen PATH, sonst laufen die Hooks
    unter dem System-Python 3.9. Steht `env` schon vorn, kommt `PATH=` direkt dahinter."""
    pfad = "PATH=/opt/homebrew/bin:/usr/local/bin:" + os.environ.get("PATH", "/usr/bin:/bin")
    if argv[:1] == ["env"]:
        return ["env", pfad, *argv[1:]]
    return ["env", pfad, *argv]


def _anlegen(hc: str, me: str, argv: list, cwd, label: str,
             ticket: "int | None" = None) -> "tuple[str | None, str]":
    """Eigener Bereich per `herdr-app`; nur bei gemeldetem Fehler Rueckfall auf `hc run`
    im Bereich von `me`. Bei unklarem Ausgang kein zweiter Start (sonst doppelt)."""
    app = shutil.which("herdr-app")
    if app:
        auftrag = {"name": label, "folder": str(cwd), "argv": argv, "focus": False}
        t0_ms = int(time.time() * 1000)
        res = _call(app, ["do", "space.new", json.dumps(auftrag, ensure_ascii=False)],
                    START_TIMEOUT_S)
        if res is None or res[0] == 0:
            return _neue_id(res, "terminal", "space.new")
        schon = _schon_angelegt(hc, cwd, argv, t0_ms)
        if schon:
            return schon, ""
    # #1312/#1218: frische Kennung = eigener Bereich in der Seitenleiste; nie der der
    # Vorgaengerin (deren Schließen beendete sonst die Nachfolgerin mit)
    where = ["--label", f"herdr.space=sp{uuid.uuid4().hex}"]
    if ticket:  # #1652: Cockpit liest Ticket und Name ohne Herdr-Bereich aus `where`
        where += ["--label", f"where={label} / 1"]
    return _neue_id(_call(hc, ["run", "--bg", "--no-parent", "--keep", "--cwd", str(cwd),
                               *where, "--", *_mit_vollem_pfad(argv)], START_TIMEOUT_S), "address", "hc run")


def _claude_laeuft(hc: str, ident: str) -> bool:
    """Startnachweis: bis READY_WAIT_S auf gemeldeten Status oder `claude` im Vordergrund."""
    deadline = time.monotonic() + READY_WAIT_S
    while True:
        data = info(hc, ident) or {}
        if data.get("state") == "live" and (_status(data) or _vordergrund(data) == "claude"):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(READY_POLL_S)


def starten(hc: str, me: str, prompt: str, cwd, label: str, model_args: list,
            vermerk: str, ticket: "int | None" = None) -> "tuple[str | None, str]":
    """Claude mit dem ganzen Auftrag im Startbefehl in einem neuen Terminal starten.

    `vermerk` (`NAME=wert`, leer = keiner) kommt per `env` in die Startumgebung.
    Rueckgabe (neue Terminal-ID, "") oder (None, Grund)."""
    try:
        argv = (["env", vermerk] if vermerk else []) + ["claude", *model_args, prompt]
        neu, grund = _anlegen(hc, me, argv, cwd, label, ticket)
        if neu is None:
            return None, grund
        if neu == me:
            return None, "neues Terminal ist das eigene"
        if ticket:  # #1652: sofort auffindbar, nicht erst mit dem Workflow
            beschriften(hc, neu, [f"openspec.ticket={ticket}"])
        if _claude_laeuft(hc, neu):
            return neu, ""
        weg = "beendet" if beenden(hc, neu) else "nicht beendet (hc kill fehlgeschlagen)"
        return None, f"Claude ist in {neu} nicht gestartet, Terminal {weg}"
    except Exception as exc:
        return None, f"Fehler {type(exc).__name__}"


SSH_NAMEN = {"MacBook": "mbp", "iMac": "imac"}  # ssh-Aliasse der Ziel-Macs (Server-Sicht)
SSH_OPTIONEN = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=8"]
REMOTE_BIN = "~/.local/bin"


def _ticket_ssh(host: str, ident: str, label: str) -> None:
    """`openspec.ticket` aus `#N …` auf dem Zielrechner setzen (#1652). Wirft nie."""
    treffer = re.match(r"#(\d+)", label)
    if not treffer:
        return
    remote = f"{REMOTE_BIN}/hc label {ident} openspec.ticket={treffer.group(1)}"
    try:
        subprocess.run(["ssh", *SSH_OPTIONEN, host, remote], stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=15)
    except Exception:
        pass


def starten_ssh(ziel: str, ordner: str, prompt: str, label: str, model_args: list,
                plugin_args: "list | None" = None) -> "tuple[str | None, str]":
    """Folgesitzung auf einem anderen Mac (#1251): per `ssh` ruft dessen `herdr-app do
    space.new` einen eigenen Bereich im `ordner` auf, Claude mit dem ganzen Auftrag im
    Startbefehl. Nachweis: `hc ls --json` auf dem Ziel zeigt das Terminal.
    Rueckgabe (Terminal-ID auf dem Ziel, "") oder (None, Grund). Wirft nie."""
    import shlex
    host = SSH_NAMEN.get(ziel)
    if host is None or not os.path.isabs(ordner):
        return None, f"kein ssh-Ziel fuer {ziel!r}"
    argv = ["claude", *(plugin_args or []), *model_args, prompt]
    auftrag = json.dumps({"name": label, "folder": ordner, "argv": argv, "focus": False},
                         ensure_ascii=False)
    remote = f"{REMOTE_BIN}/herdr-app do space.new {shlex.quote(auftrag)}"
    try:
        res = subprocess.run(["ssh", *SSH_OPTIONEN, host, remote], stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, timeout=START_TIMEOUT_S + 10)
    except Exception as exc:
        return None, f"ssh {host}: {type(exc).__name__}"
    if res.returncode != 0:
        return None, f"ssh {host}: space.new Exit {res.returncode}"
    ident = _json(res.stdout).get("terminal")
    if not isinstance(ident, str) or not herdr_env._ID_RE.fullmatch(ident):
        return None, f"ssh {host}: keine Terminal-ID in der Ausgabe"
    _ticket_ssh(host, ident, label)
    deadline = time.monotonic() + READY_WAIT_S
    while True:
        try:
            ls = subprocess.run(["ssh", *SSH_OPTIONEN, host, f"{REMOTE_BIN}/hc ls --json"],
                                stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                timeout=15)
            terms = _json(ls.stdout).get("terminals") or []
        except Exception:
            terms = []
        if any(isinstance(t, dict) and ident in str(t.get("address", "")) for t in terms):
            return ident, ""
        if time.monotonic() >= deadline:
            return None, f"{host}: Terminal {ident} nach dem Start nicht in hc ls"
        time.sleep(READY_POLL_S * 4)
