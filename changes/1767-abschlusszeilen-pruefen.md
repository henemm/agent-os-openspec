bump: minor
### Added — Abschlusszeilen vor dem Zusammenführen (#1767)
- Ändert ein PR Programmcode, führen `ship.py` und `gh pr merge` ihn nur zusammen, wenn `Rot vorher:` und `Benutzt:` mit Inhalt im PR-Text stehen (`entfällt, weil …` zählt).
- Reine Doku-, Konfigurations- und Release-Änderungen sind ausgenommen. Abschalten je Projekt: `abschluss_zeilen: false`.
