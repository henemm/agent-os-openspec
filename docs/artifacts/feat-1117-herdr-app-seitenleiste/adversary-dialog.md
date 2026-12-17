# Adversary Dialog — feat-1117-herdr-app-seitenleiste
Spec: docs/specs/modules/herdr-app-ticketspalte.md
Datum: 2026-12-17 18:20

## Checkliste
- [x] **Input:** Live-Daten der App (Agents, Terminals, Spaces mit Status, parent, Labels, since); beim Skript ein Unterbefehl und HERDR_APP_HOME.
- [x] **Output:** Rechte Spalte mit gruppierten Karten, Wartendes zuerst; Skript legt Layout openspec und Mod an oder entfernt sie.
- [x] **Side effects:** Nur Skript: schreibt layouts/openspec.json, mods/openspec-tickets (mit installation.json) und schaltet das Layout um. Der Mod selbst schreibt nichts und tippt nie in Sitzungen. main.json und settings.json werden nie geschrieben.
- [x] **AC-1:** Given Agents mit app claude-code, Labels und Helfern / When das Modell die Karten bildet / Then gibt es je Sitzung eine Karte und die Rangfolge blocked vor working vor done/idle gilt
- [x] **AC-2:** Given Karten in allen Zuständen / When sortiert wird / Then stehen die Gruppen in der Reihenfolge „Du bist dran“, „Claude arbeitet“, „Wartet, nicht auf dich“, „Ohne Ticket“, leere entfallen, und innerhalb der Gruppe kommt die längste Wartezeit zuerst
- [x] **AC-3:** Given Sitzungen mit Freigabe, Rückfrage, jedem Schritt und ohne Ticket / When die Texte gebildet werden / Then erscheinen „Freigabe“, „Rückfrage“, die zehn Schrittnamen mit Zähler und „fertig“ wörtlich
- [x] **AC-4:** Given ein Helfer mit gelistetem Elternteil / When Karten gebildet werden / Then hat der Helfer keine eigene Karte und sein Zustand zählt zur obersten Elternsitzung
- [x] **AC-5:** Given Pane-, Tab-, Space-Namen, Pfade und since-Werte / When Titel, Projekt und Dauer gebildet werden / Then gilt die Titelreihenfolge, „#<Ticket>“ wird nur bei gleicher Nummer entfernt, der Projektname folgt den Pfadregeln und die Dauer ist „<1m“, „12m“, „3h“ oder „2d“
- [x] **AC-6:** Given ein Wegwerf-Ordner mit main.json und settings.json / When einrichten läuft / Then entsteht layouts/openspec.json mit Block openspec-tickets, main.json und settings.json sind bytegleich und die Nutzeroptionen sind als Standardwerte übernommen
- [x] **AC-7:** Given fremdes layouts/openspec.json oder mods/openspec-tickets ohne installation.json, fehlendes oder ungültiges main.json, oberste Ebene keine Zeile / When einrichten läuft / Then Abbruch ohne Änderung mit Exit 1
- [x] **AC-8:** Given ein Stub herdr-app, dessen check fehlschlägt / When einrichten läuft / Then ist der vorherige Stand wiederhergestellt und der Exit-Code ist 1
- [x] **AC-9:** Given ein von Hand geändertes Layout openspec / When erneut eingerichtet wird / Then wird der Mod aktualisiert, das Layout bleibt und das Skript sagt es
- [x] **AC-10:** Given ein eingerichteter Zustand / When entfernen (auch zweimal) läuft / Then ist der Ausgangszustand wiederhergestellt, nur layouts/openspec.json und mods/openspec-tickets sind gelöscht
- [x] **AC-11:** Given der Quelltext des Mods / When er geprüft wird / Then enthält er weder setAgentOrder noch hc noch exec, und `herdr-app check` ist grün (Test übersprungen ohne herdr-app)

## Dialog

### Runde 1
**Adversary:** Modell mit ungewöhnlichen Eingaben über node (Wegwerf-Kopie von modell.js): Zyklen, Selbst-Elternteil, Helferketten, fehlende Terminals/Labels/cwd, null-Titel, since null/0/Zukunft, Windows-Pfade, `__proto__`/`toString` als Label, Zahl als Label. Dazu Test-Lauf: 27 passed (nur tests/test_herdr_app_ticketspalte_1117.py).
**Implementierer:** (nicht beteiligt) Belege: Zyklen/Selbstelternteil liefern je Karte (modell.js:36-42), Helferkette c->b->a zählt zu a mit blocked (Ausgabe `dua`), fehlende Daten ergeben „Ohne Ticket“/leere Strings ohne Wurf, `#123 foo` bleibt bei Ticket 12, Pfade `proj`/`~` korrekt, since=null ans Ende (`c,b,a`). Gefunden: Zahl als Label wirft (F002), `toString` als Schritt liefert Funktion (F001).

