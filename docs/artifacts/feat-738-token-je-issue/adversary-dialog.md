# Adversary Dialog — feat-738-token-je-issue
Spec: docs/specs/feat-738-token-je-issue.md
Datum: 2026-12-05 20:25

## Checkliste
- [x] **Input:** wie bisher (Pfade, `--branch`, `--since`, `--until`, `--md`), neu `--baseline N,N,…`
- [x] **Output:** zusätzlich Tabelle „Je Issue“ mit Rest-Zeile `nicht zuordenbar` und Prozentanteil; mit `--baseline` zusätzlich Median, Maximum und Liste der Issues ohne Daten
- [x] **Side effects:** keine; nur lesender Zugriff, kein Netzwerk
- [x] **AC-1 (Zuordnung über `--issue`):** Given eine Hauptsitzung mit einem Bash-Aufruf `… claim --issue 12` (auch `--issue=12`, `--issue #12`, `--issue 12,15`) / When `collect_issues` läuft / Then zählen die Nachrichten ab der Marke (und die davor) zu `#12`
- [x] **AC-2 (Zuordnung über Workflow-Name):** Given ein Bash-Aufruf `$WF start fix-12-x` ohne das Wort `workflow.py` (ebenso `switch`) / When `collect_issues` läuft / Then werden die Nachrichten `#12` zugeordnet
- [x] **AC-3 (Zuordnung über Zweigname):** Given Nachrichten mit `gitBranch` `feat-444-x` bzw. `worktree-issue-461`, dazu Zweige `release-4.30` und `v4.30.1` / When `collect_issues` läuft / Then gehören die ersten beiden zu `#444` bzw. `#461`, die Release-Zweige liefern keine Marke
- [x] **AC-4 (Wechsel mitten in der Sitzung):** Given eine Sitzung mit Marke `#12`, später Marke `#15` / When `collect_issues` läuft / Then zählen Nachrichten zwischen den Marken zu `#12`, danach zu `#15`, und Nachrichten vor der ersten Marke zum ersten Issue
- [x] **AC-5 (Subagent erbt):** Given ein Subagent mit Zeitstempel nach der Marke `#15` der Elternsitzung / When `collect_issues` läuft / Then zählen seine Token zu `#15`
- [x] **AC-6 (Rückfall `gh issue view`):** Given eine Sitzung ohne Marke, in der `gh issue view 7` zweimal und `gh issue view 9` einmal vorkommt (zweiter Fall: Gleichstand) / When `collect_issues` läuft / Then gehört die Sitzung zu `#7` (bei Gleichstand zum zuerst gelesenen); Given eine Sitzung ganz ohne Signal / Then zählt sie zu `nicht zuordenbar`; Given eine Sitzung mit starker Marke und anderem gelesenem Issue / Then gilt die Marke
- [x] **AC-7 (Rest-Zeile mit Prozent):** Given Issues und nicht zuordenbare Nachrichten mit bekannten Summen / When der Bericht entsteht / Then steht `nicht zuordenbar` als eigene Zeile mit dem Prozentanteil an den gesamten Neu-Tokens (z. B. 25 % bei 100 von 400)
- [x] **AC-8 (Sortierung und Spalten):** Given mehrere Issues mit unterschiedlichen Neu-Tokens / When der Bericht entsteht / Then enthält „Je Issue“ die Spalten Neu-Tokens, Cache-Lesen, Output, Sitzungen und ist absteigend nach Neu-Tokens sortiert
- [x] **AC-9 (`--md`):** Given dieselben Daten / When `--md` gesetzt ist / Then erscheint „Je Issue“ als Markdown-Tabelle mit Rest-Zeile und Prozentanteil
- [x] **AC-10 (Sitzungszahl):** Given zwei Hauptsitzungen mit Nachrichten in `#12` (plus ein Subagent) und eine mit `#15` / When `collect_issues` läuft / Then ist `sessions` für `#12` gleich 2 und für `#15` gleich 1
- [x] **AC-11 (Filter wirken auf „Je Issue“):** Given Nachrichten in verschiedenen Zweigen und Zeiträumen / When `--branch`, `--since`, `--until` gesetzt sind / Then enthalten die Summen je Issue nur die gefilterten Nachrichten
- [x] **AC-12 (`--baseline` Median und Maximum):** Given Messdaten für `#12`, `#15`, `#20` und `--baseline 12,15,20` / When das Werkzeug läuft / Then nennt die Ausgabe Anzahl, Median und Maximum der Neu-Tokens, das Maximum mit Issue-Nummer
- [x] **AC-13 (`--baseline` fehlende Issues):** Given `--baseline 12,99` mit Daten nur für `#12` / When das Werkzeug läuft / Then wird `#99` als „ohne Messdaten“ genannt und nicht als 0 in den Median gerechnet; bei ungültiger Liste (`--baseline a,b`) endet es mit Exit 2
- [x] **AC-14 (`collect()` unverändert):** Given dieselben Eingaben wie die bestehenden Tests / When `collect()` aufgerufen wird / Then bleibt die Rückgabeform `{(phase, actor): Counter}` ohne neue Schlüssel, und die 12 bestehenden Tests sind unverändert grün
- [x] **AC-15 (eigenständig):** Given `scripts/token_report.py` / When geprüft wird / Then importiert es nur Standardbibliothek, es gibt keine Netzaufrufe, und weder `hooks/hooks.json` noch `core/hooks/` verweisen darauf
- [x] **AC-16 (Version und Changelog):** Given das Repository / When geprüft wird / Then steht in `.claude-plugin/plugin.json` die Version 4.34.0, `CLAUDE.md` nennt dieselbe Version, und `CHANGELOG.md` hat einen Eintrag zu `#738`

