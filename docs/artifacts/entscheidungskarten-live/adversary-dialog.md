# Adversary Dialog — entscheidungskarten-live
Spec: docs/specs/fast/entscheidungskarten-live-1502.md
Datum: 2026-12-23 10:02

## Checkliste
- [x] **AC-1:** Given eine Arbeitssitzung wartet mit `turn` 7 und der Leitstand legt mit `--fuer` dieser Sitzung ab / When das Cockpit liest / Then steht die Karte unter „Mit dir zu klären“ und im Stapel.
- [x] **AC-2:** Given eine gebundene Karte steht / When der PO in der Arbeitssitzung antwortet (`turn` wird 8) / Then ist die Karte ohne Zutun eines Leitstands weg und die Eingabe des PO steht als Eintrag „PO“ im Verlauf des Themas (gleicher Rechner).
- [x] **AC-3:** Given eine gebundene Karte steht / When die Arbeitssitzung wieder arbeitet, beendet ist oder `hc get` scheitert / Then erscheint die Karte weder in der Übersicht noch im Stapel.
- [x] **AC-4:** Given die fragende Sitzung arbeitet beim Ablegen / When `ablegen --fuer` läuft / Then entsteht keine Wartestelle, STDERR nennt `WARNUNG=Sitzung … wartet nicht`, und das Cockpit zeigt keine Karte.
- [x] **AC-5:** Given eine eigene Frage des Leitstands (ohne `--fuer`) / When der Leitstand weiterarbeitet oder der PO nachfragt / Then bleibt die Karte stehen; endet der Leitstand oder verliert er `openspec.rolle=leitstand`, ist sie weg.
- [x] **AC-6:** Given eine offene Karte / When der PO im Cockpit „Ich wähle: <Titel>“ klickt / Then ist die Karte sofort weg, das Thema trägt `vorschlag: gewaehlt` mit der `id` der Möglichkeit, die Labels der Grundlage sind leer.
- [x] **AC-7:** Given eine offene Karte / When der PO „Keine davon“ klickt / Then geht `[Thema <k>] Keine davon` an den Leitstand, die Karte ist sofort weg und das Thema trägt `vorschlag: verworfen`; ein neues `ablegen` zum Thema zeigt wieder eine Karte.
- [x] **AC-8:** Given ein offenes Thema / When der Leitstand `entscheidung.py verwerfen <k> --grund "…"` aufruft / Then ist die Karte weg, der Verlauf hat „Vorschlag verworfen: …“, das Thema bleibt im Archiv offen; ohne Grund oder bei unbekanntem Thema `FEHLER=` und Exit 1.
- [x] **AC-9:** Given eine Eingabe mit Marke, die keine Wahl und kein „Keine davon“ ist (Nachfragen, „Ich wähle:“ mit unbekanntem Titel) / When der Hook sie verarbeitet / Then bleibt der Vorschlag offen und die Karte stehen.
- [x] **AC-10:** Given ein offenes Thema älter als 4 Stunden, dessen Grundlage noch wartet / When der Leitstand-Hook läuft und das Cockpit liest / Then gibt es keine 4-Stunden-Meldung, keine „selbst schliessen“-Meldung und die Karte bleibt sichtbar; `geprueft <k>` gibt `GEPRUEFT=<k>` aus und ändert nichts.
- [x] **AC-11:** Given ein Thema eines fremden Projekts liegt im Themenordner / When der Leitstand-Hook eines anderen Projekts läuft / Then meldet und ändert er dieses Thema nicht; Freigabe-Beleg und Ticketabgleich wirken nur für Themen des eigenen Projekts.
- [x] **AC-12:** Given ein vor dieser Änderung abgelegtes offenes Thema ohne `wartestelle` und ohne `leitstand` / When das Cockpit liest / Then erscheint keine Karte (im Zweifel weg).
- [x] **AC-13:** Given `schliessen --wahl b` bzw. ein Thema mit `gewaehlt: b` und `schliessen` ohne `--wahl` / When der Leitstand schließt / Then trägt das entschiedene Thema `wahl: b`; „Für dich entschieden“ zeigt „<Thema>: <Titel von b>“ mit dem Satz klein darunter, ohne `wahl` das Thema als Titel; `--wahl` mit unbekannter id gibt `FEHLER=`.

