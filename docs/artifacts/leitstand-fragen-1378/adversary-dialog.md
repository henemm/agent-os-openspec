# Adversary Dialog — leitstand-fragen-1378
Spec: docs/specs/fast/leitstand-fragen-1378.md
Datum: 2026-12-21 14:06

## Checkliste
- [x] **AC-1:** Given eine Sitzung wartet (aktiver Workflow im Endzustand `you`, oder die letzte Antwort endet mit einer eigenen „❗ Du:“-Zeile) / When sie anhält / Then legt `herdr_needs_you.py` ihre **ganze letzte Antwort unverkürzt** (Text und Bildverweise) mit Ticketnummer und Thema in `~/.openspec/antworten/<terminal>.json` ab (nur für den eigenen Benutzer lesbar), auch ohne „❗ Du:“-Zeile. Die Statusmeldung bleibt ein Kurztext: die „❗ Du:“-Zeile, ersatzweise der Standardsatz des Workflows.
- [x] **AC-2:** Given ein Projekt hat eine laufende Leitstand-Sitzung (Label `openspec.rolle=leitstand`) / When eine andere Sitzung dieses Projekts auf eine Rückfrage, Erlaubnis, Freigabe (`approved`, `go`) oder einen Arbeitsschritt wartet / Then erzeugt das Cockpit für sie in den ersten 15 Minuten des Wartens keine Karte beim PO (danach AC-8).
- [x] **AC-3:** Given derselbe Aufbau / When die wartende Sitzung `override` oder „Test möglich“ braucht (Wörter, die nur der PO geben kann) / Then bleibt die Karte beim PO.
- [x] **AC-4:** Given ein Projekt ohne Leitstand-Sitzung, oder die Karte gehört dem Leitstand selbst, oder sie wurde abgelegt (`openspec.frage.*`) / When das Cockpit den Stapel baut / Then bleibt die Karte wie bisher sichtbar; ein Leitstand eines anderen Projekts blendet nichts aus.
- [x] **AC-5:** Given die Anleitung `core/agents/leitstand.md` / When der Leitstand eine Wartemeldung bekommt / Then verlangt sie: die genannte Antwortdatei ganz lesen (andere Rechner per `ssh`), Technisches selbst entscheiden, Arbeitsschritte fortsetzen, an den PO nur Produktfragen (Richtung/Umfang, Entwurfsauswahl, Geräte, Kosten, Unumkehrbares) über `scripts/entscheidung.py ablegen` mit Ticket und Thema, ein Thema je Antwort, unvollständige Fragen an den Absender zurück, nie `AskUserQuestion`, nie ein nacktes `hc label openspec.frage`.
- [x] **AC-6:** Given eine Frage ohne Ticketnummer (`--ticket`), ohne Thema (`--thema`, neues Pflichtfeld) oder ohne Möglichkeiten mit Folgen, Empfehlung oder Grund / When `entscheidung.py ablegen` läuft / Then Exit 1, kein Label und keine Datei; die Meldung sagt, dass die Frage an den Leitstand zurückgeht und was zu ergänzen ist. `--ohne-ticket` wird mit diesem Hinweis abgewiesen.
- [x] **AC-7:** Given eine Arbeitssitzung wartet und hat eine Antwortdatei / When `leitstand_warten.py` die Sitzungen abgleicht / Then enthält die Weckmeldung an den Leitstand den Kurztext sowie Rechner und Pfad der Antwortdatei.
- [x] **AC-8:** Given eine nach AC-2 ausgeblendete Sitzung wartet seit 15 Minuten oder länger (Leitstand reagiert nicht oder darf nicht freigeben), oder ihr Wartebeginn ist unbekannt / When das Cockpit den Stapel baut / Then erscheint die Karte wieder beim PO.
- [x] **AC-9:** (nur Machbarkeit geprüft, laut Auftrag; echter Lauf und Beleg in #1378 noch offen) Given eine Wegwerf-Sitzung in einem Projekt mit laufendem Leitstand / When sie mit Erklärung, vier Bildverweisen und Schlussfrage anhält (echter Lauf, führt die Sitzung selbst aus) / Then liegt als Kommentar in #1378 ein Beleg: die Weckmeldung nennt die Antwortdatei, die Datei enthält die ganze Antwort, der Cockpit-Stapel enthält keine Karte dieser Sitzung.
- [x] **AC-10:** Given eine Antwort mit mehreren Absätzen, Codeblock und vier Bildverweisen, länger als jede Kürzungsgrenze / When der Hook sie ablegt / Then steht sie zeichengleich in der Datei.
- [x] **AC-11:** Given eine abgelegte Antwortdatei / When die Sitzung eine neue Eingabe bekommt, endet, oder ohne Warten anhält / Then ist die Datei weg.

## Dialog

### Runde 1
**Adversary:** Zusatzrunde (PO-override), Nachprüfung F008 bis F011. Gezielte Läufe (venv, -n 4, HOME im Scratchpad): 992 passed, 0 failed, 0 skipped (tests/test_*cockpit*, *herdr_app*, *leitstand*, *herdr_needs_you*, *entscheidung*, *backlog*). Kein Gesamtlauf und damit kein `qa_gate.py --run`-Stempel (Auftrag: gezielte Dateien).

| Alt | Ergebnis |
|---|---|
| F008 Wecker findet Projekt mit abweichendem Label nicht | behoben (Label und Haupt-Repo-Ordner gelten beide) |
| F009 override hinter der Kürzung | behoben (Signal openspec.nurpo aus der ungekürzten Zeile) |
| F010 Backlog zeigt ausgeblendete Sitzung als frei | behoben (amLeitstand an gliedern durchgereicht) |
| F011 passendes Label, fremder Ordner | wirkungslos im echten Betrieb, siehe F012 |

**Implementierer:** nicht beteiligt (isolierte Prüfung).

### Runde 2
**Adversary:** Die neuen Fixes angegriffen, vor allem Lebenszyklus von openspec.nurpo: gesetzt vor dem Start des Nachsenders (also vor der Wartemeldung); geräumt bei neuer Eingabe, Ende und Anhalten ohne Warten (`key=` entfernt laut `hc label --help`); herdr_bridge räumt nur seine eigenen APP_LABELS; Laufzeit im 5-s-Hook-Rahmen; fehlendes hc bricht nichts.

Finding:
  ID: F012
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/leitstand_warten.py:92
  Description: `_passt` liest das Projektlabel aus `hc ls --json`. Das echte `hc ls --json` liefert kein Feld `labels` (live geprüft: 28 Einträge ohne, `hc get` desselben Terminals mit). Der Zweig läuft nur im Test-Stub.
  Spec requirement: AC-7
  Conflict: Rest von F011 besteht: Sitzung mit passendem Label in fremdem Ordner wird nicht geweckt. Seltene Lage, Karte kommt nach 15 Minuten zum PO, nichts geht verloren.
  Remediation: Zweig entfernen oder als bekannte Grenze notieren.

Finding:
  ID: F013
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_needs_you.py:359
  Description: Die Marke merkt sich nurpo auch dann, wenn `hc label` fehlschlug; es wird nicht erneut versucht.
  Spec requirement: AC-3
  Conflict: Nur bei hc-Fehler oder Zeitablauf (1,5 s). Misslungenes Setzen: Karte höchstens 15 Minuten ausgeblendet. Misslungenes Räumen: Fragen dieses Terminals gehen direkt zum PO (sichtbar, nichts geht verloren), bis ein späterer override-Zyklus räumt.
  Remediation: Marke erst nach erfolgreichem Aufruf fortschreiben.

Bestätigungen:

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_needs_you.py:343
  Evidence: Eigene Zeile vor Workflow-Satz, ganze Antwort abgelegt (Zeile 345); Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:139
  Evidence: Ausblenden nur im selben Projekt mit lebendem Leitstand, unter 15 Minuten.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:96
  Evidence: Label nurpo oder Wort in der Meldung hält die Karte; Hook-Seite core/hooks/herdr_needs_you.py:348.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:147
  Evidence: Fremdes Projekt, Leitstand ohne Status, Ohne Projekt, eigene und abgelegte Karten bleiben.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/agents/leitstand.md:49
  Evidence: Anleitung unverändert seit Runde 2; .claude-Kopie gleich geändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: scripts/entscheidung.py:74
  Evidence: Ticket und Thema Pflicht, --ohne-ticket abgewiesen; Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/leitstand_warten.py:295
  Evidence: Beide Projektnamen gelten; Test test_f008 grün. Restfall F012.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:141
  Evidence: Grenze 15 Minuten und unbekannter Beginn getestet.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/herdr_needs_you.py:190
  Evidence: Unveränderte Antwort per json.dumps; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/herdr_needs_you.py:347
  Evidence: antwort_weg ohne Warten, bei neuer Eingabe und Ende.
  Status: CONFIRMED

Weitere Belege zu geänderten Dateien:
Code reference: core/herdr-app/openspec-cockpit/backlog.js:76
Code reference: core/herdr-app/openspec-cockpit/main.js:1084
Code reference: core/herdr-app/openspec-cockpit/modell.js:139

AC-9: nicht ausgeführt, nur Machbarkeit. Machbar, sobald Hook, Wecker und Cockpit auf den beteiligten Rechnern den neuen Stand haben.

**Implementierer:** offen.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Keine Befunde HIGH oder MEDIUM; F012 und F013 sind LOW. Tests: 992 bestanden, 0 fehlgeschlagen, 0 übersprungen (gezielt). AC-9 (echter Lauf) steht noch aus.

## Geprüfte Dateien

- sha256:2fddf5e834165c8c812b2156eed7af5ee62cd3ddba69ba0473949e0fc69ee23a  core/agents/leitstand.md
- sha256:d322f7edc75894192199e067d471b30e92e5991114e5ab5ca11fb866004e15ce  core/herdr-app/openspec-cockpit/backlog.js
- sha256:40c3e16a1e92073cdff91d00949b4fa2ee1c43c872eb55da120897acc122a431  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:6160890b8fb399535eeb5637937210b493ac62881f20179769c95bdd0a1fe4cc  core/herdr-app/openspec-cockpit/main.js
- sha256:0cca0e0488b8ab926edc092c437d53f08323661ac9953eb911c79f6d4d168022  core/herdr-app/openspec-cockpit/modell.js
- sha256:314789bbb8b8f313deb8e27e08bd089c15f23a82213947d300170b83f0449507  core/hooks/herdr_needs_you.py
- sha256:a66770db2a9cbf4b5cb3d5e290e12d91b93e729db5a62536ec4ed4038fac8e1a  core/hooks/leitstand_warten.py
- sha256:3be8d626746903ba27666714c47bc2f76f6a3dae1ab97e41288233b6191b2af4  scripts/entscheidung.py

## Prüfbasis

- base: 84b495362ce94dbbc8c3da345b2cf54c391d2627
- blob:cb0c18922109aabcab3b0881ac2b2506ff598b07  core/agents/leitstand.md
- blob:69e376ea5a6a4c53765a0909ccdbe6a18fa6a104  core/herdr-app/openspec-cockpit/backlog.js
- blob:c94d3924237d4b554186c873a309d0ea92ff9071  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:960033a71a1c35374db1088803e95654bf316dc8  core/herdr-app/openspec-cockpit/main.js
- blob:fb953caeb28fad703efacadaaa89686954d19acf  core/herdr-app/openspec-cockpit/modell.js
- blob:379a1e21809ab90fa980bdedec130b366a504428  core/hooks/herdr_needs_you.py
- blob:ff9f8913e7ef6cdf75be1fee232efac031ce0de3  core/hooks/leitstand_warten.py
- blob:8a55afc00d4d10812f5a411e1f14aec0170c050b  scripts/entscheidung.py
- fp:7f203be7a53b3e130f86cda957e5033f56559601c32cd53fd7ee524bf685db70  core/agents/leitstand.md
- fp:a8f51d4c731293856c84130cbb36b3eea093948b5ff1186932422d618534d7cc  core/herdr-app/openspec-cockpit/backlog.js
- fp:ea0453adb2f3b256d640053635900930318868d0c23765f0a5e9ffb533d037a8  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:b6fd83ed77d782dfda33bfbbcfa5d5753ff0685c2de96c4bd85bf96f77b033b8  core/herdr-app/openspec-cockpit/main.js
- fp:39d67476ea7f2a07377de31007b6295977657f7db6b8253a5bb884f47c9bf86a  core/herdr-app/openspec-cockpit/modell.js
- fp:87782f82eb9d5548e521f73e164562a241be9ce4a33a3fb6a703d0afd116e20d  core/hooks/herdr_needs_you.py
- fp:a31448c48008a45d466e98bad2bbf1d5b6c2f94766dc0ab38925c507ba7917c9  core/hooks/leitstand_warten.py
- fp:2567acb801f02252fdbf8b98008ed0fcedcfafc5144a82e4711ffc41eaa18e84  scripts/entscheidung.py

## Geprüfte Dateien

- sha256:2fddf5e834165c8c812b2156eed7af5ee62cd3ddba69ba0473949e0fc69ee23a  core/agents/leitstand.md
- sha256:d322f7edc75894192199e067d471b30e92e5991114e5ab5ca11fb866004e15ce  core/herdr-app/openspec-cockpit/backlog.js
- sha256:40c3e16a1e92073cdff91d00949b4fa2ee1c43c872eb55da120897acc122a431  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:6160890b8fb399535eeb5637937210b493ac62881f20179769c95bdd0a1fe4cc  core/herdr-app/openspec-cockpit/main.js
- sha256:0cca0e0488b8ab926edc092c437d53f08323661ac9953eb911c79f6d4d168022  core/herdr-app/openspec-cockpit/modell.js
- sha256:314789bbb8b8f313deb8e27e08bd089c15f23a82213947d300170b83f0449507  core/hooks/herdr_needs_you.py
- sha256:a66770db2a9cbf4b5cb3d5e290e12d91b93e729db5a62536ec4ed4038fac8e1a  core/hooks/leitstand_warten.py
- sha256:3be8d626746903ba27666714c47bc2f76f6a3dae1ab97e41288233b6191b2af4  scripts/entscheidung.py

## Prüfbasis

- base: 84b495362ce94dbbc8c3da345b2cf54c391d2627
- blob:cb0c18922109aabcab3b0881ac2b2506ff598b07  core/agents/leitstand.md
- blob:69e376ea5a6a4c53765a0909ccdbe6a18fa6a104  core/herdr-app/openspec-cockpit/backlog.js
- blob:c94d3924237d4b554186c873a309d0ea92ff9071  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:960033a71a1c35374db1088803e95654bf316dc8  core/herdr-app/openspec-cockpit/main.js
- blob:fb953caeb28fad703efacadaaa89686954d19acf  core/herdr-app/openspec-cockpit/modell.js
- blob:379a1e21809ab90fa980bdedec130b366a504428  core/hooks/herdr_needs_you.py
- blob:ff9f8913e7ef6cdf75be1fee232efac031ce0de3  core/hooks/leitstand_warten.py
- blob:8a55afc00d4d10812f5a411e1f14aec0170c050b  scripts/entscheidung.py
- fp:7f203be7a53b3e130f86cda957e5033f56559601c32cd53fd7ee524bf685db70  core/agents/leitstand.md
- fp:a8f51d4c731293856c84130cbb36b3eea093948b5ff1186932422d618534d7cc  core/herdr-app/openspec-cockpit/backlog.js
- fp:ea0453adb2f3b256d640053635900930318868d0c23765f0a5e9ffb533d037a8  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:b6fd83ed77d782dfda33bfbbcfa5d5753ff0685c2de96c4bd85bf96f77b033b8  core/herdr-app/openspec-cockpit/main.js
- fp:39d67476ea7f2a07377de31007b6295977657f7db6b8253a5bb884f47c9bf86a  core/herdr-app/openspec-cockpit/modell.js
- fp:87782f82eb9d5548e521f73e164562a241be9ce4a33a3fb6a703d0afd116e20d  core/hooks/herdr_needs_you.py
- fp:a31448c48008a45d466e98bad2bbf1d5b6c2f94766dc0ab38925c507ba7917c9  core/hooks/leitstand_warten.py
- fp:2567acb801f02252fdbf8b98008ed0fcedcfafc5144a82e4711ffc41eaa18e84  scripts/entscheidung.py

## Geprüfte Dateien

- sha256:2fddf5e834165c8c812b2156eed7af5ee62cd3ddba69ba0473949e0fc69ee23a  core/agents/leitstand.md
- sha256:d322f7edc75894192199e067d471b30e92e5991114e5ab5ca11fb866004e15ce  core/herdr-app/openspec-cockpit/backlog.js
- sha256:40c3e16a1e92073cdff91d00949b4fa2ee1c43c872eb55da120897acc122a431  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:6160890b8fb399535eeb5637937210b493ac62881f20179769c95bdd0a1fe4cc  core/herdr-app/openspec-cockpit/main.js
- sha256:0cca0e0488b8ab926edc092c437d53f08323661ac9953eb911c79f6d4d168022  core/herdr-app/openspec-cockpit/modell.js
- sha256:314789bbb8b8f313deb8e27e08bd089c15f23a82213947d300170b83f0449507  core/hooks/herdr_needs_you.py
- sha256:a66770db2a9cbf4b5cb3d5e290e12d91b93e729db5a62536ec4ed4038fac8e1a  core/hooks/leitstand_warten.py
- sha256:3be8d626746903ba27666714c47bc2f76f6a3dae1ab97e41288233b6191b2af4  scripts/entscheidung.py

## Prüfbasis

- base: 84b495362ce94dbbc8c3da345b2cf54c391d2627
- blob:cb0c18922109aabcab3b0881ac2b2506ff598b07  core/agents/leitstand.md
- blob:69e376ea5a6a4c53765a0909ccdbe6a18fa6a104  core/herdr-app/openspec-cockpit/backlog.js
- blob:c94d3924237d4b554186c873a309d0ea92ff9071  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:960033a71a1c35374db1088803e95654bf316dc8  core/herdr-app/openspec-cockpit/main.js
- blob:fb953caeb28fad703efacadaaa89686954d19acf  core/herdr-app/openspec-cockpit/modell.js
- blob:379a1e21809ab90fa980bdedec130b366a504428  core/hooks/herdr_needs_you.py
- blob:ff9f8913e7ef6cdf75be1fee232efac031ce0de3  core/hooks/leitstand_warten.py
- blob:8a55afc00d4d10812f5a411e1f14aec0170c050b  scripts/entscheidung.py
- fp:7f203be7a53b3e130f86cda957e5033f56559601c32cd53fd7ee524bf685db70  core/agents/leitstand.md
- fp:a8f51d4c731293856c84130cbb36b3eea093948b5ff1186932422d618534d7cc  core/herdr-app/openspec-cockpit/backlog.js
- fp:ea0453adb2f3b256d640053635900930318868d0c23765f0a5e9ffb533d037a8  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:b6fd83ed77d782dfda33bfbbcfa5d5753ff0685c2de96c4bd85bf96f77b033b8  core/herdr-app/openspec-cockpit/main.js
- fp:39d67476ea7f2a07377de31007b6295977657f7db6b8253a5bb884f47c9bf86a  core/herdr-app/openspec-cockpit/modell.js
- fp:87782f82eb9d5548e521f73e164562a241be9ce4a33a3fb6a703d0afd116e20d  core/hooks/herdr_needs_you.py
- fp:a31448c48008a45d466e98bad2bbf1d5b6c2f94766dc0ab38925c507ba7917c9  core/hooks/leitstand_warten.py
- fp:2567acb801f02252fdbf8b98008ed0fcedcfafc5144a82e4711ffc41eaa18e84  scripts/entscheidung.py
