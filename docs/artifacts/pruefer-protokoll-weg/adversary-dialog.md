# Adversary Dialog — pruefer-protokoll-weg
Spec: docs/specs/fast/pruefer-protokoll-weg.md
Datum: 2026-12-26 06:41

## Checkliste
- [x] **AC-1:** `anlegen` erzeugt die Protokolldatei mit Checkliste aus der Spec, `## Dialog`, Herkunfts-Abschnitt und `## Verdict`, aber ohne `### Runde`-Zeile; eine bereits vorhandene Datei bleibt byte-gleich und der Befehl endet mit Exit 1. — Beleg: zweiter Aufruf Exit 1, `cmp` byte-gleich
- [ ] **AC-2:** `runde` nummeriert selbst fortlaufend (erste Runde 1, nächste 2, nach vorhandenen Runden N+1), fügt den stdin-Text vor dem Herkunfts-Abschnitt ein, und aller zuvor vorhandene Text bleibt unverändert erhalten; eine leere Platzhalter-Runde aus dem alten Gerüst wird zuerst gefüllt, statt eine zusätzliche Runde zu zählen.
- [x] **AC-3:** `runde` lehnt stdin-Text ab, der selbst eine Überschrift `## …` oder `### Runde …` am Zeilenanfang enthält oder leer ist (Exit 1, Datei unverändert), damit Struktur und Nummerierung nicht von Hand gesetzt werden. — Beleg: jeweils Exit 1, Datei unverändert
- [x] **AC-4:** `herkunft` hängt Text an den Herkunfts-Abschnitt vor `## Verdict` an, und `verdict` setzt das Urteil so, dass `validate` es als letztes Urteil liest; ein zweiter `verdict`-Aufruf nach einer Folgerunde überschreibt das alte Urteil nicht, sondern hängt ein neues an, das dann gilt. — Beleg: hängt neuen `## Verdict` an, altes bleibt
- [ ] **AC-5:** Ein vollständiger Ablauf allein über die vorgesehenen Befehle (anlegen, zwei Runden, herkunft, verdict VERIFIED, tick je Punkt, stamp) ergibt ein Protokoll, das `adversary_dialog.py validate` als gültig annimmt.
- [x] **AC-6:** Die Prüfer-Anleitung beschreibt den Ablauf mit den neuen Befehlen als getrennte Schritte, nennt `tick` und `stamp` als eigene Aufrufe und untersagt das Schreiben des Protokolls per Python, `open()` oder Umleitung; die `scaffold`-Umleitung ist dort nicht mehr der empfohlene Weg. — Beleg: Verbot Python/open()/Umleitung
- [x] **AC-8:** `/50-implement` Step 8a (Befehlsquelle und Hintergrund-Doku) lässt die Hauptsitzung das Protokoll nicht mehr per `scaffold`-Umleitung anlegen, und der Prüferauftrag in 8b nennt `anlegen`, `runde`, `tick` und `stamp`. — Beleg: 8b nennt anlegen/runde/tick/stamp
- [ ] **AC-7 (nachgelagert):** Eine Gegenprüfung mit zweiter Runde im Auto-Modus schreibt, hakt ab und stempelt ihr Protokoll ohne Sperre des Klassifikators. — NACHGELAGERT

## Dialog

