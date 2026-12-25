---
spec_file: docs/specs/fix-1598-pruefbasis-fremdrepo.md
spec_sha256: c4073c224b199da80066752e99ba6fd3bb7e3e54e53e17bb87b463ce4094a277
spec_frozen_sha256: 94ffd680dba3f714286a3ab3e5642ef2afb0ea2f77be1fa8561b74cc769abef3
---

# PO-Briefing: adversary-fremdrepo-pruefbasis-1598

- **Spec:** docs/specs/fix-1598-pruefbasis-fremdrepo.md
- **Issue:** #1598
- **Erstellt:** 2026-12-25

## Was gebaut wird

Die Nachprüfung nach einem Rebase funktioniert auch, wenn geprüfte Dateien in einem anderen Git-Repo liegen.

## Definition of Done

Ein neuer Test, der die Fremdrepo-Sackgasse nachstellt, ist vorher rot und nachher grün, die bisherigen Adversary-Tests bleiben grün.

## Wie geprüft wird

Tests in echten temporären Git-Repos (Bau-Repo plus Fremdrepo) weisen Stempel, Rebase, Nachprüfung und Sperre bei Nacharbeit nach; Produktivbetrieb nicht.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
