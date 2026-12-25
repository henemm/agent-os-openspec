# Adversary Dialog — rollen-sitzungen-entfernen
Spec: docs/specs/fast/rollen-sitzungen-entfernen.md
Datum: 2026-12-25 14:55

## Checkliste
- [x] **AC-1:** Given das Repo nach der Änderung / When nach den Dateien der Rollen-Befehle gesucht wird / Then gibt es `klaeren`, `bauen`, `pruefen` weder in `core/commands`, `skills`, `.claude/commands` noch `docs/befehle/rollen.md`.
- [x] **AC-2:** Given ein Workflow-State mit `ablauf=rollen` in `phase4_approved` / When der nächste Schritt und die Endzeile berechnet werden / Then ist der Schritt der normale Befehl (`/40-tdd-red`), nie `/bauen`, und `chain` meldet nicht `CHAIN=stop` wegen einer Rolle.
- [x] **AC-3:** Given der Quelltext von `workflow.py` und `handoff_file.py` / When nach `roles_mode`, `ROLE_STEP_BY_PHASE` und `_testing_lines` gesucht wird / Then kommen sie nicht mehr vor.
- [x] **AC-4:** Given ein Projekt mit markierten Alias-Kopien `klaeren.md`, `bauen.md`, `pruefen.md` und einer unmarkierten `bauen.md` in einem zweiten Projekt / When `refresh_aliases` läuft / Then werden die markierten gelöscht und die unmarkierte bleibt.
- [x] **AC-5:** Given `docs/bedienung.md` und `README.md` / When nach den Rollen-Befehlen gesucht wird / Then nennen sie keinen davon mehr.

## Dialog

### Runde 1
**Adversary:** Beweise je AC gefordert. AC-1: `find` nach klaeren*/bauen*/pruefen* ausserhalb .git leer, docs/befehle/rollen.md fehlt. AC-3: `grep -rnE 'roles_mode|ROLE_STEP_BY_PHASE|_testing_lines|_chain_role_next|_ROLE_SOURCE_STEPS|ROLE_STEPS' core scripts` ohne Treffer.
**Implementierer:** Belege geliefert. 
Code reference: core/hooks/workflow.py:349
(next_step liefert direkt den Basisschritt, Docstring nennt `ablauf` nur noch erklaerend). 
Code reference: core/hooks/handoff_file.py:121
(`_render` ohne Abschnitt Testen). py_compile ueber alle geaenderten .py gruen.

### Runde 2
**Adversary:** AC-2 und AC-4 per Probelauf. AC-2: State ablauf=rollen in phase4_approved -> next_step und Endzeile `/40-tdd-red`, `cmd_chain(['40-tdd-red'])` = CHAIN=call, kein CHAIN=stop. AC-4: Temp-Ordner, markierte klaeren.md/pruefen.md von refresh_aliases geloescht, unmarkierte bauen.md bleibt. AC-5: bedienung.md und README.md ohne die Befehle; Grenzen (Dirigent/herdr_bridge unberuehrt), Test-Anpassungen schwaechen nichts ab.
**Implementierer:** 
Code reference: core/hooks/alias_sync.py:315
(REMOVED_SKILLS mit klaeren, bauen, pruefen; find_removed_aliases loescht nur Markierte). Gesamtsuite 9724 passed, 40 skipped, 0 failed.

Finding F001 (LOW, anti_pattern): core/hooks/workflow.py:349, Docstring/Durchreicher harmlos, kein Blocker.

## Herkunft der Vorbedingungen

Keine neuen Vorbedingungen (reine Entfernung).

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:f17a6f9a057c5a15bc4106aa2defd82d27d13d3f1f14711913a0ca39c3ccad39  core/hooks/alias_sync.py
- sha256:0d91ef82585a6281dc5268424d5aace1226eabb6346163d3b3495c4930010d49  core/hooks/handoff_file.py
- sha256:becdd981762ebea86349365f49741baae26f47c1481ad5c4352d41e7a2946ff7  core/hooks/workflow.py

## Prüfbasis

- base: e2a35f7f2ec86c9d52a413e93f44e9872c11fac8
- blob:cab489cabd20be83ac8ba7e1a7bef318bd47293d  core/hooks/alias_sync.py
- blob:25271e1f009c4469f1954d4700fb72b7d6324b2f  core/hooks/handoff_file.py
- blob:5a62000ee33ca63f5e2134ee564a2fe55be9d7de  core/hooks/workflow.py
- fp:f2a991b6818070a098d81ebc6b2a2d463a35faeaa2bcc6bb2ef4482dd920fce1  core/hooks/alias_sync.py
- fp:7c25282a5a13a9c3cecaeebf50727f8633d196d91da871a5ef1ffdcfe3a9e451  core/hooks/handoff_file.py
- fp:d012be9f484aa7f5daefc65d26ada8fa51be99de6f6f28f8c268e71c9af838d4  core/hooks/workflow.py
