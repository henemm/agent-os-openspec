# Adversary Dialog — fix-1035-dirigent-fehlstart-reste
Spec: docs/specs/fast/fix-1035-dirigent-fehlstart-reste.md
Datum: 2026-12-16 20:04

## Checkliste
- [x] **AC-1:** Given ein Issue ohne früheren Fehlstart und ein eindeutiger Plugin-Schlüssel / When der Dienst startet / Then lautet der Startbefehl wie bisher `/agent-os-openspec:00-intake #N`
- [x] **AC-2:** Given der erste Fehlstart zeigte auf dem Bildschirm einen unbekannten Befehl / When der Dienst den zweiten Start ausführt / Then lautet der Startbefehl `/00-intake #N`
- [x] **AC-8:** Given der erste Fehlstart hatte eine andere Ursache (Bildschirm ohne diese Meldung oder unlesbar) / When der zweite Start läuft / Then bleibt es beim vollen Befehlsnamen
- [x] **AC-9:** Given ein Pauseneintrag zur Sitzung, Rechner nicht gesperrt / When mehr als 6 Stunden seit der ersten Limit-Beobachtung vergangen sind / Then wird der Fehlstart gezählt
- [x] **AC-3:** Given eine tokenlose ruhende Sitzung mit stehengebliebener Limit-Meldung, Rechner nicht gesperrt / When mehr als 6 Stunden seit der ersten Limit-Beobachtung vergangen sind / Then wird der Fehlstart gezählt und der Bereich geschlossen
- [x] **AC-4:** Given dieselbe Sitzung innerhalb der 6 Stunden, oder der Rechner ist laut Dienst gesperrt (auch länger als 6 Stunden) / When der Dienstlauf prüft / Then wird nur die Frist neu gesetzt, nichts geschlossen
- [x] **AC-5:** Given ein neuer Start desselben Issues / When der Vermerk geschrieben wird / Then beginnt die 6-Stunden-Zählung neu
- [x] **AC-6:** Given der Dienstlauf hält die Sperre und gibt sie innerhalb der Wartezeit frei / When `fehlstart frei` läuft / Then wartet der Aufruf und hebt danach Vermerk und Zähler auf
- [x] **AC-7:** Given die Sperre bleibt länger als die Wartezeit belegt / When `fehlstart frei` läuft / Then meldet der Aufruf einen Fehler mit Rückgabe 1 und ändert keine Datei
- [x] **Was darf sich nicht ändern:** zwei Fehlstarts sperren; gültiges Nutzungslimit zählt nicht (F009); merken/gesperrt/pruefen werfen nie

## Dialog

### Runde 1
**Adversary:** F001 (HIGH, Wochenlimit: Sitzung nach Rücksetzzeit als Fehlstart geschlossen) und F002 (LOW, limit_seit bleibt stehen); Protokoll in adversary-dialog-runde1.md.
**Implementierer:** `_am_limit` geändert (`limit_sperre`, Zählung ab erster Sichtung ohne Sperre, pop ohne Limit), neue Tests, test_ac3 angepasst.

