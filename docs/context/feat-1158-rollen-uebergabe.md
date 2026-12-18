# Context: feat-1158-rollen-uebergabe (#1158, Schritt 2/5 aus #1156)

## Request Summary
Die Rollen Klären, Bauen, Prüfen und die Übergabe zwischen ihnen werden fester Bestandteil
des Plugins: ein Befehl je Rolle, alles Nötige steht in der Übergabe. Kurzer Weg für kleine
Aufgaben beschrieben. Der heutige Ablauf bleibt unverändert.

## Vorgaben (bindend)
- Quelle: #1157 (Bericht und Entwurf der Rollentexte), #1158/#1156 Kommentare vom 17.12.
- Genau eine Stelle startet den nächsten Schritt. `_approval_handoff` startet im neuen Ablauf nicht.
- Übergabe und Commit liegen vor der Freigabe-Frage auf der Platte.
- Übergabe nennt Testumgebung und Testbefehl.
- Nur die wartende Sitzung nennt das Freigabe-Wort; fertige Sitzungen schließen sich.
- Einholen des Hauptstands und Versionsnummer gehören zum Ausliefern, nicht zum Prüfen.
- Mitdenken: Prüfung findet Fehler, zurück ans Bauen.
- Führen statt erzwingen: der neue Ablauf kommt ohne neue Sperren aus.

## Nicht in diesem Schritt
- „Needs you“ für wartende Sitzungen: #1176 (aktiv), darauf aufsetzen.
- Weiterschalten der Schritte: #1159.

## Related Files
| File | Relevance |
|------|-----------|
| `core/hooks/handoff_file.py` | Übergabe-Datei (`_render` :122, `write_handoff` :195); Grenzen 60 Zeilen / 4000 Byte; Testbefehl fehlt |
| `core/hooks/phase_listener.py` | `_approval_handoff` :623, Aufruf :869; Doppelstart-Quelle |
| `core/hooks/workflow.py` | `cmd_handoff` :8722, `handoff_prompt` :8167, `handoff_route` :8202, `_write_handoff_file` :2782 |
| `core/hooks/herdr_bridge.py` / `herdr_app.py` | Sitzungsstart (`start_session` :1031, `_anlegen` :137) |
| `core/commands/*.md`, `scripts/sync_skills.py` | Befehlsquelle und Generat (skills, Kurz-Aliasse) |
| `tests/test_skills_sync.py`, `tests/test_commands_slim_740.py` | pinnen Befehlsanzahl (16) und Textbudgets |
| `README.md`, `docs/bedienung.md`, `docs/befehle/` | Anleitung, mitzuändern (#1053) |

## Existing Patterns
- Ein Text, eine Quelle: `core/commands` → generierte `skills`; so sind Befehle auf jedem Rechner vorhanden.
- Übergabe-Datei wird automatisch aus dem Workflow-State geschrieben (#739); Notizen mit `decision`/`open`/`file`.
- `hc templates` liegt je Rechner unter `~/.config/herdr-core/templates` (auf dem MacBook leer) und
  käme nicht mit dem Plugin mit.

## Existing Specs
- `docs/specs/feat-739-uebergabe-datei.md`, `feat-696-handoff-phasenwechsel.md`, `feat-694-handoff-tab.md`
- Tests Freigabe-Übergabe: `tests/test_835_freigabe_handoff.py`; Herdr-App: `tests/test_herdr_app_uebergabe_1116.py`

## Risks & Considerations
- `phase_listener.py` verarbeitet die Freigabe (Intake: Sicherheit „ja im Zweifel“).
- Woran erkennt der Hook den neuen Ablauf? Braucht ein Merkmal im Workflow-State; fehlt es, gilt heute.
- Rollentext per Startauftrag darf keine Freigabe-/Stopp-Wörter enthalten (Nutzertext wird gescannt),
  daher Text als Befehl/Datei, Auftrag verweist nur darauf.
- Zeilengrenze (4–5 Dateien, ±250 App-Zeilen) ist in der Analyse zu schätzen, ggf. Zuschnitt.

## Analysis

**Art:** Feature. **Risiko:** mittel (viele Leser des „nächsten Schritts“; Freigabe-Verarbeitung bleibt unangetastet).

### Varianten (Schätzungen)
| Frage | Gewählt | Verworfen |
|---|---|---|
| Kennzeichen | State-Feld `ablauf=rollen` (~30 Zeilen) | neuer `workflow_type` (60–100, alle Typ-Zweige betroffen); ohne Merkmal (Hook-Start bliebe) |
| Rollentexte | drei Plugin-Befehle `klaeren`, `bauen`, `pruefen` (~120 Zeilen Text) | `hc templates` (je Rechner, kommt nicht mit dem Plugin) |
| Testbefehl/-umgebung | State-Felder `test_command`, `test_env`, Abschnitt „Testen“ (~15) | als Notiz (fällt zuerst weg, 300 Zeichen) |
| Kurzer Weg | beschreiben: `direct`/`feature-fast` ohne `ablauf`, wie heute | eigener Rollenweg (zweite Logik) |

### Technischer Ansatz
- Klären setzt nach `start`: `set-field ablauf rollen`. Ohne Feld gilt überall der heutige Ablauf.
- Eine Stelle gegen Folgesitzungen: `workflow.py:_handoff_same_route` liefert bei `rollen` `none` (deckt Freigabe-Hook, `chain`, `model-switch --start`). `phase_listener.py` bleibt unverändert.
- Bei `rollen` zusätzlich: `next_step` nennt `/klaeren` (Phase 1–3), `/bauen` (4–6), `/pruefen` (6b, 7); Freigabe und Eskalation behalten Vorrang. `chain` endet nach der Freigabe; Fußzeile nennt den PO.
- Zurück ans Bauen ohne neuen Code: `set-verdict BROKEN`, `note --offen`, `note --datei`, `phase phase6_implement`.
- Eine Änderung: `workflow.py`, `handoff_file.py`, drei Befehle (~180 Zeilen), dazu Doku, Generat, Tests (Befehlsanzahl 16→19, Textbudget `test_commands_slim_740.py`).
- Reihenfolge: rote Tests Mechanik (auf `herdr_bridge.start_session` ersetzen, nicht `_cmd_handoff_same`), Weiche, Abschnitt „Testen“, Befehle, Durchlauf samt BROKEN-Rückweg.

### In der Spec zu behandeln (Befunde, teils noch am Code zu belegen)
1. Nach BROKEN greift die Commit-Ausnahme des Ticket-Zweigs nicht (`bash_gate.py:2204`). Entscheidung: kein Gate-Umbau; Prüfen committet nach VERIFIED.
2. Versions-Bump gehört zum Ausliefern, nicht in „Bauen“ (Abweichung vom Entwurf #1157).
3. Bis #1159 startet der PO die nächste Rolle selbst; das Selbstschließen fertiger Sitzungen ist damit abzustimmen.
4. Ohne `qa_gate.test_command` gibt es weiter keinen `qa-stamp`.
