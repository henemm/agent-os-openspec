---
spec_file: docs/specs/modules/herdr-app-lagebild.md
spec_sha256: 9ffc4ec2c236fb70c8180a65001542fa7262002c9c8bedaffa20bee599c73044
spec_frozen_sha256: caabbe7e0939b7577523a17ab55c9c7aaf0a77e52004147b6c80e79922a9e716
---

# PO-Briefing: feat-1118-herdr-app-lagebild

- **Spec:** docs/specs/modules/herdr-app-lagebild.md
- **Issue:** #1118
- **Erstellt:** 2026-12-17

## Was gebaut wird

Die Herdr-App zeigt unter den Karten das Lagebild des Epics der fokussierten Sitzung, gelesen aus der Dienst-Datei.

## Definition of Done

In der echten App nennen Feld und Dienst-Datei dieselbe Stand-Uhrzeit, dieselben Aufgaben und Zustände, samt VERALTET und Dienst steht.

## Wie geprüft wird

Automatische Tests prüfen Zuordnung, Texte, Schwellen und Gleichstand mit der Datei; das Verhalten auf einem fernen Rechner belegt nur eine manuelle Prüfung.

## Kritische Anmerkungen

- Abweichung von der Vorschau: Der Kopf zeigt „Epic #200 kassenbuch“ statt „Belege teilen“, weil der Epic-Name nicht in der Datei steht.
- Ob ein relativer Pfad auf dem fernen Rechner funktioniert, ist ungeklärt und wird erst am laufenden Mod geprüft.

## Freigabe-Frage

Ist „Epic #200 kassenbuch“ statt des Epic-Namens „Belege teilen“ im Kopf für dich akzeptabel?

## Ampel

Ampel: rot
