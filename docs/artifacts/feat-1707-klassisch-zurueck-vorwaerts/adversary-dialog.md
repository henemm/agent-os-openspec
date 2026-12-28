# Adversary Dialog — feat-1707-klassisch-zurueck-vorwaerts
Spec: docs/specs/fast/feat-1707-klassisch-zurueck-vorwaerts.md
Datum: 2026-12-28 08:21

## Checkliste
- [x] **AC-1:** Given die Ansicht „Klassisch“ / When die Kopfzeile gezeichnet wird / Then fehlt dort „Suchen oder starten“, und es bleibt nur die eingebaute Suche; in Cockpit und Backlog steht unser Suchfeld weiterhin. — Beleg: Confirmation AC-1: CONFIRMED
- [x] **AC-2:** Given eine beliebige Ansicht / When die Kopfzeile gezeichnet wird / Then erscheint der Text „Ein Klick links führt zurück“ nirgends mehr. — Beleg: Confirmation AC-2: CONFIRMED
- [x] **AC-3:** Given Sitzung A und danach B wurden in „Klassisch“ gezeigt (auch per Sprung aus Cockpit oder Backlog) / When der PO ← klickt oder ⌘Ö drückt / Then wird A gezeigt, und → oder ⌘Ä zeigt wieder B. — Beleg: Confirmation AC-3: CONFIRMED
- [x] **AC-4:** Given der PO ist von B zu A zurückgegangen / When er danach Sitzung C wählt / Then entfällt der Vorwärts-Teil, und ← führt von C zu A; dieselbe Sitzung direkt hintereinander zählt nur einmal. — Beleg: Confirmation AC-4: CONFIRMED
- [x] **AC-5:** Given eine Sitzung im Verlauf wurde geschlossen / When der PO zurück- oder vorgeht / Then wird sie übersprungen und die nächste noch laufende Sitzung in dieser Richtung gezeigt. — Beleg: Confirmation AC-5: CONFIRMED
- [x] **AC-6:** Given in eine Richtung gibt es keine Sitzung / When die Pfeile gezeichnet werden / Then ist dieser Pfeil ausgegraut und wirkungslos; mit Ziel nennt der Tooltip es („Zurück zu #118 Versandkosten (⌘Ö)“). — Beleg: Confirmation AC-6: CONFIRMED
- [x] **AC-7:** Given die rechte Leiste ist offen / When eine Sitzung gezeigt wird / Then hat die Leiste keine Pfeile und kein gelbes Band und zeigt immer das Ticket der gezeigten Sitzung. — Beleg: Confirmation AC-7: CONFIRMED
- [x] **AC-8:** Given ein eingerichteter Leitstand mit bisheriger oder eigener Tastenbelegung / When erneut eingerichtet wird / Then kommen ⌘Ö und ⌘Ä dazu, sofern sie frei sind, eigene Belegungen bleiben unverändert, und „entfernen“ nimmt nur unsere Einträge heraus. — Beleg: Confirmation AC-8: CONFIRMED
- [ ] **AC-9 (nachgelagert):** Given die veröffentlichte Version ist auf MacBook Pro und iMac eingespielt / When dort in „Klassisch“ Bildbeleg und Tastenprüfung laufen / Then sind Pfeile, eine Suche und die Leiste ohne Pfeile zu sehen und die App nimmt ⌘Ö und ⌘Ä an. (nachgelagert) — NACHGELAGERT

## Dialog

### Runde 1
**Adversary:** Beweise je AC-1 bis AC-8. Gesamtlauf?

**Implementierer:** `qa_gate.py --run --timeout 2400`: 9041 passed, 11 skipped, 0 failed (744 s). Seitdem nur Spec-Label AC-9 und Briefing geändert, Code unverändert.

Confirmation AC-1: CONFIRMED. `lw-suche` nur bei `!klassisch`; test_ac1_suchfeld_nur_ausserhalb_von_klassisch (Cockpit und Backlog rufen app.palette).
Code reference: core/herdr-app/openspec-cockpit/main.js:1492
Confirmation AC-2: CONFIRMED. Hinweistext entfernt, nur noch Abstandhalter; grep über core und docs ohne Treffer; test_ac2_hinweistext_nirgends für alle drei Ansichten.
Code reference: core/herdr-app/openspec-cockpit/main.js:1490
Confirmation AC-3: CONFIRMED. befehl("zurueck"/"vor") und Knöpfe springen per pane.focus; test_ac3_* (Knopf, Taste, träger Fokus, Sprung aus Cockpit und Backlog).
Code reference: core/herdr-app/openspec-cockpit/main.js:194
Code reference: core/herdr-app/openspec-cockpit/main.js:226
Confirmation AC-4: CONFIRMED. verlaufErfassen schneidet hinter pos ab und zählt direkt Doppelte einmal; test_ac4_*.
Code reference: core/herdr-app/openspec-cockpit/issue.js:229
Confirmation AC-5: CONFIRMED. verlaufZiel überspringt nicht lebende (Zustand oder Fenster fehlt) und die aktuelle; test_ac5_*. Eigene Probe: aktuelle Sitzung geschlossen, Fokus null, danach A: Verlauf A,B,C,A, zurück führt zu B.
Code reference: core/herdr-app/openspec-cockpit/issue.js:235
Confirmation AC-6: CONFIRMED. Ohne Ziel opacity 0.4 und kein on_click; Tooltip mit Ziel und Kürzel; Zeichen < und > laut Klarstellung; test_ac6_*.
Code reference: core/herdr-app/openspec-cockpit/main.js:1472
Code reference: core/herdr-app/openspec-cockpit/sitzung.js:38
Confirmation AC-7: CONFIRMED. ticketZiel kennt nur noch die gewählte Sitzung; Pfeile, Tastengriff, Band entfernt; grep nach blaettern/ticketBand/this.hv in openspec-cockpit ohne Treffer; test_ac7_leiste_ohne_pfeile_folgt_immer_der_sitzung.
Code reference: core/herdr-app/openspec-cockpit/main.js:336
Code reference: core/herdr-app/openspec-cockpit/main.js:837
Confirmation AC-8: CONFIRMED. test_ac8_* (neu, bisherig, eigen, belegt, global belegt). Eigene Probe: vertauschte Belegung bleibt, fehlende oder kaputte keys.json bleibt unberührt, String-Abschnitt bleibt.
Code reference: scripts/herdr_app_cockpit.py:66

### Runde 2
**Adversary:** Runde 1 ging glatt durch, also gezielt brechen: Vorschau im Fokus, langsames pane.focus, sehr schnelle Wechsel, "Was darf sich nicht ändern", geänderte Alttests.

**Implementierer:** Eigene node-Proben mit der App-Attrappe (40 passed inkl. Proben) und Diff der Alttests.

Finding F001: LOW, edge_case, Spec-Klarstellung nötig. Verlauf A,B; eine Vorschau D ohne Fenster hat den Fokus; ⌘Ö springt nach A und nicht nach B, der zuletzt gezeigten Sitzung mit Fenster (Probe: spruenge = [pA]). Grund: die Suche beginnt bei pos-1, auch wenn die aktuelle Anzeige nicht der Eintrag an pos ist. B bleibt über > erreichbar. Frage: soll "zurück" aus einer Vorschau zu B führen?
Code reference: core/herdr-app/openspec-cockpit/issue.js:236
Finding F002: LOW, edge_case. Meldet die App den Fokus nach pane.focus erst nach mehr als 400 ms (SPRUNG_FRIST), wird die alte Sitzung als neue Wahl erfasst und der Vorwärts-Teil verworfen (Probe: nach zurück aus A,C,A,C entsteht A,C,A,C,A). Ob die echte App so langsam ist, zeigt erst AC-9.
Code reference: core/herdr-app/openspec-cockpit/main.js:204
Finding F003: LOW, edge_case. Erfasst wird im 500-ms-Takt; eine Sitzung, die kürzer gezeigt wird (zweimal schnell ⌘]), fehlt im Verlauf, obwohl die Spec "jeden Wechsel" nennt. Der Wechsel unmittelbar vor ⌘Ö zählt (springen ruft verlaufPruefen; test_ac3_zurueck_gleich_nach_dem_wechsel).
Code reference: core/herdr-app/openspec-cockpit/main.js:202

