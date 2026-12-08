---
entity_id: fix-836-startkosten
type: bugfix
created: 2026-12-08
updated: 2026-12-08
status: draft
version: "1.0"
tags: [token, cloud-agents, epic-734]
---

# Mini-Spec: Cloud-Agenten-Kopien mit Kurzbeschreibung (#836)

## Approval

- [ ] Approved

## Purpose

Lokale Sitzungen im Framework-Repo (und bei Konsumenten mit Cloud-Kopien) sehen jede Framework-Agentenbeschreibung doppelt: als Plugin-Agent `agent-os-openspec:<name>` und als Projekt-Agent `<name>` aus `.claude/agents/`. Die Kopien bleiben nötig (Cloud-Sitzungen laden keine Plugins; ein per SessionStart-Hook erzeugter Agent wird in derselben Sitzung nicht geladen, gemessen mit Claude Code 2.1.339). Die Kopie trägt deshalb nur noch eine Kurzbeschreibung; das spart rund 1,9 Tsd. Zeichen Startkontext je Sitzung.

## Source

- **File:** `scripts/sync_cloud_agents.py` — `render_agent(text, name=None)`, `plan()`
- **File:** `setup.py` — Konsumenten-Pfad ruft `render_agent(..., src.stem)`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `core/agents/*.md` | Quelle | einzige Quelle der Agenten |
| `scripts/release_check.py` | Prüfung | Zeile „Cloud-Agenten“ blockt bei Drift |

## Implementation Details

- Im Frontmatter der Kopie wird der Wert von `description:` ersetzt durch `Cloud-Kopie von agent-os-openspec:<name>`; Name aus `name:`, sonst Dateiname ohne `.md`.
- Mehrzeilige Beschreibungen (YAML-Blockstil `|`/`>` oder eingerückte Folgezeilen) werden vollständig ersetzt.
- Body, `model`, `tools`, Marker bleiben identisch; Dateien ohne Frontmatter unverändert wie bisher.
- `.claude/agents/` neu erzeugt.

## Expected Behavior

- **Input:** Agentendatei aus `core/agents/`
- **Output:** Kopie in `.claude/agents/` mit Kurzbeschreibung, sonst identisch
- **Side effects:** keine; Konsumenten bekommen die Kürzung beim nächsten `setup.py`-Lauf

## Acceptance Criteria

- **AC-1:** Given eine Quelle mit einzeiliger `description` / When `render_agent` sie kopiert / Then trägt die Kopie `description: Cloud-Kopie von agent-os-openspec:<name>` und ist sonst identisch zur Quelle (bis auf den Marker).
- **AC-2:** Given eine Quelle mit mehrzeiliger `description` (Blockstil oder Folgezeilen) / When kopiert / Then bleibt keine Zeile der alten Beschreibung übrig.
- **AC-3:** Given eine Quelle ohne `name:` / When kopiert / Then wird der Dateiname als Name verwendet.
- **AC-4:** Given das Repo nach dem Sync / When `sync_cloud_agents.py --check` und `release_check.py` laufen / Then melden beide „synchron“ und die Testsuite ist grün.

## Scope

- Im Repo: `scripts/sync_cloud_agents.py`, `setup.py`, `.claude/agents/*.md` (Generat), Tests, CHANGELOG, Version.
- Außerhalb (eigenes Issue henemm-infra#614, PO-freigegeben): gemeinsame Nutzer-CLAUDE.md für alle Rechner.
- Nicht im Scope: Plugin-Agenten selbst, Agenten-Inhalte.

## Test Plan

- `tests/test_cloud_agents_836.py`: einzeilige, Blockstil- und Folgezeilen-Beschreibung, Dateiname als Ersatzname, Datei ohne Frontmatter, Repo-Kopien bis auf `description` gleich der Quelle (AC-1 bis AC-3).
- `tests/test_cloud_agents_577.py` angepasst (Vergleich ohne `description`).
- Volle Suite über `scripts/release_check.py` (AC-4).

## Definition of Done

- AC-1 bis AC-4 erfüllt, volle Testsuite grün, `release_check.py` grün.
- CHANGELOG und Version 4.48.13, ausgeliefert und Release getaggt.

## Known Limitations

- In Cloud-Sitzungen sieht das Modell nur die Kurzbeschreibung; die Framework-Befehle nennen die Agenten-Typen ausdrücklich, daher ohne Wirkung auf den Ablauf.

## Changelog

- 2026-12-08: Initial (#836)