## Dialog

### Runde 1
**Adversary:**
**Implementierer:**

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

### Runde 1
Verdict: VERIFIED (Befunde: F001 LOW spec_violation/Klarstellung — Spec 3 „Terminal `leitstand`“ meint das Feld `leitstand` = HC_TERMINAL_ID; Code liest `hc get <Feld leitstand>`, passend zu Spec 1; keine Codeänderung nötig).
Beweise: 95 Tests grün (test_entscheidungskarten_live_1502, test_cockpit_karten_live_1502); wartetAufPO mit node für alle Randfälle geprüft.
Code reference: core/herdr-app/openspec-cockpit/themen.js:26
Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:1
Code reference: core/herdr-app/openspec-cockpit/thema.js:1
Code reference: core/herdr-app/openspec-cockpit/main.js:39
Code reference: core/hooks/herdr_needs_you.py:276
Code reference: core/hooks/leitstand_warten.py:1
Code reference: scripts/entscheidung.py:280

### Runde 2
Verdict: VERIFIED. Echter Hook und echtes entscheidung.py mit Fake-hc/gh: Rechner-Teil (AC-2), FREMD/leer, derselbe Turn nur ein Eintrag, `schliessen --wahl unbekannt` ohne Wirkung und ohne Ticket-Kommentar, altes Thema ohne `vorschlag`, Bestandstest-Anpassungen ohne verlorene Abdeckung. 55 Proben grün.
Code reference: core/hooks/herdr_needs_you.py:276
Code reference: core/hooks/leitstand_warten.py:1

## Ergebnis
VERDICT: VERIFIED — AC-1 bis AC-13 belegt.

## Geprüfte Dateien

- sha256:e7f4c79c68615899487486c66d77cbb4d4a79fce67754be0dbfe8d4c18baf911  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:779c27b65cbece25422dea9776d6689881cda035e4ba6a83d225545e080708f9  core/herdr-app/openspec-cockpit/main.js
- sha256:8a0e09f0cbfa5f71f9c4793759b79d34a7fbf3984ada1f9f7c07019f54aa4a0f  core/herdr-app/openspec-cockpit/thema.js
- sha256:3b5bc94815fe24e885e02529cbee25e3f714928c29a79758b965382e348410f7  core/herdr-app/openspec-cockpit/themen.js
- sha256:024969a995433000a20bc63e9359e5fc3643633bde9525f0ec7998e9c8698b45  core/hooks/herdr_needs_you.py
- sha256:18d1fd947afd616bb1d778baebf20fba3e137c7d656f12aef28a4d23647eff31  core/hooks/leitstand_warten.py
- sha256:11d49d2b431ab7a37c6ee84af0ec5cf09ff5543d7a4766b1d0afb96ea47d2e95  scripts/entscheidung.py

## Prüfbasis

- base: 911a3707eef35eeccad674889799c1be9d09f507
- blob:c2390dc2334c952e44750e1efe530fa96a843686  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:04475bdba01a851c8b0a4ab5e87d167b76e3d3b9  core/herdr-app/openspec-cockpit/main.js
- blob:02b665451ef7044d401069ec94283a4be3324f10  core/herdr-app/openspec-cockpit/thema.js
- blob:e8434880b1f7d1dd51b7e9141fde70d5c076e9c2  core/herdr-app/openspec-cockpit/themen.js
- blob:13d061aede48761d36f9967314348957d02327f2  core/hooks/herdr_needs_you.py
- blob:f5f4c9ce3a9cdf3c6cfd367ee7dbc45de17bce09  core/hooks/leitstand_warten.py
- blob:4aaa3df82c3b18b9624491fb4ccb404d893a0790  scripts/entscheidung.py
- fp:e17aa19911eeb8190c3083cdabb1467fa1c377ee80ba2574a2c9df268082ddf9  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:3580581d99e24977adc5e1794e7b76028ebb4cdaba1edd87df618c39b0004ba9  core/herdr-app/openspec-cockpit/main.js
- fp:98368cb4b211eebfd55381e6279bcad4a87be7e26bc7e2336830573d41bc6f6a  core/herdr-app/openspec-cockpit/thema.js
- fp:3fbbcd802a426593842df01d8b45d9329b73a736c8ea6539425c979a3e74ec19  core/herdr-app/openspec-cockpit/themen.js
- fp:fc9c133fb08129175912547a4f03a0c498a8dff9d219ab0b5661cb508638e7c7  core/hooks/herdr_needs_you.py
- fp:239fcbfee87afcd718dce2120a1d1147ec6142ed59d75d2541cee37681463105  core/hooks/leitstand_warten.py
- fp:342774af889d53f419ed129475f7deea849c556a9cebe12938a61801811b9637  scripts/entscheidung.py

