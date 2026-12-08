# Mini-Spec: fix-816-zeitgrenzen — lastempfindliche Zeitgrenzen-Tests robust machen

Issue: #816 (Folge aus #605, Epic #734). Muster: #818 (`test_plan_pane_lifecycle_496.py`).

## Nachstellung (2026-12-08, MacBook Pro, 10 Kerne)

- Volllauf `-n 4`, Last 16 → 19 (10 `yes`-Brenner): 1 rot (`test_mention_guard_617` Laufzeit, 4,2 s gegen 0,4 s Grundaufwand).
- Betroffene Dateien `-n 10` (wie Lauf 2 aus #605), Last 17 → 36: **11 rot**, alle an Zeitgrenzen:
  - `test_issue_claim_461.py` (7): „gh Zeitlimit 1s“ — die Test-Config gibt dem Fake-gh (Python-Skript) 1 s; unter Last dauert schon sein Start länger, die Registrierung bleibt `pending`, Folgeprüfungen schlagen fehl.
  - `test_plan_issue_titel_490.py::test_start_fetches_detached`: `start dauerte 5.21s` (< 2,0 s gefordert, Stub schläft 3 s) — Wanduhr misst den langsamen Programmstart, nicht das Warten.
  - `test_herdr_sidebar_466.py::test_hanging_binary_does_not_block`: 2,29 s (< 2,0 s gefordert).
  - `test_config_edit_schutz_473.py::test_app_config_multiedit_variant_blowup_blocked_fast`: 2,9 / 3,7 s (< 2 s gefordert).
  - `test_mention_guard_617.py::test_laufzeit_150kb_unter_2s_und_ueber_200kb_frei`: 7,6 s gegen 0,6 s Grundaufwand.
- Nicht nachgestellt (2 Lastläufe grün): die `TimeoutExpired`-Fälle aus #605 in `_582`, `_585`, `_739`, `_514`, `_743`. Sie bleiben unverändert; die Abnahmeläufe prüfen sie mit.

## Was ändert sich (nur Testcode, kein App-Code)

1. **Fake-gh-Grenze (#461):** `World.project()` setzt `timeout_seconds` standardmäßig großzügig (15 s). Der Zeitlimit-Fall übergibt weiter ausdrücklich `timeout=1` gegen einen Stub, der 4 s schläft — die Aussage „Zeitlimit greift, Start läuft mit Warnung weiter“ bleibt.
2. **„Wartet nicht“-Prüfungen per Freigabe-Schalter statt Wanduhr** (#490 `test_start_fetches_detached`, #466 `test_hanging_binary_does_not_block`, #461 `test_phasenwechsel_aktualisiert_per_patch_abgekoppelt`, #746 `test_hook_session_start_throttled`): Der Stub blockiert, bis der Test eine Freigabedatei anlegt (Sicherheitsobergrenze 60 s). Bewiesen wird:
   - der Aufruf kehrt zurück, **solange der Stub noch blockiert** (Freigabe fehlt, Ergebnis des Stubs liegt noch nicht vor) — also ohne zu warten, unabhängig von der Rechnerlast;
   - **nach** der Freigabe kommt das Ergebnis des Stubs doch an (Cache-Titel, PATCH am Kommentar, Folgeaufruf bzw. Abschlussvermerk) — der Stub wurde nicht abgeschossen, die Arbeit läuft wirklich losgelöst weiter.
   Ein Aufruf, der wartet, liefe gegen die Testgrenze (`TimeoutExpired`) und wäre rot.
3. **Laufzeitprüfungen per Rechenzeit statt Wanduhr** (#473 Varianten-Explosion, #617 150 KB): gemessen wird die CPU-Zeit des Hook-Prozesses (`resource.getrusage(RUSAGE_CHILDREN)`, Nutzer + System, Differenz um den Aufruf). Die Grenzen bleiben (2,0 s bzw. 2,0 s Mehraufwand über dem Grundaufwand); die Aussage „keine exponentielle Explosion / 150 KB bleiben billig“ hängt am Rechenaufwand, nicht an der Wartezeit auf einen freien Kern.

## Was darf sich nicht ändern

- Kein App-Code, keine Hook-Datei, keine Gate-Config.
- Jeder geänderte Test prüft weiter dieselbe Aussage; kein Test wird gelöscht, übersprungen oder als „langsam“ ausgeklammert.
- Die Versions-Testfunktionen in `test_feat_739_uebergabe_datei.py` und `test_handoff_workspace_743.py` gehören #817 (abgesprochen) und werden nicht angefasst.

## Gegenprobe (Aussage bleibt scharf)

- Schalter-Tests: mit einem absichtlich wartenden Aufruf (Stub ohne Freigabe, Bridge synchron) wird der Test rot — einmalig vorgeführt, Beleg im Artefakt.
- CPU-Zeit-Tests: eine künstlich teure Prüfung (Schleife im Hook-Prozess) überschreitet die Grenze — einmalig vorgeführt.

## Scope

Nur Testcode in sechs Dateien (`test_issue_claim_461.py`, `test_plan_issue_titel_490.py`, `test_herdr_sidebar_466.py`,
`test_plugin_refresh_746.py`, `test_config_edit_schutz_473.py`, `test_mention_guard_617.py`), dazu `CHANGELOG.md` und
`.claude-plugin/plugin.json` (Patch-Version). Kein Hook-, Gate-, CI- oder Befehlscode.

## Acceptance Criteria

- **AC-1:** GIVEN die `#461`-Tests unter Last WHEN der Fake-gh länger als 1 s zum Start braucht THEN registriert `start` trotzdem am Issue (Grenze 15 s); der Zeitlimit-Fall (Grenze 1 s, Stub 4 s) endet weiter mit Warnung und `pending`.
- **AC-2:** GIVEN ein blockierender Stub (Freigabedatei fehlt) WHEN `workflow.py start` (#490), `workflow.py phase` (#466, #461 PATCH) bzw. der SessionStart-Hook (#746) läuft THEN kehrt der Aufruf mit Exit 0 zurück, bevor der Stub freigegeben ist und bevor dessen Ergebnis vorliegt; nach der Freigabe kommt das Ergebnis an (Titel im Cache, Kommentar gepatcht, Stub-Aufruf protokolliert bzw. Folgeaufruf `agent list`).
- **AC-3:** GIVEN die Varianten-Explosion (#473) bzw. 150 KB Kommando (#617) WHEN der Hook prüft THEN bleibt seine CPU-Zeit unter 2,0 s (bei #617: Mehraufwand über dem Grundaufwand); Wanduhrzeit wird nicht mehr geprüft.
- **AC-4:** Gegenprobe: ein wartender Aufruf macht einen Schalter-Test rot, eine künstlich teure Prüfung einen CPU-Zeit-Test (einmalig vorgeführt, im Artefakt belegt).
- **AC-5:** Die betroffenen Dateien mit `-n 10` unter Last (≥ 16 Brenner) grün, wo vorher 11 rot waren; drei Volläufe `-n 4` mit je 10 zusätzlichen Brennern (`lastlauf.sh`, Last wie bei der Nachstellung ≥ 15) ohne roten Test, Lastwert protokolliert.

## Test Plan

- RED: Nachstellungslauf `-n 10` unter Last mit 11 roten Tests (Ausgabe als Artefakt).
- GREEN: derselbe Lauf grün; drei Volläufe `-n 4` unter Last; CI grün.
- Gegenprobe gemäß AC-4.

## Definition of Done

- AC-1 bis AC-5 erfüllt, CI grün, Patch-Version veröffentlicht, #816 geschlossen mit Messprotokoll als Kommentar.
