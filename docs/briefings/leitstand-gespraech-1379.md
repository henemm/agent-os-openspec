---
spec_file: docs/specs/fast/leitstand-gespraech-1379.md
spec_sha256: 33349d62354a7f74943eb8b7f135788efac7a764da283a8d4e0d68f4c84c1147
spec_frozen_sha256: 56ac9815f555c87bb976db94c50c7066af42142e2cbcdf4888e940d9f446d3f3
---

# PO-Briefing: leitstand-gespraech-1379

- **Spec:** docs/specs/fast/leitstand-gespraech-1379.md
- **Issue:** #1379
- **Erstellt:** 2026-12-21

## Was gebaut wird

Der Leitstand bewahrt jedes offene Thema samt Verlauf und Bildern auf, bis entschieden ist.

## Sichtbare Änderung

- **Heute:** Die Antwort des Leitstands verschwindet bei jeder neuen Eingabe. Eine anderswo erledigte Frage bleibt offen.
- **Danach:** Das Thema bleibt bestehen. Beispiel: Zu "Beetplan teilen" fragst du nach, der Vorschlag ändert sich, deine Entscheidung steht als ein Satz am Ticket. Gibst du in der Arbeitssitzung frei, schließt sich das verbundene Thema selbst. Antworten ohne Themen-Kennzeichen muss der Leitstand selbst zuordnen.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Zwei Probeläufe sind in #1379 belegt: Frage bis Entscheidungssatz am Ticket, außerdem Selbstschließen nach Freigabe.

## Wie geprüft wird

Automatische Tests prüfen Ablage, Verlauf, Entscheidung und Selbstschließen; die Anleitung nur als Text, die Cockpit-Anzeige gar nicht.

## Kritische Anmerkungen

- Im Cockpit noch unsichtbar: Anzeige, Textfeld, Eingabetaste, Bedienungsanleitung und Bilder auf anderen Rechnern folgen in #1394.
- Selbst schließt ein Thema nur nach Freigabe; anderswo getroffene sonstige Entscheidungen muss der Leitstand selbst abschließen.
- Umfang rund 315 statt 250 Zeilen; Aufräumen alter Themen ist nach #1396 verschoben.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
