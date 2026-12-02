# Adversary Dialog — fix-564-cache-toctou
Spec: docs/specs/fix-564-cache-toctou.md
Datum: 2026-12-02 16:35

## Checkliste
- [x] **AC-1:** Given ein gültiger Cache und `probe.py` wird direkt nach dem Hashen (Seam `_blob_sha`) im Cache durch EVIL ersetzt / When der Baustein `probe.py` weiterleitet / Then führt das Kind die gehashten Original-Bytes aus, nie EVIL.
- [x] **AC-2:** Given ein eigener Prozess überschreibt `probe.py` im Cache dauernd abwechselnd mit EVIL und Original / When 200 Hook-Läufe stattfinden / Then wird in keinem Lauf EVIL ausgeführt, mindestens 100 Läufe führen probe tatsächlich aus, Läufe mit rc 2 (fail-closed) sind erlaubt.
- [x] **AC-3:** Given ein Commit mit `core/hooks/probe.py`, `.claude-plugin/plugin.json` und `skills/` / When das Kind läuft / Then ist `CLAUDE_PLUGIN_ROOT` ein Schnappschuss-Ordner unter `<base>/run/`, das Skript liegt dort, `plugin.json` und `skills/` sind vorhanden.
- [x] **AC-4:** Given Läufe mit rc 0, rc≠0 und Fehlschlag sowie ein Rest `run/hooks-*` älter als 1 h und ein fremder jünger als 1 h / When die Läufe enden bzw. der nächste Lauf startet / Then bleibt kein eigener `run/hooks-*` übrig, der alte Rest ist entfernt, der junge bleibt.
- [x] **AC-5:** Given die bestehenden Tests in `tests/test_cloud_gates_522.py` und `tests/test_cache_finder_562.py` / When sie laufen / Then sind alle grün (Asserts `root == cache` auf den Schnappschuss angepasst).
- [x] **AC-6:** Given der README-Absatz „Limits“ / When die Änderung ausgeliefert ist / Then ist der Satz zur Nicht-Atomarität durch die Restgrenze ersetzt (gleicher Nutzer, der den neuen Ordner während des Hooks per `/proc`/`inotify` findet, kann noch nachgeladene Geschwister tauschen).
- [x] **AC-7:** Given ein ausführbares Skript bzw. ein Commit mit Symlink unter einem der drei Präfixe / When der Baustein läuft / Then bleibt das Ausführbar-Bit im Schnappschuss erhalten bzw. endet der Symlink-Fall fail-closed (`fail_response`).

## Dialog

