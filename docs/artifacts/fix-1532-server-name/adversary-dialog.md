# Adversary Dialog — fix-1532-server-name
Spec: docs/specs/fast/issue-1532-server-ein-name.md
Datum: 2026-12-24 07:10

## Checkliste
- [x] **Input:** Rechnerliste, `hc machine ls --json`, Sitzungen
- [x] **Output:** je Rechner genau ein Eintrag; im Cockpit steht „rennwienix“, nirgends „Server“ als Rechnername
- [x] **Side effects:** keine; Messung und Sitzungsstart des Dirigenten bleiben unverändert
- [x] **AC-1:** Given eine Rechnerliste, in der „Server“ kein `ssh` hat / When `hc` zusätzlich „rennwienix“ meldet / Then steht genau ein Eintrag „rennwienix“ in der Auslastung und keiner „Server“; debian-ha bleibt
- [x] **AC-2:** Given ein Eintrag mit abweichendem hc-Namen im Feld `hc` / When `hc` diesen Namen meldet / Then erscheint der Rechner nicht ein zweites Mal
- [x] **AC-3:** Given der Dirigent läuft auf dem Server selbst / When die Auslastung ausgegeben wird / Then heißt auch der eigene Rechner „rennwienix“
- [x] **AC-4:** Given eine Sitzung des Rechners „rennwienix“ und ein Eintrag „Server“ / When das Cockpit Sitzungen und Tickets aufbaut / Then heißt ihr Rechner dort „rennwienix“
- [x] **AC-5:** Given ein noch nicht laufender Leitstand mit Ort „Server“ / When das Cockpit ihn als Empfänger anbietet / Then nennt es den Rechner „rennwienix“
- [x] **AC-6:** Given Messwerte für iMac, rennwienix, MacBook Pro und weitere / When die Zeilen gebildet werden / Then stehen sie in der Reihenfolge iMac, MacBook Pro, rennwienix, übrige
- [ ] **AC-7:** Given die ausgelieferte Version ist auf dem MacBook Pro eingeschaltet / When die laufende Cockpit-Ansicht aufgenommen wird / Then steht „rennwienix“ je Liste einmal darin und nie „Server“ als Rechnername — NACHGELAGERT

## Dialog

### Runde 1
**Adversary:** Zielauswahl (Cockpit, Dirigenten-Auslastung, Eingabe 1257): 371 bestanden, 1 fehlgeschlagen, 0 übersprungen (adversary-test-output.txt). qa_gate --run nicht genutzt (test_command leer), Suite direkt. Gegenprobe: neue Tests gegen Code von 119bfb47 sind rot (AC-1 bis AC-6), sie prüfen also die Änderung.
**Implementierer:** nicht beteiligt (Kontext-Trennung); Belege selbst erhoben.

Confirmation:
  AC: Input
  Code reference: core/hooks/dirigent_auslastung.py:96
  Evidence: Liest Rechnerliste, `hc machine ls --json`; Sitzungen über modell.js. Kaputte Eingaben weiter abgefangen (Tests ac9 grün).
  Status: CONFIRMED
Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_auslastung.py:97
  Evidence: SERVER_ALIAS gilt als bekannt, wenn es den Eintrag Server gibt; test_1532_server_ohne_ssh_nicht_doppelt grün, auf Basis rot; debian-ha bleibt.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_auslastung.py:96
  Evidence: Feld `hc` zählt als bekannt; test_1532_hc_name_gilt_als_bekannt grün, auf Basis rot.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_auslastung.py:127
  Evidence: `eigener` und Schlüssel von `rechner` laufen durch dieselbe Abbildung; Direktprobe mit cfg nur Server liefert eigener=rennwienix; test_1532_eigener_heisst_rennwienix grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/herdr-app/openspec-cockpit/modell.js:58
  Evidence: rechnername() bildet Server auf rennwienix ab; test_1532_sitzung_und_ticket_heissen_rennwienix (mit und ohne ssh) grün, auf Basis rot.
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: core/herdr-app/openspec-cockpit/gespraech.js:23
  Evidence: Startbarer Leitstand nennt rennwienix, ort bleibt unverändert (Start nutzt maschine/ordner); test_1532_startbarer_leitstand_nennt_rennwienix grün, auf Basis rot.
  Status: CONFIRMED
Confirmation:
  AC: AC-6
  Code reference: core/herdr-app/openspec-cockpit/auslastung.js:33
  Evidence: VORN = iMac, MacBook Pro, rennwienix; test_feste_reihenfolge mit durcheinander gewürfelter Messung grün, auf Basis rot.
  Status: CONFIRMED

