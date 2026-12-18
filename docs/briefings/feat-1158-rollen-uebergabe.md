---
spec_file: docs/specs/feat-1158-rollen-uebergabe.md
spec_sha256: ff3cba2b0c0bd0d88953712a8823f3b2b1a8dd2c86d6f3f29a26d00f8db6bf53
spec_frozen_sha256: b0a905f3026109fe51e236a4a40da644cfc3334ba2506e79187a4572a3d06f8f
---

# PO-Briefing: feat-1158-rollen-uebergabe

- **Spec:** docs/specs/feat-1158-rollen-uebergabe.md
- **Issue:** #1158
- **Erstellt:** 2026-12-17

## Was gebaut wird

Du kannst eine Aufgabe mit je einem Befehl in getrennten Sitzungen klären, bauen und prüfen lassen.

## Definition of Done

Jede Rolle startet per Befehl und findet alles in der Übergabe; kurzer Weg beschrieben, bisheriger Ablauf unverändert.

## Wie geprüft wird

Automatische Tests belegen Steuerung und Textinhalte, aber nicht, dass Sitzungen die Rollentexte wirklich befolgen.

## Kritische Anmerkungen

- Die nächste Rolle startet nicht automatisch; ohne auftraggebende Sitzung tippst du den Befehl selbst.
- Im neuen Ablauf gibt es zur Modellwahl nur Hinweise; die höchste Modellstufe greift dort nicht.
- Herdr-Vorlagen wurden geprüft und verworfen, vor allem weil Plugin-Updates sie nicht mitliefern.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
