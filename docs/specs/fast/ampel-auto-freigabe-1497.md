# Mini-Spec: Grüne Ampel gibt die Spec in jedem Modus selbst frei (#1497)

## Problem
`_auto_approval_pending` und `_auto_approve_decision` (core/hooks/workflow.py) greifen nur bei `autonomy_mode() == "auto"`. Im Modus manual endet `30-write-spec` bei grüner Ampel trotzdem mit „Keine offene Frage, nur Bestätigung. ❗ Du: approved“. Der PO tippt eine Bestätigung ohne Entscheidung (Anlass: wild-server, 23.12.2026).

## Was ändert sich
- `core/hooks/workflow.py`: `_auto_approval_pending` und `_auto_approve_decision` prüfen den Modus nicht mehr; grüne Ampel, aktuelles Briefing (Hash, Ampel der Datei, Pfad), ADR- und Spec-Prüfung entscheiden allein. `set-briefing` meldet die Spec bei grüner Ampel nicht mehr dem Leitstand (Freigabe folgt durch `auto-approve`).
- `core/commands/30-write-spec.md`: die Zeile „Keine offene Frage, nur Bestätigung.“ entfällt; `AUTO_APPROVE=human` gilt in jedem Modus als „Grund beheben“, die ❗-Bitte um `approved` nur noch bei roter Ampel oder offener Freigabe-Frage.
- `core/agents/leitstand.md`, `core/commands/klaeren.md`, `core/agents/po-briefer.md`, `docs/bedienung.md`: Texte ziehen mit (grüne Ampel: automatisch, in jedem Modus).
- `skills/*/SKILL.md` per `scripts/sync_skills.py` neu erzeugt; Test von #1348 passt den Text an.

## Was darf sich nicht ändern
- Gelbe/rote Ampel, geändertes Briefing oder Spec, offene Freigabe-Frage: wie bisher zuerst Leitstand (#1368), dann PO.
- Ein getipptes `approved` bleibt wirksam (Migrationspfad). `go`, `override` und die GREEN-Freigabe im Modus manual bleiben unberührt (#1491).

## Acceptance Criteria
- **AC-1:** Given Modus manual, grünes aktuelles Briefing, gültige Spec, When `auto-approve` läuft, Then `AUTO_APPROVE=done` und `spec_approved` gesetzt, ohne ❗-Zeile.
- **AC-2:** Given gelbe/rote Ampel oder nach `set-briefing` geänderte Spec bzw. Briefing, When `auto-approve` läuft, Then `AUTO_APPROVE=human` (kein Auto-Freigeben), in jedem Modus.
- **AC-3:** Given Modus manual und grünes Briefing, When `set-briefing` läuft, Then wird der Leitstand nicht angeschrieben; bei roter Ampel weiterhin schon.
- **AC-4:** Given die Plugin-Texte (core/commands, core/agents, docs/bedienung.md), When nach „Keine offene Frage, nur Bestätigung“ gesucht wird, Then kein Treffer, und kein Text verlangt bei grüner Ampel `approved` vom PO.

## Test Plan
Neue Datei `tests/test_ampel_auto_freigabe_1497.py`:
- `test_manual_gruen_auto_approve_done` (AC-1): Modus manual, grünes Briefing, gültige Spec → `AUTO_APPROVE=done`, `spec_approved` gesetzt.
- `test_gelb_rot_oder_geaendert_bleibt_human` (AC-2): rote Ampel, geänderte Spec, geändertes Briefing → `human`, in manual und auto.
- `test_set_briefing_manual_gruen_meldet_nicht_an_leitstand` (AC-3): grün → `_leitstand_melden` nicht gerufen; rot → gerufen.
- `test_texte_ohne_bestaetigungsbitte` (AC-4): grep über core/commands, core/agents, docs/bedienung.md.
Angepasst: `tests/test_gruene_ampel_keine_frage_1348.py` (Text „Keine offene Frage“ entfällt).

## Scope
Nur `core/hooks/workflow.py` (zwei Modus-Prüfungen, eine Leitstand-Meldung), vier Textdateien, abgeleitete Skills und Tests. Kein neuer Hook, keine neue Abhängigkeit, kein Eingriff in `go`/`override`.

## Definition of Done
Neue Tests rot, dann grün; Test-Suite grün; Texte und `docs/bedienung.md` angepasst; Version veröffentlicht und auf MacBook Pro, iMac und Server eingerichtet.
