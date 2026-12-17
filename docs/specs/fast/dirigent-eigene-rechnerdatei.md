# Mini-Spec: dirigent-eigene-rechnerdatei (Issue #1049)

Der Dirigent (Dienst, der Aufgaben auf Rechner verteilt) liest Rechner, Plätze und Ortsregel aus dem
privaten Repo `henemm-infra`. Fehlt es, nimmt er fest eingetragene Rechner einer einzelnen Person an
(iMac, Server, MacBooks). Auf fremden Installationen ist beides falsch. PO 2026-12-16: Ein Plugin darf
kein privates Infrastruktur-Repo voraussetzen; PO 2026-12-17: Die Rechnerliste „muss frei
konfigurierbar sein“.

## Scope

- In: `core/hooks/dirigent_rechner.py`, `dirigent.py`, `dirigent_dienst.py`, `dirigent_stoerung.py`,
  `dirigent_abnahme.py`, `lage_uebersicht.py`; Tests; `docs/dirigent.md`, `core/commands/dirigent.md`
  samt erzeugtem Skill; Version und CHANGELOG.
- In (Betrieb, vor der Veröffentlichung): `~/.openspec/dirigent/rechner.json` auf dem Server des PO
  anlegen, mit den heutigen Werten.
- Out: **eigene Messung der Auslastung** (heute `lage.py --kapazitaet`). Sie ist das
  Folge-Issue #1066 im Epic #1060, weil die Änderung sonst über der Grenze je Auslieferung liegt. Bis dahin
  misst der Dienst wie heute über den alten Weg; fehlt er, startet er ohne Auslastungssperre.
