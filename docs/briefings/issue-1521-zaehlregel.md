---
spec_file: docs/specs/fast/issue-1521-zaehlregel.md
spec_sha256: e070f0d761656792a26f3b4d792126ae1920d3ee3ffa864a3511eb81911c4b9a
spec_frozen_sha256: bcccbf6306da985a6b3c5d73c873449d58b69900191f5bc6b8867dfcb4d7816a
---

# PO-Briefing: issue-1521-zaehlregel

- **Spec:** docs/specs/fast/issue-1521-zaehlregel.md
- **Issue:** #1521
- **Erstellt:** 2026-12-24

## Was gebaut wird

Das Cockpit zählt je Rechner genau die arbeitenden Sitzungen, die auch das Startskript zählt.

## Sichtbare Änderung

- **Heute:** Das Cockpit zählt nur Sitzungen im eigenen Fenster; auch ruhende füllen Plätze, „voll“ erscheint zu früh.
- **Danach:** Es zählt alle Sitzungen des Rechners. Bei 6 Plätzen, 6 Sitzungen, 4 arbeitend zeigt die Marke „4/6 frei“, „4 arbeiten“, „2 ruhen“. Sitzungen, die nur auf eine Hintergrund-Shell warten, gelten als ruhend.
- **Was wegfällt oder schlechter wird:** Ruhende Sitzungen belegen keine Plätze mehr, sie erscheinen nur als Hinweis „N ruhen zusätzlich“. Das Fensterzählen bleibt nur als Rückfall.

## Definition of Done

Cockpit und Startskript zeigen auf iMac, MacBook Pro und Server dieselben Zahlen, im Echtlauf mit der Einzelabfrage je Sitzung abgeglichen.

## Wie geprüft wird

Automatische Tests prüfen Zählregel und Cockpit-Zeilen; die Gleichheit mit dem Startskript selbst wird nur im manuellen Echtlauf geprüft.

## Kritische Anmerkungen

- Das Ticket verlangt einen Test der Gleichheit mit dem Skript; automatisch getestet wird nur die Cockpit-Seite.
- AC-2 nennt „bzw. die richtigen Zahlen“ neben dem konkreten Beispiel; leicht unscharf.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
