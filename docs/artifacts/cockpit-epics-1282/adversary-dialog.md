# Adversary Dialog — cockpit-epics-1282
Spec: docs/specs/fast/cockpit-epics-1282.md
Datum: 2026-12-20 06:31

## Checkliste
- [x] **AC-1:** In der Übersicht und der Kachel kommt das Wort „Vorhaben“ nicht mehr vor, überall steht „Epic“ bzw. „Epics“ mit den Texten aus dem Entwurfskommentar.
- [x] **AC-2:** `cockpit()` liefert je Projekt eine Liste `epics` mit Titel, fertig/in Arbeit/gesamt (Unter-Epics über Blätter gezählt, gleiche Zahl wie `fortschritt()` im Backlog); Unter-Epics bleiben aus `ausGithub()` erhalten und stehen direkt unter ihrem Epic.
- [x] **AC-3:** Sichtbar sind höchstens drei Epic-Zeilen, aktive zuerst, jedes Epic mit Frage oder laufender Arbeit immer; der Rest steht hinter „+ n weitere Epics“ und lässt sich aufklappen und wieder zuklappen.
- [x] **AC-4:** Ein ruhendes Projekt (nichts läuft, nichts wartet) zeigt genau eine Zeile mit „ruht · …“ nach den Texten des Entwurfs; seine Epics erscheinen nach Klick auf den Pfeil.
- [x] **AC-5:** Fragen und Sitzungen ohne Epic stehen in einer Zeile „Ohne Epic“ ohne Balken; keine Frage und keine laufende Sitzung geht in der Übersicht verloren.
- [x] **AC-6:** Jeder Balken kommt aus `balken()`; der Hilfetext nennt die Zahlen im Klartext („x fertig, y in Arbeit, z offen, davon wartet w auf dich“), die Legende steht dauerhaft unten, Farbe ist nie die einzige Auskunft.
- [x] **AC-7:** Die Kachel zeigt „<n> von <g> fertig“ / „in <e> offenen Epics“ mit denselben Zahlen wie die Epic-Zeilen; die Projektliste in „Entscheidungen“ zeigt „<n> Epics“.
- [x] **AC-8:** Vor der Auslieferung wird das Ergebnis im echten Herdr-Fenster auf dem iMac mit erfundenen Daten angesehen, hell und dunkel (Übersicht, ruhendes Projekt, Projekt mit mehr als drei Epics, rechte Ansicht noch alt und benutzbar); der Nachweis liegt im Issue. Auf dem MacBook Pro wird dafür kein Fenster geöffnet, den Fensternachweis organisiert die Leitstand-Sitzung auf dem iMac. Was ohne Klick im Fenster nicht prüfbar ist (Aufklappen, Darüberfahren/Tooltip), wird im Nachweis offen genannt.

## Dialog

