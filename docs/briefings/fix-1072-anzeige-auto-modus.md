---
spec_file: docs/specs/modules/anzeige-auto-modus-fehlschlag.md
spec_sha256: bee269dac6872963acf2e06311e7fd84c88e030552004e995f554a8938afd51b
spec_frozen_sha256: 629cb83f6a4f100d0ffda5aea9138d57f8fad068ccaf2bf617bb0bb2a27cd0c4
---

# PO-Briefing: fix-1072-anzeige-auto-modus

- **Spec:** docs/specs/modules/anzeige-auto-modus-fehlschlag.md
- **Issue:** #1072
- **Erstellt:** 2026-12-17

## Was gebaut wird

Im Auto-Modus meldet Claude gescheiterte Auslieferungen als eigene Arbeit, statt von dir einen Befehl zu verlangen.

## Definition of Done

Bei roter Auslieferung liest du „Claude behebt …“, und eine ruhende Sitzung ohne Wartevermerk wird einmal angestoßen.

## Wie geprüft wird

Automatische Tests prüfen Anzeigetexte und Anstoßen mit erfundenen Daten; ob Claude den Fehler wirklich behebt, prüfen sie nicht.

## Kritische Anmerkungen

- Abweichung: Ohne Erlaubnis zum selbstständigen Live-Stellen bleibt der Tippbefehl; du wolltest eine Frage ohne Befehl.
- Scheitert das Live-Stellen bei bereits geschlossener Aufgabe, wird die Sitzung geschlossen statt angestoßen.
- Ob das verwandte Anliegen #1038 damit erledigt ist: laut Spec nein, ohne Begründung.

## Freigabe-Frage

Darf der Tippbefehl bleiben, wo Claude nicht selbst live stellen darf, obwohl du dort nur eine Frage wolltest?

## Ampel

Ampel: rot
