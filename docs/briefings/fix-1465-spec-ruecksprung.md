---
spec_file: docs/specs/fast/fix-1465-spec-ruecksprung.md
spec_sha256: fe78b835716e03b450b15b4145d94d48b131c707250d917bcdcbbc35e07b3e57
spec_frozen_sha256: 1f0d875aab1bfec236acff965ef025e9359ff50b5fe835b02ceead3c8ebb2ff8
---

# PO-Briefing: fix-1465-spec-ruecksprung

- **Spec:** docs/specs/fast/fix-1465-spec-ruecksprung.md
- **Issue:** #1465
- **Erstellt:** 2026-12-22

## Was gebaut wird

Nach einem Rücksprung in die Spec-Phase übernimmt der Workflow die alte Freigabe, wenn sich nichts Freigabepflichtiges geändert hat.

## Sichtbare Änderung

- **Heute:** Nach jedem Rücksprung in die Spec-Phase musst du dieselbe Freigabe nochmals erteilen.
- **Danach:** Wurden nur Nachweise oder Testzuordnungen geändert, läuft der Workflow ohne neue Frage weiter; im Protokoll steht „übernommen“.
- **Was wegfällt oder schlechter wird:** Nichts. Ändern sich Ziele, Scope, Akzeptanzkriterien oder sichtbarer Wortlaut, fragt dich der Workflow wie bisher.

## Definition of Done

Nach einem Rücksprung mit nur beweglichen Änderungen läuft der Workflow ohne zweite Freigabe weiter, bei Änderungen am Freigabepflichtigen fragt er weiterhin.

## Wie geprüft wird

Automatische Tests prüfen Übernahme, Nicht-Übernahme, Protokolleintrag und Modus manual; ob die Abgrenzung „beweglich“ fachlich passt, prüfen sie nicht.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
