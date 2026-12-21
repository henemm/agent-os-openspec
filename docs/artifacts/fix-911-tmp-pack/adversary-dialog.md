# Adversary Dialog — fix-911-tmp-pack
Spec: docs/specs/fast/fix-911-tmp-pack.md
Datum: 2026-12-21 19:29

## Checkliste
- [x] **AC-1:** Given ein Fetch, der gerade `objects/pack/tmp_pack_*` schreibt / When er in den Timeout läuft / Then ist die Datei danach gelöscht und `_git` liefert wie bisher `None`
- [x] **AC-2:** Given fremde `tmp_*`-Dateien unter `objects/`, die die eigene Prozessgruppe nicht offen hat (ältere Reste oder paralleler git-Vorgang, auch neuer als der Fetch-Start) / When der Fetch in den Timeout läuft / Then bleiben alle erhalten
- [x] **AC-3:** Given die offenen Dateien lassen sich nicht ermitteln (kein `/proc`, `lsof` fehlt, hängt oder scheitert) / When der Fetch in den Timeout läuft / Then wird nichts gelöscht, die Prozessgruppe trotzdem beendet und kein Fehler geworfen
- [x] **AC-4:** Given eine offene Datei, deren Name nicht mit `tmp_` beginnt oder die außerhalb des `objects`-Ordners dieses Repos liegt / When der Fetch in den Timeout läuft / Then bleibt sie erhalten
- [x] **AC-5:** Given ein Aufruf in einem Worktree / When sein Fetch in den Timeout läuft / Then werden die eigenen Reste im gemeinsamen `objects`-Ordner des Haupt-Repos gelöscht
- [x] **AC-6:** Given ein Fetch-Timeout mit hängendem `lsof` / When aufgeräumt wird / Then dauert das Aufräumen höchstens rund 1 Sekunde länger, damit der Sitzungsstart unter seiner 10-Sekunden-Grenze bleibt

## Dialog

Zweite und letzte Pruefung gegen den nachgebesserten Code; erste Fassung: adversary-dialog-runde1.md.

### Runde 1
**Adversary:** Beweis je AC gegen den jetzigen Code. Gesamtlauf `pytest -n 4`: 9041 passed, 39 skipped, 0 failed (test-run-output.txt). Zieltests plus Banner-Tests: 40 passed. `qa_gate.test_command` ist leer, deshalb direkter Lauf.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/session_banner.py:341
  Evidence: Echter file://-Fetch in Wegwerf-Repos mit echtem lsof: tmp_pack_ gesehen, danach keiner, Ergebnis None; Unterordner, Umlaut-Pfad unter LC_ALL=C, LANG=C und ohne LANG.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/session_banner.py:411
  Evidence: lsof -g waehlt nur die eigene Gruppe; test_ac2 (alte Reste, paralleler offener Vorgang) gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/session_banner.py:345
  Evidence: lsof fehlt / exit 1 / Unsinn / haengt: nichts geloescht, Gruppe im finally beendet; ohne Waechter kein Anhalten und nichts geloescht (Test); ohne killpg kein Fehler (Probe).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/session_banner.py:435
  Evidence: Direkte Probe: tmp_pack geloescht; keep.pack, objects-x (auch per ..-Pfad), Symlink nach aussen, Ordner tmp_dir und objects bleiben.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/session_banner.py:425
  Evidence: --git-common-dir; test_ac5 aus Worktree gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/session_banner.py:415
  Evidence: Test haengt jetzt wirklich (/bin/sleep). Probe mit haengendem lsof samt Kindprozess: 1.01 s. Waechterstart max 0.003 s, _kill_fetch_group ohne Haenger max 0.075 s.
  Status: CONFIRMED

**Implementierer:** F001 per Waechter, F002 per UTF-8-Locale, F003 per Kommentar.

### Runde 2
**Adversary:** Angriff auf den Waechter und die Nachbesserungen.

