# Adversary Dialog — feat-765-plan-fenster-uebersicht
Spec: docs/specs/fast/feat-765-plan-fenster-uebersicht.md
Datum: 2026-12-06 16:57

## Checkliste
- [x] **AC-1:** Given ein Auftrag mit offenen und erledigten Issues und laufende herdr-Sitzungen auf Server und iMac / When die Übersicht gebaut wird / Then zeigt sie je Issue Rechner, Zustand (arbeitet, wartet auf dich, ruht) und Phase, offene ohne Sitzung als „offen, keine Sitzung“ und erledigte als „erledigt: #N“.
- [x] **AC-2:** Given ein Rechner, dessen herdr-Abfrage scheitert / When die Übersicht gebaut wird / Then steht „<Rechner>: nicht erreichbar“ im Text und alle übrigen Zeilen bleiben erhalten.
- [x] **AC-3:** Given eine Sitzung ohne aktiven Workflow / When das Plan-Fenster geöffnet wird / Then öffnet es mit Auftrag genau einmal mit Token workflow=Übersicht (nach Neustart wiederverwendet, nie verdoppelt) und ohne Auftrag gar nicht.
- [x] **AC-4:** Given ein Auftrag ohne Workflow / When `plan --watch` läuft / Then zeigt es die Übersicht, ohne Auftrag unverändert „Kein aktiver Workflow“.

## Dialog

### Runde 1
**Adversary:** Prüfung je AC, Randfälle live probiert (parse_agents mit "", "garbage", agents=null, [], Nicht-Dict-Einträge; render mit Auftrag/ohne Auftrag; Testlauf 74 passed laut test-run-output.txt).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/lage_uebersicht.py:96
  Evidence: render_uebersicht liefert je offenem Issue Rechner/Zustand/Phase (Zeile 72, 124-131), "offen, keine Sitzung" (Z.42,131), "erledigt: #N" (Z.141). Live-Probe: "#10 · Server · arbeitet · 6/8 ADVERSARY", "erledigt: #13".
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/lage_uebersicht.py:218
  Evidence: collect_sessions fängt jeden Fehler je Maschine (Z.226-230, Timeout/Exit!=0/kaputtes JSON -> ValueError aus parse_agents Z.170-177), meldet Maschine als unreachable; render hängt "<M>: nicht erreichbar" an (Z.144-147), übrige Zeilen bleiben. Leere Ausgabe und agents=null -> unreachable, agents=[] -> erreichbar ohne Sitzungen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_bridge.py:1549
  Evidence: _pp_open setzt ohne Workflow, mit offenem Auftrag (Z.1527-1536) active="Übersicht"; Sweep behält ein eigenes Pane bei gleicher Version (_pp_verdict Z.729-736: Duplikat nur bei kept), Spawn nur wenn kept None; ohne Auftrag bleibt active leer -> "nichts zu oeffnen". Token workflow wird aus active gesetzt.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:3995
  Evidence: Fallback-Zweig (kein aktiver, kein archivierter Workflow) nutzt _plan_uebersicht(ueb) or render_plan(None); ohne Auftrag/Issues gibt _plan_uebersicht None (Z.3937-3940) -> bisherige Leeranzeige. Gedrosselt auf 5 s (Z.3926, 3941-3943).
  Status: CONFIRMED

Confirmation:
  AC: Konfig und Abfrage-Quelle
  Code reference: core/hooks/herdr_bridge.py:431
  Evidence: machines wird auf Strings einer Liste gefiltert, sonst []; wirft nie.
  Status: CONFIRMED

Confirmation:
  AC: queue add stößt Fenster an (best effort)
  Code reference: core/hooks/workflow.py:6705
  Evidence: _queue_open_plan_pane fängt Exception und SystemExit; Aufruf Z.6732 nach _queue_add; open_plan_pane liefert ohne herdr False. Doppelöffnung verhindert der Sweep/Lock im Runner.
  Status: CONFIRMED

