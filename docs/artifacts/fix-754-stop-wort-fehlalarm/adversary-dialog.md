# Adversary Dialog — fix-754-stop-wort-fehlalarm
Spec: docs/specs/fix-754-stop-wort-fehlalarm.md
Datum: 2026-12-16 21:34

## Checkliste
- [x] **Input:** Nutzernachricht im UserPromptSubmit-Hook
- [x] **Output:** Lock gesetzt, Lock aufgehoben oder Lock unverändert; beim Sperren und bei verworfenem Stop-Wort ein `systemMessage`-Hinweis
- [x] **Side effects:** Schreiben von `.claude/stop_lock.json` (Worktree-lokal wie bisher)
- [x] **AC-1:** Given keine Sperre / When der Nutzer `stop`, `Stopp!`, `anhalten`, `bitte stopp`, `Nein, stopp!`, `stopp den Lauf`, `stopp jetzt bitte sofort` oder `Mach bitte erst den Bericht fertig, dann stopp.` sendet / Then ist der Lock gesetzt.
- [x] **AC-2:** Given keine Sperre / When der Nutzer `Bitte prüfe, ob der Dienst nach dem stop wieder läuft` sendet (Vorfall aus dem Issue-Kommentar vom 2026-12-16) / Then ist der Lock nicht gesetzt.
- [x] **AC-3:** Given keine Sperre / When der Nutzer `stop der Dienst läuft` (3 Zusatzwörter), `Der Test ist rot, stop hook prüfen` (späterer Teilsatz mit Zusatzwörtern) oder `Mach bitte erst den Bericht fertig und danach stop.` sendet / Then ist der Lock nicht gesetzt.
- [x] **AC-4:** Given keine Sperre / When der Nutzer `nicht stoppen`, `stopp nicht` oder `Bitte nicht anhalten` sendet / Then ist der Lock nicht gesetzt.
- [x] **AC-5:** Given keine Sperre / When `stop` nur in mitgebrachtem Text steht: `Schau dir das an\n<pasted_content id="1">\nstop\n</pasted_content>`, eine Zeile `Der Log:` mit folgendem Codeblock um die Zeile `stop`, `Er schrieb\n> stop`, `Der Knopf heißt: "Stop"` oder `Schau dir den Knopf an. (Stop)` / Then ist der Lock nicht gesetzt.
- [x] **AC-6:** Given keine Sperre / When der Nutzer `Hallo\nstop\nDanke für die Hilfe` sendet (Stop nur in einer mittleren Zeile) / Then ist der Lock nicht gesetzt; bei `Der Lauf geht schief.\nHier mehr dazu.\nstopp\n\n` (letzte Zeile, Leerzeilen danach) ist er gesetzt.
- [x] **AC-7:** Given ein gesetzter Lock / When der Nutzer `weiter`, `ja, weiter`, `bitte mach weiter` oder, mit der `config.yaml` dieses Repos, `fortfahren` sendet / Then ist der Lock aufgehoben.
- [x] **AC-8:** Given ein gesetzter Lock / When der Nutzer `weiter oben steht es`, `Der Dienst läuft so nicht weiter`, `nicht weiter` oder `Hier der Bericht\nweiter` sendet / Then bleibt der Lock gesetzt.
- [x] **AC-9:** Given keine oder eine gesetzte Sperre / When der Nutzer `weiter\nstopp`, `weiter, stopp!` oder `stop, der Dienst läuft so nicht weiter` sendet / Then ist der Lock gesetzt, der Halt gewinnt über die Aufhebung.
- [x] **AC-10:** Given keine Sperre / When der Nutzer `Bitte prüfe den stop hook` sendet / Then ist der Lock nicht gesetzt und die Hook-Ausgabe enthält eine `systemMessage`, die `stop` als erkannt, aber nicht als Halt gewertet nennt; bei `Bitte prüfe den Hook` und beim wirksamen `stop` erscheint dieser Hinweis nicht.
- [x] **AC-11:** Given eine Projekt-Config mit `stop_keywords: [stop, anhalten, halt, bitte]` / When `Der Zug musste kurz anhalten` oder `das ist halt so` gesendet wird / Then ist der Lock nicht gesetzt; bei `anhalten!` und bei `bitte` (konfigurierte Phrase, kein Füllwort) ist er gesetzt.
- [x] **AC-12:** Given ein unsicherer Workflow-State (State-Datei ist ein Verweis, Pfad `_finish_unsafe()`) / When `Bitte prüfe, ob der Dienst nach dem stop wieder läuft`, danach `stop`, danach `weiter` gesendet wird / Then ist der Lock nacheinander nicht gesetzt, gesetzt und aufgehoben.
- [x] **AC-13:** Given die Bestandstests, die das großzügige Verhalten festhielten / When sie auf die neue Regel umgeschrieben sind / Then gilt ein Stop-Wort mitten im Satz (`Bitte lies erst den Bericht, danach kannst du stop sagen.`, `lass uns reden, wann man stopp sagt`) als kein Halt und `lass uns jetzt weitermachen` als keine Aufhebung.
- [x] **AC-14:** Given die ausgelieferte `config.yaml` und die Doku / When man die Wortlisten vergleicht / Then enthält `resume_keywords` alle Wörter von `CONTINUE_PHRASES` einschließlich `fortfahren`, und weder `docs/architektur.md` noch `docs/WORKFLOW_GUIDE.md` nennen `halt` als Stop-Wort.
- [x] **AC-15:** Given keine Sperre / When der Nutzer `stopp` sendet / Then ist der Lock gesetzt und die Hook-Ausgabe enthält eine `systemMessage`, die `stopp` als Auslöser und `weiter` bzw. die erste konfigurierte Resume-Phrase zur Aufhebung nennt.

