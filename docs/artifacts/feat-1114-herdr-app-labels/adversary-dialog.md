# Adversary Dialog — feat-1114-herdr-app-labels
Spec: docs/specs/fast/feat-1114-herdr-app-labels.md
Datum: 2026-12-17 17:22

## Checkliste
- [x] **AC-1:** Given eine Sitzung mit `HC_TERMINAL_ID` und ohne `HERDR_ENV` / When ein Workflow startet oder die Phase wechselt / Then setzt genau ein Aufruf `hc label <eigene ID>` alle fünf Labels `openspec.ticket|phase|step|next|turn` mit den Werten der Tabelle.
  Beleg: herdr_bridge.py:380-386 ein `hc label <ID>` mit 5 Labels; Test + Stub
- [x] **AC-2:** Given gesetzte Labels / When der Workflow abgeschlossen oder abgebrochen wird oder kein Workflow aktiv ist / Then entfernt ein Aufruf alle fünf Labels (`openspec.x=`), andere Labels am Terminal bleiben unberührt.
  Beleg: herdr_bridge.py:376-377 werte leer -> `openspec.x=`; nur die 5 Labels angefasst; Stub-Log bestaetigt
- [x] **AC-3:** Given ein gültiger Wartevermerk, ein Stand ⏳ ohne Vermerk und ein Stand ❗ / When gemeldet wird / Then lautet `openspec.turn` der Reihe nach `wartet`, `claude` und `du`.
  Beleg: herdr_bridge.py:366-371 _app_turn; Mutation (Vertauschen/entfernen) von Tests gefangen
- [x] **AC-4:** Given `HERDR_ENV=1` und `HC_TERMINAL_ID` zugleich / When gemeldet wird / Then geht die Meldung nur ans alte herdr und `umgebung()` liefert `"herdr"`.
  Beleg: herdr_env.py:23-27 HERDR_ENV=1 gewinnt; Mutation `HERDR_ENV` truthy gefangen
- [x] **AC-5:** Given altes herdr allein oder gar keine der beiden Umgebungen / When gemeldet wird / Then ist das Verhalten unverändert (bestehende Tests grün) bzw. es wird kein Programm gestartet.
  Beleg: herdr_env/_app_target liefern None ohne Umgebung; 183 Altests gruen
- [x] **AC-6:** Given `hc` fehlt, hängt oder endet mit Fehler, der Socket fehlt oder `herdr.enabled: false` / When ein Workflow-Befehl läuft / Then bleiben Ausgabe und Exit-Code des Befehls gleich, und die Meldung kostet höchstens rund 1 s.
  Beleg: Stub-hc haengt mit SIGTERM-Ignorierung + Kindprozess: clear 1.04 s; kaputte ID/fehlender Socket 0.0 s, kein Prozess; Exit/Ausgabe unveraendert (fail-open try)
- [x] **AC-7:** Given eine Sitzung in der neuen App / When sie sich am Issue registriert / Then steht dort als Erreichbarkeit `Herdr-App <ID>`; im alten herdr weiterhin `herdr`, sonst `Terminal` bzw. Cloud-Text.
  Beleg: issue_claim.py:121-125 `Herdr-App <ID>`; herdr bleibt; Mutation gefangen
- [x] **AC-8:** Given eine echte Sitzung in der App / When die Phase wechselt und der Workflow danach endet / Then zeigt `hc events` je ein `labels`-Ereignis mit dem neuen Stand, und danach sind die Labels weg.
  Beleg: Beleg ac8-hc-events.txt (Terminal t8), real; Release-Nachweis steht noch aus

## Dialog

### Runde 1
**Adversary:** Fail-open (hc fehlt/ID `-rf`/Socket fehlt/haengt mit Kind), Zeitgrenze, Verschachtelung HERDR_ENV+HC, Aufrufer von issue_claim. 12 Mutationen in Kopie, alle von den 48 Tests gefangen (Timeout 30 s, turn vertauscht, state-Pruefung weg, _enabled weg, Socket-Pruefung weg, report_active, wait=False, Leerwert, HERDR_ENV truthy, ID-Regex, hc_socket_da, reach).
**Implementierer:** Tests 48 gruen; 183 Nachbartests gruen.

