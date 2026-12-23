# Mini-Spec: Keine zweite Herdr-App auf den Macs des PO (#1514)

Problem: Zwei Bildbelege am 23.12.2026 (#1490, #1502) haben auf dem MacBook Pro je eine zweite Herdr-App gestartet („Testfenster“). Der PO will, dass das nie wieder passiert.

## Acceptance Criteria
- **AC-1:** Given macOS und ein Bash-Befehl, der eine weitere Herdr-App startet (a) `HERDR_APP_HOME=… herdr-app up|open|run`, (b) `open -a Herdr` (auch `open -na`/`-n -a`), (c) `…/Herdr.app/Contents/MacOS/Herdr` als Kommandowort / When das bash_gate läuft / Then endet es mit Exit 2 und einem Hinweis, der den erlaubten Weg nennt (`herdr-app check`, `herdr-app shot` vom laufenden Fenster); ein Test je Form, auch hinter `env`/`&&`.
- **AC-2:** Given macOS / When `herdr-app shot`, `check`, `status`, `do …` laufen (auch mit `HERDR_APP_HOME` davor) oder ein Text die Wörter nur erwähnt (`git commit -m "open -a Herdr"`, `echo`, `grep`) / Then lässt das Gate sie durch (Exit 0); auf Linux (`scripts/sandbox`) blockt es nichts.
- **AC-3:** Given `core/agents/leitstand.md` und die Anleitung für Belege bei Cockpit-Änderungen (`docs/bedienung.md`) / When man sie liest / Then verbieten sie das Testfenster auf Macs und nennen den Ersatzweg (`herdr-app check` plus `shot` vom laufenden Fenster; falsche Ansicht → Beleg „ausstehend“, der Leitstand nennt es dem PO); ein Test pinnt beide Texte.

## Was darf sich nicht ändern
- Kern-Gate bleibt bash_gate (keine neue Hook-Datei); alle bisherigen bash_gate-Tests bleiben grün; Override ist kein Ausweg (Geräteregel des PO).

## Inline-Test
- [ ] tests/test_bash_gate_zweite_herdr_app_1514.py (Blocken je Form, Erlaubtes, Linux, Texte)

## Scope
`core/hooks/bash_gate.py` (eine Prüfung, kein neuer Hook), `core/agents/leitstand.md`, `docs/bedienung.md`, ein neuer Test; Änderungsnotiz `changes/1514-keine-zweite-herdr-app.md`. Ca. 40 Zeilen App-Code.

## Definition of Done
Alle drei Startformen blockt das Gate auf macOS mit Hinweis, Erlaubtes bleibt frei, beide Texte verbieten das Testfenster; neue und bestehende bash_gate-Tests grün; Version veröffentlicht.

## Test Plan
Subprozess-Tests gegen `bash_gate.py` (Muster `test_bash_gate_ln_state_407.py`) mit Plattform-Umschalter `OPENSPEC_PLATFORM` (darwin/linux); Text-Pinning für leitstand.md und bedienung.md; Lauf der bash_gate-Tests.
