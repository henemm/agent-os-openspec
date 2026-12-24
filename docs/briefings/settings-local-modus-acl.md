---
spec_file: docs/specs/fast/settings-local-modus-acl.md
spec_sha256: 24ddc3d3b8eadbbd54ac67c4a57d1ea2ff67da6979ae7bcb038d67d85bb8ec3a
spec_frozen_sha256: 6ad1d57cda8dfd98c445079b49de81964428f3b8cc176201ce607885d639c694
---

# PO-Briefing: settings-local-modus-acl

- **Spec:** docs/specs/fast/settings-local-modus-acl.md
- **Issue:** #1575
- **Erstellt:** 2026-12-24

## Was gebaut wird

Beim Workflow-Wechsel behält die lokale Einstellungsdatei ihre Zugriffsrechte, sodass Dienst-Benutzer sie weiter lesen können.

## Sichtbare Änderung

- **Heute:** Jeder Workflow-Wechsel setzt die Einstellungsdatei auf 0600; Gruppen- und ACL-Zugriff gehen verloren, der Dienst-Benutzer bekommt "Zugriff verweigert".
- **Danach:** Eine Datei mit 0660 oder einem ACL-Eintrag für einen Dienst-Benutzer behält beides nach dem Wechsel.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Nach einem Workflow-Wechsel hat die Einstellungsdatei denselben Modus und dieselbe ACL wie vorher, Zustandsdateien des Plugins bleiben 0600.

## Wie geprüft wird

Automatische Tests prüfen Modus, Standardverhalten, Neuanlage, ACL (wo verfügbar) und die drei Schreibstellen; macOS-ACLs werden nicht geprüft.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
