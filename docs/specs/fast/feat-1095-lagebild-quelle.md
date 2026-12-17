# Mini-Spec: Lagebild 1/6, eine Quelle (#1095)

## Problem

Dirigent-Dienst und Seitenleiste ermitteln den Stand getrennt und widersprechen sich. Beleg
2026-12-17, 14:52 MEZ: Die Leiste zeigt #885 „arbeitet", der Dienst führt #885 unter „als Nächstes".

**Ursache:** Der Dienst rechnet „belegt" zweimal. `dirigent._kandidaten` (Starts) zählt Sitzungen,
Registrierungen (`claims`), frische Starts und Sitzungen ohne Kennung (`besetzt`).
`dirigent_dienst._stand_eintrag` (Stand) zählt nur Sitzungen und frische Starts. Die Leiste fragt
zusätzlich selbst GitHub und herdr ab und ordnet Sitzungen nach eigenen Regeln zu.

## Lösung

1. Neues Modul `core/hooks/dirigent_lagebild.py`: ordnet jeden Teil eines Vorhabens genau einem
   Zustand zu. Dieselbe Zuordnung bestimmt, was der Dienst startet, und was er nach
   `lagebild.json` schreibt (atomar, Ordner des Dienstes). `stand.json` und `wartet.json` bleiben
   für die übrigen Leser bestehen, `stand.json` wird aus derselben Zuordnung abgeleitet.
2. Befehl `dirigent.py lage` gibt das Lagebild lesbar aus, `--json` roh; ohne eigene Abfragen.
3. `henemm-infra/scripts/seitenleiste.py` zeichnet nur noch `lagebild.json`. Die eigenen Abfragen
   bei GitHub, herdr und per SSH sowie die Merkdatei der Dauern entfallen.

### Inhalt von `lagebild.json`

- Kopf: `version`, `zeitpunkt`, `rechner` (Name, erreichbar, Plätze, frei), `ereignisse` (letzte 50).
- Je Vorhaben: Schlüssel, Art, Titel, `bereich` (herdr-Bereich der führenden Sitzung), `zeitpunkt`
  der letzten gelungenen Ermittlung, `ausfall`, Zeilen.
- Je Zeile: `kennung`, `repo`, `n`, `titel`, `zustand`, `phase`, `modell`, `rechner`, `seit`,
  `wartet_auf` (Aufgaben), `grund`.
- Zustände: `arbeitet`, `steht`, `wartet_auf_po`, `ausgeliefert`, `als_naechstes`, `wartet`,
  `haengt_fest`, `fertig`.
- Ereignisse: `gestartet`, `wartet_auf_po`, `stoerung`, `fertig`, `vorhaben_fertig`, je mit Zeitpunkt
  und Aufgabe bzw. Vorhaben.

## Acceptance Criteria

