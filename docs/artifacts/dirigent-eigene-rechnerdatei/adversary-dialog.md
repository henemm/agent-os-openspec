# Adversary Dialog — dirigent-eigene-rechnerdatei
Spec: docs/specs/fast/dirigent-eigene-rechnerdatei.md
Datum: 2026-12-17 07:34

## Checkliste
- [x] **AC-1:** Given ein leerer Benutzerordner ohne `henemm-infra` und eine eigene `rechner.json` mit zwei frei benannten Rechnern und je einem Platz / When `dirigent.py run` bei zwei startbaren Aufgaben läuft / Then startet auf jedem der beiden Rechner eine Aufgabe und der Lauf endet mit Exit 0.
- [x] **AC-2:** Given weder eigene Datei noch `henemm-infra` / When der Dienst läuft / Then kennt er nur den eigenen Rechner unter dessen Systemnamen mit 1 Platz, startet dort höchstens eine Aufgabe und nennt keinen anderen Rechner, auch nicht als Ausfall.
- [x] **AC-3:** Given ein Rechner nennt ein Repo in `ohne_repos` / When eine Aufgabe dieses Repos startbar ist / Then startet sie nicht auf diesem Rechner, sondern auf dem nächsten erlaubten; trägt das Issue das Ort-Label dieses Rechners, startet sie nur dort.
- [x] **AC-4:** Given eine Datei mit den Rechnern B, A in dieser Reihenfolge, beide frei / When eine Aufgabe, eine Abnahme oder eine Fragesitzung startet / Then geht sie an B; ist B gestört oder am Nutzungslimit, startet die Fragesitzung auf dem eigenen Rechner.
- [x] **AC-5:** Given die eigene Datei ist kein gültiges JSON oder hat eine ungültige Platzzahl / When der Dienst läuft / Then startet und schließt er keine Sitzung, stößt keine an, im Protokoll steht eine Zeile mit Pfad und Grund, und der Lauf endet mit Exit 1, auch wenn die alte Datei lesbar ist.
- [x] **AC-6:** Given nur die alten Dateien aus `henemm-infra` sind vorhanden oder die eigene Datei enthält nur `arbeitsordner` / When der Dienst an einem Tag mehrfach läuft / Then gelten Plätze und Ortsregel wie bisher, `arbeitsordner` kommt aus der eigenen Datei, und das Protokoll enthält genau einen Hinweis mit dem neuen Pfad.
- [x] **AC-7:** Given die eigene Datei mit Plätzen ist vorhanden und gültig / When der Dienst läuft / Then liest er weder `rechner.json` noch `sitzung-starten.sh` aus `henemm-infra`, auch wenn dort andere Werte stehen.
- [x] **AC-8:** Given Einträge mit `zugang: lokal`, mit genau einem Eintrag ohne `ssh` oder ohne eindeutigen Eintrag / When der Dienst den eigenen Rechner bestimmt / Then gilt in dieser Reihenfolge Umgebungsvariable, `lokal`, einziger Eintrag ohne `ssh`, Systemname, und Sitzungen darauf werden ohne Fernzugriff abgefragt.
- [x] **AC-9:** Given der ausgelieferte Code der sechs Module / When er nach festen Rechnernamen durchsucht wird / Then kommen `iMac`, `MacBook` und `"Server"` als Werte nur noch im gekennzeichneten Übergangsteil vor, der die Spalten der alten Tabelle übersetzt.
- [x] **AC-10:** Given die Rechnerdatei des PO mit den heutigen Werten (iMac 5, Server 2, MacBook Pro 4 mit Ordnerliste, MacBook Air 0; `henemm-infra` und `frieda-instanz` nicht auf dem iMac, `Meditationstimer` nicht auf dem Server) / When Plätze und Ortswahl für jedes Projekt der alten Tabelle berechnet werden / Then sind erlaubte Rechner, Platzzahlen und Reihenfolge dieselben wie vor der Änderung.

## Dialog

### Runde 1
**Adversary:** Zweite Prüfung nach den Korrekturen (erste Prüfung: adversary-dialog-runde1.md, F001 HIGH, F002 bis F004 LOW). Alte Proben erneut: F001 Dienstlauf mit ausgeschaltetem mobilem ersten Rechner startet die Fragesitzung jetzt auf dem eigenen; F002 `plan` meldet `fehler`; F003 Umlaut-Namen werden beim Lesen abgelehnt; F004 kaputte alte Datei: Exit 1 mit Pfad.
**Implementierer:** nicht befragt (Kontext-Isolation).

### Runde 2
**Adversary:** Nachgebohrt auf neue Brüche: `_antwortet` in 6 Kombinationen (erreichbar, aus, herdr unbekannt, Limit auf erstem/eigenem/beiden); alte Datei in 5 kaputten Formen (je Exit 1, 0 herdr-Aufrufe); AC-7 eigene gültig und alte kaputt: Start normal; nur-arbeitsordner und alte kaputt: Exit 1; AC-10 neu gerechnet (11 Repos, keine Abweichung); Übergang mit echter alter rechner.json: kein Fehler, eigener Rechner "Server". Gezielte Tests: 43 Dateien (Dirigent, Lage, Übersicht), 760 passed, 6 skipped. Ein von mir begonnener Volllauf wurde auf Anweisung bei rund 62 % abgebrochen und zählt nicht; laut green-targeted.txt 2083 passed (Lauf des Implementierers).
**Implementierer:** nicht befragt.

## Befunde
Keine offenen Befunde.

