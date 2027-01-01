#!/usr/bin/env python3
"""Eigene Sitzung schliessen, auf jedem Rechner (#1574).

`workflow.py close-self [--same] [--delay N] [--dry-run]`: ohne App-Fenster (Server)
gilt `hc kill`, mit Fenster `space.close --id` nur, wenn die Sitzung allein im Bereich
ist (#1312: Untersitzungen und Nachfolgerin bleiben). Scheitert `space.close --id`, weil nur das
Label, aber kein App-Bereich existiert, folgt `hc kill` samt Logzeile (#1646). Nur Standardbibliothek.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_DELAY, MAX_DELAY = 10, 120


def _sock() -> Path:
    env = os.environ.get("HERDR_APP_SOCK", "").strip()
    return Path(env) if env else Path.home() / ".config" / "herdr-app" / "herdr-app.sock"


def _hc_run(args: list) -> str:
    return subprocess.run(["hc", *args], capture_output=True, text=True, timeout=15,
                          stdin=subprocess.DEVNULL, check=True).stdout


def plan(terminal: str, same: bool = False, sock=None, hc_run=_hc_run) -> "tuple[str, list]":
    """(Art, Befehl): `hc-kill` oder `space-close`; Fehler fuehren immer zu `hc-kill`."""
    kill = ("hc-kill", ["hc", "kill", terminal])
    sock = Path(sock) if sock is not None else _sock()
    if same or not sock.exists():
        return kill
    try:
        space = (json.loads(hc_run(["get", terminal])).get("labels") or {}).get("herdr.space")
        if not space:
            return kill
        others = [t for t in json.loads(hc_run(["ls", "--json"])).get("terminals", [])
                  if (t.get("labels") or {}).get("herdr.space") == space
                  and t.get("address") != terminal]
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return kill
    if others:
        return kill
    return "space-close", ["herdr-app", "do", "space.close", "--id", str(space),
                           "--confirmed", "true"]


def shell_line(art: str, cmd: list, terminal: str, delay: int, log: str) -> str:
    """Shell-Zeile fuer den verzoegerten Abschluss (#1646).

    Scheitert `space.close --id` (Label `herdr.space` ohne echten App-Bereich, etwa
    `hc run --keep` ohne Fenster), faellt sie auf `hc kill` zurueck und haengt den
    Fehlschlag samt Ausgabe an `log` an, statt ihn zu verschlucken."""
    import shlex
    main_cmd = shlex.join(cmd)
    if art != "space-close":
        return f"sleep {delay}; {main_cmd}"
    kill = shlex.join(["hc", "kill", terminal])
    q = shlex.quote(log)
    return (f"sleep {delay}; out=$({main_cmd} 2>&1) || {{ "
            f"printf '%s close-self: %s scheiterte (%s), Rueckfall: %s\n' "
            f"\"$(date '+%Y-%m-%d %H:%M:%S')\" {shlex.quote(main_cmd)} \"$out\" {shlex.quote(kill)} >> {q}; "
            f"{kill}; }}")


def main(args: list) -> int:
    same, dry, delay, i = "--same" in args, "--dry-run" in args, DEFAULT_DELAY, 0
    if "--delay" in args:
        try:
            delay = min(max(int(args[args.index("--delay") + 1]), 0), MAX_DELAY)
        except (ValueError, IndexError):
            print("close-self: --delay braucht eine Zahl", file=sys.stderr)
            return 1
    terminal = os.environ.get("HC_TERMINAL_ID", "").strip()
    if not terminal:
        print("close-self: HC_TERMINAL_ID fehlt (keine Herdr-Sitzung)", file=sys.stderr)
        return 1
    art, cmd = plan(terminal, same=same)
    line = " ".join(cmd)
    print(f"CLOSE={art}\nCOMMAND={line}\nDELAY={delay}", flush=True)
    import arbeitskopien
    kopie = None if same else arbeitskopien.vorschau(os.getcwd())  # #1734
    if not dry:
        log = str(Path.home() / ".claude" / "close-self.log")
        zeile = shell_line(art, cmd, terminal, delay, log)
        if not same:
            zeile += "\n" + arbeitskopien.nach_befehl(os.getcwd())
        subprocess.Popen(["sh", "-c", zeile],
                         start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    if kopie:  # erst nach dem Start: eine scheiternde Ausgabe verhindert das Schliessen nicht
        print(f"ARBEITSKOPIE={kopie.encode(errors='replace').decode()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
