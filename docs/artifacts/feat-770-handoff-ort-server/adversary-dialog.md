# Adversary Dialog — feat-770-handoff-ort-server
Spec: docs/specs/fast/feat-770-handoff-ort-server.md
Datum: 2026-12-06 16:18

## Checkliste
- [x] AC-1: `config.yaml` enthält `autonomy.handoff_ort` mit `starter`, `projekt: agent-os-openspec`, `maschine: iMac`; `_handoff_ort_cfg()` liefert es auf dem Server.
- [x] AC-2: Auf macOS bleibt `_handoff_try_remote` ohne Wirkung (bestehender Test grün); fehlender Starter-Pfad → (False, "") statt Abbruch.
- [x] AC-3 bis AC-5 (Belege am echten System: Rückfall, Fernstart, Messwert) sind per PO-Entscheid vom 2026-12-06 nach #772 abgetrennt; sie lassen sich erst nach Merge und Nachzug des Haupt-Ordners erheben.

## Dialog

### Runde 1
**Adversary:** AC-1 PROVEN: yaml.safe_load liefert autonomy.handoff_ort vollständig; Diff nur +6 Zeilen.
Code reference: config.yaml:465
Code reference: core/hooks/workflow.py:7062
Code reference: tests/test_handoff_ort_770.py:20
AC-2 PROVEN: darwin und fehlender Starter geben (False, "").
Code reference: core/hooks/workflow.py:7098
Code reference: core/hooks/workflow.py:7112
Code reference: tests/test_handoff_ort_770.py:33
F001 (Auflage): trusted_config() liest im Worktree die Config des Haupt-Checkouts; dort fehlt der Block bis nach dem Merge (sync-main). Belege AC-3/AC-4 daher erst danach erheben.
Code reference: core/hooks/workflow.py:2432
**Implementierer:** F001 übernommen: nach Merge Haupt-Checkout nachziehen, dann `_handoff_ort_cfg()` dort prüfen; AC-3/4/5 sind Belege am echten System und folgen nach Auslieferung (iMac derzeit belegt, Starter meldet ZIEL=Server).

### Runde 2
**Adversary:** Unabhängig erneut geprüft. tests/test_handoff_ort_770.py: 2 passed; `-k handoff` im Gesamtlauf: 132 passed. Diff config.yaml: nur +6 Zeilen (Kommentar + Block), core/hooks/workflow.py unverändert (nur gelesen).
AC-1 PROVEN: Block vollständig, `_handoff_ort_cfg()` validiert alle drei Strings und liefert None bei Lücken.
Code reference: config.yaml:465
Code reference: core/hooks/workflow.py:7062
Code reference: tests/test_handoff_ort_770.py:20
AC-2 PROVEN: darwin und cfg None -> (False, ""), jede Exception -> (False, ""); Test mit fehlendem Starter grün.
Code reference: core/hooks/workflow.py:7098
Code reference: tests/test_handoff_ort_770.py:33
Punkt 3 (Abtrennung AC-3..AC-5) PROVEN: Spec nennt den PO-Entscheid vom 2026-12-06 ausdrücklich; Issue #772 (OPEN) enthält AC-3, AC-4, AC-5 als offene Checkboxen mit Begründung (Nachzug des Haupt-Ordners). Die Belege sind nicht verloren, sondern nachverfolgt.
Code reference: docs/specs/fast/feat-770-handoff-ort-server.md:23
Randfälle: Starter fehlt/Exception -> lokal (kein Abbruch); Cloud ohne Starter -> lokal; macOS -> übersprungen; Block in lokaler Überlagerung wirkungslos (trusted_config, Auflage F001). Rest-Risiko: bis zum Nachzug des Haupt-Ordners liefert `_handoff_ort_cfg()` dort None, Folge ist stiller lokaler Rückfall (sicher, kein Fehler), nachverfolgt in #772.
Code reference: core/hooks/workflow.py:2432
**Implementierer:** keine Einwände.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED (AC-1, AC-2, Punkt 3). AC-3 bis AC-5 nach #772 abgetrennt (PO-Entscheid, Issue offen).

## Geprüfte Dateien

- sha256:0f7488987a7f9b9562b8dcaad0fb7afa655fb001338f27857ad78855a3692bbf  config.yaml
- sha256:bbcff7e3b6af6de9def0eb5fb48ca8fefbefbdae2b84e714477c76f48091b437  core/hooks/workflow.py
- sha256:5fe9381274e9e363ab48dff4bf4b2234cca2c335b612e90a5bad023d60a69f09  docs/specs/fast/feat-770-handoff-ort-server.md
- sha256:6db6191b1c9ade431c031c1c6e3b8ed2f716e0864120d5fbfa14f6ab2cba98fc  tests/test_handoff_ort_770.py

## Prüfbasis

- base: 6181d6f47d4a31097f447659076ed68897570f91
- blob:bfb25633cbeca98facddfb21256ee843628e824e  config.yaml
- blob:06427f095b6504ebb0035f21cd5f8ac0ec100fc6  core/hooks/workflow.py
- blob:cabb4e4a15b69bb874be635b157fbd14e5fd6d63  docs/specs/fast/feat-770-handoff-ort-server.md
- blob:e3a1393c5b0d6595116293c9717ff8f4228c3087  tests/test_handoff_ort_770.py
- fp:183c9e00dfe91af8603e25178a056b1bd42e9f9b3aaa826f3fb779783c1efb3d  config.yaml
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/workflow.py
- fp:7f3d4d47df2fcd52ab693e9d0b2c0d798c79a0566a321c060ba9c3732465b670  docs/specs/fast/feat-770-handoff-ort-server.md
- fp:9510848515cd52e4779116d4b1595b8fc54c3ccda3a864770280a2cc715b9e96  tests/test_handoff_ort_770.py
