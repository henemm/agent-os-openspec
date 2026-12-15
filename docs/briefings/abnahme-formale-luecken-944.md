---
spec_file: docs/specs/fast/abnahme-formale-luecken-944.md
spec_sha256: 554f7bfb3eebe60c851f65a435ee2211bde3aa04a083fdf1b7526729c9fe0091
spec_frozen_sha256: 54ffbb6e8392ecba36b65fd2a5a87296eeb37580a56b055af4f260d209c2889e
---

# PO-Briefing: abnahme-formale-luecken-944

- **Spec:** docs/specs/fast/abnahme-formale-luecken-944.md
- **Issue:** #944
- **Erstellt:** 2026-12-15

## Was gebaut wird

Offene Kästchen in der Definition of Done kosten keinen Abnahmeversuch und öffnen kein Issue, sondern gehen als Hinweis an die Abnahme-Sitzung.

## Definition of Done

Tests laufen grün, der Altfall #926 wird mit den echten Daten nachgespielt, und Changelog sowie Version sind aktualisiert.

## Wie geprüft wird

Automatische Tests prüfen Hinweis statt Befund, Sitzungsstart, unveränderten Zähler und unveränderte echte Befunde; der Altfall #926 wird nur manuell nachgespielt.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