### Runde 2
**Adversary:** Gegenprobe eigener Befunde.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:1527
  Description: Das Fenster öffnet nur bei mindestens einem OFFENEN Issue (auftrag_open_issues, status=="open"); der Watcher zeigt die Übersicht dagegen bei jedem Auftrag mit Issues (workflow.py:3937). Spezifikation sagt "mindestens ein Issue". Ein Auftrag mit nur erledigten Issues schließt das Fenster beim nächsten Sweep ("eigenes, kein aktiver Workflow").
  Spec requirement: AC-3 — mit Auftrag genau einmal öffnen
  Conflict: Leichte Abweichung Wortlaut; praktisch sinnvoll (nichts mehr zu steuern). Gegenprobe: kein Fehlverhalten, nur Wortlaut.
  Remediation: Spec-Wortlaut auf "offenes Issue" präzisieren.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/lage_uebersicht.py:238
  Description: Sitzungen werden nur über den Repo-Namen (Basename) gefiltert; zwei Projekte mit gleichem Verzeichnisnamen auf verschiedenen Rechnern würden vermischt. Rein lesend, keine Folgeschäden.
  Spec requirement: AC-1
  Conflict: Nur Anzeige-Ungenauigkeit.
  Remediation: Akzeptieren oder Remote-URL vergleichen.

Gegenprobe: Doppelöffnung (zweiter Lauf) wird durch kept-Logik verhindert (herdr_bridge.py:1558ff, Tests grün); Timeout je Maschine 6 s parallel, Watcher blockiert nie länger als ~6 s je 5-s-Takt; kein Schreiben in Sitzungen. Keine Befunde über LOW.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Tests: 74 passed, 0 failed, 0 übersprungen. Checklist 4/4 proven.

Code reference: core/hooks/lage_uebersicht.py:313
Code reference: core/hooks/herdr_bridge.py:1549
Code reference: core/hooks/workflow.py:3995

## Geprüfte Dateien

- sha256:dac48dc467ddacc81f455180147cbc213593d5f7e52a8b756bf596f072109b1e  core/hooks/herdr_bridge.py
- sha256:3707749e9e478f768fe76f149b5eb164588627fa27b1374fcd04d4bde8234d64  core/hooks/lage_uebersicht.py
- sha256:e083393f92f6a0afaf08b995720d6c80efc00128557aa18fde23d67624067307  core/hooks/workflow.py

## Prüfbasis

- base: 6181d6f47d4a31097f447659076ed68897570f91
- blob:c4fd8b35f7b0334c4b67fd125e211716988e52af  core/hooks/herdr_bridge.py
- blob:a06151b7ad02c550b6df7b77af1d7fc18823b32a  core/hooks/lage_uebersicht.py
- blob:21dd6a72b96470769e0fba11996a451243c3b443  core/hooks/workflow.py
- fp:803026cc3beaf9299c896a9f488f89edc6150d01651467959aa6eb3159fc8353  core/hooks/herdr_bridge.py
- fp:97585351a79cbed9678d59d06591b6df9939c61daf98e630e459c1e4306e957a  core/hooks/lage_uebersicht.py
- fp:be49f7c9cdac26a8fc184a641d87b045e5d5c49472d46137aeb5f4a18147a290  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:dac48dc467ddacc81f455180147cbc213593d5f7e52a8b756bf596f072109b1e  core/hooks/herdr_bridge.py
- sha256:3707749e9e478f768fe76f149b5eb164588627fa27b1374fcd04d4bde8234d64  core/hooks/lage_uebersicht.py
- sha256:e083393f92f6a0afaf08b995720d6c80efc00128557aa18fde23d67624067307  core/hooks/workflow.py

## Prüfbasis

- base: 6181d6f47d4a31097f447659076ed68897570f91
- blob:c4fd8b35f7b0334c4b67fd125e211716988e52af  core/hooks/herdr_bridge.py
- blob:a06151b7ad02c550b6df7b77af1d7fc18823b32a  core/hooks/lage_uebersicht.py
- blob:21dd6a72b96470769e0fba11996a451243c3b443  core/hooks/workflow.py
- fp:803026cc3beaf9299c896a9f488f89edc6150d01651467959aa6eb3159fc8353  core/hooks/herdr_bridge.py
- fp:97585351a79cbed9678d59d06591b6df9939c61daf98e630e459c1e4306e957a  core/hooks/lage_uebersicht.py
- fp:be49f7c9cdac26a8fc184a641d87b045e5d5c49472d46137aeb5f4a18147a290  core/hooks/workflow.py
