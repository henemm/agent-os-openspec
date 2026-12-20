# Mini-Spec: cockpit-epics-1282 (Issue #1282), Teil 1: Übersicht

Der PO hat im Issue #1282 gewählt: Übersicht **Entwurf A**, rechte Ansicht **Rechts 1**.
Der Umfang liegt über der Grenze je Änderung und ist geteilt: **dieses Issue baut Teil 1
(Übersicht, Balken, Wort „Epic“, Legende)**. Teil 2 (rechte Ansicht nach Rechts 1: Epic-Karten,
ein Satz je Sitzung statt Terminalbox, Ziel aus der Zusammenfassung) ist **#1314** und baut auf
Teil 1 auf. **Die rechte Ansicht („Alle Schritte“, Terminal-Box) kommt erst mit #1314**; bis
dahin bleibt sie unverändert und funktioniert weiter. Auch Punkt 5 des Entwurfs (links
entfallen „Läuft gerade“ und „Als Nächstes“, wenn rechts offen ist) gehört zu #1314. Texte stehen wörtlich im Entwurfskommentar von #1282 (16:37 UTC) und
in der Wahl „A“ (16:46 UTC); sie werden hier nicht neu erfunden.

## Scope

- In: `modell.js` (Epic-Zeilen mit Unter-Epics, Sichtbarkeitsregel, Zählung, Kachel-Text),
  `main.js` (Übersichtszeile, Spaltenköpfe, Kachel, Legende, Projektliste der Ansicht
  „Entscheidungen“), Tests, `docs/bedienung.md`, CHANGELOG, Version.
