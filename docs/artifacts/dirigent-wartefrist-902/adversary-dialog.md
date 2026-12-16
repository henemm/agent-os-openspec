# Adversary Dialog — dirigent-wartefrist-902
Spec: docs/specs/fast/dirigent-wartefrist-902.md
Datum: 2026-12-16 07:58

## Checkliste
- [x] **AC-1:** Given ein aktiver Workflow / When `waiting "x" --bis <künftige ISO-Zeit>` läuft / Then stehen `waiting_on` und `waiting_until` mit Zeitzone im State; bei ungültiger oder vergangener Zeit Exit 1 und unveränderter State.
- [x] **AC-2:** Given eine Frist ist gesetzt / When `--clear`, `waiting` ohne `--bis` oder ein anderer Wartegrund folgt / Then ist Token `wartet_bis` leer.
- [x] **AC-3:** Given eine Sitzung mit `wartet_bis` in der Zukunft, länger als die doppelte Schwelle unverändert / When `plan` läuft / Then gibt es nur `melden_geplant`, zwei Läufe liefern denselben Eintrag.
- [x] **AC-4:** Given die Frist ist abgelaufen und die Sitzung steht / When `plan` und `_ausfuehren` laufen / Then wird genau einmal `wecken` gesendet und `{bis, ts}` vermerkt; ein Sendefehler wird protokolliert und im nächsten Lauf wiederholt.
- [x] **AC-5:** Given geweckt, seit mindestens 5 Minuten, Sitzung steht weiter mit derselben Frist / When `plan` läuft / Then liefert er `melden_haenger` und kein zweites `wecken`.
- [x] **AC-6:** Given die Frist ist vor Kurzem abgelaufen und die Sitzung arbeitet / When `plan` läuft / Then gibt es erst dann `melden_steht`, wenn die Schwelle seit Fristablauf überschritten ist.
- [x] **AC-7:** Given eine Sitzung ohne `wartet_bis` oder mit unlesbarem Wert / When `plan` läuft / Then verhält sie sich wie bisher.
- [x] **AC-8:** Given `melden_geplant` oder `wecken` im Plan / When Störungen und Wiederholungen geprüft werden / Then startet keine Fragesitzung und `melden_geplant` wird nie als Wiederholung gezählt.
- [x] **AC-9:** Given eine Sitzung mit aktivem Workflow / When der Fußzeilen-Hinweis erzeugt wird / Then erklärt er, dass geplantes Warten auf einen Termin mit `--bis <ISO-Zeit>` vermerkt wird.

## Dialog

### Runde 1
**Adversary:** Stand 954899db. Gezielt 451 passed, 7 skipped. AC-1 bis AC-5 und AC-7 bis AC-9 belegt durch die `test_ac*`-Tests.
- Echte Kette auf einem isolierten herdr 0.9.5 (eigener Server, keine echten Sitzungen): `waiting --bis` → Token → `parse_agents` → `_ist` → `plan` ergab `melden_geplant`, nach Fristablauf `wecken`.
- Erfolgreiches Senden nur mit Attrappen belegt; der Fehlerpfad trat echt auf, ohne `geweckt`-Vermerk.
- Befunde: F001 (HIGH, nach dem Wecken Fehlalarm `melden_haenger`; AC-6 widerlegt), F002 (LOW, Traceback bei Randjahren), F003 (LOW, `geweckt` wird nie entfernt), F004 (LOW, Stillstand-Ausnahme ungetestet). Verdict damals BROKEN.

**Implementierer:** F001, F002 und F004 in 2ae086cf behoben.

### Runde 2
**Adversary:** Stand 2ae086cf. Gezielt 458 passed, 7 skipped, 0 failed. Gesamt 5801 passed, 43 failed, 9 skipped; alle 43 in `test_evidence_gate_447.py` (`git` im gefilterten PATH nicht gefunden, identisch auf Basis 1bdf01cb), mit `git` im PATH grün.
- F001 behoben (Probe mit echtem `_ist`/`_seit`: nach `wecken` keine Meldung, Schwelle läuft neu an). F002 und F004 behoben. Alt-Einträge in `dirigent-seit.state` behalten `seit`.

