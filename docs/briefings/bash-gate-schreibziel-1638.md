---
spec_file: docs/specs/fast/bash-gate-schreibziel-1638.md
spec_sha256: a70b2584f090db7ea5be574a1bdd79c2934a3b63d2109359dd0c081344c1b78b
spec_frozen_sha256: 5bff6ba7f4e7c87bdd744f717c3fbcbc4e4de01d023c372c679d340822e676ba
---

# PO-Briefing: bash-gate-schreibziel-1638

- **Spec:** docs/specs/fast/bash-gate-schreibziel-1638.md
- **Issue:** #1638
- **Erstellt:** 2026-12-25

## Was gebaut wird

Der Schutzalarm für Zustandsdateien schlägt nur noch bei echtem Schreibziel an, nicht bei bloßer Erwähnung eines Hook-Pfads.

## Sichtbare Änderung

- **Heute:** Ein Befehl, der nur einen Hook-Pfad liest oder im Text erwähnt, wird mit "Direct state file manipulation" blockiert.
- **Danach:** `cp .claude/hooks/a.py /tmp/x` oder ein Protokolleintrag mit Pfad im Text läuft durch; `echo x > .claude/hooks/a.py` bleibt gesperrt.
- **Was wegfällt oder schlechter wird:** Nichts. Unbekannte Schreiber wie `python -c` bleiben weiter gesperrt.

## Definition of Done

Prüfer-Agent kann sein Protokoll mit Pfadverweis schreiben, während echte Schreibzugriffe auf Hook- und Workflow-Dateien weiter blockiert werden.

## Wie geprüft wird

Neue Tests gegen eine Wegwerf-Sandbox prüfen erlaubte und blockierte Fälle; bestehende Gate-Tests müssen grün bleiben.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
