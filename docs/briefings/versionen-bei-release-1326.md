---
spec_file: docs/specs/fast/versionen-bei-release-1326.md
spec_sha256: b3d01aa965a776eb85adebc61c0c53e5061e7de6fb6447d31c7a2204ffc38847
spec_frozen_sha256: bd3195f27ddab6a72755c2415f2170a450b3791807c7d48f1a80b529d3148864
---

# PO-Briefing: versionen-bei-release-1326

- **Spec:** docs/specs/fast/versionen-bei-release-1326.md
- **Issue:** #1326
- **Erstellt:** 2026-12-20

## Was gebaut wird

Änderungen liefern nur noch eine Notiz; Version und Änderungsliste entstehen automatisch bei der Veröffentlichung, sodass parallele Auslieferungen nicht mehr kollidieren.

## Definition of Done

Zwei gleichzeitig fertige Änderungen werden ohne Konflikt ausgeliefert und erscheinen beide mit richtiger Version im Änderungsprotokoll einer veröffentlichten Version.

## Wie geprüft wird

Automatische Tests mit Wegwerf-Repos belegen Zusammenführung, Prüfregeln und Abbruchfälle; der echte Ablauf auf GitHub wird erst nach der Auslieferung geprüft.

## Kritische Anmerkungen

- Neu: eigener Schreibschlüssel (Deploy Key) für das Repo, im Ticket nicht genannt; schiebt den Versions-Commit zuerst auf einen Hilfszweig und nach grünen Pflichtprüfungen auch auf den Hauptstand (nie vorbei an den Prüfungen).
- Regel aus #640 (Versionsnummer im PR selbst) entfällt bewusst.
- Echter Ablauf (AC-9, AC-10) hat keinen automatischen Test, nur Prüfung nach Auslieferung.

## Freigabe-Frage

Darf ein eigener Schreibschlüssel (Deploy Key) für dieses Repo angelegt werden?

## Ampel

Ampel: rot
