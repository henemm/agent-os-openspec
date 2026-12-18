# Adversary Dialog — feat-1158-rollen-uebergabe
Spec: docs/specs/feat-1158-rollen-uebergabe.md
Datum: 2026-12-18 21:32

## Checkliste
- [x] **Input:** `/klaeren #N`, `/bauen #N`, `/pruefen #N`, optional mit Auftraggeber-Terminal.
- [x] **Output:** freigegebene Anforderung, gebaute Lösung, Urteil; Übergabe-Datei mit nächstem Rollenbefehl und Testangaben.
- [x] **Side effects:** State-Felder `ablauf`, `test_command`, `test_env`; mit Auftraggeber eine Meldung und das Schließen der eigenen Sitzung.
- [x] **AC-1:** Given das Repo nach der Änderung / When `sync_skills.py --check` läuft und die Befehle gelesen werden / Then gibt es `klaeren`, `bauen`, `pruefen` als Befehl, Skill und Kurzbefehl ohne Abweichung, und jeder nennt `/<rolle> #42` sowie `workflow.py resume 42`.
- [x] **AC-2:** Given ein Workflow mit `ablauf=rollen`, Spec, Kontext, Briefing, betroffenen Dateien, `test_command` und `test_env` / When der Stand gespeichert wird / Then nennt die Übergabe-Datei alle diese Angaben, den Abschnitt „Testen“ und den Rollenbefehl als nächsten Schritt und bleibt in 60 Zeilen und 4000 Byte.
- [x] **AC-3:** Given ein Workflow mit `ablauf=rollen` ohne Testangaben / When die Übergabe-Datei geschrieben wird / Then steht im Abschnitt „Testen“ bei Befehl und Umgebung „nicht angegeben“.
- [x] **AC-4:** Given ein Workflow ohne das Feld `ablauf` in jeder Phase / When nächster Schritt, Endzeile, Übergabe-Datei, `chain` und `handoff --same` ermittelt werden / Then entsprechen sie dem heutigen Verhalten, ohne Rollenbefehl und ohne Abschnitt „Testen“, auch wenn `test_command` gesetzt ist.
- [x] **AC-5:** Given ein Workflow mit `ablauf=rollen` / When der nächste Schritt je Phase ermittelt wird / Then lautet er in Phase 1 bis 3 `/klaeren`, in 4 bis 6 `/bauen` und in 6b und 7 `/pruefen`, jeweils mit Issue-Nummer.
- [x] **AC-6:** Given ein Workflow mit `ablauf=rollen` in wartender Freigabe, nach zweitem BROKEN, mit `no-build` oder mit offener Nachprüfung / When der nächste Schritt ermittelt wird / Then erscheint derselbe Schritt wie ohne das Feld.
- [x] **AC-7:** Given `CONTEXT_HANDOFF=on` und ein ersetzter Sitzungsstart / When der PO in `phase3_spec` das nackte Freigabe-Wort schickt / Then wird die Freigabe gespeichert und mit `ablauf=rollen` keine Sitzung gestartet, ohne das Feld genau eine.
- [x] **AC-8:** Given ein Workflow mit `ablauf=rollen` und abweichendem Zielmodell / When `handoff --same --start` und `model-switch --start` laufen / Then wird keine Sitzung gestartet und keine Weitergabe im State vermerkt.
- [x] **AC-9:** Given ein Workflow mit `ablauf=rollen` in `phase4_approved` im Auto-Modus / When `chain 40-tdd-red` läuft / Then lautet die erste Zeile `CHAIN=stop` und die Ausgabe enthält `NEXT=/bauen #N`.
- [x] **AC-10:** Given ein Workflow mit `ablauf=rollen` im Auto-Modus an einer Rollengrenze / When `endstate` läuft / Then ist die Zeile „❗ Du:“ mit dem Rollenbefehl und nicht „⏳ Läuft noch: Claude führt … selbst aus“.
- [x] **AC-11:** Given ein neuer Workflow mit `ablauf=rollen` / When er per Befehlen von Klären über Freigabe, Bauen, Prüfen mit `set-verdict BROKEN`, zurück ans Bauen, erneut Prüfen mit VERIFIED bis `phase8_complete` läuft / Then nennt jede Station den passenden Rollenbefehl, der Befund steht in der Übergabe und es wird keine Sitzung gestartet.
- [x] **AC-12:** Given der Befehlstext `klaeren` / When er gelesen wird / Then setzt er `ablauf` nur beim vollen Prozess, beschreibt Direkt und Fast Track als kurzen Weg ohne Rollen, verlangt den Commit vor der Freigabe-Frage und trägt Testbefehl und Testumgebung ein.
- [x] **AC-13:** Given die Befehlstexte `bauen` und `pruefen` / When sie gelesen werden / Then verbietet `bauen` die Versions-Erhöhung, die `go`-Frage und den Commit nach BROKEN, und `pruefen` verbietet Code-Änderungen, prüft auch nicht committete Dateien und nennt den BROKEN-Rückweg; keiner der beiden nennt das Freigabe-Wort der Spec.
- [x] **AC-14:** Given die drei Rollentexte / When sie gelesen werden / Then verbietet jeder den Start der nächsten Sitzung und beschreibt mit Auftraggeber Meldung ohne Freigabe-Wörter und Selbstschließen, ohne Auftraggeber offen bleiben mit nächstem Befehl.
- [x] **AC-15:** Given ein State mit `test_command` und eine Konfiguration ohne `qa_gate.test_command` / When `qa-stamp` und `qa_gate.py --run` laufen / Then führt nichts den State-Befehl aus; die Ergebnisse sind wie ohne das Feld.
- [x] **AC-16:** Given die ausgelieferte Änderung / When Anleitung, CHANGELOG und Versionsstellen geprüft werden / Then beschreiben `docs/bedienung.md` und `docs/befehle/rollen.md` die drei Befehle, den kurzen Weg und den Rückweg, und die Version ist 4.68.0.

