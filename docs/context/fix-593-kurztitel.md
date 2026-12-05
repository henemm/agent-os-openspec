# Kontext: fix-593-kurztitel (Issue #593)

## Request Summary
Restbefunde F001–F003 aus der Adversary-Prüfung von #589 (Vorschlag der nächsten
Aufgabe in der ✅-Schlusszeile). Alle LOW, Label `security`, `priority:low`.

- **F001:** `next_suggestion.short_title` übernimmt Slash-Befehle (`/50-implement`)
  und Marker („❗ Du:“, „✅“, „⏳“, „‼️“, „ℹ️“, „⚙“) aus dem GitHub-Titel in die ✅-Zeile.
  Rest-Prompt-Injection über Issue-Titel (`footer_gate` wertet nur Zeilenanfänge aus).
- **F002:** `_git_free` löscht Git-Wörter ersatzlos → Titel grammatisch verstümmelt.
- **F003:** `_open_pr_numbers` nimmt jede `#N` im PR-Body → Überausschluss.

## Related Files
| Datei | Rolle |
|-------|-------|
| `core/hooks/next_suggestion.py` | `_HASH_NUM_RE` (Z. 47), `_open_pr_numbers` (Z. 125–143), `_git_free` (Z. 192–198), `short_title` (Z. 201–211), Aufrufer Z. 238, 296 |
| `core/hooks/klartext_gate.py` | `MUSTER`/`_WOERTER` (Z. 41–50): Git-Wörter des Klartext-Gates (#582) |
| `core/hooks/workflow.py` | `end_state(..., suggest=)` baut die ✅-Zeile aus `title`/`reason` (um Z. 600–700); eigene, unabhängige `short_title` (Z. 1611) für Plan/Issue-Titel — nicht betroffen |
| `tests/test_naechster_vorschlag_589.py` | bestehende Tests; `test_ausgeschlossene_kandidaten` nutzt `Closes #717` im Body und Branch `feat-x` (bleibt gültig bei enger Regel) |
| `docs/specs/feat-589-naechster-vorschlag.md` | Ursprungs-Spec: Ausschlüsse Z. 70 („Nummer im PR-Titel, Branch oder Body als `#N`/`Closes #N`“), Zeilenform Z. 78, Risiko Z. 103 |

## Existing Patterns
- Fail-open-Import aus `klartext_gate` (Muster in `_git_free`).
- `hook_utils.issue_number_from_name` für Nummer aus Branch-Namen.
- PR-Titel dieses Repos tragen die eigene Nummer: `fix(#728): …` — Titel-`#N` ist ein
  starkes Signal, Body-`#N` ohne Schlüsselwort nicht (Querverweise „Folge zu #589“).
- GitHub-Schließwörter: close/closes/closed, fix/fixes/fixed, resolve/resolves/resolved (case-insensitiv, optional `:`).

## Dependencies / Dependents
- `short_title` wird nur in `next_suggestion` genutzt (Epic- und Normalpfad); Ergebnis fließt
  in `SUGGEST_*`-Ausgaben und die ✅-Zeile (`workflow.end_state`).
- `footer_gate` prüft die Zeile; `klartext_gate` prüft Git-Wörter in der Antwort.

## Existing Specs
- `docs/specs/feat-589-naechster-vorschlag.md` (Ausschlüsse, Zeilenform) — Abschnitte für
  Kurztitel und PR-Erkennung werden durch die neue Spec präzisiert (Alt-Spec nicht anfassen, CI-Spec-Gate).

## Risks
- Zu aggressives Filtern macht Titel leer → Fallback `Aufgabe #N` existiert bereits.
- Ersetzungen für Git-Wörter dürfen selbst keine Git-Wörter enthalten und nicht von `MUSTER` getroffen werden.
- Engere PR-Regel: PRs ohne Schließwort, Titel-Nummer oder Branch-Nummer schließen ihr Issue nicht mehr aus (akzeptiert; dann wird es höchstens vorgeschlagen, Session-Register `claimed` fängt laufende Arbeit ohnehin ab).

## Analysis

**Type:** Härtung eines bestehenden Verhaltens (Feature-Änderung, kein Absturz-Bug). Score 1 → Kontext und Analyse in einem Durchgang.

### Affected Files (Change Type)
| Datei | Change |
|-------|--------|
| `core/hooks/next_suggestion.py` | MODIFY: `short_title` neutralisiert Slash-Befehle und Marker-Zeichen; `_git_free` ersetzt statt löscht; `_open_pr_numbers` wertet im Body nur Schließwörter |
| `tests/test_kurztitel_593.py` | CREATE: RED-Tests F001–F003 |
| `docs/specs/fix-593-kurztitel.md` | CREATE |
| `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` (Version) | MODIFY: Patch-Version 4.32.4 |

### Scope / Risk
~40–60 LoC in einer Datei plus Tests. Risiko nach Dateiliste hoch (Hook-Code), fachlich gering: betrifft nur den Anzeigetext des Vorschlags und die Auswahl, kein Gate.

### Technical Approach
1. **F001 Marker und Befehle:** In `short_title` vor dem Kürzen
   - alle Zeichen der Unicode-Kategorie `So` (Symbole wie ❗ ✅ ⏳ ⚙ ⚠ ‼ ℹ) sowie Variation Selector U+FE0F und ZWJ U+200D entfernen;
   - Slash-Befehle neutralisieren: ein `/` am Wortanfang (nicht nach Wortzeichen, `/`, `.`) vor einem Buchstaben/einer Ziffer wird entfernt (`/50-implement` → `50-implement`, `/clear` → `clear`); Pfade wie `core/hooks` bleiben unverändert.
   - danach Leerraum normalisieren; leeres Ergebnis → bestehender Fallback „Aufgabe #N“.
2. **F002 Ersetzen statt Löschen:** `_git_free` nutzt `MUSTER.sub` mit Ersatzfunktion und einer Ersatztabelle (Kleinschreibung als Schlüssel), z. B. Branch/Zweig → „Arbeitsstand“, Commit → „Änderung“, committet → „gespeichert“, Merge → „Zusammenführung“, gemergt → „übernommen“, mergen → „übernehmen“, Pull Request/PR → „Änderungsvorschlag“, Worktree → „Arbeitsordner“, Push → „Hochladen“, gepusht → „hochgeladen“, pushen → „hochladen“, Rebase → „Nachziehen“, rebasen → „nachziehen“, Cherry-pick → „Übernahme“, Checkout → „Arbeitskopie“, origin/main → „Hauptstand“, auf main → „auf dem Hauptstand“, main-Zweig → „Hauptstand“, Stash → „Zwischenablage“, CI → „automatische Prüfung“. Unbekannter Treffer → wie bisher entfernen. Ersatzwörter treffen `MUSTER` selbst nicht. Fail-open bleibt.
3. **F003 Engere PR-Erkennung:** Body nur noch über GitHub-Schließwörter `close[sd]?|fix(e[sd])?|resolve[sd]?` + optional `:` + `#N` (case-insensitiv). PR-Titel `#N` bleibt (Repo-Konvention `fix(#N): …`), Nummer im Branch-Namen bleibt. Bestehender Test `test_ausgeschlossene_kandidaten` (Body `Closes #717`) bleibt grün.

### Dependencies
`klartext_gate.MUSTER` (fail-open-Import), `hook_utils.issue_number_from_name`. Keine neuen Abhängigkeiten.

### Open Questions
Keine Produktfrage: reine Härtung, Wortwahl der Ersatzbegriffe ist technische Entscheidung (Alltagssprache gemäß Klartext-Gate).
