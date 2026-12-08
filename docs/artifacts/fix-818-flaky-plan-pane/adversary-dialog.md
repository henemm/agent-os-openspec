# Adversary Dialog — fix-818-flaky-plan-pane
Spec: docs/specs/fast/fix-818-flaky-plan-pane.md
Datum: 2026-12-08 14:01

## Checkliste
- [x] **AC-1:** In `herdr_bridge.py` werden die beiden Zeitgrenzen von `run_plan_pane_close` zu Modulkonstanten `PP_CLOSE_LIST_TIMEOUT_S = 0.4` und `PP_CLOSE_OWNS_TIMEOUT_S = 0.3` (neben `PP_CLOSE_BUDGET_S`). Werte und Verhalten bleiben gleich.
- [x] **AC-2:** `Case.session_end` startet plan-pane-close über einen kleinen Starter, der `herdr_bridge` importiert, für Funktionstests die drei Zeitgrenzen großzügig setzt (Budget 30 s) und `run_plan_pane_close()` aufruft. Stdin, Umgebung, Exit-Code und Ausgaben wie beim Hook.
- [x] **AC-3:** Der Zeitbudget-Fall (`close-hang`) läuft mit den echten Grenzen. Ob Herdr aufgerufen wurde, belegt ein Aufrufprotokoll des Starters (vor dem Start des Stubs geschrieben), nicht mehr das Protokoll des Stubs. Die Dauer misst der Starter um `run_plan_pane_close()` selbst (Grenze 1,25 s wie bisher), ohne den Interpreterstart.
- [x] **AC-4:** Nachweis: Mit derselben künstlichen Stub-Startverzögerung (0,5 s) ist die ganze Datei grün; ohne Verzögerung ebenfalls; die volle Suite ist grün. (Volle Suite: separat in 8d, nicht Teil dieser Prüfung.)
- [x] **AC-5:** CHANGELOG und Version (Patch) angehoben.

## Dialog

### Runde 1
**Adversary:** Diff gegen Spec gelesen. Produktionsänderung nur zwei Konstanten und deren Einsatz; Werte 0.4/0.3 identisch zu den alten Literalen, `min(PP_CLOSE_OWNS_TIMEOUT_S, left - 0.05)` entspricht `min(0.3, left - 0.05)`. Starter mit Hook-Einstieg verglichen: der `__main__`-Block von herdr_bridge.py (Zeile 1802 bis 1817) ruft `run_plan_pane_close()` in `try/except BaseException: pass` und endet mit `sys.exit(0)`; der Starter tut dasselbe. `_pp_list`/`_pp_owns_pane` rufen `_pp_quick` über den Modul-Namensraum, das Ersetzen `hb._pp_quick = logged_quick` greift also; das Protokoll wird vor `quick(...)` (Popen) geschrieben. Stdin wird vom Starter nicht vorab gelesen; Umgebung und cwd werden unverändert übergeben. Eigene Testläufe: Datei ohne Verzögerung 18 passed (26,3 s, `adversary-plain.txt`); Wegwerfkopie `tests/_adv_tmp_test.py` per vorgegebenem sed mit 0,5 s Stub-Verzögerung (diff geprüft: genau eine Zeile `time.sleep(0.5)` vor `log = ...`) 18 passed (140 s, `adversary-delayed.txt`). RED-Beleg `red-repro.txt`: 5 failed ohne Fix.
**Implementierer:** Belege green-targeted.txt 18 passed, green-delayed.txt 18 passed, red-repro.txt 5 failed.

