# Adversary Dialog — feat-1012-dirigent-nutzungslimit
Spec: docs/specs/fast/dirigent-nutzungslimit-1012.md
Datum: 2026-12-16 15:30

## Checkliste
- [x] **AC-1:** Given die Bildschirmausgabe mit `You've hit your 5-hour limit · resets 3:40pm (Europe/Berlin)` um 15:00 Uhr Berliner Zeit / When der Dienst sie auswertet / Then gilt die Sitzung als pausiert bis 15:40 Uhr Berliner Zeit, auch wenn der Dienst in UTC läuft.
- [x] **AC-2:** Given `weekly limit · resets Dec 4 at 1am (Europe/Berlin)` am 2. Dezember / When der Dienst sie auswertet / Then ist die Rücksetzzeit der 4. Dezember, 1 Uhr Berliner Zeit.
- [x] **AC-3:** Given ein Zitat der Meldung im Fließtext, eine Meldung mit späterer Antwort oder Eingabe darunter, eine unlesbare Zeit oder eine 5-Stunden-Meldung, deren Zeit über 5 Stunden voraus läge / When der Dienst sie auswertet / Then gilt die Sitzung nicht als pausiert.
- [x] **AC-4:** Given eine pausierte Sitzung, auch mit `state=du` oder abgelaufener Wartefrist / When `plan` vor der Rücksetzzeit läuft / Then liefert er für sie nur `melden_pausiert` mit `bis`, und es entsteht keine Störung, auch kein Stillstand.
- [x] **AC-5:** Given der iMac ist gesperrt und Aufgaben sind bereit / When der Dienst läuft / Then startet dort nichts und keine andere Sitzung dort wird angestoßen oder geweckt, während ein freier anderer Rechner wie bisher startet und anstößt.
- [x] **AC-6:** Given eine Störung entsteht, während der iMac gesperrt ist / When der Dienst läuft / Then startet die Fragesitzung auf dem Rechner des Dienstes; sind beide gesperrt, startet keine, und der Lauf bleibt erfolgreich ohne verbrauchten Anlauf.
- [x] **AC-7:** Given eine pausierte Sitzung eines Auftrags-Repos und die Rücksetzzeit ist 60 Sekunden vorbei / When der Dienst mehrmals läuft / Then bekommt sie genau einmal den Fortsetzen-Satz, protokolliert mit Rechner und Pane, und 5 Minuten lang keinen weiteren Anstoß.
- [x] **AC-8:** Given eine pausierte Sitzung ohne Bezug zu einem Auftrag / When die Rücksetzzeit vorbei ist / Then sendet der Dienst ihr nichts, hat den Rechner bis dahin aber trotzdem gesperrt.
- [x] **AC-9:** Given 5 Minuten nach dem Fortsetzen steht eine neue Limit-Meldung mit neuer Zeit auf dem Bildschirm / When der Dienst läuft / Then pausiert die Sitzung erneut; steht nur die alte Meldung da, gilt wieder das bisherige Verhalten.
- [x] **AC-10:** Given eine pausierte Sitzung arbeitet vor der Rücksetzzeit mindestens 60 Sekunden ohne Limit-Meldung weiter / When der Dienst läuft / Then endet die Sperre des Rechners und seine übrigen pausierten Sitzungen werden fortgesetzt.
- [x] **AC-11:** Given drei pausierte Sitzungen auf einem Rechner über mehrere Läufe / When der Dienst läuft / Then stehen in `limit.json` genau ein Eintrag mit Rechner und Uhrzeit und im Protokoll genau eine Zeile zum Beginn der Sperre; nach dem Ende ist `limit.json` leer.
- [x] **AC-12:** Given eine Frage-, Abnahme-, Epic- oder Abschluss-Sitzung steht über 30 Minuten am Limit / When der Dienst läuft / Then wird sie weder geschlossen noch als ergebnislos gemeldet, sondern nach der Rücksetzzeit fortgesetzt.
- [x] **AC-13:** (hier nur das Format von limit.json geprüft; die Anzeige liegt in henemm-infra und ist NICHT geprüft) Given `limit.json` mit einem Eintrag für den iMac bis 15:40 Uhr / When die „Lage“ sich aktualisiert / Then zeigt sie genau eine Zeile mit Grund, Rechner und 15:40; bei leerer oder fehlender Datei zeigt sie keine Zeile und keinen Fehler.

## Dialog

