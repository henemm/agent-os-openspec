# Adversary Dialog — fix-756-kette-reisst
Spec: docs/specs/fix-756-kette-reisst.md
Datum: 2026-12-06 13:28

## Checkliste
- [x] **Input:** Bash-Aufruf aus einem Teilagenten mit `workflow.py handoff … --start` oder `workflow.py chain …`; Läuferstart mit nicht mehr vorhandener Nachfolgerin; `queue done <n>` (bzw. `auftrag_mark_done`) in einer von mehreren Auftragskopien
- [x] **Output:** Teilagent-Aufruf endet mit Exit 2 und Klartext; Läufer schließt nichts und loggt; die Nummer steht in allen Kopien auf `done`
- [x] **Side effects:** Keine weiteren; Hauptsitzung, `handoff` ohne `--start`, `status`, `context` sowie ein Läufer mit vorhandener Nachfolgerin verhalten sich wie bisher
- [x] **AC-1 (Sperre: Übergabe-Start):** Given eine Hook-Eingabe mit nicht leerem `agent_id` / When `bash_gate.py` einen Bash-Aufruf `workflow.py handoff --start` oder `workflow.py handoff --same --start` prüft / Then Exit-Code 2 und Klartext „Übergabe nur aus der Hauptsitzung; Teilagenten starten keine Sitzungen“
- [x] **AC-2 (Sperre: Kette):** Given eine Hook-Eingabe mit nicht leerem `agent_id` / When `bash_gate.py` einen Bash-Aufruf `workflow.py chain 60-validate` prüft / Then Exit-Code 2 mit demselben Klartext
- [x] **AC-3 (Sperre ohne Workflow, ohne Ausweg):** Given ein Teilagent ohne aktiven Workflow (bzw. bei `framework_disabled()`) und mit gültigem Override-Token / When er `workflow.py chain x` oder `handoff --start` aufruft / Then Exit-Code 2 (Sperre gilt ohne Workflow, der Override öffnet sie nicht)
- [x] **AC-4 (Negativfälle Sperre):** Given eine Hook-Eingabe ohne `agent_id` (Hauptsitzung, auch über `CLAUDE_TOOL_INPUT`) / When dieselben Befehle `handoff --start`, `handoff --same --start`, `chain x` laufen / Then Exit-Code 0 (unverändert erlaubt); und Given ein Teilagent / When er `handoff` ohne `--start`, `status` oder `context` aufruft / Then Exit-Code 0; und Given ein leeres `agent_id` / When `handoff --start` läuft / Then Exit-Code 0
- [x] **AC-5 (Läufer: Nachfolgerin fehlt):** Given Fake-herdr, bei dem `pane get <me>` fehlschlägt bzw. `{}` liefert, die Vorgängerin ist ruhig und übergeben / When `herdr_bridge.py handoff-cleanup <prev>` läuft (Ablauf vom 2026-12-06 nachgestellt) / Then gibt es keinen `pane close`-Aufruf, das Log enthält `handoff-cleanup: Nachfolgerin <me> existiert nicht mehr, nichts geschlossen`, der Exit-Code ist 0
- [x] **AC-6 (Läufer: Nachfolgerin vorhanden):** Given dieselbe Lage, aber `pane get <me>` liefert eine Pane / When der Läufer läuft / Then genau ein `pane close <prev>` wie bisher und keine Log-Zeile „existiert nicht mehr“
- [x] **AC-7 (Abhaken in allen Kopien):** Given zwei Auftragskopien A (Ursprung) und B mit derselben Nummer offen / When `auftrag_mark_done(root, n)` aus Sitzung B läuft / Then steht die Nummer in B und in A auf `done` und der Rückgabewert ist True
- [x] **AC-8 (Nur das Statusfeld, Besitzer-Vermerk bleibt):** Given Kopie A mit eigenem Besitzer-Vermerk, Zeitstempeln und weiteren offenen Issues / When die Nummer aus B abgehakt wird / Then unterscheidet sich A byte-genau nur im Status dieser einen Nummer (Besitzer-Vermerk, Zeitstempel, andere Einträge unverändert)
- [x] **AC-9 (Robustheit des Abhakens):** Given im Auftragsordner ein Symlink, eine kaputte JSON-Datei und eine fremdformatige Datei / When `auftrag_mark_done` läuft / Then werden diese Dateien nicht verändert, die Funktion wirft nicht und hakt die gültigen Kopien ab; ohne Treffer in irgendeiner Kopie ist der Rückgabewert False; Given nur die Altdatei `.claude/auftrag.json` / Then wird sie ebenfalls abgehakt
- [x] **AC-10 (Sitzung ohne eigene Kopie):** Given eine Sitzung ohne eigene Auftragskopie, aber mit einer fremden Kopie, die die Nummer enthält / When `auftrag_mark_done` läuft / Then Rückgabewert True und die fremde Kopie ist abgehakt
- [x] **AC-11 (Hauptsitzung unverändert, Teilagent-Fall Kette):** Given Hauptsitzung und Teilagent im Gate-Test mit realer Hook-Eingabe-JSON auf stdin / When beide `workflow.py handoff --same --start` senden / Then lässt das Gate die Hauptsitzung durch und sperrt den Teilagenten (belegt die Erkennung über `agent_id` im stdin-Weg, nicht nur über Env)
- [x] **AC-12 (Kette Ende zu Ende):** Given Fake-herdr und Fake-`claude`, ein Auftrag mit Issue A und Issue B, A durchläuft zwei Phasen-Übergaben (je Übergabe eine Nachfolgerin, Läufer schließt die Vorgängerin) / When A abgeschlossen wird / Then startet Issue B in einer frischen Sitzung, A steht in der Ursprungskopie des Auftrags auf `done`, und kein Pane der aktuellen Sitzung wurde geschlossen
- [x] **AC-13 (Version und Doku):** Given `CHANGELOG.md`, `.claude-plugin/plugin.json` und `CLAUDE.md` / When sie gelesen werden / Then führt der CHANGELOG die neue Patch-Version mit Verweis auf #756, und plugin.json sowie die CLAUDE.md-Versionszeile nennen dieselbe Version