### Runde 2
**Adversary:** Gezielte Gegenproben (Mutanten gegen eine Kopie von core/hooks, Testmodul per monkeypatch auf die Kopie umgelenkt; `adversary-mutants.txt`):
1. `PP_CLOSE_LIST_TIMEOUT_S = 5.0`: close-hang schlägt fehl („zu langsam … 5.01s"). Die echte Grenze im close-hang wirkt.
2. `import config_loader` in `run_plan_pane_close` bzw. `import workflow` auf Modulebene: close-imports schlägt fehl (Kontrolle bzw. Traceback). Die Import-Probe fängt es weiterhin.
3. `pane close` entfernt: close-imports-Kontrolle schlägt fehl.
4. Modulmengen der Import-Probe mit und ohne `sys.setprofile`-Haken verglichen (gleicher runpy-Einstieg): byte-identisch (92 Module). Der Haken importiert nichts, schaltet sich beim ersten `run_plan_pane_close`-Aufruf ab und ändert nur Globals des runpy-Namensraums; die Probe beweist also dasselbe wie vorher. Dass er greift, belegt die Kontrolle `closed()==["pp-own"]` unter 0,5 s Verzögerung.
5. Zu enge Produktionsgrenzen: `PP_CLOSE_OWNS_TIMEOUT_S = 0.001`, `PP_CLOSE_LIST_TIMEOUT_S = 0.001`, `PP_CLOSE_BUDGET_S = 0.01`: `closes_only_own_pane` und der AC-10-Test bleiben GRÜN (6/6 Mutanten überleben). Mit diesen Werten würde plan-pane-close in Produktion nie ein Pane schließen. Vor #818 hätten die Funktionstests das gefangen. Siehe F001.
6. Starter verschluckt auch Import-Fehler von herdr_bridge (`except BaseException` um den Import); der echte Hook-Einstieg würde dann mit Exit 1 und Traceback enden. Abgefangen bleibt das über close-imports (`returncode == 0` beim echten Einstieg) und die positiven Kontrollen. Siehe F002 (LOW).
**Implementierer:** keine Gegenrede (Prüfung ohne Implementierer-Kontext).

## Findings

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: tests/test_plan_pane_lifecycle_496.py:256
  Description: Für alle Funktionstests setzt der Starter Budget und beide Zeitgrenzen auf 30 s; close-imports tut dasselbe per setprofile-Haken. close-hang prüft nur die Obergrenze. Keine Prüfung mehr, dass die echten Grenzen für den Erfolgsweg ausreichen. Nachgewiesen: Mutanten mit LIST=0.001, OWNS=0.001 bzw. BUDGET=0.01 überleben.
  Spec requirement: AC-1 — Werte und Verhalten bleiben gleich; „Was darf sich nicht ändern": Zeitgrenzen in Produktion.
  Conflict: Kein Spec-Verstoß (AC-2 fordert großzügige Grenzen ausdrücklich), aber eine künftige Regression, die die Produktionsgrenzen zu eng setzt, bliebe unbemerkt.
  Remediation: Billiger Wächtertest, der die Produktionswerte festhält (`PP_CLOSE_LIST_TIMEOUT_S == 0.4`, `PP_CLOSE_OWNS_TIMEOUT_S == 0.3`, `PP_CLOSE_BUDGET_S == 1.0`, per Import von herdr_bridge).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_plan_pane_lifecycle_496.py:271
  Description: Der Starter fängt BaseException auch um `import herdr_bridge`; ein Import-/Syntaxfehler ergäbe im Starter Exit 0 ohne Ausgabe, beim echten Hook Exit 1 mit Traceback.
  Spec requirement: AC-2 — Exit-Code und Ausgaben wie beim Hook.
  Conflict: Abweichung nur im Importfehlerfall; abgedeckt durch close-imports (echter runpy-Einstieg, `returncode == 0`) und positive Kontrollen, daher nicht maskiert.
  Remediation: Import außerhalb des try ziehen (optional).

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:1733
  Evidence: `PP_CLOSE_LIST_TIMEOUT_S = 0.4`, `PP_CLOSE_OWNS_TIMEOUT_S = 0.3` neben `PP_CLOSE_BUDGET_S` (1732); eingesetzt in Zeile 1754 und 1762, semantisch identisch zum alten Literal.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_plan_pane_lifecycle_496.py:375
  Evidence: session_end startet den Starter (Zeile 383) mit gleichem Payload, gleicher Umgebung, gleichem cwd; Starter (248 bis 274) importiert herdr_bridge, setzt bei `generous` 30/30/30 s, ruft run_plan_pane_close(), Exit 0 wie der `__main__`-Block (herdr_bridge.py:1802 bis 1817). 18/18 grün mit und ohne Verzögerung.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_plan_pane_lifecycle_496.py:735
  Evidence: `real_limits=True`, Beleg über `starter_calls()` (Protokoll in logged_quick, Zeile 261, vor Popen), Dauer aus `close.time` (Messung Zeile 267 um run_plan_pane_close), Grenze 1,25 s (742). Mutant LIST=5.0 fällt mit 5,01 s durch.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: tests/test_plan_pane_lifecycle_496.py:750
  Evidence: Eigene Läufe: ohne Verzögerung 18 passed, mit 0,5 s Stub-Verzögerung 18 passed (adversary-plain.txt, adversary-delayed.txt); RED vorher 5 failed (red-repro.txt). close-imports weiter über runpy, Modulmengen mit/ohne Haken identisch. Volle Suite laut Auftrag separat in 8d.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: CHANGELOG.md:10
  Evidence: `## [4.48.6] - 2026-12-08` mit Eintrag #818; plugin.json:3 `"version": "4.48.6"`, CLAUDE.md:5 `**Version**: 4.48.6`.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 18 passed, 0 failed, 0 übersprungen (Datei, ohne und mit 0,5 s Stub-Verzögerung); volle Suite folgt in 8d
Edge cases: geprüft; F001 (MEDIUM, Abdeckungslücke für zu enge Produktionsgrenzen, empfohlener Wächtertest) und F002 (LOW), kein Spec-Verstoß
Regressions: keine im Produktionscode
Checklist: 5/5 points proven

## Geprüfte Dateien

- sha256:243d67e4502e2a1533eac3d6d66575d335a615ce617154a25db73807ac95cc87  CHANGELOG.md
- sha256:703fbcf36910aad3c84b1369aa55230bc2e8d9c4d1e37362561b21e384c15a39  core/hooks/herdr_bridge.py
- sha256:b266d87b39aab2029bf1a676756bbc939ce68b641f079a5ffea84df1263d5ecf  tests/test_plan_pane_lifecycle_496.py

## Prüfbasis

- base: db8f1355807ef59a42d9cc431ed4ef780d029e8d
- blob:8d3dcf0da680f48db0bf2ce6cf58764de27ef9c5  CHANGELOG.md
- blob:f9d4a6a7474449f8b9880e1c65e0c374259208c5  core/hooks/herdr_bridge.py
- blob:579f3aeacb2029fa4bf398d4e917d7d4884785ac  tests/test_plan_pane_lifecycle_496.py
- fp:d5b92912bbfa93c07a58ea4562bbc1d80b93a44e584f54b10950cc53cc242178  CHANGELOG.md
- fp:9ae30a6f5aa21318655e7c0494d34c9bdeafe914b53110a3cc39dc92cd21c2d4  core/hooks/herdr_bridge.py
- fp:cd0e97afb6f5977cefbc3cd7c9effef0a1a6c07b7b50c0a2331ab2e6b7e07a68  tests/test_plan_pane_lifecycle_496.py

## Geprüfte Dateien

- sha256:243d67e4502e2a1533eac3d6d66575d335a615ce617154a25db73807ac95cc87  CHANGELOG.md
- sha256:703fbcf36910aad3c84b1369aa55230bc2e8d9c4d1e37362561b21e384c15a39  core/hooks/herdr_bridge.py
- sha256:d92cb7a9c7cf1d46729df1cea5a6a552b9bbef8bc1e66b6b177aeb9e1a38de25  tests/test_plan_pane_lifecycle_496.py

## Prüfbasis

- base: db8f1355807ef59a42d9cc431ed4ef780d029e8d
- blob:8d3dcf0da680f48db0bf2ce6cf58764de27ef9c5  CHANGELOG.md
- blob:f9d4a6a7474449f8b9880e1c65e0c374259208c5  core/hooks/herdr_bridge.py
- blob:1bcbfb129506dca166b0f08960af9b2dbdc38c0e  tests/test_plan_pane_lifecycle_496.py
- fp:d5b92912bbfa93c07a58ea4562bbc1d80b93a44e584f54b10950cc53cc242178  CHANGELOG.md
- fp:9ae30a6f5aa21318655e7c0494d34c9bdeafe914b53110a3cc39dc92cd21c2d4  core/hooks/herdr_bridge.py
- fp:3c2714568844f532a81d6cb1f6402718debd756067f25cd986ce239f300e424e  tests/test_plan_pane_lifecycle_496.py

## Geprüfte Dateien

- sha256:243d67e4502e2a1533eac3d6d66575d335a615ce617154a25db73807ac95cc87  CHANGELOG.md
- sha256:703fbcf36910aad3c84b1369aa55230bc2e8d9c4d1e37362561b21e384c15a39  core/hooks/herdr_bridge.py
- sha256:d92cb7a9c7cf1d46729df1cea5a6a552b9bbef8bc1e66b6b177aeb9e1a38de25  tests/test_plan_pane_lifecycle_496.py

## Prüfbasis

- base: db8f1355807ef59a42d9cc431ed4ef780d029e8d
- blob:8d3dcf0da680f48db0bf2ce6cf58764de27ef9c5  CHANGELOG.md
- blob:f9d4a6a7474449f8b9880e1c65e0c374259208c5  core/hooks/herdr_bridge.py
- blob:1bcbfb129506dca166b0f08960af9b2dbdc38c0e  tests/test_plan_pane_lifecycle_496.py
- fp:d5b92912bbfa93c07a58ea4562bbc1d80b93a44e584f54b10950cc53cc242178  CHANGELOG.md
- fp:9ae30a6f5aa21318655e7c0494d34c9bdeafe914b53110a3cc39dc92cd21c2d4  core/hooks/herdr_bridge.py
- fp:3c2714568844f532a81d6cb1f6402718debd756067f25cd986ce239f300e424e  tests/test_plan_pane_lifecycle_496.py

## Geprüfte Dateien

- sha256:761dc17998a286b6918751a9105927298ec4c636bec1392519d671cce8650248  CHANGELOG.md
- sha256:703fbcf36910aad3c84b1369aa55230bc2e8d9c4d1e37362561b21e384c15a39  core/hooks/herdr_bridge.py
- sha256:d92cb7a9c7cf1d46729df1cea5a6a552b9bbef8bc1e66b6b177aeb9e1a38de25  tests/test_plan_pane_lifecycle_496.py

## Prüfbasis

- base: 4535e90c71078c1f14da2d4a03c50f3fc3f8a8f6
- blob:107fc079c3fdeeb03b2b054949e4ed627b363461  CHANGELOG.md
- blob:f9d4a6a7474449f8b9880e1c65e0c374259208c5  core/hooks/herdr_bridge.py
- blob:1bcbfb129506dca166b0f08960af9b2dbdc38c0e  tests/test_plan_pane_lifecycle_496.py
- fp:7b633047857bfdf0fd5c0926b0fc742328373dca32b530409bfa15c53c070cb1  CHANGELOG.md
- fp:9ae30a6f5aa21318655e7c0494d34c9bdeafe914b53110a3cc39dc92cd21c2d4  core/hooks/herdr_bridge.py
- fp:3c2714568844f532a81d6cb1f6402718debd756067f25cd986ce239f300e424e  tests/test_plan_pane_lifecycle_496.py
