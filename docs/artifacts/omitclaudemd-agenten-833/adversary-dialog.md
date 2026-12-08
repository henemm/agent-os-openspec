# Adversary Dialog — omitclaudemd-agenten-833
Spec: docs/specs/fast/omitclaudemd-agenten-833.md
Datum: 2026-12-08 16:59

## Checkliste
- [x] AC-1: Jeder Agent in `core/agents/` (Quelle und Generat) trägt `omitClaudeMd: true` oder steht in der Ausnahmeliste des Tests mit Grund; ein neuer Agent ohne Entscheidung lässt den Test fehlschlagen. Ausgenommene tragen das Feld nicht.
- [x] AC-2: Alle umgestellten Agenten mit Lese-Schritt (inkl. der drei aus #831 und der zwei ios-Agenten) haben den Abschnitt „Projektregeln“ mit `CLAUDE.md`, `CLAUDE.local.md`, Geräte-Regel, Simulator, Commit- und Push-Verbot.
- [x] AC-3: Frontmatter bleibt gültiges YAML mit `name`, `tools` (Core zusätzlich `model`).

## Dialog

### Runde 1
**Adversary:** Beweise AC-1..AC-3 mit Befehlsausgabe; zeige, dass der Test einen neuen Agenten ohne Entscheidung wirklich fängt.

Beweise (selbst ausgeführt):
- `python3 -m pytest tests/test_agents_omit_claude_md_831.py -q` -> `88 passed`.
- Mutation A (AC-1, neuer Agent): Kopie `core/agents/zz-neu.md` (name: zz-neu) -> `FAILED test_generat_covers_core`, `FAILED test_ac1_decision_and_omit_flag[quelle-zz-neu]` (2 failed, 88 passed); Datei wieder gelöscht.
- Mutation B (AC-1, Ausgenommener mit Feld): `omitClaudeMd: true` in `spec-writer.md` -> `FAILED ...[quelle-spec-writer]`; zurückgesetzt.
- Mutation C (AC-1, Typ): `omitClaudeMd: "true"` (String) in `bug-intake.md` -> `FAILED ...[quelle-bug-intake]` (Test prüft `is True`); zurückgesetzt.
- Mutation D (AC-2): `CLAUDE.local.md` aus ios `test-runner.md` entfernt -> `FAILED test_ac2_projektregeln_section[ios-test-runner]`; zurückgesetzt.
- Mutation E (Lücke): neuer ios-Agent `modules/ios-swiftui/agents/zz-ios.md` mit `omitClaudeMd: true`, ohne Projektregeln, ohne Tabelleneintrag -> `89 passed` (siehe F002); gelöscht.
- Nach allen Mutationen: `git diff --stat` unverändert (24 files, 227+/32-), keine Restdateien.
- `grep -l omitClaudeMd` über core/.claude/modules: genau die 11 umgestellten Core-Agenten (Quelle + Generat) plus ios implementation-validator und test-runner; keiner der 3 Core-Ausgenommenen, keiner der 5 ios-Ausgenommenen.
- Fence-bewusste Prüfung (Python, Zeilen mit ``` schalten Codeblock um): Überschrift `## Projektregeln` in allen 9 Quell- und 7 Generat-Dateien außerhalb eines Codeblocks, direkt nach dem Rollen-Absatz, vor dem ersten Ablauf-Abschnitt. `git diff -U0`: entfernt wurde nur die alte Lese-Zeile in developer-agent, implementation-validator, docs-updater (Quelle+Generat); sonst nur Zusätze (Rolle/Ablauf unverändert).
- AC-3: `yaml.safe_load` aller 16 Dateien liefert ein Mapping mit name, tools, model (ios test-runner: name, tools; model dort nie vorhanden). `python3 scripts/sync_cloud_agents.py --check` -> "Cloud-Agenten synchron mit core/agents (14 Agenten)", Exit 0.

**Implementierer:** (nicht anwesend; Prüfung allein aus Spec, Diff, Tests und Befehlsausgaben)

Confirmation:
  AC: AC-1
  Code reference: tests/test_agents_omit_claude_md_831.py:116
  Evidence: test_ac1_decision_and_omit_flag verlangt genau eine Entscheidung je Core-Datei (Quelle+Generat) und `omitClaudeMd is True` bzw. Abwesenheit; Mutationen A, B, C schlagen fehl.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/agents/spec-validator.md:9
  Evidence: `omitClaudeMd: true`; Werkzeuge nur Read/Glob/Grep, Formprüfung, kein Lese-Schritt nötig.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/agents/external-validator.md:8
  Evidence: `omitClaudeMd: true`, kein Lese-Schritt (absichtlich blind, nur curl/WebFetch gegen laufende App).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/agents/fresh-eyes-inspector.md:7
  Evidence: `omitClaudeMd: true`, einziges Werkzeug Read (Screenshot).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: docs/architektur.md:410
  Evidence: Doku-Zeile nennt die drei Ausgenommenen und die vier ohne Lese-Schritt; deckt sich mit der Testtabelle.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_agents_omit_claude_md_831.py:165
  Evidence: test_ac2_projektregeln_section prüft CLAUDE.md, CLAUDE.local.md, lesen, Gerät, Simulator, commit, push im Abschnitt; Mutation D schlägt fehl.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/agents/analysis-challenger.md:14
  Evidence: `## Projektregeln` mit CLAUDE.md + CLAUDE.local.md, Geräte-Regel/Simulator, kein Commit/Push; nach Rollensatz, vor "Your Mission".
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/agents/bug-intake.md:18
  Evidence: Abschnitt vor "Input Contract", vollständig.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/agents/test-runner.md:16
  Evidence: Abschnitt vor "Deine Aufgabe", vollständig.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/agents/user-story-planner.md:18
  Evidence: Abschnitt vor "Zweck", vollständig.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/agents/developer-agent.md:17
  Evidence: bestehender Abschnitt (#831) um CLAUDE.local.md ergänzt.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/agents/implementation-validator.md:15
  Evidence: bestehender Abschnitt (#831) um CLAUDE.local.md ergänzt.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/agents/docs-updater.md:16
  Evidence: bestehender Abschnitt (#831) um CLAUDE.local.md ergänzt.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: modules/ios-swiftui/agents/implementation-validator.md:11
  Evidence: `omitClaudeMd: true` (Z. 6) + Abschnitt vor "iOS-Specific Test Execution"; setup.py kopiert Modul-Agenten unverändert über die Core-Datei (setup.py:553), Feld bleibt erhalten.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: modules/ios-swiftui/agents/test-runner.md:15
  Evidence: `omitClaudeMd: true` (Z. 10) + Abschnitt vor "Deine Aufgabe".
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_agents_omit_claude_md_831.py:182
  Evidence: test_ac3_core_frontmatter_fields / test_ac3_ios_frontmatter_fields grün für alle Core-, Generat- und ios-Dateien.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: .claude/agents/analysis-challenger.md:15
  Evidence: Generat wortgleich zur Quelle (sync --check Exit 0); Abschnitt außerhalb Codeblock; YAML mit name/model/tools.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: .claude/agents/bug-intake.md:19
  Evidence: wie oben (Generat).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: .claude/agents/test-runner.md:17
  Evidence: wie oben (Generat).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: .claude/agents/user-story-planner.md:19
  Evidence: wie oben (Generat).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: .claude/agents/developer-agent.md:18
  Evidence: wie oben (Generat).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: .claude/agents/implementation-validator.md:16
  Evidence: wie oben (Generat).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: .claude/agents/docs-updater.md:17
  Evidence: wie oben (Generat).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: .claude/agents/external-validator.md:9
  Evidence: Generat trägt omitClaudeMd: true wie die Quelle (grep), sync --check Exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: .claude/agents/fresh-eyes-inspector.md:8
  Evidence: wie oben.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: .claude/agents/spec-validator.md:10
  Evidence: wie oben.
  Status: CONFIRMED


### Runde 2
**Adversary:** Sachliche Vertretbarkeit je Agent, Lücken im Test, Regressionen.

1. Leitplanke #841: `developer-agent` schreibt Code in Konsumentenprojekten und trägt `omitClaudeMd: true`. Das stammt aus #831 (nicht aus diesem Diff) und ist genau der Prüfauftrag von #841 (`gh issue view 841`: "Würde der developer-agent bei einem neuen Cronjob/Script die Heartbeat-Pflicht oder den Resend-Versand verletzen?", Status OPEN). Die Spec #833 nimmt die drei #831-Agenten als gesetzt; kein neuer Verstoß durch #833 -> F001 (LOW, informativ).
2. Neu umgestellte Agenten: analysis-challenger (nur Read/Grep/Glob, schreibt nichts), bug-intake (Aufnahme, Duplikatsuche, Issue anlegen, kein Code), test-runner (Tests ausführen; Testbefehle stehen in der Projekt-CLAUDE.md, die per Lese-Schritt geladen wird), user-story-planner (Nutzerbedarf; Write/Edit nur für Story-Dokumente), spec-validator (Read/Glob/Grep, Formprüfung), fresh-eyes-inspector (nur Read), external-validator (Bash/WebFetch, Black-Box per curl, kein Gerätezugriff im Ablauf). Keiner entwirft Lösungen oder schreibt Code im Konsumentenprojekt -> mit #841 vereinbar. Restrisiko: analysis-challenger prüft eine Bug-Analyse samt Lösungsvorschlag und erkennt ohne Nutzer-CLAUDE.md eine Heartbeat-/Resend-Verletzung im Vorschlag nicht mehr; der Vorschlag selbst entsteht im ausgenommenen bug-investigator, der die Konventionen weiter kennt -> vertretbar, kein Befund.
3. ios-Agenten: Abdeckung nur über feste Listen; ein neuer ios-Agent ohne Entscheidung bleibt unentdeckt (Mutation E, 89 passed) -> F002 (LOW; AC-1 verlangt die Vollständigkeit ausdrücklich nur für `core/agents/`).
4. Installation: setup.py kopiert Core- und Modul-Agenten unverändert (setup.py:438, :553), das Modul überschreibt gleichnamige Core-Agenten. ios bug-investigator/feature-planner (ausgenommen) ersetzen ausgenommene Core-Agenten, ios test-runner/implementation-validator (umgestellt) ersetzen umgestellte -> konsistent. Der HA-implementation-validator ohne Frontmatter ersetzt in HA-Projekten den Core-Agenten: laut Spec Out of Scope, eigenes Issue.
5. Regressionen: agent-/sync-bezogene Tests (`test_agents_omit_claude_md_831`, `test_cloud_agents_577`, `test_agent_dispatch_drift_279`, `test_agent_spawn_gate_578`, `test_developer_agent_knapp_809`, `test_developer_agent_targeted_804`, `test_skills_sync`) -> `191 passed in 13.75s`. Gesamtsuite: siehe Verdict. pytest-xdist ist im System-Python nicht installiert, Lauf daher seriell.
6. DoD-Punkte CHANGELOG/Version sind im Diff noch nicht enthalten (Scope "In"); kein AC, Release-Schritt der Hauptsitzung -> Hinweis, kein Befund.

**Implementierer:** (nicht anwesend)

Finding:
  ID: F001
  Severity: LOW
  Category: spec_violation
  Code reference: core/agents/developer-agent.md:12
  Description: developer-agent (Code-Schreiber für Konsumentenprojekte) trägt omitClaudeMd: true seit #831; die Nutzer-CLAUDE.md mit Heartbeat-/Resend-/Secrets-Konventionen erreicht ihn nicht.
  Spec requirement: Leitplanke #841 — Code schreibende Agenten erst nach #841 umstellen.
  Conflict: Widerspricht dem Wortlaut der Leitplanke, ist aber vor #833 entschieden und in #841 (offen) ausdrücklich als Prüfauftrag erfasst; #833 ändert am Agenten nur die CLAUDE.local.md-Zeile.
  Evidence: `gh issue view 841` nennt developer-agent wörtlich; der Test führt ihn in OMIT_WITH_RULES.
  Remediation: Keine Änderung in #833; #841 abarbeiten (Konventionen gezielt zuführen) oder developer-agent bis dahin zurücknehmen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_agents_omit_claude_md_831.py:49
  Description: IOS_WITH_RULES/IOS_EXCLUDED sind feste Listen; kein Test verlangt, dass jede Datei in modules/ios-swiftui/agents entschieden ist.
  Spec requirement: AC-1 (Vollständigkeit nur für core/agents gefordert).
  Conflict: Ein neuer ios-Agent mit omitClaudeMd und ohne Projektregeln besteht den Test (Mutation E: 89 passed). Kein AC-Verstoß, aber Lücke gegenüber dem Ziel "jeder Agent einzeln entschieden".
  Evidence: Mutation E.
  Remediation: Parametrisierten Test über `IOS_DIR.glob("*.md")` ergänzen, der Zugehörigkeit zu IOS_WITH_RULES oder IOS_EXCLUDED verlangt.


## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

Gesamtsuite:
- Lauf 1 (System-Python, seriell): 2 failed, 4988 passed, 1 skipped. Ursache beider Fehler außerhalb des Diffs: `test_no_tmp_paths_in_instructions[core/agents/zz-neu.md]` sammelte meine Mutationsdatei A ein, die beim Ausführen schon gelöscht war; `test_arbeitszeit_628::test_fail_open_und_rueckfall` startet einen Unterprozess mit `/usr/bin/python3 -m pytest` -> "No module named pytest" (Umgebung, kein venv).
- Lauf 2 (venv mit pytest, pyyaml, pytest-xdist laut Projekt-CLAUDE.md, `-n 4`, ohne Mutationen): `4990 passed, 3 warnings in 459.28s`, 0 failed, 0 übersprungen.

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 4990 passed, 0 failed, 0 übersprungen (venv, -n 4)
Edge cases: 5 Mutationen; 4 vom Test erkannt, 1 Lücke außerhalb der AC (F002, LOW)
Regressions: keine (agent-/sync-Tests 191 passed, Gesamtsuite grün)
Checklist: 3/3 points proven
Hinweise: F001 (LOW, developer-agent vs. Leitplanke #841, Altentscheidung aus #831, in #841 offen erfasst), F002 (LOW, ios-Vollständigkeit nicht getestet).

## Geprüfte Dateien

- sha256:92583300d5b5cf07c431113d9f5f7c2aba540d230e63e78fd6eec6e4cede0530  .claude/agents/analysis-challenger.md
- sha256:e76ed84a501efca7cda1f59b4846b6177d29868e9ee851842e09ecbb31315d25  .claude/agents/bug-intake.md
- sha256:7476c92d22bb88bb89072a8e11a64e0883a8bed3a739f3560cdeb95d551d4a29  .claude/agents/developer-agent.md
- sha256:39ceeb4fc90f6a8adbe9c8cdf1547d75bd627ea30c2aefd8f87a3341fda88eaa  .claude/agents/docs-updater.md
- sha256:e43be8f281b8109bafdf44e0497f7ca0f085b32f65a44eb8868999923deb049d  .claude/agents/external-validator.md
- sha256:ab5a22dec44ce6a1f6ab4de18781818f8ea1e66b8b45d22c43b3141e5db11fce  .claude/agents/fresh-eyes-inspector.md
- sha256:95f5c7d16c8182242a16a1d048d4bad692105bdabc566c9265a2c9b32f006e4e  .claude/agents/implementation-validator.md
- sha256:a9af81937c56e315765a017fabf2ee0bd0bf3e7e2c474dd394b14c4e561a0374  .claude/agents/spec-validator.md
- sha256:a078ecfc6b75bccb9c44654e5b8832f274eae8532fb067de2eec9f1b391c0195  .claude/agents/test-runner.md
- sha256:d0b5f6663be45ea0b14ea57867743e3d3f62093432e7ceb8c8d77c6e20c09f7b  .claude/agents/user-story-planner.md
- sha256:5d2ea0cf55742db6fcd2d3ca9208e93f59d31d52f5bb9062df822be204394ce9  core/agents/analysis-challenger.md
- sha256:a68a7828a5219d5059fcf6a15cf2246491d7197736e06f373f3771b2fe8254b0  core/agents/bug-intake.md
- sha256:69200934deb7c95e51fc14d4e3d6f7051994a7e3a78874f96a9209fc59a89450  core/agents/developer-agent.md
- sha256:ee3ec5ef8b32a49db34668aba09d52a70e7b2816106c62d7749086fab0588049  core/agents/docs-updater.md
- sha256:6a4407e12562b5f7b6ac14ad4bed71a039c678bb5e60cad7caf3f02b4d5dc301  core/agents/external-validator.md
- sha256:c6ec6c90d18b64d96b3ab5e3c374da78bc5ba52eeaffc60aabe04ece05a113f3  core/agents/fresh-eyes-inspector.md
- sha256:5a307b79372f9b180369a7185d1f34db3aff890119258ce25c93c5b87e9c521d  core/agents/implementation-validator.md
- sha256:de47844710da82bdf7242018b668f7d6b1c55bf636fa7cf0ba8ea981d3a6d4d5  core/agents/spec-validator.md
- sha256:2c4e71e449ccad547742c1b68b8ab25e30a632aab3b21b1a1a3266b693a5c9c7  core/agents/test-runner.md
- sha256:40750735889f725c0bc9c75f4c16b842223c0a25d74f9eb675a7971b058d8ff9  core/agents/user-story-planner.md
- sha256:6dfc4f1e2a1a1d8e91717b622e518d30302797ac3e7b63238e3959fb53de5e28  docs/architektur.md
- sha256:69b4dc17f5d08a8003017b7ca9fac218e85027171477d913ea16afa89bb77a1a  modules/ios-swiftui/agents/implementation-validator.md
- sha256:785a1b898d196805c100c5a38cf56566d2a80dcdd26cf35529f00d8f60fc659c  modules/ios-swiftui/agents/test-runner.md
- sha256:ee9841a2467ea773f10c256804ca527a744f7bf041ffbeb7d62d0b3af9bce29c  tests/test_agents_omit_claude_md_831.py

## Prüfbasis

- base: 27a94aee1dacfe741ded009adee66f959d6f9e9f
- blob:371b9f317011728654d13501fc9ef0b6960d1c33  .claude/agents/analysis-challenger.md
- blob:1ccdf3b95e4d9fb8d323e80284c0e95aa4403a5b  .claude/agents/bug-intake.md
- blob:661878b98e7a7efee7bc31a82e7eb84d0ab20d3e  .claude/agents/developer-agent.md
- blob:e19aa45a1cbf38365f7cb40769067203711668c3  .claude/agents/docs-updater.md
- blob:993a6e20acb0b7144de9f2689751bf00b30dd2af  .claude/agents/external-validator.md
- blob:382e70baf4adb5806c67f6a339ac6da61ba51997  .claude/agents/fresh-eyes-inspector.md
- blob:e1b4c3fe0ecf2f9fc4f942c8aee6dd623cf4c91c  .claude/agents/implementation-validator.md
- blob:4ce53cc37f31ea16ac2f14428324237ae283689b  .claude/agents/spec-validator.md
- blob:17811aee016e4acfd6d703e784cc30db55052fce  .claude/agents/test-runner.md
- blob:b743dec0bb999106eac72b08be43fcdbb0cec3ad  .claude/agents/user-story-planner.md
- blob:fde790c3181e437daa9fd76ea6e218aa3cfc347e  core/agents/analysis-challenger.md
- blob:43223eb632bf50b83e23829e22bce7a7acab333f  core/agents/bug-intake.md
- blob:40dece81adeb5377fce4c91bec2cecee4cf4c8ce  core/agents/developer-agent.md
- blob:ba78e5b53c202a7a3552b41b681b676c871b532a  core/agents/docs-updater.md
- blob:822ba0a7a88f1c58bd7bc7ec054d0945a1b9b7ac  core/agents/external-validator.md
- blob:5ae114dd3d90c560ca9d65e9ca24850f66be9f4d  core/agents/fresh-eyes-inspector.md
- blob:9293b2ea8d44623934e0c4c2cb2d2838c4d881db  core/agents/implementation-validator.md
- blob:ff845c55ee5ce86caa7f7f85075324fb5f01340b  core/agents/spec-validator.md
- blob:b12a876231b6a4405fac5a98b4d0a0bae1190617  core/agents/test-runner.md
- blob:7eb332aee4103caa37d57c60818da42a1480784c  core/agents/user-story-planner.md
- blob:f6ca550766928d93bbf2a4aab8c7702e65f4b130  docs/architektur.md
- blob:9515dd0deda0d0143c492d7655696d4edd61fb5c  modules/ios-swiftui/agents/implementation-validator.md
- blob:039d4a112336c42053c4d25d724cf0123ab4e8e8  modules/ios-swiftui/agents/test-runner.md
- blob:aff41b05cababe1149b2684b6f45ba0d07289dc9  tests/test_agents_omit_claude_md_831.py
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  .claude/agents/analysis-challenger.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  .claude/agents/bug-intake.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  .claude/agents/developer-agent.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  .claude/agents/docs-updater.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  .claude/agents/external-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  .claude/agents/fresh-eyes-inspector.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  .claude/agents/implementation-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  .claude/agents/spec-validator.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  .claude/agents/test-runner.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  .claude/agents/user-story-planner.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  core/agents/analysis-challenger.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  core/agents/bug-intake.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  core/agents/developer-agent.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  core/agents/docs-updater.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  core/agents/external-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  core/agents/fresh-eyes-inspector.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  core/agents/implementation-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  core/agents/spec-validator.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  core/agents/test-runner.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  core/agents/user-story-planner.md
- fp:7cf54e8f823f328766f4ceb644dd8ebe82367f109af65b91f8da43b731e50254  docs/architektur.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  modules/ios-swiftui/agents/implementation-validator.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  modules/ios-swiftui/agents/test-runner.md
- fp:1e7e8be27ff343fe139829b2bde4e97a87014645a8fb05634980f42dd0a9d7c6  tests/test_agents_omit_claude_md_831.py

## Geprüfte Dateien

- sha256:92583300d5b5cf07c431113d9f5f7c2aba540d230e63e78fd6eec6e4cede0530  .claude/agents/analysis-challenger.md
- sha256:e76ed84a501efca7cda1f59b4846b6177d29868e9ee851842e09ecbb31315d25  .claude/agents/bug-intake.md
- sha256:7476c92d22bb88bb89072a8e11a64e0883a8bed3a739f3560cdeb95d551d4a29  .claude/agents/developer-agent.md
- sha256:39ceeb4fc90f6a8adbe9c8cdf1547d75bd627ea30c2aefd8f87a3341fda88eaa  .claude/agents/docs-updater.md
- sha256:e43be8f281b8109bafdf44e0497f7ca0f085b32f65a44eb8868999923deb049d  .claude/agents/external-validator.md
- sha256:ab5a22dec44ce6a1f6ab4de18781818f8ea1e66b8b45d22c43b3141e5db11fce  .claude/agents/fresh-eyes-inspector.md
- sha256:95f5c7d16c8182242a16a1d048d4bad692105bdabc566c9265a2c9b32f006e4e  .claude/agents/implementation-validator.md
- sha256:a9af81937c56e315765a017fabf2ee0bd0bf3e7e2c474dd394b14c4e561a0374  .claude/agents/spec-validator.md
- sha256:a078ecfc6b75bccb9c44654e5b8832f274eae8532fb067de2eec9f1b391c0195  .claude/agents/test-runner.md
- sha256:d0b5f6663be45ea0b14ea57867743e3d3f62093432e7ceb8c8d77c6e20c09f7b  .claude/agents/user-story-planner.md
- sha256:5d2ea0cf55742db6fcd2d3ca9208e93f59d31d52f5bb9062df822be204394ce9  core/agents/analysis-challenger.md
- sha256:a68a7828a5219d5059fcf6a15cf2246491d7197736e06f373f3771b2fe8254b0  core/agents/bug-intake.md
- sha256:69200934deb7c95e51fc14d4e3d6f7051994a7e3a78874f96a9209fc59a89450  core/agents/developer-agent.md
- sha256:ee3ec5ef8b32a49db34668aba09d52a70e7b2816106c62d7749086fab0588049  core/agents/docs-updater.md
- sha256:6a4407e12562b5f7b6ac14ad4bed71a039c678bb5e60cad7caf3f02b4d5dc301  core/agents/external-validator.md
- sha256:c6ec6c90d18b64d96b3ab5e3c374da78bc5ba52eeaffc60aabe04ece05a113f3  core/agents/fresh-eyes-inspector.md
- sha256:5a307b79372f9b180369a7185d1f34db3aff890119258ce25c93c5b87e9c521d  core/agents/implementation-validator.md
- sha256:de47844710da82bdf7242018b668f7d6b1c55bf636fa7cf0ba8ea981d3a6d4d5  core/agents/spec-validator.md
- sha256:2c4e71e449ccad547742c1b68b8ab25e30a632aab3b21b1a1a3266b693a5c9c7  core/agents/test-runner.md
- sha256:40750735889f725c0bc9c75f4c16b842223c0a25d74f9eb675a7971b058d8ff9  core/agents/user-story-planner.md
- sha256:6dfc4f1e2a1a1d8e91717b622e518d30302797ac3e7b63238e3959fb53de5e28  docs/architektur.md
- sha256:69b4dc17f5d08a8003017b7ca9fac218e85027171477d913ea16afa89bb77a1a  modules/ios-swiftui/agents/implementation-validator.md
- sha256:785a1b898d196805c100c5a38cf56566d2a80dcdd26cf35529f00d8f60fc659c  modules/ios-swiftui/agents/test-runner.md
- sha256:ee9841a2467ea773f10c256804ca527a744f7bf041ffbeb7d62d0b3af9bce29c  tests/test_agents_omit_claude_md_831.py

## Prüfbasis

- base: 27a94aee1dacfe741ded009adee66f959d6f9e9f
- blob:371b9f317011728654d13501fc9ef0b6960d1c33  .claude/agents/analysis-challenger.md
- blob:1ccdf3b95e4d9fb8d323e80284c0e95aa4403a5b  .claude/agents/bug-intake.md
- blob:661878b98e7a7efee7bc31a82e7eb84d0ab20d3e  .claude/agents/developer-agent.md
- blob:e19aa45a1cbf38365f7cb40769067203711668c3  .claude/agents/docs-updater.md
- blob:993a6e20acb0b7144de9f2689751bf00b30dd2af  .claude/agents/external-validator.md
- blob:382e70baf4adb5806c67f6a339ac6da61ba51997  .claude/agents/fresh-eyes-inspector.md
- blob:e1b4c3fe0ecf2f9fc4f942c8aee6dd623cf4c91c  .claude/agents/implementation-validator.md
- blob:4ce53cc37f31ea16ac2f14428324237ae283689b  .claude/agents/spec-validator.md
- blob:17811aee016e4acfd6d703e784cc30db55052fce  .claude/agents/test-runner.md
- blob:b743dec0bb999106eac72b08be43fcdbb0cec3ad  .claude/agents/user-story-planner.md
- blob:fde790c3181e437daa9fd76ea6e218aa3cfc347e  core/agents/analysis-challenger.md
- blob:43223eb632bf50b83e23829e22bce7a7acab333f  core/agents/bug-intake.md
- blob:40dece81adeb5377fce4c91bec2cecee4cf4c8ce  core/agents/developer-agent.md
- blob:ba78e5b53c202a7a3552b41b681b676c871b532a  core/agents/docs-updater.md
- blob:822ba0a7a88f1c58bd7bc7ec054d0945a1b9b7ac  core/agents/external-validator.md
- blob:5ae114dd3d90c560ca9d65e9ca24850f66be9f4d  core/agents/fresh-eyes-inspector.md
- blob:9293b2ea8d44623934e0c4c2cb2d2838c4d881db  core/agents/implementation-validator.md
- blob:ff845c55ee5ce86caa7f7f85075324fb5f01340b  core/agents/spec-validator.md
- blob:b12a876231b6a4405fac5a98b4d0a0bae1190617  core/agents/test-runner.md
- blob:7eb332aee4103caa37d57c60818da42a1480784c  core/agents/user-story-planner.md
- blob:f6ca550766928d93bbf2a4aab8c7702e65f4b130  docs/architektur.md
- blob:9515dd0deda0d0143c492d7655696d4edd61fb5c  modules/ios-swiftui/agents/implementation-validator.md
- blob:039d4a112336c42053c4d25d724cf0123ab4e8e8  modules/ios-swiftui/agents/test-runner.md
- blob:aff41b05cababe1149b2684b6f45ba0d07289dc9  tests/test_agents_omit_claude_md_831.py
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  .claude/agents/analysis-challenger.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  .claude/agents/bug-intake.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  .claude/agents/developer-agent.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  .claude/agents/docs-updater.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  .claude/agents/external-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  .claude/agents/fresh-eyes-inspector.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  .claude/agents/implementation-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  .claude/agents/spec-validator.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  .claude/agents/test-runner.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  .claude/agents/user-story-planner.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  core/agents/analysis-challenger.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  core/agents/bug-intake.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  core/agents/developer-agent.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  core/agents/docs-updater.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  core/agents/external-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  core/agents/fresh-eyes-inspector.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  core/agents/implementation-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  core/agents/spec-validator.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  core/agents/test-runner.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  core/agents/user-story-planner.md
- fp:7cf54e8f823f328766f4ceb644dd8ebe82367f109af65b91f8da43b731e50254  docs/architektur.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  modules/ios-swiftui/agents/implementation-validator.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  modules/ios-swiftui/agents/test-runner.md
- fp:1e7e8be27ff343fe139829b2bde4e97a87014645a8fb05634980f42dd0a9d7c6  tests/test_agents_omit_claude_md_831.py

## Geprüfte Dateien

- sha256:92583300d5b5cf07c431113d9f5f7c2aba540d230e63e78fd6eec6e4cede0530  .claude/agents/analysis-challenger.md
- sha256:e76ed84a501efca7cda1f59b4846b6177d29868e9ee851842e09ecbb31315d25  .claude/agents/bug-intake.md
- sha256:7476c92d22bb88bb89072a8e11a64e0883a8bed3a739f3560cdeb95d551d4a29  .claude/agents/developer-agent.md
- sha256:39ceeb4fc90f6a8adbe9c8cdf1547d75bd627ea30c2aefd8f87a3341fda88eaa  .claude/agents/docs-updater.md
- sha256:e43be8f281b8109bafdf44e0497f7ca0f085b32f65a44eb8868999923deb049d  .claude/agents/external-validator.md
- sha256:ab5a22dec44ce6a1f6ab4de18781818f8ea1e66b8b45d22c43b3141e5db11fce  .claude/agents/fresh-eyes-inspector.md
- sha256:95f5c7d16c8182242a16a1d048d4bad692105bdabc566c9265a2c9b32f006e4e  .claude/agents/implementation-validator.md
- sha256:a9af81937c56e315765a017fabf2ee0bd0bf3e7e2c474dd394b14c4e561a0374  .claude/agents/spec-validator.md
- sha256:a078ecfc6b75bccb9c44654e5b8832f274eae8532fb067de2eec9f1b391c0195  .claude/agents/test-runner.md
- sha256:d0b5f6663be45ea0b14ea57867743e3d3f62093432e7ceb8c8d77c6e20c09f7b  .claude/agents/user-story-planner.md
- sha256:5d2ea0cf55742db6fcd2d3ca9208e93f59d31d52f5bb9062df822be204394ce9  core/agents/analysis-challenger.md
- sha256:a68a7828a5219d5059fcf6a15cf2246491d7197736e06f373f3771b2fe8254b0  core/agents/bug-intake.md
- sha256:69200934deb7c95e51fc14d4e3d6f7051994a7e3a78874f96a9209fc59a89450  core/agents/developer-agent.md
- sha256:ee3ec5ef8b32a49db34668aba09d52a70e7b2816106c62d7749086fab0588049  core/agents/docs-updater.md
- sha256:6a4407e12562b5f7b6ac14ad4bed71a039c678bb5e60cad7caf3f02b4d5dc301  core/agents/external-validator.md
- sha256:c6ec6c90d18b64d96b3ab5e3c374da78bc5ba52eeaffc60aabe04ece05a113f3  core/agents/fresh-eyes-inspector.md
- sha256:5a307b79372f9b180369a7185d1f34db3aff890119258ce25c93c5b87e9c521d  core/agents/implementation-validator.md
- sha256:de47844710da82bdf7242018b668f7d6b1c55bf636fa7cf0ba8ea981d3a6d4d5  core/agents/spec-validator.md
- sha256:2c4e71e449ccad547742c1b68b8ab25e30a632aab3b21b1a1a3266b693a5c9c7  core/agents/test-runner.md
- sha256:40750735889f725c0bc9c75f4c16b842223c0a25d74f9eb675a7971b058d8ff9  core/agents/user-story-planner.md
- sha256:6dfc4f1e2a1a1d8e91717b622e518d30302797ac3e7b63238e3959fb53de5e28  docs/architektur.md
- sha256:69b4dc17f5d08a8003017b7ca9fac218e85027171477d913ea16afa89bb77a1a  modules/ios-swiftui/agents/implementation-validator.md
- sha256:785a1b898d196805c100c5a38cf56566d2a80dcdd26cf35529f00d8f60fc659c  modules/ios-swiftui/agents/test-runner.md
- sha256:ee9841a2467ea773f10c256804ca527a744f7bf041ffbeb7d62d0b3af9bce29c  tests/test_agents_omit_claude_md_831.py

## Prüfbasis

- base: 27a94aee1dacfe741ded009adee66f959d6f9e9f
- blob:371b9f317011728654d13501fc9ef0b6960d1c33  .claude/agents/analysis-challenger.md
- blob:1ccdf3b95e4d9fb8d323e80284c0e95aa4403a5b  .claude/agents/bug-intake.md
- blob:661878b98e7a7efee7bc31a82e7eb84d0ab20d3e  .claude/agents/developer-agent.md
- blob:e19aa45a1cbf38365f7cb40769067203711668c3  .claude/agents/docs-updater.md
- blob:993a6e20acb0b7144de9f2689751bf00b30dd2af  .claude/agents/external-validator.md
- blob:382e70baf4adb5806c67f6a339ac6da61ba51997  .claude/agents/fresh-eyes-inspector.md
- blob:e1b4c3fe0ecf2f9fc4f942c8aee6dd623cf4c91c  .claude/agents/implementation-validator.md
- blob:4ce53cc37f31ea16ac2f14428324237ae283689b  .claude/agents/spec-validator.md
- blob:17811aee016e4acfd6d703e784cc30db55052fce  .claude/agents/test-runner.md
- blob:b743dec0bb999106eac72b08be43fcdbb0cec3ad  .claude/agents/user-story-planner.md
- blob:fde790c3181e437daa9fd76ea6e218aa3cfc347e  core/agents/analysis-challenger.md
- blob:43223eb632bf50b83e23829e22bce7a7acab333f  core/agents/bug-intake.md
- blob:40dece81adeb5377fce4c91bec2cecee4cf4c8ce  core/agents/developer-agent.md
- blob:ba78e5b53c202a7a3552b41b681b676c871b532a  core/agents/docs-updater.md
- blob:822ba0a7a88f1c58bd7bc7ec054d0945a1b9b7ac  core/agents/external-validator.md
- blob:5ae114dd3d90c560ca9d65e9ca24850f66be9f4d  core/agents/fresh-eyes-inspector.md
- blob:9293b2ea8d44623934e0c4c2cb2d2838c4d881db  core/agents/implementation-validator.md
- blob:ff845c55ee5ce86caa7f7f85075324fb5f01340b  core/agents/spec-validator.md
- blob:b12a876231b6a4405fac5a98b4d0a0bae1190617  core/agents/test-runner.md
- blob:7eb332aee4103caa37d57c60818da42a1480784c  core/agents/user-story-planner.md
- blob:f6ca550766928d93bbf2a4aab8c7702e65f4b130  docs/architektur.md
- blob:9515dd0deda0d0143c492d7655696d4edd61fb5c  modules/ios-swiftui/agents/implementation-validator.md
- blob:039d4a112336c42053c4d25d724cf0123ab4e8e8  modules/ios-swiftui/agents/test-runner.md
- blob:aff41b05cababe1149b2684b6f45ba0d07289dc9  tests/test_agents_omit_claude_md_831.py
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  .claude/agents/analysis-challenger.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  .claude/agents/bug-intake.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  .claude/agents/developer-agent.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  .claude/agents/docs-updater.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  .claude/agents/external-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  .claude/agents/fresh-eyes-inspector.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  .claude/agents/implementation-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  .claude/agents/spec-validator.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  .claude/agents/test-runner.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  .claude/agents/user-story-planner.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  core/agents/analysis-challenger.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  core/agents/bug-intake.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  core/agents/developer-agent.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  core/agents/docs-updater.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  core/agents/external-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  core/agents/fresh-eyes-inspector.md
- fp:e43c6756a2ad1ecb25f4060d52d61f26791173b890803e8285567b0dae6beb57  core/agents/implementation-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  core/agents/spec-validator.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  core/agents/test-runner.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  core/agents/user-story-planner.md
- fp:7cf54e8f823f328766f4ceb644dd8ebe82367f109af65b91f8da43b731e50254  docs/architektur.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  modules/ios-swiftui/agents/implementation-validator.md
- fp:bb2b3835bbac49dec585cae9dd542e2132bc434eedee305892e7eec3df19ff84  modules/ios-swiftui/agents/test-runner.md
- fp:1e7e8be27ff343fe139829b2bde4e97a87014645a8fb05634980f42dd0a9d7c6  tests/test_agents_omit_claude_md_831.py
