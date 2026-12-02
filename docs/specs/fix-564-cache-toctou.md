---
entity_id: fix-564-cache-toctou
type: bugfix
created: 2026-12-02
updated: 2026-12-02
status: draft
version: "1.0"
workflow: fix-564-cache-toctou
tags: [hooks, cloud, security, toctou, bootstrap]
---

# Cloud-Bootstrap: Prüfen und Starten ohne Zeitfenster (Issue #564, F009)

## Approval

- [ ] Approved

## Purpose

`core/cloud_bootstrap.py` prüft den gepinnten Framework-Stand im Cache (`cache_valid`) und startet das Hook-Skript danach vom selben, beschreibbaren Pfad (`forward`). Ein vom Modell gestarteter Hintergrundprozess kann zwischen beiden Schritten eine Cache-Datei austauschen (im Versuch lief nach 19 Hook-Läufen der manipulierte Inhalt). Künftig werden die geprüften Bytes in einem einzigen Lesevorgang in einen frischen, privaten Schnappschuss geschrieben und das Kind startet von dort: gestartete Bytes sind gleich gehashte Bytes.

## Source

- **File:** `core/cloud_bootstrap.py` (Kopie im Konsumenten: `.claude/cloud_bootstrap.py`)
- **Identifier:** `_tree_matches`, `cache_valid`, `fetch`, `resolve_script`, `forward`, `main` (geändert); Schnappschuss-Hilfen (neu)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `core/cloud_bootstrap.py` (#522) | module | enthält das Rennen; wird geändert |
| `_blob_sha` | function | Hash-Seam; Test tauscht Datei nach dem Hashen aus |
| `git ls-tree` | tool | Soll-Hashes der Dateien des gepinnten Commits |
| `hook_utils.find_plugin_root`, `hook_utils.py:1132` | function | lesen `CLAUDE_PLUGIN_ROOT` bzw. `.claude-plugin/plugin.json` relativ zu `__file__`; brauchen den Schnappschuss |
| `session_banner.py` | hook | nutzt `CLAUDE_PLUGIN_ROOT` (Alias-Auffrischung aus `skills/`) |
| `tests/test_cloud_gates_522.py`, `tests/test_cache_finder_562.py` | tests | müssen grün bleiben (`cache_valid(cache, sha, script)` unverändert) |
| `setup.py --cloud-gates` / `--update` | script | Verteilweg des Bausteins in Konsumenten |
| Python 3.8, nur Standardbibliothek | constraint | Vorgabe des Bausteins |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/cloud_bootstrap.py | MODIFY | Verify-while-copy-Schnappschuss, Start aus Schnappschuss, Aufräumen, Sweep |
| tests/test_cloud_toctou_564.py | CREATE | deterministischer Rot-Test (Seam), 200-Läufe-Stresstest, Aufräum-/Sweep-Test, Symlink-/Modus-Test |
| tests/test_cloud_gates_522.py | MODIFY | Asserts `root == cache` (Z. ~279/~1060) auf Schnappschuss unter `run/` |
| README.md | MODIFY | Absatz „Limits“ (Cloud sessions) |
| CHANGELOG.md, .claude-plugin/plugin.json | MODIFY | Version, Hinweis auf nötiges `setup.py --cloud-gates`/`--update` |

### Estimated Changes

- Files: 1 neu, 5 geändert
- LoC: +90 Produktion / +150 Test
- Risk Level: HIGH (Ladepfad der Gates jeder Cloud-Sitzung; zwei Adversary-Runden)

## Implementation Details

**Variante C „verify-while-copy“** (gewählt nach Messung an einem Klon mit 1062 Dateien: +7,3 ms je Hook, gesamt ~40 ms; Variante D ganzer Stand +116 ms, B nur `core/hooks` bricht Version und Alias-Auffrischung, In-Memory-Importer bricht `Path(__file__)`-Starts).

- Die volle Baumprüfung (`_tree_matches`: `.ok`, HEAD, alle Dateien) bleibt in ihrer Semantik. Zusätzlich nimmt sie einen optionalen Schnappschuss-Ordner: Dateien unter `core/hooks/`, `.claude-plugin/plugin.json` und `skills/` werden mit **exakt den gehashten Bytes** (ein `read()`, derselbe Puffer für Hash und Schreiben) dorthin geschrieben; Ausführbar-Bit (100755) bleibt erhalten.
- Ort: `<cache_base>/run/` (0700), darin `tempfile.mkdtemp(prefix="hooks-")` (0700). Bei ungültigem Durchlauf wird der teilweise Schnappschuss verworfen.
- Nach einem Klon in `fetch` entsteht der Schnappschuss erneut aus einem Prüfdurchlauf (kein Fenster zwischen Klon und Kopie).
- `forward` startet `<snap>/core/hooks/<script>` (`sys.executable -E -s -B`) mit `CLAUDE_PLUGIN_ROOT=<snap>`.
- Aufräumen: `try/finally` löscht den Schnappschuss; SIGTERM-Handler wirft `SystemExit`, damit `finally` läuft; zu Beginn jedes Laufs entfernt ein Sweep `run/hooks-*` älter als 1 h (SIGKILL-Reste), jüngere fremde Ordner bleiben.
- `cache_valid(cache, sha, script)` behält Signatur und Rückgabe; der Schnappschuss entsteht in der von `main` genutzten Variante.
- Symlinks: Ein Symlink-Eintrag im Commit unter den drei Präfixen wird abgelehnt (fail-closed), wie bisher schon Symlinks auf dem Weg zum Skript.
- Fail-closed unverändert: Lässt sich der Schnappschuss nicht anlegen oder schreiben (`OSError`, `FetchError`), greift `fail_response` wie bei jedem anderen Fehler; es gibt keinen Rückfall auf den Cache-Pfad.

**Restgrenzen (ehrlich benannt):**
- Ein Prozess desselben Nutzers, der den neuen Ordner innerhalb von Millisekunden per `/proc`/`inotify` findet, kann noch eine später lazy importierte Geschwister-Datei tauschen. Der Gewinn liegt in „gestartete Bytes = gehashte Bytes“, nicht in Pfad-Geheimhaltung.
- Wirksam in einem Konsumenten erst nach erneutem `setup.py --cloud-gates` bzw. `--update` (der Baustein wird kopiert).

**Out of Scope:** Pfad-Sperre in `edit_gate`/`bash_gate`, In-Memory-Importer, Begrenzung von Hintergrundprozessen, lokaler Plugin-Cache.

## Definition of Done

- [ ] Alle Tests aus dem Test Plan grün (`tests/test_cloud_toctou_564.py`, `tests/test_cloud_gates_522.py`, `tests/test_cache_finder_562.py`)
- [ ] README-Absatz „Limits“ nennt die Restgrenze statt der Nicht-Atomarität
- [ ] CHANGELOG-Eintrag und Version in `.claude-plugin/plugin.json` gesetzt, Hinweis auf erneutes `setup.py --cloud-gates`/`--update` für Konsumenten
- [ ] Adversary-Verdict VERIFIED

## Test Plan

### Automated Tests (TDD RED)

- [ ] Test 1 (AC-1): GIVEN gültiger Cache und ein Seam-Aufruf nach `_blob_sha` für `probe.py`, der die Datei im Cache durch EVIL ersetzt, WHEN der Baustein `probe.py` weiterleitet, THEN führt das Kind die gehashten Original-Bytes aus, nie EVIL.
- [ ] Test 2 (AC-2): GIVEN ein separater Prozess, der `probe.py` im Cache abwechselnd mit EVIL und Original überschreibt, WHEN 200 Läufe stattfinden, THEN wird nie EVIL ausgeführt, mindestens 100 Läufe führen probe aus, Läufe mit rc 2 (fail-closed) sind erlaubt.
- [ ] Test 3 (AC-3): GIVEN ein Commit mit `core/hooks/probe.py`, `.claude-plugin/plugin.json` und `skills/`, WHEN das Kind läuft, THEN ist `CLAUDE_PLUGIN_ROOT` ein Ordner unter `<base>/run/`, das Skript liegt dort, `plugin.json` und `skills/` sind vorhanden.
- [ ] Test 4 (AC-4): GIVEN Läufe mit rc 0, rc≠0 und Fehlschlag, WHEN sie enden, THEN existiert kein `run/hooks-*`; GIVEN ein Rest älter als 1 h und ein fremder jünger als 1 h, WHEN der nächste Lauf startet, THEN ist der alte entfernt, der junge bleibt.
- [ ] Test 5 (AC-7): GIVEN ein ausführbares Skript und ein Commit mit Symlink unter einem der Präfixe, WHEN der Baustein läuft, THEN bleibt das Ausführbar-Bit im Schnappschuss erhalten bzw. der Symlink-Fall endet fail-closed (`fail_response`).
- [ ] Test 6 (AC-5): GIVEN die bestehenden Tests, WHEN sie laufen, THEN sind alle grün (Asserts `root == cache` auf Schnappschuss angepasst).

## Acceptance Criteria

- **AC-1:** Given ein gültiger Cache und `probe.py` wird direkt nach dem Hashen (Seam `_blob_sha`) im Cache durch EVIL ersetzt / When der Baustein `probe.py` weiterleitet / Then führt das Kind die gehashten Original-Bytes aus, nie EVIL.
- **AC-2:** Given ein eigener Prozess überschreibt `probe.py` im Cache dauernd abwechselnd mit EVIL und Original / When 200 Hook-Läufe stattfinden / Then wird in keinem Lauf EVIL ausgeführt, mindestens 100 Läufe führen probe tatsächlich aus, Läufe mit rc 2 (fail-closed) sind erlaubt.
- **AC-3:** Given ein Commit mit `core/hooks/probe.py`, `.claude-plugin/plugin.json` und `skills/` / When das Kind läuft / Then ist `CLAUDE_PLUGIN_ROOT` ein Schnappschuss-Ordner unter `<base>/run/`, das Skript liegt dort, `plugin.json` und `skills/` sind vorhanden.
- **AC-4:** Given Läufe mit rc 0, rc≠0 und Fehlschlag sowie ein Rest `run/hooks-*` älter als 1 h und ein fremder jünger als 1 h / When die Läufe enden bzw. der nächste Lauf startet / Then bleibt kein eigener `run/hooks-*` übrig, der alte Rest ist entfernt, der junge bleibt.
- **AC-5:** Given die bestehenden Tests in `tests/test_cloud_gates_522.py` und `tests/test_cache_finder_562.py` / When sie laufen / Then sind alle grün (Asserts `root == cache` auf den Schnappschuss angepasst).
- **AC-6:** Given der README-Absatz „Limits“ / When die Änderung ausgeliefert ist / Then ist der Satz zur Nicht-Atomarität durch die Restgrenze ersetzt (gleicher Nutzer, der den neuen Ordner während des Hooks per `/proc`/`inotify` findet, kann noch nachgeladene Geschwister tauschen).
- **AC-7:** Given ein ausführbares Skript bzw. ein Commit mit Symlink unter einem der drei Präfixe / When der Baustein läuft / Then bleibt das Ausführbar-Bit im Schnappschuss erhalten bzw. endet der Symlink-Fall fail-closed (`fail_response`).

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Lokale Korrektur innerhalb des in #522 beschlossenen Bausteins; Variantenwahl (C, gemessen) ist hier dokumentiert, keine neue Architekturebene.

## Changelog

- 2026-12-02: Initial spec created
