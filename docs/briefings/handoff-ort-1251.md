---
spec_file: docs/specs/fast/handoff-ort-macbook-1251.md
spec_sha256: 931ac86fad95ebf7a1c7ff5dcd2b395b99ce3d38a9a26dd75a4477d951edb13b
spec_frozen_sha256: 0e8b8302c6c495df57964125bd1ff15560bef6d4ab2910834ba184ab7dfcd471
---

# PO-Briefing: handoff-ort-1251

- **Spec:** docs/specs/fast/handoff-ort-macbook-1251.md
- **Issue:** #1251
- **Erstellt:** 2026-12-19

## Was gebaut wird

Ein Handoff vom Server startet die Nachfolgesitzung auf dem MacBook Pro, wenn der Ort dieses Ziel nennt.

## Definition of Done

Ein Handoff vom Server mit Ziel MacBook zeigt die neue Sitzung per hc ls auf dem MacBook; bei Fehlern startet sie lokal.

## Wie geprüft wird

Tests prüfen Ortsantwort, Startbefehl, Standardwerte ohne Konfiguration und den unveränderten Same-Modus; der echte Start auf dem MacBook ist nur manuell belegt (t6t).

## Kritische Anmerkungen

- Die Standardwerte ohne Konfiguration (Server-Starter, Ordnername als Projekt) stehen nicht im Ticket, sind aber Voraussetzung für den Start ohne Config.
- Der echte MacBook-Start ist nicht automatisch getestet, nur einmal manuell am 2026-12-18 belegt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
