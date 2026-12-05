# Context: feat-738-token-je-issue

## Request Summary

Issue #738 (Epic #734, Abschnitt B): `scripts/token_report.py` soll den Tokenverbrauch
zusätzlich **je Issue** ausweisen, den nicht zuordenbaren Rest als eigene Zeile zeigen
(Ziel unter 20 %) und einen Basiswert (Median, Maximum) der letzten 20 abgeschlossenen
Issues liefern, der als Kommentar an Epic #734 geht. Das Werkzeug bleibt eigenständig
(kein Hook, kein Gate, nur Standardbibliothek).

## Related Files

| Datei | Rolle |
|-------|-------|
| `scripts/token_report.py` (196 Zeilen) | Werkzeug: `_read_file`, `load`, `phase_index`, `phase_of`, `collect`, `_table`, `report`, `main` |
| `tests/test_token_report.py` (12 Tests) | Hilfen `_msg`, `_write`; lädt das Skript per `importlib` |
| `docs/specs/feat-535-token-analyse.md`, `docs/specs/fast/fix-581-token-dedup.md` | frühere Specs zum Werkzeug (Dedup je `message.id`) |
| `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` (Versionszeile) | Versions-Bump bei Einzel-Auslieferung |

## Existing Patterns

- Phasen-Zuordnung per Zeitmarken je Hauptsitzung (`phase_index` + `bisect`), Subagenten
  erben über `session` (Elternsitzung). Dasselbe Muster trägt die Issue-Zuordnung.
- `collect()` liefert `{(phase, actor): Counter}`; bestehende Tests greifen darauf zu,
  die Signatur muss erhalten bleiben (keine Breaking Changes).
- `_read_file` liest nur `assistant`-Zeilen; `gitBranch` und Bash-Kommandos je Nachricht.

## Messung an echten Daten (2026-12-05, seit 2026-11-20, 42 Sitzungen, 22,6 Mio. Neu-Tokens)

Anteil der Neu-Tokens in Sitzungen, die das jeweilige Signal enthalten:

| Signal | Abdeckung |
|--------|-----------|
| `claim --issue N` (Intake Step 1b) | 50,4 % |
| Zweigname mit Nummer (`feat-444-…`, `worktree-issue-461`) | 66,8 % |
| `start`/`switch <typ>-<N>-…` (Workflow-Name) | 3,1 % (Regex verlangte wörtlich `workflow.py`; real meist `$WF start`) |
| `workflow.py find N` | 1,4 % |
| `gh issue view N` | 82,1 % |
| starke Signale zusammen | 94,6 % |
| mit `gh issue view` als Rückfall | 100 % |

Befunde:
- Zweignamen sind oft zufällig (`worktree-greedy-wibbling-mochi`), der Zweig allein reicht nicht.
- Kommandos nutzen häufig die Variable `$WF` statt `workflow.py`; Muster müssen beides erkennen.
- Die drei größten Sitzungen ohne starkes Signal hatten genau ein Issue in `gh issue view`.
- Eine Sitzung kann mehrere Issues nacheinander bearbeiten (Aufträge im Haupt-Ordner):
  Zuordnung daher per Zeitmarke innerhalb der Sitzung, nicht je Sitzung pauschal.

## Analyse / technischer Ansatz

1. **Marken je Hauptsitzung** `(ts, issue)` aus Bash-Kommandos der Hauptsitzung:
   `--issue N` bei `start`/`claim`, `start|switch <wort>-<N>-…`, `find N`, sowie aus dem
   Zweignamen der Nachricht (`<wort>-<N>-…`, `issue-<N>`), wenn er sich ändert.
2. **Zuordnung** jeder Nachricht (auch Subagenten über die Elternsitzung): letzte Marke
   vor dem Zeitstempel; Nachrichten vor der ersten Marke zählen zum ersten Issue der
   Sitzung (das Lesen des Issues beim Intake gehört zu diesem Issue).
3. **Rückfall** für Sitzungen ganz ohne Marke: das am häufigsten per `gh issue view N`
   gelesene Issue. Sonst Gruppe `nicht zuordenbar`.
4. **Ausgabe „Je Issue“**: Neu-Tokens, Cache-Lesen, Output, Sitzungen; absteigend nach
   Neu-Tokens; eigene Zeile `nicht zuordenbar` mit Anteil in Prozent; auch mit `--md`.
5. **Basiswert**: `--baseline N,N,…` gibt Median und Maximum der Neu-Tokens der genannten
   Issues aus (Issues ohne Messdaten werden gezählt und genannt, nicht als 0 gerechnet).
   Die Liste der letzten 20 geschlossenen Issues kommt von außen (`gh issue list`), damit
   das Werkzeug ohne Netz und nur mit Standardbibliothek läuft.
6. Neue Funktion `collect_issues()` neben `collect()`; `collect()` bleibt unverändert.

## Dependencies / Dependents

- Keine Aufrufer im Code (kein Hook, kein Gate); nur Menschen/Claude rufen das Skript.
- Liest `~/.claude/projects/*agent-os-openspec*`; Transcripts werden von Claude Code
  nach einiger Zeit gelöscht, ältere Issues haben dann keine Daten.

## Risks

- Fehlzuordnung durch Zahlen im Zweignamen, die kein Issue sind (z. B. Versionszweige):
  Muster eng halten (`<wort>-<N>-` bzw. `issue-<N>`), `release`/`v` ausnehmen.
- Rückfall über `gh issue view` kann ein nur nachgeschlagenes Issue treffen; er greift
  deshalb nur, wenn die Sitzung keine starke Marke hat.
- Basiswert ist nach oben offen: Sitzungen mit mehreren Issues ohne zweite Marke zählen
  alles zum ersten Issue.

## Analysis

- **Type:** Feature (Erweiterung eines Messwerkzeugs)
- **Affected Files:** `scripts/token_report.py` (MODIFY), `tests/test_token_report.py` (MODIFY),
  `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` Versionszeile (MODIFY, Bump 4.34.0)
- **Scope/Risk:** rund 120 Zeilen Code plus Tests; Risiko niedrig (kein Hook, kein Gate, keine Aufrufer)
- **Technical Approach:** siehe „Analyse / technischer Ansatz“ oben (Zeitmarken je Sitzung,
  Rückfall `gh issue view`, Zeile `nicht zuordenbar`, `--baseline`); `collect()` bleibt unverändert
- **Dependencies:** keine neuen; nur Standardbibliothek
- **Open Questions:** keine
