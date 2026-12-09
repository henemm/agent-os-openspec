# Mini-Spec: fix-755-anderswo-abgeschlossen (Issue #755)

Wird ein Workflow auf einem anderen Rechner zu Ende geführt (Übergabe, z. B. wegen des
Test-Postfachs nur auf dem Server), bleibt auf dem Quell-Rechner der alte Stand liegen. Seitenleiste
und Hook melden dort tagelang einen offenen Pflicht-Schritt, obwohl Issue geschlossen und PR
gemergt sind. Der einzige Ausweg war `abandon`, das den Workflow fälschlich als „abgebrochen“
archiviert. Teil von Epic #734.

## Scope

- In: `workflow.py reconcile` nennt zusätzlich den Issue-Stand und schlägt bei „Issue geschlossen
  und PR gemergt“ den Abschluss vor; neuer Befehl `workflow.py closed-elsewhere`, der den lokalen
  Stand als „anderswo abgeschlossen“ archiviert, nachdem er beides selbst bei GitHub geprüft hat;
  CHANGELOG, Patch-Version.
- Out: Export/Import des Workflow-States zwischen Rechnern (Wunsch (a) aus #755), Änderungen an
  `abandon`, `complete` oder an den Phasen-Gates.

## Was ändert sich

- `reconcile` gibt eine neue Zeile `ISSUE_CLOSED=ja|nein|unbekannt` aus (gh, Timeout wie beim
  PR-Abgleich, nie ein Fehler). Bei `ISSUE_CLOSED=ja` und `PR_MERGED=ja` kommt die Zeile
  `SUGGEST_COMMAND=workflow.py closed-elsewhere`; `SUGGEST_STEP` ist dann `-`, nicht mehr die alte Phase.
- `closed-elsewhere` prüft selbst per `gh` (kein Nachweis aus Argumenten): Issue geschlossen und
  gemergter PR zur Nummer. Erfüllt → Archiv mit `status: completed_elsewhere`, Claim am Issue wird
  freigegeben, aktiver Verweis und Hook-Meldung verschwinden. Nicht erfüllt oder unbekannt →
  `BLOCKED: …` auf stderr, Exit 1, nichts verändert. Der Workflow wird nie als abgebrochen oder
  regulär abgeschlossen geführt.
- Nebenwirkungen: nur `core/hooks/workflow.py` (Befehlstabelle, Abgleich, ein kleiner gemeinsamer
  Archiv-Helfer, den auch `abandon` nutzt), Tests, CHANGELOG, Version. Keine neuen Berechtigungen,
  Schlüssel (außer dem Archiv-Status), Abhängigkeiten.

## Acceptance Criteria

- **AC-1:** `reconcile` gibt bei geschlossenem Issue und gemergtem PR `ISSUE_CLOSED=ja` und
  `SUGGEST_COMMAND=workflow.py closed-elsewhere` aus und lässt den State unverändert (ohne `--apply`).
- **AC-2:** `reconcile` gibt bei offenem Issue oder ohne gemergten PR keine `SUGGEST_COMMAND`-Zeile
  aus und schlägt weiter die bisherige Phase/den bisherigen Schritt vor; bei gh-Fehler steht
  `ISSUE_CLOSED=unbekannt`.
- **AC-3:** `closed-elsewhere` archiviert bei geschlossenem Issue und gemergtem PR den aktiven
  Workflow mit `status: completed_elsewhere`, entfernt State-Datei und aktiven Verweis und gibt den
  Claim frei.
- **AC-4:** `closed-elsewhere` bricht bei offenem Issue, fehlendem gemergtem PR oder unbekanntem
  Ergebnis mit `BLOCKED:` und Exit 1 ab; der Workflow bleibt aktiv und unverändert.
- **AC-5:** `abandon` verhält sich unverändert (Status `abandoned`, Begründung Pflicht).

## Test Plan

`tests/test_closed_elsewhere_755.py`: Abgleich-Funktionen `_reconcile_issue_closed` und
`_reconcile_pr_merged` gemockt, Workflow-State und Archiv in `tmp_path`; je ein Test pro AC, zuerst
rot. Zusätzlich ein Durchlauf im Wegwerf-Projekt mit echtem Aufruf von `workflow.py` für AC-3/AC-4.

## Definition of Done

- Tests zu AC-1 bis AC-5 grün, übrige Suite unverändert grün; Durchlauf im Wegwerf-Projekt belegt.
- CHANGELOG und Patch-Version erhöht, Issue #755 mit Ergebnis kommentiert und geschlossen, Version veröffentlicht.
