---
spec_file: docs/specs/fast/epic-freigabe-auslasten-1694.md
spec_sha256: 07e1972f4ccde47e52a156e6d0ef31eae5fef93b82291fb43c8a530619b8971c
spec_frozen_sha256: 0e300277e903f236c18d223fdeefc70b6e95a415a41f79f3e68e8dabff496908
---

# PO-Briefing: epic-freigabe-auslasten-1694

- **Spec:** docs/specs/fast/epic-freigabe-auslasten-1694.md
- **Issue:** #1694
- **Erstellt:** 2026-12-27

## Was gebaut wird

Der Leitstand füllt freie Plätze nur noch mit Teilen von Epics, die der PO freigegeben hat.

## Sichtbare Änderung

- **Heute:** Der Leitstand wird geweckt, sobald Plätze frei sind und irgendein Ticket startbar wäre.
- **Danach:** Er wird nur geweckt, wenn ein Teil eines Epics mit Label „epic:freigegeben“ startbar ist. Sonst steht in der Wartemeldung: „kein Teil eines freigegebenen Epics startbar, nichts zu füllen“. Vom Leitstand neu angehängte Teile bekommen sofort das Label „ruht“, bis der PO Ja sagt.
- **Was wegfällt oder schlechter wird:** Ungebundene Tickets und Teile nicht freigegebener Epics werden nicht mehr automatisch gestartet. Ausnahmen bleiben direkter PO-Auftrag und laufender Ausfall.

## Definition of Done

Ohne freigegebenes Epic weckt die Auslastungsprüfung nicht und die Wartemeldung nennt dies; mit freigegebenem Epic werden dessen Teile genannt.

## Wie geprüft wird

Automatische Tests prüfen Weckentscheid, Auswahl, Auslastungszeile und Anweisungstext mit und ohne freigegebenes Epic; ob der Leitstand die Regeln im Alltag befolgt, nicht.

## Kritische Anmerkungen

- Ruhe-Regel, Epic-Zuordnung und Ausnahmen sind nur als Anweisungstext verankert und per Stichwort geprüft, nicht im Verhalten.
- Das Anlegen des Labels „ruht“ ist ein Einzelschritt ohne Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
