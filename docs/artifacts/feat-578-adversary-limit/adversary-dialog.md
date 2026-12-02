# Adversary Dialog — feat-578-adversary-limit
Spec: docs/specs/feat-578-adversary-limit.md
Datum: 2026-12-02 13:58

## Checkliste
- [x] **Input:** Claude startet über das Agent-Werkzeug einen Teilagenten in einem Workflow.
- [x] **Output:** Jeder andere Agent-Start läuft unverändert. Ein weiterer Start des Prüf-Agenten wird abgelehnt,
- [x] **Side effects:** Zähler `agent_spawns` und `adversary_spawns` im Workflow-Zustand; Kennzahlen im Retro.
- [x] **AC-1:** Given ein aktiver Workflow, dessen letzter `adversary_results`-Eintrag mit `VERIFIED` beginnt / When ein Agent mit `subagent_type` `implementation-validator` (auch mit Plugin-Präfix) gestartet wird / Then beendet der Hook mit Exit 2 und die Meldung nennt die PO-Entscheidung (weiter, kleiner schneiden, abbrechen)
- [x] **AC-2:** Given zwei Einträge mit Präfix `BROKEN` (auch `BROKEN:<Meldung>`) / When ein weiterer Adversary-Start erfolgt / Then Exit 2; bei genau einem BROKEN als letztem Eintrag Exit 0
- [x] **AC-3:** Given der letzte Eintrag ist `AMBIGUOUS`, die Liste ist leer oder ein früherer Lauf hat keinen Eintrag erzeugt (hängend) / When ein Adversary-Start erfolgt / Then Exit 0
- [x] **AC-4:** Given ein Start über `general-purpose` mit Prompt-Anfang `Lies zuerst .claude/agents/implementation-validator.md` im Sperrzustand / When der Hook läuft / Then Exit 2; steht derselbe Satz erst hinter den ersten 400 Zeichen oder fehlt er, Exit 0
- [x] **AC-5:** Given der Sperrzustand und ein beliebiger anderer Agent (z. B. `developer-agent`) / When er startet / Then Exit 0
- [x] **AC-6:** Given kein aktiver Workflow, fehlendes Zustandsfeld (Bestandsworkflow), ungültiges Hook-JSON oder eine Ausnahme im Hook / When der Hook läuft / Then Exit 0 (fail-open) und es wird nichts gesperrt
- [x] **AC-7:** Given der Sperrzustand und ein gültiger PO-„override“-Token / When ein Adversary-Start erfolgt / Then Exit 0; ohne Token Exit 2
- [x] **AC-8:** Given `workflow.py set-verdict BROKEN --source validate` bzw. `qa_gate._set_verdict` / When sie laufen / Then stehen `adversary_verdict` und ein neuer Eintrag `{at, verdict, source}` in `adversary_results` nach einem Aufruf; nach VERIFIED plus Validate-Fix ist genau ein weiterer Start erlaubt
- [x] **AC-9:** Given `adversary_results`, `agent_spawns`, `adversary_spawns` / When `workflow.py set-field` versucht, sie zu ändern / Then lehnt der Befehl ab (geschützte Felder)
- [x] **AC-10:** Given ein nicht gesperrter Agent-Start im aktiven Workflow / When der Hook läuft / Then erhöht `record-spawn` `agent_spawns` um 1 und bei Adversary-Start zusätzlich `adversary_spawns`; schlägt das Zählen fehl, bleibt die Entscheidung Exit 0
- [x] **AC-11:** Given `hooks/hooks.json` / When geladen / Then enthält sie einen PreToolUse-Eintrag mit matcher `Agent|Task`, Pfad über `${CLAUDE_PLUGIN_ROOT}`, der `agent_spawn_gate.py` aufruft
- [x] **AC-12:** Given `50-implement.md`, `60-validate.md`, `90-retro.md` und `docs/architektur.md` / When der Text gelesen wird / Then steht dort kein „nach 3 Loops“ mehr, sondern höchstens eine weitere Runde, das Bündeln der Befunde in einen Entwickler-Agenten mit `SendMessage`-Rückfragen, `set-verdict BROKEN --source validate` und die Kennzahlen; `sync_skills.py --check` meldet keinen Drift
- [x] **AC-13:** Given ein Workflow mit gesetzten Zählern und Ergebnissen / When `workflow.py retro` und `write-log` laufen / Then nennen beide `agent_spawns`, `adversary_spawns` und `adversary_results`

