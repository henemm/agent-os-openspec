# Adversary Dialog — issue-1521-zaehlregel
Spec: docs/specs/fast/issue-1521-zaehlregel.md
Datum: 2026-12-24 06:55

## Checkliste
- [x] **AC-1:** Given ein Rechner mit 6 Plätzen, 6 Sitzungen, davon 4 arbeitend / When das Cockpit die Zeile berechnet / Then Marke „<Name> 4/6 frei“, Sitzungen „4 arbeiten“, „2 ruhen“; gleich für iMac, MacBook Pro und Server.
- [x] **AC-2:** Given `hc ls --json` mit 6 gezählten Sitzungen, 5 davon `working`, eine mit `hc get`-Meldung „1 shell still running“ / When das Messskript auf dem Rechner zählt / Then Ausgabe `sitzungen=4 6 0` bzw. die richtigen Zahlen; ein Terminal mit `/` in der Adresse, ein `finished` und eine Shell zählen nicht.
- [x] **AC-3:** Given `hc get` scheitert für eine `working`-Sitzung oder hat kein `msg` / When gezählt wird / Then zählt sie als arbeitend.
- [x] **AC-4:** Given kein `hc` auf dem Rechner oder `hc ls` scheitert / When gemessen wird / Then fehlt die Zeile `sitzungen=`, Druck, Load und Kerne bleiben gültig, und das Cockpit zählt aus dem Fenster (mit derselben „still running“-Regel).
- [x] **AC-5:** Given 6 von 6 Plätzen mit arbeitenden Sitzungen und 2 ruhenden / When das Cockpit die Zeile berechnet / Then Zustand „voll“, Hinweis „2 ruhen zusätzlich“.
- [x] **AC-6:** Given Speicher kritisch oder Load >= Kerne / When das Cockpit die Zeile berechnet / Then „ausgelastet“ wie bisher, unabhängig von der Zählung.

## Dialog

### Runde 1
**Adversary:** Messskript in sh und dash mit nachgebautem hc geprüft (AC-2 bis AC-4): 16 Randfall-Terminals ergeben `sitzungen=6 10 1`; „still running“ nur am Ende zählt als ruhend; hc get ohne status/msg/Exit 1 zählt arbeitend; ohne hc/python3 oder bei kaputtem JSON fehlt die Zeile, die übrige Messung bleibt gültig. 59 Tests grün.
Code reference: core/hooks/dirigent_messung.py:27
Befund F001 (LOW): hc get je Sitzung nacheinander mit timeout=8 kann bei vielen hängenden Aufrufen MESS_TIMEOUT_S=30 überschreiten; Code reference: core/hooks/dirigent_messung.py:15
Befund F002 (LOW): Zählskript braucht Python >= 3.7, sonst fällt die Zählung still aus; nach AC-4 zulässig.
**Implementierer:** F001/F002 bewusst nicht behoben (LOW, Fallback nach AC-4 greift, Spec-Umfang).

### Runde 2
**Adversary:** Cockpit über node: AC-1 (4/6 frei, 4 arbeiten, 2 ruhen), AC-5 (voll, „2 ruhen zusätzlich“), AC-6 (Sperre → ausgelastet); ruht nie negativ (Math.max, _zaehlung verwirft Zeilen mit arbeitend+wartet > gesamt); Fenster-Rückfall mit „still running“ als ruhend; Reihenfolge, Marken und Messwerte unverändert.
Code reference: core/herdr-app/openspec-cockpit/auslastung.js:1
Code reference: core/hooks/dirigent_auslastung.py:1
**Implementierer:** keine Änderung nötig.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:856b5d9cfcb933aeaa89274b03e4a0ee3ff51217c366cd04d884fed751ed507c  core/herdr-app/openspec-cockpit/auslastung.js
- sha256:f51e2e106287802af164c04a9b8d98ba62cdee4b23736796538f99762f927d05  core/hooks/dirigent_auslastung.py
- sha256:56f4ccc7c8b064f755240e0f709f4f8d33c583f5af7414d8058f089d14a7e44a  core/hooks/dirigent_messung.py

## Prüfbasis

- base: fba860e24781fd723d2b668e2d1d222195e7e7da
- blob:288ea5c7f8bb2069eeadcd3392a5797b8b7e97fa  core/herdr-app/openspec-cockpit/auslastung.js
- blob:c3ce8ff8b14a849d09f2b6ef0baa74b1465b1303  core/hooks/dirigent_auslastung.py
- blob:b3d081af7b8bdf52cac0cd3088f99efc3222c521  core/hooks/dirigent_messung.py
- fp:ce202826f29e35f752ed9290fc895e59dab4fa83ecd7096b1dbbd5b8dd7c1d91  core/herdr-app/openspec-cockpit/auslastung.js
- fp:4954ae3278c3976deb18627761683b9a7f746a9964e1d6cfaa28bda3e3504add  core/hooks/dirigent_auslastung.py
- fp:d62572043318c6778d884bc4be7eba41a292681550741bf03580b64a3a96f539  core/hooks/dirigent_messung.py
