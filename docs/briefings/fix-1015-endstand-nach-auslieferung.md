---
spec_file: docs/specs/fast/endstand-nach-auslieferung-1015.md
spec_sha256: 0fc936bf2ac30f8b9eafbd7c2ca1b34b35eb2afe608ea7847bdee20f732ffa45
spec_frozen_sha256: 73b3ced34875018954410812b2eb288e5b37ddef7a7aea24726ef58ece09a1c9
---

# PO-Briefing: fix-1015-endstand-nach-auslieferung

- **Spec:** docs/specs/fast/endstand-nach-auslieferung-1015.md
- **Issue:** #1015
- **Erstellt:** 2026-12-16

## Was gebaut wird

Nach der Auslieferung zeigt die Fußzeile deinen nötigen nächsten Schritt statt „Läuft noch“.

## Definition of Done

Ausgeliefert, aber nicht abgeschlossen: Fußzeile, Seitenleiste und Plan zeigen „du bist dran“, und die neue Version ist veröffentlicht.

## Wie geprüft wird

Automatische Tests spielen den echten Ablauf im Auto-Modus durch; ob eine Sitzung tatsächlich noch arbeitet, wird nicht geprüft.

## Kritische Anmerkungen

- Auch eine noch arbeitende Sitzung zeigt „du bist dran“, sofern sie danach kein Warten meldet.
- Gilt laut Beschreibung für vier automatische Betriebsarten; Abnahmekriterien und Testplan nennen nur den Auto-Modus.
- Der Auftrag wird nicht automatisch abgeschlossen; die offene Prüfung bleibt als nächster Schritt sichtbar.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
