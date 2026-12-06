# Context: feat-742-fast-track-standard (Issue #742, Epic #734 Abschnitt D)

## Request Summary

- `/00-intake` wählt Fast Track als Standard; voller Prozess nur bei echtem Risiko (Datenverlust, Sicherheit, Kundenwirkung). Kriterien kurz und prüfbar im Befehlstext, mit Beispielen je Stufe.
- `/60-validate`: statt vier Validierungs-Agenten ein Testlauf plus ein Prüfer. Adversary bleibt.
- Konsumenten-Projekte können den alten Umfang per Einstellung behalten (kein Breaking Change).
- Vorher/Nachher in Tokens je Issue mit `scripts/token_report.py` (#738).
- Vorbedingung erfüllt: #738, #739, #740 sind geschlossen (Stand `origin/main` 4.38.0).

## Related Files

| Datei | Rolle |
|---|---|
| `core/commands/00-intake.md` (90 Z.) | Einstufung: heute „Summe 0 → Fast Track, Summe ≥ 1 → voller Prozess“ (Z. 15–17), „Fast Track nur bei Summe 0 — im Zweifel höher bewerten“ (Z. 66) |
| `core/commands/60-validate.md` (127 Z.) | Step 1: vier Haiku-Agenten (TEST CHECK, SPEC COMPLIANCE, REGRESSION CHECK, SCOPE CHECK), Z. 19–28 |
| `docs/befehle/00-intake.md`, `docs/befehle/60-validate.md` | Hintergrund; `60-validate.md` Z. 285–315 enthält den Langtext der vier Agenten bereits („Wortlaut vor #678“) |
| `skills/00-intake/SKILL.md`, `skills/60-validate/SKILL.md` | Generat aus `core/commands` (`python3 scripts/sync_skills.py`), nie direkt editieren |
| `core/hooks/workflow.py` | Auskunfts-Kommandos nach Muster `cmd_autonomy` (Z. 6175), `cmd_auto_ship`; Config über `trusted_config()` (Z. 2418); Registrierung in der Kommando-Tabelle (Z. 7461) |
| `docs/WORKFLOW_GUIDE.md` Z. 74–75, `docs/architektur.md` Z. 177, `templates/agent_orchestration.md` Z. 153 | Nennen die alte Regel bzw. „4x Haiku“ |
| `tests/test_autonomy_kette_472.py` Z. 94 | verlangt wörtlich „Fast Track nur bei Summe 0“ |
| `tests/test_foreground_checkers_83.py` Z. 21–28 | verlangt die vier Agent-Zeilen in `60-validate` (Befehl und Skill) |
| `tests/test_intake_two_tracks_254.py`, `test_intake_bugs_250a1.py`, `test_commands_slim_674/677/678/740.py`, `test_skills_sync.py` | Struktur- und Budget-Tests der Befehlstexte (zwei Start-Blöcke, Byte-Budgets, Sync) |
| `scripts/token_report.py` | `--since`, `--baseline N,N,...` liefert Neu-Tokens je Issue |

## Existing Patterns

- Schalter für Befehlstexte sind Auskunfts-Kommandos, die genau `SCHLÜSSEL=wert` drucken, nie scheitern (Exit 0) und einen sicheren Standard haben (`workflow.py autonomy`, `auto-ship`, `deploy-config`, `chain`).
- Befehlstext kurz, Begründung und Langtexte in `docs/befehle/<befehl>.md` (#674–#678, #740). Byte-Budgets werden getestet.
- Kein Hook erzwingt Score → Track: `--score` dient nur Zeitschätzung (#620); `--type feature-fast|feature` wählt der Befehlstext. Kein Hook kennt die vier Validierungs-Agenten (nur Tests auf den Wortlaut).

## Dependencies / Dependents

- `qa_gate.py --run` ist der Testlauf (volle Suite, stempelt den Lauf, #404); bleibt unverändert.
- Fast Track: Phasen 3→4→6→8, keine Kontext-/Analyse-Phase, kein eigenes TDD-RED, kein Adversary; Spec + Freigabe, Rebase-Gate, Secrets Guard, Stop-Lock bleiben.
- Konsumenten-Projekte lesen die Befehlstexte aus dem Plugin; Einstellungen liegen in deren wirksamer Config (`openspec.yaml` bzw. `config.yaml`).

## Risks

- Mehr Aufgaben ohne Adversary: gewollt (Epic-Leitlinie), abgefedert durch die drei Risikofragen mit „im Zweifel Ja“.
- Autarker Auftrag (#622): die wirksame Gate-Config (`config.yaml` im Repo-Root) wird NICHT geändert; die neuen Schlüssel haben eingebaute Standardwerte und werden in der Doku beschrieben.
- Byte-Budgets der Befehlstexte: neue Texte dürfen die Budgets aus #740 nicht reißen.

## Analysis

### Art

Feature (Prozessänderung in Anweisungstexten plus ein kleines Auskunfts-Kommando).

### Ansatz

1. **Einstufung nach Risikofragen statt Punktsumme.** `00-intake` bekommt eine Tabelle mit drei Ja/Nein-Fragen (Datenverlust, Sicherheit, Kundenwirkung), je ein Beispiel für „voller Prozess“ und für „Fast Track“. Alle Nein → Fast Track, unabhängig von der Größe; im Zweifel bei einer Risikofrage Ja. Die Punkttabelle (0–6) bleibt, dient aber nur noch `--score` (Zeitschätzung, Modellwahl, Tiefe im vollen Prozess).
2. **Validierung schlank.** `60-validate` Step 1: der Hauptkontext führt den Testlauf selbst aus (`qa_gate.py --run`, deckt Tests und Regression ab), dazu EIN Prüf-Agent (Haiku, Vordergrund) für Anforderungen (jedes AC) und Umfang (Dateien außerhalb der Spec, Größe). Aus vier Agenten wird einer.
3. **Einstellung für den alten Umfang.** Neues Auskunfts-Kommando `workflow.py process-mode` druckt `INTAKE_RULE=risk|score` und `VALIDATE_AGENTS=slim|full`. Quelle: `trusted_config()`, Schlüssel `intake.track_rule` und `validate.agents`. Nur die exakten Werte `score` bzw. `full` schalten auf das alte Verhalten; alles andere (fehlend, Tippfehler, unlesbare Config) ergibt den neuen Standard. Bei `score` gilt die alte Regel „Fast Track nur bei Summe 0“, bei `full` der Vier-Agenten-Block aus `docs/befehle/60-validate.md`.
4. **Doku und Tests nachziehen**, Skills neu generieren, Version 4.39.0 und CHANGELOG im selben PR (Einzel-Auslieferung).

### Betroffene Dateien

MODIFY: `core/commands/00-intake.md`, `core/commands/60-validate.md`, `core/hooks/workflow.py`, `docs/befehle/00-intake.md`, `docs/befehle/60-validate.md`, `docs/WORKFLOW_GUIDE.md`, `docs/architektur.md`, `templates/agent_orchestration.md`, `tests/test_autonomy_kette_472.py`, `tests/test_foreground_checkers_83.py`, `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` (Versionszeile), Generate (`skills/*/SKILL.md`, ggf. `.claude/commands`).
CREATE: `tests/test_fast_track_standard_742.py`.

### Risiko

Niedrig bis mittel: überwiegend Anweisungstext; der einzige Code ist ein lesendes Auskunfts-Kommando ohne Gate-Wirkung. Adversary-Risikostufe folgt mechanisch aus der Dateiliste (`workflow.py` = Hook-Code).

### Messung (AC 3)

Vorher (Report vom 2026-12-06, seit 2026-11-20): Median 968.610 Neu-Tokens je Issue über #700, #738, #739, #740 (Maximum 1.838.408 bei #739). Nachher: Wert dieses Issues und des Folge-Issues #741 (erstes unter den neuen Regeln) mit demselben Report; beides im Abschlusskommentar von #742 bzw. #741.
