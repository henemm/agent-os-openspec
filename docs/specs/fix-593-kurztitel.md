---
entity_id: fix-593-kurztitel
type: bugfix
created: 2026-12-05
updated: 2026-12-05
status: draft
version: "1.0"
workflow: fix-593-kurztitel
tags: [endstate, vorschlag, kurztitel, haertung]
---

# Kurztitel und PR-Erkennung des Vorschlags härten (Issue #593)

## Approval

- [ ] Approved

## Purpose

Die ✅-Schlusszeile nennt die nächste Aufgabe mit einem Kurztitel aus dem GitHub-Titel. Dieser Kurztitel darf weder Slash-Befehle oder Marker-Zeichen weitergeben (Restrisiko Prompt-Injection) noch Git-Wörter ersatzlos streichen (verstümmelte Sätze); außerdem soll ein offener Änderungsvorschlag nur dann ein Issue ausschließen, wenn er es wirklich schließt. Die drei Restbefunde F001 bis F003 der Adversary-Prüfung von #589 (alle LOW) werden damit behoben.

## Source

- **File:** `core/hooks/next_suggestion.py`
- **Identifier:** `short_title`, `_git_free`, `_open_pr_numbers`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `core/hooks/klartext_gate.py` (`MUSTER`) | module | Git-Wörter-Muster; Import bleibt fail-open; Ersatzwörter dürfen es nicht treffen |
| `core/hooks/hook_utils.py` (`issue_number_from_name`) | module | Nummer aus dem Branch-Namen (unverändert) |
| `core/hooks/workflow.py` (`end_state`) | module | baut die ✅-Zeile aus dem Kurztitel; unverändert |
| `core/hooks/footer_gate.py` | module | prüft die Zeile; unverändert |
| `tests/test_naechster_vorschlag_589.py` | test | Regression, muss grün bleiben |
| `docs/specs/feat-589-naechster-vorschlag.md` | spec | Ursprungsspec; wird nicht geändert, hier nur präzisiert (Kurztitel, PR-Erkennung) |

## Scope

### Affected Files
| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/next_suggestion.py` | MODIFY | F001 Marker/Slash, F002 Ersatztabelle, F003 enge PR-Erkennung |
| `tests/test_kurztitel_593.py` | CREATE | Tests F001 bis F003 |
| `CHANGELOG.md` | MODIFY | Eintrag 4.32.4 |
| `.claude-plugin/plugin.json`, `CLAUDE.md` | MODIFY | Version 4.32.4 |

### Estimated Changes
- Files: 5
- LoC: +90/-10

## Implementation Details

**F001.** In `short_title` vor dem Kürzen: alle Zeichen der Unicode-Kategorie `So` sowie U+FE0F und U+200D entfernen. Ein `/` am Wortanfang (nicht nach Wortzeichen, `/` oder `.`) direkt vor Buchstabe oder Ziffer wird entfernt (`/50-implement` wird `50-implement`); Pfade wie `core/hooks` bleiben unverändert. Danach Leerraum normalisieren.

**F002.** `_git_free` ersetzt Treffer von `MUSTER` über eine Ersatztabelle (Schlüssel kleingeschrieben) durch Alltagswörter, z. B. Branch/Zweig durch „Arbeitsstand“, Commit durch „Änderung“, Merge durch „Zusammenführung“, Pull Request/PR durch „Änderungsvorschlag“, Worktree durch „Arbeitsordner“, Push durch „Hochladen“, Rebase durch „Nachziehen“, CI durch „automatische Prüfung“. Die genaue Tabelle steht im Code; kein Ersatzwort trifft `MUSTER`. Ein Treffer ohne Tabelleneintrag entfällt wie bisher. Schlägt der Import fehl, bleibt der Text unverändert (fail-open).

**F003.** `_open_pr_numbers` wertet im PR-Body nur noch Schließwörter aus: `close/closes/closed/fix/fixes/fixed/resolve/resolves/resolved`, optional gefolgt von `:`, dann `#N`, ohne Beachtung der Groß-/Kleinschreibung. `#N` im PR-Titel und die Nummer im Branch-Namen gelten weiter.

**Zeilenform.** Die ✅-Zeile bleibt eine einzige Zeile mit höchstens 60 Zeichen Kurztitel; ist der Kurztitel danach leer, greift der bestehende Rückfall „Aufgabe #N“.

## Expected Behavior

