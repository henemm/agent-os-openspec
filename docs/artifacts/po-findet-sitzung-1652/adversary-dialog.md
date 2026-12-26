# Adversary Dialog — po-findet-sitzung-1652
Spec: docs/specs/features/po-findet-sitzung-1652.md
Datum: 2026-12-26 07:10

## Checkliste
- [x] **Input:** Klick auf den Verweis, Ticketnummer in der Befehlssuche, Klick auf „Sitzung öffnen ›“. — Beleg: ohne Fenster run terminal.peek mit voller Adresse
- [x] **Output:** Die passende Sitzung ist sichtbar. — Beleg: Shell im selben Bereich faellt weg
- [x] **Side effects:** neuer Mod-Ordner `openspec-sitzung`; Label `openspec.nachfolge`. — Beleg: nachfolge am eigenen Terminal
- [x] **AC-1:** Given eine lebende Sitzung eines Rechners mit Ticket 412 im Repo `beispiel` / When der Verweis `http://sitzung/beispiel/412` geklickt wird / Then wird sie geöffnet (mit Fenster: Ansicht „Klassisch“ und `pane.focus`), eine Sitzung mit 412 in einem anderen Repo oder mit 4120 nicht. — Beleg: Shell im selben Bereich faellt weg
- [x] **AC-2:** Given mehrere Sitzungen zum Ticket, darunter eine beendete und eine übergebene / When gewählt wird / Then scheiden beide aus, die auf den PO wartende gewinnt, sonst die jüngste. — Beleg: kandidat() schliesst beendete, Teilagenten und uebergebene aus
- [x] **AC-3:** Given eine passende Sitzung ohne Fenster, auch auf einem anderen Rechner / When der Verweis geklickt wird / Then wird sie per `terminal.peek` mit voller Adresse sichtbar. — Beleg: ohne Fenster run terminal.peek mit voller Adresse
- [x] **AC-4:** Given keine passende Sitzung / When der Verweis geklickt wird / Then erscheint eine Meldung in der App und der Browser öffnet sich nicht. — Beleg: ohne Treffer notify und "handled", nie Browser
- [x] **AC-5:** Given ein Wegwerf-App-Ordner mit fremden Layout-Einträgen / When `einrichten` zweimal und dann `entfernen` läuft / Then sind alle Mod-Dateien kopiert, `openspec-cockpit` steht genau einmal in `link_handlers`, `openspec-sitzung` existiert, und `entfernen` nimmt nur diese Einträge und Ordner zurück. — Beleg: link_eintragen traegt idempotent ein
- [x] **AC-6:** Given Sitzungen mit Tickets / When die Kopfzeile die Suchliste schreibt / Then gibt es je Repo und Ticket einen Eintrag „Sitzung #N · Titel · Rechner · Zustand“ (wartet auf dich / arbeitet / fertig) mit `terminal.peek`, geschrieben nur bei Änderung und nie während `checking()`. — Beleg: Suchliste nutzt denselben Filter
- [x] **AC-7:** Given eine Karte unter „Braucht dich“ oder ein Eintrag unter „Entscheidungen“ (Zeile „Mit dir zu klären“, „Für dich entschieden“, Themenansicht) mit bekannter Sitzung / When der PO auf „Sitzung öffnen ›“ klickt / Then öffnet sich diese Sitzung; ohne bekannte Sitzung fehlt der Knopf. — Beleg: eigener Rechnervorsatz laut hostname -s wird abgestreift
- [x] **AC-8:** Given eine Übergabe (`handoff --same`, nächstes Ticket, Rückfall `hc run`, Start per ssh) / When die Nachfolgerin startet / Then trägt sie sofort `openspec.ticket=N` und heißt `#N …` (im Rückfall auch `where`), und bei `handoff --same` trägt die Vorgängerin `openspec.nachfolge`. — Beleg: Ticket direkt nach dem Start
- [x] **AC-9:** Given eine Nachfolgerin mit geerbtem Label, noch ohne Workflow / When SessionStart den Stand meldet / Then bleibt `openspec.ticket` erhalten; nach Abschluss oder Abbruch ist es entfernt. — Beleg: ohne Workflow bleibt openspec.ticket stehen
- [x] **AC-10:** Given ein Bereich, der wie der Arbeitsbaum heißt / When übergeben wird / Then erbt die Nachfolgerin den Namen nicht; ein anderer, vom Nutzer gesetzter Name bleibt. — Beleg: Ordnernamen von Arbeitsbaum und Haupt-Repo gelten als automatisch
- [x] **AC-11:** Given Leitstand-Anweisung und Wartehinweis / When ihr Text gelesen wird / Then nennen sie den Verweis `http://sitzung/<repo>/<ticket>` statt „in der Sitzung zu #N“, und das Generat unter `.claude/agents` ist gleich. — Beleg: Meldung und core/agents/leitstand.md:90 verlangen den Verweis
- [x] **AC-12:** Given `docs/bedienung.md` / When sie gelesen wird / Then erklärt sie Verweis, Befehlssuche und „Sitzung öffnen ›“, und die Notizdatei unter `changes/` liegt vor. — Beleg: Abschnitt zu Verweis, Befehlssuche, Knopf
- [ ] **AC-13 (nachgelagert):** Given das ausgelieferte Cockpit auf dem MacBook Pro und eine Sitzung ohne Fenster / When Verweis geklickt und Ticket in der Befehlssuche gewählt wird / Then ist die Sitzung sichtbar; Bildbeleg nur per `herdr-app shot` vom laufenden Fenster, nie eine zweite App. — NACHGELAGERT
- [ ] **AC-14 (nachgelagert):** Given das ausgelieferte Cockpit und eine Sitzung auf dem iMac / When ihr Verweis geklickt und ihre Ticketnummer in der Befehlssuche eingegeben wird / Then ist sie sichtbar und steht als Treffer da; Bildbeleg wie bei AC-13. — NACHGELAGERT