### Runde 2
**Adversary:** Konsumenten und Randfälle. Einziger Aufrufer von dirigent_auslastung.py ist scripts/herdr_app_cockpit.py (Cockpit-Merker); dirigent_messung/dirigent_rechner/sitzung-starten lesen die Ausgabe nicht. Im Cockpit-Mod vergleicht nichts mehr gegen den Schlüssel `Server` (Suche über alle .js): Reihenfolge, Symbol, Filter (`rechner:<name>|dieser Mac`), Kachel `Es arbeiten`, Karten-Meldungen nutzen den abgebildeten Namen. Themen arbeiten mit App-Maschinennamen. Auswahldialog openspec-leitstand bewusst nicht Teil. Die Mods Tickets/Projekte gehören nicht zum Cockpit (Known Limitations).
**Implementierer:** nicht beteiligt.

Confirmation:
  AC: Output
  Code reference: core/herdr-app/openspec-cockpit/modell.js:51
  Evidence: Eine Abbildungsfunktion für Sitzungen, Tickets, startbare Leitstände; Python bildet die Messung gleich ab.
  Status: CONFIRMED
Confirmation:
  AC: Output (Symbol)
  Code reference: core/herdr-app/openspec-cockpit/main.js:628
  Evidence: Server-Symbol für rennwienix; test_server_symbol_fuer_rennwienix grün.
  Status: CONFIRMED
Confirmation:
  AC: Side effects
  Code reference: scripts/herdr_app_cockpit.py:22
  Evidence: Nur Anzeige: auslastung(), messen(), laden() unverändert; der Dirigent misst weiter unter `Server` (Test prüft das).
  Status: CONFIRMED
AC-7: erst nach Auslieferung prüfbar (kein Mac-Zugriff), laut Auftrag kein Fehler; offen, nicht belegt.

### Runde 3 (Nachprüfung F001, Commit 5c51e083)
**Adversary:** F001 behoben. Der Test protokolliert die Schreibreihenfolge (Audit-Hook) statt Änderungszeiten zu vergleichen. Nur die Testdatei geändert. 30 Läufe der Testdatei ohne Fehlschlag; Gegenprobe (Aufruf neu_laden in scripts/herdr_app_cockpit.py entfernt) macht den Cockpit-Test rot. Gesamtauswahl: 372 bestanden, 0 fehlgeschlagen, 0 übersprungen.
**Implementierer:** Test stabilisiert.

Confirmation:
  AC: DoD Regressionslauf (F001 behoben)
  Code reference: tests/test_cockpit_neuladen_1490.py:107
  Evidence: Reihenfolge-Prüfung ist deterministisch; 372 passed, 0/30 Fehlschläge, Mutation wird erkannt.
  Status: CONFIRMED

Hinweise ohne Befundwert (LOW, vorbestehend bzw. konstruiert): rechnername() kennt das Feld `hc` nicht (Sitzungen eines Rechners mit abweichendem App-Namen zählen nicht in seiner Zeile). Stehen `Server` und `rennwienix` beide in der Rechnerliste, gewinnt im Ergebnis der zweite (ein Eintrag, Werte des zweiten).

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Input, Output, Side effects und AC-1 bis AC-6 belegt; F001 behoben. AC-7 ist erst nach Auslieferung prüfbar und bleibt offen. Tests: 372 passed, 0 failed, 0 übersprungen.

## Geprüfte Dateien

- sha256:75e31a8557532f002aa003663541d0f4ef04604ded4ac1daade6abab1ddb53dc  core/herdr-app/openspec-cockpit/auslastung.js
- sha256:b9350b182fa236cd08b8e44666cf75a0d9bbef05640322a4d33d6b3f909e9e46  core/herdr-app/openspec-cockpit/gespraech.js
- sha256:a60edc408265d1422ca4dd1f2692fca045876e8cc1ac2c6f29980a31eb59aef5  core/herdr-app/openspec-cockpit/main.js
- sha256:e2223d403c1e293dca6c9e02762ded37e273e35aa258d5ae3d74c809311813ea  core/herdr-app/openspec-cockpit/modell.js
- sha256:1d1dc2ab4cfc64d33503eb44a71c54ea72ca19897fa3d01d5704eb7ccc8e0930  core/hooks/dirigent_auslastung.py
- sha256:3d777d3225f934a7d1a396fefa57ffe9696ef15a159c235058971c8c0308fc04  scripts/herdr_app_cockpit.py
- sha256:1f415d779fbed714b5f5aa49b9fc2fba035c378a143486e3e54ec883403589d1  tests/test_cockpit_neuladen_1490.py

## Prüfbasis

