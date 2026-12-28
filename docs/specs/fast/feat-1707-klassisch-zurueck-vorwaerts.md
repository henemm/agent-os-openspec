# Mini-Spec: feat-1707-klassisch-zurueck-vorwaerts (Issue #1707)

In „Klassisch“ fehlt ein Weg zurück zur vorher gezeigten Sitzung. Zugleich zeigt die Ansicht zwei Suchfelder, einen
unverständlichen Hinweistext und Pfeile in der rechten Leiste, die nur durch Tickets blättern. Entwurf A (Issue-Kommentar
vom 28.12.2026, `docs/artifacts/feat-1707-klassisch-zurueck-vorwaerts/entwurf-hell.png`) ist gewählt.

## Scope

- In: Kopfzeile und rechte Leiste der Ansicht „Klassisch“ (`core/herdr-app/openspec-cockpit/`), Verlauf der Sitzungen,
  zwei Tastenkürzel samt Einrichten und Entfernen (`scripts/herdr_app_cockpit.py`), `docs/bedienung.md`.
- Out: Cockpit und Backlog, eingebaute Suche und Seitenleiste der App, die Kürzel ⌘[ und ⌘] (vorige/nächste Sitzung in der
  Reihenfolge der Seitenleiste). Sitzungen ohne eigenes Fenster in der App (nur Vorschau) kommen nicht in den Verlauf.

## Was ändert sich

- Zwei runde Pfeile ← → rechts neben dem Umschalter, nur in „Klassisch“.
- Der Kopf merkt sich jeden Wechsel der gezeigten Sitzung (höchstens 50, leer nach Neustart der App).
- ⌘Ö geht zurück, ⌘Ä vor. Das ersetzt den Vorschlag ⌘[ / ⌘] aus dem Issue, weil beide schon anders belegt sind.
- Die Kopfzeilen-Suche entfällt in „Klassisch“, der Hinweistext überall.
- In der rechten Leiste entfallen Pfeile, Pfeiltasten und das gelbe Band „Älteres Ticket“; sie folgt immer der gezeigten Sitzung.
  Das nimmt die Entscheidung aus #1310 zurück.

## Acceptance Criteria

- **AC-1:** Given die Ansicht „Klassisch“ / When die Kopfzeile gezeichnet wird / Then fehlt dort „Suchen oder starten“, und es bleibt nur die eingebaute Suche; in Cockpit und Backlog steht unser Suchfeld weiterhin.
- **AC-2:** Given eine beliebige Ansicht / When die Kopfzeile gezeichnet wird / Then erscheint der Text „Ein Klick links führt zurück“ nirgends mehr.
- **AC-3:** Given Sitzung A und danach B wurden in „Klassisch“ gezeigt (auch per Sprung aus Cockpit oder Backlog) / When der PO ← klickt oder ⌘Ö drückt / Then wird A gezeigt, und → oder ⌘Ä zeigt wieder B.
- **AC-4:** Given der PO ist von B zu A zurückgegangen / When er danach Sitzung C wählt / Then entfällt der Vorwärts-Teil, und ← führt von C zu A; dieselbe Sitzung direkt hintereinander zählt nur einmal.
- **AC-5:** Given eine Sitzung im Verlauf wurde geschlossen / When der PO zurück- oder vorgeht / Then wird sie übersprungen und die nächste noch laufende Sitzung in dieser Richtung gezeigt.
- **AC-6:** Given in eine Richtung gibt es keine Sitzung / When die Pfeile gezeichnet werden / Then ist dieser Pfeil ausgegraut und wirkungslos; mit Ziel nennt der Tooltip es („Zurück zu #118 Versandkosten (⌘Ö)“).
- **AC-7:** Given die rechte Leiste ist offen / When eine Sitzung gezeigt wird / Then hat die Leiste keine Pfeile und kein gelbes Band und zeigt immer das Ticket der gezeigten Sitzung.
- **AC-8:** Given ein eingerichteter Leitstand mit bisheriger oder eigener Tastenbelegung / When erneut eingerichtet wird / Then kommen ⌘Ö und ⌘Ä dazu, sofern sie frei sind, eigene Belegungen bleiben unverändert, und „entfernen“ nimmt nur unsere Einträge heraus.
- **AC-9 (nachgelagert):** Given die veröffentlichte Version ist auf MacBook Pro und iMac eingespielt / When dort in „Klassisch“ Bildbeleg und Tastenprüfung laufen / Then sind Pfeile, eine Suche und die Leiste ohne Pfeile zu sehen und die App nimmt ⌘Ö und ⌘Ä an. (nachgelagert)

## Was darf sich nicht ändern

- Lage und Kürzel des Umschalters; „Ticket zeigen“ und „Ausblenden“; welches Ticket die Leiste zu einer Sitzung zeigt.
- Cockpit und Backlog zeigen und verhalten sich wie bisher.
- In Cockpit und Backlog bewirken ⌘Ö und ⌘Ä nichts.

## Test Plan

- Reine Funktionen für Verlauf und Zielsuche mit node (AC-3 bis AC-6).
- Kopfzeile und Leiste mit der vorhandenen Attrappe der App gezeichnet und bedient (AC-1 bis AC-7).
- Einrichten und Entfernen mit bisheriger, eigener und belegter `keys.json` (AC-8).
- AC-9: Folgesitzung auf dem MacBook mit `herdr-app check`/`herdr-app shot`, keine zweite App (#1514).

## Definition of Done

- AC-1 bis AC-8 belegt, betroffene Tests und CI grün, `docs/bedienung.md` angepasst, Notizdatei `changes/1707-*.md` dabei.
- Version veröffentlicht; der Schritt für AC-9 steht im Issue.

## Klarstellungen

- PO-Vorgabe vom 28.12.2026 („ich will buttons (< und >) mit tastatur-kürzeln“): Die beiden Knöpfe tragen die Zeichen `<` und `>` statt ← →. Der Tooltip nennt Kürzel und Ziel („Zurück zu #118 Versandkosten (⌘Ö)“, „Vor zu #120 Gutscheine (⌘Ä)“), ohne Ziel „Zurück“ bzw. „Vorwärts“.
