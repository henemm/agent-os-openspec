# Adversary Dialog — feat-1159-dirigent-schritte
Spec: docs/specs/feat-1159-dirigent-schritte.md
Datum: 2026-12-19 18:19

## Checkliste
- [x] **Input:** Workflow-Stand der Aufgabe (Platte, je Rechner), Terminals und Labels aus `hc`, Issue-Kommentare.
- [x] **Output:** Start der Sitzung für den nächsten Schritt, abgekoppelter `ship.py`-Lauf oder „Needs you“-Meldung an den PO.
- [x] **Side effects:** Marker-Kommentare `Ausliefern: Start <Zeit>` im Issue; Beenden ruhender Sitzungen mit veraltetem Schrittlabel.
- [x] **AC-1:** Given eine offene Aufgabe ohne Stand / When eine Runde läuft / Then startet der Dirigent eine Sitzung mit `/agent-os-openspec:klaeren #n` (nicht `/00-intake`) und dem Label `openspec.dirigent_schritt=klaeren`.
- [x] **AC-2:** Given Phase 1–3 mit `spec_file`, nicht freigegeben / When eine Runde läuft / Then gibt es sofort eine „Needs you“-Meldung und es wird nichts gestartet oder beendet.
- [x] **AC-3:** Given Phase 4–6 und `spec_approved` ohne `by=auto`-Eintrag / When eine Runde läuft / Then startet `bauen`; Given Phase 6b/7 / Then startet `pruefen`.
- [x] **AC-4:** Given die Spec-Freigabe steht in `approvals` mit `by=auto` / When eine Runde läuft / Then „Needs you“ und kein Bauen.
- [x] **AC-5:** Given ein BROKEN-Urteil und `/pruefen` hat `phase6_implement` gesetzt / When eine Runde läuft / Then startet `bauen` erneut (einmaliger Rücksprung); Given zwei BROKEN mit letztem BROKEN / Then „Needs you“ und kein Start.
- [x] **AC-6:** Given `phase8_complete` (laufend oder archiviert), `spec_approved`, letztes Urteil VERIFIED, `ship_status` open / When eine Runde läuft / Then startet `hc run --bg` mit `ship.py --merge squash`, `--cwd` Arbeitsordner, Aufgaben-Labels und Marker-Kommentar `Ausliefern: Start <Zeit>`. Fehlt VERIFIED oder die Freigabe, wird nicht ausgeliefert.
- [x] **AC-7:** Given der erste Fehlschlag (`failed`, oder `running` ohne lebendes Terminal seit 5 Minuten) / When eine Runde läuft / Then startet einmal `/agent-os-openspec:60-validate #n` mit `ship_note`; Given der zweite Fehlschlag / Then „Needs you“ in Alltagssprache ohne Git-Auftrag, und `Ausliefern: neu` setzt zurück.
- [x] **AC-8:** Given der Dirigent wird neu gestartet / When der Stand `ship_status=running` mit lebendem Terminal oder eine lebende Sitzung mit passendem Label zeigt / Then startet nichts doppelt, und der Schritt folgt aus dem Stand auf der Platte.
- [x] **AC-9:** Given der Stand ist unlesbar (Rechner antwortet nicht, kaputte Datei) / When eine Runde läuft / Then startet diese Aufgabe nicht, die übrigen laufen weiter.
- [x] **AC-10:** Given `git worktree list` liefert keinen eindeutigen Arbeitsordner / When bauen oder prüfen ansteht / Then läuft es im Repo-Ordner; When ausliefern ansteht / Then „Needs you“ und kein `ship.py`-Start.
- [x] **AC-11:** Given `dirigent_herdr.py <Repo> '#N' --aufgabe` / When der Dirigent läuft / Then ist die Soll-Liste nur dieses Issue, die Abnahme bleibt, die Epic-Prüfung entfällt und der Lauf endet nach der Abnahme.
- [x] **AC-12:** Given eine Sitzung ruht mindestens `RUHE_S` und ihr Label `openspec.dirigent_schritt` weicht vom Schritt laut Stand ab / When eine Runde läuft / Then wird sie beendet und der nächste Schritt gestartet, `starts[n]` beginnt neu; Given `ablauf` ist nicht `rollen` / Then wird nichts weitergeschaltet und keine Sitzung wegen Schrittwechsel beendet (alter Ablauf unverändert).
- [x] **AC-13:** Given `ship_status` done/skipped und das Issue ist 15 Minuten nach `ship_at` noch oder wieder offen / When eine Runde läuft / Then neuer Anlauf mit klaeren; Given das Issue ist geschlossen / Then gilt die Aufgabe als fertig; Given `abandoned` / Then wie kein Stand; Given `no_build_reason` / Then „Needs you“.
- [x] **AC-14:** Given ein archivierter Stand mit offenem Auslieferungs- oder Deploy-Stand (#705) / When eine Runde läuft / Then zeigt der Dirigent den Lieferstand bis `done` und meldet `failed` als „Needs you“; When `workflow.py plan` ohne aktiven Workflow läuft / Then zeigt es den jüngsten archivierten Workflow mit offenem Stand.
- [x] **AC-15:** Given `klaeren.md`, `bauen.md`, `pruefen.md` / When die Skills generiert sind / Then enthalten Befehle und Skills den Zusatz `Auftraggeber dirigent` (kein `hc send`, kein Selbstschließen, kein Ausliefern, kein `auto-approve` in klaeren) und `docs/befehle/rollen.md` beschreibt ihn.

## Dialog

### Runde 1
**Adversary:**
Finding:
  ID: F001
  Severity: HIGH
  Category: spec_violation
  Code reference: core/hooks/dirigent_herdr_schritte.py:152
  Description: `_stand_lesen` liest ohne `ort[n]` (frischer Zustand nach Neustart) nur lokal. `ort` wird nur im Prozess in dhp.starten gesetzt. Liegt der Stand auf einem anderen Rechner, ist der lokale Treffer None (oder ein veralteter) und `naechster_schritt` liefert klaeren/neu.
  Spec requirement: AC-8 / Impl.-Punkt 5 — nach Neustart folgt der Schritt aus dem Stand; alle Rechner mit Ordner fragen
  Conflict: falscher Schritt/Doppelstart von klaeren nach Neustart bei Mehr-Rechner-Betrieb; kein Test deckt dies (test_ac8 nur lokal)
  Remediation: ohne ort[n] alle Rechner aus dr.laden() mit Ordner fragen (lesbare Treffer, juengster gewinnt; ein unlesbarer -> Aufgabe startet nicht); Test mit Fake-Remote.
Finding:
  ID: F002
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_herdr_schritte.py:178
  Description: `no_build_reason` wird vor der Pruefung `offen` ausgewertet; ein geschlossenes Issue mit no_build_reason erzeugt in jeder Runde erneut Needs you (Probelauf: naechster_schritt(..., offen=False) -> needs_you).
  Spec requirement: AC-13 — geschlossen gilt als fertig; no_build_reason -> Needs you (Reihenfolge unklar)
  Conflict: Dauermeldung fuer bereits geschlossene Aufgabe
  Remediation: bei offen=False und no_build_reason fertig melden (oder Spec klaeren).
Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_herdr.py:322
  Description: Der Marker `Ausliefern: Start` wird vor `hc run` geschrieben; scheitert hc run, zaehlt der Versuch trotzdem (spaeter validate nach 5 Min.). Begrenzt, kein Doppelstart.
  Spec requirement: AC-7
  Conflict: leichte Fehlzaehlung
  Remediation: akzeptabel; ggf. dokumentieren.
Probelaeufe: naechster_schritt fuer 14 Standvarianten (Phase 1-8, auto-Freigabe, 2xBROKEN dann VERIFIED, geschlossen, ohne ship_status) wie spezifiziert; Fernquelltext (`python3 -c`) laeuft lokal und liefert JSON; echte archivierte Staende (#1283, #1158: ablauf nicht rollen -> `alt`, Worktree korrekt gefunden).
**Implementierer:** (nicht beteiligt)

### Runde 2
**Adversary:**
Nachweise geprueft: Marker nur von Rollen mit Schreibrecht und erste Zeile (dirigent_herdr_schritte.py:230), Selbstschliessen nur bei ruhender Sitzung mit abweichendem Label und nur wenn ein Start folgt (:292), `alt` beendet nichts (:341), ship.py nur bei VERIFIED+spec_approved (:196), Git-Woerter nur in `Ausliefern: neu`-Hinweis (kein Git-Auftrag). Luecke aus Runde 1 (F001) bleibt offen; F002 offen.
Tests: gezielt 283 passed (dirigent_herdr|workflow_plan), erweitert ~60% der Teilmenge klaeren/bauen/pruefen/rollen/skill/ship/dirigent ohne Fehler bis Zeitlimit; Gesamtlauf nicht beendet (qa_gate.test_command fehlt, direkter Lauf nach 580 s bei 21% abgebrochen, ohne Fehler); sync_skills --check gruen.
**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).


## Verdict

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_herdr_schritte.py:181
  Evidence: kein Stand -> klaeren; programm() baut /agent-os-openspec:klaeren, Label dirigent_schritt; Test gruen
  Status: CONFIRMED
Confirmation:
  AC: AC-2 bis AC-6, AC-10 bis AC-15
  Code reference: core/hooks/dirigent_herdr.py:262
  Evidence: Entscheidungsfunktion naechster_schritt, Plaene in _planen, --aufgabe in main; Probelaeufe und Tests gruen; plan: workflow.py:4628
  Status: CONFIRMED
Confirmation:
  AC: AC-7
  Code reference: core/hooks/workflow.py:4628
  Evidence: validate einmal bei versuche==1, danach Needs you (dirigent_herdr_schritte.py:215); Neu-Marker setzt zurueck (:233)
  Status: CONFIRMED
Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_herdr_schritte.py:172
  Evidence: Ausnahme -> None -> Aufgabe startet nicht, andere laufen (test_ac9)
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_herdr_schritte.py:182
  Evidence: F001 behoben, _stand_lesen fragt ohne ort[n] alle Rechner, laufend vor archiviert, unlesbar -> kein Start; test_f001_* gruen (286 passed)
  Status: CONFIRMED
Confirmation:
  AC: AC-13
  Code reference: core/hooks/dirigent_herdr_schritte.py:247
  Evidence: F002 behoben, geschlossenes Issue mit no_build_reason -> fertig; test_f002 gruen
  Status: CONFIRMED

### Runde 3 (Nachpruefung der Fixes)
**Adversary:** F001 und F002 behoben; Ausnahmen `usage` und `machine_unavailable` bei mobil:true verletzen weder AC-8 noch AC-9 (Rest-Risiko LOW). 286 passed, 0 failed.

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
F001 (HIGH): behoben. F002 (MEDIUM): behoben.

## Geprüfte Dateien

- sha256:af00229dc579f210100313e12d852fd038c80a681cd9e35d73a5e1ad05a510da  core/hooks/dirigent_herdr.py
- sha256:6431a0495144c4947211be5e660b47d3260306d79a724c6912f6266952f8de0a  core/hooks/dirigent_herdr_schritte.py
- sha256:16e25f0648237b4e99baf35e433cf483ab40a711a4a38849c2228115c8304e0f  core/hooks/workflow.py

## Prüfbasis

- base: 522b4e7694a1c845e6c9c3de5c366f822cb5c42b
- blob:4e00c989fb9a7c70b7992476186d5f29f087f4a6  core/hooks/dirigent_herdr.py
- blob:fb47b90f910a28e82ac174678f53760deb05e471  core/hooks/dirigent_herdr_schritte.py
- blob:93e04ed50056a95c43da9e2508fdfaa547ba736e  core/hooks/workflow.py
- fp:d21877ed0bab51cd5b904b532ba61d771849028b3e6671ac441f9e326ca076a8  core/hooks/dirigent_herdr.py
- fp:5c15a76f2d994293ba2cda26e42225d4b4c540029b419bc21e89dbb19dd60e85  core/hooks/dirigent_herdr_schritte.py
- fp:76aee32965255e193184a7c32c8b72cd0834b30d08e8e6397a84b2ff0367f8e8  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:af00229dc579f210100313e12d852fd038c80a681cd9e35d73a5e1ad05a510da  core/hooks/dirigent_herdr.py
- sha256:9186440483ecc57097c1b077cf08274881346d9a5234efd29c97d60c378aa74a  core/hooks/dirigent_herdr_schritte.py
- sha256:16e25f0648237b4e99baf35e433cf483ab40a711a4a38849c2228115c8304e0f  core/hooks/workflow.py

## Prüfbasis

- base: 522b4e7694a1c845e6c9c3de5c366f822cb5c42b
- blob:4e00c989fb9a7c70b7992476186d5f29f087f4a6  core/hooks/dirigent_herdr.py
- blob:9c8c23c7c756127e28e609f38f080fa3cb8c49e4  core/hooks/dirigent_herdr_schritte.py
- blob:93e04ed50056a95c43da9e2508fdfaa547ba736e  core/hooks/workflow.py
- fp:d21877ed0bab51cd5b904b532ba61d771849028b3e6671ac441f9e326ca076a8  core/hooks/dirigent_herdr.py
- fp:4eb22503003f3719d143e8a05bf9aac989171c52379d5f8d5fd95e6ac01f2a09  core/hooks/dirigent_herdr_schritte.py
- fp:76aee32965255e193184a7c32c8b72cd0834b30d08e8e6397a84b2ff0367f8e8  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:af00229dc579f210100313e12d852fd038c80a681cd9e35d73a5e1ad05a510da  core/hooks/dirigent_herdr.py
- sha256:9186440483ecc57097c1b077cf08274881346d9a5234efd29c97d60c378aa74a  core/hooks/dirigent_herdr_schritte.py
- sha256:16e25f0648237b4e99baf35e433cf483ab40a711a4a38849c2228115c8304e0f  core/hooks/workflow.py

## Prüfbasis

- base: 522b4e7694a1c845e6c9c3de5c366f822cb5c42b
- blob:4e00c989fb9a7c70b7992476186d5f29f087f4a6  core/hooks/dirigent_herdr.py
- blob:9c8c23c7c756127e28e609f38f080fa3cb8c49e4  core/hooks/dirigent_herdr_schritte.py
- blob:93e04ed50056a95c43da9e2508fdfaa547ba736e  core/hooks/workflow.py
- fp:d21877ed0bab51cd5b904b532ba61d771849028b3e6671ac441f9e326ca076a8  core/hooks/dirigent_herdr.py
- fp:4eb22503003f3719d143e8a05bf9aac989171c52379d5f8d5fd95e6ac01f2a09  core/hooks/dirigent_herdr_schritte.py
- fp:76aee32965255e193184a7c32c8b72cd0834b30d08e8e6397a84b2ff0367f8e8  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:af00229dc579f210100313e12d852fd038c80a681cd9e35d73a5e1ad05a510da  core/hooks/dirigent_herdr.py
- sha256:9186440483ecc57097c1b077cf08274881346d9a5234efd29c97d60c378aa74a  core/hooks/dirigent_herdr_schritte.py
- sha256:16e25f0648237b4e99baf35e433cf483ab40a711a4a38849c2228115c8304e0f  core/hooks/workflow.py

## Prüfbasis

- base: 522b4e7694a1c845e6c9c3de5c366f822cb5c42b
- blob:4e00c989fb9a7c70b7992476186d5f29f087f4a6  core/hooks/dirigent_herdr.py
- blob:9c8c23c7c756127e28e609f38f080fa3cb8c49e4  core/hooks/dirigent_herdr_schritte.py
- blob:93e04ed50056a95c43da9e2508fdfaa547ba736e  core/hooks/workflow.py
- fp:d21877ed0bab51cd5b904b532ba61d771849028b3e6671ac441f9e326ca076a8  core/hooks/dirigent_herdr.py
- fp:4eb22503003f3719d143e8a05bf9aac989171c52379d5f8d5fd95e6ac01f2a09  core/hooks/dirigent_herdr_schritte.py
- fp:76aee32965255e193184a7c32c8b72cd0834b30d08e8e6397a84b2ff0367f8e8  core/hooks/workflow.py
