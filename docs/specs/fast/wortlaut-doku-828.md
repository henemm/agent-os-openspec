# Mini-Spec: wortlaut-doku-828 (Issue #828)

13 Testfunktionen in 8 Dateien prüfen Prosa-Wortlaut in CLAUDE.md, Befehlstexten,
Hintergrund-Doku, README und config.yaml-Kommentaren (Abschnittsüberschriften, ganze Sätze,
Verbotswörter) und brechen bei harmlosen Umformulierungen. Folge aus #817 (Kategorie C der
Bestandsliste `docs/tests/wortlaut-inventar-817.md`), Teil von Epic #734. Die Entscheidung je
Test übernimmt diese Spec aus der Spalte „Vorschlag“ der Bestandsliste (Vorbild #823–#826).
#827 läuft parallel an anderen Testdateien (keine Überschneidung).

## Scope

- In: die 13 Testfunktionen aus Issue #828, Begründungen der Streichungen in
  `docs/artifacts/wortlaut-doku-828/streichungen.md`, CHANGELOG, Patch-Version.
- Out: übrige Kategorie-C-Tests (#827 und andere), jeder Hook-, Befehls-, Agenten-, Doku-,
  README- oder Konfigurationstext.

## Was ändert sich

Regel (aus #817): Wortlaut bleibt nur, wenn er (a) wörtlich beim PO ankommt oder (b) von
Code gelesen wird. Schnittstellen hier: Pfade, Skript- und Funktionsnamen, Issue-Marker
(`#165`), Versionszeile `**Version**:`, Schalter (`--cloud-gates`, `--retry`), Env-Namen,
YAML-Schlüssel, `workflow.py chain <skill>`, `endstate <name>`, `sync_skills.py --check`,
Querverweise `/<befehl>` Step <X>.

- **test_claude_md_slim_580.py**
  - `test_architektur_has_moved_sections`: gestrichen (AC #580 erfüllt; Existenz und Verweis
    von `docs/architektur.md` sichert `test_claude_md_links_architektur`).
  - `test_claude_md_keeps_core_rules`: behält nur die Überschrift „Rollen und Zusammenarbeit“
    (Kommentar `# Wortlaut bewusst festgeschrieben (#817)`: PO verlangt den Abschnitt
    wortgleich in jedem Repo); übrige Überschriften, „cwd-relativ“ und „override“ fallen weg;
    Tokens `**Version**: x.y.z`, `#165`, `core/hooks/`, `core/agents/`, `skills/`,
    `sync_skills.py` bleiben.
  - `test_reference_facts_still_documented`: Prosa-Marker und die `| **Haiku**`-Zeile fallen
    weg; Funktionsnamen in der `hook_utils.py`-Zeile, `scripts/sync_cloud_agents.py`,
    `.claude/agents/` bleiben.
- **test_commands_slim_677.py / test_commands_slim_678.py** `test_anchor_headings_kept`:
  beide ersetzt durch einen gemeinsamen generischen Querverweis-Test (in 677, 678-Funktion
  gestrichen): jeder Verweis der Form `/<befehl>` Step <X> in `core/commands/`, `core/agents/`
  und `docs/befehle/` löst auf eine Überschrift `Step <X>` bzw. `<X>.` in
  `core/commands/<befehl>.md` auf; mindestens ein Verweis wird gefunden. Feste
  Überschriftenlisten, „b) Fachlicher Befund“ und die Reihenfolge Bug-Abschnitt/Score
  entfallen (kein Verweis zeigt darauf).
- **test_commands_slim_740.py**
  - `test_background_link_and_moved_text`: Verweis `docs/befehle/<name>.md` im Befehl plus
    Existenz der Doku bleibt; MOVED-Sätze fallen weg (AC #740 erfüllt).
  - `test_scaffold_removed_summary_kept`: nur noch `workflow.py chain <nächster>` je Phase;
    SCAFFOLD-Verbote und Überschriften-Pflicht fallen weg.
  - `test_skills_and_aliases_in_sync`: Sync-Check und Alias-Gleichheit bleiben; SCAFFOLD-Teil
    fällt weg.
- **test_marker_slim_679.py** `test_background_doc_holds_the_reasons`: nur Existenz von
  `docs/befehle/fusszeile.md`.
- **test_cloud_gates_522.py** `test_readme_and_changelog_document_cloud_gates`: README muss
  `--cloud-gates`, `cloud_bootstrap.py`, `--retry`, `github.com` nennen (ohne
  Überschriften-Anker); die „#522 offen“-Prosa-Prüfung fällt weg; CHANGELOG-Teil bleibt.
- **test_cloud_hooks_520.py** `test_readme_documents_cloud_sessions`: Überschrift-Regex fällt
  weg; Tokens `CLAUDE_CODE_REMOTE`, `sync_cloud_hooks.py` bleiben.
- **test_nacharbeit_555.py**
  - `test_command_texts_chain_only_on_auftrag_and_skills_synced`: nur `endstate <name>` in
    70-deploy (Befehl und Skill) und `sync_skills.py --check`; Absatz-Prosa und Verbote fallen weg.
  - `test_config_has_auftrag_block_and_no_stale_deploy_text`: Kommentar-Prüfungen fallen weg;
    YAML-Schlüssel- und Einordnungsprüfung bleiben.

## Was darf sich nicht ändern

- Kein Test, der eine Schnittstelle sichert, wird ohne Ersatz gelöscht.
- Kein Befehls-, Agenten-, Hook-, Doku-, README- oder Konfigurationstext ändert sich (nur
  `tests/`, CHANGELOG, Version, diese Spec, Streichungs-Begründung).
- Volle Suite bleibt grün (`pytest -n 4`).

## Test Plan

- [ ] Umformulierungsprobe: Kopie der betroffenen Texte mit umformulierten Prosa-Stellen
      (Überschrift „Orchestrator-Prinzip“, „Agent-Kaskaden-Effekt“, „Turn-Beginn“,
      README-Überschrift „Cloud sessions“, „endet mit ✅“) → umgestellte Tests grün.
- [ ] Schnittstellenprobe: je Datei ein tragendes Token entfernt → zugehöriger Test rot
      (Stichprobe: `#165`, Überschrift „Step 3b“ in 30-write-spec, `endstate <name>`,
      `CLAUDE_CODE_REMOTE`, `--cloud-gates` in README).

## Acceptance Criteria

- **AC-1:** Jede der 13 Testfunktionen ist umgestellt, gestrichen (Begründung in
  `docs/artifacts/wortlaut-doku-828/streichungen.md` und im PR) oder trägt
  `# Wortlaut bewusst festgeschrieben (#817): <Grund>`.
- **AC-2:** Die umgestellten Tests nutzen keine Prosa-Überschrift als Abschnittsanker und
  keinen Prosa-Satz mehr; Nachweis Umformulierungsprobe grün.
- **AC-3:** Die umgestellten Tests schlagen weiter an, wenn ihre Schnittstelle fehlt, und der
  Querverweis-Test schlägt an, wenn eine referenzierte Step-Überschrift fehlt; Nachweis
  Schnittstellenprobe rot.
- **AC-4:** Keine Änderung außerhalb `tests/`, `CHANGELOG.md`, `.claude-plugin/plugin.json`,
  Versionszeilen, dieser Spec und der Streichungs-Begründung.
- **AC-5:** Volle Suite grün mit `pytest -n 4`.

## Definition of Done

- AC-1 bis AC-5 erfüllt, CHANGELOG-Eintrag und Patch-Version, ausgeliefert und Version
  veröffentlicht, Issue #828 geschlossen.
