---
spec_file: docs/specs/fast/entfernen-plan-anzeige-1383.md
spec_sha256: 767d793c4889b3e95c359d72df84dd08b54636f25ad30f496ae3b199046d982e
spec_frozen_sha256: 0754e8c93fdaa427114d74f98e61ba6bbb85b47e6a8370beafd2a02a0fff6656
---

# PO-Briefing: entfernen-plan-anzeige-1383

- **Spec:** docs/specs/fast/entfernen-plan-anzeige-1383.md
- **Issue:** #1383
- **Erstellt:** 2026-12-22

## Was gebaut wird

Die tote Plan-Anzeige des abgeschalteten alten herdr wird restlos entfernt; die neue Herdr-App bleibt unberührt.

## Sichtbare Änderung

- **Heute:** Beim Workflow-Start versucht das System, rechts neben Claude ein Fenster „Workflow“ mit dem Plan zu öffnen. Im neuen Herdr passiert dabei nichts.
- **Danach:** Kein Öffnungsversuch mehr. Der Befehl „plan“ gibt den Plan weiterhin einmalig aus, zum Beispiel im Terminal.
- **Was wegfällt oder schlechter wird:** Der automatische Plan-Pane, die Optionen „plan --open“ und „plan --watch“ (Dauer-Anzeige), das Aufräumen beim Sitzungsende, die zwei Einstellungen „enabled“ und „ratio“ sowie das zugehörige E2E-Skript. Ersatz gibt es nicht.

## Definition of Done

Beim Workflow-Start öffnet sich kein Plan-Fenster mehr, „plan“ liefert weiter die einmalige Ausgabe, und Handoff und Sitzungsstart funktionieren unverändert.

## Wie geprüft wird

Angepasste Tests und Handoff-Tests laufen grün, eine Suche belegt fehlende Restverwendung; Hook-Dateien und Konfiguration werden nur per Suche geprüft.

## Kritische Anmerkungen

- Entfernen von „plan --open“ und „plan --watch“ steht so nicht im Ticket-Titel, ist aber Teil des Plan-Pane-Umfangs.
- Nur ein Inline-Test genannt; Hook-Registrierung (AC-4) und Konfiguration (AC-5) haben keinen eigenen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
