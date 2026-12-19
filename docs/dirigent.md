# Dirigent: ganze Vorhaben abarbeiten lassen

Der Dirigent ist ein Dienst ohne Sprachmodell. Er läuft alle zwei Minuten, startet für die Aufgaben eines Epics Claude-Sitzungen und prüft am Ende, ob das Ziel erreicht ist. Einzelheiten je Regel stehen im Befehlstext [`core/commands/dirigent.md`](../core/commands/dirigent.md).

> **Stand: nur eingeschränkt auf fremden Rechnern nutzbar.** Die Rechner trägst du seit [#1049](https://github.com/henemm/agent-os-openspec/issues/1049) selbst ein (siehe unten). Den Taktgeber bringt das Plugin seit [#1082](https://github.com/henemm/agent-os-openspec/issues/1082) selbst mit (siehe „Takt einrichten“). Die Seitenleiste liegt noch in einem privaten Infrastruktur-Repo; ihr Umzug ins Plugin läuft mit [#1050](https://github.com/henemm/agent-os-openspec/issues/1050). Ohne sie arbeitet der Dienst, du siehst den Fortschritt nur nicht in der Seitenleiste.

## Voraussetzungen

- `herdr` (Verwaltung der Sitzungsfenster) auf dem Rechner, auf dem der Dienst läuft
- für den Takt unter Linux: `flock`, `timeout` (beide aus util-linux/coreutils), `git`, `python3` und Cron; `curl` nur für den optionalen Heartbeat
- `gh`, angemeldet für die betroffenen Repos
- die Aufgaben als echte Unter-Issues eines Epics

## Rechner einrichten

Welche Rechner der Dirigent nutzt, steht in `~/.openspec/dirigent/rechner.json` (anderer Ordner: `OPENSPEC_DIRIGENT_DIR`). Beispiel mit erfundenen Namen:

```json
{
  "Werkbank": {"plaetze": 3, "zugang": "lokal", "ohne_repos": ["app-ios"]},
  "Rechenknecht": {"plaetze": 2, "ssh": "knecht"},
  "Laptop Anna": {"plaetze": 2, "ssh": "anna", "mobil": true,
                  "ordner": {"webseite": "/Users/anna/code/webseite"},
                  "arbeitsordner": {"webseite": ["webseite-entwurf"]}},
  "Altgeraet": {"plaetze": 0, "ssh": "alt"}
}
```

- Rechnernamen wie in `herdr`: nur A–Z, a–z, Ziffern, Leerzeichen, `.`, `_` und `-` (keine Umlaute); andere gelten als Fehler in der Datei.
- `plaetze`: so viele Sitzungen arbeiten dort höchstens gleichzeitig (0 = keine).
- Die **Reihenfolge** der Einträge ist die Reihenfolge der Ortswahl: Aufgaben, Abnahmen und Klärungssitzungen gehen zuerst an den ersten Rechner mit freiem Platz.
- `ssh`, `zugang`: Der eigene Rechner (auf dem der Dienst läuft) ist der Eintrag mit `"zugang": "lokal"`, sonst der einzige ohne `ssh`, sonst der Rechnername des Systems; `OPENSPEC_DIRIGENT_RECHNER` geht allem vor. Andere Rechner erreicht er über `herdr --machine <Name>`.
- `mobil`: Ist der Rechner aus, gilt das nicht als Ausfall.
- Auslastung: Einmal je Lauf misst er die Rechner mit Plätzen selbst, den eigenen direkt, die anderen nur lesend per `ssh <ssh>` (ohne `ssh`-Eintrag keine Messung). Ist der Speicher knapp (Linux: unter 5 % verfügbar, macOS: Druckstufe ab 4) oder die Last mindestens so hoch wie die Zahl der Kerne, startet er dort nichts Neues; laufende Sitzungen bleiben. Antwortet kein Rechner, steht eine Zeile `kapazitaet` im Protokoll und nichts wird gesperrt.
- `ohne_repos`: Diese Repos startet er dort nicht. Ein Issue mit dem Label `ort:<rechner>` (klein, Leerzeichen als `-`, etwa `ort:laptop-anna`) startet dagegen nur auf diesem Rechner.
- `ordner`: Gibt es ihn, startet er auf diesem Rechner nur die eingetragenen Repos, in deren Pfad.
- `arbeitsordner`: siehe unten.

Ohne Datei kennt er nur den eigenen Rechner, mit einem Platz. Klärungssitzungen starten auf dem ersten Rechner mit Plätzen, wenn `herdr` ihn kennt und er antwortet, sonst auf dem eigenen. Ein Issue mit einem `ort:`-Label, das zu keinem Rechner passt, startet nirgends. Ist die Datei kaputt (kein gültiges JSON, ungültige Platzzahl oder ungültiger Name), tut der Dienst nichts, schreibt den Grund mit Pfad nach `dirigent.log` und endet mit Exit 1.

Übergang bis [#1050](https://github.com/henemm/agent-os-openspec/issues/1050): Fehlt die Datei oder enthält sie keinen Eintrag mit `plaetze`, gelten wie bisher `rechner.json` und `sitzung-starten.sh` aus `henemm-infra`, falls vorhanden (ist die alte `rechner.json` kaputt, gilt dasselbe wie bei einer kaputten eigenen Datei); einmal am Tag steht dann ein Hinweis mit dem neuen Pfad im Protokoll.

## Takt einrichten

Der Taktgeber `scripts/dirigent-takt.sh` liegt im Plugin. Je Lauf hält er einen eigenen Checkout von agent-os-openspec unter `~/.openspec/dirigent/agent-os-openspec` auf dem Stand von `origin/main`, ruft genau einmal `dirigent.py run` auf und setzt nur bei Erfolg den Stempel `~/backups/dirigent-takt.success`. Eine Sperre (`~/.openspec/dirigent/takt.lock`) verhindert Doppelläufe; ein Lauf, der sie belegt vorfindet, endet still mit „übersprungen“. Jeder Fehler steht als `FEHLER: …` im Protokoll, ohne Stempel.

1. **Erster Lauf** aus dem Plugin; er legt den eigenen Checkout an. Den `<Skriptpfad>` der neuesten installierten Version zeigt `ls -d ~/.claude/plugins/cache/*/agent-os-openspec/*/scripts/dirigent-takt.sh 2>/dev/null | sort -V | tail -n 1`.

   ```bash
   bash <Skriptpfad>
   ```

   Liegt `herdr` weder in `/usr/bin`, `/bin` noch in `~/.local/bin`, stell seinen Ordner voran:

   ```bash
   PATH=<herdr-Ordner>:$PATH bash <Skriptpfad>
   ```

   Endet der Lauf mit `ok: dirigent.py run Exit 0`, ist alles bereit.
2. **Cron-Zeile** mit `crontab -e` eintragen. Sie zeigt auf das Skript im eigenen Checkout, nicht auf den Plugin-Ordner (der wechselt mit jeder Version), und schreibt ein Protokoll:

   ```
   */2 * * * * $HOME/.openspec/dirigent/agent-os-openspec/scripts/dirigent-takt.sh >> $HOME/.openspec/dirigent/takt.log 2>&1
   ```

   Cron sucht Programme nur in `/usr/bin:/bin`; `herdr` in `~/.local/bin` findet das Skript selbst. Liegt `herdr` anderswo, setz den PATH in der Cron-Zeile vor den Skriptpfad (ein `HERDR_BIN_PATH` allein reicht nicht, das Skript sucht `herdr` im PATH):

   ```
   */2 * * * * PATH=<herdr-Ordner>:/usr/bin:/bin $HOME/.openspec/dirigent/agent-os-openspec/scripts/dirigent-takt.sh >> $HOME/.openspec/dirigent/takt.log 2>&1
   ```

   In einer Crontab beendet ein `%` die Befehlszeile; steht eins in einem Pfad oder einer URL, schreib es als `\%`.
3. **Überwachung (optional):** Mit `DIRIGENT_TAKT_HEARTBEAT_URL=<URL>` vor dem Skriptpfad in der Cron-Zeile pingt jeder gelungene Lauf genau einmal diese Adresse (etwa einen Heartbeat-Dienst). Ohne die Variable gibt es keinen Ping. Alternativ prüfst du das Alter des Erfolgsstempels.

Überschreibbar sind `DIRIGENT_TAKT_CHECKOUT`, `DIRIGENT_TAKT_REPO`, `DIRIGENT_TAKT_STAMP` und `DIRIGENT_TAKT_LOCK`.

## Benutzen

| Du willst | Befehl |
|---|---|
| ein Epic abarbeiten lassen | `/dirigent <Repo> #<Epic>` |
| vorher sehen, was er täte (Probelauf) | `dirigent.py probe <Repo> '#<Epic>'` (es wird nichts ausgeführt oder geändert) |
| Aufgaben in fester Reihenfolge | `dirigent.py auftrag add <Repo> '#1' '#2' '#3'` |
| sehen, was angemeldet ist | `dirigent.py auftrag list` |
| einen Auftrag beenden | `dirigent.py auftrag remove <Schlüssel>` (laufende Sitzungen bleiben offen) |
| eine Aufgabe erneut prüfen lassen | `dirigent.py abnahme neu <Repo>#<N>` |
| einen Abschlussbericht anfordern | `dirigent.py abschluss <Repo>#<Epic>` |
| eine Startsperre nach zwei Fehlstarts aufheben | `dirigent.py fehlstart frei <Repo>#<N>` |
| den Stand aller Vorhaben sehen | `dirigent.py lage` (roh: `dirigent.py lage --json`) |

`dirigent.py` liegt im Plugin unter `core/hooks/`. Beim Probelauf gehören die Anführungszeichen um `'#<Epic>'` dazu, sonst liest die Shell das `#` als Kommentar. Er braucht keinen angemeldeten Auftrag und läuft auch, während der Dienst läuft; er zeigt Aufgaben, erkannte Sitzungen, freie Plätze und die geplanten Aktionen, startet aber nichts und schreibt keine Datei. Melde eine Aufgabe nicht zugleich einzeln und über ihr Epic an, sonst gilt die Reihenfolge der Kette nicht.

Eine neue Aufgabe kommt dazu, indem du sie als Unter-Issue an das angemeldete Epic hängst.

Arbeitest du an den Aufgaben eines Repos in einem anderen Projektordner, trag diesen in `~/.openspec/dirigent/rechner.json` beim jeweiligen Rechner ein: `"arbeitsordner": {"<Repo>": ["<Ordnername>"]}`. Sitzungen dort zählen dann für das Repo, ihre Aufgabennummern meinen dessen Issues. Steht ein Ordnername bei zwei Repos desselben Rechners, zählt er für keines. Neue Starts bleiben im Ordner des Repos. Sind alle offenen Aufgaben als „in Arbeit“ eingetragen, meldet er keinen Stillstand, auch wenn er keine Sitzung dazu sieht. Gibt es deine Datei, gilt `arbeitsordner` nur aus ihr, auch wenn sie sonst nichts enthält. Fehlt sie, kommt `arbeitsordner` im Übergang (siehe oben) aus `henemm-infra/scripts/rechner.json`.

## Was er selbst tut

1. **Starten:** je freiem Platz die nächste offene Aufgabe in einer frischen Sitzung. Einen Platz belegen nur arbeitende und gerade startende Sitzungen. Ist ein Rechner ausgelastet, startet dort nichts Neues.
2. **Anstoßen:** Bleibt eine Sitzung vor dem nächsten Schritt stehen, schickt er ihn nach fünf Minuten einmal. Nach einem Nutzungslimit geht es zur genannten Uhrzeit weiter. Im Auto-Modus gilt das auch nach einer gescheiterten Auslieferung und, bei `deploy.autonomous: true`, nach einem gescheiterten Deploy: Ruht die Sitzung, schickt er ihr den Befehl zum Beheben, außer sie hat danach vermerkt, worauf sie wartet. Gehört die Sitzung zu einem schon geschlossenen Issue, stößt er sie nicht an, sondern schließt ihr Fenster nach den Ruheregeln unter Punkt 5.
3. **Abnehmen:** Ist eine Aufgabe geschlossen, prüft eine frische Sitzung am laufenden Stand, ob das Ziel erreicht ist. Wenn nicht, wird die Aufgabe wieder geöffnet. Nach dem zweiten Mal entscheidest du.
4. **Abschließen:** Sind alle Teile fertig, prüft er das Ziel des ganzen Epics und stellt dir das Ergebnis vor, wenn möglich mit Vorführung.
5. **Fenster schließen:** Das Fenster einer geschlossenen Aufgabe macht er nicht sofort zu, sondern erst nach 10 Minuten Ruhe (Regeln unten), auch wenn die Sitzung darin noch den Workflow dieser Aufgabe trägt; eine Sitzung, die noch arbeitet, einen Hintergrundlauf hat oder eine Frage stellt, bleibt also offen. Dabei zählt die Aufgabe, die die Sitzung selbst nennt, nicht die Nummer im Bereichsnamen, und das gilt auch, nachdem das Vorhaben abgemeldet ist. Übernimmt die Sitzung eine andere, offene Aufgabe, bleibt sie offen. Zwischen dem Schließen der Aufgabe und dem des Fensters liegen deshalb mindestens 10 Minuten. Er macht es auch dann zu, wenn die Sitzung darin keinen Workflow (mehr) trägt. Das gilt für Fenster, die er selbst gestartet hat, und für Bereiche, deren Name mit `#<N>` beginnt, in Projekten, für die er schon einen Auftrag hatte. Geschlossen wird erst, wenn die Sitzung 10 Minuten ununterbrochen ruht: sie arbeitet nicht, kein Hintergrundlauf, keine offene Frage oder Wartevermerk, der Bildschirm ist lesbar, die Eingabezeile bleibt unverändert und die Sitzung ist allein im Bereich. Offen bleiben Frage-, Abnahme-, Epic- und Abschlussfenster, Fenster eines anderen Projekts und Fenster auf einem nicht erreichbaren Rechner. Grenzen: Ein liegengelassener, unveränderter Entwurf in der Eingabezeile hält das Fenster nur 10 Minuten. Eine Rückfrage als Fließtext erkennt er nur an `❗ Du:` oder an einem Fragezeichen am Zeilenende in der letzten Antwort. Steht darunter noch ein weiterer Meldungsblock der Sitzung, kann die Frage übersehen werden. Ist der Anfang einer langen Antwort nicht mehr auf dem Bildschirm, bleibt das Fenster offen. Ebenso bleiben Fenster auf einem Rechner offen, dessen `herdr` keine Fensterkennung oder keinen Änderungszähler (`terminal_id`, `state_change_seq`) meldet. Nach „nicht erreicht“ in der Abnahme schließt er auch das ruhende Fenster der alten Sitzung, obwohl die Aufgabe wieder offen ist, damit die Nacharbeit von selbst startet: tokenlos oder mit dem Workflow dieser Aufgabe in Phase 8 abgeschlossen, unter denselben Ruheregeln. Danach gibt er die Registrierung frei und startet genau eine neue Sitzung. Offen bleibt das alte Fenster nach „du entscheidest“, nach einem neuen Anlauf per `abnahme neu`, wenn seine letzte Antwort mit einer Frage endet, wenn die Sitzung noch in einer anderen Phase arbeitet und wenn er das Fenster erst nach dem „nicht erreicht“ kennengelernt hat (etwa weil der Rechner vorher nicht erreichbar war). Die neue Nacharbeitssitzung selbst bleibt offen.
6. **Verwaiste Registrierungen freigeben:** Steht an einer offenen Aufgabe deines Auftrags „hier arbeitet jemand“, aber keine Sitzung dazu ist zu sehen und keine startet gerade, wartet er 30 Minuten. Taucht die Sitzung in dieser Zeit wieder auf, beginnt die Frist von vorn. Danach gibt er die Registrierung frei und startet die Aufgabe neu, aber nur, wenn die Sitzung in `herdr` lief und jeder Rechner antwortet, auf dem sie zuletzt zu sehen war (auch ein Laptop); kennt er keinen solchen Rechner, müssen alle Rechner antworten. Ist das nicht sicher (Rechner aus, Rechnerliste unlesbar, Sitzung im Terminal oder in der Herdr-App), lässt er die Registrierung stehen und meldet die Aufgabe einmal als Störung; die Meldung entfällt, sobald die Sitzung wieder zu sehen oder die Registrierung frei ist. Unmittelbar vor der Freigabe prüft er das noch einmal; lebt die Sitzung wieder oder ist es nicht mehr sicher, gibt er nichts frei. Lief der Dienst länger als 10 Minuten nicht, beginnt die Frist neu; eine schon gemeldete Aufgabe bleibt gemeldet. Registrierungen aus der Cloud lässt er in Ruhe. Die Uhr überlebt einen Neustart des Dienstes; der Probelauf ändert sie nicht.

## Was er von dir braucht

Freigaben tippst du weiterhin selbst, in der Sitzung der Aufgabe. Bei einem unklaren Fall öffnet er genau eine Sitzung, die den Fall klärt und dir höchstens eine Frage stellt. Steht ein Vorhaben still oder lässt es sich nicht lesen, gilt als Issue des Falls beim Epic das Epic, bei der Kette das erste offene Glied: dort stehen das Ergebnis der Klärung und, nach drei Klärungen ohne Ergebnis, eine Frage an dich, und das Vorhaben zeigt „wartet auf dich“. Schreib dort einen Kommentar, der mit „nochmal“ beginnt, damit er es erneut versucht; schließ das Issue deswegen nicht. Antworte mit `bestätigt` oder deinen Einwänden, wenn er ein fertiges Epic vorstellt.

Auch eine Sitzung, die keinen Workflow (mehr) trägt, meldet er dir, wenn er ihre Aufgabe kennt (Nummer in Ordner, Titel oder Bereichsname, sonst das Fenster, das er selbst gestartet hat): eine offene Frage als „wartet auf dich“, eine Sitzung, die ruht und sich länger nicht ändert, als steht oder hängt; eine arbeitende oder eine mit Hintergrundlauf erst nach drei Stunden. Als steht oder hängt meldet er sie nicht, solange dieselbe Aufgabe noch eine Sitzung mit Workflow hat oder ihr Workflow schon ausgeliefert ist (Registrierung am Issue in Phase 8 freigegeben); eine offene Frage meldet er trotzdem. Anstoßen, wecken oder schließen tut er bei ihr nichts.

Hat eine Aufgabe ihren letzten Workflow-Schritt hinter sich, wartet ihre Sitzung aber noch auf die Auslieferung (ein Befehl läuft im Hintergrund, sie hat vermerkt, worauf sie wartet, sie arbeitet noch oder hat eine Uhrzeit zum Weitermachen genannt), meldet er für das Vorhaben keinen Stillstand. Das gilt höchstens drei Stunden lang, ab der letzten Änderung der Sitzung; eine genannte Uhrzeit gilt bis zu dieser Uhrzeit. Danach meldet er den Stillstand wie sonst nach 15 Minuten.

**Sitzung ohne Kennung:** Läuft eine Sitzung ohne Workflow in einem Bereich, dessen Name auf `#<N>` endet (etwa „Fundament #85“), gilt Aufgabe #N als besetzt und er startet sie nicht noch einmal. Wäre die Aufgabe sonst startbereit, schreibt er dazu einmal je Fenster und Aufgabe die Meldung „Sitzung ohne Kennung auf <Rechner>: Sie gehört offenbar zu Aufgabe #N, ist dafür aber nicht angemeldet …“ nach `dirigent.log`. Abhilfe: Gehört die Sitzung wirklich zu #N, hänge am Ende des Bereichsnamens die Marke `· #N` an (etwa „Fundament · #85“), dann ist sie angemeldet und die Meldung entfällt. Gehört sie nicht dazu, schließe die Sitzung; danach startet er die Aufgabe selbst. Die Marke `· #N` geht jeder anderen Nummer vor (Ordner, Titel, Anfang des Bereichsnamens). Grenzen: Jede Zahl mit `#` am Ende des Bereichsnamens zählt als Aufgabennummer, auch eine Epic- oder PR-Nummer; dann hilft ebenfalls die Marke mit der richtigen Nummer. Die Meldung wird nicht aktiv zugestellt, und Fenster schließt er wegen einer Nummer am Namensende nicht.

## Nachsehen

Alles liegt in `~/.openspec/dirigent/`: `dirigent.log` (was er getan hat), `auftraege.json` (Aufträge), `wartet.json` (was auf dich wartet), `abnahmen.json` (Prüfergebnisse), `fenster.json` (gemerkte Fenster und ihre Aufgabe), `lagebild.json` (der ganze Stand), `kennungen.json` (vergebene Kennungen).

### Lagebild

Nach jedem Lauf schreibt er `lagebild.json`: je Vorhaben jede Aufgabe genau einmal mit Kennung (`A1`, `A2`, …), Titel, Zustand, Phase, Modell, Rechner und seit wann der Zustand gilt; dazu die Rechner mit freien Plätzen und die letzten 50 Ereignisse (gestartet, wartet auf dich, Störung, fertig, Vorhaben fertig, sonstiger Wechsel). Was er startet, kommt aus genau dieser Zuordnung. Die Seitenleiste zeichnet nur diese Datei.

| Zustand | Bedeutung |
|---|---|
| arbeitet | eine Sitzung arbeitet daran (auch ohne Workflow) oder sie wurde gerade gestartet |
| steht | die Sitzung ruht, oder die Aufgabe ist nur registriert, ohne sichtbare Sitzung |
| wartet auf dich | offene Frage, Abnahme, Epic-Abnahme, Stillstand oder Störung |
| ausgeliefert | geliefert, Abschluss oder Abnahme offen |
| als Nächstes | startet, sobald ein Platz frei ist |
| wartet | wartet auf eine andere Aufgabe (die Zeile nennt sie), ist zurückgestellt oder nach Fehlstarts gesperrt |
| hängt fest | wartet auf eine Aufgabe, die zu keinem angemeldeten Vorhaben gehört (die Zeile nennt nur diese) |
| fertig | erledigt |

Konnte er die Aufgaben eines Epics noch nie ermitteln, könnte ein Vorgänger aus dessen Repo dazugehören; solche Aufgaben bleiben auf „wartet“. Ein leeres Epic, eine Kette oder ein Epic in einem anderen Repo hält „hängt fest“ nicht auf.

Jede Aufgabe behält ihre Kennung; eine Kennung wird nie zweimal vergeben. Antwortet GitHub oder herdr für ein Vorhaben nicht, bleiben seine letzten Zeilen mit ihrer Uhrzeit stehen und es ist als Ausfall markiert. Lief eine noch offene Aufgabe zuletzt auf einem Rechner, der jetzt nicht erreichbar ist, startet er sie nicht anderswo neu und meldet für ihr Vorhaben keinen Stillstand. Meldest du ein Vorhaben aus einer herdr-Sitzung an, merkt er sich deren Bereich (`bereich`); die Seitenleiste dieses Bereichs zeigt dann alle dort angemeldeten Vorhaben.

Die Seitenleiste läuft auch auf anderen Rechnern. Nach jedem Schreiben legt der Dienst deshalb eine Kopie unter `~/.openspec/dirigent/lagebild.json` auf jedem Rechner der Rechnerdatei mit `ssh`-Eintrag ab, außer auf seinem eigenen; nur Rechner, die im Lagebild gerade als erreichbar stehen (ein ausgeschalteter mobiler Rechner bekommt keinen Versuch) (ssh ohne Rückfrage, Zeitgrenze, erst temporäre Datei, dann umbenannt; bricht die Übertragung ab, bleibt die alte Datei stehen). In der Kopie ist `bereich` leer, weil Bereichskennungen nur auf dem Rechner des Dienstes gelten. Scheitert eine Kopie, steht eine Zeile im `dirigent.log`; der Lauf geht weiter, und solche Zeilen lösen keine Störungs-Sitzung aus.

Die Ticket-Spalte der Herdr-App zeigt im Abschnitt „Lagebild“ das Epic der fokussierten Sitzung aus dieser Datei (#1118, Bedienung in `docs/bedienung.md`). Sie liest die Datei direkt vom Rechner des Dienstes (`herdr_app_leiste.py einrichten --dirigent <Rechner>`), nicht die Kopie, und fragt selbst nichts nach. Epic-Namen stehen nicht in der Datei; die Spalte zeigt deshalb Nummer und Repo („Epic #200 kassenbuch“).

`dirigent.py lage` zeigt die Datei, ohne selbst nachzufragen. Ist sie 6 Minuten alt, steht darüber „VERALTET, Stand vor N Min“, ab 15 Minuten „Dienst steht“, fehlt sie, „Kein Lagebild vorhanden“. Sind die freien Plätze eines Rechners nicht bekannt, steht dort „unbekannt“.

### Lagebild in der Leitstand-Sitzung

Die Sitzung, aus der du ein Vorhaben mit `/dirigent` angemeldet hast, bekommt das Lagebild ihrer eigenen Vorhaben bei jeder deiner Nachrichten mitgeliefert; dazu ist nichts weiter nötig. Sie erkennt sich an ihrem herdr-Bereich (`bereich` in `auftraege.json`); weitere Sitzungen im selben Bereich (etwa die Nachfolgerin nach einer Übergabe) bekommen es auch.

- Bei der ersten Nachricht: Stand und alle Zeilen ihrer Vorhaben mit Kennung und Zustand (höchstens 1500 Zeichen).
- Danach nur, was sich an Zustand, Phase, Grund oder Warten geändert hat (höchstens 600 Zeichen); Uhrzeit, Dauer und Modell zählen nicht. Hat sich nichts geändert, kommt genau eine Zeile.
- Passt nicht alles hinein, kommt zuerst, was auf dich wartet, dann was festhängt oder steht; der Rest steht als „+N weitere: `dirigent.py lage`“ und gilt als gemeldet.
- Ist ein Vorhaben fertig und vom Dienst abgemeldet (Zeile `abmelden` im `dirigent.log` oder Ereignis `vorhaben_fertig` im Lagebild, jeweils jünger als die erste Sichtung in der Sitzung), kommt das einmal. Ein nur abgebrochenes Vorhaben (`auftrag remove`) verschwindet ohne Meldung, sobald das Lagebild es nicht mehr führt. Bleibt keines, schweigt der Hook.
- Zeilen eines Vorhabens mit Ausfall tragen wie bei `dirigent.py lage` „(Ausfall, Stand HH:MM)“; beginnt oder endet ein Ausfall, gilt das als Änderung.
- Vorhaben anderer Bereiche kommen nicht vor. Ist das Lagebild veraltet, steht der Dienst oder fehlt die Datei, steht derselbe Hinweis wie bei `dirigent.py lage` dabei.

Was die Sitzung schon gesehen hat, merkt sich der Hook in `gelesen/<Sitzung>.json` im Ordner des Dienstes. Er liest nur `lagebild.json`, `auftraege.json` und (als Fertig-Nachweis) `dirigent.log`, fragt weder GitHub noch herdr und hält die Nachricht nie auf.

## Neuer Dirigent in der Herdr-App (Erprobung)

Der neue Dirigent ist ein Programm ohne Sprachmodell, das ein Epic in der neuen Herdr-App abarbeitet. Er läuft als eigenes Terminal der App, eines je Epic; der alte Dirigent bleibt daneben unverändert.

```sh
python3 <Plugin>/core/hooks/dirigent_herdr.py <Repo> '#<Epic>'
```

**Was er tut:** Er hat genau einen Platz je Epic. Spätestens jede Minute, und sobald sich eine seiner Sitzungen ändert (`hc events`), plant er neu:

1. **Starten:** die erste bereite Aufgabe in Epic-Reihenfolge (dieselbe Regel wie beim alten Dirigenten, also auch „wartet auf #N“, „blocked by #N“ und eine Zeile „Voraussetzung: #N“ bzw. „Voraussetzungen: #N, #M + #K und #L“; Nummern in Klammertexten oder Linkzielen zählen nicht, „Keine Voraussetzung: …“ gar nicht), als Claude-Sitzung im eigenen Bereich (`hc run --bg --outlive-parent`, ohne Shell). Der Startauftrag beginnt mit dem vollen Befehlsnamen `/agent-os-openspec:klaeren #<N> Auftraggeber dirigent` (bis #1159: `/agent-os-openspec:00-intake #<N>`; zum Weiterschalten siehe „Schritte einer Aufgabe“). Die Sitzung trägt die Labels `openspec.dirigent_ticket=<Repo>#<N>`, `openspec.epic=<Repo>#<Epic>` und `openspec.ticket=<N>`. Die nächste Aufgabe startet erst, wenn der Platz frei ist.
   - **Arbeitsordner (#1111):** Aufgaben- und Prüfsitzungen starten in dem Ordner, der in `rechner.json` beim Rechner unter `ordner` für das Repo steht, nie ersatzweise im Repo-Ordner. Hat der Rechner `ordner`-Einträge, aber keinen für das Repo, startet dort keine Sitzung. Nur ein Rechner ganz ohne `ordner` nimmt den Standardordner (`~/<Repo>` bzw. `~/Developer/<Repo>`).
   - **Unbekannt ist nicht frei (#1164):** Lässt sich eine Voraussetzung außerhalb des Epics bei GitHub nicht abfragen, startet er die Aufgabe nicht (der alte Dirigent wertet sie weiter als erledigt).
   - **Repo und Nummer (#1090):** Ein Unter-Issue aus einem anderen Repo mit derselben Nummer ist eine andere Aufgabe; Start, Beenden und Meldungen lesen immer den Eintrag aus dem eigenen Repo.
2. **Belegt:** Eine Aufgabe gilt als belegt, solange ein lebendes Terminal sie als Label trägt (`openspec.dirigent_ticket` oder `openspec.ticket` in einem Ordner desselben Repos). Er startet sie dann nicht. Ist eine bereite Aufgabe des Epics durch eine fremde Sitzung belegt, startet er auch keine andere.
   - **Von Hand gestartete Sitzung zuordnen (#1088):** Arbeitest du selbst an einer Aufgabe des Epics, gib deinem Terminal im Ordner des Repos das Label `openspec.ticket=<N>` (oder `openspec.dirigent_ticket=<Repo>#<N>`), zum Beispiel `hc label <Terminal> openspec.ticket=12`. Ohne das Epic-Label `openspec.epic` bleibt es dein Terminal: Er zählt #N als belegt, startet sie nicht und beendet das Terminal nie, auch nicht, wenn das Issue erledigt ist.
3. **Wiederfinden:** Seine Sitzungen überleben ihn. Nach einem Neustart findet er sie über ihr Label wieder und startet sie nicht doppelt. Eine Übergabe-Nachfolgerin (`OPENSPEC_HANDOFF_PREV_PANE` im Startbefehl) übernimmt er per Label.
4. **Startfrist:** Meldet eine seiner Sitzungen 3 Minuten nach dem Start weder Status noch Workflow-Label, beendet er sie und startet sie einmal neu. Höchstens zwei Starts je Aufgabe ohne Abschluss: Auch eine Sitzung, die verschwindet, oder ein gescheitertes `hc run` zählt als Start. Danach startet diese Aufgabe nicht mehr, er sagt das in einer Zeile und macht mit der nächsten bereiten Aufgabe weiter.
5. **Beenden:** Ist das Issue seiner Sitzung geschlossen und steht sie seit mindestens 60 Sekunden auf `idle` oder `done`, beendet er sie. Fremde Terminals beendet er nie.
6. **Ende:** Sind alle Aufgaben des Epics geschlossen und abgenommen und keine seiner Sitzungen läuft mehr, prüft er das ganze Epic (siehe „Epic vorstellen“). Erst wenn das Epic geschlossen oder zurückgestellt ist, endet er mit einer Zeile (in einem Terminal bleibt er danach bis zu deiner Eingabe offen, siehe unten). Unter-Issues aus anderen Repos startet er nie; sie halten auch das Ende nicht auf.

**Was er verweigert (startet nichts):** Er läuft nicht, wenn der alte Dirigent das Epic führt, also `epic:<Repo>#<Epic>` oder eine Kette mit einer Aufgabe des Epics in `lagebild.json` oder `auftraege.json` steht. Fehlt das Lagebild oder ist es 15 Minuten oder älter, gilt der alte Dirigent als nicht aktiv (#1154): Dann prüft er nur `auftraege.json`, und dessen Plätze zählen nicht. Er läuft auch nicht, wenn ein anderes lebendes Terminal dasselbe Epic führt (Label `openspec.dirigent`, das er beim regulären Ende und bei Strg-C wieder entfernt, bei SIGTERM und SIGHUP aber stehen lässt, siehe Label-Vertrag; zählt nur, solange dort erkennbar noch `dirigent_herdr.py` läuft). Bei zweien gewinnt die kleinere Terminalnummer. Diese Prüfung wiederholt er in jeder Runde. Antwortet `hc` oder GitHub nicht lesbar, startet und beendet die Runde nichts. Ein Epic ohne Unter-Issues zählt ebenfalls als nicht lesbar.

**Schritte einer Aufgabe (#1159):** Eine Aufgabe läuft in Rollen-Sitzungen (`/klaeren`, `/bauen`, `/pruefen`, siehe `docs/befehle/rollen.md`). Er startet sie mit dem Zusatz `Auftraggeber dirigent`: Die Sitzung schickt kein `hc send`, schließt sich nicht selbst und liefert nicht aus, sie beendet nur ihren Zug. Den nächsten Schritt liest er aus dem Workflow-Stand (laufend vor archiviert, jüngster gewinnt):

- Phase 1 bis 3: klären; liegt eine Spec ohne Freigabe vor, steht er unter „Needs you“ (gib die Spec frei). Eine automatische Freigabe (`by=auto`) zählt hier nicht, er fragt dich.
- Phase 4 bis 6 nach deiner Freigabe: bauen. Phase 6b und 7: prüfen. Zweimal BROKEN: „Needs you“.
- Code fertig, letztes Urteil VERIFIED, Auslieferung offen: Er liefert selbst aus, ohne Sprachmodell (`ship.py --merge squash` im Arbeitsordner, vorher Kommentar `Ausliefern: Start <Zeit>` im Issue). Scheitert das, startet er einmal `/agent-os-openspec:60-validate #<N>`, die behebt und ausliefert. Scheitert es erneut, steht er unter „Needs you“; ein Kommentar `Ausliefern: neu` setzt zurück.
- Ausgeliefert: fertig. Den Liefer- und Deploy-Stand zeigt er auch aus archivierten Ständen, bis er `done` ist; `failed` steht unter „Needs you“. `workflow.py plan` ohne aktiven Workflow zeigt den jüngsten archivierten Workflow mit offenem Stand.

Jede Sitzung trägt das Label `openspec.dirigent_schritt=<Schritt>`. Passt es nicht mehr zum Stand und ruht die Sitzung, beendet er sie und startet den nächsten Schritt; die Startversuche zählen dann neu. Fehlt im Stand `ablauf=rollen` (kurzer Weg), schaltet er nichts weiter. Lässt sich der Stand nicht lesen, startet diese Aufgabe nicht. Einzelne Aufgabe ohne Epic: `dirigent_herdr.py <Repo> '#<N>' --aufgabe` (Abnahme bleibt, die Epic-Prüfung entfällt).

Grenzen: Was er sich merkt (Starts je Aufgabe, aufgegebene Aufgaben, Vorgängerinnen für Übergaben), lebt nur im laufenden Programm. Nach einem Neustart zählt er die Starts von vorn, und er sieht nur lebende Terminals (`hc ls`), keine schon beendeten.

**Label-Vertrag (#1255):** Ein Wächter auf dem Server (henemm-infra#798) erkennt abgestürzte Dirigent- und Leitstand-Sitzungen an ihren Terminal-Labels und ersetzt sie genau einmal. Dafür gilt: Ein Absturz hinterlässt die Labels, ein bewusstes Ende räumt sie ab.

| Label | Gesetzt von | Bedeutung | Bei bewusstem Ende | Bei Absturz |
|-------|-------------|-----------|--------------------|-------------|
| `openspec.rolle` | Leitstand beim Start | Sitzung ist ein Leitstand | geleert (leer = bewusst beendet; per `/exit` räumt das der SessionEnd-Hook `leitstand_ende.py` ab, `/clear` nicht) | bleibt stehen |
| `openspec.stand` | Leitstand | führendes Issue `<N>` (nicht `openspec.epic`, das den Dirigenten auslösen würde) | irrelevant, da Rolle leer | bleibt stehen |
| `openspec.dirigent` | `dirigent_herdr.py` | Terminal führt `<Repo>#<Epic>` | entfernt (reguläres Ende und Strg-C) | bleibt stehen, auch bei SIGTERM und SIGHUP |

Ein stehengebliebenes `openspec.dirigent` sperrt keinen neuen Dirigenten aus: Es zählt nur, solange im Terminal `dirigent_herdr.py` läuft. Ein hartes Ende (SIGKILL, Rechner aus) räumt nichts ab und gilt als Ausfall.

**Was du in der Herdr-App siehst (#1151):** Sein Terminal zeigt einen eigenen Status. Normal steht er auf „arbeitet“. Braucht er dich, steht er unter „Needs you“, mit einer kurzen Zeile, worum es geht:

- **Eine Sitzung fragt:** „#12 fragt im Terminal t4b: …“ mit dem Text der Frage (bei einem Fehler der Sitzung: „#12 meldet einen Fehler im Terminal t4b“). Antworte **in dem genannten Terminal**, nicht beim Dirigenten; er tippt nie in eine Sitzung. Einzige Ausnahme ist das Fortsetzen eigener Sitzungen nach dem Nutzungslimit (siehe „Plätze und weitere Rechner“). Das gilt auch für Sitzungen, die nicht er gestartet hat, die aber eine Aufgabe des Epics bearbeiten. Ist die Frage beantwortet, steht er wieder auf „arbeitet“.
- **Eine Aufgabe startet nicht mehr** (zwei Starts ohne Erfolg): Tippe im Terminal des Dirigenten eine beliebige Zeile und Enter, dann versucht er es neu.
- **Eine seiner Sitzungen ruht seit 15 Minuten**, obwohl die Aufgabe noch offen ist (er nennt Nummer und Terminal): Schau dort nach. Arbeitet sie wieder, oder tippst du beim Dirigenten eine Zeile, verschwindet die Meldung; die 15 Minuten zählen dann neu.
- **Eine seiner Sitzungen arbeitet seit über 3 Stunden ohne Statuswechsel:** Sie hängt vermutlich. Kürzer gilt als normal, auch wenn nur noch ein Befehl im Hintergrund läuft. Eine Zeile beim Dirigenten setzt die 3 Stunden zurück.
- **Ohne Aufgabennummer:** Seit 15 Minuten ist keine Aufgabe startbar (wartet auf einen Vorgänger, einen offenen PR, ist zurückgestellt oder fremd belegt; eine fremde Sitzung hält die Meldung nur auf, solange ihre Aufgabe offen ist und sie nicht ruht), oder `hc` bzw. GitHub sind seit 15 Minuten nicht lesbar. Darf er das Epic nicht führen (siehe „Was er verweigert“ oben), meldet er das sofort. Verweigert er schon am Start, wartet er im Terminal: Eine Zeile lässt ihn neu prüfen. Ohne Terminal (Pipe, Test) endet er wie bisher mit Exit 1.
- **Epic prüfen:** Das Ziel des Epics ist erreicht und wartet auf deine Bestätigung, oder es ist nicht erreicht, oder die Prüfung blieb ohne Ergebnis (siehe „Epic vorstellen“).
- **Fertig:** Ist das Epic bestätigt und geschlossen (oder zurückgestellt), steht er auf „erledigt“ und bleibt offen, bis du eine Zeile tippst. Ohne Terminal endet er sofort.

Eine Zeile zählt, egal ob du sie direkt tippst oder per `hc send` schickst (steht er unter „Needs you“, nimmt `hc send` sie nur mit `--force` an). Eine Zeile beendet nie eine Sitzung.

**Abnahme je geschlossener Aufgabe (#1152):** Ein geschlossenes Issue heißt noch nicht „erledigt“. Nach jeder Schließung startet er eine frische Prüfsitzung, die das eigentliche Ziel am laufenden Stand prüft (Auftrag wie beim alten Dirigenten) und ihr Urteil als Kommentar ins Issue schreibt.

- **Ablauf:** Vor jeder neuen Umsetzung prüft er höchstens eine geschlossene Aufgabe. Er schreibt zuerst die Startmarke ins Issue und startet dann die Prüfsitzung (Labels `openspec.dirigent_pruefung=<Repo>#<N>` und `openspec.dirigent_epic=<Repo>#<Epic>`, ohne `openspec.ticket`). Sie hält den Platz des Epics wie eine Umsetzung. Er beendet sie, wenn ihr Urteil im Issue steht und sie seit 60 Sekunden ruht, wenn sie nach 3 Minuten nichts meldet, oder sofort, wenn du das Issue während der Prüfung selbst geschlossen, zurückgestellt oder als „nicht geplant“ geschlossen hast.
- **Erreicht:** Die Aufgabe gilt als erledigt, Nachfolgerinnen werden bereit.
- **Erstes „nicht erreicht“:** Er gibt die alte Registrierung am Issue frei, kommentiert `Abnahme: wieder geöffnet`, öffnet das Issue und startet die Umsetzung neu (die Startversuche zählen von vorn). Scheitert nur das Öffnen, versucht der nächste Lauf allein das Öffnen.
- **Zweites „nicht erreicht“:** Er öffnet nicht noch einmal, kommentiert `Abnahme: PO entscheidet` und steht unter „Needs you“: „#12 wurde zweimal nicht erreicht …“. Die Aufgabe startet nicht, das Epic endet nicht.
- **Ohne Ergebnis:** Steht 30 Minuten nach der Startmarke kein Urteil im Issue und lebt keine Prüfsitzung mehr, meldet er „Abnahme von #12 ohne Ergebnis“ unter „Needs you“. Er öffnet nichts und prüft nicht von selbst neu.
- **Warten bis zu einem Zeitpunkt (#1189):** Ist der Nachweis erst ab einem Zeitpunkt möglich (etwa nach dem nächsten Cron-Lauf), kommentiert die Prüfsitzung statt eines Urteils als erste Zeile `Abnahme: warten bis <ISO-Zeit mit Zone>` (z. B. `2026-12-19T07:45:00+01:00`). Vor dem Zeitpunkt startet er nichts neu, meldet weder „ohne Ergebnis“ noch „keine Aufgabe startbar“ und beendet die ruhende Prüfsitzung; unter den Gründen (nicht unter „Needs you“) steht „Abnahme von #12 wartet bis <Zeit>“, das Epic endet nicht. Ab dem Zeitpunkt schreibt er eine neue Startmarke und startet eine frische Prüfsitzung; der alte Warte-Kommentar zählt dann nicht mehr. Es zählt nur der jüngste Warte-Kommentar nach der Startmarke von einem Autor mit Schreibrecht; ohne Zone oder unlesbar wird er ignoriert, ein Urteil geht dem Warten vor.
- **Nie geprüft:** offene Issues, als „nicht geplant“ geschlossene, zurückgestellte (Label `status:deferred` oder Kommentar `Abnahme: zurückgestellt`) und alles, was vor dem Stichtag geschlossen wurde. Den Stichtag schreibt er beim ersten Lauf einmal als Kommentar ins Epic; maßgeblich ist die Zeit, zu der GitHub den Kommentar angelegt hat.
- **Zurückstellung aufheben:** Das Label `status:deferred` wirkt, bis du es entfernst; `Abnahme: neu` hebt es nicht auf. Ein Kommentar `Abnahme: neu` hebt nur eine Zurückstellung per Kommentar `Abnahme: zurückgestellt` auf, die davor steht.

Der Stand steht nur in Kommentaren im Issue, deren erste Zeile ein Marker ist; es zählen nur Kommentare von Autoren mit Schreibrecht (Owner, Member, Collaborator). So überlebt er jeden Neustart, und keine Prüfung startet doppelt.

| Marker (erste Zeile) | Wo | Bedeutung |
|---|---|---|
| `Abnahme: Stichtag <Zeit>` | Epic | Was vorher geschlossen wurde, wird nie geprüft |
| `Abnahme: Start <Zeit>` | Aufgabe | Prüfung begonnen; nur Urteile danach zählen |
| `Abnahme: erreicht` / `Abnahme: nicht erreicht` | Aufgabe | Urteil der Prüfsitzung |
| `Abnahme: warten bis <ISO-Zeit mit Zone>` | Aufgabe, von der Prüfsitzung | Nachweis erst ab dann möglich |
| `Abnahme: wieder geöffnet` | Aufgabe | Einmal wieder geöffnet |
| `Abnahme: PO entscheidet` | Aufgabe | Zweimal nicht erreicht, du bist dran |
| `Abnahme: neu` | Aufgabe, von dir | Neuer Anlauf, der Zähler beginnt von vorn |
| `Abnahme: zurückgestellt` | Aufgabe, von dir | Keine Prüfung und keine Frage, bis ein späteres `Abnahme: neu` |

**Was du tun kannst:** Einen neuen Anlauf (nach „PO entscheidet“, „ohne Ergebnis“ oder einer Zurückstellung per Kommentar) startest du allein mit einem Kommentar `Abnahme: neu` im Issue; bei Label `status:deferred` entfernst du zuerst das Label; eine Zeile im Terminal des Dirigenten bewirkt das nicht. Willst du eine Aufgabe ohne Prüfung abschließen, schließe sie als „nicht geplant“ oder kommentiere `Abnahme: zurückgestellt`. Schließt du ein Issue während einer laufenden Prüfung selbst, bleibt es zu und gilt als erledigt. Kann er GitHub nicht lesen oder nicht schreiben, öffnet und startet er in dieser Runde nichts und sagt das in einer Zeile.

**Plätze und weitere Rechner (#1153):** Mit einer `rechner.json` laufen mehrere Sitzungen nebeneinander, so viele, wie die Rechner Plätze haben, auch auf anderen Rechnern (`hc run --on`).

- **Reihenfolge:** Er nimmt den ersten Rechner der Datei mit freiem Platz; Entwicklungssitzungen laufen also bevorzugt dort, weiter hinten stehende Rechner sind der Ersatz. Mit dem Label `ort:<Rechner>` am Issue läuft die Aufgabe nur auf diesem Rechner; ist er voll, startet sie nirgends (eine Zeile im Protokoll sagt warum).
- **Ordner je Rechner:** Auf einem anderen Rechner startet er nur, wenn dort ein Ordner für das Repo eingetragen ist und das Repo nicht ausgenommen ist. Sonst hat der Rechner für dieses Repo keinen Platz.
- **Was einen Platz belegt:** seine eigenen Sitzungen und Prüfsitzungen, Sitzungen anderer Dirigenten, sonstige arbeitende Claude-Terminals und das, was der alte Dirigent laut Lagebild dort hält. Fremde Sitzungen beendet er nie.
- **Mehrere Dirigenten:** Jeder Start zählt unter einer Dateisperre (`plaetze.lock` im Ordner des Dienstes) frisch nach, damit zwei Dirigenten einen Rechner nicht überbelegen.
- **Verbindungsabriss:** Ist ein Rechner nicht erreichbar (`hc ls` führt ihn nicht als `connected`; Rechner mit `mobil: true` sind ausgenommen), startet und beendet er dort nichts. Aufgaben mit bekanntem Ort starten nicht doppelt; nach der Rückkehr findet er die Sitzungen über ihre Labels wieder.
- **Hohe Auslastung:** Ist ein Rechner stark ausgelastet, startet dort nichts Neues; laufende Sitzungen bleiben. Lässt sich die Auslastung nicht messen, sperrt nichts.
- **Prüfsitzungen** laufen weiter auf dem Steuerrechner und brauchen dort einen freien Platz.

**Nutzungslimit:** Meldet eine seiner Sitzungen im Bildschirm ein Limit mit Rücksetzzeit, startet auf diesem Rechner bis dahin nichts Neues (auch keine Prüfung); andere Rechner laufen weiter. Nach der Rücksetzzeit schickt er einmal „weitermachen“ an diese eigene Sitzung, danach eine Weile nichts mehr. Eine Meldung, deren Zeit beim ersten Sehen schon vorbei ist, sperrt nicht; die ruhende Sitzung bekommt trotzdem einmal das „weitermachen“. Fremde Sitzungen bleiben unangetastet. Hält die Sperre eine Aufgabe mehr als 15 Minuten nach der Rücksetzzeit fest, steht das unter „Needs you“.

Grenzen: Mehrere Steuerrechner teilen die Sperre nicht, ein Rechner kann dann überbelegt werden; eine Überbelegung nimmt er nicht zurück, und der alte Dirigent sieht die Sitzungen des neuen nicht. Ohne `rechner.json` gilt wie bisher ein Platz je Epic auf dem eigenen Rechner.

**Epic vorstellen (#1188):** Sind alle Aufgaben abgenommen, ist das Epic selbst noch nicht fertig. Er prüft dann das Ziel des ganzen Epics am laufenden Stand, stellt dir das Ergebnis vor und schließt das Epic erst nach deiner Bestätigung.

- **Ablauf:** Er schreibt zuerst `Epic: Start <Zeit>` ins Epic und startet dann, wenn auf dem Steuerrechner ein Platz frei ist, genau eine Prüfsitzung (Label `openspec.dirigent_epic_pruefung=<Repo>#<Epic>`, ohne `openspec.ticket`). Sie prüft Ziel und „Fertig, wenn“ des Epics, setzt nichts um, öffnet und schließt nichts und schreibt genau einen Kommentar `Epic: erreicht` oder `Epic: nicht erreicht` mit dem Beleg darunter.
- **Erreicht:** Er steht unter „Needs you“: „Epic #<N>: Das Ziel ist am laufenden Stand erreicht, Beleg steht im Epic. Bestätige mit `Epic: bestätigt`.“ Nach deinem Kommentar `Epic: bestätigt` schreibt er `Epic: abgeschlossen`, schließt das Epic und endet. Scheitert das Schließen, versucht der nächste Lauf nur das Schließen.
- **Nicht erreicht:** Er öffnet nichts und prüft nicht von selbst neu, sondern steht unter „Needs you“. Füge dem Epic Aufgaben hinzu und kommentiere `Epic: neu`, oder schließe das Epic selbst.
- **Ohne Ergebnis:** Steht 30 Minuten nach der Startmarke kein Urteil im Epic und lebt keine Prüfsitzung mehr, meldet er „Prüfung des Epics ohne Ergebnis“. Ein neuer Anlauf nur mit `Epic: neu`.
- **Prüfsitzung beenden:** wenn ihr Urteil im Epic steht und sie seit 60 Sekunden ruht, wenn sie nach 3 Minuten nichts meldet, und sofort, wenn das Epic geschlossen oder zurückgestellt ist.
- **Zurückgestellt:** Mit Label `status:deferred` am Epic oder Kommentar `Epic: zurückgestellt` prüft und fragt er nicht, er endet. Das Label wirkt, bis du es entfernst; `Epic: neu` hebt nur eine Zurückstellung per Kommentar auf.
- **GitHub-Fehler:** Kann er das Epic nicht lesen, nicht kommentieren oder nicht schließen, startet, schreibt und schließt er in dieser Runde nichts und sagt das in einer Zeile.

| Marker (erste Zeile, im Epic) | Von | Bedeutung |
|---|---|---|
| `Epic: Start <Zeit>` | Dirigent | Prüfung begonnen; nur Urteile danach zählen |
| `Epic: erreicht` / `Epic: nicht erreicht` | Prüfsitzung | Urteil, darunter der Beleg |
| `Epic: bestätigt` | du | Bestätigung; erst danach schließt er das Epic |
| `Epic: abgeschlossen` | Dirigent | Vor dem Schließen geschrieben |
| `Epic: zurückgestellt` | du | Keine Prüfung und keine Schlussfrage |
| `Epic: neu` | du | Neuer Anlauf; alles davor zählt nicht mehr |

Es zählen nur Kommentare von Autoren mit Schreibrecht, maßgeblich ist die Zeit von GitHub. Ein Epic wird nie ohne `Epic: bestätigt` geschlossen. Endgültige Stände merkt er sich nur bis zum Neustart.
