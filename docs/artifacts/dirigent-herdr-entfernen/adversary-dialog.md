# Adversary Dialog — dirigent-herdr-entfernen
Spec: docs/specs/fast/dirigent-herdr-entfernen-1614.md
Datum: 2026-12-25 12:53

## Checkliste
- [x] **Input:** Framework nach dem Update.
- [x] **Output:** Keine der sieben Dateien mehr vorhanden, keine Verweise in Code, Tests, `hooks/hooks.json`, `docs/architektur.md`; Testsuite grün.
- [x] **Side effects:** keine; Migrationspfad nicht nötig (Programm lief nur von Hand). Cockpit-Label `openspec.dirigent` bleibt bis Schritt 5.
- [x] **AC-1:** Die sieben Module `dirigent_herdr*.py` und `dirigent_meldung.py` existieren in `core/hooks/` nicht mehr.
- [x] **AC-2:** Alle acht Testdateien `tests/test_dirigent_herdr_*.py` und die Fixture `_abnahme_ohne_gh_1152` in `tests/conftest.py` sind entfernt; die übrige Testsuite läuft grün.
- [x] **AC-3:** Weder Code, Tests, `hooks/hooks.json` noch `docs/architektur.md` und `docs/dirigent.md` enthalten Verweise auf die gelöschten Module; die Label-Vertrag-Zeilen des Leitstands in `docs/dirigent.md` bleiben erhalten.

## Dialog

### Runde 1
**Adversary:** AC-1: sieben Module weg (Code reference: core/hooks/dirigent_herdr.py:1 gelöscht, core/hooks/dirigent_meldung.py:1 gelöscht). AC-2: acht Testdateien weg, Fixture entfernt (Code reference: tests/conftest.py:105), compileall ohne Fehler. AC-3: grep auf die Modulnamen in core, tests, hooks, scripts, skills, .claude, architektur.md, dirigent.md ohne Treffer außer dem Abbau-Test (Code reference: tests/test_dirigent_abbau_1614.py:7); Label-Vertrag erhalten (Code reference: docs/dirigent.md:158). Notizdatei im Format. Gezielt 4 passed. Befund F001 (LOW): docs/befehle/rollen.md:17 nennt noch dirigent_herdr.py.
**Implementierer:** F001 liegt außerhalb der Spec (AC-3 nennt die Datei nicht) und fällt in den Schritt zu den Rollen-Befehlen.

### Runde 2
**Adversary:** Regressionsangriff: kein lebender Import und kein Hook-Eintrag (Code reference: hooks/hooks.json:1); keine Abhängigkeit per importlib oder Pfad-String; kein Test nennt die entfernte Fixture (Code reference: tests/conftest.py:105); Umfang 18 Dateien laut git diff HEAD --stat, deckt sich mit der Spec; Tabellen in architektur.md (Code reference: docs/architektur.md:571) und dirigent.md (Code reference: docs/dirigent.md:158) intakt. Die Angabe der Runde, rollen.md:17 sei nicht mehr nachweisbar, war falsch: der Orchestrator hat die Zeile mit grep bestätigt, F001 bleibt bestehen.
**Implementierer:** Keine Änderung nötig; F001 wird im Schritt zu den Rollen-Befehlen erledigt. Komplettlauf folgt in 8d.

## Belege
Code reference: tests/conftest.py:105
Code reference: docs/dirigent.md:158
Code reference: docs/architektur.md:571
Code reference: hooks/hooks.json:1
Code reference: tests/test_dirigent_abbau_1614.py:7

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (precondition_origins.default_lang); reine Löschung ohne neue Schreibstellen.

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:6d7dee4d3a8ff6f1041d23e05cb683179ed79b0bbe8a814da5f6b7fa170d7108  docs/architektur.md
- sha256:750957e761ea19248a4a976d775b96a3038375811a25f766d822a90529129214  docs/dirigent.md
- sha256:7026df2426675ab6910b300f9fe2786347e2a5924f994c1027964d9adde8fe29  hooks/hooks.json
- sha256:241ea28845e0fa14889b122e9389ea36f528a648cfb51b76e3bd3101c4657a08  tests/conftest.py
- sha256:96e7b4b66419d94794b2158d1471b35487b62cedd40771ce0e47eac0a8daef07  tests/test_dirigent_abbau_1614.py

## Prüfbasis

- base: 3a35c9eb76ed0013e1179244fa0a74e0b2bc3619
- blob:d3ee11f28fb8ebcf32664ce931bdc5ec84d7ea3b  docs/architektur.md
- blob:827fe11a5b6d20e1ec8c39893b7ae014a22c17f2  docs/dirigent.md
- blob:6d1605b3f5bb8fe5ec4d2b70bbe0e2857dd66b76  hooks/hooks.json
- blob:2bb5ad244f2c742e17129a3b3243a1a1bf94746f  tests/conftest.py
- blob:57047e68706a258de7ad1d611baf36bcdd27127e  tests/test_dirigent_abbau_1614.py
- fp:c46edac3801aa10499487ecd3d0a470c96e9448e3f0a8e8332a9dcd8a53fcc1a  docs/architektur.md
- fp:967469cbf87d375620c3a26252ee9b17daf08d9d6c48e612e8e9758aa08255b0  docs/dirigent.md
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  hooks/hooks.json
- fp:a00a1596005e254bff9a965306ccba9ea94718099c6851beabea54b8ef871b4d  tests/conftest.py
- fp:7ad03a51e3170d1de62eed37cd479e5cc7cb45edea8512ed1e29282d365f63c6  tests/test_dirigent_abbau_1614.py
