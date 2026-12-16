# Mini-Spec: Dirigent gibt verwaiste Registrierungen frei (#966)

## Problem
Jede Sitzung trägt sich am Issue ein („hier arbeitet jemand“). Schließt der Dienst eine fertige Sitzung
oder öffnet die Abnahme ein Issue wieder, bleibt der Eintrag aktiv. Der Dienst hält das Issue für belegt
und startet keine neue Sitzung: der Auftrag steht.

## Lösung
Neues Modul `core/hooks/dirigent_registrierung.py`:
- **Vormerken:** Nach erfolgreichem Schließen einer Sitzung (`dirigent_dienst`) und nach erfolgreichem
  Wiederöffnen (`dirigent_abnahme`) wird `repo#n` mit Zeitpunkt vorgemerkt (eigene Datei im Dienst-Ordner).
- **Freigeben:** Im Lauf, vor der Planung, werden für vorgemerkte Issues die aktiven Einträge auf
  `freigegeben` gesetzt und das Issue aus den Belegungen genommen. Der Vermerk verfällt nach 24 h.

Verworfen: Einträge nur beim Planen ignorieren (die neue Sitzung bricht beim Start trotzdem am Eintrag ab);
alle Einträge ohne sichtbare Sitzung laufend aufräumen (träfe auch Sitzungen, die der Dienst nie berührt hat).

## Acceptance Criteria
- **AC-1:** Given ein wiedergeöffnetes Issue mit aktivem Eintrag (`Erreichbar: herdr`) ohne laufende Sitzung / When der nächste Lauf stattfindet / Then ist der Eintrag am Issue freigegeben und derselbe Lauf plant `starten`
- **AC-2:** Given der Dienst schließt eine fertige Sitzung erfolgreich / When der folgende Lauf sie nicht mehr sieht / Then ist der Eintrag dieses Issues freigegeben, auch wenn das Issue geschlossen ist
- **AC-3:** Given zum vorgemerkten Issue lebt noch eine Sitzung (mit oder ohne Kennung) oder ein frischer Start läuft / When der Lauf stattfindet / Then bleibt der Eintrag aktiv und der Vermerk bestehen
- **AC-4:** Given ein fester Rechner ist nicht erreichbar / When der Lauf stattfindet / Then wird nichts freigegeben und der Vermerk bleibt bestehen
- **AC-5:** Given ein Eintrag aus Cloud oder Terminal, ein fremder (nicht vom Eigentümer stammender) oder ein nach dem Vormerken angelegter Eintrag / When der Lauf stattfindet / Then bleibt er unverändert und das Issue gilt weiter als belegt
- **AC-6:** Given das Lesen oder Ändern am Issue scheitert / When der Lauf stattfindet / Then steht eine Protokollzeile da, der Vermerk bleibt für den nächsten Lauf und der übrige Lauf geht normal weiter

## Was darf sich nicht ändern
- Ohne Vermerk fasst der Dienst keinen Eintrag an und macht keine zusätzlichen GitHub-Abfragen.
- Die Planungsregeln in `dirigent.plan()` bleiben gleich.

## Bekannte Grenzen
- Ein ausgeschalteter mobiler Rechner (MacBook) blockiert die Freigabe nicht; liefe dort im Ruhezustand noch
  eine Sitzung genau dieses Issues, wäre ihr Eintrag nach dem Aufwachen freigegeben.
- Sitzungen, die nicht der Dienst geschlossen hat und deren Issue nicht wiedergeöffnet wird, räumt er nicht auf.

## Scope
`core/hooks/dirigent_registrierung.py` (neu), `core/hooks/dirigent_dienst.py`, `core/hooks/dirigent_abnahme.py`,
`tests/test_dirigent_registrierung_966.py` (neu), `CHANGELOG.md`, `.claude-plugin/plugin.json`

## Definition of Done
- [ ] Jedes Kriterium ist durch einen automatischen Test belegt
- [ ] Ein wiedergeöffnetes Issue wird vom Dienst ohne Handgriff neu gestartet
- [ ] Der Regressionslauf ist grün und die Version veröffentlicht

## Test Plan
- `pytest tests/test_dirigent_registrierung_966.py`: je Kriterium AC-1 bis AC-6 ein Test
