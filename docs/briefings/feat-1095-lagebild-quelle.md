---
spec_file: docs/specs/fast/feat-1095-lagebild-quelle.md
spec_sha256: fdb00e478f7dc625498ba22504b92de113659946333581408a469439626548a0
spec_frozen_sha256: 5bac48a0c16862621c6d69a2cbd70765302c18b52205ab157aa2128bf5b0a0c5
---

# PO-Briefing: feat-1095-lagebild-quelle

- **Spec:** docs/specs/fast/feat-1095-lagebild-quelle.md
- **Issue:** #1095
- **Erstellt:** 2026-12-17

## Was gebaut wird

Der Dienst schreibt ein einziges Lagebild, nach dem er selbst entscheidet und das die Seitenleiste nur noch anzeigt.

## Definition of Done

Seitenleiste und Dienst zeigen im Betrieb denselben Stand, Fall #885 widerspricht sich nicht mehr, und fehlende oder veraltete Lagebilder werden offen angezeigt.

## Wie geprüft wird

Automatische Tests mit Attrappen weisen alle zwölf Kriterien nach; der Vergleich mit dem echten laufenden Dienst bleibt eine manuelle Abnahme.

## Kritische Anmerkungen

- Die Schwellen „veraltet" ab 6 und „Dienst steht" ab 15 Minuten stammen aus der Spec, nicht aus dem Ticket.
- Umfang liegt mit 200 bis 250 Zeilen über der Ticket-Schätzung; die Änderung betrifft zwei Repositories mit festgelegter Auslieferungsreihenfolge.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
