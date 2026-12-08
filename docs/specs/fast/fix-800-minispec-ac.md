# Mini-Spec: fix-800-minispec-ac

Issue: #800

## Acceptance Criteria
- **AC-1:** Given die Mini-Spec-Vorlage in `docs/befehle/00-intake.md` / When ein Fast Track sie mit eigenen Texten füllt / Then findet `extract_ac_entries` mindestens einen AC-N-Eintrag und `_check_acceptance_criteria` im Edit-Gate lässt den ersten Code-Edit in phase6 durch.
- **AC-2:** Given die Vorlage / When man sie liest / Then steht dort die Überschrift `## Acceptance Criteria` mit `- **AC-N:**`-Einträgen und der Hinweis, dass das Edit-Gate diese Form verlangt (mindestens 30 Zeichen je Eintrag).
- **AC-3:** Given `/30-write-spec` im Fast Track / When die Sitzung nur den Befehlstext liest / Then nennt er in einem Satz die Pflicht-Überschrift `## Acceptance Criteria` mit `- **AC-N:**`-Einträgen.

## Was darf sich nicht ändern
- Edit-Gate-Logik (`_check_acceptance_criteria`, `extract_ac_entries`), Freeze-Hash und Adversary-Parser bleiben unverändert (Regelweg: Vorlage folgt dem Gate, Empfehlung aus #800).
- Bestehende Fast-Specs werden nicht umgeschrieben.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test: Vorlage aus `docs/befehle/00-intake.md` herausschneiden, Platzhalter füllen, gegen `extract_ac_entries` und `_check_acceptance_criteria` prüfen (rot mit alter Vorlage).
- [ ] Test: `core/commands/30-write-spec.md` nennt `## Acceptance Criteria` im Fast-Track-Abschnitt.
