# Adversary Dialog — feat-1172-braucht-dich
Spec: docs/specs/modules/herdr-app-braucht-dich.md
Datum: 2026-12-18 08:35

## Checkliste
- [x] **Input:** Live-Daten der App je Rechner; beim Skript ein Unterbefehl und HERDR_APP_HOME.
- [x] **Output:** Liste der wartenden Einträge mit Antwortknöpfen; Skript legt Layout und Mod an oder entfernt sie.
- [x] **Side effects:** Antworten gehen per `hc send`/`hc keys` an genau die Sitzung des Eintrags, nur auf Klick oder Eingabe des PO. Das Skript schreibt nur `layouts/braucht-dich.json` und `mods/braucht-dich`.
- [x] **AC-1:** Given Sitzungen im Schritt `approved`, `go`, `override` und „Test möglich“ / When das Modell die Einträge bildet / Then erscheinen Art, Fragetext und Antwortwort wörtlich wie in der Tabelle (Freigabe, Ausnahme, Gerätetest)
- [x] **AC-2:** Given ein Dialog mit Antworten (eine empfohlen), eine Erlaubnis, eine Frage ohne Antworten und `turn=du` ohne Fußzeile / When Einträge gebildet werden / Then entstehen Auswahl, Erlaubnis und Frage mit den Fragetexten der Tabelle und „empfohlen“ an der richtigen Antwort
- [x] **AC-3:** Given Sitzungen mit Meldung des Plugins (`blocked`, `app=openspec`), auch bei widersprechendem Label, mit Fußzeile `❗ Du` (auch ohne Label), mit `✅` trotz Label `du`, nur Label und nur Dialog, sowie eine Fußzeile vor der letzten Eingabe des PO / When Einträge gebildet werden / Then zählt jede Quelle einmal je (Adresse, `turn`), die Meldung ergibt dieselbe Art wie die Fußzeile und keinen Dialog, Meldung und Fußzeile gehen dem Label vor und die veraltete Fußzeile zählt nicht
- [x] **AC-4:** Given Einträge mit unterschiedlich vielen wartenden Sitzungen und Lagebild-Zeilen mit `wartet_auf` / When sortiert wird / Then steht N absteigend vorn, bei Gleichstand die längste Wartezeit, „hält N auf“ erscheint erst ab 2, und ohne Lagebild-Datei zählen nur Sitzungen
- [x] **AC-5:** Given zwei Sitzungen im Projekt kassenbuch mit gleicher Frage (nur Groß/Klein und Satzzeichen verschieden) und gleichen Antworten, eine sinngleiche anders formulierte Frage und zwei Freigaben im Projekt wetterfrosch / When zusammengefasst wird / Then ergeben die zwei gleichen Fragen einen Eintrag, die anders formulierte bleibt getrennt und die Freigaben bleiben zwei Einträge
- [x] **AC-6:** Given ein zusammengefasster Eintrag und ein Stub für `hc` / When geantwortet wird / Then wird je Sitzung einzeln geprüft und gesendet, und scheitert eine, bleibt der Eintrag nur für diese
- [x] **AC-7:** Given ein Eintrag, dessen Sitzung sich laut `hc get` in Zustand, `turn` oder `msg` geändert hat / When geantwortet wird / Then erscheint „Hat sich erledigt“ und `hc send` und `hc keys` werden nicht aufgerufen; bei unverändertem Zustand wird einmal gesendet
- [x] **AC-8:** Given ein Texteintrag und ein Auswahleintrag / When geantwortet wird / Then lautet der Aufruf `hc send --json <address> <Text>` ohne `--force`, bei `blocked` mit `app=openspec` mit `--force`, bei einem echten Dialog nie Text, sondern die Nummer per `hc keys` und bei noch offenem Dialog danach `enter`
- [x] **AC-9:** Given ein laufendes Senden / When der Nutzer ein zweites Mal klickt / Then sind die Knöpfe gesperrt und es wird genau einmal gesendet
- [x] **AC-10:** Given ein Stub, dessen `hc send` fehlschlägt / When geantwortet wird / Then erscheint „Nicht angekommen“ und der Eintrag bleibt
- [x] **AC-11:** Given ein Dialog mit Reiterleiste `←  ☐ …  →` sowie ein offener Auswahl- und Erlaubnis-Dialog / When die Knöpfe gebildet werden / Then gibt es bei Mehrfachfragen nur „Öffnen“ und bei Auswahl und Erlaubnis kein „Andere Antwort …“, sondern „Öffnen“
- [x] **AC-12:** Given der Quelltext des Mods und seine mod.json / When er geprüft wird / Then enthält er kein `nextCommand`, keinen Befehl und keinen geteilten Wert, der eine Antwort auslöst, und `herdr-app check` ist grün (Test übersprungen ohne herdr-app)
- [x] **AC-13:** Given einen Eintrag, bei dem Dialog, Label `du`, Zug oder Sitzung nicht mehr gelten / When neu gezeichnet wird / Then ist der Eintrag weg
- [x] **AC-14:** Given ein Rechner mit `layout = unavailable` und Einträgen von zuvor / When gezeichnet wird / Then bleiben sie ausgegraut mit Alter und „Rechner nicht erreichbar“, ohne Antwortknöpfe
- [x] **AC-15:** Given ruhende Sitzungen mit `turn=wartet`, `working`, `turn=claude`, `⏳`, `✅` und unbekanntem Wort / When die Zeile gebildet wird / Then lautet sie `N ausgeblendet: a pausiert, b fertig, c läuft noch, d unklar` mit entfallenden Nullteilen, das unbekannte Wort zählt als unklar
- [x] **AC-16:** Given keine wartende Sitzung / When gezeichnet wird / Then zeigt der Kopf keinen Zähler und die Zeile lautet „Nichts wartet auf dich“
- [x] **AC-17:** Given ein Wegwerf-Ordner (HERDR_APP_HOME) mit openspec.json und ein Stub herdr-app / When einrichten läuft (auch mit fremden gleichnamigen Dateien, ohne openspec.json und mit fehlschlagendem check) / Then entsteht `layouts/braucht-dich.json` mit Titel „Braucht dich“ und der Spalte 320 px aus beiden Blöcken ohne Asks, in den drei Fehlerfällen Abbruch ohne Änderung mit Exit 1
- [x] **AC-18:** Given ein eingerichteter Zustand / When entfernen (auch zweimal) läuft / Then ist der Ausgangszustand wiederhergestellt und nur `layouts/braucht-dich.json` und `mods/braucht-dich` sind gelöscht

