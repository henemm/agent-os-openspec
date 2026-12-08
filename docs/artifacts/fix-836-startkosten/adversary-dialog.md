# Adversary Dialog — fix-836-startkosten
Spec: docs/specs/fast/fix-836-startkosten.md
Datum: 2026-12-08 17:52

## Checkliste
- [x] **Input:** Agentendatei aus `core/agents/`
- [x] **Output:** Kopie in `.claude/agents/` mit Kurzbeschreibung, sonst identisch
- [x] **Side effects:** keine; Konsumenten bekommen die Kürzung beim nächsten `setup.py`-Lauf
- [x] **AC-1:** Given eine Quelle mit einzeiliger `description` / When `render_agent` sie kopiert / Then trägt die Kopie `description: Cloud-Kopie von agent-os-openspec:<name>` und ist sonst identisch zur Quelle (bis auf den Marker).
- [x] **AC-2:** Given eine Quelle mit mehrzeiliger `description` (Blockstil oder Folgezeilen) / When kopiert / Then bleibt keine Zeile der alten Beschreibung übrig.
- [x] **AC-3:** Given eine Quelle ohne `name:` / When kopiert / Then wird der Dateiname als Name verwendet.
- [x] **AC-4:** Given das Repo nach dem Sync / When `sync_cloud_agents.py --check` und `release_check.py` laufen / Then melden beide „synchron“ und die Testsuite ist grün.

## Dialog

### Runde 1
**Adversary:** Code gelesen (`scripts/sync_cloud_agents.py`, `setup.py`, beide Testdateien, Generat-Diff). Gezielte Tests: `pytest -q tests/test_cloud_agents_836.py tests/test_cloud_agents_577.py tests/test_claude_md_slim_580.py` → 28 passed (Ausgabe: `docs/artifacts/fix-836-startkosten/adversary-targeted.txt`). `sync_cloud_agents.py --check` → rc=0 „synchron (14 Agenten)“. Erneuter Sync → „unveraendert“, danach `--check` erneut rc=0 (idempotent). `release_check.check_cloud_agents()` → `(True, 'Cloud-Agenten synchron mit core/agents (14 Agenten)')`. Generat-Diff: je Agent genau eine Zeile (`description:`) geändert. Volle Suite laut Orchestrator grün (release_check: 4922 passed), hier nicht wiederholt.
Aufrufer von `render_agent`: `plan()` (übergibt `src.stem`), `setup.py:1056` (übergibt `src.stem`), Tests ohne Name (Quellen haben `name:`, also gleiche Ausgabe). `release_check.py` nutzt nur `check()`.
**Implementierer:** (Kontext-isoliert; Beweise oben aus eigener Prüfung.)