## Dialog

### Runde 1
**Adversary:** Zweite Nachprüfung nach Rebase auf origin/main (Merge-Basis 2d12be21, Release 4.80.0 aus #1137), unser Stand 4.81.0. Main brachte mit #1137 nur Dateien unter core/herdr-app (JavaScript); workflow.py, handoff_file.py und post_implementation_gate.py sind von main unberührt. Der Diff der Kernänderung gegen die Merge-Basis hat denselben Umfang wie zuvor (workflow.py +59/-4, handoff_file.py +12/-2, post_implementation_gate.py +10), keine Konfliktmarken in core, tests, skills, docs/befehle, .claude/commands. core/commands zeigt gegenüber der Basis nur die drei neuen Befehle.
**Implementierer:** keine Antwort angefordert.

### Runde 2
**Adversary:** `sync_skills.py --check`: 19 synchron. Versionsstellen plugin.json, CLAUDE.md, README Zeile 5 und CHANGELOG-Block nennen 4.81.0, `[Unreleased]` leer. Volle Suite (PATH mit git, -n 4): 7910 bestanden, 0 fehlgeschlagen, 39 übersprungen; darin laufen die Rollen-Tests. Da die Kernänderung bis auf die Basis identisch ist, gelten die Ergebnisse der vorigen Nachprüfung (Differenzlauf ohne Feld ablauf: 1440 Fälle ohne Abweichung; F007 und F009 geschlossen) unverändert. Keine neuen Befunde.

Confirmation:
  AC: AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, F007, F009
  Code reference: core/hooks/workflow.py:355
  Evidence: Kernänderung unverändert, von #1137 nicht berührt, Suite grün
  Status: CONFIRMED

Confirmation:
  AC: AC-2, AC-3
  Code reference: core/hooks/handoff_file.py:121
  Evidence: Abschnitt Testen unverändert, Tests grün
  Status: CONFIRMED

Confirmation:
  AC: Gate-Ausnahme
  Code reference: core/hooks/post_implementation_gate.py:202
  Evidence: unverändert, Test grün
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: README.md:5
  Evidence: 4.81.0 an allen Versionsstellen, Test grün
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 7910 bestanden, 0 fehlgeschlagen, 39 übersprungen. Nur LOW-Punkte offen (F006, F008, F010).

## Geprüfte Dateien

- sha256:f37d58762c6951a2469a2b2956c701fc88fcfe9697a2d76da80c59740b9d7312  README.md
- sha256:ab436a9b873e6747b4bd7fb6fb36b3f1400932d6fcb968079e941b2962169d1b  core/hooks/handoff_file.py
- sha256:96fbf4424776c6ec36a8e189bd5266803aee6a6840f8fe5e5cafd1359388fab0  core/hooks/post_implementation_gate.py
- sha256:06d0d1325f7d94eeba86542696939c44f9df95a4e6f656ded24bacf1b1bcc822  core/hooks/workflow.py

## Prüfbasis

- base: 2d12be21ea90e0c6daecd77e065bc3bf000e20ae
- blob:da1e176621a486f21902b5053ab7b21d634cf363  README.md
- blob:6dcf5078ecd408691e018ff023c975d0600263ec  core/hooks/handoff_file.py
- blob:69edf8385968e3e05ebdeb3344011f709148374b  core/hooks/post_implementation_gate.py
- blob:9c670cd36a388a95d50ed8043bd17699cb249221  core/hooks/workflow.py
- fp:0927fcc35811868ad1c8c064becbba4844915856178ce03e9a3fbcbb52fa9d9b  README.md
- fp:a4d2e75be385c09b4eec9822957ddfccfa443f2642fd819df77c44e672807695  core/hooks/handoff_file.py
- fp:e2734fc2d3b6ad3cf489dce6b313b90a2978bedc0824158bc45c2d65e035cc1a  core/hooks/post_implementation_gate.py
- fp:ec573daae6903945c0de5a13443e074e11f98b2069d76307f60b7f7c4808cd0c  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:f37d58762c6951a2469a2b2956c701fc88fcfe9697a2d76da80c59740b9d7312  README.md
- sha256:ab436a9b873e6747b4bd7fb6fb36b3f1400932d6fcb968079e941b2962169d1b  core/hooks/handoff_file.py
- sha256:96fbf4424776c6ec36a8e189bd5266803aee6a6840f8fe5e5cafd1359388fab0  core/hooks/post_implementation_gate.py
- sha256:06d0d1325f7d94eeba86542696939c44f9df95a4e6f656ded24bacf1b1bcc822  core/hooks/workflow.py

## Prüfbasis

- base: a258e67c166bf853fd353f520d93e88876a46da3
- blob:da1e176621a486f21902b5053ab7b21d634cf363  README.md
- blob:6dcf5078ecd408691e018ff023c975d0600263ec  core/hooks/handoff_file.py
- blob:69edf8385968e3e05ebdeb3344011f709148374b  core/hooks/post_implementation_gate.py
- blob:9c670cd36a388a95d50ed8043bd17699cb249221  core/hooks/workflow.py
- fp:1f708c7579d91b2f2293bed19a9fc87b7a8b790f14771f17b91077a59c3ec6dc  README.md
- fp:a4d2e75be385c09b4eec9822957ddfccfa443f2642fd819df77c44e672807695  core/hooks/handoff_file.py
- fp:e2734fc2d3b6ad3cf489dce6b313b90a2978bedc0824158bc45c2d65e035cc1a  core/hooks/post_implementation_gate.py
- fp:ec573daae6903945c0de5a13443e074e11f98b2069d76307f60b7f7c4808cd0c  core/hooks/workflow.py