## Dialog

### Runde 1
**Adversary:** Voller Lauf `qa_gate.py --run --timeout 1800`: 8878 passed, 4 skipped, 0 failed (der erste Lauf brach ohne Fehlschlag an der 540-s-Grenze des Gates ab). `herdr-app check` auf Wegwerf-Kopien beider Mods: passed. Diff und Aufrufer gelesen.
**Implementierer:** Keine Antwort (isolierte Prüfung); Beleg ist der Code.

Confirmation:
  AC: AC-2
  Code reference: core/herdr-app/openspec-cockpit/sitzung.js:24
  Evidence: kandidat() schliesst beendete, Teilagenten und uebergebene aus, rang() (Zeile 30) zieht wartende vor, sonst created_ms; test_ac2_wahl_bei_mehreren gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/herdr-app/openspec-cockpit/link.js:11
  Evidence: ohne Fenster run terminal.peek mit voller Adresse; test_ac3_fensterlose_sitzung_wird_sichtbar gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/herdr-app/openspec-cockpit/link.js:25
  Evidence: ohne Treffer notify und "handled", nie Browser; test_ac4_ohne_treffer_meldung_kein_browser gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: scripts/herdr_app_cockpit.py:87
  Evidence: link_eintragen traegt idempotent ein und nimmt nur den eigenen Eintrag zurueck; test_ac5_einrichten_und_entfernen gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/workflow.py:8859
  Evidence: Ticket direkt nach dem Start (herdr_app.starten, _ticket_ssh, where im Rueckfall), nachfolge am eigenen Terminal; test_ac8_uebergabe_vererbt_ticket_und_namen gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/herdr_bridge.py:355
  Evidence: ohne Workflow bleibt openspec.ticket stehen, alle anderen Labels werden geraeumt; clear() bei Abschluss/Abbruch unveraendert; test_ac9_sessionstart_behaelt_ticket gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/workflow.py:8340
  Evidence: Ordnernamen von Arbeitsbaum und Haupt-Repo gelten als automatisch; test_ac10_automatischer_bereichsname gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/leitstand_warte_hinweis.py:127
  Evidence: Meldung und core/agents/leitstand.md:90 verlangen den Verweis, Generat gleich; test_ac11_anweisungen_nennen_verweis gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: docs/bedienung.md:110
  Evidence: Abschnitt zu Verweis, Befehlssuche, Knopf; changes/1652-po-findet-sitzung.md vorhanden; test_ac12_anleitung_und_notiz gruen.
  Status: CONFIRMED

