# Adversary Dialog — adversary-token-871
Spec: docs/specs/fast/adversary-token-871.md
Datum: 2026-12-09 20:57

## Checkliste
- [x] AC-1: `scripts/pruefer_report.py` liest Subagent-Protokolle vom Typ `implementation-validator` und weist je Lauf und gesamt aus: Nachrichten, Neu-Tokens, Anteil Ausgabe, Anteil Neuaufbau nach Pause > 300 s (nur Lücken zwischen Assistent-Nachrichten), Ergebnisvolumen je Werkzeugklasse (Dateien lesen, git, Tests, Dialog, Suche, Read). Ein Fixture-Protokoll liefert genau die erwarteten Zahlen; fremde Agenttypen zählen nicht.
- [x] AC-2: Die Prüfer-Anweisung enthält den Abschnitt „Token-Disziplin“ (Gesamtlauf genau einmal und blockierend ohne Polling; Zweitlauf nur bei geändertem Baum; Diff einmal lesen, nie Datei ganz ausgeben und erneut bereichsweise lesen; Ausgaben begrenzen; keine `tool-results`-Dateien nachladen; Dialog-Datei einmal schreiben; Befehle bündeln). Alle unter „Was darf sich nicht ändern“ genannten Pflichten stehen weiterhin darin; Quelle und Generat `.claude/agents/` sind gleich.
- [x] AC-3: Nachmessung: nach 3 weiteren Issues mit Prüferlauf Werte mit `pruefer_report.py` an #871 posten (Ziel: Neuaufbau-Anteil < 5 %, Neu-Tokens je Lauf Median unter 80 Tsd.). Vermerk in Memory.

## Dialog

### Runde 1
**Adversary (Runde 1):** AC-1: `python3 scripts/pruefer_report.py --since 2026-12-08` liefert 26 Läufe, 704 Nachrichten, 3 042 885 Neu-Tokens, Ausgabe 18 % (Spec: 3,02 Mio., 18 %), Neuaufbau nach Pause 21 % (Spec 18 %, 8 Nachrichten; hier 9 Nachrichten, 26 statt 25 Läufe: der laufende Prüfer-Lauf zählt mit) und Lauf agent-a7ddd37488fcccfbd = 45 Nachrichten / 402 065 Neu-Tokens (Spec: wortlaut-tests-827, 45 / 402 Tsd.): plausibel. Dateien+Diffs: git 35 % + lesen 40 % + Read 10 % = 85 % des Volumens, Tests 8 %; Spec nennt 62 % bzw. 6 %, andere Klassengrenze, Größenordnung gleich (kein Befund, Hinweis). Grenzfälle mit Fixture (scripts/pruefer_report.py:find_runs/_rows/analyse_run): leere .jsonl, fehlende .jsonl zur meta, kaputte meta-JSON, kaputte JSON-Zeile, `usage: null`, ungültiger Zeitstempel, doppelte message.id (höchstes output_tokens zählt, einmal), fremder agentType: kein Absturz, nur der Prüfer zählt; `--since garbage` -> rc 2. AC-2: `git diff HEAD -- core/agents/implementation-validator.md` fügt nur den Abschnitt „Token-Disziplin" ein und löscht die doppelte Regelzeile 8; kein Prüfschritt gesenkt. Pflichtbezeichner required-files, qa_gate.py --run, stamp, Early-Agreement, Rundenregel stehen weiter drin. Widerspruch-Check: Step 2 „Keep the FULL output" meint die gespeicherte Datei von qa_gate.py --run (schreibt test-run-output.txt selbst), vereinbar mit „| tail -n 40" bei Anzeige; „Dialog einmal schreiben" kollidiert nicht mit zwei Runden im selben Dialog (Gerüst wird je Runde ergänzt, Gate zählt Rundenüberschriften). Generat: einzige Abweichung Kopfzeile description + Marker (erzeugt), `sync_cloud_agents.py --check` rc 0, `sync_skills.py --check` rc 0. Version 4.48.34 -> 4.48.35 in plugin.json plus CHANGELOG-Eintrag.
**Implementierer:** keine Gegenrede nötig.


