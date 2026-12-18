# Mini-Spec: handoff startet auf dem MacBook, wenn der Ort es nennt (#1251)

Epic #1250. Befund: `sitzung-starten.sh --ort` nennt seit henemm-infra#792 zuerst das MacBook Pro
(`ZIEL=MacBook`). `workflow.py handoff --start` auf dem Server kannte nur `ZIEL=iMac` (Parser) und
nutzte dafuer das abgeschaltete alte herdr; daher startete die Nachfolgerin immer lokal auf dem Server.

## Acceptance Criteria
- **AC-1:** Given die Antwort `ZIEL=MacBook` mit absolutem `ORDNER=` / When `_parse_ort` sie liest /
  Then liefert sie `("MacBook", ordner)`; `ZIEL=iMac` bleibt `("iMac", ordner)`, jede andere Antwort `None`.
- **AC-2:** Given `ZIEL=MacBook` auf dem Server / When `handoff --start` die Folgesitzung startet /
  Then ruft es per `ssh mbp` `herdr-app do space.new` mit dem gemeldeten Ordner auf und meldet Erfolg
  erst, wenn `hc ls --json` auf dem MacBook das neue Terminal zeigt; sonst Fehlergrund und lokaler Start.
- **AC-3:** Given keine `autonomy.handoff_ort`-Config im Projekt / When `handoff --start` auf dem Server
  laeuft / Then gelten der Starter des Servers und der Repo-Ordnername als Projekt.
- **AC-4:** Given `handoff --same` / When es startet / Then bleibt es unveraendert im selben Worktree
  und auf demselben Rechner.

## Was darf sich nicht aendern
- iMac-Pfad (alter Weg), `--same`, Start auf macOS und lokaler Rueckfall bei jedem Fehler.

## Manuelle Test-Schritte
1. Vom Server `herdr_app.starten_ssh("MacBook", <ORDNER>, ...)` aufrufen; `hc ls --json` am MacBook
   zeigt das Terminal (am 2026-12-18 belegt: t6t, Ordner agent-os-openspec).

## Inline-Test (wird waehrend Implementierung geschrieben)
- [x] `_parse_ort` MacBook, `starten_ssh` baut ssh/space.new-Aufruf und prueft per hc ls (AC-1, AC-2)
- [x] `test_ort_default_ohne_config_1251`: Starter und Projektname ohne Config (AC-3)
- [x] AC-4: `--same` ist unberuehrt; `tests/test_feat_696_handoff_same.py` bleibt gruen
