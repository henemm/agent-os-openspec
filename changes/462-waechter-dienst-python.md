bump: patch

### Fixed — Wächter-Dienst läuft mit dem richtigen Python (#462)

- `scripts/install_watchdog_service.sh` trägt das Python der Sitzung (`command -v python3`, überschreibbar mit `WATCHDOG_PYTHON`) in den launchd-Dienst ein statt `/usr/bin/python3` (3.9): unter 3.9 scheiterte der Import von `bash_gate.py`, der Wächter endete fail-open still und beendete nie etwas.
- Vor dem Eintragen prüft das Skript, dass dieses Python `bash_gate` laden kann, sonst bricht es ohne Dienst ab.
- Der Wächter-Pfad zeigt auf den Marktplatz-Ordner des Plugins (bei Updates mitgezogen) statt auf den versionierten Cache.
