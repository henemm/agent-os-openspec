---
spec_file: docs/specs/feat-1048-worktree-pflicht-abschaltbar.md
spec_sha256: 62744dd1b2c250c886c5f9de0651ef5cf5cfe56b38314c52f832e2444f9b111d
spec_frozen_sha256: eb0887399be28f4fec5587716123fc14fd35fc37a98746668cdf976ffdce99c6
---

# PO-Briefing: feat-1048-worktree-pflicht-abschaltbar

- **Spec:** docs/specs/feat-1048-worktree-pflicht-abschaltbar.md
- **Issue:** #1048
- **Erstellt:** 2026-12-16

## Was gebaut wird

Projekte können die Pflicht zur separaten Arbeitskopie abschalten und mehrere Sitzungen direkt im Hauptordner arbeiten lassen.

## Definition of Done

Mit ausdrücklichem Abschalten ändert eine Sitzung Dateien im Hauptordner und sieht beim Start einen Hinweis; sonst bleibt alles unverändert.

## Wie geprüft wird

Automatische Tests prüfen Sperre, Schalter, Schutz und Hinweis; zwei gleichzeitig arbeitende Sitzungen werden nicht durchgespielt.

## Kritische Anmerkungen

- Claude kann den Schutz über Umwege selbst abschalten, etwa über eingespielte Änderungen; bewusst hingenommen.
- Parallele Sitzungen teilen Dateien und Versionsstand; beim Ausliefern kann eine die Arbeit der anderen umlenken.
- Zwei Sitzungen ohne Sperre sind nur indirekt belegt; die Dokumentation hat keinen eigenen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
