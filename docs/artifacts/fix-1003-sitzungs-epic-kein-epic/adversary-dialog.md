# Adversary Dialog — fix-1003-sitzungs-epic-kein-epic
Spec: docs/specs/fast/sitzungs-epic-kein-epic-1003.md
Datum: 2026-12-16 12:12

## Checkliste
- [x] **AC-1:** Given der Arbeitsbereich heißt „#N …“, N ist keine Sammelaufgabe und hat ein Eltern-Issue E im selben Repo / When `endstate` läuft / Then gilt E als Sitzungs-Epic: Vorschlag ist das erste freie Teil von E, ohne freies Teil nennt `SUGGEST_EPIC` die Nummer E, nie N.
- [x] **AC-2:** Given der Arbeitsbereich heißt „#N …“, N ist keine Sammelaufgabe und hat kein Eltern-Issue im selben Repo / When `endstate` läuft / Then gilt die übliche Rangfolge ohne Sitzungs-Epic, und `epic-leer` erscheint nicht.
- [x] **AC-3:** Given N hat keine Unter-Issues, trägt aber das Label `epic` oder wird von einem offenen Issue mit „Teil von #N“ genannt / When `endstate` läuft / Then bleibt N das Sitzungs-Epic wie bisher.
- [x] **AC-4:** Given N hat keine Unter-Issues und lässt sich nicht lesen (404 oder Fehler beim Abruf von N oder seines Eltern-Issues) / When `endstate` läuft / Then bleibt das Verhalten wie bisher (N als Epic), der Lauf endet mit Exit 0.
- [x] **AC-5:** Given eine andere Sitzung bearbeitet ein Teil-Issue / When N auf das Eltern-Epic E aufgelöst wird oder ohne Epic bleibt / Then wird dieses Teil weiterhin nicht vorgeschlagen.

## Dialog

### Runde 1
**Adversary:** AC-1 bis AC-5 auf dem `endstate`-Weg belegt, zwei Befunde führten zu BROKEN. F001 (HIGH, core/hooks/dirigent.py:314): `dirigent._soll` nutzt `_fetch_session` mit; ein Epic ohne Unter-Issues wurde auf sein Eltern-Epic umgelenkt und der Plan startete Sitzungen für fremde Teile. F002 (MEDIUM): ein offener PR mit „Part of #N“ machte N zur Sammelaufgabe. F003 (LOW): Fehler außer 404 beim Abruf der Unter-Issues des Eltern-Epics ergibt keinen Vorschlag, kein Spec-Verstoß.
**Implementierer:** F001 behoben (Umlenkung nur, wenn `issues` übergeben wird), F002 behoben (Pull Requests zählen nicht als Textkind), drei Tests ergänzt. F003 unverändert.

### Runde 2
**Adversary:** F001 und F002 mit denselben Stub-Proben nachgestellt: `_soll(48)` liefert `[]` (Code reference: core/hooks/next_suggestion.py:462); PR mit „Part of #48“ ergibt Epic 13 und Vorschlag 50 (Code reference: core/hooks/next_suggestion.py:431). Übrige Randfälle unverändert, keine neuen Regressionen.
**Implementierer (Beweis):**

Confirmation:
  AC: AC-1
  Code reference: core/hooks/next_suggestion.py:444
  Evidence: Teil-Issue mit Eltern im selben Repo ergibt Eltern-Epic und dessen erstes freies Teil; test_1003_ac1_teil_issue_nimmt_eltern_epic.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/next_suggestion.py:443
  Evidence: Eltern im fremden Repo oder kein Eltern-Issue ergibt kein Sitzungs-Epic; test_1003_ac2_ohne_eltern_uebliche_rangfolge.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/next_suggestion.py:429
  Evidence: Label epic oder offenes Textkind (ohne PRs) behält N; test_1003_ac3_label_oder_textkind_bleibt_epic, test_1003_offener_pr_ist_kein_textkind.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/next_suggestion.py:438
  Evidence: Fehler beim Abruf von N oder Eltern-Issue behält N; test_1003_ac4_n_unlesbar_bleibt_wie_bisher, test_1003_ac4_eltern_abruf_fehler_bleibt_wie_bisher.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/next_suggestion.py:340
  Evidence: busy zählt vor jeder Verzweigung als belegt; test_1003_ac5_belegtes_teil_bleibt_ausgeschlossen.
  Status: CONFIRMED

Confirmation:
  AC: Was darf sich nicht ändern
  Code reference: core/hooks/next_suggestion.py:462
  Evidence: Mit Unter-Issues kein Zusatzabruf; Dirigent übergibt keine issues; test_1003_dirigent_soll_folgt_nie_dem_eltern_epic.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Offen ohne Blockade: F003 (LOW); bis zu drei zusätzliche Abrufe im 8-Sekunden-Budget; Textkinder jenseits der ersten 100 offenen Einträge werden nicht gesehen.

## Geprüfte Dateien

- sha256:f2dfc3d977c68465a5cb8c1d27d8df54c11d442759b3181897a3baf71185defe  core/hooks/next_suggestion.py

## Prüfbasis

- base: 2d7868369d2fb63bef0a465e41821f6f93684c4a
- blob:9589b472ccaf2ce3bf6b3a7edf73011a87e8e486  core/hooks/next_suggestion.py
- fp:257b15fb589fc0c91b3196ed1e3602ec991efbe2b32b3680263f73902279276c  core/hooks/next_suggestion.py
