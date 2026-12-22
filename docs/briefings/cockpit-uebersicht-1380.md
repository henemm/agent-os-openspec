---
spec_file: docs/specs/fast/uebersicht-themen-1380.md
spec_sha256: 1bc8c0e0478c35c027d9f1b30304b5f4b412ca5cb883cdbe0d5e89ebaddcea12
spec_frozen_sha256: 936fdd3e41de2274d4a781afe43f8989084e1a5d99151355ac2a2be9a89d4b0c
---

# PO-Briefing: cockpit-uebersicht-1380

- **Spec:** docs/specs/fast/uebersicht-themen-1380.md
- **Issue:** #1380
- **Erstellt:** 2026-12-22

## Was gebaut wird

Die Übersicht zeigt oben offene Themen zum Klären und darunter „Für dich entschieden“; die Ansicht „Entscheidungen“ entfällt.

## Sichtbare Änderung

- **Heute:** Es gibt vier Ansichten, darunter „Entscheidungen“ mit Zähler. Die Übersicht zeigt oben keine Themen des Leitstands.
- **Danach:** Über den Projekten steht „Mit dir zu klären“, je Thema eine Zeile, zum Beispiel „Beetplan teilen“ mit Möglichkeiten, Empfehlung und „Nachfragen“. Darunter steht „Für dich entschieden“ mit „Anders machen“.
- **Was wegfällt oder schlechter wird:** Die Ansicht „Entscheidungen“ samt Tastenkürzel und Zähler. „Antworten“ führt in die Übersicht statt dorthin. Projekte ohne Leitstand haben dort keine Themen.

## Definition of Done

Der Umschalter zeigt nur Cockpit, Klassisch und Backlog, und offene sowie entschiedene Themen erscheinen in der Übersicht wie beschrieben.

## Wie geprüft wird

Automatische Tests prüfen jede Anforderung, einschließlich Lesetakt und Empfehlung; die Optik im echten Fenster ist nur bei entsperrtem iMac belegt.

## Kritische Anmerkungen

- Ursprungsanfrage lag nur als Titel vor; Deckung nicht vollständig prüfbar.
- Die große Gesprächsansicht ist bewusst ausgeklammert (#1394).

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