- Out: rechte Ansicht `details()` (Teil 2 = #1314, Terminal-Box und „Alle Schritte“ bleiben bis dahin; nur das Wort „Epic“ ersetzt dort „Vorhaben“), Entfallen von „Läuft gerade“/„Als Nächstes“ bei offener Schublade (#1314), Backlog (#1265/#1290),
  #1297, #1266, #1262. `balken.js` wird nur benutzt, nicht geändert.

## Was ändert sich

- **Wort „Epic“** statt „Vorhaben“ überall in der Oberfläche, auch in der rechten Ansicht (Spalte, Kachel, „Kein Epic offen“, Zwischenüberschriften rechts).
- **Epic-Zeilen unter dem Projekt (Entwurf A):** Das Projekt ist die Überschrift; darunter je
  Epic eine Zeile mit Titel, „<f> von <g> fertig“ (ohne Teile „noch keine Teile“), Balken,
  und dort die Frage, die laufende Arbeit und der nächste Schritt dieses Epics.
  Unter-Epics stehen eingerückt direkt unter ihrem Epic (bisher in `ausGithub()` aussortiert,
  jetzt als `unter` erhalten) und zählen als Zeile.
- **Sichtbarkeit:** höchstens drei Epic-Zeilen je Projekt, aktive zuerst; ein Epic mit Frage
  oder laufender Arbeit wird immer gezeigt (auch über drei). Rest: „+ 1 weiteres Epic“ /
  „+ <n> weitere Epics“, Klick zeigt alle, danach „weniger zeigen“. Projekte ohne Frage und ohne
  Arbeit stehen auf einer Zeile: „ruht · <n> Epics, keines in Arbeit“ / „ruht · 1 Epic, nicht in
  Arbeit“ / „… · kein Epic offen“, rechts „heute <n> fertig“; ihre Epics erscheinen nach Klick
  auf den Pfeil.
- **Ohne Epic:** Fragen und laufende Sitzungen ohne Epic stehen unter dem Projekt in einer
  Zeile „Ohne Epic“ ohne Balken.
- **Balken:** immer `balken()` aus `balken.js`, durchgehend, gestreift = in Arbeit; beim
  Darüberfahren Klartext „4 fertig, 1 in Arbeit, 5 offen, davon wartet 1 auf dich“ plus
  „grün = fertig · gestreift = in Arbeit · grau = offen“; alles fertig: „12 fertig. Das Epic
  selbst ist noch offen.“ „Wartet auf dich“ ist kein eigenes Stück, zählt als offen und steht
  im Klartext. Zählung wie Backlog (`fortschritt()`: Unter-Epics über ihre Blätter), damit
  Cockpit und Backlog dieselbe Zahl zeigen.
- **Kachel:** „<n>“ „von <g> fertig“, darunter „in <e> offenen Epics“.
- **Spaltenköpfe:** „Projekt und Epics“, „Braucht dich“, „Läuft gerade“, „Als Nächstes“.
- **Legende** unten im Cockpit: „fertig“, „in Arbeit“, „offen“ (dauerhaft).
- **Entscheidungen, Projektliste links:** „<n> Epics“ statt Ring und „3/8“.

## Was darf sich nicht ändern

- Fragen, Läuft-Anzeige, „Heute fertig“, Filter über die Kacheln und Tastenkürzel bleiben.
- Die rechte Ansicht bleibt in diesem Teil wie sie ist (außer dem Wort „Epic“) und funktioniert weiter; sie kommt erst mit #1314.
- Keine neuen Abhängigkeiten, keine GitHub-Abfrage mehr als bisher.

## Acceptance Criteria

- **AC-1:** In der Übersicht und der Kachel kommt das Wort „Vorhaben“ nicht mehr vor, überall steht „Epic“ bzw. „Epics“ mit den Texten aus dem Entwurfskommentar.
- **AC-2:** `cockpit()` liefert je Projekt eine Liste `epics` mit Titel, fertig/in Arbeit/gesamt (Unter-Epics über Blätter gezählt, gleiche Zahl wie `fortschritt()` im Backlog); Unter-Epics bleiben aus `ausGithub()` erhalten und stehen direkt unter ihrem Epic.
- **AC-3:** Sichtbar sind höchstens drei Epic-Zeilen, aktive zuerst, jedes Epic mit Frage oder laufender Arbeit immer; der Rest steht hinter „+ n weitere Epics“ und lässt sich aufklappen und wieder zuklappen.
- **AC-4:** Ein ruhendes Projekt (nichts läuft, nichts wartet) zeigt genau eine Zeile mit „ruht · …“ nach den Texten des Entwurfs; seine Epics erscheinen nach Klick auf den Pfeil.
- **AC-5:** Fragen und Sitzungen ohne Epic stehen in einer Zeile „Ohne Epic“ ohne Balken; keine Frage und keine laufende Sitzung geht in der Übersicht verloren.
- **AC-6:** Jeder Balken kommt aus `balken()`; der Hilfetext nennt die Zahlen im Klartext („x fertig, y in Arbeit, z offen, davon wartet w auf dich“), die Legende steht dauerhaft unten, Farbe ist nie die einzige Auskunft.
- **AC-7:** Die Kachel zeigt „<n> von <g> fertig“ / „in <e> offenen Epics“ mit denselben Zahlen wie die Epic-Zeilen; die Projektliste in „Entscheidungen“ zeigt „<n> Epics“.
- **AC-8:** Vor der Auslieferung wird das Ergebnis im echten Herdr-Fenster auf dem iMac mit erfundenen Daten angesehen, hell und dunkel (Übersicht, ruhendes Projekt, Projekt mit mehr als drei Epics, rechte Ansicht noch alt und benutzbar); der Nachweis liegt im Issue. Auf dem MacBook Pro wird dafür kein Fenster geöffnet, den Fensternachweis organisiert die Leitstand-Sitzung auf dem iMac. Was ohne Klick im Fenster nicht prüfbar ist (Aufklappen, Darüberfahren/Tooltip), wird im Nachweis offen genannt.

## Test Plan

- Neue Datei `tests/test_herdr_app_cockpit_1282.py` nach dem Muster von `test_herdr_app_cockpit_1300.py` (node-Läufe über `js`, nur erfundene Daten): `ausGithub` behält Unter-Epics; `cockpit()` liefert `epics` mit richtigen Zahlen (gleich `fortschritt()`), Sichtbarkeitsregel (3, aktive zuerst, Frage/Arbeit immer), „Ohne Epic“, ruhende Projektzeile, Kachel-Text; Wort „Vorhaben“ kommt in `main.js` nicht mehr vor.
- Zuerst rot (TDD), dann grün; dazu Lauf von `test_herdr_app_cockpit_1229.py` und `_1300.py`.
- Durchlauf im Cockpit-Fenster mit erfundenen Daten (AC-8) durch die Leitstand-Sitzung auf dem iMac.

## Definition of Done

- Alle Acceptance Criteria erfüllt, Tests grün, Durchlauf belegt, `docs/bedienung.md`, CHANGELOG und Version angepasst, Teil 2 ist #1314, Issue #1282 erst nach Teil 2 geschlossen.
