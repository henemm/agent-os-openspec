---
entity_id: close-self-1574
type: feature
created: 2026-12-25
updated: 2026-12-25
status: draft
version: "1.0"
workflow: close-self-1574
tags: [sitzung, schliessen, server, herdr]
---

# Sitzung schließt sich selbst, auch auf dem Server (Issue #1574)

## Approval

- [ ] Approved

## Purpose

Auf dem Server gibt es kein App-Fenster, `herdr-app do space.close` läuft dort ins Leere und fertige Sitzungen bleiben als `done` stehen. Neu entscheidet ein Befehl `workflow.py close-self` selbst, wie die eigene Sitzung beendet wird.

## Source

- **File:** `core/hooks/selbst_schliessen.py` (neu), `core/hooks/workflow.py` (Befehl `close-self`), `core/hooks/herdr_env.py`, `core/agents/leitstand.md`, `docs/bedienung.md`
- **Identifier:** `plan`, `main`, `cmd_close_self`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `hc get` / `hc kill` | CLI | Bereichs-Kennung lesen, eigenes Terminal beenden |
| `herdr-app do space.close` | CLI | Bereich schließen, nur mit App-Fenster |
| #1312 | issue | Nachfolgerin im selben Bereich darf nicht mitgeschlossen werden |

## Scope

- **Affected Files:** siehe Source, dazu `tests/test_close_self_1574.py`
- **Estimated Changes:** ~90 LoC App-Code

## Implementation Details

`workflow.py close-self [--same] [--delay N] [--dry-run]` wählt den Weg und startet ihn losgelöst nach `N` Sekunden (Standard 10, höchstens 120):

1. Ohne App-Socket (`~/.config/herdr-app/herdr-app.sock`, überschreibbar mit `HERDR_APP_SOCK`), ohne Bereichs-Kennung, mit `--same` oder wenn im Bereich weitere Terminals laufen (`hc ls --json`): `hc kill $HC_TERMINAL_ID`.
2. Sonst, nur wenn kein weiteres Terminal im Bereich liegt: `herdr-app do space.close --id <Kennung> --confirmed true`, Kennung aus `hc get $HC_TERMINAL_ID` (`labels["herdr.space"]`). Nie ohne `--id`.

Ausgabe: `CLOSE=hc-kill` oder `CLOSE=space-close`, `COMMAND=<Befehl>`. Ohne `HC_TERMINAL_ID`: Fehler, Exit 1. Die Texte in `herdr_env.py`, `leitstand.md` und `docs/bedienung.md` verweisen auf den Befehl. Die globale Regel in `henemm-infra` wird als nachgelagertes Kriterium (AC-6) nachgezogen.

## Acceptance Criteria

- **AC-1:** Ohne App-Socket liefert `close-self --dry-run` `CLOSE=hc-kill` mit `hc kill <eigenes Terminal>`, nie `space.close`.
- **AC-2:** Mit App-Socket und Bereichs-Kennung, wenn die eigene Sitzung allein im Bereich ist, liefert er `CLOSE=space-close` mit `--id <Kennung> --confirmed true`; fehlt die Kennung, fällt er auf `hc kill` zurück, nie `space.close` ohne `--id`.
- **AC-3:** Untersitzungen und Nachfolgerin im selben Bereich bleiben bestehen (#1312): sind im Bereich (`hc ls --json`, Label `herdr.space`) weitere Terminals außer dem eigenen, oder ist `--same` gesetzt, gilt `hc kill` nur für das eigene Terminal, nie `space.close`. Test mit simuliertem `hc ls`.
- **AC-4:** Der Start-Hinweis (`herdr_env.py`), `core/agents/leitstand.md` und die Übergabe-Texte nennen `close-self` und bleiben unter der Längengrenze von 800 Zeichen.
- **AC-5 (nachgelagert, nach Veröffentlichung):** Echter Beleg auf dem Server: eine fertige Sitzung ist nach `close-self` höchstens 30 Sekunden später aus `hc ls` verschwunden; Beleg als Issue-Kommentar.
- **AC-6 (nachgelagert):** Die globale Regel in `henemm-infra/claude-global/CLAUDE.md` („Nachfolgerin schließt die Vorgängerin immer“) nennt `close-self`; Änderung dort per PR samt Verteilung (`claude-global-verteilen.sh`), mit Verweis auf #1574. Das Issue bleibt bis dahin offen.

## Abgrenzung `handoff --close-prev`

`handoff --close-prev` schließt eine fremde Sitzung (die Vorgängerin) von außen, nicht die eigene; `close-self` kann das nicht ersetzen und `close-prev` bleibt unverändert (Weg über `hc`/Bridge mit Nachprüfung, #706). Beide Wege gelten nebeneinander: die Vorgängerin schließt sich nach der Übergabe mit `close-self` selbst, die Nachfolgerin sichert mit `--close-prev` nach. Nur die Hinweistexte der Übergabe verweisen für das Schließen der eigenen Sitzung auf `close-self`.

## Expected Behavior

Eine fertige Sitzung ruft am Ende `workflow.py close-self` auf und verschwindet kurz danach, auf jedem Rechner, ohne dass jemand von Hand eingreift.

## Known Limitations

Der Echtbeleg (AC-5) wird nach der Auslieferung mit einer Testsitzung auf dem Server erbracht.

## Changelog

- 2026-12-25: Initial

## Definition of Done

- [ ] Tests zu AC-1 bis AC-4 grün; AC-5 und AC-6 nachgelagert nach Veröffentlichung, Issue bleibt bis dahin offen; Notizdatei in `changes/`, Anleitung angepasst.

## Test Plan

`tests/test_close_self_1574.py`: `plan()` je Fall (ohne Socket, mit Socket allein im Bereich, ohne Kennung, `--same`, weitere Terminals im Bereich) und Start-Hinweis-Länge; AC-5 per Echtlauf auf dem Server nach Veröffentlichung.