Weitere gepruefte Dateien:
Code reference: core/herdr-app/openspec-cockpit/leiste.js:143
Code reference: core/herdr-app/openspec-cockpit/main.js:942
Code reference: core/herdr-app/openspec-cockpit/modell.js:53
Code reference: core/herdr-app/openspec-sitzung/main.js:5
Code reference: core/hooks/herdr_app.py:185

### Runde 2
**Adversary:** Die drei Fragen aus dem Auftrag mit node gegen sitzung.js nachgestellt.
(b) Claude-Sitzung (where "#412 Alte Mail / 1", Label 412, working bzw. done) und eine juengere Shell (bash, where "#412 Alte Mail / 2", ohne Ticket-Label): waehleSitzung liefert in beiden Faellen die Shell t2; suchliste liefert "Sitzung #412 · Alte Mail · dieser Mac · fertig" mit terminal t2.
(a) wartestelleSitzung([t7], "mbp/t7", "") und (..., "mbp/t7", "Server") liefern null, obwohl t7 auf dem Betrachter-Rechner lebt; bare Adresse "t7" mit Rechner "Server" trifft.
(c) Zweites handoff --start: done.issue == nxt ergibt "already", weil _handoff_selbst_gestartet das eigene Issue von der Belegt-Pruefung ausnimmt; auch der Fernstart schreibt den Vermerk mit mode "herdr" und damit mit pane (workflow.py). Test test_ac8_zweiter_start_ueberspringt_das_eigene_ticket_nicht gruen. Nicht gebrochen.
**Implementierer:** Keine Antwort (isolierte Prüfung).

Finding:
  ID: F001
  Severity: HIGH
  Category: edge_case
  Code reference: core/herdr-app/openspec-cockpit/sitzung.js:22
  Description: kandidat() prueft nicht, ob das Terminal eine Claude-Sitzung ist. ticketVon() liest "#N" aus `where`, also erbt jede Shell im Bereich "#N ..." das Ticket. Ist sie juenger und die Claude-Sitzung weder blocked noch turn=du, gewinnt die Shell (Verweis und Befehlssuche; Zustand dort "fertig"). Das Cockpit selbst zaehlt Shells nicht als Sitzung (modell.js sitzungen(), projekte ergaenzt()).
  Spec requirement: AC-1 / AC-6 / Purpose - der PO kommt in die Sitzung, in der Claude ihn bittet.
  Conflict: Er landet in einer leeren Shell; die Suchliste nennt den falschen Zustand.
  Remediation: Nur Claude-Sitzungen zulassen (gleicher Filter wie sitzungen(): argv claude, Label openspec.ticket oder openspec.rolle), oder mindestens Terminals mit Claude/Label vor allen anderen reihen; Test mit Shell im selben Bereich.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/herdr-app/openspec-cockpit/sitzung.js:57
  Description: Eine Wartestellen-Adresse mit Rechnervorsatz wird unveraendert mit terminals() verglichen. Traegt sie den Namen des Betrachter-Rechners (Leitstand auf dem Server legt `--fuer mbp/t7` ab, PO schaut auf dem MacBook, dort heisst das Terminal "t7"), fehlt der Knopf. Gleiches gilt, wenn beide Rechner einen dritten verschieden benennen. leitstand.md verlangt genau die Form <rechner>/<adresse>; in ~/.openspec/themen gibt es `fuer: mbp/t17f`. Derzeit hat der Server keine `hc machine`-Eintraege, der Fall tritt also erst bei eingerichteter Fernverbindung auf.
  Spec requirement: AC-7 - mit bekannter Sitzung oeffnet "Sitzung oeffnen" sie.
  Conflict: Sitzung bekannt und lebend, Knopf fehlt.
  Remediation: Vorsatz, der den Betrachter selbst meint, abstreifen (Zuordnung ueber rechner.json), oder die Grenze in der Spec unter Known Limitations festhalten.

