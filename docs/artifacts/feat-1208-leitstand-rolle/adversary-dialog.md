# Adversary Dialog — feat-1208-leitstand-rolle
Spec: docs/specs/fast/feat-1208-leitstand-rolle.md
Datum: 2026-12-18 14:50

## Checkliste
- [x] **AC-1:** Given `rechner.json` mit iMac (nicht mobil, Ordner für `agent-os-openspec`) und MacBook Air (mobil) / When die Projektliste gebildet wird / Then enthält sie jedes Projekt genau einmal, alphabetisch, und als Ort für `agent-os-openspec` den iMac mit dessen Ordner; ein Projekt nur auf mobilen Rechnern erscheint nicht (kein Ort).
- [x] **AC-2:** Given kein Bereich `Leitstand agent-os-openspec` / When der PO in der Befehlssuche „Neuer Leitstand“ wählt und das Projekt anklickt / Then startet genau ein neuer Bereich `Leitstand agent-os-openspec` auf dem iMac im Projektordner mit `claude --agents … --agent leitstand`.
- [x] **AC-3:** Given ein Bereich `Leitstand agent-os-openspec` läuft schon / When derselbe Start erneut ausgelöst wird / Then entsteht kein zweiter Bereich; die App springt zum vorhandenen (`space.select`).
- [x] **AC-4:** Given eine laufende Leitstand-Sitzung / When sie eine Datei mit Write oder Edit anlegen bzw. ändern soll / Then steht ihr das Werkzeug nicht zur Verfügung und die Datei bleibt unverändert (Beleg aus einem echten Lauf mit der erzeugten Agent-JSON).
- [x] **AC-5:** Given das Installationsskript lief / When `hc templates` aufgerufen wird / Then ist die Vorlage `leitstand` gelistet, und ihr `command` startet dieselbe Rolle wie der Knopf (gleiche Agent-JSON aus `core/agents/leitstand.md`).
- [x] **AC-6:** Given die Rollenbeschreibung `core/agents/leitstand.md` / When sie gelesen wird / Then nennt sie Ortsregel, Labels `openspec.rolle=leitstand` und `openspec.projekt=<repo>`, das Verbot von Freigabewörtern und Datei-Änderungen, und ihre Werkzeugliste enthält weder Edit noch Write noch NotebookEdit.
- [x] **AC-7:** Given #1207 ist ausgeliefert / When der PO auf „+“ neben „Projekte“ klickt / Then öffnet sich dieselbe Projektauswahl wie in AC-2 und es gelten AC-2 und AC-3.
- [x] **AC-8:** Given `rechner.json` fehlt oder ist unlesbar / When die Projektauswahl geöffnet wird / Then zeigt sie einen Hinweis in Alltagssprache statt einer leeren Liste und startet nichts.

## Dialog

