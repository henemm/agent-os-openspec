# Adversary Dialog — gespraechsansicht-1394
Spec: docs/specs/fast/gespraechsansicht-1394.md
Datum: 2026-12-22 12:56

## Checkliste
- [x] **AC-1:** Given ein offenes Thema steht in „Mit dir zu klären“ / When der PO in seiner Zeile „Öffnen ›“ anklickt / Then füllt die Themenansicht die ganze Bühne: oben „‹ Zu den Projekten“, das Thema als Überschrift, darunter Ticket und „Leitstand <Projekt>“, rechts „Thema x von y“ passend zur Stelle des Themas in der Übersicht (bei nur einem Thema entfällt die Angabe); „‹ Zu den Projekten“ führt zurück in die Übersicht.
- [x] **AC-2:** Given eine Themenansicht ist offen / When die Leiste unten gezeichnet wird / Then ist die untere Eingabeleiste (#1257) ausgeblendet; nach „‹ Zu den Projekten“ oder wenn das Thema nicht mehr offen ist (entschieden oder verschwunden), kehrt die Bühne in die Übersicht zurück und die Leiste erscheint wieder.
- [x] **AC-3:** Given ein Verlauf mit einer Antwort des Leitstands aus Erklärung, Empfehlung, vier Bildern und Schlussfrage / When die Themenansicht gezeichnet wird / Then steht der ganze Verlauf in der Reihenfolge der Ablage: Einträge des Leitstands links mit der Marke „Leitstand“ und vollständigem Text (Markdown wie in der Leiste), Einträge des PO rechts als Sprechblase; alle vier Bilder erscheinen, nichts wird gekürzt; gilt auch, wenn der Leitstand auf einem anderen Rechner (iMac) läuft als die Anzeige (MacBook Pro).
- [x] **AC-4:** Given ein Eintrag mit Bildern (`bilder`: kopierte Pfade `bilder/<nr>-<versatz>-<i>-<name>` oder Web-Adressen, #1379) / When er gezeichnet wird / Then steht jedes Bild an der Stelle seines Markdown-Bildverweises im Text (Unterschrift = Alt-Text, sonst Dateiname, daneben „Groß zeigen“); ein Bild ohne zuordenbaren Verweis steht am Ende des Eintrags; ein Verweis, dessen Bild nicht kopiert wurde, erscheint nur als Unterschrift; es gibt keine Obergrenze für die Zahl der Bilder je Thema.
- [x] **AC-5:** Given ein Bild im Verlauf / When der PO es anklickt / Then wird es in der Ansicht selbst groß gezeichnet (kein Überlagerungs-Dialog): links das Bild über die frei bleibende Breite mit dem Knopf „Bild schließen“, rechts der Dialog in 420 Punkt Breite, weiter scroll- und bedienbar; bei 1400 Punkt Bühnenbreite ist das Bild rund 920 Punkt breit, die Höhe folgt dem Seitenverhältnis. Ein Klick auf ein anderes Bild wechselt das große Bild, ein erneuter Klick auf dasselbe Bild oder „Bild schließen“ schließt es; ohne großes Bild füllt der Dialog die Ansicht.
- [x] **AC-6:** Given ein Bild liegt im Themenordner auf dem Rechner des Leitstands / When die Ansicht es braucht / Then wird es einmal in den Bildspeicher der App (`openspec-bilder`, Name aus Rechner, Schlüssel und Dateiname) geholt, lokal per Kopie, sonst per `hc exec --on <rechner>`, höchstens 10 MB, und mit seinen Maßen gezeichnet; schlägt das Holen fehl, steht nur die Unterschrift als Kachel, die Ansicht bleibt bedienbar. Web-Adressen von GitHub lädt der vorhandene Bildweg (#1343), andere öffnen beim Klick den Browser.
- [x] **AC-7:** Given das Thema ist offen / When der Verlauf zu Ende ist / Then stehen darunter die Möglichkeiten, alle gleich gezeichnet (die empfohlene nur zusätzlich mit „Empfehlung: <Grund>“, nie dunkel gefüllt), und darunter das Textfeld mit dem Platzhalter „Nachfragen, widersprechen oder eigene Idee …“, der Knopf „Senden“ und der Satz „Die Eingabetaste schickt nur deinen Text. Gewählt wird nur per Klick auf eine Möglichkeit.“
- [x] **AC-8:** Given die Themenansicht ist offen / When der PO eine Möglichkeit anklickt / Then geht genau `[Thema <schlüssel>] Ich wähle: <Titel>` (wie #1380) direkt an den Leitstand des Themas; When er Text tippt und die Eingabetaste drückt oder „Senden“ klickt / Then geht genau `[Thema <schlüssel>] <Text>` an diesen Leitstand, nie eine Möglichkeit oder ein Freigabewort; leerer Text schickt nichts. Bei Erfolg leert sich das Feld, sonst bleibt der Text stehen und darunter steht der Grund (vorhandene Texte aus `senden()`, ohne laufenden Leitstand „Der Leitstand zu diesem Thema läuft gerade nicht.“). Zugestellt wird über `hc send` der App, nicht aus einer Sitzung, damit der Hook den Text als PO zählt (Hinweis aus #1379).

## Dialog

### Runde 1
**Adversary:** F001 (MEDIUM, edge_case, AC-4): Versatz im Kopiernamen zählt Python in Zeichen, JS-`start` in UTF-16; bei Emoji im früheren Text landet ein Bild doppelt/falsch. Code reference: core/herdr-app/openspec-cockpit/thema.js:19. F002 (LOW): speicherName prüft `..` nicht im Schlüssel, Code reference: core/herdr-app/openspec-cockpit/thema.js:62. F003 (LOW): Bildspeicher-Aufräumen und kein Wiederholen nach „fehlt“, Code reference: core/herdr-app/openspec-cockpit/main.js:42. AC-1 bis AC-8 sonst bestätigt (Code reference: core/herdr-app/openspec-cockpit/main.js:890, scripts/herdr_app_cockpit.py:56, tests/test_herdr_app_gespraech_1394.py, tests/test_herdr_app_cockpit_1229.py, docs/bedienung.md, changes/1394-gespraechsansicht.md). Lauf der Shell-Konstanten mit Sonderzeichen wurde vom Auto-Mode blockiert, nur statisch bewertet (Verdict BROKEN).
**Implementierer:** F001 und F002 behoben (Codepoint-Zählung, `..` im Schlüssel), zwei neue Tests zuerst rot dann grün; F003 von der Spec gedeckt (kein zweiter Versuch), nicht geändert. 755 Tests grün.

### Runde 2
**Adversary:** Nachprüfung der behobenen Befunde: F001 PROVEN (Code reference: core/herdr-app/openspec-cockpit/thema.js:30), F002 PROVEN (Code reference: core/herdr-app/openspec-cockpit/thema.js:63); Emoji im Alt-Text/Ziel, mehrere Emoji, Eintrag ohne Emoji geprüft; 74 Tests grün. Keine neuen Befunde (Verdict VERIFIED).
**Implementierer:** keine weitere Änderung.

### Runde 3
**Adversary:** Nachprüfung des Validierungs-Befunds (ungeschützter open_url in der Gesprächsansicht): kein weiterer ungeschützter Aufruf mit Fremddaten, die Zeile main.js:623 stammt aus dem Hauptstand; 135 Tests grün (Code reference: core/herdr-app/openspec-cockpit/main.js:995). Verdict VERIFIED.
**Implementierer:** main.js:995 prüft die Adresse jetzt mit /^https?:\/\//i vor open_url; Test test_main_oeffnet_nur_webadressen wieder grün.

## Belege
Code reference: core/herdr-app/openspec-cockpit/thema.js:30
Code reference: core/herdr-app/openspec-cockpit/thema.js:63
Code reference: core/herdr-app/openspec-cockpit/main.js:42
Code reference: scripts/herdr_app_cockpit.py:19
Code reference: tests/test_herdr_app_gespraech_1394.py:1
Code reference: tests/test_herdr_app_cockpit_1229.py:1
Code reference: docs/bedienung.md:1
Code reference: changes/1394-gespraechsansicht.md:1

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:e0214f8ea24b5185bc03363f61e0fe7af74610dcb88ef6527209b1e7f8f9af12  changes/1394-gespraechsansicht.md
- sha256:fb29a7fc7cc362651693bec3bcb93c3cb0aa5a52c2e313bc774dbfb3637e7904  core/herdr-app/openspec-cockpit/main.js
- sha256:26a44906f14d27a8aae9a212e2776f50e38083df0b2d3a615935cba871a258b2  core/herdr-app/openspec-cockpit/thema.js
- sha256:42c511ee0505a47f6750e9844d53611cf6596c7bf33fd641ae67c92f33dc5ef2  docs/bedienung.md
- sha256:74cfa0da8d804181e7c332f2f5ffcc57fa21ad553f07093579c5757bdff2616d  scripts/herdr_app_cockpit.py
- sha256:0e135f79b33d80523bffd066615574d248d27840923f4cab75708815281ea9e2  tests/test_herdr_app_cockpit_1229.py
- sha256:d0c6e7edd34cb1952eb9255167b6130a769cf210e3a6ab5434ad173c3ed39a5b  tests/test_herdr_app_gespraech_1394.py

## Prüfbasis

- base: 7f3c323912a0b27fcce1b34af75b5eef6fac1bb4
- blob:c64fe7993003a353cb1137a3716eb701f293e3de  changes/1394-gespraechsansicht.md
- blob:ec1d5bea5c7af9023971a5c9ee6fe1d411dde0fe  core/herdr-app/openspec-cockpit/main.js
- blob:d79e56f86572397623c432ba9d80e9b305379319  core/herdr-app/openspec-cockpit/thema.js
- blob:2557e1a40d8dc0f957e0c3e4c035a0c40d5e0a92  docs/bedienung.md
- blob:135cab984829cd0b56a36e24b80d84b527842925  scripts/herdr_app_cockpit.py
- blob:0ad42ab69bb6805148c130026e9bf73e44903df3  tests/test_herdr_app_cockpit_1229.py
- blob:0d5346ea520134bdb884834530f90db2a3c87c56  tests/test_herdr_app_gespraech_1394.py
- fp:3a371609c05f88773cda4027f784bef4b16144b394d0b6bd7928b5cb4716228a  changes/1394-gespraechsansicht.md
- fp:fcd063d26dc23234b37ad4043edc3ff77268a0ed46c15e3f259f77f17104b918  core/herdr-app/openspec-cockpit/main.js
- fp:a267329495097b0b64333470c8472e33052ea756dae56bc5b1fd9ade633f149c  core/herdr-app/openspec-cockpit/thema.js
- fp:0dbc7de090eafe20fdb9d93dc8ff1e62b778aad985f73e7bf335843085530210  docs/bedienung.md
- fp:601c5b5e555e674d037a8681573506eb0a0a8f36813452079ad5fd4ab237ede8  scripts/herdr_app_cockpit.py
- fp:064824783e846342ac23007731a207c7b781cf8b5d5ad3ac943b2c5865ae041f  tests/test_herdr_app_cockpit_1229.py
- fp:629e00c57118209e552f4a8fc2e81b0fcecd2462c3144fe6cb1ebf0ef713bf79  tests/test_herdr_app_gespraech_1394.py

## Geprüfte Dateien

- sha256:e0214f8ea24b5185bc03363f61e0fe7af74610dcb88ef6527209b1e7f8f9af12  changes/1394-gespraechsansicht.md
- sha256:057c3aa72c20490e30bd37379b1b5ec0458837bc58f67960b5bffe1785e5637a  core/herdr-app/openspec-cockpit/main.js
- sha256:26a44906f14d27a8aae9a212e2776f50e38083df0b2d3a615935cba871a258b2  core/herdr-app/openspec-cockpit/thema.js
- sha256:42c511ee0505a47f6750e9844d53611cf6596c7bf33fd641ae67c92f33dc5ef2  docs/bedienung.md
- sha256:74cfa0da8d804181e7c332f2f5ffcc57fa21ad553f07093579c5757bdff2616d  scripts/herdr_app_cockpit.py
- sha256:0e135f79b33d80523bffd066615574d248d27840923f4cab75708815281ea9e2  tests/test_herdr_app_cockpit_1229.py
- sha256:d0c6e7edd34cb1952eb9255167b6130a769cf210e3a6ab5434ad173c3ed39a5b  tests/test_herdr_app_gespraech_1394.py

## Prüfbasis

- base: 7f3c323912a0b27fcce1b34af75b5eef6fac1bb4
- blob:c64fe7993003a353cb1137a3716eb701f293e3de  changes/1394-gespraechsansicht.md
- blob:a652dbb0f8c210dedd5bc0c9d9256109beb8b22b  core/herdr-app/openspec-cockpit/main.js
- blob:d79e56f86572397623c432ba9d80e9b305379319  core/herdr-app/openspec-cockpit/thema.js
- blob:2557e1a40d8dc0f957e0c3e4c035a0c40d5e0a92  docs/bedienung.md
- blob:135cab984829cd0b56a36e24b80d84b527842925  scripts/herdr_app_cockpit.py
- blob:0ad42ab69bb6805148c130026e9bf73e44903df3  tests/test_herdr_app_cockpit_1229.py
- blob:0d5346ea520134bdb884834530f90db2a3c87c56  tests/test_herdr_app_gespraech_1394.py
- fp:3a371609c05f88773cda4027f784bef4b16144b394d0b6bd7928b5cb4716228a  changes/1394-gespraechsansicht.md
- fp:1931c03cad9359a346c58b0b9e39fee04f62cae81158aa578e3f028cb6bf7787  core/herdr-app/openspec-cockpit/main.js
- fp:a267329495097b0b64333470c8472e33052ea756dae56bc5b1fd9ade633f149c  core/herdr-app/openspec-cockpit/thema.js
- fp:0dbc7de090eafe20fdb9d93dc8ff1e62b778aad985f73e7bf335843085530210  docs/bedienung.md
- fp:601c5b5e555e674d037a8681573506eb0a0a8f36813452079ad5fd4ab237ede8  scripts/herdr_app_cockpit.py
- fp:064824783e846342ac23007731a207c7b781cf8b5d5ad3ac943b2c5865ae041f  tests/test_herdr_app_cockpit_1229.py
- fp:629e00c57118209e552f4a8fc2e81b0fcecd2462c3144fe6cb1ebf0ef713bf79  tests/test_herdr_app_gespraech_1394.py
