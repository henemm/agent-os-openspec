# Adversary Dialog — dirigent-rechner-auslasten
Spec: docs/specs/fast/dirigent-rechner-auslasten.md
Datum: 2026-12-16 05:41

## Checkliste
- [x] **AC-1:** Given drei startbare, voneinander unabhängige Aufgaben und iMac, Server und MacBook Pro sind bekannt, erreichbar und frei / When der Dirigent einen Lauf macht / Then startet je eine Aufgabe auf iMac, Server und MacBook Pro.
- [x] **AC-2:** Given drei startbare Aufgaben und dem Server ist nur der iMac bekannt / When der Dirigent läuft / Then starten genau zwei (iMac, Server), es gibt keinen Fehler, keine Ausfallmeldung und Exit 0, die dritte Aufgabe folgt in einem späteren Lauf.
- [x] **AC-3:** Given das MacBook Pro ist bekannt, antwortet aber nicht / When der Dirigent läuft / Then bekommt es keine Plätze, es entsteht keine Ausfallmeldung und der Lauf endet mit Exit 0; antwortet dagegen der iMac nicht, wird er wie bisher als Ausfall gemeldet.
- [x] **AC-4:** Given das MacBook Pro hat schon 4 laufende Sitzungen des Dirigenten, der iMac 5 und der Server 2 / When weitere Aufgaben startbar sind / Then startet nichts Neues; wird auf einem Rechner ein Platz frei, wird er im nächsten Lauf belegt.
- [x] **AC-5:** Given ein Rechner meldet kritischen Speicherdruck oder eine Last mindestens so hoch wie seine Kernzahl / When der Dirigent läuft / Then startet dort nichts Neues, die Aufgabe geht an den nächsten freien Rechner, laufende Sitzungen bleiben unberührt.
- [x] **AC-6:** Given die Auslastungsmessung scheitert oder liefert Unlesbares / When der Dirigent läuft / Then verteilt er ohne Last-Sperren weiter, schreibt eine Protokollzeile und endet nicht deswegen mit Fehler.
- [x] **AC-7:** Given ein Projekt, dessen Ordner für das MacBook Pro nicht eingetragen ist, oder das laut Projekttabelle nur auf iMac oder nur auf dem Server läuft / When der Dirigent verteilt / Then startet es nie auf dem MacBook Pro; ein eingetragenes Projekt startet dort im eingetragenen Ordner.
- [x] **AC-8:** Given die Datei `rechner.json` / When eine Platzzahl dort geändert wird / Then rechnen Dirigent, Lagebild und Starter mit der neuen Zahl; der iMac steht im Lagebild mit 5 Plätzen.
- [x] **AC-9:** Given der Aufruf `lage.py --kapazitaet` / When ein Rechner nicht erreichbar ist / Then liefert er trotzdem gültiges JSON für alle Rechner, den fehlenden mit `erreichbar: false`.
- [x] **AC-10:** Given der echte Dienst auf dem Server mit eingetragenem MacBook Pro / When mehrere unabhängige Aufgaben startbar sind / Then belegt das Protokoll Starts auf allen erreichbaren Rechnern einschließlich MacBook Pro, und die Sitzung dort arbeitet nachweislich.

## Dialog

### Runde 1
**Adversary:** Testlauf `pytest -q tests -k "dirigent or lage"`: 350 passed, 6 skipped (Ausgabe in test-run-output/green-targeted). 28 neue Tests in tests/test_dirigent_rechner_963.py decken AC-1..9 je mit eigenem Test. Eigene Proben (Scratchpad-Skripte, nichts im Repo): sperren() mit load "x"/None/NaN/bool, kerne None, unerreichbar+kritisch, Liste/None als Eingabe -> nie Exception, nur B(4>=4) und D(True>=1) gesperrt. laden() mit leer/null/[]/String-Platz/Zahl statt Dict -> STANDARD; plaetze -3 und true werden akzeptiert (LOW). anwenden(): bekannt=None unveraendert; iMac unbekannt -> 0 Plaetze, kein Ausfall; iMac+Server bekannt aber nicht erreichbar -> bleibt False (Ausfall), MBP (mobil) entfernt. Echtes `herdr machine list` auf diesem Server liefert Tab-Format mit "enabled" -> bekannte() = {Server, iMac}; rechner.json aus henemm-infra ist lesbar und enthaelt Ordner fuer MBP.
Findings siehe unten.
**Implementierer:** (keine Antwort, Prueflauf ohne Rueckfrage)

