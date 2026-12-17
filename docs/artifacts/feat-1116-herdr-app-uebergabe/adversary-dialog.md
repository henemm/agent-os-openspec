# Adversary Dialog — feat-1116-herdr-app-uebergabe
Spec: docs/specs/fast/feat-1116-herdr-app-uebergabe.md
Datum: 2026-12-17 18:24

## Checkliste
- [x] **AC-1:** Given eine Sitzung in der neuen App mit laufendem Workflow / When `handoff --same --start` läuft / Then entsteht über `herdr-app do space.new` genau eine neue Sitzung im selben Ordner, deren Startbefehl den ganzen Auftrag und die ID der Vorgängerin enthält, und die Ausgabe ist `STARTED=yes`.
- [x] **AC-2:** Given ein autarker Auftrag mit offenem Folge-Issue in der neuen App / When `handoff --start` läuft / Then startet die Folgesitzung im Bereich `#N Titel`, und ein zweiter Aufruf meldet `STARTED=already` ohne neuen Start.
- [x] **AC-3:** Given das App-Fenster meldet beim Start einen Fehler / When gestartet wird / Then läuft der Start über `hc run --no-parent` mit dem Bereich der Vorgängerin weiter; nach einem Zeitlimit statt Fehler gibt es keinen zweiten Startversuch.
- [x] **AC-4:** Given das neue Terminal zeigt nie Claude, sondern nur eine Shell / When die Startfrist endet / Then wird es beendet und die Ausgabe ist `STARTED=no` mit `REASON=`.
- [x] **AC-5:** Given eine ruhende Vorgängerin mit Übergabe-Beleg / When `handoff --close-prev` läuft / Then wird genau dieses Terminal beendet und `CLOSED=yes` gemeldet; ist es schon weg, ebenfalls `CLOSED=yes`.
- [x] **AC-6:** Given die Vorgängerin arbeitet, wartet auf eine Antwort, hat keinen gemeldeten Status bei laufendem Claude, hat keinen Übergabe-Beleg oder ist die eigene Sitzung / When `handoff --close-prev` läuft / Then wird nichts beendet und `CLOSED=no` mit Grund gemeldet.
- [x] **AC-7:** Given die Nachfolgerin startet mit der ID der Vorgängerin / When ihr Sitzungsstart läuft / Then beendet der Hintergrund-Läufer die Vorgängerin, sobald sie ruht, und entfernt nur deren Auftragsdatei mit passendem Vermerk.
- [x] **AC-8:** Given altes herdr, beide Umgebungen verschachtelt oder keine von beiden / When Start und Schließen laufen / Then wird `hc` und `herdr-app` nie aufgerufen und die bestehenden Tests bleiben grün.
- [x] **AC-9:** Given zwei selbst gestartete Wegwerf-Sitzungen in der echten App / When die eine per `handoff --same --start` übergibt / Then arbeitet die Nachfolgerin, die Vorgängerin ist geschlossen und die Nachfolgerin lebt danach weiter (Beleg als Artefakt).

## Dialog

### Runde 1
**Adversary:** Schließt der Code eine arbeitende, wartende, statuslose oder fremde Sitzung?
**Implementierer:** `zustand` liefert working/blocked/error unverändert, Claude ohne Status ergibt `unknown`, `ended` nur bei Shell im Vordergrund. Nur `HC_REST` (idle, done, ended) führt zu `_hc_close`; davor `prev == me` und Beleg. Mit eigener Attrappe geprüft: kein `kill` in allen anderen Fällen
Code reference: core/hooks/herdr_app.py:98
Code reference: core/hooks/herdr_bridge.py:2088

**Adversary:** Hängende oder kaputte `hc`-Ausgabe?
**Implementierer:** Hartes Zeitlimit mit `killpg`; hängendes `hc` nach 5,0 s `unreadable`, Müll, Liste, Objekt ohne `state` ebenso, kein Absturz, kein `kill`
Code reference: core/hooks/herdr_app.py:26

**Adversary:** Altes herdr verändert, auch per ssh nur mit `HERDR_BIN_PATH`?
**Implementierer:** Mit `env -i` und Attrappen: verschachtelt, nur altes herdr und ssh-Fall rufen nur das alte `pane get` auf, nie `hc` oder `herdr-app`. Bestehende Tests: 100 passed, 1 skipped
Code reference: core/hooks/herdr_bridge.py:356

### Runde 2
**Adversary:** Löscht das Aufräumen fremde Auftragsdateien?
**Implementierer:** Nur nach `hc kill` mit Exit 0, nur mit gültigem Vermerk `pane == prev`, nie die eigene Datei, keine Symlinks
Code reference: core/hooks/herdr_bridge.py:2036

**Adversary:** Geht die Nachfolgerin verloren oder startet sie doppelt?
**Implementierer:** Auftrag steht im Startbefehl, Terminal ohne Elternteil; echter Beleg ac9-echte-uebergabe.txt: t1c lebt nach `hc kill t1b`. Rückfall nur bei gemeldetem Fehler, nicht bei Zeitlimit
Code reference: core/hooks/herdr_app.py:146

**Adversary:** Fehlt eine Stelle für die eigene Kennung in `workflow.py`?
**Implementierer:** Zeiger, Wegwahl und Vermerke nutzen die Terminal-ID bzw. `eigene_sitzung()`; Plan-Pane und Fernstart bleiben dem alten herdr
Code reference: core/hooks/workflow.py:2663

## Befunde (alle LOW, nicht blockierend)
- F001 (edge_case): Bei Zeitlimit kann das Terminal schon angelegt sein, obwohl `STARTED=no` gemeldet wird (bewusst, AC-3). core/hooks/herdr_app.py:146
- F002 (edge_case): IDs mit `/` lässt `--close-prev` nicht zu; echte IDs sehen wie `t1b` aus. core/hooks/workflow.py:8000
- F003 (edge_case): Ist die Vorgängerin schon weg, bleibt ihre Auftragsdatei liegen, wie im alten herdr. core/hooks/herdr_bridge.py:1957

## Herkunft der Vorbedingungen

Entfällt: keine `precondition_origins.default_lang`; Vorbedingungen der Tests stammen aus Attrappen, der echte Ablauf aus ac9-echte-uebergabe.txt.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:e8878493553d8e7cbda1f939d3ca3ab030427abe64abf8e8ac73496afa8e0f78  core/hooks/herdr_app.py
- sha256:f0dd6c5adf89da14cc2f65253f03fa8eb66e056a64652fd9e504fa2c604f5f53  core/hooks/herdr_bridge.py
- sha256:a535ff99d13dbc78735af369f5951a495640432244e1cf2ef0ca66603e48de46  core/hooks/workflow.py

## Prüfbasis

- base: 4e7ba2fdc967bbc4e5af9978d37d580d1979afc8
- blob:bb769a66aab77cb3ca540d82633a177f147f359f  core/hooks/herdr_app.py
- blob:e4986aa5396f7f3e6df275e1b20f4b59d1fb73c6  core/hooks/herdr_bridge.py
- blob:f37e8a8df97eb744fec24ef00785a87eb4b480be  core/hooks/workflow.py
- fp:02ea1a87018fe869b607e2873565d6f72f6ed97141bce94edecaa71bd5dd08fc  core/hooks/herdr_app.py
- fp:b870662a81b4f23a794ec1b062e75371faeed8041b9b421248fdd31dfcf8e237  core/hooks/herdr_bridge.py
- fp:191b05d1f7667c25dc1d2b75c2679616fa652c23dbf68ecadcf5cdc48b922d3d  core/hooks/workflow.py
