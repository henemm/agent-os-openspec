---
spec_file: docs/specs/fast/staging-ac-nachgelagert.md
spec_sha256: 94f24f84d7ff7c3e39b5f932a3b88577cc88c9a1f889fe775356d2b1c976d436
spec_frozen_sha256: 0a75eb3481742fb1157e8d54a5c6c0b76cf34a34879df16a526339fe8ec50e2c
---

# PO-Briefing: staging-ac-nachgelagert

- **Spec:** docs/specs/fast/staging-ac-nachgelagert.md
- **Issue:** #1610
- **Erstellt:** 2026-12-25

## Was gebaut wird

Der bereits vorhandene Weg für Kriterien, die erst nach der Auslieferung belegbar sind, wird in Sperrmeldung und Anleitungen sichtbar.

## Sichtbare Änderung

- **Heute:** Die Sperrmeldung bei einem offenen Punkt nennt keinen Ausweg; der Weg für Nachweise nach der Auslieferung ist kaum auffindbar.
- **Danach:** Die Meldung nennt die Markierung „nachgelagert“ und den Nachweis-Befehl; die Spec-Anleitungen verlangen diese Markierung bei Staging-Kriterien.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Bei einem offenen Punkt ohne Markierung nennt die Sperrmeldung den Weg, und beide Spec-Anleitungen schreiben die Markierung vor.

## Wie geprüft wird

Neue Tests prüfen Sperrmeldung und Anleitungstexte; die unveränderten Fälle sichern bestehende Tests ab, ob die Texte inhaltlich verständlich sind, nicht.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
