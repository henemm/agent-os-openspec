# Mini-Spec: Leitstand-Rolle mit Start per Plus und Befehlssuche (#1208)

Teil von #1190 (Weg B). Ein „Leitstand“ ist eine Claude-Sitzung je Projekt, die steuert statt baut:
sie liest, legt Issues an und kommentiert, startet, schreibt an und beendet Sitzungen, ändert aber
keine Dateien und tippt nie Freigabewörter (`approved`, `go`, `override`).

## Bausteine (Wie, Tech-Lead-Entscheidung)

1. **Rolle** `core/agents/leitstand.md` (Quelle, wie die übrigen Agenten): Werkzeuge ohne `Edit`,
   `Write`, `NotebookEdit`; Shell bleibt (führen statt erzwingen, #1156, keine neue Sperre laut PO
   17.12.). Anweisung: Ortsregel `sitzung-starten.sh --ort`, nie Freigabewörter tippen, beim Start
   eigene Labels setzen (`hc label $HC_TERMINAL_ID openspec.rolle=leitstand openspec.projekt=<repo>`).
2. **Start ohne Plugin-Namensraum:** Geprüft am 18.12.: `claude --agent agent-os-openspec:<name>`
   findet Plugin-Agenten nicht; `claude --agents <json> --agent leitstand` wirkt und entzieht
   `Write` nachweislich. Deshalb wird die Rolle als Agent-JSON mitgegeben.
3. **Herdr-Vorlage** `~/.config/herdr-core/templates/leitstand.md` (Frontmatter `name`,
   `description`, `command`) und Agent-JSON `~/.config/herdr-core/leitstand-agent.json`, beide
   aus `core/agents/leitstand.md` erzeugt durch ein Installationsskript `scripts/herdr_app_leitstand.py`
   (läuft auf dem Rechner, auf dem Leitstände laufen, und auf dem Rechner mit App-Fenster).
4. **Mod** `core/herdr-app/openspec-leitstand/` (`mod.json` mit `palette`-Eintrag „Neuer Leitstand“,
   `leitstand.js` mit reinen Funktionen, `main.js` für die Projektauswahl). Projektliste =
   Vereinigung der `ordner`-Schlüssel aus `rechner.json` (Ort aus `installation.json`, gelesen per
   `readTextFile(pfad, {on})` wie `lagebild.js`). Leitstand-Rechner = nicht-mobiler Rechner mit
   Ordner fürs Projekt (heute iMac); Herdr-Maschinenname aus `installation.json`, sonst `ssh`-Feld.
5. **Start:** `space.new` mit Name `Leitstand <repo>`, `machine`, `folder` aus `ordner`,
   `argv = ["claude", "--agents", <Rollen-JSON>, "--agent", "leitstand"]`, Auftrag mit Repo-Name.
   Gibt es schon einen Bereich `Leitstand <repo>`: kein zweiter, sondern `space.select` dorthin.
6. **„+“ neben „Projekte“:** Nach dem Merge von #1207 (Meldung von t1j) ruft der Knopf in
   `core/herdr-app/openspec-projekte` dieselbe Funktion aus `leitstand.js` auf. Bis dahin gilt die
   Befehlssuche als Startweg; der Knopf kommt im selben Workflow nach, nicht in einem neuen Issue.

## Acceptance Criteria

