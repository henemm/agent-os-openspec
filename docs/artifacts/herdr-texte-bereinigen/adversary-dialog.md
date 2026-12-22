# Adversary Dialog — herdr-texte-bereinigen
Spec: docs/specs/fast/herdr-texte-bereinigen.md
Datum: 2026-12-22 12:54

## Checkliste
- [x] **AC-1:** `core/commands/{bauen,klaeren,pruefen}.md` und `docs/befehle/rollen.md` nennen als Schließweg nur `hc kill <eigenes Terminal>`, kein `herdr pane close`/`HERDR_PANE_ID`.
- [x] **AC-2:** `60-validate.md`, `80-workflow.md` (Commands und docs/befehle) nennen beim Handoff-Start keinen Tab-/Split-Rückfall mehr, nur den eigenen Arbeitsbereich.
- [x] **AC-3:** `herdr_env.start_hinweis()` enthält keinen Zweig „altes herdr“ mit `herdr workspace/agent`-Befehlen mehr; bei `HERDR_ENV=1` ohne neue App kommt der Terminal-Hinweis; Ausgabe bleibt höchstens 600 Zeichen.
- [x] **AC-4:** `config.yaml` hat im Abschnitt `herdr:` keinen Block `auto_clear` und keinen Kommentar zu `OPENSPEC_HERDR_AUTO_CLEAR`/`herdr pane report-metadata`; `herdr.enabled` und `plan_pane.machines` bleiben unverändert wirksam.
- [x] **AC-5:** `OPENSPEC_HERDR_AUTO_CLEAR` kommt weder in `conftest.py` noch im Kopftext von `herdr_bridge.py` noch in Tests vor; `test_config_kommentare_665` und `test_umgebung_banner_1115` sind an den neuen Stand angepasst und grün.
- [x] **AC-6:** `docs/architektur.md`, `docs/bedienung.md` (Zeile zum Start-Hinweis) und `lage_uebersicht.py`-Texte nennen keine alten `herdr agent list`/`herdr pane read`-Befehle; Skills sind per `sync_skills.py` neu erzeugt (kein Drift).
- [x] **AC-7:** `grep -rE "herdr (agent|workspace|pane|tab)|HERDR_AUTO_CLEAR|HERDR_PANE_ID"` findet außerhalb von Dirigent-Dateien und -Tests, `docs/artifacts`, `docs/context`, CHANGELOG und `changes/` nichts (Tests dürfen die Abwesenheit prüfen).

## Dialog

### Runde 1
**Adversary:** Beweise je AC gefordert und selbst gefahren: 63 gezielte Tests grün, start_hinweis in 5 Umgebungen ≤ 593 Zeichen ohne `herdr workspace/agent`, kein Config-Leser für `auto_clear` mehr, `sync_skills.py --check` ohne Drift. Befunde: F1 (LOW): Test nimmt `docs/specs/` und `docs/tests/` aus; F2 (LOW): `OPENSPEC_HERDR_AUTO_CLEAR` steht noch in Regressionstests 663/658. Kein Bruch. Verdict Runde 1: AMBIGUOUS (nur Spec-Auslegung).
**Implementierer:** F1/F2 sind Auslegungsfragen, keine Produktfragen. Klarstellung in der Spec nachgetragen (Tech-Lead-Entscheid über den Leitstand, nicht PO): docs/specs/ und docs/tests/ ausgenommen; Regressionstests, die die Variable nur zur Unwirksamkeitsprüfung setzen, bleiben.
Code reference: core/hooks/herdr_env.py:44
Code reference: core/hooks/herdr_bridge.py:1
Code reference: core/hooks/lage_uebersicht.py:123

### Runde 2
**Adversary:** Frischer Prüfer gegen die geklärte Spec: 63 Zieltests grün, 1799 passed/0 failed in der breiten Teilmenge, AC-7-Grep ohne Treffer, AC-4 `herdr: {enabled: True, plan_pane: {machines: [iMac]}}`, start_hinweis 172/469 Zeichen, Skills ohne Drift. Befunde: keine.
**Implementierer:** Keine Änderung nötig.

## Herkunft der Vorbedingungen

Keine Vorbedingungen (reine Text-/Config-Änderung).

## Verdict

VERDICT: VERIFIED (Runde 2, unabhängiger Prüfer)

## Geprüfte Dateien

- sha256:f5ac0c2bc53744a2e50fa925d3ffea2a62e242199baa6a854500343410604717  core/hooks/herdr_bridge.py
- sha256:792b4e3238fe054bdafd07f8a5e6ceeb514282dcadbd81df27d602528271f5df  core/hooks/herdr_env.py
- sha256:dabc3ffb8c8af57cf7ad8e2829533372a8138957d809e0cca75aef62620677e2  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 7f3c323912a0b27fcce1b34af75b5eef6fac1bb4
- blob:19d10ff28707814e9c080dc71765afc7f815a636  core/hooks/herdr_bridge.py
- blob:307ff7a8b9c0bc6f75b9582f0d82490303fe3a51  core/hooks/herdr_env.py
- blob:b1f66f06f84d84ba6ffba863d0c694969930a72e  core/hooks/lage_uebersicht.py
- fp:d87e37b2a25423138854c124f8356ea88514062c8895287a48ca902048d9f421  core/hooks/herdr_bridge.py
- fp:8801b7d4e60aa870701550c7e5833a823eaed606fe0d3dce1605e2e5bea183a1  core/hooks/herdr_env.py
- fp:ab82cf256e23c19ffc776c6557727438e7e39ad4b4007f2ae68336b4d04bd559  core/hooks/lage_uebersicht.py
