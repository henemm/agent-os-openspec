---
spec_file: docs/specs/fast/entscheidungskarten-live-1502.md
spec_sha256: 85f8eab9c0316f5793d0182af0f8923bb49b1ec223818dbab60cd111a77275fe
spec_frozen_sha256: 5dc9a2dd5a3dc5d63a0407818df0b9af44dc7958c5a07cd70b7e37dbe852022f
---

# PO-Briefing: entscheidungskarten-live

- **Spec:** docs/specs/fast/entscheidungskarten-live-1502.md
- **Issue:** #1502
- **Erstellt:** 2026-12-23

## Was gebaut wird

Entscheidungskarten erscheinen nur noch, solange die fragende Sitzung wirklich auf den PO wartet, und verschwinden sonst von selbst.

## Sichtbare Änderung

- **Heute:** Eine Karte bleibt unter „Mit dir zu klären“ stehen, bis jemand sie schließt, auch wenn der PO längst woanders geantwortet hat.
- **Danach:** Antwortet der PO in der Arbeitssitzung, ist die Karte sofort weg. Neu gibt es den Knopf „Keine davon“ neben „Nachfragen“. „Für dich entschieden“ zeigt „Thema: gewählte Möglichkeit“, der Satz steht klein darunter.
- **Was wegfällt oder schlechter wird:** Die 4-Stunden-Meldung und die Meldung „bitte selbst schliessen“ entfallen. Alte offene Karten verschwinden bei der Auslieferung; der Leitstand legt sie neu ab.

## Definition of Done

Eine Karte verschwindet ohne Zutun, sobald die Sitzung antwortet oder arbeitet, und „Keine davon“ sowie die neue „Für dich entschieden“-Zeile funktionieren.

## Wie geprüft wird

Python- und Node-Tests decken alle Kriterien ab, dazu ein Durchlauf mit echter Sitzung; das Aussehen im Cockpit prüfen sie nicht.

## Kritische Anmerkungen

- Gewünschte Meldung an den Projekt-Leitstand entfällt ganz; die Spec streicht sie, passend zur späteren Leitstand-Entscheidung.
- Der Verlaufseintrag der PO-Antwort entsteht nur, wenn Arbeitssitzung und Leitstand auf demselben Rechner laufen.
- Zusätzlich eingebaut: Projektfilter, sodass ein Leitstand nur Themen seines eigenen Projekts erledigt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
