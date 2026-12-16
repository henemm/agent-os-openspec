# Adversary Dialog — epic-verknuepfung-982
Spec: docs/specs/fast/epic-verknuepfung-982.md
Datum: 2026-12-16 09:09

## Checkliste
- [x] **AC-1:** Given `gh issue create` mit „Teil von“ oder „Part of“, gefolgt von `#N`, `Epic #N` oder `epic #N` in Titel, `--body` oder `--body-file` / When der Befehl gelingt / Then wird das neue Issue unter #N im selben Repo gehängt.
- [x] **AC-2:** Given „Teil von `repo#N`“ oder „Teil von `owner/repo#N`“ (auch mit „Epic “ davor) / When das neue Issue angelegt ist / Then wird es unter #N im genannten Repo gehängt (ohne Besitzer gilt der des neuen Issues); Erfolg und Fehlschlag werden mit dem Ziel-Repo gemeldet.
- [x] **AC-3:** Given ein offenes Issue mit „Teil von Epic #E“ oder dem eigenen Repo als Präfix / When der Vorschlag „nächste Aufgabe“ über den Issue-Text sucht / Then zählt es zum Epic #E; ein Präfix eines anderen Repos zählt nicht.
- [x] **AC-4:** Given ein Epic mit offenem Unter-Issue aus einem fremden Repo / When der Dienst Soll und Plan bildet / Then zählt es als offener Teil mit seinem eigenen Repo, das Epic gilt nicht als fertig, und es wird nicht gestartet.
- [x] **AC-5:** Given ein Unter-Issue aus einem fremden Repo mit derselben Nummer wie ein eigenes Issue / When der Dienst plant / Then beeinflusst es weder Vorgänger noch Sitzungen des eigenen Issues (kein Schließen, keine Freigabe), und seine Unter-Issues werden nicht unter der Nummer im eigenen Repo abgefragt.

## Dialog

### Runde 1
**Adversary:** Erste Pruefung: BROKEN. F001 (CRITICAL, fremder Teil mit Epic-Nummer faellt aus dem Soll), F002 (HIGH, fremder Start sperrt eigenes Issue gleicher Nummer), F003 (HIGH, Zustaendigkeit fuer fremde Teile), F004 (MEDIUM, Vorschlag/Eltern-Issue aus fremdem Repo), F005 (LOW, "Epic#N"), F006 (LOW, dirigent_epic.py erkennt neue Teile nur an der Nummer).
**Implementierer:** F001-F005 behoben, F006 wird eigenes Issue.

### Runde 2
**Adversary:** Alte Proben erneut und Gegenproben. F001: fremder Teil #900 steht im Soll, "alle erledigt" False. F002: fremder Start landet nicht in gestartet, eigenes #3 startet; der fremde Start zaehlt als Platzbelegung (iMac 1), ein eigener Start bleibt eigener. F003: Epic-Auftrag fuehrt nur sein Epic, die Kette behaelt henemm-infra#7; keine Abnahme-Schluessel fuer fremde Teile. F004: Stufe "epic" schlaegt keinen fremden Teil vor; fetch() fragt bei fremdem Eltern-Issue nicht ab, bei gleichem Repo (auch andere Gross/Kleinschreibung) oder fehlender Angabe am Eltern-Issue weiterhin. F005: "Teil von Epic#7" geht ins eigene Repo; "epic-tool#7", "o/epic#7", "epic/repo#7" bleiben Repo-Angaben. Gezielte Tests: 517 passed, 6 skipped (Takt-Skript fehlt), 0 failed. Gesamtlauf auf Auftrag nicht ausgefuehrt.
**Implementierer:** (Beleg: Code und Tests test_f001 bis test_f005)

Confirmation:
  AC: AC-1
  Code reference: core/hooks/post_bash.py:217
  Evidence: alle sechs Schreibweisen in Titel, --body, --body-file (test_ac1_* gruen), dazu "Epic#N".
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/post_bash.py:250
  Evidence: Ziel-Repo mit Besitzer des neuen Issues, falls keiner genannt; Meldungen nennen ziel#N (test_ac2_* gruen).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/next_suggestion.py:281
  Evidence: ohne Praefix oder eigenes Repo zaehlt, fremdes nicht (test_ac3_* gruen, Proben).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:317
  Evidence: fremd wird vor dem Epic-Vergleich bestimmt; Probe K1 offen mit repo henemm-infra, Epic nicht fertig, kein Start.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_dienst.py:287
  Evidence: eigene Paare ohne fremde Teile in _fremd, _vorbereiten, _eigene; Proben K2/K3 und Gegenproben wie oben; verschachtelte Abfrage nur fuer eigene Kinder.
  Status: CONFIRMED

Confirmation:
  AC: Was darf sich nicht aendern
  Code reference: core/hooks/next_suggestion.py:462
  Evidence: fehlende Angaben am Teil oder Eltern-Issue gelten als eigen; ohne Ausloeser kein Aufruf; Fehlschlag nur Meldung.
  Status: CONFIRMED

Uebrige Dateien:
  Code reference: core/hooks/dirigent_abnahme.py:102 (fremde Teile ohne Abnahme-Eintrag)
  Code reference: core/hooks/dirigent_abschluss.py:464 (Repo je Teil bleibt erhalten)

Restpunkte ohne Blockade:
- F006 (LOW, dirigent_epic.py Zeile 336, nicht im Diff): eigenes Issue.
- Nur fremder Teil offen: dirigent_po meldet Stillstand (neu im Verhalten, mit AC-4 vertraeglich).
- fetch(): fehlt repository_url nur am erledigten Issue, werden die Geschwister nicht geladen; echte GitHub-Daten enthalten das Feld immer.
- Gleicher Repo-Name bei anderem Besitzer: dirigent_epic._fertig liest die Abnahme unter demselben Schluessel (theoretisch, gehoert zu F006).

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

