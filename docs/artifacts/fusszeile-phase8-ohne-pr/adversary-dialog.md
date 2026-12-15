# Adversary Dialog — fusszeile-phase8-ohne-pr
Spec: docs/specs/fix-947-fusszeile-nacharbeit.md
Datum: 2026-12-15 21:42

## Checkliste
- [x] **Input:** Stand `phase8_complete`, `ship_status: open`, Issue geschlossen, kein PR.
- [x] **Output:** sauber → `skipped` (✅); ungesichert → bleibt `open`; PR gemergt → `done`.
- [x] **Side effects:** Sweep schreibt nur `ship_status` und archiviert wie `endstate`.
- [x] **AC-1:** Given Issue geschlossen, kein PR, und eine geänderte tracked Datei im Projektordner / When `endstate` läuft / Then bleibt `ship_status` `open` und die Fußzeile meldet kein ✅.
- [x] **AC-2:** Given Issue geschlossen, kein PR, ausgecheckter Zweig mit Commit außerhalb `origin/main` ohne `#N` im Betreff / When `endstate` läuft / Then bleibt der Stand `open`.
- [x] **AC-3:** Given lokaler Zweig mit der Issue-Nummer im Namen und Commits außerhalb `origin/main` / When `endstate` läuft / Then bleibt der Stand `open`.
- [x] **AC-4:** Given sauberer Ordner, Issue geschlossen, kein PR / When `endstate` läuft / Then wird `skipped` gesetzt und die Fußzeile meldet ✅ (kein Rückschritt).
- [x] **AC-5:** Given Stände mit PR gemergt, ohne PR sauber, Issue offen, gh-Fehler / When `ship-sweep` läuft / Then werden `done` und `skipped` gesetzt, die anderen bleiben `open`, ein zweiter Lauf ändert nichts.
- [x] **AC-6:** Given SessionStart / When `session_banner.py` läuft / Then wird der Sweep losgelöst gestartet, und ein Startfehler bricht den Hook nie ab.

## Dialog

### Runde 1
**Adversary:** Tests: test_ship_sweep_947, test_endstate_ohne_pr_947, test_endstate_abgleich_927, test_session_banner: 43 passed, 0 failed (venv im Scratchpad, pytest war systemweit nicht installiert). Sondierung in tmp-Repos (kein echter State): sauber=nein; Zweig fix-9470 voraus bei Issue 947=nein (Lookaround greift), bei 9470=ja; detached HEAD voraus=ja; nur Stash=nein; nur untracked=nein (spec-konform); kein origin=unbekannt; nicht existierender Ordner=unbekannt (fail-safe); Issue None=nein.

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/workflow.py:5412
  Description: `_reconcile_unsecured_work` prueft den ausgecheckten Zweig nur, wenn er nicht main/master ist. Lokaler main mit unveroeffentlichten Commits ohne `#N` liefert `nein`, der Stand wird `skipped` (reproduziert in tmp-Repo: local main ahead -> nein).
  Spec requirement: Purpose — `skipped` darf ungesicherte Arbeit nie als erledigt melden (Impl.-Detail (b) sagt allerdings wortlich "nicht Hauptzweig")
  Conflict: Spec-Text und Zweck widersprechen sich fuer lokalen main voraus von origin/main.
  Remediation: auch main/master gegen origin/main pruefen (rev-list --count HEAD --not origin/main).

Finding:
  ID: F002
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/workflow.py:6299
  Description: `_ship_sweep_candidates` nimmt die ersten 20 `open`-Staende in sortierter Reihenfolge, ohne Rotation. Dauerhaft ungesicherte/unbekannte Staende (bleiben open) belegen die 20 Plaetze; spaetere Altfaelle werden nie erreicht (Aushungern).
  Spec requirement: AC-5 / DoD — Altfaelle werden selbsttaetig aufgeraeumt (Limit 20 je Lauf)
  Conflict: Limit ist spec-konform, fuehrt aber bei >=20 haengenden Staenden zu dauerhaft nicht bearbeiteten Altfaellen.
  Remediation: nach Alter/mtime rotieren oder nur bereits geprueften Stand mit Zeitstempel ueberspringen.

### Runde 2
**Adversary:** Angriff auf Fail-open: `start_ship_sweep` (core/hooks/session_banner.py:601) faengt jede Exception um Popen, kein wait, start_new_session, stdout/stderr DEVNULL; Aufruf in main (core/hooks/session_banner.py:631) ausserhalb jedes try, aber die Funktion wirft nie (project_dir(payload_cwd) wird vorher als Argument ausgewertet, ist aber schon vorher im Hook benutzt). cmd_ship_sweep (core/hooks/workflow.py:6317) schluckt Exception und SystemExit pro Stand und gesamt, gibt nur Zaehler aus. Idempotenz: bereits geschlossene Staende haben ship_status != open und fallen aus den Kandidaten. Rest-Risiko: parallele SessionStarts starten parallele Sweeps (Race auf denselben Stand); _ship_write/_patch_state sind laut Code zustandsbasiert, kein Datenverlust beobachtet, nicht mit Last getestet. Git-Fehler: jedes None -> unbekannt -> Stand bleibt open (belegt per Probe). Ob `skipped` bei dirty tracked/Zweig voraus/Issue-Nummer gesetzt werden kann: nein, ausser F001.
**Implementierer:** keine Antwort (nur Spezifikations-/Codeprüfung).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:6263
  Evidence: `_endstate_outcome` verlangt `_reconcile_unsecured_work == "nein"`; status --porcelain nicht leer -> ja.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:5412
  Evidence: HEAD-Zweig ausser main/master wird mit rev-list --count gegen origin/main geprueft (Probe detached/feature: ja).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:5416
  Evidence: Regex (?<!\d)N(?!\d) auf Zweignamen; 9470 passt nicht auf 947, 9470 passt auf 9470.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:6263
  Evidence: sauberes Repo -> nein -> skipped; Test test_sauber_wird_skipped gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:6317
  Evidence: Sweep ruft _endstate_reconcile je Stand, Zaehler, Idempotenz-Test gruen (Einschraenkung F002).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/session_banner.py:601
  Evidence: Popen losgeloest, try/except; Test test_banner_startet_sweep_failopen gruen.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: AMBIGUOUS
