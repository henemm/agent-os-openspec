# Mini-Spec: Dirigent gibt Registrierungen ohne lebende Sitzung frei (#1143)

## Problem

Endet eine Sitzung, ohne dass der Dienst sie geschlossen hat, bleibt ihre Registrierung am
Issue auf `aktiv`. Die Aufgabe gilt als belegt: kein Neustart, keine Meldung. Ursache:
`core/hooks/dirigent_registrierung.py::lauf()` handelt nur auf Vermerke, die allein beim
Schließen (`dirigent_dienst.py`, `dirigent_fenster.py`) und beim Wiederöffnen
(`dirigent_abnahme.py`) entstehen.

## Lösung

Der Dienst beobachtet je Auftrag die offenen, eigenen Aufgaben mit aktiver Registrierung:

- Sitzung sichtbar: Rechner der Sitzung merken, Uhr löschen.
- Keine Sitzung, kein frischer Start: Uhr starten. Nach einer Ruhefrist von **30 Minuten**
  ohne Unterbrechung entsteht derselbe Vermerk wie in #966. Freigabe und Start laufen danach
  über den vorhandenen Weg mit dessen Schutzregeln (`Erreichbar: herdr`, keine lebende
  Sitzung, kein frischer Start, alle festen Rechner antworten).
- Zusätzlich vor dem Vermerk: Der gemerkte Rechner der Sitzung ist erreichbar (auch ein
  mobiler). Ist kein Rechner gemerkt, müssen alle bekannten Rechner erreichbar sein.
- Ist die Frist abgelaufen und die Freigabe nicht sicher (Rechner nicht erreichbar,
  Rechnerliste unlesbar, `Erreichbar:` weder `herdr` noch Cloud), meldet der Dienst die
  Aufgabe als Störung `registrierung_unsicher` (je Störung eine Klärungssitzung, wie bei
  den anderen Störungsarten).
- Cloud-Registrierungen: keine Uhr, keine Freigabe, keine Meldung.

Die Uhr und der gemerkte Rechner liegen in einer eigenen Datei im Dienst-Ordner und überleben
so den Neustart des Dienstes. Der Probelauf (`nur_lesen`) schreibt sie nicht.

## Scope

Etwa 100 Zeilen App-Code in drei Dateien; Abgrenzung siehe unten.

## Definition of Done

Alle Acceptance Criteria durch Tests belegt, volle Suite grün, Doku und CHANGELOG angepasst,
Version veröffentlicht und eine Freigabe oder Meldung im Dienstprotokoll nachgewiesen.

## Betroffene Dateien

- `core/hooks/dirigent_registrierung.py` (Beobachtung, Uhr, Schutzprüfung)
- `core/hooks/dirigent_dienst.py` (Aufruf je Auftragsrunde, Meldung einreihen)
- `core/hooks/dirigent_stoerung.py` (Entscheidungstext der neuen Störungsart)
- `docs/dirigent.md`, `CHANGELOG.md`, `.claude-plugin/plugin.json`
- `tests/test_dirigent_registrierung_1143.py` (neu, nur erfundene Daten)

## Abgrenzung

Offene Fenster alter Sitzungen regelt #1076. Vom Dienst selbst beendete Sitzungen regelt #966
(unverändert). Aufgaben außerhalb eines Auftrags werden nicht angefasst.

## Acceptance Criteria

- **AC-1:** Aktive herdr-Registrierung ohne Sitzung: nach Ablauf der Frist gibt der Dienst sie frei und startet die Aufgabe genau einmal.
- **AC-2:** Vor Ablauf der 30 Minuten passiert nichts; taucht die Sitzung dazwischen wieder auf, beginnt die Frist von vorn.
- **AC-3:** Lebt eine Sitzung des Issues (mit oder ohne Kennung) oder läuft ein frischer Start, wird nichts freigegeben.
- **AC-4:** Ist der gemerkte Rechner der Sitzung nicht erreichbar, auch ein mobiler, bleibt die Registrierung bestehen und die Aufgabe wird gemeldet.
- **AC-5:** Ohne gemerkten Rechner wird nur freigegeben, wenn alle bekannten Rechner antworten; sonst wird die Aufgabe gemeldet.
- **AC-6:** Cloud-Registrierungen bleiben unberührt; Terminal- und Herdr-App-Registrierungen werden nach der Frist gemeldet, nicht freigegeben.
- **AC-7:** Dieselbe unsichere Lage erzeugt nur eine Meldung; sie entfällt, sobald die Sitzung sichtbar oder die Registrierung frei ist.
- **AC-8:** Antwortet irgendein fester Rechner nicht, auch ein anderer als der der Sitzung, wird nichts freigegeben und die Aufgabe nach der Frist gemeldet.

## Test Plan

- [ ] Rot zuerst: AC-1 bis AC-8 als Tests mit nachgebildetem Ist, Rechnerliste und `gh`.
- [ ] Volle Suite grün (`pytest -n 4`).
- [ ] Im Betrieb: Dienstprotokoll zeigt Freigabe oder Meldung zu einer verwaisten Aufgabe (z. B. #1072).
