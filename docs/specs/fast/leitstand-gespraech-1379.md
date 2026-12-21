# Mini-Spec: Gespräch zum Thema beim Leitstand, Ablage und Verlauf (#1379)

Teil von #1374 (Schritt 2). Gestaltung Entwurf C (Entscheidung des PO in #1374). Umfang des vorbereiteten Spec-Inhalts lag über 250 Zeilen App-Code; deshalb geteilt (Regel aus #1379, 21.12.2026): **dieses Ticket baut die Ablage je Thema** (Verlauf, Rückfrage, geänderter Vorschlag, Entscheidung, Selbst-Schließen, Übergabe an eine Nachfolgerin), **#1394 zeigt sie im Cockpit** (Probe auf dem iMac, Ansicht über die ganze Fläche, Bilder neben dem Dialog, Eingabetaste, „Thema x von y“). Baut auf der Antwortdatei aus #1378 und `scripts/entscheidung.py` (#1297) auf.

## Acceptance Criteria
- **AC-1:** Given der Leitstand legt eine Frage mit `scripts/entscheidung.py ablegen --ticket <repo>#<nr> --thema "<Thema>" …` ab / When kein Thema mit diesem Schlüssel offen ist / Then entsteht `~/.openspec/themen/<schlüssel>/thema.json` (Ordner aus `OPENSPEC_THEMEN_DIR`, nur für den eigenen Benutzer lesbar) mit Ticket, Thema, Zustand `offen`, Möglichkeiten, Empfehlung samt Grund, Id der Grundlage und einem ersten Eintrag „Leitstand“; die Grundlage nennt den Themenordner (`thema_pfad`). Der Schlüssel entsteht aus Ticket und Thema (Repo, Nummer, Kurzform des Themas und ein Prüfwert über den genauen Thementext): zwei verschiedene Themen zum selben Ticket ergeben immer zwei Ablagen, auch bei gleicher Kurzform (lange Titel, Umlaute, Sonderzeichen); dasselbe Thema trifft dieselbe Ablage.
- **AC-2:** Given ein Zug des Leitstands, in dem `ablegen` lief oder dessen Eingabe mit der Marke `[Thema <schlüssel>]` beginnt / When der Leitstand anhält (Stop) / Then hängt `herdr_needs_you.py` seine **ganze letzte Antwort zeichengleich** als Eintrag „Leitstand“ an dieses Thema; jedes darin verwiesene lokale Bild (png, jpg, jpeg, gif, webp, je höchstens 10 MB, beliebig viele, also auch mehr als vier) wird in `bilder/` des Themas kopiert und der Eintrag verweist auf die Kopie; http- und https-Adressen bleiben Adressen. Ein Zug ohne Marke, ohne `ablegen` und ohne `zuordnen` (AC-11) schreibt nichts in ein Thema.
- **AC-3:** Given ein offenes Thema / When beim Leitstand eine neue Eingabe ohne Marke ankommt (etwa die Nachricht einer anderen Sitzung) und die Antwortdatei aus #1378 deshalb verschwindet / Then bleiben Text, Bilder und Verlauf des Themas unverändert bestehen, bis entschieden ist.
- **AC-4:** Given eine Eingabe an den Leitstand beginnt mit `[Thema <schlüssel>]` (so schickt das Cockpit aus #1394 Aussagen des PO) / When `herdr_needs_you.py` sie bei UserPromptSubmit sieht / Then steht sie ohne die Marke als Eintrag „PO“ im Verlauf dieses Themas; eine Marke mit unbekanntem oder entschiedenem Schlüssel legt nichts an und hält die Eingabe nicht an.
- **AC-5:** Given ein Thema mit Einträgen aus einer früheren Leitstand-Sitzung / When eine Nachfolgerin oder dieselbe Sitzung nach `/clear` weiterarbeitet / Then listet `entscheidung.py themen` jedes offene Thema mit Schlüssel, Ticket, Thema und Zahl der Einträge, und `entscheidung.py zeigen <schlüssel>` gibt Möglichkeiten, Empfehlung und den ganzen Verlauf aus Leitstand- und PO-Einträgen aus; eine Marke aus dem neuen Terminal hängt an dasselbe Thema an.
- **AC-6:** Given ein offenes Thema / When ein PO-Eintrag eine Rückfrage ist (jeder Eintrag über die Marke, auch einer mit „entschieden“ im Text) / Then bleibt das Thema offen; erst `schliessen` (AC-7) entscheidet. When der Leitstand `ablegen` mit demselben Ticket und Thema erneut aufruft / Then ersetzen die neuen Möglichkeiten und die neue Empfehlung die alten, der Verlauf bleibt samt Eintrag „Vorschlag geändert“, und die Labels der vorigen Grundlage am eigenen Terminal werden entfernt, damit nur noch eine Frage zum Thema steht.
- **AC-7:** Given ein offenes Thema / When der Leitstand `entscheidung.py schliessen --ticket <repo>#<nr> --thema "<Thema>" --satz "<ein Satz>"` aufruft / Then steht der Satz als Kommentar am Ticket (per `gh`, Programm aus `GH`), das Thema ist `entschieden` mit Satz und Uhrzeit, und die Labels seiner Grundlage am eigenen Terminal sind entfernt. Fehlt der Satz oder hat er einen Zeilenumbruch: Exit 1, nichts geändert. Scheitert der Kommentar: Exit 1, das Thema bleibt offen.
- **AC-8:** Given der Leitstand hat die Frage einer Arbeitssitzung als Thema abgelegt und mit `--fuer <rechner>/<adresse>` an deren Wartestelle gebunden / When nach dem Ablegen im Workflow zum Ticket des Themas (Zustandsdatei im Projekt der gebundenen Sitzung) eine Freigabe durch den PO steht (Eintrag in `approvals`, `by` nicht `auto`, Zeit nach dem Ablegen) / Then wird das Thema beim nächsten Abgleich von `leitstand_warten.py` `erledigt` mit Vermerk, wo und wann (Sitzung, Uhrzeit), die Labels seiner Grundlage verschwinden, und die Weckmeldung an den Leitstand nennt das Thema. When die gebundene Sitzung nur nicht mehr wartet oder beendet ist, ohne diesen Beleg (Nachricht einer anderen Sitzung oder Rückfrage, `/clear`, Übergabe, Abbruch) / Then bleibt das Thema `offen`, und die Weckmeldung nennt es einmal mit der Bitte nachzusehen und selbst zu schließen. Ist der Zustand nicht lesbar, gilt: kein Beleg. Andere offene Themen zum selben Ticket ohne diese Bindung bleiben offen.
- **AC-10:** Given die Anleitung `core/agents/leitstand.md` / When der Leitstand startet oder ein Thema bespricht / Then verlangt sie: beim Start offene Themen mit `entscheidung.py themen` und `zeigen` laden, Fragen einer Arbeitssitzung mit `--fuer` binden, eine Rückfrage nie als Entscheidung werten, einen geänderten Vorschlag mit erneutem `ablegen` zum selben Thema, bei der Entscheidung `schliessen` mit einem Satz, danach die Arbeitssitzung benachrichtigen; antwortet der PO ohne Marke (direkt im Terminal), den Zug mit `entscheidung.py zuordnen <schlüssel>` dem Thema zuordnen, nie auf Verdacht.
- **AC-11:** Given ein offenes Thema und eine Eingabe des PO ohne Marke beim Leitstand / When der Leitstand im selben Zug `entscheidung.py zuordnen <schlüssel>` aufruft / Then stehen diese Eingabe als Eintrag „PO“ und beim Stop die ganze Antwort als Eintrag „Leitstand“ im Verlauf. When die Eingabe des Zugs von einer anderen Sitzung (`<hc from=…>`, `<cross-session-message`, `<agent-message`) oder eine automatische Meldung ist (`<task-notification`, `<system-reminder`, Wartemeldung) / Then entsteht kein Eintrag „PO“, nur die Antwort kommt in den Verlauf. Unbekannter oder entschiedener Schlüssel: Exit 1, nichts geändert. Ohne Marke und ohne Befehl wird nichts zugeordnet.

## Scope
- `scripts/entscheidung.py`: Themenablage, `--fuer`, Befehle `themen`, `zeigen`, `schliessen`, `zuordnen` (geschätzt +210 Zeilen).
- `core/hooks/herdr_needs_you.py`: Marke bei UserPromptSubmit, ganze Antwort samt Bildkopie bei Stop, Eingabe für `zuordnen` merken (geschätzt +45).
- `core/hooks/leitstand_warten.py`: gebundene Themen beim Abgleich mit Freigabe-Beleg erledigen, sonst nur nennen (geschätzt +60).
- `core/agents/leitstand.md` (Anleitung), `changes/1379-leitstand-themen.md`, Tests.
- Zusammen rund 315 Zeilen App-Code in 3 Dateien. Das liegt über der Richtgrenze von 250; das Aufräumen alter Themen (bisher AC-9) ist deshalb abgetrennt nach #1396 (Vorgabe der Prüfung in #1379).

## Was darf sich nicht ändern
- Antwortdatei aus #1378 (Inhalt, Ablage, Entfernen bei neuer Eingabe), Statusmeldung und Fail-open des Hooks: scheitert das Schreiben ins Thema, läuft alles andere weiter.
- Pflichtteile und Prüfungen von `ablegen` (#1297, #1378), Labels `openspec.frage.*` und `openspec.grundlage.*`, Cockpit-Stapel.
- Weckmeldungen von `leitstand_warten.py` für Wartestellen und beendete Sitzungen.

## Grenzen
- Aufräumen entschiedener und erledigter Themen nach 30 Tagen: #1396. Bis dahin bleiben alle Themen liegen.
- Anzeige im Cockpit, Senden mit der Marke aus dem Textfeld, Eingabetaste, Bilder groß neben dem Dialog, Bilder auf einem anderen Rechner als dem des Leitstands: #1394. Dieses Ticket legt alles so ab, dass die Anzeige es vom Rechner des Leitstands lesen kann (`thema_pfad` in der Grundlage, Bildpfade relativ zum Themenordner).
- Übersicht mit Themenzeilen und „Für dich entschieden“: #1380.
- Ticket ohne Besitzer im Namen (`agent-os-openspec#12`) wird wie im Cockpit als `henemm/<repo>` kommentiert.

## Migration
- Neu und rückwärtsverträglich: `ablegen` behält seine Aufrufform, `--fuer` ist freiwillig. Bestehende Grundlagen ohne `thema_pfad` bleiben gültig.

## Manuelle Test-Schritte
1. Keine für den PO. Echter Durchlauf durch die Sitzung selbst: Wegwerf-Leitstand und Wegwerf-Arbeitssitzung in der Herdr-App, Frage ablegen, Rückfrage mit Marke, fremde Nachricht dazwischen (AC-3), geänderter Vorschlag, Entscheidung mit Satz am Wegwerf-Ticket; zweiter Lauf: Freigabe in der Arbeitssitzung schließt das gebundene Thema (AC-8). Beleg als Kommentar in #1379.

## Test Plan
- `tests/test_leitstand_themen_1379.py`, zuerst rot, mit erfundenen Daten (Ticket `beispiel#812`, Themen „Beetplan teilen“ und „Link gültig“): AC-1 bis AC-8 und AC-11 über Aufrufe von `entscheidung.py` und der Hooks mit Wegwerf-Ordnern (`OPENSPEC_THEMEN_DIR`, `OPENSPEC_ENTSCHEIDUNGEN_DIR`, `HOME`), Attrappen für `hc` und `gh`; AC-10 als Textprüfung der Anleitung.
- Betroffene vorhandene Tests laufen mit: `tests/test_leitstand_fragen_1378.py`, Tests zu `entscheidung.py` (#1297) und `leitstand_warten.py` (#1209).

## Definition of Done
- Alle Tests der Test-Plan-Liste grün, vorher rot belegt.
- Echter Durchlauf (siehe Manuelle Test-Schritte) mit Beleg in #1379.
- `core/agents/leitstand.md` nachgezogen, Notizdatei `changes/1379-leitstand-themen.md` vorhanden.
