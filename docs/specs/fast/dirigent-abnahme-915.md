# Mini-Spec: Dirigent nimmt jedes Issue gegen sein eigentliches Ziel ab (#915)

Teil von Epic #894, baut auf #895 (Dienst), #897/#917 (Fragesitzungen). PO-Vorgabe 2026-12-15: Der Dirigent
soll „genau hinschauen, ob die Issues ihr eigentliches Ziel auch wirklich erreichen". Anlass: #896,
henemm-infra#715, #913 und #897 waren geschlossen, das Ziel war nicht erreicht.

## Scope
- agent-os-openspec: neu `core/hooks/dirigent_abnahme.py`; `core/hooks/dirigent_dienst.py` (Aufruf je Lauf, Schließgrund, Abnahmesitzungen aus der Platzrechnung), `core/hooks/dirigent.py` (Nachfolger erst nach Abnahme, Schließgrund im Soll, CLI `abnahme`), `core/commands/dirigent.md`, Tests, CHANGELOG, Version.
- henemm-infra (eigenes Issue dort, gehört zur Definition of Done): Seitenleiste zeigt ◆, ✓ und ❗ nach `abnahmen.json`.
- Nicht im Scope: Epic-Abnahme und Wiederholungs-Störung (#916), Abschlussbericht (#919), Telegram/Claude MQ.

## Begriffe
- **Ablage** `abnahmen.json` im Datenordner des Dienstes: `repo#n` -> `{status, versuche, seit, pane, rechner, befund}`; ein Eintrag je Issue, auch wenn es in mehreren Aufträgen steht.
- **Status:** `offen` (vom Dienst offen gesehen) → `geschlossen` (wartet auf Abnahme) → `laeuft` (Abnahmesitzung gestartet) → `erreicht` | `nicht_erreicht` (wieder geöffnet, Umsetzung läuft erneut) | `po` (zweites „nicht erreicht").
- **Abnahmepflichtig** ist nur ein Issue, das der Dienst selbst offen gesehen hat. Was bei Einführung oder beim Anlegen des Auftrags schon zu war, zählt wie bisher als fertig (keine Welle alter Abnahmen).

## Verhalten
1. Wechselt ein offen gesehenes Issue auf geschlossen, wird es `geschlossen`. Mit Schließgrund „not planned" gibt es keine Abnahme; es zählt sofort als fertig.
2. **Vorprüfung ohne Modell.** „Nicht erreicht" ohne Sitzung, wenn eines davon feststeht: (a) ein verknüpfter PR (Closes) ist nicht gemergt; (b) das Repo hat `.github/workflows/release.yml`, und 30 Minuten nach dem Merge gibt es kein Release, das jünger als der Merge ist (vorher: warten); (c) eine im PR geänderte Spec (`docs/specs/**/*.md`) hat unter `## Definition of Done` offene Kästchen `- [ ]`.
3. **Abweichung vom Issue-Text:** Gibt es gar keinen verknüpften PR, entscheidet die Abnahmesitzung und bekommt diesen Hinweis. Grund: Betriebs- und Messaufgaben haben keinen PR; die Regel würde sie immer wieder öffnen.
4. Scheitert eine Abfrage (gh, Netz), passiert nichts; der nächste Lauf versucht es erneut. Ein Ausfall ist nie ein Befund.
5. **Abnahmesitzung:** genau eine je Schließung, frische Sitzung mit Label `Abnahme #n`, Modell Opus, auf dem ersten erreichbaren Rechner laut Ortsregel (#888). Höchstens 2 gleichzeitig; weitere warten. Sie belegt keinen Umsetzungsplatz und wird vom Plan nie geschlossen oder angestoßen. Wartet sie auf den PO, steht sie in `wartet.json`.
6. Ihr Auftrag: Problem, Akzeptanzkriterien und DoD lesen, das eigentliche Ziel am **laufenden Zustand** prüfen (Dienst läuft, Eintrag wirkt, Verhalten unter echten Bedingungen wie Cron), nicht an Phase oder Testlauf. Nichts umsetzen, das Issue weder öffnen noch schließen, keine Aktion auf Hennings Geräten. Ergebnis ist genau ein Kommentar, dessen erste Zeile `Abnahme: erreicht` oder `Abnahme: nicht erreicht` lautet, darunter der Beleg.
7. Der Dienst liest das Ergebnis aus den Kommentaren: nur nach dem Start der Sitzung, nur von Autoren mit Schreibrecht (OWNER, MEMBER, COLLABORATOR), die erste Zeile muss passen; der jüngste gültige Kommentar gilt.
8. **Erreicht** → Status `erreicht`, das Issue zählt als fertig, Nachfolger dürfen starten.
9. **Nicht erreicht (erstes Mal)** → der Dienst öffnet das Issue wieder (bei der Vorprüfung schreibt er den Befund selbst als Kommentar); der normale Plan startet die Umsetzung erneut.
10. **Nicht erreicht (zweites Mal)** → Issue wieder öffnen, Status `po`: der Dienst startet es nicht erneut, führt es in `wartet.json` (❗) und schreibt einen Kommentar, dass der PO entscheidet. `dirigent.py abnahme neu <repo>#<n>` gibt einen neuen Anlauf frei. Wird das Issue im Status `po` geschlossen, gilt das als Entscheidung: fertig ohne weitere Abnahme.
11. Steht die Abnahmesitzung 30 Minuten idle oder ist ihre Pane weg und fehlt das Ergebnis, entsteht die Störung `abnahme_ohne_ergebnis` (genau eine Fragesitzung nach #897). Ein später eintreffendes Ergebnis gilt weiterhin.
12. Liegt das Ergebnis vor und ist die Sitzung idle/done, schließt der Dienst ihren Arbeitsbereich.
13. Solange ein Issue geschlossen, aber nicht abgenommen ist, starten seine Nachfolger nicht. Die Umsetzungssitzung wird wie bisher beim Schließen des Issues geschlossen.
14. Jeder Schritt steht in `dirigent.log`. Fehler in der Abnahme brechen den Lauf nie ab und verhindern nie andere Aktionen; gescheiterter Start, gescheitertes Öffnen oder Schließen → Exit 1 und neuer Versuch im nächsten Lauf.
15. Seitenleiste: geschlossen ohne Abnahme ◆, abgenommen ✓, Status `po` ❗. Ohne Eintrag oder ohne Datei Anzeige wie heute.

## Verworfene Alternativen
- Reine Regelprüfung ohne Modell: das Ziel jedes Issues wird anders geprüft (Cron-Eintrag, Seitenleiste, Gate-Verhalten); Regeln decken nur Punkt 2 ab.
- Die Abnahmesitzung öffnet das Issue selbst: Anweisungen an Sitzungen wirken nicht zuverlässig (#917); Öffnen und Zählen macht der Dienst.

## Test Plan
- Unit-Tests mit Attrappen für gh-Abfragen, Sitzungsstart, Pane-Status und Schließen; Ablage im Testordner. Jeder Test ruft `dirigent_dienst.run` über mehrere Läufe auf, damit Übergänge und Entprellung echt geprüft werden.
- Bestehende Tests zu #881–#918 bleiben grün.
- henemm-infra: Anzeigetest der Seitenleiste mit Beispiel-`abnahmen.json`.
- Echtlauf unter Cron nach Veröffentlichung (siehe Definition of Done).

## Definition of Done
- Tests grün, Version und CHANGELOG aktualisiert, ausgeliefert und Version veröffentlicht.
- Seitenleiste in henemm-infra ausgeliefert und auf dem Server wirksam (◆/✓ an einem echten Issue gesehen).
- Echtlauf unter Cron im Server-Protokoll belegt: ein echtes geschlossenes Issue erhielt eine Abnahmesitzung und einen Kommentar, der Dienst-Zustand steht danach auf `erreicht` oder `nicht_erreicht`.

## Acceptance Criteria
- **AC-1:** Given ein offen gesehenes Issue eines Auftrags ist nun geschlossen und die Vorprüfung ist ohne Befund / When der Dienst mehrmals läuft / Then startet genau eine Abnahmesitzung, auch wenn das Issue in zwei Aufträgen steht.
- **AC-2:** Given ein Issue war beim ersten Lauf schon geschlossen oder wurde als „not planned" geschlossen / When der Dienst läuft / Then startet keine Abnahme und das Issue zählt als fertig.
- **AC-3:** Given PR nicht gemergt, Release fehlt 30 Minuten nach dem Merge oder die DoD hat offene Kästchen / When die Vorprüfung läuft / Then gilt „nicht erreicht" ohne Sitzung, mit Befund als Kommentar.
- **AC-4:** Given eine Abfrage scheitert oder das Release fehlt erst seit weniger als 30 Minuten / When die Vorprüfung läuft / Then wird weder geöffnet noch eine Sitzung gestartet, der nächste Lauf prüft erneut.
- **AC-5:** Given die Sitzung kommentiert „Abnahme: erreicht" / When der Dienst läuft / Then ist der Status `erreicht`, Nachfolger dürfen starten und die fertige Sitzung wird geschlossen.
- **AC-6:** Given das erste „Abnahme: nicht erreicht" / When der Dienst läuft / Then ist das Issue wieder offen und die Umsetzung startet erneut über den normalen Plan.
- **AC-7:** Given das zweite „nicht erreicht" / When der Dienst läuft / Then startet keine Umsetzung mehr, das Issue steht in `wartet.json`, und `abnahme neu` gibt es wieder frei.
- **AC-8:** Given ein Kommentar ist älter als der Sitzungsstart, stammt von einem Autor ohne Schreibrecht oder nennt das Ergebnis nicht in der ersten Zeile / When der Dienst liest / Then zählt er nicht als Ergebnis.
- **AC-9:** Given die Sitzung steht 30 Minuten idle oder ihre Pane ist weg, ohne Ergebnis / When der Dienst läuft / Then entsteht genau eine Störung mit Fragesitzung und keine zweite Abnahmesitzung.
- **AC-10:** Given eine Abnahmesitzung läuft / When der Plan rechnet / Then belegt sie keinen Umsetzungsplatz und erhält keine Aktion; mehr als 2 laufen nie gleichzeitig.
- **AC-11:** Given ein Issue ist geschlossen, aber nicht abgenommen / When der Plan rechnet / Then startet sein Nachfolger nicht, die Umsetzungssitzung wird trotzdem geschlossen.
- **AC-12:** Given Start, Öffnen oder Schließen scheitert / When der Lauf endet / Then Exit 1 mit Protokollzeile, andere Aktionen laufen weiter, der nächste Lauf versucht es erneut.
- **AC-13:** Given `abnahmen.json` enthält `geschlossen`/`laeuft`, `erreicht` und `po` / When die Seitenleiste zeichnet / Then zeigt sie ◆, ✓ und ❗; ohne Datei zeigt sie die Issues wie heute.

## Was darf sich nicht ändern
- `starten`, `schliessen` (#895), `anstossen` (#913), Fragesitzungen (#897, #917) und Platzrechnung bleiben wie bisher.
- Der Altweg `dirigent.py plan` ohne Dienst verhält sich unverändert (ohne Abnahme-Angabe zählt geschlossen als fertig).
- `dirigent.plan()` bleibt rein, ohne Datei- oder Netzzugriff.

## Manuelle Test-Schritte
Keine für den PO; alles automatisiert, der Echtlauf wird von Claude im Server-Protokoll belegt.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test: Statusübergänge AC-1, AC-2, AC-5 bis AC-7
- [ ] Test: Vorprüfung AC-3, AC-4
- [ ] Test: Ergebnis lesen AC-8, ohne Ergebnis AC-9
- [ ] Test: Plan und Plätze AC-10, AC-11; Fehlerwege AC-12
- [ ] Test (henemm-infra): Anzeige AC-13
