# Adversary Dialog — hc-run-bg-label
Spec: docs/specs/fast/hc-run-bg-label-1536.md
Datum: 2026-12-24 13:10

## Checkliste
- [x] **AC-1:** Der Umgebungshinweis aus `herdr_env.start_hinweis()` nennt für Starts ohne Fenster die Form mit `--label herdr.space=sp<neu>` und `--label where="<Name> / 1"` und bleibt höchstens 800 Zeichen lang.
- [x] **AC-2:** `core/agents/leitstand.md` nennt für Starts ohne Fenster dieselbe Form mit beiden Labels.
- [x] **AC-3:** `bash_gate.py` lehnt `hc run --bg … claude …` ohne `herdr.space=`-Label ab und nennt den richtigen Befehl.
- [x] **AC-4:** Dieselbe Ablehnung gilt, wenn der Befehl in Anführungszeichen hinter `ssh <rechner>` steht.
- [x] **AC-5:** `hc run --bg … --label herdr.space=sp1 … claude …` wird erlaubt; Erwähnungen in `echo`, `git commit -m` und `gh` bleiben frei.

## Dialog

### Runde 1
**Adversary:**
Tests: tests/test_hc_run_bg_label_1536.py, test_nur_eigenes_projekt_1104.py, test_umgebung_banner_1115.py: 27 passed, 0 failed, 0 übersprungen.

AC-1: Hinweis enthält die Zeile "Ohne Fenster" mit beiden Labels. Länge mit CLAUDE_PROJECT_DIR von 125 Zeichen: 792 (<= 800), Platzhalter-Rückfall greift.
Code reference: core/hooks/herdr_env.py:62

AC-2: leitstand.md nennt `hc run --bg --no-parent --keep --label herdr.space=sp<neu> --label where="<Name> / 1" --cwd <Pfad> claude`.
Code reference: core/agents/leitstand.md:50

AC-3 (Gate, Exit-Codes real gemessen): blockiert (2) bei `hc run --bg --no-parent claude "x"`, `env FOO=1 hc run …`, `/usr/local/bin/hc run …`, `cd /tmp && hc run …`, `hc run --bg "claude" x`; Meldung nennt den korrekten Befehl.
Code reference: core/hooks/bash_gate.py:2390

AC-4: `ssh box "hc run --bg --no-parent claude x"` und mit Einzelanführungszeichen: Exit 2.
Code reference: core/hooks/bash_gate.py:2408

AC-5: mit `--label herdr.space=sp1` Exit 0; `echo "…"`, `git commit -m "…"`, `gh issue comment --body "…"` Exit 0; `hc run --bg codex`, `hc run claude` ohne --bg Exit 0 (kein Fehlalarm).
Code reference: core/hooks/bash_gate.py:2455

Umgehungen ausserhalb der Spec (nur LOW, Leitplanke, keine Sicherheitsgrenze):
- F001 LOW: `bash -c "hc run --bg claude x"` und `sh -c` werden nicht geprüft (Exit 0).
- F002 LOW: `--label herdr.space=` mit leerem Wert gilt als gesetzt.
- F003 LOW: unquotiert `ssh box hc run --bg claude x` wird nicht geprüft (Spec AC-4 verlangt nur die Anführungszeichen-Form).
- F004 LOW: `--label foo=herdr.space=x` gilt nicht als Treffer, korrekt; `--bg=1` wird nicht erkannt (hc kennt die Form nicht).
Keiner davon verletzt AC-1 bis AC-5.
**Implementierer:** –

### Runde 2
**Adversary:** Keine neuen Befunde; Konfirmationen siehe Runde 1.
**Implementierer:** –

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
Code reference: core/hooks/bash_gate.py:2455
Code reference: core/hooks/herdr_env.py:62
Code reference: core/agents/leitstand.md:50

## Verdict: VERIFIED

## Geprüfte Dateien

- sha256:01d413ab0f6fd24df42c3923ff4f8e945f8c634b947ae4b56cf78da3c6a70223  core/agents/leitstand.md
- sha256:1becd6f54fbdb6867f0ba43c432351db8d6980b7eeb9cb92d8be95d2f7d2b800  core/hooks/bash_gate.py
- sha256:3e0665080569f97caf77979222c61907d0422aacc37b11dd6da590256db71ada  core/hooks/herdr_env.py

## Prüfbasis

- base: 1702ece6d8f0a8dccc8f994b3432d9fa3e31e7b0
- blob:faffd4a8fddae4e9dd8f0b98b6ca27afd5c95556  core/agents/leitstand.md
- blob:f75b9cf86200106978515227b3da1141970fa393  core/hooks/bash_gate.py
- blob:2d9f0e47b8a057864f66f4a28eeb081fa5bb91cd  core/hooks/herdr_env.py
- fp:2c4e3051dbcaba89407ea350054bf4615fb6425810f1fe2d2f16e5166acb7022  core/agents/leitstand.md
- fp:4fa627be3d6029b5f8bb62cad227d276dae6a7e6be444e34821ea6bc16c0559b  core/hooks/bash_gate.py
- fp:415f4922e858fd6080da405d8f7db6776a810b50d10315fa74f70046e70a8f46  core/hooks/herdr_env.py