### Runde 2
**Adversary:** Alte Probe und 24 neue Reset-Fälle (Wochenlimit 8/20/30/100 h, 5-Stunden-Limit; Takt 5 min, 1 h, 3 h, Dienstausfall; Lauf 20 s, 61 s, 10 min, 1 h nach Rücksetzzeit), F002 über den echten Dienstlauf.
**Implementierer:** (Ausgaben) Alte Probe: je `fehlstarts 0, offen True`, Protokoll `fortsetzen`. 24/24 Reset-Fälle grün. F002 über Dienstlauf 2/2 rot (siehe F002). test_dirigent*.py: 690 passed, 6 skipped, 0 failed.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_dienst.py:337
  Evidence: voller Name ohne Vermerk kurz; test_ac1
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_fehlstart.py:215
  Evidence: kurz aus Bildschirm (recent-unwrapped, kein Umbruchproblem), von _starten gelesen; zwei test_ac2
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_fehlstart.py:215
  Evidence: unlesbar oder andere Ursache ergibt False; zwei test_ac8
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_fehlstart.py:177
  Evidence: Pauseneintrag ohne Sperre zählt nach 6 h; test_ac9
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_fehlstart.py:175
  Evidence: test_ac3: nach Ende der Sperre 6 h, dann Fehlstart und Bereich zu. Vereinbar: AC-3 setzt "Rechner nicht gesperrt" voraus, gezählt wird ab der ersten Limit-Beobachtung unter dieser Bedingung; die wörtliche Lesart (ab erster Beobachtung überhaupt) widerspräche F009 (siehe F003)
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_fehlstart.py:164
  Evidence: gesperrter Rechner immer True, auch über 6 h; test_ac4 (beide), test_f001 (beide), 24 Reset-Fälle
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_fehlstart.py:60
  Evidence: merken entfernt limit_seit und limit_sperre; test_ac5
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_dienst.py:206
  Evidence: wartet bis Fristende, warten_s=0 wie bisher; test_ac6
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_fehlstart.py:89
  Evidence: OSError vor jedem Schreiben, CLI Rückgabe 1; test_ac7
  Status: CONFIRMED

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_fehlstart.py:240
  Description: Die Nachbesserung entfernt limit_seit nur im Speicher. Liefert _am_limit False und danach _registriert None oder scheitert das Schliessen, ist das Ergebnis None, geaendert bleibt False und fehlstart.json wird nicht geschrieben. test_f002 prüft nur das dict.
  Spec requirement: AC-9 (erste Limit-Beobachtung)
  Conflict: limit_seit bleibt auf der Platte (Probe: gh_unbekannt und schliessen_scheitert, je 1000360.0). Wirkung gering: eine spätere Rechnersperre setzt die Zählung ohnehin neu; nur eine reine Meldung oder Pause erbt den alten Beginn.
  Remediation: In pruefen vor _faellig_pruefen `vorher = dict(e)` und geaendert auch bei `e != vorher` setzen; Test über den Dienstlauf.

Finding:
  ID: F003
  Severity: LOW
  Category: spec_violation
  Code reference: core/hooks/dirigent_fehlstart.py:175
  Description: Die 6 h zählen ab der ersten Sichtung ohne Sperre, nicht ab der allerersten. Jede neue Sperre des Rechners (auch durch eine andere Sitzung) beginnt die Zählung neu.
  Spec requirement: AC-3 / AC-9 (seit der ersten Limit-Beobachtung)
  Conflict: Nur Wortlaut; mit AC-4 und F009 vereinbar und für diese nötig. Aufschub bei wiederholten Sperren aus dem Code gelesen, nicht reproduziert.
  Remediation: Wortlaut bei Gelegenheit präzisieren (CHANGELOG/Doku); kein Code nötig.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

F001 behoben. AC-1 bis AC-9 und F009 belegt (9/9). Offen nur zwei LOW-Punkte (F002, F003), nicht blockierend. Tests: 690 passed, 0 failed, 6 übersprungen (test_dirigent*.py).

## Geprüfte Dateien

- sha256:2a01e847ef33960a3f2871b4434d4861f4e5f63fae5e0388048b97ced884997f  core/hooks/dirigent_dienst.py
- sha256:f1bdd6de287cb00e3d35b20d39d811c9b7845f11853e36480133ad8d3e0fb62f  core/hooks/dirigent_fehlstart.py

## Prüfbasis

- base: 96bad56cd48f54effa29e18c302425949c0f2561
- blob:b98859d70ac94ce1241fdb7a34377347d584386c  core/hooks/dirigent_dienst.py
- blob:e5e35a58818e798dc2b073c99e1fc9fc110df13a  core/hooks/dirigent_fehlstart.py
- fp:57139d4eabb3033f8f5a55bd8120610e6a0aa325d67c5c3e14de43800f3e47d1  core/hooks/dirigent_dienst.py
- fp:10b195ec0eac972afa7c5b5abe4211b4aebddd9e7365333f6dafa45a071d8f98  core/hooks/dirigent_fehlstart.py
