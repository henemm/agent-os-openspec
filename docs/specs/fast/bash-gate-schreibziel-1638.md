# Mini-Spec: bash_gate meldet State-Alarm nur bei echtem Schreibziel (#1638)

Befund (Konsument gregor_zwanzig): Block 3b in `core/hooks/bash_gate.py` meldet "Direct state
file manipulation", sobald ein Segment einen geschuetzten Pfad (`.claude/hooks/*.py`,
`.claude/workflows/*.json`) NENNT und der Befehl IRGENDWO ein Schreibzeichen hat
(`> datei`, `cp`, `tee` ...). Folge: `grep x .claude/hooks/a.py > scratch.txt`, `cp .claude/hooks/a.py /tmp/x`
oder `echo 'Code reference: .claude/hooks/a.py:12' >> protokoll.md` werden blockiert; der
Prüfer-Agent kann sein Protokoll nicht schreiben.

Loesung: `_protected_outside_whitelist` prueft je Segment, ob der geschuetzte Pfad das
Schreibziel ist (Umleitungsziel; bei cp/mv/tee/rm/touch/truncate/unlink/install/ln/sed/dd die
Ziele aus `_config_write_targets`). Unbekannte Schreiber (`python -c`, `bash -c`, `xargs`) bleiben
beim groben Schreibzeichen (fail-closed). Die Zweige `cd .claude` und Zustandsordner bleiben
unveraendert.

## Acceptance Criteria
- **AC-1:** Given aktiver Workflow in phase6 / When `grep -n x .claude/hooks/a.py > /tmp/scratch/out.txt`,
  `cat .claude/hooks/a.py | head -5 > /tmp/o.txt` oder `cp .claude/hooks/a.py /tmp/x` laufen / Then
  erlaubt das Gate den Befehl (Pfad nur Lese-Quelle).
- **AC-2:** Given aktiver Workflow / When `echo 'Code reference: .claude/hooks/a.py:12' >> /tmp/scratch/protokoll.md`
  laeuft / Then erlaubt das Gate ihn (Pfad nur im geschriebenen Inhalt).
- **AC-3:** Given aktiver Workflow / When `echo x > .claude/workflows/<wf>.json`, `echo x >> .claude/hooks/a.py`,
  `tee .claude/hooks/a.py`, `cp /tmp/x .claude/hooks/a.py`, `mv /tmp/x .claude/hooks/a.py`,
  `sed -i s/a/b/ .claude/hooks/a.py` laufen / Then blockt das Gate weiter mit "Direct state file manipulation".
- **AC-4:** Given ein Befehl mit gemischten Segmenten (`cat .claude/hooks/a.py > /tmp/o && echo y > .claude/workflows/<wf>.json`)
  / Then blockt das Gate wegen des zweiten Segments; `python3 -c "..." .claude/hooks/a.py` blockt weiter (unbekannter Schreiber).

## Was darf sich nicht aendern
- Schutz der State-, Workflow- und Marker-Dateien vor echten Schreibzugriffen bleibt vollstaendig.
- Whitelist, `cd .claude`-Zweig, Zustandsordner-/Link-Erkennung (#407), Umleitungsziel-Pruefung (#316).

## Manuelle Test-Schritte
1. `tests/test_bash_gate_schreibziel_1638.py` (Subprozess gegen Wegwerf-Sandbox, beide Richtungen).
2. Bestehende `tests/test_bash_gate_*.py` bleiben gruen.

## Inline-Test (wird waehrend Implementierung geschrieben)
- [ ] AC-1/AC-2 erlaubt
- [ ] AC-3/AC-4 blockt

## Scope
`core/hooks/bash_gate.py` (Block 3b, `_protected_outside_whitelist`, neue Hilfe `_segment_writes_protected`), ein neuer Testfile. Keine neuen Abhaengigkeiten, keine Config-Schluessel.

## Definition of Done
- [ ] Build/Tests gruen: neue Tests und alle `tests/test_bash_gate_*.py`
- [ ] Gegenpruefung ohne offenen Befund

## Test Plan
Subprozess-Tests gegen Wegwerf-Sandbox in `tests/test_bash_gate_schreibziel_1638.py`: erlaubte Faelle (AC-1, AC-2) und blockierte Faelle (AC-3, AC-4), zuerst rot.