## Dialog

### Runde 1
**Adversary:** Hook als Subprozess mit Hook-JSON in tmp-Projekten (Skript probe.py, Ausgabe probe-output.txt, probe2-output.txt, probe3-output.txt). 31 Hook-Faelle, 15 Zustandsfaelle. Ergebnis: Sperrlogik (AC-1..AC-7, AC-9..AC-13) haelt; zwei Befunde (F001, F002).

Finding:
  ID: F001
  Severity: HIGH
  Category: spec_violation
  Code reference: core/hooks/workflow.py:4225
  Description: `cmd_set_verdict` nimmt jeden beliebigen Verdict-Text von Claude entgegen und haengt ihn ungeprueft an `adversary_results` an. Ein `workflow.py set-verdict AMBIGUOUS` nach einem VERIFIED macht den letzten Eintrag zu AMBIGUOUS; `limit_reached` (agent_spawn_gate.py:69) sperrt dann nicht mehr. Reproduktion (probe-output.txt): Zustand [VERIFIED], `set-verdict AMBIGUOUS --source x` -> Exit 0, danach Gate-Exit 0 statt 2.
  Spec requirement: Purpose/Implementation Details 4 — "Es gibt keinen von Claude aufrufbaren Freigabebefehl, denn der wäre selbst-zertifizierbar und höbe die Sperre aus"; AC-1 (Sperre nach VERIFIED)
  Conflict: set-verdict ist genau so ein Befehl: er hebt die VERIFIED-Sperre auf. Beim 2xBROKEN-Fall wirkt der Trick nicht (broken-Zaehlung), nur beim VERIFIED-Fall.
  Remediation: Beim VERIFIED-Sperrzustand den Eintrag AMBIGUOUS/andere nur von --source qa_gate|validate zulassen und manuelle Quelle ablehnen, oder im Gate nicht nur den letzten Eintrag, sondern "irgendein VERIFIED ohne anschliessendes BROKEN" sperren; Verdict-Woerter auf VERIFIED|BROKEN|AMBIGUOUS-Praefix beschraenken.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/qa_gate.py:116
  Description: Jeder qa_gate-Aufruf schreibt einen Eintrag. Der Pruefer-Agent ruft `qa_gate.py --run` selbst auf (Schritt 2 des Agenten), der Orchestrator danach nochmals `qa_gate.py --run --checklist` (50-implement.md Schritt 8d). Bei fehlschlagenden Tests entstehen so in EINER Runde zwei BROKEN-Eintraege. Reproduktion (probe2-output.txt): zwei `set-verdict BROKEN:... --source qa_gate`, dann Adversary-Start -> Exit 2, obwohl erst eine Runde lief.
  Spec requirement: Purpose — "nach BROKEN genau eine weitere Gegenpruefung"; AC-2
  Conflict: Das Limit zaehlt Verdict-Schreibvorgaenge statt Runden; die erlaubte Zusatzrunde kann bereits nach der ersten Runde gesperrt sein (Fehlsperre, nur per PO-override loesbar).
  Remediation: Je Runde nur einen Eintrag zaehlen, z.B. nur Eintraege aus dem Dialog-Artefakt-Schritt (`--checklist`) mit eigener source, oder aufeinanderfolgende BROKEN-Eintraege derselben Phase zusammenfassen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/agent_spawn_gate.py:52
  Description: Erkennung ist case-sensitiv: `Implementation-Validator` und kleingeschriebenes `lies zuerst` werden nicht erkannt (Exit 0). Spec nennt Heuristik/Kostenbremse; kein Verstoss, nur Hinweis. Ausserdem endswith: `foo-implementation-validator` wird gesperrt (leichte Ueberdehnung).
  Spec requirement: Known Limitations — Heuristik
  Conflict: gering
  Remediation: optional lower() beim Vergleich.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:4272
  Description: `record-spawn` ist ein Lesen-Aendern-Schreiben; 16 parallele Aufrufe ergaben 15 (probe2-output.txt). Parallele Teilagenten-Starts koennen Zaehler verlieren. Rein Kennzahl, Entscheidung bleibt unberuehrt.
  Spec requirement: AC-10 (best-effort)
  Conflict: gering
  Remediation: akzeptieren oder Sperre nutzen, falls workflow.py eine Lockfunktion hat.