Confirmation AC-1: CONFIRMED. `waiting_until={fuer,bis}` mit Zone; ungültig oder vergangen endet vor dem Schreiben.
Code reference: core/hooks/workflow.py:6262
Code reference: core/hooks/workflow.py:6225

Confirmation AC-2: CONFIRMED. Token leer ohne passenden Wartegrund.
Code reference: core/hooks/herdr_bridge.py:303
Code reference: core/hooks/lage_uebersicht.py:209

Confirmation AC-3: CONFIRMED. Vor der Frist nur `melden_geplant` ohne Minuten.
Code reference: core/hooks/dirigent.py:152

Confirmation AC-4: CONFIRMED. `geweckt` nur bei erfolgreichem Senden, sonst Wiederholung.
Code reference: core/hooks/dirigent_dienst.py:385

Confirmation AC-5: CONFIRMED. Ab 300 s `melden_haenger`, kein zweites `wecken`.
Code reference: core/hooks/dirigent.py:157

Confirmation AC-6: CONFIRMED. `max(seit, frist)` bei stehendem Vermerk; nach dem Aufheben beginnt die Uhr neu.
Code reference: core/hooks/dirigent.py:184
Code reference: core/hooks/dirigent.py:351

Confirmation AC-7: CONFIRMED. `plan` verhält sich ohne oder mit unlesbarer Frist wie bisher. Einschränkung in der Uhr davor: F005.
Code reference: core/hooks/dirigent.py:176

Confirmation AC-8: CONFIRMED. Beide Arten klar, `melden_geplant` nie gezählt.
Code reference: core/hooks/dirigent_stoerung.py:20
Code reference: core/hooks/dirigent_wiederholung.py:28

Confirmation AC-9: CONFIRMED. Hinweis nennt `--bis <ISO-Zeit>`.
Code reference: core/hooks/workflow.py:477

Confirmation Stillstand (Zusatz): CONFIRMED.
Code reference: core/hooks/dirigent_po.py:51

Finding F005 (MEDIUM, regression). Code reference: core/hooks/dirigent.py:350
`_seit` speichert je Issue, vergleicht jetzt auch den Vermerk. Zwei Sitzungen zum selben Issue mit verschiedenen Vermerken setzen der zuerst gelisteten die Uhr in jedem Lauf zurück; sie wird nie als Hänger gemeldet.

Finding F003 (LOW, edge_case). Code reference: core/hooks/dirigent_dienst.py:237
`geweckt` wird nie entfernt; für den Dienst ohne Wirkung.

**Implementierer:** F005 wird nach VERIFIED nicht mehr in diesem Workflow geändert (Adversary-Limit) und ist als #972 erfasst. F003 bleibt ohne Änderung (Spec verlangt kein Verfallen).

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

| Feld | Produktions-Schreibstellen | Bedingung davor | Test für diesen Weg |
|---|---|---|---|
| `waiting_until` | core/hooks/workflow.py:6262 | `waiting "…" --bis` mit gültiger, künftiger Zeit | `test_ac1_waiting_bis_speichert_frist_mit_zeitzone` |
| `wartet_bis` | core/hooks/herdr_bridge.py:303 | Herdr-Report der Sitzung, `fuer == waiting_on` | `test_ac2_build_report_token_wartet_bis`, `test_ac2_parse_agents_gibt_wartet_bis_weiter`, `test_ac2_ist_reicht_wartet_bis_durch` |
| `geweckt` | core/hooks/dirigent_dienst.py:385 | Plan liefert `wecken` und `prompt_pane` ist erfolgreich | `test_ac4_ac5_ac8_dienst_weckt_einmal` |
| Vermerk in `dirigent-seit.state` | core/hooks/dirigent.py:359 | jeder `_ist`-Lauf je sichtbarer Sitzung mit Issue | `test_f001_vermerk_aufgehoben_uhr_beginnt_neu`, `test_f001_alteintrag_ohne_vermerk_setzt_uhr_nicht_zurueck` |

