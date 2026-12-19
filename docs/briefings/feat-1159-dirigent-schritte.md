---
spec_file: docs/specs/feat-1159-dirigent-schritte.md
spec_sha256: fcff1171168f5800d24b82c823cf4a9823d510efa413c9b6b0e686a5d8f6d804
spec_frozen_sha256: 714bc1a420776d45d638f32e28efab9d1f2dfa5d44048b94c26bb5c45d000250
---

# PO-Briefing: feat-1159-dirigent-schritte

- **Spec:** docs/specs/feat-1159-dirigent-schritte.md
- **Issue:** #1159
- **Erstellt:** 2026-12-19

## Was gebaut wird

Nach deiner Freigabe startet der Dirigent selbst Bauen, Prüfen und Ausliefern einer Aufgabe, höchstens ein Rücksprung, dann Meldung.

## Definition of Done

Nach deiner Spec-Freigabe läuft eine Aufgabe ohne getippten Befehl bis zur Auslieferung, und alle Tests samt bisheriger Dirigent-Tests sind grün.

## Wie geprüft wird

Automatische Tests mit simuliertem Herdr belegen jede Anforderung; ein echter Durchlauf samt Rücksprung ist erst nach dem Ausliefern möglich.

## Kritische Anmerkungen

- Zusätzlich, nicht verlangt: nach erstem Auslieferungs-Fehlschlag startet automatisch eine Reparatur-Sitzung, die selbst behebt und ausliefert.
- Zusätzlich, nicht verlangt: Ist das Issue 15 Minuten nach Auslieferung noch offen, beginnt automatisch ein neuer Anlauf.

## Freigabe-Frage

Soll der Dirigent nach einem Auslieferungs-Fehlschlag automatisch eine Reparatur-Sitzung starten und offene Issues neu anlaufen lassen, oder sofort dich melden?

## Ampel

Ampel: rot
