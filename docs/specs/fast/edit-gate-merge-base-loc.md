# Mini-Spec: edit-gate-merge-base-loc (Issue #1654)

Das LoC-Gate in `core/hooks/edit_gate.py` (`_check_loc_delta`) misst mit
`git diff HEAD --numstat`. Mitten in einem `git merge origin/main` oder `git rebase origin/main`
steht im Arbeitsverzeichnis alles, was von main hereinkommt; gegen HEAD gezählt ist das
fremdes Delta (gemessen im Issue: +743 statt +207). Konfliktdateien lassen sich dann nicht
mehr schreiben, die Konfliktauflösung scheitert am Gate.

## Scope

- In: Messgrundlage von `_check_loc_delta` im Merge- und Rebase-Zustand.
- Out: Grenzwerte, Ausschlussmuster, Normalfall (kein Merge/Rebase läuft), `bash_gate`
  (Commit-Sperre hinter origin/main), andere Gates.

## Was ändert sich

- Neuer Helfer `_loc_diff_base(root)` in `edit_gate.py`: liefert die Vergleichsbasis.
  - Läuft ein Merge (`MERGE_HEAD` existiert): `MERGE_HEAD`, also der hereingeholte Stand.
  - Läuft ein Rebase: unverändert `HEAD`. Dort steht HEAD schon auf main plus den bereits
    angewendeten Commits; hereingeholte main-Änderungen zählen bei `git diff HEAD` nicht mit
    (im Test nachgestellt, kein Überzählen). Ein Wechsel auf `onto` würde dagegen die
    bereits committete eigene Arbeit mitzählen und Rebases großer Zweige neu blockieren.
  - Sonst: `HEAD` (unverändertes Verhalten).
- `_check_loc_delta` ruft `git diff <Basis> --numstat` statt fest `git diff HEAD --numstat`.
  Gezählt wird damit, was der Arbeitsstand gegenüber dem hereingeholten main zusätzlich
  enthält; von main mitgebrachte Änderungen zählen nicht.
- Fehlt die Basis oder schlägt die Ermittlung fehl: Rückfall auf `HEAD`.
- Keine neuen Abhängigkeiten, keine Config-Schlüssel, keine Berechtigungen.

## Acceptance Criteria

- **AC-1:** Während eines laufenden `git merge` mit hereingeholten main-Änderungen zählt
  `_check_loc_delta` nur die Zeilen, die der Arbeitsstand gegenüber `MERGE_HEAD` hinzufügt;
  die von main hereingeholten Zeilen erzeugen keine Blockade (echtes Git-Repo, Test belegt).
- **AC-2:** Während eines laufenden `git rebase` mit Konflikt erzeugen die hereingeholten
  main-Änderungen keine Blockade, und die Messung bleibt bei `HEAD` (Schutztest im echten
  Git-Repo; das Überzählen aus dem Issue ließ sich im Rebase nicht nachstellen).
- **AC-3:** Ohne laufenden Merge/Rebase bleibt das Verhalten unverändert: gezählt wird
  `git diff HEAD`, die bestehenden LoC-Gate-Tests (#94, #96, #153, #294) bleiben grün.
- **AC-4:** Überschreitet der eigene Beitrag des Arbeitsstands im Merge-Zustand die Grenze,
  blockiert das Gate weiterhin (die Messung wird nicht ausgehebelt).

## Test Plan

Neue Datei `tests/test_loc_gate_merge_rebase_1654.py`, echte Git-Repos (wie #96), kein Mock:
Merge-Zustand mit Konflikt und großem main-Vorsprung (AC-1), Rebase-Zustand mit Konflikt (AC-2),
Normalzustand (AC-3), großer eigener Beitrag im Merge-Zustand blockiert (AC-4).
Dazu die bestehenden `tests/test_loc_gate_*` und `tests/test_gate_coverage.py`.

## Definition of Done

Neue Tests erst rot, dann grün; bestehende LoC-Gate-Tests grün; Notizdatei
`changes/1654-edit-gate-merge-base.md`; `docs/architektur.md` unverändert (kein neues Verhalten für Nutzer).
