# Bedienung: So arbeitest du mit dem Plugin

Für alle, die das Plugin benutzen, auch ohne Programmierkenntnisse. Du beschreibst, was du willst, gibst an wenigen Stellen frei und bekommst ein geprüftes Ergebnis. Wie die Teile innen zusammenspielen, steht im [Workflow-Handbuch](WORKFLOW_GUIDE.md).

## 1. Einrichten

```bash
claude plugin marketplace add henemm/agent-os-openspec
claude plugin install agent-os-openspec
```

Danach Claude Code im Projektordner neu starten. Beim Start meldet sich das Plugin mit seiner Versionsnummer. Fehlt diese Zeile, ist es nicht geladen.

Aufgaben liegen als GitHub-Issues. Dafür muss das Projekt auf GitHub liegen und das Programm `gh` angemeldet sein.

Mit dem Plugin heißen die Befehle `/agent-os-openspec:00-intake` und so weiter. Die kurzen Namen (`/00-intake`), die diese Anleitung benutzt, richtest du je Projekt einmal ein: `python3 <Plugin-Ordner>/setup.py <Projektordner> --command-aliases`. Du kannst auch Claude darum bitten.

## 2. Die erste Aufgabe

Schreib:

```
/00-intake #42
```

`#42` ist die Nummer des Issues. Ohne Issue beschreibst du die Aufgabe einfach: `/00-intake Der Export soll auch als CSV gehen`. Auch Fehler beginnen so.

Hat das Issue noch keine Zusammenfassung, schreibt Claude sie oben ins Issue: Ziel, Warum, Was sich ändert und Nicht dabei, in Alltagssprache. Nach deiner Freigabe der Anforderung schärft Claude sie nach; der übrige Issue-Text bleibt unverändert. Aufbau: `docs/ticket-zusammenfassung.md`.

Claude stuft die Aufgabe ein und schlägt einen Weg vor:

| Weg | Wann | Ablauf |
|---|---|---|
| **Direkt** | winzig und ohne Risiko, etwa ein Text | ändern, testen, ausliefern |
| **Fast Track** (Standard) | kein besonderes Risiko, auch bei großem Umfang | kurze Anforderung, Freigabe, bauen |
| **Voller Prozess** | Risiko für Daten, Sicherheit oder Kunden und zugleich großer Umfang | Kontext, Analyse, Anforderung, Freigabe, Tests, bauen, unabhängige Prüfung |

Die Regel lautet: voll nur bei Risiko UND umfangreich (mehrere Teile betroffen oder eine neue Schnittstelle), im Zweifel Fast Track. Ein Risiko bei kleinem Umfang bleibt Fast Track. Claude schreibt die Wahl und das Kriterium als einen Satz ins Issue; beim vollen Prozess steht das Kriterium auch beim Start (`--begruendung "<Kriterium>"`), sonst erinnert ein Hinweis an die Regel.

Danach ruft Claude die nächsten Schritte selbst auf. Die einzelnen Befehle brauchst du nur, wenn du nach einer Unterbrechung selbst weitermachen willst.

