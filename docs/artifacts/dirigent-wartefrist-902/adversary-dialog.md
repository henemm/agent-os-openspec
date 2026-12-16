# Adversary Dialog — dirigent-wartefrist-902
Spec: docs/specs/fast/dirigent-wartefrist-902.md
Datum: 2026-12-16 07:58

## Checkliste
- [ ] **AC-1:** Given ein aktiver Workflow / When `waiting "x" --bis <künftige ISO-Zeit>` läuft / Then stehen `waiting_on` und `waiting_until` mit Zeitzone im State; bei ungültiger oder vergangener Zeit Exit 1 und unveränderter State.
- [ ] **AC-2:** Given eine Frist ist gesetzt / When `--clear`, `waiting` ohne `--bis` oder ein anderer Wartegrund folgt / Then ist Token `wartet_bis` leer.
- [ ] **AC-3:** Given eine Sitzung mit `wartet_bis` in der Zukunft, länger als die doppelte Schwelle unverändert / When `plan` läuft / Then gibt es nur `melden_geplant`, zwei Läufe liefern denselben Eintrag.
- [ ] **AC-4:** Given die Frist ist abgelaufen und die Sitzung steht / When `plan` und `_ausfuehren` laufen / Then wird genau einmal `wecken` gesendet und `{bis, ts}` vermerkt; ein Sendefehler wird protokolliert und im nächsten Lauf wiederholt.
- [ ] **AC-5:** Given geweckt, seit mindestens 5 Minuten, Sitzung steht weiter mit derselben Frist / When `plan` läuft / Then liefert er `melden_haenger` und kein zweites `wecken`.
- [ ] **AC-6:** Given die Frist ist vor Kurzem abgelaufen und die Sitzung arbeitet / When `plan` läuft / Then gibt es erst dann `melden_steht`, wenn die Schwelle seit Fristablauf überschritten ist.
- [ ] **AC-7:** Given eine Sitzung ohne `wartet_bis` oder mit unlesbarem Wert / When `plan` läuft / Then verhält sie sich wie bisher.
- [ ] **AC-8:** Given `melden_geplant` oder `wecken` im Plan / When Störungen und Wiederholungen geprüft werden / Then startet keine Fragesitzung und `melden_geplant` wird nie als Wiederholung gezählt.
- [ ] **AC-9:** Given eine Sitzung mit aktivem Workflow / When der Fußzeilen-Hinweis erzeugt wird / Then erklärt er, dass geplantes Warten auf einen Termin mit `--bis <ISO-Zeit>` vermerkt wird.

## Dialog

### Runde 1
**Adversary:**
**Implementierer:**

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
