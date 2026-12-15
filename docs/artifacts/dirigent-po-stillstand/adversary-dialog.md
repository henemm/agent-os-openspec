# Adversary Dialog — dirigent-po-stillstand
Spec: docs/specs/fast/dirigent-po-stillstand-943.md
Datum: 2026-12-15 19:37

## Checkliste
- [x] **AC-1:** Given ein PO-Fall steht in der Wartendenliste / When der Dienst läuft / Then startet er genau eine Claude-Sitzung (Sonnet) mit Issue, Befund und dem Auftrag, dem PO den Fall in Alltagssprache mit Empfehlung per AskUserQuestion vorzulegen und technische Ursachen selbst zu klären; im nächsten Lauf startet er keine zweite, solange der Fall besteht.
- [x] **AC-2:** Given der PO-Fall ist erledigt (Status nicht mehr `po`) / When der Dienst läuft / Then wird der Eintrag ausgetragen, die Sitzung nach Rückkehr in den Ruhezustand geschlossen, und tritt der Fall erneut auf, startet wieder eine Sitzung.
- [x] **AC-3:** Given ein Auftrag hat Stillstand und die Bedingung besteht seit 15 Minuten ununterbrochen / When der Dienst läuft / Then startet er genau eine Klärungssitzung (Störung `stillstand`); davor nicht, und jede arbeitende, wartende oder startende Sitzung setzt die 15 Minuten zurück.
- [x] **AC-4:** Given die Klärungssitzung läuft und der Stillstand besteht fort / When der Dienst läuft / Then startet er keine weitere; Ende des Stillstands trägt die Störung aus.
- [x] **AC-5:** Given eine vom Dienst geöffnete Pane hat keinen Claude-Agenten mehr / When der Dienst es in einem Lauf feststellt / Then schließt er den Bereich im nächsten Takt (so verlangt es das Ticket) und protokolliert Pane, Rechner und Grund; ist der Agent im nächsten Takt wieder da (frischer Start), bleibt der Bereich offen.
- [x] **AC-6:** Given Start, Lesen oder Schließen scheitert / When der Dienst läuft / Then steht der Grund im Protokoll, der Lauf endet mit Exit 1, der nächste Lauf versucht es erneut, und `starten`/`schliessen` der Aufträge bleiben unberührt.
- [x] **AC-7:** Given der Plan enthält nur klare Arten ohne PO-Fall und ohne Stillstand / When der Dienst läuft / Then startet und schließt dieses Modul nichts (kein Verhalten ändert sich).

## Dialog

### Runde 1
**Adversary:** Suite gelaufen: tests/test_dirigent_*.py 211 passed, 6 skipped (Skips in fremden Altdateien; test_dirigent_po_943.py 14 passed, 0 skipped). Sondiert: Zeit-Rücksetzen, verwaiste Panes, None-Lesefehler, Modulfehler, AC-7.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_po.py:112
  Evidence: po_lauf macht aus abnahme_po/epic_po je Repo Pseudo-Auftrag po:<repo>; ds.behandeln startet je Schluessel genau eine Sitzung (Ablage-Eintrag verhindert zweite), Text mit Befund und ENTSCHEIDUNG (AskUserQuestion) in core/hooks/dirigent_stoerung.py:39. Test test_ac1_ac2.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_stoerung.py:39
  Evidence: po_lauf ruft aufraeumen/behandeln mit bereinigen=not ausfall; erledigter Fall faellt aus unklar, Eintrag ausgetragen, Pane nach idle geschlossen; Wiederkehr = neuer Schluessel-Start. Nach Ausfall wird nichts ausgetragen (core/hooks/dirigent_po.py:118).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_po.py:35
  Evidence: _steht ist False bei aktionen starten/anstossen/melden_wartet, gestartet, arbeitender Sitzung; Uhr wird dann per pop zurueckgesetzt; Stoerung erst bei jetzt-uhr >= 900 s (Z. 66). Tests ac3_*. Zeit rueckwaerts: negative Differenz < 900, kein Fehlalarm.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_dienst.py:559
  Evidence: still wird an aktionen angehaengt und durch aufraeumen/behandeln geleitet; Fortbestand startet nichts neu (Ablage), Ende traegt aus. still_ok faerbt Exit nur bei Modulfehler.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_po.py:136
  Evidence: erster Befund -> neu[key]=jetzt; zweiter in Folge -> close_pane_workspace und Protokoll mit Pane, Rechner, Grund; Agent zurueck (befund False) -> Marke faellt weg, bleibt offen. Verwaiste Pane aus Ablage ohne Pane (weg) -> False, keine Marke.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/herdr_bridge.py:1169
  Evidence: kein_agent liefert None bei Fehler/Zeitlimit/Unlesbarem; _pruefen schliesst bei None nie, protokolliert Lesen-Fehler, gibt False (Exit 1); Schliessfehler behaelt alte Marke (Retry). Alle oeffentlichen Funktionen im try/except; Auftrags-starten/schliessen laufen vor dem Modul (dirigent_dienst.py:556-559) unberuehrt.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_dienst.py:617
  Evidence: Ohne Fall/Stillstand/verwaiste Pane: leere Aktionen, nichts gestartet oder geschlossen; Test ac7. Einzige Aenderung: Ablagedatei po.json kann geschrieben werden (stillstand-Uhr), kein Start/Schliessen.
  Status: CONFIRMED

**Implementierer:**

