# Adversary Dialog — fix-768-waitid-macos
Spec: docs/specs/fast/fix-768-waitid-macos.md
Datum: 2026-12-07 19:26

## Checkliste
- [x] **P1:** Ohne `os.waitid` und mit `select.kqueue` wartet `_leader_exited` ohne zu reapen; `run_and_capture` liefert grünen und roten Exit-Code korrekt (kein Exit 0 durch ECHILD)
- [x] **P2:** Timeout beendet im Rückfall die ganze Prozessgruppe (auch SIGTERM-ignorierende Hintergrundkinder)
- [x] **P3:** kqueue: Ereignis (auch EV_ERROR/ESRCH) → beendet; leere Antwort → läuft noch; OSError → beendet; kqueue wird geschlossen
- [x] **P4:** Weder waitid noch kqueue → RuntimeError, kein stiller Fehlschluss
- [x] **P5:** Mit `os.waitid` (Linux, Python ≥ 3.13) unveränderter Weg
- [x] **P6:** Echter Mac-Nachweis: iMac Python 3.12 (ohne waitid) — betroffene Testdateien grün (docs/artifacts/fix-768-waitid-macos/imac-nachweis.txt)
- [x] **P7:** test_bash_gate_erkennung_299 Kontroll-Rebase unabhängig von globalem `rebase.autoStash=true`

## Dialog

### Runde 1
**Adversary:** Zweifel an P1/P3: Meldet echtes macOS-kqueue bei einem Zombie (beendet, nicht abgeholt) wirklich ein Ereignis, oder haengt es bis zur Frist (dann Timeout statt Exit-Code)? Holt kqueue den Prozess ab (dann ECHILD in proc.wait() -> Exit 0, roter Lauf wird gruen)? Wird kqueue bei Fehlern geschlossen (fd-Leck in der _kill_group-Schleife)? Was bei timeout 0/negativ, EINTR? Beweis nicht per Ersatz-kqueue, sondern auf echtem macOS.
**Implementierer:** (Beleg selbst ausgefuehrt, iMac, Python 3.12.15, `hasattr(os,'waitid') == False`, qa_gate.py byte-identisch zum Worktree, SHA-256 6dfc940c...) Probe ueber `_leader_exited`:
- laufend, timeout 0 -> False in 0.0 s; timeout 0.5 -> False nach 0.5 s; timeout -1 -> False in 0.0 s (max(0.0, ...))
- Ende waehrend des Wartens -> True nach 2.5 s (sleep 3)
- Zombie (nicht abgeholt) -> True sofort, `returncode` bleibt None; `sh -c 'exit 7'` -> True, danach `proc.wait() == 7` (kein Reapen, kein ECHILD)
- bereits abgeholte PID und nicht existente PID -> True (EV_ERROR/ESRCH als Ereignis)
- SIGALRM waehrend des Wartens (EINTR) -> False nach 1.0 s, danach True (PEP 475 setzt kevent mit Restzeit fort)
- 200 Aufrufe -> fd-Differenz 0 (kq.close im finally)
- Gruppen-Kill nach Leader-Ende: killpg auf Gruppe mit Zombie-Leader toetet SIGTERM-ignorierendes Kind
Code reference: core/hooks/qa_gate.py:599
Code reference: core/hooks/qa_gate.py:604
Linux: `pytest` der sechs betroffenen Dateien 108 passed (inkl. Ersatz-kqueue-Tests gruen/rot/Timeout, Ereignis/leer/OSError, RuntimeError, Linux-Weg).
Code reference: tests/test_qa_gate_ohne_waitid_768.py:90

