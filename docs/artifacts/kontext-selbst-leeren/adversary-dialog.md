# Adversary Dialog — kontext-selbst-leeren
Spec: docs/specs/fast/kontext-selbst-leeren.md
Datum: 2026-12-19

## Checkliste
- [x] **AC-1:** Sitzung ohne Workflow über der Schwelle mit Stand wird per `/clear` geleert, erhält Auftrag mit Stand-Pfad.
  Code reference: core/hooks/herdr_kontext.py:322
- [x] **AC-2:** Ohne Stand genau eine Aufforderung, kein Leeren.
  Code reference: core/hooks/herdr_kontext.py:310
- [x] **AC-3:** Hinweis genau einmal je Stufe, nie aus Teilagenten (Sperre je Sitzung).
  Code reference: core/hooks/herdr_kontext.py:190
- [x] **AC-4:** Wartet auf PO oder Hintergrund/Teilagenten: weder Aufforderung noch Leeren.
  Code reference: core/hooks/herdr_kontext.py:161
- [x] **AC-5:** Angefangener Text bleibt stehen, frische Sitzung übernimmt.
  Code reference: core/hooks/herdr_kontext.py:552
- [x] **AC-6:** Grauer Vorschlag zählt als leer (38;2;95;95;95 bzw. SGR 2).
  Code reference: core/hooks/herdr_kontext.py:366
- [x] **AC-7:** Kein erneutes Leeren nach dem Leeren (Sitzungs-ID, Marke).
  Code reference: core/hooks/herdr_kontext.py:349
- [x] **AC-8:** Neue PO-Nachricht bricht ab; nach Tippen nur Rücknahme der eigenen sechs Zeichen.
  Code reference: core/hooks/herdr_kontext.py:529
- [x] **AC-9:** handoff --same --start setzt Workflow in derselben Sitzung fort.
  Code reference: core/hooks/workflow.py:8844
- [x] **AC-10:** Ohne SessionStart/clear innerhalb 20 s kein Auftrag, Grund im Protokoll.
  Code reference: core/hooks/herdr_kontext.py:504

## Dialog

### Runde 1
**Adversary:** Lesen und Testlauf (30 Tests grün). 9 von 10 ACs bestätigt. F001 (HIGH): nach `hc keys / c l e a r` bleibt `/clear` in den Abbruchpfaden im Eingabefeld stehen, keine Rücknahme (core/hooks/herdr_kontext.py:527). F002 (MEDIUM): SGR-Parameter von 48/58 wurden als abgeblendet (SGR 2) gelesen (core/hooks/herdr_kontext.py:372). Verdict BROKEN.
**Implementierer:** Beide Befunde behoben: `_zuruecknehmen` sendet sechs Rücktasten nur, wenn die Zeile auf `/clear` endet; `_sgr` überspringt Parameter von 38/48/58. Tests ergänzt (37).

### Runde 2
**Adversary:** Nachprüfung der Behebung, Angriffe auf Tastenregel, Doppelauslösung, Fail-open. F001 und F002 behoben (core/hooks/herdr_kontext.py:529, core/hooks/herdr_kontext.py:366). Keine Regressionen (core/hooks/post_bash.py:176, hooks/hooks.json:214). F003 (LOW): im Abbruch nach der enter-Prüfung wird veraltete Zeile zur Rücknahme genutzt (core/hooks/herdr_kontext.py:551). F004 (LOW): Text des PO endend auf `/clear` ließe Rücknahme eigene Zeichen treffen (core/hooks/herdr_kontext.py:529). Beide enges Rennen, keine Spec-Verletzung. Verdict VERIFIED.
**Implementierer:** F003/F004 als Folgepunkte im Issue notiert, kein weiterer Fix-Zyklus (Adversary-Limit).

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Coverage
Code reference: core/hooks/post_bash.py:176
Code reference: core/hooks/workflow.py:8844
Code reference: hooks/hooks.json:214

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:d95f2e50a5ecbb93f9ea2b3bc4c23bef4db926b329915bb1a634e5ee8c7c42b8  core/hooks/herdr_kontext.py
- sha256:3837898b28e042d7ee9e2846ddfb7ea560fa2882b01dd5631f5a9cec74886664  core/hooks/post_bash.py
- sha256:0bc32f79884f472fd6dac2787791737ecc1c0e76f6206badfb0960e634323e78  core/hooks/workflow.py
- sha256:3ecc3fcec8029817db137cda7dc0d25c82d443bff2d7eb5982ca493d8e93ccbc  hooks/hooks.json

## Prüfbasis

- base: 8f3df27b2c631f1e96861b36053e0ca594c34876
- blob:3e4fc088fef449c743d87048cfa6e32b2d5af7f0  core/hooks/herdr_kontext.py
- blob:224e5372e26288d75931fc1ba09caf2e2efd7143  core/hooks/post_bash.py
- blob:36a7b8e4617b584f215983a43b699f8a06052cc6  core/hooks/workflow.py
- blob:d59918a1788d12d5ac611d778165cc12216062a3  hooks/hooks.json
- fp:c9591cbae4226da06fc4b12b35d1956074fe43b93e0ede932570200b1ba05eee  core/hooks/herdr_kontext.py
- fp:0974e19d323292741fc427d0bf6396f1303a18ea51e3eae545f0d9ac3dcb3cbf  core/hooks/post_bash.py
- fp:82312a6cae8df82e83cee3fbeefe9f7572a9deaf69c2f6743df9c691bc1e1680  core/hooks/workflow.py
- fp:98e07c6ada2635f63a7d7c0e89940683c4aa8bfe949361b306c71dce6f646364  hooks/hooks.json
