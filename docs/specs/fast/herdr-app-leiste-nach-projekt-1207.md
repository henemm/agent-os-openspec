# Mini-Spec: Seitenleiste der Herdr-App nach Projekt → Epic → Sitzung (#1207)

Teil von Epic #1190 (Weg B, PO 18.12.2026). Baut auf der Ticket-Spalte (#1117) und dem Lagebild (#1118) auf.

## Befund (belegt am 18.12.2026 auf dem MacBook Pro, Herdr-App)

- Die linke Leiste kommt aus dem Mod `sheet-side` (`layouts/main.json`: Blöcke `spaces` und `agents` in der Spalte `sidebar-lists`, je `{"mod":"sheet-side","props":{"part":…}}`). `agents.js` gruppiert nach Status oder nach Space, nie nach Projekt.
- `terminals()` liefert jede Sitzung aller verbundenen Rechner so wie `hc ls --json` (`address` mit Rechner-Vorsatz `<rechner>/t…`, `cwd`, `labels`); `agents()` liefert Status, `since`, `pane`, `space_name`. Klick-Vorbild: `run("pane.focus", {pane})`, für fremde Rechner `run("terminal.peek", {terminal})`.
- `~/.openspec/dirigent/rechner.json` liegt nur auf dem Server; je Rechner `ordner: {<projekt>: <pfad>}` (z. B. `projekt_b` → `~/Developer/projekt-b`). Gelesen wird wie das Lagebild über den in `installation.json` vermerkten Dirigent-Rechner (`readTextFile(pfad, {on: rechner})`).
- Epic-Zuordnung und Fortschritt stehen im Lagebild (`lagebild.js`: `bezugVon`, `epicVon`, `vorhaben[].zeilen[]` mit `zustand`).

## Lösung

1. Neuer Mod `core/herdr-app/openspec-projekte/` (`mod.json`, `modell.js` ohne App-Zugriff, `main.js` zeichnet). `lagebild.js` wird aus `openspec-tickets` wiederverwendet (beim Einrichten mitkopiert, nicht dupliziert gepflegt).
2. **Projekt je Sitzung, regelbasiert:** (a) Label `openspec.projekt=<repo>` hat Vorrang; (b) sonst der längste passende Ordner aus `rechner.json` des Rechners der Sitzung; (c) sonst aus `cwd`: Teil vor `/.claude/worktrees/`, sonst der Ordner unter `~/Developer/` bzw. `~/`; (d) sonst Gruppe „Ohne Projekt“.
3. **Aufbau je Projekt:** Projektkopf (Name, Zahl der Sitzungen). Erster Eintrag ist die Sitzung mit Label `openspec.rolle=leitstand`. Hat das Projekt Sitzungen aus **mehreren** Epics, steht je Epic eine Zwischenzeile „Epic #N · x/y“ (x = fertige, y = alle Teile laut Lagebild), darunter dessen Sitzungen, dann „Ohne Epic“. Bei höchstens einem Epic keine Zwischenzeilen. Innerhalb: Wartendes zuerst (blocked > done > working > idle), dann nach Startzeit.
4. **Sitzungszeile** wie in `sheet-side`: Statuszeichen, Titel, rechts klein und gedimmt der Rechner (Vorsatz der Adresse, für diesen Rechner „hier“). Klick holt die Sitzung nach vorn.
5. **Kopfzeile „Projekte“** mit freiem Platz rechts (fester Platzhalter-Bereich, 24 px) für den „+“-Knopf, den #1208 nach dem Merge einbaut.
6. **Einrichten:** `scripts/herdr_app_projekte.py einrichten|entfernen|status` (Muster `herdr_app_braucht_dich.py`): leitet `layouts/projekte.json` (Titel „Projekte“) aus `openspec.json`, sonst `main.json` ab und ersetzt dort die beiden Blöcke `spaces` und `agents` durch einen Block `openspec-projekte`; Kopf- und Fußzeile der Leiste bleiben. `herdr-app check` vor jedem Schreiben; Merker `installation.json` mit Dirigent-Ort.
7. Ohne `rechner.json` oder Lagebild (nicht erreichbar, kaputt): Leiste arbeitet mit Regel (c) weiter, Epic-Zwischenzeilen entfallen, kein Absturz, keine Fehlermeldung in der Zeile.

Verworfen: Weg A (eigener Space „Leitstand · Projekt“ mit Mod-Pane, PO 18.12. zugunsten B); Epic-Zuordnung per GitHub-Abfrage (Lagebild reicht und ist schon da).