## Dialog

### Runde 1
**Adversary:** 189 gezielte Tests grün (venv, -n 4). Bestätigungen je Punkt:

Confirmation:
  AC: AC-1
  Code reference: core/hooks/phase_listener.py:394
  Evidence: Budget 2 im ersten Teilsatz, sonst 0; test_ac1 (8 Fälle) grün
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/phase_listener.py:394
  Evidence: "nach dem stop" beginnt keinen Teilsatz; test_ac2 grün
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/phase_listener.py:384
  Evidence: Zusatzwort-Budget; test_ac3 grün
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/phase_listener.py:381
  Evidence: Verneinung je Teilsatz; test_ac4 grün ("stoppen" trifft zudem die Wortgrenze nicht)
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/phase_listener.py:355
  Evidence: Säubern vor Zeilenwahl; test_ac5 (5 Fälle) grün; Lücke bei anderen Anführungszeichen siehe F001
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/phase_listener.py:392
  Evidence: nur erste und letzte nichtleere Zeile; test_ac6 grün
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/phase_listener.py:402
  Evidence: RESUME_FILLERS mit "mach"; test_ac7 grün; config.yaml enthält fortfahren
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/phase_listener.py:406
  Evidence: nur lines[0], Budget und Verneinung; test_ac8 grün
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/phase_listener.py:414
  Evidence: Halt wird zuerst geprüft und kehrt zurück; test_ac9 grün
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/phase_listener.py:422
  Evidence: Hinweis nur für verworfenes Stop-Wort in Zeile 1; test_ac10 grün
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/phase_listener.py:369
  Evidence: konfigurierte Phrase wird nie als Füllwort gestrichen; test_ac11 grün; Sonderfall siehe F002
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/phase_listener.py:496
  Evidence: _finish_unsafe nutzt _apply_stop_lock; test_ac12 grün
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/phase_listener.py:397
  Evidence: umgeschriebene Bestandstests (keyword_guard, go_discussion_170) grün
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: core/hooks/phase_listener.py:334
  Evidence: resume_keywords enthält alle CONTINUE_PHRASES; architektur.md und WORKFLOW_GUIDE.md ohne halt als Stop-Wort (Diff gelesen); test_ac14 grün
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: core/hooks/phase_listener.py:418
  Evidence: systemMessage nennt Auslöser und cont[0]; test_ac15 grün, e2e im Wegwerfverzeichnis bestätigt
  Status: CONFIRMED

