# Ticket-Zusammenfassung in Alltagssprache (#1283)

Jedes Issue trägt oben einen festen Block mit vier Teilen. Der PO versteht und bewertet
damit ein Ticket, ohne den technischen Text zu lesen. Die laufende Claude-Sitzung
schreibt den Block selbst (kein zusätzlicher Modellaufruf); Programme lesen ihn ohne
Modell.

## Form (Vertrag, Version v1)

```
<!-- openspec-zusammenfassung v1 -->
## Zusammenfassung

**Ziel:** <ein bis zwei Sätze>

**Warum:** <ein bis zwei Sätze>

**Was sich ändert:**
- <Punkt 1>
- <Punkt 2, höchstens drei Punkte>

**Nicht dabei:** <ein Satz; "Nichts Besonderes." ist erlaubt>
<!-- /openspec-zusammenfassung -->
```

Regeln: Ziel, Warum und Nicht dabei sind nicht leer; ein bis drei Punkte; jedes Teil
höchstens 400 Zeichen; jedes Teil steht in einer Zeile (Zeilenumbrüche werden beim
Schreiben zu Leerzeichen). Es gibt nie mehr als einen Block; der übrige Issue-Text
bleibt unverändert.

## Lesen ohne Modell

1. Block suchen: Text zwischen `<!-- openspec-zusammenfassung v1 -->` und
   `<!-- /openspec-zusammenfassung -->` (erster Treffer, `\r\n` als `\n` behandeln),
   etwa Regex `<!-- openspec-zusammenfassung v1 -->(.*?)<!-- /openspec-zusammenfassung -->`
   mit DOTALL.
2. Darin zeilenweise:
   - `^\*\*Ziel:\*\* (.*)$`
   - `^\*\*Warum:\*\* (.*)$`
   - `^\*\*Was sich ändert:\*\*$`, danach jede direkt folgende Zeile mit `- ` ist ein Punkt
   - `^\*\*Nicht dabei:\*\* (.*)$`
3. Fehlt der Block oder ein Teil: keine Zusammenfassung vorhanden.

Referenz-Umsetzung: `core/hooks/ticket_zusammenfassung.py` (`parse`).

## Beispiel

```
<!-- openspec-zusammenfassung v1 -->
## Zusammenfassung

**Ziel:** Jedes Ticket hat oben eine kurze Zusammenfassung, die man ohne Technikwissen versteht.

**Warum:** Der PO muss Tickets bewerten, der technische Text ist dafür zu lang und zu schwer.

**Was sich ändert:**
- Beim Anlegen eines Tickets schreibt Claude die Zusammenfassung.
- Nach der Freigabe der Spec wird sie geschärft.

**Nicht dabei:** Die Anzeige im Cockpit kommt in einem eigenen Ticket.
<!-- /openspec-zusammenfassung -->
```

## Befehle

```
python3 .claude/hooks/ticket_zusammenfassung.py read <N>
python3 .claude/hooks/ticket_zusammenfassung.py write <N> --ziel "…" --warum "…" \
    --aendert "…" [--aendert "…" ...] --nicht-dabei "…"
```

- `read` gibt `ZUSAMMENFASSUNG=vorhanden|fehlt|offline` aus, bei `vorhanden` zusätzlich
  `ZIEL=`, `WARUM=`, je Punkt eine Zeile `AENDERT=` und `NICHT_DABEI=`.
- `write` gibt `ZUSAMMENFASSUNG=geschrieben|ersetzt|unveraendert|offline` aus. Ohne Block
  steht der neue am Anfang, mit Leerzeile vor dem bisherigen Text; vorhandene Blöcke
  werden durch genau einen ersetzt. Ungültige Teile: Exit 1 mit deutscher Meldung
  (`FEHLER=…`), am Issue ändert sich nichts.
- GitHub über `gh issue view N --json body` und `gh issue edit N --body-file …`
  (Timeout 20 s). Fehlt `gh` oder ist GitHub nicht erreichbar: `ZUSAMMENFASSUNG=offline`,
  Exit 0; kein Ablauf wird angehalten.

## Wer schreibt und liest wann

| Wer | Wann | Was |
|-----|------|-----|
| `/00-intake` (Schritt 1e) | beim Einstieg in ein Issue | `read`; nur bei `fehlt` schreibt Claude die vier Teile aus dem Issue-Text |
| `/30-write-spec` (nach Freigabe) | nach `approved` | Teile aus Spec und PO-Briefing schärfen, `write` ersetzt den Block |
| Leiste im Cockpit (#1278) | beim Anzeigen | liest den Block ohne Modell (Regel oben) |
| Altbestands-Nachtrag (#1284) | einmalig für alte Issues | schreibt den Block per `write` |
