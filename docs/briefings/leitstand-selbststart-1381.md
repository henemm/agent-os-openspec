---
spec_file: docs/specs/issue-1381-leitstand-selbststart.md
spec_sha256: 4894e4faa80c7cd20124b30fd8e082a739d3e9877ac1ebb212d1182261a3ce23
spec_frozen_sha256: 0c58346ae3290519b09076374ba9324561138c86d15989b1c18e849cb5373958
---

# PO-Briefing: leitstand-selbststart-1381

- **Spec:** docs/specs/issue-1381-leitstand-selbststart.md
- **Issue:** #1381
- **Erstellt:** 2026-12-22

## Was gebaut wird

Wartet eine Arbeitssitzung und fehlt der Leitstand ihres Projekts auf allen Rechnern, startet automatisch genau einer, ohne Fenster.

## Definition of Done

Auf dem MacBook Pro startet ein Wegwerf-Projekt genau einen Leitstand, ein zweiter Aufruf meldet „vorhanden“, und alle Tests laufen grün.

## Wie geprüft wird

Automatische Tests mit untergeschobenen Rechnern belegen Start und Doppelstart-Schutz; der echte Lauf erfolgt nur auf dem MacBook Pro, nicht auf dem iMac.

## Kritische Anmerkungen

- Zusätzlich zur Anfrage: Abschalter, 60-Sekunden-Entprellung und Logdatei; sie dienen dem Doppelstart-Schutz, sind aber nicht verlangt.
- Ist ein Rechner nicht erreichbar, startet kein Leitstand; das ist als bekannte Grenze dokumentiert.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