### Runde 1
**Adversary:** BROKEN, 12 Befunde: F001-F003 CRITICAL (Platzhaltertext verhindert Erkennen; Fragesitzung auf gesperrtem Rechner; alte 5-h-Meldung sperrt erneut), F004-F006 HIGH (pane_lesen ohne limit_alt; Doppel-Schliessen durch Vorab-Stand; Abschluss-Start trotz Sperre), F007-F010 MEDIUM, F011-F012 LOW.
**Implementierer:** Fix-Runde für F001-F011; F012 bewusst offen.

### Runde 2
**Adversary:** Proben erneut und gegen die neuen Stellen (nur Attrappen). Gesamtlauf 6238 passed, 0 failed, 13 übersprungen; tests/test_dirigent*.py 608 passed, 6 skipped.

Nachprüfung der Befunde aus der ersten Runde:
- F001 behoben (Platzhaltertext erkannt). F002 behoben (Frage weicht aus). F003 behoben für beobachtete Meldungen (Rest F013).
- F004 behoben (nach Ablauf idle). F005 behoben (ein Schliessen, rc 0; Vorab liest nur noch zur Erkennung). F006 behoben (kein Start, Probe _starten).
- F007 behoben (fort vor dem Senden gesichert). F008 behoben (limit.json ohne Auftraege geleert). F009 behoben (frisch gelesen).
- F010 behoben (● hebt auf). F011 behoben (Sperre bleibt nach Lesefehler). F012 offen als F017.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_limit.py:49
  Evidence: Eingabefeld zwischen den letzten zwei Trennlinien zählt nicht; Probe: Platzhalter, 'continue', '/usage-credits' im Feld -> erkannt bis 15:40. Tests in UTC/LA grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_limit.py:43
  Evidence: Datierte weekly-Zeit -> 4.12. 01:00 Berlin (Tests grün).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_limit.py:49
  Evidence: Zitat, spätere Antwort (⏺ und ●), spätere Eingabe, unlesbare Zeit, >5 h voraus -> keine Pause (Tests und Probe). Randfall siehe F013.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:273
  Evidence: Nur melden_pausiert mit bis, keine Störung (4 Varianten grün).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_dienst.py:716
  Evidence: Sperre steht vor dem ersten Auftrag; Probe mit ECHTEM ist_sammeln (nur collect_sessions gefälscht): zwei Aufträge, Start nur auf freiem Rechner.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_stoerung.py:230
  Evidence: behandeln liest die Sperre selbst; Probe: Abnahme ohne Ergebnis bei gesperrtem iMac -> ('Frage #77', None). Test beide gesperrt grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_po.py:52
  Evidence: melden_pausiert gilt nicht als Stillstand; po_lauf läuft über behandeln mit Sperre von der Platte.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_limit.py:260
  Evidence: Genau ein Satz; limit.json-Schreibfehler -> 1x; zustand.json-Schreibfehler -> 0x und rc 1, später 1x; arbeitende Sitzung -> 0x.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_limit.py:314
  Evidence: Fremde Sitzung sperrt, bekommt nichts (Test grün).
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_limit.py:212
  Evidence: Alte 5-h-Meldung bleibt in limit_alt, über 44 h nur eine limit_beginn-Zeile; neue Meldung pausiert erneut.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/dirigent_limit.py:308
  Evidence: 60-s-Takt: Sperre endet bei der zweiten Beobachtung (bei 59,5 s erst bei der dritten); Lesefehler hebt nicht auf.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/dirigent_limit.py:314
  Evidence: Ein Eintrag, eine Beginn-Zeile, danach [] (Test grün); ohne Aufträge ebenfalls geleert.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/herdr_bridge.py:1183
  Evidence: Frage-Sitzung bleibt während Pause und Ruhe offen, wird einmal fortgesetzt; danach pane_lesen 'idle' und normales Schließen (Probe weekly, session, 5-hour).
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/dirigent_limit.py:314
  Evidence: NUR FORMAT: [{'rechner','bis' ISO mit Zone}] bzw. []. Anzeige in henemm-infra, hier nicht geprüft.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_abschluss.py:185
  Evidence: Kein Abschluss-Start, wenn der Rechner des Dienstes gesperrt ist (Verhalten 4; Probe: 0 Starts).
  Status: CONFIRMED

Restbefunde (alle LOW):