- **AC-1:** Given `rechner.json` mit iMac (nicht mobil, Ordner für `agent-os-openspec`) und MacBook Air (mobil) / When die Projektliste gebildet wird / Then enthält sie jedes Projekt genau einmal, alphabetisch, und als Ort für `agent-os-openspec` den iMac mit dessen Ordner; ein Projekt nur auf mobilen Rechnern erscheint nicht (kein Ort).
- **AC-2:** Given kein Bereich `Leitstand agent-os-openspec` / When der PO in der Befehlssuche „Neuer Leitstand“ wählt und das Projekt anklickt / Then startet genau ein neuer Bereich `Leitstand agent-os-openspec` auf dem iMac im Projektordner mit `claude --agents … --agent leitstand`.
- **AC-3:** Given ein Bereich `Leitstand agent-os-openspec` läuft schon / When derselbe Start erneut ausgelöst wird / Then entsteht kein zweiter Bereich; die App springt zum vorhandenen (`space.select`).
- **AC-4:** Given eine laufende Leitstand-Sitzung / When sie eine Datei mit Write oder Edit anlegen bzw. ändern soll / Then steht ihr das Werkzeug nicht zur Verfügung und die Datei bleibt unverändert (Beleg aus einem echten Lauf mit der erzeugten Agent-JSON).
- **AC-5:** Given das Installationsskript lief / When `hc templates` aufgerufen wird / Then ist die Vorlage `leitstand` gelistet, und ihr `command` startet dieselbe Rolle wie der Knopf (gleiche Agent-JSON aus `core/agents/leitstand.md`).
- **AC-6:** Given die Rollenbeschreibung `core/agents/leitstand.md` / When sie gelesen wird / Then nennt sie Ortsregel, Labels `openspec.rolle=leitstand` und `openspec.projekt=<repo>`, das Verbot von Freigabewörtern und Datei-Änderungen, und ihre Werkzeugliste enthält weder Edit noch Write noch NotebookEdit.
- **AC-7:** Given #1207 ist ausgeliefert / When der PO auf „+“ neben „Projekte“ klickt / Then öffnet sich dieselbe Projektauswahl wie in AC-2 und es gelten AC-2 und AC-3.
- **AC-8:** Given `rechner.json` fehlt oder ist unlesbar / When die Projektauswahl geöffnet wird / Then zeigt sie einen Hinweis in Alltagssprache statt einer leeren Liste und startet nichts.

## Scope

Neu: `core/agents/leitstand.md`, `core/herdr-app/openspec-leitstand/` (`mod.json`, `leitstand.js`,
`main.js`), `scripts/herdr_app_leitstand.py`, Test `tests/test_herdr_app_leitstand_1208.py`.
Geändert: nach #1207 `core/herdr-app/openspec-projekte` (nur „+“-Knopf), `docs/bedienung.md`,
CHANGELOG, Version. Nicht im Scope: Statusanzeigen des Leitstands, mehrere Leitstände je Projekt.

## Test Plan

- Modul-Test (Node) der reinen Funktionen in `leitstand.js`: Projektliste und Ort (AC-1, AC-8),
  Doppelstart-Erkennung (AC-3), Startbefehl mit Name, Ordner, Maschine, Argumenten (AC-2).
- Installationstest in temporärem `HOME`/`HERDR_APP_HOME`: Vorlage, Agent-JSON, Mod-Dateien (AC-5).
- Rollen-Test: Werkzeugliste und Pflichtinhalte von `core/agents/leitstand.md` (AC-6).
- Echter Lauf `claude --agents <erzeugte JSON> --agent leitstand -p` mit Schreibversuch (AC-4).
- Knopf-Lauf in der App (AC-2, AC-3, AC-7) nur nach PO-Wort am MacBook, sonst auf dem iMac per
  `herdr-app do` mit sofortigem Aufräumen.

## Definition of Done

- Alle AC belegt, Tests grün, Beleg-Lauf AC-4 als Issue-Kommentar.
- Vorlage und Mod auf iMac bzw. MacBook installiert, Bedienung in `docs/bedienung.md` beschrieben.
- „+“-Knopf nach Merge von #1207 eingebaut; Ergebnis als Kommentar in #1190.

## Was darf sich nicht ändern

- Ticket-Spalte (`openspec-tickets`), „Braucht dich“ und deren Installationsskripte bleiben unverändert.
- Keine neue Hook-Sperre; bestehende Gates unverändert.
- Bestehende Herdr-Vorlagen des Benutzers werden nicht überschrieben (nur `leitstand.md`).

## Manuelle Test-Schritte

Keine für den PO. Beleg automatisiert: Modul-Tests der reinen Funktionen (Projektliste, Ort,
Doppelstart-Erkennung, Startbefehl), Installationstest in temporärem `HOME`, ein echter
`claude --agents … --agent leitstand -p`-Lauf für AC-4, Knopf-Lauf erst mit PO-Wort am MacBook.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_herdr_app_leitstand_1208.py`: AC-1, AC-3 (Funktion), AC-5, AC-6, AC-8 über Node-Aufruf der reinen Funktionen und Installation in temporärem `HERDR_APP_HOME`/`HOME`
- [ ] Beleg-Lauf AC-4 im Issue
