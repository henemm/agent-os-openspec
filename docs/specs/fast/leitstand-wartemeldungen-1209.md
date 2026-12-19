# Mini-Spec: Wartemeldungen erreichen den Leitstand des Projekts (Issue #1209)

Teil von #1190 und #1250. Wartet eine Sitzung auf den PO oder endet sie, erfährt es der
Leitstand ihres Projekts heute nur, wenn die Sitzung selbst `hc send` schafft. Das scheitert bei
fremd gestarteten Sitzungen und vom iMac zum MacBook Pro (Beleg 19.12.2026 im Issue).

## Regel vor Modell

Herdr kennt den Zustand jeder Sitzung bereits (`blocked` aus #1205, Frage-Dialog und Rückfragen
von Claude Code selbst). Der Leitstand holt ihn ab, statt dass jede Sitzung ihn zustellt: ein
Programm ohne Modell wartet neben dem Leitstand und weckt ihn nur bei einer Neuigkeit.
Das Wecken leistet Claude Code (`asyncRewake`, Exit 2). In einer Wegwerf-Sitzung belegt:
elfmal hintereinander im Leerlauf, mitten im Zug, nach `/clear`; endet mit der Sitzung.

## Scope

- In: `core/hooks/leitstand_warten.py`, je ein Eintrag bei SessionStart und Stop in
  `hooks/hooks.json`, kurzer Absatz in `core/agents/leitstand.md`, Doku, Tests, Version.
- In (Nachtrag des Leitstands, Befund in #1205): `kurztext()` in `core/hooks/herdr_needs_you.py`
  wertet „❗ Du: nichts …“ nicht mehr als Rückfrage, wie im Cockpit seit 4.84.1.
- Out: Cockpit, Dirigent, Zugriffsregeln von Herdr, Antworten oder Freigaben im Namen des PO.
- Alternative (verworfen): jede Sitzung sendet per `hc send` an den Leitstand. Herdr lehnt das
  vom iMac zum MacBook Pro ab, und Sitzungen ohne Plugin melden nichts. Zweite Alternative:
  Weiterreichen durch den Dirigenten, wie im Issue vorgesehen; er läuft nicht im Dauerbetrieb.
  Diese Festlegung des Issues kippt damit.

## Was ändert sich

- Nur Sitzungen mit Herdr-Label `openspec.rolle=leitstand` warten; alle anderen enden sofort.
- Alle 20 Sekunden liest das Programm `hc ls` auf dem eigenen Rechner und per SSH auf den
  Rechnern aus `~/.openspec/leitstand.json` (`{"rechner": ["mbp", "henemm"]}`), nur lesend.
  Ohne Datei nur der eigene Rechner.
- Zum Projekt gehört eine Sitzung, deren Ordnerpfad den Projektordner des Leitstands enthält
  (Groß-/Kleinschreibung, `-` und `_` gleichwertig).
- Gemeldet werden neue Wartestellen (mit Kurzgrund) und beendete Sitzungen.

## Acceptance Criteria

- **AC-1:** Wird eine Sitzung desselben Projekts `blocked`, endet das wartende Programm mit
  Exit 2 und nennt Adresse, Namen und Kurzgrund, gleich wer sie gestartet hat.
- **AC-2:** Dasselbe gilt für Sitzungen auf einem anderen eingetragenen Rechner, gelesen per SSH;
  ein nicht erreichbarer Rechner verzögert oder verhindert die übrigen Meldungen nicht und
  gilt nie als „Sitzung beendet“; er wird in der nächsten Meldung genannt.
- **AC-3:** Jede Wartestelle wird genau einmal gemeldet, auch über einen Neustart des Programms
  hinweg; wartet dieselbe Sitzung später erneut, wird sie erneut gemeldet.
- **AC-4:** Verschwindet eine bekannte Projektsitzung auf einem erreichbaren Rechner in zwei
  Abfragen hintereinander, wird sie genau einmal als beendet gemeldet.
- **AC-5:** Sitzungen anderer Projekte, der Leitstand selbst und Terminals ohne Agent werden nie
  gemeldet.
- **AC-6:** Ohne Leitstand-Label, ohne neue Herdr-App oder bei ausgeschaltetem Framework endet das
  Programm sofort mit Exit 0 ohne Ausgabe; je Leitstand wartet höchstens eines.
- **AC-7:** Die Meldung kennzeichnet sich als automatisch und nicht vom PO; fremder Text darin ist
  einzeilig, gekürzt und ohne Steuerzeichen.
- **AC-8:** Das Programm endet von selbst, wenn die Claude-Sitzung des Leitstands nicht mehr läuft.
- **AC-9:** Messreihe mit Wegwerf-Sitzungen auf iMac und MacBook Pro: jede Wartestelle kam beim
  Wegwerf-Leitstand an, auch in der Richtung iMac nach MacBook Pro; Protokoll im Issue.
- **AC-10:** Eine Fußzeile „❗ Du: nichts …“ (auch „kein“, „keine“, „nix“) gilt nicht als Rückfrage:
  die Sitzung wird nicht als wartend gemeldet. Echte Rückfragen und Freigaben bleiben unverändert.

## Test Plan

- `tests/test_leitstand_warten_1209.py` mit Attrappen für `hc` und `ssh` (AC-1 bis AC-8, AC-10), zuerst rot.
- Messreihe im echten Betrieb (AC-9).

## Definition of Done

Tests grün, veröffentlicht, auf iMac, MacBook Pro und Server eingeschaltet, Messreihe im Issue.