### Runde 2
**Adversary:** Nachbohren: (a) Laeuft die Gesamtheit der vormals roten 25 Tests auf echtem Mac jetzt gruen, und sind die 4 Skips dort legitim? (b) P7: belegt der Test die Unabhaengigkeit von `rebase.autoStash=true`, oder war er vorher auch gruen? (c) Fremde lebende PID: Spec behauptet EV_ERROR/ESRCH auch bei fremder PID. (d) Python 3.9 (System-python3 auf dem iMac) laut Spec ebenfalls betroffen.
**Implementierer:** (selbst ausgefuehrt)
(a) iMac 3.12: sechs Dateien `104 passed, 4 skipped`; Skips = die drei Ersatz-kqueue-Tests (bauen auf os.waitid) und `test_linux_weg_unveraendert` (kein waitid) — legitim, der echte kqueue-Weg laeuft dort ueber test_qa_gate_run_345/test_qa_run_require_404/test_qa_stamp_forgery_404/test_agent_spawn_gate_578.
(b) iMac-Kopie mit `GIT_CONFIG_GLOBAL` (rebase.autoStash=true): neue Fassung `2 passed`, Fassung aus 2311758 `1 failed, 1 passed` -> die Aenderung ist ursaechlich.
Code reference: tests/test_bash_gate_erkennung_299.py:371
(c) Echt gemessen: fremde lebende PID 1 (launchd) -> False nach voller Frist (kqueue beobachtet auch fremde Prozesse, kein ESRCH). Abweichung zur Linux-Semantik und zum Docstring, aber `_leader_exited` wird nur mit `proc.pid` des eigenen, nie vor proc.wait() abgeholten Kindes aufgerufen (qa_gate.py:559, :630) -> praktisch unerreichbar. Finding F001 (LOW).
(d) /usr/bin/python3 3.9.6 bricht schon beim Import von qa_gate.py ab (`str | None` in Annotation Zeile 141, bereits in 2311758 vorhanden) — vor jedem waitid-Pfad; nicht Teil dieser Aenderung und nicht im Inline-Test gefordert. Finding F002 (LOW, ausserhalb des Umfangs).
Code reference: core/hooks/qa_gate.py:568
Code reference: core/hooks/qa_gate.py:571
Code reference: core/hooks/qa_gate.py:575
Code reference: core/hooks/qa_gate.py:556

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

Testlauf: Linux venv Python 3.12.3, gesamte Suite `4713 passed, 1 skipped` (docs/artifacts/fix-768-waitid-macos/test-run-output.txt); betroffene sechs Dateien Linux `108 passed`, iMac Python 3.12.15 ohne os.waitid `104 passed, 4 skipped`.

Confirmation:
  AC: P1
  Code reference: core/hooks/qa_gate.py:599
  Evidence: kevent NOTE_EXIT wartet ohne Reapen; echter Mac: Zombie -> True, returncode None, danach proc.wait()==7; Ersatz-kqueue-Test rot=3
  Status: CONFIRMED

Confirmation:
  AC: P2
  Code reference: core/hooks/qa_gate.py:556
  Evidence: _kill_group sendet SIGTERM/SIGKILL an die Gruppe, solange returncode None (im Rueckfall nie gereapt); Test test_timeout_beendet_gruppe_ohne_waitid gruen, echter Mac: killpg mit Zombie-Leader toetet TERM-ignorierendes Kind
  Status: CONFIRMED

Confirmation:
  AC: P3
  Code reference: core/hooks/qa_gate.py:604
  Evidence: Ereignis/EV_ERROR -> True, leer -> False nach Frist, OSError -> True (Zeile 600), kq.close im finally; Mac: 200 Aufrufe fd-Differenz 0, timeout 0/-1 sofort False, EINTR setzt fort
  Status: CONFIRMED

Confirmation:
  AC: P4
  Code reference: core/hooks/qa_gate.py:571
  Evidence: RuntimeError mit Hinweis auf waitid/kqueue; test_ohne_waitid_und_ohne_kqueue_klarer_fehler gruen
  Status: CONFIRMED

Confirmation:
  AC: P5
  Code reference: core/hooks/qa_gate.py:575
  Evidence: Mit os.waitid unveraenderte Schleife; test_linux_weg_unveraendert (kqueue wuerde werfen) gruen; Gesamtsuite Linux gruen
  Status: CONFIRMED

Confirmation:
  AC: P6
  Code reference: core/hooks/qa_gate.py:568
  Evidence: selbst auf iMac wiederholt (Python 3.12.15, kein waitid, Datei byte-identisch): 104 passed, 4 skipped (Skips nur Ersatz-/Linux-Tests)
  Status: CONFIRMED