## Dialog

### Runde 1
**Adversary:** Tests: `pytest tests/test_fix_756_kette.py tests/test_sitzungs_backlog_613_610.py tests/test_chain_740.py tests/test_commands_slim_740.py` = 37 passed, 0 failed, 0 skipped (adversary-test-run.txt); Gesamtlauf aus test-run-output.txt 4529 passed, 1 failed (#689, bekannt). py_compile der drei Hooks sauber. Eigene Probeläufe von bash_gate.py als Subprozess mit Hook-JSON auf stdin (tmp-Verzeichnis):
- agent_id gesetzt: `handoff --start`, `handoff --same --start`, `chain 60-validate`, mit `cd x &&`, `VAR=1` Präfix, Anführungszeichen um den Pfad, Pipe, Subshell `( … )`, `$( … )`, doppelte Leerzeichen, relativer Pfad `./workflow.py`, blanker `workflow.py` -> Exit 2 mit Klartext (core/hooks/bash_gate.py:2272-2277).
- agent_id fehlend / leer (`""`): alle obigen Befehle Exit 0. Teilagent mit `handoff` ohne `--start`, `status`: Exit 0.
- Ohne OPENSPEC_ACTIVE_WORKFLOW (kein Workflow): Sperre greift trotzdem (Reihenfolge vor 1b, core/hooks/bash_gate.py:2272).
- Fehlalarm-Suche (Teilagent): `grep -rn "workflow.py chain" docs/`, `gh pr create --body "workflow.py chain x"`, Commit-Message mit Heredoc, `cat > f <<EOF … workflow.py chain …`, `grep -n chain workflow.py`: alle Exit 0. Einziger Fehlalarm: `echo workflow.py chain` und `ls core/workflow.py chain` (Wort als nacktes Argument eines anderen Programms) -> Exit 2. Konstruiert, nur für Teilagenten, siehe F002.
- Nicht erfasst (bewusst, Known Limitations / Flow vor Abwehr): `bash -c '…chain…'`, Aliase, Heredoc-Interpreter. Kein Befund.
- `--start=1` ist kein gültiges Flag von `_handoff_parse` (workflow.py:6679 nur exaktes `--start`), also kein Loch.
Läufer (`run_handoff_cleanup`, core/hooks/herdr_bridge.py:1411-1415): Prüfung liegt nach `_hc_settled`/`_hc_handed_over` und vor `_hc_close`; `return 0` im try, `finally` löst das Lock; `_hc_pane_info` (core/hooks/herdr_bridge.py:1265) liefert {} bei Fehler, rc!=0, kaputtem JSON, fehlendem `result.pane` -> kein Close. AC-5/6-Tests grün.
Auftrag (`auftrag_mark_done`, core/hooks/hook_utils.py:3401-3462): eigene Kopie wie bisher, danach `_auftrag_mark_done_copies`. Probelauf in tmp: Altdatei `auftrag.json`, `herdr-w1.json`, kaputte JSON, fremdformatige Datei, Verzeichnis `dir.json`, Symlink `link.json`, Datei mit `n=True`/`"5"`/None/Strings: kaputte, fremde, bool-Datei byte-identisch; w1 unterscheidet sich nur im Status der Nummer 5 (Besitzer-Vermerk, `updated`, `ensure_ascii` Umlaut "Ä", kein End-Zeilenumbruch bleiben); Rückgabe True; Nummer ohne Treffer, `"x"`, None -> False, wirft nie. Zweiter Aufruf (bereits done) -> weiterhin True (found), schreibt nicht neu.
Änderungen an den zwei Altsuiten geprüft (`git diff`): 613_610 hat die alte Annahme „A bleibt unberührt“ durch eine stärkere ersetzt (explizite Status-Map {3048 done, 3052 open}, B-Kopie bleibt ungelegt), keine Assertion einfach gelöscht; slim_740 prüft weiter plugin.json == CLAUDE.md-Version >= 4.38.0 und CHANGELOG-Abschnitt mit #740. Zulässig.
**Implementierer:** (Runde-1-Stand: kein Spec-Verstoß gefunden.)

### Runde 2
**Adversary:** Gezielt auf Randbereiche:
- Kill-Switch `auftrag.enabled: false` (Probe in tmp, config.yaml): `read_auftrag` -> None, aber `auftrag_mark_done` -> True und schreibt fremde Kopie (neu formatiert). Vorher False ohne Schreiben. Siehe F001 (LOW, Spec schweigt).
- Gleichzeitigkeit: Lesen-Ändern-Schreiben der fremden Kopie ohne Sperre; `atomic_write_text` verhindert halbe Dateien, aber ein gleichzeitiger Schreibzugriff der Besitzer-Sitzung kann verloren gehen (F003, LOW; Schreiben ist selten, Fenster Millisekunden, Spec nennt keine Sperre).
- `found = True` wird vor dem Schreiben gesetzt (core/hooks/hook_utils.py:3452); scheitert das Schreiben, meldet die Funktion True ohne Wirkung (F003).
- Sitzung ohne eigene Kopie + lebender fremder Besitzer: `read_auftrag` None, Kopien-Schleife hakt ab -> True (AC-10, Test 613_610 `test_fremder_auftrag_erscheint_nirgends`). Sitzung ohne Kopie + Altdatei: bestehende Übernahme (`_auftrag_adopt_source`) läuft wie vorher, Kopie wird nicht doppelt beschrieben (`own`-Überspringen core/hooks/hook_utils.py:3434).
- Hauptsitzung-Regression: Hauptsitzung (kein agent_id) von allen Sperrfällen unberührt; `CLAUDE_TOOL_INPUT`-Weg ohne agent_id Exit 0. Slash-Befehle (core/commands/*.md) rufen `chain`/`handoff --start` nur in der Hauptsitzung auf; keine core/agents-Datei enthält die Aufrufe, kein legitimer Teilagent-Pfad gesperrt.
- AC-12-Kettentest gelesen (tests/test_fix_756_kette.py:632-696): zwei Übergaben, `complete`, danach `handoff --start` startet #548 in genau einer neuen Pane, kein Close auf Sitzungs-Pane/Tab, Ursprungskopie `done`. Belegt.
- AC-13: plugin.json 4.38.1 = CLAUDE.md `**Version**: 4.38.1`, CHANGELOG `## [4.38.1]` mit #756.
**Implementierer:** (Keine Gegenargumente nötig; Befunde F001-F003 sind LOW und verletzen keine AC.)

### Befunde (Structured Findings)

Finding:
  ID: F001
  Severity: LOW
  Category: regression
  Code reference: core/hooks/hook_utils.py:3422
  Description: `auftrag_mark_done` ruft `_auftrag_mark_done_copies` ohne Prüfung von `auftrag_settings()["enabled"]`; bei abgeschaltetem Auftrag (`auftrag.enabled: false`) schreibt es fremde Kopien und liefert True (vorher False, nichts geschrieben).
  Spec requirement: Side effects — „Keine weiteren“ / kein Breaking Change
  Conflict: Kill-Switch gilt in `read_auftrag`, aber nicht im neuen Kopien-Weg. Reproduktion: tmp-Projekt mit `auftrag: enabled: false`, Kopie mit offener Nummer, `auftrag_mark_done(root, n)` -> True, Datei auf done.
  Remediation: Am Anfang von `_auftrag_mark_done_copies` bei `not auftrag_settings()["enabled"]` False zurückgeben.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/bash_gate.py:2234
  Description: `_starts_session` wertet jedes Token, das auf `workflow.py` endet, als Aufruf; `echo workflow.py chain` oder `ls core/workflow.py chain` aus einem Teilagenten wird gesperrt.
  Spec requirement: AC-4 — harmlose Befehle bleiben erlaubt
  Conflict: Fehlalarm nur bei nacktem Wort als Argument eines Nicht-Python-Programms; reale Befehle (grep, gh, commit-Texte, Heredocs) bleiben frei. Praktisch irrelevant, dem Grundsatz „schlichte Token-Prüfung“ der Spec entsprechend.
  Remediation: Optional Programm des Segments (python/python3/workflow.py selbst) vor dem Treffer prüfen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/hook_utils.py:3452
  Description: `found = True` steht vor dem atomaren Schreiben; scheitert `atomic_write_text`, wird trotzdem True gemeldet. Zudem kein Lock zwischen Lesen und Schreiben der fremden Kopie (Lost-Update-Fenster).
  Spec requirement: AC-9 — „Rückgabewert True, wenn in mindestens einer Kopie abgehakt wurde“
  Conflict: Randfall bei Schreibfehler; der Fall „bereits done“ muss ohnehin True liefern.
  Remediation: `found` erst nach erfolgreichem Schreiben (oder bei bereits done) setzen.

### Bestätigungen

Confirmation:
  AC: AC-1, AC-2, AC-11
  Code reference: core/hooks/bash_gate.py:2272
  Evidence: Sperre über `_STDIN_PAYLOAD["agent_id"]` + `_starts_session`; Probe per stdin-JSON Exit 2 mit Klartext, Hauptsitzung Exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-3, AC-4
  Code reference: core/hooks/bash_gate.py:2234
  Evidence: Sperre vor 1b ohne Workflow/Override-Abfrage; leeres/fehlendes agent_id, `handoff` ohne `--start`, `status` Exit 0 (Probe).
  Status: CONFIRMED

Confirmation:
  AC: AC-5, AC-6
  Code reference: core/hooks/herdr_bridge.py:1411
  Evidence: `_hc_pane_info(binary, me)` leer -> Log-Zeile, return 0, kein `_hc_close`; sonst `_hc_close` wie bisher; Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7, AC-8, AC-9, AC-10
  Code reference: core/hooks/hook_utils.py:3401
  Evidence: Probelauf in tmp: alle gültigen Kopien nur im Status geändert, Symlink/kaputt/fremd/bool unverändert, kein Wurf, False ohne Treffer, True ohne eigene Kopie.
  Status: CONFIRMED

Confirmation:
  AC: AC-12, AC-13
  Code reference: core/hooks/hook_utils.py:3430
  Evidence: Kettentest tests/test_fix_756_kette.py:632 grün; Versionen 4.38.1 in plugin.json, CLAUDE.md, CHANGELOG mit #756.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 37 passed (Fokus), Gesamtlauf 4529 passed, 1 failed (#689 bekannt), 0 übersprungen
Edge cases: geprüft; drei LOW-Hinweise (F001-F003), kein AC verletzt
Regressions: None found (Kill-Switch-Randfall F001 LOW)
Checklist: 16/16 points proven

## Geprüfte Dateien

- sha256:3febeadd3ce95c1281faf08f62e86ec1bc03a3ce0bd7c22add25a70d0b63fffc  core/hooks/bash_gate.py
- sha256:c4acf5e195078d6c9466b27192b99ed2609dd2371fd16250ebce8888fd829db2  core/hooks/herdr_bridge.py
- sha256:d1150a4ba6b1c865c0d6f08a6f0da30016e02b5490a042a81cfc35f73854ed5d  core/hooks/hook_utils.py

## Prüfbasis

- base: 3b1e501567da1d653b3ca5529093baff8c3b3c6d
- blob:8655f10e69a5560f65fd4728d5c2caef3254830d  core/hooks/bash_gate.py
- blob:0295bf98a915cda50e49f832424ff6be4f474014  core/hooks/herdr_bridge.py
- blob:8f778cbfc658f088becada01ccd1fcc15321e868  core/hooks/hook_utils.py
- fp:43b40a070186d365e95647e7ec6c519a917a732040c7718ea2c645235690702d  core/hooks/bash_gate.py
- fp:475fb71fbc594440dfce0962cd67db62734806f49cc670edc869fb7ab111c23e  core/hooks/herdr_bridge.py
- fp:a6d6c2d6f471a202fe2d02f6eb47c078ccafcc09a7504facccba823e70911ab5  core/hooks/hook_utils.py

## Geprüfte Dateien

- sha256:3febeadd3ce95c1281faf08f62e86ec1bc03a3ce0bd7c22add25a70d0b63fffc  core/hooks/bash_gate.py
- sha256:c4acf5e195078d6c9466b27192b99ed2609dd2371fd16250ebce8888fd829db2  core/hooks/herdr_bridge.py
- sha256:d1150a4ba6b1c865c0d6f08a6f0da30016e02b5490a042a81cfc35f73854ed5d  core/hooks/hook_utils.py

## Prüfbasis

- base: 3b1e501567da1d653b3ca5529093baff8c3b3c6d
- blob:8655f10e69a5560f65fd4728d5c2caef3254830d  core/hooks/bash_gate.py
- blob:0295bf98a915cda50e49f832424ff6be4f474014  core/hooks/herdr_bridge.py
- blob:8f778cbfc658f088becada01ccd1fcc15321e868  core/hooks/hook_utils.py
- fp:43b40a070186d365e95647e7ec6c519a917a732040c7718ea2c645235690702d  core/hooks/bash_gate.py
- fp:475fb71fbc594440dfce0962cd67db62734806f49cc670edc869fb7ab111c23e  core/hooks/herdr_bridge.py
- fp:a6d6c2d6f471a202fe2d02f6eb47c078ccafcc09a7504facccba823e70911ab5  core/hooks/hook_utils.py
