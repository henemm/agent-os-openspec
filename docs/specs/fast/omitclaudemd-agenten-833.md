# Mini-Spec: omitclaudemd-agenten-833 (Issue #833)

#831 (4.48.10) startet vier Fast-Track-Agenten mit `omitClaudeMd: true` (Start 2,5 statt
21 Tsd. Tokens). Die übrigen Agenten laden weiter `~/.claude/CLAUDE.md` und die
Projekt-CLAUDE.md. Jeder Agent wird hier einzeln entschieden: umstellen (mit oder ohne
Lese-Schritt „Projektregeln“) oder begründet ausnehmen. Leitplanke #841: die
Nutzer-CLAUDE.md trägt Server-Konventionen (Heartbeat Readiness statt Liveness, Versand nur
über Resend, Secrets-Ablage); Agenten, die für Konsumentenprojekte Lösungen entwerfen oder
Code schreiben, werden erst umgestellt, wenn #841 diese Konventionen anders zuführt.

## Entscheidung je Agent

| Agent | Entscheidung | Grund |
|---|---|---|
| analysis-challenger | umstellen + Projektregeln | prüft eine Analyse, schreibt nichts; Projektkontext reicht |
| bug-intake | umstellen + Projektregeln | Aufnahme und Duplikatsuche, kein Code |
| external-validator | umstellen, ohne Lese-Schritt | absichtlich blind (nur Spec und laufende App) |
| fresh-eyes-inspector | umstellen, ohne Lese-Schritt | absichtlich ohne Kontext (nur Screenshot) |
| spec-validator | umstellen, ohne Lese-Schritt | Formprüfung einer Spec-Datei |
| test-runner (core + ios) | umstellen + Projektregeln | führt Tests aus; Testbefehle aus Projekt-CLAUDE.md, Geräte-Regel |
| user-story-planner | umstellen + Projektregeln | Nutzerbedarf, keine Technik |
| implementation-validator (ios) | umstellen + Projektregeln | ersetzt beim Installieren den Core-Agenten (Befund #831) |
| bug-investigator (core + ios) | ausgenommen | entwirft Fixes für Konsumentenprojekte (#841) |
| feature-planner (core + ios) | ausgenommen | entwirft Architektur und Umsetzung (#841) |
| spec-writer | ausgenommen | legt fest, was gebaut wird; fehlende Heartbeat-/Resend-Pflicht ginge in die Spec (#841) |
| localizer, mock-data-generator, ui-test-debugger (ios) | ausgenommen | schreiben Code im Konsumentenprojekt (#841) |
| Agenten in modules/home-assistant | ausgenommen | haben kein Frontmatter, werden von Claude Code nicht als Agent geladen; eigenes Issue |

Der Abschnitt „Projektregeln“ (neu und in den drei Agenten aus #831) nennt künftig
`CLAUDE.md` und, falls vorhanden, `CLAUDE.local.md` im Projektwurzelordner (Befund
Gegenprüfung #831: `omitClaudeMd` blendet auch `CLAUDE.local.md` aus), dazu Geräte-Regel
(nur Simulator) und kein Commit/Push.

## Scope

- In: `core/agents/*.md`, Generat `.claude/agents/`, `modules/ios-swiftui/agents/`
  (implementation-validator, test-runner), Test, `docs/architektur.md`, CHANGELOG, Version.
- Out: Hooks/Gates, Hauptsitzung, Zuführung der Server-Konventionen (#841), HA-Modul-Agenten.

## Was darf sich nicht ändern

- Rolle, Werkzeuge, Modell und Ablauf aller Agenten.
- Generat bleibt wortgleich zur Quelle (`sync_cloud_agents.py --check`).

## Acceptance Criteria

- AC-1: Jeder Agent in `core/agents/` (Quelle und Generat) trägt `omitClaudeMd: true` oder
  steht in der Ausnahmeliste des Tests mit Grund; ein neuer Agent ohne Entscheidung lässt den
  Test fehlschlagen. Ausgenommene tragen das Feld nicht.
- AC-2: Alle umgestellten Agenten mit Lese-Schritt (inkl. der drei aus #831 und der zwei
  ios-Agenten) haben den Abschnitt „Projektregeln“ mit `CLAUDE.md`, `CLAUDE.local.md`,
  Geräte-Regel, Simulator, Commit- und Push-Verbot.
- AC-3: Frontmatter bleibt gültiges YAML mit `name`, `tools` (Core zusätzlich `model`).

## Test Plan

- `tests/test_agents_omit_claude_md_831.py` erweitert (vollständige Entscheidungstabelle,
  ios-Agenten, `CLAUDE.local.md`).
- Generat-Prüfung und ganze Suite grün.

## Definition of Done

- AC-1 bis AC-3 erfüllt, Suite und CI grün, Version veröffentlicht.
- Entscheidungstabelle als Kommentar an #833; Issue für die HA-Modul-Agenten ohne Frontmatter.