## Absprache mit #1208

Platz für den „+“-Knopf (Punkt 5), Labels wie oben. Merge-Meldung per `hc send t1n "…"` an die Nachfolgerin von #1208 (nicht an t1k).

## Scope

- **Affected Files:** `core/herdr-app/openspec-projekte/{mod.json,modell.js,main.js}` (neu), `scripts/herdr_app_projekte.py` (neu), `docs/bedienung.md`; Tests `tests/test_herdr_app_projekte_1207.py`
- **Estimated Changes:** ~280 LoC App-Code (Modell ~110, Zeichnen ~120, Einrichten ~50); leicht über der 250er-Grenze, weil der Mod ohne Einrichtung nicht nutzbar ist.

## Acceptance Criteria

- **AC-1:** Given Sitzungen auf zwei Rechnern im selben Repo (eine im Haupt-Ordner, eine im Worktree `…/.claude/worktrees/x`) / When die Leiste gezeichnet wird / Then stehen beide unter genau einem Projektkopf mit dem Repo-Namen, jede mit ihrem Rechner hinter dem Titel.
- **AC-2:** Given eine Sitzung mit Label `openspec.projekt=projekt-a` in einem fremden Ordner / When gruppiert wird / Then steht sie unter „projekt-a“; ein Ordner aus `rechner.json` (`projekt-b` → `projekt_b`) schlägt die Ableitung aus dem Ordnernamen.
- **AC-3:** Given eine Sitzung mit Label `openspec.rolle=leitstand` und weitere Sitzungen desselben Projekts, auch wartende / When gezeichnet wird / Then ist die Leitstand-Sitzung der erste Eintrag des Projekts.
- **AC-4:** Given ein Projekt mit Sitzungen aus zwei Epics laut Lagebild und eine ohne Epic / When gezeichnet wird / Then erscheinen „Epic #A · x/y“, „Epic #B · x/y“ mit ihren Sitzungen und danach „Ohne Epic“; bei nur einem Epic erscheinen keine Zwischenzeilen.
- **AC-5:** Given `rechner.json` oder Lagebild fehlt oder ist kaputt / When gezeichnet wird / Then gruppiert die Leiste allein nach Ordner, ohne Epic-Zeilen, ohne Fehler; eine Sitzung ohne erkennbares Projekt steht unter „Ohne Projekt“.
- **AC-6:** Given die Herdr-App auf dem MacBook Pro / When `herdr_app_projekte.py einrichten` läuft / Then meldet `herdr-app check` grün, das Layout „Projekte“ zeigt links die neue Liste mit Kopfzeile „Projekte“ samt freiem Platz rechts, Kopf- und Fußzeile von `sheet-side` bleiben; `entfernen` stellt das vorher gezeigte Layout wieder her.
- **AC-7:** Given echte Sitzungen auf mindestens zwei Rechnern / When die Leiste in der App gezeigt wird / Then belegen Bildschirmfotos hell und dunkel (`herdr-app shot`) die richtige Gruppierung; die Bilder kommen ins Issue.

## Was darf sich nicht ändern

- `sheet-side`, `layouts/main.json`, `openspec.json`, `braucht-dich.json` und deren Mods bleiben unverändert; das neue Layout ist ein zusätzliches.
- `openspec-tickets/lagebild.js` wird nur gelesen und kopiert, nicht geändert.
- Kein Schreiben in Sitzungen, kein Setzen von Labels (die setzen Starter bzw. #1208).

## Test Plan

- `tests/test_herdr_app_projekte_1207.py`: `modell.js` über `node` mit erfundenen Sitzungen, `rechner.json` und Lagebild (AC-1 bis AC-5, je ein Test, zuerst rot); Einrichten/Entfernen gegen einen Wegwerf-Ordner `HERDR_APP_HOME` mit Attrappe `herdr-app` (AC-6, Layout-Ableitung, Merker, Rückweg).
- Abnahme in der echten App auf dem MacBook Pro: `herdr-app check` und `herdr-app shot` hell und dunkel mit echten Sitzungen auf zwei Rechnern (AC-6, AC-7).

## Definition of Done

- Alle Tests grün (lokal `pytest -n 4`, CI grün), `herdr-app check` grün.
- Leiste auf dem MacBook Pro eingerichtet, Bildschirmfotos hell/dunkel im Issue #1207.
- `docs/bedienung.md` beschreibt Einrichten und Entfernen; CHANGELOG und Version erhöht.
- Merge-Meldung per `hc send t1n` an #1208.
