---
spec_file: docs/specs/fast/herdr-bild-zoom-1448.md
spec_sha256: bd9e5689ac62a0d9bf305c88676ebbe2756ff578d1353985cee8cb0277cf72d1
spec_frozen_sha256: 9e77b384c3eeb0e369ceb7a1f92ad45517a98fee6381468bb59bdfa614aef429
---

# PO-Briefing: herdr-bild-zoom-1448

- **Spec:** docs/specs/fast/herdr-bild-zoom-1448.md
- **Issue:** #1448
- **Erstellt:** 2026-12-22

## Was gebaut wird

Ein Cmd-Klick auf einen Bildpfad in der Sitzungsausgabe öffnet das Bild groß, zoom- und verschiebbar, mit Blättern.

## Sichtbare Änderung

- **Heute:** Bilder aus der Terminal-Ausgabe lassen sich nicht groß ansehen; nur GitHub-Bildlinks öffnen eine feste Ansicht ohne Zoom.
- **Danach:** Cmd-Klick auf `docs/a/entwurf.png` in einer Read-Zeile öffnet die große Ansicht mit Zoomleiste, Pfeilen und Zähler „2 / 7“. Zoom per Pinch, Scrollen, `+`/`−`/`0`.
- **Was wegfällt oder schlechter wird:** Bei gezoomtem Bild schließt ein Klick die Ansicht nicht mehr (Esc oder zurück auf „passend“). Ein Klick direkt aufs Vorschaubild entfällt.

## Definition of Done

Cmd-Klick auf einen Bildpfad öffnet das Bild auf dem iMac groß, zoombar und blätterbar; Fensterbeleg wird nachgereicht.

## Wie geprüft wird

Automatische Tests prüfen Zoom-, Verschiebe-, Blätter- und Pfadlogik; das echte Fenster und die Bedienung prüft nur die Handabnahme.

## Kritische Anmerkungen

- Abweichung: Cmd-Klick auf den Pfad statt Klick aufs Vorschaubild; im Issue geklärt, Vorschaubild-Klick wird eigenes Ticket.
- Bedienung (Pinch, Ziehen, Tasten) ist nur per Texttest abgedeckt; Wirkung im Fenster erst später per Handabnahme belegt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
