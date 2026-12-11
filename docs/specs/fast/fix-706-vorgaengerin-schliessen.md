# Mini-Spec: fix-706-vorgaengerin-schliessen (Issue #706)

Startet eine Sitzung ihre Nachfolgerin, bleibt die alte oft offen: Das automatische
Aufräumen gibt nach einem Fehlversuch endgültig auf (letzte Marke ❗, Rückfrage offen,
Zustand kurz nicht lesbar), und der Auftrag zum Schließen steht im Starttext nur als
Rückfall. PO-Vorgabe 11.12.2026: „Immer wenn eine Sitzung eine neue Sitzung startet, muss
sie der neuen Sitzung den Auftrag geben, die alte Sitzung zu schließen.“

## Scope

- In: Starttexte von `workflow.py handoff` (`--same`, nächstes Issue, anderer Rechner,
  `model-switch --start`), neuer Unterbefehl `handoff --close-prev`, Dauerbeobachtung in
  `handoff-cleanup` und `handoff-cleanup-self`, Tests, Doku, CHANGELOG, Version.
- Out: Cloud-Weg (dort gibt es keine herdr-Vorgängerin), herdr-Aufräumer (henemm-infra#632),
  Sitzungsschutz im Haupt-Ordner (`handoff` ist dort schon erlaubt).
- Fehler 2 des Issues (zweite Übergabe in derselben Phase) ist seit #739/#774 behoben und
  durch `tests/test_fix_774_handoff_doppelstart.py` belegt; hier keine Änderung daran.

## Was ändert sich

- **Pflichtschritt im Starttext:** nummerierte Schritte; Schritt 1 ist immer das Schließen
  der Vorgängerin mit genauem Befehl und Nachprüfung (`CLOSED=yes`). Kein „als Rückfall“.
  Auf einem anderen Rechner läuft derselbe Befehl per `ssh` auf dem Quell-Rechner
  (`autonomy.handoff_ort.quelle`, Standard: Rechnername klein geschrieben).
- **`workflow.py handoff --close-prev [<pane>]`:** wartet bis 90 s, schließt die ruhende
  Vorgängerin, prüft, dass ihre Pane weg ist, meldet `CLOSED=yes` oder `CLOSED=no` + `REASON=`.
- **Aufräumen gibt nicht mehr auf:** Es beobachtet weiter (bis 12 Stunden), solange beide
  Sitzungen existieren, statt bei ❗, `blocked`, `working` oder nicht lesbarem Zustand zu enden.
- **Beleg statt Marke:** Ist die Übergabe belegt (Vermerk im Workflow, auch archiviert, im
  Auftrag, oder Startumgebung der Nachfolgerin), zählt nur noch, dass die Vorgängerin ruht.
  Ohne Beleg bleibt ⏳ als letzte Marke Bedingung.

## Was darf sich nicht ändern

- Eine arbeitende (`working`) oder fragende (`blocked`) Vorgängerin wird nie geschlossen.
- Nie das eigene Fenster, nie fremde Fenster, nie ein Arbeitsbereich mit fremden Fenstern.
- Existiert die Nachfolgerin nicht mehr, wird nichts geschlossen (#756).
- `STARTED=already` bei Doppelaufruf aus derselben Sitzung (#668, #774, #815).
- Läufer bleiben stumm mit Exit 0; Sperre je Vorgängerin bleibt.

## Acceptance Criteria

- **AC-1:** Given eine Übergabe mit `handoff --same` oder an das nächste Issue When der Starttext entsteht Then ist Schritt „1.“ das Schließen der Vorgängerin mit Befehl `workflow.py handoff --close-prev <pane>`, verlangt `CLOSED=yes` als Nachprüfung und enthält nirgends „Rückfall“ für das Schließen.
- **AC-2:** Given die Folgesitzung startet auf einem anderen Rechner When der Starttext entsteht Then ist Schritt „1.“ derselbe Schließ-Befehl per `ssh` auf den Quell-Rechner mit absolutem Pfad, herdr-Umgebung und Pane der Vorgängerin.
- **AC-3:** Given eine übergebene, ruhende Vorgängerin When die Nachfolgerin `handoff --close-prev <pane>` ausführt Then wird sie geschlossen, ihr Verschwinden per `pane get` geprüft und `CLOSED=yes` gemeldet; ist sie schon weg, kommt ebenfalls `CLOSED=yes`.
- **AC-4:** Given die Vorgängerin arbeitet, wartet auf eine Antwort, ist die eigene Pane oder hat keinen Übergabe-Beleg When `handoff --close-prev` läuft Then wird nichts geschlossen und `CLOSED=no` mit Grund gemeldet.
- **AC-5:** Given Protokollfall w70/w8D (letzte Marke ❗, Übergabe belegt, auch im archivierten Workflow) When die Vorgängerin ruht Then schließt das Aufräumen sie.
- **AC-6:** Given letzte Marke ❗ ohne Beleg When das Aufräumen prüft Then schließt es nicht, beobachtet aber weiter und schließt, sobald Beleg oder ⏳ vorliegt.
- **AC-7:** Given Protokollfall w8D 15:10 (`agent wait` scheitert, `blocked`), w7W (Zustand nicht lesbar) oder `working` When die Vorgängerin später ruht Then schließt das Aufräumen sie; vorher nie.
- **AC-8:** Given die Vorgängerin ist verschwunden, die Nachfolgerin existiert nicht mehr oder die Gesamtfrist ist um When das Aufräumen prüft Then endet es ohne Schließen mit einer Log-Zeile und gibt die Sperre frei.
- **AC-9:** Given eine Übergabe auf einen anderen Rechner When sich die Vorgängerin selbst aufräumt Then gelten AC-5 bis AC-7 ebenso für `handoff-cleanup-self`.

## Test Plan

1. `tests/test_fix_706_vorgaengerin.py` rot vor, grün nach der Umsetzung; volle Suite grün.
2. Echte Übergabe auf iMac oder Server: Nachfolgerin führt Schritt 1 aus, Vorgängerin ist weg.

## Definition of Done

- Alle Akzeptanzkriterien durch Tests belegt, volle Suite grün, CHANGELOG und Doku aktuell.
- Version ist auf Server und iMac wirksam, eine echte Übergabe ist am Issue belegt.
