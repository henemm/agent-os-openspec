# Adversary Dialog — framework-schalter-behaelt-kontext
Spec: docs/specs/fast/framework-schalter-behaelt-kontext-1710.md
Datum: 2026-12-28 12:41

## Checkliste
- [x] **AC-1:** Given `framework: enabled: false` bzw. `OPENSPEC_FRAMEWORK=off` / When `herdr_kontext` (Messung nach Tool-Aufrufen und Kontext-Sicherung) und `herdr_needs_you` laufen / Then arbeiten sie wie bei eingeschaltetem Framework (Sicherung in openspec-kontext, Wartet-auf-dich-Meldung). — Beleg: Runde 1
- [x] **AC-2:** Given derselbe Schalter / When `herdr_selbst_schliessen`, `leitstand_warten`, `leitstand_auftrag`, `leitstand_ende` und `leitstand_warte_hinweis` laufen / Then werden sie nicht mehr wegen des Schalters uebersprungen (Antwortdatei entsteht, Rolle wird beim Ende zurueckgesetzt). — Beleg: Runde 1
- [x] **AC-3:** Given derselbe Schalter / When Edit-, TDD-, Phasen-, Footer-, Bash-/post_bash-Gates und Session-Banner laufen / Then bleiben sie abgeschaltet wie bisher (kein Ablaufzwang). — Beleg: Runde 1
- [x] **AC-4:** Given `core/agents/leitstand.md` / When ein Projekt `enabled: false` hat / Then steht dort, dass es keine Spec-Freigabe gibt und Auftraege/Uebergaben keine Freigabewoerter (`approved`, `go`, `auto-approve`) verlangen; fuer Projekte mit Ablauf bleibt der Abschnitt unveraendert. Auftragsvorlagen = die Auftrags- und Uebergabe-Regeln in `leitstand.md` (eine eigene Vorlagen-Datei gibt es nicht). Ein Test prueft, dass `leitstand.md` einen Abschnitt "Projekte ohne Ablauf" mit dieser Regel enthaelt und der Abschnitt "Spec freigeben" unveraendert bleibt. — Beleg: Runde 1

## Dialog

### Runde 1
Runde 1: Angriff auf Hook-Diffs. Alle sieben Hook-Diffs per git diff gelesen: nur framework_disabled-Import und -Aufruf entfernt; keine verwaisten Aufrufe (grep framework_disabled in herdr_*/leitstand_*: keine Treffer). py_compile aller herdr_*/leitstand_* Dateien ok. leitstand_warten.main: entfernter try-Block war eigenstaendig, Rest (selbst = hc_terminal, Label-Pruefung) unveraendert eingerueckt, Verhalten gleich. Code reference: core/hooks/leitstand_warten.py:615. Code reference: core/hooks/herdr_kontext.py:160. Code reference: core/hooks/herdr_needs_you.py:387. Code reference: core/hooks/herdr_selbst_schliessen.py:225. Code reference: core/hooks/leitstand_auftrag.py:100. Code reference: core/hooks/leitstand_ende.py:34. Code reference: core/hooks/leitstand_warte_hinweis.py:101. Code reference: core/hooks/hook_utils.py:2576.
Gates: git diff --name-only enthaelt keine Datei aus edit_gate/tdd_enforcement/phase_listener/footer_gate/bash_gate/post_bash/session_banner; sie fragen framework_disabled weiter (grep). Tests: pytest fuer test_framework_switch_132, herdr_needs_you_1176, herdr_selbst_schliessen_1214, leitstand_selbststart_1381, po_findet_sitzung_1652: 194 passed, 1 skipped.

### Runde 2
Runde 2: Altests. Entfernt wurden nur monkeypatch(framework_disabled) (Attribut existiert nicht mehr) und der Parametrisierungsfall "disabled" bzw. der Selbststart-Test mit framework_disabled=True; genau dieses Verhalten ist per Spec abgeschafft. Uebrige Inaktiv-Faelle (old_herdr, no_app, no_binary, no_device, no_socket, switch_off, Druckmodus) bleiben. Kein Schutzverlust: Secrets-/Worktree-Guards sind nicht beruehrt. Neue Tests 1710 decken Hooks bei Schalter aus und Gates (edit/phase_listener/tdd) bleiben aus. AC-4: .claude/agents/leitstand.md und core/agents/leitstand.md haben identischen Abschnitt "Projekte ohne Ablauf" (approved, go, auto-approve); der Spec-freigeben-Abschnitt ist im Diff unberuehrt (nur Einfuegung dahinter), Test test_1710_leitstand_md_spec_freigeben_unveraendert. Restrisiko gering: Hooks laufen nun bei enabled:false mit hc-Umgebung; das ist gewollt. Keine Befunde.

