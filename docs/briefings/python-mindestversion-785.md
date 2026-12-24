---
spec_file: docs/specs/fast/python-mindestversion-785.md
spec_sha256: 32c82583bd5077524dd8574db356e0a5f9bab70737f58ba496321eb06e15c359
spec_frozen_sha256: b1c6dcc518e17365555a8ab1f9be82551c9e0fbe1ce1b9328033ed326eed3d35
---

# PO-Briefing: python-mindestversion-785

- **Spec:** docs/specs/fast/python-mindestversion-785.md
- **Issue:** #785
- **Erstellt:** 2026-12-24

## Was gebaut wird

Ältere Python-Versionen als 3.10 führen zu einer klaren Fehlermeldung statt eines kryptischen Absturzes; die Mindestversion wird dokumentiert.

## Sichtbare Änderung

- **Heute:** Unter dem Mac-eigenen Python 3.9 brechen die Hilfsprogramme mit einem unverständlichen Typfehler ab.
- **Danach:** Sie enden mit einer Zeile: Mindestversion 3.10, gefundene Version, Hinweis auf PATH/Homebrew.
- **Was wegfällt oder schlechter wird:** Nichts. Python 3.9 lief bisher ohnehin nicht.

## Definition of Done

Unter Python 3.9 erscheint die klare Meldung, unter 3.10 oder neuer ändert sich nichts, und README sowie CLAUDE.md nennen Python 3.10.

## Wie geprüft wird

Automatische Tests simulieren Python 3.9 und die echte Version und prüfen Docstring- und README-Text; echte 3.9-Umgebungen werden nicht getestet.

## Kritische Anmerkungen

- Die Meldung gilt nur für sechs genannte Module; ob alle übrigen Hooks (etwa die Qualitätsprüfung) sie auslösen, steht nicht in der Spec.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
