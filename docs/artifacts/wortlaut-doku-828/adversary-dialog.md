# Adversary Dialog — wortlaut-doku-828
Spec: docs/specs/fast/wortlaut-doku-828.md
Datum: 2026-12-09 01:42

## Checkliste
- [x] **AC-1:** Jede der 13 Testfunktionen ist umgestellt, gestrichen (Begründung in `docs/artifacts/wortlaut-doku-828/streichungen.md` und im PR) oder trägt `# Wortlaut bewusst festgeschrieben (#817): <Grund>`.
- [x] **AC-2:** Die umgestellten Tests nutzen keine Prosa-Überschrift als Abschnittsanker und keinen Prosa-Satz mehr; Nachweis Umformulierungsprobe grün.
- [x] **AC-3:** Die umgestellten Tests schlagen weiter an, wenn ihre Schnittstelle fehlt, und der Querverweis-Test schlägt an, wenn eine referenzierte Step-Überschrift fehlt; Nachweis Schnittstellenprobe rot.
- [x] **AC-4:** Keine Änderung außerhalb `tests/`, `CHANGELOG.md`, `.claude-plugin/plugin.json`, Versionszeilen, dieser Spec und der Streichungs-Begründung.
- [x] **AC-5:** Volle Suite grün mit `pytest -n 4`.

## Dialog

### Runde 1
**Adversary:** Beweise je AC. AC-1: Liste der 13 Funktionen mit Status? AC-4: zeige, dass ausserhalb tests/ nur Versionszeilen geaendert sind. AC-5: eigener Lauf.
**Implementierer:** (vom Prüfer selbst erhoben, keine Behauptung übernommen)
- AC-1: `git diff HEAD -- tests/` gelesen. 11 umgestellt, 2 gestrichen (580 `test_architektur_has_moved_sections`, 678 `test_anchor_headings_kept`) mit Begründung in streichungen.md; 677 `test_anchor_headings_kept` ersetzt durch `test_step_cross_references_resolve`; `test_claude_md_keeps_core_rules` trägt `# Wortlaut bewusst festgeschrieben (#817): PO verlangt ...` (tests/test_claude_md_slim_580.py:37). Eigener Lauf der Umformulierungsprobe meldet „Zielfunktionen: 13, GRUEN: 11, GESTRICHEN: 2“.
- AC-4: `git diff HEAD --numstat -- . ':!tests'` → 23 Dateien je 1/1 Zeile + CHANGELOG 10/0; `git diff ... | grep '^[+-]' | grep -v '4\.48\.2[34]'` → leer (nur Versionszeilen). Untracked: Spec, Artefakt-Ordner, docs/briefings/wortlaut-doku-828.md (Workflow-Artefakt PO-Briefing, kein Produkttext).
- AC-5: eigener Lauf `.venv/bin/python -m pytest -n 4 -q tests/` → `5007 passed, 7 skipped, 2 xfailed in 276.99s`; 8 betroffene Dateien allein: `74 passed`.

