---
spec_file: docs/specs/fast/gruene-ampel-keine-frage-1348.md
spec_sha256: 681cbd9d5b33e7f1c0e70b78a225cc9ca9665cbc79f6b4ea2b9040381f52f8ed
spec_frozen_sha256: c8c23e24ac0b8a2ff02b1c3cbaaee5fd57e6f76052a71b891d4f2dfca338ae4d
---

# PO-Briefing: fix-1348-gruene-ampel

- **Spec:** docs/specs/fast/gruene-ampel-keine-frage-1348.md
- **Issue:** #1348
- **Erstellt:** 2026-12-21

## Was gebaut wird

Bei grüner Ampel ohne offene Frage wird der PO nicht um Freigabe gebeten, sondern Claude behebt den Grund selbst.

## Sichtbare Änderung

- **Heute:** Liefert die automatische Freigabe trotz grünem Briefing keine Freigabe (zum Beispiel weil die Spec danach geändert wurde), erscheint dem PO eine Freigabe-Bitte ohne Frage. Die Meldung zu „approved - aber …“ nennt das Wort „aber“ nicht.
- **Danach:** In diesem Fall steht ein Schritt für Claude an, der PO sieht keine Bitte und kein „Needs you“. Die Meldung nennt „aber“ als Grund. Aufträge an Sitzungen nennen „auto-approve“.
- **Was wegfällt oder schlechter wird:** Nichts. Rote Ampel, offene Frage und manueller Modus bleiben beim PO.

## Definition of Done

Bei grüner Ampel ohne offene Frage erscheint in Übergaben und Herdr nie mehr eine Freigabe-Bitte an den PO.

## Wie geprüft wird

Automatische Tests prüfen alle fünf Kriterien; ob Herdr real still bleibt, prüft kein Test.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
