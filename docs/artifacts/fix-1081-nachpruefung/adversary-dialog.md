# Adversary Dialog — fix-1081-nachpruefung
Spec: docs/specs/fast/fix-1081-nachpruefung.md
Datum: 2026-12-21

## Checkliste
- [x] **AC-1:** Nachprüfung nach eigener Änderung bei genau einem VERIFIED. Beleg: Gate-Probe Exit 0 bei Änderung an other.py, Exit 2 bei zwei VERIFIED und bei reiner .md-Datei.
Code reference: core/hooks/adversary_dialog.py:1018
- [x] **AC-2:** Sperre bei zwei VERIFIED, unverändertem Prüfling, fehlender Basis, laufendem Rebase; #1006 unverändert.
Code reference: core/hooks/agent_spawn_gate.py:84
- [x] **AC-3:** B,B erlaubt genau einen weiteren Start, nächster Schritt „Auto-Nachprüfung der behobenen Befunde“ mit PO-Vorbehalt.
Code reference: core/hooks/workflow.py:209
- [x] **AC-4:** Drei BROKEN bzw. B,B,AMBIGUOUS sperren; Meldung nennt Leitstand/PO, override nur als PO-Wort.
Code reference: core/hooks/dirigent_herdr_schritte.py:222
- [x] **AC-5:** Gleiche Regel in CLAUDE.md, 50-implement, Skill, Doku; Altregel entfernt.
Code reference: core/hooks/herdr_bridge.py:344

## Dialog

### Runde 1
**Adversary:** Hook-Verhalten hielt allen Angriffen stand (Gate als Unterprozess gegen Wegwerf-Repos, Eigen-Fall, B,B,V, B,B,AMBIGUOUS, Löschung, .md-only, Rebase, Phase 8; Gesamtsuite 9137 passed). Befunde: F001 Abschnittsverweis in workflow.py:209 ohne Gegenstück in 50-implement.md (HIGH), F002 Reihenfolge in docs/befehle/50-implement.md (MEDIUM), F003 Altregel „zweites BROKEN → PO“ in neun Anleitungen, docs/dirigent.md:184 (HIGH). LOW akzeptiert: F004 Gate zählt Urteile statt Starts (bisheriges Verhalten, Leitlinie keine neue Härtung), F005 doppelter VERIFIED-Eintrag, F006 Fußzeile bei B,B,AMBIGUOUS.
**Implementierer:** Alle drei Befunde behoben (Verweis auf Zeile „Verdict“, Test test_verweise_auf_50_implement_existieren, Doku umsortiert, „drittes BROKEN“ in allen Altstellen, PO-Vorbehalt in pruefen.md und rollen.md). Gezielter Lauf 1372 passed.

### Runde 2
**Adversary:** Enge Nachprüfung: grep nach „zweite[sn]? BROKEN|Zweimal BROKEN“ findet nur noch die neue Regel; Verweise vorhanden (workflow.py:209, :1954 → 50-implement.md:94); sync_skills.py --check synchron; 94 gezielte Tests grün; Budgets eingehalten.
**Implementierer:** Beweise wie oben.

## Herkunft der Vorbedingungen
Kein Sprachprofil konfiguriert (default_lang), keine Tabelle.

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:4b408d640af5980dda8d7df4615467dd8caaddd71832d49a5b48a32e93b32394  core/hooks/adversary_dialog.py
- sha256:4fa8759ff7a2d3699ced75bd7bbf468b24fbb9b69760a653b28fe5df6172228b  core/hooks/agent_spawn_gate.py
- sha256:b6cc79a497c9dcf1d1bd98c481cce8aa9cfc66e3e9b99274af810dfa138133c5  core/hooks/dirigent_herdr_schritte.py
- sha256:d146ae88d6d91ad5d11f3c9ea3f4be69c36094a0322c0c587919580c1d981c85  core/hooks/herdr_bridge.py
- sha256:1266471194e48760962b7db23f832195f190f6ad82d5ecdd5126e8f74ad02689  core/hooks/workflow.py

## Prüfbasis

- base: 99cb42fe755cc47a0dabd9671dd6fa88614f8a4f
- blob:3e01c2821981201450f78dec9f609cc07d481387  core/hooks/adversary_dialog.py
- blob:d8969744b246474e9ff1c6b0021b3477abc983bb  core/hooks/agent_spawn_gate.py
- blob:dec80525c863a5c315a9d4f07af85d95130a50ce  core/hooks/dirigent_herdr_schritte.py
- blob:b5ff2bab69b54fbdf9ac4c0e2fd97d6722b50143  core/hooks/herdr_bridge.py
- blob:a8b03d3e9c1411b20a812f3fd1cbcf445d7f2496  core/hooks/workflow.py
- fp:cdcce409373eb8528d22312fc4a4521c242ac408634b99bfde0a0abfc8897a85  core/hooks/adversary_dialog.py
- fp:648b0bb5467978e4b70d9c0d12a648fde3dd6a3a476d7658bec699c96fcbfa3f  core/hooks/agent_spawn_gate.py
- fp:2aaf5ed96a03601853e1a3e5b054007a7b6f2865d313ad6bfd2a8a6497a8c3c8  core/hooks/dirigent_herdr_schritte.py
- fp:aab9ab4c35d731bf86c4f878d602ce30ed5e40313ba54eece476e4f92b8bd42e  core/hooks/herdr_bridge.py
- fp:4725e4d48c94cbef42372c3dcc691afb507aa1b43210b9f7d114fba2a57fcac2  core/hooks/workflow.py
