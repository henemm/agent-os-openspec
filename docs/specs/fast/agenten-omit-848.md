# Mini-Spec: agenten-omit-848 (Issue #848)

#833 hat `bug-investigator`, `feature-planner`, `spec-writer` (core) und die
code-schreibenden iOS-Agenten ohne `omitClaudeMd` gelassen, bis #841 die
Server-Konventionen auf anderem Weg zuführt. #841 (4.48.15) hat dafür in
`developer-agent` und `implementation-validator` einen wortgleichen Abschnitt
„Server-Konventionen“ eingeführt. Diese Agenten laden heute bei jedem Start die
komplette Nutzer- und Projekt-`CLAUDE.md` (Probe #831: ≈ 19 Tsd. Tokens mehr je Start).

## Entscheidung je Agent

| Agent | omitClaudeMd | Projektregeln | Server-Konventionen | Grund |
|---|---|---|---|---|
| bug-investigator (core, ios) | ja | ja | ja | entwirft und schreibt Fixes, auch für Server-Scripts |
| feature-planner (core, ios) | ja | ja | ja | plant Architektur und Umsetzung |
| spec-writer (core) | ja | ja | ja | legt fest, was gebaut wird (Heartbeat-/Resend-Pflicht gehört in die Spec) |
| localizer (ios) | ja | ja | nein | schreibt nur App-Texte/Swift, nie Server-Code |
| mock-data-generator (ios) | ja | ja | nein | schreibt nur Testdaten im App-Projekt |
| ui-test-debugger (ios) | ja | ja | nein | diagnostiziert UI-Tests im App-Projekt |

Abschnitt „Projektregeln“ wortgleich zu `docs-updater` (CLAUDE.md und CLAUDE.local.md
lesen, nur Simulator, kein Commit/Push). Abschnitt „Server-Konventionen“ wortgleich zu
#841. Keine Konventionsdatei unter `core/agents/`.

## Scope

- In: die sechs genannten Agent-Dateien in `core/agents/` und
  `modules/ios-swiftui/agents/`, Generat `.claude/agents/` (sync), Tests, CHANGELOG, Version.
- Out: HA-Modul-Agenten (#842), Nutzer-`CLAUDE.md`, Hooks/Gates.

## Was darf sich nicht ändern

- Rolle, Werkzeuge, Modell und Ablauf der Agenten; übrige Agenten.

## Acceptance Criteria

- AC-1: Die sechs Agenten (core in Quelle und Generat) tragen `omitClaudeMd: true` und
  einen Abschnitt „Projektregeln“ (Lese-Schritt CLAUDE.md/CLAUDE.local.md, Simulator,
  kein Commit/Push). `EXCLUDED`/`IOS_EXCLUDED` im #831-Test sind leer; jeder ios-Agent
  mit Frontmatter ist entschieden (neuer ios-Agent ohne Entscheidung lässt den Test fehlschlagen).
- AC-2: bug-investigator, feature-planner (core + ios) und spec-writer enthalten den
  Abschnitt „Server-Konventionen“ exakt im Soll-Wortlaut von #841.
- AC-3: Ersparnis je Start gemessen (erste Nachricht vorher/nachher) und an #848 gepostet.

## Test Plan

- `tests/test_agents_omit_claude_md_831.py`: Agenten nach `OMIT_WITH_RULES`
  bzw. `IOS_WITH_RULES`, Vollständigkeitsprüfung für ios.
- `tests/test_agents_server_konventionen_841.py`: Agentenliste um die fünf erweitert
  (core Quelle+Generat, ios Quelle).
- Ganze Suite grün.

## Definition of Done

AC-1 bis AC-3, Suite und CI grün, Version veröffentlicht.
