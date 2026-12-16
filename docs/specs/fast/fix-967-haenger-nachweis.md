# Mini-Spec: fix-967-haenger-nachweis (Issue #967)

Die Korrektur der Fehlalarme ist ausgeliefert (4.48.85). Der geforderte Nachweis („über eine
Nacht kein Hänger für eine arbeitende Sitzung“) ist mit dem heutigen Protokoll nicht sicher
führbar: `dirigent.log` hält nur 1000 Zeilen (bei 190 Zeilen je Stunde rund 5 bis 6 Stunden),
und `melden_haenger` sagt nicht, ob die Sitzung arbeitete oder einen Hintergrundlauf hatte.

## Scope

- In: `core/hooks/dirigent.py` (alle drei Stellen, die `melden_haenger` erzeugen),
  `core/hooks/dirigent_dienst.py` (`LOG_MAX_ZEILEN`), Tests, CHANGELOG, Version.
- Out: Meldelogik, Schwellen, Obergrenzen, Erkennung des Hintergrundlaufs, andere Aktionsarten.

## Was ändert sich

- `melden_haenger` trägt zusätzlich `agent_status` (herdr-Status der Sitzung, wie gelesen) und
  `hintergrund` (ja/nein: Hintergrundlauf erkannt). Der Hintergrundlauf wird wie bisher nur bei
  ruhenden Sitzungen geprüft; bei `agent_status: working` steht daher `hintergrund: false`.
- `LOG_MAX_ZEILEN` steigt von 1000 auf 5000 (bei 190 Zeilen je Stunde rund 26 Stunden).

## Leser des Protokolls

Zwei Stellen im Code lesen `dirigent.log`, beide sind von der Länge unabhängig:

- `dirigent_wiederholung._zeilen_des_laufs` wertet nur Zeilen mit dem Zeitstempel des laufenden
  Laufs aus; ältere Zeilen zählen nie.
- `dirigent_stoerung._letzte_zeilen` nimmt je Auftrag nur die letzten 5 Zeilen, als Begleittext
  der Fragesitzung. Bei einem selten protokollierten Auftrag können das ältere Zeilen sein als
  bisher; eine Entscheidung im Code hängt nicht daran.

## Was darf sich nicht ändern

- Welche Sitzung wann als Hänger gemeldet wird, inklusive `minuten` und `befehl`.
- Zähl- und Störungsschlüssel (`dirigent_wiederholung.schluessel`,
  `dirigent_stoerung.stoerung_schluessel`) sind von den Zusatzfeldern unabhängig: je Hänger
  entsteht weiterhin höchstens eine Störung, keine zweite wegen wechselnden Status.

## Manuelle Test-Schritte

1. Keine für den PO. Abnahme durch Claude am 2026-12-17 morgens am echten `dirigent.log`.

## Test Plan

- [ ] Je ein Test für die drei Stellen, die `melden_haenger` erzeugen: beide Felder vorhanden.
- [ ] Protokoll wird bei 5000 Zeilen gekappt (bestehender 1000-Zeilen-Test angepasst).
- [ ] Leser: Zählung liefert mit und ohne ältere Zeilen (mehr als 1000) dieselbe Ablage.
- [ ] Meldelogik: die bestehenden Dirigent-Tests zu Art, Zeitpunkt, `minuten`, `befehl` bleiben
      grün, ohne dass ihre Erwartungswerte außer um die zwei neuen Felder geändert werden.
- [ ] Störungsschlüssel bleibt gleich, wenn sich nur `agent_status`/`hintergrund` ändern.

## Acceptance Criteria

- **AC-1:** Given eine Sitzung, die über die Obergrenze oder doppelte Phasen-Schwelle hinaus unverändert ist / When der Dirigent plant / Then enthält `melden_haenger` `agent_status` und `hintergrund` mit den Werten dieser Sitzung.
- **AC-2:** Given eine angestoßene oder nach Fristablauf geweckte Sitzung ohne Wirkung / When der Dirigent `melden_haenger` erzeugt / Then enthält die Aktion ebenfalls `agent_status` und `hintergrund`.
- **AC-3:** Given dieselben Eingaben wie vor der Änderung / When der Dirigent plant / Then sind Art, Zeitpunkt, `minuten` und `befehl` jeder Aktion unverändert und der Störungsschlüssel hängt nicht an den neuen Feldern.
- **AC-4:** Given ein Protokoll mit mehr als 5000 Zeilen / When der Dirigent eine Zeile schreibt / Then bleiben genau die letzten 5000 Zeilen erhalten.
- **AC-5:** Given ein Protokoll mit mehr als 1000 älteren Zeilen vor denen des laufenden Laufs / When die Wiederholungs-Zählung läuft / Then ist ihr Ergebnis dasselbe wie ohne die älteren Zeilen.

## Abnahme (nach dem Ausliefern, 2026-12-17 morgens)

`dirigent.log` ab 2026-12-16 11:18 Uhr MEZ auf `melden_haenger` durchsehen. Erreicht, wenn in der
Nacht Aufträge liefen und kein Treffer unter 180 Minuten eine arbeitende Sitzung betraf. Treffer
aus der Zeit vor dieser Auslieferung tragen die neuen Felder nicht und werden über die Kommentare
der Fragesitzungen oder den Sitzungsverlauf eingeordnet.

## Definition of Done

- AC-1 bis AC-5 erfüllt, volle Suite grün (`pytest -n 4`), ausgeliefert und Version veröffentlicht.
- Issue #967 bleibt offen (kein `Closes`, auch nicht in der Commit-Nachricht); Abnahme am
  2026-12-17 morgens nach dem Abschnitt „Abnahme“.
