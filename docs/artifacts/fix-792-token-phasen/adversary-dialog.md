# Adversary Dialog — fix-792-token-phasen
Spec: docs/specs/fast/fix-792-token-phasen.md
Datum: 2026-12-08 06:34

## Checkliste

Was ändert sich:
- [x] C1 `phase_log_index(workflow_dirs)` inkl. `_archive`, Issue aus `issue_number`/Name, Kaputtes übersprungen — PROVEN
- [x] C2 `collect(..., workflow_dirs)` Regeln 1–3 (issue_of, letzter `entered_at <= ts`, davor vor-workflow, sonst Rückfall → „ohne Workflow“) — PROVEN (F001 in Runde 3 behoben, Ortszeit-Deutung)
- [x] C3 `main()` übergibt Workflow-Ordner an `collect` — PROVEN
- [x] C4 Docstring nennt neue Quelle und „ohne Workflow“ — PROVEN
Was darf sich nicht ändern:
- [x] N1 ohne `workflow_dirs` exakt altes Ergebnis — PROVEN
- [x] N2 Je-Issue-, Modelltabelle, Basiswert, Weg unverändert — PROVEN (Echtlauf-Diff)
- [x] N3 nur Standardbibliothek, nur lesend — PROVEN
- [x] N4 ship.py / ci_spec_gate.py unangetastet — PROVEN
Inline-Test: alle 6 Punkte durch Tests `_792` abgedeckt — PROVEN (7 Tests grün)
Auslieferung: Version 4.46.1→4.46.2 konsistent, CHANGELOG-Eintrag — PROVEN

## Dialog

### Runde 1
**Adversary:** Beweis je Checklistenpunkt gefordert; Code und Tests gelesen, Tests und Echtlauf ausgeführt.

Confirmation:
  AC: C1
  Code reference: scripts/token_report.py:366
  Evidence: phase_log_index nutzt _workflow_states (scripts/token_report.py:353, glob `*.json` + `_archive/*.json`, OSError/ValueError und Nicht-dict übersprungen); Issue aus issue_number (lstrip '#') sonst _name_issue; Einträge ohne str-Phase oder parse_ts==None übersprungen; sortiert. Test test_broken_or_foreign_state_files_skipped_792 (tests/test_token_report.py:717) grün.
  Status: CONFIRMED

Confirmation:
  AC: C2
  Code reference: scripts/token_report.py:387
  Evidence: _logged_phase: ohne Verlauf Text-Phase, PRE→"ohne Workflow"; sonst bisect_right (=> entered_at <= ts inklusiv), pos 0 → PRE. Aufruf in collect scripts/token_report.py:178 mit issue_of über _issue_index_full (unfiltered, wie collect_issues). Tests :643, :658, :670, :684 grün.
  Status: CONFIRMED (Einschränkung F001)

Confirmation:
  AC: C3
  Code reference: scripts/token_report.py:552
  Evidence: workflow_dirs = args.workflows or _default_workflows(); an issue_ways und collect übergeben. Test test_main_passes_workflow_dirs_to_collect_792 grün.
  Status: CONFIRMED

Confirmation:
  AC: C4
  Code reference: scripts/token_report.py:10
  Evidence: Docstring Z. 10–14 nennt phase_log, "vor-workflow" vor erstem Eintrag, Rückfall und "ohne Workflow".
  Status: CONFIRMED

Confirmation:
  AC: N1
  Code reference: scripts/token_report.py:174
  Evidence: logs/issues nur bei workflow_dirs is not None; sonst Pfad identisch zu vorher. Test test_without_workflow_dirs_old_result_and_same_sum_792 (tests/test_token_report.py:699) prüft old == collect(workflow_dirs=None) und Summengleichheit; alle 35 Alttests grün.
  Status: CONFIRMED

Confirmation:
  AC: N2
  Code reference: scripts/token_report.py:552
  Evidence: Echtlauf alt (HEAD) vs. neu, `--md`: Diff ab "Je Issue" nur in der Liste der größten Posten (Phase×Akteur, erwartet); Je-Issue-, Modell-, Basiswert-, Weg-Teile identisch. Summe beider Läufe 49.994.825 Neu-Tokens (Datenbestand seit Spec gewachsen), 8.896 Nachrichten, alt = neu. vor-workflow 31,5 Mio → 3,13 Mio; "ohne Workflow" 13,95 Mio. Laufzeit 5,5 s alt / 5,3 s neu.
  Status: CONFIRMED

