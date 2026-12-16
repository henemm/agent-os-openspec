# Dirigent: ganze Vorhaben abarbeiten lassen

Der Dirigent ist ein Dienst ohne Sprachmodell. Er läuft alle zwei Minuten, startet für die Aufgaben eines Epics Claude-Sitzungen und prüft am Ende, ob das Ziel erreicht ist. Einzelheiten je Regel stehen im Befehlstext [`core/commands/dirigent.md`](../core/commands/dirigent.md).

> **Stand: nur eingeschränkt auf fremden Rechnern nutzbar.** Taktgeber, Seitenleiste und Rechnerliste liegen noch in einem privaten Infrastruktur-Repo, und ohne Rechnerliste gelten dessen Rechner als Vorgabe. Der Umzug ins Plugin läuft mit [#1049](https://github.com/henemm/agent-os-openspec/issues/1049) und [#1050](https://github.com/henemm/agent-os-openspec/issues/1050). Bis dahin: nicht im Dauerbetrieb einschalten, wenn du diese Teile nicht hast.

## Voraussetzungen

- `herdr` (Verwaltung der Sitzungsfenster) auf dem Rechner, auf dem der Dienst läuft
- `gh`, angemeldet für die betroffenen Repos
- die Aufgaben als echte Unter-Issues eines Epics

## Benutzen

| Du willst | Befehl |
|---|---|
| ein Epic abarbeiten lassen | `/dirigent <Repo> #<Epic>` |
| Aufgaben in fester Reihenfolge | `dirigent.py auftrag add <Repo> '#1' '#2' '#3'` |
| sehen, was angemeldet ist | `dirigent.py auftrag list` |
| einen Auftrag beenden | `dirigent.py auftrag remove <Schlüssel>` (laufende Sitzungen bleiben offen) |
| eine Aufgabe erneut prüfen lassen | `dirigent.py abnahme neu <Repo>#<N>` |
| einen Abschlussbericht anfordern | `dirigent.py abschluss <Repo>#<Epic>` |
| eine Startsperre nach zwei Fehlstarts aufheben | `dirigent.py fehlstart frei <Repo>#<N>` |

`dirigent.py` liegt im Plugin unter `core/hooks/`. Melde eine Aufgabe nicht zugleich einzeln und über ihr Epic an, sonst gilt die Reihenfolge der Kette nicht.

Eine neue Aufgabe kommt dazu, indem du sie als Unter-Issue an das angemeldete Epic hängst.

Arbeitest du an den Aufgaben eines Repos in einem anderen Projektordner, trag diesen in `~/.openspec/dirigent/rechner.json` ein, je Rechner: `{"<Rechner>": {"arbeitsordner": {"<Repo>": ["<Ordnername>"]}}}`. Sitzungen dort zählen dann für das Repo, ihre Aufgabennummern meinen dessen Issues. Steht ein Ordnername bei zwei Repos desselben Rechners, zählt er für keines. Neue Starts bleiben im Ordner des Repos. Sind alle offenen Aufgaben als „in Arbeit“ eingetragen, meldet er keinen Stillstand, auch wenn er keine Sitzung dazu sieht. Gibt es die Datei nicht oder ist sie unlesbar, nimmt er `arbeitsordner` wie bisher aus der Rechnerliste im Infrastruktur-Repo (`henemm-infra/scripts/rechner.json`).

## Was er selbst tut

1. **Starten:** je freiem Platz die nächste offene Aufgabe in einer frischen Sitzung. Einen Platz belegen nur arbeitende und gerade startende Sitzungen. Ist ein Rechner ausgelastet, startet dort nichts Neues.
2. **Anstoßen:** Bleibt eine Sitzung vor dem nächsten Schritt stehen, schickt er ihn nach fünf Minuten einmal. Nach einem Nutzungslimit geht es zur genannten Uhrzeit weiter.
3. **Abnehmen:** Ist eine Aufgabe geschlossen, prüft eine frische Sitzung am laufenden Stand, ob das Ziel erreicht ist. Wenn nicht, wird die Aufgabe wieder geöffnet. Nach dem zweiten Mal entscheidest du.
4. **Abschließen:** Sind alle Teile fertig, prüft er das Ziel des ganzen Epics und stellt dir das Ergebnis vor, wenn möglich mit Vorführung.

## Was er von dir braucht

Freigaben tippst du weiterhin selbst, in der Sitzung der Aufgabe. Bei einem unklaren Fall öffnet er genau eine Sitzung, die den Fall klärt und dir höchstens eine Frage stellt. Antworte mit `bestätigt` oder deinen Einwänden, wenn er ein fertiges Epic vorstellt.

## Nachsehen

Alles liegt in `~/.openspec/dirigent/`: `dirigent.log` (was er getan hat), `auftraege.json` (Aufträge), `wartet.json` (was auf dich wartet), `abnahmen.json` (Prüfergebnisse).
