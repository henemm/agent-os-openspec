# Adversary Dialog — fix-600-teilschritt-nicht-fertig
Spec: docs/specs/fast/fix-600-teilschritt-nicht-fertig.md
Datum: 2026-12-15 14:55

## Checkliste
- [x] **AC-1:** Teil-Workflow an ein offenes Epic (Label `epic` oder offene Unter-Issues): der `FOOTER` von `endstate` enthält für die Epic-Nummer nicht „ist fertig“, sondern nennt den Teilschritt und „bleibt offen“.
- [x] **AC-2:** Ist das Issue geschlossen oder ein normales offenes Issue ohne Epic und ohne Unter-Issues vor der Auslieferung, bleibt die Zeile „#N ist fertig“ unverändert.
- [x] **AC-3:** Ohne Netz oder bei Abruffehler (gh fehlt, Zeitlimit) lautet die Zeile wie bisher und `endstate` bricht nicht ab.
- [x] **AC-4:** `render_plan` und Seitenleiste (`queue_end_args`) zeigen bei vorhandenem Cache dieselbe Teilschritt-Zeile wie `endstate`; `end_state` greift auf kein Netz und keine Config zu.
- [x] **AC-5:** `start --issue N` und `find N` geben bei einem offenen Epic-Issue die Zeile `EPIC_WARNUNG=` aus, sonst nichts Neues; `start` ohne Netz verhält sich wie heute.

## Dialog

### Runde 1
**Adversary:** Tests: 27/27 neue grün; Gesamtsuite in 4 Teilen: 4.579 bestanden, 1 Fehlschlag (tests/test_arbeitszeit_628.py::test_fail_open_und_rueckfall: Subprozess `/usr/bin/python3: No module named pytest`, Umgebungsproblem, unabhängig vom Diff, Datei nicht geändert), 7 übersprungen. Angriffe: gh fehlt -> None; gh hängt (sleep 30) -> `issue_facts` und `_fetch_issue_facts` kehren nach 5,0 s mit None zurück (kein Hängen >5 s); kaputtes JSON/nicht-Dict -> `facts_from_issue` None; `partial_from_facts`: geschlossen -> None, Epic offen -> Teilschritt, `open_children` als String "yes" -> None, labels None -> None; `end_state` mit `partial` ohne Issue-Nummer -> unverändert; Titel mit Zeilenumbruch -> `_one_line`.
**Implementierer:** (n/a, isolierte Prüfung)

### Runde 2
**Adversary:** Abweichung raw["done"]: `fetch` legt in `raw["done"]` dasselbe `gh api issues/N`-Objekt ab (Labels, sub_issues_summary), `facts_from_issue` ist rein und prüft state-Typ; Vorschlags-Cache hat dieselbe TTL (300 s) und wird per `read_cache` auf Nummer/TTL geprüft; passt zu AC-3/AC-4 (kein Netz im Plan, bei Fehler Rückfall). `end_state` ruft weder Netz noch Config (nur `cached_partial` in `queue_end_args`, außerhalb). EPIC_WARNUNG nur bei state != closed und Label epic. `cmd_find` ruft Warnung vor "kein Workflow"-Ausgabe, nur Zusatzzeile. Restrisiko (LOW): Fakten-Cache bis 300 s alt; wird das Issue in dieser Zeit geschlossen, bleibt "Teilschritt" stehen.
**Implementierer:** (n/a)

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:6201
  Description: `_refresh_issue_facts` tut bei gültigem Fakten-Cache (TTL 300 s) nichts; ein inzwischen geschlossenes Issue wird bis zu 5 min weiter als offen/Teilschritt gemeldet.
  Spec requirement: AC-2 — geschlossenes Issue behält "#N ist fertig"
  Conflict: nur im Zeitfenster der TTL, Fail-safe-Richtung (zu vorsichtig), kein Blocker.
  Remediation: optional kürzere TTL für Fakten oder Cache bei ship_status done/archiviert neu holen.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:757
  Evidence: `partial_from_facts` liefert Titel bei offenem Epic-Label/offenen Kindern; `_finished` setzt "Teilschritt T von #N ist fertig, #N bleibt offen"; Aufruf per Skript geprüft.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:757
  Evidence: closed -> None; normales offenes Issue vor Auslieferung -> None; Zeile unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/next_suggestion.py:511
  Evidence: `issue_facts` fängt alles, gh fehlt -> None; hängendes gh -> None nach 5,0 s; `_fetch_issue_facts`/`_refresh_issue_facts` wirft nie.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:776
  Evidence: `cached_partial` nutzt nur `read_issue_facts` (Cache, kein Netz); `queue_end_args` gibt `partial` an Plan/Seitenleiste/endstate identisch weiter; `end_state` bleibt rein.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:6226
  Evidence: `_print_epic_warning` druckt nur bei offenem Epic; in cmd_start nur bei issue_arg; Netzausfall -> None, maximal 5 s Verzögerung, kein Abbruch.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 27 neue bestanden; Gesamtsuite 4579 bestanden, 1 Fehlschlag (test_arbeitszeit_628, Umgebung: pytest fehlt im Subprozess-Python, nicht diff-bedingt), 7 übersprungen
Edge cases: alle geprüft, F001 LOW
Regressions: keine
Checklist: 5/5 proven

## Geprüfte Dateien

- sha256:f29cceb999ecf71d0ec36d3a5ad6e96f6cc5f6834c926cfb382c80e5d97df199  core/hooks/next_suggestion.py
- sha256:e7e24046e0374e387b9f8408755d17e3e86434dd1b42d2558fd9e8a5b57580dd  core/hooks/workflow.py

## Prüfbasis

- base: b3c8840814ee5f20ccceb51b316dc1e1f57b6d51
- blob:6c95cf8d1f4b4b717baa87366f5314b8acd1b02d  core/hooks/next_suggestion.py
- blob:ddff11b4925ae2b67c32ac2faf154a943944539a  core/hooks/workflow.py
- fp:77007765e467c6b9444147d5f3697d393d1d202d6818640d3693c93f362daf29  core/hooks/next_suggestion.py
- fp:21a5dfb477ef9b43357f9f14810c78d49b9ec5ec9dce7208a421bfbfa2a7bd3b  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:f29cceb999ecf71d0ec36d3a5ad6e96f6cc5f6834c926cfb382c80e5d97df199  core/hooks/next_suggestion.py
- sha256:f118cd896458b6f4914ccef0fd3aabb0af0d0660c0620212dd925ebd3b8bf5c7  core/hooks/workflow.py

## Prüfbasis

- base: f1b1dc7f293a9920fbeba9c74a3088cf7bffdfda
- blob:6c95cf8d1f4b4b717baa87366f5314b8acd1b02d  core/hooks/next_suggestion.py
- blob:7cfcc5a4b0a2964435a12b4106d1a0188a7aed82  core/hooks/workflow.py
- fp:77007765e467c6b9444147d5f3697d393d1d202d6818640d3693c93f362daf29  core/hooks/next_suggestion.py
- fp:21a5dfb477ef9b43357f9f14810c78d49b9ec5ec9dce7208a421bfbfa2a7bd3b  core/hooks/workflow.py