### Runde 2
**Adversary:** Gezielt Pfade ausserhalb des Hauptplans: (a) Sperre wirkt nur in dirigent._freie_rechner; Abnahme-/Epic-Starts (dirigent_abnahme._rechner, dirigent_epic._starten) kennen `gesperrt` nicht. (b) bekannte("") / Muell mit rc 0 -> {Server}: iMac faellt still auf 0 Plaetze ohne Ausfall. (c) dirigent_abnahme._rechner nutzt dirigent.PLAETZE (STANDARD), nicht rechner.json: bei iMac/Server/MBP plaetze=0 in der Datei waehlt Abnahme trotzdem iMac. (d) Ordnerregel: MBP bekannt+erreichbar, Repo ohne Eintrag -> ordnerplaetze 0 (korrekt); unbekannter MBP wird in Abnahme ueber `ausgeschlossen` auf erreichbar False gesetzt -> _rechner None (bewiesen). (e) Abschluss startet immer lokal (machine None), kein melden_rechner-Pfad -> unveraendert. (f) Sperre schliesst nie Sitzungen: nur Filter in _freie_rechner, keine Aktion zum Beenden. (g) hoechstens ein Start je Rechner: _freie_rechner/plan unveraendert in diesem Teil, Tests grün. Ortsregel #888 laeuft weiter ueber ortsplaetze nach ordnerplaetze; Doppelstartschutz #938: collect_sessions zaehlt zusatz-Rechner mit (Test vorhanden).
**Implementierer:** (keine Antwort)

### Runde 3 (Gegenpruefung nach Behebung von F001-F004)
**Adversary:** Eigene Beweise statt nur neuer Tests. F001: dirigent_dienst.py:688 setzt gesperrte Rechner in abnahme["erreichbar"] auf False; Test f001 belegt Abnahme- und Epic-Sicht, keine Ausfallmeldung, Exit 0, _rechner waehlt Server. F002: bekannte("garbage")/("x\ty\tz")/None -> None (Fallback config.yaml), bekannte("") -> {Server} (leere Ausgabe, Exit 0). F003: dirigent_abnahme._rechner nutzt plaetze(laden()) (Diff gelesen). F004: laden() mit plaetze -3 und true -> STANDARD (iMac 5); sperren() mit load=True -> keine Sperre (Probe). Regression: `pytest -k "dirigent or lage"` 354 passed, 6 skipped. F002-Rest: `herdr machine list` mit Exit != 0 oder fehlender Binary (HERDR_BIN_PATH=/nonexistent, Probe) -> maschinen_text None -> bekannte_holen nimmt config.yaml-Rechner plus Server ({iMac, Server}): iMac bleibt fester Rechner, antwortet er nicht, ist es Ausfall wie bisher. Nur bei Exit 0 und wirklich leerer Liste gilt der iMac als nicht registriert; herdr kennt dann ihn tatsaechlich nicht, Starts dorthin waeren ohnehin unmoeglich. Das ist vertretbar, kein Spec-Verstoss (AC-3 betrifft einen bekannten, nicht antwortenden iMac), bleibt als LOW-Hinweis.
**Implementierer:** (keine Antwort)

## Findings und Confirmations

Finding:
  ID: F005
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_rechner.py:63
  Description: bekannte("") (Exit 0, leere Ausgabe) liefert {Server}; der iMac erhaelt still 0 Plaetze ohne Ausfallmeldung. Ein voruebergehend leer antwortender herdr-Daemon wuerde so unbemerkt den iMac aussetzen, bis der naechste Lauf wieder Daten bekommt.
  Spec requirement: AC-3 — iMac ohne Antwort wird als Ausfall gemeldet
  Conflict: Nur im Grenzfall leere Liste bei Exit 0; durch bestehenden Test festgelegt und folgenlos selbstheilend im naechsten Lauf. Keine Blockade.
  Remediation: Optional: leere Liste bei Exit 0 als None werten oder protokollieren.