Alle 6 ACs bestaetigt, 43 Tests gruen. Offen zur menschlichen Bewertung: F001 (lokaler main voraus -> skipped, spec-wortlich erlaubt, zweckwidrig) und F002 (Aushungern bei Limit 20).

## Geprüfte Dateien

- sha256:62b9ac13141f72c410f956a7aee0c8f2f375739a8c39791567e5516455d9b1d5  core/hooks/session_banner.py
- sha256:cb4e96679514deb0ef0be5f9d1a176b72b6156447628d4f1de42b5339c9772f2  core/hooks/workflow.py

## Prüfbasis

- base: 6ba5c413da8674eece2383a99c538ac9e3fb3cd1
- blob:7703e8b7f5cba00b67f9ee9f45a98ee4b8fed910  core/hooks/session_banner.py
- blob:5da2e04255ce62df6847a167026fadcb7745c1ac  core/hooks/workflow.py
- fp:0aac76c95c610d7150ef2ec5b503fb2312603601ef05963c855403e4b93aff0a  core/hooks/session_banner.py
- fp:c41af0e5f05d7def53f82c3e884a31e2441c63d3553852082fd8ab89060d2f96  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:62b9ac13141f72c410f956a7aee0c8f2f375739a8c39791567e5516455d9b1d5  core/hooks/session_banner.py
- sha256:1bdf879b1bc183a6e78dc523a7fa89de9564efe8ba1f01b576a5a3f3ef9eae90  core/hooks/workflow.py

## Prüfbasis

- base: 6ba5c413da8674eece2383a99c538ac9e3fb3cd1
- blob:7703e8b7f5cba00b67f9ee9f45a98ee4b8fed910  core/hooks/session_banner.py
- blob:60592e5ef5a263271c2c8d19f65232ad033135c6  core/hooks/workflow.py
- fp:0aac76c95c610d7150ef2ec5b503fb2312603601ef05963c855403e4b93aff0a  core/hooks/session_banner.py
- fp:c9c6140615e8790da30b6f4b4d0dd56e8b3b689f09582c9b7425e8fa741a9136  core/hooks/workflow.py

## Runde 3

Nachpruefung F001/F002 nach Fix in `_reconcile_unsecured_work`.

- F001: BEHOBEN. HEAD wird immer gegen origin/main geprueft. Ad-hoc in Wegwerf-Repos belegt: sauberer main == origin/main -> nein (skipped); main lokal voraus -> ja; Detached HEAD voraus -> ja; Detached HEAD auf origin/main -> nein; fehlendes origin -> unbekannt. Keine Regression.
- F002: AKZEPTIERT (Known Limitation, Tech Lead; Altfaelle 7, Limit 20).
- Tests: test_ship_sweep_947, test_endstate_ohne_pr_947, test_endstate_abgleich_927, test_session_banner: 44 passed, 0 failed, 0 uebersprungen.

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:5397
  Evidence: HEAD immer geprueft (branches = ["HEAD"]), Git-Fehler -> unbekannt, status/refs None -> unbekannt.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/session_banner.py:601
  Evidence: unveraendert, Tests gruen.
  Status: CONFIRMED

## Verdict

VERDICT: VERIFIED
F001 behoben, F002 als Known Limitation akzeptiert. 44 Tests gruen, keine Regression.

## Geprüfte Dateien

- sha256:62b9ac13141f72c410f956a7aee0c8f2f375739a8c39791567e5516455d9b1d5  core/hooks/session_banner.py
- sha256:1bdf879b1bc183a6e78dc523a7fa89de9564efe8ba1f01b576a5a3f3ef9eae90  core/hooks/workflow.py

## Prüfbasis

- base: 6ba5c413da8674eece2383a99c538ac9e3fb3cd1
- blob:7703e8b7f5cba00b67f9ee9f45a98ee4b8fed910  core/hooks/session_banner.py
- blob:60592e5ef5a263271c2c8d19f65232ad033135c6  core/hooks/workflow.py
- fp:0aac76c95c610d7150ef2ec5b503fb2312603601ef05963c855403e4b93aff0a  core/hooks/session_banner.py
- fp:c9c6140615e8790da30b6f4b4d0dd56e8b3b689f09582c9b7425e8fa741a9136  core/hooks/workflow.py
