---
spec_file: docs/specs/fast/ticket-spalte-randfaelle-1127.md
spec_sha256: f55831552bfc31683c7875805bc6347b0b0d8871a73718c3b89dff7d48eb0f01
spec_frozen_sha256: 8a29f93f61f7e37c2b4cd36434827404fb35c74bd3abba3aa8dd30566bfd0998
---

# PO-Briefing: fix-1127-ticket-spalte-randfaelle

- **Spec:** docs/specs/fast/ticket-spalte-randfaelle-1127.md
- **Issue:** #1127
- **Erstellt:** 2026-12-18

## Was gebaut wird

Die Ticket-Spalte der Herdr-App übersteht Abbruch beim Entfernen, kaputte Einstellungen und seltsame Labels ohne Absturz.

## Definition of Done

Je Punkt war ein Test rot und ist grün, die bestehenden Ticket-Spalten-Tests bleiben grün, Changelog und Version sind erhöht.

## Wie geprüft wird

Automatische Tests mit Attrappen weisen alle sechs Kriterien nach; Verhalten in der echten Herdr-App wird nicht geprüft.

## Kritische Anmerkungen

- Kaputte Einstellungen führen still zu Standardwerten statt zu einer Meldung; nur die Hauptdatei bricht mit Fehlermeldung ab.
- Kriterium 6 lässt offen, ob der Wert leer oder als Text erscheint; der Test kann beides akzeptieren.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
