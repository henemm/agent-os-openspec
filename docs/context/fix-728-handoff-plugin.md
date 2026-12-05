# Context: fix-728-handoff-plugin

## Request Summary

Issue #728: Nach `workflow.py handoff --same --start` (und `handoff --start` für das nächste
Auftrags-Issue) fehlt im neuen herdr-Tab der Plan-Pane; auch das Aufräumen der Vorgängerin
(`handoff-cleanup`, #694) läuft nie. Zwei Fälle auf dem iMac: Loose Ends (#1042) und
Meditationstimer (#170).

## Ursache (belegt, Details im Issue-Kommentar 2026-12-05)

Die Nachfolgerin lädt das Plugin nicht. Claude Code liest `enabledPlugins` je Verzeichnis
(`<cwd>/.claude/settings.json`, `<cwd>/.claude/settings.local.json`, `~/.claude/settings.json`).

- Loose Ends: Freischaltung nur in der unversionierten `.claude/settings.json` des Haupt-Ordners;
  der Worktree (aus Git ausgecheckt) hat sie nicht → `claude plugin list` im Worktree: disabled.
- Meditationstimer (iMac): Plugin in keinem Scope freigeschaltet (Kopier-Modus).
- Gegenprobe: `.claude/settings.local.json` mit `{"enabledPlugins":{"agent-os-openspec@henemm-private":true}}`
  im Zielordner → enabled (so sind die gregor_zwanzig-Worktrees eingerichtet).
- `session_banner.main()` selbst erreicht Plan-Pane und Cleanup in 0,9 s (Timeout-Hypothese widerlegt).

## Related Files

- `core/hooks/herdr_bridge.py` — `start_session(prompt, cwd, label)` (Zeile ~855): `tab create --cwd`
  bzw. `pane split --cwd`, dann `pane run "exec claude <prompt>"`. Einziger Startpunkt beider
  Übergabe-Wege; `_ss_done` schreibt die Log-Zeile `handoff: …` in `.claude/herdr_plan_pane.log`.
- `core/hooks/workflow.py` — `_handoff_same_start` (~6592, cwd = Worktree-Wurzel) und
  `cmd_handoff` (~6718, cwd = Projekt-Root) rufen `herdr_bridge.start_session`.
- `core/hooks/session_banner.py` — `main()` öffnet Plan-Pane und startet Cleanup; unverändert.
- `~/.claude/plugins/installed_plugins.json` — Schlüssel `agent-os-openspec@<marketplace>` mit
  `installPath`; daraus lässt sich der Plugin-Schlüssel der laufenden Fassung ableiten.
- Tests: `tests/test_*handoff*`, `tests/test_*herdr*` (Muster für `start_session` mit gefälschtem herdr).

## Existing Patterns

- `workflow.py` schreibt `OPENSPEC_ACTIVE_WORKFLOW` bereits in die worktree-lokale
  `.claude/settings.local.json` (Merge, atomar) — gleiche Datei, gleiche Technik.
- `hook_utils.atomic_write_text` / `read_state_text` für Zustandsdateien.
- `framework_disabled()` (hook_utils ~2285): bewusstes Abschalten läuft über Projekt-Config;
  ein ausdrückliches `enabledPlugins[key] = false` im Zielordner muss ebenfalls respektiert werden.

## Lösungsansatz (Analyse)

In `start_session` vor dem Start: `ensure_plugin_enabled(cwd)`
1. Plugin-Schlüssel ermitteln: Eintrag in `installed_plugins.json`, dessen `installPath` dem
   Plugin-Ordner dieser Datei entspricht (sonst Name aus `.claude-plugin/plugin.json` + passender
   Schlüssel). Nicht ermittelbar (Kopier-Modus) → nichts tun.
2. Ist der Schlüssel in `~/.claude/settings.json`, `<cwd>/.claude/settings.json` oder
   `<cwd>/.claude/settings.local.json` ausdrücklich gesetzt (true **oder** false) → nichts tun.
3. Sonst `enabledPlugins[key] = true` in `<cwd>/.claude/settings.local.json` mergen (andere
   Schlüssel bleiben), Log-Zeile `handoff: Plugin im Zielordner eingeschaltet`.
4. Fehler nie werfen; Start läuft trotzdem.

## Risks

- Schreiben in eine Settings-Datei des Zielordners: nur lokaler Scope (unversioniert), nur Merge.
- Ausdrückliches Abschalten darf nicht überschrieben werden (Schritt 2).
- Doppelt geladene Plugin-Fassung (z. B. user + local) vermeiden: nur schreiben, wenn nirgends gesetzt.
- Meditationstimer: Nachfolgerinnen laden danach das Framework mit seinen Gates, die Erstsitzung
  dort (Kopier-Modus) nicht — getrennte Projekt-Einrichtung, als eigener Hinweis an den PO.

## Analysis

### Type
Bugfix (Übergabe-Sitzung startet ohne Plugin → kein Plan-Pane, kein Aufräumen, keine Gates).

Root Cause ist im Issue-Kommentar vom 2026-12-05 mit vier unabhängigen Belegen nachgestellt
(Hook selbst 0,9 s, keine `handoff-cleanup:`-Zeile, Transkripte ohne Plugin-Hooks,
`claude plugin list` je Ordner). Eigene Prüfung dieser Sitzung: Code-Stellen bestätigt;
auf dem Server ist das Plugin im **User-Scope** eingeschaltet (`~/.claude/settings.json`,
Registry-Eintrag `scope: user`), deshalb tritt der Fehler hier nicht auf, auf dem iMac
(Projekt-Scope) schon. Eine erneute bug-intake-Untersuchung brächte nichts Neues.

### Affected Files (Change Type)
| Datei | Change | Inhalt |
|-------|--------|--------|
| `core/hooks/herdr_bridge.py` | MODIFY | neue `ensure_plugin_enabled(cwd)` (+ `_plugin_key()`); Aufruf in `start_session` vor `tab create`/`pane split` |
| `tests/test_fix_728_handoff_plugin.py` | CREATE | Unit-Tests mit gefälschtem `HOME`/Registry und tmp-Zielordner; Integration über `start_session` mit gefälschtem herdr |
| `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` (Version) | MODIFY | 4.32.3 |
| `workflow.py` | unverändert | beide Wege laufen schon über `start_session` |
| `session_banner.py` | unverändert | funktioniert, sobald das Plugin geladen ist |

### Technical Approach
`ensure_plugin_enabled(cwd) -> str` (wirft nie, liefert Log-Grund):
1. **Schlüssel ermitteln:** Einträge in `~/.claude/plugins/installed_plugins.json`, deren
   Schlüssel mit `agent-os-openspec@` beginnt. Bevorzugt der Eintrag, dessen `installPath`
   der Plugin-Wurzel dieser Datei (`Path(__file__).parents[2]`, aufgelöst) entspricht; sonst
   der einzige vorhandene Schlüssel; mehrere verschiedene ohne Treffer → nichts tun.
   Keine Registry/kein Eintrag (Kopier-Modus) → nichts tun.
2. **Bereits entschieden?** Steht der Schlüssel in `~/.claude/settings.json`,
   `<cwd>/.claude/settings.json` oder `<cwd>/.claude/settings.local.json` unter
   `enabledPlugins` (egal ob true oder false) → nichts tun. Respektiert bewusstes Abschalten,
   vermeidet doppelte Einträge.
3. **Sonst** `enabledPlugins[key] = true` in `<cwd>/.claude/settings.local.json` mergen
   (andere Schlüssel, v. a. `env.OPENSPEC_ACTIVE_WORKFLOW`, bleiben); atomar schreiben.
   Ist die vorhandene Datei kein gültiges JSON-Objekt → **nicht** überschreiben, nichts tun.
4. Log-Zeile `handoff: Plugin im Zielordner eingeschaltet (<key>)` bzw. Grund des Auslassens.

Die lokale Einstellungsdatei ist der unversionierte Scope (Claude Code trägt sie in
`.gitignore` ein), dieselbe Datei, in die `workflow.py` schon `OPENSPEC_ACTIVE_WORKFLOW`
schreibt. Kein Eingriff in versionierte Dateien des Konsumenten.

### Varianten
| Variante | Wirkung | Aufwand | Bewertung |
|----------|---------|---------|-----------|
| A: Plugin im Zielordner einschalten (oben) | Nachfolgerin lädt Plugin → Plan-Pane, Cleanup **und** Gates | ~60 LoC + Tests | **Empfohlen**: behebt Ursache |
| B: Vorgängerin öffnet Plan-Pane im neuen Tab mit | nur Symptom Plan-Pane; Gates/Cleanup fehlen weiter | ~40 LoC | verworfen: Nachfolgerin liefe ohne Workflow-Schutz |
| C: Plugin im User-Scope einschalten | wirkt global für alle Projekte des Rechners | klein | verworfen: greift in Projekte ein, die das Plugin bewusst nicht nutzen |

### Scope / Risk
- 2 Dateien Code/Test, ~60 LoC Produktivcode. Risiko **niedrig–mittel**: schreibt eine
  Einstellungsdatei im Zielordner, aber nur Merge, nur lokaler Scope, nie gegen eine
  ausdrückliche Entscheidung, nie über kaputtes JSON.
- `herdr_bridge.py` liegt in `core/hooks/` (Infrastruktur) → Edit erst ab phase6 mit Workflow.

### Dependencies
- Aufrufer: `workflow._handoff_same_start` (cwd = Worktree-Wurzel), `workflow.cmd_handoff`
  (cwd = Projekt-Root). Bestehende Tests `test_handoff_tab_694.py`, `test_feat_696_handoff_same.py`,
  `test_handoff_667.py`, `test_handoff_668.py` rufen `start_session` → prüfen, dass sie `HOME`
  isolieren; der neue Code darf im Testlauf nie das echte `~/.claude` lesen/schreiben.

### Out of Scope (Hinweis an PO / eigenes Issue)
- Meditationstimer auf dem iMac: Plugin dort in keinem Scope installiert (Kopier-Modus).
  Der Fix wirkt erst, wenn das Plugin dort installiert ist; Projekt-Einrichtung ist getrennt.

### Open Questions
Keine Produktfrage; alle Punkte technisch entschieden.
