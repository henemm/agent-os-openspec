# Mini-Spec: Rechnerleiste ein- und ausklappbar, wild-server ergänzen (Issue #1370)

Teil von #1250, baut auf #1262 (Auslastung) und #1371 (Projektblöcke) auf. PO-Auswahl 21.12.2026: **Entwurf B**
(feste Reihenfolge, farbige Marken, „Details“; Bilder und Texte im Kommentar am Issue). Nur Anzeige: Der Dirigent
bekommt keinen neuen Rechner.

## Scope

- In: `core/herdr-app/openspec-cockpit/auslastung.js` (Modell der Zeile, Reihenfolge, Kurznamen), `main.js`
  (Zeichnen, Klick, Merken), `core/hooks/dirigent_auslastung.py` (zusätzliche Rechner nur für die Anzeige),
  Tests, `docs/bedienung.md`, Notizdatei `changes/1370-cockpit-rechnerleiste.md` (keine Versionsnummer).
- Out: `dirigent_rechner.laden()`, `dirigent_messung.messen()` und jede Ortswahl (Sitzungsstart) bleiben unverändert.

## Acceptance Criteria

- **AC-1:** Given eine Messung mit iMac, Server, MacBook Pro und wild-server / When das Cockpit die Übersicht zeigt und
  nichts gemerkt ist / Then steht unter den Projekten genau eine eingeklappte Zeile mit je einer Marke
  „<Name> <belegt>/<Plätze> <Zustand>“ in fester Reihenfolge iMac, MacBook Pro, Server, danach übrige Rechner; frei in
  Grün, voll in Gelb, ausgelastet in Rot, nicht erreichbar in Grau, und am Ende „Details“.
- **AC-2:** Given die eingeklappte Zeile / When der Nutzer „Details“ klickt / Then erscheint die Tabelle „Auslastung der
  Rechner“ mit denselben Rechnern in derselben Reihenfolge; ein Klick auf die Kopfzeile der Tabelle klappt sie wieder ein.
- **AC-3:** Given die Tabelle ausgeklappt / When ein Rechner „voll“, „ausgelastet“ oder „nicht erreichbar“ ist / Then
  steht sein Hinweis (z. B. „5 ruhende belegen Plätze“, „Prozessor über Grenze“, „letzter Stand vor 14 Min.“) vollständig
  in einer zweiten Zeile unter dem Zustandswort und wird nie abgeschnitten.
- **AC-4:** Given der Nutzer klappt auf oder zu / When das Cockpit neu startet oder die Ansicht wechselt / Then gilt die
  gemerkte Wahl (Schlüssel im geteilten Merker `openspec.leitstand`); ohne Wahl ist es eingeklappt.
- **AC-5:** Given ein schmales Fenster (Breite unter 760) / When eingeklappt gezeichnet wird / Then heißt „MacBook Pro“
  „MB Pro“ und „nicht erreichbar“ „weg“, die Marken stehen in einer Zeile und brechen nicht um.
- **AC-6:** Given ein Rechner, der nicht erreichbar ist / When eingeklappt und ausgeklappt gezeichnet wird / Then zeigt die
  Marke Grau mit „nicht erreichbar“ (schmal „weg“), die Tabelle den letzten bekannten Stand mit Alter; die anderen
  Rechner bleiben unberührt.
- **AC-7:** Given `hc machine ls` kennt einen Rechner (z. B. wild-server), der nicht in der Rechnerliste des Dirigenten
  steht, und dessen eigene `rechner.json` hat Plätze / When `dirigent_auslastung.py` läuft / Then erscheint er mit den
  Plätzen seines eigenen Eintrags und seiner Last in der Ausgabe, unter seinem `hc`-Namen (nie als „Server“); ein
  Rechner ohne lesbare `rechner.json` oder ohne Plätze entfällt; ein schon bekannter (gleicher Name oder gleicher
  `ssh`-Alias) wird nicht doppelt gezeigt.
- **AC-8:** Given der zusätzliche Rechner aus AC-7 / When der Dirigent Rechner und Plätze lädt oder Sitzungen startet /
  Then ist er dort nicht enthalten (`dirigent_rechner.laden()` und `dirigent_messung.messen()` liefern unverändert nur
  die eigene Liste); die Anzeige erzeugt keine Plätze und keine Sperrentscheidung für ihn außer der Anzeige „ausgelastet“.
- **AC-9:** Given ein zusätzlicher Rechner antwortet nicht oder `hc` fehlt / When die Messung läuft / Then bleibt die
  bisherige Ausgabe vollständig, der Lauf wirft nie und braucht höchstens 20 s je Zusatzrechner.

## Was darf sich nicht ändern

- Klick auf eine Marke bzw. Tabellenzeile filtert weiter auf die Sitzungen dieses Rechners.
- Zustandsregeln (frei/voll/ausgelastet/nicht erreichbar) und „gemessen vor … s“ bleiben wie in #1262.
- Ohne Messung wird weder Zeile noch Tabelle gezeigt.

## Test Plan

- Unit- und Zeichentests (node, Harness wie #1371), Python-Test für AC-7 bis AC-9 mit untergeschobenem `hc`.
- Durchlauf als Nutzer mit erfundenen Daten im Zeichen-Harness, gerendert als Bild. Der Beleg „im echten Fenster mit
  allen vier Rechnern“ braucht Hennings Mac und folgt erst, wenn der PO „jetzt ist ein Test möglich“ schreibt.

## Definition of Done

- Alle AC erfüllt und per Test belegt, Build/Tests grün, `docs/bedienung.md` angepasst, Notizdatei `changes/1370-cockpit-rechnerleiste.md` vorhanden.

## Inline-Test

- [ ] Reihenfolge, Kurznamen, Merken (node) · [ ] Zeichnen eingeklappt/ausgeklappt/schmal · [ ] Zusatzrechner (pytest)
