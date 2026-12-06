# Modell je Sitzung (Issue #759)

Beim Start der Folgesitzung über die Übergabe (`workflow.py handoff --start` und
`handoff --same --start`, Weg herdr) wählt das Framework das Modell per
`claude --model <name>`. Ziel: ein günstiges Modell für die koordinierende
Hauptsitzung, ein größeres nur dort, wo das Urteil entsteht.

## Zuordnung

| Fall | Modell |
|------|--------|
| Intake-Stufe 4-6 und nächster Befehl `/20-analyse` oder `/30-write-spec` | `deep` |
| alles andere (Fast Track, Stufe 0 und 1-3, `/00-intake`, `/10-context`, `/40-tdd-red`, `/50-implement`, `/60-validate`, nächstes Auftrags-Issue) | `default` |

Ist nur `default` gesetzt, gilt es überall. Ist nur `deep` gesetzt, gilt es nur in
den tiefen Phasen; sonst startet die Sitzung ohne `--model` (Standardmodell des Kontos).

## Beispiel

```yaml
autonomy:
  session_model:
    default: sonnet
    deep: opus
```

## Abschaltung

Block weglassen oder `session_model: false`. Ohne gültigen Eintrag startet die
Sitzung wie bisher ohne `--model`.

## Aliasse und Modellnamen

Empfohlen sind Alias-Namen wie `sonnet` oder `opus`; volle Modell-IDs (mit Punkt,
Bindestrich, Ziffern) sind ebenfalls erlaubt. Geprüft wird nur die Form
(`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`); ein ungültiger Wert (leer, Liste, Zahl,
Leerzeichen, Shell-Zeichen) wird verworfen und die Sitzung startet ohne `--model`,
nie mit Abbruch (Log-Zeile in `.claude/herdr_plan_pane.log`). Ein richtig geformter,
aber falscher Modellname lässt `claude` beim Start scheitern; deshalb Aliasse verwenden.

## Cloud

Cloud-Sitzungen folgen dieser Zuordnung nicht: Dort wird das Modell in der
Einstellung der Cloud-Sitzung gewählt. Ohne herdr und beim Weg `inline` ändert sich nichts.

## Rechner der Folgesitzung (`handoff_ort`, Issue #585)

`autonomy.handoff_ort: {starter: <Pfad zu sitzung-starten.sh>, projekt: <Schlüssel>, maschine: iMac}`
lässt `handoff --start` (nächstes Auftrags-Issue, Weg herdr, nicht `--same`, nicht auf macOS) den
Starter mit `--ort <projekt>` fragen. Bei `ZIEL=iMac` startet die Sitzung per `herdr --machine iMac`
im gemeldeten `ORDNER` (`taskpolicy -b claude …`); jede andere Antwort oder jeder Fehler → lokaler Start wie bisher.
Nach erfolgreichem Fernstart schließt sich die Vorgängerin auf dem Quell-Rechner selbst
(`CLEANUP=self`, Runner `herdr_bridge.py handoff-cleanup-self`, #766), da die Nachfolgerin
auf dem anderen Rechner ihre Panes nicht erreicht.

## Messen

`scripts/token_report.py` weist einen Block „Modell“ aus (Tokens je Modell,
fehlendes Modell als „unbekannt“).
