---
spec_file: docs/specs/fast/fix-763-uebergabe-arbeitsbereich.md
spec_sha256: 366f46366598788818d8c32511ee607495618a71aa6c30aa589d045e0826d8d5
spec_frozen_sha256: 1d69fb9824d50865ac2e94b475b22a786281d80b262c56543e2ebfed7b0ba182
---

# PO-Briefing: fix-763-uebergabe-arbeitsbereich

- **Spec:** docs/specs/fast/fix-763-uebergabe-arbeitsbereich.md
- **Issue:** #763
- **Erstellt:** 2026-12-06

## Was gebaut wird

Jede frische Sitzung nach einem Phasenwechsel erscheint als eigener Eintrag in der Seitenleiste, und Prüf-Teilagenten starten keine zweite Sitzung mehr.

## Definition of Done

Nach drei Phasenwechseln steht genau ein Seitenleisten-Eintrag mit einer Sitzung da, kein Tab, und ein Teilagent löst keinen Start aus.

## Wie geprüft wird

Vier automatische Tests mit simuliertem herdr belegen je ein Abnahmekriterium; echtes herdr und ältere Claude-Versionen bleiben ungeprüft.

## Kritische Anmerkungen

- Das Aufräumen schließt jetzt den ganzen alten Arbeitsbereich; die Schutzregeln (nie eigenes Fenster, nie bei Endmarke) haben kein eigenes Abnahmekriterium.
- Ältere Claude-Code-Versionen ohne Teilagenten-Kennung behalten den Doppelstart-Fehler (dokumentiert, bewusst so).

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
