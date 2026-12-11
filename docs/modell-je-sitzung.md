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

## Fable-Sperre (#782)

Ein Wert, der `fable` enthält (Groß-/Kleinschreibung egal), wird nie gewählt: Ist
`deep` Fable, gilt `default`; ist `default` Fable, startet die Sitzung ohne `--model`.
Das gilt für alle Übergaben und für `model-switch`.

## Sofort beim Intake (#782)

`/00-intake` ruft nach `workflow.py start` und `workflow.py estimate` den Befehl
`workflow.py model-switch --start` auf. Er vergleicht das Modell, das die Zuordnung
oben für den nächsten Schritt wählt (`TARGET=`), mit dem Modell der laufenden
Sitzung (`CURRENT=`, aus `message.model` der jüngsten Assistenten-Zeile im eigenen
Transcript, verglichen über die Familie `sonnet`, `opus`, `haiku`, `fable`):

| Fall | Ausgabe | Wirkung |
|------|---------|---------|
| kein Ziel konfiguriert, laufendes Modell unbekannt oder gleiche Familie | `SWITCH=no` | Intake läuft weiter |
| Modell weicht ab, Weg herdr möglich | `SWITCH=yes` | mit `--start` frische Sitzung mit `--model <ziel>` als eigener Arbeitsbereich im gleichen Worktree (wie `handoff --same --start`, Zeilen `STARTED=`, `FOOTER=`); die alte endet mit ⏳ |
| Modell weicht ab, kein herdr (Cloud, keine Pane, Autonomie nicht `auto`) | `SWITCH=hint` + `HINT=<Satz>` | kein Start; der Satz kommt in die Schlusszeile |

Der Befehl wirft nie und endet immer mit Exit 0. Ohne `session_model`-Block meldet er
`SWITCH=no`; Konsumenten-Projekte merken also nichts.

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

`autonomy.handoff_ort: {starter: <Pfad zu sitzung-starten.sh>, projekt: <Schlüssel>, maschine: iMac, quelle: <ssh-Name>}`
lässt `handoff --start` (nächstes Auftrags-Issue, Weg herdr, nicht `--same`, nicht auf macOS) den
Starter mit `--ort <projekt>` fragen. Bei `ZIEL=iMac` startet die Sitzung per `herdr --machine iMac`
im gemeldeten `ORDNER` (`taskpolicy -b claude …`); jede andere Antwort oder jeder Fehler → lokaler Start wie bisher.
Nach erfolgreichem Fernstart schließt sich die Vorgängerin auf dem Quell-Rechner selbst
(`CLEANUP=self`, Runner `herdr_bridge.py handoff-cleanup-self`, #766). Zusätzlich hat die Nachfolgerin als
Schritt 1 den Auftrag, sie per `ssh <quelle>` mit `workflow.py handoff --close-prev <pane>` zu schließen und das
zu prüfen (#706). `quelle` ist der Name, unter dem der andere Rechner den Quell-Rechner per ssh erreicht;
ohne Angabe gilt dessen Rechnername in Kleinbuchstaben.

## Messen

`scripts/token_report.py` weist einen Block „Modell“ aus (Tokens je Modell,
fehlendes Modell als „unbekannt“).