### Runde 3
Runde 3: Belege je Datei (CONFIRMED, AC-1 bis AC-4).
Code reference: core/hooks/herdr_kontext.py:160
Code reference: core/hooks/herdr_needs_you.py:387
Code reference: core/hooks/herdr_selbst_schliessen.py:225
Code reference: core/hooks/hook_utils.py:2576
Code reference: core/hooks/leitstand_auftrag.py:100
Code reference: core/hooks/leitstand_ende.py:34
Code reference: core/hooks/leitstand_warte_hinweis.py:101
Code reference: core/hooks/leitstand_warten.py:615

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict
**VERIFIED**

Alle vier AC belegt; 194 passed, 1 skipped (gezielte Laeufe); keine Nebenwirkungen, keine toten Imports oder verwaisten Aufrufe. Code reference: core/hooks/leitstand_warten.py:615

## Geprüfte Dateien

- sha256:5b5b4e38ee40a83edcfba53e2dcb8c24ceb55430c40b5ad3b3b7c7376fc45359  core/hooks/herdr_kontext.py
- sha256:f00a61308de3b67d6bc49c46bfe9fbc9377e3d31388ec6d3baa3c8e148b545cf  core/hooks/herdr_needs_you.py
- sha256:a46f6d998c9ddc03cfe8d4e3d8e56dded835b4091ec209150f66cbacdd7779d8  core/hooks/herdr_selbst_schliessen.py
- sha256:078843a7ba9d7a9ea3b093ccc769fc8a79d0c004ff831b8e603d0b487de2e01a  core/hooks/hook_utils.py
- sha256:e3aa1954949392a61336d2d579cd4310b7177bbec86c5f43cfcf56dcf5e20bb4  core/hooks/leitstand_auftrag.py
- sha256:5a0262b7c844113a55d8b626e8788958aa72be8d752e22b260b4ffbff7eecac5  core/hooks/leitstand_ende.py
- sha256:9c34a9564fc7a7ba834815f76a61640d94209a07706878f88ec5fb4ae908d942  core/hooks/leitstand_warte_hinweis.py
- sha256:79ea9aa7a9d680828b5c66e93766bcad160ac2574c9edd750cedbe9672346607  core/hooks/leitstand_warten.py

## Prüfbasis

- base: 7d2740162097958e156f5042179db68606dd9969
- blob:570473d9506c124528c6683f3fe8458d784decc4  core/hooks/herdr_kontext.py
- blob:c5af7398b49bdf82aca8d1da2293a90b0792cdf0  core/hooks/herdr_needs_you.py
- blob:24ab5069c236090f0065976e45e8741cba1f71b5  core/hooks/herdr_selbst_schliessen.py
- blob:d2829dbb7401045fcb4043dbf02b5dc2124b4f9f  core/hooks/hook_utils.py
- blob:e03de26c815b254f1d4bee774fe136314cf77f80  core/hooks/leitstand_auftrag.py
- blob:de287bfae36049119724c91af84f27d3c17bef14  core/hooks/leitstand_ende.py
- blob:ff1c0da00211a22f017ccee0bc938619e64afd2e  core/hooks/leitstand_warte_hinweis.py
- blob:80e139aeabadf26e964568c3c1817b5a007642a1  core/hooks/leitstand_warten.py
- fp:8a0ab1c2aba08a9be1295a61f6b4411e1398ba6784bb638cac0072e2c4a4273f  core/hooks/herdr_kontext.py
- fp:8e00b8e51e6ba5e1c32acc1d1fed94a6a7892e0bb89dfbaab68222cd8803ddc7  core/hooks/herdr_needs_you.py
- fp:0cf3c6dae726c8d7f04eaad8d5a1164518caaa21e83903acf13032d82c94997a  core/hooks/herdr_selbst_schliessen.py
- fp:df557aabbeaa0b54a97275654f9c8f04643ae64478788579f245df44bef5a588  core/hooks/hook_utils.py
- fp:7bd0fcd54b557b60fab12c06d7383b9bba6aa0a9b4c2c27bcf47e03367714449  core/hooks/leitstand_auftrag.py
- fp:36b9faa18835655efc7592243b467aafb58d5305275d284390638365f4bb482a  core/hooks/leitstand_ende.py
- fp:818f47cf0779ef94036ae435fb4cea02e88d55db4529e6cf9733ee9e34566be8  core/hooks/leitstand_warte_hinweis.py
- fp:63131b2afcf959d972b5856e688afd4ab3ecaf7954bdfab0f2308d95fd1f42d1  core/hooks/leitstand_warten.py
