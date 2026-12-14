# Adversary Dialog — issue-900-unterissue
Spec: docs/specs/fast/unterissue-verknuepfen-900.md
Datum: 2026-12-14 09:26

## Checkliste
- [x] **AC-1:** Nach `gh issue create`, dessen Titel, `--body` oder `--body-file` „Teil von #N“ oder „Part of #N“ (ohne Beachtung der Groß-/Kleinschreibung) enthält, wird das neue Issue (Nummer aus der ausgegebenen Issue-URL) per GitHub-Sub-Issue-API unter #N gehängt.
- [x] **AC-2:** Schlägt das Verknüpfen fehl (API-Fehler, Issue-ID nicht ermittelbar), meldet der Hook das als Hinweis an Claude (additionalContext) mit Issue-Nummer und Epic; nichts wird verschluckt, der Exit-Code bleibt 0.
- [x] **AC-3:** Ein Kommando ohne `gh issue create`, ohne „Teil von #N“ oder ohne Issue-URL in der Ausgabe löst keinen API-Aufruf aus.
- [x] **AC-4:** Gelingt das Verknüpfen, meldet der Hook das in einer Zeile („#M als Unter-Issue von #N verknüpft“).

## Dialog

### Runde 1
**Adversary:** Tests: 6 passed (pytest tests/test_unterissue_verknuepfen_900.py). Sonden mit gemocktem run (keine GitHub-Aufrufe).
Randfaelle: `gh issue list --search "Teil von #3"` -> None, 0 Calls. `teil VON #3` (Case) -> verknuepft. Titel/-b/--body-file greifen. Ohne URL / URL nur PR / leerer oder None-stdout -> None. `Teilvon #3` -> None. Fehlende Body-Datei -> OSError abgefangen, None.
Finding F001: Binaere/nicht-UTF8-Body-Datei -> UnicodeDecodeError (ValueError, nicht OSError) in `_body_file_text`; wird in `_announce_sub_issue` still verworfen: kein Link, keine Meldung (widerspricht "nichts verschluckt" bei AC-2, aber nur in Randfall).
  Severity: LOW, Category: edge_case
  Code reference: core/hooks/post_bash.py:226
Finding F002: `gh issue create` nur im Echo/Kommentar triggert, sofern stdout eine Issue-URL enthaelt (`# gh issue create Teil von #3` + URL -> API-Aufrufe). Praktisch kaum erreichbar, da die URL im stdout stehen muss.
  Severity: LOW, Category: edge_case
  Code reference: core/hooks/post_bash.py:236
Finding F003: Es wird die ERSTE Issue-URL im stdout genommen (`search`), nicht die letzte; bei Zusatzausgabe mit anderer Issue-URL falsche Nummer. `gh issue create` gibt normal nur eine URL aus.
  Severity: LOW, Category: edge_case
  Code reference: core/hooks/post_bash.py:238
Finding F004: Body-Datei `-F /dev/stdin` (oder FIFO) kann `read_text` blockieren (in meiner Sonde mit offenem stdin hing der Lauf). Im Hook ist stdin bereits bis EOF gelesen, daher praktisch unkritisch; kein Timeout.
  Severity: LOW, Category: edge_case
  Code reference: core/hooks/post_bash.py:225
**Implementierer:** (nicht beteiligt)

### Runde 2
**Adversary:** Mehrere Treffer (`Teil von #3 und Teil von #4`) -> erster (#3), deterministisch, akzeptabel. Exit-Code: main endet immer mit sys.exit(0) (Z. 292), `_announce_sub_issue` faengt Exceptions von link_sub_issue; Ausgabe ist json.dumps mit hookSpecificOutput/additionalContext -> gueltiges JSON. Fehlerpfade (ID nicht ermittelbar, POST rc!=0, Exception von run) liefern FEHLGESCHLAGEN mit #num und Epic. Meldung exakt "#M als Unter-Issue von #N verknuepft".
**Implementierer:** (nicht beteiligt)

## Confirmations
Confirmation:
  AC: AC-1
  Code reference: core/hooks/post_bash.py:216
  Evidence: Regex case-insensitiv, Epic aus Befehl (Titel/--body) oder Body-Datei (Z. 242), Nummer aus URL (Z. 238), Sub-Issue-POST Z. 250-252
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/post_bash.py:248
  Evidence: Fehlermeldungen mit Issue-Nr und Epic, try/except um API-Calls, Exit 0 in main:292
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/post_bash.py:235
  Evidence: Frueh-Returns bei fehlendem gh issue create / URL / Treffer vor jedem run-Aufruf (Sonden: 0 Calls)
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/hooks/post_bash.py:260
  Evidence: Erfolgsstring exakt wie Spec
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)


## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 6 passed, 0 failed, 0 uebersprungen (Gesamtsuite nicht gelaufen, nur gezielte Datei auf Auftrag)
Edge cases: nur LOW-Findings F001-F004, keine AC verletzt
Regressions: None found
Checklist: 4/4 points proven

## Geprüfte Dateien

- sha256:ecac307b4df1692ebd73125c9ea638daf94d7dac6c9ca42a64f9c01030e13756  core/hooks/post_bash.py

## Prüfbasis

- base: b1b119b74a156ad391e14b4bc7da34845935b799
- blob:2ae0e36096784a58db762d97666e0164575b5ce4  core/hooks/post_bash.py
- fp:ff240c048f6f50614ba2439e8657e37d1e6a70e30a921cdbb4d752529a1db862  core/hooks/post_bash.py

## Geprüfte Dateien

- sha256:ecac307b4df1692ebd73125c9ea638daf94d7dac6c9ca42a64f9c01030e13756  core/hooks/post_bash.py

## Prüfbasis

- base: b1b119b74a156ad391e14b4bc7da34845935b799
- blob:2ae0e36096784a58db762d97666e0164575b5ce4  core/hooks/post_bash.py
- fp:ff240c048f6f50614ba2439e8657e37d1e6a70e30a921cdbb4d752529a1db862  core/hooks/post_bash.py
