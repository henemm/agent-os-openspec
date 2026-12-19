---
entity_id: feat-1159-dirigent-schritte
type: feature
created: 2026-12-19
updated: 2026-12-19
status: draft
version: "1.0"
workflow: feat-1159-dirigent-schritte
tags: [dirigent, rollen, ausliefern, "#1159", "#1156", "#705"]
---

# Dirigent schaltet die Schritte innerhalb einer Aufgabe weiter

## Approval

- [ ] Approved

## Purpose

Der Dirigent (`dirigent_herdr.py`) startet je Aufgabe bisher nur eine Sitzung. Im Rollenablauf (#1158) endet jede Rolle in einer eigenen Sitzung, und niemand startet die nächste. Der Dirigent leitet den nächsten Schritt (klären, bauen, prüfen, ausliefern) aus dem Workflow-Stand auf der Platte ab und startet ihn. Die Freigabe der Spec bleibt allein beim PO.

## Source

- **File:** `core/hooks/dirigent_herdr_schritte.py` (neu), Einhängepunkt `runde` in `core/hooks/dirigent_herdr.py`
- **Identifier:** `naechster_schritt(stand)` (reine Funktion), `schritt(...)` (Aufruf aus `runde`)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `core/hooks/dirigent_herdr.py` | module | `runde`, `_belegung`, `STARTS_MAX`, `RUHE_S`, `main` |
| `core/hooks/dirigent_herdr_abnahme.py` | module | Marker-Kommentar-Muster, Abnahme je Aufgabe |
| `core/hooks/dirigent_herdr_plaetze.py` | module | Platzwahl `starten` |
| `core/hooks/dirigent_herdr_epic.py` | module | Epic-Prüfung (entfällt bei `--aufgabe`) |
| `core/hooks/workflow.py` | module | `_second_broken`, `ship_status`, `plan`, Stand-Felder |
| `scripts/ship.py` | script | Push, PR, CI, Merge; `_branch_match` |
| `core/commands/{klaeren,bauen,pruefen}.md` | command | Rollenbefehle mit Zusatz `Auftraggeber dirigent` |
| `scripts/sync_skills.py` | script | erzeugt die Skills aus den Befehlen |
| `hc` (herdr) | tool | `run --bg`, `exec --on`, Labels, Terminals (im Test ein Fake) |

## Scope

### Affected Files
| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/dirigent_herdr_schritte.py` | CREATE | Stand lesen, Entscheidung, Starten, Ausliefern, Meldungen (~190 LoC) |
| `core/hooks/dirigent_herdr.py` | MODIFY | Aufruf in `runde`, `--aufgabe`, Schrittlabel (~40 LoC) |
| `core/hooks/workflow.py` | MODIFY | nur `plan` ohne aktiven Workflow (~20 LoC) |
| `core/commands/klaeren.md`, `bauen.md`, `pruefen.md` | MODIFY | Zusatz `Auftraggeber dirigent` |
| `skills/*` (generiert) | MODIFY | per `scripts/sync_skills.py` |
| `docs/befehle/rollen.md`, `docs/dirigent.md` | MODIFY | Zusatz und Anleitung (#1053) |
| `CHANGELOG.md`, `.claude-plugin/plugin.json` | MODIFY | Release laut Repo-Regel |
| `tests/test_dirigent_herdr_schritte_1159.py` | CREATE | Tests mit Fake-hc |

### Estimated Changes
- Dateien: 8 plus generierte Skills
- App-Code: ca. 250 Zeilen (Modul ~190, `dirigent_herdr.py` ~40, `workflow.py` ~20); Tests zusätzlich. Wird es deutlich mehr, wird `workflow.py plan` (AC-14) als eigenes Issue abgetrennt.

## Implementation Details

1. **Erster Schritt** ohne Stand: `/agent-os-openspec:klaeren #n` statt `/00-intake` (nur `klaeren` setzt `ablauf=rollen`; der kurze Weg läuft darin wie heute in einer Sitzung). Stand ohne `ablauf=rollen`: Start wie heute, nichts weiterschalten, Sitzung nie wegen Schrittwechsel beenden.
2. **Befehlszusatz `Auftraggeber dirigent`** (`klaeren.md`, `bauen.md`, `pruefen.md`, `docs/befehle/rollen.md`): kein `hc send` (zählt beim Dirigenten als getippte Zeile und setzt Fristen zurück), kein Selbstschließen, nicht selbst ausliefern, Zug beenden. Klären ruft dort kein `auto-approve` auf. Prüfen holt nach VERIFIED den Hauptstand ein, erhöht die Versionsnummer nach Repo-Regel, committet und liefert nicht aus.
3. **Entscheidung** als reine Funktion über den Stand:
   - Phase 1–3: klaeren. Mit `spec_file` und ohne Freigabe: „Needs you“ sofort, nichts beenden oder starten.
   - Phase 4–6 und `spec_approved` durch den PO: bauen. Ist die Spec-Freigabe in `approvals` mit `by=auto` vermerkt: „Needs you“, nicht weiterschalten.
   - Phase 6b/7: pruefen.
   - Rücksprung ohne eigenen Zähler: `/pruefen` setzt bei BROKEN selbst `phase6_implement`; `_second_broken` (zwei BROKEN in `adversary_results`, letztes BROKEN) führt zu „Needs you“.
   - `phase8_complete` (laufend oder archiviert), `spec_approved`, letztes Urteil VERIFIED, `ship_status` open: ausliefern.
   - `ship_status` done/skipped: fertig; ist das Issue 15 Minuten nach `ship_at` noch oder wieder offen (Abnahme öffnet wieder), neuer Anlauf mit klaeren. `abandoned`: wie kein Stand. `no_build_reason`: „Needs you“.
4. **Ausliefern** ohne Modell: `hc run --bg` mit `python3 <ship.py> --merge squash`, `--cwd` = Arbeitsordner, mit Aufgaben-Labels (Platz- und Doppelstart-Schutz). Vor jedem Versuch Marker-Kommentar `Ausliefern: Start <Zeit>` (überlebt Neustart). Erster Fehlschlag (`failed`, oder `running` ohne lebendes Terminal seit 5 Minuten): einmal eine Sitzung `/agent-os-openspec:60-validate #n` mit `ship_note`, die behebt und ausliefert. Zweiter Fehlschlag: „Needs you“ in Alltagssprache, nie ein Git-Auftrag; `Ausliefern: neu` setzt zurück.
5. **Stand lesen:** im Ablageordner der Workflow-Stände des Haupt-Repos, erst laufende, dann archivierte; Treffer nach der Regel von `workflow_issue_number`, jüngster gewinnt, laufend vor archiviert. Der Stand liegt je Rechner: eigenständige, nur lesende Funktion, lokal direkt aufgerufen, sonst per `hc exec --on <Rechner> --cwd <Ordner> python3 -c <Quelltext>`. Sie liefert Stand, Arbeitsordner und Pfad von `ship.py` (Plugin laut `installed_plugins.json`, sonst `.claude/scripts`). Nach einem Neustart alle Rechner mit Ordner für das Repo fragen; unlesbar: diese Aufgabe startet nicht. Folgeschritte bleiben auf demselben Rechner (`ort[n]`).
6. **Arbeitsordner:** `git worktree list --porcelain`; Treffer über `.claude/active_workflow` == Name, sonst Branch wie `ship._branch_match`; nicht eindeutig: bauen/pruefen im Repo-Ordner, ausliefern nie, sondern „Needs you“.
7. **Sitzungen:** Label `openspec.dirigent_schritt=<schritt>`. Stimmt es nicht mehr mit dem Schritt laut Stand überein und ruht die Sitzung mindestens `RUHE_S`, beendet der Dirigent sie und startet den nächsten Schritt. `starts[n]` beginnt bei Schrittwechsel neu.
8. **Einzelne Aufgabe:** `dirigent_herdr.py <Repo> '#N' --aufgabe`; Soll-Liste nur dieses Issue, Abnahme bleibt, Epic-Prüfung entfällt, Ende nach Abnahme.
9. **#705:** Der Dirigent zeigt Auslieferungs- und Deploy-Stand aus dem (auch archivierten) Stand bis `done`, `failed` als „Needs you“. `workflow.py plan` ohne aktiven Workflow zeigt den jüngsten archivierten mit offenem Stand. Keine Änderung an der Archivierung.

### Alternative (verworfen)
Ausliefern als Modell-Sitzung statt `ship.py`: verworfen (Regeln vor Modell, kostet je Aufgabe eine Sitzung). Sie würde die Vorgabe aus #1156 (kein zweites Steuerprogramm) nicht kippen. Ebenso verworfen: ein Workflow-Hook startet die Folgesitzung, weil das eine zweite startende Stelle wäre (#1158).

## Expected Behavior

- **Input:** Workflow-Stand der Aufgabe (Platte, je Rechner), Terminals und Labels aus `hc`, Issue-Kommentare.
- **Output:** Start der Sitzung für den nächsten Schritt, abgekoppelter `ship.py`-Lauf oder „Needs you“-Meldung an den PO.
- **Side effects:** Marker-Kommentare `Ausliefern: Start <Zeit>` im Issue; Beenden ruhender Sitzungen mit veraltetem Schrittlabel.

## Known Limitations

- Wird eine Aufgabe einzeln und zugleich im Epic geführt, erkennt das der Dirigent nur über lebende Labels.
- Ausgeschaltete mobile Rechner werden beim Lesen des Stands übersprungen.
- Der Nachweis an einer echten Aufgabe (samt Rücksprung) ist erst nach dem Ausliefern möglich; Nachtbetrieb laut #1154 ist unbelegt.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Der PO gibt eine Spec frei und der Dirigent startet danach selbst bauen, prüfen und ausliefern, ohne dass der PO einen Befehl tippt
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün, besonders `tests/test_dirigent_herdr_*`)

## Acceptance Criteria

Alle Tests liegen in `tests/test_dirigent_herdr_schritte_1159.py` (Fake-hc, Stand als Dict bzw. Datei im Temp-Ordner).

- **AC-1:** Given eine offene Aufgabe ohne Stand / When eine Runde läuft / Then startet der Dirigent eine Sitzung mit `/agent-os-openspec:klaeren #n` (nicht `/00-intake`) und dem Label `openspec.dirigent_schritt=klaeren`.
  - Test: `test_ac1_ohne_stand_startet_klaeren`
- **AC-2:** Given Phase 1–3 mit `spec_file`, nicht freigegeben / When eine Runde läuft / Then gibt es sofort eine „Needs you“-Meldung und es wird nichts gestartet oder beendet.
  - Test: `test_ac2_spec_ohne_freigabe_needs_you`
- **AC-3:** Given Phase 4–6 und `spec_approved` ohne `by=auto`-Eintrag / When eine Runde läuft / Then startet `bauen`; Given Phase 6b/7 / Then startet `pruefen`.
  - Test: `test_ac3_uebergang_bauen`, `test_ac3_uebergang_pruefen`
- **AC-4:** Given die Spec-Freigabe steht in `approvals` mit `by=auto` / When eine Runde läuft / Then „Needs you“ und kein Bauen.
  - Test: `test_ac4_auto_freigabe_schaltet_nicht_weiter`
- **AC-5:** Given ein BROKEN-Urteil und `/pruefen` hat `phase6_implement` gesetzt / When eine Runde läuft / Then startet `bauen` erneut (einmaliger Rücksprung); Given zwei BROKEN mit letztem BROKEN / Then „Needs you“ und kein Start.
  - Test: `test_ac5_ruecksprung_einmal`, `test_ac5_zweites_broken_needs_you`
- **AC-6:** Given `phase8_complete` (laufend oder archiviert), `spec_approved`, letztes Urteil VERIFIED, `ship_status` open / When eine Runde läuft / Then startet `hc run --bg` mit `ship.py --merge squash`, `--cwd` Arbeitsordner, Aufgaben-Labels und Marker-Kommentar `Ausliefern: Start <Zeit>`. Fehlt VERIFIED oder die Freigabe, wird nicht ausgeliefert.
  - Test: `test_ac6_ausliefern_nur_nach_verified_und_freigabe`
- **AC-7:** Given der erste Fehlschlag (`failed`, oder `running` ohne lebendes Terminal seit 5 Minuten) / When eine Runde läuft / Then startet einmal `/agent-os-openspec:60-validate #n` mit `ship_note`; Given der zweite Fehlschlag / Then „Needs you“ in Alltagssprache ohne Git-Auftrag, und `Ausliefern: neu` setzt zurück.
  - Test: `test_ac7_erster_fehlschlag_validate`, `test_ac7_zweiter_fehlschlag_needs_you`, `test_ac7_neu_setzt_zurueck`
- **AC-8:** Given der Dirigent wird neu gestartet / When der Stand `ship_status=running` mit lebendem Terminal oder eine lebende Sitzung mit passendem Label zeigt / Then startet nichts doppelt, und der Schritt folgt aus dem Stand auf der Platte.
  - Test: `test_ac8_neustart_kein_doppelstart`
- **AC-9:** Given der Stand ist unlesbar (Rechner antwortet nicht, kaputte Datei) / When eine Runde läuft / Then startet diese Aufgabe nicht, die übrigen laufen weiter.
  - Test: `test_ac9_unlesbarer_stand_startet_nicht`
- **AC-10:** Given `git worktree list` liefert keinen eindeutigen Arbeitsordner / When bauen oder prüfen ansteht / Then läuft es im Repo-Ordner; When ausliefern ansteht / Then „Needs you“ und kein `ship.py`-Start.
  - Test: `test_ac10_arbeitsordner_uneindeutig`
- **AC-11:** Given `dirigent_herdr.py <Repo> '#N' --aufgabe` / When der Dirigent läuft / Then ist die Soll-Liste nur dieses Issue, die Abnahme bleibt, die Epic-Prüfung entfällt und der Lauf endet nach der Abnahme.
  - Test: `test_ac11_einzelne_aufgabe_ohne_epic`
- **AC-12:** Given eine Sitzung ruht mindestens `RUHE_S` und ihr Label `openspec.dirigent_schritt` weicht vom Schritt laut Stand ab / When eine Runde läuft / Then wird sie beendet und der nächste Schritt gestartet, `starts[n]` beginnt neu; Given `ablauf` ist nicht `rollen` / Then wird nichts weitergeschaltet und keine Sitzung wegen Schrittwechsel beendet (alter Ablauf unverändert).
  - Test: `test_ac12_schrittwechsel_beendet_ruhende_sitzung`, `test_ac12_alter_ablauf_unveraendert`
- **AC-13:** Given `ship_status` done/skipped und das Issue ist 15 Minuten nach `ship_at` noch oder wieder offen / When eine Runde läuft / Then neuer Anlauf mit klaeren; Given das Issue ist geschlossen / Then gilt die Aufgabe als fertig; Given `abandoned` / Then wie kein Stand; Given `no_build_reason` / Then „Needs you“.
  - Test: `test_ac13_fertig_und_neuer_anlauf`, `test_ac13_abandoned_und_no_build`
- **AC-14:** Given ein archivierter Stand mit offenem Auslieferungs- oder Deploy-Stand (#705) / When eine Runde läuft / Then zeigt der Dirigent den Lieferstand bis `done` und meldet `failed` als „Needs you“; When `workflow.py plan` ohne aktiven Workflow läuft / Then zeigt es den jüngsten archivierten Workflow mit offenem Stand.
  - Test: `test_ac14_lieferstand_sichtbar`, `test_ac14_plan_ohne_aktiven_workflow`
- **AC-15:** Given `klaeren.md`, `bauen.md`, `pruefen.md` / When die Skills generiert sind / Then enthalten Befehle und Skills den Zusatz `Auftraggeber dirigent` (kein `hc send`, kein Selbstschließen, kein Ausliefern, kein `auto-approve` in klaeren) und `docs/befehle/rollen.md` beschreibt ihn.
  - Test: `test_ac15_befehlszusatz_in_befehlen_und_skills`

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden, Fake-hc aus `tests/test_dirigent_herdr_1150.py`):
- `pytest tests/test_dirigent_herdr_schritte_1159.py`
- Regression: `pytest tests/ -k "dirigent_herdr or workflow_plan"` und `python3 scripts/sync_skills.py --check`.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Kein neues Verfahren. Der Dirigent bleibt die einzige startende Stelle (#1156, #1158), der Schritt folgt aus dem vorhandenen Stand, `ship.py` wird unverändert genutzt.

## Changelog

- 2026-12-19: Initial spec created
