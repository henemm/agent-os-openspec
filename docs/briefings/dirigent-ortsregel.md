---
spec_file: docs/specs/fast/dirigent-ortsregel-888.md
spec_sha256: 782209900cffb46068dc1ec562e94507b067610e03f12da71dc302b82ed81d52
spec_frozen_sha256: 1b482f2bb29b544ee59e677b47b9c71e618c1babd886de32cd3547c11cd3a403
---

# PO-Briefing: dirigent-ortsregel

- **Spec:** docs/specs/fast/dirigent-ortsregel-888.md
- **Issue:** #888
- **Erstellt:** 2026-12-13

## Was gebaut wird

Der Dirigent startet Projekte nur auf Rechnern, die laut Projekttabelle erlaubt sind, mit Ausnahme per Label "ort:imac".

## Definition of Done

Für henemm-infra plant der Dirigent keinen Start auf dem iMac, ein Issue mit Label "ort:imac" darf dort laufen, Suite und CI sind grün.

## Wie geprüft wird

Automatische Tests prüfen Ortsregel, Label-Ausnahme, Rundenverhalten und Befehlstext; ein echter Lauf auf den Rechnern wird nicht getestet.

## Kritische Anmerkungen

- Die Definition of Done nennt AC-1 bis AC-5, AC-6 (Label-Ausnahme) fehlt dort, ist aber im Test Plan abgedeckt.
- Unbekanntes Repo oder fehlende Tabelle: Plätze bleiben unverändert, es wird also nichts eingeschränkt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
