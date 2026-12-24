# Mini-Spec: leitstand-auslasten-1560 (Issue #1560)

Der Leitstand startet freie Plätze nur, wenn ihn etwas weckt oder der PO fragt. Ruhende oder
wartende Sitzungen lösen nichts aus, eine regelmäßige Prüfung fehlt, und `leitstand.md` hat
keine Pflicht zum Auslasten. Teil von #1250 (Schritt „Selbständig und ausgelastet“); die
Vorschläge aus dem Duplikat #1563 gehören dazu. Analyse: Kommentar „Analyse (Intake,
24.12.2026)“ in #1560.

## Scope

- In: `core/hooks/leitstand_warten.py` (Zählung, Auslastungszeile, Auslastungsprüfung),
  `core/agents/leitstand.md` (Abschnitt „Auslasten“), Tests, `docs/bedienung.md` bzw.
  `docs/dirigent.md` für Soll und Takt, Notizdatei `changes/1560-leitstand-auslasten.md`.
- Out: Rechnerwahl und Platzzahl je Rechner (`sitzung-starten.sh`), Stop-Hook-Variante aus dem
  Ticket, jede andere Leitstand-Logik.

## Was ändert sich

- **Zählung:** „bauend“ ist eine Projektsitzung mit Status `working` und Label
  `openspec.turn` weder `wartet` noch `du`. `turn` wird per `hc get` nur für `working`-Sitzungen
  gelesen, und nur wenn gemeldet wird oder die Prüfung fällig ist (nicht in jeder 20-s-Runde).
- **Soll:** `soll` in `~/.openspec/leitstand.json` (Standard 3), überschreibbar durch
  `OPENSPEC_LEITSTAND_SOLL`.
- **Auslastungszeile:** Jede Wartemeldung des Hooks enthält eine Zeile
  „Auslastung: bauend x von y, z Plätze frei“.
- **Auslastungsprüfung:** Ist seit `OPENSPEC_LEITSTAND_AUSLASTUNG` Sekunden (Standard 1800)
  nicht geprüft und bauen weniger als Soll, weckt der Hook mit „Auslastungsprüfung: … Plätze
  frei“. Die Zeit der letzten Prüfung liegt in eigener Datei neben dem Stand (der Prozess
  startet nach jedem Wecken neu); beim ersten Lauf nach Sitzungsstart ist die Prüfung sofort
  fällig. Bauen mindestens Soll Sitzungen, wird nicht geweckt.
- **leitstand.md, Abschnitt „Auslasten“:** nach jeder Wartemeldung, jedem Abschluss, beim Start
  und bei der Auslastungsprüfung `sitzung-starten.sh --ort` gegen offene Tickets ohne Sitzung
  prüfen und starten, bis Rechnerlast oder echte Abhängigkeit (Ticket baut auf einem laufenden
  auf) es verhindert. Teilüberschneidung ist Auflage im Auftrag („vor Änderung am gemeinsamen
  Teil den neuesten Hauptstand holen“), kein Grund zu warten. „läuft“ ist nicht „baut“.
  Zurückgehaltene Tickets nennt der Leitstand mit einem Satz Grund je Ticket.

## Was darf sich nicht ändern

- Bestehende Wartemeldungen, Entprellung und Erledigt-Erkennung bleiben unverändert.
- Ohne Leitstand-Rolle oder ohne `hc`-Umgebung bleibt der Hook still.
- Kein zusätzlicher `hc get` je Runde ohne Meldung oder fällige Prüfung.

## Test Plan

- [ ] Unit: Zählung (working + turn claude = bauend; wartet/du/done/blocked = nicht bauend).
- [ ] Unit: Fälligkeit (erster Lauf fällig; nach Prüfung nicht; nach Frist wieder; bauend ≥ Soll
      nie fällig); Soll aus Datei und Env.
- [ ] Hook-Lauf mit Fake-`hc`: Meldung enthält Auslastungszeile; ohne Anlass und unter Soll
      weckt die fällige Prüfung (Rückgabe 2), bei vollem Soll nicht.
- [ ] Anleitungstest: `leitstand.md` enthält `## Auslasten` und `sitzung-starten.sh --ort`.

## Acceptance Criteria

- **AC-1:** Der Hook zählt bauende Sitzungen (working, `turn` weder `wartet` noch `du`) und
  liest `turn` nur für `working`-Sitzungen, nur bei Meldung oder fälliger Prüfung.
- **AC-2:** Jede Wartemeldung enthält die Zeile „Auslastung: bauend x von y“ mit Soll aus
  Datei, Env oder Standard 3.
- **AC-3:** Bei weniger bauenden als Soll und abgelaufener Frist (Standard 1800 s, erster Lauf
  sofort) weckt der Hook ohne weiteren Anlass mit „Auslastungsprüfung“; bei vollem Soll nicht.
- **AC-4:** `core/agents/leitstand.md` enthält den Abschnitt „Auslasten“ mit den Auslösern, der
  Auflage statt Warten bei Teilüberschneidung und der Pflicht, Zurückgehaltenes je Ticket mit
  Grund zu nennen.
- **AC-5:** Tests für AC-1 bis AC-4 sind grün, bestehende Leitstand-Tests unverändert grün,
  `docs/bedienung.md` nennt Soll und Takt.

## Definition of Done

- AC-1 bis AC-5 erfüllt, Notizdatei vorhanden, ausgeliefert und Version veröffentlicht,
  Issue #1560 geschlossen.
