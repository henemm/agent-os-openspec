---
spec_file: docs/specs/fast/gespraechsansicht-1394.md
spec_sha256: 89c0978f06045ff1bac2c542d3a258bb94ebaef39858851e610dbf3bb755abdd
spec_frozen_sha256: 5e61fd014ac9cca8add780fe884cd5a79d891dafa21e59f2841089ac136f3613
---

# PO-Briefing: gespraechsansicht-1394

- **Spec:** docs/specs/fast/gespraechsansicht-1394.md
- **Issue:** #1394
- **Erstellt:** 2026-12-22

## Was gebaut wird

Der PO öffnet ein Thema über die ganze Fläche, liest Antwort samt allen Bildern und antwortet per Klick oder Text.

## Sichtbare Änderung

- **Heute:** In „Mit dir zu klären“ sieht der PO nur Auszüge; Bilder und volle Antwort fehlen.
- **Danach:** „Öffnen ›“ in der Themenzeile zeigt das Thema groß mit vollem Verlauf, Möglichkeiten und Textfeld. Klick auf ein Bild zeigt es links groß, der Dialog bleibt rechts.
- **Was wegfällt oder schlechter wird:** Bei offenem Thema ist die untere Eingabeleiste ausgeblendet. Sonst nichts.

## Definition of Done

Ein offenes Thema lässt sich groß öffnen, zeigt alle Bilder, und Klick oder Text erreicht den richtigen Leitstand.

## Wie geprüft wird

Automatische Tests prüfen Anzeige-Logik und Texte; Bildholen vom anderen Rechner und Klickverhalten prüft nur der echte Durchlauf.

## Kritische Anmerkungen

- Rückkehr zur Übersicht bei entschiedenem Thema, Bildwechsel per Klick und Fehlerfall beim Bildholen haben keinen eigenen automatischen Test.
- Echtes Fensterbild nur bei entsperrtem iMac; sonst bleibt es im Issue offen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
