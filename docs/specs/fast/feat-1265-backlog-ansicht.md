# Mini-Spec: feat-1265-backlog-ansicht (Issue #1265)

Das Cockpit der Herdr-App bekommt eine vierte Ansicht „Backlog“ (⌘4): alle offenen Issues aller
Projekte als aufklappbare Gliederung Projekt → Epics (Unter-Epics eingerückt) → Issues, je Projekt
eine Gruppe „Ohne Epic“, oben eine Auswertung (Priorität, Art, Alter, Stand), jede Zahl ein Filter,
rechts der Inhalt des gewählten Issues (Kontextleiste aus #1261). Gewählt vom PO: Entwurf A
(„Gliederung“), Bilder und Wortlaut im Issue-Kommentar „Entwurf Backlog-Ansicht“ (Quelle:
Zweig `worktree-issue-1265`, `docs/artifacts/backlog-ansicht-1265/`).

## Scope

- In: nur ansehen, auswerten, filtern, Issue lesen. Reine Logik in neuer Datei
  `core/herdr-app/openspec-cockpit/backlog.js`; Zeichnen, Laden, Tasten in `main.js`;
  Installation (`scripts/herdr_app_cockpit.py`: Datei in `DATEIEN`); Tests; CHANGELOG, Version.
- Out (nicht bauen): Verschieben, Reihenfolge ändern, Epic zuordnen, Ziehen, Rückgängig, die
  zugehörigen Texte und Meldungen (#1266); #1278, #1282; Entwurf B (Tafel);
  Umbau von `vorhabenVon` im bestehenden Cockpit (vergleicht weiter nur Nummern).
- Nebenwirkungen: keine neue Berechtigung, keine neue Abhängigkeit; neuer Schlüssel im geteilten
  Zustand `openspec.leitstand`: `ansicht` kennt zusätzlich `"backlog"` (alte Werte bleiben gültig).

## Was ändert sich

- **Umschalter:** vierte Ansicht „Backlog“ ⌘4 hinter „Klassisch“; die Tasten und `befehl()`
  folgen dem bestehenden Muster der drei Ansichten.
- **Laden (`backlog.js`):** eine GraphQL-Abfrage über `repositoryOwner(login:"henemm")`: je Repo
  `issues(states: OPEN, first: 100)` mit `number title createdAt labels(first: 10) parent{number repository{name}}`
  `subIssues(first:1){totalCount}` und `pageInfo`. Läuft im Hintergrund, alle 5 Minuten und beim
  Einschalten der Ansicht; der letzte Stand steht sofort da. Hat ein Repo mehr als 100 offene Issues,
  steht dort „<Projekt>: 100 von 119 Issues geladen. Die Zahlen sind unvollständig.“ mit Knopf
  „Rest laden“ (lädt die nächste Seite dieses Repos nach); es wird nie still abgeschnitten.
- **Gliederung (`gliedern`):** Epic = Label `epic` **oder** hat Unter-Issues. Ein Issue steht
  genau einmal: unter seinem übergeordneten Epic (auch aus einem anderen Repo, dann mit
  Herkunft „henemm-infra#771“), sonst unter „Ohne Epic“ seines Projekts. Unter-Epics stehen
  unter ihrem Epic. Ein übergeordnetes Epic, das nicht geladen ist, zählt als „Ohne Epic“.
  Projektgruppen wie im Cockpit (`gruppe`, Anzeigename aus #1264). Jedes Epic zeigt
  „3 von 7“ (erledigt nicht mitgezählt, wenn nur offene geladen sind: Zähler aus
  `subIssuesSummary`), jede Gruppe „13 offen“.
- **Einordnung je Issue (Regeln, kein Modell):** Priorität: `priority:critical|high` → hoch,
  `priority:medium` → mittel, `priority:low` → niedrig, sonst „ohne“. Art: `bug`/`type:bug` → Fehler,
  `enhancement`/`type:feature` → Neues, sonst Sonstiges. Alter: bis 30 Tage, bis 90, älter.
  Stand (Vorrang von oben): braucht dich (Frage im Entscheidungsstapel mit Repo und Nummer),
  läuft (Sitzung `working` mit Repo und Nummer), zurückgestellt (`status:deferred`), sonst frei.
  Verglichen wird immer **Repo + Nummer**, nie die Nummer allein.
- **Auswertung:** vier Verteilungen oben (Priorität, Art, Alter, Stand) für die gewählte
  Menge („Alle Projekte“ oder ein Projekt); jede Zahl ist ein Filter, mehrere Filter verbinden
  sich (UND), „Filter aufheben“ löscht alle. Mit Filter nur Treffer, aufgeklappt, Kopfzeile
  „9 von 27 Issues“; ohne Treffer „Kein Issue passt dazu.“ Zahlen der Epics/Projekte zeigen
  „3 von 7“ (Treffer von gesamt).
- **Rechts:** Klick auf ein Issue zeigt die Kontextleiste (`kontext()`, ISSUE_ABFRAGE,
  Bilder) für genau dieses Issue (Repo + Nummer); „Auf GitHub öffnen“.
- **Fehler:** ohne GitHub-Verbindung bleibt der letzte Stand sichtbar mit
  „GitHub ist nicht erreichbar. Stand von 08:40 Uhr.“ und Knopf „Neu laden“; ohne Stand
  „GitHub ist nicht erreichbar.“ Projekt ohne offene Issues: Zeile „nichts offen“.
- **Texte** wörtlich aus dem Entwurf-Kommentar: „Backlog“, „Alle Projekte“, „offen“, „ohne Epic“ /
  „Ohne Epic“, „Priorität“ (hoch, mittel, niedrig, ohne), „Art“ (Fehler, Neues, Sonstiges),
  „Alter“ (bis 30 Tage, bis 90, älter), „Stand“ (braucht dich, läuft, frei, zurückgestellt),
  „Alles zuklappen“ / „Alles aufklappen“, „13 offen“, „3 von 7“, „9 von 27 Issues“, „Filter aufheben“,
  „nichts offen“, „Worum es geht“, „Fertig, wenn“, „Epic“, „Auf GitHub öffnen“, die Lade- und
  Fehlermeldungen oben. Die Sätze zu Verschieben/Zuordnen („Was oben steht, kommt als Nächstes
  dran.“ u. a.) kommen erst mit #1266.

## Acceptance Criteria

- **AC-1:** `backlog.js` gliedert geladene Issues so, dass jedes offene Issue genau einmal vorkommt
  (unter seinem Epic oder „Ohne Epic“ seines Projekts); Unter-Epics stehen unter ihrem Epic; Epic ist
  Label `epic` oder Issue mit Unter-Issues; ein Kind unter einem Epic eines anderen Repos steht einmal,
  beim Epic, mit Herkunft.
- **AC-2:** Priorität, Art, Alter und Stand werden nach den Regeln oben bestimmt (Test mit
  Grenzfällen: `priority:critical`, kein Label, `bug` und `type:bug`, genau 30/90 Tage,
  zurückgestellt, Sitzung und Frage mit gleicher Nummer in anderem Repo gelten **nicht**).
- **AC-3:** Die Auswertung zählt je Verteilung die Issues der gewählten Menge, die Summe jeder
  Verteilung ist gleich der Zahl der Issues; Filter verbinden sich per UND und liefern die Treffer
  samt „x von y“ je Epic und Projekt.
- **AC-4:** Hat ein Repo mehr als 100 offene Issues, meldet das Modell „n von m geladen“ mit
  Rest-Laden-Möglichkeit; `ausGithub` liefert bei kaputter Antwort `null` (nie Teilmengen ohne Hinweis).
- **AC-5:** Im Cockpit gibt es die vierte Ansicht „Backlog“ ⌘4; der Umschalter zeigt sie, ein
  gespeicherter unbekannter Wert fällt weiter auf „cockpit“ zurück, die drei alten Ansichten sind
  unverändert (bestehende Cockpit-Tests bleiben grün).
- **AC-6:** Die Ansicht zeigt Gliederung, Auswertung, Filter und rechts die Kontextleiste des
  gewählten Issues; Fehler- und Leerfälle (kein GitHub, leeres Projekt, über 100 Issues) zeigen die
  Meldungen aus dem Entwurf wörtlich.
- **AC-7:** Nachweis: Zahlen je Projekt stimmen mit GitHub überein (offen insgesamt gleich
  `gh issue list`), Ansicht hell und dunkel in der eigenen Vorschau angesehen; den Blick im
  echten Fenster des PO erbringt der Leitstand (macbook-pro/t9s), nicht diese Sitzung.

## Dateien

`core/herdr-app/openspec-cockpit/backlog.js` (neu), `main.js`, `scripts/herdr_app_cockpit.py`,
`tests/test_backlog_ansicht_1265.py` (neu), `CHANGELOG.md`, `.claude-plugin/plugin.json`
(Version erst kurz vor der Auslieferung gegen den Hauptstand wählen; #1178 und #1283 liefern ebenfalls aus).

## Test Plan

- Unit (node über pytest, wie `test_herdr_app_cockpit_1229.py`): `gliedern`, Einordnung, Auswertung,
  Filter, Laden/„Rest laden“, Antwort-Parser; zuerst rot (Datei `backlog.js` fehlt), dann grün.
- Bestehende Cockpit-/Leitstand-Tests laufen unverändert grün (Umschalter, Zustand).
- Sicht: Ansicht mit erfundenen Daten hell und dunkel rendern und ansehen; Zahlen gegen
  `gh issue list` je Repo prüfen. Echtes Fenster: durch den Leitstand (siehe AC-7).

## Definition of Done

- Alle AC grün, Unit- und Cockpit-Tests grün, Version und CHANGELOG im selben PR,
  Veröffentlichung, Ergebnis per `hc send macbook-pro/t9s`, Issue #1265 erst nach der Prüfung im
  echten Fenster geschlossen (offener Punkt beim Leitstand).
