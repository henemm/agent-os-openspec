---
spec_file: docs/specs/fast/fix-1478-warte-hinweis.md
spec_sha256: 04f0fbaaf9f4bb26e5676d485c2ee6a4a4c5ad95a8060464856505dd34355991
spec_frozen_sha256: efa16a15a2307d6b57f977443924ab31b0abcbe07ed2f170d8314688423d0870
---

# PO-Briefing: fix-1478-warte-hinweis

- **Spec:** docs/specs/fast/fix-1478-warte-hinweis.md
- **Issue:** #1478
- **Erstellt:** 2026-12-22

## Was gebaut wird

Der Leitstand meldet wartende Sitzungen nur noch mit Ticket und Rechner, damit du sie in deinem Cockpit findest.

## Definition of Done

Eine wartende Sitzung ohne Ticket wird angehalten und die Meldung nennt den Weg; Sitzungen mit Ticket laufen ungebremst durch.

## Wie geprüft wird

Automatische Tests prüfen Sperre, Durchlass, Fehlertoleranz und die Leitstand-Anleitung; ob die Sitzung in deinem echten Cockpit erscheint, prüfen sie nicht.

## Kritische Anmerkungen

- Die Anleitungs-Prüfung sucht nur Stichworte im Text; ob der Leitstand sie befolgt, bleibt ungeprüft.
- Cockpit-Sichtbarkeit beruht auf der Handprüfung vom 22.12., nicht auf einem Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