## Dialog

### Runde 1
**Adversary:** AC-1 bis AC-18 mit eigenen Angriffen geprüft (leere/fehlende Felder, Sonderzeichen, gleiche Fragen in mehreren Projekten, Adresse ohne Rechner, hc-Stubs für Doppelklick, Zustandswechsel, `--force`-Regel, Skript mit fehlender/kaputter openspec.json, fremde Dateien). Unverändert: core/herdr-app/openspec-tickets/, scripts/herdr_app_leiste.py. 18 Tests grün. Befunde: F001 MEDIUM kaputte Lagebild-Datei lässt die Liste werfen; F002 LOW Nicht-Objekt in `children`; F003 LOW Text mit führendem `-` an `hc send`; F004 LOW ohne Projekt/Fragetext würde zusammengefasst. VERDICT: AMBIGUOUS.
Code reference: core/herdr-app/braucht-dich/main.js:54
**Implementierer:** F001, F002, F004 behoben, je ein Test ergänzt; F003 bewusst offen (LOW, Text kommt nur vom PO, nie in einen echten Dialog).

### Runde 2
**Adversary:** F001, F002, F004 mit eigenen Varianten (null, Zahlen, Strings, Listen statt Objekte) geprüft: kein Wurf, Zählung stimmt; AC-4 und AC-5 ohne Regression; 21 Tests grün; openspec-tickets/ und herdr_app_leiste.py unverändert. Restrisiko LOW: Zahl in terminal.cwd. VERDICT: VERIFIED.
Code reference: core/herdr-app/braucht-dich/modell.js:110
Code reference: core/herdr-app/braucht-dich/modell.js:104
Code reference: scripts/herdr_app_braucht_dich.py:31
**Implementierer:** Keine weiteren Änderungen.

## Herkunft der Vorbedingungen

Keine Vorbedingungen aus externen Quellen über die Spec hinaus.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:5633127ce33b41933ba42771751562fd46332cfdaa5fe3a3d39d7667b6b0e608  core/herdr-app/braucht-dich/main.js
- sha256:c315bcfdf69277497b1ca36d8e7d3e8968bf4604992936711ce333de0148d30a  core/herdr-app/braucht-dich/modell.js
- sha256:976de4b7290036e072ca7e255ae2f5be54c8444d72794db8d3a4d9e492691772  scripts/herdr_app_braucht_dich.py

## Prüfbasis

- base: 11f27d37e4680152b29323cb7121dc8407854bef
- blob:14db811ed954bbdbbe7d36dd04d11999f2e79f8e  core/herdr-app/braucht-dich/main.js
- blob:635ddf5670f2ce66654af56dcb41954beed598f7  core/herdr-app/braucht-dich/modell.js
- blob:2a870921693576b8b64af554c412908eb42b34fd  scripts/herdr_app_braucht_dich.py
- fp:497bff2180208756728fe3bc90960f9805e0e4ff51c26aa76998b1159603d38c  core/herdr-app/braucht-dich/main.js
- fp:5dce2ba0617b0164f460dc52842a9de99ee204bc0737516ea2b15fa83c78cec1  core/herdr-app/braucht-dich/modell.js
- fp:c343ebee0f6576f7557f221750a19aa4ee55bc523c45559a07aa9be18e056f44  scripts/herdr_app_braucht_dich.py

## Geprüfte Dateien

- sha256:5633127ce33b41933ba42771751562fd46332cfdaa5fe3a3d39d7667b6b0e608  core/herdr-app/braucht-dich/main.js
- sha256:c315bcfdf69277497b1ca36d8e7d3e8968bf4604992936711ce333de0148d30a  core/herdr-app/braucht-dich/modell.js
- sha256:976de4b7290036e072ca7e255ae2f5be54c8444d72794db8d3a4d9e492691772  scripts/herdr_app_braucht_dich.py

## Prüfbasis

- base: 11f27d37e4680152b29323cb7121dc8407854bef
- blob:14db811ed954bbdbbe7d36dd04d11999f2e79f8e  core/herdr-app/braucht-dich/main.js
- blob:635ddf5670f2ce66654af56dcb41954beed598f7  core/herdr-app/braucht-dich/modell.js
- blob:2a870921693576b8b64af554c412908eb42b34fd  scripts/herdr_app_braucht_dich.py
- fp:497bff2180208756728fe3bc90960f9805e0e4ff51c26aa76998b1159603d38c  core/herdr-app/braucht-dich/main.js
- fp:5dce2ba0617b0164f460dc52842a9de99ee204bc0737516ea2b15fa83c78cec1  core/herdr-app/braucht-dich/modell.js
- fp:c343ebee0f6576f7557f221750a19aa4ee55bc523c45559a07aa9be18e056f44  scripts/herdr_app_braucht_dich.py
