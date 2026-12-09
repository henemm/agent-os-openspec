# Mini-Spec: wortlaut-tests-827 (Issue #827)

26 Testfunktionen in 15 Dateien prüfen Prosa-Wortlaut in Befehls-, Agenten-, Spec- und
Kommentartexten (Intake, Typen, Freigabe, Ampel, Spec-Freeze, Phase-Listener) und brechen bei
harmlosen Umformulierungen. Folge aus #817 (Kategorie C der Bestandsliste
`docs/tests/wortlaut-inventar-817.md`), Teil von Epic #734. Entscheidung je Test nach der Spalte
„Vorschlag“ der Bestandsliste (Vorbild #823, #826). #825 läuft parallel an anderen Testdateien
(keine Überschneidung außer CHANGELOG/Version).

## Scope

- In: die 26 Testfunktionen aus Issue #827, eingefrorene Kopie der Legacy-Spec fix-230 samt
  Briefing unter `tests/fixtures/legacy_briefing_230/`, Begründungen der Streichungen in
  `docs/artifacts/wortlaut-tests-827/streichungen.md`, CHANGELOG, Patch-Version.
- Out: übrige Kategorie-C-Tests (#825 und andere), jeder Hook-, Befehls-, Agenten-, Doku-,
  Spec- oder Vorlagentext.

## Was ändert sich

Regel (aus #817): Wortlaut bleibt nur, wenn er (a) wörtlich beim PO ankommt oder (b) von Code
gelesen wird.

- **test_intake_bugs_250a1.py**: Bug-Vorprüfung prüft nur `gh issue list` und `STOP` im
  Intake-Text (kein Überschriften-Anker, keine Reihenfolge); `test_known_cause_means_low_uncertainty`
  gestrichen (reine Prosa-Regel); im Verbots-Test bleibt nur das Flag `--type bug`.
- **test_intake_two_tracks_254.py**: „1 Runde“- und „Full Process“-Verbot gestrichen (AC #254
  erfüllt); Mindestrunden-Test prüft stattdessen den Befehlsaufruf `adversary_dialog.py risk`.
- **test_fast_track_standard_742.py**: Risikofragen als Zeilenformat `<Frage>: Ja|Nein` (Ausgabe
  an den PO, Kommentar `# Wortlaut bewusst festgeschrieben (#817)`), ohne Ankersatz, Tabellenkopf
  und Überschriften-Anker; process-mode-Test nur `workflow.py process-mode` und
  `INTAKE_RULE=score`; Vier-Agenten-Test sucht die Descriptions in ganz
  `docs/befehle/60-validate.md`.
- **test_bug_typ_entfernt_333.py**: Verbotsliste nur Schnittstellen-Tokens (`--type bug`,
  `/00-bug`, `bug_fix.require_tdd`, `bug_fix.max_files`).
- **test_direct_track_781.py**: nur die drei `start … --type`-Blöcke und `workflow.py upgrade`.
- **test_issue_claim_461.py**: nur `--uebernehmen` und Sync-Check.
- **test_issue_number_513.py**: Anker `workflow.py add-artifact` statt Überschrift.
- **test_spur_591.py**: `--spur <name>` und `spur:<name>` irgendwo in Befehl und Skill, Sync-Check.
- **test_ampel_kalibrierung_485.py**: beide Prosa-Tests gestrichen (Ampel-Parser-Schnittstelle
  sichert test_spec_ampel_470, Verhalten `parse_ampel`/`check_briefing_content` die übrigen Tests).
- **test_spec_ampel_470.py**: po-briefer nur `## Ampel`, `Ampel: gruen`, `Ampel: rot`;
  Intake-Teil prüft `AUTONOMY=auto` und `set-briefing` statt „Auto-Modus“/„Briefing“.
- **test_edit_gate_spec_freeze_230.py**: drei Prosa-Tests gestrichen (Freeze erzwingt edit_gate,
  belegt durch test_edit_at_approval_blocked / test_edit_after_approval_blocked).
- **test_spec_freeze_partial_hash_439.py**: Legacy-Hash-Test liest Spec und Briefing aus der
  eingefrorenen Fixture-Kopie; `_check_briefing` läuft mit der Fixture als Wurzel.
- **test_phase_listener_followlines_311.py**, **test_phase_listener_restrictions_277.py**: die
  drei Tests auf Spec-170-Wortlaut und bash_gate-Kommentar gestrichen (historische Spec,
  Kommentar ist kein Verhalten; Listener-Verhalten testen die übrigen Tests).
- **test_phase_skip_514.py**: Prosa „schon grün“ fällt weg; Token und Reihenfolge bleiben.

## Was darf sich nicht ändern

- Kein Test, der eine Schnittstelle sichert, wird ohne Ersatz gelöscht.
- Kein Befehls-, Agenten-, Hook-, Doku-, Spec- oder Vorlagentext ändert sich.
- Volle Suite bleibt grün (`pytest -n 4`).

## Test Plan

- [ ] Umformulierungsprobe: Kopie der betroffenen Texte mit umformulierten Prosa-Sätzen
      („Fast Track ist Standard“, „Registrierung“, Abschnittsüberschriften, „schon grün“) →
      umgestellte Tests grün.
- [ ] Schnittstellenprobe: tragendes Token entfernt → zugehöriger Test rot (Stichprobe:
      `--uebernehmen`, `INTAKE_RULE=score`, `Ampel: rot`, `--spur <name>`, `workflow.py upgrade`).
- [ ] Legacy-Hash-Test bleibt grün, wenn die Original-Spec fix-230 im Repo geändert wird.

## Acceptance Criteria

- **AC-1:** Jede der 26 Testfunktionen ist umgestellt, gestrichen (Begründung in
  `docs/artifacts/wortlaut-tests-827/streichungen.md` und im PR) oder trägt
  `# Wortlaut bewusst festgeschrieben (#817): <Grund>`.
- **AC-2:** Umgestellte Tests nutzen keine Prosa-Überschrift als Anker und keinen Prosa-Satz;
  Nachweis Umformulierungsprobe grün.
- **AC-3:** Umgestellte Tests schlagen an, wenn ihre Schnittstelle fehlt; Nachweis
  Schnittstellenprobe rot.
- **AC-4:** Änderungen nur in `tests/`, `CHANGELOG.md`, Versionszeilen, dieser Spec, Briefing
  und Artefakten.
- **AC-5:** Volle Suite grün mit `pytest -n 4`.

## Definition of Done

- AC-1 bis AC-5 erfüllt, CHANGELOG-Eintrag und Patch-Version, ausgeliefert und Version
  veröffentlicht, Issue #827 geschlossen.
