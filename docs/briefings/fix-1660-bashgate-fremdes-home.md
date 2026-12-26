---
spec_file: docs/specs/fast/fix-1660-bashgate-fremdes-home.md
spec_sha256: e69db3b4a48e80092945145f640fd6728913f0702390200c3c456da679e651a3
spec_frozen_sha256: bd5b05453cdccef4c72a347782629fdf87d3e58f84610032f036fe15b5481bef
---

# PO-Briefing: fix-1660-bashgate-fremdes-home

- **Spec:** docs/specs/fast/fix-1660-bashgate-fremdes-home.md
- **Issue:** #1660
- **Erstellt:** 2026-12-26

## Was gebaut wird

Der Schutz vor direktem Schreiben von Workflow-Zustand blockiert Heimverzeichnisse fremder Benutzer und Befehle auf anderen Rechnern nicht mehr fälschlich.

## Definition of Done

Neue Tests sind ohne die Änderung rot, danach grün, und die bestehende Testsuite bleibt grün.

## Wie geprüft wird

Fünf Testfälle belegen Erlaubtes und weiterhin Gesperrtes; ungewöhnliche ssh-Schreibweisen (etwa mit Optionen vor dem Rechnernamen) sind nicht ausdrücklich getestet.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
