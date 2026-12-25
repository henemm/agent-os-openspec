# Mini-Spec: dirigent-abbau-6-anleitung (Issue #1619)

Schritt 6/6 des Dirigent-Abbaus (Zuschnitt #1161, Epic #1156). Code und Befehl sind
entfernt (#1614–#1618); die Anleitung soll nur noch den heutigen Ablauf zeigen.

## Scope

- In: `docs/dirigent.md` (Inhalt überführen, Datei entfernen), `docs/bedienung.md`,
  `docs/WORKFLOW_GUIDE.md`, `README.md`, `CLAUDE.md`, `docs/architektur.md` (Verweise),
  Test `tests/test_dirigent_abbau_1614.py` (liest die Datei), Notizdatei in `changes/`.
- In (Leitstand-Auftrag): Issue in `henemm/henemm-infra` für die globalen Regeln („/dirigent nicht
  nutzen“, Verweis auf den Abbau), vorher Duplikatsuche; Prüfung des Wächters henemm-infra#798 auf
  Dirigent-Labels, Befund als Kommentar dort; beide Verweise im Abschlusskommentar von #1619.
- Out: Code, die globalen Regeln selbst (das Issue dort führt sie nach), Umbau der Leitstand-Hooks.

## Was ändert sich

- Der Rest von `docs/dirigent.md` (Rechnerdatei `rechner.json`, Auslastung, Wartestellen,
  Label-Vertrag des Leitstands) steht als Abschnitte in `docs/bedienung.md`; die Datei entfällt.
- Der Absatz „Ganze Vorhaben“ in `docs/bedienung.md` wird durch einen kurzen Abschnitt
  „Heutiger Standard“ ersetzt: Leitstand je Projekt, eine Sitzung je Ticket im eigenen
  Herdr-Bereich, frische Fortsetzung an Phasengrenzen, Direkt-Weg/Fast Track für Kleines,
  Gegenprüfung als Teilagent; für andere Projekte ändert sich der Ablauf nicht.
- `README.md`, `CLAUDE.md`, `docs/WORKFLOW_GUIDE.md` verweisen auf `docs/bedienung.md`.

## Was darf sich nicht ändern

- Kein Code, keine Hooks. Der Label-Vertrag (`openspec.rolle`, `openspec.stand`) bleibt
  beschrieben, nur an neuer Stelle.

## Acceptance Criteria

- **AC-1:** `docs/dirigent.md` existiert nicht mehr; kein Verweis darauf außerhalb von
  CHANGELOG, `changes/` und archivierten Artefakten unter `docs/artifacts/`.
- **AC-2:** `docs/bedienung.md` enthält Rechnerdatei, Auslastung, Wartestellen und den
  Label-Vertrag (`openspec.rolle`, `openspec.stand`) sowie den Abschnitt zum heutigen Standard.
- **AC-3:** `docs/bedienung.md` erwähnt keinen Dirigenten mehr als aktuellen Weg (nur als
  abgebaute Historie, ein Satz).
- **AC-4:** Der Test in `tests/test_dirigent_abbau_1614.py` prüft den Label-Vertrag in
  `docs/bedienung.md`, und die volle Suite ist grün.
- **AC-5:** In `henemm/henemm-infra` gibt es ein Issue für die globalen Regeln (Duplikatsuche
  vorher); der Wächter #798 ist auf Dirigent-Labels geprüft, der Befund steht dort als
  Kommentar; beide Verweise stehen im Abschlusskommentar von #1619.
- **AC-6:** #1161 und Epic #1156 sind mit Begründung geschlossen.

## Test Plan

- [ ] `tests/test_dirigent_abbau_1614.py` (angepasst): Label-Vertrag steht in `docs/bedienung.md`.
- [ ] Neuer Test `tests/test_dirigent_abbau_1619.py`: `docs/dirigent.md` fehlt; `docs/bedienung.md`
      nennt `rechner.json`, Auslastung, Wartestellen und den Abschnitt „Heutiger Standard“ (AC-1, AC-2);
      kein „/dirigent“ als aufrufbarer Weg in `bedienung.md` (AC-3).
- [ ] AC-5 und AC-6 belegt per Issue-Kommentaren (`gh`), nicht per Test.
- [ ] `grep` auf `dirigent.md` außerhalb der Ausnahmen ist leer.
- [ ] Volle Suite grün (`pytest -n 4`).

## Definition of Done

- AC-1 bis AC-4 erfüllt, Notizdatei `changes/1619-dirigent-abbau-anleitung.md`, ausgeliefert
  und Version veröffentlicht; #1161 und #1156 mit Begründung geschlossen.
