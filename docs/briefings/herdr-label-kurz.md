---
spec_file: docs/specs/fast/feat-1073-herdr-label-kurz.md
spec_sha256: b7b2cb228d59646909b87569102031be5e2c443719d1523215c12f5fd62880df
spec_frozen_sha256: 2eb8a815dc12b1064ab12b4ffc64d8ba7bed9f47add83333ace90af636b95238
---

# PO-Briefing: herdr-label-kurz

- **Spec:** docs/specs/fast/feat-1073-herdr-label-kurz.md
- **Issue:** #1073
- **Erstellt:** 2026-12-20

## Was gebaut wird

Arbeitsbereiche in der Herdr-App bekommen kurze, unterscheidbare Namen, und selbst vergebene Namen bleiben bei Übergaben erhalten.

## Sichtbare Änderung

- **Heute:** Neue Arbeitsbereiche heissen Nummer plus Titel, bis 40 Zeichen. Die Seitenleiste zeigt nur etwa 15, lange Namen sehen gleich aus.
- **Danach:** Nummer plus Titelanfang bis zum ersten Doppelpunkt, höchstens 16 Zeichen, einstellbar. Beispiel: „#92 Kunde“. Ein selbst gesetzter Name bleibt bei Übergabe im selben Arbeitsbereich bestehen.
- **Was wegfällt oder schlechter wird:** Alles nach dem ersten Doppelpunkt im Titel erscheint nicht mehr im Namen. Titel ohne Kurzwort-Präfix werden hart abgeschnitten.

## Definition of Done

Neue Arbeitsbereiche erscheinen in der Herdr-Seitenleiste mit kurzem Namen, und ein selbst gesetzter Name überlebt eine Übergabe.

## Wie geprüft wird

Automatische Tests mit Attrappe der Herdr-App prüfen Kürzung, Einstellung und Namensübernahme; das Aussehen in der echten Seitenleiste prüft niemand.

## Kritische Anmerkungen

- Test Plan nennt keine Tests je Kriterium; die Zuordnung der fünf Kriterien zu Tests ist nicht belegt.
- Jeder Name ohne „#“ am Anfang gilt als selbst gesetzt, auch ein automatisch vergebener Standardname der App.
- Titel wie „fix: …“ ergeben identische Namen „#N fix“; unterscheidbar bleibt nur die Nummer.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