Confirmation:
  AC: N3
  Code reference: scripts/token_report.py:353
  Evidence: neue Funktionen nutzen nur json/pathlib/bisect/collections; nur read_text, kein Schreiben.
  Status: CONFIRMED

Confirmation:
  AC: N4
  Code reference: tests/test_token_report.py:643
  Evidence: `git diff --stat HEAD -- scripts/ship.py scripts/ci_spec_gate.py` leer. Version: plugin.json 4.46.2, CLAUDE.md:5, README.md:5 4.46.2; `sync_skills.py --check` → "Skills synchron (15 geprüft)"; CHANGELOG [4.46.2] - 2026-12-08 vorhanden.
  Status: CONFIRMED

**Implementierer:** (kein Dialogpartner; Beweise aus Code und Testläufen)

### Runde 2
**Adversary:** Gezielte Randfälle.

- Nachricht exakt auf entered_at → Phase des Eintrags (bisect_right, nachgestellt: m1 10:00:00Z → phase1_context). OK.
- Aktiv + _archive desselben Issues, verzahnt, naive/aware gemischt (UTC-Rechner) → chronologisch korrekt zusammengeführt: vor-workflow / phase1 / phase3 / phase8. OK.
- since + branch + workflow_dirs zusammen → nur gefilterte Nachrichten, Phasen korrekt. OK.
- workflow_dirs=[] (kein Ordner gefunden) → alles "ohne Workflow"; spec-konform (Rückfall-Regel).
- Issue ohne Sitzungszuordnung ("nicht zuordenbar") → logs.get() None → Rückfall. OK.
- Zeitzone: phase_log wird von workflow.py als naive ORTSZEIT geschrieben, token_report liest naive als UTC → F001.

Finding:
  ID: F001
  Severity: HIGH
  Category: edge_case
  Code reference: scripts/token_report.py:66
  Description: parse_ts ersetzt fehlende Zone durch UTC. phase_log_index (scripts/token_report.py:366) nutzt parse_ts für entered_at. workflow.py schreibt entered_at aber als naive Ortszeit (core/hooks/workflow.py:2563 `datetime.now().isoformat()`), und liest es auch selbst als Ortszeit (core/hooks/workflow.py:1121 _parse_time). Die Nachrichten-Zeitstempel der Transkripte sind echtes UTC ("Z").
  Spec requirement: C2 — Phase = letzter Eintrag mit entered_at <= ts der Nachricht.
  Conflict: Auf jedem Rechner mit Ortszeit ≠ UTC (iMac/MacBook Pro, Europe/Berlin, laut Arbeitsumgebung bevorzugter Sitzungsort) sind alle Phasengrenzen um 1 h (Sommer 2 h) verschoben. Reproduktion (TZ=Europe/Berlin): phase6_implement betreten 09:00 Ortszeit (=08:00Z), Nachricht 08:30Z → Ergebnis ('vor-workflow','main') statt phase6_implement. Fast-Track-Phasen sind oft kürzer als 1 h, die Zuordnung auf Macs wäre damit systematisch falsch — genau das, was der Fix beheben soll. Auf dem Server (Etc/UTC) tritt der Fehler nicht auf; Test-Helfer _iso (tests/test_token_report.py:628) kodiert die Annahme "Server laeuft in UTC" fest.
  Remediation: Für phase_log naive Zeitstempel als Ortszeit deuten, z. B. eigener Parser `ts = datetime.fromisoformat(...); return ts.astimezone(timezone.utc) if ts.tzinfo else ts.astimezone().astimezone(timezone.utc)` (naive.astimezone() nimmt lokale Zone an) — parse_ts für Nachrichten/--since unverändert lassen. Test mit monkeypatch von TZ (time.tzset) ergänzen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: scripts/token_report.py:384
  Description: `sorted(v)` sortiert Tupel (ts, phase); bei identischem entered_at (zwei Zustände desselben Issues im selben Augenblick) entscheidet der Phasenname alphabetisch, nicht die Log-Reihenfolge.
  Spec requirement: C1 — sortierte (entered_at, phase).
  Conflict: Nur theoretisch (Mikrosekunden-Zeitstempel); kein praktischer Effekt.
  Remediation: optional `sorted(v, key=lambda m: m[0])` (stabil, behält Log-Reihenfolge).