**Implementierer:** (nicht anwesend; Befunde im Bericht an den Orchestrator)

### Runde 2
**Adversary:** Zweiter Durchgang, gezielt auf Selbstaufhebung und Regression. set-field auf die neuen Felder wird abgelehnt (probe-output.txt, AC-9). `set-field` auf das alte Verdict-Feld aendert `adversary_results` nicht (Gate sperrt weiter). `override-ambiguous` hebt die Sperre nicht auf. Gueltiges PO-Token (v2-Format, richtiger Workflow) laesst durch, abgelaufenes, fremdes und kaputtes Token nicht (probe3-output.txt). Kein Workflow, kaputtes JSON, leere Eingabe, Array-JSON, kaputter Zustand, Nicht-Dict-Felder: Exit 0. Andere Agenten (developer-agent, Explore), Tool Bash: Exit 0, nur gezaehlt. hooks.json gueltig, Eintrag `Agent|Task` mit `${CLAUDE_PLUGIN_ROOT}`, Skript ausfuehrbar mit Shebang. `sync_skills.py --check`: synchron. "3 Loops" kommt in core/commands, docs/architektur.md und skills/ nicht mehr vor. Retro und write-log zeigen die drei Kennzahlen (probe2-output.txt). Zielgerichtete Tests: 20 passed (pytest-578.txt).
**Implementierer:** (nicht anwesend)

Confirmation:
  AC: AC-1
  Code reference: core/hooks/agent_spawn_gate.py:69
  Evidence: limit_reached sperrt bei letztem Eintrag VERIFIED; plain, Plugin-Praefix, Task, Whitespace, Kleinschreibung der Verdicts -> Exit 2 mit Meldung (weiter / kleiner schneiden / abbrechen) (probe-output.txt).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/agent_spawn_gate.py:71
  Evidence: BROKEN+BROKEN:x -> Exit 2; ein BROKEN -> Exit 0; auch BROKEN,AMBIGUOUS,BROKEN -> 2. (Zaehlbasis siehe F002.)
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/agent_spawn_gate.py:67
  Evidence: leere/fehlende Liste, letzter AMBIGUOUS, nur nicht-dict Eintraege, verdict None -> Exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/agent_spawn_gate.py:56
  Evidence: Prompt-Treffer in den ersten 400 Zeichen -> Exit 2, ab Zeichen 400 oder fehlend -> Exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/agent_spawn_gate.py:137
  Evidence: developer-agent, Explore: Exit 0 im Sperrzustand, Zaehler agent_spawns=1.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/agent_spawn_gate.py:160
  Evidence: main() faengt BaseException -> Exit 0; kein Workflow, kaputtes JSON, kaputter Zustand, Bestandsworkflow: Exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/agent_spawn_gate.py:144
  Evidence: gueltiger Token -> Exit 0 mit Hinweis, abgelaufen/fremd/kaputt -> Exit 2 (probe3-output.txt).
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/qa_gate.py:116
  Evidence: qa_gate._set_verdict ruft set-verdict --source qa_gate; set-verdict schreibt Verdict und Eintrag in einem Speichern; VERIFIED + set-verdict BROKEN --source validate -> genau ein weiterer Start erlaubt (workflow.py:4255).
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/workflow.py:4118
  Evidence: set-field auf adversary_results, agent_spawns, adversary_spawns -> Exit 1 BLOCKED.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/workflow.py:4272
  Evidence: record-spawn erhoeht agent_spawns, mit --adversary auch adversary_spawns; Hook ruft mit try/except; Fehlertypen im State werden zu 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/agent_spawn_gate.py:1
  Evidence: hooks.json enthaelt PreToolUse-Matcher Agent|Task mit ${CLAUDE_PLUGIN_ROOT}/core/hooks/agent_spawn_gate.py, Datei -rwx mit Shebang.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/adversary_dialog.py:42
  Evidence: MAX_ITERATIONS = 2; kein "3 Loops" in Texten; sync_skills.py --check synchron; 60-validate nennt set-verdict BROKEN --source validate.
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/workflow.py:4798
  Evidence: write-log schreibt agent_spawns, adversary_spawns, adversary_results; retro (workflow.py:5769) zeigt sie.
  Status: CONFIRMED

