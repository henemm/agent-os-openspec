# Kontext: fix-1071-fenster-ohne-workflow (#1071)

## Anfrage
Der Dirigent-Dienst soll Fenster geschlossener Aufgaben auch dann schließen, wenn die Sitzung
keinen Workflow angelegt hat (kein Token `issue`/`wf`). Teil von Epic #1060.

## Ursache (am Code belegt)
- `core/hooks/dirigent.py` `_ist`: Sitzung ohne Token landet nur in `besetzt` (mit `issue_ersatz`),
  nicht in `sitzungen`.
- `plan()` erzeugt `schliessen` nur über `_sitzung_aktion` aus `sitzungen`.
- `dirigent_po.verwaiste` schließt nur Fenster ohne laufendes Claude.

## Relevante Dateien
| Datei | Bedeutung |
|------|-----------|
| `core/hooks/dirigent.py` | `_ist`, `plan`, `_sitzung_aktion`, `_seit` (Ruhe-Uhren), `_soll` |
| `core/hooks/dirigent_dienst.py` | `_starten` (kennt Fenster und Aufgabe), `_schliessen`, `_auftrag_lauf`, `_auftrag_ende` |
| `core/hooks/dirigent_fehlstart.py` | `merken(repo, n, rechner, pane)`: Zuordnung nur für die Startprüfung |
| `core/hooks/lage_uebersicht.py` | `collect_sessions`, `_issue_of`, `_ersatz_nummer` (Ordner, Titel, Bereichsname), `hintergrund_laeuft` |
| `core/hooks/herdr_bridge.py` | `start_session_remote` liefert Fenster-ID, `close_pane_workspace` |
| `core/hooks/dirigent_stoerung.py`, `_abnahme.py`, `_epic.py`, `_abschluss.py` | eigene Regeln für Frage-, Abnahme-, Epic-, Abschlussfenster |
| `tests/test_dirigent*.py` | u. a. `_doppelstart_938` (ohne Token blockiert den Start), `_fehlstart_981` |
| `docs/dirigent.md` | hat keinen Abschnitt zum Schließen; mit anpassen |

## Vorhandene Muster
- Zustand in `zustand.json`: `gestartet["repo#n"]` (ohne Fenster), `starts["rechner|pane"]` (ohne Aufgabe).
- Entprellung und Ruhe-Uhren über `_seit`; Hintergrundlauf über `hintergrund_laeuft`.
- Fragesitzungen: Schließen nach Ruhefrist (#917) als ähnliche Lösung.

## Abhängigkeiten und Abgrenzung
- #1061 (offen): Anmelden und Doppelstart-Schutz für Sitzungen ohne Kennung. Soll dieselbe
  Zuordnung nutzen, keine zweite bauen.
- #1046: ordnet Sitzungen anderer Arbeitsordner einem Projekt zu.

## Risiken
- Falsches Schließen: arbeitet, Hintergrundlauf, offene Frage, zwei Sitzungen im Fenster,
  fremdes Projekt → nichts tun.
- Auftrag endet mit der letzten Aufgabe (`_auftrag_ende` meldet ab): Die gemerkte Zuordnung muss
  danach trotzdem abgearbeitet werden; geschlossene Aufgaben kommen heute nur aus dem Soll
  laufender Aufträge.
- Fensterkennungen können wiederverwendet werden: Eintrag entfernen, sobald das Fenster weg ist.
- „PO schreibt noch" muss die Frist neu starten.
- Grenze: 4–5 Dateien, ±250 Zeilen Code.

## Analysis

**Art:** Bugfix.

**Ursache (bestätigt):** Sitzungen ohne Token landen in `dirigent._ist` nur unter `besetzt`; `plan()` schließt nur aus `sitzungen`.
Zusätzlich: Nach phase8 räumt `herdr_bridge` die Token (`build_report` → None → `clear`), also werden auch Sitzungen mit Workflow tokenlos.
`run()` steigt ohne Aufträge früh aus; ein Schließlauf muss davor liegen.

**Ansatz (Variante A):** eigene Ablage `fenster.json` (`rechner|pane` → repo, n, terminal, Ruhe-Stand), neues Modul
`core/hooks/dirigent_fenster.py` mit globalem Schließlauf, Rückfall über Bereichsname `#N`. `plan()` bleibt unverändert.
#1061 nutzt dieselbe Ablage.

| Variante | Code-Dateien | Zeilen | Deckt Soll | Verworfen weil |
|---|---|---|---|---|
| A eigene Ablage + Lauf | 3 | ~190–220 | ja | gewählt |
| A2 `starts` erweitern | 3 | ~180–210 | ja | Verfall nach 7 Tagen, Kollision mit `verwaiste` |
| B nur Bereichsname | 3 | ~140 | teilweise | keine Zuordnung für #1061 |
| C in `ist["sitzungen"]` | 2–3 | ~80–120 | nein | schließt auch arbeitende, verfälscht Stillstand/Fehlstart |

**Betroffene Dateien:** `dirigent_fenster.py` (neu), `dirigent_dienst.py` (`_starten`, `run`), `lage_uebersicht.py`
(`parse_agents`: bereich/terminal/seq; Bildschirm-Lesen, das „unlesbar“ von „kein Hintergrundlauf“ trennt; Eingabezeile), `docs/dirigent.md`.

**Schließregel:** Aufgabe geschlossen, 600 s Ruhe (idle/done, keine Wartestelle, kein Hintergrundlauf, Bildschirm lesbar mit
Eingabebox, unveränderte Eingabezeile und `state_change_seq`), genau eine Sitzung im Bereich. Ausgenommen: Frage-, Abnahme-,
Epic-, Abschlussfenster und das eigene. Bei jedem Zweifel offen lassen. Aufgabenstatus erst nach der Ruhefrist abfragen.

**Zuerst in der Umsetzung live prüfen (eigenes Testfenster):** erscheint ein nicht abgeschickter Entwurf in `pane read`,
wie sehen Dialoge aus, liefert der entfernte Rechner `terminal_id`/`state_change_seq`.

**Grenzen:** Liegengelassener Entwurf hält das Fenster nur 10 Minuten. Rückfrage als Fließtext in tokenloser Sitzung bei
geschlossener Aufgabe wird nicht erkannt.

**Außerhalb:** Token-Sitzungen werden bei geschlossener Aufgabe heute sofort geschlossen (`_sitzung_aktion`), auch arbeitend.

**Risiko:** Mittel (schließt Fenster selbst).
