---
spec_file: docs/specs/fast/dirigent-takt-plugin-1082.md
spec_sha256: 60039e91303a959596d5e80478fd2321af693c7a6bdfe518bc8f99be97ffd103
spec_frozen_sha256: 69da13ea994051dc810bdddfe2136e100c1abcad6a72590c8958d709af6cb4ac
---

# PO-Briefing: dirigent-takt-plugin-1082

- **Spec:** docs/specs/fast/dirigent-takt-plugin-1082.md
- **Issue:** #1082
- **Erstellt:** 2026-12-17

## Was gebaut wird

Wer das Plugin installiert, kann den Takt des Dirigenten allein damit unter Linux einrichten, ohne persönliche Angaben.

## Definition of Done

Auf leerem Benutzerkonto erzeugt der Zeitplan-Eintrag aus der Anleitung Erfolgsvermerk und Protokoll; Tests sind grün, die neue Version veröffentlicht.

## Wie geprüft wird

Automatische Tests prüfen Taktverhalten, Lebenszeichen und Einrichtung nach Anleitung in nachgestellter Umgebung, nicht auf einem echten neuen Rechner.

## Kritische Anmerkungen

- Der Server läuft vorerst mit der alten Fassung weiter; bis zur Umstellung gibt es den Taktgeber doppelt.
- Ausfallüberwachung ist freiwillig; die Spec verlangt nicht, dass die Anleitung deren Einrichtung erklärt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
