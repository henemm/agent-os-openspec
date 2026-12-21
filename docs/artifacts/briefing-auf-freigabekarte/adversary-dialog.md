# Adversary Dialog — briefing-auf-freigabekarte
Spec: docs/specs/fast/briefing-auf-freigabekarte.md
Datum: 2026-12-21 06:59

## Checkliste
- [x] **AC-1:** Given ein Workflow mit registriertem Briefing, dessen Anforderungs-Freigabe aussteht / When die Sitzung ihren Stand an die App meldet / Then trägt sie das Label `openspec.briefing` mit dem absoluten Pfad der Briefing-Datei.
- [x] **AC-2:** Given die Freigabe steht nicht (mehr) aus oder es gibt kein Briefing / When die Sitzung ihren Stand meldet / Then ist das Label `openspec.briefing` leer.
- [x] **AC-3:** Given eine Sitzung mit diesem Label und offener Freigabe „approved“ (Meldung der App, Fußzeile oder Turn-Label) / When der Entscheidungsstapel entsteht / Then trägt die Freigabe den Pfad als `grundlagePfad`; die Freigaben „go“, „override“ und „Gerätetest“ tragen keinen.
- [x] **AC-4:** Given ein lesbares Briefing, auch auf einem anderen Rechner / When die Freigabe-Karte erscheint / Then zeigt sie über dem Knopf die Abschnitte „Was gebaut wird“, „Sichtbare Änderung“ (falls vorhanden), „Fertig, wenn“ (aus Definition of Done) und „Bedenken“ (aus Kritische Anmerkungen).
- [x] **AC-5:** Given die Briefing-Karte / When der PO auf „Ganzes Briefing zeigen“ klickt / Then steht der volle Briefing-Text ohne Datei-Kopfdaten auf der Karte, und „Nur Zusammenfassung“ führt zurück.
- [x] **AC-6:** Given die Briefing-Datei fehlt, ist leer oder ihr Rechner antwortet nicht / When die Karte erscheint / Then steht dort ein Satz, warum das Briefing fehlt, und der Freigabe-Knopf bleibt benutzbar.

## Dialog

