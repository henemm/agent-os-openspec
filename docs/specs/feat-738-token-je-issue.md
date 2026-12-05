---
entity_id: feat-738-token-je-issue
type: feature
created: 2026-12-05
updated: 2026-12-05
status: draft
version: "1.0"
workflow: feat-738-token-je-issue
tags: [tools, token, messung, issue, epic-734]
---

# Token je Issue messen: Erweiterung `scripts/token_report.py` (Issue #738)

## Approval

- [ ] Approved

## Purpose

Epic #734 will den Token-Verbrauch je Ticket senken und braucht dafür eine Messlatte: Was kostet ein Issue heute, und was ist ein typischer Wert? `scripts/token_report.py` zeigt bisher nur Phase und Akteur. Die Erweiterung ordnet jede Nachricht einem Issue zu, weist den nicht zuordenbaren Rest offen aus und berechnet auf Wunsch Median und Maximum für eine vorgegebene Liste von Issues (Basiswert). Das Werkzeug bleibt eigenständig: kein Hook, kein Gate, nur Standardbibliothek.

## Source

- **File:** `scripts/token_report.py`
- **Identifier:** neue Funktion `collect_issues(dirs, branch=None, since=None, until=None)`, neue Marken-/Zuordnungshilfen, erweiterte Funktionen `report` und `main` (Option `--baseline`); `collect()` bleibt unverändert.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| Python-Standardbibliothek (`argparse`, `bisect`, `json`, `re`, `statistics` oder eigener Median) | stdlib | einzige Abhängigkeit |
| `scripts/token_report.py` (`load`, `_read_file`, `_table`, `report`, `main`) | script | wird erweitert; `load` liefert bereits Nachrichten mit Sitzung, Akteur, Zweig, Bash-Kommandos |
| Claude-Code-Sitzungsprotokolle unter `~/.claude/projects/*agent-os-openspec*` | data format | Eingabe; Subagenten erben über die Elternsitzung |
| `gh issue list --state closed` (extern, nicht im Werkzeug) | CLI | liefert die Nummernliste für `--baseline`; das Werkzeug selbst bleibt ohne Netz |
| `docs/specs/fast/fix-581-token-dedup.md`, `docs/specs/feat-535-token-analyse.md` | spec | frühere Specs zum selben Werkzeug (Dedup je `message.id`); unverändert gültig |
| `docs/context/feat-738-token-je-issue.md` | doc | Analyse und Messung an echten Daten |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| scripts/token_report.py | MODIFY | Marken, Zuordnung, `collect_issues`, Abschnitt „Je Issue“, `--baseline` |
| tests/test_token_report.py | MODIFY | neue Tests je AC; die 12 bestehenden Tests bleiben unverändert |
| CHANGELOG.md | MODIFY | Eintrag zu #738, Version 4.34.0 |
| .claude-plugin/plugin.json | MODIFY | Version 4.33.1 → 4.34.0 |
| CLAUDE.md | MODIFY | Versionszeile 4.33.1 → 4.34.0 |
| docs/specs/feat-738-token-je-issue.md | CREATE | diese Spec |

Nicht im Scope: Hooks, Gates, Gate-Konfiguration, `core/tools/token_analyse.py`, `setup.py`. Der Kommentar mit dem Basiswert am Epic #734 ist ein Auslieferungsschritt nach dem Merge, kein Code.

### Estimated Changes

- Files: 5 Dateien geändert plus diese Spec
- LoC: +120 Code, +150 Test
- Risk Level: LOW (eigenständiges, nur lesendes Werkzeug ohne Aufrufer)

## Implementation Details

**Marken je Hauptsitzung.** Aus den Bash-Kommandos der Hauptsitzung (nicht der Subagenten) entsteht eine sortierte Liste `(Zeitstempel, Issue)`. Erkannt werden:

- `--issue N` und `--issue=N` bei `start` und `claim`; auch `--issue #N` und eine Liste `N,M` (es zählt das erste).
- `start <wort>-<N>-…` und `switch <wort>-<N>-…` (Workflow-Name, z. B. `fix-12-x`).
- `find N`.
- Der Zweigname der Nachricht, wenn er sich ändert: `<wort>-<N>-…` oder `…issue-<N>`. Zweige, die mit `release` oder `v<Ziffer>` beginnen, zählen nicht.