- base: 119bfb47e70a2d812a60a76127bf9ec11ffb052a
- blob:122ec9eb3d3a49416b1189660a56f59a9c9bab0a  core/herdr-app/openspec-cockpit/auslastung.js
- blob:66497dff4bb2b3f9c13cfcc1e2f03fe57fd37c82  core/herdr-app/openspec-cockpit/gespraech.js
- blob:dde407bdc4cf2f85dc21d114d1cd9d46265158b3  core/herdr-app/openspec-cockpit/main.js
- blob:64bc0c9d0f372a61f23eb24e464de3a6eec2b5ad  core/herdr-app/openspec-cockpit/modell.js
- blob:5a8f4732ccfe45bd612df4cd6822c1c546ef45a0  core/hooks/dirigent_auslastung.py
- blob:acbb310994d6614859a623f7c93a327860d9bf2f  scripts/herdr_app_cockpit.py
- blob:6c1bc292577658a0ff15826b1aad935cbb146c2f  tests/test_cockpit_neuladen_1490.py
- fp:49d13e39b1ea095178bec9c4efe53823895f57889f71c9ac22e35c099343028e  core/herdr-app/openspec-cockpit/auslastung.js
- fp:293eb97507f34cfebd0c644274d729d6b11c80a6a03e8942040d25275ff929a4  core/herdr-app/openspec-cockpit/gespraech.js
- fp:79932a8fb286e3a89dba0702a18a526fe9bf6d0518dfb128f40d6605a58f23ed  core/herdr-app/openspec-cockpit/main.js
- fp:4c3bdadd23f6f829d1e4385ec41861aa31c0674b472e3028b70f70afd411c3c3  core/herdr-app/openspec-cockpit/modell.js
- fp:8d97cd27af470e373d13618049b3504a9e7b24fc960c826552437636d6f2df8b  core/hooks/dirigent_auslastung.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  scripts/herdr_app_cockpit.py
- fp:081c743ea34a49776c8a32c9041e49c522d3b58fa9f6f29842526a3caea4b26f  tests/test_cockpit_neuladen_1490.py

## Geprüfte Dateien

- sha256:75e31a8557532f002aa003663541d0f4ef04604ded4ac1daade6abab1ddb53dc  core/herdr-app/openspec-cockpit/auslastung.js
- sha256:b9350b182fa236cd08b8e44666cf75a0d9bbef05640322a4d33d6b3f909e9e46  core/herdr-app/openspec-cockpit/gespraech.js
- sha256:a60edc408265d1422ca4dd1f2692fca045876e8cc1ac2c6f29980a31eb59aef5  core/herdr-app/openspec-cockpit/main.js
- sha256:e2223d403c1e293dca6c9e02762ded37e273e35aa258d5ae3d74c809311813ea  core/herdr-app/openspec-cockpit/modell.js
- sha256:1d1dc2ab4cfc64d33503eb44a71c54ea72ca19897fa3d01d5704eb7ccc8e0930  core/hooks/dirigent_auslastung.py
- sha256:3d777d3225f934a7d1a396fefa57ffe9696ef15a159c235058971c8c0308fc04  scripts/herdr_app_cockpit.py
- sha256:1f415d779fbed714b5f5aa49b9fc2fba035c378a143486e3e54ec883403589d1  tests/test_cockpit_neuladen_1490.py

## Prüfbasis

- base: 119bfb47e70a2d812a60a76127bf9ec11ffb052a
- blob:122ec9eb3d3a49416b1189660a56f59a9c9bab0a  core/herdr-app/openspec-cockpit/auslastung.js
- blob:66497dff4bb2b3f9c13cfcc1e2f03fe57fd37c82  core/herdr-app/openspec-cockpit/gespraech.js
- blob:dde407bdc4cf2f85dc21d114d1cd9d46265158b3  core/herdr-app/openspec-cockpit/main.js
- blob:64bc0c9d0f372a61f23eb24e464de3a6eec2b5ad  core/herdr-app/openspec-cockpit/modell.js
- blob:5a8f4732ccfe45bd612df4cd6822c1c546ef45a0  core/hooks/dirigent_auslastung.py
- blob:acbb310994d6614859a623f7c93a327860d9bf2f  scripts/herdr_app_cockpit.py
- blob:6c1bc292577658a0ff15826b1aad935cbb146c2f  tests/test_cockpit_neuladen_1490.py
- fp:49d13e39b1ea095178bec9c4efe53823895f57889f71c9ac22e35c099343028e  core/herdr-app/openspec-cockpit/auslastung.js
- fp:293eb97507f34cfebd0c644274d729d6b11c80a6a03e8942040d25275ff929a4  core/herdr-app/openspec-cockpit/gespraech.js
- fp:79932a8fb286e3a89dba0702a18a526fe9bf6d0518dfb128f40d6605a58f23ed  core/herdr-app/openspec-cockpit/main.js
- fp:4c3bdadd23f6f829d1e4385ec41861aa31c0674b472e3028b70f70afd411c3c3  core/herdr-app/openspec-cockpit/modell.js
- fp:8d97cd27af470e373d13618049b3504a9e7b24fc960c826552437636d6f2df8b  core/hooks/dirigent_auslastung.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  scripts/herdr_app_cockpit.py
- fp:081c743ea34a49776c8a32c9041e49c522d3b58fa9f6f29842526a3caea4b26f  tests/test_cockpit_neuladen_1490.py
