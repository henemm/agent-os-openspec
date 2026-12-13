# Adversary Dialog — dirigent-modus
Spec: docs/specs/feat-881-dirigent-kern.md
Datum: 2026-12-13 07:38

## Checkliste
- [x] **Input:** Epic-Nummer und Repo (Befehl), Soll/Ist/Plätze/Zeit (`plan`).
- [x] **Output:** Liste von Aktionen, zeilenweise per CLI; `warten` gibt das auslösende Ereignis aus und endet mit Exit 0.
- [x] **Side effects:** Nur die Befehlsschleife startet, schließt und meldet. `dirigent.py` selbst startet nichts; Start bleibt Sache der Claude-Sitzung.
- [x] **AC-1:** Given iMac 5, Server 2, MacBook Pro 4, MacBook Air 0 Plätze und genug bereite Issues / When `plan` läuft / Then enthält das Ergebnis keine Start-Aktion für MacBook Air und je Rechner höchstens einen Start.
- [x] **AC-2:** Given ein Rechner ist nicht erreichbar / When `plan` läuft / Then zählt er mit 0 Plätzen, es gibt keinen Start dorthin und eine Meldung, aber keinen Telegram-Aufruf.
- [x] **AC-3:** Given ein Issue hat eine herdr-Sitzung, einen aktiven Claim oder einen Start vor weniger als 5 min / When `plan` läuft / Then wird es nicht erneut gestartet; bei Start vor 5 min oder mehr ohne Sitzung und Claim ist es wieder bereit.
- [x] **AC-4:** Given offene Epic-Kinder, davon eines `status:deferred`, eines mit offenem PR und eines mit unerledigtem Vorgänger („wartet auf #X“ oder „blocked by #X“) / When `plan` läuft / Then wird keines davon gestartet, nach Erledigung des Vorgängers aber das dritte.
- [x] **AC-5:** Given mehrere bereite Issues und mehr freie Plätze als Starts je Runde / When `plan` läuft / Then folgen die Starts der Plan-Reihenfolge des Epics und der Ortswahl iMac vor Server vor MacBook Pro.
- [x] **AC-6:** Given eine Sitzung in einer Phase bleibt länger als deren Schwelle (Analyse/Spec 20, RED 20, Implementierung 30, Validierung/Gegenprüfung 25, unbekannt 10 min) unverändert / When `plan` läuft / Then enthält das Ergebnis `melden_steht`, und ab 2× Schwelle `melden_haenger`.
- [x] **AC-7:** Given eine Sitzung im Zustand „wartet auf dich“ / When `plan` läuft / Then enthält das Ergebnis sofort `melden_wartet`, ohne Wartezeit.
- [x] **AC-8:** Given ein fertiges Issue mit noch offener Sitzung / When `plan` läuft / Then enthält das Ergebnis eine `schliessen`-Aktion für diese Sitzung.
- [x] **AC-9:** Given identische Eingaben (Soll, Ist, Plätze, Zeit) / When `plan` zweimal läuft / Then sind beide Aktionslisten gleich, und ein gestartet-aber-unsichtbares Issue löst keinen zweiten Start aus.
- [x] **AC-10:** Given eine injizierte Uhr und Quelle, deren Plan sich nach einer Weile ändert / When `warten` läuft / Then gibt es das Ereignis aus und endet mit Exit 0, nach Entprellen von 60 s und spätestens nach 20 min, auch ohne Änderung.
- [x] **AC-11:** Given für ein Epic läuft schon ein Dirigent (Sperre im Auftrag) / When eine zweite Sitzung denselben Epic übernehmen will / Then wird das abgelehnt, und die Auftrag-Felder Epic, Repo, Plätze, `gestartet_um` je Issue bleiben nach `/clear` lesbar.
- [x] **AC-12:** Given `core/commands/dirigent.md` als Quelle / When `scripts/sync_skills.py` läuft / Then entsteht `skills/dirigent/SKILL.md`, und der Befehlstext enthält die Schritte plan, Ausführen und `dirigent.py warten` im Hintergrund.

## Dialog

### Runde 1
**Adversary:** plan()-Randfaelle per eigenem Skript: 5 Sitzungen ohne Issue fuellen iMac (Start nur Server/MBP, ok); iMac down -> melden_rechner, kein Start dorthin; Schwellen je Phase exakt (Grenze = nichts, +1 s = steht, 2x+1 s = haenger) fuer alle 7 Phasenschluessel; frisch 299 s belegt, 300 s bereit; Eingabe unveraendert; warten: Flackern, 50-s-Aenderung, exakt 60 s, Zeitlimit 1200 s. Danach Verdrahtung: reale Sitzungsdaten durch `_ist` geschickt.
**Implementierer:** (nicht beteiligt, Isolation)

Befunde Runde 1:

Finding:
  ID: F001
  Severity: HIGH
  Category: spec_violation
  Code reference: core/hooks/dirigent.py:150
  Description: `_ist` nimmt als Phase das erste Wort von `lage_uebersicht` `phase`. Real liefert `parse_agents` aber `"6/9 Implementierung"` (herdr_bridge.py:276 phase_nr="6/9", step), Ergebnis `"6/9"`. `SCHWELLE_MIN` kennt nur `phase6_implement` usw.; kein echter Wert trifft, alles faellt auf 10 min. Eigener Lauf: `_ist` -> `phase: '6/9'`.
  Spec requirement: AC-6 — Schwellen je Phase (Analyse/Spec 20, RED 20, Impl. 30, Validierung 25)
  Conflict: In Produktion gilt faktisch nur die Unbekannt-Schwelle 10 min: Implementierung wird nach 10 statt 30 min als "steht" gemeldet, Haenger nach 20 statt 60 (Dauerfehlalarm). Tests pruefen nur synthetische Schluessel.
  Remediation: Phase aus Token `phase` (Nummer) + `step` auf die Schwellenschluessel abbilden (Nummer 2/3/5/6/7, 6 plus Adversary-Schritt = 25) und Test mit echter `parse_agents`-Ausgabe.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent.py:187
  Description: `warten` -> `quelle()` -> `_runde` wirft bei `gh`-Ausfall (`_soll`); die Ausnahme geht an `main` (Zeile 207), das ein `fehler`-JSON druckt und Exit 0 liefert, nach 0,18 s (eigener Lauf, `gh api Exit 1`). Kein Entprellen, kein Ereignis, kein Zeitlimit.
  Spec requirement: AC-10 — warten blockiert, Entprellen 60 s, spaetestens 20 min
  Conflict: Der Befehl "Wecker neu scharf schalten" ruft bei GitHub-/Netzausfall in Schleife sofort neue Runden (Heissschleife, Token-Verbrauch).
  Remediation: In `quelle` Ausnahmen fangen und als stabilen Zustand (z. B. Marker) behandeln, sodass Entprellen/Zeitlimit greifen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent.py:107
  Description: Vorgaenger ausserhalb des Epics werden in `_soll` verworfen (Z. 123-125) und gelten damit als erledigt; ein offener fremder Vorgaenger blockiert nicht. Ebenso `float(s.get("seit") or jetzt)` (Z. 33) behandelt seit=0 als fehlend, und plan() erkennt String-Schluessel in `gestartet` nicht (nur die CLI wandelt in int, Z. 150).
  Spec requirement: AC-4 — unerledigter Vorgaenger blockiert den Start
  Conflict: Start trotz offenem Vorgaenger ausserhalb des Epics (Kommentar im Code erklaert es als gewollt, Spec schweigt).
  Remediation: Unbekannte Vorgaenger per `gh` nachschlagen oder in der Spec festhalten.

### Runde 2
**Adversary:** Sperre mit echtem Auftragsordner (eigene Kennungen): erste Uebernahme True, gleiche herdr-Kennung erneut True, andere Kennung gleiches Epic False, anderes Epic True, tote PID uebernehmbar, `gestartet_um` ueberlebt Neuladen. CLI-Huelle: alle Pfade Exit 0. Befehlstext gegen reale CLI geprueft.
**Implementierer:** (nicht beteiligt)

Finding:
  ID: F004
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/hook_utils.py:3375
  Description: `_session_files` (hook_utils.py:3159) ueberspringt nur die Datei mit gleichem Schluessel. Ohne `HERDR_WORKSPACE_ID` wechselt nach `/clear` die `session-<ID>`; eigener Lauf: `session-s1` haelt Epic 9, `session-s2` (gleiche PID) bekommt False und sperrt sich selbst aus.
  Spec requirement: AC-11 — Felder ueberleben `/clear`; nur ein zweiter Dirigent wird abgelehnt
  Conflict: Der Befehlstext verspricht "nach /clear True"; gilt nur in herdr. Ausserhalb herdr (Cloud/lokal) blockiert sich der Dirigent selbst.
  Remediation: Eigene Sitzung ueber `_auftrag_adopt_source` oder gleiche `CLAUDE_PID` als "selbst" werten.

Finding:
  ID: F005
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent.py:195
  Description: `gestartet <N> <Rechner>` ist ohne Dirigent im Auftrag ein stiller No-op mit Exit 0 (Z. 196 `if data.get("dirigent")`); der Start wird dann nicht als belegt vermerkt. Unbekannte Rechner werden unvalidiert gespeichert.
  Spec requirement: AC-3 — Start vor < 5 min gilt als belegt
  Conflict: Fehlender Vermerk -> moeglicher Doppelstart, ohne Hinweis.
  Remediation: fehler-JSON ausgeben, wenn kein Dirigent vorhanden.

Pruefung Befehlstext: `workflow.py start --issue` (workflow.py:3950), `claim status` (Z. 35), `handoff --close-prev <pane>` (Z. 7918), `queue clear` (Z. 7201), `herdr_bridge.start_session`/`start_session_remote` (herdr_bridge.py:893/966) existieren mit passender Signatur. Pflicht "Wecker neu scharf schalten ... im Hintergrund" steht in Schritt 3 und im Schlusssatz; SKILL.md synchron (`sync_skills.py --check` gruen). Hinweis: `skills/` nennt `${_H}/dirigent.py`, Quelle `.claude/hooks/` (generiert, ok).

Pruefung Hook-Aenderung (Code reference: core/hooks/hook_utils.py:3347): `_normalize_dirigent` verwirft Nicht-int-Plaetze und Epic <= 0, haelt `gestartet_um`; Rueckwaertskompatibel (Auftraege ohne Feld unveraendert).

### Runde 3
**Adversary:** Behebungen F001-F005 unabhaengig geprueft. `phase_schluessel` gegen alle realen Strings aus `herdr_bridge.STEP_LABELS` x `workflow.PHASE_NUMBERS` ("6/8 IMPLEMENT", "6/8 ADVERSARY", Kurzlabel, Schluessel, mit Anhang "approved"): 2,3,5,6,6b,7 korrekt; CONTEXT/APPROVED -> None (Standard 10 min); "6/8" ohne Wort -> phase6_implement. `warten` mit Dauerfehler: Zeitlimit bei 1200 s, schlaf wird je Runde mit 10/30 s aufgerufen, keine Heissschleife. Sperre ohne herdr: gleicher Prozess nach /clear True, fremde lebende PID False, anderes Epic True. `gestartet` liefert Fehlerzeile. Tests: `python3 -m pytest tests/test_dirigent.py tests/test_auftrag_551.py -q` -> 26 passed.
**Implementierer:** (nicht beteiligt)

Finding:
  ID: F006
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent.py:121
  Description: Schlaegt die allererste Abfrage in `warten` fehl, ist `basis` None; liefert `quelle` danach einen Wert, gilt das als Aenderung (Eigenlauf: Ereignis "aenderung" bei t=70). Zudem matcht `phase_schluessel` Teilworte ("spec", "tdd") locker (dirigent.py:38).
  Spec requirement: AC-8 — Ereignis nur bei stabiler Aenderung
  Conflict: Einmaliger Fehlalarm nach Fehlstart, harmlos (die Befehlsschleife prueft neu), kein Blocker.
  Remediation: Bei Fehlstart basis beim ersten Erfolg setzen.

Bewertung: F001 behoben (reale Strings abgebildet), F002 behoben (kein Heissloop), F003 unveraendert dokumentiert/akzeptiert (LOW), F004 behoben (fremde lebende Sitzung bekommt False), F005 behoben (Fehlerzeile).
Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent.py:38
  Evidence: phase_schluessel bildet reale Anzeigestrings auf alle 6 Schwellenschluessel ab; Verdrahtung in _ist (dirigent.py:188).
  Status: CONFIRMED
Confirmation:
  AC: AC-11
  Code reference: core/hooks/hook_utils.py:3376
  Evidence: dirigent_uebernehmen schliesst eigene Vorgaengerdatei aus, fremde lebende Sitzung mit gleichem Epic wird abgelehnt (Eigenlauf).
  Status: CONFIRMED

### Runde 4
**Adversary:** Gekuerzte dirigent.md (1687 Byte) gegen Spec, dirigent.py, hook_utils.py, herdr_bridge.py, workflow.py geprueft. Pflichtinhalte vorhanden: Uebernehmen (`hook_utils.dirigent_uebernehmen(None, repo, epic, plaetze)`, Signatur stimmt, False = anderer Dirigent), Runde `plan` -> Ausfuehren (starten/schliessen/melden_*/fehler) -> Pflicht-Wecker `dirigent.py warten` mit `run_in_background`, Plaetze iMac 5/Server 2/MBP 4/Air 0, Grenzen. CLI-Unterbefehle `plan|warten|gestartet <issue> <rechner>` existieren (dirigent.py:228-245); `start_session(prompt,cwd,label,workspace)` und `start_session_remote(prompt,cwd,label,machine)` passen (herdr_bridge.py:893/966); `workflow.py handoff --close-prev` (workflow.py:7214) und `queue clear` (workflow.py:2442) vorhanden; keine toten Pfade. Entfallen ist nur der Hinweis auf `workflow.py start --issue`/`claim status`; der Claim erfolgt in der neuen Sitzung durch `/00-intake` (00-intake.md:30), `gestartet` deckt die 5-min-Belegung. Testanpassungen: Budgets +1700 exakt die neue Datei (Datei 1687 <= 1700), Zaehlungen 15->16 Skills, 14->15 Snippet-Skills, `full`-Set + dirigent, REENTRY_EXEMPT + dirigent (Befehl hat keinen workflow-Zustand, Wiedereinstieg ueber Auftrag): alles sachlich, keine Erwartung aufgeweicht. `sync_skills.py --check` gruen. Tests: 64 passed (test_dirigent, slim_674/678/740, skills_sync).
**Implementierer:** (nicht beteiligt)

Finding:
  ID: F007
  Severity: LOW
  Category: spec_violation
  Code reference: core/commands/dirigent.md:18
  Description: Der Befehlstext nennt `workflow.py claim` nicht mehr, die Spec ("Start ... plus `workflow.py claim`") erwaehnt es. Der Claim passiert in der gestarteten Sitzung via `/00-intake #<issue>`.
  Spec requirement: AC-12 — Befehlstext enthaelt plan, Ausfuehren, `dirigent.py warten` im Hintergrund
  Conflict: Nur Wortlaut; AC-12 und AC-3 bleiben erfuellt (gestartet-Vermerk), kein Blocker.
  Remediation: Optional ein Halbsatz "Claim macht /00-intake", wenn Budget es hergibt.

Confirmation:
  AC: AC-12
  Code reference: core/commands/dirigent.md:14
  Evidence: Schritte plan, Ausfuehren und warten im Hintergrund (Zeile 22) vorhanden; SKILL.md synchron; test_befehl_und_skill_vorhanden gruen.
  Status: CONFIRMED

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:62
  Evidence: `zip(_bereit, _freie_rechner)` gibt je Rechner genau einen Start; Air=0 erscheint nie (eigener Lauf: bei Air=3 nur dann Start).
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent.py:77
  Evidence: erreichbar False -> kein Start, `melden_rechner`; kein Telegram-Code im Modul.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:81
  Evidence: 299 s belegt, 300 s wieder bereit (eigener Lauf).
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:48
  Evidence: deferred, offener PR, unerledigter Vorgaenger gefiltert; Test gruen (Einschraenkung F003).
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent.py:82
  Evidence: Plan-Reihenfolge und iMac/Server/MBP in eigener Probe bestaetigt.
  Status: CONFIRMED
Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent.py:31
  Evidence: wartet_auf_dich liefert sofort melden_wartet.
  Status: CONFIRMED
Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent.py:28
  Evidence: Sitzung am geschlossenen Issue -> schliessen mit pane (eigener Lauf).
  Status: CONFIRMED
Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent.py:73
  Evidence: plan veraendert Eingaben nicht (Deepcopy-Probe), deterministisch; frisch gestartet unsichtbar -> kein zweiter Start.
  Status: CONFIRMED
Confirmation:
  AC: AC-10
  Code reference: core/hooks/dirigent.py:97
  Evidence: Aenderung ab t=100 -> Ereignis bei 160; Flackern/50-s-Aenderung -> kein Ereignis; ohne Aenderung zeitlimit bei 1200 (Einschraenkung F002 fuer Fehlerpfad).
  Status: CONFIRMED
Confirmation:
  AC: AC-11
  Code reference: core/hooks/hook_utils.py:3363
  Evidence: andere Kennung gleiches Epic False, gleiche herdr-Kennung True, tote PID uebernehmbar, Felder lesbar nach Neuladen (Einschraenkung F004).
  Status: CONFIRMED
Confirmation:
  AC: AC-12
  Code reference: core/commands/dirigent.md:23
  Evidence: skills/dirigent/SKILL.md synchron, Schritte plan/Ausfuehren/warten im Hintergrund vorhanden.
  Status: CONFIRMED
Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent.py:36
  Evidence: Reine plan()-Logik korrekt (alle 7 Schluessel, Grenzen exakt); Produktionsverdrahtung siehe F001, daher nur teilweise.
  Status: DISPROVEN in Produktion

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

Runde 4 (gekuerzte dirigent.md): VERIFIED, nur F007 LOW.
VERDICT: VERIFIED
Testlauf: tests/test_dirigent.py + tests/test_auftrag_551.py: 26 passed, 0 failed.
Befunde Runde 3: nur F006 LOW (kein Blocker); F001, F002, F004, F005 behoben, F003 LOW akzeptiert.

## Geprüfte Dateien

- sha256:2433d48f60cf3006812ebd4151b072dd930b0bbeffb2464e2552eae0f8001a18  core/commands/dirigent.md
- sha256:5a091f8faaffdb529cfb981f3500530baef187bf25ef7c8d934ea5e3dbdd84e1  core/hooks/dirigent.py
- sha256:722a9b090db181a3c400e2d8fd85fc28af620a3dad0cc481ff44303873251490  core/hooks/hook_utils.py

## Prüfbasis

- base: f6fc93943cdc24b3c63e0ea57a572f21c9c6111b
- blob:ccf62bb64a503b56cb3625c1f63a49f7fa66a5fc  core/commands/dirigent.md
- blob:c787cc5b4bda7a4d0a8509cef4cf4051a71e5a34  core/hooks/dirigent.py
- blob:8ac40a38aa7b74d6562b308c85399b8a36326c8d  core/hooks/hook_utils.py
- fp:2f61bb456e10f08b1fbb7cdcd5e37bf5d225068bcb23d0a05003a085fa6507c4  core/commands/dirigent.md
- fp:e37138fa2ad832c0b58be60949ac419cfe9d0b518358663ab985b7a5b4a02f2c  core/hooks/dirigent.py
- fp:11fe51dd356d0532602878d5f7801e2192d53e3981bfc33d907dbbafa1ac5b5f  core/hooks/hook_utils.py

## Geprüfte Dateien

- sha256:ec5faf5117f7763fc175c9e96e52bd3af406390ddee0835811962ef52e0d776d  core/commands/dirigent.md
- sha256:c617e9893d3b48dc52d369c534050a307078c5a46c097e13e022ff4435e5e65b  core/hooks/dirigent.py
- sha256:9fa6c2ea8868053f57c03799aeba495b1e70e275a02c8d7689f6fb3249f808e8  core/hooks/hook_utils.py

## Prüfbasis

- base: f6fc93943cdc24b3c63e0ea57a572f21c9c6111b
- blob:ae676c24e0fe8e8944db31e0da69c154c1700a79  core/commands/dirigent.md
- blob:f44df8cd84150a79dba536801db2e2a4428fc8fd  core/hooks/dirigent.py
- blob:e232fc7c2b44e35bbd418ab6c262cbda1f71ae8a  core/hooks/hook_utils.py
- fp:fbeb3d2b956fd333f88199924338ebad0a0e4811b0eff3f8741a0f41179caa48  core/commands/dirigent.md
- fp:53f1ee12666a2c9a694541d9c4db22e290c8f27103f3cabf08fd314eee14ea23  core/hooks/dirigent.py
- fp:59777441845dc87a097674522d14082b80525906216d7f80e93f4db5776fe964  core/hooks/hook_utils.py

## Geprüfte Dateien

- sha256:a16f6b4e1ea343851352194a3fb08e491a061fe76c9339d367b2ce030713a81b  core/commands/dirigent.md
- sha256:c617e9893d3b48dc52d369c534050a307078c5a46c097e13e022ff4435e5e65b  core/hooks/dirigent.py
- sha256:9fa6c2ea8868053f57c03799aeba495b1e70e275a02c8d7689f6fb3249f808e8  core/hooks/hook_utils.py

## Prüfbasis

- base: f6fc93943cdc24b3c63e0ea57a572f21c9c6111b
- blob:8318921de242208b6e70b3b4902204613f1f41c9  core/commands/dirigent.md
- blob:f44df8cd84150a79dba536801db2e2a4428fc8fd  core/hooks/dirigent.py
- blob:e232fc7c2b44e35bbd418ab6c262cbda1f71ae8a  core/hooks/hook_utils.py
- fp:80b646cde9c98f3ebccc899947c11838f96503118bd78f05a5ddc8fc542a8f59  core/commands/dirigent.md
- fp:53f1ee12666a2c9a694541d9c4db22e290c8f27103f3cabf08fd314eee14ea23  core/hooks/dirigent.py
- fp:59777441845dc87a097674522d14082b80525906216d7f80e93f4db5776fe964  core/hooks/hook_utils.py