### Runde 2
**Adversary (Runde 2, schwächste Punkte):** (a) Zeitlücken: eine lange einzelne Werkzeugausführung (blockierender Gesamtlauf > 300 s) erscheint als „Neuaufbau nach Pause" (Gap zwischen Assistent-Nachrichten, wie spezifiziert, Fixture m3 deckt es). Die Zielgröße „Neuaufbau < 5 %" aus AC-3 ist daher mit blockierendem Gesamtlauf nicht allein durch Disziplin erreichbar, wenn die Suite > 5 min läuft: hier dauert die Suite ca. 61 min. Kein Verstoß gegen AC-1, aber ein Messproblem für AC-3 (MEDIUM, F001). (b) Doppelte message.id: Pause wird der ersten Zeile zugeschlagen; Streaming-Zeilen derselben id haben praktisch gleichen Zeitstempel: unkritisch. (c) AC-2-Textprüfung: der Test prüft Abschnitt und Bezeichner; Tiefe nicht gesenkt (Diff gelesen, nur Hinzufügungen). (d) Suite: 7 Fehlschläge im Gesamtlauf unter -n 4 (Gesamtlauf: 7 failed, 5115 passed, 7 skipped, 3680 s), alle in Dateien, die diese Änderung nicht berührt; sechs davon (43 Tests der betroffenen Dateien) bestehen einzeln grün (112 s). Der siebte, test_wortlaut_proben_817 ac4, startet verschachtelt Pytest über A_FILES (inkl. test_naechster_vorschlag_589, test_spur_591 mit gh.log-Zeitüberschreitungen) und scheitert im Gesamtlauf an Last (Auslöser: gleichzeitig laufende verschachtelte Suite, Zeitgrenzen 8 s/25 s gerissen). Einzelprüfung: alle 7 grün (6 Dateien 43 passed in 112 s; ac4 1 passed in 379 s): Lastflakes, kein Zusammenhang mit der Änderung.
**Implementierer:** —


## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Keine verdächtigen Schreibstellen: die Änderung schreibt keine Felder, `pruefer_report.py` liest nur Protokolle.

## Confirmations
Confirmation:
  AC: AC-1
  Code reference: scripts/pruefer_report.py:104
  Evidence: analyse_run dedupliziert je message.id, Lücke nur zwischen Assistent-Nachrichten (>300 s); Fixture-Test 4 passed; echte Protokolle liefern Messwerte nahe der Spec; Grenzfälle ohne Absturz.
  Status: CONFIRMED
Confirmation:
  AC: AC-1
  Code reference: tests/test_pruefer_report_871.py:1
  Evidence: Fixture mit Pause, ohne Pause und fremdem Typ prüft genaue Zahlen.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/agents/implementation-validator.md:51
  Evidence: Abschnitt Token-Disziplin mit allen sieben geforderten Regeln; Diff enthält keine Löschung außer der doppelten Regelzeile 8; Pflichtbezeichner erhalten; Generat per sync_cloud_agents --check synchron.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: .claude/agents/implementation-validator.md:12
  Evidence: Generat gleich Quelle bis auf erzeugte Kopfzeile.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: .claude-plugin/plugin.json:3
  Evidence: AC-3 ist Memory-Termin nach 3 Issues, noch nicht fällig; Werkzeug vorhanden, Version 4.48.35, CHANGELOG-Eintrag mit Hinweis auf Nachmessung.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: CHANGELOG.md:10
  Evidence: Eintrag 4.48.35 nennt Nachmessung.
  Status: CONFIRMED

Hinweis F001 (MEDIUM, nicht blockierend, Code reference: scripts/pruefer_report.py:112): ein blockierender Gesamtlauf > 300 s zählt als Pause und kann die AC-3-Zielgröße (Neuaufbau < 5 %) verzerren; bei der Nachmessung den Befund getrennt ausweisen.

## Verdict
VERDICT: VERIFIED
Tests: Gesamtlauf 5115 passed, 7 failed (Lastflakes, einzeln alle grün), 7 übersprungen; neue Tests 4 passed.

## Geprüfte Dateien

- sha256:42c70ecbc4122d0fa2054d4d187cec6898c1b859985e7826dc6ee77aff2d040e  .claude-plugin/plugin.json
- sha256:837cc870abe4515e3eb6ec2d4ccd536b0de2994412d8b15d91c2bb474b1f41f4  .claude/agents/implementation-validator.md
- sha256:be23feb165de20b2388d5c0af2b7f642abd5e949648de718af61247a50add22a  CHANGELOG.md
- sha256:81de5ce2b26033981d1416e41f8e6a2ac9b665bf8a3976f618c0f7d4fc3243b8  core/agents/implementation-validator.md
- sha256:66ccf7cccd17801b568718d9307a31f3f92f40c777f7ee5af3415a28a93b634a  scripts/pruefer_report.py
- sha256:e89b42e5c2593fec52d6bb5441323591c79208c4fb1930cb64bba2df95c887ff  tests/test_pruefer_report_871.py