## Verdict

VERDICT: VERIFIED

Die neun AC sind belegt, F001, F002 und F004 sind behoben. Offen und nicht blockierend: F005 (#972) und F003.
Checklist: 9/9.
Noch ausstehend laut Definition of Done: Echtlauf im Server-Protokoll.

## Geprüfte Dateien

- sha256:8c82eee7b9c8f4c945ea933cee6eb70b2b4aceb326b5b34e9df5da428ff64dfa  core/hooks/dirigent.py
- sha256:a53027423b58f53f530a8202e9e413b407e25142a832a243dbce5793550b3d1a  core/hooks/dirigent_dienst.py
- sha256:117818537be857193002a80caf1a83791b06d78bd86c3bfbdb9122c6136b703e  core/hooks/dirigent_po.py
- sha256:89043be365088333d6e35a5db3d528f150ea5ac139a0ee704031f3e0faf07112  core/hooks/dirigent_stoerung.py
- sha256:b54c2dcfeeb94ae430c54fc15a2998ccc941b045f93beb8dd7c691f7afdb9cbe  core/hooks/dirigent_wiederholung.py
- sha256:3df7f5a229855eee150ec30ceaece5070ab75640872d49632927d7e23d052c8c  core/hooks/herdr_bridge.py
- sha256:4370484cdef30981d75df7fe1bb1946fb290fed69debcf54bd02d28c1b3612fd  core/hooks/lage_uebersicht.py
- sha256:e746c2e451aa3ddb02d5088b437f1110008c92ce29f438efe72b63ff079753fe  core/hooks/workflow.py

## Prüfbasis

- base: 1bdf01cb3f043913aa736971e7a7f8e8fc0da4c2
- blob:ac67a8f9b21ead39958f6b02a2ea4ba597002842  core/hooks/dirigent.py
- blob:cf8dff5202fa020820a62a4dc77921824094a444  core/hooks/dirigent_dienst.py
- blob:4375691aa464953b952e459b8180f514b086489f  core/hooks/dirigent_po.py
- blob:1d89a886f6a1e155ac41d981f036e445f617cb98  core/hooks/dirigent_stoerung.py
- blob:2eec305965545c019dfceaf58e6ed0b09049dd14  core/hooks/dirigent_wiederholung.py
- blob:1a60c51da8a569cfb48ff0a3ecdcc659b6b9b43b  core/hooks/herdr_bridge.py
- blob:02ffbbcc5c69f26320e6bf49a2270076a9a34313  core/hooks/lage_uebersicht.py
- blob:e3119df3ca4a4157562ef743dd0a5d84ac88f049  core/hooks/workflow.py
- fp:7e446713d6e9f7f4428158fad4c8f228de6ff21aa93e566886a7b6322f63aa44  core/hooks/dirigent.py
- fp:304f65ece37cefc4d6e4d745ead4d8a506883710899d55b57aab04c177cef586  core/hooks/dirigent_dienst.py
- fp:bbaa94f4c14db0b5b62f9c018743e64d0630606aef172f28f73f0c43090f15db  core/hooks/dirigent_po.py
- fp:045c2d47139bf89a0821b9345cd917d52fd8fcf0c2af5f54760ac9d56ce43dd8  core/hooks/dirigent_stoerung.py
- fp:0c254b037ffc4075ea44af1ad329e707dd3c7cc3b4e7653b1a4ea90268b98022  core/hooks/dirigent_wiederholung.py
- fp:1bd34c345a5b9143d28780a58ac4f180fb2fc7f465600e601459c713d97dce59  core/hooks/herdr_bridge.py
- fp:7b67a89b84c886223076cbc2252408bae1b9c9029f39c831e159c478541a8fae  core/hooks/lage_uebersicht.py
- fp:423b313ab12cda965bc379646f64b3ada479f2950c8a592d45a7dd0c927c298c  core/hooks/workflow.py
