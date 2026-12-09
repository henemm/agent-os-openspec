---
spec_file: docs/specs/fix-859-state-lock-rest.md
spec_sha256: ac1ffa9c425f3687b3754e03318d5ad13b68ec78828297d5e06f2d692f6f6b4d
spec_frozen_sha256: 7c028113d138423bb9656ac67ad868f0e2876999e413ce99bc8f0d8604379f01
---

# PO-Briefing: fix-859-state-lock-rest

- **Spec:** docs/specs/fix-859-state-lock-rest.md
- **Issue:** #859
- **Erstellt:** 2026-12-09

## Was gebaut wird

Fünf weitere Stellen, die den Workflow-Stand speichern, warten künftig aufeinander, damit parallele Einträge nicht verloren gehen.

## Definition of Done

Für jede der fünf Stellen zeigt ein eigener Test, dass gleichzeitig geschriebene fremde Einträge erhalten bleiben; alle Tests und CI sind grün.

## Wie geprüft wird

Tests halten die Sperre künstlich fest und belegen Warten und Erhalt fremder Einträge; das Weiterlaufen nach zwei Sekunden Wartezeit wird nicht neu geprüft.

## Kritische Anmerkungen

- Bei hängendem Sperrinhaber läuft nach zwei Sekunden alles ohne Sperre weiter; seltene Verluste bleiben möglich, dokumentiert.
- Bei abgeschlossener Auslieferung gewinnt die Ticket-Freigabe gegenüber einem zwischenzeitlich geschriebenen Ticket-Eintrag; bewusst so festgelegt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