**Rollen in eigenen Sitzungen (#1158):** Statt einer Sitzung für alles kannst du eine Aufgabe in drei Sitzungen aufteilen: `/klaeren #42` (Anforderung bis zur Freigabe), `/bauen #42` (Tests und Lösung) und `/pruefen #42` (unabhängige Prüfung). Jede Sitzung findet ihren Stand in der Übergabe und nennt am Ende den nächsten Befehl; die nächste Sitzung startest du selbst. Ergibt das Klären Direkt oder Fast Track, ist das der kurze Weg: dieselbe Sitzung macht wie gewohnt weiter, ohne Rollen. Fällt die Prüfung durch, ist der Rückweg `/bauen #42`, danach wieder `/pruefen #42`. Mehr in [Rollen](befehle/rollen.md).

## 3. Was du tippst

| Wort | Wirkung |
|---|---|
| `approved` | Die Anforderung ist freigegeben, ab jetzt wird gebaut. |
| `go` | Das gebaute Ergebnis ist freigegeben, es folgt die unabhängige Prüfung. |
| `stop` | Not-Aus: Claude darf nichts mehr ändern oder ausführen. |
| `weiter` | Hebt den Not-Aus auf (auch `weitermachen`, `fortfahren`, `continue`, `resume`). |
| `override` | Ausnahme von einer Sperre, gilt eine Stunde. Nur tippen, wenn du den Grund kennst. |

So zählt eine Freigabe:

- Sie steht als eigene kurze Nachricht **in der Sitzung, die danach fragt**. In einem anderen Fenster getippt, bewirkt sie dort nichts.
- Ein Satz mit Frage oder Einschränkung („approved, aber …?“) zählt nicht. Claude sagt dir das dann.
- `override` muss allein stehen. Nach einer Stunde ist es abgelaufen.

**So erkennt der Not-Aus ein Stop-Wort:** „stop“, „stopp“ oder „anhalten“ wirken, wenn ein Satzteil am Anfang oder am Ende deiner Nachricht selbst ein Halt ist, zum Beispiel `stopp`, `bitte stopp` oder `…, dann stopp.` Eine bloße Erwähnung („Bitte prüfe, ob der Dienst nach dem stop wieder läuft“), eingefügter Text, Zitate und Klammern lösen ihn nicht aus. Steht ein verworfenes Stop-Wort in deiner ersten Zeile (außerhalb von eingefügtem Text, Zitaten und Klammern), siehst du einen kurzen Hinweis. Greift er, nennt eine Meldung das auslösende Wort und das Wort zum Aufheben ([#754](https://github.com/henemm/agent-os-openspec/issues/754)). Aufheben mit `weiter` am Anfang der Nachricht.

### Weniger Rückfragen: Auto-Modus

Ohne Einstellung wartet Claude auf `approved` und `go`. Im Auto-Modus geht es nach unauffälliger Prüfung ohne dich weiter. Bei Unklarheiten, beim `override` und vor dem Deploy wirst du weiterhin gefragt. Einschalten im Projekt, Datei `openspec.yaml`:

```yaml
autonomy:
  mode: auto
```

Scheitert im Auto-Modus die Auslieferung, behebt Claude das selbst und liefert erneut aus; du liest dann „⏳ Läuft noch: Claude behebt die Auslieferung …“ statt eines Befehls zum Abtippen. Dasselbe gilt für ein gescheitertes Deploy, wenn Claude selbst deployen darf (`deploy.autonomous: true`); sonst startest du das Deploy weiterhin selbst.

## 4. Woran du siehst, wer am Zug ist

Antworten im Ablauf enden mit einer dieser Zeilen:

- `✅ Erledigt`: fertig, du musst nichts tun.
- `⏳ Läuft noch`: Claude wartet auf etwas, du musst nichts tun.
- `❗ Du`: Es geht erst weiter, wenn du den genannten Schritt machst.

In der neuen Herdr-App trägt jede Claude-Sitzung denselben Stand als Labels `openspec.ticket`, `openspec.phase`, `openspec.step`, `openspec.next` und `openspec.turn` (`du`, `claude` oder `wartet`); sichtbar mit `hc get <Terminal>`. Ohne laufende Aufgabe fehlen sie. Abschalten: `herdr: enabled: false` in `openspec.yaml`.

**„Needs you“ in der neuen Herdr-App (#1176, #1205):** Wartet der laufende Workflow auf dich (etwa eine Spec auf `approved`), steht die Sitzung kurz nach Claudes Antwort in der App unter „Needs you“, mit dem Grund aus dem Workflow, auch wenn die Antwort selbst keine „❗ Du:“-Zeile trägt. Ohne solche Wartestelle zählt Claudes Antwort: Endet sie mit einer Zeile „❗ Du: …“ (Freigabe, `go`, `override`, Gerätetest oder eine Frage), erscheint die Sitzung dort mit dem Text dieser Zeile. Antworten mit „⏳ Läuft noch“ oder „✅ Erledigt“ erscheinen dort nicht. Sobald du antwortest, verschwindet der Eintrag; ebenso beim Beenden der Sitzung und bei `/clear`. Steht im Auto-Modus eine Freigabe an, die Claude nicht selbst erteilen darf, zeigt `openspec.turn` `du` und `openspec.next` `approved`. Folge: Eine wartende Sitzung nimmt `hc send` anderer Sitzungen nur mit `hc send --force` an, auch Rückmeldungen von Hilfssitzungen. Gleicher Abschalter wie oben.

**Fertige Sitzung schließt sich selbst (#1214):** Endet Claudes Antwort in der neuen Herdr-App mit „✅ Erledigt“, trägt die Sitzung Issues, die laut GitHub alle geschlossen sind, und steht ein laufender Workflow auf erledigt, verschwindet das eigene Terminal etwa 20 Sekunden später aus `hc ls` (`hc kill`, dann `hc rm`). Andere Terminals bleiben unberührt. Tippst du in der Zwischenzeit etwas, bleibt die Sitzung stehen. Bei offenem Issue, ohne Issues oder bei jedem Fehler passiert nichts. Protokoll: `~/.openspec/selbst-schliessen.log`. Abschalten: `OPENSPEC_SELBST_SCHLIESSEN=0` oder derselbe Abschalter wie oben.

**Bereich schließen nur mit Kennung (#1254):** Der Start-Hinweis der neuen Herdr-App und die Leitstand-Rolle nennen nur `herdr-app do space.close --id <Kennung> --confirmed true`; die Kennung steht im Label `herdr.space` des eigenen Terminals (`hc get $HC_TERMINAL_ID`). Ohne `--id` trifft der Befehl den gerade aktiven Bereich und beendet fremde Sitzungen.

Beim Start erfährt Claude außerdem, ob es in der neuen Herdr-App, im alten herdr oder in einem gewöhnlichen Terminal läuft und mit welchen Befehlen es dort weitere Sitzungen startet, anschreibt und auflistet. Du siehst davon nichts; in Cloud-Sitzungen und mit demselben Abschalter entfällt es.

Auch in der neuen Herdr-App gibt Claude die Arbeit selbst an eine frische Sitzung weiter: Sie öffnet sich in einem eigenen Bereich mit Nummer und Titel der Aufgabe. Die alte Sitzung schließt sich, sobald sie fertig ist.

**Sitzung leert ihren Kontext selbst (#1178):** Wird der Kontext einer Sitzung in der neuen Herdr-App zu groß, sichert Claude den Stand (Auftrag, Erledigtes, Entscheidungen, Offenes, nächster Schritt) und beendet den Zug. Danach tippt die Sitzung selbst `/clear` und bekommt den Auftrag, mit dem gesicherten Stand weiterzuarbeiten; das gilt auch für den Leitstand und Sitzungen ohne Workflow. An Phasengrenzen setzt dieselbe Sitzung den Workflow nach dem Leeren fort, statt eine neue zu öffnen (außer der nächste Schritt braucht ein anderes Modell). Nichts passiert, solange Claude auf dich wartet (Frage, Freigabe, Auswahl) oder noch Teilagenten bzw. Hintergrundbefehle laufen. Ausnahme ist der Leitstand: Er leert sich auch, wenn er auf deine Entscheidung wartet („❗ Du: …“). Seine letzte Antwort an dich und die Fragen am Terminal (`openspec.frage.*`) kommen in den Stand. Nach dem Leeren entscheidet er nicht selbst, sondern stellt die Frage erneut und wartet auf dich. Ein Stand gilt nur, wenn er nach deiner letzten Eingabe geschrieben wurde, und nur für einen Versuch. Scheitert der Versuch, fragt das nächste Zugende neu nach. Schreibst du vorher etwas, bricht das Leeren ab. Steht in deiner Eingabezeile angefangener Text, bleibt er unberührt: Die Sitzung wartet, bis die Zeile leer ist, und leert sich dann. Erst wenn der Text 10 Minuten unverändert steht (`OPENSPEC_KONTEXT_RUHE`, in Sekunden) und keine Entscheidung offen ist, übernimmt eine frische Sitzung den Auftrag; die alte bleibt offen. Schreibst du danach doch in der alten Sitzung weiter, bekommt die frische die Nachricht, dass sie nicht mehr zuständig ist und ihren Stand melden soll. Protokoll (mit Fehlertext und Exit-Code von `hc`): `~/.openspec/kontext.log`. Abschalten: `OPENSPEC_KONTEXT_LEEREN=0` oder `context_budget.enabled: false`.

**Ticket-Spalte in der Herdr-App:** Sag Claude „Richte die Ticket-Spalte in der Herdr-App ein“. Rechts neben dem Gespräch steht dann je Claude-Sitzung eine Karte mit Ticket, Schritt und Fortschritt, gruppiert nach „Du bist dran“, „Claude arbeitet“, „Wartet, nicht auf dich“ und „Ohne Ticket“. Ein Klick springt zur Sitzung. Die linke Seite bleibt, wie sie ist. „Entferne die Ticket-Spalte in der Herdr-App“ stellt die vorherige Ansicht wieder her. Nach einer Aktualisierung des Plugins oder der App richtet Claude die Spalte auf denselben Satz hin neu ein.

**Lagebild in der Ticket-Spalte (#1118):** Unter den Karten steht der Abschnitt „LAGEBILD · Stand 14:32“ mit dem Epic der Sitzung, in der du gerade bist (etwa „Epic #200 kassenbuch“, rechts „3 fertig“), darunter jede offene Aufgabe mit ihrem Zustand und, soweit bekannt und zum Zustand passend, Phase, Modell, Rechner, Dauer oder der Aufgabe, auf die sie wartet. Wartendes auf dich steht oben. Gehört die Sitzung zu einem Epic, zeigen auch die Karten nur dessen Sitzungen; die übrigen stecken in der Zeile „4 weitere Sitzungen“ (rot daneben „1 wartet auf dich“), ein Klick klappt sie auf und wieder zu. Ohne Epic steht „Kein Epic für #58“ bzw. „Kein Epic für diese Sitzung“, und alle Karten bleiben sichtbar. Die Spalte zeigt nur, was der Dirigent in `lagebild.json` geschrieben hat: „VERALTET, Stand vor N Min“ ab 6 Minuten, „Dienst steht, Stand vor N Min“ ab 15 Minuten, „Rechner des Dirigenten nicht erreichbar“ mit dem letzten Stand darunter. Läuft der Dirigent auf einem anderen Rechner, sag Claude „Richte die Ticket-Spalte in der Herdr-App ein, der Dirigent läuft auf <Rechner>“; Claude ruft dann `herdr_app_leiste.py einrichten --dirigent <Rechner>` auf (Name aus `hc machine ls`). Ohne Angabe bleibt die frühere Einstellung, beim ersten Mal gilt der eigene Rechner.

**Leiste „Projekte“ in der Herdr-App (#1207):** Sag Claude „Richte die Leiste Projekte in der Herdr-App ein“ (Claude ruft `herdr_app_projekte.py einrichten` auf). Es kommt ein zusätzliches Layout „Projekte“ dazu; die anderen Layouts bleiben unverändert. Links stehen statt der Listen „Spaces“ und „Agents“ deine Sitzungen aller Rechner, nach Projekt geordnet: je Projekt Name und Zahl der Sitzungen, zuerst die Leitstand-Sitzung, dann Wartendes vor Laufendem. Arbeiten Sitzungen eines Projekts an mehreren Epics, stehen sie unter „Epic #N · x/y“ (x von y Teilen fertig) und „Ohne Epic“. Rechts in jeder Zeile steht klein der Rechner („hier“ für diesen); ein Klick holt die Sitzung nach vorn. Sitzungen, deren Zustand die App nicht kennt, stehen mit leerem Kreis am Ende ihrer Gruppe (#1232). Ist das Lagebild oder die Rechnerliste des Dirigenten nicht erreichbar, ordnet die Leiste allein nach Ordner. „Entferne die Leiste Projekte in der Herdr-App“ (`herdr_app_projekte.py entfernen`) stellt das vorher gezeigte Layout wieder her. Die frühere Liste „Braucht dich“ gibt es nicht mehr, weil die Leiste Wartendes schon oben zeigt; ist sie noch installiert, entfernt das Einrichten sie und zeigt „Projekte“. **Rechte Spalte folgt dem Projekt (#1210):** Klickst du links auf einen Projektnamen (oder auf eine Sitzung), zeigt die Ticket-Spalte rechts nur noch die Sitzungen dieses Projekts; ein zweiter Klick auf den Projektnamen hebt die Auswahl auf. „Du bist dran“ bleibt immer vollständig sichtbar.

**Bilder aus GitHub-Issues groß ansehen (#1311):** Ein Ctrl-Klick (Cmd-Klick auf dem Mac) auf einen Bild-Link aus einem GitHub-Issue öffnet das Bild in der Herdr-App, so groß wie das Fenster erlaubt, auch aus privaten Repos. Esc oder ein Klick irgendwo schließt es. Andere Links öffnen wie bisher im Browser; lässt sich ein Bild nicht laden, öffnet es ebenfalls im Browser, dazu erscheint kurz „Bild nicht geladen“. Einrichten: Sag Claude „Richte die Bildansicht in der Herdr-App ein“ (`python3 scripts/herdr_app_bild.py einrichten`); `entfernen` nimmt sie wieder heraus. Ein schon geladenes Bild öffnet beim nächsten Klick sofort.

**Ansicht Produkte (#1137):** Oben in der Ticket-Spalte wählst du zwischen „Tickets“ und „Produkte“. „Tickets“ zeigt alles wie bisher. „Produkte“ zeigt alle Produkte (Repositories) auf einen Blick: je Produkt seine offenen Epics mit „N von M“ und einem Fortschrittsbalken (höchstens 100 Prozent), darunter die Sitzungskarten, die zu diesem Epic gehören. Auch ein Epic ohne laufende Sitzung steht dort. Die Epics holt die Ansicht direkt aus GitHub (alle 60 Sekunden, solange das Fenster sichtbar ist), nicht mehr aus dem Lagebild; dafür muss `gh` auf dem Rechner angemeldet sein. Einzelne Sitzungen ohne Epic stehen direkt unter ihrem Produkt, Sitzungen ohne erkennbares Produkt unter „Ohne Produkt“. Was auf dich wartet („Du bist dran“), steht oben und ist rot markiert. Ein Klick auf eine Karte springt wie gewohnt in die Sitzung. Beim ersten Laden steht „Epics werden geladen …“; ist GitHub nicht erreichbar, steht „GitHub nicht erreichbar“, der letzte gute Stand bleibt abgeblasst sichtbar, sonst siehst du alle Sitzungen nach Produkt ohne Epics. Die Ansicht liest nur und ändert nichts.

**Leitstand mit Entscheidungen und Cockpit (#1229):** Sag Claude „Richte den Leitstand mit Cockpit in der Herdr-App ein“ (`herdr_app_cockpit.py einrichten`). Es kommt das Layout „Leitstand“ dazu; die gezeigte Ansicht ändert sich dabei nicht, du wählst es in der App (⇧⌘L blättert durch die Layouts). Nach dem Start steht das Cockpit da; oben wechselst du zwischen „Entscheidungen“ (⌘1), „Cockpit“ (⌘2), „Klassisch“ (⌘3) und „Backlog“ (⌘4). **Entscheidungen:** eine Frage groß; die Eingabetaste nimmt die Empfehlung, Ziffern die anderen Antworten, A antwortet frei, O öffnet die Sitzung, → stellt sie zurück. Eine Antwort geht erst nach 8 Sekunden hinaus, bis dahin nimmst du sie mit der Rücktaste zurück. Freigaben löst die Eingabetaste nie aus. Stellt eine Sitzung mehrere Fragen auf einmal, beantwortest du sie in der Sitzung. Entscheidungen, um die dich der Leitstand bittet, stehen einzeln da und bleiben stehen, auch wenn er weiterarbeitet oder du ihm über etwas anderes schreibst; sie verschwinden mit deiner Antwort oder wenn er sie zurücknimmt (#1205). **Entscheidungskarte (#1297):** Legt Claude zur Frage eine Grundlage ab (`scripts/entscheidung.py ablegen`), zeigt das Cockpit sie als Karte: Heute (samt Anlass), Danach mit Beispiel, Was wegfällt, Möglichkeiten mit Folge, Empfehlung mit Grund; Entwurfsbilder stehen als Vorschau nebeneinander, ein Klick öffnet sie groß (#1343); lässt sich ein Bild nicht laden, steht sein Titel da, ein Klick öffnet es im Browser. Rechts stehen die betroffenen Tickets. Fehlt die Grundlage, steht „Hier fehlt die Grundlage.“ mit den Knöpfen „Grundlage anfordern“ (bittet die Sitzung darum) und „Trotzdem antworten“. Rechts daneben steht der Kontext aus dem Issue zur gezeigten Frage (#1261): worum es geht, Ziel und Fertig-Kriterien, Epic mit Fortschritt, letzter Stand und vorhandene Entwurfsbilder; ein Klick auf Titel oder „Ganzes Issue öffnen“ zeigt es im Browser. Gehört die Frage zu keinem Issue oder ist GitHub nicht erreichbar, steht das dort. **Klassisch:** die ursprüngliche Aufteilung der App, links die Rechner mit ihren Sitzungen, daneben die geöffnete Sitzung; hierher führt auch jedes Öffnen einer Sitzung, zurück geht es mit einem Klick oben. Rechts steht die Leiste „Ticket dieser Sitzung“ (#1278): das Ziel des Tickets in Alltagssprache, darunter Warum, Was sich ändert und Nicht dabei, danach Nummer, Projekt und Titel mit „Ganzes Issue öffnen“, das Epic mit Fortschritt und der letzte Stand; reicht die Höhe nicht, rollt sie. Sie folgt der gezeigten Sitzung, auch wenn du unten ins Eingabefeld klickst. Hat Claude das Ticket noch nicht zusammengefasst, steht das dort; gehört die Sitzung zu keinem Ticket oder ist GitHub nicht erreichbar, ebenso. „Ausblenden“ gibt der Sitzung die volle Breite, oben rechts holt „Ticket zeigen“ die Leiste zurück; die Wahl gilt auch nach einem Neustart. Ist das Fenster schmaler als 1200 Punkte, weicht die Leiste von selbst; „Ticket zeigen“ holt sie trotzdem, im wieder breiten Fenster gilt deine Wahl. Wer den Leitstand schon eingerichtet hat, bekommt die Leiste mit erneutem Einrichten. **Cockpit (#1282):** das Projekt ist die Überschrift, darunter steht je Epic eine Zeile mit Titel, „<f> von <g> fertig“ und einem Balken (grün fertig, gestreift in Arbeit, grau offen; beim Darüberfahren steht die Auskunft im Klartext, unten im Cockpit die Legende). Unter-Epics stehen eingerückt darunter. Je Projekt siehst du höchstens drei Epics, aktive zuerst; ein Epic mit Frage oder laufender Arbeit steht immer da. Der Rest steckt hinter „+ n weitere Epics“, ein Klick zeigt alle, „weniger zeigen“ klappt zu. Ein Projekt, in dem nichts läuft und nichts wartet, steht auf einer Zeile („ruht · …“), seine Epics zeigt der Pfeil. Fragen und Sitzungen ohne Epic stehen in der Zeile „Ohne Epic“. Wartendes steht oben; ab einer Stunde Wartezeit heißt es „steht“. Die letzte Kachel zählt fertige Teilaufgaben in allen offenen Epics. Die rechte Ansicht (#1314) ordnet sich nach Epics: oben „<n> offene Epics · <n> Frage an dich · <n> in Arbeit“, dann je aktivem Epic eine Karte mit Ziel, Balken, Fragen, einem Satz je laufender Sitzung (mit „öffnen ›“ ins Terminal) und „Als Nächstes“; Offenes und Fertiges ist eingeklappt, Epics ohne Arbeit sind eine Zeile, Fragen und Sitzungen ohne Epic stehen in „Ohne Epic“. Die Terminalausgabe entfällt, und links verschwinden „Läuft gerade“ und „Als Nächstes“, solange die rechte Ansicht offen ist. Ein Klick auf eine Zahl filtert, ein Klick auf ein Projekt (oder Ziffer 1 bis 9) zeigt die Einzelheiten, Esc führt zurück. **Hineinzoomen (#1317):** Ein Klick auf ein Projekt lässt es links den Platz einnehmen: Kopf mit Zustand, offenen Epics, Fragen, Arbeit und „Heute fertig“, darunter je Epic Fortschritt, „Braucht dich“ (mit „Antworten“) und „Läuft gerade“ (#Nummer, Phase, Rechner); laufende Epics oben, darunter „Ruhen · kein Issue in Arbeit“. Ein Klick auf ein Epic zeigt seine Issues mit Stand im Klartext („wartet auf dich · <Phase>“, „<Phase>“, „offen“, „fertig“) und „Wer arbeitet daran“; höchstens drei offene Issues, der Rest hinter „+ <n> weitere offene Issues · ▶ <n> fertig“, danach die Unter-Epics. Die Phase kennt das Cockpit nur, wenn eine Sitzung am Issue arbeitet oder wartet. „‹ Zurück · esc“ und Esc gehen eine Stufe zurück, die Zeile „Alle Projekte › Projekt › Epic“ springt per Klick; rechts bleibt die Projektansicht, nach dem Schließen beginnt es wieder bei der Übersicht. Fortschritt und „Heute fertig“ holt die Ansicht jede Minute aus GitHub; dafür muss `gh` angemeldet sein. **Backlog (#1265):** alle offenen Issues aller Projekte als Gliederung Projekt › Epic (Unter-Epics eingerückt) › Issue, je Projekt eine Gruppe „Ohne Epic“; ein Issue unter dem Epic eines anderen Repos steht dort mit seiner Herkunft (etwa „anderes-repo#12“). Oben stehen die Verteilungen Priorität, Art, Alter und Stand für die Auswahl (#1290): nichts gewählt = alle Projekte; ein Klick auf eine Zeile (Projekt, Epic oder Issue) wählt sie, die Auswertung folgt, die Liste bleibt unverändert. Die Zeile „Alle Projekte › …“ über den Kacheln, der Knopf „← Alle Projekte“ und Esc führen zurück. Jede Epic-Zeile zeigt einen Balken mit „<f> von <g> fertig“ (grün fertig, gestreift in Arbeit, grau offen). Jede Zahl ist ein Filter, er bleibt beim Wechsel der Auswahl, mehrere Filter gelten zusammen, „Filter aufheben“ oder Esc löscht sie. Ein Klick auf ein Issue zeigt rechts, worum es geht, mit „Auf GitHub öffnen“. Die Ansicht lädt beim Einschalten und alle 5 Minuten neu, solange sie zu sehen ist; hat ein Projekt mehr als 100 offene Issues, steht das dort mit „Rest laden“. **Reihenfolge und Epic (#1266):** Was oben steht, kommt als Nächstes dran. Zum Umordnen ziehst du eine Zeile an ihren neuen Platz (Linie und Text zeigen das Ziel, bevor du loslässt), drückst ⌥↑/⌥↓ auf der gewählten Zeile oder nimmst rechts „↑ Höher“, „↓ Tiefer“ und „Ganz nach oben“; dort steht auch der Platz, etwa „Platz 1 von 4 in „Ohne Epic““. Umordnen geht nur innerhalb der eigenen Gruppe. Zum Zuordnen ziehst du ein Issue auf ein Epic desselben Projekts (oder zwischen dessen Teile) bzw. auf „Ohne Epic“, um es herauszunehmen; oder du drückst E bzw. „Epic zuordnen“ und suchst das Epic aus, es landet dann am Ende. „Rückgängig ⌘Z“ in der Meldung nimmt die letzte Änderung zurück. Mit Filter ist nur das Umordnen gesperrt („Reihenfolge ändern geht nur ohne Filter“), Zuordnen geht trotzdem; ist GitHub nicht erreichbar, ist Ändern ganz gesperrt. Der Vorschlag fürs nächste Ticket folgt dieser Reihenfolge: was im Backlog oben steht, kommt zuerst, auch vor einem Issue mit höherer Priorität. Entfernen: `herdr_app_cockpit.py entfernen`. **Auslastung der Rechner (#1262):** Unten im Cockpit steht die Tabelle „Auslastung der Rechner · gemessen vor N s“, eine Zeile je Rechner mit Plätzen: belegte Plätze als Balken („3 von 8“), Prozessor, Speicher, „N arbeiten · N wartet · N ruhen“ und der Zustand „frei“, „voll“ (mit „N ruhende belegen Plätze“) oder „ausgelastet“ (mit „Prozessor über Grenze“ bzw. „Speicher kritisch“). „ausgelastet“ gilt nach derselben Regel, nach der `sitzung-starten.sh --ort` einen Rechner sperrt. Ein nicht erreichbarer Rechner steht grau da: „nicht erreichbar, letzter Stand vor N Min.“. Ein Klick auf eine Zeile zeigt nur die Sitzungen dieses Rechners, ein zweiter Klick hebt das auf. Gemessen wird jede Minute durch `core/hooks/dirigent_auslastung.py`; fällt die Messung aus, zeigt das Cockpit wie bisher die Zahl der Sitzungen je Rechner. Mit erneutem Einrichten (`herdr_app_cockpit.py einrichten`) kommt die Tabelle dazu. Ein Klick auf eine Zahl filtert, ein Klick auf ein Projekt (oder Ziffer 1 bis 9) zeigt die Einzelheiten, Esc führt zurück. Fortschritt und „Heute fertig“ holt die Ansicht jede Minute aus GitHub; dafür muss `gh` angemeldet sein. **Backlog (#1265):** alle offenen Issues aller Projekte als Gliederung Projekt › Epic (Unter-Epics eingerückt) › Issue, je Projekt eine Gruppe „Ohne Epic“; ein Issue unter dem Epic eines anderen Repos steht dort mit seiner Herkunft (etwa „anderes-repo#12“). Oben stehen die Verteilungen Priorität, Art, Alter und Stand für die Auswahl (#1290): nichts gewählt = alle Projekte; ein Klick auf eine Zeile (Projekt, Epic oder Issue) wählt sie, die Auswertung folgt, die Liste bleibt unverändert. Die Zeile „Alle Projekte › …“ über den Kacheln, der Knopf „← Alle Projekte“ und Esc führen zurück. Jede Epic-Zeile zeigt einen Balken mit „<f> von <g> fertig“ (grün fertig, gestreift in Arbeit, grau offen). Jede Zahl ist ein Filter, er bleibt beim Wechsel der Auswahl, mehrere Filter gelten zusammen, „Filter aufheben“ oder Esc löscht sie. Ein Klick auf ein Issue zeigt rechts, worum es geht, mit „Auf GitHub öffnen“. Die Ansicht lädt beim Einschalten und alle 5 Minuten neu, solange sie zu sehen ist; hat ein Projekt mehr als 100 offene Issues, steht das dort mit „Rest laden“. **Reihenfolge und Epic (#1266):** Was oben steht, kommt als Nächstes dran. Zum Umordnen ziehst du eine Zeile an ihren neuen Platz (Linie und Text zeigen das Ziel, bevor du loslässt), drückst ⌥↑/⌥↓ auf der gewählten Zeile oder nimmst rechts „↑ Höher“, „↓ Tiefer“ und „Ganz nach oben“; dort steht auch der Platz, etwa „Platz 1 von 4 in „Ohne Epic““. Umordnen geht nur innerhalb der eigenen Gruppe. Zum Zuordnen ziehst du ein Issue auf ein Epic desselben Projekts (oder zwischen dessen Teile) bzw. auf „Ohne Epic“, um es herauszunehmen; oder du drückst E bzw. „Epic zuordnen“ und suchst das Epic aus, es landet dann am Ende. „Rückgängig ⌘Z“ in der Meldung nimmt die letzte Änderung zurück. Mit Filter ist nur das Umordnen gesperrt („Reihenfolge ändern geht nur ohne Filter“), Zuordnen geht trotzdem; ist GitHub nicht erreichbar, ist Ändern ganz gesperrt. Der Vorschlag fürs nächste Ticket folgt dieser Reihenfolge: was im Backlog oben steht, kommt zuerst, auch vor einem Issue mit höherer Priorität. Entfernen: `herdr_app_cockpit.py entfernen`.

**Cockpit-Übersicht (#1334, ersetzt Zahlenkacheln und Schublade der Cockpit-Ansicht):** Links steht die Landkarte: oben „N Epics beauftragt, an N wird gearbeitet“, darunter je Projekt seine Epics mit Marke „beauftragt“ (der Leitstand oder Dirigent des Epics läuft), „1 Frage“, Balken, „N fertig · N in Arbeit · N offen“ und der Zahl arbeitender Sitzungen; beauftragte Epics und Projekte stehen oben. Rechts steht immer die Leiste „Jetzt gerade“: „Braucht dich“ (mit „Antworten“), „Läuft gerade“ (mit „öffnen ›“), „Als Nächstes“ und „Heute fertig“, unten „Anderswo“ (mit „alle zeigen ›“) und „Es arbeiten:“. Ein Klick auf ein Projekt zeigt links alle seine Epics, rechts nur dessen Fragen und Sitzungen; ein Klick auf ein Epic zeigt seine Issues. „‹ Zurück · esc“ und Esc gehen eine Stufe zurück. Unter 760 Punkten Breite steht die Leiste unter der Liste. Die Auslastungstabelle bleibt unten, ihr Rechner-Filter wirkt auf die Liste links; Kennzahl-Filter gibt es nicht mehr.

**Antwort bleibt stehen, Auswahl bei Unter-Epics (#1269, #1268):** Eine im Cockpit gegebene Antwort bleibt sichtbar, bis sie endgültig ist. Gehören zu einem Projekt mehrere wählbare Vorhaben (auch Unter-Epics), zeigt das Eingabefeld eine Zeile „Nur: … / Alle anzeigen“.

**Ein Projekt, eine Zeile (#1264):** Das Cockpit fasst Sitzungen, Vorhaben und Fortschritt eines Projekts in einer Zeile zusammen, auch wenn der Arbeitsordner anders heißt als das GitHub-Repo. Zugeordnet wird zuerst über das Ziel `origin` in `<Ordner>/.git/config` auf dem Rechner der Sitzung (nur Repos von `henemm`), sonst über `ordner` in `rechner.json`, sonst über den Namen (Bindestrich, Unterstrich und Groß/Klein zählen nicht). Die Zeile trägt den Ordnernamen; endet die letzte Sitzung, bleibt er stehen, nur ein Repo ohne je eine Sitzung heißt nach dem Repo. Filter, Klick, Eingabefeld und Issue-Kontext nutzen dieselbe Zuordnung. Ein laufender Leitstand erscheint im Eingabefeld auch ohne Labels, wenn sein Bereichsname „Leitstand“ enthält (einer je Projekt; ein Label hat Vorrang). **Issues in einem anderen Repo:** Liegen die Issues eines Projekts woanders, trag sie in `rechner.json` beim Rechner unter `issues` ein, je Ordner- oder Projektname eine Liste in Reihenfolge, mit Besitzer:

```json
{ "iMac": { "ssh": "imac", "ordner": { "ordner-a": "~/Developer/ordner-a" },
            "issues": { "ordner-a": ["owner-x/repo-b", "henemm/ordner-a"] } } }
```

Das erste Repo gilt; das nächste wird nur gefragt, wenn es die Nummer dort nicht gibt. Ohne Besitzer gilt `henemm`, ohne Eintrag das Repo der Arbeitskopie. Rechts in „Entscheidungen“ steht neben der Nummer das tatsächlich verwendete Repo. Nach dem Update einmal `scripts/herdr_app_cockpit.py einrichten` ausführen.

**Mehrere Ordner und Repos unter einem Namen (#1264):** Gehören mehrere Ordner oder Repos zu einem Projekt, trag sie in `rechner.json` beim Rechner unter `anzeige` ein, je Anzeigename eine Liste (Bindestrich, Unterstrich und Groß/Klein zählen nicht):

```json
{ "MacBook Pro": { "ssh": "mbp",
                   "anzeige": { "The Wild": ["flash-u_ontologie", "playground-wild-poc"] },
                   "issues": { "flash-u_ontologie": ["playground-wild-poc"] } } }
```

Das Cockpit zeigt dann eine Zeile „The Wild“, das Eingabefeld einen Empfänger „The Wild“; Filter, Klick, Ziel-Merker und `issues` nutzen dieselbe Gruppe (der Schlüssel unter `issues` darf ein Ordner, ein Repo oder der Anzeigename sein). Ohne `anzeige` bleibt alles wie bisher; eine unlesbare `rechner.json` gilt als „kein Eintrag“.

**Den Leitstand fragen oder beauftragen (#1257):** Unten liegt in allen drei Ansichten ein festes Eingabefeld; ⌘L setzt den Cursor hinein, Esc gibt die Tasten an die Ansicht zurück. Links daneben steht, an wen die Nachricht geht: an den Leitstand des Projekts, das du zuletzt angeklickt hast; ein Klick darauf zeigt alle Empfänger. Enter sendet sofort, ohne Frist zum Zurücknehmen. Darüber siehst du, ob die Nachricht ankam, ob der Leitstand arbeitet und was er antwortet; „Ganzes Gespräch öffnen“ holt die Sitzung nach vorn. Läuft für das Projekt kein Leitstand, startet Enter ihn mit deinem Text. Ist der Rechner nicht erreichbar oder wartet der Leitstand selbst auf eine Antwort von dir, wird nichts gesendet. Dein Text bleibt im Feld, bis die Zustellung bestätigt ist, auch über einen Neustart der App hinweg.

Nach einer Unterbrechung genügt `weiter`. In einer neuen Sitzung nennst du den nächsten Befehl aus der letzten Zeile, zum Beispiel `/50-implement #42`.

## 5. Mehrere Aufgaben

**Nacheinander:** `/00-intake #42 #43 #44`. Claude merkt sich die Reihenfolge, auch über ein `/clear` hinweg.

**Gleichzeitig:** je Aufgabe eine eigene Sitzung. Jede arbeitet in einer eigenen Arbeitskopie (Worktree) unter `.claude/worktrees/`. Das ist Pflicht: Im Hauptordner sind ändernde Werkzeuge gesperrt, damit Sitzungen sich nicht gegenseitig Dateien überschreiben. Claude legt die Arbeitskopie selbst an. Arbeitet ein Projekt bewusst im Hauptordner, lässt sich die Pflicht mit `worktree: required: false` abschalten (siehe Einstellungen). Dann teilen sich alle Sitzungen dort Dateien, Stand und Not-Aus.

**Hauptordner bleibt aktuell:** Bringt eine Sitzung aus einer Arbeitskopie ihren Stand auf den Hauptzweig (Push auf den Hauptzweig, Übernahme eines PR, Auslieferung mit `ship.py --merge`), zieht das Plugin den Hauptordner selbst nach. Das geschieht nur, wenn er sauber auf dem Hauptzweig steht; bei offenen Änderungen, eigenen Commits oder einem anderen Zweig bleibt er unverändert und Claude erklärt dir den Grund. Liegen dort nicht versionierte Dateien, die genau gleich mit dem neuen Stand sind, stören sie nicht mehr (sie werden beiseitegelegt); weichen sie ab, bleibt alles unverändert und Claude nennt dir die Dateien. Reste eines abgebrochenen Nachziehens (versionierte Dateien, die nachweislich ganz oder als abgeschnittener Anfang dem neuen Stand entsprechen) heilen sich ebenso, gesichert unter `.git/agentos-reste/`; weicht etwas davon ab, bleibt alles unverändert und Claude nennt dir die Dateien. Von Hand geht es mit `python3 <plugin>/core/hooks/session_singleton_guard.py sync-main`, auch aus einer Arbeitskopie. Nicht erfasst werden automatische Übernahmen (`gh pr merge --auto`) und Übernahmen im Browser; die holt der nächste Push, die nächste Übernahme oder der nächste Sitzungsstart im Hauptordner nach.

**Leitstand je Projekt (#1208):** In der Herdr-App öffnet der +-Knopf neben „Projekte“ (oder die Befehlssuche mit „Neuer Leitstand“) eine Sitzung, die ein Projekt nur steuert (lesen, Issues anlegen, Sitzungen starten und beenden), aber keine Dateien ändert und nie Freigabewörter tippt. Läuft für das Projekt schon ein Leitstand, wird dorthin gesprungen. Einmal je Rechner einrichten: `python3 scripts/herdr_app_leitstand.py`. Beendest du den Leitstand mit `/exit`, räumt er seine Rolle (`openspec.rolle`) ab; nach `/clear` oder einem Absturz bleibt sie stehen, damit ein Wächter den Ausfall erkennt (#1255). **Wartemeldungen (#1209):** Wartet eine Sitzung des Projekts auf dich oder endet sie, weckt ein Hintergrundprogramm den Leitstand binnen etwa 20 Sekunden; die Sitzungen selbst müssen nichts senden. Für Sitzungen auf dem eigenen Rechner braucht es nur das Plugin ab 4.87.0. Sitzungen auf anderen Rechnern sieht der Leitstand nur, wenn auf seinem Rechner die Datei `~/.openspec/leitstand.json` die SSH-Namen der anderen Rechner nennt, z. B. `{"rechner": ["imac", "rennwienix"]}`. Eingerichtet ist das MacBook Pro mit `imac` und `rennwienix`, der iMac mit `mbp` und `henemm`, der Server mit `imac` und `mbp`. Fehlt die Datei, wacht der Leitstand nur über seinen eigenen Rechner.

**Ganze Vorhaben:** Der Dirigent startet die Aufgaben eines Epics selbst und prüft die Ergebnisse. Sind alle Aufgaben abgenommen, prüft er auch das Ziel des Epics; du bestätigst per Kommentar `Epic: bestätigt`, erst dann schließt er es (#1188). Siehe [Dirigent](dirigent.md).

## 6. Wenn etwas hängt

| Meldung oder Lage | Was es bedeutet | Was hilft |
|---|---|---|
| `BLOCKED: Stop-lock active` | Der Not-Aus ist an. Er gilt je Arbeitskopie; im Hauptordner für alle Sitzungen dort. | `weiter` in jeder betroffenen Sitzung. |
| Ständiger Fehlalarm beim Not-Aus | Ein Stop-Wort gehört zu deiner Fachsprache. | Siehe Einstellung `stop_lock` unten. |
| `BLOCKIERT — Alle Sessions müssen im Worktree laufen!` | Die Sitzung steht im Hauptordner. | Claude wechselt selbst in eine Arbeitskopie. Im Notfall `override`. |
| „Stichwort erkannt, aber nicht als Freigabe gewertet“ | Die Nachricht war zu lang oder eingeschränkt. | Das Wort allein noch einmal schicken. |
| Freigabe wirkt nicht | Falsche Sitzung, oder die Aufgabe ist noch nicht an dieser Stelle. | `/80-workflow` zeigt den Stand. |
| `Usage limit reached` | Das Nutzungslimit deines Claude-Kontos ist erreicht. | Nach der genannten Uhrzeit `weiter`. |
| Neue Herdr-App: Fenster ging verloren (App-Zentrale oder Rechner neu gestartet) | Das Fenster startet Claude selbst wieder, mit demselben Gespräch. Ist nur Claude abgestürzt und darunter noch eine Eingabezeile da, startet die App nichts neu. | Meist nichts; in der Eingabezeile `claude --continue`. |
| Aufgabe soll nicht mehr gebaut werden | – | Sag es Claude oder nutze `/99-reset`. |

## 7. Einstellungen

Datei `openspec.yaml` im Hauptordner des Projekts. Sie gilt auch für alle Arbeitskopien. Dort gilt der gemergte Stand (`origin/HEAD`, fehlt dieser Verweis, `origin/main`, ersatzweise `origin/master`; so aktuell wie der letzte `git fetch`), auch wenn der Hauptordner noch auf altem Stand steht. Ist die Datei im Hauptordner selbst geändert, gilt sie. Eine nur in der Arbeitskopie geänderte Datei wirkt erst nach dem Merge.

```yaml
stop_lock:
  stop_keywords: ["nothalt"]   # nur noch dieses Wort löst den Not-Aus aus
autonomy:
  mode: auto                   # weniger Rückfragen
framework:
  enabled: false               # Ablauf ganz aus; Schutz für Zugangsdaten und Worktree-Pflicht bleiben
worktree:
  required: false              # Sitzungen dürfen im Hauptordner schreiben
main_folder:
  auto_sync: false             # Hauptordner nach Push/Übernahme nicht selbst nachziehen (sync-main geht weiter)
```

Alle weiteren Einstellungen: [README, Configuration](../README.md#configuration).

## 8. Aktualisieren

```bash
claude plugin marketplace update henemm/agent-os-openspec
claude plugin update agent-os-openspec
```

In offenen Sitzungen danach `/reload-plugins` eingeben.