### Runde 2
**Adversary:** `import herdr_env` in issue_claim.py:32 ist neu und verlangt Hook-Ordner im sys.path; alle Aufrufer im Repo (workflow, nachweis, lage_uebersicht, dirigent_registrierung, ship.py, singleton_guard) setzen ihn, direkter Import per Datei-Pfad ohne sys.path scheitert (F001 LOW). dirigent_registrierung wertet nur reach == "herdr": Sitzungen der App werden nicht erfasst (gewollt).
**Implementierer:** F001 akzeptiert/ohne Folge im Repo.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/issue_claim.py:32
  Description: issue_claim war stdlib-only, importiert nun Geschwistermodul herdr_env auf Modulebene.
  Spec requirement: AC-5 - Verhalten unveraendert
  Conflict: Fremde Importe ohne Hook-Ordner im sys.path schlagen mit ImportError fehl; im Repo keiner.
  Remediation: Optional try/except-Fallback oder lokaler Import in detect_location.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:380
  Evidence: ein Aufruf mit 5 Labels.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_env.py:23
  Evidence: HERDR_ENV=1 gewinnt.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/issue_claim.py:121
  Evidence: reach Herdr-App <ID>.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Neue Felder: Labels openspec.* werden nur in herdr_bridge._app_labels geschrieben; Bedingung davor: umgebung()=="hc", hc im PATH, Socket vorhanden, herdr.enabled; Test: tests/test_herdr_app_labels_1114.py.

## Verdict

VERDICT: VERIFIED

AC-8 in echter Claude-Sitzung mit veroeffentlichter Version steht bis nach Release aus (Beleg per Terminal t8 liegt vor).

## Geprüfte Dateien

- sha256:04de9fce4b15a59eea35b5d618cd4edbc6c0227cf69455bcdd511127a9e2199e  core/hooks/herdr_bridge.py
- sha256:5ea604c69e5099d640d51ac06b6a8c7b078584d230a32cdfd132a681c968f1bd  core/hooks/herdr_env.py
- sha256:7c2acbea88511df3913e13894f8f41db8030889e644671d0f4a4b10c0e46742f  core/hooks/issue_claim.py

## Prüfbasis

- base: 7a0b7629d9bf9961498b558482491554b15311e7
- blob:e3963cdb0981a730422da526faa6b52e76bb6309  core/hooks/herdr_bridge.py
- blob:a69df1fe42acb3413e94af0d2f85c788b41862b7  core/hooks/herdr_env.py
- blob:d057144ec63070c5a6a865ebbdcb154de194b4a7  core/hooks/issue_claim.py
- fp:bf0a4c212374e627b1903f3464adea23d87d3923c856a1b40cb2daf5454aefb8  core/hooks/herdr_bridge.py
- fp:867cf5b1ba78a10250510f4e2d08f96dc4f7f123e135adb6cac5a5ba7a5135c9  core/hooks/herdr_env.py
- fp:749a953db9f19bae0cf2dfc97aeb8b5fbe06880a66d9b6164e52a13e5dd0b8ae  core/hooks/issue_claim.py

## Geprüfte Dateien

- sha256:04de9fce4b15a59eea35b5d618cd4edbc6c0227cf69455bcdd511127a9e2199e  core/hooks/herdr_bridge.py
- sha256:5ea604c69e5099d640d51ac06b6a8c7b078584d230a32cdfd132a681c968f1bd  core/hooks/herdr_env.py
- sha256:7c2acbea88511df3913e13894f8f41db8030889e644671d0f4a4b10c0e46742f  core/hooks/issue_claim.py

## Prüfbasis

- base: 7a0b7629d9bf9961498b558482491554b15311e7
- blob:e3963cdb0981a730422da526faa6b52e76bb6309  core/hooks/herdr_bridge.py
- blob:a69df1fe42acb3413e94af0d2f85c788b41862b7  core/hooks/herdr_env.py
- blob:d057144ec63070c5a6a865ebbdcb154de194b4a7  core/hooks/issue_claim.py
- fp:bf0a4c212374e627b1903f3464adea23d87d3923c856a1b40cb2daf5454aefb8  core/hooks/herdr_bridge.py
- fp:867cf5b1ba78a10250510f4e2d08f96dc4f7f123e135adb6cac5a5ba7a5135c9  core/hooks/herdr_env.py
- fp:749a953db9f19bae0cf2dfc97aeb8b5fbe06880a66d9b6164e52a13e5dd0b8ae  core/hooks/issue_claim.py