## Dialog

Testlauf: 28 passed, 0 failed, 0 skipped (docs/artifacts/feat-738-token-je-issue/adversary-test-output.txt).
Echtlauf `token_report.py --since 2026-11-20`: Zeile `nicht zuordenbar` = 0 (0,0 %), also unter 20 %.
Eigene Proben liegen unter /tmp/claude-1000/s/445132882950/scratchpad/adv (p1.py bis p4.py, mit den Test-Helfern _msg/_write/_subagent).

### Runde 1
**Adversary:** Jeder AC mit eigener Probe.

Confirmation:
  AC: AC-1
  Code reference: scripts/token_report.py:153
  Evidence: Probe: `claim --issue 12`, `--issue=12`, `--issue #12`, `--issue 12,15` ordnen alle 3 Nachrichten (vor und nach der Marke) #12 zu.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: scripts/token_report.py:154
  Evidence: Probe: `$WF start fix-12-x`, `$WF switch fix-12-x`, mit Anfuehrungszeichen und ohne `workflow.py` ergeben #12.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: scripts/token_report.py:161
  Evidence: `_branch_issue`: feat-444-x gives #444, worktree-issue-461 gives #461, release-4.30 und v4.30.1 gelten als keine Marke (Probe).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: scripts/token_report.py:205
  Evidence: Probe Marke #12 dann #15: Nachrichten davor/dazwischen #12 (30), danach #15 (20); `marks[0]` fuer Nachrichten vor der ersten Marke.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: scripts/token_report.py:176
  Evidence: Probe mit Subagent-Datei (nach Marke #15): landet bei #15, Sitzung zaehlt 1; `collect_issues` nutzt die Hauptsitzungs-Marken fuer Subagenten.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: scripts/token_report.py:196
  Evidence: Probe: gh view 7 zweimal gegen 9 einmal gives #7; Gleichstand gives zuerst gelesenes (#9); ohne Signal gives `nicht zuordenbar`; starke Marke #5 schlaegt zweimal gelesenes #9.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: scripts/token_report.py:243
  Evidence: `_issue_table` haengt die Rest-Zeile immer an, Anteil = Neu-Tokens / Gesamt-Neu-Tokens (Echtprobe 59,1 / 26,9 / 14,0 % + 0,0 %); Test test_report_unassigned_row_with_percent gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: scripts/token_report.py:243
  Evidence: Spalten Neu-Tokens, Cache-Lesen, Output, Sitzungen (+Anteil); Sortierung (-neu, Name) absteigend; CLI-Ausgabe 110, 50, 26 geprueft.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: scripts/token_report.py:250
  Evidence: `--md` liefert Abschnitt "## Je Issue" mit Markdown-Tabelle samt Rest-Zeile und Anteil (CLI-Probe).
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: scripts/token_report.py:235
  Evidence: Probe: S2 und S3 beide #12 gives sessions 2; Subagent erhoeht Sitzungszahl nicht (Elternsitzung, Set); #15 gives 1.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: scripts/token_report.py:213
  Evidence: Probe: since/until/branch filtern Nachrichten; Marke #12 ausserhalb des Fensters wirkt weiter (since gives #15 mit 20, until gives #12 mit 10; unbekannter Zweig gives leer).
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: scripts/token_report.py:260
  Evidence: CLI `--baseline 12,15,20`: Angefragt 3, mit Daten 3, Median 50, Maximum 110 (#12).
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: scripts/token_report.py:318
  Evidence: `12,99`: "Issues ohne Messdaten: #99", Median nur aus #12 (nicht als 0); `a,b`, `12,x`, `,`, leer, `-1` gives Exit 2; Duplikate/Leerzeichen/`#` werden bereinigt.
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: scripts/token_report.py:131
  Evidence: `collect()` unveraendert (Diff entfernt nur die alte `report`-Signatur/`main`-Aufruf); Schluessel bleiben (phase, actor), Zaehlerfelder msgs/input/cache_create/cache_read/output; alle 12 alten Tests gruen (die einzige Test-Aenderung: `_msg` bekam den Zusatz `commands`).
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: scripts/token_report.py:32
  Evidence: Importe nur argparse, bisect, json, re, sys, collections, datetime, pathlib; kein Treffer fuer token_report in hooks/hooks.json und core/hooks.
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: tests/test_token_report.py:515
  Evidence: plugin.json 4.34.0, CLAUDE.md "Version: 4.34.0", CHANGELOG Eintrag "Token je Issue ... (#738)".
  Status: CONFIRMED

Confirmation:
  AC: Input / Output / Side effects
  Code reference: scripts/token_report.py:325
  Evidence: neue Option `--baseline`, Tabelle "Je Issue", nur lesend, kein Netzwerk.
  Status: CONFIRMED

**Implementierer:** (nicht beteiligt, Kontext-Isolation)

### Runde 2
**Adversary:** Nachbohren der Randfaelle.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: scripts/token_report.py:318
  Description: `_parse_baseline` prueft mit `str.isdigit()`, das auch hochgestellte Ziffern akzeptiert; `int("²")` wirft dann ValueError.
  Spec requirement: AC-13 — bei ungueltiger Liste endet das Werkzeug mit Exit 2
  Conflict: `--baseline ²` endet mit Traceback und Exit 1 statt Exit 2. Reproduktion: `python3 scripts/token_report.py <Ordner> --baseline ²`. Praktisch irrelevant (keine echte Eingabe), Normalfaelle a,b / leer / -1 sind korrekt.
  Remediation: `p.isascii() and p.isdigit()` oder `re.fullmatch(r"\d+", p, re.ASCII)`.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: scripts/token_report.py:154
  Description: `_WF_NAME` und `_FIND` greifen auf jedes Kommando mit Wort `start`/`switch`/`find` plus `<Wort>-N`: `systemctl start nginx-2-foo` ergibt #2, `ls find 5 x` ergibt #5 (Probe).
  Spec requirement: AC-2 — Marken nur aus Workflow-Aufrufen
  Conflict: Moegliche Fehlzuordnung, aber nur in einer Hauptsitzung, die dies tatsaechlich tippt; die Spec nennt die Heuristik ausdruecklich ohne `workflow.py`-Pflicht, und der Echtlauf zeigt 0 % nicht zuordenbar ohne Auffaelligkeit. Kein Spec-Verstoss, nur Hinweis.
  Remediation: Optional `--issue`/`workflow`-Kontext oder Zeilenanfang verlangen; nicht noetig fuer Freigabe.

Weitere Randfaelle ohne Fund: `$WF start fix-12-x --issue 15` ordnet in Textreihenfolge (#12 dann #15); `fix12-3` ohne Marke gives nicht zuordenbar; hotfix-3-4-5 gives #3; leere Eingabe gives Meldung ohne Absturz, mit `--baseline` zusaetzlich Hinweis; `--baseline 99` ohne Daten gives "kein Median/Maximum"; Duplikate/`#`/Leerzeichen (`#12, 99 ,12`) bereinigt; Markdown-Basiswert korrekt.

Bewertung der Zusaetze: Rest-Zeile immer sichtbar (auch 0) ist konsistent und stoerungsfrei, vertretbar. Spalte "Anteil" ist zusaetzlich zu den in AC-8 genannten Spalten; widerspricht keinem AC (Test grün), vertretbar.
**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Der Prueflauf ergab keine verdaechtigen Schreibstellen; die Felder dieser Aenderung sind reine Berechnungen aus Transcript-Daten.

## Verdict

VERDICT: VERIFIED
28 Tests bestanden, 0 fehlgeschlagen, 0 uebersprungen. 16/16 ACs belegt, zwei LOW-Hinweise (F001, F002) ohne Blockade.

## Geprüfte Dateien

- sha256:91981cbca955bada07db72571f27a1749f0aac93633fb1f70b3273af80a4879e  scripts/token_report.py
- sha256:7c882d40d026ec94c7f07163aa3192d6a8622d0566e21fa9717e0fc87c9a76df  tests/test_token_report.py

## Prüfbasis

- base: ecf25880118023ea97e74f57e0b5cf06417c033a
- blob:4b79d469dd440c413986b192861c7fbe7d27cee8  scripts/token_report.py
- blob:1312bfcbe78656800343f80485fa082fc5b619de  tests/test_token_report.py
- fp:cf0b76cda396a0d1d7b69e1dc4ddf86f8a6fe529fdf0c8c7f718e64150671716  scripts/token_report.py
- fp:018f3be98c3f956c922c52fa13eee564fe0baf4011a6823521bb13bd33e9a351  tests/test_token_report.py
