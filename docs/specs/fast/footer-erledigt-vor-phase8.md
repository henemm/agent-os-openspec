# Mini-Spec: Fußzeile „✅ Erledigt“ vor Phase 8 beanstanden (#948)

## Acceptance Criteria
- **AC-1:** Given ein aktiver Workflow steht in einer Phase vor `phase8_complete` (z. B. 3, 6 oder 7) / When die letzte Antwort eine Zeile „✅ Erledigt …“ enthält / Then blockiert `footer_gate.py` (Exit 2) und nennt die Zeile aus `end_state` (FOOTER-Zeile von `endstate`).
- **AC-2:** Given der Workflow steht in `phase8_complete`, ist archiviert oder es gibt keinen aktiven Workflow / When die Antwort „✅ Erledigt …“ enthält / Then bleibt der Hook still (Exit 0).
- **AC-3:** Given dieselbe Antwort-Runde wurde schon einmal beanstandet / When der Hook erneut läuft (gleiche Turn-Kennung oder Zeitfenster ohne `prompt_id`) / Then Exit 0, gleicher Schleifenschutz wie bei „❗ Du“.
- **AC-4:** Given kaputter State, fehlender Workflow oder unlesbare Eingabe / When eine „✅ Erledigt“-Zeile vorkommt / Then Exit 0 (fail-open, wie bei „❗ Du“).
- **AC-5:** Given die Übergabe-Anweisungen der Phasen-Skills (`core/commands/*.md`) / When der Schritt `handoff` greift / Then steht dort ausdrücklich, dass die ⏳-Zeile aus `endstate` gilt und nie „✅ Erledigt“ vor Phase 8.

## Was darf sich nicht ändern
- Die Prüfung der „❗ Du“-Zeile und ihre Meldungen bleiben wortgleich.
- „✅ Erledigt“ in Phase 8 und nach Archivierung wird nie beanstandet.

## Inline-Test
- [ ] tests/test_footer_gate_948.py: ✅ in Phase 3, 6, 7 blockiert; Phase 8, archiviert, ohne Workflow, zweiter Lauf, kaputter State: Exit 0 (AC-1 bis AC-4).
- [ ] Derselbe Test liest `core/commands/{00-intake,10-context,20-analyse,30-write-spec,40-tdd-red,50-implement}.md` und verlangt in jeder Handoff-Anweisung den Satz „Zeile aus `workflow.py endstate`, nie ✅ Erledigt“ (AC-5).
