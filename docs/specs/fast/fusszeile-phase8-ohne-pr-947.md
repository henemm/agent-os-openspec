# Mini-Spec: fusszeile-phase8-ohne-pr-947 (Issue #947)

Endet ein Auftrag in `phase8_complete` ohne PR (Analyse, Abgleich, reine Betriebsarbeit),
bleibt `ship_status: open` stehen; die Fußzeile zeigt dauerhaft ⏳ „Läuft noch“ bzw. ❗,
obwohl das Issue geschlossen ist. Der Abgleich aus #927 greift nur bei gemergtem PR.

## Entscheidung

Der Abgleich in `endstate` (`_endstate_reconcile`) setzt zusätzlich `ship_status: skipped`
(Notiz „Abgleich: Issue geschlossen, kein PR“) und schließt ab, wenn alle vier Bedingungen
gelten: Issue geschlossen (`ja`), **kein** PR zur Nummer weder gemergt noch offen
(`gh pr list --state all`), kein unausgelieferter Code (kein Commit mit `#<N>` auf einem
Zweig, der nicht in `origin/main` liegt; `git log --all --not origin/main --grep`), und jede
Prüfung antwortet eindeutig. Squash-gemergte Zweige haben einen gemergten PR und gehen den #927-Weg; die Zweig-Prüfung
greift nur, wenn es keinen PR gibt. Bei `unbekannt` (kein Netz, git-Fehler) bleibt alles wie heute.

Alternative „Fußzeile nennt nur den Ausgang `ship-status skipped`“ verworfen: es bliebe ein
Dauer-⏳ bis jemand von Hand handelt; der Abgleich ist derselbe, den #927 schon automatisch
fährt. Nicht gesicherter Code zählt durch die Zweig-Prüfung nie als erledigt.

## Scope

- In: `core/hooks/workflow.py` (`_reconcile_pr_any`, `_reconcile_unshipped_commits`,
  Erweiterung `_endstate_reconcile`); `docs/befehle/60-validate.md` (Ausgang für Analyse-
  und Betriebsaufträge); Test `tests/test_endstate_ohne_pr_947.py`; CHANGELOG, Version 4.48.67.
- Out: `closed-elsewhere`, `no-build`, Gates; die Altfälle auf dem Server räumt nach der
  Veröffentlichung ein `endstate`-Lauf je Stand auf (Nachweis im Issue).

## Was darf sich nicht ändern

Gemergter PR: Verhalten aus #927 (`done`). Offener PR, offenes Issue, kein Netz: unverändert.

## Acceptance Criteria

- **AC-1:** Issue geschlossen, `gh pr list --state all` ohne Treffer zur Nummer, kein
  unausgelieferter Commit: `endstate` liefert ENDSTATE=done, eine `FOOTER=`-Zeile, die mit „✅ Erledigt“
  beginnt (kein ⏳, kein ❗), und `SHIP_STATUS=skipped`, für `open`, `running` und `failed`, im Auto-
  und im manuellen Modus.
- **AC-2:** Mit offenem PR zur Nummer (Titel oder Text nennt `#N`) bleibt der Stand
  `open`/`running`/`failed` mit unveränderter Fußzeile.
- **AC-3:** Issue offen oder `gh` scheitert (Exit 1): Stand und Fußzeile unverändert.
- **AC-4:** Gibt es einen nicht in `origin/main` liegenden Commit mit `#N` im Betreff,
  gilt der Auftrag nicht als erledigt: Stand bleibt unverändert.
- **AC-5:** Gemergter PR und geschlossenes Issue: weiterhin `ship_status: done` (#927).
- **AC-6:** `docs/befehle/60-validate.md` nennt `skipped` und den Abgleich für Analyse- und
  Betriebsaufträge ohne PR.

## Test Plan

`tests/test_endstate_ohne_pr_947.py` nach dem Muster von `test_endstate_abgleich_927.py`
(Fake-`gh`, echtes Git-Wegwerf-Repo): AC-1 je `open`/`running`/`failed` und beide Modi, AC-2
bis AC-5; AC-6 per Textprüfung. Vorher rot (TDD), dann grün; Bestandstest #927 bleibt grün.

## Definition of Done

Tests grün, CHANGELOG `[4.48.67]`, `plugin.json` 4.48.67, PR gemergt, Release veröffentlicht,
Altfälle auf dem Server mit `endstate` aufgeräumt, Issue geschlossen.
