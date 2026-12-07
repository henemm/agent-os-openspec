# Adversary Dialog — fix-764-auftrag-mark-done
Spec: docs/specs/fast/fix-764-auftrag-mark-done.md
Datum: 2026-12-07 20:56

## Checkliste
- [x] **AC-1:** Given ein Projekt mit `auftrag: enabled: false` und zwei Auftragskopien, die die Nummer als `open` führen, When `auftrag_mark_done` aus einer Sitzung aufgerufen wird, Then liefert es False und beide Dateien sind byte-gleich unverändert.
- [x] **AC-2:** Given eine fremde Kopie mit der Nummer als `open`, deren Schreiben scheitert (Schreiben schlägt fehl, z. B. `atomic_write_text` wirft), und keine eigene Kopie, When `auftrag_mark_done` aufgerufen wird, Then wirft es nicht und liefert False; die Kopie ist unverändert.
- [x] **AC-3:** Given eine fremde Kopie, die die Nummer schon als `done` führt, When `auftrag_mark_done` aufgerufen wird, Then liefert es weiterhin True (Verhalten aus #756 bleibt).

## Dialog

### Runde 1
**Adversary:** Beweise jeden AC-Punkt mit ausgeführtem Test und einer Mutationsprobe; zeige, dass sich der Umfang nur auf `_auftrag_mark_done_copies` erstreckt.
**Implementierer:** (Beweise selbst erhoben, keine Selbstauskunft übernommen)
- `git diff a6bbd1b -- core/hooks/hook_utils.py`: nur zwei Hunks, beide in `_auftrag_mark_done_copies` (Docstring + Abschalter, `found = True` verschoben). `auftrag_mark_done` (Z. 3426), `read_auftrag` (Z. 3302), `write_auftrag` (Z. 3313) unverändert.
- `python3 -m pytest tests/test_fix_756_kette.py -q` → 16 passed.
- Mutationsprobe in einer Kopie im Scratchpad (nicht im Worktree): A Abschalter entfernt → nur `test_764_disabled_auftrag_marks_nothing` rot; B `found = True` vor das Schreiben → nur `test_764_failed_write_reports_no_hit` rot (liefert True); C `found = True` im done-Zweig entfernt → nur `test_764_foreign_copy_already_done_counts_as_hit` rot. Mit Fix wieder 16 passed. Jeder neue Test trennt also genau die eine Änderung.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/hook_utils.py:3464
  Evidence: `if not auftrag_settings()["enabled"]: return False` vor jedem Glob/Lesen/Schreiben; eigene Kopie bleibt unberührt, weil `read_auftrag` (Z. 3305) beim Abschalter None liefert. Test byte-vergleicht beide Kopien; Mutation A macht ihn rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/hook_utils.py:3492
  Evidence: `found = True` (Z. 3492) steht erst nach `atomic_write_text(...)` (Z. 3491); Ausnahme fängt `except Exception: continue` (Z. 3493), `auftrag_mark_done` fängt zusätzlich ab. Test ersetzt `atomic_write_text` durch einen OSError-Wurf: kein Traceback, False, Kopie byte-gleich. Mutation B macht ihn rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/hook_utils.py:3485
  Evidence: done-Zweig setzt `found = True` vor `continue`; Test liefert True, Status bleibt done. Mutation C macht ihn rot.
  Status: CONFIRMED

### Runde 2
**Adversary:** Randfälle: gemischte Kopien (eine scheitert, eine gelingt), unsinnige Nummern, Abschalter-Semantik, Zustand nach Teil-Schreiben, Sperr-Grenze dokumentiert, Versionskonsistenz.
**Implementierer:** (selbst ausgeführt)
- Probe `/tmp/claude-1000/s/704216269571/scratchpad/probe/p.py`: zwei fremde Kopien, Schreiben von `x.json` wirft → Ergebnis True, `x.json` bleibt open, `y.json` done. Entspricht „mindestens eine Kopie abgehakt“; die gescheiterte Kopie bleibt offen und wird beim nächsten Abhaken nachgeholt.
- `auftrag_mark_done(d, None)`, `"abc"`, `999` → jeweils False, kein Wurf.
- Abschalter liest die Config über `auftrag_settings()` ohne Argument, also `load_config()` des aktuellen Projekts — dieselbe Quelle, die `read_auftrag(root)` für die eigene Kopie nutzt; eigene und fremde Kopien verhalten sich damit konsistent. Nur das Literal `false` schaltet ab (bestehende Semantik, Z. 3056).
- `_atomic_write_at`: `os.replace` ist der letzte Schritt im try; davor scheitert ohne Änderung der Zieldatei — „Kopie unverändert“ gilt.
- Docstring (Z. 3458–3462) nennt Abschalter, Treffer-Regel und die bewusst akzeptierte fehlende Sperre mit Begründung (#764, #734).
- Version 4.45.2 in plugin.json, CLAUDE.md, README.md, CHANGELOG (`## [4.45.2] - 2026-12-07`), allen skills/*/SKILL.md und .claude/commands; `grep -rn 4.45.1` außerhalb CHANGELOG/docs/tests: kein Treffer.
- Keine Findings.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

Testlauf (volle Suite, frisches venv mit pytest+pyyaml, wie CLAUDE.md verlangt): `4716 passed, 1 skipped in 918.66s` (Ausgabe: /tmp/claude-1000/s/704216269571/scratchpad/full-venv.txt). Ein Lauf mit System-Python ergab 1 failed (`test_arbeitszeit_628.py::test_fail_open_und_rueckfall`: Unterprozess „No module named pytest“, pytest liegt dort nur im Benutzer-Paketordner); derselbe Fehler tritt auf der Basis a6bbd1b auf und verschwindet im venv, er ist also umgebungsbedingt und hat mit dieser Änderung nichts zu tun. `qa_gate.py --run` lehnt ab: kein `qa_gate.test_command` konfiguriert.

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 4716 passed, 0 failed, 1 übersprungen
Edge cases: All checked, none broken
Regressions: None found
Checklist: 3/3 points proven

## Geprüfte Dateien

- sha256:2ab5f4d904e3b5e81bd54e9dbf02eff86179e81f75eb8b66b454c1af9f89767b  core/hooks/hook_utils.py

## Prüfbasis

- base: a6bbd1b1f5e12f46ddf235016acbd80fc7fc5a8c
- blob:a74ef74f841c36c20f83245c68520b0ffcb96a64  core/hooks/hook_utils.py
- fp:700daee4ab3865263a606865467e90fca371c5bff36c09c8d5920fb8447ed87c  core/hooks/hook_utils.py

## Geprüfte Dateien

- sha256:2ab5f4d904e3b5e81bd54e9dbf02eff86179e81f75eb8b66b454c1af9f89767b  core/hooks/hook_utils.py

## Prüfbasis

- base: a6bbd1b1f5e12f46ddf235016acbd80fc7fc5a8c
- blob:a74ef74f841c36c20f83245c68520b0ffcb96a64  core/hooks/hook_utils.py
- fp:700daee4ab3865263a606865467e90fca371c5bff36c09c8d5920fb8447ed87c  core/hooks/hook_utils.py
