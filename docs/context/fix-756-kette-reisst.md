# Kontext: fix-756-kette-reisst (Issue #756)

## Request Summary
Die autarke Auftragskette `739,740,742,741` stand am 2026-12-06 rund 80 Minuten. Die Vermutung im
Issue (Auftrag hängt am Arbeitsbereich, #740 nie gestartet) ist durch Protokolle widerlegt; der
Befund steht als Kommentar am Issue (2026-12-06).

## Belegter Ablauf (UTC)
- 07:26:01 #740 startet regulär in w38 (`handoff --start` der letzten #739-Sitzung, `STARTED=yes`).
- 09:03:01 Prüf-Teilagent von `/60-validate` führt `workflow.py chain 60-validate` aus
  (`CONTEXT_HANDOFF=on` → `STARTED=yes`): Doppelsitzung w38:p7. Der Teilagent erbt die Umgebung
  der Hauptsitzung (`HERDR_PANE_ID=w38:p5`), der Vermerk `handoff_same.pane` nennt also die echte Sitzung.
- 09:05:00 echte Sitzung schließt die Doppelsitzung (`herdr pane close w38:p7`).
- 09:06:14 der abgekoppelte Läufer `handoff-cleanup w38:p5` (gestartet von der Doppelsitzung per
  SessionStart) schließt den Tab der echten Sitzung, als sie mit ⏳ idle auf Hintergrundarbeit wartet.
- 10:27 Wiederholung in w3C (Teilagent ruft `chain 50-implement`), von der #740-Sitzung bereinigt.
- Nebenbefund: Auftrag je Arbeitsbereich als eigene Kopie; `herdr-w20.json` zeigte weiter `NEXT=739`.

## Related Files
| Datei | Stelle | Rolle |
|---|---|---|
| `core/hooks/herdr_bridge.py` | `run_handoff_cleanup` (~1392), `_hc_settled` (~1230), `_hc_handed_over` (~1282), `_hc_marker_for`, `_hc_close`, `_hc_pane_info`, `start_predecessor_cleanup` (~1146) | Läufer, der die Vorgängerin schließt; prüft nie, ob die Nachfolgerin (eigenes Pane `me`) noch existiert |
| `core/hooks/workflow.py` | `cmd_handoff` (~6942), `_cmd_handoff_same` (~6905), `_handoff_same_start` (~6851) | Start der Übergabe; kein Schutz gegen Aufruf aus Teilagenten |
| `core/hooks/bash_gate.py` | PreToolUse Bash | Ort für die Sperre „Übergabe-Start nicht aus Teilagenten“ (Kern-Gate, kein neuer Hook) |
| `core/hooks/hook_utils.py` | `auftrag_mark_done` (~3398), `auftrag_path`, `auftrag_owner_key` (~3002) | hakt nur in der eigenen Kopie ab |
| `core/commands/60-validate.md`, `core/agents/*` | Briefe der Prüf-Teilagenten | NICHT anfassen (parallel #740 kürzt core/commands) |

## Existing Patterns
- Läufer ist fail-open und stumm: jede Unsicherheit → Log-Zeile `handoff-cleanup: …, nichts geschlossen` (`_pp_log`).
- `pane get <id>` (`_hc_pane_info`) liefert `{}` bei Fehler/fehlender Pane; `_ss_verified` nutzt dasselbe als Existenzprüfung.
- Tests mit Fake-herdr: `tests/test_*handoff*`, `tests/test_*cleanup*` (Fake-Binary über `HERDR_BIN_PATH`).
- Auftragsdateien: `<Haupt-Repo>/.claude/auftrag/<key>.json`, Schreiben atomar (`atomic_write_text`), Lesen über `read_state_text`.

## Dependencies / Dependents
- `chain` (neu mit #740, 4.38.0) ruft im Übergabefall die bestehende Übergabe auf; die #740-Sitzung baut keine eigene Sicherung und verlässt sich auf die Sperre aus #756 (Absprache 2026-12-06). Die Sperre muss daher `workflow.py chain` mit abdecken.
- Vor Implementierung auf 4.38.0 aufsetzen (origin/main nachziehen).

## Existing Specs
`docs/specs/` zu #694 (handoff-cleanup), #696 (handoff --same), #716, #719, #743, #613 (Auftrag je Sitzung).

## Risks
- Offen zu klären in der Analyse: Trägt die PreToolUse-Eingabe bei Aufrufen aus Teilagenten ein Feld (`agent_id`/`agent_type`), an dem `bash_gate.py` sie erkennt? Empirisch prüfen, nicht annehmen.
- Fall „Doppelsitzung lebt noch, Vorgängerin arbeitet weiter“ deckt die Existenzprüfung allein nicht ab; dafür ist die Sperre an der Quelle nötig.
- `auftrag_mark_done` über alle Kopien: nur `status` der einen Nummer ändern, Besitzer-Vermerk fremder Dateien nicht überschreiben; Symlinks und kaputte Dateien überspringen.
- Gate-Code: hohes Risiko → Adversary mit mindestens 2 Runden.

## Lösungsskizze (Stand Ende Phase 1, in /20-analyse zu prüfen)
1. **Sperre an der Quelle** (`bash_gate.py`): Bash-Aufruf aus einem Teilagenten mit `workflow.py handoff … --start` (auch `--same --start`) oder `workflow.py chain` → Exit 2 mit Klartext „Übergabe nur aus der Hauptsitzung“. Erkennung des Teilagenten über die Hook-Eingabe; Feldname empirisch belegen (Kandidaten `agent_id`, `agent_type`). Ohne belastbares Feld: Alternative suchen, nicht raten.
2. **Läufer** (`run_handoff_cleanup`): unmittelbar vor `_hc_close` per `pane get <me>` prüfen, dass die Nachfolgerin noch existiert; sonst Log `handoff-cleanup: Nachfolgerin <me> existiert nicht mehr, nichts geschlossen`.
3. **Auftrag** (`auftrag_mark_done`): Nummer zusätzlich in allen anderen Kopien unter `.claude/auftrag/*.json` und in `.claude/auftrag.json` auf `done` setzen (nur das Statusfeld, Rest der Datei unverändert).
4. **Test** laut Issue: Fake-herdr über die Kette (Issue A mit zwei Phasen-Übergaben → Issue B startet; A in der Ursprungskopie abgehakt) plus Regressionstests für 1 und 2 (Ablauf vom 2026-12-06 nachgestellt).

## Absprachen
- #740-Sitzung (w3C) hat Läufer und Doppelsitzung um 10:3x selbst bereinigt; #740 geht als 4.38.0 raus, `chain` ohne eigene Sicherung. Orchestrator Epic #734 (w20) ist über den Befund informiert.
- Einzelauftrag: nach Auslieferung von #756 kein weiteres Issue starten.

## Analysis

**Type:** Bugfix (Ursache durch Protokolle belegt, siehe oben; keine neue Ursachensuche nötig).

### Empirischer Beleg zur offenen Frage (2026-12-06)
Probelauf mit eigenem PreToolUse-Hook (`claude -p --settings <probe>`, Hauptsitzung und Teilagent je ein Bash-Aufruf):
- Hauptsitzung: Eingabe enthält **weder** `agent_id` **noch** `agent_type`.
- Teilagent: Eingabe enthält `agent_id` (z. B. `ad362b7615f057c8e`) und `agent_type` (`general-purpose`); `session_id` und `transcript_path` sind identisch zur Hauptsitzung.
- Doku (code.claude.com/docs/en/hooks, „Common input fields“): `agent_id` = „Unique identifier for the subagent or in-process teammate the hook fires in“; `agent_type` ist auch in einer Hauptsitzung mit `claude --agent <name>` gesetzt.
- **Entscheidung:** Erkennungsmerkmal ist allein ein nicht leeres `agent_id`. `agent_type` wird nicht verwendet (Fehlalarm bei `--agent`-Hauptsitzungen).
- Zugriff im Gate: `get_tool_input()` legt die ganze Eingabe in `hook_utils._STDIN_PAYLOAD` ab; kein neuer Lesepfad nötig. Mit `CLAUDE_TOOL_INPUT` (Env-Weg, Tests) gibt es kein `agent_id` → erlaubt (fail-open).

### Affected Files
| Datei | Change | Inhalt |
|---|---|---|
| `core/hooks/bash_gate.py` | MODIFY | Neuer Schutz-Schritt früh in `main()` (bei den 1b/1c-Schutzprüfungen, gilt auch ohne Workflow und bei `framework_disabled()`): `agent_id` gesetzt UND ein Segment ruft `workflow.py` mit `handoff` + `--start` oder mit `chain` auf → `block()` mit Klartext „Übergabe nur aus der Hauptsitzung; Teilagenten starten keine Sitzungen“. Kein Override-Ausweg nötig (ein Teilagent hat nie einen legitimen Grund). Erkennung über `_git_segments`, schlichte Token-Prüfung, keine Anti-Umgehungs-Mechanik (Leitlinie #734: Leitplanke gegen Versehen). |
| `core/hooks/herdr_bridge.py` | MODIFY | `run_handoff_cleanup`: nach `_hc_settled`/`_hc_handed_over`, unmittelbar vor `_hc_close`, `_hc_pane_info(binary, me)` prüfen; leer → Log `handoff-cleanup: Nachfolgerin <me> existiert nicht mehr, nichts geschlossen`, kein Schließen. |
| `core/hooks/hook_utils.py` | MODIFY | `auftrag_mark_done`: nach dem Abhaken der eigenen Kopie alle weiteren Kopien (`.claude/auftrag/*.json`, `.claude/auftrag.json`) durchgehen; nur `issues[].status` der einen Nummer auf `done`, Rest der Datei (Besitzer-Vermerk, Zeitstempel, Reihenfolge) unverändert, atomar schreiben; Symlinks, kaputte und fremdformatige Dateien überspringen; wirft nie. Rückgabe: True, wenn in mindestens einer Kopie abgehakt wurde (so funktioniert `queue done` auch aus einer Sitzung ohne eigene Kopie). |
| `tests/test_fix_756_kette.py` | CREATE | (a) Gate: Teilagent + `handoff --start` / `handoff --same --start` / `chain <x>` → Exit 2; Hauptsitzung dieselben Befehle → erlaubt; Teilagent + `handoff` ohne `--start`, `status`, `context` → erlaubt. (b) Läufer mit Fake-herdr: Nachfolgerin fehlt → nichts geschlossen (Ablauf vom 2026-12-06); Nachfolgerin da → wie bisher. (c) Auftrag: Abhaken in Kopie B aktualisiert Ursprungskopie A, Besitzer-Vermerk von A bleibt; kaputte Datei und Symlink werden übersprungen. (d) Kette laut Issue: Issue A mit zwei Phasen-Übergaben → Issue B startet, A in der Ursprungskopie abgehakt. |
| `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` (Versionszeile) | MODIFY | Patch-Version auf dem dann aktuellen Hauptstand (4.37.1, bzw. 4.38.1, falls #740 vorher ausgeliefert ist). |

Nicht anfassen: `core/commands/*`, `core/agents/*`, `skills/*` (parallel #740).

### Scope / Risk
- Umfang: 3 Code-Dateien, rund 80–120 Zeilen Code, rund 250–300 Zeilen Tests.
- Risiko: **mittel**. Gate-Code ist zentral, aber die neue Prüfung greift nur bei gesetztem `agent_id` und zwei eng umrissenen Befehlen; für die Hauptsitzung ändert sich nichts. Läufer-Änderung macht ihn nur vorsichtiger (schlimmster Fall: Vorgängerin bleibt offen, dafür gibt es den Rückfall-Befehl). Auftrags-Änderung schreibt in fremde Dateien, aber nur ein Statusfeld.
- Prozess: voller Ablauf mit Gegenprüfung (Gate-Code).

### Technical Approach (Reihenfolge)
1. Auf aktuellen Hauptstand aufsetzen (Stand 2026-12-06 Analyse: `origin/main` = 4.37.0, #740/4.38.0 noch nicht ausgeliefert; vor Implementierung erneut prüfen. `chain` existiert hier noch nicht; die Sperre wird trotzdem für `chain` gebaut und per Gate-Test geprüft, der Befehl selbst muss dafür nicht existieren).
2. RED-Tests (a)–(d), dann Gate, Läufer, Auftrag.
3. Versions-Bump im selben PR.

### Befunde gegen den Plan
- Die Sperre kann nicht in `workflow.py` selbst sitzen: Teilagenten erben die Umgebung der Hauptsitzung, im Prozess gibt es kein Unterscheidungsmerkmal. Nur die Hook-Eingabe trägt `agent_id`.
- Existenzprüfung allein reicht nicht (Fall 10:27: Doppelsitzung lebte noch); deshalb beide Maßnahmen.
- `_hc_pane_info` liefert `{}` auch bei kurzzeitigem herdr-Fehler → dann bleibt die Vorgängerin offen. Bewusst akzeptiert (fail-safe, Rückfall-Befehl vorhanden).
- Hintergrund-Teilagenten und Forks tragen laut Doku ebenfalls `agent_id`; nur für `general-purpose` empirisch belegt.

### Dependencies
`workflow.py chain` (#740) verlässt sich auf diese Sperre. Kein Import-Zuwachs: `_STDIN_PAYLOAD`, `_git_segments`, `_hc_pane_info`, `atomic_write_text` sind vorhanden.

### Open Questions
Keine an den PO. Alles Technische ist entschieden.
