---
spec_file: docs/specs/fast/freigabe-fortsetzung-1676.md
spec_sha256: c0368914b095dd1b3f0a8244b4f794eb9c5d2a710e592c3205d17233e4e530d3
spec_frozen_sha256: 1759fab69c0986bb805690a1f528c516117f359507976d4b1d4b69d61e00e083
---

# PO-Briefing: fix-1676-freigabe-fortsetzung

- **Spec:** docs/specs/fast/freigabe-fortsetzung-1676.md
- **Issue:** #1676
- **Erstellt:** 2026-12-27

## Was gebaut wird

Nach einer Freigabe über den Leitstand arbeitet genau eine frische Sitzung weiter, ohne an zurückgelegtem Freigabe-Text hängenzubleiben.

## Sichtbare Änderung

- **Heute:** Wird die Freigabe per Leitstand gesendet, bleibt sie in der Eingabezeile liegen. Die Sitzung wird nicht geleert, die Fortsetzung steht still.
- **Danach:** Der Helfer erkennt die zurückgelegte Freigabe, löscht sie und leert die Sitzung genau einmal. Danach läuft ein Auftrag weiter. Eigener angefangener Text des PO bleibt unberührt.
- **Was wegfällt oder schlechter wird:** Nichts. Neu: Solange ein Selbst-Leeren aussteht, wird das Schliessen des eigenen Terminals angehalten. Fremde Terminals bleiben schliessbar. Ist das Terminal des Helfers beendet, startet keine Ersatzsitzung.

## Definition of Done

Nach `approved` über den Leitstand läuft bei eingeschalteter Kontextübergabe genau eine frische Sitzung weiter, belegt im Protokoll eines Echtlaufs.

## Wie geprüft wird

Automatische Tests decken Löschen, Fremdtext, beendetes Terminal und Schliess-Sperre ab; die Einmal-Fortsetzung (AC-5, nachgelagert) wird nur im Echtlauf nachgewiesen.

## Kritische Anmerkungen

- AC-5 (Einmal-Fortsetzung) hat keinen automatischen Test, nur einen späteren Echtlauf; die Spec benennt das ausdrücklich als nachgelagert.
- Fehlt der Bildschirm bei laufendem Terminal, startet weiter eine Ersatzsitzung; der Tech Lead hat das wegen bestehender Tests so klargestellt.
- Issue-Text lag nicht vor; geprüft nur gegen Spec und Zusammenfassung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
