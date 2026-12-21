---
entity_id: kurzbefehl_sammelordner_650
type: bugfix
created: 2026-12-21
updated: 2026-12-21
status: draft
---

# Kurzbefehl findet den Befehlstext auch im Sammelordner (#650)

## Approval

- [ ] Approved

## Problem

Startet eine Sitzung in einem Sammelordner mehrerer Repos, sucht der Fallback in
`core/hooks/alias_sync.py` (`_FALLBACK_SOURCE`) nie in den direkten Unterordnern und
meldet `BEFEHLSTEXT FEHLT`. Der Hinweis auf den Bootstrap führt dort ins Leere.

## Lösung

Nur wenn die bisherige Suche (Projektordner, Arbeitsverzeichnis, Pin-Cache) nichts findet,
werden die direkten Unterordner durchsucht (ohne versteckte Ordner und Symlinks). Regel:

1. Genau ein Framework-Checkout (`.claude-plugin/plugin.json` mit Name `agent-os-openspec`
   und vorhandenem Befehlstext) gewinnt.
2. Ohne Framework-Checkout gilt der gültige Pin-Cache der Konsumenten-Repos, wenn alle
   auf denselben Stand zeigen.
3. Sonst `BEFEHLSTEXT FEHLT` mit Nennung der gefundenen Kandidaten.

Der Bootstrap-Hinweis erscheint nur, wenn `.claude/cloud_bootstrap.py` im Projektordner,
Arbeitsverzeichnis oder einem direkten Unterordner liegt, und nennt dessen Pfad.
Die erzeugten Dateien in `.claude/commands/` werden neu erzeugt.

## Scope

`core/hooks/alias_sync.py`, die erzeugten `.claude/commands/`, Tests, Notiz in `changes/`.
Nicht dabei: Shims, Banner, `cloud_bootstrap.py`.

## Test Plan

Neue Tests in `tests/test_kurzbefehl_sammelordner_650.py` führen den erzeugten Kurzbefehl als
Subprozess in einem Sammelordner unter `tmp_path` aus (AC-1 bis AC-5). AC-6: Testläufe zu #562
und fix-schritte-ueberspringen; der Testaufbau zu #562 legt dafür eine Bootstrap-Datei an.

## Definition of Done

Neue Tests erst rot, dann grün; volle Testsuite grün; Kurzbefehle neu erzeugt; veröffentlicht.

## Acceptance Criteria

- **AC-1:** Sammelordner mit Framework-Unterordner: der Kurzbefehl gibt dessen Befehlstext samt `export CLAUDE_PLUGIN_ROOT` aus.
- **AC-2:** Sammelordner ohne Framework-Checkout, ein Konsumenten-Repo mit gültigem Pin-Cache: dessen Befehlstext wird ausgegeben.
- **AC-3:** Zwei Framework-Checkouts oder Pin-Caches verschiedener Stände: `BEFEHLSTEXT FEHLT` nennt die Kandidaten, kein Befehlstext.
- **AC-4:** Sammelordner ohne Treffer und ohne Bootstrap: `BEFEHLSTEXT FEHLT` erscheint ohne jeden Hinweis auf `cloud_bootstrap.py`.
- **AC-5:** Liegt ein Bootstrap vor, nennt die Meldung „Cache noch nicht bereit“ und den existierenden Pfad der Datei.
- **AC-6:** Die bestehenden Tests zu #562 und fix-schritte-ueberspringen bleiben grün; die Repo-Kurzbefehle entsprechen dem Erzeuger.

## Known Limitations

Gesucht wird nur eine Ebene tief. Ein Framework-Checkout hat Vorrang vor Pin-Ständen der Nachbar-Repos.

## Changelog

- 2026-12-21: Erstfassung
