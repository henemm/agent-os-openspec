---
spec_file: docs/specs/fast/dirigent-fehlalarm-haenger-967.md
spec_sha256: 4f6a3e94e54519b5b66ffcf4c9e5b4dcaa8388d1c36d833120dd31d5dd12769e
spec_frozen_sha256: 6ce2e29df4763881109dd72ac3c86b85a40716e7b59c0dbaf8219bf398f0f2f1
---

# PO-Briefing: fix-967-dirigent-fehlalarm-haenger

- **Spec:** docs/specs/fast/dirigent-fehlalarm-haenger-967.md
- **Issue:** #967
- **Erstellt:** 2026-12-16

## Was gebaut wird

Arbeitende oder auf Hintergrundläufe wartende Sitzungen werden erst nach drei Stunden als Hänger gemeldet.

## Definition of Done

Über eine Nacht zeigt das Dirigent-Protokoll keinen Hänger für arbeitende Sitzungen, während echte Hänger weiterhin gemeldet werden.

## Wie geprüft wird

Nachgestellte Tests prüfen alle Fälle; ob die Erkennung im echten Betrieb zuverlässig greift, zeigt erst die Beobachtungsnacht.

## Kritische Anmerkungen

- Echte Hänger arbeitender oder hintergrundwartender Sitzungen fallen erst nach drei Stunden auf, bisher deutlich früher.
- Hintergrundläufe werden am Bildschirmtext erkannt; ändert sich die Anzeige oder ist sie unlesbar, drohen Fehlalarme.
- Wer gesund länger als drei Stunden unverändert arbeitet, wird trotzdem als Hänger gemeldet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
