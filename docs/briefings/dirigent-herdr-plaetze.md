---
spec_file: docs/specs/feat-1153-dirigent-plaetze.md
spec_sha256: 34802a721702ea5a5e6036ced8d4890f1b224f91aeb038fd154ab175d416b36a
spec_frozen_sha256: 934e594c8dea61d110d6e91da14925b3648c3ef20ca5f00130a8ef1163e06ef9
---

# PO-Briefing: dirigent-herdr-plaetze

- **Spec:** docs/specs/feat-1153-dirigent-plaetze.md
- **Issue:** #1153
- **Erstellt:** 2026-12-18

## Was gebaut wird

Der neue Dirigent startet mehrere Sitzungen parallel auch auf anderen Rechnern, überbelegt nichts und setzt nach dem Nutzungslimit selbst fort.

## Definition of Done

Mit Ersatz-Verbindung laufen mehrere Starts, Rechnerwahl, Verbindungsabriss und Limit-Pause samt Fortsetzung nachweislich, alle Tests grün, Version veröffentlicht.

## Wie geprüft wird

20 automatische Tests mit simuliertem Rechnerverbund belegen jede Anforderung; echte Rechner, echte Verbindungsabrisse und das echte Limit werden nicht erprobt.

## Kritische Anmerkungen

- Größe ~270 statt 250 Zeilen; Vorschlag der Spec: Nutzungslimit als eigenes Teilstück abtrennen.
- Fortsetzung nach dem Limit tippt bewusst einen Satz in eigene Sitzungen, Ausnahme vom bisherigen „tippt nie“.
- Dirigenten auf verschiedenen Steuerrechnern können weiterhin überbelegen; der alte Dirigent zählt neue Sitzungen nicht.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