### Runde 2
**Adversary:** Skript nur mit HERDR_APP_HOME im Wegwerf-Ordner und Stub herdr-app: zweites Einrichten, fehlschlagender check (frisch und bei Neu-Einrichten: Stand bytegleich), fremdes layouts/openspec.json, main.json als Liste, Block schon vorhanden, App läuft nicht, herdr-app fehlt, schreibgeschützter layouts-Ordner (Rückfall sauber), kaputte installation.json (Layout bleibt, sagt es), Mod-Ordner als Symlink beim Entfernen, entfernen ohne App und zweimal, Kopie der echten main.json (Optionen übernommen, `herdr-app check` auf Ordnerkopie grün).
**Implementierer:** (nicht beteiligt) Belege wie oben; Funde: settings.json mit falschem Typ gibt Traceback (F003), Symlink/abgebrochenes Entfernen hinterlässt Mod ohne installation.json (F004).

## Befunde
- F001 LOW edge_case
  Code reference: core/herdr-app/openspec-tickets/modell.js:38
  Detail: (`SCHRITTE[step] ?? step` trifft Object.prototype: Label `toString` ergibt eine Funktion statt „unverändert“). Fix: Object.hasOwn.
- F002 LOW edge_case
  Code reference: core/herdr-app/openspec-tickets/modell.js:36
  Detail: (`label("phase").match` wirft bei Nicht-String-Label und lässt render() scheitern). Fix: String(...).
- F003 LOW edge_case
  Code reference: scripts/herdr_app_leiste.py:61
  Detail: (settings.json mit layouts als Liste oder main als String: AttributeError mit Traceback statt Meldung; Exit 1, nichts geändert; gleiches bei options als Liste, Zeile 62). Fix: isinstance prüfen.
- F004 LOW edge_case
  Code reference: scripts/herdr_app_leiste.py:116
  Detail: (entfernen löscht Layout, dann rmtree; bricht rmtree ab oder ist der Mod-Ordner ein Symlink, bleibt Mod ohne installation.json, einrichten und entfernen verweigern danach dauerhaft). Fix: installation.json zuletzt löschen, Symlink gesondert behandeln.
- Hinweis (AMBIGUOUS-frei): Helfer (claude-code, Elternteil gelistet aber ohne Karte) bekommt eigene Karte, modell.js:41.

## Bestätigungen
- Input:
  Code reference: core/herdr-app/openspec-tickets/main.js:46
  Detail: — agents()/terminals()/spaces()/home() live; Skript liest HERDR_APP_HOME scripts/herdr_app_leiste.py:16. CONFIRMED.
- Output:
  Code reference: core/herdr-app/openspec-tickets/modell.js:57
  Detail: — Gruppen in Reihenfolge GRUPPEN, leere entfallen; Skript Zeilen 100-102. CONFIRMED.
- Side effects:
  Code reference: core/herdr-app/openspec-tickets/mod.json:1
  Detail: (place none); main.js:42 nur run("pane.focus"); Skript schreibt nur über schreibe_alle (Z. 71-82), main/settings nur gelesen (Z. 56, 61). CONFIRMED.
- AC-1:
  Code reference: core/herdr-app/openspec-tickets/modell.js:50
  Detail: (Rangfolge RANG). CONFIRMED.
- AC-2:
  Code reference: core/herdr-app/openspec-tickets/modell.js:52
  Detail: (Sortierung nach since, null zuletzt). CONFIRMED.
- AC-3:
  Code reference: core/herdr-app/openspec-tickets/modell.js:2
  Detail: (Schrittnamen), :45 (Rückfrage/Freigabe/fertig). CONFIRMED.
- AC-4:
  Code reference: core/herdr-app/openspec-tickets/modell.js:30
  Detail: (kartenSitzung). CONFIRMED.
- AC-5:
  Code reference: core/herdr-app/openspec-tickets/modell.js:13-26
  Detail: (dauer, projekt, titel). CONFIRMED.
- AC-6:
  Code reference: scripts/herdr_app_leiste.py:55
  Detail: (abgeleitetes_layout), Block Z. 67. CONFIRMED.
- AC-7:
  Code reference: scripts/herdr_app_leiste.py:87
  Detail: und :57 (Probe: Stand bytegleich, Exit 1). CONFIRMED.
- AC-8:
  Code reference: scripts/herdr_app_leiste.py:92
  Detail: (check vor dem Schreiben; Probe A und B bytegleich, Exit 1). CONFIRMED.
