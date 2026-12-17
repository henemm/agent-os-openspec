# Mini-Spec: Lagebild bleibt bei Ausfällen und Sonderfällen richtig (#1126)

Befunde F013 bis F022 der Gegenprüfung zu #1095. Ursachen und Probelauf (F013, F014, F016): Kommentar an Issue #1126.

## Scope

- `core/hooks/dirigent_lagebild.py`, `core/hooks/dirigent_po.py`
- `tests/test_lagebild_randfaelle_1126.py`, `docs/dirigent.md`, `CHANGELOG.md`, Version in `.claude-plugin/plugin.json`
- Geschätzt unter 100 Zeilen Code ohne Tests.

## Acceptance Criteria

- **AC-1:** Given ein Vorhaben ohne Aufgaben (erfolgreich ermitteltes leeres Epic, oder dauerhaft scheiterndes Epic in einem anderen Repo als der Vorgänger) / When eine Aufgabe eines anderen Vorhabens auf einen Vorgänger außerhalb aller Vorhaben wartet / Then steht sie auf „hängt fest“.
- **AC-2:** Given ein Epic, dessen Aufgaben noch nie ermittelt werden konnten / When eine Aufgabe auf einen Vorgänger aus dem Repo dieses Epics wartet / Then steht sie nicht auf „hängt fest“, sondern weiter auf „wartet“. Ketten zählen nie als solche Lücke, weil ihre Glieder bekannt sind.
- **AC-3:** Given ein Lagebild mit Ereignissen und ein ausgefallenes Vorhaben mit Zeilen / When das Schreiben von `lagebild.json` oder `kennungen.json` einmal scheitert und der zweite Versuch gelingt / Then sind alle bisherigen Ereignisse, Zeilen und Kennungen erhalten. Nur wenn der Aufbau an der alten Datei scheitert, wird ohne sie gebaut.
- **AC-4:** Given eine Aufgabe ist offen und auf einem nicht erreichbaren Rechner gehalten, sonst läuft nichts / When die Stillstand-Frist mehrfach verstreicht / Then startet keine Fragesitzung. Eine inzwischen geschlossene gehaltene Aufgabe verhindert die Stillstand-Meldung nicht.
- **AC-5:** Given ein Lagebild, in dem die freien Plätze eines Rechners unbekannt sind / When `dirigent.py lage` die Rechnerzeile ausgibt / Then steht dort „unbekannt“ statt „None von 5 frei“ (F017).
- **AC-6:** Given die Kopie auf einen anderen Rechner bricht mitten in der Übertragung ab / When der Zielbefehl mit unvollständiger Eingabe endet / Then bleibt die vorherige `lagebild.json` dort unverändert und die halbe Datei wird nicht eingesetzt (F019).
- **AC-7:** Given eine festhängende Aufgabe mit zwei Vorgängern, von denen nur einer zu keinem Vorhaben gehört / When die Zeile angezeigt wird / Then nennt „gehört zu keinem Vorhaben“ nur diesen einen (F021). Die Zeile im Lagebild führt dafür die fremden Vorgänger getrennt; `wartet_auf` bleibt vollständig.

## Bewusst belassen

- **F020** (Kopien nacheinander, je hängendem Rechner bis 20 s): Kopiert wird nur an Rechner, die kurz vorher erreichbar waren; es sind wenige, und ein länger dauernder Lauf lässt nur den nächsten aus. Nebenläufiges Kopieren wäre mehr Fehlerfläche als Nutzen.
- **F022** (ohne Vorhaben bleibt die Rechnerliste stehen): Ohne Vorhaben gibt es nichts anzuzeigen. Abhilfe bräuchte eine eigene Erreichbarkeitsmessung oder Versuche an ausgeschaltete Rechner (gegen F018). Das erste neue Vorhaben bringt die Liste auf den Stand.

## Was darf sich nicht ändern

- Unlesbare oder falsch aufgebaute alte Datei führt weiterhin zu einem neuen Lagebild (F010).
- Planung, Starts und Kennungsvergabe verhalten sich unverändert; das Schreiben des Lagebilds wirft nie.
- Stillstand ohne gehaltene Aufgaben wird wie bisher gemeldet; der Rechner-Ausfall wird weiter eigens gemeldet (#983).
- Ein nicht erreichbarer oder ausgeschalteter Rechner bekommt keinen Kopierversuch (F018).

## Außerhalb dieses Schritts

- Dieselbe Formulierung wie F021 in der Seitenleiste von henemm-infra (`scripts/seitenleiste.py`): eigenes Issue dort, Umsetzung nach diesem Schritt.

## Manuelle Test-Schritte

Keine, alles automatisiert.

## Test Plan

- [ ] `tests/test_lagebild_randfaelle_1126.py`: je AC mindestens ein vorher roter Test, nur erfundene Namen
- [ ] Bestehende Tests zu #1095 bleiben grün; `docs/dirigent.md`, `CHANGELOG.md` und Version im selben Stand

## Definition of Done

- F013, F014 und F016 sind je durch einen vorher roten Test belegt behoben.
- F017, F019 und F021 sind behoben, F020 und F022 begründet belassen.
- Alle Tests grün, Version veröffentlicht, Folge-Issue in henemm-infra angelegt.
