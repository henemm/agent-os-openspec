# Adversary Dialog — dirigent-offene-frage-erkennen-970
Spec: docs/specs/fast/fix-970-offene-frage-erkennen.md
Datum: 2026-12-16 09:52

## Checkliste
- [x] **AC-1:** Eine ruhende Sitzung mit Du-Zeile, recap-Block und zweimaligem Plugin-Nachladen wird auch nach mehr als 30 Minuten nicht geschlossen.
- [x] **AC-2:** Folgt nach der Du-Zeile eine neue Antwort oder eine eingegangene Nachricht, gilt die Frage als beantwortet und die Sitzung wird wie bisher geschlossen.
- [x] **AC-3:** Folgt nach der Du-Zeile eine getippte Eingabe, die kein Nachladen ist, gilt die Frage als beantwortet.
- [x] **AC-4:** Eine einmal erkannte Frage bleibt bestehen, wenn die Du-Zeile durch weitere Einblendungen aus dem gelesenen Ausschnitt gerutscht ist.
- [x] **AC-5:** Arbeitet die Sitzung wieder (`working`), wird die gemerkte Frage gelöscht und zählt danach nicht mehr.
- [x] **AC-6:** Eingaben und Zeichen unterhalb des Eingabefelds (leeres Eingabefeld, Statusleiste, Agentenliste) gelten nicht als Weitergehen.

## Dialog

### Runde 1
**Adversary:** Dirigent-Tests: 425 bestanden, 6 uebersprungen (test-run-output.txt). `qa_gate.py --run` verweigert (kein test_command), daher direkter Lauf. Geprueft: was darf zwischen Du-Zeile und Eingabefeld stehen, und was gilt dabei als Weitergehen?
Proben (Scratchpad, herdr durch die Test-Attrappen ersetzt): rechtsbuendiger Hinweis "◐ medium · /effort" ueber dem Feld -> True; "● high · /effort" -> False; "● How is Claude doing this session? (optional)" -> False. Beide ●-Faelle: Sitzung nach 32 min geschlossen (e2e ueber `run`).
**Implementierer:** (nicht befragt, Kontexttrennung)

### Runde 2
**Adversary:** (aus dem ersten Durchgang) Nur eine Trennlinie im Ausschnitt: nichts wird abgeschnitten; mit dem bekannten Bildschirmaufbau bei sichtbarer Du-Zeile praktisch nicht erreichbar, kein Befund. Titel in der oberen Linie, mehrzeiliger Entwurf, recap: korrekt.
Nachpruefung der Behebung von F001 und F002: 428 bestanden, 6 uebersprungen (test-run-output.txt). Proben wiederholt: "● high · /effort" (eingerueckt), "◉ max · /effort", Rueckfrage in Spalte 0 -> True, e2e nicht geschlossen; Antwort ⏺/●/› in Spalte 0 -> False; Rueckfrage nach echter Antwort -> False; Status unknown/idle ohne Zeichen/unbekannter Wert -> None, working -> False; idle, unknown, idle mit weggerutschter Du-Zeile -> nicht geschlossen.
**Implementierer:** F001: ⏺/●/› zaehlen nur ohne Einrueckung, Rueckfragezeile ausdruecklich ausgenommen. F002: False nur bei working, sonst None.

## Findings (beide behoben)

- F001 (HIGH, spec_violation, AC-1): Oberflaechen-Hinweise mit ● galten als Antwort. Status: RESOLVED.
- F002 (MEDIUM, edge_case, AC-4): Status unknown loeschte die gemerkte Frage. Status: RESOLVED.

Restannahme (kein Befund): Antworten stehen in der Pane-Ausgabe in Spalte 0, Hinweise sind eingerueckt; an keiner Live-Pane in diesem Durchgang geprueft.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_stoerung.py:380
  Evidence: Fussbereich abgeschnitten, Hinweise/recap/Nachladen ueberlesen; test_n_ac1_*, test_n_f001 gruen, e2e-Proben nicht geschlossen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_stoerung.py:362
  Evidence: ⏺, ●, › in Spalte 0 -> False; test_n_ac2_* gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_stoerung.py:366
  Evidence: Eingabe ausser /reload-plugins|skills -> False; test_n_ac3_* gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_stoerung.py:403
  Evidence: None laesst `frage` stehen, auch bei unknown (Zeile 376); test_n_ac4, test_n_f002_* gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_stoerung.py:376
  Evidence: working -> False -> pop; test_n_ac5 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_stoerung.py:379
  Evidence: Ab vorletzter Linie abgeschnitten; test_n_ac6 gruen.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 428 passed, 0 failed, 6 uebersprungen. Checkliste: 6/6 belegt. F001 und F002 behoben.

## Geprüfte Dateien

- sha256:9521b3851ccfe34f4363f4defb7a409540a659ef469d9b02b9d1aeab700856d0  core/hooks/dirigent_stoerung.py

## Prüfbasis

- base: 23cd98c19308414ff36ff1a2b9640411cb074ffb
- blob:ae1eaa486ff5fff64f3ba1cfbad0cd72f3154323  core/hooks/dirigent_stoerung.py
- fp:db8af82aee5a09d10700d303ab0febb529366e6d7436d0f66007503e602c104e  core/hooks/dirigent_stoerung.py
