# Kontext fix-816-zeitgrenzen (Übergabe an /50-implement)

Spec: `docs/specs/fast/fix-816-zeitgrenzen.md` (freigegeben, Ampel grün). RED-Beleg: `docs/artifacts/fix-816-zeitgrenzen/red-lastlauf.txt`
(11 rot). Lastskript: `docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh` (`NW=10 PY=/Users/hem/Developer/agent-os-openspec/.venv/bin/python
docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh <out> 16 <testdateien> --tb=short`). Aufrufe im Worktree einfach halten:
der Worktree-Wächter lehnt verschachtelte Befehle (mehrere `;`, `cd`, Variablen-Pipelines) ab.

## Absprache #817 (Sitzung `817-tests-verhalten-59`)

#817 ändert in `test_feat_739_uebergabe_datei.py::test_version_4_36_0_consistent_and_effective_config_unchanged` und
`test_handoff_workspace_743.py::test_version_4_35_0_consistent`. Diese beiden Funktionen nicht anfassen; wer später
ausliefert, setzt per Rebase auf. Beide Dateien sind ohnehin nicht im Scope von #816.

## Befunde je Test (Ursache belegt im Lastlauf)

- **#461** `test_issue_claim_461.py`: `World.project(..., timeout: float = 1)` (Z. ~468) schreibt `issue_claim.timeout_seconds: 1`;
  der Fake-gh ist ein Python-Skript → unter Last „gh Zeitlimit 1s“, Claim bleibt `pending`. Fix: Default 15. Der Zeitlimit-Fall
  (Z. ~747) übergibt `timeout=1` schon ausdrücklich (Stub `sleep` 4 s) — bleibt. Fake-gh-Modi in Z. ~322–330 (`exit1`, `sleep`,
  `only_kinds`); für den Schalter einen Modus `gate` ergänzen (blockiert, bis Datei existiert, max. 60 s).
  `test_phasenwechsel_aktualisiert_per_patch_abgekoppelt` (Z. ~880, `timeout=8`, `sleep` nur `edit_comment`, `elapsed < 2.5`) →
  `gate`: `phase` kehrt zurück, Kommentar noch nicht gepatcht; Freigabe; dann `patched()` per `_wait`. Achtung: das
  Produktions-gh-Zeitlimit für den PATCH ist das Config-`timeout_seconds` (dort 8) — die Freigabe muss innerhalb dieser Frist
  kommen, sonst killt der abgekoppelte Lauf den Stub; ggf. `timeout=30` setzen.
- **#490** `test_plan_issue_titel_490.py::test_start_fetches_detached` (Z. ~184): Stub ist bash (`GH_SLEEP`). Neu: `GH_GATE`
  (Datei; Schleife `while [ ! -e "$GH_GATE" ]` mit Obergrenze ~60 s). **Achtung:** `fetch_issue_title(timeout=8)`
  (`core/hooks/workflow.py:1966`) killt gh nach 8 s ab Spawn; Spawn erfolgt in `start` bei `workflow.py:3949`. Unter Last
  dauerte `start` 5,2 s — der Rest bis zur Freigabe muss in die 8 s passen. Prüfen, wie früh der Spawn im `start` liegt;
  falls zu knapp, nach Rückkehr von `start` zusätzlich belegen, dass der Cache noch leer war und der Stub-Aufruf protokolliert
  ist (Begin-Zeile im Log), und Freigabe sofort danach.
- **#466** `test_herdr_sidebar_466.py::test_hanging_binary_does_not_block` (Z. ~420, `STUB_SLEEP=30`, `< 2.0`): Bridge startet
  detached per `Popen(start_new_session=True)` (`herdr_bridge.py:140 _launch`, `run_herdr(wait=False)`). Schalter: Stub wartet auf
  Gate-Datei und schreibt danach eine „fertig“-Zeile; Test: `phase` kehrt zurück (Gate fehlt), dann Gate anlegen, „fertig“
  abwarten → beweist: nicht gewartet und nicht abgeschossen.
- **#746** `test_plugin_refresh_746.py::test_hook_session_start_throttled` (Z. ~855, `marketplace_sleep=3`, `< 2.5`): Fake-claude
  liest Fixture (`fx.get("marketplace_sleep")`, Z. ~177) → Fixture-Feld `marketplace_gate` (Datei) ergänzen.
- **#473** `test_config_edit_schutz_473.py::test_app_config_multiedit_variant_blowup_blocked_fast` (Z. ~247–266) und
  `test_app_config_size_and_edit_count_limits_fail_closed` (Z. ~291–305): Wanduhr `< 2 s` → CPU-Zeit der Kindprozesse
  (`resource.getrusage(resource.RUSAGE_CHILDREN)`, `ru_utime + ru_stime`, Differenz um den Aufruf). Lastlauf: 2,9/3,7 s Wanduhr.
- **#617** `test_mention_guard_617.py::test_laufzeit_150kb_unter_2s_und_ueber_200kb_frei` (Z. ~357): gleiches Prinzip, Grundaufwand
  ebenfalls als CPU-Zeit. Lastlauf: 7,6 s Wanduhr gegen 0,6 s Grundaufwand. Grenze: `_MAX_COMMAND_CHARS = 200*1024`
  (`core/hooks/mention_guard.py:56`).
- Gemeinsamer Helfer für CPU-Zeit darf in `tests/conftest.py` (mit #817 abgesprochen: die fassen conftest nicht an), sonst je Datei.

## Nicht nachgestellt

TimeoutExpired-Fälle aus #605 (`_582`, `_585`, `_739`, `_514`, `_743`) blieben in zwei Lastläufen grün → unverändert lassen;
die drei Abnahmeläufe (AC-5) prüfen sie mit.

## Gegenprobe (AC-4)

Einmalig: Schalter-Test mit synchronem Warten (z. B. Stub ohne Gate-Freigabe und Bridge auf `wait=True` per Monkeypatch im
Wegwerf-Klon) wird rot; CPU-Zeit-Test mit künstlicher Rechenschleife wird rot. Beleg in `docs/artifacts/fix-816-zeitgrenzen/`.

## Auslieferung

Patch-Version (aktuell 4.48.7 → 4.48.8, vorher `origin/main` prüfen: #817 kann zuerst ausliefern), CHANGELOG, PR `Closes #816`,
CI abwarten, Squash-Merge, Release prüfen, Messprotokoll (3 Läufe, Last) als Kommentar an #816.
