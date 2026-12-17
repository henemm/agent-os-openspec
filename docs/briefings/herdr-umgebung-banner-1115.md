---
spec_file: docs/specs/fast/feat-1115-umgebung-im-start-banner.md
spec_sha256: 382baab771deb5e9ca0f815cfac18a2cdbdbe6017385d844a5aeb8ebe6a1eb9c
spec_frozen_sha256: eb68fcf2bbcc7e77cf11bd2b869f368ddd8c6f785ba42f359a0013dbd869cef0
---

# PO-Briefing: herdr-umgebung-banner-1115

- **Spec:** docs/specs/fast/feat-1115-umgebung-im-start-banner.md
- **Issue:** #1115
- **Erstellt:** 2026-12-17

## Was gebaut wird

Jede neue Sitzung erfährt beim Start knapp, ob sie in der neuen App, im alten herdr oder ohne herdr läuft.

## Definition of Done

Eine frische Sitzung in der neuen App beantwortet "Wo läufst du, wie startest du eine zweite Sitzung?" richtig, ohne vorher nachzusehen.

## Wie geprüft wird

Automatische Tests prüfen Inhalt, 600-Zeichen-Grenze und Fehlerfall je Umgebung; die Antwort der echten Sitzung belegt eine manuelle Probe.

## Kritische Anmerkungen

- Die Regel "neue Sitzungen nie als sterbliches Kind starten" steht nur im Text; kein Test prüft, dass der Hinweis sie enthält.
- "Richtig" in der Abnahmeprobe ist nicht näher beschrieben; der Maßstab ist die Frage selbst.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
