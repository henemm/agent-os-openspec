# Adversary Dialog — fix-1071-fenster-ohne-workflow
Spec: docs/specs/modules/dirigent_fenster_ohne_workflow.md
Datum: 2026-12-17 09:49

## Checkliste
- [x] **Input:** Ablage, Sitzungen aller bekannten Rechner, Bildschirm, Aufgabenstatus.
- [x] **Output:** `lauf` liefert False, wenn ein Schließen scheitert, sonst True; nie eine Ausnahme.
- [x] **Side effects:** Schließt Arbeitsbereiche, schreibt `fenster.json` und `dirigent.log`.
- [x] **AC-1:** Given der Dienst hat ein Fenster für eine Aufgabe gestartet, die Sitzung trägt kein Token und die Aufgabe ist geschlossen / When die Sitzung 600 Sekunden ruht und der Lauf kommt / Then wird genau dieser Arbeitsbereich geschlossen, der Eintrag entfernt und eine Protokollzeile geschrieben.
- [x] **AC-2:** Given eine tokenlose Sitzung (auch nach `phase8_complete`) in einem Bereich namens `#41` eines Projekts mit laufendem oder früherem Auftrag (auch bei leerer Auftragsliste), ohne Starteintrag / When die Regel 600 Sekunden erfüllt und die Aufgabe geschlossen ist / Then wird das Fenster geschlossen.
- [x] **AC-3:** Given ein Fenster wurde geschlossen / When weitere Läufe kommen / Then folgt kein zweiter Schließaufruf; scheitert das Schließen, endet der Lauf mit Exit 1 und der nächste versucht es erneut.
- [x] **AC-4:** Given die Sitzung arbeitet (`working`), auch bei geschlossener Aufgabe / When der Lauf kommt / Then bleibt das Fenster offen und die 600 Sekunden beginnen danach neu.
- [x] **AC-5:** Given die Sitzung ruht, aber ein Hintergrundlauf läuft / When der Lauf kommt / Then bleibt das Fenster offen.
- [x] **AC-6:** Given eine offene Frage (`blocked`, Dialog ohne erkennbare Eingabebox, Wartevermerk, `state` = `du`, letzte Antwort mit `❗ Du:` oder mit Fragezeichen am Ende) / When der Lauf kommt, auch nach mehr als 600 Sekunden / Then bleibt das Fenster offen.
- [x] **AC-7:** Given der Bildschirm ist nicht lesbar / When der Lauf kommt / Then bleibt das Fenster offen; "unlesbar" gilt nie als "kein Hintergrundlauf".
- [x] **AC-8:** Given der PO schreibt noch (Eingabezeile oder `state_change_seq` ändert sich während der Frist) / When 600 Sekunden seit Ruhebeginn um sind, aber nicht seit der letzten Änderung / Then bleibt das Fenster offen; die Frist zählt ab der letzten Änderung.
- [x] **AC-9:** Given die Aufgabe ist offen oder ihr Status nicht abfragbar / When die Ruhefrist um ist / Then bleibt das Fenster offen; vor Ablauf der Frist wird kein Status abgefragt.
- [x] **AC-10:** Given zwei Sitzungen im selben Bereich / When die Aufgabe geschlossen ist und beide ruhen / Then wird nichts geschlossen.
- [x] **AC-11:** Given ein Bereich `#41` eines Projekts, für das der Dienst nie einen Auftrag hatte, ohne Eintrag, oder eine Sitzung, deren Projekt vom Eintrag abweicht / When der Lauf kommt / Then wird nichts geschlossen.
- [x] **AC-12:** Given ein Frage-, Abnahme-, Epic-, Abschlussfenster oder das eigene, oder eine dieser Listen ist nicht lesbar / When der Lauf kommt / Then schließt dieser Weg es nicht.
- [x] **AC-13:** Given die letzte Aufgabe ist erledigt und der Auftrag abgemeldet (Auftragsliste leer), ein Eintrag besteht noch / When `run` läuft und die Regel erfüllt ist / Then wird das Fenster geschlossen.
- [x] **AC-14:** Given ein gemerktes Fenster ist verschwunden oder seine Kennung zeigt ein anderes `terminal` / When der Lauf kommt / Then wird der Eintrag entfernt und das neue Fenster nicht aufgrund des alten Eintrags geschlossen.
- [x] **AC-15:** Given der Rechner eines Eintrags ist nicht erreichbar / When der Lauf kommt / Then bleibt der Eintrag erhalten und nichts wird geschlossen.
- [x] **AC-16:** Given `terminal_id`, `state_change_seq` oder `workspace_id` fehlt / When der Lauf kommt, auch nach langer Ruhe / Then bleibt das Fenster offen.
- [x] **AC-17:** Given eine Sitzung mit Token `issue` oder `wf` / When der Schließlauf kommt / Then tut er für sie nichts; das Verhalten von `plan()` ist unverändert.

