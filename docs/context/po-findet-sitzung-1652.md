# #1652 PO findet die Sitzung, in der er etwas tun soll, mit einem Klick (Verweis und Suche nach Ticket)

<!-- openspec-zusammenfassung v1 -->
## Zusammenfassung

**Ziel:** Du kommst mit einem Klick in die Sitzung, in der du etwas tun sollst.

**Warum:** Heute wirst du um einen Tastendruck in einer Sitzung gebeten und musst sie erst suchen; manche haben gar kein Fenster.

**Was sich ändert:**
- Jede Bitte an dich trägt einen anklickbaren Verweis auf die Sitzung
- Karten im Cockpit springen per Klick in die Sitzung
- Die Befehlssuche findet Sitzungen über die Ticketnummer, auf allen Rechnern und auch ohne Fenster

**Nicht dabei:** Änderungen an der Herdr-App selbst
<!-- /openspec-zusammenfassung -->

## Anliegen des PO (26.12.2026, wörtlich)

> Dringend: Ich werde ständig aufgefordert z.B. "Drückst du in der Sitzung zu #412…" und dann beginnt für mich fröhliches Osterreiersuchen. Finde einen Weg, wie ich Sitzungen/Sessions besser finden kann. Entweder über eine Suche in Herdr oder über eine direkte Verlinkung. Teilweise sind die Sitzungen wahrscheinlich noch nicht einmal in Herdr registriert…

## Ziel

Wird der PO gebeten, in einer Sitzung etwas zu tun (Leitstände aller Projekte, Cockpit-Karten, Wartehinweise), kommt er mit **einem Klick** genau in diese Sitzung, egal auf welchem Rechner sie läuft (MacBook Pro, iMac, Server) und ob sie mit oder ohne Fenster gestartet wurde.

## Bausteine, die es schon gibt (Leitstand-Befund)

- `herdr-app do agent.focus --terminal <t>` holt eine Sitzung nach vorn.
- Mods mit `link.js` behandeln Cmd-Klicks auf Text in Terminals (Vorbild: `core/herdr-app/openspec-bild/link.js`); `palette` in `mod.json` fügt Befehle zur Befehlssuche hinzu.
- Label `openspec.ticket` ordnet Sitzungen ihrem Ticket zu (#1478); das Cockpit zeigt sie unter „Braucht dich“/„Jetzt gerade“.
- Sitzungen aus `hc run --bg` (ohne Fenster, v. a. iMac) haben nur ein Label `herdr.space`, keinen App-Bereich (#1536, #1646) – genau die findet der PO nicht.

## Erwartet (Anforderung, technischer Weg entscheidet die Sitzung)

1. **Direkte Verlinkung:** Jede Bitte an den PO, in einer Sitzung etwas zu tun, trägt einen anklickbaren Verweis (z. B. auf Ticket plus Rechner), der die Sitzung öffnet bzw. nach vorn holt; auch Karten im Cockpit springen per Klick in die Sitzung.
2. **Suche:** In der Befehlssuche von Herdr findet der PO eine Sitzung über die Ticketnummer (z. B. „1650“ oder „#412“), über alle Rechner.
3. **Sitzungen ohne Fenster** sind ebenfalls erreichbar (Verlinkung öffnet sie sichtbar), oder es gibt sie nicht mehr: Arbeitssitzungen, auf die der PO je zugreifen muss, starten nur mit sichtbarem Bereich.
4. Leitstand-Anweisung und Wartehinweise nennen den Verweis statt einer Beschreibung („in der Sitzung zu #412“).

## Fertig, wenn

Belegt: Aus einer Meldung „bitte in der Sitzung zu #N drücken“ kommt man mit einem Klick in die Sitzung, je ein Fall auf MacBook Pro und auf dem iMac, darunter eine ohne Fenster gestartete; die Suche nach der Ticketnummer findet sie ebenso. Bildbeleg nur vom laufenden Fenster (`herdr-app shot`, #1514).


## Kommentare

Intake: Fast Track. Kein Risiko (Datenverlust, Sicherheit, Kundenwirkung) benannt, daher Fast Track, auch bei großem Umfang.

---

Leitstand-Befund (26.12.): Bei jeder Übergabe an eine frische Sitzung (`workflow.py handoff --same --start`) verliert die Nachfolgerin das Label `openspec.ticket` und heißt nach dem Arbeitsbaum (z. B. `jolly-sleeping-grove`, `whimsical-purring-noodle`) statt `#<N> …`. Heute dreimal beobachtet (#1648, #1650, #1652). Damit verschwindet die Sitzung aus Cockpit und Suche. Gehört in dieses Ticket: Übergabe erbt Ticket-Label und Namen.

---

## Entwurf (vor der Spec, erfundene Beispiele)

![Entwurf](https://github.com/henemm/agent-os-openspec/blob/737a0b7b69fa7c07ad0b8ec77ac71ba33032fc20/docs/artifacts/po-findet-sitzung-1652/entwurf.png?raw=true)

**A (Empfehlung):** Jede Bitte trägt `http://sitzung/<projekt>/<ticket>`. Cmd-Klick sucht beim Klicken die Sitzung zu diesem Ticket (alle Rechner, auch ohne Fenster) und legt sie nach vorn; bleibt nach Übergaben gültig. Die Befehlssuche (⇧⌘P) führt je Sitzung einen Eintrag „Sitzung #N · Titel · Rechner“.
**B:** Bitte nennt die Sitzungsadresse (Cmd-Klick geht heute schon, stirbt bei Übergabe); Suche als eigenes Fenster.

Die Spec geht von A aus. Befund zum Ticket-Label: Übergaben müssen Ticket-Label und Namen `#N …` an die Nachfolgerin vererben.


## Leitstand (26.12.)

Entwurf A ist gewählt, ohne PO-Wahl (erfüllt Verweis und Suche; B stirbt bei Übergaben). Eigene ACs: Karten im Cockpit springen per Klick; Übergabe vererbt Ticket und Namen; Anweisung und Wartehinweise nennen den Verweis; Sitzung ohne Fenster wird beim Klick sichtbar.