Hinweise (keine Findings):
- `_rechner` fragt herdr je offener Störung und Lauf ab, auch wenn schon gefragt ist, und wird vor `_fragen` zweimal ausgewertet; bei flatterndem Rechner und zugleich eigenem Limit schlüge höchstens ein Start fehl und würde wiederholt.
- `dirigent.py warten` filtert `fehler` heraus und zeigt eine kaputte Datei nicht an.
- Auch ein rein lokaler Rechner mit Umlaut im Namen macht die Datei jetzt ungültig (dokumentiert).
- Die Betriebsdatei ~/.openspec/dirigent/rechner.json war bei der ersten Prüfung noch nicht angelegt (steht im Scope, vor der Veröffentlichung).

## Bestätigungen

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:271
  Evidence: Ortswahl in Dateireihenfolge; test_ac1 im gezielten Lauf grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_rechner.py:105
  Evidence: ohne Datei nur Systemname mit 1 Platz; test_ac2 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:76
  Evidence: `ohne_repos` setzt 0, Ort-Label über dirigent.py:359; test_ac3 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_stoerung.py:145
  Evidence: Fragesitzung nur an den ersten Rechner, wenn er antwortet; Probe: aus, unbekannt oder am Limit führt zum eigenen Rechner bzw. AUSSETZEN.
  Status: CONFIRMED

Confirmation:
  AC: AC-4 (Abnahme)
  Code reference: core/hooks/dirigent_abnahme.py:336
  Evidence: erster erreichbarer Rechner in Dateireihenfolge.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_dienst.py:815
  Evidence: kaputte Formen: Exit 1, 0 herdr-Aufrufe, Protokollzeile mit Pfad und Grund; `plan` ebenso (dirigent.py:563).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_dienst.py:859
  Evidence: ein Hinweis je Tag; Übergang mit echter alter Datei fehlerfrei; test_ac6 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_rechner.py:81
  Evidence: alte Datei wird nur im Übergang geprüft; eigene gültig und alte kaputt: Exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_rechner.py:125
  Evidence: Reihenfolge Env, lokal, einziger ohne ssh, Systemname; ohne `--machine` (lage_uebersicht.py:334); test_ac8 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_rechner.py:112
  Evidence: feste Namen nur im Übergangsteil; test_ac9 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/lage_uebersicht.py:334
  Evidence: Vergleich alter Stand 6762ae19 gegen neu: 11 Repos gleich.
  Status: CONFIRMED

Confirmation:
  AC: Was darf sich nicht ändern
  Code reference: core/hooks/dirigent_dienst.py:308
  Evidence: arbeitsordner, ordner, mobil, Sperre, Zählweise, Ausfall, Limit: Dirigent-Tests grün; Server bleibt Server.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

F001 bis F004 behoben, kein neuer Fehler gefunden; 10/10 Punkte belegt.
Tests (gezielt): 760 passed, 0 failed, 6 übersprungen. Eigener Volllauf in dieser Runde nicht durchgeführt (Anweisung).

## Geprüfte Dateien

- sha256:75966dad8e171913f88168992b5fa7bcec0cca1cb7fe4cee794c7d7e99596a51  core/hooks/dirigent.py
- sha256:9ba46268ae18e0203af509d8d3cc295e6366ef05ea0c5bf84c2f3c24af61aca6  core/hooks/dirigent_abnahme.py
- sha256:e9e7ad788e5b1d43b5bbe43b9ee8c9a65b28a8b62d42398b9b3560559f62053d  core/hooks/dirigent_dienst.py
- sha256:311474ba63f26860574c226f6cd8b098443cb0c732d7f89df46ccc2883e85585  core/hooks/dirigent_rechner.py
- sha256:69573b7d8b61ca67e644b033420e1cb1962448d4afe36cb9c29f9f3c56333586  core/hooks/dirigent_stoerung.py
- sha256:a977d16bebab8a60614c9eef5159841ac87e09870c085236631d74000a6c2c5d  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 6762ae195727d827c54e36b7e3eb233b77b3b29f
- blob:9ba218f310ef9d20ed90dbfc7aefdba58a5357f3  core/hooks/dirigent.py
- blob:baf3ed3ad4dc92f56a35084d8063eceb1e874ca2  core/hooks/dirigent_abnahme.py
- blob:a9bc7019dd12d20e60137831b376e1e2fe5f0e0e  core/hooks/dirigent_dienst.py
- blob:1d05fab5b4097fb1a18e11716eb502faca1c0c64  core/hooks/dirigent_rechner.py
- blob:25d5cbca259b87912070a9352d6c72d1a1f7c6b2  core/hooks/dirigent_stoerung.py
- blob:0b3bfc079e8d96b8353269ff6a0e9562426a2d67  core/hooks/lage_uebersicht.py
- fp:bf572524f4a1e8d05bf2670307b880e5506dc05a00e5ad3f07ad19d2fe26d7b5  core/hooks/dirigent.py
- fp:e7eedd3d13bf7f4e31d34d0e33c3d3c4c5094c82df67d4c8bbb343817128bc4e  core/hooks/dirigent_abnahme.py
- fp:c6ffc2a753cd2b4c82375c2584ae87c51ca6ae7b64c069514c9ea7d3528c5fbb  core/hooks/dirigent_dienst.py
- fp:9f43a76767141b5ba82cfbb506aae3ea3bda5ed9b42abd497a828c97aead9703  core/hooks/dirigent_rechner.py
- fp:1639c21762726f4b9526af70159f678bef4fe4e0a6dfe990f0cbcd3f60ba684c  core/hooks/dirigent_stoerung.py
- fp:f4d0845058866b5ab221139fc17ec7cabb9d5be9af8c9bdcc070d1fd6f58b27d  core/hooks/lage_uebersicht.py