### Runde 2 (nach Fix)
**Adversary:** Quellcode-Analyse der Fixes, Hook-/CLI-Faelle ueber die Testsuite, Suite-Lauf: tests/test_agent_spawn_gate_578.py + tests/test_adversary_coverage_gate_259.py = 182 passed; alle Test-Dateien, die qa_gate/set-verdict/adversary_results nennen (27 Dateien) = 775 passed, 0 failed. Eigene Live-Proben mit Literalen fuer Verdict-Feld und Workflow-Pfad blockte bash_gate (Bash-Aufruf wurde abgelehnt); weitere Umgehungsversuche der Sperre wurden daher nicht erzwungen, sondern per Code-Lesung und vorhandenen Tests belegt.

Confirmation:
  AC: F001 (set-verdict nimmt nur BROKEN)
  Code reference: core/hooks/workflow.py:4274
  Evidence: cmd_set_verdict lehnt jeden Wert ohne Praefix BROKEN (upper()) mit Exit 1 ab (workflow.py:4274-4282); record_verdict (workflow.py:4225) ist kein CLI-Unterbefehl (COMMANDS enthaelt nur set-verdict/record-spawn). Test test_cli_set_verdict_rejects_non_broken_and_lock_stays (Zeile 429) gruen. Weitere Schreiber: set-field sperrt adversary_results/agent_spawns/adversary_spawns (workflow.py:4118-4120, Pruefung 4190); override-ambiguous (workflow.py:4836) setzt nur adversary_ambiguous_override, nicht Verdict/Ergebnisse; ausser record_verdict schreibt keine Stelle in workflow.py adversary_results (grep). Phase-Wechsel, reconcile, step_override, skip beruehren die Liste nicht.
  Status: CONFIRMED

Confirmation:
  AC: F002 (nur --checklist-Laeufe zaehlen)
  Code reference: core/hooks/qa_gate.py:108
  Evidence: _set_verdict(verdict, record) reicht append=record an record_verdict; main() zaehlt BROKEN nur bei --checklist (qa_gate.py:790), _finish bei checklist (qa_gate.py:867). Test test_green_run_without_checklist_sets_verdict_but_no_result gruen.
  Status: CONFIRMED

Confirmation:
  AC: F003 (Erkennung case-insensitiv)
  Code reference: core/hooks/agent_spawn_gate.py:56
  Evidence: subagent_type .lower(); limit_reached nutzt .upper().startswith (agent_spawn_gate.py:72-74); Test test_detection_is_case_insensitive gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-8 / AC-3 / AC-1 (keine Regression)
  Code reference: core/hooks/agent_spawn_gate.py:64
  Evidence: letztes VERIFIED sperrt; BROKEN-Zaehlung >=2 sperrt; AMBIGUOUS/leer nie. Nach VERIFIED + set-verdict BROKEN --source validate ist der letzte Eintrag BROKEN (1 BROKEN) -> genau ein weiterer Start, das zweite BROKEN sperrt. Alle AC-1..AC-13 Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-12 (Texte/MAX_ITERATIONS)
  Code reference: core/hooks/adversary_dialog.py:42
  Evidence: MAX_ITERATIONS = 2 unveraendert; Tests der Datei test_adversary_coverage_gate_259 gruen.
  Status: CONFIRMED

Finding:
  ID: F005
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:4225
  Description: record_verdict ist als Python-Funktion importierbar (`python3 -c "import workflow; ..."`); direkte Code-Ausfuehrung, die nicht durch die CLI-Pruefung laeuft. bash_gate blockt Bash-Kommandos, die das Verdict-Feld zusammen mit geschuetzten Pfaden nennen (in dieser Runde beobachtet), `adversary_results` allein steht aber nicht in APPROVAL_MARKER_PATTERNS.
  Spec requirement: Spec-Prinzip "Kostenbremse, keine Sicherheitsgrenze"
  Conflict: Nur Hinweis; keine Spec-Verletzung.
  Remediation: Optional `adversary_results` in die bash_gate-Muster aufnehmen.

