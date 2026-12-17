# Adversary Dialog — dirigent-auslastung-selbst-messen
Spec: docs/specs/fast/dirigent-auslastung-selbst-messen.md
Datum: 2026-12-17 09:07

## Checkliste
- [x] **Input:** Rechnerliste aus `laden()`
- [x] **Output:** Messwerte je Rechner für das unveränderte `sperren()`
- [x] **Side effects:** höchstens ein `ssh`-Aufruf je weiterem Rechner und Lauf, nur lesend
- [x] **AC-1:** Given ein eigener Linux-Rechner mit weniger als 5 % verfügbarem Speicher / When die Messung läuft / Then steht er ohne `ssh` und ohne `henemm-infra` in der Sperre
- [x] **AC-2:** Given ein macOS-Rechner mit Druckstufe 4 oder höher / When er lokal oder per `ssh` gemessen wird / Then ist er gesperrt, Stufe 1 und 2 sperren nicht
- [x] **AC-3:** Given ein Rechner mit Load gleich oder über der Kernzahl / When die Messung läuft / Then ist er gesperrt, darunter nicht (Linux und macOS)
- [x] **AC-4:** Given eine Einstellungsdatei mit weiteren Rechnern / When gemessen wird / Then gehen `ssh`-Aufrufe nur an Rechner mit `ssh` und Plätzen, der eigene wird direkt gemessen
- [x] **AC-5:** Given ein nicht erreichbarer oder unlesbar antwortender Rechner / When gemessen wird / Then ist er nicht gesperrt und die übrigen werden trotzdem gemessen
- [x] **AC-6:** Given keine einzige Messung gelingt / When der Dienst läuft / Then entsteht eine Protokollzeile `kapazitaet` ohne Hinweis auf `lage.py` und nichts wird gesperrt
- [x] **AC-7:** Given der Schalter `OPENSPEC_KAPAZITAET=0` ohne eingesetzten Lauf / When gemessen werden soll / Then startet kein Prozess; der Plugin-Code ruft `lage.py` nirgends mehr auf

## Dialog

### Runde 1
**Adversary:** Ein Beweis je Punkt. Lauf der Dirigent-Testdateien (test-run-output.txt): 751 passed, 6 skipped (Takt-Skript-Tests, Pfad in dieser Umgebung nicht vorhanden; nicht Teil dieses Diffs).

Confirmation:
  AC: Input
  Code reference: core/hooks/dirigent_rechner.py:292
  Evidence: kapazitaet_holen reicht laden() an messen; Probe mit temporaerer rechner.json und leerem HOME misst genau die Eintraege mit Plaetzen.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/dirigent_rechner.py:270
  Evidence: sperren() unveraendert; Probe liefert {erreichbar, druck, load, kerne} je Rechner, nur der Rechner mit Stufe 4 wird gesperrt. vergleich.txt: alt und neu sperren gleich.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/dirigent_messung.py:90
  Evidence: ssh-Attrappe zaehlt genau einen Aufruf je Rechner und Messung; einziger Aufrufer ist dirigent_dienst.py (einmal je Lauf); Skript liest nur.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_messung.py:86
  Evidence: test_ac1 (3 % verfuegbar, ohne henemm-infra) gruen; Grenzprobe 3 % kritisch, 5 % erhoeht; echtes Linux liefert lesbare Werte.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_messung.py:50
  Evidence: test_ac2 gruen (Stufe 1, 2, 4; lokal und ssh). Einschraenkung bei minimalem PATH siehe F001.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_rechner.py:270
  Evidence: test_ac3 gruen (Load == Kerne sperrt, 7.99 bei 8 nicht); Probe Load 9 bei 4 Kernen gelesen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_messung.py:78
  Evidence: test_ac4 gruen; Proben mit plaetze None, "3", True, -1, 2.0, [], 0 erzeugen keinen Aufruf; ssh leer oder Zahl und fremde zugang-Werte erzeugen keinen Aufruf. Alias mit fuehrendem '-' steht hinter '--'; echtes OpenSSH 9.6 bricht mit "hostname contains invalid characters" ab, nichts wird ausgefuehrt.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_messung.py:113
  Evidence: test_ac5 gruen; Probe mit Banner und Nicht-UTF8-Antwort: betroffener Rechner erreichbar False, uebrige gemessen.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_dienst.py:886
  Evidence: test_ac6 gruen (genau eine Zeile kapazitaet, kein Verweis auf lage.py, leere Sperre).
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_messung.py:101
  Evidence: test_ac7 gruen; grep in core und scripts findet nur einen Kommentar in lage_uebersicht.py, keinen Aufruf.
  Status: CONFIRMED

**Implementierer:** (keine Antwort in diesem Lauf; Pruefer arbeitet ohne Implementierer-Kontext)

