# Adversary Dialog — adversary-auslegung-1458
Spec: docs/specs/fast/fix-1458-adversary-auslegung.md
Datum: 2026-12-22 15:09

## Checkliste
- [x] **AC-1:** Given der Adversary-Prompt / When eine Auslegungsfrage zur Spec auftritt / Then verlangt er den Befund „Spec-Klarstellung nötig“ (LOW) statt AMBIGUOUS und nennt AMBIGUOUS nur für Produktumfang oder sichtbares Verhalten.
- [x] **AC-2:** Given `50-implement.md` und `docs/befehle/50-implement.md` / When die Gegenprüfung AMBIGUOUS oder eine Auslegungsfrage meldet / Then steht dort, dass der Tech Lead sie im Abschnitt „Klarstellungen“ der Spec klärt, die Gegenprüfung neu läuft und der PO nur bei Produktumfang oder sichtbarem Verhalten gefragt wird.
- [x] **AC-3:** Given `CLAUDE.md` (Adversary-Limit) / When AMBIGUOUS gelesen wird / Then steht dort dieselbe Einschränkung statt pauschal „User fragen“.

## Dialog

### Runde 1
**Adversary:** Nachprüfung der Wortlaut-Änderung in core/commands/50-implement.md. Zielgerichtet gesucht: (a) Widerspruch zwischen Kurzfassung und Hintergrunddoku, (b) SKILL.md nicht synchron, (c) Endlos-Kreis bei Neulauf, (d) Restverweise auf „AMBIGUOUS mit User-OK“.
Finding-Suche: Restverweis `docs/befehle/50-implement.md:100` und `:346` nennen noch „AMBIGUOUS mit User-Bestätigung / vom PO bestätigtes AMBIGUOUS“. Das ist mit der Einschränkung vereinbar (AMBIGUOUS bleibt für Produktumfang/sichtbares Verhalten, dort bestätigt der PO), also kein Widerspruch.
Confirmation:
  AC: AC-1
  Code reference: core/agents/implementation-validator.md:231
  Evidence: Zeile 231 verlangt den Befund „Spec-Klarstellung nötig“ (LOW) statt AMBIGUOUS; Zeilen 237-238 nennen AMBIGUOUS nur bei Produktumfang oder sichtbarem Verhalten. Unverändert zur ersten Prüfung.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/commands/50-implement.md:94
  Evidence: Neuer Satz „AMBIGUOUS nur wenn Produktumfang oder sichtbares Verhalten betroffen → PO; Auslegung klärt der Tech Lead in „## Klarstellungen“, der Neulauf zählt zum bestehenden Kontingent (1 Runde)“. Deckt Klarstellungen, Neulauf, PO-Einschränkung und das vom Leitstand geforderte Kontingent (kein Endlos-Kreis). Zeile „Bei VERIFIED: phase7_validate“ und „Wenn Adversary VERIFIED“ entfernen den alten User-OK-Pfad konsistent.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: docs/befehle/50-implement.md:344
  Evidence: Hintergrunddoku nennt Klarstellungen, Neulauf, Kontingent „höchstens eine weitere Runde wie bei BROKEN, kein Endlos-Kreis“ und PO nur bei Produktumfang/sichtbarem Verhalten; ebenso Zeilen 142 und 165.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: skills/50-implement/SKILL.md:1
  Evidence: grep zählt den neuen Satz je einmal in core/commands/50-implement.md und skills/50-implement/SKILL.md; SKILL.md ist synchron, kein „mit User-OK“ mehr in beiden Dateien.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: CLAUDE.md:101
  Evidence: „AMBIGUOUS → nur bei Produktumfang/sichtbarem Verhalten PO fragen; Auslegung der Spec klärt der Tech Lead in „Klarstellungen“ (#1458)“ statt pauschal User fragen.
  Status: CONFIRMED
**Implementierer:** Tests: gezielter Lauf tests/test_adversary_nachpruefung_1081.py, tests/test_adversary_auslegung_1458.py, tests/test_commands_slim_674.py: 32 passed. Gesamtlauf in test-green-output.txt: 9377 passed, 39 skipped, 0 failed.

### Runde 2
**Adversary:** Zweite Runde gegen Regression: Hook-Code (adversary_dialog.py, set-verdict) unverändert laut git status (nur .md und Test geändert); BROKEN-Kontingent und Nachprüfungsabschnitt (#1081) bleiben, die gestrichene Klammer „(alter bleibt)“ in der Nachprüfung ändert keine Regel (Test test_adversary_nachpruefung_1081 grün). Endlos-Kreis: Neulauf zählt zum Kontingent, ab 3× BROKEN Leitstand, damit begrenzt. Lücke: Leitstand-Vorgabe „PO nur bei Befund zu Produktumfang“ bei BROKEN wurde aus der Kurzfassung gestrichen (Satz „PO nur, wenn ein Befund Produktumfang … betrifft“), steht aber weiter in docs/befehle/50-implement.md:344 sinngemäß; das Kürzen ist wegen des Slim-Limits (#674) erklärbar, nur LOW-Hinweis, kein Bruch.
Confirmation:
  AC: AC-1
  Code reference: tests/test_adversary_auslegung_1458.py:1
  Evidence: Test belegt AC-1 bis AC-3 automatisch, grün im gezielten Lauf (32 passed).
  Status: CONFIRMED
**Implementierer:** Keine Gegenrede; Hinweis zur Kurzfassung ist LOW und ohne Spec-Bezug.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Reine Doku-/Prompt-Änderung, keine Produktions-Schreibstellen.

## Verdict

VERDICT: VERIFIED
Tests: 32 gezielt passed, Gesamtlauf 9377 passed, 0 failed, 39 übersprungen. Regressions: None. Checklist: 3/3.

## Geprüfte Dateien

- sha256:2ba6c26eccf28a1bc56db451ff2291b7457cea7196224c910868845d96e6ff42  CLAUDE.md
- sha256:f0c9ef5157f3a05fc525cf37e066e9950f5e6ddbbdeabeab6ba439298f1acf13  core/agents/implementation-validator.md
- sha256:b546eab7ce3f23bb092eaa853da900f0867b3942c4b114d73b66467eafc8cd50  core/commands/50-implement.md
- sha256:bb9de00f4dbbfe1394f4d9864b5b25124bee4825aed1e2cbe2a395cc65fa9659  docs/befehle/50-implement.md
- sha256:363695b1453b6e896a0e7d3743a4cf191fea2a3e84294d172cdbe063370c7058  skills/50-implement/SKILL.md
- sha256:af678ff4c5955cc6cd57f9863e2d7d39815ac832db30f19f20f2f64a6af5c471  tests/test_adversary_auslegung_1458.py

## Prüfbasis

- base: 7f3c323912a0b27fcce1b34af75b5eef6fac1bb4
- blob:e717dd220b9e41bbef6b65faf367a36c260ce72b  CLAUDE.md
- blob:885ce7f24602f3f1168899349ee2d5c1aab6d5f3  core/agents/implementation-validator.md
- blob:667b22acfd9be4c8cae97e11b8cd5fe67d8f482c  core/commands/50-implement.md
- blob:00be8357918240c52a2e50cf8771e301197409f1  docs/befehle/50-implement.md
- blob:eb4d84d232944f97a4e6da67ce9f4415b72a4e4a  skills/50-implement/SKILL.md
- blob:46e14467ced814c8f4eda027309b7e107ee79bb5  tests/test_adversary_auslegung_1458.py
- fp:648ecac757dfcb233f9f63da1beec5d1110c654ae51fc26918dd463c358c2c76  CLAUDE.md
- fp:9f603cfe7f120c6a038aed6d1dd71052111726dab5f37f09e37cf859098eb2f3  core/agents/implementation-validator.md
- fp:08c34495f5a69f193edcd61bb8aa0833d91c47dc0ac64a3570f5118d54b04d05  core/commands/50-implement.md
- fp:77c1ebff7d3778706f737c06deeb5162a8e21825174fb983ce8bff00f766d57d  docs/befehle/50-implement.md
- fp:af989f5f5bf273cb5fe4dfd18dfcd7ca77ea198ce80caa5260ceb9e17cde848d  skills/50-implement/SKILL.md
- fp:57671a0aa61ba292b65a68a5709b5f78a9c708519f681ae8670e081eabe6da8a  tests/test_adversary_auslegung_1458.py

## Geprüfte Dateien

- sha256:2ba6c26eccf28a1bc56db451ff2291b7457cea7196224c910868845d96e6ff42  CLAUDE.md
- sha256:f0c9ef5157f3a05fc525cf37e066e9950f5e6ddbbdeabeab6ba439298f1acf13  core/agents/implementation-validator.md
- sha256:b546eab7ce3f23bb092eaa853da900f0867b3942c4b114d73b66467eafc8cd50  core/commands/50-implement.md
- sha256:bb9de00f4dbbfe1394f4d9864b5b25124bee4825aed1e2cbe2a395cc65fa9659  docs/befehle/50-implement.md
- sha256:363695b1453b6e896a0e7d3743a4cf191fea2a3e84294d172cdbe063370c7058  skills/50-implement/SKILL.md
- sha256:af678ff4c5955cc6cd57f9863e2d7d39815ac832db30f19f20f2f64a6af5c471  tests/test_adversary_auslegung_1458.py

## Prüfbasis

- base: 7f3c323912a0b27fcce1b34af75b5eef6fac1bb4
- blob:e717dd220b9e41bbef6b65faf367a36c260ce72b  CLAUDE.md
- blob:885ce7f24602f3f1168899349ee2d5c1aab6d5f3  core/agents/implementation-validator.md
- blob:667b22acfd9be4c8cae97e11b8cd5fe67d8f482c  core/commands/50-implement.md
- blob:00be8357918240c52a2e50cf8771e301197409f1  docs/befehle/50-implement.md
- blob:eb4d84d232944f97a4e6da67ce9f4415b72a4e4a  skills/50-implement/SKILL.md
- blob:46e14467ced814c8f4eda027309b7e107ee79bb5  tests/test_adversary_auslegung_1458.py
- fp:648ecac757dfcb233f9f63da1beec5d1110c654ae51fc26918dd463c358c2c76  CLAUDE.md
- fp:9f603cfe7f120c6a038aed6d1dd71052111726dab5f37f09e37cf859098eb2f3  core/agents/implementation-validator.md
- fp:08c34495f5a69f193edcd61bb8aa0833d91c47dc0ac64a3570f5118d54b04d05  core/commands/50-implement.md
- fp:77c1ebff7d3778706f737c06deeb5162a8e21825174fb983ce8bff00f766d57d  docs/befehle/50-implement.md
- fp:af989f5f5bf273cb5fe4dfd18dfcd7ca77ea198ce80caa5260ceb9e17cde848d  skills/50-implement/SKILL.md
- fp:57671a0aa61ba292b65a68a5709b5f78a9c708519f681ae8670e081eabe6da8a  tests/test_adversary_auslegung_1458.py
