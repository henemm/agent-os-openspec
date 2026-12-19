---
spec_file: docs/specs/fast/feat-1265-backlog-ansicht.md
spec_sha256: 8f7a74d52ad7a4995bc363be5e11b63ffc1847f9437419fc295ab5069c7c2776
spec_frozen_sha256: 60054d920860b012b81adcefccb54987430b19d0a225cbcf0629e5b0a9d4d79d
---

# PO-Briefing: feat-1265-backlog-ansicht

- **Spec:** docs/specs/fast/feat-1265-backlog-ansicht.md
- **Issue:** #1265
- **Erstellt:** 2026-12-19

## Was gebaut wird

Das Cockpit zeigt eine vierte Ansicht „Backlog“: offene Issues gegliedert nach Projekt, Epic und Issue, mit anklickbarer Auswertung.

## Definition of Done

Die Backlog-Ansicht zeigt für jedes Projekt dieselbe Zahl offener Issues wie GitHub, filterbar, hell und dunkel in der Vorschau geprüft.

## Wie geprüft wird

Automatische Tests prüfen Gliederung, Einordnung, Zählung und Filter; das Aussehen und das echte Fenster werden nur von Hand abgenommen.

## Kritische Anmerkungen

- Reihenfolge ändern und Epics zuordnen fehlen bewusst; sie kommen mit #1266, Issue #1265 deckt nur Ansehen und Auswerten ab.
- Das Aussehen der Ansicht hat keinen automatischen Test; der Blick im echten Fenster steht noch aus.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