Was darf sich nicht ändern:
- Umschalter: Lage und Kürzel unverändert, die Knöpfe stehen dahinter (test_knoepfe_neben_dem_umschalter_nur_in_klassisch). "Ticket zeigen" bleibt rechts vom Abstandhalter, "Ausblenden" bleibt; Ticketwahl (ticketWahl/sitzungsTicket) unverändert.
- Cockpit und Backlog: keine Knöpfe, Suchfeld da; geänderte Alttests betreffen nur die entfallenen Pfeile, das Band, den Parameter aelter und die zwei neuen Tasten.
- ⌘Ö/⌘Ä in Cockpit und Backlog ohne Wirkung: test_tasten_wirken_nur_in_klassisch; buehne, leiste, ticket reagieren nicht.
Code reference: core/herdr-app/openspec-cockpit/main.js:227
Code reference: core/herdr-app/openspec-cockpit/main.js:1489

AC-9 ist nachgelagert (Mac-App) und nicht geprüft: ob die App cmd-ö/cmd-ä annimmt, ist hier nicht belegbar.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

AC-1 bis AC-8 und "Was darf sich nicht ändern" belegt; 9041 passed, 0 failed, 11 übersprungen. Drei Randfälle LOW (F001 Vorschau, F002 langsamer Fokus, F003 500-ms-Takt), keiner blockiert. AC-9 offen (nachgelagert).

