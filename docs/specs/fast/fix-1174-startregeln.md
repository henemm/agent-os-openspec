# Mini-Spec: Bewährte Start- und Zuordnungsregeln im neuen Dirigenten (#1174)

Teil von #1149. Übernimmt Regeln aus den geschlossenen Aufgaben #1090, #1164, #1166, #1111, #1110,
#1088 und #1146 in den neuen Dirigenten (`core/hooks/dirigent_herdr.py` samt Helfern). Was der neue
Dirigent schon erfüllt, wird nur per Test belegt. Keine neuen Sperren (PO, 17.12.2026, #1156).

## Scope

- `core/hooks/dirigent.py`: Vorgänger-Erkennung `vorgaenger_refs` (aus Zweig
  `worktree-majestic-spinning-hickey`, erweitert um die Schreibweisen aus #1166) und in `_soll`
  ein Schalter, mit dem eine nicht lesbare Voraussetzung als offen gilt. Der alte Dirigent ruft
  `_soll` ohne Schalter auf und behält dort sein Verhalten; die neue Erkennung der Zeile
  „Voraussetzung: …“ gilt für beide, weil sie dieselbe Funktion nutzen.
- `core/hooks/dirigent_herdr.py`: Startbefehl, Arbeitsordner, Zuordnung nach Repo und Nummer.
- `core/hooks/dirigent_herdr_abnahme.py`: Arbeitsordner der Prüfsitzung.
- `core/hooks/dirigent_herdr_plaetze.py`: ein Helfer für den Arbeitsordner.
- `docs/dirigent.md`: wie man eine von Hand gestartete Sitzung einer Aufgabe zuordnet.

## Acceptance Criteria

- **AC-1 (Repo und Nummer, #1090):** Given ein Epic mit eigener offener Aufgabe #5 und einem fremden Teil `anderes-repo#5` (geschlossen) sowie ein Terminal mit Aufgaben-Label `anderes-repo#5` / When der neue Dirigent plant / Then startet er die eigene #5 genau einmal, das fremde Terminal blockiert sie nicht, und Start, Beenden und Gründe lesen den Eintrag der eigenen #5, nie den fremden.
- **AC-2 (Unbekannt ist nicht frei, #1164):** Given eine Aufgabe mit Voraussetzung außerhalb des Epics, deren GitHub-Abfrage scheitert / When der neue Dirigent plant / Then startet er die Aufgabe nicht; scheitert die Abfrage der Aufgaben oder offenen PRs, startet die Runde nichts (wie bisher). Der alte Dirigent behält sein Verhalten.
- **AC-3 (Voraussetzungen, #1166):** Given ein Issue-Text mit `Voraussetzung: #12`, `**#12**`, `[#12](url)`, `Issue #12`, Aufzählungen mit `,`, `+`, `und`, `sowie`, `&` oder verschachtelten Klammern („Voraussetzungen: #69 (Modell `foo()`) + #70“) / When die Verweise gelesen werden / Then zählen genau die aufgeführten Nummern, Nummern im Klammertext oder Linkziel nicht, „wartet auf“ und „blocked by“ wie bisher, „Keine Voraussetzung: #12“ (auch fett oder „keine offene/weiteren“) gar nicht.
- **AC-4 (Arbeitsordner, #1111):** Given in `rechner.json` steht für den Rechner unter `ordner` ein Ordner des Repos / When der neue Dirigent eine Aufgabensitzung oder eine Prüfsitzung startet, lokal oder auf einem anderen Rechner / Then startet sie in genau diesem Ordner, nie ersatzweise im Repo-Ordner; hat der Rechner `ordner`-Einträge, aber keinen für dieses Repo, startet dort keine Sitzung. Nur wenn der Rechner überhaupt keine Ordner-Einstellung hat, ist der Standardordner des Repos (`~/<repo>` bzw. `~/Developer/<repo>`) der eingestellte Ordner. Sitzungsarten: Der neue Dirigent startet nur Aufgaben- und Prüfsitzungen (Prüfsitzung = Abnahme); Rückfrage- und Abschlusssitzungen des alten Dirigenten gibt es dort nicht, ihre Rolle übernimmt die Meldung „Needs you“ an den PO. Ein Test belegt, dass `hc run` im neuen Dirigenten nur an diesen beiden Stellen aufgerufen wird.
- **AC-5 (Voller Befehlsname, #1110):** Given der neue Dirigent schickt einer Sitzung einen Befehl / When der Text gebaut wird / Then steht jeder Slash-Befehl in voller Form `/agent-os-openspec:<name>`; konkret beginnt der Startauftrag mit `/agent-os-openspec:00-intake #<N>`, und kein anderer gesendeter Text (Prüfauftrag, Fortsetzen nach Nutzungslimit) enthält eine Kurzform wie `/00-intake` oder `/50-implement`.
- **AC-6 (Von Hand zugeordnet, #1088):** Given ein von Hand gestartetes Terminal im Repo mit Label `openspec.ticket=<N>` oder `openspec.dirigent_ticket=<Repo>#<N>` ohne das Epic-Label des Dirigenten / When der neue Dirigent plant, auch über mehrere Runden und nach erledigtem Issue / Then zählt #N als belegt, wird nicht gestartet, und das Terminal wird nie vom Dirigenten beendet.
- **AC-7 (Wartende Sitzung, #1146; im Issue als „Zusätzlich aus #1146“ beauftragt):** Given eine eigene Sitzung zu einer offenen Aufgabe, die gemeldet hat (Status `idle` oder `blocked`), aber keine Workflow-Labels trägt, länger als Startfrist und Ruhezeit / When der neue Dirigent plant / Then beendet er sie nicht, zählt sie nicht als Fehlstart und startet die Aufgabe nicht ein zweites Mal; eine Aufgabe mit offener Voraussetzung im Epic wird gar nicht erst gestartet.

## Was darf sich nicht ändern

- Alle bestehenden Tests zu `dirigent_herdr*` und `dirigent` bleiben grün.
- Der alte Dirigent wertet eine gescheiterte Abfrage einer Voraussetzung weiter als „nicht offen“ (#938).

## Test Plan

Automatisiert mit pytest in `tests/test_dirigent_herdr_startregeln_1174.py`: je AC mindestens ein
Test mit erfundenen Daten, zuerst rot (AC-1 bis AC-5), AC-6 und AC-7 als Belege für schon
Vorhandenes (grün).

## Definition of Done

Alle Tests grün, Gegenprüfung bestanden, veröffentlicht; Issue #1174 abgehakt und geschlossen.

## Manuelle Test-Schritte

1. Keine; alles ist automatisiert geprüft.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_dirigent_herdr_startregeln_1174.py`: AC-1 bis AC-7
