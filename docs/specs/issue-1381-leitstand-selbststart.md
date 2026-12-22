# Mini-Spec: Leitstand startet selbst, wenn eine Sitzung wartet (#1381)

Teil von #1374, aus #1378 herausgelöst. Wartet eine Arbeitssitzung und läuft kein Leitstand ihres Projekts (auf irgendeinem Rechner), wird genau einer gestartet, ohne Fenster.

## Scope

- **Affected Files:** `core/hooks/leitstand_start.py` (neu), `core/hooks/herdr_needs_you.py`, `core/agents/leitstand.md`, `docs/bedienung.md`, `changes/1381-leitstand-selbststart.md`, `tests/test_leitstand_selbststart_1381.py` (neu)
- **Estimated Changes:** ~150 LoC neues Modul, ~15 LoC in `herdr_needs_you.py`, Doku und Tests
- **Nicht dabei:** der Server-Wächter (henemm-infra#798, bleibt unverändert), Cockpit-Ansichten (#1379/#1380), Einrichtung der Rechner.

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Echtlauf auf dem MacBook Pro: Wegwerf-Projekt in einem Temp-Ordner, ohne Fenster, ohne Tasten; Beleg aus Log und `hc ls`; das Terminal stoppt der Echtlauf selbst, nie einen vorhandenen Leitstand
- [ ] Regressionslauf grün

## Verhalten

1. **Erkennung „Leitstand läuft“:** `hc ls --label openspec.rolle=leitstand --json` auf dem eigenen Rechner und allen Rechnern aus `~/.openspec/leitstand.json`. Es zählt jeder Status, auch blocked, idle oder abgestürzt mit stehengebliebener Rolle (der Server-Wächter ersetzt ihn). Er passt zum Projekt, wenn `openspec.projekt` (normalisiert) gleich ist, oder ohne Projektlabel der Arbeitsordner (über `hc get`) das Projekt enthält. Ist ein Rechner nicht erreichbar, lässt sich das Fehlen nicht belegen: kein Start, Grund ins Log, der nächste Stop versucht es erneut.
2. **Kein Doppelstart:** (a) Claim je Projekt auf dem Zielrechner, atomar per `mkdir ~/.openspec/leitstand-start/<repo>.lock`, gilt 120 s, ältere gelten als verwaist; (b) nach gewonnenem Claim Erkennung ein zweites Mal; (c) Start mit beiden Labels; (d) Nachweis per `hc ls --label` am Ziel, dann Claim freigeben; scheitert der Start, wird der Claim freigegeben und der Grund geloggt. Zusätzlich Entprellung: je Projekt höchstens eine Prüfung je 60 s auf dem eigenen Rechner.
3. **Ort:** `sitzung-starten.sh --ort <repo>` liefert `ZIEL` und `ORDNER`; Projekt ist der Ordnername des Haupt-Repos, nicht des Worktrees. `ZIEL=keins` oder kein Ort: nichts starten, Grund ins Log. Fehlt `~/.config/herdr-core/leitstand-agent.json` auf dem Ziel: nicht starten, Grund ins Log.
4. **Start ohne Fenster:** `hc run --bg --no-parent --keep` mit den Labels `herdr.space=sp<uuid4hex>`, `openspec.rolle=leitstand`, `openspec.projekt=<repo>`, `--cwd <ORDNER>`, Befehl `claude --agents … --agent leitstand "<Auftrag>"`. Auf dem Zielrechner direkt, sonst per ssh. Nie `herdr-app do space.new` (das öffnet ein Fenster). Der Auftrag nennt Projekt, automatischen Start und die wartende Sitzung (Rechner/Adresse).
5. **Auslöser:** nur eine wartende Sitzung (Stop mit Wartemeldung), die selbst kein Leitstand ist. Aus bei `OPENSPEC_LEITSTAND_SELBSTSTART=0`, bei `framework_disabled()` und im Druckmodus (`-p`), also hinter denselben Vorbedingungen wie `herdr_needs_you._ziel()`. Der Hook ruft `leitstand_start.py sicherstellen` losgelöst (`start_new_session=True`) auf, bleibt fail-open, Exit 0, keine Ausgabe, nie blockierend.
6. **Log:** `~/.claude/openspec-leitstand/selbststart.log`, je Entscheidung eine Zeile mit Zeit, Projekt und Ergebnis (gestartet, vorhanden, anderer startet, kein Ort, nicht erreichbar, Fehler).
7. **CLI:** `leitstand_start.py sicherstellen --projekt <repo> [--ordner <abs> --ziel <iMac|MacBook> --auftrag-zusatz …]`; ohne `--ordner/--ziel` Ortsabfrage. Ausgabe `ERGEBNIS=<gestartet|vorhanden|anderer-startet|kein-ort|nicht-erreichbar|fehler>`, Exit im Hook-Aufruf immer 0.

Wiederverwendet aus `core/hooks/leitstand_warten.py`: `_hc`, `rechner_liste`, `projekt_von`.

## Acceptance Criteria

- **AC-1:** Given kein Leitstand des Projekts läuft auf eigenem Rechner oder in der Rechnerliste / When `sicherstellen` aufgerufen wird / Then wird genau ein Leitstand per `hc run --bg --no-parent --keep` gestartet und `ERGEBNIS=gestartet` ausgegeben.
  - Test: `tests/test_leitstand_selbststart_1381.py::test_start_bei_fehlendem_leitstand`
- **AC-2:** Given ein Leitstand des Projekts existiert, auch im Zustand blocked oder mit Rolle ohne Projektlabel und passendem Arbeitsordner / When `sicherstellen` aufgerufen wird / Then wird nichts gestartet und `ERGEBNIS=vorhanden` ausgegeben.
  - Test: `tests/test_leitstand_selbststart_1381.py::test_kein_start_bei_vorhandenem_leitstand`
- **AC-3:** Given nur der Leitstand eines anderen Projekts läuft / When `sicherstellen` für dieses Projekt aufgerufen wird / Then wird ein neuer Leitstand gestartet.
  - Test: `tests/test_leitstand_selbststart_1381.py::test_leitstand_anderes_projekt_zaehlt_nicht`
- **AC-4:** Given der Leitstand des Projekts läuft auf einem anderen Rechner der Liste / When `sicherstellen` aufgerufen wird / Then wird nichts gestartet.
  - Test: `tests/test_leitstand_selbststart_1381.py::test_leitstand_auf_anderem_rechner_verhindert_start`
- **AC-5:** Given ein Rechner der Liste ist nicht erreichbar / When `sicherstellen` aufgerufen wird / Then wird nichts gestartet, `ERGEBNIS=nicht-erreichbar` ausgegeben und der Grund geloggt.
  - Test: `tests/test_leitstand_selbststart_1381.py::test_nicht_erreichbarer_rechner_kein_start`
- **AC-6:** Given zwei gleichzeitige Aufrufe für dasselbe Projekt / When beide den Claim versuchen / Then startet genau einer, der andere meldet `anderer-startet`.
  - Test: `tests/test_leitstand_selbststart_1381.py::test_zwei_gleichzeitige_aufrufe_ein_start`
- **AC-7:** Given ein Claim ist älter als 120 s / When `sicherstellen` aufgerufen wird / Then gilt er als verwaist, wird übernommen und der Start läuft.
  - Test: `tests/test_leitstand_selbststart_1381.py::test_verwaister_claim_wird_uebernommen`
- **AC-8:** Given für das Projekt lief vor weniger als 60 s eine Prüfung auf dem eigenen Rechner / When der Hook erneut auslöst / Then findet keine weitere Prüfung statt (Entprellung).
  - Test: `tests/test_leitstand_selbststart_1381.py::test_entprellung_60_sekunden`
- **AC-9:** Given der Stop-Hook einer Sitzung / When sie wartet und selbst kein Leitstand ist / Then ruft er `leitstand_start.py sicherstellen` losgelöst auf; bei einer Leitstand-Sitzung, bei `OPENSPEC_LEITSTAND_SELBSTSTART=0`, bei `framework_disabled()` und im Druckmodus ruft er nichts auf; Exit 0, keine Ausgabe.
  - Test: `tests/test_leitstand_selbststart_1381.py::test_hook_ausloeser`
- **AC-10:** Given die Ortsabfrage liefert keinen Ort oder `ZIEL=keins`, oder die Agent-JSON fehlt auf dem Ziel / When `sicherstellen` aufgerufen wird / Then wird nichts gestartet und der Grund geloggt (`kein-ort` bzw. `fehler`).
  - Test: `tests/test_leitstand_selbststart_1381.py::test_kein_ort_und_agent_json_fehlt`
- **AC-11:** Given ein Start / When der Befehl gebaut wird / Then enthält er `--bg`, `openspec.rolle=leitstand` und `openspec.projekt=<repo>`, und weder `herdr-app` noch `space.new`.
  - Test: `tests/test_leitstand_selbststart_1381.py::test_startbefehl_labels_ohne_fenster`
- **AC-12:** Given jede Entscheidung von `sicherstellen` / When sie fällt / Then steht in `selbststart.log` genau eine Zeile mit Zeit, Projekt und Ergebnis.
  - Test: `tests/test_leitstand_selbststart_1381.py::test_logzeile_je_entscheidung`
- **AC-13:** Given Anleitung und Agent-Definition / When sie gelesen werden / Then nennt `docs/bedienung.md` (Leitstand je Projekt) den Selbststart samt Schalter, und `core/agents/leitstand.md` weist darauf hin, dass der Leitstand automatisch gestartet sein kann.
  - Test: `tests/test_leitstand_selbststart_1381.py::test_doku_nennt_selbststart`
- **AC-14:** Given ein Wegwerf-Projekt in einem Temp-Ordner auf dem MacBook Pro / When `sicherstellen` real läuft, ohne Fenster und ohne Tasten / Then belegen Log und `hc ls --label` genau einen gestarteten Leitstand, ein zweiter Aufruf meldet `vorhanden`, und der Echtlauf stoppt nur sein eigenes Terminal.
  - Test: `tests/test_leitstand_selbststart_1381.py::test_echtlauf_macbook` (läuft nur mit `OPENSPEC_ECHTLAUF=1`, sonst übersprungen; Beleg im Issue)

## Was darf sich nicht ändern

- Der Server-Wächter bleibt unverändert; ein abgestürzter Leitstand wird weiter von ihm ersetzt.
- Der Hook bleibt fail-open, blockiert nie und gibt nichts aus.
- Ein vorhandener Leitstand wird nie beendet oder ersetzt.
- Höchstens ~150 Zeilen neues Modul und ~15 Zeilen in `herdr_needs_you.py`.

## Verworfene Alternativen

- Start im Wächter auf dem Server (henemm-infra#798): bräuchte den Wartezustand aller Rechner und liegt in einem anderen Repo.
- Start im Leitstand-Wartehook: gibt es gerade keinen Leitstand, läuft dieser Hook nicht.

## Bekannte Grenzen

- Solange ein Rechner nicht erreichbar ist, wird kein Leitstand gestartet (Schutz vor Doppelstart).
- Ein per `/exit` beendeter Leitstand wird beim nächsten Warten neu gestartet (gewollt).

## Manuelle Test-Schritte

Keine für den PO. Claude führt den Echtlauf (AC-14) selbst auf dem MacBook Pro aus und legt den Beleg ins Issue.

## Test Plan

- `pytest tests/test_leitstand_selbststart_1381.py -n 4` (AC-1 bis AC-13, alles mit untergeschobenen hc/ssh/Ort-Aufrufen, kein echter Rechner)
- `OPENSPEC_ECHTLAUF=1 pytest tests/test_leitstand_selbststart_1381.py -k echtlauf` (AC-14, nur auf dem MacBook Pro)
- `pytest tests -n 4` (Regressionslauf)

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Kleines neues Modul im bestehenden Hook-Muster (losgelöster Aufruf, fail-open); keine neue Architekturgrenze.

## Changelog

- 2026-12-22: Initial spec created
