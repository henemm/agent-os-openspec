# Adversary Dialog — spawn-gate-nachpruefung-1643
Spec: docs/specs/fast/spawn-gate-nachpruefung-1643.md
Datum: 2026-12-26 00:08

## Checkliste
- [x] **AC-1:** Urteile [BROKEN x4, VERIFIED] mit fälliger Nachprüfung: `limit_reached` liefert None (Start erlaubt); dasselbe für [BROKEN x3, VERIFIED]. — Beleg:
Code reference: core/hooks/agent_spawn_gate.py:86
- [x] **AC-2:** Urteile [BROKEN x4, VERIFIED] ohne fällige Nachprüfung (oder ohne recheck-Funktion): Start bleibt gesperrt; nach einem weiteren VERIFIED ohne Fälligkeit ebenfalls. — Beleg:
Code reference: core/hooks/agent_spawn_gate.py:86
- [x] **AC-3:** Drei BROKEN mit BROKEN zuletzt bleiben gesperrt, auch wenn die Nachprüfung als fällig gemeldet wird; alle bisherigen Tests (#578, #1006, #1081) bleiben grün. — Beleg:
Code reference: core/hooks/agent_spawn_gate.py:91

## Dialog

### Runde 1
**Adversary:** AC-1:
Code reference: core/hooks/agent_spawn_gate.py:86 — bei VERIFIED zuletzt und offener Nachprüfung kommt None, vor der BROKEN-Zählung; gilt für x3 und x4. AC-2:
Code reference: core/hooks/agent_spawn_gate.py:89 — ohne Fälligkeit, ohne recheck oder bei werfendem recheck bleibt der VERIFIED-Sperrgrund; ein zweites VERIFIED ohne Fälligkeit bleibt gesperrt. AC-3:
Code reference: core/hooks/agent_spawn_gate.py:91 — bei BROKEN zuletzt wird der VERIFIED-Zweig nie betreten, `broken >= 3` sperrt auch bei fälliger Nachprüfung. Konsistenz:
Code reference: core/hooks/workflow.py:415 — `_recheck_open` ohne Drei-BROKEN-Sperre, damit `next_step` die Auto-Nachprüfung anbietet. 79 Tests (1643, 578, 1006, 1081) grün. Befunde: keine. VERDICT: VERIFIED.
**Implementierer:** Alter Test test_drei_broken_bleiben_gesperrt (tests/test_adversary_nachpruefung_1006.py:584) kodierte das abgelöste Verhalten und wurde bewusst auf test_drei_broken_dann_verified_nachpruefung_erlaubt_1643 umgestellt (Tech-Lead-Entscheidung).

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

**VERIFIED**

## Geprüfte Dateien

- sha256:b418f28684509bc468b732a5c155a378557b7aec66fc8c3d3ae318e443f9f473  core/hooks/agent_spawn_gate.py
- sha256:f2b57a31b0f401f8f0eb0ec305a3e48a964588fd1be633e062e98ee867645fb9  core/hooks/workflow.py

## Prüfbasis

- base: 9c83bb8c7dc2637eae24f44ed73bbdfec5570ea8
- blob:71a8275a7f1428a1519136d2dc218398757f4d5b  core/hooks/agent_spawn_gate.py
- blob:6341d10fba96a96dbc2b9549aa59ceb9444f3276  core/hooks/workflow.py
- fp:bf6a1e6ab8aec2938e1582b4a2b00a96860b659503df3fd676ba34a273aa1033  core/hooks/agent_spawn_gate.py
- fp:28c68ff059ac10df0223a0e4fe8c57d775f37732b56f062b021b811af5335575  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:b418f28684509bc468b732a5c155a378557b7aec66fc8c3d3ae318e443f9f473  core/hooks/agent_spawn_gate.py
- sha256:f2b57a31b0f401f8f0eb0ec305a3e48a964588fd1be633e062e98ee867645fb9  core/hooks/workflow.py

## Prüfbasis

- base: 9c83bb8c7dc2637eae24f44ed73bbdfec5570ea8
- blob:71a8275a7f1428a1519136d2dc218398757f4d5b  core/hooks/agent_spawn_gate.py
- blob:6341d10fba96a96dbc2b9549aa59ceb9444f3276  core/hooks/workflow.py
- fp:bf6a1e6ab8aec2938e1582b4a2b00a96860b659503df3fd676ba34a273aa1033  core/hooks/agent_spawn_gate.py
- fp:28c68ff059ac10df0223a0e4fe8c57d775f37732b56f062b021b811af5335575  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:b418f28684509bc468b732a5c155a378557b7aec66fc8c3d3ae318e443f9f473  core/hooks/agent_spawn_gate.py
- sha256:f2b57a31b0f401f8f0eb0ec305a3e48a964588fd1be633e062e98ee867645fb9  core/hooks/workflow.py

## Prüfbasis

- base: 9c83bb8c7dc2637eae24f44ed73bbdfec5570ea8
- blob:71a8275a7f1428a1519136d2dc218398757f4d5b  core/hooks/agent_spawn_gate.py
- blob:6341d10fba96a96dbc2b9549aa59ceb9444f3276  core/hooks/workflow.py
- fp:bf6a1e6ab8aec2938e1582b4a2b00a96860b659503df3fd676ba34a273aa1033  core/hooks/agent_spawn_gate.py
- fp:28c68ff059ac10df0223a0e4fe8c57d775f37732b56f062b021b811af5335575  core/hooks/workflow.py
