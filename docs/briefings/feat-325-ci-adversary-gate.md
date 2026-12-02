---
spec_file: docs/specs/feat-325-ci-adversary-gate.md
spec_sha256: aa6870262cb116e1883b2003a7b3325654d645d0abb2d6a05d6abf5cff3388d5
spec_frozen_sha256: 160eedf0401b2ee9b4ac59ae51df0199cfd366d4013fd628ce3a0d675c75c915
---

# PO-Briefing: feat-325-ci-adversary-gate

- **Spec:** docs/specs/feat-325-ci-adversary-gate.md
- **Issue:** #325
- **Erstellt:** 2026-12-02

## Was gebaut wird

Pull Requests mit Code-Änderung werden automatisch abgewiesen, wenn kein gültiger, zum Code passender Prüfnachweis des Gegenprüfers beiliegt.

## Definition of Done

Ein Pull Request mit Code ohne gültigen Nachweis wird abgewiesen, mit Nachweis auch nach Neuaufsetzen akzeptiert; alle bisherigen Tests bleiben grün.

## Wie geprüft wird

Automatische Tests gegen Testarchive belegen jede Anforderung; nicht belegt wird, dass ein Nachweis echt und nicht gefälscht ist.

## Kritische Anmerkungen

- Das Gate prüft nur Form und Zuordnung, nicht Echtheit; Fälschen ohne Hooks bleibt möglich, wird aber sichtbar.
- In Konsumenten-Projekten startet das Gate nur warnend; Umschalten auf blockierend ist eine spätere bewusste Entscheidung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