- Aufrufer waehrend lsof beendet (core/hooks/session_banner.py:338): SIGTERM, SIGKILL, SIGHUP, ganze Prozessgruppe (TERM/KILL), Aufrufer samt Kindern (TERM/KILL, beide Reihenfolgen bei TERM): in keinem Fall blieb ein Prozess der Fetch-Gruppe oder der Waechter zurueck (macOS, w.py/w2.py).
- Rest-Prozesse im Normalfall (core/hooks/session_banner.py:347): Waechter wird beendet und eingesammelt (returncode -9, 20 Durchlaeufe); nach allen Proben keine Waechter und keine angehaltenen Prozesse.
- Waechter feuert wirklich (core/hooks/session_banner.py:368): mit python -I -S, venv und /usr/bin/python3, angehaltene Gruppe wird nach Frist beendet.
- PGID-Wiederverwendung: killpg durch den Waechter geschieht nur, wenn der Hook vor _stop_waechter stirbt. Vor dem Einsammeln ist die PGID belegt; danach muesste binnen 3 s dieselbe Nummer neu als Gruppenleiter vergeben werden. Vernachlaessigbar, nicht per Probe erzwungen.
- Zeitbudget: Waechter wartet nicht, er laeuft nebenher; 3 s liegen ueber lsof (1 s) plus Beenden (1 s).
- Windows: killpg fehlt, Weg faellt auf proc.kill, Waechter wird ebenso per kill beendet.
- Mutationsprobe (Kopie im Scratchpad, Waechter und Locale entfernt): test_f001_getoeteter_aufrufer und test_f002 werden rot.
- F002 (core/hooks/session_banner.py:409): behoben, per Probe und Test.
- F003 (core/hooks/session_banner.py:429): Backslash- und Gross-/Kleinschreibungs-Pfade bleiben weiter liegen, jetzt als bewusst im Code vermerkt.
- Nicht geprueft: echtes Linux; wie Claude Code einen Hook beim Zeitlimit beendet. Ein Signal, das gezielt auch den abgekoppelten Waechter vor dem Aufrufer trifft, ist nur fuer die oben genannten Faelle belegt.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/session_banner.py:429
  Description: Repo-Pfad mit Backslash oder cwd in abweichender Gross-/Kleinschreibung: tmp_pack_ bleibt liegen (Probe).
  Spec requirement: AC-1
  Conflict: exotischer Randfall, sichere Richtung (nichts Falsches wird geloescht), bewusst so dokumentiert.
  Remediation: keine noetig.

F001 (MEDIUM) und F002 (LOW) aus der ersten Pruefung sind behoben.

**Implementierer:** keine weitere Aenderung.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

AC-1 bis AC-6 und "Was darf sich nicht aendern" belegt. Offen nur F003 (LOW, bewusst). Tests: 9041 passed, 0 failed, 39 uebersprungen.

## Geprüfte Dateien

- sha256:5fe73141ac7f7a159cf39fd6b65f8217a497b0e77d625c0e82dbdcadc2e52089  core/hooks/session_banner.py

## Prüfbasis

- base: 2d0e0b7f57d807a04ad4e07e94f599c7a752e6e6
- blob:4e397bb6b67fd4fbada4d97457a86acbe9702ba0  core/hooks/session_banner.py
- fp:bb292c260a18ce550d48bb9d54c9ffcbfb9d9699fe472c7edcd6408c8d53c114  core/hooks/session_banner.py

## Geprüfte Dateien

- sha256:5fe73141ac7f7a159cf39fd6b65f8217a497b0e77d625c0e82dbdcadc2e52089  core/hooks/session_banner.py

## Prüfbasis

- base: 2d0e0b7f57d807a04ad4e07e94f599c7a752e6e6
- blob:4e397bb6b67fd4fbada4d97457a86acbe9702ba0  core/hooks/session_banner.py
- fp:bb292c260a18ce550d48bb9d54c9ffcbfb9d9699fe472c7edcd6408c8d53c114  core/hooks/session_banner.py
