# Adversary Dialog — wortlaut-tests-826
Spec: docs/specs/fast/wortlaut-tests-826.md
Datum: 2026-12-09 00:29

## Checkliste
- [x] **AC-1:** Jede der 27 Testfunktionen ist umgestellt, gestrichen (Begründung in `docs/artifacts/wortlaut-tests-826/streichungen.md` und im PR) oder trägt `# Wortlaut bewusst festgeschrieben (#817): <Grund>`.
- [x] **AC-2:** Die umgestellten Tests nutzen keine Prosa-Überschrift als Abschnittsanker und keinen Prosa-Satz mehr; Nachweis Umformulierungsprobe grün.
- [x] **AC-3:** Die umgestellten Tests schlagen weiter an, wenn ihre Schnittstelle fehlt; Nachweis Schnittstellenprobe rot.
- [x] **AC-4:** Keine Änderung außerhalb `tests/`, `CHANGELOG.md`, `.claude-plugin/plugin.json`, Versionszeilen, dieser Spec und der Streichungs-Begründung.
- [x] **AC-5:** Volle Suite grün mit `pytest -n 4`.

## Dialog

### Runde 1
**Adversary:** Gegen die Behauptung „27 Tests umgestellt/gestrichen/markiert, keine Schnittstelle verloren“: (1) Zählung gegen Issue-Liste, (2) Umformulierungs- und Schnittstellenprobe selbst nachgelaufen, (3) jede Streichung auf Ersatzabdeckung geprüft, (4) Diff-Dateiliste, (5) volle Suite selbst gelaufen. Eigene Mutationsproben (Reihenfolge chain/phase tauschen, Retro-switch-Aufruf einfügen) wurden vom Hook/Classifier geblockt (Pfad unter `.claude/` + Schreibindikator); stattdessen statisch am Code nachvollzogen.
**Implementierer:** (kein Dialogpartner; Belege aus Artefakten und eigenen Läufen)

