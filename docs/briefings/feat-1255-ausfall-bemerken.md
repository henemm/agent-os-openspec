---
spec_file: docs/specs/framework/ausfall-bemerken-1255.md
spec_sha256: 17aded156f00e86f1316b63208a0c5ff8fcd96cee9d6396951c549648fb58045
spec_frozen_sha256: 49397aba35199a83d446449a5a2d3f7d129840149f8924c2d02fa88cb69ef65d
---

# PO-Briefing: feat-1255-ausfall-bemerken

- **Spec:** docs/specs/framework/ausfall-bemerken-1255.md
- **Issue:** #1255
- **Erstellt:** 2026-12-19

## Was gebaut wird

Abgestürzte Leitstand- und Dirigent-Sitzungen hinterlassen erkennbare Markierungen, bewusst beendete räumen sie ab, damit der Server-Wächter sie unterscheiden kann.

## Definition of Done

Ein per /exit beendeter Leitstand trägt keine Rolle mehr, ein abgestürzter oder per /clear beendeter behält sie; ein per SIGTERM beendeter Dirigent lässt seine Markierung stehen.

## Wie geprüft wird

Automatische Tests mit Attrappen belegen jede Anforderung; das eigentliche Erkennen, Neustarten und die Meldung an den PO werden nicht geprüft.

## Kritische Anmerkungen

- Neustart und PO-Meldung fehlen hier bewusst; sie liegen komplett im Server-Ticket henemm-infra#798, das Issue ist erst damit erfüllt.
- Schließt man den Leitstand ohne /exit (etwa Fenster zu), gilt das als Absturz und er wird einmal neu gestartet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