## Geprüfte Dateien

- sha256:27dbc22f3fba41acaf708ceb867dbefd8d6555c3c64607dab633a7a37f0a8048  core/herdr-app/openspec-cockpit/issue.js
- sha256:ce10fd0d0134c80b91ff3b4b2e9a28b0f912426ca5f52991c100796f3484a07d  core/herdr-app/openspec-cockpit/main.js
- sha256:26641442e0d97299542a1124f852e7d7683c7d9ab553a56d774fbb44086c515e  core/herdr-app/openspec-cockpit/sitzung.js
- sha256:f24ee94c6be7e5a3d5f33937a75f4b17a2779a1e874389b1a4aa33a83f60579d  scripts/herdr_app_cockpit.py

## Prüfbasis

- base: 9fe152fb561142f9779e5e5f5850c13472106ca7
- blob:fd2c7a2db5851a056063b461844cc7b9da191322  core/herdr-app/openspec-cockpit/issue.js
- blob:cc7285bc0a84c64755e5a683202ca3afe354ccd8  core/herdr-app/openspec-cockpit/main.js
- blob:6702885c2403ef05d2b70d5694e207eb37af53a8  core/herdr-app/openspec-cockpit/sitzung.js
- blob:c42641421f2159e169c8424d978889549efcea48  scripts/herdr_app_cockpit.py
- fp:2ee810e006748bcb0ea08e16f8f69c25fd04534e7d1d235fe28e5127719254f3  core/herdr-app/openspec-cockpit/issue.js
- fp:a78efd444230956a15d9abfb7a55eb5630513619472a021684c9877ec03d7833  core/herdr-app/openspec-cockpit/main.js
- fp:a25b6ab083f53b0eed1ef8fc63eabde72b480682e9003142d39757fce4e8f5d8  core/herdr-app/openspec-cockpit/sitzung.js
- fp:6ed088d17df5219cc4bd93fd0cf305b9ff5c8cd4d11131dd0c7761dc11cf97f8  scripts/herdr_app_cockpit.py
