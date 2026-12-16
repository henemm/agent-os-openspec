# Mini-Spec: Warten auf die Freigabe ist kein Hänger (#990)

Der Dirigent meldet eine Sitzung, die auf die Freigabe der Anforderung wartet, als Hänger und startet
dazu eine Fragesitzung. Die Sitzung meldet über herdr bereits `state=du`; der Dirigent liest das nicht.

**Lösung:** `lage_uebersicht.py::parse_agents` übernimmt das Token `state`. `dirigent.py::_ist` setzt
`zustand="wartet_auf_dich"` außer bei `blocked` auch dann, wenn die Sitzung ruht (`idle`/`done`),
`state` gleich `du` ist und `next` nicht mit `/` beginnt. Ein `/`-Befehl bleibt ein Fall für das Anstoßen (#913).

**Verworfene Alternative:** nur `phase3_spec` mit Freigabe-`next` werten. Enger, aber andere offene
PO-Fragen blieben als Hänger gemeldet, und `next` hat zwei Schreibweisen.

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Eine Sitzung, die auf die Freigabe wartet, erscheint unter „wartet auf dich“, ohne Hänger-Meldung und Fragesitzung
- [ ] Regressionslauf grün

## Test Plan

- `pytest tests/test_dirigent_freigabe_990.py`: AC-1 bis AC-5
- Regressionslauf der gesamten Testsuite mit `-n 4`

## Acceptance Criteria

- **AC-1:** Given eine ruhende Sitzung mit `state=du` und `next=approved` in `phase3_spec` seit über 40 Minuten / When der Dirigent plant / Then meldet er sie nur als `melden_wartet`, ohne `melden_haenger`, `melden_steht` oder `anstossen`.
- **AC-2:** Given dieselbe Sitzung mit der Schreibweise `next="Du: Freigabe der Spec (...)"` und Status `done` / When der Dirigent plant / Then meldet er sie ebenfalls nur als `melden_wartet`.
- **AC-3:** Given eine ruhende Sitzung mit `state=du` und einem `/`-Befehl als `next` seit über 5 Minuten / When der Dirigent plant / Then stößt er sie wie bisher an (`anstossen`).
- **AC-4:** Given eine arbeitende Sitzung mit `state=du` und `next=approved` / When der Dirigent ihren Zustand bestimmt / Then gilt sie als `arbeitet` und nicht als wartend auf den PO.
- **AC-5:** Given eine ruhende Sitzung ohne Token `state` oder mit `state=läuft` über der Zeitschwelle / When der Dirigent plant / Then meldet er sie wie bisher als stehend beziehungsweise Hänger.

## Was darf sich nicht ändern

- Sitzungen mit Status `blocked` gelten weiter als wartend auf den PO.
- Anstoßen (#913), Wartefrist (#902) und Hänger-Uhr je Sitzung (#972) verhalten sich unverändert.

## Manuelle Test-Schritte

1. Keine; alles über automatische Tests.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_dirigent_freigabe_990.py`: AC-1 bis AC-5 über `parse_agents` → `_ist` → `plan`

## Scope

`core/hooks/lage_uebersicht.py`, `core/hooks/dirigent.py`, `core/commands/dirigent.md` (ein Satz, Skills neu erzeugt),
`CHANGELOG.md`, `.claude-plugin/plugin.json`. Der offene PR #985 (#967) berührt dieselben Funktionen:
vor dem Ausliefern `origin/main` einholen.

## Bekannte Grenze

Ruht eine Sitzung mitten in einem Schritt, dessen `next` kein Befehl ist (nach vorgelegter Spec), gilt sie
als wartend, auch wenn sie in Wahrheit hängt. Sie erscheint dann in der Liste „wartet auf dich“.
