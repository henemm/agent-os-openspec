---
spec_file: docs/specs/fast/dirigent-verwaiste-registrierung-966.md
spec_sha256: e44e48c0b50247df04d3efd7caefb6673d3d405e1c103d494ba24b3d9921829b
spec_frozen_sha256: 12111e70f0cd0863e52181eb3a7fa6da46fce54321fd8e38257e7b830ec99f75
---

# PO-Briefing: dirigent-verwaiste-registrierung-966

- **Spec:** docs/specs/fast/dirigent-verwaiste-registrierung-966.md
- **Issue:** #966
- **Erstellt:** 2026-12-16

## Was gebaut wird

Nach beendeten oder wiedergeöffneten Aufträgen gibt der Dienst liegengebliebene Belegt-Einträge frei und kann neu starten.

## Definition of Done

Ein wiedergeöffneter Auftrag mit liegengebliebenem Eintrag wird ohne Handgriff spätestens im nächsten Lauf neu gestartet.

## Wie geprüft wird

Automatische Tests prüfen Freigabe und Schutzfälle für alle sechs Kriterien; einen echten Neustart im Betrieb zeigen sie nicht.

## Kritische Anmerkungen

- Läuft auf dem schlafenden MacBook noch eine Sitzung, wird ihr Eintrag trotzdem freigegeben, entgegen „nur wenn keine lebt“.
- Gelingt die Freigabe 24 Stunden lang nicht, gibt der Dienst auf; der Auftrag steht weiter.
- Kein Kriterium verlangt ausdrücklich den Nachweis, dass schon das Wiederöffnen die Freigabe anstößt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
