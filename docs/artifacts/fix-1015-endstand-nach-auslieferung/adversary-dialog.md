# Adversary Dialog — fix-1015-endstand-nach-auslieferung
Spec: docs/specs/fast/endstand-nach-auslieferung-1015.md
Datum: 2026-12-16 16:14

## Checkliste
- [x] **AC-1:** Given ein Workflow in phase7 im Auto-Modus / When `ship-status done` läuft und danach `endstate` / Then erscheint die ❗-Zeile mit `/60-validate #N` und dem Hinweis „ausgeliefert“, nicht „Läuft noch“.
- [x] **AC-2:** Given derselbe ausgelieferte Stand in einer früheren Phase wie phase6 / When `endstate` läuft / Then nennt die ❗-Zeile den dort nächsten Schritt statt eines wartenden Zustands.
- [x] **AC-3:** Given derselbe ausgelieferte Stand / When danach `waiting "Warten auf die Prüfung"` gesetzt wird / Then zeigt `endstate` diesen neuen Vermerk weiterhin als „Läuft noch“ an.
- [x] **AC-4:** Given ein Workflow in phase7 im Auto-Modus ohne Auslieferung oder mit `ship_status` running / When `endstate` läuft / Then bleibt die Ausgabe wie bisher „Läuft noch“.
- [x] **AC-5:** Given ein ausgelieferter Workflow, der in eine frühere Phase zurückgesetzt wird / When `endstate` läuft / Then gilt er nicht mehr als ausgeliefert und zeigt wieder den gewohnten Stand.
- [x] **AC-6:** Given derselbe ausgelieferte Stand in phase7 / When Seitenleiste und Planansicht ihren Stand bilden / Then stehen beide auf „du bist dran“ und keine zeigt den wartenden Zustand.

## Dialog

### Runde 1
**Adversary:** Ich nehme an, die Regel greift nur im Testfall. Geprüft: eigene Lese- und Befehlszeilenproben in Wegwerf-Projekten, `tests/test_ship_endstate_1015.py` und `tests/test_ship_waiting_1011.py` (13 passed), `red.txt` als Gegenprobe.

**Implementierer:** Belege aus Code und Lauf.

- AC-1 CONFIRMED. `waiting` plus `ship_status == done` geht an `_end_state_shipped`; echter Lauf in phase7 liefert kind `you`, `/60-validate #10150 — ausgeliefert, …`. Vor dem Fix rot.
Code reference: core/hooks/workflow.py:636
- AC-2 CONFIRMED. Matrix über alle Phasen: jede frühere Phase zeigt die Du-Zeile mit ihrem nächsten Befehl und Hinweis; phase0 und phase8 unverändert. Vor dem Fix rot.
Code reference: core/hooks/workflow.py:644
- AC-3 CONFIRMED. Ein neuer Vermerk trägt `waiting_at` und gewinnt; ein Altvermerk ohne `waiting_at` gilt nicht.
Code reference: core/hooks/workflow.py:696
- AC-4 CONFIRMED. Nur `done` greift; ohne Marker, `running`, `open`, `failed`, `skipped` bleibt „Läuft noch“.
Code reference: core/hooks/workflow.py:636
- AC-5 CONFIRMED. Rücksprung per `phase` entfernt `ship_status`, `ship_at`, `ship_note`. Einschränkung bei `upgrade`, siehe F001.
Code reference: core/hooks/workflow.py:4561
- AC-6 CONFIRMED. Plan und Seitenleiste gehen über `end_state`; Seitenleiste `du`, Schlusszeile des Plans ist die Du-Zeile.
Code reference: core/hooks/workflow.py:635

### Runde 2
**Adversary:** Volle Zustimmung in Runde 1 ist verdächtig. Ich greife die Nebenwege an: autarker Auftrag, Auto-Freigabe, Direkt-Weg, Freitext-Schritte, fehlende Issue-Nummer, Fußzeilen-Prüfung, Statusvermerk, Phasenwechsel außerhalb von `phase`.

**Implementierer:** Belege.

- `self_driven`, auto-freigegebene phase4, `queue_next`/`autark`: jeweils Du-Zeile mit Befehl (core/hooks/workflow.py:636).
- Direkt-Weg und Auto-Freigabe-Schritt ohne Slash-Befehl: `/00-intake #N`, ohne Nummer `/00-intake` (core/hooks/workflow.py:645).
- `no_build_reason`: Du-Zeile mit `/99-reset #N`. Ohne Auto-Modus bleibt eine bestehende Du-Zeile unverändert.
- `footer_gate.py` mit der neuen Zeile: Exit 0, kein Widerspruch.
- Aufrufer von `_end_state_open` ist nur `end_state`; `_end_state_steps` ist der bisherige Rumpf (core/hooks/workflow.py:651).

Befunde (alle LOW, blockieren nicht; Folgearbeit als eigenes Issue):
- F001 (edge_case, core/hooks/workflow.py:5174): `cmd_upgrade` setzt die Phase zurück, ohne `ship_status` zu entfernen. Bestand schon vorher.
- F002 (anti_pattern, core/hooks/workflow.py:949): Plan zeigt bei `done` vor phase8 weiter „○ Ausliefern“ offen. Bestand schon vorher.
- F003 (edge_case, core/hooks/workflow.py:645): Kein Test für den Rückfall `/00-intake #N`; Verhalten per Probe korrekt.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Tests: 6167 passed, 0 failed, 9 übersprungen (`green-targeted.txt`); Prüfer selbst: 13 passed. Checklist 6/6, keine Regressionen.

## Geprüfte Dateien

- sha256:10559d76d15c07b2fc491816391cf09144bfcd29f328bad688ed2b88054f068b  core/hooks/workflow.py

## Prüfbasis

- base: a1281307f5f2533b14ed8a7910f42541e55a4134
- blob:1eeb3d85aa4340cb276c630aebd5b6d2d1401933  core/hooks/workflow.py
- fp:7365346801ebd116ef1e61733995d82e840c6965ff3b01c3c1be60df7378e935  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:10559d76d15c07b2fc491816391cf09144bfcd29f328bad688ed2b88054f068b  core/hooks/workflow.py

## Prüfbasis

- base: 11c494596f4320ec57f55d67184b26f15f7111e6
- blob:1eeb3d85aa4340cb276c630aebd5b6d2d1401933  core/hooks/workflow.py
- fp:7365346801ebd116ef1e61733995d82e840c6965ff3b01c3c1be60df7378e935  core/hooks/workflow.py