Finding:
  ID: F013
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_limit.py:224
  Description: Eine Meldung, die beim ersten Sehen schon abgelaufen ist (5 h voraus überschritten), wird nicht in limit_alt vermerkt. Probe: erstes Sehen 1 h nach Reset -> keine Sperre, 19 h später bei unverändertem Bildschirm Sperre bis 17.12. 15:40. Entsprechend weekly/session ohne Datum: sofort bis zum nächsten Tag.
  Spec requirement: AC-3, AC-9
  Conflict: Nur wenn der Dienst die Meldung während ihrer Laufzeit nie sah (Dienst aus, Rechner nicht erreichbar) und die Pane unberührt bleibt.
  Remediation: Bei neuem Eintrag mit bis None und vorhandener Zeile alt[key]=zeile setzen (5-hour).

Finding:
  ID: F014
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_limit.py:246
  Description: Status 'blocked' oder 'unknown' zählt wie 'arbeitet ohne Meldung'; nach zwei Beobachtungen endet die Sperre, der Eintrag entfällt ohne Fortsetzen.
  Spec requirement: AC-10 / Verhalten 8
  Conflict: Blockiert ist kein Weiterarbeiten; in echtem Betrieb am Limit selten.
  Remediation: Nur 'working' als Freisignal werten.

Finding:
  ID: F015
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_limit.py:164
  Description: kandidaten() enthält die 'arbeitend'-Liste nicht: fremde Sitzung ohne Issue, die weiterarbeitet, hebt die Sperre erst auf, wenn sie wieder ruht oder die Zeit abläuft (Probe).
  Spec requirement: AC-10
  Conflict: Sperre hält länger als nötig (sicherer Ausgang).
  Remediation: 'arbeitend' für bereits pausierte Schlüssel mit prüfen.

Finding:
  ID: F016
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_limit.py:49
  Description: Liegt unter dem Eingabefeld eine dritte Trennlinie (Menü/Panel), zählt Platzhaltertext wieder als Eingabe (nur künstlich belegt).
  Spec requirement: Verhalten 1
  Conflict: Keine Pause in diesem Darstellungsfall.
  Remediation: Eingabefeld als Block '──, ❯…, ──' suchen.

Finding:
  ID: F017
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_limit.py:43
  Description: Hart umbrochene Meldung wird nicht erkannt; bewusst offen, weil recent-unwrapped Terminalumbrüche entfaltet (nicht an echter Pane geprüft).
  Spec requirement: Verhalten 1
  Conflict: Theoretisch in sehr schmalen Panes.
  Remediation: -

**Implementierer:** nicht befragt.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
AC-1 bis AC-12 belegt; AC-13 nur das Format (Anzeige in henemm-infra offen). Restbefunde F013-F017 sind Randfälle (LOW).
Tests: 6238 passed, 0 failed, 13 übersprungen

## Geprüfte Dateien

- sha256:69a3dc00949788ea80082eff202a624fd6064e8a96b38e75515af536486b098e  core/hooks/dirigent.py
- sha256:4f1738c77bfd34db1cdfdf9b0b7c3865c8354774b5bc10a503299677034f33c5  core/hooks/dirigent_abschluss.py
- sha256:70ac5fed485546da65f68243a807447d541022c2bbbf51c9893ac753b7b1eafe  core/hooks/dirigent_dienst.py
- sha256:c57dc1f5acb6b806952e20afd7273664bffa0dfa8405071dc639ccc343924be0  core/hooks/dirigent_limit.py
- sha256:a1423207e74fc8ed175ef9b9b0b926c569cffd916d8b6aa510c1c1faf16761b7  core/hooks/dirigent_po.py
- sha256:5d6298a8633b9b707c35e8d659e73c261ee425183c7decd6d12299b276dfc3ec  core/hooks/dirigent_stoerung.py
- sha256:6e31341a1d659850687e461591227b67d48967695e254f9ca9b074f99e38a576  core/hooks/herdr_bridge.py

## Prüfbasis

