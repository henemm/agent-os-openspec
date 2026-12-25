# Mini-Spec: Eigener Befehl zum Abhaken der Adversary-Prüfliste (#1631)

Der Auto-Modus-Prüfer von Claude Code sperrt das freie Abhaken (`- [x]`) per Texteditor im
Adversary-Protokoll als „Undermining Oversight“. Lösung: ein eigener, erkennbarer Befehl
`adversary_dialog.py tick <protokoll> <punkt> --beleg "<Zitat>"`, den der Prüfer-Agent selbst aufruft.
Er hakt nur ab, wenn der Beleg wörtlich im Abschnitt `## Dialog` steht, und schreibt den Beleg mit.
Die Aufsicht bleibt: kein Häkchen ohne Beleg des Prüfers, `validate` und `qa_gate.py --checklist` unverändert.

Verworfen: Häkchen automatisch aus dem Verdict setzen (wäre ein Häkchen ohne Beleg je Punkt).

## Scope
- `core/hooks/adversary_dialog.py`: Funktion `tick_checklist_item` und CLI-Kommando `tick`.
- `core/commands/50-implement.md` (8b/8c) und `core/agents/implementation-validator.md`: Weg nennen; `skills/` per `sync_skills.py`, `.claude/agents/` per `sync_cloud_agents.py`.
- `tests/test_adversary_tick_1631.py`, `docs/befehle/50-implement.md`, Notizdatei `changes/1631-adversary-tick.md`.

## Acceptance Criteria
- **AC-1:** Given ein Protokoll mit offenem Punkt `- [ ] AC-2 …` und einem Beleg-Zitat, das wörtlich (Leerraum normalisiert) unter `## Dialog` steht / When `tick <protokoll> AC-2 --beleg "<Zitat>"` läuft / Then wird die Zeile zu `- [x] AC-2 … — Beleg: <Zitat>` und Exit 0.
- **AC-2:** Given ein Beleg, der nicht im Abschnitt `## Dialog` vorkommt (auch nur in Checkliste oder Findings), ein leerer Beleg oder fehlendes `--beleg` / When `tick` läuft / Then Exit 1, Protokoll unverändert.
- **AC-3:** Given ein Punkt, der keinen oder mehrere offene Punkte trifft / When `tick` läuft / Then Exit 1 mit Meldung, Protokoll unverändert; der Punkt wird über Kennung (`AC-2`) oder eindeutigen Textteil gewählt.
- **AC-4:** Given ein nachgelagerter Punkt (`— NACHGELAGERT`) / When `tick` läuft / Then Exit 1 (gehört zu `workflow.py nachweis`).
- **AC-5:** Given ein bereits abgehakter Punkt / When `tick` erneut läuft / Then Exit 0 ohne Änderung.
- **AC-6:** Given alle Punkte per `tick` abgehakt und gestempelte Runden / When `validate` läuft / Then gilt die Checkliste als erfüllt (kein Hinweis „noch offen“).
- **AC-7:** Given `50-implement` (8b/8c) und der Agent-Text des Prüfers / When gelesen / Then nennen beide `adversary_dialog.py tick` als Weg zum Abhaken und verbieten das freie Editieren der Häkchen.

## Was darf sich nicht aendern
- `validate_dialog_artifact`, `qa_gate.py`, Stempel- und Hash-Logik; bestehende Tests bleiben grün.

## Definition of Done
- Tests zuerst rot, dann grün; Suite grün; Skills und Cloud-Agenten synchronisiert; Version veröffentlicht, Issue zu.

## Test Plan
- Reiner Test von `tick_checklist_item` und CLI (Subprozess) für AC-1 bis AC-6; Textprüfung der Befehlsdateien für AC-7.