AC-1 bis AC-5 belegt. Tests (gezielt): 517 passed, 0 failed, 6 uebersprungen.

## Geprüfte Dateien

- sha256:d7870f9885a7b5b76ea5920a6963e1503dd4eb3a9a6a96538a0731d8b698601d  core/hooks/dirigent.py
- sha256:5f49ae2cc3e60a7f766cf5c992a414af7815e84ae062e67f4226a61e8148d24e  core/hooks/dirigent_abnahme.py
- sha256:40e528e758362b518d0c87891a78ac67113c5d7f48220a6e6c052e53f277ffb2  core/hooks/dirigent_abschluss.py
- sha256:481c3af1093aa8bc93ed6decd60b45811e419481edf58e95416cc45781512070  core/hooks/dirigent_dienst.py
- sha256:71868a3daebe1f624253a238dde97dc6263d2821a7f1c1c3849d27e2ef008736  core/hooks/next_suggestion.py
- sha256:868037a07c2c68e4807135649b3b13fc51efd3bf62bad8f800076725b67dd48d  core/hooks/post_bash.py

## Prüfbasis

- base: 23cd98c19308414ff36ff1a2b9640411cb074ffb
- blob:1c0a97310b3ce504ba017264c667fc602bd0fde8  core/hooks/dirigent.py
- blob:392c7c9b1259804de7189954268eb05716f64e10  core/hooks/dirigent_abnahme.py
- blob:65964dcf6de7907bf70eabed77e6601d483c3097  core/hooks/dirigent_abschluss.py
- blob:4171a43ba3888f87480807ce5c718f77fe45dcab  core/hooks/dirigent_dienst.py
- blob:d5fc3e90428486a80c8335cd31b09d2f6ada7297  core/hooks/next_suggestion.py
- blob:6367056f2ab67a3a7e15073aff02359e4f2c83a1  core/hooks/post_bash.py
- fp:5973294aac0507c18f5d15024b57471948496283b35c4ad8d1d3561494bad99e  core/hooks/dirigent.py
- fp:95320e10a3ee2d919fad0ea06cafd7d4cea0297fb302ffe35324cf25c8d1dc81  core/hooks/dirigent_abnahme.py
- fp:470e2d3e87102fc5238508353de37fe100bccc3529684c229eca19196cd544c7  core/hooks/dirigent_abschluss.py
- fp:c58d8a941eb384b53657b8db1250b7ac7b800c0654888f92eef584af0a65d948  core/hooks/dirigent_dienst.py
- fp:769bbc13a185dccf2b284b81659f54c7b4221a1b81f3b7ba3d78c0b23dee0e34  core/hooks/next_suggestion.py
- fp:4c424a08e3315e4c1f177ae2bce55d26425ded74660f778bc15556f1fe3c5442  core/hooks/post_bash.py

## Geprüfte Dateien

- sha256:d7870f9885a7b5b76ea5920a6963e1503dd4eb3a9a6a96538a0731d8b698601d  core/hooks/dirigent.py
- sha256:5f49ae2cc3e60a7f766cf5c992a414af7815e84ae062e67f4226a61e8148d24e  core/hooks/dirigent_abnahme.py
- sha256:40e528e758362b518d0c87891a78ac67113c5d7f48220a6e6c052e53f277ffb2  core/hooks/dirigent_abschluss.py
- sha256:481c3af1093aa8bc93ed6decd60b45811e419481edf58e95416cc45781512070  core/hooks/dirigent_dienst.py
- sha256:71868a3daebe1f624253a238dde97dc6263d2821a7f1c1c3849d27e2ef008736  core/hooks/next_suggestion.py
- sha256:868037a07c2c68e4807135649b3b13fc51efd3bf62bad8f800076725b67dd48d  core/hooks/post_bash.py

## Prüfbasis

- base: 23cd98c19308414ff36ff1a2b9640411cb074ffb
- blob:1c0a97310b3ce504ba017264c667fc602bd0fde8  core/hooks/dirigent.py
- blob:392c7c9b1259804de7189954268eb05716f64e10  core/hooks/dirigent_abnahme.py
- blob:65964dcf6de7907bf70eabed77e6601d483c3097  core/hooks/dirigent_abschluss.py
- blob:4171a43ba3888f87480807ce5c718f77fe45dcab  core/hooks/dirigent_dienst.py
- blob:d5fc3e90428486a80c8335cd31b09d2f6ada7297  core/hooks/next_suggestion.py
- blob:6367056f2ab67a3a7e15073aff02359e4f2c83a1  core/hooks/post_bash.py
- fp:5973294aac0507c18f5d15024b57471948496283b35c4ad8d1d3561494bad99e  core/hooks/dirigent.py
- fp:95320e10a3ee2d919fad0ea06cafd7d4cea0297fb302ffe35324cf25c8d1dc81  core/hooks/dirigent_abnahme.py
- fp:470e2d3e87102fc5238508353de37fe100bccc3529684c229eca19196cd544c7  core/hooks/dirigent_abschluss.py
- fp:c58d8a941eb384b53657b8db1250b7ac7b800c0654888f92eef584af0a65d948  core/hooks/dirigent_dienst.py
- fp:769bbc13a185dccf2b284b81659f54c7b4221a1b81f3b7ba3d78c0b23dee0e34  core/hooks/next_suggestion.py
- fp:4c424a08e3315e4c1f177ae2bce55d26425ded74660f778bc15556f1fe3c5442  core/hooks/post_bash.py