- base: bd02c6a03e0dd390b4017698769169bd74409571
- blob:81401ef2f72e09df21c5c9a5e597c2adf938b557  core/hooks/dirigent.py
- blob:849a271222b0451463f5ad91c0da280689e596c8  core/hooks/dirigent_abschluss.py
- blob:2b62878c4713f754dce63ee37faca58c2c2f6c70  core/hooks/dirigent_dienst.py
- blob:ad7b6d91cbf08d9badc0bbddd0920a0e4d81e152  core/hooks/dirigent_limit.py
- blob:43ec172426c93750d2fad79ec3cbf407ec3e98a2  core/hooks/dirigent_po.py
- blob:e14419be69f0dc5f8ac404ae09c7e78bdf97c13a  core/hooks/dirigent_stoerung.py
- blob:4a0dff19e26699938736c62fb14c33fae15c4c87  core/hooks/herdr_bridge.py
- fp:63e191539d1254df19cb6aab5341b7bc1fb6070fd4724f443ab3feec5496d978  core/hooks/dirigent.py
- fp:b9bfb41517afd9593568c130ce1119fbec8f4d6538499309b331830530472d6d  core/hooks/dirigent_abschluss.py
- fp:5d97f11535597e9a471bf27309632dabce0d0d48fa1773d9f4194328158bb0af  core/hooks/dirigent_dienst.py
- fp:dd2609647743c5f13dc133d3cd031bffc6199e12b1daaea48cb71ea075dc40fa  core/hooks/dirigent_limit.py
- fp:cfe5083d86716ac2f7fa53614ed795804a67dd0f002cef7aea59d271183aa69c  core/hooks/dirigent_po.py
- fp:d844370722c70c94db5c4ce1286bb11de5d8374e0e26996b7314e04a71e0346b  core/hooks/dirigent_stoerung.py
- fp:6cdc78aa7c58f371d421d2053acef0aa122712a0d422e6d3fe406109c7573ad7  core/hooks/herdr_bridge.py

## Geprüfte Dateien

- sha256:69a3dc00949788ea80082eff202a624fd6064e8a96b38e75515af536486b098e  core/hooks/dirigent.py
- sha256:4f1738c77bfd34db1cdfdf9b0b7c3865c8354774b5bc10a503299677034f33c5  core/hooks/dirigent_abschluss.py
- sha256:70ac5fed485546da65f68243a807447d541022c2bbbf51c9893ac753b7b1eafe  core/hooks/dirigent_dienst.py
- sha256:c57dc1f5acb6b806952e20afd7273664bffa0dfa8405071dc639ccc343924be0  core/hooks/dirigent_limit.py
- sha256:a1423207e74fc8ed175ef9b9b0b926c569cffd916d8b6aa510c1c1faf16761b7  core/hooks/dirigent_po.py
- sha256:5d6298a8633b9b707c35e8d659e73c261ee425183c7decd6d12299b276dfc3ec  core/hooks/dirigent_stoerung.py
- sha256:6e31341a1d659850687e461591227b67d48967695e254f9ca9b074f99e38a576  core/hooks/herdr_bridge.py

## Prüfbasis

- base: bd02c6a03e0dd390b4017698769169bd74409571
- blob:81401ef2f72e09df21c5c9a5e597c2adf938b557  core/hooks/dirigent.py
- blob:849a271222b0451463f5ad91c0da280689e596c8  core/hooks/dirigent_abschluss.py
- blob:2b62878c4713f754dce63ee37faca58c2c2f6c70  core/hooks/dirigent_dienst.py
- blob:ad7b6d91cbf08d9badc0bbddd0920a0e4d81e152  core/hooks/dirigent_limit.py
- blob:43ec172426c93750d2fad79ec3cbf407ec3e98a2  core/hooks/dirigent_po.py
- blob:e14419be69f0dc5f8ac404ae09c7e78bdf97c13a  core/hooks/dirigent_stoerung.py
- blob:4a0dff19e26699938736c62fb14c33fae15c4c87  core/hooks/herdr_bridge.py
- fp:63e191539d1254df19cb6aab5341b7bc1fb6070fd4724f443ab3feec5496d978  core/hooks/dirigent.py
- fp:b9bfb41517afd9593568c130ce1119fbec8f4d6538499309b331830530472d6d  core/hooks/dirigent_abschluss.py
- fp:5d97f11535597e9a471bf27309632dabce0d0d48fa1773d9f4194328158bb0af  core/hooks/dirigent_dienst.py
- fp:dd2609647743c5f13dc133d3cd031bffc6199e12b1daaea48cb71ea075dc40fa  core/hooks/dirigent_limit.py
- fp:cfe5083d86716ac2f7fa53614ed795804a67dd0f002cef7aea59d271183aa69c  core/hooks/dirigent_po.py
- fp:d844370722c70c94db5c4ce1286bb11de5d8374e0e26996b7314e04a71e0346b  core/hooks/dirigent_stoerung.py
- fp:6cdc78aa7c58f371d421d2053acef0aa122712a0d422e6d3fe406109c7573ad7  core/hooks/herdr_bridge.py