Die Muster verlangen NICHT wörtlich `workflow.py`, weil real oft `$WF start …` steht.

**Zuordnung.** Jede Nachricht (Subagenten über ihre Elternsitzung) gehört zum Issue der letzten Marke vor ihrem Zeitstempel (`bisect`, wie bei den Phasen). Nachrichten vor der ersten Marke zählen zum ersten Issue der Sitzung.

**Rückfall.** Nur für Sitzungen ganz ohne Marke: das in der Sitzung am häufigsten per `gh issue view N` gelesene Issue; bei Gleichstand das zuerst gelesene. Gibt es auch das nicht, geht die Sitzung in die Gruppe `nicht zuordenbar`.

**`collect_issues(dirs, branch=None, since=None, until=None)`.** Rückgabe `{Label: Counter(msgs, input, cache_create, cache_read, output, sessions)}`. Labels sind `#<N>` und `nicht zuordenbar`. `sessions` zählt die verschiedenen Hauptsitzungen mit mindestens einer Nachricht im Issue (Subagenten zählen nicht eigens). Die Filter `--branch`, `--since`, `--until` wirken wie bei `collect()` (Zweig der Nachricht, sonst der der Elternsitzung). `collect()` und dessen Rückgabeform bleiben unverändert; es gibt keine Breaking Changes.

**Bericht.** Zusätzlicher Abschnitt „Je Issue“ neben „Je Phase“ und „Je Akteur“, auch mit `--md`. Spalten: Issue, Neu-Tokens (input + cache_create + output), Cache-Lesen, Output, Sitzungen. Sortierung absteigend nach Neu-Tokens. `nicht zuordenbar` steht als eigene Zeile mit Prozentanteil an den gesamten Neu-Tokens (z. B. „12,3 %“) und gehört nicht in die Rangfolge der Issues. Ziel an den echten Daten: unter 20 %; die Prüfung an den echten Daten ist ein Auslieferungsschritt, kein Test.

**`--baseline N,N,…`.** Die Liste kommt von außen (`gh issue list --state closed`). Ausgabe: Anzahl der Issues mit Messdaten, Median und Maximum der Neu-Tokens (Maximum mit Issue-Nummer) sowie eine Zeile mit den Issues ohne Messdaten. Diese werden genannt und nicht als 0 gerechnet. Sind es keine Issues mit Daten, steht eine Meldung statt Zahlen. Ungültige Eingaben (keine Zahlen) enden mit Exit 2 und Meldung auf stderr.

**Datenschutz.** Ausgegeben werden nur Summen, Zähler und Issue-Nummern, nie Befehle, Pfade oder Texte aus den Protokollen.

## Expected Behavior

- **Input:** wie bisher (Pfade, `--branch`, `--since`, `--until`, `--md`), neu `--baseline N,N,…`
- **Output:** zusätzlich Tabelle „Je Issue“ mit Rest-Zeile `nicht zuordenbar` und Prozentanteil; mit `--baseline` zusätzlich Median, Maximum und Liste der Issues ohne Daten
- **Side effects:** keine; nur lesender Zugriff, kein Netzwerk

## Known Limitations

- Sitzungen mit mehreren Issues ohne zweite Marke zählen alles zum ersten Issue; der Basiswert ist deshalb nach oben offen.
- Der Rückfall über `gh issue view` kann ein nur nachgeschlagenes Issue treffen; er greift darum nur bei Sitzungen ganz ohne Marke.
- Claude Code löscht ältere Protokolle; für ältere Issues gibt es keine Messdaten (sie erscheinen unter „ohne Messdaten“).
- Zweignamen mit zufälligen Wörtern (`worktree-greedy-wibbling-mochi`) liefern keine Marke.

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Regressionslauf `pytest tests/` grün, die 12 bestehenden Tests in `tests/test_token_report.py` unverändert grün
- [ ] Lauf an den echten Protokollen: Anteil `nicht zuordenbar` unter 20 %
- [ ] Nach dem Merge: Basiswert der letzten 20 geschlossenen Issues als Kommentar an Epic #734