## Prüfbasis

- base: ccf9386279fb2177a40f4a8fb772733aa9b68838
- blob:05cc37e55d82c1f7958cf1f3de63ecca5471d150  .claude-plugin/plugin.json
- blob:317be05197243d2e6f431c1e1b66917b1e628229  .claude/agents/implementation-validator.md
- blob:8046b637b42f4ebf71e3480f21f4538ab08e04ce  CHANGELOG.md
- blob:a0e230117bb3e8e2c5f809ae62b3b5a3f9c52aa4  core/agents/implementation-validator.md
- blob:f50b2d4bfd0b959559b20f27f90f0fd3b8f114f2  scripts/pruefer_report.py
- blob:ceb8096d91bf0e66c45eb899f2f706ad94a4f51f  tests/test_pruefer_report_871.py
- fp:396f943abbb16fb2a60fbaa0ffd6d27abc99847072cec2d8a920328cdf7bc051  .claude-plugin/plugin.json
- fp:2dfa74e3ff8271c189efaf0931c93ba5c6fd2108a14703c66d848553fd49155a  .claude/agents/implementation-validator.md
- fp:044e3bfaf0402d3ea61c8c4dc664ad3890045dcfe1ea78ef2147d54da476aced  CHANGELOG.md
- fp:2dfa74e3ff8271c189efaf0931c93ba5c6fd2108a14703c66d848553fd49155a  core/agents/implementation-validator.md
- fp:a6f82705b395bb3a00df2fb2b3a775800c405fc9080fe7df12fd8843ed85092e  scripts/pruefer_report.py
- fp:1a3c2726136650d94f548a3a0b8b524e5ceba7b9afa0af669e7cdaeec2d6fb63  tests/test_pruefer_report_871.py

## Geprüfte Dateien

- sha256:42c70ecbc4122d0fa2054d4d187cec6898c1b859985e7826dc6ee77aff2d040e  .claude-plugin/plugin.json
- sha256:5cc657fcb94c3bcb42ab0a1823f57b35d73a8aaf23b9d20b2e42cee13b2ef50d  .claude/agents/implementation-validator.md
- sha256:2cd64b7260d9c4de1894493b67e0090b20afd5ef502c7384dc7a558cbb67d409  CHANGELOG.md
- sha256:c094344142f9140538d0e49e01ae1ef04a839b69c5b23477f25c273f21a1e8f1  core/agents/implementation-validator.md
- sha256:66ccf7cccd17801b568718d9307a31f3f92f40c777f7ee5af3415a28a93b634a  scripts/pruefer_report.py
- sha256:e89b42e5c2593fec52d6bb5441323591c79208c4fb1930cb64bba2df95c887ff  tests/test_pruefer_report_871.py

## Prüfbasis

- base: ccf9386279fb2177a40f4a8fb772733aa9b68838
- blob:05cc37e55d82c1f7958cf1f3de63ecca5471d150  .claude-plugin/plugin.json
- blob:7ab1be80cd5c7f6c827e9ee299c97625c5b36973  .claude/agents/implementation-validator.md
- blob:a9357d9c8206c64d746f9ba210c83b1da8e6538c  CHANGELOG.md
- blob:919d153b811d97a51947bd831c0a835f5f0a4778  core/agents/implementation-validator.md
- blob:f50b2d4bfd0b959559b20f27f90f0fd3b8f114f2  scripts/pruefer_report.py
- blob:ceb8096d91bf0e66c45eb899f2f706ad94a4f51f  tests/test_pruefer_report_871.py
- fp:396f943abbb16fb2a60fbaa0ffd6d27abc99847072cec2d8a920328cdf7bc051  .claude-plugin/plugin.json
- fp:8b9c0e6fb511eba9da4dd9ac0cee05790b73af37ff1dabb284e33c60cf075fb7  .claude/agents/implementation-validator.md
- fp:3312a18434dc99b4c6dfbe4127670b34d721adddf0f412de9fb2b5133e5be466  CHANGELOG.md
- fp:8b9c0e6fb511eba9da4dd9ac0cee05790b73af37ff1dabb284e33c60cf075fb7  core/agents/implementation-validator.md
- fp:a6f82705b395bb3a00df2fb2b3a775800c405fc9080fe7df12fd8843ed85092e  scripts/pruefer_report.py
- fp:1a3c2726136650d94f548a3a0b8b524e5ceba7b9afa0af669e7cdaeec2d6fb63  tests/test_pruefer_report_871.py