### Runde 2
**Adversary:** Gezielte Angriffe auf `render_agent(text, "stem")`, Ergebnis per `yaml.safe_load` geprüft (Skript: scratchpad `cases.py`):
- description mit Doppelpunkt und Anführungszeichen (`"x: y z"`, `'it''s'`) → ersetzt, YAML gültig.
- description als letzte Frontmatter-Zeile mit `>`-Block → Block vollständig entfernt, schließendes `---` intakt.
- CRLF mit `|`-Block und Leerzeile → ersetzt, Zeilenende `\r\n` erhalten, YAML gültig.
- `name:   spaced-name   ` / `name: "q"` → Name getrimmt bzw. ohne Quotes.
- Datei ohne description → Frontmatter unverändert.
- `description:` leer mit eingerückter Folgezeile → vollständig ersetzt.
- `name: fake` innerhalb des description-Blocks → wird ignoriert (eingerückt), `name: real` gewinnt.
- verschachteltes `meta:\n  description: keep` → bleibt, nur Top-Level ersetzt.
- schließendes `---` ohne Zeilenende → korrekt ergänzt.
- `name: a # comment` → Kurztext enthält `# comment`, YAML wertet es als Kommentar → Ergebnis korrekt.
- Quelle ohne `name:` → `Cloud-Kopie von agent-os-openspec:stem`.
- Konsumenten-Pfad: alte markierte Kopie (volle description + Marker) → `plan()` liefert Schreibauftrag mit Kurztext; nach Schreiben leerer Plan (idempotent).
Auffälligkeiten (nicht blockierend):
- Leerzeilen direkt nach einer einzeiligen description im Frontmatter werden mit entfernt (Folgezeilen-Regel `not fm[index].strip()`). Semantisch folgenlos; in den 14 echten Quellen gibt es keine Leerzeile im Frontmatter (awk-Prüfung). → F001 LOW.
- `name: a: b` erzeugt ungültiges YAML — die Quelle ist dann selbst ungültig; kein Befund.
**Implementierer:** (Kontext-isoliert.)

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: scripts/sync_cloud_agents.py:92
  Description: Die Folgezeilen-Schleife überspringt auch Leerzeilen hinter einer einzeiligen description; eine Leerzeile im Frontmatter direkt nach `description: x` fehlt in der Kopie.
  Spec requirement: AC-1 — Kopie „sonst identisch zur Quelle (bis auf den Marker)“.
  Conflict: Rein textuell nicht identisch, semantisch (YAML) identisch; tritt bei keiner der 14 Quellen auf, und der Vergleich in tests/test_cloud_agents_577.py `_without_description` hat dieselbe Regel, würde es also nicht bemerken.
  Remediation: Optional — abschließende Leerzeilen nur verwerfen, wenn danach noch eine eingerückte Folgezeile kommt. Kein Merge-Blocker.

## Confirmations

Confirmation:
  AC: Input
  Code reference: scripts/sync_cloud_agents.py:142
  Evidence: `plan()` liest nur `core/agents/*.md` als Quellen; Generat-Diff betrifft genau die 14 Agenten.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: .claude/agents/po-briefer.md:3
  Evidence: Kopie trägt `description: Cloud-Kopie von agent-os-openspec:po-briefer`; Diff je Datei nur diese Zeile; test_repo_copies_shortened_rest_identical vergleicht Frontmatter ohne description und Body.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: setup.py:1056
  Evidence: Konsumenten-Adoption übergibt `src.stem`; `_cloud_agent_plan` nutzt `plan()`; eine alte markierte Kopie wird per `scripts/sync_cloud_agents.py:166` als abweichend erkannt und neu geschrieben (Probe: Schreibauftrag mit Kurztext, danach leerer Plan). Keine sonstigen Konsumenten von `render_agent`.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: scripts/sync_cloud_agents.py:90
  Evidence: Ersetzt die Top-Level-description-Zeile, Zeilenende erhalten; tests/test_cloud_agents_836.py:36 prüft Frontmatter vollständig per YAML und Body inkl. Marker; Proben mit Doppelpunkt/Quotes/CRLF gültig.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: scripts/sync_cloud_agents.py:92
  Evidence: Eingerückte und leere Folgezeilen werden übersprungen; tests/test_cloud_agents_836.py:47 (|, >, >-, |+) und :58 (Folgezeilen); Probe description als letzte Zeile und leerer Wert mit Folgezeile.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: scripts/sync_cloud_agents.py:78
  Evidence: `_fm_value(fm, "name") or name`, `plan()` übergibt `src.stem` (scripts/sync_cloud_agents.py:148); tests/test_cloud_agents_836.py:66.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: tests/test_cloud_agents_577.py:115
  Evidence: `--check` rc=0 „synchron“ (vor und nach erneutem Sync), `release_check.check_cloud_agents()` True; gezielte Tests 28 passed; volle Suite laut release_check 4922 passed. Angepasster Vergleich in tests/test_cloud_agents_577.py prüft zusätzlich, dass die description gekürzt ist.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 28 passed, 0 failed, 0 übersprungen (gezielt); volle Suite 4922 passed (release_check, Orchestrator)