- **Input:** Issue-Titel mit Markern, Slash-Befehlen oder Git-Wörtern; offene PRs mit Querverweisen im Body.
- **Output:** Kurztitel ohne Marker und ohne führende Slash-Befehle, Git-Wörter in Alltagssprache; Ausschluss nur bei Titel-Nummer, Branch-Nummer oder Schließwort.
- **Side effects:** keine.

## Known Limitations

- Ein PR ohne Schließwort, Titel-Nummer oder Branch-Nummer schließt sein Issue nicht mehr aus; es kann dann vorgeschlagen werden (laufende Arbeit fängt das Session-Register ab).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Ein Issue-Titel wie „❗ Du: /50-implement Branch mergen“ erscheint in der ✅-Zeile ohne Marker, ohne Befehl und in verständlichem Deutsch
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1 (F001):** Given ein Titel mit Markern „❗ Du:“, „✅“, „⏳“, „‼️“, „ℹ️“, „⚙“ / When `short_title` läuft / Then enthält das Ergebnis keines dieser Zeichen und weder U+FE0F noch U+200D.
  - Test: `tests/test_kurztitel_593.py::test_marker_zeichen_entfernt`
- **AC-2 (F001):** Given ein Titel mit „/50-implement“ oder „/clear“ am Wortanfang sowie ein Pfad „core/hooks“ / When `short_title` läuft / Then beginnt kein Wort mit `/` vor Buchstabe oder Ziffer und der Pfad bleibt unverändert.
  - Test: `tests/test_kurztitel_593.py::test_slash_befehl_neutralisiert_pfad_bleibt`
- **AC-3 (F002):** Given ein Titel „Branch mergen und Worktree aufräumen“ / When `short_title` läuft / Then stehen dort Ersatzwörter aus der Tabelle (z. B. „Arbeitsstand“, „Arbeitsordner“) statt einer Lücke.
  - Test: `tests/test_kurztitel_593.py::test_git_woerter_werden_ersetzt`
- **AC-4 (F002):** Given jedes Ersatzwort der Tabelle und ein Git-Wort ohne Tabelleneintrag / When `klartext_gate.MUSTER` bzw. `_git_free` prüft / Then trifft `MUSTER` kein Ersatzwort, das unbekannte Wort entfällt, und bei nicht importierbarem `klartext_gate` bleibt der Text unverändert.
  - Test: `tests/test_kurztitel_593.py::test_ersatzwoerter_klartext_sauber_und_fail_open`
- **AC-5 (F003):** Given ein offener PR mit Body „Folge zu #589, siehe auch #12“ ohne Schließwort / When `_open_pr_numbers` läuft / Then kommen 589 und 12 nicht im Ergebnis vor.
  - Test: `tests/test_kurztitel_593.py::test_body_querverweis_schliesst_nicht_aus`
- **AC-6 (F003):** Given offene PRs mit Body „closes #5“, „Fixes: #6“, „RESOLVED #7“, Titel „fix(#8): x“ und Branch „feat-9-x“ / When `_open_pr_numbers` läuft / Then enthält das Ergebnis 5, 6, 7, 8 und 9.
  - Test: `tests/test_kurztitel_593.py::test_schliesswort_titel_und_branch_zaehlen`
- **AC-7 (Zeilenform):** Given ein Titel, der nach der Bereinigung leer ist (nur Marker), und ein sehr langer Titel / When die Zeile gebaut wird / Then erscheint für den leeren Titel „Aufgabe #N“, der lange Titel hat höchstens 60 Zeichen, und die ✅-Zeile bleibt eine einzige Zeile.
  - Test: `tests/test_kurztitel_593.py::test_leer_fallback_und_laenge`
- **AC-8 (Regression):** Given der bestehende Testsatz zu #589 / When er läuft / Then ist er unverändert grün.
  - Test: `tests/test_naechster_vorschlag_589.py` (gesamte Datei)
- **AC-9 (Version):** Given der Patch / When `CHANGELOG.md`, `.claude-plugin/plugin.json` und `CLAUDE.md` geprüft werden / Then nennen alle Version 4.32.4 und das CHANGELOG führt Issue #593.
  - Test: `tests/test_kurztitel_593.py::test_version_und_changelog`

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):
- `pytest tests/test_kurztitel_593.py tests/test_naechster_vorschlag_589.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Härtung einer Anzeigefunktion innerhalb des bestehenden Musters (fail-open, bestehender Rückfall); keine neue Architekturentscheidung.

## Changelog

- 2026-12-05: Initial spec created
