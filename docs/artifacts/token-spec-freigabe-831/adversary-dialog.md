# Adversary Dialog — token-spec-freigabe-831
Spec: docs/specs/fast/token-spec-freigabe-831.md
Datum: 2026-12-08 17:20

## Checkliste
- [x] AC-1: Die vier Agenten (Quelle und Generat) tragen `omitClaudeMd: true` im Frontmatter; das Frontmatter bleibt gültiges YAML mit `name`, `model`, `tools`.
- [x] AC-2: `developer-agent`, `implementation-validator`, `docs-updater` nennen den Lese-Schritt für die Projekt-`CLAUDE.md`, die Geräte-Regel und das Commit-Verbot.
- [x] AC-3: Im echten Lauf enthält das Transcript eines so gestarteten Agenten kein `instructions`-Attachment; seine erste Nachricht hat höchstens 15 Tsd. Tokens cache_create (bisher ≈30 Tsd. je po-briefer/docs-updater). (Hier nur Feldname/Loader geprüft; echter Lauf im Validate-Schritt.)

## Dialog

### Runde 1
**Adversary:** AC-1/AC-2 angegriffen. Alle 8 Frontmatter (Quelle + Generat) mit yaml.safe_load geparst: omitClaudeMd ist bool True, name/model/tools vorhanden; model und tools je Agent identisch zur Basis (git diff ec2dcafb..HEAD -- core/agents .claude/agents: nur Zusatzzeilen, 0 entfernte Zeilen; 7/7/7/1 Zeilen je Datei). Abschnitt „Projektregeln“ in developer-agent, implementation-validator, docs-updater nennt Projekt-CLAUDE.md lesen, Geräte-Regel (nur Simulator), kein Commit/Push; keine widersprechende Anweisung im restlichen Körper (grep commit/push/CLAUDE.md). po-briefer ohne Lese-Schritt, wie Spec. `sync_cloud_agents.py --check`: synchron (14 Agenten). Keine Hooks geändert (git show --stat HEAD).
**Implementierer:** Gezielte Tests (18 Dateien, -n 4): 255 passed. test_agents_omit_claude_md_831.py prüft AC-1/AC-2 für Quelle und Generat.

### Runde 2
**Adversary:** AC-3-Vorbedingung und Loader-Regressionen angegriffen. (a) Feldname: Claude-Code-Binary 2.1.332 enthält im Agent-Frontmatter-Schema `omitClaudeMd:M().optional().describe("Run this agent without the user, project and local CLAUDE.md instruction files when it runs as a subagent; ...")` und den Übertrag `...T?.omitClaudeMd&&{omitClaudeMd:!0}` beim Laden aus projectSettings — Schreibweise korrekt, Wert bool. (b) Repo-Loader: scripts/sync_cloud_agents.py (render_agent kopiert Frontmatter unverändert, keine Feldprüfung), setup.py (shutil.copy), release_check.py (ruft sync check), tests/test_cloud_agents_577.py `_frontmatter` (Zeilenparser, unbekannte Schlüssel werden nur mitgelesen), agent_spawn_gate.py (liest keine Agentendateien) — keiner lehnt unbekannte Felder ab. (c) Version: release_check.py --no-tests: Version/README/CLAUDE.md/Tag/Skills/Cloud-Agenten OK (Branch/Arbeitsbaum/Abgleich FAIL nur wegen Worktree-Zustand); kein „4.48.9“ mehr außerhalb CHANGELOG/docs; 19 Fußzeilen auf 4.48.12. (d) Randfall: Modul-Varianten modules/ios-swiftui/agents/implementation-validator.md und modules/home-assistant/agents/implementation-validator.md tragen kein omitClaudeMd — laut Scope (Quelle core/agents) ausgeklammert, keine Regression (Verhalten wie bisher). Fallback `general-purpose` in core/commands/30-write-spec.md:29 lädt CLAUDE.md weiter — ebenfalls Verhalten wie bisher.
**Implementierer:** Volle Suite (-n 4): 4910 passed, 6 skipped, 0 failed (docs/artifacts/token-spec-freigabe-831/test-run-output.txt).

