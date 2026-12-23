---
spec_file: docs/specs/fast/go-abschaffen-1491.md
spec_sha256: ae601cb41650f5c88fef921c8bfe1ed370e7ec8a5fefa48bfaee80a38705b8a0
spec_frozen_sha256: 1c11a364b53a4512d47b75bca6e5639f114b673fd8c7945bd15432def9320fa0
---

# PO-Briefing: feat-1491-go-abschaffen

- **Spec:** docs/specs/fast/go-abschaffen-1491.md
- **Issue:** #1491
- **Erstellt:** 2026-12-23

## Was gebaut wird

Nach grünen Tests geht der Workflow von selbst weiter, ohne dass der PO „go“ schreiben muss.

## Sichtbare Änderung

- **Heute:** Im manuellen Modus wartet der Workflow nach grünen Tests auf ein getipptes „go“ des PO.
- **Danach:** Liegt ein gültiges, frisches Testergebnis vor (zuvor rot, jetzt grün, höchstens 30 Minuten alt), läuft der Workflow sofort weiter. Fehlt es oder ist es rot, meldet die Sitzung den Grund und wartet nicht mehr auf den PO.
- **Was wegfällt oder schlechter wird:** Die „go“-Aufforderung in Ausgaben, Vorlagen, Doku und Leitstand-Auftrag entfällt. Der PO kann nach grünen Tests nicht mehr bremsen; ein getipptes „go“ bleibt harmlos.

## Definition of Done

Nach grünen Tests im manuellen Modus läuft der Workflow ohne „go“ weiter, und nirgends steht noch eine „go“-Aufforderung.

## Wie geprüft wird

Automatische Tests belegen Weiterlauf bei gültigem Ergebnis, Halt bei rotem oder altem, keine Sperre und keine „go“-Texte; Gegenprüfung bleibt ungetestet.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