### Runde 3
**Adversary:** Nachpruefung der Behebungen. Probe aus Runde 2 mit node wiederholt: Claude working bzw. done plus juengere Shell ergibt t1; suchliste liefert nur "Sitzung #412 · Alte Mail · dieser Mac · arbeitet" mit t1. wartestelleSitzung: "mbp/t7" mit eigen=mbp ergibt t7 (lokales und Server-Thema), fremder Name, von der App belegter Name und unbekannter eigener Name ergeben null. Gezielte Tests (1652, cockpit 1229, labels 1114): 94 passed. herdr-app check auf Wegwerf-Kopie des Cockpits: passed. Nebenwirkung istClaude: derselbe Ausdruck wie vorher in sitzungen(), nur ausgelagert und exportiert; Cockpit-Verhalten unveraendert.
**Implementierer:** F001 und F002 behoben, Restfall in der Spec unter Klarstellungen.

F001: BEHOBEN. F002: BEHOBEN bis auf den in "## Klarstellungen" festgehaltenen Restfall (abweichender Kurzname, Knopf fehlt, nie fremde Sitzung).

Confirmation:
  AC: AC-1
  Code reference: core/herdr-app/openspec-cockpit/sitzung.js:22
  Evidence: kandidaten() laesst nur Claude-Sitzungen oder Terminals mit eigenem Ticket-Label zu, Shell im selben Bereich faellt weg; test_f001_shell_im_selben_bereich_zaehlt_nicht und test_ac1 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/herdr-app/openspec-cockpit/sitzung.js:46
  Evidence: Suchliste nutzt denselben Filter, Zustand und Ziel stammen von der Claude-Sitzung; test_ac6_suchliste gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/herdr-app/openspec-cockpit/sitzung.js:66
  Evidence: eigener Rechnervorsatz laut hostname -s wird abgestreift, nie ein von der App belegter; test_f002_wartestelle_mit_eigenem_rechnernamen und test_ac7 gruen; Restfall laut Klarstellungen.
  Status: CONFIRMED

Code reference: core/herdr-app/openspec-cockpit/link.js:23
Code reference: core/herdr-app/openspec-cockpit/main.js:954
Code reference: core/herdr-app/openspec-cockpit/modell.js:62

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

F001 und F002 behoben und nachgeprueft. Gezielte Tests: 94 passed, 0 failed, 0 übersprungen; herdr-app check gruen. Voller Lauf vor den Behebungen: 8878 passed, 0 failed, 4 übersprungen; die volle Suite nach den Behebungen laesst die Hauptsitzung ueber qa_gate laufen. AC-13/14 nachgelagert, nicht geprueft.

## Geprüfte Dateien

- sha256:f1ed9551f607172cc3a06b58b00755e1d070c1816058ced8959b38fc856b9686  core/herdr-app/openspec-cockpit/leiste.js
- sha256:8aad72a879a1c60fcee27233793ce36a7d944971b0ac4b8480849c6eb08944cb  core/herdr-app/openspec-cockpit/link.js
- sha256:dc4f9945f349f2ce54cc207c4a016e73e41e4eb6728325ab7cfa9e07ba7c6199  core/herdr-app/openspec-cockpit/main.js
- sha256:d567f5184b50a471c6363807d9a00c89b310b5e44a31ae644d54998d5c9a327b  core/herdr-app/openspec-cockpit/modell.js
- sha256:7fb863252f45d351555aa220228d1729a7b66025809f46f5c6dc61556558a63a  core/herdr-app/openspec-cockpit/sitzung.js
- sha256:88caf8cd65cc842e6b0665319ac0f024482089d0e88c590fda9c6b1ca500a0d5  core/herdr-app/openspec-sitzung/main.js
- sha256:97e9e8c2fc69a28a0acb737d049c3ecdb63028a99205cdacbfa202e02ff26859  core/hooks/herdr_app.py
- sha256:7ae6c9e2bfb14d5948e592315d15d35437da14dbcd9a761f57f0ca40308fe258  core/hooks/herdr_bridge.py
- sha256:c4169d3eca08ede226327e72971de46ce74d43a48b6900588263aadaf9c0a9de  core/hooks/leitstand_warte_hinweis.py
- sha256:9d6f5f7f6b02ffbe3647e5eb5482cab960ce630cebb7a16414c72a95de2e42b0  core/hooks/workflow.py
- sha256:fbef885e99b76856e3c1b1eb305d82b44543e7be196de5829e6a6e1cfbe28301  docs/bedienung.md
- sha256:eb7e7ce2980a7217466a9f9284e5df21abc0c8b7b5e31be787dcc0d1abbc2c8d  scripts/herdr_app_cockpit.py