## Acceptance Criteria

Testaufbau: bestehende Hilfen `_msg`, `_write`, `_subagent` in `tests/test_token_report.py`; Protokolle sind synthetische JSONL-Dateien in `tmp_path`. Kein Zugriff auf echte Nutzerprotokolle.

- **AC-1 (Zuordnung über `--issue`):** Given eine Hauptsitzung mit einem Bash-Aufruf `… claim --issue 12` (auch `--issue=12`, `--issue #12`, `--issue 12,15`) / When `collect_issues` läuft / Then zählen die Nachrichten ab der Marke (und die davor) zu `#12`
  - Test: tests/test_token_report.py::test_issue_from_issue_flag

- **AC-2 (Zuordnung über Workflow-Name):** Given ein Bash-Aufruf `$WF start fix-12-x` ohne das Wort `workflow.py` (ebenso `switch`) / When `collect_issues` läuft / Then werden die Nachrichten `#12` zugeordnet
  - Test: tests/test_token_report.py::test_issue_from_workflow_name_with_wf_variable

- **AC-3 (Zuordnung über Zweigname):** Given Nachrichten mit `gitBranch` `feat-444-x` bzw. `worktree-issue-461`, dazu Zweige `release-4.30` und `v4.30.1` / When `collect_issues` läuft / Then gehören die ersten beiden zu `#444` bzw. `#461`, die Release-Zweige liefern keine Marke
  - Test: tests/test_token_report.py::test_issue_from_branch_name_and_release_excluded

- **AC-4 (Wechsel mitten in der Sitzung):** Given eine Sitzung mit Marke `#12`, später Marke `#15` / When `collect_issues` läuft / Then zählen Nachrichten zwischen den Marken zu `#12`, danach zu `#15`, und Nachrichten vor der ersten Marke zum ersten Issue
  - Test: tests/test_token_report.py::test_issue_switch_within_session

- **AC-5 (Subagent erbt):** Given ein Subagent mit Zeitstempel nach der Marke `#15` der Elternsitzung / When `collect_issues` läuft / Then zählen seine Token zu `#15`
  - Test: tests/test_token_report.py::test_subagent_inherits_parent_issue

- **AC-6 (Rückfall `gh issue view`):** Given eine Sitzung ohne Marke, in der `gh issue view 7` zweimal und `gh issue view 9` einmal vorkommt (zweiter Fall: Gleichstand) / When `collect_issues` läuft / Then gehört die Sitzung zu `#7` (bei Gleichstand zum zuerst gelesenen); Given eine Sitzung ganz ohne Signal / Then zählt sie zu `nicht zuordenbar`; Given eine Sitzung mit starker Marke und anderem gelesenem Issue / Then gilt die Marke
  - Test: tests/test_token_report.py::test_fallback_gh_issue_view

- **AC-7 (Rest-Zeile mit Prozent):** Given Issues und nicht zuordenbare Nachrichten mit bekannten Summen / When der Bericht entsteht / Then steht `nicht zuordenbar` als eigene Zeile mit dem Prozentanteil an den gesamten Neu-Tokens (z. B. 25 % bei 100 von 400)
  - Test: tests/test_token_report.py::test_report_unassigned_row_with_percent

- **AC-8 (Sortierung und Spalten):** Given mehrere Issues mit unterschiedlichen Neu-Tokens / When der Bericht entsteht / Then enthält „Je Issue“ die Spalten Neu-Tokens, Cache-Lesen, Output, Sitzungen und ist absteigend nach Neu-Tokens sortiert
  - Test: tests/test_token_report.py::test_report_issue_table_sorted_with_columns

- **AC-9 (`--md`):** Given dieselben Daten / When `--md` gesetzt ist / Then erscheint „Je Issue“ als Markdown-Tabelle mit Rest-Zeile und Prozentanteil
  - Test: tests/test_token_report.py::test_report_issue_table_markdown

