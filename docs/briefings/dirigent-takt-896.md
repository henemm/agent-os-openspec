---
spec_file: docs/specs/fast/dirigent-takt-896.md
spec_sha256: d878fa9647cad86077e2a96bceeed71776c8b86f051bd8c8ea5a8245315db9a1
spec_frozen_sha256: bec31fb2d06149b5d9675126a05d8ee3123d9f42ebe2e7fbf6b6adeff1f920d5
---

# PO-Briefing: dirigent-takt-896

- **Spec:** docs/specs/fast/dirigent-takt-896.md
- **Issue:** #896
- **Erstellt:** 2026-12-14

## Was gebaut wird

Der Server steuert Epics selbstständig alle zwei Minuten und meldet Erfolg an BetterStack; `/dirigent` registriert nur noch den Auftrag.

## Definition of Done

Cron läuft, BetterStack-Heartbeat ist grün, die Regel ist angepasst, Sitzung #690 ist auf den Dienst umgestellt und geschlossen.

## Wie geprüft wird

Tests mit Attrappen belegen Ping nur bei Erfolg und die Sperre; Serverlauf und Heartbeat werden real geprüft, Regeltext und Sitzung nur manuell.

## Kritische Anmerkungen

- Regeltext-Änderung und Umstellung der Sitzung #690 haben keinen automatischen Test, nur manuelle Abnahme.
- Fehlerfälle "Checkout scheitert" und "herdr fehlt" sind im Testplan nicht ausdrücklich genannt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
