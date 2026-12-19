---
entity_id: ausfall-bemerken-1255
type: feature
created: 2026-12-19
updated: 2026-12-19
status: draft
version: "1.0"
workflow: feat-1255-ausfall-bemerken
tags: [dirigent, leitstand, herdr, labels, wiederanlauf]
---

# Ausfall bemerken: Label-Vertrag für den Wiederanlauf (#1255)

## Approval

- [ ] Approved

## Purpose

Ein Wächter auf dem Server soll abgestürzte Dirigent- und Leitstand-Sitzungen erkennen und
genau einmal ersetzen können. Dafür müssen die Sitzungen ihren Zustand ehrlich über Terminal-Labels
zeigen: ein Absturz hinterlässt die Labels, ein bewusstes Ende räumt sie ab. Diese Spec deckt nur
die Seite dieses Repos ab; das Verhalten des Wächters selbst ist henemm-infra#798.

## Source

- **File:** `core/hooks/dirigent_herdr.py`
- **Identifier:** `main()` (Label `openspec.dirigent` setzen und entfernen), `_sperre()` (zählt das Label nur bei laufendem Programm)
- **Weitere Quellen:** `core/agents/leitstand.md` (Rolle), `core/hooks/leitstand_ende.py` (neu, SessionEnd), `hooks/hooks.json`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `hc` (Herdr-CLI) | tool | Labels des eigenen Terminals setzen und leeren (`hc label <t> <schluessel>=`) |
| `core/hooks/herdr_needs_you.py` | module | Vorbild für einen SessionEnd-Hook mit stdin-Payload, fail-open |
| `core/hooks/herdr_env.py`, `hook_utils.framework_disabled` | module | Prüfung, ob Herdr-App und Framework aktiv sind (wie im Vorbild) |
| `scripts/sync_cloud_agents.py` | script | Spiegelt `core/agents/leitstand.md` in die Cloud-Agenten |
| henemm-infra#798 | extern | Server-Wächter, Verbraucher des Label-Vertrags (nicht Teil dieser Spec) |

## Scope

