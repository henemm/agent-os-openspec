---
entity_id: feat-759-session-modell
type: feature
created: 2026-12-06
updated: 2026-12-06
status: draft
version: "1.0"
workflow: feat-759-session-modell
tags: [handoff, herdr, modell, token, config, autonomy, epic-734]
---

# Modellwahl je Sitzung beim Start der Übergabe (Issue #759)

## Approval

- [ ] Approved

## Purpose

Der Sitzungsstart der Übergabe (`workflow.py handoff --start` und `handoff --same --start`) startet die frische Hauptsitzung bisher ohne Modellangabe, also immer mit dem Standardmodell des Kontos. Neu wählt der Start das Modell per `claude --model <name>`: ein günstiges Standardmodell (z. B. Sonnet) für die koordinierende Hauptsitzung, ein größeres Modell nur für Analyse und Spec bei voller Prozess-Stufe, wo das Urteil entsteht. Die Zuordnung ist in `config.yaml` einstellbar und abschaltbar; ohne Einstellung bleibt alles wie bisher. Der Token-Report weist das Modell je Sitzung aus, damit der Effekt messbar ist (Token-Haushalt als Zielgröße, Epic #734).

## Source

- **File:** `core/hooks/herdr_bridge.py`, `core/hooks/workflow.py`, `scripts/token_report.py`, `config.yaml`
- **Identifier:** `herdr_bridge.start_session`, `workflow._session_model` (neu), `workflow._handoff_same_start`, `workflow.cmd_handoff`, `token_report._read_file`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `herdr_bridge.start_session` (#667, #694, #743) | function | einzige Stelle, die den Startbefehl `exec claude <prompt>` baut; bekommt optionalen Parameter `model=None` |
| `workflow._score_stage` | function | liefert aus `data["intake_score"]` die Stufe "0", "1-3" oder "4-6"; `/00-intake` stempelt den Score bereits per `start --score` (#620), kein neuer Vermerk nötig |
| `workflow.trusted_config`, Muster `_handoff_growth_reached` | function | Config-Schalter nur über vertrauenswürdige Config, fail-open, Wirkung nur bei gültigem Wert |
| `workflow._handoff_same_start`, `workflow.cmd_handoff` | function | die zwei Aufrufer von `start_session`; ermitteln Modell und reichen es durch |
| `config.yaml` Abschnitt `autonomy:` | config | neuer, standardmäßig auskommentierter Block `session_model` |
| `scripts/token_report.py` | script | liest je Assistent-Nachricht `message.usage`; liest zusätzlich `message.model` |
| `shlex.quote`, `re` | stdlib | Validierung und Quoting des Modellnamens (Shell-Zeile) |
| tests/test_handoff_workspace_743.py, test_handoff_tab_694.py, test_feat_696_handoff_same.py | test | Muster Fake-herdr (protokolliert Aufrufe als JSON-Zeilen) |
| Issue #759, Epic #734; parallel #756 (Handoff-Aufräumen) und #740 (core/commands) | issue | Auftrag und Abgrenzung |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/herdr_bridge.py | MODIFY | `start_session(..., model=None)`: Modellname validieren, `exec claude --model <quoted> <prompt>`; ungültig oder None führt zum alten Befehl |
| core/hooks/workflow.py | MODIFY | neue Funktion `_session_model(nxt, data)`; Aufruf an beiden Startstellen (`_handoff_same_start`, `cmd_handoff`) |
| scripts/token_report.py | MODIFY | `message.model` je Nachricht mitlesen, Block „Modell“ (Tokens je Modell) ausweisen |
| config.yaml | MODIFY | auskommentierter Beispielblock `autonomy.session_model` |
| docs/modell-je-sitzung.md | CREATE | Doku der Zuordnung, Abschaltung, Aliasse, Cloud-Hinweis |
| tests/test_session_model_759.py | CREATE | Tests zu den ACs mit Fake-herdr |
| CHANGELOG.md, .claude-plugin/plugin.json, CLAUDE.md (Versionszeile) | MODIFY | Version 4.39.0 |

Nicht geändert: `/00-intake` und alle `core/commands`, `hooks/hooks.json`, `create_session` (Cloud-Weg), andere Funktionen in `herdr_bridge.py`/`workflow.py` (wegen paralleler #756/#740 Diff klein halten).

### Estimated Changes

- Files: 2 Hooks, 1 Script, 1 Config, 1 Doku, 1 Testdatei, 3 Versionsdateien
- LoC: ca. +260/-5 (Code ca. 70, Tests ca. 170, Doku ca. 40)
- Risk Level: HIGH (Hook-Code, Adversary-Regel), faktisch mittel: fail-open, abschaltbar, rückwärtskompatibel

### Out of Scope

- Cloud-Sitzungen: Der Cloud-Weg (`create_session`) lässt sich vom Hook aus nicht steuern; das Modell wird dort in der Cloud-Sitzungs-Einstellung gewählt. Nur dokumentiert.
- Modelle der Teilagenten (feste Modelle in `core/agents`), Prüfung des Modellnamens gegen eine Liste oder online.
- `/00-intake`: unverändert.

## Implementation Details

1. **Config.** `autonomy.session_model: {default: <modell>, deep: <modell>}`. Fehlt der Abschnitt, ist er leer, `false` oder kein Mapping: kein `--model`, Verhalten wie bisher. Ist nur `default` gesetzt, gilt es überall; ist nur `deep` gesetzt, gilt es nur für die tiefen Phasen. Abschaltung: Block entfernen oder `session_model: false`.
2. **Zuordnung `_session_model(nxt, data)`.** Liest die Config über `trusted_config()`. `deep` nur, wenn die Stufe laut `_score_stage(data["intake_score"])` "4-6" ist UND der nächste Befehl `/20-analyse` oder `/30-write-spec` lautet. Alles andere bekommt `default`: Fast Track, Stufe 0 und 1-3, `/00-intake`, `/10-context`, `/40-tdd-red`, `/50-implement`, `/60-validate`, Deploy. Beim nächsten Auftrags-Issue (`cmd_handoff`) ist der Score unbekannt und der Befehl `/00-intake`, also `default`. Die Funktion wirft nie; jeder Fehler ergibt `None` (kein `--model`).
3. **Start.** `start_session(prompt, cwd, label, workspace, info, model=None)`. Der Name wird mit `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$` geprüft (Aliasse wie `sonnet`, `opus` und volle Modell-IDs), dann mit `shlex.quote` in `exec claude --model <name> <prompt>` eingesetzt. Nicht-String, leer, zu lang, Sonderzeichen oder Shell-Metazeichen: Start ohne `--model`, nie Abbruch, Log-Zeile in `.claude/herdr_plan_pane.log`. Alle Startwege (Arbeitsbereich, Tab, Split) nutzen denselben Befehl.
4. **Token-Report.** `_read_file` merkt sich je Assistent-Nachricht `message.model`; der Report weist einen Block „Modell“ aus (Tokens je Modell, je Sitzung/Issue wo der Report schon gruppiert). Fehlt `message.model`, wird „unbekannt“ geführt; bestehende Zahlen bleiben unverändert.
5. **Doku und Version.** `docs/modell-je-sitzung.md` beschreibt Zuordnung, Beispiel-Config, Abschaltung, Aliasse, Hinweis „falscher Modellname = `claude` startet nicht, deshalb Aliasse empfehlen“ und den Cloud-Hinweis. Version 4.39.0 in `.claude-plugin/plugin.json`, `CLAUDE.md`-Versionszeile, `CHANGELOG.md`.
6. **Keine Breaking Changes.** Parameter-Default `None` ergibt exakt den bisherigen Befehl; ohne herdr, in der Cloud und beim Weg `inline` unverändert.

Varianten: (a) ein Modell je Phase (mehr Konfiguration, kein Mehrwert), (b) ein globales Modell (verschenkt Qualität in der Spec). Gewählt: zwei Stufen `default`/`deep`.

## Expected Behavior

- **Input:** `autonomy.session_model` in `config.yaml`; Auftrag mit nächstem Befehl und `intake_score` des Workflows
- **Output:** `handoff --start` und `handoff --same --start` starten die Folgesitzung mit `claude --model <Modell>`, wenn ein gültiges Modell zugeordnet ist, sonst wie bisher; der Token-Report weist das Modell je Sitzung aus
- **Side effects:** Log-Zeile bei verworfenem (ungültigem) Modellnamen; sonst keine

## Known Limitations

- Der Modellname wird nur syntaktisch geprüft. Ein gültig geformter, aber unbekannter Name (Tippfehler) lässt `claude` beim Start scheitern; die Doku empfiehlt Aliasse.
- Cloud-Sitzungen folgen dieser Zuordnung nicht.
- Der Echtlauf mit herdr ist aus der Cloud nicht ausführbar; belegt ist er gegen das Fake-Binary.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Mit gesetzter Config startet die Folgesitzung nach der Übergabe mit dem zugeordneten Modell, bei voller Prozess-Stufe in Analyse und Spec mit dem größeren
- [ ] Ein leerer, ungültiger oder fehlender Eintrag lässt den Start unverändert laufen, nie mit Abbruch
- [ ] Der Token-Report zeigt, welches Modell wie viele Tokens verbraucht hat
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf `pytest tests/` grün, kein `pytest.skip` zur Entschärfung), Version 4.39.0 veröffentlicht

## Acceptance Criteria

- **AC-1:** Given `autonomy.session_model.default: sonnet` und ein Fake-herdr / When `handoff --start` läuft / Then enthält die Befehlszeile des `pane run` `exec claude --model sonnet` vor dem Startauftrag und die Ausgabe meldet `STARTED=yes`
  - Test: tests/test_session_model_759.py::test_start_passes_model_to_claude

- **AC-2:** Given `deep: opus`, `default: sonnet`, Workflow mit `intake_score` Stufe 4-6 / When `handoff --same --start` mit nächstem Befehl `/20-analyse` oder `/30-write-spec` läuft / Then startet die Sitzung mit `--model opus`
  - Test: tests/test_session_model_759.py::test_deep_for_stage_4_6_analyse_and_spec

- **AC-3:** Given dieselbe Config / When die Stufe 0 oder 1-3 ist oder der nächste Befehl `/00-intake`, `/10-context`, `/40-tdd-red`, `/50-implement`, `/60-validate` lautet, oder `cmd_handoff` das nächste Auftrags-Issue startet / Then startet die Sitzung mit `--model sonnet`
  - Test: tests/test_session_model_759.py::test_default_for_all_other_phases_and_stages

- **AC-4:** Given nur `default` ist gesetzt bzw. nur `deep` / When Start in tiefer bzw. anderer Phase / Then gilt `default` überall, bzw. `deep` nur in den tiefen Phasen und sonst kein `--model`
  - Test: tests/test_session_model_759.py::test_only_default_or_only_deep

- **AC-5:** Given Modellwert leer, nur Leerzeichen, Nicht-String (Zahl, Liste, Mapping), zu lang oder mit Sonderzeichen/Shell-Metazeichen (`; rm -rf`, `$(x)`, Leerzeichen, Anführungszeichen) / When ein Start läuft / Then enthält die Befehlszeile kein `--model`, der Start erfolgt trotzdem (`STARTED=yes`, Exit 0), und die Metazeichen werden nie ausgeführt
  - Test: tests/test_session_model_759.py::test_invalid_model_starts_without_model_flag

- **AC-6:** Given `config.yaml` ohne `session_model`, mit `session_model: false`, unlesbar oder kaputt / When ein Start läuft / Then ist die Befehlszeile identisch zu 4.38.0 (ohne `--model`), und `start_session` ohne `model`-Argument baut den alten Befehl
  - Test: tests/test_session_model_759.py::test_absent_disabled_or_broken_config_unchanged

- **AC-7:** Given ein gültiger Name mit Punkt, Bindestrich oder Ziffern (volle Modell-ID) / When der Start läuft / Then wird er unverändert, per `shlex.quote` gesichert, übernommen
  - Test: tests/test_session_model_759.py::test_full_model_id_accepted_and_quoted

- **AC-8:** Given Token-Verlauf mit Assistent-Nachrichten verschiedener `message.model` und eine ohne Modell / When `scripts/token_report.py` läuft / Then weist der Report einen Block „Modell“ mit Tokens je Modell aus (fehlendes Modell als „unbekannt“), und die bisherigen Summen bleiben unverändert
  - Test: tests/test_session_model_759.py::test_token_report_shows_model_per_session

- **AC-9:** Given die Doku `docs/modell-je-sitzung.md` und der Beispielblock in `config.yaml` / When sie gelesen werden / Then nennen sie die Zuordnung (`default`, `deep`, Stufe 4-6, `/20-analyse`, `/30-write-spec`), die Abschaltung, die Aliasse, den Cloud-Hinweis; der Block in `config.yaml` ist auskommentiert, sodass das Standardverhalten unverändert bleibt
  - Test: tests/test_session_model_759.py::test_docs_and_config_example_present

- **AC-10:** Given ohne herdr, Cloud oder Weg `inline` / When `handoff --start` läuft / Then wird kein herdr-Aufruf gemacht und die Ausgabe ist gegenüber 4.38.0 unverändert
  - Test: tests/test_session_model_759.py::test_without_herdr_cloud_inline_unchanged

- **AC-11:** Given die Versionsdateien / When gelesen / Then stehen `.claude-plugin/plugin.json`, die Versionszeile in `CLAUDE.md` und ein CHANGELOG-Eintrag auf 4.39.0
  - Test: tests/test_session_model_759.py::test_version_4_39_0_consistent

## Test Plan

Automatische Tests, jeweils an eine AC gebunden, ohne Netzwerk, mit tmp-Projekt, Subprozess-Aufruf von `workflow.py` und einem Fake-herdr-Binary (Muster `tests/test_handoff_workspace_743.py`), das Aufrufe als JSON-Zeilen protokolliert.

- GIVEN `default: sonnet` WHEN `handoff --start` THEN Befehlszeile enthält `exec claude --model sonnet` (AC-1)
- GIVEN Stufe 4-6 und `/20-analyse` bzw. `/30-write-spec` WHEN `--same --start` THEN `--model opus` (AC-2)
- GIVEN Fast Track, 0-3, andere Befehle, nächstes Auftrags-Issue WHEN Start THEN `--model sonnet` (AC-3)
- GIVEN nur `default` bzw. nur `deep` WHEN Start THEN Wirkung wie beschrieben (AC-4)
- GIVEN leerer, ungültiger oder Injektions-Wert WHEN Start THEN kein `--model`, `STARTED=yes` (AC-5)
- GIVEN Block fehlt, `false`, kaputte Config WHEN Start THEN identisch zu bisher (AC-6)
- GIVEN volle Modell-ID WHEN Start THEN korrekt gequotet übernommen (AC-7)
- GIVEN Verlauf mit mehreren Modellen WHEN Token-Report THEN Block „Modell“ (AC-8)
- GIVEN Doku und Config-Beispiel WHEN gelesen THEN Inhalte vorhanden, Block auskommentiert (AC-9)
- GIVEN ohne herdr, Cloud, inline WHEN Start THEN unverändert (AC-10)
- GIVEN Versionsdateien WHEN gelesen THEN 4.39.0 (AC-11)

Läufe:

- `pytest tests/test_session_model_759.py tests/test_handoff_workspace_743.py tests/test_handoff_tab_694.py tests/test_feat_696_handoff_same.py` (RED zuerst, dann GREEN)
- Regressionslauf: `pytest tests/`
- `python3 -m py_compile core/hooks/herdr_bridge.py core/hooks/workflow.py scripts/token_report.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Änderung erweitert den bestehenden herdr-Start um einen optionalen Parameter und liest einen Config-Schalter nach dem vorhandenen Muster (`trusted_config()`, fail-open, Wirkung nur bei gültigem Wert). Es entsteht keine neue Architekturebene, kein neuer Hook, keine Gate-Config. Entscheidung: zwei Stufen `default`/`deep`, weil das Urteil (Architektur, Spec) bei voller Prozess-Stufe das größere Modell lohnt, die koordinierende Hauptsitzung sonst nicht. Reversibel: Block entfernen oder `false`; Parameter-Default `None` ist der bisherige Weg. Ein ungültiger Wert führt nie zum Abbruch, sondern zum Start ohne Angabe.

## Changelog

- 2026-12-06: Initial spec created
