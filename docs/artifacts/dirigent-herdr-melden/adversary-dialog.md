# Adversary Dialog — dirigent-herdr-melden
Spec: docs/specs/fast/dirigent-herdr-melden.md
Datum: 2026-12-18

## Checkliste
- [x] **AC-1:** Given das Programm läuft und niemand braucht den PO / When eine Runde endet / Then meldet es `working`; die Meldung wird nur bei Änderung neu gesendet und `msg` ist Base64-kodiert.
- [x] **AC-2:** Given eine Sitzung zu einer Aufgabe des Epics (eigene oder fremd belegende) steht auf `blocked` oder `error` / When neu geplant wird / Then meldet das Programm `blocked` mit Aufgabennummer, Terminal und dem Text der Frage; ist sie beantwortet, meldet es wieder `working`.
- [x] **AC-3:** Given eine Aufgabe startet nach den erlaubten Versuchen nicht mehr / When das Programm das feststellt / Then meldet es `blocked`; tippt der PO eine Zeile in das Terminal des Programms, gelten die Versuche neu, die Aufgabe startet und der Status ist wieder `working`.
- [x] **AC-4:** Given eine eigene Sitzung ruht 15 Minuten lang bei offener Aufgabe / When neu geplant wird / Then meldet das Programm `blocked` mit Nummer und Terminal; arbeitet sie wieder oder tippt der PO eine Zeile, endet die Meldung (die Frist beginnt neu).
- [x] **AC-5:** Given eine Sitzung steht auf `working` (auch nur wegen eines Hintergrundbefehls) / When weniger als 3 Stunden seit dem letzten Statuswechsel vergangen sind / Then entsteht keine Meldung; ab 3 Stunden meldet das Programm sie als vermutlich hängend.
- [x] **AC-6:** Given es liegt keine Aufgabennummer vor (Epic ohne startbare Aufgabe seit 15 Minuten, `hc`/GitHub seit 15 Minuten unlesbar, Epic nicht führbar) / When das Programm läuft oder startet / Then meldet es `blocked` mit verständlichem Grund; bei Verweigerung am Start prüft es nach einer Eingabe erneut.
- [x] **AC-7:** Given alle Aufgaben sind erledigt / When das Programm endet / Then meldet es `done` und hält im Terminal offen, bis der PO eine Zeile tippt; ohne Terminal-Eingabe (Tests, Pipe) endet es sofort.
- [x] **AC-8:** Given echte Terminals der Herdr-App (Aufgabenliste und Aufgaben-Sitzung als Ersatz) / When das Programm eine Rückfrage braucht und der PO antwortet / Then steht es sichtbar unter „Needs you“ und danach wieder auf `working`; Beleg als Kommentar in #1151.

## Dialog

### Runde 1
**Adversary:**
Spec, Diff und beide Hook-Dateien gelesen. Gezielter Lauf 92 passed.

Code reference: core/hooks/dirigent_meldung.py:14 (AC-1: OSC 7501, Base64, nur bei Änderung)
Code reference: core/hooks/dirigent_meldung.py:110 (AC-2: Frage mit Nummer, Terminal, Text)
Code reference: core/hooks/dirigent_meldung.py:74 (AC-3: Eingabezeile setzt Startversuche zurück)
Code reference: core/hooks/dirigent_meldung.py:112 (AC-4: Ruhe-Frist nur eigener Sitzungen)
Code reference: core/hooks/dirigent_meldung.py:117 (AC-5: Hänger erst ab 3 Stunden)
Code reference: core/hooks/dirigent_herdr.py:338 (AC-7: done, Terminal offen nur mit TTY)

Befund F001 (HIGH, AC-6), core/hooks/dirigent_herdr.py:228: Eine liegengebliebene fremde Sitzung an einer erledigten Aufgabe unterdrückt die Meldung „keine Aufgabe startbar“ dauerhaft. F003 (MEDIUM): dasselbe bei ruhender fremder Sitzung an offener Aufgabe, Regel in der Spec offen. F004 (LOW): CHANGELOG und Version fehlen noch.
Verdict Runde 1: BROKEN.

**Implementierer:**
F001 behoben. F003 vom Tech Lead entschieden: „leer“ wird nur unterdrückt durch eine eigene Sitzung, eine Sitzung an offener Aufgabe mit Status ungleich idle/done, einen Start in der Runde oder „fertig“. Drei neue Tests (zwei vorher rot, siehe red-f001.txt).

### Runde 2
**Adversary:**
Basis f5feaff8 (4.68.1). Proben mit Ersatz-`hc`: erledigte Aufgabe mit fremder Sitzung und offene Aufgabe mit fremder done/idle-Sitzung melden `blocked`; fremde arbeitende Sitzung bleibt `working`; in keiner Probe wurde gestartet oder beendet. 95 gezielte Tests grün. Verträglich mit 4.68.1.

Code reference: core/hooks/dirigent_herdr.py:228 (AC-6: Fix)
Code reference: core/hooks/dirigent_meldung.py:123 (AC-6: Meldung nach 15 Minuten)

AC-8: Beleg durch den echten Lauf, Kommentar in #1151 (issuecomment-7824041896): „Needs you“, Antwort, wieder `working`, `done`.

Hinweis, nicht blockierend: Eine fremde Sitzung ohne Status hält die Meldung auf. Das entspricht der Entscheidung zu F003; der Wortlaut in docs/dirigent.md wurde angeglichen.

**Implementierer:**
Kein offener Befund.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:bd0c60f25f2d78820ec4c9a3faf791dea2e32e3c163f6802a64c26e18ec5d363  core/hooks/dirigent_herdr.py
- sha256:641e335e227f79d14089e8facae6721e386a3e74707a61039405550574445b2e  core/hooks/dirigent_meldung.py

## Prüfbasis

- base: f5feaff8bcfdeee2fae9a108b726363959e7cd86
- blob:9c47311e575ee7e178d89a2bd1e2f5da5e603470  core/hooks/dirigent_herdr.py
- blob:ff775a048fe37e15426b024b47a27c4997fbf60f  core/hooks/dirigent_meldung.py
- fp:9ff5ae1e66c82947192a80b16d44505ef3e30100ffdbe76157e5b21a2a8b38b7  core/hooks/dirigent_herdr.py
- fp:304758e9bcaa95d6cc57a4d8d2c7de235ec95670cf8c555b4e348a35874dbcaf  core/hooks/dirigent_meldung.py
