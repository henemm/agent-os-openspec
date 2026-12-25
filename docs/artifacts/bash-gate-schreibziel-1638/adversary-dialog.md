# Adversary Dialog — bash-gate-schreibziel-1638
Spec: docs/specs/fast/bash-gate-schreibziel-1638.md
Datum: 2026-12-25 20:31

## Checkliste
- [x] **AC-1:** Given aktiver Workflow in phase6 / When `grep -n x .claude/hooks/a.py > /tmp/scratch/out.txt`, `cat .claude/hooks/a.py | head -5 > /tmp/o.txt` oder `cp .claude/hooks/a.py /tmp/x` laufen / Then erlaubt das Gate den Befehl (Pfad nur Lese-Quelle). — Beleg: VERDICT: VERIFIED
- [x] **AC-2:** Given aktiver Workflow / When `echo 'Code reference: .claude/hooks/a.py:12' >> /tmp/scratch/protokoll.md` laeuft / Then erlaubt das Gate ihn (Pfad nur im geschriebenen Inhalt). — Beleg: VERDICT: VERIFIED
- [x] **AC-3:** Given aktiver Workflow / When `echo x > .claude/workflows/<wf>.json`, `echo x >> .claude/hooks/a.py`, `tee .claude/hooks/a.py`, `cp /tmp/x .claude/hooks/a.py`, `mv /tmp/x .claude/hooks/a.py`, `sed -i s/a/b/ .claude/hooks/a.py` laufen / Then blockt das Gate weiter mit "Direct state file manipulation". — Beleg: VERDICT: VERIFIED
- [x] **AC-4:** Given ein Befehl mit gemischten Segmenten (`cat .claude/hooks/a.py > /tmp/o && echo y > .claude/workflows/<wf>.json`) / Then blockt das Gate wegen des zweiten Segments; `python3 -c "..." .claude/hooks/a.py` blockt weiter (unbekannter Schreiber). — Beleg: VERDICT: VERIFIED

## Dialog

### Runde 1
**Adversary:** Alt-gegen-neu-Vergleich (ca. 305 Faelle, Harness im Scratchpad). AC-1 bis AC-4 halten bei den Spec-Beispielen. BROKEN: F001 (HIGH) `echo "$(cp /tmp/x .claude/hooks/a.py)"` laeuft neu durch (alt rc 2); F002 (HIGH) Substitution als Ziel (`tee $(echo ...)`); F003 (MEDIUM) Variablen-Umweg ueber ein Zuweisungs-Segment. Ursache: Code reference: core/hooks/bash_gate.py:310 (`_segment_writes_protected` wertet Substitution und Zuweisungs-Segmente nicht aus).
**Implementierer:** Behoben mit `_SUBST_MARKERS` (Code reference: core/hooks/bash_gate.py:297), einer Regel fuer Segmente ohne Kommando und Ziel, und fail-closed bei Marker im Gesamtbefehl (Code reference: core/hooks/bash_gate.py:280). Regressionstest `test_befunde_substitution_und_variable_blocken`; Zieltest 5 gruen, bash_gate-Suite 2059 gruen.

### Runde 2
**Adversary:** Nachpruefung F001-F003 plus 58 neue Umgehungsversuche (Escapes, export/declare/read, eval, for/while/if, Quoting im Pfad): alle alt rc 2 / neu rc 2. Neu erlaubt nur Lese-Quellen und zwei harmlose Textfaelle. Vorbestehende Luecken (sed -n 'w', sort -o, dd of=, cp -t, Glob-Pfade) unveraendert, nur Hinweis. VERDICT: VERIFIED.
**Implementierer:** Keine weiteren Aenderungen noetig.

Code reference: core/hooks/bash_gate.py:310

## Herkunft der Vorbedingungen

Keine externen Vorbedingungen; Gate-Aufruf per Subprozess in Wegwerf-Sandbox (tests/test_bash_gate_schreibziel_1638.py).

## Verdict: VERIFIED

## Geprüfte Dateien

- sha256:763a5e546f154d1df75c6a088cc9948f28b5c5c9dad4f624255570711041c4b3  core/hooks/bash_gate.py

## Prüfbasis

- base: 0b25fcefa9b9fc0a5f6d76834469c0bfe1f9ac3c
- blob:a9c4b52006503d3f29ff19fbd2d9df9781350e11  core/hooks/bash_gate.py
- fp:e6c11138d4f65230a58f08d61489108014e146dd7f828317f64e9a28f3ed39e9  core/hooks/bash_gate.py

## Geprüfte Dateien

- sha256:763a5e546f154d1df75c6a088cc9948f28b5c5c9dad4f624255570711041c4b3  core/hooks/bash_gate.py

## Prüfbasis

- base: 0b25fcefa9b9fc0a5f6d76834469c0bfe1f9ac3c
- blob:a9c4b52006503d3f29ff19fbd2d9df9781350e11  core/hooks/bash_gate.py
- fp:e6c11138d4f65230a58f08d61489108014e146dd7f828317f64e9a28f3ed39e9  core/hooks/bash_gate.py
