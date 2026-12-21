---
spec_file: docs/specs/fast/basiszweig-nebenstellen-876.md
spec_sha256: 28ff38f360bbe9108df379fa9da953568e764d5140568da609a62d22479b7c38
spec_frozen_sha256: 2b3c2dccaf978c3e3087410d6ae9de3d6fadb44c7d3bc66be6cde1b41d7dc144
---

# PO-Briefing: basiszweig-nebenstellen-876

- **Spec:** docs/specs/fast/basiszweig-nebenstellen-876.md
- **Issue:** #876
- **Erstellt:** 2026-12-21

## Was gebaut wird

Arbeit auf einem anderen Basiszweig wird auch beim Ausliefern, Prüfen und Abgleichen gegen diesen Zweig behandelt.

## Sichtbare Änderung

- **Heute:** Ausliefern, Prüfen und Abgleich richten sich ohne ausdrückliche Angabe nach dem Hauptzweig.
- **Danach:** Ist für eine Arbeit etwa der Zweig „entwicklung“ hinterlegt, gehen Änderungsvorschlag und Prüfungen dorthin. Das Ausliefern wartet dann auf keine Veröffentlichung und meldet das. Ohne Angabe bleibt alles wie bisher.
- **Was wegfällt oder schlechter wird:** Bei anderer Basis gibt es kein Warten auf die Veröffentlichung, und das zugehörige Ticket bleibt nach dem Zusammenführen offen.

## Definition of Done

Eine Arbeit mit anderem Basiszweig liefert dorthin aus und wird dagegen geprüft; alle Tests bestehen und die Version ist veröffentlicht.

## Wie geprüft wird

Automatische Tests mit Übungsablagen und nachgestelltem GitHub belegen jedes Kriterium; ein echter Lauf gegen GitHub wird nicht nachgewiesen.

## Kritische Anmerkungen

- Passen mehrere Arbeiten gleich gut zum Zweig, geht der Vorschlag trotz Hinweis an den Hauptzweig.
- Eine weitere Vorarbeits-Suche im Abgleich prüft weiterhin nur den Hauptzweig.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
