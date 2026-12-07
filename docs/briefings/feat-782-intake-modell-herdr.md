---
spec_file: docs/specs/fast/feat-782-intake-modell-herdr.md
spec_sha256: 5f57e01f017943e7e27f3807929f3b43002cca170d30fdd9555f9f7c15646a02
spec_frozen_sha256: 4ee495887f4a1a6a558552dc0f9a2f2765c81495809c8f1bb7235143ae1b9c06
---

# PO-Briefing: feat-782-intake-modell-herdr

- **Spec:** docs/specs/fast/feat-782-intake-modell-herdr.md
- **Issue:** #782
- **Erstellt:** 2026-12-07

## Was gebaut wird

Beim Aufgabenstart wechselt die Sitzung sofort in eine neue mit dem passenden Modell, standardmässig Sonnet, nie Fable.

## Definition of Done

Eine Opus-Sitzung startet beim Aufgabenstart eine Sonnet-Sitzung im eigenen Arbeitsbereich und endet; eine Sonnet-Sitzung arbeitet einfach weiter.

## Wie geprüft wird

Automatische Tests mit simuliertem herdr prüfen Wechsel, Kein-Wechsel, Fable-Sperre und Cloud-Hinweis; der echte Wechsel im herdr wird nur manuell beobachtet.

## Kritische Anmerkungen

- Automatischer Wechsel nur im Auto-Modus; im manuellen Modus kommt trotz herdr nur ein Hinweis.
- Ist das laufende Modell nicht erkennbar, wird nicht gewechselt, die Sitzung arbeitet mit dem Startmodell weiter.
- Die Fable-Sperre gilt zusätzlich für alle Übergaben, nicht nur beim Aufgabenstart.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