### Runde 1
**Adversary:** Tests selbst ausgefuehrt: `pytest tests/test_cloud_toctou_564.py tests/test_cloud_gates_522.py tests/test_cache_finder_562.py -q` = 67 passed. Gesamtsuite: 491 passed, 1 failed (`test_arbeitszeit_628::test_fail_open_und_rueckfall`: Kind-Prozess `/usr/bin/python3: No module named pytest`, Umgebung, ohne Bezug zu #564, Datei unveraendert). Python-3.8-Syntaxcheck (`ast.parse(feature_version=(3,8))`) ok, nur stdlib. Angriffe je AC:
- AC-1/AC-2: Verify-while-copy; `_tree_matches` liest je Datei einmal (`data = fh.read()`), hasht und schreibt denselben Puffer. Dir-Austausch durch Symlink zwischen scandir und Rekursion hilft nicht: Bytes muessen trotzdem den erwarteten Hash haben. Kein Rueckfall auf Cache-Pfad: `_run_hook` ruft `forward(root, ...)` nur mit `snap.ready()`; Fehler -> `fail_response`.
- AC-3: `_run_dir` (mkdir 0700, lstat, chmod bei Gruppen-/Fremdbits, Symlink -> FetchError), `mkdtemp` 0700; Dateien 0700/0600 mit O_EXCL|O_NOFOLLOW.
- AC-4: `finally: snap.reset()` auch bei Fehlschlag; `_sweep` nur `hooks-*`, `is_dir(follow_symlinks=False)`, mtime < 1 h.
- AC-7: Symlink unter SNAP_DIRS -> FetchError in `_tree_matches`; Modus 100755 -> 0o700.
- Zusatz `.old-<ref>-<pid>`: Umbenennen unter Sperre. Schlaegt rename fehl, OSError -> in `_run_hook` gefangen -> fail-closed. Sperre bleibt gueltig (with-Block). Rest: wenn `rmtree(ignore_errors=True)` den umbenannten Ordner nicht loeschen kann (z. B. Unterordner chmod 000), bleibt `.old-*` liegen und wird von keinem Sweep entfernt (Finding F001, LOW).
- test_concurrent_calls... Aenderung `[TAG]` -> `[TAG, "run"]` plus `run/` leer: keine Abschwaechung, schaerfer (zusaetzlich Rest-Pruefung), `run/` ist per Design persistent.
- SIGTERM: Handler wird in `finally` zurueckgesetzt; `subprocess.run` killt das Kind bei SystemExit. `_on_term` im Nicht-Hauptthread: ValueError gefangen.
- `cache_valid(cache, sha, script)` Signatur/Rueckgabe unveraendert (delegiert an `_verify`); `retry()` ruft `fetch(force=True)` ohne snap, unveraendert.
**Implementierer:** (nicht beteiligt; Kontext-Isolation)

### Runde 2
**Adversary:** Nachbohren der Rand- und Zeitfenster:
- Teil-Schnappschuss nach ungueltigem Durchlauf: `_verify` ruft `snap.reset()` am Anfang und beim Fehlschlag; Doppeldurchlauf in `fetch` (vor/nach Sperre, nach Klon) beginnt jeweils leer. Nach Klon wird neu geprueft (`if snap is not None and not _verify(...)` -> FetchError).
- `force=True` mit nicht existentem Cache: neuer Zweig `elif os.path.lexists(cache)` ersetzt `force or lexists`; kein Verhaltensunterschied, da rmtree auf Nicht-Existentes ohnehin ohne Wirkung.
- Hook-Abhaengigkeiten ausserhalb der Praefixe: `grep CLAUDE_PLUGIN_ROOT core/hooks` zeigt nur `hook_utils.find_plugin_root` und `session_banner` (plugin.json/skills), durch Spec-Umfang abgedeckt.
- Restgrenze (gleicher Nutzer findet Ordner per /proc/inotify) in README ehrlich benannt.
- README-Diff: Nicht-Atomaritaetssatz entfernt, Restgrenze und #564 genannt. AC-6 erfuellt.
- Versions-Bump 4.32.1 in README; Konsistenz mit plugin.json nicht Teil der ACs.
Ergebnis: kein Weg gefunden, EVIL auszufuehren; keine CRITICAL/HIGH/MEDIUM-Befunde.
**Implementierer:** (nicht beteiligt)

### Findings
Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/cloud_bootstrap.py:377
  Description: Bei ungueltigem Cache wird er nach `.old-<ref>-<pid>` umbenannt und per `rmtree(ignore_errors=True)` geloescht; scheitert das Loeschen, bleibt `.old-*` dauerhaft liegen, kein Sweep.
  Spec requirement: AC-4 — kein eigener Rest (bezieht sich nur auf `run/hooks-*`)
  Conflict: Kein Spec-Verstoss, nur Plattenreste bei Absicht des Angreifers; Fail-closed und Sperre bleiben intakt.
  Remediation: `_sweep` auch `.old-*`/`.tmp-*` mit mtime > 1 h entfernen lassen.

### Confirmations
Confirmation:
  AC: AC-1
  Code reference: core/cloud_bootstrap.py:267
  Evidence: Ein `read()`, derselbe Puffer fuer `_blob_sha` und `snap.write`; Test test_seam_swap_after_hash_never_runs_evil gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/cloud_bootstrap.py:550
  Evidence: `_run_hook` startet nur `forward(root, ...)` aus `snap.ready()`, kein Cache-Rueckfall; Stresstest gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/cloud_bootstrap.py:198
  Evidence: `_run_dir` 0700 + Symlink-Pruefung, `mkdtemp(prefix="hooks-")` unter `<base>/run`; test_child_runs_from_snapshot_under_run_dir gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/cloud_bootstrap.py:213
  Evidence: `_sweep` (TTL 1 h, nur hooks-*) und `finally: snap.reset()` in `_run_hook`; test_snapshot_removed_... und test_sweep_... gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/cloud_bootstrap.py:285
  Evidence: `cache_valid` unveraendert in Signatur, delegiert an `_verify`; 67 Tests gruen (522, 562, 564).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/cloud_bootstrap.py:19
  Evidence: README Limits-Absatz: Nicht-Atomaritaetssatz ersetzt durch Schnappschuss-Beschreibung und Restgrenze (git diff README.md).
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/cloud_bootstrap.py:251
  Evidence: Symlink unter SNAP_DIRS -> FetchError (fail-closed); `os.open(..., 0o700 if mode == b"100755")`; test_exec_bit_preserved und test_symlink_in_commit_fails_closed gruen.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 67 passed (522/562/564), 0 failed; Gesamtsuite 491 passed, 1 failed (test_arbeitszeit_628, Umgebung: kein pytest im Kind-Python, ohne Bezug)
Edge cases: All checked, nur F001 (LOW)
Regressions: None found
Checklist: 7/7 points proven

## Geprüfte Dateien

- sha256:944a4474fc8045ed0ca956a573f246cabe87953d0bfff30913d3bf0f460491fe  core/cloud_bootstrap.py

## Prüfbasis

- base: 7954999970c727ba0b23174007c8132691470587
- blob:2a5d122f9341446cc39097c7ce2605c7a1c52069  core/cloud_bootstrap.py
- fp:4754f4ad2cf50a11db9325c781d790402844267a4597c9f2a7509119c5749dd6  core/cloud_bootstrap.py

## Geprüfte Dateien

- sha256:944a4474fc8045ed0ca956a573f246cabe87953d0bfff30913d3bf0f460491fe  core/cloud_bootstrap.py

## Prüfbasis

- base: 7954999970c727ba0b23174007c8132691470587
- blob:2a5d122f9341446cc39097c7ce2605c7a1c52069  core/cloud_bootstrap.py
- fp:4754f4ad2cf50a11db9325c781d790402844267a4597c9f2a7509119c5749dd6  core/cloud_bootstrap.py
