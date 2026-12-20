---
spec_file: docs/specs/fast/backlog-reihenfolge-1266.md
spec_sha256: 8db22ed0c81044622ed9eae61cfd3da838a23a5a07e1202d3fc7b7c4fd5a8c97
spec_frozen_sha256: 44b1d3a1ab450969116671121a37377622acae62007819996b96309c70e33314
---

# PO-Briefing: backlog-reihenfolge-1266

- **Spec:** docs/specs/fast/backlog-reihenfolge-1266.md
- **Issue:** #1266
- **Erstellt:** 2026-12-20

## Was gebaut wird

Im Cockpit-Backlog lassen sich Issues und Epics umordnen und zuordnen, mit Rückgängig; der Vorschlag fürs nächste Ticket folgt der Reihenfolge.

## Sichtbare Änderung

- **Heute:** Das Backlog zeigt Projekte, Epics und Issues nur an, sortiert nach Priorität.
- **Danach:** Zeilen lassen sich ziehen oder per ⌥↑/⌥↓ verschieben, per Taste E einem Epic zuordnen; „Rückgängig ⌘Z“ nimmt die letzte Änderung zurück. Beispiel: „#131 steht jetzt in „Bezahlen“, Platz 2.“
- **Was wegfällt oder schlechter wird:** Nichts verschwindet. Mit gesetztem Filter ist Umordnen gesperrt.

## Definition of Done

Alle Abläufe sind an Wegwerf-Issues auf GitHub nachgesehen, veröffentlicht, auf dem MacBook Pro eingeschaltet und im echten Fenster geprüft.

## Wie geprüft wird

Automatische Tests mit nachgestellten GitHub-Antworten belegen die Logik; das echte Fenster und GitHub werden per Durchlauf-Protokoll von Hand belegt.

## Kritische Anmerkungen

- Speicherort weicht ab: Issue verlangte genau eine Quelle; Spec nutzt GitHub plus Datei im Daten-Repo, nicht das Board.
- Das Auswahlskript in loose-ends folgt der Reihenfolge vorerst nicht; Folge-Issue dort nötig.
- Der Dirigent folgt nur der Reihenfolge innerhalb eines Epics, nicht der der Epics.

## Freigabe-Frage

Akzeptierst du Datei plus GitHub als Speicherort statt einer Quelle, und dass loose-ends vorerst nicht der Reihenfolge folgt?

## Ampel

Ampel: rot
