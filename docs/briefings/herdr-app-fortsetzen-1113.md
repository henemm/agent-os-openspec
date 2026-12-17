---
spec_file: docs/specs/fast/herdr_app_fortsetzen.md
spec_sha256: 6f35a6e4c5bf8dad09af32b296a85cb63fcbcc07762800e399dd76ee236e9d2a
spec_frozen_sha256: 50b05993b025b6e552d2dd265239ca5624f6bc68254b69b720fb124a99524614
---

# PO-Briefing: herdr-app-fortsetzen-1113

- **Spec:** docs/specs/fast/herdr_app_fortsetzen.md
- **Issue:** #1113
- **Erstellt:** 2026-12-17

## Was gebaut wird

Ein abgestürztes Claude-Gespräch kommt in der neuen Herdr-App nach Absturz oder Neustart mit demselben Inhalt zurück.

## Definition of Done

Eine Wegwerf-Sitzung kommt nach hartem Beenden von Claude mit demselben Gespräch zurück, die Testsuite ist grün, der Durchlauf-Beleg steht im Issue.

## Wie geprüft wird

Automatische Tests und echte Wegwerf-Sitzungen weisen Rückkehr, Ordnerwechsel, Schalter und Stille außerhalb der App nach; keine Handarbeit für den PO.

## Kritische Anmerkungen

- Bekannte Grenze: Stirbt nur Claude und die Shell darunter lebt, startet die App nichts neu; Lösung liegt bei der App.
- Zusatz: Meldung auch nach Wechsel der Arbeitskopie und über einen Hilfsprozess; im Ticket nicht genannt, technisch begründet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