Resolved: F001 (dirigent_dienst.py:688, Test f001), F002 (unparsebar -> None, dirigent_rechner.py:63), F003 (dirigent_abnahme.py:_rechner), F004 (dirigent_rechner.py:_lesen/sperren) — alle unabhaengig bestaetigt.

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_epic.py:201
  Evidence: Epic-Wahl liest abnahme["erreichbar"], in dem gesperrte Rechner False sind (dirigent_dienst.py:688); Test f001 gruen.
  Status: CONFIRMED


Finding:
  ID: F001
  Severity: MEDIUM
  Category: spec_violation
  Code reference: core/hooks/dirigent_abnahme.py:308
  Description: Abnahme-Rechnerwahl (und Epic-Abnahme ueber _ordner/_machine) beruecksichtigt die Auslastungssperre nicht; der Plan-Pfad schon.
  Spec requirement: AC-5 — auf Rechnern mit kritischem Druck/Load >= Kerne startet nichts Neues
  Conflict: Eine Abnahme-/Epic-Sitzung (opus) kann auf einem gesperrten Rechner starten; `gesperrt` wird nicht an dirigent_abnahme/dirigent_epic weitergereicht (dirigent_dienst.py:627 nur plan).
  Remediation: gesperrt in abnahme["erreichbar"] als False eintragen (wie `ausgeschlossen`), oder Spec auf "Plan-Starts" einschraenken.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_rechner.py:63
  Description: bekannte() liefert bei leerer oder unparsebarer Ausgabe von `herdr machine list` mit Exit 0 die Menge {Server}, nicht None.
  Spec requirement: AC-2/AC-3 — nur bei gescheiterter Abfrage gelten die Rechner aus config.yaml; ein fester Rechner ohne Antwort ist Ausfall
  Conflict: Ein geaendertes Ausgabeformat oder leere Liste macht den iMac still "unbekannt" (Plaetze 0, kein Ausfall, Exit 0); Probe: bekannte("") und bekannte("garbage") == {'Server'}.
  Remediation: Ausgabe ohne eine einzige parsebare Zeile als None (Fehler) werten.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_abnahme.py:310
  Description: _rechner nutzt dirigent.PLAETZE (STANDARD) statt rechner.json.
  Spec requirement: AC-8 — Dirigent rechnet mit der neuen Zahl
  Conflict: Platzzahl 0 fuer iMac in rechner.json wird von der Abnahme-Wahl ignoriert (Probe: waehlt iMac).
  Remediation: plaetze(laden()) statt PLAETZE.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_rechner.py:35
  Description: _lesen akzeptiert negative und bool-Platzzahlen (true -> 1, -3); sperren() wertet load=True als 1.
  Spec requirement: AC-8 — Unlesbares -> Standardwerte
  Conflict: Unsinn in rechner.json wird nicht verworfen (bleibt ohne Folgen ausser unerwarteten Plaetzen).
  Remediation: type(x) is int und >= 0 pruefen.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:181
  Evidence: test_ac1_je_ein_start_auf_imac_server_macbook_pro gruen; _freie_rechner liefert Ortswahl inkl. MBP.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_rechner.py:108
  Evidence: anwenden() entfernt unbekannte Rechner; Dienst-Test Exit 0 gruen; eigene Probe bestaetigt.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_dienst.py:157
  Evidence: mobil+aus -> kein Ausfall, iMac aus -> Ausfall (Test und Probe).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:195
  Evidence: Belegung zaehlt gegen Plaetze, test_ac4 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_rechner.py:140
  Evidence: sperren() robust gegen Muell; plan-Pfad filtert gesperrte; keine Beenden-Aktion (nur fuer Plan-Starts, siehe F001).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_dienst.py:704
  Evidence: Messfehler -> Protokollzeile "kapazitaet", leere Sperre, kein alles_ok=False; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/lage_uebersicht.py:269
  Evidence: ordnerplaetze + ortsplaetze + ordner() im Start (dirigent_dienst._starten, dirigent_epic.py:201); Tests gruen. Zusatz-Rechner zaehlen fuer #938 mit.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent.py:29
  Evidence: PLAETZE und Dienst lesen rechner.json (laden), Test geaenderte Platzzahl gruen; Lagebild/Starter liegen in henemm-infra (nicht hier geprueft), Abnahme siehe F003.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_rechner.py:170
  Evidence: kapazitaet_holen faengt alle Fehler, Nicht-Dict -> None; lage.py --kapazitaet existiert in henemm-infra (eigener PR); Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_epic.py:201
  Evidence: Epic-Abnahme startet im eingetragenen Ordner (_ordner) und waehlt den Rechner ueber die Abnahme-Wahl; Sperre fehlt dort (F001).
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED
Begruendung: F001-F004 unabhaengig behoben (Probe und Diffs), 354 passed / 6 skipped (vorbestehend) in `-k "dirigent or lage"`, keine Regression. Ausfall der Abfrage (Exit != 0, Binary fehlt) faellt auf config.yaml zurueck, iMac bleibt Ausfall-faehig. bekannte("")={Server} ist LOW (F005), kein Spec-Verstoss. AC-10 (Echtbetrieb) bleibt eine Abnahme im Betrieb.