## Befunde

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/agents/developer-agent.md:17
  Description: Abschnitt „Projektregeln“ nennt nur die Projekt-CLAUDE.md; omitClaudeMd entfernt laut Claude-Code-Schema auch die lokale CLAUDE.local.md, auf die der Lese-Schritt nicht hinweist.
  Spec requirement: AC-2 — Lese-Schritt für die Projekt-CLAUDE.md
  Conflict: Kein Spec-Verstoß; Projekte mit CLAUDE.local.md verlieren deren Regeln für die Teilagenten stillschweigend.
  Remediation: Optional Satz ergänzen „falls vorhanden auch CLAUDE.local.md“ (Folge-Issue).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: modules/ios-swiftui/agents/implementation-validator.md:1
  Description: Modul-Variante des implementation-validator (setup.py kopiert Modul-Agenten über core) trägt kein omitClaudeMd; gleiches für modules/home-assistant.
  Spec requirement: Scope — In: Quelle core/agents, Generat .claude/agents
  Conflict: Kein Verstoß (außerhalb Scope); iOS-Projekte, in denen die Geräte-Regel am wichtigsten ist, bekommen die Einsparung nicht, verhalten sich aber wie bisher.
  Remediation: Bei der Nachmessung als Folge-Issue unter Epic #734 erfassen.

## Bestätigungen

Confirmation:
  AC: AC-1
  Code reference: core/agents/developer-agent.md:12
  Evidence: omitClaudeMd: true; yaml.safe_load -> True, model opus, tools unverändert
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/agents/implementation-validator.md:10
  Evidence: omitClaudeMd: true; model sonnet, tools Read/Grep/Glob/Bash unverändert
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/agents/po-briefer.md:10
  Evidence: omitClaudeMd: true; kein Lese-Schritt (wie Spec)
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/agents/docs-updater.md:11
  Evidence: omitClaudeMd: true; model sonnet, tools unverändert
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: .claude/agents/developer-agent.md:12
  Evidence: Generat identisch zur Quelle plus Markerzeile; sync_cloud_agents.py --check grün
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: .claude/agents/implementation-validator.md:10
  Evidence: Generat trägt omitClaudeMd: true
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: .claude/agents/po-briefer.md:10
  Evidence: Generat trägt omitClaudeMd: true
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: .claude/agents/docs-updater.md:11
  Evidence: Generat trägt omitClaudeMd: true
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/agents/implementation-validator.md:15
  Evidence: Abschnitt Projektregeln: CLAUDE.md lesen, nur Simulator, kein Commit/Push; ebenso developer-agent.md:17, docs-updater.md:16 und Generate
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/agents/docs-updater.md:16
  Evidence: Abschnitt Projektregeln mit allen drei Regeln
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_agents_omit_claude_md_831.py:63
  Evidence: test_ac2_projektregeln_section prüft Quelle und Generat; 14 Fälle grün
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: scripts/sync_cloud_agents.py:54
  Evidence: render_agent übernimmt Frontmatter unverändert, keine Feldprüfung; Feld `omitClaudeMd` (bool) im Agent-Schema von Claude Code 2.1.332 vorhanden. Echter Lauf steht im Validate-Schritt aus.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 4910 passed, 0 failed, 6 übersprungen
Edge cases: geprüft, zwei LOW-Hinweise außerhalb Scope (F001, F002)
Regressions: keine
Checklist: 3/3 (AC-3 nur Feldname/Loader; echter Lauf im Validate-Schritt)

## Geprüfte Dateien