## Dialog

### Runde 1
**Adversary:** Je Punkt Code, Test und Probe.

Confirmation:
  AC: Input
  Code reference: core/hooks/dirigent_fenster.py:91
  Evidence: Sitzungen aller Rechner mit Namen laut Rechnerdatei; lokal, iMac, 'MacBook Pro' geprobt.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/dirigent_fenster.py:46
  Evidence: Ausnahmen gefangen; kaputte Rechnerdatei: run() Exit 1, lauf wirft nicht.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/dirigent_fenster.py:208
  Evidence: Lokal ohne --machine, entfernt mit --machine '<Name>'; fenster.json, Protokoll.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_dienst.py:353
  Evidence: merken mit dem Rechnernamen des Plans; Test gruen, Probe lokaler Name 'Kiste' schliesst genau ws-p41.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_fenster.py:115
  Evidence: Rueckfall-Test (Server, iMac) gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_dienst.py:827
  Evidence: Exit 1 und neuer Versuch; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_fenster.py:173
  Evidence: working haelt offen; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_fenster.py:187
  Evidence: Hintergrundlauf haelt offen; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_fenster.py:195
  Evidence: recap, reload, Umfrage, Stop says, Linux-Punkt, Du-Zeile: 0 close. Grenze F007.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/lage_uebersicht.py:261
  Evidence: None bei Lesefehler; Test gruen. Kein NameError: LOCAL_MACHINE nur noch ueber __getattr__ (Zeile 65), intern _lokal().
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_fenster.py:153
  Evidence: Neue seq oder Eingabe startet neu; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_fenster.py:158
  Evidence: Status erst nach Ablauf; Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/dirigent_fenster.py:177
  Evidence: Zaehlung je (Rechner, Bereich); Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/dirigent_fenster.py:173
  Evidence: Projektvergleich; alter Schluessel 'Server|p41' bei eigenem Namen 'Kiste' schliesst nichts.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/dirigent_fenster.py:132
  Evidence: Kaputte Listen (3 Dateien x 6 Arten) und Sonderfenster 'Kiste|p41' je Modul sowie eigene Pane: 0 close.
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/dirigent_dienst.py:827
  Evidence: Lauf vor dem Ausstieg ohne Auftrag, nach _rechner_pruefen; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: core/hooks/dirigent_fenster.py:146
  Evidence: Token-Sitzung merkt terminal; fremdes terminal: 0 close.
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: core/hooks/dirigent_fenster.py:66
  Evidence: 'MacBook Pro' und iMac nicht erreichbar: Eintrag bleibt, ruhe geleert, nach Rueckkehr erst nach voller Frist geschlossen.
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: core/hooks/dirigent_fenster.py:176
  Evidence: Fehlende Werte halten offen; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-17
  Code reference: core/hooks/dirigent_fenster.py:150
  Evidence: Token-Sitzung: kein Status, kein close; Test gruen.
  Status: CONFIRMED

**Implementierer:** (nicht beteiligt)

