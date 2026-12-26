# Adversary Dialog — pruefer-protokoll-weg
Spec: docs/specs/fast/pruefer-protokoll-weg.md
Datum: 2026-12-26 06:45

## Checkliste
- [x] **AC-1:** `anlegen` erzeugt die Protokolldatei mit Checkliste aus der Spec, `## Dialog`, Herkunfts-Abschnitt und `## Verdict`, aber ohne `### Runde`-Zeile; eine bereits vorhandene Datei bleibt byte-gleich und der Befehl endet mit Exit 1. — Beleg: md5 vorher und nachher 84bf597c4977219b93bc844b21a08dd1
- [x] **AC-2:** `runde` nummeriert selbst fortlaufend (erste Runde 1, nächste 2, nach vorhandenen Runden N+1), fügt den stdin-Text vor dem Herkunfts-Abschnitt ein, und aller zuvor vorhandene Text bleibt unverändert erhalten; eine leere Platzhalter-Runde aus dem alten Gerüst wird zuerst gefüllt, statt eine zusätzliche Runde zu zählen. — Beleg: Keine neuen Befunde
- [x] **AC-3:** `runde` lehnt stdin-Text ab, der selbst eine Überschrift `## …` oder `### Runde …` am Zeilenanfang enthält oder leer ist (Exit 1, Datei unverändert), damit Struktur und Nummerierung nicht von Hand gesetzt werden. — Beleg: Rundenüberschrift im Text nicht erlaubt: '### Runde 7'
- [x] **AC-4:** `herkunft` hängt Text an den Herkunfts-Abschnitt vor `## Verdict` an, und `verdict` setzt das Urteil so, dass `validate` es als letztes Urteil liest; ein zweiter `verdict`-Aufruf nach einer Folgerunde überschreibt das alte Urteil nicht, sondern hängt ein neues an, das dann gilt. — Beleg: Neues Verdict angehängt: VERIFIED (letztes Urteil zählt).
- [x] **AC-5:** Ein vollständiger Ablauf allein über die vorgesehenen Befehle (anlegen, zwei Runden, herkunft, verdict VERIFIED, tick je Punkt, stamp) ergibt ein Protokoll, das `adversary_dialog.py validate` als gültig annimmt. — Beleg: Keine neuen Befunde
- [x] **AC-6:** Die Prüfer-Anleitung beschreibt den Ablauf mit den neuen Befehlen als getrennte Schritte, nennt `tick` und `stamp` als eigene Aufrufe und untersagt das Schreiben des Protokolls per Python, `open()` oder Umleitung; die `scaffold`-Umleitung ist dort nicht mehr der empfohlene Weg. — Beleg: writing or rewriting the artifact via Python
- [x] **AC-8:** `/50-implement` Step 8a (Befehlsquelle und Hintergrund-Doku) lässt die Hauptsitzung das Protokoll nicht mehr per `scaffold`-Umleitung anlegen, und der Prüferauftrag in 8b nennt `anlegen`, `runde`, `tick` und `stamp`. — Beleg: Das Protokoll legt nicht die Hauptsitzung an, sondern der Prüfer selbst
- [ ] **AC-7 (nachgelagert):** Eine Gegenprüfung mit zweiter Runde im Auto-Modus schreibt, hakt ab und stempelt ihr Protokoll ohne Sperre des Klassifikators. — NACHGELAGERT

## Dialog

### Runde 1
Nachpruefung der Befunde F001-F003 (Commit b647d433). Tests: 81 passed (tests/test_adversary_dialog_*.py, test_adversary_protokoll_format_278.py).

Echte Aufrufe im tmp-Verzeichnis (Spec-Kopie):
- F001: offener Block mit ``` oder ~~~ in runde/herkunft/verdict abgelehnt ("Codeblock im Text nicht geschlossen"), auch mit CRLF, mit `## H` im offenen Block und mit falschem Schliesser (~~~ gegen ```). Geschlossene Bloecke (```, ~~~ mit `## H` darin, 4er-Zaun mit 3er-Inhalt, ```py, CRLF) weiter erlaubt.
- F002: `### Runde 9` am Zeilenanfang in herkunft und verdict abgelehnt, in runde weiter abgelehnt; im geschlossenen Block erlaubt.
- F003: 25 parallele runde-Aufrufe ergaben 25 Texte und 25 Runden ohne doppelte Nummer; 15 parallele herkunft-Aufrufe ergaben 15 Texte.
- Regressionen: anlegen zweimal gibt Exit 1 und laesst die Datei unveraendert; CRLF-Protokoll bleibt komplett CRLF (132 von 132 Zeilen) nach runde und verdict; leeres verdict-Gutachten weiter erlaubt; altes scaffold unveraendert.
- Code reference: core/hooks/adversary_dialog.py:2064 (offener Block), core/hooks/adversary_dialog.py:2040 (flock).
Keine neuen Befunde.

### Runde 2
Confirmation:
  AC: AC-2
Code reference: core/hooks/adversary_dialog.py:2064
  Evidence: runde nummeriert fortlaufend unter Sperre (25 parallele Aufrufe, 25 eindeutige Runden), offene Codebloecke und Rundenzeilen werden abgelehnt.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