Edge cases: 17 Proben geprüft, keine gebrochen (F001 LOW, nicht blockierend)
Regressions: keine gefunden
Checklist: 7/7 points proven

## Geprüfte Dateien

- sha256:72cca6fe4cc3a151e9e376f1e9f6041b093de38ef14bb6cb3c152bbba64a9d37  .claude/agents/po-briefer.md
- sha256:f3d6072e9d8b00162ee1b6a704d5c9da61baa7999cf7d14426fe4193076b560a  scripts/sync_cloud_agents.py
- sha256:389204c537cf6a8b6f85dbf909d2c74cd9c8330a7a752231c290ccf9333bbe7c  setup.py
- sha256:4176bb16897723737f93539a3caa0cd99b8aed34915e0ad7a4c1b853b94c3bbb  tests/test_cloud_agents_577.py

## Prüfbasis

- base: 88e456a7bc6cec3b7fa53004f7a9f5296d09ccef
- blob:d3ce8788b4671106fe664e023b6d3e5c788f970b  .claude/agents/po-briefer.md
- blob:730df773678f04a8cff8ab44e66345cc99b0881a  scripts/sync_cloud_agents.py
- blob:c59ede1c9708406d7efca3e38dc9e5bcf4b42aa5  setup.py
- blob:1ac1d41c22909dcc8cac581b93a559cf46f84111  tests/test_cloud_agents_577.py
- fp:2ee77d486afb5f617ef2843d704e647fc660298dc072042851e164d4bee038a4  .claude/agents/po-briefer.md
- fp:efcbb886636993094cb634f7641c065c57f1d4fdab01848f2e51075c7fe2ea8e  scripts/sync_cloud_agents.py
- fp:6accc5eb4a465341ab0e924f2e7425c8e8c958b0013312629443375af7e60b20  setup.py
- fp:766d511cc52a3e9cb9fd6621c3ea779ae459a49d6e4de1330848b8eb8f25c24a  tests/test_cloud_agents_577.py

## Geprüfte Dateien

- sha256:72cca6fe4cc3a151e9e376f1e9f6041b093de38ef14bb6cb3c152bbba64a9d37  .claude/agents/po-briefer.md
- sha256:f3d6072e9d8b00162ee1b6a704d5c9da61baa7999cf7d14426fe4193076b560a  scripts/sync_cloud_agents.py
- sha256:389204c537cf6a8b6f85dbf909d2c74cd9c8330a7a752231c290ccf9333bbe7c  setup.py
- sha256:4176bb16897723737f93539a3caa0cd99b8aed34915e0ad7a4c1b853b94c3bbb  tests/test_cloud_agents_577.py

## Prüfbasis

- base: 88e456a7bc6cec3b7fa53004f7a9f5296d09ccef
- blob:d3ce8788b4671106fe664e023b6d3e5c788f970b  .claude/agents/po-briefer.md
- blob:730df773678f04a8cff8ab44e66345cc99b0881a  scripts/sync_cloud_agents.py
- blob:c59ede1c9708406d7efca3e38dc9e5bcf4b42aa5  setup.py
- blob:1ac1d41c22909dcc8cac581b93a559cf46f84111  tests/test_cloud_agents_577.py
- fp:2ee77d486afb5f617ef2843d704e647fc660298dc072042851e164d4bee038a4  .claude/agents/po-briefer.md
- fp:efcbb886636993094cb634f7641c065c57f1d4fdab01848f2e51075c7fe2ea8e  scripts/sync_cloud_agents.py
- fp:6accc5eb4a465341ab0e924f2e7425c8e8c958b0013312629443375af7e60b20  setup.py
- fp:766d511cc52a3e9cb9fd6621c3ea779ae459a49d6e4de1330848b8eb8f25c24a  tests/test_cloud_agents_577.py