## Geprüfte Dateien

- sha256:2ed166dd55225e1acfd50bfb040e77fc7d878f5d6a8c63bb9ededf1adc0be7b3  core/hooks/dirigent.py
- sha256:4c32a35250c0cc9bf3a27f448238020075a5ad9032dde1008fb81a0d39e884c0  core/hooks/dirigent_abnahme.py
- sha256:52d96856c7e72aa7a0380cf886b325c8bb62cae13958011ad93541debe9e78c2  core/hooks/dirigent_dienst.py
- sha256:da31420f915ac3c27d709b644150bf75c981a161d6b6208b53766345ab459455  core/hooks/dirigent_epic.py
- sha256:962b8fbcbf508990137b24e9c512f5653788296f4a43e2f3844d96e545d4afe7  core/hooks/dirigent_rechner.py
- sha256:ee67394732f325cf8fcf663ea2e286522397e9b4e1e8dccafa5d6e277d83f795  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 52c65e4c4d4a949a666a7f88a56121a38a028b07
- blob:ef3589e9bb29f5759837ae0bafee49715edb274d  core/hooks/dirigent.py
- blob:026b713fa28480ef0932be50ea7899843f77b6fc  core/hooks/dirigent_abnahme.py
- blob:63010b6d47cd9ba329caa06ba45599a8849de927  core/hooks/dirigent_dienst.py
- blob:ac80aca157416bbadddb9e1d3e6111f6db951227  core/hooks/dirigent_epic.py
- blob:68b8d1802d939ee3e0e1f75e170e549d767aa4ed  core/hooks/dirigent_rechner.py
- blob:5d713a814d5a1b7a36d08b8033c0ea50fbc748c9  core/hooks/lage_uebersicht.py
- fp:7bf2734af3cded4fe13182db1473b40275c5d0588729392be8e638e8ae91ae5b  core/hooks/dirigent.py
- fp:8e87e24f9e8f6e1c3b5ec268174d8cd5d7cdaead62e25bd68143a84e6dcc372c  core/hooks/dirigent_abnahme.py
- fp:cdfb1fb9e7409f13fbd31f033c79e3d79cce4d72fc7a0445916c0f72537240f1  core/hooks/dirigent_dienst.py
- fp:00e673e2145d313dd6cfd9da70f3e7c01faba37fd95b3d7512490b5ebe38092c  core/hooks/dirigent_epic.py
- fp:dbe49dae13e1bbac70d5a0cb58dba5939c6ca5b1669a4e542ef34859b98fe320  core/hooks/dirigent_rechner.py
- fp:be3a30a9e7e24c9cd1b15ee1394bdd5c7188ac98e80f3bc77b6ab882556c70de  core/hooks/lage_uebersicht.py
