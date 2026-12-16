---
spec_file: docs/specs/fast/dirigent-plaetze-969.md
spec_sha256: 0f024c270ba434a36544386fc8a3a62639f5fa600a7cc345df3b69fae401f889
spec_frozen_sha256: e9ee53f25f178f7021f35688834d39422ca53e6e8fd6017fe9124b68f4387260
---

# PO-Briefing: dirigent-plaetze-969

- **Spec:** docs/specs/fast/dirigent-plaetze-969.md
- **Issue:** #969
- **Erstellt:** 2026-12-16

## Was gebaut wird

Der Dirigent startet Aufgaben nur auf wirklich freien Plätzen und berücksichtigt dabei auch fremde Projekte.

## Definition of Done

Im Betrieb ist belegt: Neben zwei fremden arbeitenden Sitzungen startet nichts, neben wartenden wird der freie Platz genutzt.

## Wie geprüft wird

Nachgestellte Tests decken alle sieben Kriterien ab; das echte Verhalten zeigt erst das Protokoll nach Auslieferung.

## Kritische Anmerkungen

- „Gerade startet“ gilt nur für Starts des Dirigenten; andere neue Sitzungen zählen erst, sobald sie arbeiten.
- Seitenleiste bleibt unverändert; dass sie nach derselben Regel zählt, wird behauptet, aber nicht geprüft.
- Wieder loslegende oder auf Hintergrundarbeit wartende Sitzungen können einen Rechner über seine Plätze bringen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
