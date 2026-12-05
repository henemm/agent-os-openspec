---
spec_file: docs/specs/feat-738-token-je-issue.md
spec_sha256: fd837ec483261048af5133997a63b300303f6384ba7a4b1a95273954d1ec6610
spec_frozen_sha256: 536304b7f70a15931303cbc499a1a577fcccfbd8de53786a668e83304bb2000d
---

# PO-Briefing: feat-738-token-je-issue

- **Spec:** docs/specs/feat-738-token-je-issue.md
- **Issue:** #738
- **Erstellt:** 2026-12-05

## Was gebaut wird

Der Token-Bericht zeigt den Verbrauch je Issue, mit Restzeile und einem Basiswert (Median, Maximum) für eine Issue-Liste.

## Definition of Done

Bei einem Lauf über die echten Protokolle bleibt der nicht zuordenbare Anteil unter 20 Prozent, und der Basiswert der letzten 20 Issues steht am Epic.

## Wie geprüft wird

Automatische Tests mit erfundenen Protokollen belegen Zuordnung, Sortierung, Restzeile und Basiswert; die 20-Prozent-Marke an echten Daten ist nur manuell prüfbar.

## Kritische Anmerkungen

- Die 20-Prozent-Marke ist ein Ziel ohne automatischen Test; verfehlt sie der Lauf, wird nachgebessert.
- Sitzungen mit mehreren Issues ohne zweite Marke zählen alles zum ersten Issue; der Basiswert ist nach oben ungenau.
- Zusätzlich zum Ticket: Versionssprung auf 4.34.0 mit Changelog-Eintrag; ohne Folgen für den Nutzen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