Confirmation:
  AC: P7
  Code reference: tests/test_bash_gate_erkennung_299.py:371
  Evidence: mit globalem rebase.autoStash=true: neue Fassung 2 passed, alte Fassung 1 failed
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/qa_gate.py:585
  Description: Docstring/Spec sagen, fremde PID liefere EV_ERROR/ESRCH (= beendet). Echt gemessen: kqueue beobachtet fremde lebende Prozesse (PID 1) und liefert bis zur Frist nichts -> False; Linux-waitid gaebe True.
  Spec requirement: Spec "Was aendert sich" 2. (Semantik bei fremder PID)
  Conflict: Beschreibung ungenau; praktisch unerreichbar, da nur mit proc.pid des eigenen, nicht abgeholten Kindes aufgerufen (Zeilen 559, 630).
  Remediation: Docstring/Spec auf "Zombie oder bereits abgeholte PID" korrigieren.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/qa_gate.py:141
  Description: macOS-System-Python 3.9 (`/usr/bin/python3`, auf dem iMac erstes python3 im PATH) bricht bereits beim Import ab (`str | None` in Annotation, vorbestehend seit vor 2311758), nicht erst bei waitid.
  Spec requirement: Spec-Einleitung nennt 3.9 als betroffen; Inline-Tests fordern nur 3.12.
  Conflict: Ausserhalb des Umfangs dieser Aenderung, Spec-Satz zu 3.9 zu optimistisch.
  Remediation: eigenes Issue (from __future__ import annotations oder Mindestversion dokumentieren).

## Verdict

VERDICT: VERIFIED
Tests: 4713 passed, 0 failed, 1 übersprungen (Linux); iMac 3.12: 104 passed, 4 übersprungen
Edge cases: Zombie, gereapte/nicht existente PID, timeout 0/negativ, EINTR, fd-Leck, Gruppen-Kill auf echtem macOS geprueft
Regressions: keine
Checklist: 7/7 Punkte bewiesen; F001/F002 LOW, nicht blockierend

## Geprüfte Dateien

- sha256:6dfc940c4a96ccb3663809e0cd2955395e7c397c69ebb8edbae891e4b44b8959  core/hooks/qa_gate.py
- sha256:20d89edf480e2f49415549bebc6851910e6fa33b6987e89bfd29af0c54d6d570  tests/test_bash_gate_erkennung_299.py
- sha256:9a1958593c96b0b1f83a11ccb4f4cd861422fec59b5acd99952a044d09566b7b  tests/test_qa_gate_ohne_waitid_768.py

## Prüfbasis

- base: 2311758857fdef1abdfda5b59d8ee16a454f1c07
- blob:17849faec892d1f083bf7d13b241dd9eb9b96fbb  core/hooks/qa_gate.py
- blob:509a4a5c085423a5f244cc5e096b88f0923a13ee  tests/test_bash_gate_erkennung_299.py
- blob:b85a8cd2d75c29a9d4ad6ad0690b076a66baabf2  tests/test_qa_gate_ohne_waitid_768.py
- fp:eef786b0b39673e58ab521235b36f3801dc89f4638e166fddeae5f9c7e439ad0  core/hooks/qa_gate.py
- fp:8108ceca1a6994ad612760ee0de385f24e669d26ef5832633f3414250c359b5f  tests/test_bash_gate_erkennung_299.py
- fp:86e74b1e1d0c26457bc1e681a9b2d7e4effac71aafde171e9699da8f896585d1  tests/test_qa_gate_ohne_waitid_768.py

## Geprüfte Dateien

- sha256:6dfc940c4a96ccb3663809e0cd2955395e7c397c69ebb8edbae891e4b44b8959  core/hooks/qa_gate.py
- sha256:20d89edf480e2f49415549bebc6851910e6fa33b6987e89bfd29af0c54d6d570  tests/test_bash_gate_erkennung_299.py
- sha256:9a1958593c96b0b1f83a11ccb4f4cd861422fec59b5acd99952a044d09566b7b  tests/test_qa_gate_ohne_waitid_768.py

## Prüfbasis

- base: 2311758857fdef1abdfda5b59d8ee16a454f1c07
- blob:17849faec892d1f083bf7d13b241dd9eb9b96fbb  core/hooks/qa_gate.py
- blob:509a4a5c085423a5f244cc5e096b88f0923a13ee  tests/test_bash_gate_erkennung_299.py
- blob:b85a8cd2d75c29a9d4ad6ad0690b076a66baabf2  tests/test_qa_gate_ohne_waitid_768.py
- fp:eef786b0b39673e58ab521235b36f3801dc89f4638e166fddeae5f9c7e439ad0  core/hooks/qa_gate.py
- fp:8108ceca1a6994ad612760ee0de385f24e669d26ef5832633f3414250c359b5f  tests/test_bash_gate_erkennung_299.py
- fp:86e74b1e1d0c26457bc1e681a9b2d7e4effac71aafde171e9699da8f896585d1  tests/test_qa_gate_ohne_waitid_768.py
