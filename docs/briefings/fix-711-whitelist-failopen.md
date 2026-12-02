---
spec_file: docs/specs/fix-711-whitelist-failopen.md
spec_sha256: 8e9377da2df0a5a9e3f264ec839f77cc65a7ec5ff49b191a748503d4deb3327a
spec_frozen_sha256: b16de8fb8ed905ba1b77d43170597edc7359d568df4bf612f20b0da16e5716d7
---

# PO-Briefing: fix-711-whitelist-failopen

- **Spec:** docs/specs/fix-711-whitelist-failopen.md
- **Issue:** #711
- **Erstellt:** 2026-12-02

## Was gebaut wird

Der Befehlswächter lässt Befehle, die er nicht lesen kann, nicht mehr ungeprüft durch, blockiert sie aber nicht pauschal.

## Definition of Done

Getarnte Schreibzugriffe auf Workflow-Zustand und Zugangsdaten werden blockiert, Alltagsbefehle laufen unverändert weiter, und die Version 4.29.1 ist veröffentlicht.

## Wie geprüft wird

Automatische Tests belegen Blockade der Angriffsfälle, unveränderte Alltagsbefehle und eine Gegenprobe mit altem Verhalten; unbekannte künftige Schreibweisen weist nichts nach.

## Kritische Anmerkungen

- Unlesbare Befehle mit Workflow-Aufruf und geschütztem Pfad werden künftig blockiert; das ist gewollt und als Einschränkung dokumentiert.
- Alltagstest-Kriterium formuliert „Exit 0 bzw. unverändert zu 4.29.0“ leicht weich, ist aber durch konkrete Befehle prüfbar.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