- sha256:31c5c43a518141af67f522a8e113e70c534f3b967a476b59e619c8b6d1b47351  .claude/agents/developer-agent.md
- sha256:e098c73539ace67e0c6c61b2789dce6ccfcc3c8483ea93a998c4fcc7ef38e6c7  .claude/agents/docs-updater.md
- sha256:aff0bf5da545b59b1defe6546a0c1bf4af19d69371831f7dd7f445ea30140b19  .claude/agents/implementation-validator.md
- sha256:2e758ce135f236173c26ea1ee133475a05f3ca68947fb7b9c64e2a936ef3e1d2  .claude/agents/po-briefer.md
- sha256:f387379b4e21d9201cd71d7bf3fc6ddb53703d474b7e870328107ce40d6c9bf0  core/agents/developer-agent.md
- sha256:e1861b40b3cf0c4342573be4fc5bf8c3aa79df96d2e3dd88da6fe6d09f81e7fc  core/agents/docs-updater.md
- sha256:80da588cb98d9beeb895503e660086771191a0b77a26fea53417e59ab73d1611  core/agents/implementation-validator.md
- sha256:270d5fc684094e1cd69fc370679e3670d01102c064b62720c54551b0c8533838  core/agents/po-briefer.md
- sha256:66ea0006e5e882fd2f546fdaab7068ce3cead5df2501df5607e37116db6fd83d  modules/ios-swiftui/agents/implementation-validator.md
- sha256:d6a032117895a5716d135cec241591e97ecc9398d173af2a888de5bc205bd0c6  scripts/sync_cloud_agents.py
- sha256:7f27148476ba2110a23a43be1e1d99b995f58e03d03dffc531be6fc609ab92ae  tests/test_agents_omit_claude_md_831.py

## Prüfbasis

- base: ec2dcafbbf2f3471ad55af2837fae523bc344937
- blob:8aa13814362a76e57bd33708eb32ceb3afe9680c  .claude/agents/developer-agent.md
- blob:65366fa38dedbad15e3becf53620b52fb98efcc3  .claude/agents/docs-updater.md
- blob:ac037b498f5159dd04af94b24a014dd8fa0d9ac5  .claude/agents/implementation-validator.md
- blob:cf7bc48ee8d6e0cf91f533e54d4e55f32b7c9a41  .claude/agents/po-briefer.md
- blob:f43a8c9612ddf32474faa2a62b55dade1bbcca2a  core/agents/developer-agent.md
- blob:060907695632d6b32e6c92f936b51738be9d62e4  core/agents/docs-updater.md
- blob:a2fa7947c6c6c512b0cc1b0f7499d34c4fdcb82a  core/agents/implementation-validator.md
- blob:f8ce42b1832de069755d2e36b3036f0ca6c9a879  core/agents/po-briefer.md
- blob:c6b1597509a760263f2653fde5716edcda2a17d1  modules/ios-swiftui/agents/implementation-validator.md
- blob:4c39837c2b6c7d362ff15f7892c2b9c9c30ce579  scripts/sync_cloud_agents.py
- blob:d39412d70e64879af4b6524a473713c6da907ca0  tests/test_agents_omit_claude_md_831.py
- fp:231ada0486c34a999bd16575561719b12d42c9fdd2c7870a43d40185dfa82d9e  .claude/agents/developer-agent.md
- fp:231ada0486c34a999bd16575561719b12d42c9fdd2c7870a43d40185dfa82d9e  .claude/agents/docs-updater.md
- fp:231ada0486c34a999bd16575561719b12d42c9fdd2c7870a43d40185dfa82d9e  .claude/agents/implementation-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  .claude/agents/po-briefer.md
- fp:231ada0486c34a999bd16575561719b12d42c9fdd2c7870a43d40185dfa82d9e  core/agents/developer-agent.md
- fp:231ada0486c34a999bd16575561719b12d42c9fdd2c7870a43d40185dfa82d9e  core/agents/docs-updater.md
- fp:231ada0486c34a999bd16575561719b12d42c9fdd2c7870a43d40185dfa82d9e  core/agents/implementation-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  core/agents/po-briefer.md
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  modules/ios-swiftui/agents/implementation-validator.md
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  scripts/sync_cloud_agents.py
- fp:e9b077678a43b92c10e7b859f348c73aac148bf14c1a2c67dde0e051de57422b  tests/test_agents_omit_claude_md_831.py

## Geprüfte Dateien

