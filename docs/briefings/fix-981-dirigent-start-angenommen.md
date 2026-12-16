---
spec_file: docs/specs/fast/fix-981-dirigent-start-angenommen.md
spec_sha256: fcdbce99b069d17f7ce9c0decd938eaaffeb1c7245a75b8408ca4ccf6f5a2beb
spec_frozen_sha256: 9064d64aaf1ab803caee7d850794282a32604eb116ccdb96ea88e57fb4ab98dc
---

# PO-Briefing: fix-981-dirigent-start-angenommen

- **Spec:** docs/specs/fast/fix-981-dirigent-start-angenommen.md
- **Issue:** #981
- **Erstellt:** 2026-12-16

## Was gebaut wird

Ferngestartete Sitzungen erhalten ihre Befehle; nicht angenommene Aufträge werden einmal wiederholt, dann als Störung gemeldet.

## Definition of Done

Auf dem iMac nimmt eine ferngestartete event-planer-Sitzung ihren Auftrag an, und alle automatischen Tests laufen grün.

## Wie geprüft wird

Tests belegen Startbefehl, Fehlstart-Behandlung und Schutz ruhender Sitzungen; die Auftragsannahme auf dem iMac zeigt erst der Echtbetrieb.

## Kritische Anmerkungen

- Ganz beendete Sitzungen gelten nicht als Fehlstart; das Issue kann weiter unbearbeitet bleiben.
- Befehle werden nur bei Fernstarts zugeschaltet; von Hand gestarteten Sitzungen auf dem iMac hilft das nicht.
- Nach zwei Fehlstarts bleibt das Issue gesperrt; das Aufheben der Sperre hat kein eigenes Abnahmekriterium.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
