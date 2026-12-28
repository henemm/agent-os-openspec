# Mini-Spec: Zeremonie-Schalter behaelt Kontext-Leeren und Leitstand (#1710)

Epic #1709, Schritt 1. Befund: `framework_disabled()` (`framework: enabled: false`) schaltet neben dem
Ablauf (Phasen, Gates) auch `herdr_kontext`, `herdr_needs_you`, `herdr_selbst_schliessen` und die
`leitstand_*`-Hooks ab. Dadurch fehlen in solchen Projekten Kontext-Sicherung, Wartet-auf-dich-Meldung,
Selbstschliessen und Leitstand-Antworten. Der Schalter soll nur noch den Ablauf abschalten.

## Acceptance Criteria
- **AC-1:** Given `framework: enabled: false` bzw. `OPENSPEC_FRAMEWORK=off` / When `herdr_kontext`
  (Messung nach Tool-Aufrufen und Kontext-Sicherung) und `herdr_needs_you` laufen / Then arbeiten sie
  wie bei eingeschaltetem Framework (Sicherung in openspec-kontext, Wartet-auf-dich-Meldung).
- **AC-2:** Given derselbe Schalter / When `herdr_selbst_schliessen`, `leitstand_warten`,
  `leitstand_auftrag`, `leitstand_ende` und `leitstand_warte_hinweis` laufen / Then werden sie nicht
  mehr wegen des Schalters uebersprungen (Antwortdatei entsteht, Rolle wird beim Ende zurueckgesetzt).
- **AC-3:** Given derselbe Schalter / When Edit-, TDD-, Phasen-, Footer-, Bash-/post_bash-Gates und
  Session-Banner laufen / Then bleiben sie abgeschaltet wie bisher (kein Ablaufzwang).
- **AC-4:** Given `core/agents/leitstand.md` / When ein Projekt `enabled: false` hat / Then steht dort,
  dass es keine Spec-Freigabe gibt und Auftraege/Uebergaben keine Freigabewoerter
  (`approved`, `go`, `auto-approve`) verlangen; fuer Projekte mit Ablauf bleibt der Abschnitt unveraendert. Auftragsvorlagen = die Auftrags- und
  Uebergabe-Regeln in `leitstand.md` (eine eigene Vorlagen-Datei gibt es nicht). Ein Test prueft, dass
  `leitstand.md` einen Abschnitt "Projekte ohne Ablauf" mit dieser Regel enthaelt und der Abschnitt
  "Spec freigeben" unveraendert bleibt.

## Was darf sich nicht aendern
- Alle Ablauf-Gates bleiben bei `enabled: false` aus; Schutz-Guards (Secrets, Worktree) laufen weiter.
- Verhalten bei eingeschaltetem Framework bleibt identisch.

## Manuelle Test-Schritte
1. Tests: neue Faelle in `tests/test_framework_switch_132.py` (Hooks laufen trotz Schalter, Gates nicht).
2. Echte Sitzung in einem Projekt mit `enabled: false`: Kontext-Sicherung und Antwortdatei entstehen.

## Inline-Test (wird waehrend Implementierung geschrieben)
- [ ] herdr_kontext/needs_you/selbst_schliessen liefern bei Schalter aus ein Ziel (nicht None)
- [ ] leitstand_*-Hooks ueberspringen bei Schalter aus nicht mehr
- [ ] AC-4: Test liest core/agents/leitstand.md: Abschnitt "Projekte ohne Ablauf" nennt `enabled: false` und die Woerter approved, go, auto-approve als nicht zu verlangen
- [ ] Edit-Gate und phase_listener bleiben bei Schalter aus durchlassend