Finding:
  ID: F003
  Severity: LOW
  Category: anti_pattern
  Code reference: scripts/token_report.py:333
  Description: issue_ways wiederholt Glob/JSON-Lesen, statt den neuen Helfer _workflow_states zu nutzen; die Issue-Nummern-Ermittlung steht doppelt (Z. 345 und Z. 373).
  Spec requirement: keine (Wartbarkeit).
  Conflict: Doppelte Logik kann auseinanderlaufen.
  Remediation: issue_ways auf _workflow_states und einen gemeinsamen _state_issue(path, data) umstellen.

**Implementierer:** (kein Dialogpartner)

### Runde 3 (Nachprüfung Fix)
**Adversary:** Fix zu F001/F002 nachgeprüft; Code gelesen, Tests unter drei Zeitzonen, Repro, Randfälle, Fixture-Leck und Echtlauf ausgeführt.

Confirmation:
  AC: C2 (F001 behoben)
  Code reference: scripts/token_report.py:70
  Evidence: Neue parse_local_ts: fromisoformat ('Z'→'+00:00'), naiv → `ts.astimezone()` (Rechner-Ortszeit, wie workflow.py `datetime.now().isoformat()` schreibt), danach `.astimezone(timezone.utc)`; aware Werte werden nur nach UTC umgerechnet. Fehler bei TypeError/ValueError → None. Randfälle (TZ=Europe/Berlin): "09:00+01:00"→08:00Z, "08:00Z"→08:00Z, "09:00-05:00"→14:00Z, naiv Winter "2026-12-08T09:00"→08:00Z, naiv Sommer "2026-07-01T12:00"→10:00Z; DST-Ende 2026-10-25 "01:59"→24.10. 23:59Z, "02:30" (mehrdeutig, fold=0 = CEST)→00:30Z, "03:00"→02:00Z; nicht existierendes "2026-03-29T02:30"→01:30Z. Unter TZ=UTC alle naiven Werte unverändert = altes Verhalten auf dem Server. None/""/"garbage"/12345 → None.
  Status: CONFIRMED

Confirmation:
  AC: C2 (Verdrahtung)
  Code reference: scripts/token_report.py:391
  Evidence: phase_log_index ruft parse_local_ts für entered_at; parse_ts (scripts/token_report.py:62) ist laut git diff unverändert und deutet naive Werte weiter als UTC (für Nachrichten/--since/--until korrekt). Repro tzrepro.py (entered_at naiv 09:00, Nachricht 08:30Z): TZ=Europe/Berlin → phase6_implement (vorher vor-workflow = Fehler), TZ=America/New_York → vor-workflow (09:00 EST = 14:00Z, korrekt), TZ=UTC → vor-workflow (korrekt).
  Status: CONFIRMED

Confirmation:
  AC: C1 (F002 behoben)
  Code reference: scripts/token_report.py:394
  Evidence: `sorted(v, key=lambda m: m[0])` — stabil, bei Gleichstand bleibt Log-Reihenfolge.
  Status: CONFIRMED

Confirmation:
  AC: Inline-Test / Zeitzonen-Unabhängigkeit
  Code reference: tests/test_token_report.py:631
  Evidence: _iso schreibt jetzt BASE (aware, +00:00) — Tests hängen nicht mehr von der Rechner-Zone ab. tests/test_token_report.py: 43 bestanden ohne TZ, mit TZ=Europe/Berlin, mit TZ=America/New_York; Datei zweimal hintereinander 43 bestanden; -p no:randomly 43 bestanden; nur `-k 792` 8 bestanden.
  Status: CONFIRMED

Confirmation:
  AC: F001-Regressionstest
  Code reference: tests/test_token_report.py:758
  Evidence: test_naive_entered_at_is_local_time_792 mit Fixture berlin_tz (tests/test_token_report.py:750: setenv TZ + tzset, Teardown undo + tzset). Prüft phase_log_index == 08:00Z für naiv 09:00 und die Zuordnung 07:30Z→vor-workflow, 08:30Z→phase6_implement. Würde mit dem alten parse_ts scheitern (08:30Z < 09:00Z). Leck-Probe: Fixture-Test gefolgt von Probe-Test, der TZ/time.tzname prüft → ohne TZ und mit TZ=America/New_York jeweils Ausgangszone wiederhergestellt (2 bestanden); Probe vor der ganzen Datei ebenfalls grün.
  Status: CONFIRMED

