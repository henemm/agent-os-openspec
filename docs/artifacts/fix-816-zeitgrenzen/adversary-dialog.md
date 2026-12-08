# Adversary Dialog — fix-816-zeitgrenzen
Spec: docs/specs/fast/fix-816-zeitgrenzen.md
Datum: 2026-12-08 15:40

## Checkliste
- [x] **AC-1:** (PROVEN nach Fix, F001 behoben) GIVEN die `#461`-Tests unter Last WHEN der Fake-gh länger als 1 s zum Start braucht THEN registriert `start` trotzdem am Issue (Grenze 15 s); der Zeitlimit-Fall (Grenze 1 s, Stub 4 s) endet weiter mit Warnung und `pending`.
- [x] **AC-2:** (PROVEN) GIVEN ein blockierender Stub (Freigabedatei fehlt) WHEN `workflow.py start` (#490), `workflow.py phase` (#466, #461 PATCH) bzw. der SessionStart-Hook (#746) läuft THEN kehrt der Aufruf mit Exit 0 zurück, bevor der Stub freigegeben ist und bevor dessen Ergebnis vorliegt; nach der Freigabe kommt das Ergebnis an (Titel im Cache, Kommentar gepatcht, Stub-Aufruf protokolliert bzw. Folgeaufruf `agent list`).
- [x] **AC-3:** (PROVEN) GIVEN die Varianten-Explosion (#473) bzw. 150 KB Kommando (#617) WHEN der Hook prüft THEN bleibt seine CPU-Zeit unter 2,0 s (bei #617: Mehraufwand über dem Grundaufwand); Wanduhrzeit wird nicht mehr geprüft.
- [x] **AC-4:** (PROVEN) Gegenprobe: ein wartender Aufruf macht einen Schalter-Test rot, eine künstlich teure Prüfung einen CPU-Zeit-Test (einmalig vorgeführt, im Artefakt belegt).
- [x] **AC-5:** (PROVEN fuer -n 10 und Lauf 1+2; Lauf 3 bei Abgabe noch offen, Orchestrator wertet aus) Die betroffenen Dateien mit `-n 10` unter Last (≥ 16 Brenner) grün, wo vorher 11 rot waren; drei Volläufe `-n 4` mit je 10 zusätzlichen Brennern (`lastlauf.sh`, Last wie bei der Nachstellung ≥ 15) ohne roten Test, Lastwert protokolliert.

## Dialog

### Runde 1
**Adversary:** Diff gelesen (nur tests/ + Versions-Bump; `git diff --stat -- core/ hooks/ .github/` leer; kein Test geloescht, kein neues skip). Eigener Lauf der 6 Dateien `-n 4` bei Last 39: 137 passed, 1 skipped (vorbestehendes `/proc`-skipif, tests/test_herdr_sidebar_466.py:661). Frage an AC-1: Der Default wurde auf 15 s gesetzt — welche Tests uebergeben weiterhin ausdruecklich `timeout=1`, und laufen dort auch Nachhol-Wege (switch/phase) mit 1 s?
**Implementierer:** (nicht anwesend — Kontext-Isolation; Antwort aus Code und Artefakten)
Befund: `test_offline_startet_mit_warnung_pending_und_holt_bei_switch_und_phasenwechsel_nach` legt fuer ALLE drei Faelle (`ohne-gh`, `exit1`, `zeitlimit`) das Projekt mit `timeout=1` an (tests/test_issue_claim_461.py:753). Die Nachholung per `switch`/`phase` laeuft danach mit normal arbeitendem Fake-gh, aber weiter mit 1 s Grenze. Genau dieser Test war im RED-Lauf rot mit `[exit1] Registrierung nicht nachgeholt` (red-lastlauf.txt) — die Ursache ist durch die Aenderung nicht beseitigt.
Nachweis (deterministisch, Wegwerf-Kopie unter scratchpad/k2, Worktree unveraendert): Fake-gh schlaeft 1,3 s vor `main()` (= GIVEN von AC-1: Start dauert > 1 s). `pytest -n 4 tests/test_issue_claim_461.py`: **1 failed, 18 passed** — rot nur dieser Test: `[ohne-gh] Registrierung nicht nachgeholt: {... 'status': 'pending' ...}`. Alle anderen 461-Tests halten dank 15-s-Default.

### Runde 2
**Adversary:** Schaerfe der Schalter-Tests und CPU-Messung.
- Synchron wartende Varianten: (a) 466 mit realistischem Sync (`wait=True`, Standard-Timeout 2 s, also KUERZER als die Testgrenze 30 s) in Wegwerf-Kopie k3: Test rot (1 failed). Der Aufruf kehrt zwar vor der Freigabe zurueck, aber der Stub wurde abgeschossen -> die Nach-Freigabe-Pruefung faengt es. Gleiches Muster gilt per Code fuer 490 (`fetch_issue_title` timeout 8 s < 30 s: Titel kommt nie an -> `cached == "Kurzer Titel"` rot) und 461 (`_gh` timeout 15 s < 30 s: PATCH abgeschossen -> `_wait(patched)` rot); 746 (`_call(... timeout=120)` > 30 s) -> TimeoutExpired. Beide Teilaussagen (kehrt zurueck solange blockiert UND Ergebnis kommt danach an) sind also noetig und vorhanden.
- Stub-Leck: Freigabe wird in jedem Test im `finally` geschrieben (466:443, 490:201, 461:910, 746:886) -> Stubs enden binnen 50 ms, auch bei TimeoutExpired/Assertion. Nur bei hartem Kill des Testprozesses laeuft ein Stub bis 60 s und schreibt in sein tmp_path; kein Fremdeinfluss.
- CPU-Zeit: `RUSAGE_CHILDREN` zaehlt nur beendete, gewaitete Kinder des Worker-Prozesses; xdist-Worker sind getrennte Prozesse, Tests je Worker sequentiell. `_gate`/`_run` nutzen `subprocess.run` (gewartet). Fremd-Einfluss nur moeglich, wenn waehrend der Messung ein frueher geleaktes Kind gereapt wird (subprocess._cleanup) -> nur Ueberschaetzung (falsch rot), nie falsch gruen. Gegenprobe (b) zeigt, dass teure Rechnung im Hook erfasst wird.
- AC-5: Volllaeufe laufen noch (voll-last-1.txt bei 76 %); Lastwerte stehen nicht in den Lauf-Artefakten (lastlauf.sh schreibt `rc/load` nur auf stdout).
**Implementierer:** (nicht anwesend)

### Runde 3 (Nachpruefung nach Fix F001, zweite und letzte Adversary-Runde)
**Adversary:** Seit Runde 1 geaendert nur tests/test_issue_claim_461.py (SHA-Vergleich: die uebrigen fuenf Testdateien und lastlauf.sh unveraendert). Fix gelesen: `timeout=1 if case == "zeitlimit" else 15` (tests/test_issue_claim_461.py:757); im Zeitlimit-Fall wird nach den pending-Pruefungen `timeout_seconds: 1` in der Projekt-config auf 15 umgeschrieben, mit Assertion, dass das Ersetzen gegriffen hat (:774-778). `World.project()` Default 15 s (:474). Kein weiterer Aufrufer uebergibt `timeout=` an `project()`.
- Gegenprobe F001 wiederholt (Wegwerf-Kopie scratchpad/k4 = k2 + aktuelle Testdatei, Hook-Code identisch zum Worktree per cmp; Fake-gh schlaeft 1,3 s vor `main()`), `pytest -n 4 tests/test_issue_claim_461.py` bei Last 45-55: **19 passed, 0 failed** (vorher 1 failed). F001 behoben.
- Schaerfe Zeitlimit-Aussage: in k4 den Zeitlimit-Fall ebenfalls auf 15 s gesetzt -> **1 failed**: `[zeitlimit] Warnung fehlt` (Registrierung gelingt gegen den 4-s-Stub). Die 1-s-Grenze gegen den 4-s-Stub ist also weiter tragend; Warnung + pending werden nur durch das Zeitlimit erzeugt.
- Regressionen: `git diff -- tests/` geprueft; einzige neue Aenderung ist der Fix. Eigener Lauf der sechs Dateien im Worktree `-n 4` bei Last 55: 137 passed, 1 skipped (vorbestehendes `/proc`-skipif).
- F002/AC-5: voll-last-summary.txt enthaelt jetzt rc und Lastwerte. Lauf 1: rc=0, 4871 passed, 6 skipped, load_nach 41,3/34,3/26,0. Lauf 2: rc=0, 4871 passed, 6 skipped, load_nach 55,2/42,0/31,3. Lauf 3 lief bei Abgabe noch (ca. 28 %, bisher ohne F). Hinweis: `load_vor` wird direkt nach dem Start der Brenner gemessen (lastlauf.sh:7) und hinkt beim 1-min-Mittel nach; aussagekraeftig ist `load_nach` (>= 15 in beiden Laeufen). Der bekannte Wackel-Test #737 trat in Lauf 1/2 nicht auf.
**Implementierer:** (nicht anwesend)

## Befunde

Finding:
  ID: F001
  Severity: HIGH
  Category: edge_case
  Code reference: tests/test_issue_claim_461.py:753
  Description: `proj = world.project(f"proj-{case}", label="iMac", timeout=1)` gilt fuer alle drei Faelle und auch fuer die anschliessende Nachholung per switch/phase.
  Spec requirement: AC-1 — WHEN der Fake-gh laenger als 1 s zum Start braucht THEN registriert `start` trotzdem (Grenze 15 s); nur der Zeitlimit-Fall behaelt 1 s.
  Conflict: Die Nachholung (und die Faelle ohne-gh/exit1) laufen weiter mit 1 s; unter Last scheitert sie wie im RED-Lauf (`[exit1] Registrierung nicht nachgeholt`). Mit 1,3 s Startverzoegerung im Fake-gh reproduzierbar rot (1 failed, 18 passed).
  Status: RESOLVED (Runde 3: Gegenprobe mit 1,3 s Startverzoegerung 19 passed)
  Remediation: 1 s nur fuer den `zeitlimit`-Start setzen (z. B. `timeout=1 if case == "zeitlimit" else 15`) und vor der Nachholung `issue_claim.timeout_seconds` im Projekt auf 15 s anheben; Gegenprobe mit Startverzoegerung wiederholen.

Finding:
  ID: F002
  Severity: LOW
  Category: spec_violation
  Code reference: docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh:10
  Description: `echo "rc=$RC load_vor=$L0 load_nach=$L1"` geht nur auf stdout, nicht in die Ausgabedatei; green-lastlauf*.txt enthalten keinen Lastwert, die drei Volllaeufe sind noch nicht fertig.
  Spec requirement: AC-5 — drei Volllaeufe unter Last ohne roten Test, Lastwert protokolliert.
  Conflict: Beleg fuer AC-5 liegt noch nicht vollstaendig vor.
  Status: TEILWEISE RESOLVED (Summary mit rc/Last vorhanden; Lauf 1+2 gruen, Lauf 3 offen bei Abgabe)
  Remediation: Lastwerte und Ergebnis aller drei Laeufe in voll-last-summary.txt festhalten.

Confirmation:
  AC: AC-2
  Code reference: tests/test_herdr_sidebar_466.py:443
  Evidence: Freigabe im finally; vorher `not release.exists() and not done.exists()`, danach `done.exists()`; Sync-Gegenprobe (2 s und 120 s) rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_plan_issue_titel_490.py:201
  Evidence: vor Freigabe kein Titel im Cache, danach `cached == "Kurzer Titel"`; Sync mit 8-s-Timeout wuerde den Titel nie liefern.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_issue_claim_461.py:910
  Evidence: Fake-gh blockiert nur `edit_comment` (Protokoll vor Block, Body-Update danach); `not patched()` vor, `_wait(patched)` nach Freigabe.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: tests/test_plugin_refresh_746.py:886
  Evidence: `agent list`-Zaehler 0 vor Freigabe, >= 1 danach; marketplace-Timeout 120 s > Testgrenze 30 s -> Sync waere TimeoutExpired.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_config_edit_schutz_473.py:257
  Evidence: CPU-Differenz RUSAGE_CHILDREN um `_check` (subprocess.run, gewartet), Grenze 2,0 s unveraendert.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_mention_guard_617.py:360
  Evidence: CPU-Differenz, Grundaufwand abgezogen, Grenze 2,0 s; Gegenprobe (b) 6,8 s CPU -> rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: docs/artifacts/fix-816-zeitgrenzen/gegenprobe.txt:22
  Evidence: Lauf 1 (a) TimeoutExpired rot, Lauf 2 (b) 6,8 s CPU rot; eigene Zusatz-Gegenprobe 466 mit 2-s-Sync ebenfalls rot.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_issue_claim_461.py:757
  Evidence: 1 s nur im Zeitlimit-Start, sonst 15 s; Nachholung im Zeitlimit-Fall per Config-Umschreibung (:776) auf 15 s. Startverzoegerung 1,3 s -> 19 passed; Zeitlimit-Fall mit 15 s -> rot (Aussage scharf).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: tests/test_issue_claim_461.py:474
  Evidence: `World.project(..., timeout: float = 15)` als Default fuer alle uebrigen 461-Tests.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh:11
  Evidence: (Werte aus voll-last-summary.txt) Lauf 1 rc=0 (4871 passed) load_nach 41,33; Lauf 2 rc=0 (4871 passed) load_nach 55,23; -n 10-Lauf der Dateien gruen (green-lastlauf-6dateien.txt). Lauf 3 offen bei Abgabe.
  Status: CONFIRMED (Lauf 3 ausstehend)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
F001 behoben: Gegenprobe (Fake-gh 1,3 s Startverzoegerung) 19 passed statt 1 failed; Zeitlimit-Aussage (1 s gg. 4-s-Stub) bleibt scharf (mit 15 s rot).
Tests: 6 geaenderte Dateien 137 passed, 0 failed, 1 uebersprungen (vorbestehendes skipif); Volllaeufe unter Last 1+2: je 4871 passed, 0 failed, 6 uebersprungen
Edge cases: Startverzoegerung, Sync-Varianten, Stub-Leck, CPU-Messung geprueft, nichts gebrochen
Regressions: None found
Checklist: 5/5 points proven — Vorbehalt AC-5: Volllauf 3 lief bei Abgabe noch; endet er nicht mit rc=0 ohne roten Test, gilt AC-5 als nicht erfuellt.

## Geprüfte Dateien

- sha256:9692824ad6e924c9db93f429ae941de789400176259acbd3e2219d423caaa884  docs/artifacts/fix-816-zeitgrenzen/gegenprobe.txt
- sha256:a9025c94e99efa29a394043568dfe8a122649009d87f392583a1ee168c99f8df  docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh
- sha256:7a6e387ca0da5f13505344fb9ad4dc4b759bc7f6ac5bec062ef8e74a08b45871  tests/test_config_edit_schutz_473.py
- sha256:ac8a47be88c9de2b19052db2e294dd20d4fa565ecfcbe389c3736e41b50ec42e  tests/test_herdr_sidebar_466.py
- sha256:86759e969d088aa302d0c6212256d9867a96157db295f00ebb5ea040386ae8b6  tests/test_issue_claim_461.py
- sha256:dde9fcce08cf6b7576c9863d5678e7775722e12c03009ba3de7617a2337ce76c  tests/test_mention_guard_617.py
- sha256:880ea953b0c0ede1d255db5120e0fbf43e7ef09819556d7225c0f140e725e1d0  tests/test_plan_issue_titel_490.py
- sha256:a2273aa15c2b7dcd0b1524701aea6bd11f5aa3439e39b8d102c18470620663fd  tests/test_plugin_refresh_746.py

## Prüfbasis

- base: 58df16832721280554f0d2e0dadf99a5139dec71
- blob:a725b14b898292221276b1372a3194b14e358782  docs/artifacts/fix-816-zeitgrenzen/gegenprobe.txt
- blob:ec0527e3caa1b0700d5e790649c31f10cedcde81  docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh
- blob:c9406c14ff6941c24cfc5bf933c02fb044528984  tests/test_config_edit_schutz_473.py
- blob:6d24445a039a9d89738ca22adcd9ff815eba27ce  tests/test_herdr_sidebar_466.py
- blob:3caaa9ea40ac0a671faa00b6772a335113a4ccdd  tests/test_issue_claim_461.py
- blob:89d6ba5d2f9785a88506c3374fb4b7d06df9677f  tests/test_mention_guard_617.py
- blob:e52711fcd5f3aa1d9332aef89991c5c0546585c7  tests/test_plan_issue_titel_490.py
- blob:3e4a05e2575464193cc645ea3bb566b008abde05  tests/test_plugin_refresh_746.py
- fp:c28abba010004e853c04393b95a08095bedcddd0183044f4817b4c2b6e875392  docs/artifacts/fix-816-zeitgrenzen/gegenprobe.txt
- fp:3beb7c63cf34cc0c41975854a25241703b7b24b36c9f44a465dbcdd5952620ac  docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh
- fp:a16442b1f342ffacc88c7190a6692c284e5ee87b32e757d6f42a482f831f5321  tests/test_config_edit_schutz_473.py
- fp:5eb3059b38390a32b845c196b2cbbadb8bf81459b16c5a3499068af01cef0a9d  tests/test_herdr_sidebar_466.py
- fp:339a255cca5d4c89a3f3b996be1adc11fe28576d0580f60a688e93a22b24eb47  tests/test_issue_claim_461.py
- fp:beada8a0ac9c78324a6dfa2878140f29a2ebf21013b7300b1e8f3a2c4fb6ebbc  tests/test_mention_guard_617.py
- fp:e7f7c893cdfc4df05c172db40deb6735755e071934ce03a2aace41f86373d75e  tests/test_plan_issue_titel_490.py
- fp:9606d2feeeb2d62f7483f2117ec41c044892aeb24cb47d9f36487c612fd792b5  tests/test_plugin_refresh_746.py

## Geprüfte Dateien

- sha256:9692824ad6e924c9db93f429ae941de789400176259acbd3e2219d423caaa884  docs/artifacts/fix-816-zeitgrenzen/gegenprobe.txt
- sha256:a9025c94e99efa29a394043568dfe8a122649009d87f392583a1ee168c99f8df  docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh
- sha256:7a6e387ca0da5f13505344fb9ad4dc4b759bc7f6ac5bec062ef8e74a08b45871  tests/test_config_edit_schutz_473.py
- sha256:ac8a47be88c9de2b19052db2e294dd20d4fa565ecfcbe389c3736e41b50ec42e  tests/test_herdr_sidebar_466.py
- sha256:86759e969d088aa302d0c6212256d9867a96157db295f00ebb5ea040386ae8b6  tests/test_issue_claim_461.py
- sha256:dde9fcce08cf6b7576c9863d5678e7775722e12c03009ba3de7617a2337ce76c  tests/test_mention_guard_617.py
- sha256:880ea953b0c0ede1d255db5120e0fbf43e7ef09819556d7225c0f140e725e1d0  tests/test_plan_issue_titel_490.py
- sha256:a2273aa15c2b7dcd0b1524701aea6bd11f5aa3439e39b8d102c18470620663fd  tests/test_plugin_refresh_746.py

## Prüfbasis

- base: 58df16832721280554f0d2e0dadf99a5139dec71
- blob:a725b14b898292221276b1372a3194b14e358782  docs/artifacts/fix-816-zeitgrenzen/gegenprobe.txt
- blob:ec0527e3caa1b0700d5e790649c31f10cedcde81  docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh
- blob:c9406c14ff6941c24cfc5bf933c02fb044528984  tests/test_config_edit_schutz_473.py
- blob:6d24445a039a9d89738ca22adcd9ff815eba27ce  tests/test_herdr_sidebar_466.py
- blob:3caaa9ea40ac0a671faa00b6772a335113a4ccdd  tests/test_issue_claim_461.py
- blob:89d6ba5d2f9785a88506c3374fb4b7d06df9677f  tests/test_mention_guard_617.py
- blob:e52711fcd5f3aa1d9332aef89991c5c0546585c7  tests/test_plan_issue_titel_490.py
- blob:3e4a05e2575464193cc645ea3bb566b008abde05  tests/test_plugin_refresh_746.py
- fp:c28abba010004e853c04393b95a08095bedcddd0183044f4817b4c2b6e875392  docs/artifacts/fix-816-zeitgrenzen/gegenprobe.txt
- fp:3beb7c63cf34cc0c41975854a25241703b7b24b36c9f44a465dbcdd5952620ac  docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh
- fp:a16442b1f342ffacc88c7190a6692c284e5ee87b32e757d6f42a482f831f5321  tests/test_config_edit_schutz_473.py
- fp:5eb3059b38390a32b845c196b2cbbadb8bf81459b16c5a3499068af01cef0a9d  tests/test_herdr_sidebar_466.py
- fp:339a255cca5d4c89a3f3b996be1adc11fe28576d0580f60a688e93a22b24eb47  tests/test_issue_claim_461.py
- fp:beada8a0ac9c78324a6dfa2878140f29a2ebf21013b7300b1e8f3a2c4fb6ebbc  tests/test_mention_guard_617.py
- fp:e7f7c893cdfc4df05c172db40deb6735755e071934ce03a2aace41f86373d75e  tests/test_plan_issue_titel_490.py
- fp:9606d2feeeb2d62f7483f2117ec41c044892aeb24cb47d9f36487c612fd792b5  tests/test_plugin_refresh_746.py

## Geprüfte Dateien

- sha256:9692824ad6e924c9db93f429ae941de789400176259acbd3e2219d423caaa884  docs/artifacts/fix-816-zeitgrenzen/gegenprobe.txt
- sha256:a9025c94e99efa29a394043568dfe8a122649009d87f392583a1ee168c99f8df  docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh
- sha256:7a6e387ca0da5f13505344fb9ad4dc4b759bc7f6ac5bec062ef8e74a08b45871  tests/test_config_edit_schutz_473.py
- sha256:ac8a47be88c9de2b19052db2e294dd20d4fa565ecfcbe389c3736e41b50ec42e  tests/test_herdr_sidebar_466.py
- sha256:86759e969d088aa302d0c6212256d9867a96157db295f00ebb5ea040386ae8b6  tests/test_issue_claim_461.py
- sha256:dde9fcce08cf6b7576c9863d5678e7775722e12c03009ba3de7617a2337ce76c  tests/test_mention_guard_617.py
- sha256:880ea953b0c0ede1d255db5120e0fbf43e7ef09819556d7225c0f140e725e1d0  tests/test_plan_issue_titel_490.py
- sha256:a2273aa15c2b7dcd0b1524701aea6bd11f5aa3439e39b8d102c18470620663fd  tests/test_plugin_refresh_746.py

## Prüfbasis

- base: 58df16832721280554f0d2e0dadf99a5139dec71
- blob:a725b14b898292221276b1372a3194b14e358782  docs/artifacts/fix-816-zeitgrenzen/gegenprobe.txt
- blob:ec0527e3caa1b0700d5e790649c31f10cedcde81  docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh
- blob:c9406c14ff6941c24cfc5bf933c02fb044528984  tests/test_config_edit_schutz_473.py
- blob:6d24445a039a9d89738ca22adcd9ff815eba27ce  tests/test_herdr_sidebar_466.py
- blob:3caaa9ea40ac0a671faa00b6772a335113a4ccdd  tests/test_issue_claim_461.py
- blob:89d6ba5d2f9785a88506c3374fb4b7d06df9677f  tests/test_mention_guard_617.py
- blob:e52711fcd5f3aa1d9332aef89991c5c0546585c7  tests/test_plan_issue_titel_490.py
- blob:3e4a05e2575464193cc645ea3bb566b008abde05  tests/test_plugin_refresh_746.py
- fp:c28abba010004e853c04393b95a08095bedcddd0183044f4817b4c2b6e875392  docs/artifacts/fix-816-zeitgrenzen/gegenprobe.txt
- fp:3beb7c63cf34cc0c41975854a25241703b7b24b36c9f44a465dbcdd5952620ac  docs/artifacts/fix-816-zeitgrenzen/lastlauf.sh
- fp:a16442b1f342ffacc88c7190a6692c284e5ee87b32e757d6f42a482f831f5321  tests/test_config_edit_schutz_473.py
- fp:5eb3059b38390a32b845c196b2cbbadb8bf81459b16c5a3499068af01cef0a9d  tests/test_herdr_sidebar_466.py
- fp:339a255cca5d4c89a3f3b996be1adc11fe28576d0580f60a688e93a22b24eb47  tests/test_issue_claim_461.py
- fp:beada8a0ac9c78324a6dfa2878140f29a2ebf21013b7300b1e8f3a2c4fb6ebbc  tests/test_mention_guard_617.py
- fp:e7f7c893cdfc4df05c172db40deb6735755e071934ce03a2aace41f86373d75e  tests/test_plan_issue_titel_490.py
- fp:9606d2feeeb2d62f7483f2117ec41c044892aeb24cb47d9f36487c612fd792b5  tests/test_plugin_refresh_746.py