## Prüfbasis

- base: 35e9d1981c47f12b1c150afd501233e0a147ab52
- blob:6238bf4925c9848271708e3a4b1991aa9348dc64  core/herdr-app/openspec-cockpit/leiste.js
- blob:2fb7c2303e8992430a37a3cfa11c925e40d92c4d  core/herdr-app/openspec-cockpit/link.js
- blob:320086a379c975840404233ee95c18b21b2fab5b  core/herdr-app/openspec-cockpit/main.js
- blob:d0e6d11c00bade58c04530a46b37e8909b753e4d  core/herdr-app/openspec-cockpit/modell.js
- blob:b1b072ec14a5efef25710b44ee54b08452541ef6  core/herdr-app/openspec-cockpit/sitzung.js
- blob:8c7dfe9428b5b6788a2d697b769ef2298c9e1aa7  core/herdr-app/openspec-sitzung/main.js
- blob:0985cdd7b2454163eb3e38bb011b54934ec051c8  core/hooks/herdr_app.py
- blob:d47230a7ec255ea55e2fa656a56c4b7806efd826  core/hooks/herdr_bridge.py
- blob:5b4fc2536c63403e04af66a43695c703fef672f4  core/hooks/leitstand_warte_hinweis.py
- blob:d12bcead187deb8270725d709b4446fe40d964ce  core/hooks/workflow.py
- blob:3140b1be0c8e7d6a746046b878a806a16d31b453  docs/bedienung.md
- blob:feb14f7f07d8271f19e07a05b228cc9e727aa724  scripts/herdr_app_cockpit.py
- fp:0441210731d87c3d7befb70bc1a248d0545d060b0909889c2237eb46ca01e0e4  core/herdr-app/openspec-cockpit/leiste.js
- fp:f1de054b6f4d9809cfe8a12989cc4336bf31dab4d06b453f7f08187e22ab8062  core/herdr-app/openspec-cockpit/link.js
- fp:771a2f49d6f2b1a5ace0b21395f1e0e3ce6394cb74bb7b90cf946cf195198ec6  core/herdr-app/openspec-cockpit/main.js
- fp:d99369b76fd6f93850aa95a545574036981e5ea35a85350f5239a48e3dcb477c  core/herdr-app/openspec-cockpit/modell.js
- fp:bf86fe604cae5f68647ff0577d93fe247ea5b9e3b9b6af2169c272ddebca76ee  core/herdr-app/openspec-cockpit/sitzung.js
- fp:bf0f0dfffacb3787f89034f2bc7cd727f671c61dd3da4c5876e5e993ff4185c8  core/herdr-app/openspec-sitzung/main.js
- fp:9ae9811a6ebee67449425a75ebc0d7e04a1dcb072fba1c550b92b7ce7213ef93  core/hooks/herdr_app.py
- fp:dda48da0d0c12ef6afc63498037630d71ddc7843bc1c93b84ed31f6c5fb3dee1  core/hooks/herdr_bridge.py
- fp:85f97a26617299f99f00d2d5af367f0e49ddadf85d7b806fcc0b5c9bef0072c7  core/hooks/leitstand_warte_hinweis.py
- fp:be0cf9e2abf6f4d6a1b7b98583c2b0eba0bef0c3bb8c2ebd0f92d09d82a55260  core/hooks/workflow.py
- fp:c2fca3e499c35056c1fb2e6f31a908091be4026a2dda4f036a03186013a57fc1  docs/bedienung.md
- fp:6219cb332bf5a8d98b36146292513acd260ffba2a964a5b1dedbaccfcbb7d562  scripts/herdr_app_cockpit.py