Confirmation:
  AC: Input/Output/Side effects
  Code reference: core/hooks/phase_listener.py:674
  Evidence: UserPromptSubmit-JSON auf stdin; Lock gesetzt/aufgehoben/unverändert (e2e in Wegwerfverzeichnissen), Schreiben nur über _set_stop_lock nach stop_lock.json
  Status: CONFIRMED

**Implementierer:** keine Antwort (Kontext-Isolation).

### Runde 2
**Adversary:** Angriff auf Zitate, Klammern, Trennzeichen, konfigurierte Phrasen, Laufzeit.

Finding:
  ID: F001
  Severity: MEDIUM
  Category: spec_violation
  Code reference: core/hooks/phase_listener.py:345
  Description: Entfernt werden nur "..", “..”, „..“, Backticks und '..'. Nicht: «..», »..«, ‚..‘, ‘..’ und gemischt „..".
  Spec requirement: Implementation Details 1 (paarige Anführungszeichen zählen nicht), AC-5
  Conflict: "Der Knopf heißt: «Stop»" (ebenso »Stop«, ‚Stop‘, ‘Stop’, „Stop") sperrt; bei gesetztem Lock heben «weiter» und „weiter" auf.
  Remediation: Muster um «», »«, ‚‘, ‘’ ergänzen und ASCII " als Schlusszeichen nach „ zulassen.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: regression
  Code reference: core/hooks/phase_listener.py:367
  Description: Führende Sonderzeichen werden vor dem Phrasenvergleich gestrichen; die Verneinungsprüfung (Zeile 381) läuft über den ganzen Teilsatz samt Phrase.
  Spec requirement: Regeln gelten auch für konfigurierte Phrasen
  Conflict: stop_keywords ["/stop"], ["!stop"], ["🛑"] oder ["nichts mehr"] sperren nie (vorher ja). Bei "/stop" empfiehlt der Hinweis genau das eben gesendete "/stop".
  Remediation: Sonderzeichen nicht streichen, wenn der Text mit einer konfigurierten Phrase beginnt; Verneinung nur im Rest nach der Phrase (und davor) suchen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/phase_listener.py:349
  Description: _STOP_CLAUSE_RE läuft quadratisch bei langen Satzzeichenketten ohne folgenden Leerraum (ebenso viele ungeschlossene “ oder „, Zeile 345).
  Spec requirement: Halt wirkt sofort (Hook-Timeout 30 s)
  Conflict: 45.000 "!" in Zeile 1 brauchen im echten Hook 19,6 s, 100.000 allein in der Funktion 186 s; dann ginge ein Halt in der letzten Zeile verloren. Praktisch unwahrscheinlich.
  Remediation: (?<![,.;:!?…]) vor die Zeichenklasse setzen; Zitatinhalt ohne das Öffnungszeichen matchen.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/phase_listener.py:349
  Description: Nur " - " trennt, nicht " – " / " — " (Autokorrektur). Spec-konform.
  Spec requirement: AC-9 (Halt gewinnt)
  Conflict: "Stopp – das ist falsch" sperrt nicht; "weiter — stopp!" hebt einen Lock auf, "weiter - stopp!" sperrt. "weiter stopp" hebt auf.
  Remediation: – und — in die Trennung aufnehmen.

Finding:
  ID: F005
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/phase_listener.py:347
  Description: Ungeschlossene Klammer entfernt den Zeilenrest (spec-konform, aber nicht unter Known Limitations).
  Spec requirement: Implementation Details 1
  Conflict: "Mist :( stopp!" sperrt nicht und erzeugt keinen Hinweis.
  Remediation: Emoticons ausnehmen oder als Grenze dokumentieren.

**Implementierer:** keine Antwort (Kontext-Isolation).

### Runde 3 (Nachprüfung der Behebungen)
**Adversary:** 222 gezielte Tests grün. Nur Behebungen und Nebenwirkungen geprüft.

Confirmation:
  AC: AC-5 (F001 behoben)
  Code reference: core/hooks/phase_listener.py:348
  Evidence: «», »«, ‚‘, ‘’ und „.." werden entfernt (Lock und Aufhebung); Apostroph im Wort bleibt ("stopp, hab’s gesehen" sperrt)
  Status: CONFIRMED

Confirmation:
  AC: AC-11 (F002 behoben)
  Code reference: core/hooks/phase_listener.py:372
  Evidence: "/stop", "!stop", "🛑", "nichts mehr", "bitte /stop" sperren; "/stop nicht" sperrt nicht
  Status: CONFIRMED

Confirmation:
  AC: AC-1 (F003 behoben)
  Code reference: core/hooks/phase_listener.py:353
  Evidence: je 100000 Zeichen (!, “, „, «, », ‘, Klammern) unter 0,5 s
  Status: CONFIRMED

Confirmation:
  AC: AC-9 (F004 behoben)
  Code reference: core/hooks/phase_listener.py:353
  Evidence: – und — trennen; "weiter — stopp!" sperrt. "weiter stopp" hebt weiter auf (spec-konform, 1 Zusatzwort); "weiter – nicht" hebt jetzt auf, wie schon "weiter - nicht"
  Status: CONFIRMED

Finding:
  ID: F006
  Severity: HIGH
  Category: regression
  Code reference: core/hooks/phase_listener.py:350
  Description: Durch die F003-Behebung entfernt das erste Muster nur die innerste Klammer; das zweite (`\([^\n]*$`, Zeile 351) löscht dann ab der äußeren Klammer den gesamten Zeilenrest.
  Spec requirement: Implementation Details 1 (nur eine NICHT geschlossene Klammer reicht bis Zeilenende), AC-1
  Conflict: "(siehe func()) stopp", "(Ticket (alt)) stopp!", "(a (b) c). Stopp!" sperren nicht und zeigen keinen Hinweis. Vor der Nachbesserung und vor #754 sperrten sie.
  Remediation: Klammern je Zeile mit einem Tiefenzähler in einem Durchlauf entfernen (linear; nur eine wirklich offene Klammer bis Zeilenende); Test mit verschachtelter Klammer ergänzen.

F005 bleibt bewusst offen (spec-konform).

**Implementierer:** keine Antwort (Kontext-Isolation).

### Runde 4 (Zusatzrunde nach PO-Override, F006)
**Adversary:** 232 gezielte Tests grün. _strip_parens gegen eine unabhängige Klammerpaar-Referenz mit 200000 Zufallszeilen ohne Abweichung; 100000er-Eingaben unter 0,2 s.

Confirmation:
  AC: AC-1 (F006 behoben)
  Code reference: core/hooks/phase_listener.py:365
  Evidence: "(siehe func()) stopp", "(Ticket (alt)) stopp!", "(a (b) c). Stopp!" sperren
  Status: CONFIRMED

Confirmation:
  AC: AC-5 (Nebenwirkungen)
  Code reference: core/hooks/phase_listener.py:376
  Evidence: "(Stop)", "((Stop))", "(bitte (kein) stopp)" sperren nicht; einzelne ")" bleibt stehen; offene "(" reicht nur bis Zeilenende (spec-konform, so auch "Mist :( stopp!" = F005 und "(siehe :( oben) stopp")
  Status: CONFIRMED

F001 bis F004 und F006 sind behoben. F005 bleibt bewusst offen (spec-konform). Kein neuer Befund.

**Implementierer:** keine Antwort (Kontext-Isolation).

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Tests: 232 passed, 0 failed, 0 übersprungen (gezielt; keine volle Suite). Checkliste 18/18 belegt. F001 bis F004 und F006 behoben; F005 bewusst offen (spec-konform).

## Geprüfte Dateien

- sha256:5d609988777d7db6e592108c414b08920c378c3729540044d56c261bc6eefdcf  core/hooks/phase_listener.py

## Prüfbasis

- base: 8475814617907901b37b1e5194e7822d1eb14774
- blob:27b5f55a05fbc96fc541696c261c179869dc5cb5  core/hooks/phase_listener.py
- fp:7243958f1ea1d9175675023fc111e5fe546919b074486ed45ea20375a0771671  core/hooks/phase_listener.py