### Runde 1
**Adversary:** Behauptung je Punkt selbst ausführen, nicht nur die vorhandenen Tests. Echter Ablauf: `workflow.py start/phase/set-field/set-briefing` und `phase_listener.py` („approved“) in einem Wegwerf-Projekt mit ersetztem `hc`, je in manual und auto; dazu alle docs/briefings/*.md (372 Dateien) durch `briefingkarte` und echte Briefings durch den Zeichenweg von main.js (nachgebautes gpui/herdr).
**Implementierer:** (nicht befragt, Kontext-Isolation; die Belege stammen aus eigener Ausführung)

Confirmation:
  AC: AC-1
Code reference: core/hooks/herdr_bridge.py:323
  Evidence: Echter Ablauf: nach set-briefing in phase3_spec Label openspec.briefing = absoluter Pfad der Briefing-Datei, next=approved (manual).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
Code reference: core/hooks/herdr_bridge.py:326
  Evidence: Echter Ablauf: vor set-briefing, nach „approved“ (phase4) und nach Rücksprung auf phase3 (Briefing verworfen) ist das Label leer. Grenzfall Auto-Modus siehe F001.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:95
  Evidence: Stapel mit Pfad bei Meldung, Fußzeile und Turn-Label; eigene Gegenprobe: go (Fußzeile und Meldung), Erlaubnis-Dialog, working, abgelegte Entscheidung ohne Briefing-Pfad.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
Code reference: core/herdr-app/openspec-cockpit/karte.js:45
  Evidence: 372 echte Briefings: 366 mit drei, 6 mit vier Abschnitten, keines mit weniger; main.js zeichnet sie über dem Freigeben-Knopf und liest vom Rechner der Sitzung.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
Code reference: core/herdr-app/openspec-cockpit/main.js:617
  Evidence: Echte Briefings: Ganzes Briefing zeigen / Nur Zusammenfassung führt identisch zurück, Volltext ohne Kopfdaten (auch CRLF und BOM).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
Code reference: core/herdr-app/openspec-cockpit/karte.js:43
  Evidence: Fehlt/leer/nur Kopfdaten/unerreichbar liefern je einen Satz, Freigeben-Knopf bleibt. Grenzfall hängender Rechner siehe F002.
  Status: CONFIRMED

Confirmation:
  AC: Was darf sich nicht ändern
Code reference: core/herdr-app/openspec-cockpit/main.js:239
  Evidence: Freigabe ohne Briefing: nichts gelesen, keine Briefing-Teile. JSON-Grundlage (#1297) unverändert (Tests 1297 im Gesamtlauf, Zeichenweg-Test). Knopf sendet `send --json t1 approved`, Enter löst nichts aus (empfohlen=false).
  Status: CONFIRMED

### Runde 2
**Adversary:** Nachbohren an den Rändern: Zustände, in denen die Freigabe nicht beim PO liegt; hängender entfernter Rechner; Wechsel zwischen zwei Freigabe-Karten; Markdown-Randfälle; Aufrufer von build_report und Verbraucher von grundlagePfad (nur Cockpit: kartenModell, grundlageLaden, zustellen nur im Label-Zweig, betroffene gibt für Briefing [] zurück). Gesamtlauf und Ursache des einen Fehlschlags geprüft.
**Implementierer:** (nicht befragt)

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
Code reference: core/hooks/herdr_bridge.py:326
  Description: Das Label hängt nur an phase3_spec. Im Auto-Modus mit grüner Ampel steht es gesetzt, obwohl next=auto und turn=claude (echter Ablauf gesehen).
  Spec requirement: AC-2: Label leer, wenn die Freigabe nicht aussteht
  Conflict: Nur bei Lesart „aussteht = beim PO“; ohne sichtbare Wirkung, da der Stapel den Pfad nur bei approved übernimmt (AC-3).
  Remediation: Optional an next == approved koppeln.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
Code reference: core/herdr-app/openspec-cockpit/main.js:238
  Description: Solange readTextFile nicht zurückkehrt, zeigt die Karte weder Briefing noch Satz; eigene Zeitgrenze gibt es nicht. Verhalten wie bei #1297; ob die App selbst abbricht, hier nicht prüfbar.
  Spec requirement: AC-6: Satz, wenn der Rechner nicht antwortet
  Conflict: Bei Abbruch mit Fehler erfüllt; bei endlosem Hängen kein Satz. Knopf bleibt benutzbar.
  Remediation: Optional Lade-Hinweis oder Zeitgrenze.

Finding:
  ID: F003
  Severity: LOW
  Category: anti_pattern
Code reference: core/herdr-app/openspec-cockpit/main.js:616
  Description: Die Text-Kennungen b-0.., b-voll sind über alle Freigabe-Karten gleich; die Grundlage hängt x.label an.
  Spec requirement: AC-4: Abschnitte des eigenen Briefings
  Conflict: Falls die App Text je Kennung zwischenspeichert, kurz alter Text beim Kartenwechsel möglich; im Nachbau nicht prüfbar.
  Remediation: x.id in die Kennung aufnehmen.

Hinweis (kein Befund an dieser Änderung): `tests/test_herdr_selbst_schliessen_1214.py::test_ac1_sitzungs_issues_from_auftrag` schlug im ersten Gesamtlauf fehl, weil CLAUDE_CODE_SESSION_ID dieser Sitzung im Sitzungsregister Issue 1344 führt (`[1344] == []`). Ohne die Variable und auf sauberem HEAD grün; die Datei ist von dieser Änderung nicht berührt. Ausgabe: test-run-output-mit-sitzungskennung.txt.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
Tests: 8675 passed, 0 failed, 39 übersprungen (Gesamtlauf `pytest tests -n 4` ohne CLAUDE_CODE_SESSION_ID, test-run-output.txt)
Checkliste: AC-1 bis AC-6 und „Was darf sich nicht ändern“ belegt; drei Befunde LOW (F001 bis F003), keiner blockiert.

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:0481cb6c880e954975db8d0b1d3fb2c717b51ca9750da2cc71f5f3b29c4cc9a3  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:7dc886209c8e12d60fc8ad5466554fed8644aee7d2a40a5837429fd7bc670509  core/herdr-app/openspec-cockpit/karte.js
- sha256:359368fbe5236797dbbc7c41a36d5cd080be705685c7d974422107a202508e87  core/herdr-app/openspec-cockpit/main.js
- sha256:8eb793d12acf906c86f5fc5e851cd5bdc02c137b0f934005b840824069415051  core/hooks/herdr_bridge.py

## Prüfbasis

- base: ba1d2deae3b4b53e8155725b5f140b1cc54c6d68
- blob:2ba3d014eec70d73531af6f41648f97d96730d7d  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:d632984ebc557f05825118db470fc2de405d56ff  core/herdr-app/openspec-cockpit/karte.js
- blob:1500f73d755bb7882ae2b36e8b84f1bf1d06c9b7  core/herdr-app/openspec-cockpit/main.js
- blob:628b0da15c04b5290196fc31771eb77a87cd25dc  core/hooks/herdr_bridge.py
- fp:7a9932d1791542709c49937ceb91d9b431baa08b16b1f357008590c5a8b38207  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:e455f13c3857cb3f696dd378f178a2d07c73ae06cfb4144b882da541a0691808  core/herdr-app/openspec-cockpit/karte.js
- fp:a69d85e7baa6b430d143c3b910f480eb1f0095950ec1b4eb35cadcc39d3cc492  core/herdr-app/openspec-cockpit/main.js
- fp:68967da2871c2823003ff60332c022e5dc4a0fd4f1bef05dfcf12c433dbc2baf  core/hooks/herdr_bridge.py

## Geprüfte Dateien

- sha256:0481cb6c880e954975db8d0b1d3fb2c717b51ca9750da2cc71f5f3b29c4cc9a3  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:7dc886209c8e12d60fc8ad5466554fed8644aee7d2a40a5837429fd7bc670509  core/herdr-app/openspec-cockpit/karte.js
- sha256:359368fbe5236797dbbc7c41a36d5cd080be705685c7d974422107a202508e87  core/herdr-app/openspec-cockpit/main.js
- sha256:8eb793d12acf906c86f5fc5e851cd5bdc02c137b0f934005b840824069415051  core/hooks/herdr_bridge.py

## Prüfbasis

- base: ba1d2deae3b4b53e8155725b5f140b1cc54c6d68
- blob:2ba3d014eec70d73531af6f41648f97d96730d7d  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:d632984ebc557f05825118db470fc2de405d56ff  core/herdr-app/openspec-cockpit/karte.js
- blob:1500f73d755bb7882ae2b36e8b84f1bf1d06c9b7  core/herdr-app/openspec-cockpit/main.js
- blob:628b0da15c04b5290196fc31771eb77a87cd25dc  core/hooks/herdr_bridge.py
- fp:7a9932d1791542709c49937ceb91d9b431baa08b16b1f357008590c5a8b38207  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:e455f13c3857cb3f696dd378f178a2d07c73ae06cfb4144b882da541a0691808  core/herdr-app/openspec-cockpit/karte.js
- fp:a69d85e7baa6b430d143c3b910f480eb1f0095950ec1b4eb35cadcc39d3cc492  core/herdr-app/openspec-cockpit/main.js
- fp:68967da2871c2823003ff60332c022e5dc4a0fd4f1bef05dfcf12c433dbc2baf  core/hooks/herdr_bridge.py
