# Mini-Spec: Fix #803 — Spec-Phase prüft jede Spec nur noch einmal mit einem Agenten

## Ausgangslage
Im vollen Prozess startet `/30-write-spec` zwei Agenten, die dieselbe Spec frisch einlesen:
den `spec-validator` (Haiku, reine Strukturprüfung: Pflicht-Abschnitte, Platzhalter, ADR) und den
`po-briefer` (inhaltlicher Abgleich Spec ↔ Anfrage für den PO). Die Strukturprüfung ist längst als
deterministische Python-Funktion vorhanden (`workflow.check_spec_content`, dieselbe Regel wie CI-Spec-Gate
und Freigabe-Gate). Der Haiku-Agent wiederholt sie nur, kostet aber ein komplettes Einlesen
(Messung bis 08.12.2026: spec-validator 1,34 Mio. Neu-Tokens, po-briefer 2,16 Mio.).

## Was ändert sich
- `workflow.py spec-check <pfad>`: neuer Unterbefehl, prüft die Spec mit `check_spec_content` und meldet
  `SPEC_CHECK=ok` (Exit 0) oder `SPEC_CHECK=fail` plus je Befund eine Zeile `- …` (Exit 1). Fehlende/unlesbare
  Datei: `SPEC_CHECK=fail` mit Grund, Exit 1. Ohne Pfad: `spec_file` des aktiven Workflows.
- `/30-write-spec` Step 3 (`core/commands/30-write-spec.md`, `docs/befehle/30-write-spec.md`, generierte
  `skills/30-write-spec/SKILL.md`): statt des `spec-validator`-Agenten läuft `workflow.py spec-check`; bei
  `fail` Spec korrigieren (spec-writer oder direkt) und erneut prüfen bis `ok`. Der Agent-Fallback-Eintrag für
  spec-validator entfällt.
- Der `po-briefer` bleibt unverändert und unabhängig (eigener Agent, liest nur Spec + Anfrage, kein
  Gesprächsverlauf). Er ist damit der einzige Agent, der die Spec in Phase 3 liest.
- Der Agent `spec-validator` bleibt als Datei bestehen (kein Breaking Change für Projekte, die ihn direkt
  aufrufen), wird vom Framework aber nicht mehr gestartet.
- CHANGELOG, Versionsnummer.

## Was darf sich nicht ändern
- Freigabe-Gate, CI-Spec-Gate und Briefing-Gate: keine Regeländerung (`check_spec_content` bleibt unverändert).
- po-briefer-Protokoll, Briefing-Format und Ampel-Regeln unverändert.
- Fast Track: weiterhin keine Strukturprüfung durch einen Agenten.

## Messung (Definition of Done aus #803)
- Ausgangswert (token_report.py bis 08.12.2026) als Kommentar an #803.
- Nachmessung über mindestens 5 neue Issues im vollen Prozess als Kommentar an #803 (folgt, sobald genug
  neue Workflows gelaufen sind).

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `spec-check` auf vollständiger Spec → `SPEC_CHECK=ok`, Exit 0
- [ ] `spec-check` auf Spec ohne `## Test Plan` bzw. mit Platzhalter → `SPEC_CHECK=fail`, Befund-Zeile, Exit 1
- [ ] `spec-check` auf fehlender Datei → `SPEC_CHECK=fail`, Exit 1
- [ ] `core/commands/30-write-spec.md` startet keinen `spec-validator`-Agenten mehr, nennt `spec-check`