- **Affected Files:** `core/hooks/dirigent_herdr.py` (MODIFY), `core/agents/leitstand.md` (MODIFY), `core/hooks/leitstand_ende.py` (CREATE), `hooks/hooks.json` (MODIFY), `tests/test_dirigent_herdr_1150.py` (MODIFY), `tests/test_leitstand_ende_1255.py` (CREATE), `docs/dirigent.md` (MODIFY), `docs/bedienung.md` (MODIFY), `CHANGELOG.md` (MODIFY), Versionsdateien (MODIFY), Cloud-Agent-Kopien per `scripts/sync_cloud_agents.py` (MODIFY)
- **Nicht im Umfang:** der Server-Wächter (henemm-infra#798) und `core/herdr-app/openspec-cockpit` (wird nicht angefasst)
- **Estimated Changes:** ca. 60 Zeilen App-Code, dazu Tests und Doku

## Label-Vertrag (Schnittstelle zum Wächter)

| Label | Gesetzt von | Bedeutung | Bei bewusstem Ende | Bei Absturz |
|-------|-------------|-----------|--------------------|-------------|
| `openspec.rolle` | Leitstand beim Start | Sitzung ist ein Leitstand | geleert (leer = bewusst beendet) | bleibt stehen |
| `openspec.stand` | Leitstand | führendes Issue `<N>` (nicht `openspec.epic`) | irrelevant, da Rolle leer | bleibt stehen |
| `openspec.dirigent` | `dirigent_herdr.py` | Terminal führt `<Repo>#<Epic>` | entfernt | bleibt stehen |

Regeln des Wächters, nur als Abgrenzung (Umsetzung in henemm-infra#798):

- Ausfall heißt: `foreground.argv` zeigt nicht mehr `claude` oder `python`; der Status `state` zählt dafür nicht.
- Er handelt erst nach zwei Messungen in Folge.
- Er ersetzt genau einmal; endet die Ersatzsitzung binnen weniger Stunden erneut, gibt es nur eine Meldung an den PO.
- Sitzungen mit leerer `openspec.rolle` (bewusst beendet) oder fertige Sitzungen ersetzt er nie.

## Implementation Details

1. **`dirigent_herdr.py` `main()`:** Das `finally`-Aufräumen entfernt `openspec.dirigent` nur noch bei regulärem Ende (Rückgabe der Schleife) und bei Strg-C (`KeyboardInterrupt`). Bei SIGTERM und SIGHUP (`_abbruch` löst `SystemExit(128+signum)` aus) bleibt das Label stehen; der Wächter sieht dann „Dirigent ohne laufendes Programm“. Die Signal-Handler werden weiterhin wiederhergestellt. `_sperre` bleibt unverändert: es zählt das Label nur, wenn `foreground.argv` `dirigent_herdr.py` enthält, ein altes Label sperrt also niemanden aus.
2. **`leitstand.md`:** Beim Start trägt der Leitstand das führende Issue als `openspec.stand=<N>` ein (nicht `openspec.epic`, das den Dirigenten auslösen würde). Vor einem bewussten Selbstbeenden leert er `openspec.rolle` (`hc label $HC_TERMINAL_ID openspec.rolle=`). Danach läuft `python3 scripts/sync_cloud_agents.py`.
3. **SessionEnd-Hook `core/hooks/leitstand_ende.py` (Entscheidung: bauen):** liest die Payload von stdin; die Auswahl nach dem Feld `reason` geschieht im Skript, nicht per Matcher. Nur bei `reason == "prompt_input_exit"` (Ende per `/exit`) leert er `openspec.rolle` des eigenen Terminals `$HC_TERMINAL_ID` per `hc label <t> openspec.rolle=`; bei allen anderen Gründen, ausdrücklich auch bei `clear`, tut er nichts. Fehlt `hc` oder `HC_TERMINAL_ID`, ist die Payload unlesbar oder schlägt der Aufruf fehl: stiller Exit 0, keine Ausgabe (fail-open). Er wird als weiterer Eintrag im bestehenden SessionEnd-Block in `hooks/hooks.json` registriert (Timeout kurz, wie die Nachbarn).
4. **Doku und Auslieferung:** `docs/dirigent.md` (Label bleibt bei SIGTERM/SIGHUP), `docs/bedienung.md` (Leitstand: `/exit` räumt die Rolle ab), `CHANGELOG.md` unter `[Unreleased]`. Die Version wird im PR selbst angehoben (Einzel-Auslieferung) und beim Ausliefern gegen den aktuellen Hauptstand neu bestimmt, weil #1261 und #1205 parallel laufen.

## Expected Behavior

- **Input:** SIGTERM, SIGHUP, Strg-C oder reguläres Ende des Dirigenten; `/exit`, `/clear` oder anderes Ende einer Leitstand-Sitzung.
- **Output:** Labels nach der Tabelle im Label-Vertrag.
- **Side effects:** höchstens ein `hc label`-Aufruf je Ereignis; keine Ausgabe der Hooks.

## Known Limitations

- Ein hartes Ende (SIGKILL, Rechner aus) räumt nichts ab; genau das soll der Wächter als Ausfall sehen.
- Beendet ein Leitstand ohne `/exit` und ohne vorheriges Leeren (etwa Fenster schließen), sieht das wie ein Absturz aus; der Wächter ersetzt dann einmal.
- Nachweis nur mit Wegwerf-Aufbau (Test-Doubles, eigener Wegwerf-Bereich); laufende Sitzungen werden dafür nie beendet.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Ein per `/exit` beendeter Leitstand trägt kein `openspec.rolle` mehr, ein per `/clear` oder abgestürzter trägt es weiter; ein per SIGTERM beendeter Dirigent lässt `openspec.dirigent` stehen (am Wegwerf-Aufbau nachgewiesen, keine laufende Sitzung angefasst)
- [ ] Der Label-Vertrag steht in `docs/dirigent.md`, damit henemm-infra#798 sich darauf stützen kann
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given ein Dirigent führt `<Repo>#<Epic>` und Label `openspec.dirigent` steht / When das Programm per SIGTERM oder SIGHUP beendet wird / Then bleibt `openspec.dirigent` am Terminal stehen
  - Test: tests/test_dirigent_herdr_1150.py::test_f005_label_wird_bei_abbruch_entfernt (parametrisiert sigterm, sighup; angepasst)
- **AC-2:** Given ein Dirigent führt `<Repo>#<Epic>` / When er regulär endet (Epic fertig) oder per Strg-C unterbrochen wird / Then ist `openspec.dirigent` entfernt
  - Test: tests/test_dirigent_herdr_1150.py::test_f005_label_wird_bei_abbruch_entfernt (Fall interrupt) und ::test_main_endet_bei_erledigtem_epic_mit_einer_zeile
- **AC-3:** Given ein Terminal trägt `openspec.dirigent` ohne laufendes `dirigent_herdr.py` (Vordergrund ist eine Shell) / When ein neuer Dirigent für dasselbe Epic prüft / Then sperrt das alte Label ihn nicht aus
  - Test: tests/test_dirigent_herdr_1150.py::test_f005_label_ohne_laufendes_programm_fuehrt_nicht
- **AC-4:** Given SessionEnd mit `reason` gleich `prompt_input_exit`, gesetztem `HC_TERMINAL_ID` und vorhandenem `hc` / When der Hook läuft / Then ruft er genau `hc label <Terminal> openspec.rolle=` auf
  - Test: tests/test_leitstand_ende_1255.py::test_exit_leert_die_rolle
- **AC-5:** Given SessionEnd mit `reason` gleich `clear` oder einem anderen Grund außer `prompt_input_exit` / When der Hook läuft / Then ruft er `hc` nicht auf und `openspec.rolle` bleibt
  - Test: tests/test_leitstand_ende_1255.py::test_clear_und_andere_gruende_lassen_die_rolle
- **AC-6:** Given `hc` fehlt, `HC_TERMINAL_ID` ist leer, die Payload ist kaputt oder `hc` schlägt fehl / When der Hook läuft / Then endet er mit Exit 0 ohne Ausgabe
  - Test: tests/test_leitstand_ende_1255.py::test_fehlende_voraussetzungen_enden_still
- **AC-7:** Given `hooks/hooks.json` / When man den Block `SessionEnd` liest / Then enthält er `leitstand_ende.py` als weiteren Eintrag neben den bestehenden vier Hooks, und die Datei bleibt gültiges JSON
  - Test: tests/test_leitstand_ende_1255.py::test_hook_ist_im_session_end_block_registriert
- **AC-8:** Given `core/agents/leitstand.md` / When man die Rolle liest / Then verlangt sie `openspec.stand=<N>` statt `openspec.epic` und das Leeren von `openspec.rolle` vor dem bewussten Selbstbeenden, und die Cloud-Agent-Kopien sind synchron
  - Test: tests/test_leitstand_ende_1255.py::test_leitstand_rolle_nennt_stand_und_leeren

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):

- `pytest tests/test_dirigent_herdr_1150.py` (AC-1 bis AC-3; GIVEN sigterm/sighup WHEN Abbruch THEN Label bleibt, GIVEN interrupt WHEN Abbruch THEN Label entfernt)
- `pytest tests/test_leitstand_ende_1255.py` (AC-4 bis AC-8; Test-Double für `hc` als Skript im Wegwerf-Ordner, GIVEN reason=prompt_input_exit WHEN Hook THEN Label geleert)
- Regressionslauf der bestehenden Tests, insbesondere der Hook- und Cloud-Agent-Synchronisationstests

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Es ändert sich nur, wann bestehende Labels abgeräumt werden, plus ein kleiner fail-open Hook nach bekanntem Muster; keine neue Struktur und keine neue Abhängigkeit.

## Changelog

- 2026-12-19: Initial spec created
