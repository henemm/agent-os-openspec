# Adversary Dialog — fix-867-gestartete-sitzungen
Spec: docs/specs/fast/fix-867-gestartete-sitzungen.md
Datum: 2026-12-09 14:05

## Checkliste
- [x] **AC-1:** Given eine Sitzung ohne Workflow und ohne Auftrag / When sie `start_session(..., workspace=True)` mit Label `#N …` für einen Ordner des eigenen Projekts (auch Worktree) erfolgreich aufruft / Then steht #N als offenes Issue im eigenen Auftrag und das Plan-Fenster wird angestoßen.
- [x] **AC-2:** Given ein Start ohne `#N` im Label, aber mit `/00-intake #N` im Startauftrag / When der Start gelingt / Then wird #N genauso in den Auftrag aufgenommen.
- [x] **AC-3:** Given ein Fernstart per `start_session_remote` auf einen Mac-Pfad `/Users/<u>/Developer/<eigenes-repo>` / When er gelingt / Then steht das Issue ebenfalls im eigenen Auftrag.
- [x] **AC-4:** Given ein Start in einen Ordner eines anderen Projekts / When der Start gelingt / Then bleibt der Auftrag unverändert (kein Eintrag, keine Datei angelegt).
- [x] **AC-5:** Given der Auftrag enthält #N schon (offen oder erledigt) / When #N erneut gestartet wird / Then bleibt der Eintrag unverändert und es entsteht kein Duplikat.
- [x] **AC-6:** Given `handoff --same --start` / When die Nachfolgerin startet / Then wird kein Issue in den Auftrag aufgenommen.
- [x] **AC-7:** Given ein gescheiterter Start, Kill-Switch `auftrag.enabled: false` oder ein Schreibfehler / When `start_session` läuft / Then bleibt das Rückgabe-Ergebnis des Starts unverändert und bei Kill-Switch bzw. gescheitertem Start wird nichts geschrieben.
- [x] **AC-8:** Given die Healthy-Habits-Sitzung auf dem iMac (Projekt `/Users/hem/Developer/Meditationstimer/Meditationstimer`, auch aus einem Worktree darunter) / When sie per `start_session` lokal eine Sitzung für `#N` in diesem Projekt startet / Then steht #N als offenes Issue in ihrem Auftrag und ihr Plan-Fenster wird angestoßen (gleiche Regel, Mac-Pfad mit verschachteltem Projektordner).

## Dialog

