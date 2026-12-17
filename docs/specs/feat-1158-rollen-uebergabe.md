---
entity_id: feat-1158-rollen-uebergabe
type: feature
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
workflow: feat-1158-rollen-uebergabe
tags: [rollen, uebergabe, herdr]
---

# Rollen Klären, Bauen, Prüfen und Übergabe im Plugin (#1158, Schritt 2/5 aus #1156)

## Approval

- [ ] Approved

## Purpose

Eine Aufgabe läuft in eigenen Sitzungen je Rolle: Klären, Bauen, Prüfen. Jede Rolle startet mit einem Befehl und findet alles Nötige in der Übergabe. Der heutige Ablauf bleibt als Standard und Rückfall unverändert.

## Source

- **File:** `core/hooks/workflow.py`
- **Identifier:** `next_step`, `_end_state_steps`, `cmd_chain`, `_handoff_same_route`
- **File:** `core/hooks/handoff_file.py`
- **Identifier:** `_render`
- **File:** `core/commands/klaeren.md`, `core/commands/bauen.md`, `core/commands/pruefen.md` (neu)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| Übergabe-Datei (#739, `handoff_file.py`) | module | trägt den Stand zwischen den Rollen |
| `workflow.py resume`, `note`, `set-field`, `set-verdict`, `phase` | commands | vorhandene Mechanik, unverändert |
| `10-context`, `20-analyse`, `30-write-spec`, `40-tdd-red`, `50-implement`, `60-validate` | commands | die Rollen rufen sie auf, sie bleiben unverändert |
| `scripts/sync_skills.py`, `alias_sync.alias_content` | tooling | erzeugen Skills und Kurzbefehle |
| `hc send`, `hc kill` | extern (Herdr-App) | Meldung an die Auftraggeberin, Selbstschließen (nur im Befehlstext) |

Nicht Teil dieses Schritts: Weiterschalten durch ein Programm (#1159), „Needs you“ für wartende Sitzungen (#1176).

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/workflow.py` | MODIFY | Rollen-Schritte, Warum-Texte, Endzeile, `chain`, Weiche gegen Folgesitzungen |
| `core/hooks/handoff_file.py` | MODIFY | Abschnitt „Testen“ |
| `core/commands/klaeren.md`, `bauen.md`, `pruefen.md` | CREATE | Rollentexte |
| `skills/klaeren/SKILL.md`, `skills/bauen/SKILL.md`, `skills/pruefen/SKILL.md` | CREATE | Generat |
| `.claude/commands/klaeren.md`, `bauen.md`, `pruefen.md` | CREATE | Kurzbefehle (Generat) |
| `docs/befehle/rollen.md` | CREATE | Ablauf, kurzer Weg, Rückweg, Hintergründe |
| `docs/bedienung.md`, `README.md` | MODIFY | Anleitung (#1053), Befehlszahl |
| `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` | MODIFY | Version 4.68.0 (minor) |
| übrige `skills/*/SKILL.md` und `.claude/commands/*.md` | MODIFY | nur Versions-Marker (Generat) |
| `tests/test_rollen_uebergabe_1158.py`, `tests/test_rollen_befehle_1158.py` | CREATE | Tests |
| `tests/test_skills_sync.py` | MODIFY | 16 auf 19 Befehle, Einordnung in `REENTRY_WITH_SWITCH` |
| `tests/test_commands_slim_674.py`, `_678.py`, `_740.py` | MODIFY | Textbudgets für drei neue Befehle |
| `tests/test_alias_marker_position_251.py` | MODIFY | 15 auf 18 Kurzbefehle |

Nicht angefasst: `phase_listener.py`, `bash_gate.py`, `edit_gate.py`, `hooks/hooks.json`, `herdr_bridge.py`, `herdr_app.py`, `qa_gate.py`.

### Estimated Changes

| Anteil | LoC (hinzugefügt, Schätzung) |
|---|---|
| App-Code (`workflow.py` etwa 45, `handoff_file.py` etwa 12) | etwa 60 |
| Befehlstext (`core/commands`) | etwa 120 |
| Doku | etwa 90 |
| Tests | etwa 320 |
| Generat (Skills, Kurzbefehle, Versions-Marker) | etwa 400 |

Die Grenze von ±250 Zeilen gilt für App-Code und wird mit etwa 60 Zeilen in zwei Dateien eingehalten. Die Grenze von 4 bis 5 Dateien und der Gesamtumfang werden überschritten (rund 45 Dateien, rund 1000 Zeilen), fast ausschließlich durch Generat, Versions-Marker, Tests und Doku. Ein Zuschnitt in mehrere Auslieferungen ist nicht sinnvoll: Befehle ohne Weiche starten wieder doppelt, die Weiche ohne Befehle ist nicht nutzbar.

## Implementation Details

### 1. Kennzeichen

State-Feld `ablauf=rollen`, gesetzt durch `/klaeren` mit `workflow.py set-field ablauf rollen`. Nur genau dieser Wert zählt. Fehlt das Feld, gilt überall der heutige Ablauf. Kein neuer `workflow_type`; die Rollen laufen auf dem vollen Prozess (`feature`).

### 2. Nächster Schritt (`workflow.py`)

`next_step` berechnet wie heute und übersetzt bei `ablauf=rollen` nur die Slash-Schritte `/10-context` bis `/60-validate` nach der Phase:

| Phase | Rollenbefehl |
|---|---|
| 1 bis 3 | `/klaeren` |
| 4, 5, 6 | `/bauen` |
| 6b, 7 | `/pruefen` |

Unverändert und mit Vorrang: Freigabe-Schritt, Auto-Freigabe, Eskalation nach zweitem BROKEN, Nachprüfung nach neuem Hauptstand, `/99-reset`, Direkt-Schritt, `None`. `NEXT_WHY` erhält die drei Rollenbefehle. Übergabe-Datei, Statusvermerk, Fußzeilen-Prüfung und Herdr-Token lesen dieselbe Quelle und brauchen keinen eigenen Code.

In `_end_state_steps` gilt bei `ablauf=rollen` für die drei Rollenbefehle immer „❗ Du: `<Befehl> #N`“, auch im Auto-Modus, nach Auto-Freigabe und bei offenem autarkem Auftrag: Diese Sitzung führt den Schritt einer anderen Rolle nicht selbst aus. Ein gültiger Wartevermerk behält seine heutige Wirkung.

### 3. Genau eine Stelle startet

- `_handoff_same_route` liefert bei `ablauf=rollen` `none`. Das deckt Freigabe-Hook, `chain`, `handoff --same` und `model-switch --start`. `phase_listener.py` bleibt unverändert.
- `cmd_chain` liefert bei `ablauf=rollen` in `phase4_approved` `CHAIN=stop` und zusätzlich die Zeile `NEXT=/bauen #N`. Sonst bliebe im Auto-Modus `CHAIN=call`, und die Klären-Sitzung würde selbst weiterbauen.
- Das Ende von Bauen und Prüfen regelt der Befehlstext (keine neue Sperre).

### 4. Abschnitt „Testen“

State-Felder `test_command` und `test_env` (per `set-field`). Bei `ablauf=rollen` enthält die Übergabe-Datei den Abschnitt „## Testen“ mit den Zeilen „Testbefehl“ und „Testumgebung“; ein fehlender Wert steht als „nicht angegeben“ da. Die Felder sind reine Information: `qa_gate.py` und `qa-stamp` lesen weiterhin nur `qa_gate.test_command` aus der Konfiguration, damit eine Sitzung den vom Gate ausgeführten Befehl nicht selbst bestimmt. Die Grenzen 60 Zeilen und 4000 Byte bleiben.

### 5. Rollentexte

Gemeinsam für alle drei:

- Einstieg `/<rolle> #N`, optional gefolgt von `Auftraggeber <Terminal>`. Stand über `workflow.py resume N` und die Übergabe-Datei. Arbeitsordner ist der Worktree des Workflows.
- Die Rollenregeln gehen den Schlusszeilen der aufgerufenen Befehle vor.
- Die Sitzung startet nie die nächste (kein `handoff`, kein `model-switch --start`, keine Auftragskette, kein Befehl einer anderen Rolle).
- Am Ende Notizen (`note`, `note --offen`, `note --datei`) nachziehen. Die Übergabe-Datei schreibt sich bei jedem Speichern des Stands selbst.
- Mit Auftraggeber: Ergebnis samt nächstem Rollenbefehl per `hc send` melden, danach als letzte Handlung die eigene Sitzung schließen (neue App `hc kill <eigenes Terminal>`, altes herdr `herdr pane close $HERDR_PANE_ID`). Ohne Auftraggeber: offen bleiben und den nächsten Befehl in der Schlusszeile nennen. Wartet die Sitzung auf den PO, schließt sie sich nicht.
- Nachrichten an die Auftraggeberin enthalten keine Freigabe-, Anhalte- oder Override-Wörter, weil sie dort als Nutzertext gelesen werden.

`/klaeren` (Ergebnis: freigegebene Anforderung):

- Ohne Workflow: Einordnung nach den Regeln von `00-intake`. Kurzer Weg: ergibt sie Direkt oder Fast Track, wird `ablauf` nicht gesetzt, und die Sitzung arbeitet wie heute weiter. Nur beim vollen Prozess: `start --type feature`, `set-field ablauf rollen`.
- `10-context`, bei Bedarf `20-analyse`, `30-write-spec` samt PO-Briefing. `test_command`, `test_env` und betroffene Dateien eintragen.
- Vor der Freigabe-Frage: Notizen setzen, Kontext, Spec und Briefing committen. Erst danach die Freigabe zeigen. Nur diese Sitzung nennt das Freigabe-Wort. Die Autonomie-Einstellung gilt wie heute (`auto-approve`).
- Nach der Freigabe: melden und schließen bzw. `/bauen #N` nennen. Keine Tests, kein Code.

`/bauen` (Ergebnis: rote Tests, dann grüne Lösung):

- `40-tdd-red`, dann `50-implement` bis einschließlich Step 6. Die GREEN-Freigabe mit `go` wird im Rollenablauf nicht erfragt (Entscheidung des PO vom 17.12.2026, als Kommentar in #1158: „Ohne go“; verworfen: „go behalten“); `auto-green` darf wie heute greifen. Die unabhängige Prüfung folgt in eigener Sitzung.
- Keine Versions-Erhöhung. CHANGELOG-Eintrag unter `[Unreleased]`.
- Committen (`git commit` ohne vorangestelltes `cd`), dann `phase phase6b_adversary`.
- Nach einem BROKEN der Prüfung: genau die Befunde beheben, nicht committen (die Sperre erlaubt es nicht, sie wird nicht umgangen), dann `phase phase6b_adversary`.

`/pruefen` (Ergebnis: unabhängiges Urteil mit Belegen):

- Ändert keinen Code und keine Tests. Maßstab sind Spec, Issue und der Stand des Arbeitsordners gegen den Merge-Basis-Stand, einschließlich nicht committeter und neuer Dateien. Die Übergabe dient nur der Orientierung.
- `50-implement` ab Step 7; die Sitzung prüft selbst nach der Anleitung des Agenten `implementation-validator`. Verlangt eine Sperre den Teilagenten, wird er gestartet.
- VERIFIED: `60-validate` Step 1 bis 4 bis `phase8_complete`, danach committen.
- Nicht bestanden: zuerst `set-verdict BROKEN:<Grund> --source adversary` (auch vor einem `qa_gate.py`-Lauf, damit der Zähler stimmt), Befunde als `note --offen` und in einer Datei mit `note --datei`, `phase phase6_implement`; nächster Befehl ist `/bauen #N`. Beim zweiten BROKEN entscheidet der PO wie heute, die Sitzung bleibt offen.
- Hauptstand einholen und Versionsnummer gehören zum Ausliefern. Mit Auftraggeber liefert sie nicht selbst aus, sondern meldet „bereit zum Ausliefern“. Ohne Auftraggeber liefert die Sitzung nach den bestehenden Regeln von `60-validate` aus.

### 6. Befunde aus der Analyse, am Code geprüft, mit Entscheidung

1. **Commit nach BROKEN.** Belegt: `bash_gate._ticket_branch_exempt` gibt bei jedem gesetzten Verdict `False` zurück (`if verdict or ...`), und Block 5c sperrt dann den Commit in Phase 6 und 6b. Ein vorangestelltes `cd` schaltet die Ausnahme über `_RETARGET_RE` ebenfalls ab. Entscheidung: kein Gate-Umbau. Die Korrektur bleibt uncommittet im Arbeitsordner, Prüfen committet nach VERIFIED.
2. **Versions-Bump.** Der Entwurf aus #1157 legte ihn ins Bauen, was in der Erprobung eine zweite Nummer nach neuem Hauptstand erzwang. Entscheidung: Ausliefern, nicht Bauen und nicht Prüfen. Die vorhandene Rebase-Sperre (`bash_gate._rebase_gate`) bleibt; hält sie einen Commit auf, folgt die Rolle ihrer Meldung.
3. **Start der nächsten Rolle bis #1159** (Entscheidung Tech Lead). Eine Rollen-Sitzung startet nie selbst die nächste. Mit Auftraggeber meldet und schließt sie, ohne bleibt sie offen und nennt den Befehl. Das Starten übernimmt die Auftraggeberin, später das Programm aus #1159.
4. **Ohne `qa_gate.test_command`** gibt es weiterhin keinen `qa-stamp` (`cmd_qa_stamp` meldet `QA_STAMP=none`, `qa_gate.py --run` bricht ab). Entscheidung: unverändert, die Rolle nutzt den heute vorgesehenen Weg. Das neue State-Feld ersetzt die Konfiguration nicht.

### 7. Herdr-Vorlagen (`hc templates`): geprüft, verworfen

Geprüft am 17.12.2026 (`hc --skill`, `hc templates --help`): Vorlagen sind Markdown-Dateien je Rechner unter `~/.config/herdr-core/templates`, mit Startbefehl samt Modell und Anweisungstext. Auf dem MacBook fehlt der Ordner. Ein Plugin-Update bringt sie nicht mit, und im alten herdr sowie in Cloud-Sitzungen gibt es sie nicht. Sie reichen deshalb als Träger der Rollentexte nicht. Entscheidung: Rollentexte als Plugin-Befehle aus `core/commands` (ein Text, eine Quelle). Vorlagen mit eigenem Rollentext werden nicht angelegt; sollte #1159 Vorlagen nutzen, rufen sie nur den Befehl auf.

## Expected Behavior

- **Input:** `/klaeren #N`, `/bauen #N`, `/pruefen #N`, optional mit Auftraggeber-Terminal.
- **Output:** freigegebene Anforderung, gebaute Lösung, Urteil; Übergabe-Datei mit nächstem Rollenbefehl und Testangaben.
- **Side effects:** State-Felder `ablauf`, `test_command`, `test_env`; mit Auftraggeber eine Meldung und das Schließen der eigenen Sitzung.

## Known Limitations

- Selbstschließen, Meldung und das Unterlassen eines Folgestarts in Bauen und Prüfen stehen im Befehlstext; automatisch prüfbar ist nur der Text, nicht das Verhalten eines Modells.
- Aufgerufene Befehle nennen am Phasenende weiter ihre alten Folgebefehle; der Rollentext geht vor, die Fußzeilen-Prüfung verlangt den Rollenbefehl.
- Offene Punkte lassen sich nicht abhaken; behobene Befunde bleiben in der Übergabe stehen, bis ältere Notizen herausfallen.
- Im Rollenablauf wird beim Modellwechsel nur ein Hinweis ausgegeben (`SWITCH=hint`); das Modell wählt die Auftraggeberin. Die Stufe `deep` hängt an den alten Befehlsnamen und greift hier nicht.
- Bestehende globale Kurzbefehle auf einem Rechner werden nicht um neue ergänzt; ohne `--command-aliases` heißt der Befehl mit Plugin-Vorsatz `agent-os-openspec:klaeren`.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Jede Rolle startet mit einem Befehl, die Übergabe nennt nächsten Befehl, Dateien und Testangaben, der kurze Weg steht in der Anleitung
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given das Repo nach der Änderung / When `sync_skills.py --check` läuft und die Befehle gelesen werden / Then gibt es `klaeren`, `bauen`, `pruefen` als Befehl, Skill und Kurzbefehl ohne Abweichung, und jeder nennt `/<rolle> #42` sowie `workflow.py resume 42`.
  - Test: `tests/test_rollen_befehle_1158.py::test_three_role_commands_exist_in_sync`
- **AC-2:** Given ein Workflow mit `ablauf=rollen`, Spec, Kontext, Briefing, betroffenen Dateien, `test_command` und `test_env` / When der Stand gespeichert wird / Then nennt die Übergabe-Datei alle diese Angaben, den Abschnitt „Testen“ und den Rollenbefehl als nächsten Schritt und bleibt in 60 Zeilen und 4000 Byte.
  - Test: `tests/test_rollen_uebergabe_1158.py::test_handoff_contains_everything_for_next_role`
- **AC-3:** Given ein Workflow mit `ablauf=rollen` ohne Testangaben / When die Übergabe-Datei geschrieben wird / Then steht im Abschnitt „Testen“ bei Befehl und Umgebung „nicht angegeben“.
  - Test: `tests/test_rollen_uebergabe_1158.py::test_handoff_marks_missing_test_data`
- **AC-4:** Given ein Workflow ohne das Feld `ablauf` in jeder Phase / When nächster Schritt, Endzeile, Übergabe-Datei, `chain` und `handoff --same` ermittelt werden / Then entsprechen sie dem heutigen Verhalten, ohne Rollenbefehl und ohne Abschnitt „Testen“, auch wenn `test_command` gesetzt ist.
  - Test: `tests/test_rollen_uebergabe_1158.py::test_without_ablauf_nothing_changes`
- **AC-5:** Given ein Workflow mit `ablauf=rollen` / When der nächste Schritt je Phase ermittelt wird / Then lautet er in Phase 1 bis 3 `/klaeren`, in 4 bis 6 `/bauen` und in 6b und 7 `/pruefen`, jeweils mit Issue-Nummer.
  - Test: `tests/test_rollen_uebergabe_1158.py::test_role_step_per_phase`
- **AC-6:** Given ein Workflow mit `ablauf=rollen` in wartender Freigabe, nach zweitem BROKEN, mit `no-build` oder mit offener Nachprüfung / When der nächste Schritt ermittelt wird / Then erscheint derselbe Schritt wie ohne das Feld.
  - Test: `tests/test_rollen_uebergabe_1158.py::test_priority_steps_unchanged_in_roles`
- **AC-7:** Given `CONTEXT_HANDOFF=on` und ein ersetzter Sitzungsstart / When der PO in `phase3_spec` das nackte Freigabe-Wort schickt / Then wird die Freigabe gespeichert und mit `ablauf=rollen` keine Sitzung gestartet, ohne das Feld genau eine.
  - Test: `tests/test_rollen_uebergabe_1158.py::test_approval_starts_no_session_in_roles`
- **AC-8:** Given ein Workflow mit `ablauf=rollen` und abweichendem Zielmodell / When `handoff --same --start` und `model-switch --start` laufen / Then wird keine Sitzung gestartet und keine Weitergabe im State vermerkt.
  - Test: `tests/test_rollen_uebergabe_1158.py::test_no_start_via_handoff_or_model_switch`
- **AC-9:** Given ein Workflow mit `ablauf=rollen` in `phase4_approved` im Auto-Modus / When `chain 40-tdd-red` läuft / Then lautet die erste Zeile `CHAIN=stop` und die Ausgabe enthält `NEXT=/bauen #N`.
  - Test: `tests/test_rollen_uebergabe_1158.py::test_chain_ends_after_approval`
- **AC-10:** Given ein Workflow mit `ablauf=rollen` im Auto-Modus an einer Rollengrenze / When `endstate` läuft / Then ist die Zeile „❗ Du:“ mit dem Rollenbefehl und nicht „⏳ Läuft noch: Claude führt … selbst aus“.
  - Test: `tests/test_rollen_uebergabe_1158.py::test_endstate_names_po_at_role_boundary`
- **AC-11:** Given ein neuer Workflow mit `ablauf=rollen` / When er per Befehlen von Klären über Freigabe, Bauen, Prüfen mit `set-verdict BROKEN`, zurück ans Bauen, erneut Prüfen mit VERIFIED bis `phase8_complete` läuft / Then nennt jede Station den passenden Rollenbefehl, der Befund steht in der Übergabe und es wird keine Sitzung gestartet.
  - Test: `tests/test_rollen_uebergabe_1158.py::test_full_run_with_broken_return`
- **AC-12:** Given der Befehlstext `klaeren` / When er gelesen wird / Then setzt er `ablauf` nur beim vollen Prozess, beschreibt Direkt und Fast Track als kurzen Weg ohne Rollen, verlangt den Commit vor der Freigabe-Frage und trägt Testbefehl und Testumgebung ein.
  - Test: `tests/test_rollen_befehle_1158.py::test_klaeren_text_contract`
- **AC-13:** Given die Befehlstexte `bauen` und `pruefen` / When sie gelesen werden / Then verbietet `bauen` die Versions-Erhöhung, die `go`-Frage und den Commit nach BROKEN, und `pruefen` verbietet Code-Änderungen, prüft auch nicht committete Dateien und nennt den BROKEN-Rückweg; keiner der beiden nennt das Freigabe-Wort der Spec.
  - Test: `tests/test_rollen_befehle_1158.py::test_bauen_pruefen_text_contract`
- **AC-14:** Given die drei Rollentexte / When sie gelesen werden / Then verbietet jeder den Start der nächsten Sitzung und beschreibt mit Auftraggeber Meldung ohne Freigabe-Wörter und Selbstschließen, ohne Auftraggeber offen bleiben mit nächstem Befehl.
  - Test: `tests/test_rollen_befehle_1158.py::test_roles_never_start_the_next_one`
- **AC-15:** Given ein State mit `test_command` und eine Konfiguration ohne `qa_gate.test_command` / When `qa-stamp` und `qa_gate.py --run` laufen / Then führt nichts den State-Befehl aus; die Ergebnisse sind wie ohne das Feld.
  - Test: `tests/test_rollen_uebergabe_1158.py::test_state_test_command_is_never_executed`
- **AC-16:** Given die ausgelieferte Änderung / When Anleitung, CHANGELOG und Versionsstellen geprüft werden / Then beschreiben `docs/bedienung.md` und `docs/befehle/rollen.md` die drei Befehle, den kurzen Weg und den Rückweg, und die Version ist 4.68.0.
  - Test: `tests/test_rollen_befehle_1158.py::test_docs_and_version`

## Test Plan

Reihenfolge: zuerst rote Tests der Mechanik (Sitzungsstart auf der Ebene `herdr_bridge.start_session` ersetzen, nicht `_cmd_handoff_same`, damit die Weiche mitgeprüft wird), dann Weiche und Abschnitt „Testen“, dann Befehlstexte, zuletzt der Durchlauf samt BROKEN-Rückweg. Kein Test startet oder beendet echte Herdr-Sitzungen. Kein manueller Test.

- `pytest tests/test_rollen_uebergabe_1158.py tests/test_rollen_befehle_1158.py`
- Regression: `pytest tests/test_835_freigabe_handoff.py tests/test_skills_sync.py tests/test_commands_slim_740.py`, danach die volle Suite mit `-n 4`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Ein optionales State-Feld mit Rückfall auf das heutige Verhalten, ohne neue Sperre und ohne Migration. Die Richtung (führen statt erzwingen, je Rolle eine Sitzung) ist in #1156 festgehalten.

## Changelog

- 2026-12-17: Initial spec created
