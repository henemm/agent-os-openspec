---
spec_file: docs/specs/fast/rollen-sitzungen-entfernen.md
spec_sha256: 922fc2be2eff48a7e74df8e7a990c305eee0a2bbe9a610f2773c03dd41a0ae15
spec_frozen_sha256: 976e0956b11a4c2e45a5353ebb5a3242fae3b328be7bd487195472a99ca483f6
---

# PO-Briefing: rollen-sitzungen-entfernen

- **Spec:** docs/specs/fast/rollen-sitzungen-entfernen.md
- **Issue:** #1615
- **Erstellt:** 2026-12-25

## Was gebaut wird

Die ungenutzten Rollen-Befehle /klaeren, /bauen und /pruefen verschwinden samt Ablauf, Tests und Anleitung.

## Sichtbare Änderung

- **Heute:** Es gibt drei zusätzliche Befehle für Rollen-Sitzungen, in der Anleitung und der README-Befehlstabelle beschrieben.
- **Danach:** Nur noch /00-intake bis /60-validate. Ein alter Workflow mit Rollen-Ablauf läuft mit dem normalen nächsten Befehl weiter, etwa /40-tdd-red statt /bauen.
- **Was wegfällt oder schlechter wird:** Die Befehle /klaeren, /bauen, /pruefen, deren Anleitung (Absatz und drei Tabellenzeilen) und der Abschnitt „Testen“ in der Übergabedatei. Markierte Kopien werden gelöscht, eigene Befehle gleichen Namens bleiben.

## Definition of Done

Die drei Befehle und ihre Anleitung sind weg, alte Rollen-Stände laufen normal weiter, und die Tests sind grün.

## Wie geprüft wird

Neue Tests prüfen Dateien, Code, Alias-Löschung, alten Rollen-Stand und Anleitung; nicht geprüft wird der übrige Ablauf ausserhalb angepasster Tests.

## Kritische Anmerkungen

- Entfernung des Kontext-Leeren-Pfads und der Übergabe-Abschnitts „Testen“ ist nur über angepasste Altests abgesichert, nicht über eigene Kriterien.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
