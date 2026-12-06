---
spec_file: docs/specs/fast/fix-773-du-zeile.md
spec_sha256: d2b1844a829cb6e7e409d844502c669e45fe3a575c883b9043ef1853a2362f84
spec_frozen_sha256: 1325fd9c8c83da61d06ec25f93f0632a5aa49da7494474621051e52a7b32ec6f
---

# PO-Briefing: fix-773-du-zeile

- **Spec:** docs/specs/fast/fix-773-du-zeile.md
- **Issue:** #773
- **Erstellt:** 2026-12-06

## Was gebaut wird

Im Automatik-Modus meldet das Plan-Fenster „Läuft noch, du musst nichts tun“, statt dich zum Tippen eines Schritts aufzufordern.

## Definition of Done

Im Automatik-Modus zeigt das Plan-Fenster bei Analyse und ähnlichen Schritten kein „Du:“ mehr; Freigabe und Start bleiben als Aufgabe an dich sichtbar.

## Wie geprüft wird

Automatische Tests prüfen Automatik- und Handmodus sowie Freigabe und Start; die Darstellung im echten Fenster prüft kein Test.

## Kritische Anmerkungen

- Die Spec nennt keinen eigenen Testplan; die Kriterien sind konkret, die Tests entstehen erst in der Testphase.
- Fehlgeschlagene Auslieferung und Deploy bleiben ausdrücklich ausgenommen und zeigen weiter „Du“.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