- **AC-1:** Given ein Dienstlauf mit mindestens einem Vorhaben / When der Lauf endet / Then steht in `lagebild.json` je Vorhaben jede Aufgabe genau einmal mit Kennung, Titel, Zustand, Phase, Modell, Rechner und Beginn des Zustands, dazu Zeitpunkt, Rechner mit freien Plätzen und Ereignisse.
- **AC-2:** Given der Fall #885, also eine Sitzung ohne Kennung oder nur eine Registrierung an der Aufgabe / When der Dienst läuft / Then steht die Aufgabe im Lagebild und in `stand.json` nicht unter „als Nächstes", und der Dienst startet sie nicht; mit arbeitender Sitzung lautet ihr Zustand `arbeitet`.
- **AC-3:** Given beliebige Sitzungen, Registrierungen und frische Starts / When der Dienst Starts plant / Then stammt jeder Start aus den Zeilen mit Zustand `als_naechstes` derselben Zuordnung, die auch ins Lagebild geht, und eine in diesem Lauf gestartete Aufgabe steht danach als `arbeitet` mit ihrem Rechner darin.
- **AC-4:** Given eine Aufgabe wartet auf eine andere offene Aufgabe / When der Dienst läuft / Then nennt ihre Zeile diese Aufgabe in `wartet_auf`; gehört die andere Aufgabe zu keinem laufenden Vorhaben, lautet der Zustand `haengt_fest`.
- **AC-5:** Given eine Aufgabe hat eine Kennung / When weitere Läufe folgen, Aufgaben dazukommen oder fertig werden / Then behält sie ihre Kennung, und keine Kennung wird je ein zweites Mal vergeben.
- **AC-6:** Given zwei aufeinanderfolgende Läufe / When sich ein Zustand ändert oder ein Vorhaben fertig wird und sich abmeldet / Then entsteht genau ein Ereignis; ohne Änderung entsteht keines, und es bleiben höchstens die letzten 50.
- **AC-7:** Given GitHub oder herdr antwortet für ein Vorhaben nicht / When der Dienst läuft / Then behält dieses Vorhaben seine letzten Zeilen und deren Zeitpunkt und ist als `ausfall` gekennzeichnet; eine unlesbare alte Datei bricht den Lauf nicht ab.
- **AC-8:** Given ein vorhandenes, ein fehlendes oder ein veraltetes Lagebild / When `dirigent.py lage` aufgerufen wird / Then zeigt es genau den Inhalt der Datei ohne Abfrage bei GitHub oder herdr, ab 6 Minuten Alter mit „VERALTET, Stand vor N Min", ab 15 Minuten mit „Dienst steht" und ohne Datei mit „Kein Lagebild vorhanden".
- **AC-9:** Given die heutige Seitenleiste / When sie zeichnet / Then kommen alle Angaben aus `lagebild.json`, und es wird weder `gh` noch `herdr` noch `ssh` aufgerufen (Test mit Attrappen, die jeden Aufruf als Fehler werten).
- **AC-10:** Given ein fehlendes, unlesbares oder veraltetes Lagebild / When die Seitenleiste zeichnet / Then steht das in der ersten Zeile unter dem Kopf mit denselben Texten wie in AC-8, und es gibt keinen Rückfall auf eigene Abfragen.
- **AC-11:** Given eine Sitzung führt mehrere Vorhaben / When `auftrag add` aus ihrem Bereich heraus aufgerufen wurde / Then zeigt die Leiste dieses Bereichs alle diese Vorhaben ohne weiteren Befehl, dazu die beim Öffnen genannten, aber keine Vorhaben anderer Bereiche.
- **AC-12:** Given eine Zeile mit Zustand `wartet` oder `haengt_fest` / When die Seitenleiste zeichnet / Then steht dort „wartet auf #N" bzw. „hängt fest: #N gehört zu keinem Vorhaben".

## Scope

agent-os-openspec: `core/hooks/dirigent_lagebild.py` (neu), `core/hooks/dirigent_dienst.py`,
`core/hooks/dirigent.py`, `docs/dirigent.md`, Tests, CHANGELOG und Version. Rund 200 bis 250 Zeilen
App-Code. henemm-infra: `scripts/seitenleiste.py`, `scripts/unteraufgaben-seitenleiste.sh`, Tests;
dort fällt mehr Code weg, als dazukommt.

## Test Plan

- Neue Datei `tests/test_dirigent_lagebild_1095.py`, zuerst rot: AC-1 bis AC-8 und der `bereich` aus AC-11
  über Dienstläufe mit Attrappen für GitHub und herdr, darunter der Fall #885 wörtlich nachgestellt.
- henemm-infra, `tests/test_unteraufgaben_seitenleiste.py`: AC-9 bis AC-12 mit Attrappen, die jeden Aufruf von `gh`,
  `herdr` und `ssh` als Fehler werten.
- Alle vorhandenen Dirigent-Tests bleiben grün.
- Im Betrieb: Lagebild des laufenden Dienstes und Ausgabe der Leiste zum selben Zeitpunkt vergleichen.

## Definition of Done

- Alle Acceptance Criteria durch Tests belegt, gesamter Testlauf grün in beiden Repos.
- Dienst-Version veröffentlicht, der laufende Dienst schreibt das Lagebild.
- Seitenleiste umgestellt; der Vergleich im Betrieb zeigt denselben Stand und steht als Beleg im Issue.
- `docs/dirigent.md` beschreibt Lagebild und Befehl `lage`.

## Reihenfolge der Auslieferung

Erst die Dienst-Version veröffentlichen und prüfen, dass der laufende Dienst `lagebild.json`
schreibt, dann die Leiste umstellen. Sonst zeigte die Leiste zwischendurch „Kein Lagebild vorhanden".

## Nicht Teil dieses Schritts

Feld in Claude Code (#1096), Einspeisung in die Sitzung (#1097), Steuern (#1098), Wecken (#1099),
Befehle per Kennung (#1100). `lage_uebersicht.py` und die „Lage"-Übersicht bleiben eigene Leser.

## Alternative

Nur die zweite Berechnung in `_stand_eintrag` angleichen (etwa 5 Zeilen). Das behebt #885 im Dienst,
die Leiste rechnete aber weiter selbst. Verworfen, weil der PO genau eine Wahrheit verlangt.
