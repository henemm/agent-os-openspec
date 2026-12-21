---
spec_file: docs/specs/fast/fix-1358-nachladen-sperre.md
spec_sha256: 8d1dc396c818302e8e5aa63cd217eef1b6a1d7bcd658aa941ab097105d9d0ba2
spec_frozen_sha256: 2f0e96ee3a9479479e2c5fb99132ebab65f42f7682172efb3736a10821c2a116
---

# PO-Briefing: fix-1358-nachladen-sperre

- **Spec:** docs/specs/fast/fix-1358-nachladen-sperre.md
- **Issue:** #1358
- **Erstellt:** 2026-12-21

## Was gebaut wird

Neue Plugin-Versionen kommen auf allen Rechnern von selbst an, auch wenn kurz zuvor schon ein Lauf aktiv war.

## Definition of Done

Nach einer Veröffentlichung ohne Eingriff sind iMac, Server und wild-server binnen 15 Minuten aktuell, und ruhende Sitzungen haben nachgeladen.

## Wie geprüft wird

Automatische Tests belegen alle sechs Kriterien; die Ankunft auf den echten Rechnern wird erst nach der Veröffentlichung im Ticket belegt.

## Kritische Anmerkungen

- Ticket #1145 wird in der Spec nicht erwähnt, obwohl es laut Auftrag miterledigt oder als erledigt belegt werden soll.
- Das ursprüngliche Ticket forderte Senden über das neue Herdr; die Spec klammert das aus und behebt eine andere Ursache.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
