# Adversary Dialog — handoff-ort-1251
Spec: docs/specs/fast/handoff-ort-macbook-1251.md
Datum: 2026-12-19 00:02

## Checkliste
- [x] **AC-1:** Given die Antwort `ZIEL=MacBook` mit absolutem `ORDNER=` / When `_parse_ort` sie liest / Then liefert sie `("MacBook", ordner)`; `ZIEL=iMac` bleibt `("iMac", ordner)`, jede andere Antwort `None`.
- [x] **AC-2:** Given `ZIEL=MacBook` auf dem Server / When `handoff --start` die Folgesitzung startet / Then ruft es per `ssh mbp` `herdr-app do space.new` mit dem gemeldeten Ordner auf und meldet Erfolg erst, wenn `hc ls --json` auf dem MacBook das neue Terminal zeigt; sonst Fehlergrund und lokaler Start.
- [x] **AC-3:** Given keine `autonomy.handoff_ort`-Config im Projekt / When `handoff --start` auf dem Server laeuft / Then gelten der Starter des Servers und der Repo-Ordnername als Projekt.
- [x] **AC-4:** Given `handoff --same` / When es startet / Then bleibt es unveraendert im selben Worktree und auf demselben Rechner.

## Dialog

### Runde 1
**Adversary:** F001 LOW: Fehlergrund des MacBook-Starts geht beim lokalen Rückfall verloren 
Code reference: core/hooks/workflow.py:8971
. F002 LOW: kein CLEANUP bei MacBook-Erfolg, Absicht 
Code reference: core/hooks/workflow.py:8610
. F003 LOW: feste Starter-Pfade im Default 
Code reference: core/hooks/workflow.py:8544
. Keine CRITICAL/HIGH.
**Implementierer:** Kenntnis genommen; F001 bleibt LOW, kein Blocker.

### Runde 2
**Adversary:** AC-1 bis AC-4 bewiesen: 
Code reference: core/hooks/workflow.py:8493
Code reference: core/hooks/herdr_app.py:192
Code reference: core/hooks/workflow.py:8965
 Randfälle (relativer ORDNER, fehlendes ZIEL, ssh-Fehler, --same) geprüft; 35 Tests grün.
**Implementierer:** Bestätigt.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:c2cadcf13edf8d237b4189b2d725ec33835a8d8338827c2b3a6e2904a0c96eac  core/hooks/herdr_app.py
- sha256:af658c03100d8d199ddcc94d3708980903235ec98845424d21d1e38257b6f99c  core/hooks/workflow.py

## Prüfbasis

- base: 0d41ad495f05be93c8e899b06d29488a7141bb51
- blob:9f0c8b35619807ab4124a975a79e58444129f02b  core/hooks/herdr_app.py
- blob:35558efd42756996aab435b1194431e0fca6e389  core/hooks/workflow.py
- fp:af86c971c678c25425ad2e688eb29c0d4f1ada89c2a481fac8c5b172490811c5  core/hooks/herdr_app.py
- fp:c00e555c41025918aeaca2bee4eafbe5762c567c39f121a2ca530ccf006d0093  core/hooks/workflow.py
