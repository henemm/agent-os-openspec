# Mini-Spec: hc-run-bg-label-1536 (Issue #1536)

Sitzungen, die per `hc run --bg` ohne Label `herdr.space` starten, fehlen in der Seitenleiste
„Klassisch“. Die Startwege im Code setzen das Label schon; es fehlt bei Hand-Starts.

## Scope

- In: Umgebungshinweis `core/hooks/herdr_env.py`, Rollentext `core/agents/leitstand.md`,
  Leitplanke in `core/hooks/bash_gate.py`, Tests, Notizdatei `changes/1536-*.md`.
- Out: bestehende Startwege im Code (`herdr_app._anlegen`, `leitstand_start.py`).

## Acceptance Criteria

- **AC-1:** Der Umgebungshinweis aus `herdr_env.start_hinweis()` nennt für Starts ohne Fenster die Form mit `--label herdr.space=sp<neu>` und `--label where="<Name> / 1"` und bleibt höchstens 800 Zeichen lang.
- **AC-2:** `core/agents/leitstand.md` nennt für Starts ohne Fenster dieselbe Form mit beiden Labels.
- **AC-3:** `bash_gate.py` lehnt `hc run --bg … claude …` ohne `herdr.space=`-Label ab und nennt den richtigen Befehl.
- **AC-4:** Dieselbe Ablehnung gilt, wenn der Befehl in Anführungszeichen hinter `ssh <rechner>` steht.
- **AC-5:** `hc run --bg … --label herdr.space=sp1 … claude …` wird erlaubt; Erwähnungen in `echo`, `git commit -m` und `gh` bleiben frei.

## Nebenwirkungen

Geänderte Dateien: herdr_env.py, bash_gate.py, leitstand.md, ein Testfile, Notizdatei. Keine neuen Berechtigungen, Schlüssel oder Abhängigkeiten.

## Definition of Done

- Alle Acceptance Criteria durch Tests belegt, betroffene Tests grün, Notizdatei vorhanden, Release veröffentlicht.

## Test Plan

- Neue Datei `tests/test_hc_run_bg_label_1536.py`: Hinweistext (AC-1), Leitstand-Text (AC-2), Gate mit/ohne Label, ssh-Form, echo-Ausnahme (AC-3 bis AC-5).
