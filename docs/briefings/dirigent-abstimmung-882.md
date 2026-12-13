---
spec_file: docs/specs/feat-882-dirigent-abstimmung.md
spec_sha256: 1dc2170c0bfbc9ba25a9e051f9f8550377de64588e355eba70bed35606622cbd
spec_frozen_sha256: 85f7c7ebb2c4b9e1cfa20d4eb21f45c1d0819322e4d940981ecc4537829dcb64
---

# PO-Briefing: dirigent-abstimmung-882

- **Spec:** docs/specs/feat-882-dirigent-abstimmung.md
- **Issue:** #882
- **Erstellt:** 2026-12-13

## Was gebaut wird

Dirigent und Aufräumer schließen Sitzungen ohne Konflikt, und bei echtem Rechner-Ausfall meldet sich der Dirigent einmal.

## Definition of Done

Sitzungen erledigter Issues werden geschlossen, arbeitende nie, „schon weg" gilt als Erfolg, und ein Rechner-Ausfall löst genau eine Meldung aus.

## Wie geprüft wird

Automatische Tests prüfen Schließen, Wettlauf und Meldelogik; der tatsächliche Versand und die Änderung der globalen Regeln werden nur manuell belegt.

## Kritische Anmerkungen

- Globale Regeln (außerhalb des Repos) und echter Nachrichtenversand haben keinen automatischen Test, nur Nachweis per Kommentar.
- Ausfall gilt erst nach zwei Runden in Folge; Mehrfach-Ausfälle werden einzeln statt gebündelt gemeldet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
