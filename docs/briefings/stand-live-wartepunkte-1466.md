---
spec_file: docs/specs/fast/stand-live-wartepunkte-1466.md
spec_sha256: 1c725e358926b898719f45ae513ca56e34eacfe655683ea7c1d4b998e5045b27
spec_frozen_sha256: 221fd487df2ed0a8e560a70f9f4cb45bcac71999e641f2ced9e635e991553ea2
---

# PO-Briefing: stand-live-wartepunkte-1466

- **Spec:** docs/specs/fast/stand-live-wartepunkte-1466.md
- **Issue:** #1466
- **Erstellt:** 2026-12-22

## Was gebaut wird

Nach dem Leeren nennt der Leitstand nur Wartepunkte, die andere Terminals in diesem Moment tatsächlich als wartend zeigen.

## Sichtbare Änderung

- **Heute:** Nach dem Leeren wiederholt der Leitstand „wartet auf dein approved“ aus der Stand-Datei, auch wenn du längst geantwortet hast.
- **Danach:** Der Auftrag enthält einen Abschnitt „Wartepunkte laut hc (jetzt)“ mit Terminal-Adresse und Frage, zum Beispiel „t88: Freigabe Spec“. Alte Stand-Punkte gelten als veraltet.
- **Was wegfällt oder schlechter wird:** Offene PO-Punkte werden nicht mehr im Stand gespeichert. Ist der Live-Zustand nicht lesbar, steht dort „nicht ermittelbar“.

## Definition of Done

Nach dem Leeren erscheinen im Auftrag nur live wartende Terminals, und ein bereits erledigter Punkt aus der Stand-Datei taucht nicht mehr auf.

## Wie geprüft wird

Automatische Tests mit einem nachgebildeten Terminal-Status belegen alle drei Kriterien; ein echter Lauf nach dem Leeren wird nicht getestet.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