### Runde 2
**Adversary:** Gezielte Angriffe auf Laufzeit, Shell-Umgebung und Ausgabeformate. Keine Verletzung mit hohem Schweregrad; folgende Schwaechen reproduziert.

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_messung.py:26
  Description: Das Skript ruft sysctl ohne Pfad auf. Unter macOS liegt es in /usr/sbin, der cron-PATH ist /usr/bin:/bin.
  Spec requirement: AC-2 (lokal gemessener Mac wird gesperrt)
  Conflict: Probe mit PATH=/usr/bin:/bin im macOS-Zweig: "sysctl: not found", Messung None, keine Sperre. Die Tests verdecken das, weil sie sysctl vorn in den PATH legen.
  Remediation: Im Skript PATH um /usr/sbin:/sbin ergaenzen; Test mit minimalem PATH.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: regression
  Code reference: core/hooks/dirigent_messung.py:15
  Description: 30 s Zeitlimit je Rechner, nacheinander, ohne Gesamtgrenze (alt: 15 s je ssh, 90 s fuer den ganzen Aufruf). Der Dienst haelt dabei dirigent.lock.
  Spec requirement: Side effects / unveraendertes Verhalten des Dienstlaufs
  Conflict: Probe 5 haengende Rechner bei Limit 2 s dauert 10,0 s, also 150 s im Betrieb; ab 5 haengenden Rechnern ueber WARTEN_S=120 s in dirigent_fehlstart.py. Bei zwei weiteren Rechnern (hoechstens 60 s plus lokal) unkritisch.
  Remediation: Parallel messen oder Gesamtfrist; Limit je ssh auf 15 s.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_messung.py:73
  Description: Unlesbare Last verwirft die ganze Messung, auch eine kritische Druckstufe; das Skript setzt kein LC_ALL=C.
  Spec requirement: AC-2
  Conflict: Probe "loadavg={ 1,23 ... }" mit Stufe 4 ergibt None (alt: nur die Last fiel weg, der Druck sperrte). Ob macOS-sysctl Komma ausgibt, ist hier nicht belegbar; vergleich.txt zeigt am laufenden Stand Punktwerte.
  Remediation: LC_ALL=C im Skript setzen.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_messung.py:90
  Description: Das sh-Skript geht als Befehl an die Login-Shell des fernen Rechners.
  Spec requirement: Implementation Details (ein Messskript in sh)
  Conflict: Bei fish oder csh scheitert if/fi bzw. $(), der Rechner wird nie gesperrt; der alte Befehl war shell-neutral. Aus dem Code abgeleitet, keine solche Shell verfuegbar.
  Remediation: Ausdruecklich sh starten (z. B. Skript ueber stdin an "sh -s" oder gequotet an "sh -c").

Finding:
  ID: F005
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_messung.py:94
  Description: text=True dekodiert streng; ein Nicht-UTF8-Banner verwirft die gueltige Messung des Rechners.
  Spec requirement: AC-5 (erfuellt, aber unnoetiger Ausfall)
  Conflict: Probe: Rechner mit solchem Banner erreichbar False.
  Remediation: errors="replace".

**Implementierer:** (keine Antwort in diesem Lauf)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 751 passed, 0 failed, 6 übersprungen (tests/test_dirigent*.py)
Checkliste: 10/10 belegt. Offene Befunde: F001, F002 (MEDIUM), F003 bis F005 (LOW); nichts davon trifft den laufenden Stand (Vergleich alt/neu gleich).

## Geprüfte Dateien

- sha256:23862fe272157a4300a990fdd951d8cf3c345d321f5f4807e886f9a4cdc3c736  core/hooks/dirigent_dienst.py
- sha256:6ac7a27a9198dd4c5c02d73eb78a3a7c3d2a7e1fd07359ba7efffd946642cbcf  core/hooks/dirigent_messung.py
- sha256:3328cf2dacd94df30e8e96bae5a2590d8db83d2526c7f89176fc82a0168c32a8  core/hooks/dirigent_rechner.py

## Prüfbasis

- base: f0fc54a6949b0245133f8916a95a5e675a3ac4aa
- blob:9b822c817040464e359a705d835370b3fdace3f3  core/hooks/dirigent_dienst.py
- blob:74d7aaf8d3826f9263c0144963090d5f2e30425e  core/hooks/dirigent_messung.py
- blob:3dce6eba10d12f3b8fb9d576347fc767f86fba13  core/hooks/dirigent_rechner.py
- fp:b9e75fba3d1d002119165b0549ef70c37a92e1891d1b55711bf89b177d458b13  core/hooks/dirigent_dienst.py
- fp:4ec98102c42a8175f2f944b10c05ad2fc9406734c72ef92b15a179234daeced2  core/hooks/dirigent_messung.py
- fp:de2683c657b0e14c1addf13bb38d121b15aeed2442c8926482348d4702d2f5d3  core/hooks/dirigent_rechner.py
