---
spec_file: docs/specs/fast/dienst-serverstart-918.md
spec_sha256: 337638f1def4b8392f4b902f35ff4be8066f05b20278200b4b1f4931986eb887
spec_frozen_sha256: 390870a658c228ae78305fa89bedc35694424ab13a0fe945db9bcd883e147f3a
---

# PO-Briefing: fix-918-dienst-serverstart

- **Spec:** docs/specs/fast/dienst-serverstart-918.md
- **Issue:** #918
- **Erstellt:** 2026-12-15

## Was gebaut wird

Der Dirigent-Dienst startet auf dem Server wirklich eine Claude-Sitzung und meldet Erfolg nur, wenn dort ein Agent läuft.

## Definition of Done

Der Dienst startet auf dem Server eine Sitzung, die in der Agentenliste erscheint; ohne Agent wird der Bereich geschlossen und "fehler" protokolliert.

## Wie geprüft wird

Automatische Tests mit nachgebautem Herdr prüfen Befehlswahl, Erfolg und Fehlerfall; der echte Serverlauf bleibt manuelle Abnahme.

## Kritische Anmerkungen

- Seitenleisten-Exit 2 wird nur sichtbar gemacht (Fehlertext im Protokoll), nicht behoben; Ursache läge im Infra-Repository, dort eigenes Issue.
- Die Regel zur Befehlswahl bei entfernten Rechnern widerspricht sich (Linux-Ziel versus "taskpolicy unverändert"); Umsetzung muss das klären.
- Test für das Zeitlimit der Agentenprüfung (20 s) und für den Fehlschlag des Startkommandos ist nicht ausdrücklich geplant.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
