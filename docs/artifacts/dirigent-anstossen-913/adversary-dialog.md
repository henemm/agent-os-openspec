# Adversary Dialog — dirigent-anstossen-913
Spec: docs/specs/fast/dirigent-anstossen-913.md
Datum: 2026-12-14 18:58

## Checkliste
- [x] **AC-1:** Given eine Sitzung steht (idle/done) mit `next` = `/40-tdd-red #5`, ohne `wartet`-Token, seit ≥ 5 min / When `plan` läuft / Then enthält der Plan genau eine Aktion `anstossen` mit `befehl` `/40-tdd-red #5`, Pane und Rechner.
- [x] **AC-2:** Given dieselbe Sitzung steht erst seit < 5 min / When `plan` läuft / Then gibt es keine Aktion `anstossen`.
- [x] **AC-3:** Given die Sitzung trägt ein `wartet`-Token oder ist `blocked` oder hat kein `next` mit `/` / When `plan` läuft / Then gibt es nie `anstossen`.
- [x] **AC-4:** Given der Dienst hat die Sitzung mit diesem `next` angestoßen, seitdem < 5 min / When der nächste Lauf kommt / Then wird nicht erneut angestoßen (genau einmal).
- [x] **AC-5:** Given angestoßen, `next` unverändert, Sitzung steht weiter, ≥ 5 min seit dem Anstoß / When `plan` läuft / Then liefert er `melden_haenger` (Störung, Fragesitzung nach #897), nie einen zweiten `anstossen`.
- [x] **AC-6:** Given `anstossen` im Plan / When `_ausfuehren` läuft / Then wird `agent prompt <pane> <befehl>` (mit `--machine` für fremde Rechner) ausgeführt, `{next, ts}` in `zustand.json` vermerkt und eine Protokollzeile geschrieben; scheitert der Aufruf, steht der Grund im Protokoll, kein Vermerk, der nächste Lauf versucht es erneut, Lauf-Exit 1.
- [x] **AC-7:** Given `anstossen` ist eine klare Art / When Störungen behandelt werden / Then startet es nie eine Fragesitzung.
- [x] **AC-8:** Given ein Workflow hat `waiting_on` / When `build_report` läuft / Then ist Token `wartet` gesetzt (leer ohne `waiting_on`) und `parse_agents` gibt `next` und `wartet` weiter.

## Dialog

### Runde 1
**Adversary:** Testlauf pytest -n 4 (913 + dirigent* + herdr* + spur_591): 159 passed, 7 skipped (Altbestand). Randfaelle per Skript gegen plan(): Zeitgrenze exakt 300 s -> anstossen; 299,9 s -> nichts; next ohne '/' -> nichts; wartet-Token -> nichts; blocked -> nur melden_wartet; agent_status working -> nichts.
**Implementierer:** keine Einwaende.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:118
  Evidence: _anstoss_aktion liefert anstossen mit befehl=next bei steht_seit>=300 s (Skript belegt).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent.py:131
  Evidence: 299,9 s liefert keine Aktion.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:108
  Evidence: stehend() verlangt idle/done und next mit '/'; wartet-Token und blocked liefern nie anstossen.
  Status: CONFIRMED

### Runde 2
**Adversary:** Anstoss-Vermerk: ts 200 s alt -> keine Aktion (genau einmal); 300 s alt -> melden_haenger, nie zweiter anstossen; Vermerk mit anderem next -> neuer anstossen (Verfall in _anstoss_verfall). Altes 3-Felder-Statusformat: frueher[4] nur bei len>4, sonst jetzt, kein Absturz. prompt_pane wirft nie (try/except), _ausfuehren faengt zusaetzlich; Rueckgabe (ok, art!='anstossen') -> Fehler setzt Exit 1 ohne starten/schliessen zu stoeren; kein Vermerk bei Fehler. starten/schliessen-Zweige unveraendert. KLARE_ARTEN enthaelt anstossen. build_report setzt wartet aus waiting_on (leer sonst), parse_agents reicht next/wartet weiter, Token in TOKEN_NAMES.
**Implementierer:** keine Einwaende.

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:123
  Evidence: Vermerk mit gleichem next und <300 s -> None.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent.py:125
  Evidence: >=300 s seit Anstoss -> melden_haenger, nie zweiter anstossen.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_dienst.py:291
  Evidence: _anstossen -> herdr_bridge.prompt_pane (--machine bei fremdem Rechner), Vermerk nur bei Erfolg, _ausfuehren loggt und liefert ok=False bei Fehler.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_stoerung.py:18
  Evidence: anstossen in KLARE_ARTEN.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/herdr_bridge.py:285
  Evidence: wartet-Token aus waiting_on; Weitergabe in parse_agents.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/lage_uebersicht.py:189
  Evidence: next und wartet werden aus tokens weitergereicht.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:67cec546a381875c96b0c9939b5b66288a91b4ce20bb0930476e1967dd43e956  core/hooks/dirigent.py
- sha256:e3e570ab984b8b63a6bc87247c9200496de1400d0ead827b44dcbdbeab3d11df  core/hooks/dirigent_dienst.py
- sha256:093f42c8e1bb99f5c9a25ebc26a438772f6c63ea5c3025c5feb0da4def8a026b  core/hooks/dirigent_stoerung.py
- sha256:de3c3cc118376eb4c6fe2654389f2102c98c21a79496c09601327416f16f3548  core/hooks/herdr_bridge.py
- sha256:de1837a431c2a48c73b1e758c9bb05f3f2a978bc602b105a89f1fac7f390dee0  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 03b131dc3dff36101611d3872edd429898e39d7f
- blob:77dbb6e3017de21292b3daad8cf6d1943c355525  core/hooks/dirigent.py
- blob:19b3a16e75a7368a896904af6750c9874f962a01  core/hooks/dirigent_dienst.py
- blob:298f66840aac99924a9b14746f1d0d2523077e15  core/hooks/dirigent_stoerung.py
- blob:ecaf1523e97b8f49cff36121e71be9ccee0891ff  core/hooks/herdr_bridge.py
- blob:8215ef4bfe1d909a96e2725ac2edfb5e2c4dd4a6  core/hooks/lage_uebersicht.py
- fp:6d18a15d27f3141f678cf40d66ea2e95b11270d7ca2b3a0757d5920cdb85070e  core/hooks/dirigent.py
- fp:c6e854102c1dd4b4004a8e5f1ac2a3830fcaf1aa249f4d334002d17066c1ee31  core/hooks/dirigent_dienst.py
- fp:25e6ed1ec4370d807c1283fc8a0afdd2275865a7b568887c11772c051427c5f0  core/hooks/dirigent_stoerung.py
- fp:9f63ed37d6758099b116802091bd24dc782a30610c887d28de7f68e504945614  core/hooks/herdr_bridge.py
- fp:791cc3b0212890c1d746fb31cf3daca1e1d6cc543f04ba4afa391308cce5ae5c  core/hooks/lage_uebersicht.py

## Geprüfte Dateien

- sha256:67cec546a381875c96b0c9939b5b66288a91b4ce20bb0930476e1967dd43e956  core/hooks/dirigent.py
- sha256:e3e570ab984b8b63a6bc87247c9200496de1400d0ead827b44dcbdbeab3d11df  core/hooks/dirigent_dienst.py
- sha256:093f42c8e1bb99f5c9a25ebc26a438772f6c63ea5c3025c5feb0da4def8a026b  core/hooks/dirigent_stoerung.py
- sha256:de3c3cc118376eb4c6fe2654389f2102c98c21a79496c09601327416f16f3548  core/hooks/herdr_bridge.py
- sha256:de1837a431c2a48c73b1e758c9bb05f3f2a978bc602b105a89f1fac7f390dee0  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 03b131dc3dff36101611d3872edd429898e39d7f
- blob:77dbb6e3017de21292b3daad8cf6d1943c355525  core/hooks/dirigent.py
- blob:19b3a16e75a7368a896904af6750c9874f962a01  core/hooks/dirigent_dienst.py
- blob:298f66840aac99924a9b14746f1d0d2523077e15  core/hooks/dirigent_stoerung.py
- blob:ecaf1523e97b8f49cff36121e71be9ccee0891ff  core/hooks/herdr_bridge.py
- blob:8215ef4bfe1d909a96e2725ac2edfb5e2c4dd4a6  core/hooks/lage_uebersicht.py
- fp:6d18a15d27f3141f678cf40d66ea2e95b11270d7ca2b3a0757d5920cdb85070e  core/hooks/dirigent.py
- fp:c6e854102c1dd4b4004a8e5f1ac2a3830fcaf1aa249f4d334002d17066c1ee31  core/hooks/dirigent_dienst.py
- fp:25e6ed1ec4370d807c1283fc8a0afdd2275865a7b568887c11772c051427c5f0  core/hooks/dirigent_stoerung.py
- fp:9f63ed37d6758099b116802091bd24dc782a30610c887d28de7f68e504945614  core/hooks/herdr_bridge.py
- fp:791cc3b0212890c1d746fb31cf3daca1e1d6cc543f04ba4afa391308cce5ae5c  core/hooks/lage_uebersicht.py
