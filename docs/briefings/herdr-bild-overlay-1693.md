---
spec_file: docs/specs/fast/herdr-bild-overlay-1693.md
spec_sha256: 27914a9e967f5e0c8266d0ce2496c27d56fb1a20a4ffbd0618f8b48265db0cb1
spec_frozen_sha256: f0564182bd0cb01239412f29697dc1c0cabdfce5e9b4e7e2b23d4179a37fcba9
---

# PO-Briefing: herdr-bild-overlay-1693

- **Spec:** docs/specs/fast/herdr-bild-overlay-1693.md
- **Issue:** #1693
- **Erstellt:** 2026-12-27

## Was gebaut wird

Per Tastenkürzel oder Befehlssuche zeigt die Herdr-App alle Bilder der gewählten Sitzung fenstergroß, neuestes zuerst.

## Sichtbare Änderung

- **Heute:** Bilder erscheinen nur winzig in der Sitzungsspalte; bei „+9 images“ sind die Pfade nicht erreichbar.
- **Danach:** ⇧⌘I öffnet alle Bilder der Sitzung im ganzen Fenster, mit Blättern und Zoom; Esc oder Klick schließt. Auch per Befehlssuche „Bilder dieser Sitzung groß zeigen“.
- **Was wegfällt oder schlechter wird:** Nichts. Die Ctrl/Cmd-Klick-Wege bleiben, öffnen aber ebenfalls fenstergroß. Eine bereits geänderte Tastenbelegung erhält neue Standardtasten bei Updates nicht mehr automatisch.

## Definition of Done

Auf MacBook Pro und iMac eingespielt zeigt ⇧⌘I das neueste Sitzungsbild fenstergroß, Esc schließt, und der Prüfbefehl der App ist grün.

## Wie geprüft wird

Automatische Tests decken Bildsuche, Sitzungswahl, Kürzel-Einrichtung und Mod-Konfiguration ab; der echte Tastendruck und das Fensterbild sind nur manuell belegbar.

## Kritische Anmerkungen

- Statt „Klick aufs Bild“ gibt es ein Tastenkürzel, weil Herdr keinen Klick liefert; vom Leitstand entschieden (Weg A).
- Der echte Tastendruck ist möglicherweise nicht belegbar und bleibt dann als „Tastenbeleg ausstehend“ offen; iMac-Bild erst später.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
