---
spec_file: docs/specs/fast/leitstand-auslasten-1560.md
spec_sha256: e1a7c0b338478f7e112da38003e6b030eeb681867c4550ce9eda943e731473c5
spec_frozen_sha256: d9865318d9429f982eab3e0bfa2ce77e7f66fc10494b5242c33cce994990e768
---

# PO-Briefing: fix-1560-leitstand-auslasten

- **Spec:** docs/specs/fast/leitstand-auslasten-1560.md
- **Issue:** #1560
- **Erstellt:** 2026-12-24

## Was gebaut wird

Der Leitstand startet freie Plätze regelmäßig und selbständig mit Folgesitzungen, ohne dass der PO nachfragen muss.

## Definition of Done

Ein Leitstand weckt sich bei freien Plätzen alle 30 Minuten selbst, meldet die Auslastung und ist ausgeliefert, veröffentlicht, Issue geschlossen.

## Wie geprüft wird

Tests belegen Zählung, Auslastungszeile und Wecken des Hooks; ob der Leitstand dann wirklich Sitzungen startet, zeigt nur der Praxisbetrieb.

## Kritische Anmerkungen

- Anleitung für den Leitstand ist nur auf Überschrift und Startbefehl getestet; Auflage und Begründung je Ticket bleiben ungeprüft.
- Stop-Hook-Variante aus dem Ticket entfällt bewusst; stattdessen Weck-Prüfung im Warte-Hook mit festem Soll 3.
- Dokumentation (Soll und Takt) hat keinen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