Zählung: test_skill_stop_instruction 16 (10 gestrichen + 6 in 2 parametrisierte Tests = 4 Fälle), test_skills_sync 6 (3 umgestellt, 2 mit Kommentar #817, 1 gestrichen), test_repo_own_aliases_147 3 gestrichen, test_plugin_refresh_746 1 umgestellt, test_cloud_agents_577 1 umgestellt = 27.

Probe-Läufe (selbst, `probe.py . reword` / `interface`): Umformulierung 41 passed GRUEN; Schnittstelle 4/4 ROT.

Confirmation:
  AC: AC-1
  Code reference: tests/test_skill_stop_instruction.py:50
  Evidence: alle 16 Funktionen der Datei ersetzt durch test_tdd_red_chains_to_50_implement_after_phase_transition und test_fifty_implement_chains_to_60_validate_after_phase_transition (je skill/command); 10 Streichungen mit Begründung in docs/artifacts/wortlaut-tests-826/streichungen.md
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_skills_sync.py:117
  Evidence: Briefing-Zeile mit `# Wortlaut bewusst festgeschrieben (#817): ...`; Zeile 380ff (test_tdd_red_summary_names_the_phase_it_sets) ebenso markiert; test_checkpoint_instruction_demands_single_emission gestrichen und begründet
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_repo_own_aliases_147.py:62
  Evidence: die drei AC-9-Verbots-Tests entfernt, Modul-Docstring verweist auf streichungen.md; verbleibende Tests der Datei unverändert
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_skill_stop_instruction.py:55
  Evidence: Regex `(?:workflow\.py|\$WF) (phase|chain) <arg>\b` statt Satz „Rufe den Skill … auf“ und statt Überschriften `### Ausgabe: Zusammenfassung`/`## Common Mistakes`/`### Step 6`; Umformulierungsprobe (Satz ersetzt durch „Starte danach eigenständig …“, „in 2 Sätzen“, „Restrisiko/Sekunde“, „kein `workflow.py switch`“, „ohne `model`“) 41 passed
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_plugin_refresh_746.py:1260
  Evidence: Abschnittswahl über Token `/reload-plugins --force`, Prüfung nur `plugin_refresh` und `OPENSPEC_PLUGIN_REFRESH`; Restrisiko/Sekunde entfernt
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_cloud_agents_577.py:826
  Evidence: Prosa-Regex `ohne model` entfernt; Werkzeug-Syntax-Prüfung (benannter Typ mit model is None) und sync_skills.check() bleiben
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_skill_stop_instruction.py:50
  Evidence: Schnittstellenprobe selbst nachgelaufen: Entfernen von `workflow.py chain 50-implement` -> 2 failed; `workflow.py resume 42` -> failed; `OPENSPEC_PLUGIN_REFRESH` -> failed; `jetzt: \`phase6_implement\`` -> failed. Reihenfolge statisch: _token_index nimmt den ersten Treffer, Phasenwechsel steht in Z. 21/37/98/114 der Dateien, chain in Z. 34/50/119/135; ein Tausch ergibt chain_idx < phase_idx -> Assertion schlägt an.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: tests/test_skills_sync.py:285
  Evidence: `git diff --name-only origin/main..HEAD` = 5 Testdateien, Spec, Briefing, Artefakte unter docs/artifacts/wortlaut-tests-826/; kein Befehls-, Skill-, Hook-, Doku- oder Vorlagentext geändert
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: tests/test_skills_sync.py:274
  Evidence: `.venv/bin/python -m pytest -n 4 -q` (Haupt-Repo-venv) -> 5024 passed, 7 skipped, 2 xfailed, rc=0; Ausgabe in docs/artifacts/wortlaut-tests-826/test-run-output.txt
  Status: CONFIRMED

Ersatzabdeckung der Streichungen (Fokus Orchestrator):
- Skill/Befehl-Gleichheit: tests/test_skills_sync.py:24 test_repo_skills_are_in_sync_with_commands (sync_skills.check()) -> abgedeckt.
- `### Ausgabe: Zusammenfassung` + Gerüstverbot: tests/test_commands_slim_740.py:145 test_scaffold_removed_summary_kept für 10/20/40/50 (+ Kettenaufruf) -> abgedeckt; „genau einmal“ war Prosa.
- Precondition-Tests (Step 6 / Wenn Adversary VERIFIED): reine Überschriften-/Prosa-Reihenfolge, keine Code-Schnittstelle; Durchsetzung liegt im Commit-/Phasen-Gate (u. a. tests/test_adversary_evidence_gate_253.py, tests/test_phase_skip_514.py). Kein Schnittstellenverlust.
- Alte Stop-Sätze / AC-9-Verbotswörter: Negativ-Prosa, keine Schnittstelle.
- `<NAME-aus-obigem-Output>`-Verbot: ersetzt durch positive Prüfung `workflow.py resume 42`.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_skills_sync.py:290
  Description: Regex `python3 \S*workflow\.py switch` erkennt nur unquotierte python3-Aufrufe; `$WF switch` oder `python3 "$X/workflow.py" switch` würden durchrutschen.
  Spec requirement: Spec „test_retro_searches_the_archive_instead_of_switching“ — kein Aufruf `python3 …workflow.py switch`
  Conflict: Kein Spec-Verstoß (Spec nennt genau diese Form; Befehle nutzen sie); nur schmalere Erkennung als denkbar.
  Remediation: optional `_CALL`-Muster wie in test_skill_stop_instruction verwenden. Nicht blockierend.

Hinweis (kein Befund für AC-1..5): CHANGELOG-Eintrag und Patch-Version fehlen noch im Diff; laut Definition of Done nötig, laut AC-4 erlaubt, aber nicht gefordert.

### Runde 2
**Adversary:** Nachbohren an den Stellen, an denen Runde 1 am schnellsten zugestimmt hat: (a) Deckt der neue Regex im Skill `$WF chain` wirklich ab, oder nur den Befehl? (b) Verliert test_reentry durch Wegfall von „in 2 Sätzen“ und `<NAME-aus-obigem-Output>` eine Schnittstelle? (c) Bleibt in test_cloud_agents_577 die Prüfung, dass benannte Typen im Template ohne `model=` aufgerufen werden?
**Implementierer:** (Belege selbst erhoben)
(a) `_CALL = (?:workflow\.py|\$WF)`; skills/40-tdd-red/SKILL.md:37/50 und skills/50-implement/SKILL.md:114/135 tragen `$WF phase …`/`$WF chain …`; die Schnittstellenprobe hat den Skill-Fall ([skill]) rot gemeldet -> abgedeckt.
(b) Die Prüfung `/{name} #` und `workflow.py resume 42` (tests/test_skills_sync.py:278-282) bleibt für alle REENTRY_WITH_SWITCH-Befehle; die Probe mit `resume 42` entfernt war rot. „in 2 Sätzen“ ist Prosa, der Alt-Platzhalter war eine Negativprüfung -> kein Verlust.
(c) tests/test_cloud_agents_577.py:831-832 prüft weiterhin `all(model is None …)` für benannte Typen in Werkzeug-Syntax; nur die Prosa-Regel fehlt -> Schnittstelle bleibt gesichert.
Ergebnis Runde 2: keine neuen Befunde; F001 bleibt LOW.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Die Implementierung hat der Adversary-Prüfung standgehalten.
Tests: 5024 bestanden, 0 fehlgeschlagen, 7 übersprungen, 2 xfailed
Randfälle: Umformulierungsprobe grün, Schnittstellenprobe 4/4 rot, Reihenfolge statisch geprüft; F001 (LOW) blockiert nicht
Regressionen: keine; jede gestrichene Schnittstellen-Prüfung hat einen Ersatz (sync-Check, test_commands_slim_740)
Checkliste: 5/5 Punkte belegt

## Geprüfte Dateien

- sha256:4a2b7b4df3ae35bd6d310f0c539e591d2ef3c2d5ca005f6893d138d086c325ed  tests/test_cloud_agents_577.py
- sha256:127828450cdbc77eaba88ff722451fec444e7d5e9a22a9e558f16b7bc4597d87  tests/test_plugin_refresh_746.py
- sha256:afaa2bfcd15c181a96d1f6dce241c428b526b9272f6af35bb49a7330d6ca695d  tests/test_repo_own_aliases_147.py
- sha256:a0188864ff684bf8c01a0f4ab49585ded05b56ff7da574430c545a04238ad64f  tests/test_skill_stop_instruction.py
- sha256:7e52db74a1627448c84d3080c53cbc960fccef1ebc7b402ea8928e031d340c0f  tests/test_skills_sync.py

## Prüfbasis

- base: f4d64a46611b2413bea925e16a63557615df85fd
- blob:e89a25e5e8f92e5dcf56fc02fe50eb9b5eb8b8e3  tests/test_cloud_agents_577.py
- blob:f462973d7677397a38c83a9fdc7d9691ae74821b  tests/test_plugin_refresh_746.py
- blob:654bb494c2b7a219094ddd89938515462460b906  tests/test_repo_own_aliases_147.py
- blob:fe5088d6b86851c7a8c9ab68672162e314132692  tests/test_skill_stop_instruction.py
- blob:eb4f802e9060b5521f34642ca9740e7b185c3c73  tests/test_skills_sync.py
- fp:2fe4c9009614d3e48ec90491e0e4cae027cd4e985e3ebbda63552a39cf6155ea  tests/test_cloud_agents_577.py
- fp:07995cf5a3bf04ec8977385c3063e7b5f2d5dd26c9fda53f8f0af60cc6697908  tests/test_plugin_refresh_746.py
- fp:d1016b424467060a612037ea437d8b40179f867008ef6ce5f76d5ad1a78b3f8e  tests/test_repo_own_aliases_147.py
- fp:0e7946dac3905da3b7fbc9b0e599906822f0a8909089d4f653935537c47460d0  tests/test_skill_stop_instruction.py
- fp:340bffec82ad164ed773156217527053c8c895e54175d936dbfc1fe7f6523c92  tests/test_skills_sync.py

## Geprüfte Dateien

- sha256:4a2b7b4df3ae35bd6d310f0c539e591d2ef3c2d5ca005f6893d138d086c325ed  tests/test_cloud_agents_577.py
- sha256:127828450cdbc77eaba88ff722451fec444e7d5e9a22a9e558f16b7bc4597d87  tests/test_plugin_refresh_746.py
- sha256:afaa2bfcd15c181a96d1f6dce241c428b526b9272f6af35bb49a7330d6ca695d  tests/test_repo_own_aliases_147.py
- sha256:a0188864ff684bf8c01a0f4ab49585ded05b56ff7da574430c545a04238ad64f  tests/test_skill_stop_instruction.py
- sha256:7e52db74a1627448c84d3080c53cbc960fccef1ebc7b402ea8928e031d340c0f  tests/test_skills_sync.py

## Prüfbasis

- base: f4d64a46611b2413bea925e16a63557615df85fd
- blob:e89a25e5e8f92e5dcf56fc02fe50eb9b5eb8b8e3  tests/test_cloud_agents_577.py
- blob:f462973d7677397a38c83a9fdc7d9691ae74821b  tests/test_plugin_refresh_746.py
- blob:654bb494c2b7a219094ddd89938515462460b906  tests/test_repo_own_aliases_147.py
- blob:fe5088d6b86851c7a8c9ab68672162e314132692  tests/test_skill_stop_instruction.py
- blob:eb4f802e9060b5521f34642ca9740e7b185c3c73  tests/test_skills_sync.py
- fp:2fe4c9009614d3e48ec90491e0e4cae027cd4e985e3ebbda63552a39cf6155ea  tests/test_cloud_agents_577.py
- fp:07995cf5a3bf04ec8977385c3063e7b5f2d5dd26c9fda53f8f0af60cc6697908  tests/test_plugin_refresh_746.py
- fp:d1016b424467060a612037ea437d8b40179f867008ef6ce5f76d5ad1a78b3f8e  tests/test_repo_own_aliases_147.py
- fp:0e7946dac3905da3b7fbc9b0e599906822f0a8909089d4f653935537c47460d0  tests/test_skill_stop_instruction.py
- fp:340bffec82ad164ed773156217527053c8c895e54175d936dbfc1fe7f6523c92  tests/test_skills_sync.py