### Runde 1
**Adversary:** Suite: 119 passed, 1 skipped (Skip = leerer Parametersatz in test_agents_omit_claude_md_831.py:145, nicht aus #1208). Node-Probe: doppelte Projekte (iMac+Air+Z mit gleichem Repo), mobile Rechner, ordner=null, Eintrag null/Array, Ordner nur Leerzeichen, `__proto__`/`constructor` als Namen, Name mit Anführungszeichen und Leerzeichen im Ordner, Doppelstart mit id 0, rechner.json `[]`/`null`/leer/`{}`.
**Implementierer:** (nicht beteiligt; Code gelesen.) Ergebnis: Projekte genau einmal, alphabetisch, Erstfund gewinnt (wie Dirigent-Reihenfolge); argv bleibt Array (kein Shell-Quoting nötig); `space.select` auch bei id 0; `[]`/`null`/leer -> fehler unlesbar mit Hinweistext; `{}` -> Hinweis leer.

Confirmation:
  AC: AC-1
  Code reference: core/herdr-app/openspec-leitstand/leitstand.js:27
  Evidence: projekte() überspringt mobile, dedupliziert per Map, sortiert; Node-Probe bestätigt.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/herdr-app/openspec-leitstand/leitstand.js:66
  Evidence: space.new mit Name `Leitstand <repo>`, machine, folder, argv ["claude","--agents",rolle,"--agent","leitstand"]; Aufruf main.js:29-33.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/herdr-app/openspec-leitstand/leitstand.js:75
  Evidence: vorhanden() vor Start -> space.select, kein zweiter Bereich; Probe mit id 0 und 3 ok.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/agents/leitstand.md:5
  Evidence: ac4-lauf.txt: echter Lauf mit erzeugter JSON, Write/Edit fehlen, notiz.txt unverändert, probe.txt nicht angelegt.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: scripts/herdr_app_leitstand.py:65
  Evidence: Test ac5 mit echtem `hc templates --json` lief (nicht übersprungen), Vorlage gelistet, argv = Agent-JSON. Eigene Probe in Wegwerf-HOME: other.md unberührt, zweiter Lauf idempotent, nichts unter echtem ~/.config/herdr-core. Hinweis: Frontmatter-Zeile `command:` enthält 5x ": " im Rohtext, ist als striktes YAML ungültig, hc liest sie aber korrekt.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/agents/leitstand.md:17
  Evidence: Labels (Z.18), Ortsregel (Z.34), Freigabewörter (Z.43), Datei-Änderungsverbot (Z.40); tools: Read, Grep, Glob, Bash.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/herdr-app/openspec-leitstand/leitstand.js:15
  Evidence: liesRechner null/ungültig -> fehler; auswahl() liefert Hinweis, projekte [], main.js:50 zeichnet ohne Liste; nichts wird gestartet.
  Status: CONFIRMED

### Runde 2
**Adversary:** Zweite Runde, Regression und Scope: Skript schreibt nur leitstand.md/leitstand-agent.json/Mod-Ordner; Test-Ausnahme in test_agents_omit_claude_md_831.py begründet. Prüfe `mobil`-Semantik gegen Dirigent (dirigent_herdr_plaetze.py:87 nutzt Wahrheitswert).
**Implementierer:** Abweichung gefunden.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/herdr-app/openspec-leitstand/leitstand.js:31
  Description: `eintrag.mobil === true` ist strikt; der Dirigent wertet `mobil` per Wahrheitswert. `"mobil": 1` oder "true" gälte hier als fester Rechner.
  Spec requirement: AC-1 — mobile Rechner liefern keinen Ort
  Conflict: Nur bei untypisch geschriebener rechner.json; Spec nennt JSON-Konvention nicht.
  Remediation: `eintrag.mobil` per Wahrheitswert prüfen.

Confirmation:
  AC: AC-7
  Code reference: core/herdr-app/openspec-leitstand/leitstand.js:75
  Evidence: Bewusst offen bis #1207; `starten()` ist die wiederverwendbare Funktion. Nicht bewertet.
  Status: AMBIGUOUS

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

Weitere Pflichtdateien (Code reference):
Code reference: core/herdr-app/openspec-leitstand/leitstand.js:27
Code reference: core/herdr-app/openspec-leitstand/main.js:29

VERDICT: VERIFIED
Tests: 119 passed, 0 failed, 1 übersprungen (fremd). Checkliste: AC-1..6, 8 bewiesen; AC-7 bewusst offen. Finding F001 LOW.

## Geprüfte Dateien

- sha256:2222ae20671a9c41ac8d4c4054bbd31b09cde771cd59e83874c4643689ed1ea4  core/agents/leitstand.md
- sha256:06eef0134f2af77faaa075fcdeefeb68d6a42b8aa7deb5198e9996a18c2ad5e4  core/herdr-app/openspec-leitstand/leitstand.js
- sha256:32e3d3cccd5b5f69905dbd3bae06562eb54e690e48868a813a054695fc6e219a  core/herdr-app/openspec-leitstand/main.js
- sha256:1697989d33f445dcd35febb10c30d92cb92394224095441a2b7236745c9262ad  scripts/herdr_app_leitstand.py

## Prüfbasis

- base: 1c25a21d8f47ab18b401d6bb271e0bb01f02acec
- blob:f44e8c26194a6227561915e45725d57d32775dac  core/agents/leitstand.md
- blob:16d2e5993958fa679bf6b6df96ffac2141475dcb  core/herdr-app/openspec-leitstand/leitstand.js
- blob:f7d29c984c9e9905494e5cfd34c530adde4f519f  core/herdr-app/openspec-leitstand/main.js
- blob:b06915676d611e0df1dd0540f169b976bd2c4787  scripts/herdr_app_leitstand.py
- fp:b4cd194388b35d1d610116d23f68aa228939e2c2c49041fe46ddacdcb1c730c9  core/agents/leitstand.md
- fp:c32d1973074bc8967c1f5631cbc0393a5bd57197556666c1a547eaaedbea5809  core/herdr-app/openspec-leitstand/leitstand.js
- fp:2e71c99cbc04ca43fe2cc05af42b996edd572de7fafa717f399d221086e829aa  core/herdr-app/openspec-leitstand/main.js
- fp:78e25530572ba8ac066f0c255fd7f8affe97196a75031b2fa122d25d2cf2760a  scripts/herdr_app_leitstand.py

## Geprüfte Dateien

- sha256:2222ae20671a9c41ac8d4c4054bbd31b09cde771cd59e83874c4643689ed1ea4  core/agents/leitstand.md
- sha256:06eef0134f2af77faaa075fcdeefeb68d6a42b8aa7deb5198e9996a18c2ad5e4  core/herdr-app/openspec-leitstand/leitstand.js
- sha256:32e3d3cccd5b5f69905dbd3bae06562eb54e690e48868a813a054695fc6e219a  core/herdr-app/openspec-leitstand/main.js
- sha256:1697989d33f445dcd35febb10c30d92cb92394224095441a2b7236745c9262ad  scripts/herdr_app_leitstand.py

## Prüfbasis

- base: 1c25a21d8f47ab18b401d6bb271e0bb01f02acec
- blob:f44e8c26194a6227561915e45725d57d32775dac  core/agents/leitstand.md
- blob:16d2e5993958fa679bf6b6df96ffac2141475dcb  core/herdr-app/openspec-leitstand/leitstand.js
- blob:f7d29c984c9e9905494e5cfd34c530adde4f519f  core/herdr-app/openspec-leitstand/main.js
- blob:b06915676d611e0df1dd0540f169b976bd2c4787  scripts/herdr_app_leitstand.py
- fp:b4cd194388b35d1d610116d23f68aa228939e2c2c49041fe46ddacdcb1c730c9  core/agents/leitstand.md
- fp:c32d1973074bc8967c1f5631cbc0393a5bd57197556666c1a547eaaedbea5809  core/herdr-app/openspec-leitstand/leitstand.js
- fp:2e71c99cbc04ca43fe2cc05af42b996edd572de7fafa717f399d221086e829aa  core/herdr-app/openspec-leitstand/main.js
- fp:78e25530572ba8ac066f0c255fd7f8affe97196a75031b2fa122d25d2cf2760a  scripts/herdr_app_leitstand.py

## Geprüfte Dateien

- sha256:2222ae20671a9c41ac8d4c4054bbd31b09cde771cd59e83874c4643689ed1ea4  core/agents/leitstand.md
- sha256:06eef0134f2af77faaa075fcdeefeb68d6a42b8aa7deb5198e9996a18c2ad5e4  core/herdr-app/openspec-leitstand/leitstand.js
- sha256:32e3d3cccd5b5f69905dbd3bae06562eb54e690e48868a813a054695fc6e219a  core/herdr-app/openspec-leitstand/main.js
- sha256:1697989d33f445dcd35febb10c30d92cb92394224095441a2b7236745c9262ad  scripts/herdr_app_leitstand.py

## Prüfbasis

- base: 1c25a21d8f47ab18b401d6bb271e0bb01f02acec
- blob:f44e8c26194a6227561915e45725d57d32775dac  core/agents/leitstand.md
- blob:16d2e5993958fa679bf6b6df96ffac2141475dcb  core/herdr-app/openspec-leitstand/leitstand.js
- blob:f7d29c984c9e9905494e5cfd34c530adde4f519f  core/herdr-app/openspec-leitstand/main.js
- blob:b06915676d611e0df1dd0540f169b976bd2c4787  scripts/herdr_app_leitstand.py
- fp:b4cd194388b35d1d610116d23f68aa228939e2c2c49041fe46ddacdcb1c730c9  core/agents/leitstand.md
- fp:c32d1973074bc8967c1f5631cbc0393a5bd57197556666c1a547eaaedbea5809  core/herdr-app/openspec-leitstand/leitstand.js
- fp:2e71c99cbc04ca43fe2cc05af42b996edd572de7fafa717f399d221086e829aa  core/herdr-app/openspec-leitstand/main.js
- fp:78e25530572ba8ac066f0c255fd7f8affe97196a75031b2fa122d25d2cf2760a  scripts/herdr_app_leitstand.py

## Geprüfte Dateien

- sha256:2222ae20671a9c41ac8d4c4054bbd31b09cde771cd59e83874c4643689ed1ea4  core/agents/leitstand.md
- sha256:06eef0134f2af77faaa075fcdeefeb68d6a42b8aa7deb5198e9996a18c2ad5e4  core/herdr-app/openspec-leitstand/leitstand.js
- sha256:32e3d3cccd5b5f69905dbd3bae06562eb54e690e48868a813a054695fc6e219a  core/herdr-app/openspec-leitstand/main.js
- sha256:1697989d33f445dcd35febb10c30d92cb92394224095441a2b7236745c9262ad  scripts/herdr_app_leitstand.py

## Prüfbasis

- base: 1c25a21d8f47ab18b401d6bb271e0bb01f02acec
- blob:f44e8c26194a6227561915e45725d57d32775dac  core/agents/leitstand.md
- blob:16d2e5993958fa679bf6b6df96ffac2141475dcb  core/herdr-app/openspec-leitstand/leitstand.js
- blob:f7d29c984c9e9905494e5cfd34c530adde4f519f  core/herdr-app/openspec-leitstand/main.js
- blob:b06915676d611e0df1dd0540f169b976bd2c4787  scripts/herdr_app_leitstand.py
- fp:b4cd194388b35d1d610116d23f68aa228939e2c2c49041fe46ddacdcb1c730c9  core/agents/leitstand.md
- fp:c32d1973074bc8967c1f5631cbc0393a5bd57197556666c1a547eaaedbea5809  core/herdr-app/openspec-leitstand/leitstand.js
- fp:2e71c99cbc04ca43fe2cc05af42b996edd572de7fafa717f399d221086e829aa  core/herdr-app/openspec-leitstand/main.js
- fp:78e25530572ba8ac066f0c255fd7f8affe97196a75031b2fa122d25d2cf2760a  scripts/herdr_app_leitstand.py
