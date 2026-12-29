#!/usr/bin/env python3
"""hc/ssh-Helfer fuer `melden.py` (Rest der Spec-Freigabe durch den Leitstand, #1368).

Die Freigabe selbst (Umschlag erkennen, Absender pruefen, Leitstand anschreiben) ist mit
dem Rueckbau des alten Workflows (#1712) entfernt; geblieben sind `_lauf` (hc lokal oder
per ssh) und `_hostname`."""

import shlex
import subprocess
from pathlib import Path

import herdr_env  # Hook-Ordner liegt im sys.path der Aufrufer
import leitstand_warten as lw

ROLLE, PROJEKT = "openspec.rolle", "openspec.projekt"
FRIST = 4      # Sekunden je hc/ssh-Aufruf


def _lauf(rechner: str, args: list, frist: float = FRIST) -> str:
    if rechner:
        argv = lw.SSH + [rechner, " ".join([lw.ENTFERNT_HC] + [shlex.quote(a) for a in args])]
    else:
        lokal = Path.home() / ".local" / "bin" / "hc"
        argv = [str(lokal) if lokal.exists() else (herdr_env.hc_binary() or "hc")] + args
    r = subprocess.run(argv, capture_output=True, text=True, errors="replace",
                       timeout=max(frist, 0.1), stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        fehler = (r.stderr or "").strip().splitlines()
        raise OSError(f"hc {args[0]}: Exit {r.returncode}" + (f" ({fehler[-1][:120]})" if fehler else ""))
    return r.stdout


def _hostname(rechner: str, frist: float) -> str:
    r = subprocess.run(lw.SSH + [rechner, "hostname -s"], capture_output=True, text=True,
                       timeout=max(frist, 0.1), stdin=subprocess.DEVNULL)
    return r.stdout.strip().lower() if r.returncode == 0 else ""