- AC-9:
  Code reference: scripts/herdr_app_leiste.py:95
  Detail: (Prüfsumme, Meldung Z. 104). CONFIRMED.
- AC-10:
  Code reference: scripts/herdr_app_leiste.py:111
  Detail: (Probe C: zurück auf „terminals“, zweimal harmlos). CONFIRMED.
- AC-11:
  Code reference: core/herdr-app/openspec-tickets/main.js:1
  Detail: (kein setAgentOrder/hc/exec); `herdr-app check` auf Ordnerkopie: „check passed“. CONFIRMED.

## Herkunft der Vorbedingungen
kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED
Tests: 27 passed, 0 failed, 0 übersprungen (Zieldatei); Regressionen: keine gefunden; 4 LOW-Befunde ohne Verstoß gegen eine AC.

## Geprüfte Dateien

- sha256:b604211737e415af9bd3e0054538339cdc75274ce9ba853145c226a491d68ecf  core/herdr-app/openspec-tickets/main.js
- sha256:e8e0a91d23a0addf19f9f4dab48f597f252a1d44e5063e4d6ae884a88cbf735d  core/herdr-app/openspec-tickets/mod.json
- sha256:084863066456a046a612a42f5f546840994b12a17ab000ec4038727a9cd21e79  core/herdr-app/openspec-tickets/modell.js
- sha256:2fd487a50136d69bc1897425518913e085f6e8f42f40930d99b05a77974f780f  scripts/herdr_app_leiste.py

## Prüfbasis

- base: 4e7ba2fdc967bbc4e5af9978d37d580d1979afc8
- blob:f198ba790265518fc8413b3cd0f5da84c9b80bd3  core/herdr-app/openspec-tickets/main.js
- blob:b3f0dbf386129d87c5b8f242f02c552744d0e4ea  core/herdr-app/openspec-tickets/mod.json
- blob:4d231571def11efd8e015f42404293438055f43a  core/herdr-app/openspec-tickets/modell.js
- blob:a95caab5647be3aab7e71487d314f103909515e2  scripts/herdr_app_leiste.py
- fp:4ccb90f83a70e089effbfae1ab46a656988afdd2a3d675a2a44c179454b9ce19  core/herdr-app/openspec-tickets/main.js
- fp:59048ac2fded7d6c648d050278874de0adfc52048d72292128271c9989984426  core/herdr-app/openspec-tickets/mod.json
- fp:e55ff66776962546e71b1fc20a5c9e754db908bcde8e17eb6a1a1c7a35ac1a1f  core/herdr-app/openspec-tickets/modell.js
- fp:81c3f77a24b45cc8dd686997342b8d46b4059fa9357a9175cccbdba44789d8ee  scripts/herdr_app_leiste.py

## Geprüfte Dateien

- sha256:b604211737e415af9bd3e0054538339cdc75274ce9ba853145c226a491d68ecf  core/herdr-app/openspec-tickets/main.js
- sha256:e8e0a91d23a0addf19f9f4dab48f597f252a1d44e5063e4d6ae884a88cbf735d  core/herdr-app/openspec-tickets/mod.json
- sha256:084863066456a046a612a42f5f546840994b12a17ab000ec4038727a9cd21e79  core/herdr-app/openspec-tickets/modell.js
- sha256:2fd487a50136d69bc1897425518913e085f6e8f42f40930d99b05a77974f780f  scripts/herdr_app_leiste.py

## Prüfbasis

- base: 4e7ba2fdc967bbc4e5af9978d37d580d1979afc8
- blob:f198ba790265518fc8413b3cd0f5da84c9b80bd3  core/herdr-app/openspec-tickets/main.js
- blob:b3f0dbf386129d87c5b8f242f02c552744d0e4ea  core/herdr-app/openspec-tickets/mod.json
- blob:4d231571def11efd8e015f42404293438055f43a  core/herdr-app/openspec-tickets/modell.js
- blob:a95caab5647be3aab7e71487d314f103909515e2  scripts/herdr_app_leiste.py
- fp:4ccb90f83a70e089effbfae1ab46a656988afdd2a3d675a2a44c179454b9ce19  core/herdr-app/openspec-tickets/main.js
- fp:59048ac2fded7d6c648d050278874de0adfc52048d72292128271c9989984426  core/herdr-app/openspec-tickets/mod.json
- fp:e55ff66776962546e71b1fc20a5c9e754db908bcde8e17eb6a1a1c7a35ac1a1f  core/herdr-app/openspec-tickets/modell.js
- fp:81c3f77a24b45cc8dd686997342b8d46b4059fa9357a9175cccbdba44789d8ee  scripts/herdr_app_leiste.py