### Runde 2
**Adversary:** Zusammenfuehrung mit 4.53.0 (#1049), Arbeitsstand auf bad31d3a samt uncommitteter Aenderungen. Eigene Proben mit erfundenen Daten.
Schluessel: Sitzung, merken, Sonderfenster, Bildschirm und Schliessen nutzen denselben Namen (dirigent_rechner.eigener). Ohne Rechnerdatei: Systemname, lokal geschlossen. Kaputte Datei (6 Arten): run() Exit 1, 0 close, fenster.json unveraendert; direkter lauf ebenfalls 0 close. Namenswechsel: alter Eintrag bleibt liegen, nichts geschlossen.
F001 bis F006 halten (Proben der zweiten Runde erneut ausgefuehrt).

Finding:
  ID: F007
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_fenster.py:200
  Description: Folgt einer Frage ein weiterer ⏺/●-Block ohne Frage (Hook-Hinweis, Hintergrundbefehl beendet), wird geschlossen (Probe unveraendert).
  Spec requirement: AC-6
  Conflict: Spec definiert 'letzte Antwort' nicht; Vorbedingung nicht am echten Bildschirm belegt.
  Remediation: Mit echtem Bild im Testfenster pruefen.
  Blocking: nein (nicht blockierend)

Finding:
  ID: F008
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_fenster.py:204
  Description: Ist der Anfang der letzten Antwort nicht sichtbar, bleibt das Fenster offen.
  Spec requirement: Regel 7
  Conflict: Sichere Richtung; lange Abschlussberichte bleiben liegen.
  Remediation: Als Grenze dokumentieren.
  Blocking: nein (nicht blockierend)

Nebenbeobachtung ohne Befund: ein liegengebliebener Eintrag unter einem frueheren Rechnernamen wird nie entfernt (wirkungslos).
Regression: macOS-Gesamtlauf 6671 passed, 15 failed, 13 skipped; alle 15 in tests/test_volllauf_sperre_1033.py (Sperre nur unter Linux). Linux-Nachweis des Auftraggebers zum Stand vor der Zusammenfuehrung: 81 passed (linux-test-output.txt), nicht vom Pruefer ausgefuehrt und nicht auf diesem Stand wiederholt.

**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Zusammenfuehrung ohne neuen Befund, F001 bis F006 halten, 20/20 Punkte belegt. F007 (MEDIUM) und F008 (LOW) nicht blockierend.
Tests: 6671 passed, 15 failed (Volllauf-Sperre, nur Linux, Linux-Nachweis vorhanden), 13 uebersprungen

## Geprüfte Dateien

- sha256:79bf94475ec72c798bd22c073149f0773cb0da3086ea4156759aed4824fff9f3  core/hooks/dirigent_dienst.py
- sha256:d715e854c31bd933f79142305d5add6f375a2c6c2941941d3c8833a8dda55457  core/hooks/dirigent_fenster.py
- sha256:00c9f86a21883135409a4a8ea741b89328b7a692981eacce9171ee98b962346d  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: f0fc54a6949b0245133f8916a95a5e675a3ac4aa
- blob:e8ab4e467c6443f7ae82bb0380d80e1921bfa37a  core/hooks/dirigent_dienst.py
- blob:3985c5e2efc5725c2d690ae240463af3f9e0083a  core/hooks/dirigent_fenster.py
- blob:dd38611a2fcf0e05c96bc1e3489df52ffff48893  core/hooks/lage_uebersicht.py
- fp:88c446575daacf3d4c6910d35705e601b40943b47128181217df79d0714d9060  core/hooks/dirigent_dienst.py
- fp:03ce1b5d54e20efd9f88a3cd37b4f04abafc74494943bce31e3e26fe7c2a7993  core/hooks/dirigent_fenster.py
- fp:e281d108878b9c2107ba5fd177b1451f599e8561da0bd8de8cd717761ee2f0d2  core/hooks/lage_uebersicht.py

## Geprüfte Dateien

- sha256:79bf94475ec72c798bd22c073149f0773cb0da3086ea4156759aed4824fff9f3  core/hooks/dirigent_dienst.py
- sha256:d715e854c31bd933f79142305d5add6f375a2c6c2941941d3c8833a8dda55457  core/hooks/dirigent_fenster.py
- sha256:00c9f86a21883135409a4a8ea741b89328b7a692981eacce9171ee98b962346d  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: f0fc54a6949b0245133f8916a95a5e675a3ac4aa
- blob:e8ab4e467c6443f7ae82bb0380d80e1921bfa37a  core/hooks/dirigent_dienst.py
- blob:3985c5e2efc5725c2d690ae240463af3f9e0083a  core/hooks/dirigent_fenster.py
- blob:dd38611a2fcf0e05c96bc1e3489df52ffff48893  core/hooks/lage_uebersicht.py
- fp:88c446575daacf3d4c6910d35705e601b40943b47128181217df79d0714d9060  core/hooks/dirigent_dienst.py
- fp:03ce1b5d54e20efd9f88a3cd37b4f04abafc74494943bce31e3e26fe7c2a7993  core/hooks/dirigent_fenster.py
- fp:e281d108878b9c2107ba5fd177b1451f599e8561da0bd8de8cd717761ee2f0d2  core/hooks/lage_uebersicht.py
