# Adversary Dialog — dirigent-fragesitzung-schliessen-917
Spec: docs/specs/fast/dirigent-fragesitzung-schliessen-917.md
Datum: 2026-12-15 08:03

## Checkliste
- [x] **AC-1:** Given eine Fragesitzung steht idle seit ≥ 30 min und die Stoerung besteht weiter / When `aufraeumen` laeuft / Then wird vor dem Schliessen ein Issue-Kommentar mit den letzten Ausgabezeilen gesendet und der Arbeitsbereich der Pane geschlossen.
- [x] **AC-2:** Given die Fragesitzung ist idle seit < 30 min / When `aufraeumen` laeuft / Then wird sie nicht geschlossen und `idle_seit` bleibt erhalten.
- [x] **AC-3:** Given die Sitzung arbeitet oder wartet auf den PO (`working`/`blocked`) / When `aufraeumen` laeuft / Then wird sie nie geschlossen und `idle_seit` wird geloescht.
- [x] **AC-4:** Given die Stoerung kommt im Lauf nicht mehr vor / When `aufraeumen` laeuft / Then wird die Fragesitzung geschlossen (Grund „Stoerung behoben"), auch bei weniger als 30 min idle, sofern sie idle/done ist; arbeitet sie noch, wartet der Dienst bis sie idle ist.
- [x] **AC-5:** Given der Issue-Kommentar scheitert / When `aufraeumen` laeuft / Then wird trotzdem geschlossen, der Grund steht im Protokoll.
- [x] **AC-6:** Given `pane_lesen` meldet `weg` / When `aufraeumen` laeuft / Then wird nichts geschlossen und der Eintrag bereinigt; bei `None` (Fehler) bleibt alles unveraendert bis zum naechsten Lauf.
- [x] **AC-7:** Given eine offene Fragesitzung steht in Ist-Sitzungen / When `plan` bzw. `ist_sammeln` laeuft / Then zaehlt sie nicht als belegter Platz und erzeugt keine Aktion.
- [x] **AC-8:** Given eine Stoerung besteht weiter und ihre Fragesitzung wurde geschlossen / When der naechste Lauf kommt / Then startet keine neue Fragesitzung (genau eine je Stoerung).
- [x] **AC-9:** Given ein Schliessen scheitert / When der Lauf endet / Then Exit 1, Protokollzeile mit Grund, naechster Lauf versucht es erneut.

## Dialog

### Runde 1
**Adversary:** Suite `pytest -n 4 tests/test_dirigent*.py` mit Attrappe-`gh` im PATH: 112 passed, 6 skipped (Takt-Skript henemm-infra fehlt, vorbestehend, nicht #917). Eigenes Skript mit Attrappen (Ablage im Temp-Ordner) pro AC:
- AC-1: idle_seit=0, jetzt=1800 -> Kommentar (Wortlaut "Fragesitzung vom Dirigenten geschlossen (Grund: 30 min idle). Letzte Ausgabe:" + Codeblock) VOR close, dann close(p1, iMac). Grenze 1799 -> nichts, idle_seit bleibt (AC-2).
- AC-3: working/blocked -> kein close, idle_seit geloescht (Tests + Code `_pruefen`); unbekannter Status -> nichts.
- AC-4: Stoerung weg + done -> sofort "Stoerung behoben", Eintrag geloescht; working -> wartet.
- AC-5: Kommentar scheitert -> close trotzdem, Protokoll `kommentar: fehler: boom`.
- AC-6: weg -> kein close, Eintrag bleibt ohne pane mit `geschlossen` (Bereinigung); None -> Ablage unveraendert.
- AC-8: Eintrag mit `geschlossen` und bestehender Stoerung -> `_fragen` nicht aufgerufen; Stoerung weg -> Eintrag entfernt (Lebenszyklus ok).
- AC-9: close scheitert -> aufraeumen False (Exit 1 ueber alles_ok), Eintrag mit pane bleibt, naechster Lauf schliesst; Kommentar nur einmal (`kommentiert`).
- Schutz anderer Panes: Eintrag eines fremden Auftrags (`B|x`) unberuehrt; geschlossen wird nur `eintrag["pane"]`; Kommentar nur an `repo#n` aus dem Eintrag (Regex-validiert), leeres Issue -> "kein Issue".
- Exceptions: ganzer Koerper in try, gibt True zurueck und protokolliert; `_kommentar`/`_schliessen` fangen eigene Fehler.
- Filter `_ohne_fragesitzungen` laeuft vor `_anstoss_verfall`, `_vorbereiten`, `gesehen`, `plan` (dienst:411); Schluessel `rechner|pane`, Rechner pro Rechner getrennt; Fehler -> ungefilterte Liste.
**Implementierer:** (nicht anwesend, Prueffassung aus Spec und Code)

### Runde 2
**Adversary:** Gezielt Schwaechen gesucht:
- F001 (LOW): `pane_lesen` liefert `weg` bei jedem `pane get` Exit != 0 (herdr_bridge.py:1146). Bei unerreichbarem Remote-Rechner koennte Exit != 0 statt Zeitlimit kommen; dann wird die Pane aus der Ablage geloest (offene_panes), die noch lebende Sitzung wuerde wieder als Umsetzungssitzung "Frage #N" gelten. Gleiche Konvention wie `close_pane_workspace` (#895), daher kein Spec-Bruch.
- F002 (LOW): Kein Agent in `agent list` -> Status `done` (herdr_bridge.py:1155). Eine noch startende oder kurz nicht gelistete Sitzung gilt als erledigt; bei weggefallener Stoerung wuerde sofort geschlossen. Spec nennt Status aus `agent list`, Verhalten bei fehlendem Agent ist nicht vorgegeben.
- F003 (LOW): Fehlt die Stoerung in einem Lauf nur voruebergehend (z. B. Ausfall von `issue_status`), schliesst der Dienst als "Stoerung behoben"; spec-konform (a).
- Grenzen: Zeit `>=` 1800 s korrekt, `idle_seit` aus `jetzt` (injiziert, keine Uhr), fehlendes `idle_seit` wird gesetzt, falscher Status loescht es.
Keine spec-verletzende Abweichung gefunden.
**Implementierer:** (nicht anwesend)


## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:1146
  Description: pane get Exit!=0 gilt als weg (LOW, edge_case)
  Spec requirement: AC-6 — weg/None unterscheiden
  Conflict: Randfall, kein Bruch der Spec
  Remediation: optional stderr pruefen bzw. fehlenden Agent nur nach Wartezeit als done werten

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:1155
  Description: fehlender Agent gilt als done (LOW, edge_case)
  Spec requirement: AC-6 — weg/None unterscheiden
  Conflict: Randfall, kein Bruch der Spec
  Remediation: optional stderr pruefen bzw. fehlenden Agent nur nach Wartezeit als done werten

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_stoerung.py:239
  Evidence: aufraeumen/_pruefen/_schliessen: Kommentar vor close_pane_workspace, 30-min-Grenze; Test tests/test_dirigent_fragesitzung_917.py und Probe-Skript gruen
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_stoerung.py:212
  Evidence: _pruefen: unter 30 min kein Schliessen, idle_seit bleibt; Test tests/test_dirigent_fragesitzung_917.py und Probe-Skript gruen
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_stoerung.py:212
  Evidence: working/blocked -> idle_seit.pop, kein Schliessen; Test tests/test_dirigent_fragesitzung_917.py und Probe-Skript gruen
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_stoerung.py:212
  Evidence: besteht=False -> Grund Stoerung behoben nur bei idle/done; Test tests/test_dirigent_fragesitzung_917.py und Probe-Skript gruen
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_stoerung.py:178
  Evidence: _kommentar faengt Fehler, _schliessen schliesst trotzdem und protokolliert; Test tests/test_dirigent_fragesitzung_917.py und Probe-Skript gruen
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/herdr_bridge.py:1131
  Evidence: pane_lesen weg/None; _pruefen behandelt beide wie spezifiziert; Test tests/test_dirigent_fragesitzung_917.py und Probe-Skript gruen
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_dienst.py:384
  Evidence: _ohne_fragesitzungen vor plan und gesehen (Zeile 411); Test tests/test_dirigent_fragesitzung_917.py und Probe-Skript gruen
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_dienst.py:426
  Evidence: Eintrag mit geschlossen bleibt bei bestehender Stoerung; behandeln fragt nicht neu; Test tests/test_dirigent_fragesitzung_917.py und Probe-Skript gruen
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_dienst.py:426
  Evidence: aufraeumen False -> alles_ok False -> Exit 1; Eintrag mit pane bleibt fuer Retry; Test tests/test_dirigent_fragesitzung_917.py und Probe-Skript gruen
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_dienst.py:142
  Evidence: issue_kommentar nur ueber gh issue comment im Repo der Stoerung (Datei-Abdeckung)
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 112 passed, 0 failed, 6 übersprungen (vorbestehend, Takt-Skript fehlt)
Checklist: 9/9 points proven; Findings F001, F002 nur LOW.

## Geprüfte Dateien

- sha256:0efc012731da6b394c555f0d9e460a701544bed5dccb2b1783c760bbecf9669c  core/hooks/dirigent_dienst.py
- sha256:a6fd4302a4a16c9041a51faba3c7b7d58dc5f8e04efd74da09ca55b3fc69595b  core/hooks/dirigent_stoerung.py
- sha256:4bdbf9fb21039bc06822718d7b79bb9d4d54c8f4f8750fe9c25f6804e6b1dd31  core/hooks/herdr_bridge.py

## Prüfbasis

- base: b0c534750d6b4d7f5945003898b1b38165350240
- blob:f176f5ffa0e6042447713b2b19c7ba6b8aa47afa  core/hooks/dirigent_dienst.py
- blob:b8f6c63c2bdbd2eb1f837c4d48130420912d1827  core/hooks/dirigent_stoerung.py
- blob:32f0e93dc446743738137175c7a1d1f3a18574be  core/hooks/herdr_bridge.py
- fp:284a2c814e5944fcb35c87fe31c9229c9bdf0d7000a0305a47b50208126bcfc1  core/hooks/dirigent_dienst.py
- fp:db1110d2f4d6e6715dd5fb49adccae5ccc66da95f62887eb4fb4dca75f4ae785  core/hooks/dirigent_stoerung.py
- fp:967697dac833d26b2cb56fcc4907c550aa19559fa5dc47a16f24c170c31ee87e  core/hooks/herdr_bridge.py
