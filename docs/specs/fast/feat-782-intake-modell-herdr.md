# Mini-Spec: feat-782-intake-modell-herdr (Issue #782)

Intake setzt das Modell sofort: weicht das für die Aufgabe gewählte Modell vom
Modell der laufenden Sitzung ab, übergibt `/00-intake` direkt nach `workflow.py start`
per herdr an eine frische Sitzung mit `--model <gewählt>` und endet selbst.

## Was ändert sich

- **`config.yaml`** (Framework-Repo): `autonomy.session_model` eingeschaltet:
  `default: sonnet`, `deep: opus` (deep wie bisher nur Stufe 4-6 für `/20-analyse`
  und `/30-write-spec`).
- **Fable-Sperre in `_session_model`** (`core/hooks/workflow.py`): ein gewählter Wert,
  der `fable` enthält (Groß-/Kleinschreibung egal), wird nie zurückgegeben. Ist `deep`
  Fable → `default`; ist `default` Fable → `None` (Start ohne `--model`). Gilt damit für
  alle Übergaben, nicht nur den Intake.
- **Neues Kommando `workflow.py model-switch [--start]`**:
  - Ziel-Modell = `_session_model(NEXT, State)` mit NEXT = Folgebefehl des aktiven
    Workflows (wie `handoff --same`).
  - Laufendes Modell = Feld `message.model` der jüngsten Assistenten-Zeile im eigenen
    Transcript (`session_transcript_path()`); Vergleich über die Familie
    (`sonnet`, `opus`, `haiku`, `fable`; sonst der volle Name kleingeschrieben).
  - Ausgabe: `TARGET=<modell>|none`, `CURRENT=<modell>|unknown`,
    `SWITCH=yes|no|hint`, bei `--start` und `SWITCH=yes` zusätzlich die Zeilen von
    `handoff --same --start` (`STARTED=…`, ggf. `FOOTER=…`).
  - `SWITCH=no`, wenn kein Ziel konfiguriert, laufendes Modell unbekannt, oder
    Familie gleich (keine Übergabe).
  - `SWITCH=hint`, wenn das Modell abweicht, aber kein herdr-Weg möglich ist (Cloud,
    keine Pane, `AUTONOMY` nicht auto): kein Start, kein Abbruch; zusätzlich
    `HINT=<ein Satz>` für die Schlusszeile.
  - `SWITCH=yes` + `--start`: Start über den bestehenden Weg `_handoff_same_start`
    (eigener Arbeitsbereich, gleicher Worktree, Modell wie dort aus `_session_model`).
  - Wirft nie; Exit 0.
- **`/00-intake` Step 3** (`core/commands/00-intake.md` → generiertes Skill): eine
  zusätzliche Zeile: nach dem Start `$WF model-switch --start`; bei `STARTED=yes` Turn
  mit der `FOOTER=`-Zeile beenden (Phase nicht beginnen), bei `SWITCH=hint` den Satz in
  die Schlusszeile, sonst weiter. Befehlstext bewusst knapp (Folge-Issue #781).
- **Doku**: `docs/modell-je-sitzung.md` Abschnitt „Sofort beim Intake (#782)“ und
  Fable-Sperre; CHANGELOG, Version 4.45.0.

## Was darf sich nicht ändern

- Ohne `autonomy.session_model` (Konsumenten-Projekte): `model-switch` meldet
  `SWITCH=no`, Intake läuft wie bisher weiter (kein Breaking Change).
- Bestehende Übergaben (`handoff --start`, `handoff --same --start`) wählen das Modell
  unverändert, außer dass Fable nie mehr gewählt wird.
- Kein Gate, kein Hook-Blockierverhalten ändert sich.

## Manuelle Test-Schritte

1. In einer Opus-Sitzung im herdr `/00-intake #<N>` mit Fast-Track-Ergebnis: neue
   Sonnet-Sitzung als eigener Arbeitsbereich, alte endet mit ⏳.
2. In einer Sonnet-Sitzung: keine Übergabe, Intake läuft weiter.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] Fake-herdr: Transcript mit `claude-opus-…`, Ziel `sonnet` → `SWITCH=yes`,
      Startbefehl enthält `--model sonnet`, Start mit `workspace=True`.
- [ ] Transcript mit `claude-sonnet-…`, Ziel `sonnet` → `SWITCH=no`, kein Start.
- [ ] `default: fable` → `_session_model` gibt `None`; `deep: fable` bei Stufe 4-6 → `default`.
- [ ] Ohne `session_model`-Block → `TARGET=none`, `SWITCH=no`.
- [ ] Abweichung ohne herdr-Pane → `SWITCH=hint`, kein Start.
- [ ] Transcript fehlt → `CURRENT=unknown`, `SWITCH=no`.
