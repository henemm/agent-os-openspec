# Mini-Spec: Dirigent-Dienst schliesst erledigte Fragesitzungen selbst (#917)

Teil von Epic #894, baut auf #897 (`dirigent_stoerung.py`, Fragesitzung je Stoerung). Befund 2026-12-15:
Die Fragesitzung zu henemm-infra#213 (iMac) blieb idle offen, schrieb keinen Vermerk ins Issue und
belegte ueber Nacht einen der 5 iMac-Plaetze. Freitext-Anweisungen an Sitzungen wirken nicht
zuverlaessig; Schliessen und Vermerken uebernimmt deshalb der Dienst, regelbasiert, ohne Modell.

## Scope
- agent-os-openspec: `core/hooks/herdr_bridge.py` (neu `pane_lesen`: Status und letzte Ausgabe einer Pane), `core/hooks/dirigent_stoerung.py` (Pane merken, `aufraeumen`), `core/hooks/dirigent_dienst.py` (Aufruf je Lauf, Fragesitzungen aus Ist/Platzrechnung heraushalten, Issue-Kommentar), `core/commands/dirigent.md`, Test, CHANGELOG, Version.
- Nicht im Scope: Telegram/Claude MQ; Umsetzungssitzungen (`schliessen` aus #895 bleibt); Inhalt des Fragesitzungs-Auftrags.

## Begriffe
- **Fragesitzung:** von `dirigent_stoerung._fragen` gestartete Sitzung; ihre Pane steht in `stoerungen.json` (`pane`, `rechner`, `issue` als `repo#n` oder leer).
- **Erledigt:** (a) die Stoerung kommt im Lauf ihres Auftrags nicht mehr vor (Eintrag faellt sonst weg, `bereinigen`), oder (b) die Pane ist seit 30 Minuten (`FRAGE_IDLE_S`) durchgehend idle/done.
- Warum Pane statt Label: Das Label `Frage #N` ist nicht eindeutig; die Pane-Kennung liefert `start_session_remote(info=...)` beim Start.

## Verhalten
1. `_fragen` uebergibt `info={}`; bei Erfolg steht `pane`, `workspace` im `stoerungen.json`-Eintrag (`{"seit", "pane", "rechner", "issue", "idle_seit"}`). Eintraege ohne `pane` (alte Staende) bleiben wie bisher.
2. `herdr_bridge.pane_lesen(pane, machine)` liefert `(status, text)`: Agent-Status (`agent list`) und letzte ~40 Zeilen (`pane read`); Pane weg → Status `weg`; Fehler/Zeitlimit → `None` (wirft nie).
3. `dirigent_stoerung.aufraeumen(auftrag, aktionen, jetzt, repos)` je Lauf, fuer jeden Eintrag mit `pane` dieses Auftrags: Status `working`/`blocked` → `idle_seit` loeschen; `idle`/`done` → `idle_seit` setzen (falls leer); schliessen, wenn Stoerung nicht mehr vorkommt (a) oder `jetzt - idle_seit` ≥ 30 min (b); Status `weg` → Eintrag nur bereinigen; Status `None` → nichts tun (naechster Lauf).
4. Vor dem Schliessen: ein Kommentar ins Issue (`gh issue comment`, nur bei bekanntem `repo#n`) mit Wortlaut: „Fragesitzung vom Dirigenten geschlossen (Grund: Stoerung behoben | 30 min idle). Letzte Ausgabe:" plus die letzten Zeilen in Codeblock (auf 1500 Zeichen gekuerzt). Scheitert der Kommentar, wird trotzdem geschlossen und der Grund protokolliert.
5. Schliessen per `herdr_bridge.close_pane_workspace(pane, machine)`; Erfolg → Eintrag der Frage bleibt in `stoerungen.json` solange die Stoerung vorkommt (kein erneutes Fragen), erhaelt `geschlossen: ts` und `pane` wird entfernt. Protokollzeile `fragesitzung_schliessen` mit Grund und Ergebnis.
6. `ist_sammeln` bzw. `plan` ignorieren Sitzungen, deren `rechner|pane` einer offenen Fragesitzung entspricht: sie belegen keinen Platz fuer Umsetzung und erhalten nie `anstossen`/`melden_*`.
7. Fehler beim Aufraeumen brechen den Lauf nie ab (Exit 1 nur bei gescheitertem Schliessen), verhindern nie `starten`/`schliessen`.

## Test Plan
- Unit-Tests mit Attrappen (`pane_lesen`, `close_pane_workspace`, `gh`-Aufruf, Ablage im Testordner).
- Bestehende Tests zu #881–#913 bleiben gruen.
- Echtlauf: nach Veroeffentlichung Beleg im Server-Protokoll `~/.openspec/dirigent/dirigent.log`.

## Definition of Done
- Tests gruen, Version und CHANGELOG aktualisiert, ausgeliefert und Version veroeffentlicht, Echtlauf im Protokoll belegt, Issue geschlossen.

## Acceptance Criteria
- **AC-1:** Given eine Fragesitzung steht idle seit ≥ 30 min und die Stoerung besteht weiter / When `aufraeumen` laeuft / Then wird vor dem Schliessen ein Issue-Kommentar mit den letzten Ausgabezeilen gesendet und der Arbeitsbereich der Pane geschlossen.
- **AC-2:** Given die Fragesitzung ist idle seit < 30 min / When `aufraeumen` laeuft / Then wird sie nicht geschlossen und `idle_seit` bleibt erhalten.
- **AC-3:** Given die Sitzung arbeitet oder wartet auf den PO (`working`/`blocked`) / When `aufraeumen` laeuft / Then wird sie nie geschlossen und `idle_seit` wird geloescht.
- **AC-4:** Given die Stoerung kommt im Lauf nicht mehr vor / When `aufraeumen` laeuft / Then wird die Fragesitzung geschlossen (Grund „Stoerung behoben"), auch bei weniger als 30 min idle, sofern sie idle/done ist; arbeitet sie noch, wartet der Dienst bis sie idle ist.
- **AC-5:** Given der Issue-Kommentar scheitert / When `aufraeumen` laeuft / Then wird trotzdem geschlossen, der Grund steht im Protokoll.
- **AC-6:** Given `pane_lesen` meldet `weg` / When `aufraeumen` laeuft / Then wird nichts geschlossen und der Eintrag bereinigt; bei `None` (Fehler) bleibt alles unveraendert bis zum naechsten Lauf.
- **AC-7:** Given eine offene Fragesitzung steht in Ist-Sitzungen / When `plan` bzw. `ist_sammeln` laeuft / Then zaehlt sie nicht als belegter Platz und erzeugt keine Aktion.
- **AC-8:** Given eine Stoerung besteht weiter und ihre Fragesitzung wurde geschlossen / When der naechste Lauf kommt / Then startet keine neue Fragesitzung (genau eine je Stoerung).
- **AC-9:** Given ein Schliessen scheitert / When der Lauf endet / Then Exit 1, Protokollzeile mit Grund, naechster Lauf versucht es erneut.

## Was darf sich nicht aendern
- `starten`, `schliessen` (#895), `anstossen` (#913), Platzrechnung und die Stoerungsbehandlung aus #897 bleiben wie bisher.
- Der Kommentar enthaelt nur den Pane-Text (gekuerzt); der Dienst schreibt nie ausserhalb des Issues der Stoerung.

## Manuelle Test-Schritte
1. Test mit Attrappen: idle 31 min → Kommentar + Schliessen; 29 min → nichts; working → nichts.
2. Test: Stoerung weg + idle → Schliessen; Stoerung besteht → keine zweite Frage.
3. Test: Kommentar scheitert → trotzdem Schliessen; Pane weg → Eintrag bereinigt.

## Inline-Test (wird waehrend Implementierung geschrieben)
- [ ] Test: `pane_lesen` liest Status und Text, `weg`, `None`
- [ ] Test: AC-1 bis AC-6 in `aufraeumen`
- [ ] Test: Fragesitzungs-Pane zaehlt nicht als Platz (AC-7)
- [ ] Test: keine zweite Frage nach dem Schliessen (AC-8)
- [ ] Test: Exit 1 bei gescheitertem Schliessen (AC-9)