### Runde 2
**Adversary:** AC-2/AC-3 gezielt: ist der Querverweis-Test trivial grün, übersieht er Verweisformen, gibt eine Streichung eine Schnittstelle auf?
**Implementierer:** (eigene Proben des Prüfers)
- Gefundene Verweise (`_step_refs()`): 10 Treffer, alle auflösend (u. a. `/50-implement Step 8d` aus core/agents/developer-agent.md, `/70-deploy Step 4` aus docs/befehle/60-validate.md). Nicht trivial grün.
- Eigene Mutationen in Kopie von core/commands (COMMANDS umgebogen): `## Step 4`→`## Step 44` in 70-deploy → ROT; `## Step 8`→`## Schritt 8` in 50-implement → ROT; `### Step 2b`→`### Step 2c` → ROT; `#### 8d.`→`#### 8x.` → ROT; `Step 0` in 50-implement entfernt → GRÜN (korrekt, kein Verweis im Scan-Bereich). Negative Lookahead `(?![\w])` verhindert, dass `Step 8d` den Verweis `Step 8` erfüllt.
- Andere Verweisformen: grep nach `Step N` mit Befehlsnamen ohne `/<befehl> Step`-Form in core/, docs/befehle, docs/*.md, skills → nur dateiinterne Verweise ohne Befehlsnamen (z. B. „dann Step 3b“ in 30-write-spec, deren Ziel ohnehin über `/30-write-spec Step 3b` gesichert ist). Keine Form „Step 3b in /30-write-spec“ o. ä.
- Ausserhalb des Scan-Bereichs (core/hooks/*.py, scripts/*.py): `/50-implement Step 8` (bash_gate.py:1917, qa_gate.py:906), `/30-write-spec Step 3b` (workflow.py:3142, ci_spec_gate.py:293), `/50-implement Step 0` (workflow.py:6000, Docstring) — alle lösen heute auf; die ausgegebenen Meldungen sind aber nicht abgedeckt → F001 (LOW).
- Wegfallende Anker ohne Verweis: `### 1a.`, `### 2. Score präsentieren`, Reihenfolge Bug/Score (00-intake), `## Common Mistakes` (40-tdd-red), `b) Fachlicher Befund` (70-deploy): grep in core/, docs/befehle, CLAUDE.md → kein Verweis, kein Code liest sie (bash_gate.py:2298 „1a.“ ist ein eigener Code-Kommentar). Spec entscheidet ausdrücklich so. Keine Schnittstelle ohne Ersatz.
- Umformulierungsprobe selbst ausgeführt: 21 Umformulierungen alle `OK` (kein NULL), `74 passed`, ROT 0; test-red-output.txt (alte Tests): `13 failed`. Schnittstellenprobe-Protokoll: `22 ROT-OK, 0 FEHLT`.

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_commands_slim_677.py:59
  Description: REF_DIRS scannt nur core/commands, core/agents, docs/befehle. Verweise `/<befehl> Step <X>` in Hook-/Skript-Meldungen (core/hooks/workflow.py:3142, core/hooks/qa_gate.py:906, core/hooks/bash_gate.py:1917, scripts/ci_spec_gate.py:293) werden nicht geprüft; heute sind ihre Ziele über andere Verweise mitgesichert.
  Spec requirement: Spec nennt genau diese drei Ordner — spec-konform.
  Conflict: kein Spec-Verstoss; Lücke, falls künftig ein Hook auf einen sonst unreferenzierten Step verweist.
  Remediation: optional core/hooks/*.py und scripts/*.py in REF_DIRS aufnehmen (Folge-Issue).

Finding:
  ID: F002
  Severity: LOW
  Category: anti_pattern
  Code reference: tests/test_nacharbeit_555.py:349
  Description: Testname `..._no_stale_deploy_text` bzw. `test_scaffold_removed_summary_kept` (tests/test_commands_slim_740.py:102) und `test_background_link_and_moved_text` (tests/test_commands_slim_740.py:84) beschreiben Prüfungen, die entfallen sind.
  Spec requirement: keine.
  Conflict: nur Benennung, irreführend beim Lesen.
  Remediation: optional umbenennen.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: tests/test_claude_md_slim_580.py:37
  Evidence: Kommentar `# Wortlaut bewusst festgeschrieben (#817): ...`; Streichungen kommentiert (tests/test_commands_slim_678.py:70) und in streichungen.md begründet; übrige 11 umgestellt (Probe: 13 Zielfunktionen erfasst).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_cloud_gates_522.py:948
  Evidence: Überschriften-Anker entfernt, nur Tokens; analog tests/test_cloud_hooks_520.py:200, tests/test_marker_slim_679.py:66, tests/test_nacharbeit_555.py:335, tests/test_claude_md_slim_580.py:51. Eigene Umformulierungsprobe: 21x OK, 74 passed.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_commands_slim_677.py:80
  Evidence: 10 Verweise gefunden; 4 eigene Mutationen der Zielüberschriften → ROT; Schnittstellenprobe 22 ROT-OK (u. a. tests/test_commands_slim_740.py:114 rot bei entferntem `endstate <name>` im Alias).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: tests/test_commands_slim_740.py:84
  Evidence: Diff ausserhalb tests/ nur Versionszeilen + CHANGELOG-Eintrag (grep ohne 4.48.23/24 leer).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: tests/test_claude_md_slim_580.py:38
  Evidence: eigener Lauf pytest -n 4: 5007 passed, 7 skipped, 2 xfailed, 0 failed.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`); reine Teständerung, keine Produktions-Schreibstellen betroffen.

## Verdict

VERDICT: VERIFIED
Tests: 5007 passed, 0 failed, 7 übersprungen (2 xfailed)
Edge cases: Querverweis-Test mutiert (4x rot, 1x korrekt grün), Verweisformen gesucht; nur LOW-Befunde F001, F002
Regressions: keine
Checklist: 5/5 points proven

## Geprüfte Dateien

- sha256:b5e38feb3e91330b96da8fd0117b6c30ee0d4f21941f75970e85078c67c56458  tests/test_claude_md_slim_580.py
- sha256:0de9161947dcaa8dcf4f034498cb132006b8423ee0be0ffd106b9c7e47bd38fb  tests/test_cloud_gates_522.py
- sha256:7ca6b1695c4d5f26b3655fd221e8df78078e2d5a3a7ab2959e31964d90d120c7  tests/test_commands_slim_677.py
- sha256:a22e7c75b05b631954136b846aeade8fa096da3175554758120b3674fde1f897  tests/test_commands_slim_740.py
- sha256:cb668b89f3545d14ffa67837a66a25e6a354e6b33236aeb7e02f9a4782789527  tests/test_nacharbeit_555.py

## Prüfbasis

- base: d40334982bffc6c336754ec426c81092e4eb23e5
- blob:368fd38353277d2809baff323b611fb127705e23  tests/test_claude_md_slim_580.py
- blob:01461400d2130a844a87a917911440f2ab41ee13  tests/test_cloud_gates_522.py
- blob:1a49f1554b5227bf83f13102c313e479a383c8ba  tests/test_commands_slim_677.py
- blob:884ff9a0f3e3c8d7578e488478b7dd63da74aad7  tests/test_commands_slim_740.py
- blob:3409b8edd70e3ccd75e033283ac42e038160d468  tests/test_nacharbeit_555.py
- fp:3e4c2409300beb3e173458d453688fb3554b7f5dfc4836d28f4a24d2b60f0f51  tests/test_claude_md_slim_580.py
- fp:ab9c15341cb7fa3040cadff0fb21bae2b8796bca013418642a05102ffde66310  tests/test_cloud_gates_522.py
- fp:290abdbbe84e625e4e177b452138a3a8c859a78c7cb50fbe21b1eb2cf9769485  tests/test_commands_slim_677.py
- fp:28b672aa5bd87c5406367bd9ae9cd16c961912cd55dcbdab39bc5e63b4ef3dd7  tests/test_commands_slim_740.py
- fp:8ca5a06011fc09ce6dc966831a11e2464b4627871f318197c8a9e962d8cb794b  tests/test_nacharbeit_555.py

## Geprüfte Dateien

- sha256:b5e38feb3e91330b96da8fd0117b6c30ee0d4f21941f75970e85078c67c56458  tests/test_claude_md_slim_580.py
- sha256:0de9161947dcaa8dcf4f034498cb132006b8423ee0be0ffd106b9c7e47bd38fb  tests/test_cloud_gates_522.py
- sha256:7ca6b1695c4d5f26b3655fd221e8df78078e2d5a3a7ab2959e31964d90d120c7  tests/test_commands_slim_677.py
- sha256:a22e7c75b05b631954136b846aeade8fa096da3175554758120b3674fde1f897  tests/test_commands_slim_740.py
- sha256:cb668b89f3545d14ffa67837a66a25e6a354e6b33236aeb7e02f9a4782789527  tests/test_nacharbeit_555.py

## Prüfbasis

- base: d40334982bffc6c336754ec426c81092e4eb23e5
- blob:368fd38353277d2809baff323b611fb127705e23  tests/test_claude_md_slim_580.py
- blob:01461400d2130a844a87a917911440f2ab41ee13  tests/test_cloud_gates_522.py
- blob:1a49f1554b5227bf83f13102c313e479a383c8ba  tests/test_commands_slim_677.py
- blob:884ff9a0f3e3c8d7578e488478b7dd63da74aad7  tests/test_commands_slim_740.py
- blob:3409b8edd70e3ccd75e033283ac42e038160d468  tests/test_nacharbeit_555.py
- fp:3e4c2409300beb3e173458d453688fb3554b7f5dfc4836d28f4a24d2b60f0f51  tests/test_claude_md_slim_580.py
- fp:ab9c15341cb7fa3040cadff0fb21bae2b8796bca013418642a05102ffde66310  tests/test_cloud_gates_522.py
- fp:290abdbbe84e625e4e177b452138a3a8c859a78c7cb50fbe21b1eb2cf9769485  tests/test_commands_slim_677.py
- fp:28b672aa5bd87c5406367bd9ae9cd16c961912cd55dcbdab39bc5e63b4ef3dd7  tests/test_commands_slim_740.py
- fp:8ca5a06011fc09ce6dc966831a11e2464b4627871f318197c8a9e962d8cb794b  tests/test_nacharbeit_555.py
