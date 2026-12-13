---
spec_file: docs/specs/fast/dirigent-ortsregel-888.md
spec_sha256: 6a2813ffaa57da763b9c308051379910bba96ac4f57e2894e6174ba5dff5d53d
spec_frozen_sha256: 7566bf1a324f4ac2bd03330cc3d7ffa431ed0db67bc5d04b3dec2c186d2154a1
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

- Mehrere Tabelleneinträge mit gleichem Ordnernamen (Meditationstimer): Server-only-Einträge entfallen, übrige ergeben die Schnittmenge, also nur iMac. Die Spec nennt diese Regel samt Test.
- Unbekanntes Repo oder fehlende Tabelle: Plätze bleiben unverändert, es wird also nichts eingeschränkt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
