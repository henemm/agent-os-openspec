# Adversary Dialog — fix-1445-alte-hook-eintraege
Spec: docs/specs/fast/fix-1445-alte-hook-eintraege.md
Datum: 2026-12-22 19:56

## Checkliste
- [x] **AC-1:** Nach `setup.py --plugin-mode` enthält `.claude/settings.json` keinen Hook-Eintrag mehr, dessen Befehl `${CLAUDE_PLUGIN_ROOT}/core/hooks/<name>.py` enthält (mit oder ohne vorangestelltes `python3` und mit Argumenten).
- [x] **AC-2:** Gruppen, die dadurch leer werden, Ereignisse ohne Gruppen und ein leerer `hooks`-Schlüssel fallen weg; eigene Hook-Einträge des Projekts (auch in einer Gruppe, die zugleich alte Einträge hatte) bleiben unverändert erhalten.
- [x] **AC-3:** Alle anderen Schlüssel (`permissions`, `env`, `enabledPlugins` anderer Plugins …) bleiben unverändert; `enabledPlugins` enthält weiterhin den Eintrag für `agent-os-openspec@henemm-private`.
- [x] **AC-4:** Ein zweiter Lauf ändert die Datei nicht mehr (idempotent); eine Datei ohne alte Einträge wird nicht neu geschrieben.
- [x] **AC-5:** Eine nicht lesbare `settings.json` bleibt wie bisher unverändert.

## Dialog

### Runde 1
**Adversary:** Probe-Datei probe_1445/test_probe.py (6 Tests) plus tests/test_setup_plugin_mode_alte_hooks_1445.py (5 Tests), alle gruen. Befehl ohne python3, mit Argumenten und Anfuehrungszeichen: entfernt, hooks-Schluessel faellt weg. Seltsame Strukturen (Gruppe ohne hooks, Eintrag ohne command, Nicht-dict-Eintraege): bleiben. hooks als Nicht-dict: unveraendert. Top-Level-Liste und kaputtes JSON: Datei bleibt. Datei ohne alte Eintraege aber mit Plugin-Eintrag: nicht neu geschrieben.
Confirmation:
  AC: AC-1
  Code reference: setup.py:791
  Evidence: Teilstring-Pruefung auf den Marker entfernt alle Befehlsformen; Probe ohne python3/mit Argumenten gruen.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: setup.py:841
  Evidence: nur enabledPlugins und hooks werden angefasst; Plugin-Eintrag bleibt/wird ergaenzt.
  Status: CONFIRMED
Finding:
  ID: F001
  Severity: MEDIUM
  Category: spec_violation
  Code reference: setup.py:791
  Description: Marker ist `${CLAUDE_PLUGIN_ROOT}/core/hooks/` ohne `.py`; Probe test_projekt_hook_marker_nur_im_argument zeigt: ein Projekt-Hook `mine <marker>/z` wird geloescht (hooks danach None).
  Spec requirement: AC-2 — eigene Hook-Eintraege des Projekts bleiben unveraendert; AC-1 nennt `<name>.py`.
  Conflict: Eintrag ohne `.py` und nicht als Programmpfad faellt weg, weiter gefasst als AC-1.
  Remediation: Marker auf Regex `\$\{CLAUDE_PLUGIN_ROOT\}/core/hooks/[\w.-]+\.py` und Pfad als Programm oder Argument nach python3 pruefen; oder Spec auf Teilstring praezisieren.
**Implementierer:** keine Antwort (Pruefer allein).

### Runde 2
**Adversary:** Zweite Runde, Idempotenz und Fehlerpfade. Gemischte Gruppe behaelt Projekt-Hook, leere Gruppen/Ereignisse fallen weg (Testdatei 1445). Zweiter Lauf schreibt nur bei `added or cleaned`, damit idempotent. Nicht lesbare/Nicht-dict-Datei: Rueckkehr vor jeder Schreibaktion.
Confirmation:
  AC: AC-2
  Code reference: setup.py:810
  Evidence: kept-Liste, leere Gruppen/Ereignisse und leerer hooks-Schluessel werden entfernt; Projekt-Hooks bleiben (ausser F001-Randfall).
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: setup.py:846
  Evidence: write_text nur bei added or cleaned; Probe ohne alte Eintraege unveraendert.
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: setup.py:837
  Evidence: ValueError oder Nicht-dict fuehrt zu Warnung und return ohne Schreiben; Probe "[1]" bleibt.
  Status: CONFIRMED
**Implementierer:** keine Antwort.

## Herkunft der Vorbedingungen
kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: AMBIGUOUS
Ambiguous: F001 (Marker ohne .py loescht Projekt-Hook mit dem Text nur im Argument; AC-1 vs AC-2 unscharf, praktisch kaum relevant, da `${CLAUDE_PLUGIN_ROOT}` im Projekt wirkungslos ist).
Proven points: 5/5 mit Einschraenkung bei AC-2. Tests: 11 passed, 0 failed, 0 uebersprungen (gezielt; qa_gate --run nicht gestartet).

## Neulauf (Nachpruefung K-1)
Spec-Klarstellung K-1: Massgeblich ist der Teilstring `${CLAUDE_PLUGIN_ROOT}/core/hooks/` im Befehl, auch ohne `.py`, auch als Argument. Begruendung: Variable in Projekt-Einstellungen nie gesetzt, jeder solche Eintrag wirkungslos; kein Produktumfang oder sichtbares Verhalten betroffen, AC-2 "eigene Hooks" = Eintraege ohne Teilstring. Zulaessige Auslegung.
Confirmation:
  AC: AC-1
  Code reference: setup.py:810
  Evidence: `marker in str(h.get("command"))` entspricht K-1 exakt; F001 damit Spec-konform (F001 aufgeloest). Tests+Probe: 11 passed.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: setup.py:813
  Evidence: Eintraege ohne Teilstring bleiben, leere Gruppen/Ereignisse/hooks fallen weg (K-1-Lesart).
  Status: CONFIRMED

## Verdict
VERDICT: VERIFIED
Neulauf: F001 durch K-1 geklaert, Implementierung entspricht der Spec. Proven 5/5. Tests: 11 passed, 0 failed, 0 uebersprungen (gezielt).

## Geprüfte Dateien

- sha256:2b67ecc083682ebc881b864fb5163ea0769cc74d60899d302e25ff2065f9fd7c  setup.py

## Prüfbasis

- base: db4720efbe6be9b75798e452a71a6e260d631b2e
- blob:491361bb649a780adebca3734e73fa4f4ca748ba  setup.py
- fp:3abf521ae3bf6ab85e43d913531caa4f9d69ef3591081d10380419dc7c3d968b  setup.py
