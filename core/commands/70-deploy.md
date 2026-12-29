# Deploy

Bringt `main` live — **genau mit dem Ablauf des Projekts** (`deploy:`).

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/70-deploy.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Step 0: Selbstaufruf nur bei deploy.autonomous (#707)

Selbst aufgerufen (nicht vom PO)? `python3 .claude/hooks/workflow.py deploy-config`: nur bei
`autonomous: true` weiter, sonst STOP und dem PO melden, dass das Deploy auf sein Wort wartet.

## Step 1: Vorabprüfungen

`git status --porcelain`, `git fetch`, `git log HEAD..B --oneline` (B: `workflow.py base-ref`). **STOPP** bei offenen Änderungen, Stand hinter B oder roten Tests.

## Step 2: Deploy-Ablauf lesen

`python3 .claude/hooks/workflow.py deploy-config`. **`DEPLOY_CONFIGURED=no`:** nichts deployen, nichts raten; PO fragen (`command`, `verify`, `rollback`), Bestätigtes in `openspec.yaml` unter `deploy:`, neu bei Step 1.

## Step 3: Deploy ausführen

`command`-Zeilen **wörtlich, in Reihenfolge**. Abbruch: STOPP, Grund als Kommentar ins Issue, Meldung an den PO.

## Step 4: Nachprüfung

`verify`-Zeilen ausführen. Scheitert sie (#561):

**a) Technischer Fehlschlag:** Grund ins Issue, `rollback`-Zeilen dem PO **vorschlagen**. Mit `deploy.autonomous`: Claude behebt selbst, deployt neu (#1072).

**b) Fachlicher Befund** (Anforderung live nicht erfüllt): Befund ins Issue, beheben, testen, ausliefern, `/70-deploy` erneut. Ist das Issue schon zu, neu öffnen (`/00-intake #<N>`).

## Haupt-Ordner nachziehen

Neue Session im Haupt-Ordner: `python3 .claude/hooks/session_singleton_guard.py sync-main`

## Abschluss

Ergebnis in Alltagssprache melden: was jetzt live ist, und bei einem Fehlschlag der nächste Schritt.