### Runde 1
**Adversary:** Beweis je AC durch echte CLI-Aufrufe in einem tmp-Verzeichnis (Spec-Kopie).
**Implementierer/Beleg:**
- AC-1: `anlegen` erzeugte Datei ohne `### Runde`-Zeile mit Checkliste, `## Dialog`, Herkunft, `## Verdict`; zweiter Aufruf Exit 1, `cmp` byte-gleich.
- AC-2: zwei Aufrufe ergaben Runde 1, 2; danach Runde 3; Altscaffold: Platzhalter 1 und 2 gefüllt, dritte angehängt (Runde 3); Text vor Herkunft; CRLF-Datei bleibt durchgehend CRLF (27 von 27 Zeilen).
- AC-3: `## Evil`, `### Runde 9`, leere und Whitespace-Eingabe, /dev/null: jeweils Exit 1, Datei unverändert; Codeblock mit `## in code` wird angenommen.
- AC-4: herkunft zweimal angehängt vor `## Verdict`; verdict BROKEN, dann VERIFIED hängt neuen `## Verdict` an, altes bleibt.
- AC-6/AC-8: Diff von core/agents/implementation-validator.md und core/commands/50-implement.md zeigt neue Befehle, getrennte Schritte, Verbot Python/open()/Umleitung, 8a ohne scaffold-Umleitung, 8b nennt anlegen/runde/tick/stamp; .claude/agents-Kopie unterscheidet sich nur in Kopfzeilen.
- Tests: 75 passed (tests/test_adversary_dialog_*.py, schreibweg_1650, protokoll_format_278). Gesamtlauf qa_gate --run brach bei 97 Prozent wegen 540-s-Timeout ab, bis dahin kein Fehler.
Code reference: core/hooks/adversary_dialog.py:2088

### Runde 2
**Adversary:** Versuche, Struktur und Atomizität zu brechen. Ergebnis: drei Befunde.
Finding F001 (MEDIUM, edge_case): Ungeschlossener Codeblock in `runde`-Text. `printf '```\nunclosed\n' | runde` wird angenommen; danach gilt `## Herkunft` als fenced. Folgeaufruf `runde` hängt `### Runde 2` hinter `## Verdict` an, `herkunft` meldet "Kein Abschnitt" (Exit 1). Verstößt gegen AC-2 (Einfügen vor dem Herkunfts-Abschnitt).
Code reference: core/hooks/adversary_dialog.py:2062
Finding F002 (MEDIUM, edge_case): `herkunft`- und `verdict`-Text dürfen `### Runde N` enthalten (forbid_rounds=False). `herkunft` mit `### Runde 2` plus `runde` ergab Runde 1, dann "Runde 3"; die falsche Runde liegt im Herkunfts-Abschnitt. Die Nummerierung ist so von Hand manipulierbar, was AC-3 verhindern will.
Code reference: core/hooks/adversary_dialog.py:2038
Finding F003 (MEDIUM, edge_case): Parallele Aufrufe ohne Sperre. Sechs gleichzeitige `runde`-Aufrufe ergaben nur fünf Runden (Text par4 verloren, Lesen-Ändern-Schreiben ohne Lock). Die Spec fordert "aller Text bleibt erhalten".
Code reference: core/hooks/adversary_dialog.py:2080
Nicht gebrochen: CRLF, Fenced-Block mit `## `, mehrfache Verdicts, Altscaffold, Heredoc-Sonderzeichen (stdin roh).

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Keine verdächtigen Schreibstellen geprüft; neue Schreibbefehle sind rein anhängend, Bedingung davor: Aufruf mit stdin-Text. Test für diesen Weg: tests/test_adversary_dialog_schreibweg_1650.py.

## Verdict
**BROKEN**

F001, F002, F003 (je MEDIUM) mit Reproduktion in Runde 2. Ungeschlossener Codeblock zerstört Struktur, Rundenüberschrift via herkunft/verdict, Race ohne Lock.

## Geprüfte Dateien

- sha256:7e0770874710b375e16960dd8585e5795ad9886ce9b28a51598c0e5a15df238d  core/hooks/adversary_dialog.py

## Prüfbasis

- base: 99d2cbe666a39118effd97ab8f82cd14c49fb15c
- blob:6e46555eb7968bc2c3dc8f4f4d9ded30360f8a9d  core/hooks/adversary_dialog.py
- fp:72fe8bfbd68d62c879c0b8b9b66de72a89c28999c9a2abf7a22e759a6584f09c  core/hooks/adversary_dialog.py