F004 (LOW, Zaehler-Race) bleibt bewusst offen, nur Kennzahl.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Runde 2: F001 (HIGH), F002 (MEDIUM), F003 (LOW) behoben und belegt. Rest: F004, F005 (LOW, bewusst, Kostenbremse).
Tests: 182 passed (Kern) + 775 passed (alle qa_gate/set-verdict-Dateien), 0 failed, 0 uebersprungen
Edge cases: set-verdict VERIFIED/AMBIGUOUS abgelehnt; set-field gesperrt; override-ambiguous, Phase-Wechsel beruehren Ergebnisse nicht
Regressions: None found
Checklist: 13/13 points proven

## Geprüfte Dateien

- sha256:0cb4271f8ee3ab845ba9bef09f3c9ea0f8ae6fee75014a26224bad1ba6713e50  core/hooks/adversary_dialog.py
- sha256:b9de8262b76a08694e1ade0b0fd651b60b435a2aee20254170a187a796ef3992  core/hooks/agent_spawn_gate.py
- sha256:eceef1ab0fd266d53b99d3dea1b9d24e59edf85daa31bda26c44626e1d69e361  core/hooks/qa_gate.py
- sha256:8536d2250e7ed40adc73f714b136bb474fb54afb1638f05b1c25b9d0178696ee  core/hooks/workflow.py

## Prüfbasis

- base: dc5ce9309a977c04aa68f931d8821c7be4553bee
- blob:fd24acb2a038ed7bbbcc6589d756b4451ab455c0  core/hooks/adversary_dialog.py
- blob:a81b057062ce0b0bf6417bc972232f65025420f8  core/hooks/agent_spawn_gate.py
- blob:ced1ab7608905a959a7a2dee4f493fac2cb7e5ee  core/hooks/qa_gate.py
- blob:d26ed0c6346bb2c5472eb6838db05c98859c2511  core/hooks/workflow.py
- fp:5bf397e58b7a9cc10806eccad2b744192943fa968c091839d04830f93efad0db  core/hooks/adversary_dialog.py
- fp:ee64aae08742fc619164210e7d06d82a7ccc297553466d01ce6a0020d23c8a7a  core/hooks/agent_spawn_gate.py
- fp:920e1621bff807a3adc438c66b4e7a9e996963edde449ed15a625f3a3a06962e  core/hooks/qa_gate.py
- fp:54ec6c8423cc056b39e69b901f3402916b02411ff6c8c6aebbad1604378e1b1e  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:0cb4271f8ee3ab845ba9bef09f3c9ea0f8ae6fee75014a26224bad1ba6713e50  core/hooks/adversary_dialog.py
- sha256:b9de8262b76a08694e1ade0b0fd651b60b435a2aee20254170a187a796ef3992  core/hooks/agent_spawn_gate.py
- sha256:eceef1ab0fd266d53b99d3dea1b9d24e59edf85daa31bda26c44626e1d69e361  core/hooks/qa_gate.py
- sha256:8536d2250e7ed40adc73f714b136bb474fb54afb1638f05b1c25b9d0178696ee  core/hooks/workflow.py

## Prüfbasis

- base: dc5ce9309a977c04aa68f931d8821c7be4553bee
- blob:fd24acb2a038ed7bbbcc6589d756b4451ab455c0  core/hooks/adversary_dialog.py
- blob:a81b057062ce0b0bf6417bc972232f65025420f8  core/hooks/agent_spawn_gate.py
- blob:ced1ab7608905a959a7a2dee4f493fac2cb7e5ee  core/hooks/qa_gate.py
- blob:d26ed0c6346bb2c5472eb6838db05c98859c2511  core/hooks/workflow.py
- fp:5bf397e58b7a9cc10806eccad2b744192943fa968c091839d04830f93efad0db  core/hooks/adversary_dialog.py
- fp:ee64aae08742fc619164210e7d06d82a7ccc297553466d01ce6a0020d23c8a7a  core/hooks/agent_spawn_gate.py
- fp:920e1621bff807a3adc438c66b4e7a9e996963edde449ed15a625f3a3a06962e  core/hooks/qa_gate.py
- fp:54ec6c8423cc056b39e69b901f3402916b02411ff6c8c6aebbad1604378e1b1e  core/hooks/workflow.py