### Runde 2
**Adversary:** Zweite Runde, Randfaelle.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_po.py:69
  Description: Stillstand-Uhr eines Auftrags wird nur bei dessen eigenem Lauf geloescht; verschwindet der Auftrag aus der Konfiguration oder der Lauf bricht vorher ab (Ausfall), bleibt der alte Zeitstempel, und ein spaeterer Stillstand loest sofort aus. Ebenso ist ein kaputter Zeitwert (float() wirft) dauerhaft Exit 1.
  Spec requirement: AC-3 — ununterbrochen 15 Minuten
  Conflict: Luecken im Beobachten zaehlen als ununterbrochen.
  Remediation: Uhr mit letztem Sehen versehen und bei Luecke > 2 Takten verwerfen; kaputten Wert ersetzen.

Bewertung der Abweichung: Soll-Eintrag mit Abnahme laeuft zaehlt als Aktivitaet (core/hooks/dirigent_po.py:38). Vertretbar: die Abnahme hat eigenen Idle-Verfall (IDLE_S 30 min in dirigent_abnahme.py, danach status po), also kein dauerhaftes Verdecken; verhindert Fehlalarm. Kein Befund.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_po.py:140
  Description: Wird eine Stoerungs-Sitzung als verwaist geschlossen, bleibt der Stoerung-Fall bestehen; aufraeumen sieht Pane weg, traegt aus, naechster Lauf startet neu (bewusst, aber potentiell Schleife bei dauerhaft agentloser Pane).
  Spec requirement: AC-5
  Conflict: Keine Verletzung, nur Beobachtung.
  Remediation: keine noetig.
**Implementierer:**

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 211 passed, 0 failed, 6 uebersprungen (Dirigent-Tests); Findings F001/F002 LOW, nicht blockierend.

## Geprüfte Dateien

- sha256:3ec6a591cb908725b6fd4b22fdd5e70c7f2bfdff8947976ff380b55d84f6f3d1  core/hooks/dirigent_dienst.py
- sha256:0969420bbb25da7cf57fe02a8487c3027e67144149698b2bbdab6bd2441a9187  core/hooks/dirigent_po.py
- sha256:cf43f00d909eab4bccdc4fda9fbdf736e0e9fa41800bacc67a3de128d52c3101  core/hooks/dirigent_stoerung.py
- sha256:05569eb9ed59ee78be3df0937359c869da7967e8d00b8466fede4cd194587271  core/hooks/herdr_bridge.py

## Prüfbasis

- base: 95dbff0fb9389bac9865abff0fc1e35cc6e3157e
- blob:276a9aed22b781a870cb160d9413ad7ddd17af16  core/hooks/dirigent_dienst.py
- blob:0f554f7c56494913c23e5519c0f5de61aef47f04  core/hooks/dirigent_po.py
- blob:ec5661335ec0a471930125d2df06023a7bde955b  core/hooks/dirigent_stoerung.py
- blob:634ead1838ede0d80c5bcbef5e8a9b0a43c884d0  core/hooks/herdr_bridge.py
- fp:d08b7cbb4f3e4ffa19622a0c4cbda8ac01b7a1318772310a7c48f953d71da280  core/hooks/dirigent_dienst.py
- fp:3e8179ef3c9675299be607521f0d1f3ef5a5d5bb9fe8728f5b17cc5978678787  core/hooks/dirigent_po.py
- fp:328c939ea91f4da4fbfc4bab4b37b7653f2820e5c12fb2e88724358d8816eb76  core/hooks/dirigent_stoerung.py
- fp:e72167fff9d3c0183c285b8b322ed93434125ae2af25f7be3d5b2fd2246650e1  core/hooks/herdr_bridge.py

## Geprüfte Dateien

- sha256:3ec6a591cb908725b6fd4b22fdd5e70c7f2bfdff8947976ff380b55d84f6f3d1  core/hooks/dirigent_dienst.py
- sha256:0969420bbb25da7cf57fe02a8487c3027e67144149698b2bbdab6bd2441a9187  core/hooks/dirigent_po.py
- sha256:cf43f00d909eab4bccdc4fda9fbdf736e0e9fa41800bacc67a3de128d52c3101  core/hooks/dirigent_stoerung.py
- sha256:05569eb9ed59ee78be3df0937359c869da7967e8d00b8466fede4cd194587271  core/hooks/herdr_bridge.py

## Prüfbasis

- base: 95dbff0fb9389bac9865abff0fc1e35cc6e3157e
- blob:276a9aed22b781a870cb160d9413ad7ddd17af16  core/hooks/dirigent_dienst.py
- blob:0f554f7c56494913c23e5519c0f5de61aef47f04  core/hooks/dirigent_po.py
- blob:ec5661335ec0a471930125d2df06023a7bde955b  core/hooks/dirigent_stoerung.py
- blob:634ead1838ede0d80c5bcbef5e8a9b0a43c884d0  core/hooks/herdr_bridge.py
- fp:d08b7cbb4f3e4ffa19622a0c4cbda8ac01b7a1318772310a7c48f953d71da280  core/hooks/dirigent_dienst.py
- fp:3e8179ef3c9675299be607521f0d1f3ef5a5d5bb9fe8728f5b17cc5978678787  core/hooks/dirigent_po.py
- fp:328c939ea91f4da4fbfc4bab4b37b7653f2820e5c12fb2e88724358d8816eb76  core/hooks/dirigent_stoerung.py
- fp:e72167fff9d3c0183c285b8b322ed93434125ae2af25f7be3d5b2fd2246650e1  core/hooks/herdr_bridge.py