## Geprüfte Dateien

- sha256:e7f4c79c68615899487486c66d77cbb4d4a79fce67754be0dbfe8d4c18baf911  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:779c27b65cbece25422dea9776d6689881cda035e4ba6a83d225545e080708f9  core/herdr-app/openspec-cockpit/main.js
- sha256:8a0e09f0cbfa5f71f9c4793759b79d34a7fbf3984ada1f9f7c07019f54aa4a0f  core/herdr-app/openspec-cockpit/thema.js
- sha256:3b5bc94815fe24e885e02529cbee25e3f714928c29a79758b965382e348410f7  core/herdr-app/openspec-cockpit/themen.js
- sha256:024969a995433000a20bc63e9359e5fc3643633bde9525f0ec7998e9c8698b45  core/hooks/herdr_needs_you.py
- sha256:18d1fd947afd616bb1d778baebf20fba3e137c7d656f12aef28a4d23647eff31  core/hooks/leitstand_warten.py
- sha256:11d49d2b431ab7a37c6ee84af0ec5cf09ff5543d7a4766b1d0afb96ea47d2e95  scripts/entscheidung.py

## Prüfbasis

- base: 911a3707eef35eeccad674889799c1be9d09f507
- blob:c2390dc2334c952e44750e1efe530fa96a843686  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:04475bdba01a851c8b0a4ab5e87d167b76e3d3b9  core/herdr-app/openspec-cockpit/main.js
- blob:02b665451ef7044d401069ec94283a4be3324f10  core/herdr-app/openspec-cockpit/thema.js
- blob:e8434880b1f7d1dd51b7e9141fde70d5c076e9c2  core/herdr-app/openspec-cockpit/themen.js
- blob:13d061aede48761d36f9967314348957d02327f2  core/hooks/herdr_needs_you.py
- blob:f5f4c9ce3a9cdf3c6cfd367ee7dbc45de17bce09  core/hooks/leitstand_warten.py
- blob:4aaa3df82c3b18b9624491fb4ccb404d893a0790  scripts/entscheidung.py
- fp:e17aa19911eeb8190c3083cdabb1467fa1c377ee80ba2574a2c9df268082ddf9  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:3580581d99e24977adc5e1794e7b76028ebb4cdaba1edd87df618c39b0004ba9  core/herdr-app/openspec-cockpit/main.js
- fp:98368cb4b211eebfd55381e6279bcad4a87be7e26bc7e2336830573d41bc6f6a  core/herdr-app/openspec-cockpit/thema.js
- fp:3fbbcd802a426593842df01d8b45d9329b73a736c8ea6539425c979a3e74ec19  core/herdr-app/openspec-cockpit/themen.js
- fp:fc9c133fb08129175912547a4f03a0c498a8dff9d219ab0b5661cb508638e7c7  core/hooks/herdr_needs_you.py
- fp:239fcbfee87afcd718dce2120a1d1147ec6142ed59d75d2541cee37681463105  core/hooks/leitstand_warten.py
- fp:342774af889d53f419ed129475f7deea849c556a9cebe12938a61801811b9637  scripts/entscheidung.py
