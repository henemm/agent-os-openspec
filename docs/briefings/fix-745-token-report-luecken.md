---
spec_file: docs/specs/fast/fix-745-token-report-luecken.md
spec_sha256: c011a26d2f417e5f7fb494a4917f180a322a513781846b745554bfd92047c481
spec_frozen_sha256: 5d51573e3c4db232e628124cd98c82d4c816ef337050b24f77c4280294365d0f
---

# PO-Briefing: fix-745-token-report-luecken

- **Spec:** docs/specs/fast/fix-745-token-report-luecken.md
- **Issue:** #745
- **Erstellt:** 2026-12-06

## Was gebaut wird

Der Verbrauchsbericht zählt genauer, ordnet keine fremden Aufgaben mehr zu und nennt den Anteil unsicher zugeordneter Verbräuche.

## Definition of Done

Der Bericht zeigt den Anteil unsicher zugeordneter Verbräuche und den Hinweis, dass Cloud-Sitzungen fehlen; Fehleingaben enden mit verständlicher Meldung.

## Wie geprüft wird

Automatische Tests decken alle fünf Punkte ab; ob der Bericht mit echten Daten lesbar ist, prüft nur ein Probelauf.

## Kritische Anmerkungen

- Cloud-Sitzungen bleiben ausgeschlossen, mehr als die Hälfte der Aufgaben ohne Messwerte; technisch begründet, im Bericht vermerkt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