- sha256:31c5c43a518141af67f522a8e113e70c534f3b967a476b59e619c8b6d1b47351  .claude/agents/developer-agent.md
- sha256:e098c73539ace67e0c6c61b2789dce6ccfcc3c8483ea93a998c4fcc7ef38e6c7  .claude/agents/docs-updater.md
- sha256:aff0bf5da545b59b1defe6546a0c1bf4af19d69371831f7dd7f445ea30140b19  .claude/agents/implementation-validator.md
- sha256:2e758ce135f236173c26ea1ee133475a05f3ca68947fb7b9c64e2a936ef3e1d2  .claude/agents/po-briefer.md
- sha256:f387379b4e21d9201cd71d7bf3fc6ddb53703d474b7e870328107ce40d6c9bf0  core/agents/developer-agent.md
- sha256:e1861b40b3cf0c4342573be4fc5bf8c3aa79df96d2e3dd88da6fe6d09f81e7fc  core/agents/docs-updater.md
- sha256:80da588cb98d9beeb895503e660086771191a0b77a26fea53417e59ab73d1611  core/agents/implementation-validator.md
- sha256:270d5fc684094e1cd69fc370679e3670d01102c064b62720c54551b0c8533838  core/agents/po-briefer.md
- sha256:66ea0006e5e882fd2f546fdaab7068ce3cead5df2501df5607e37116db6fd83d  modules/ios-swiftui/agents/implementation-validator.md
- sha256:d6a032117895a5716d135cec241591e97ecc9398d173af2a888de5bc205bd0c6  scripts/sync_cloud_agents.py
- sha256:7f27148476ba2110a23a43be1e1d99b995f58e03d03dffc531be6fc609ab92ae  tests/test_agents_omit_claude_md_831.py

## Prüfbasis

- base: ec2dcafbbf2f3471ad55af2837fae523bc344937
- blob:8aa13814362a76e57bd33708eb32ceb3afe9680c  .claude/agents/developer-agent.md
- blob:65366fa38dedbad15e3becf53620b52fb98efcc3  .claude/agents/docs-updater.md
- blob:ac037b498f5159dd04af94b24a014dd8fa0d9ac5  .claude/agents/implementation-validator.md
- blob:cf7bc48ee8d6e0cf91f533e54d4e55f32b7c9a41  .claude/agents/po-briefer.md
- blob:f43a8c9612ddf32474faa2a62b55dade1bbcca2a  core/agents/developer-agent.md
- blob:060907695632d6b32e6c92f936b51738be9d62e4  core/agents/docs-updater.md
- blob:a2fa7947c6c6c512b0cc1b0f7499d34c4fdcb82a  core/agents/implementation-validator.md
- blob:f8ce42b1832de069755d2e36b3036f0ca6c9a879  core/agents/po-briefer.md
- blob:c6b1597509a760263f2653fde5716edcda2a17d1  modules/ios-swiftui/agents/implementation-validator.md
- blob:4c39837c2b6c7d362ff15f7892c2b9c9c30ce579  scripts/sync_cloud_agents.py
- blob:d39412d70e64879af4b6524a473713c6da907ca0  tests/test_agents_omit_claude_md_831.py
- fp:231ada0486c34a999bd16575561719b12d42c9fdd2c7870a43d40185dfa82d9e  .claude/agents/developer-agent.md
- fp:231ada0486c34a999bd16575561719b12d42c9fdd2c7870a43d40185dfa82d9e  .claude/agents/docs-updater.md
- fp:231ada0486c34a999bd16575561719b12d42c9fdd2c7870a43d40185dfa82d9e  .claude/agents/implementation-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  .claude/agents/po-briefer.md
- fp:231ada0486c34a999bd16575561719b12d42c9fdd2c7870a43d40185dfa82d9e  core/agents/developer-agent.md
- fp:231ada0486c34a999bd16575561719b12d42c9fdd2c7870a43d40185dfa82d9e  core/agents/docs-updater.md
- fp:231ada0486c34a999bd16575561719b12d42c9fdd2c7870a43d40185dfa82d9e  core/agents/implementation-validator.md
- fp:3b8e78ebc00a4f2f3407d4da6828603b251db77fe91ba26d3cd10899b83e0722  core/agents/po-briefer.md
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  modules/ios-swiftui/agents/implementation-validator.md
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  scripts/sync_cloud_agents.py
- fp:e9b077678a43b92c10e7b859f348c73aac148bf14c1a2c67dde0e051de57422b  tests/test_agents_omit_claude_md_831.py