- **AC-10 (Sitzungszahl):** Given zwei Hauptsitzungen mit Nachrichten in `#12` (plus ein Subagent) und eine mit `#15` / When `collect_issues` läuft / Then ist `sessions` für `#12` gleich 2 und für `#15` gleich 1
  - Test: tests/test_token_report.py::test_session_count_per_issue

- **AC-11 (Filter wirken auf „Je Issue“):** Given Nachrichten in verschiedenen Zweigen und Zeiträumen / When `--branch`, `--since`, `--until` gesetzt sind / Then enthalten die Summen je Issue nur die gefilterten Nachrichten
  - Test: tests/test_token_report.py::test_filters_apply_to_issue_view

- **AC-12 (`--baseline` Median und Maximum):** Given Messdaten für `#12`, `#15`, `#20` und `--baseline 12,15,20` / When das Werkzeug läuft / Then nennt die Ausgabe Anzahl, Median und Maximum der Neu-Tokens, das Maximum mit Issue-Nummer
  - Test: tests/test_token_report.py::test_baseline_median_and_max

- **AC-13 (`--baseline` fehlende Issues):** Given `--baseline 12,99` mit Daten nur für `#12` / When das Werkzeug läuft / Then wird `#99` als „ohne Messdaten“ genannt und nicht als 0 in den Median gerechnet; bei ungültiger Liste (`--baseline a,b`) endet es mit Exit 2
  - Test: tests/test_token_report.py::test_baseline_missing_issues_not_counted_as_zero

- **AC-14 (`collect()` unverändert):** Given dieselben Eingaben wie die bestehenden Tests / When `collect()` aufgerufen wird / Then bleibt die Rückgabeform `{(phase, actor): Counter}` ohne neue Schlüssel, und die 12 bestehenden Tests sind unverändert grün
  - Test: tests/test_token_report.py::test_collect_shape_unchanged

- **AC-15 (eigenständig):** Given `scripts/token_report.py` / When geprüft wird / Then importiert es nur Standardbibliothek, es gibt keine Netzaufrufe, und weder `hooks/hooks.json` noch `core/hooks/` verweisen darauf
  - Test: tests/test_token_report.py::test_standalone_no_hook_no_network

- **AC-16 (Version und Changelog):** Given das Repository / When geprüft wird / Then steht in `.claude-plugin/plugin.json` die Version 4.34.0, `CLAUDE.md` nennt dieselbe Version, und `CHANGELOG.md` hat einen Eintrag zu `#738`
  - Test: tests/test_token_report.py::test_version_bump_and_changelog_738

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):

- `pytest tests/test_token_report.py`
- Regressionslauf: `pytest tests/`
- `python3 -m py_compile scripts/token_report.py`

Fälle im Überblick (GIVEN/WHEN/THEN siehe ACs): Zuordnung über `--issue` (AC-1), über `$WF start fix-12-x` (AC-2), über Zweigname (AC-3), Issue-Wechsel (AC-4), Subagent erbt (AC-5), Rückfall `gh issue view` (AC-6), Rest-Zeile mit Prozent (AC-7), Sortierung (AC-8), `--md` (AC-9), Sitzungszahl (AC-10), Filter (AC-11), `--baseline` Median, Maximum, fehlende Issues (AC-12, AC-13), `collect()` unverändert (AC-14).

TDD-Reihenfolge: Die neuen Tests werden vor der Implementierung geschrieben und schlagen zuerst fehl (`collect_issues` und `--baseline` fehlen).

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Erweiterung eines bestehenden, eigenständigen, nur lesenden Messwerkzeugs nach dessen Muster (Zeitmarken je Hauptsitzung, Erben über die Elternsitzung); kein Hook, kein Gate, kein State, vollständig rückbaubar. Verworfen: (a) Zuordnung je Sitzung pauschal, weil eine Sitzung mehrere Issues nacheinander bearbeiten kann; (b) Netzabfrage im Werkzeug für die Issue-Liste, weil es ohne Netz und nur mit Standardbibliothek bleiben soll; (c) `gh issue view` als Hauptsignal, weil es auch bloßes Nachschlagen erfasst.

## Changelog

- 2026-12-05: Initial spec created