- Out: Taktgeber, Seitenleiste und Abbau des Übergangs (#1050).
- Umfang: rund 180 Zeilen App-Code in 6 Dateien, davon drei mit je höchstens 15 Zeilen. Das ist eine
  Datei über der Richtgröße von 5: Die festen Namen stehen in allen sechs, ein weiterer Schnitt ließe
  einen Zwischenstand mit zwei widersprüchlichen Quellen zurück.

## Was ändert sich

- **Eine Datei:** `<Dirigent-Ordner>/rechner.json` (Vorgabe `~/.openspec/dirigent/rechner.json`), ein
  Eintrag je Rechner. Format wie in der Seitenleiste (henemm-infra#759): `plaetze`, `ssh`, `mobil`,
  `ordner`, `arbeitsordner`, freiwillig `zugang` (`lokal`/`herdr`/`ssh`). Unbekannte Schlüssel
  (z. B. `zeigen`, `still`, `herdr`) werden ignoriert.
- **Ortsregel je Rechner, neu:** `ohne_repos` (Liste). Dort startet der Dirigent diese Repos nicht,
  außer das Issue trägt das Ort-Label dieses Rechners.
- **Ort-Label:** `ort:<rechner>`, Name klein geschrieben, Leerzeichen als `-` (`ort:imac`,
  `ort:macbook-pro`). `ort:imac` wirkt wie bisher.
- **Reihenfolge der Datei = Reihenfolge der Ortswahl.** Fragesitzungen bevorzugen den ersten Rechner
  mit Plätzen; ist er gestört oder gesperrt, startet die Sitzung auf dem eigenen Rechner.
- **Eigener Rechner:** `OPENSPEC_DIRIGENT_RECHNER`, sonst der Eintrag mit `zugang: lokal`, sonst der
  einzige Eintrag ohne `ssh` und ohne anderen `zugang`, sonst der Rechnername des Systems.
- **Ohne Datei:** nur der eigene Rechner unter seinem Systemnamen, mit 1 Platz.
- **Kaputte Datei:** Der Dienst startet, schließt und stößt nichts an, schreibt den Grund ins
  Protokoll und endet mit Exit 1 (dadurch schlägt auch die bestehende Überwachung des Takts an). Er
  weicht nicht still auf andere Werte aus.
- **Weitere Rechner für die Sitzungsabfrage:** ohne Projekteintrag `herdr.plan_pane.machines` gelten
  die Rechner mit Plätzen aus der Datei, nicht mehr die `config.yaml` des Plugins (dort steht `iMac`).
- **Übergang:** Fehlt die neue Datei oder enthält sie nur `arbeitsordner` (Format aus #1046, kein
  Eintrag mit `plaetze`), gelten `rechner.json` und die Tabelle in `sitzung-starten.sh` aus
  `henemm-infra` weiter, sofern vorhanden. Der Dienst schreibt dazu höchstens einmal am Tag einen
  Hinweis mit dem neuen Pfad ins Protokoll. Der Übergang entfällt mit #1050.

## Alternative

- `henemm-infra` als dokumentierte Voraussetzung: verworfen (privat, beschreibt nur Rechner des PO).
- Ortsregel als eigener Block `projekte` neben den Rechnern: verworfen. Alle Leser der Datei behandeln
  jeden obersten Schlüssel als Rechner; die Seitenleiste zeigte sonst einen Rechner „projekte“.
- Es kippt die Entscheidung aus #963 („gleiche Werte aus dem Code, wenn die Datei fehlt“); kein ADR.

## Acceptance Criteria

- **AC-1:** Given ein leerer Benutzerordner ohne `henemm-infra` und eine eigene `rechner.json` mit zwei frei benannten Rechnern und je einem Platz / When `dirigent.py run` bei zwei startbaren Aufgaben läuft / Then startet auf jedem der beiden Rechner eine Aufgabe und der Lauf endet mit Exit 0.
  - Test: `tests/test_dirigent_rechnerdatei_1049.py::test_ac1_run_mit_eigener_datei_ohne_infra`
- **AC-2:** Given weder eigene Datei noch `henemm-infra` / When der Dienst läuft / Then kennt er nur den eigenen Rechner unter dessen Systemnamen mit 1 Platz, startet dort höchstens eine Aufgabe und nennt keinen anderen Rechner, auch nicht als Ausfall.
  - Test: `tests/test_dirigent_rechnerdatei_1049.py::test_ac2_ohne_datei_nur_eigener_rechner`
- **AC-3:** Given ein Rechner nennt ein Repo in `ohne_repos` / When eine Aufgabe dieses Repos startbar ist / Then startet sie nicht auf diesem Rechner, sondern auf dem nächsten erlaubten; trägt das Issue das Ort-Label dieses Rechners, startet sie nur dort.
  - Test: `tests/test_dirigent_rechnerdatei_1049.py::test_ac3_ortsregel_und_label`
- **AC-4:** Given eine Datei mit den Rechnern B, A in dieser Reihenfolge, beide frei / When eine Aufgabe, eine Abnahme oder eine Fragesitzung startet / Then geht sie an B; ist B gestört oder am Nutzungslimit, startet die Fragesitzung auf dem eigenen Rechner.
  - Test: `tests/test_dirigent_rechnerdatei_1049.py::test_ac4_reihenfolge_der_datei`
- **AC-5:** Given die eigene Datei ist kein gültiges JSON oder hat eine ungültige Platzzahl / When der Dienst läuft / Then startet und schließt er keine Sitzung, stößt keine an, im Protokoll steht eine Zeile mit Pfad und Grund, und der Lauf endet mit Exit 1, auch wenn die alte Datei lesbar ist.
  - Test: `tests/test_dirigent_rechnerdatei_1049.py::test_ac5_kaputte_datei_sichtbar`
- **AC-6:** Given nur die alten Dateien aus `henemm-infra` sind vorhanden oder die eigene Datei enthält nur `arbeitsordner` / When der Dienst an einem Tag mehrfach läuft / Then gelten Plätze und Ortsregel wie bisher, `arbeitsordner` kommt aus der eigenen Datei, und das Protokoll enthält genau einen Hinweis mit dem neuen Pfad.
  - Test: `tests/test_dirigent_rechnerdatei_1049.py::test_ac6_uebergang_mit_hinweis`
- **AC-7:** Given die eigene Datei mit Plätzen ist vorhanden und gültig / When der Dienst läuft / Then liest er weder `rechner.json` noch `sitzung-starten.sh` aus `henemm-infra`, auch wenn dort andere Werte stehen.
  - Test: `tests/test_dirigent_rechnerdatei_1049.py::test_ac7_alte_dateien_ohne_wirkung`
- **AC-8:** Given Einträge mit `zugang: lokal`, mit genau einem Eintrag ohne `ssh` oder ohne eindeutigen Eintrag / When der Dienst den eigenen Rechner bestimmt / Then gilt in dieser Reihenfolge Umgebungsvariable, `lokal`, einziger Eintrag ohne `ssh`, Systemname, und Sitzungen darauf werden ohne Fernzugriff abgefragt.
  - Test: `tests/test_dirigent_rechnerdatei_1049.py::test_ac8_eigener_rechner`
- **AC-9:** Given der ausgelieferte Code der sechs Module / When er nach festen Rechnernamen durchsucht wird / Then kommen `iMac`, `MacBook` und `"Server"` als Werte nur noch im gekennzeichneten Übergangsteil vor, der die Spalten der alten Tabelle übersetzt.
  - Test: `tests/test_dirigent_rechnerdatei_1049.py::test_ac9_keine_festen_namen`
- **AC-10:** Given die Rechnerdatei des PO mit den heutigen Werten (iMac 5, Server 2, MacBook Pro 4 mit Ordnerliste, MacBook Air 0; `henemm-infra` und `frieda-instanz` nicht auf dem iMac, `Meditationstimer` nicht auf dem Server) / When Plätze und Ortswahl für jedes Projekt der alten Tabelle berechnet werden / Then sind erlaubte Rechner, Platzzahlen und Reihenfolge dieselben wie vor der Änderung.
  - Test: `tests/test_dirigent_rechnerdatei_1049.py::test_ac10_po_werte_unveraendert`

## Test Plan

Automatische Tests, je AC einer (Namen oben):
- `pytest tests/test_dirigent_rechnerdatei_1049.py`
- Bestehende Dirigent-Tests bekommen die bisherige Rechnerliste als ausdrückliche Einstellungsdatei, ihre Erwartungen bleiben.
- Volllauf `pytest -n 4`

## Definition of Done

- [ ] Jede AC ist durch den genannten automatischen Test belegt, Volllauf grün.
- [ ] Nach der Veröffentlichung zeigt das Dienstprotokoll des PO drei aufeinanderfolgende fehlerfreie Läufe mit der neuen Datei und ohne Übergangshinweis.
- [ ] `docs/dirigent.md` beschreibt die Einrichtung mit vollständigem Beispiel (erfundene Namen); `core/commands/dirigent.md` nennt keine festen Plätze mehr.
- [ ] Folge-Issue #1066 (Auslastung selbst messen) steht im Epic #1060, der Abbau des Übergangs steht in #1050.

## Was darf sich nicht ändern

- Format und Wirkung von `arbeitsordner` (#1046), `ordner`, `mobil` und der Auslastungssperre (#963).
- Zählweise belegter Plätze (#969), Ausfallmeldung, Nutzungslimit (#1012).
- Gespeicherte Zustände des Dienstes: Der Server des PO heißt weiter `Server`.

## Known Limitations

- Bis #1050 stehen Platzzahlen beim PO zusätzlich in `henemm-infra` (für Starter und Lagebild).
- In der Seitenleiste des PO steht der iMac künftig vor dem Server, weil sie der Datei folgt.

## Changelog

- 2026-12-17: Initial spec created