### Runde 1
**Adversary:** Gesamtlauf `pytest -n 4 tests/` (test-run-output.txt): 3 failed, 5083 passed, 1 skipped.
Einzeln nachgelaufen, alle 3 reproduzierbar rot.
- tests/test_spur_591.py::TestHerdrAnzeige::test_token_spur_nur_anzeige_fail_open: prueft per Quelltext-Grep, dass herdr_bridge.py nie `write_auftrag` enthaelt (Invariante "Uebersicht nur lesend"). `_record_started` enthaelt `hook_utils.write_auftrag`.
- tests/test_wortlaut_proben_817.py::test_ac4_robustness_probe_renamed_versions_no_unreleased: startet die Suite als Unterprozess, faellt wegen des 591-Tests.
- tests/test_handoff_668.py::test_start_yes_when_mark_fails: Der Fake-herdr loescht den Auftrag waehrend des Starts; `handoff --start` (nicht --same) ruft start_session mit track=True, `_record_started` legt den Auftrag mit nur #548 neu an, `_handoff_mark` gelingt, die erwartete WARN "Vermerk fehlgeschlagen" fehlt.
Probes: Wettlauf 20 Threads _record_started -> alle 20 Issues, kein Verlust; FD-Zahl stabil (4); Sperre im finally geschlossen. started_issue/same_project: Randfaelle ok (#0, None, Garbage). same_project gleichnamige Repos und Geschwister im Mac-Gruppenordner (Meditationstimer/Other) -> True (Regel "Repo-Name gleich", von Spec gewollt, aber unscharf).
**Implementierer:** (nicht anwesend)

### Runde 2
**Adversary:** Aufrufer-Grep: start_session in workflow.py:7540 (track=False, ok), 7786 (handoff --start, track default True: Issue ist dort schon im Auftrag, Normalfall kein Doppel, aber siehe 668), start_session_remote workflow.py:7480 (default True, Issue schon im Auftrag). Tests rufen mit Positionsargumenten bis `model`; `track` ist letzter Parameter, Signaturen kompatibel. Rueckgabe unveraendert (Tuple durchgereicht). Kill-Switch/Fehlstart: Tests vorhanden und gruen, Code: `auftrag_settings()["enabled"]` vor jedem Schreiben. Befunde F001/F002 bleiben.

Finding:
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: core/hooks/herdr_bridge.py:1062
  Description: `_record_started` ruft `hook_utils.write_auftrag` in herdr_bridge.py auf; der bestehende Test tests/test_spur_591.py:654-656 sichert per Quelltext-Grep, dass herdr_bridge.py nie write_auftrag/auftrag_set_spur/auftrag_mark_done enthaelt.
  Spec requirement: Was darf sich nicht aendern — Uebersicht nur lesend; Gesamtlauf gruen (DoD)
  Conflict: test_token_spur_nur_anzeige_fail_open und davon abhaengig test_wortlaut_proben_817 rot.
  Remediation: Schreiblogik in hook_utils (Spec-Scope nennt hook_utils ohnehin: "Issue unter Sperre in den eigenen Auftrag aufnehmen"), z. B. hook_utils.auftrag_add_started(root, n) mit Sperre; herdr_bridge ruft nur diese auf. Alternativ Test bewusst anpassen (Begruendung dokumentieren).

Finding:
  ID: F002
  Severity: MEDIUM
  Category: regression
  Code reference: core/hooks/herdr_bridge.py:1055
  Description: `_record_started` legt den Auftrag neu an, wenn er fehlt (`or {...}`), auch im Pfad `handoff --start` (workflow.py:7786) nach erfolgreichem Start. Dort ist der Auftrag Voraussetzung; verschwindet er waehrend des Starts, wird er mit nur dem Folge-Issue neu erzeugt und `_handoff_mark` meldet faelschlich Erfolg.
  Spec requirement: Was darf sich nicht aendern — bestehendes handoff-Verhalten; AC-5 Eintrag unveraendert
  Conflict: tests/test_handoff_668.py::test_start_yes_when_mark_fails rot (WARN fehlt).
  Remediation: handoff --start (workflow.py:7786) und _handoff_try_remote (7480) mit track=False aufrufen: das Issue steht dort per Definition im Auftrag, nichts zu tracken.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/lage_uebersicht.py:153
  Description: same_project nutzt repo_from_path: Geschwisterordner im Mac-Gruppenordner (/Users/u/Developer/Meditationstimer/Other) gelten als eigenes Projekt; gleichnamige Repos an verschiedenen Orten ebenfalls. Entspricht der Spec-Formulierung, daher nur Hinweis.
  Spec requirement: AC-4/AC-8
  Conflict: Fremdes Repo im selben Gruppenordner wuerde eingetragen.
  Remediation: Optional dokumentieren.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:889
  Evidence: start_session leitet bei Erfolg an _record_started; Tests ac1_* gruen, Probe Wettlauf ok.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_bridge.py:1019
  Evidence: _INTAKE_ISSUE_RE, started_issue Probe liefert 7 aus /00-intake #7; test_ac2 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_bridge.py:962
  Evidence: start_session_remote ruft _record_started; Mac-Pfad Probe True; test_ac3 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_bridge.py:1055
  Evidence: Rueckkehr vor mkdir/Schreiben bei fremdem Projekt; test_ac4 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/herdr_bridge.py:1057
  Evidence: Vorhandene Nummer -> return ohne Schreiben; test_ac5 gruen (ausser Seiteneffekt F002).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:7542
  Evidence: track=False in _handoff_same_start; test_ac6 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/herdr_bridge.py:1050
  Evidence: Kill-Switch-Pruefung vor Schreiben, try/except gesamt, result unveraendert; Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/herdr_bridge.py:1033
  Evidence: Probe: verschachtelter Mac-Pfad inkl. Worktree -> same_project True; test_ac8 gruen.
  Status: CONFIRMED

### Runde 3 (Nachpruefung F001/F002)

F001 behoben: `_record_started` schreibt ueber `hook_utils.auftrag_add_open_issue` (Lesen, nur fehlende Nummer anhaengen, `write_auftrag`), Sperre per `_pp_flock`; kein direkter Schreibweg in herdr_bridge mehr. test_spur_591 gruen.
F002 behoben: `track=False` in `cmd_handoff` (lokal), `_handoff_try_remote` und `_handoff_same_start`; `handoff --start` legt keinen Auftrag an. Pruefung: alle Aufrufer von `start_session*` unter core/ per Grep (nur workflow.py, alle mit track=False); Test-Fake `fake_start(prompt, cwd, label, **kw)` in test_handoff_einmal_815 nimmt `track` per **kw an.
Gesamtlauf: 5086 bestanden, 1 uebersprungen, 2 xfailed, 0 fehlgeschlagen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:1033
  Description: same_project vergleicht nur den Repo-Namen (repo_from_path); gleichnamige Repos an anderem Ort gelten als eigenes Projekt.
  Spec requirement: AC-8 — Repo-Name gleich wie repo_from_path
  Conflict: keiner, spec-konform; bewusst belassen.
  Remediation: keine.

### Runde 4 (Regression, Grenzfaelle)

Grenzfaelle: Issue 0/fehlend -> None; kein Label und kein Intake -> kein Schreiben; Kill-Switch vor Schreiben; try/except um das Ganze, Ergebnis des Starts unveraendert (Wrapper gibt `result` zurueck); bereits vorhandene Nummer -> False ohne Schreiben (AC-5). Keine Regression gefunden.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:896
  Evidence: start_session ruft nach Erfolg _record_started, das ueber auftrag_add_open_issue schreibt und open_plan_pane anstoesst; Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_bridge.py:1019
  Evidence: started_issue faellt auf /00-intake #N im Prompt zurueck; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_bridge.py:962
  Evidence: start_session_remote ruft _record_started; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_bridge.py:1055
  Evidence: Rueckkehr bei fremdem Projekt vor mkdir/Schreiben.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/hook_utils.py:3417
  Evidence: auftrag_add_open_issue gibt bei vorhandener Nummer False ohne Schreiben; handoff schreibt dank track=False nichts (workflow.py:7788).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:7542
  Evidence: track=False in _handoff_same_start.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/herdr_bridge.py:1050
  Evidence: Kill-Switch und Fail-open; Rueckgabe unveraendert.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/herdr_bridge.py:1033
  Evidence: same_project mit Mac-Pfad und Worktree; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: tests
  Code reference: tests/test_gestartete_sitzungen_867.py:1
  Evidence: Testdatei deckt AC-1..AC-8; Lauf gruen.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict
VERDICT: VERIFIED
Tests: 5086 passed, 0 failed, 1 uebersprungen. F001/F002 behoben, F003 LOW spec-konform.

## Geprüfte Dateien

- sha256:1fff41c1982fea12e602a24c702079c158057a2987f34b1b40a085463b2a5712  core/hooks/herdr_bridge.py
- sha256:d8097f92a2b9b9897ca3c956feb8ffe743111f5f145bca5522a1de745f8a4939  core/hooks/hook_utils.py
- sha256:3707749e9e478f768fe76f149b5eb164588627fa27b1374fcd04d4bde8234d64  core/hooks/lage_uebersicht.py
- sha256:f4e5176f0c61bfa562db32f62fbcd9c70eaf5bb025828dbc23c295e91741bd08  core/hooks/workflow.py
- sha256:9ebbaa26bb0bb86291658286815079c2c781b1142a028c7f6cf33b5145917ecc  tests/test_gestartete_sitzungen_867.py

## Prüfbasis

- base: d0c0a08bf12c1ced713c7c1fb4ec9db0beed329b
- blob:ab8af278878188d1ed32893a16ae9405c27e6872  core/hooks/herdr_bridge.py
- blob:a1d2b62ff37e70bb1b162c26161317c718b47f04  core/hooks/hook_utils.py
- blob:a06151b7ad02c550b6df7b77af1d7fc18823b32a  core/hooks/lage_uebersicht.py
- blob:93970927eaa84f6168fdc2bb84fa608ed58fd60f  core/hooks/workflow.py
- blob:29158a659afc03439aa2e68f5c859a1228b025ba  tests/test_gestartete_sitzungen_867.py
- fp:6a03841c845e4f9bfd9e6252d54309d3ead858f097c05681ce3d927da8347c00  core/hooks/herdr_bridge.py
- fp:3f8e8de9c21d58bb8a818d80725b58fafab532d3ec2870196127b111c175001a  core/hooks/hook_utils.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/lage_uebersicht.py
- fp:15a4f438e4f945105c9107808973c20b904122602a5ffe42687d4a58d679b42a  core/hooks/workflow.py
- fp:3a282e4dc174a6ff3958f43048c2d44dd958980290abef55fddd8126b53d1bec  tests/test_gestartete_sitzungen_867.py

## Geprüfte Dateien

- sha256:1fff41c1982fea12e602a24c702079c158057a2987f34b1b40a085463b2a5712  core/hooks/herdr_bridge.py
- sha256:d8097f92a2b9b9897ca3c956feb8ffe743111f5f145bca5522a1de745f8a4939  core/hooks/hook_utils.py
- sha256:3707749e9e478f768fe76f149b5eb164588627fa27b1374fcd04d4bde8234d64  core/hooks/lage_uebersicht.py
- sha256:f4e5176f0c61bfa562db32f62fbcd9c70eaf5bb025828dbc23c295e91741bd08  core/hooks/workflow.py
- sha256:9ebbaa26bb0bb86291658286815079c2c781b1142a028c7f6cf33b5145917ecc  tests/test_gestartete_sitzungen_867.py

## Prüfbasis

- base: d0c0a08bf12c1ced713c7c1fb4ec9db0beed329b
- blob:ab8af278878188d1ed32893a16ae9405c27e6872  core/hooks/herdr_bridge.py
- blob:a1d2b62ff37e70bb1b162c26161317c718b47f04  core/hooks/hook_utils.py
- blob:a06151b7ad02c550b6df7b77af1d7fc18823b32a  core/hooks/lage_uebersicht.py
- blob:93970927eaa84f6168fdc2bb84fa608ed58fd60f  core/hooks/workflow.py
- blob:29158a659afc03439aa2e68f5c859a1228b025ba  tests/test_gestartete_sitzungen_867.py
- fp:6a03841c845e4f9bfd9e6252d54309d3ead858f097c05681ce3d927da8347c00  core/hooks/herdr_bridge.py
- fp:3f8e8de9c21d58bb8a818d80725b58fafab532d3ec2870196127b111c175001a  core/hooks/hook_utils.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/lage_uebersicht.py
- fp:15a4f438e4f945105c9107808973c20b904122602a5ffe42687d4a58d679b42a  core/hooks/workflow.py
- fp:3a282e4dc174a6ff3958f43048c2d44dd958980290abef55fddd8126b53d1bec  tests/test_gestartete_sitzungen_867.py
