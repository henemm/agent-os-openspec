---
spec_file: docs/specs/fast/fix-1046-arbeitsordner.md
spec_sha256: 5cbba1daed9a6e11065a444058fd5d22fada69fe6fa4d637e65ba4d917d5f559
spec_frozen_sha256: c4d6a48682a342efdfa35543a89bf454983d79c12fef36de2cc5453997599b89
---

# PO-Briefing: fix-1046-arbeitsordner

- **Spec:** docs/specs/fast/fix-1046-arbeitsordner.md
- **Issue:** #1046
- **Erstellt:** 2026-12-16

## Was gebaut wird

Der Dirigent erkennt Sitzungen in eingetragenen anderen Arbeitsordnern und meldet deshalb keinen falschen Stillstand.

## Definition of Done

Sitzungen aus eingetragenen Ordnern zählen zur richtigen Aufgabe, vollständig belegte Projekte gelten nicht als stehend, sonst ändert sich nichts.

## Wie geprüft wird

Automatische Tests mit erfundenen Sitzungen und Einstellungen sollen alle sieben Kriterien belegen, nicht aber den echten Betrieb.

## Kritische Anmerkungen

- Sind alle offenen Teile als belegt eingetragen, bleibt auch eine abgestürzte Sitzung ohne Stillstandsmeldung.
- Zusätzlich: Ein Ordner, der zwei Projekten zugeordnet ist, wird keinem zugerechnet.
- Die Seitenleiste nutzt die neue Zuordnung noch nicht; sie folgt separat.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