Confirmation:
  AC: N1/N2 (Echtlauf)
  Code reference: scripts/token_report.py:175
  Evidence: `python3 scripts/token_report.py --md` gegen `git show HEAD:scripts/token_report.py`: Summe beider Läufe identisch (8.934 Nachrichten, 50.266.989 Neu-Tokens; input 18.870, cache_create 44.302.736, cache_read 863.929.209, output 5.945.383). vor-workflow 47,1 Mio → 3,13 Mio, „ohne Workflow“ 14,2 Mio. Ab „Je Issue“ unterscheidet sich nur die Top-3-Liste nach Phase/Akteur (erwartet), Je-Issue/Modell/Basiswert/Weg identisch. Rechner läuft in UTC (`date +%Z`).
  Status: CONFIRMED

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: scripts/token_report.py:76
  Description: Die Umrechnung `astimezone(...)` steht außerhalb des try-Blocks. Pathologische entered_at-Werte am Datumsrand ("0001-01-01T00:00:00" naiv, "0001-01-01T00:30:00+01:00", "9999-12-31T23:59:59" in Berlin) werfen ValueError/OverflowError und brechen den ganzen Bericht ab.
  Spec requirement: C1 — Einträge ohne gültigen Zeitstempel werden übersprungen.
  Conflict: Rein theoretisch; workflow.py schreibt nur datetime.now(). Kein realer Weg dorthin, nur von Hand verdorbene Dateien.
  Remediation: optional Umrechnung in den try-Block ziehen und OverflowError mit abfangen.

F003 (LOW, Doppel-Logik issue_ways) bleibt offen, nicht blockierend.

**Implementierer:** (kein Dialogpartner)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

Tests: tests/test_token_report.py 43 bestanden, 0 fehlgeschlagen, 0 übersprungen (ohne TZ, TZ=Europe/Berlin, TZ=America/New_York; zweifach und ohne Zufallsreihenfolge). Gesamtsuite aus Runde 1: 4756 bestanden, 0 fehlgeschlagen, 1 übersprungen; Fix ändert nur scripts/token_report.py und tests/test_token_report.py.
Echtlauf: Summe alt = neu = 50.266.989 Neu-Tokens; vor-workflow 47,1 Mio → 3,13 Mio.

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
F001 (HIGH) behoben: naive entered_at werden als Rechner-Ortszeit gelesen (scripts/token_report.py:70), belegt durch Repro unter drei Zonen und Regressionstest (tests/test_token_report.py:758).
F002 (LOW) behoben: stabile Sortierung nach Zeit (scripts/token_report.py:394).
Offen, nicht blockierend: F003 (LOW, Doppel-Logik), F004 (LOW, Überlauf bei Jahr 1/9999).
Edge cases: aware Offsets, DST-Grenzen, ungültige Werte, TZ-Leck geprüft
Regressions: None found (parse_ts unverändert, Summe gleich)
Checklist: 12/12 points proven

## Geprüfte Dateien

- sha256:89f610cbfa9638adf18c9ff9e3b8a2a2773e14ad980c69c5454ffef9ee3fc592  scripts/token_report.py
- sha256:7c0a39a4beddda3650b40c8e6e4b837a765432f09a75421db61446b605cd3e40  tests/test_token_report.py

## Prüfbasis

- base: b3b363878684751ae3bd18426ddaa00a213e82de
- blob:a1c89ac5ec8aff6ef71ce5d8d61bbfbd7b292e7c  scripts/token_report.py
- blob:41b27b055e7ee94dea5b611c1d7df4071f1f5ff8  tests/test_token_report.py
- fp:5ba6fac1f92dc9420fa39307c54a4108f5c294659ebe8e2b669a6dedd464e4fd  scripts/token_report.py
- fp:0342c1f9b3bde3f790239369982a65ae2df2337e3e325ed56b3b5c3ecf354699  tests/test_token_report.py
