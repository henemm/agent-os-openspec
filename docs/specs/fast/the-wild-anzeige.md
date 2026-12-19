# Mini-Spec: the-wild-anzeige (Issue #1264, Teil 1)

PO-Entscheidung 19.12.2026: Es gibt nur „The Wild“, nicht `flash-u_ontologie` und `playground-wild-poc` einzeln.
Teil 1 liefert Anzeigename und Issue-Ort als Einstellung; Nebenher-Repos, Unter-Epics und #1268 folgen als Teil 2.

## Scope

- In: Einstellung `anzeige` in `rechner.json`, Zuordnung mehrerer Ordner und Repos zu einer Projektgruppe mit Anzeigename (Cockpit-Zeile, Filter, Eingabefeld), echter Eintrag samt `issues` für `playground-wild-poc`, Veröffentlichung, Einschalten auf dem MacBook Pro.
- Out: Nebenher-Repos ausblenden, Epics als Baum, #1268.

## Was ändert sich

- Einstellung je Rechner in `rechner.json`: `"anzeige": { "The Wild": ["flash-u_ontologie", "playground-wild-poc"] }` (Anzeigename, dazu Ordner- oder Repo-Namen; Bindestrich, Unterstrich, Groß/Klein zählen nicht). Ohne Eintrag verhält sich alles wie bisher.
- `core/herdr-app/openspec-projekte/modell.js`: `anzeigeSetzen(rechnerJson)` liest die Einstellung; `gruppe()` ordnet Sitzung, Vorhaben, Empfänger und Ziel über den Anzeigenamen zu; `anzeigeName(name)` liefert den Anzeigenamen oder den Namen selbst.
- `openspec-cockpit/modell.js`: die Zeile heißt nach dem Anzeigenamen, wenn die Gruppe einen hat.
- `openspec-cockpit/gespraech.js`: Eintrag im Eingabefeld heißt nach dem Anzeigenamen; startbare Ordner derselben Gruppe erscheinen nur einmal.
- `openspec-cockpit/main.js`: lädt die Einstellung mit `rechner.json` (`anzeigeSetzen`).
- Echte Einstellung (Server `~/.openspec/dirigent/rechner.json` und `henemm-infra/scripts/rechner.json`): `anzeige` und `issues` (`The Wild` → `playground-wild-poc`) beim Eintrag „MacBook Pro“.
- CHANGELOG, `docs/bedienung.md`, Version.

## Acceptance Criteria

- **AC-1:** Mit `anzeige` bilden Sitzungen aus `flash-u_ontologie` und Vorhaben aus `playground-wild-poc` genau eine Cockpit-Zeile mit dem Namen „The Wild“; ohne Eintrag bleibt das Verhalten unverändert.
- **AC-2:** Das Eingabefeld zeigt genau einen Empfänger „The Wild“, auch wenn mehrere Ordner der Gruppe startbar sind; Filter, Klick und Ziel-Merker nutzen dieselbe Zuordnung.
- **AC-3:** Die Zuordnung ignoriert Groß/Klein, Bindestrich und Unterstrich und wirft bei kaputtem oder fehlendem JSON nie.
- **AC-4:** Issue #86 wird mit dem echten Eintrag in `playground-wild-poc` gefunden (Issue-Ort in der echten `rechner.json`).
- **AC-5:** Veröffentlicht (Version erhöht, Release) und auf dem MacBook Pro eingeschaltet; im echten Fenster steht eine Zeile „The Wild“.

## Definition of Done

- Tests grün (neue node-Tests in `tests/test_herdr_app_anzeige_1264.py`, zuerst rot), Komplettlauf grün.
- Im echten Fenster auf dem MacBook Pro angesehen, Ergebnis im Issue.

## Test Plan

- Unit (node, Muster `test_herdr_app_cockpit_1229.py`): AC-1 bis AC-3 mit erfundenen Namen; AC-4 mit `issueRepos` und zwei frei benannten Repos.
- UI-Beleg: `herdr-app shot` auf dem MacBook Pro nach dem Einschalten (AC-5).