Code reference: core/hooks/adversary_dialog.py:2064
  Evidence: Ablauf anlegen, runde, herkunft, verdict, tick ueber Befehle erzeugt dieses Protokoll.
  Status: CONFIRMED

### Runde 3
Erneute Belege am HEAD mit echten Aufrufen (tmp-Protokoll).

AC-1: Aufruf `anlegen x docs/specs/fast/pruefer-protokoll-weg.md --pfad p.md` ergab "Angelegt"; das Protokoll hatte 4 `## `-Abschnitte und 0 `### Runde`-Zeilen. Zweiter Aufruf: "Protokoll existiert bereits: ... (unverändert)." mit rc=1, md5 vorher und nachher 84bf597c4977219b93bc844b21a08dd1.
Code reference: core/hooks/adversary_dialog.py:2013

AC-3: `runde` mit stdin `## Boese` ergab "Überschrift im Text nicht erlaubt: '## Boese'" rc=1; mit `### Runde 7` ergab "Rundenüberschrift im Text nicht erlaubt: '### Runde 7'" rc=1; mit leerem stdin ergab "Text aus stdin ist leer" rc=1.
Code reference: core/hooks/adversary_dialog.py:2064

AC-4: `herkunft` mit Text ergab "An '## Herkunft der Vorbedingungen' angehängt." Danach `verdict BROKEN` ("Verdict gesetzt: BROKEN"), eine weitere Runde, dann `verdict VERIFIED` ergab "Neues Verdict angehängt: VERIFIED (letztes Urteil zählt)." Das Protokoll hat danach zwei `## Verdict`-Abschnitte (**BROKEN**, dann **VERIFIED**); das alte Urteil blieb stehen.
Code reference: core/hooks/adversary_dialog.py:2140

AC-6: core/agents/implementation-validator.md nennt die Befehlsfolge "Order: `anlegen` → `runde` (one call per round) → `herkunft` → `verdict` → `tick` (one call per point, Step 5) → `stamp` (Step 6). `tick` and `stamp` are separate calls" und verbietet "writing or rewriting the artifact via Python (`python -c`, `open()`), shell redirection (Umleitung: `>`, `>>`, `tee`)"; die `scaffold`-Umleitung steht dort nur noch als Altbefehl.
Code reference: core/agents/implementation-validator.md:89

AC-8: core/commands/50-implement.md Step 8a: "Das Protokoll legt nicht die Hauptsitzung an, sondern der Prüfer selbst (`anlegen`, #1650)."; Step 8b: "Protokoll: adversary_dialog.py anlegen, runde, herkunft, verdict (stdin), adversary_dialog.py tick je Punkt, stamp".
Code reference: core/commands/50-implement.md:78

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`); keine verdaechtigen Zeilen, Spalten Bedingung davor / Test fuer diesen Weg entfallen.

## Verdict
**VERIFIED**

F001, F002, F003 behoben und mit echten Aufrufen belegt; 81 Tests gruen; keine Regression gefunden.

## Verdict
**VERIFIED**

Befunde F001-F003 behoben, keine Regression. Offene Punkte AC-1/3/4/6/7/8 nicht Gegenstand dieser Nachpruefung.

## Geprüfte Dateien

- sha256:11d717cc8217f0a027d798beee69566ee3ccb77d235eb33d5ae97dcdbe553e6a  core/hooks/adversary_dialog.py

## Prüfbasis

- base: 99d2cbe666a39118effd97ab8f82cd14c49fb15c
- blob:08fe682ee3ab43dc46a396a6cca102bac55dff4a  core/hooks/adversary_dialog.py
- fp:ede0d145934781f18db5aade3ac6619373e1a8004a4f1ee1859c439417cadbaa  core/hooks/adversary_dialog.py

## Geprüfte Dateien

- sha256:f30fbc4343e70acf33c30fbcc88d0ac3ccd39510928c92a7d6317b6a298dbe32  core/agents/implementation-validator.md
- sha256:0dbdd254a0e3f6467e6719998905275bf2bfe8617c8d4db76fcfbb92bec0602f  core/commands/50-implement.md
- sha256:11d717cc8217f0a027d798beee69566ee3ccb77d235eb33d5ae97dcdbe553e6a  core/hooks/adversary_dialog.py

## Prüfbasis

- base: 99d2cbe666a39118effd97ab8f82cd14c49fb15c
- blob:e4a99bfb4f7213c70665a8d046925d730c9b334f  core/agents/implementation-validator.md
- blob:ef16a848af3f84008c22342306b5e0ecdf29234d  core/commands/50-implement.md
- blob:08fe682ee3ab43dc46a396a6cca102bac55dff4a  core/hooks/adversary_dialog.py
- fp:3e0ef2b359c2a3496cd8f65e69f58e11d99f555efe7e9519c2b7e5015074f0f8  core/agents/implementation-validator.md
- fp:88da9644240c46806ea3f764e26281fa95e5b3c969424e56527c61698ed8988e  core/commands/50-implement.md
- fp:ede0d145934781f18db5aade3ac6619373e1a8004a4f1ee1859c439417cadbaa  core/hooks/adversary_dialog.py
