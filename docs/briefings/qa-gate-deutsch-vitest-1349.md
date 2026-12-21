---
spec_file: docs/specs/fast/qa-gate-deutsch-vitest-1349.md
spec_sha256: a3cee377d543f049cf222ff7f79bfede314ddbfbc32abf7df52120bcc5acd1be
spec_frozen_sha256: 2367f6206300ea925d9baca8355e3e0efa5ae323806a41c3e68f2359bbe5350f
---

# PO-Briefing: qa-gate-deutsch-vitest-1349

- **Spec:** docs/specs/fast/qa-gate-deutsch-vitest-1349.md
- **Issue:** #1349 (zusammen mit #878)
- **Erstellt:** 2026-12-21

## Was gebaut wird

Grüne Testläufe mit deutscher Zusammenfassung oder Vitest-Ausgabe werden automatisch als grün erkannt, ohne dass der PO ein Wort tippen muss.

## Definition of Done

Ein Lauf mit „14 ok, 0 Fehler" oder Vitest „208 passed" gilt als grün; Fehlschläge oder eine Zeile „exit N" ungleich 0 bleiben rot.

## Wie geprüft wird

Automatische Tests prüfen alle sechs Kriterien mit deutschen, Vitest- und Exit-Beispielen sowie die bestehenden Testläufer-Formate; echte Projekt-Läufe prüfen sie nicht.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
