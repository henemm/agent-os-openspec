# Mini-Spec: Übergabe und Start neuer Sitzungen über die neue Herdr-App (#1116)

## Purpose

In der neuen Herdr-App (Befehl `hc`, Epic #1112) kann eine Claude-Sitzung ihre Arbeit nicht selbst an eine
frische Sitzung geben: `workflow.py handoff` kennt nur das alte herdr. Danach startet die Übergabe in der App die
Nachfolgerin mit dem vollständigen Auftrag, die Vorgängerin wird geschlossen, die Nachfolgerin arbeitet weiter.

## Scope

- `core/hooks/herdr_app.py` (neu): Start, Zustand, Bildschirm und Schließen eines Terminals über `hc` und `herdr-app`.
- `core/hooks/herdr_bridge.py`: Start, Aufräumen im Hintergrund und `close_predecessor` nehmen in der neuen App diesen Weg.
- `core/hooks/workflow.py`: die eigene Sitzungskennung ist in der App die Terminal-ID (Wegwahl, Vermerke, Zeiger).
- `tests/test_herdr_app_uebergabe_1116.py`, `docs/bedienung.md`, `docs/architektur.md`, CHANGELOG, Version.

## Verhalten

- **Weg:** Erkennung nur über `herdr_env.umgebung()` (#1114). Die Ausgabe bleibt `HANDOFF=herdr`, die Befehlstexte
  ändern sich nicht. Laufen beide (verschachtelt), gilt das alte herdr.
- **Start:** `herdr-app do space.new` mit Name `#N Titel`, Ordner, `focus: false` und `argv` =
  `env OPENSPEC_HANDOFF_PREV_PANE=<eigene ID> claude [--model M] <Startauftrag>`. Der Auftrag steht im Startbefehl,
  es wird nie nachträglich getippt. So gestartete Terminals haben keinen Elternteil und überleben die Vorgängerin.
- **Rückfall:** Meldet `herdr-app` einen Fehler (Fenster zu), startet `hc run --bg --no-parent --keep` mit dem Label
  `herdr.space` des eigenen Bereichs (neuer Tab). Nach einem Zeitlimit kein Rückfall, damit nie zwei Nachfolgerinnen laufen.
- **Startnachweis:** Als gestartet gilt die Sitzung erst, wenn `hc get` einen Status oder `claude` im Vordergrund
  zeigt (höchstens 20 s). Sonst wird das neue Terminal beendet und `STARTED=no` mit Grund gemeldet.
- **Schließen:** `hc kill <Vorgängerin>`; die App entfernt Fenster, Tab und leeren Bereich selbst, andere Terminals im
  selben Bereich bleiben. Bedingungen wie bisher (#706): Beleg der Übergabe, Zustand `idle` oder `done` mit
  Nachprüfung, oder Claude beendet (Shell im Vordergrund). Läuft Claude ohne gemeldeten Status, gilt das als
  unbekannt und es wird nicht geschlossen. Danach wird die Auftragsdatei der Vorgängerin entfernt, aber nur mit
  Übergabe-Vermerk auf genau dieses Terminal.

## Was darf sich nicht ändern

- Altes herdr: gleiche Aufrufe, gleiche Ausgaben. Außerhalb beider Umgebungen bleibt alles wirkungslos, fail-open.
- Server, iMac und Dirigent bleiben unberührt.

## Alternative

Alles über `hc run` ohne das Fenster-Werkzeug: verworfen als Hauptweg, weil nur `herdr-app` einen eigenen Bereich mit
Namen anlegen kann; bleibt als Rückfall. `hc send` nach dem Start: verworfen, Nachrichten an startende Sitzungen gehen verloren.

## Acceptance Criteria

- **AC-1:** Given eine Sitzung in der neuen App mit laufendem Workflow / When `handoff --same --start` läuft / Then entsteht über `herdr-app do space.new` genau eine neue Sitzung im selben Ordner, deren Startbefehl den ganzen Auftrag und die ID der Vorgängerin enthält, und die Ausgabe ist `STARTED=yes`.
- **AC-2:** Given ein autarker Auftrag mit offenem Folge-Issue in der neuen App / When `handoff --start` läuft / Then startet die Folgesitzung im Bereich `#N Titel`, und ein zweiter Aufruf meldet `STARTED=already` ohne neuen Start.
- **AC-3:** Given das App-Fenster meldet beim Start einen Fehler / When gestartet wird / Then läuft der Start über `hc run --no-parent` mit dem Bereich der Vorgängerin weiter; nach einem Zeitlimit statt Fehler gibt es keinen zweiten Startversuch.
- **AC-4:** Given das neue Terminal zeigt nie Claude, sondern nur eine Shell / When die Startfrist endet / Then wird es beendet und die Ausgabe ist `STARTED=no` mit `REASON=`.
- **AC-5:** Given eine ruhende Vorgängerin mit Übergabe-Beleg / When `handoff --close-prev` läuft / Then wird genau dieses Terminal beendet und `CLOSED=yes` gemeldet; ist es schon weg, ebenfalls `CLOSED=yes`.
- **AC-6:** Given die Vorgängerin arbeitet, wartet auf eine Antwort, hat keinen gemeldeten Status bei laufendem Claude, hat keinen Übergabe-Beleg oder ist die eigene Sitzung / When `handoff --close-prev` läuft / Then wird nichts beendet und `CLOSED=no` mit Grund gemeldet.
- **AC-7:** Given die Nachfolgerin startet mit der ID der Vorgängerin / When ihr Sitzungsstart läuft / Then beendet der Hintergrund-Läufer die Vorgängerin, sobald sie ruht, und entfernt nur deren Auftragsdatei mit passendem Vermerk.
- **AC-8:** Given altes herdr, beide Umgebungen verschachtelt oder keine von beiden / When Start und Schließen laufen / Then wird `hc` und `herdr-app` nie aufgerufen und die bestehenden Tests bleiben grün.
- **AC-9:** Given zwei selbst gestartete Wegwerf-Sitzungen in der echten App / When die eine per `handoff --same --start` übergibt / Then arbeitet die Nachfolgerin, die Vorgängerin ist geschlossen und die Nachfolgerin lebt danach weiter (Beleg als Artefakt).

## Definition of Done

Die echte Übergabe aus AC-9 ist belegt, alle Tests sind grün, die Version ist veröffentlicht.

## Test Plan

- `tests/test_herdr_app_uebergabe_1116.py` mit Stub-`hc` und Stub-`herdr-app` für AC-1 bis AC-8, Gesamtlauf der Suite.
- Echter Durchlauf in der App für AC-9, Ausgabe unter `docs/artifacts/feat-1116-herdr-app-uebergabe/`.

## Known Limitations

- Ob die Nachfolgerin nach einem Absturz ihr Gespräch fortsetzt, regelt #1113.
- Start auf einem anderen Rechner über die neue App ist nicht Teil der Probe.
