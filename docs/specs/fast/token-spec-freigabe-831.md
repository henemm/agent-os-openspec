# Mini-Spec: token-spec-freigabe-831 (Issue #831)

Jeder Teilagent lädt beim Start `~/.claude/CLAUDE.md` (≈37 Tsd. Zeichen) und die
Projekt-CLAUDE.md, obwohl er davon fast nichts braucht. Gemessen (Befund-Kommentar an
#831): erste Nachricht aller Kontexte = 31 % aller Neu-Tokens; Probe mit Claude Code
2.1.332: Teilagent mit `omitClaudeMd: true` startet mit 2.459 statt 21.418 Tokens.
Die Spec-Phase-Spitze (0,9 Mio.) war Issue-Inhalt von #817, die Freigabe-Phase ist der
Start der Nachfolge-Sitzung; beide werden als Folge-Issues behandelt.

## Scope

- In: die vier Teilagenten des Fast Track — `developer-agent`, `implementation-validator`,
  `po-briefer`, `docs-updater` (Quelle `core/agents/`, Generat `.claude/agents/`).
- Out: übrige Agenten, Hauptsitzung, Konnektor-Einstellung, Übergabe-Mechanik,
  `~/.claude/CLAUDE.md` (Folge-Issues unter Epic #734).

## Was ändert sich

- Frontmatter der vier Agenten bekommt `omitClaudeMd: true` (Claude Code ≥ 2.1.271;
  ältere Versionen ignorieren das Feld, Verhalten wie bisher).
- `developer-agent`, `implementation-validator`, `docs-updater` bekommen am Anfang einen
  kurzen Abschnitt „Projektregeln“: zuerst die `CLAUDE.md` im Projektwurzelordner lesen
  (Projektregeln, Build- und Testbefehle) und befolgen; dazu die zwei Regeln aus der
  Nutzer-CLAUDE.md, die für Teilagenten gelten: nichts auf echten Geräten des Nutzers
  ausführen (nur Simulator), kein Commit/Push.
- `po-briefer` bekommt keinen Lese-Schritt (liest nur Spec und Issue; seine Sprachregeln
  stehen in der eigenen Definition).
- `.claude/agents/` neu generiert (`scripts/sync_cloud_agents.py`).
- CHANGELOG, Version (Patch).

## Was darf sich nicht ändern

- Rolle, Werkzeuge, Modell und Ablauf der vier Agenten.
- Übrige Agenten und alle Hooks/Gates.
- Cloud-Kopien bleiben wortgleich zur Quelle (Generat-Prüfung grün).

## Acceptance Criteria

- AC-1: Die vier Agenten (Quelle und Generat) tragen `omitClaudeMd: true` im Frontmatter;
  das Frontmatter bleibt gültiges YAML mit `name`, `model`, `tools`.
- AC-2: `developer-agent`, `implementation-validator`, `docs-updater` nennen den
  Lese-Schritt für die Projekt-`CLAUDE.md`, die Geräte-Regel und das Commit-Verbot.
- AC-3: Im echten Lauf enthält das Transcript eines so gestarteten Agenten kein
  `instructions`-Attachment; seine erste Nachricht hat höchstens 15 Tsd. Tokens
  cache_create (bisher ≈30 Tsd. je po-briefer/docs-updater).

## Test Plan

- Unit-Test `tests/test_agents_omit_claude_md_831.py`: AC-1 und AC-2 für Quelle und
  Generat (liest Frontmatter mit `yaml`, prüft Pflichtfelder und Abschnitt).
- Bestehende Generat-Prüfung (`sync_cloud_agents.py --check` bzw. zugehöriger Test) grün.
- AC-3: echter Lauf eines `po-briefer` im Validate-Schritt, Transcript ausgewertet.

## Definition of Done

- AC-1 bis AC-3 erfüllt, ganze Testsuite grün, CI grün.
- Version veröffentlicht, Befund und Folge-Issues an #831 verlinkt.

## Nachmessung

Nach drei Fast-Issues auf dem neuen Stand: erste Nachricht je Teilagent und Neu-Tokens je
Issue mit `token_report.py`, Ergebnis an #831.
