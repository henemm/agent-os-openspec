---
spec_file: docs/specs/fast/fix-1046-arbeitsordner.md
spec_sha256: 9df8aa0efeef1f0e0d197801550b1fedb99738d4a3f8c1ab6498d1f45f436ac7
spec_frozen_sha256: 3283c180f0636041385c56234f28c9f134514384743f9a1be15fbec4b066f418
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

Automatische Tests mit erfundenen Sitzungen belegen alle sechs Kriterien; das Verhalten im echten Betrieb weisen sie nicht nach.

## Kritische Anmerkungen

- Seitenleiste zeigt fremde Sitzungen vorerst weiter nicht richtig; dafür entsteht ein eigenes Folge-Issue.
- Sind alle offenen Teile als belegt eingetragen, bleibt auch eine tatsächlich abgestürzte Sitzung ohne Stillstandsmeldung.
- Zusätzlich: Ein Ordner, der zwei Projekten zugeordnet ist, wird keinem zugerechnet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