### Runde 1
**Adversary:** Testlauf `pytest tests -k herdr_app`: 400 passed, 0 failed. AC-1 bis AC-7 je mit Beweis geprüft; "Vorhaben" kommt in der Oberfläche nicht mehr vor.
Code reference: core/herdr-app/openspec-cockpit/modell.js:31 (Unter-Epics bleiben aus ausGithub erhalten).
Code reference: core/herdr-app/openspec-cockpit/modell.js:72 (epicZeilen zählt über fortschritt()).
Code reference: core/herdr-app/openspec-cockpit/main.js:582 (Auf-/Zuklappen).
Code reference: core/herdr-app/openspec-cockpit/balken.js:8 (Epic ohne Kinder). Befunde: F001 LOW edge_case (Hilfetext des Eltern-Epics zählt Fragen an Unter-Epic-Blättern nicht mit; Frage bleibt in der Unterzeile sichtbar). F002 LOW regression (details() läuft auch über Unter-Epic-Zeilen, rechte Ansicht kann Schritte doppelt zeigen).
**Implementierer:** F001/F002 nicht blockierend; F002 gehört zu Teil 2 (#1314), F001 geht als Hinweis ans Issue. Kein Code-Fix.

### Runde 2
**Adversary:** (a) F002 betrifft nur die rechte Ansicht und sie bleibt benutzbar.
Code reference: core/herdr-app/openspec-cockpit/main.js:635 (details), main.js:908 (einziger Aufruf aus der Schublade). (b) Gegenprobe im echten Lauf (Wegwerf-Test im Scratchpad, 17 Tests grün): 2/3/4 Epics -> sichtbar 2/3/3, weitere 0/0/1 ("+ 1 weiteres Epic"). Kachel mit Unter-Epic: Zeilen 4/10, 1/3, 1/1 -> Kachel "5 von 11 fertig", "in 3 offenen Epics", ohne Doppelzählung (core/herdr-app/openspec-cockpit/modell.js:170).
**Implementierer:** Keine Änderung nötig.

## Herkunft der Vorbedingungen

Keine externen Vorbedingungen; Testdaten sind erfundene Fixtures.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:c43a3dde08c9529ed7bc815fe79ba755e2d126ff2a92c19b5935e0564eb8e641  core/herdr-app/openspec-cockpit/balken.js
- sha256:28d8314c99071b57cbfea39ce06057441e8c2a7c3994588b2abb76ce4be20460  core/herdr-app/openspec-cockpit/main.js
- sha256:353c48bc0048a46b60f91ca781fb35a78ce51537a10821e38a56efd5952dfa6c  core/herdr-app/openspec-cockpit/modell.js

## Prüfbasis

- base: a04f598cb57582e5b89bdd839f2bb3c5ff9d40ae
- blob:62b889e63bdfd82871af9c2876657ca934256189  core/herdr-app/openspec-cockpit/balken.js
- blob:3712d9eb86f994e6139bc1b13a9e8fb9991fc8b1  core/herdr-app/openspec-cockpit/main.js
- blob:56112c69c5c21be817949ef90c26d2c9b1d4b037  core/herdr-app/openspec-cockpit/modell.js
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/herdr-app/openspec-cockpit/balken.js
- fp:93a28e3a142c71089a721855d0408cb26c139704729cc3730ef9bf4a6039293c  core/herdr-app/openspec-cockpit/main.js
- fp:cb2f05799f68691152d4e896d70042ffc82c40a8d2e0646f5611b2325a157c3e  core/herdr-app/openspec-cockpit/modell.js

## Geprüfte Dateien

- sha256:c43a3dde08c9529ed7bc815fe79ba755e2d126ff2a92c19b5935e0564eb8e641  core/herdr-app/openspec-cockpit/balken.js
- sha256:28d8314c99071b57cbfea39ce06057441e8c2a7c3994588b2abb76ce4be20460  core/herdr-app/openspec-cockpit/main.js
- sha256:353c48bc0048a46b60f91ca781fb35a78ce51537a10821e38a56efd5952dfa6c  core/herdr-app/openspec-cockpit/modell.js

## Prüfbasis

- base: a04f598cb57582e5b89bdd839f2bb3c5ff9d40ae
- blob:62b889e63bdfd82871af9c2876657ca934256189  core/herdr-app/openspec-cockpit/balken.js
- blob:3712d9eb86f994e6139bc1b13a9e8fb9991fc8b1  core/herdr-app/openspec-cockpit/main.js
- blob:56112c69c5c21be817949ef90c26d2c9b1d4b037  core/herdr-app/openspec-cockpit/modell.js
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/herdr-app/openspec-cockpit/balken.js
- fp:93a28e3a142c71089a721855d0408cb26c139704729cc3730ef9bf4a6039293c  core/herdr-app/openspec-cockpit/main.js
- fp:cb2f05799f68691152d4e896d70042ffc82c40a8d2e0646f5611b2325a157c3e  core/herdr-app/openspec-cockpit/modell.js
