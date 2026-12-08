# Mini-Spec: wortlaut-tests-verhalten (Issue #817)

Tests, die einen bestimmten CHANGELOG-Versionsabschnitt, den `[Unreleased]`-Anker,
eine Versions-Untergrenze oder die Konfiguration als Hash festschreiben, brechen bei
harmlosen Änderungen (Release-Schnitt, späterer Verweis auf dasselbe Issue,
Versionssprung, gewollte Konfig-Änderung). Dieses Issue stellt diese Gruppe
(Kategorie A und B der Bestandsliste) auf stabile Marker um. Die Vorlagen-Wortlaut-Tests
(Kategorie C, ~118 Fundstellen in ~60 Dateien) sprengen einen Schritt und werden als
Folge-Issues unter Epic #734 geschnitten. Grundlage: PO-Vorgabe 2026-12-02 „ein Schritt
je Issue; gebündelt wird im Epic“ (mehrere Schritte in einem Issue schlagen regelmäßig
fehl); die Begründung steht als Kommentar am Issue #817.

## Scope

- In: Kategorie A (CHANGELOG-Abschnitte/Anker) und B (Versionsnummern) der Bestandsliste,
  der config.yaml-Hash aus #739, Kennzeichnung bewusst behaltenen Wortlauts, Bestandsliste,
  Folge-Issues für Kategorie C.
- Out: Umschreiben der Kategorie-C-Tests (Folge-Issues), `tests/test_plan_pane_lifecycle_496.py`
  (#818), Zeitgrenzen-Tests (#816), jeder App-/Hook-Code.

## Was ändert sich

- **Bestandsliste** `docs/tests/wortlaut-inventar-817.md`: alle Fundstellen A/B/C mit
  Datei, Test, Kategorie, Festgeschriebenem und Entscheidung (umstellen / bewusst
  behalten / Folge-Issue). Erfüllt den ersten DoD-Punkt.
- **Gemeinsamer Helfer** `tests/_changelog.py`:
  - `changelog_text()` liest `CHANGELOG.md` (Pfad per Umgebungsvariable
    `OPENSPEC_TEST_CHANGELOG` überschreibbar, nur für die Robustheitsprobe).
  - `assert_changelog_mentions(issue, *tokens)`: `#<issue>` steht irgendwo im CHANGELOG
    (ohne Anker, ohne Versionsabschnitt, ohne Zeilenanfang `- **`); optionale `tokens`
    müssen in einem Eintrag (Absatz/Listenpunkt) stehen, der `#<issue>` nennt,
    Groß-/Kleinschreibung und Leerraum egal.
- **Kategorie-A-Tests (35)**: `"## [4.x.y]" in changelog`, `_changelog_section("4.x.y")`,
  Anker `## [Unreleased]`, `### Added`-Pflicht, „genau ein Abschnitt nennt #756“,
  `- **#NNN`-Zeilenanfang werden ersetzt durch `assert_changelog_mentions(NNN, …)`.
  Fachliche Stichwörter, die die Aussage des Tests tragen (z. B. Migrationshinweis bei
  #259), bleiben als `tokens`; reine Prosa-Wörter fallen weg.
- **Kategorie-B-Tests (20)**: Versions-Untergrenzen (`plugin.json >= 4.x.y`,
  `VERSION = "4.x.y"`, `major == 4 and minor >= 47`) und die in Einzeltests kopierte
  Prüfung der `**Version**:`-Zeile von CLAUDE.md/README entfallen. **Ersatz**: zentral in
  `tests/test_readme_version_195.py` (README und CLAUDE.md == plugin.json, schon da) plus
  neuer Test dort: oberster Versionsabschnitt im CHANGELOG == plugin.json-Version
  (über `release_check.latest_changelog_version`, nur wenn der oberste Eintrag nicht
  `Unreleased` ist).
- **config.yaml-Hash** in `tests/test_feat_739_uebergabe_datei.py`: statt SHA-256 der
  ganzen Konfiguration nur die Schlüssel prüfen, um die es in #739 ging.
- **Bewusst behaltener Wortlaut**, feste Regel: Wortlaut bleibt nur, wenn er (a) wörtlich
  beim PO ankommt (Ausgabeblöcke, Fußzeilen, Freigabe-Zeilen wie `❗ Du: approved`, im
  Klartext geprüfte Vorlagen aus #597) oder (b) von Code gelesen wird (Marker `KEY=`,
  Überschriften, die ein Parser sucht, wie `## Ampel`). Alles andere ist Prosa und wird
  umgestellt. Jeder behaltene Test bekommt den Kommentar
  `# Wortlaut bewusst festgeschrieben (#817): <Grund>`.
- **Folge-Issues** für Kategorie C, nach Bereich geschnitten, mit Verweis auf die
  Bestandsliste, unter Epic #734.

## Was darf sich nicht ändern

- Kein Test wird ohne Ersatz gelöscht: jede entfallende Versionsprüfung ist zentral
  abgedeckt, jede CHANGELOG-Prüfung bleibt als Issue-Marker erhalten.
- Kein App-/Hook-Code ändert sich (nur `tests/`, `docs/`, CHANGELOG, Version).
- `tests/test_plan_pane_lifecycle_496.py` (#818) wird nicht angefasst.
- Volle Suite bleibt grün (`pytest -n 4`).

## Manuelle Test-Schritte

1. CHANGELOG-Abschnitt einer alten Version (z. B. `## [4.35.0]`) testweise in
   `## [4.35.0-x]` umbenennen → die umgestellten Tests bleiben grün.
2. `plugin.json`-Version testweise auf `5.0.0` setzen → nur die zentralen
   Versions-Tests schlagen an, keine Einzeltests.

## Test Plan

- [ ] `tests/test_changelog_helper_817.py`: Helfer findet `#NNN` ohne Anker; schlägt bei
      fehlender Nummer an; Tokens müssen im selben Eintrag stehen (Fixture-Text).
- [ ] Robustheitsprobe: umgeschriebene Tests laufen gegen einen CHANGELOG, in dem alle
      Versionsüberschriften umbenannt und `[Unreleased]` entfernt ist (Unterlauf von
      pytest mit `OPENSPEC_TEST_CHANGELOG` auf eine so veränderte Kopie) → grün.
- [ ] Zentraler Test: oberster CHANGELOG-Abschnitt == plugin.json-Version.
- [ ] Versionsprobe: Unterlauf von pytest über alle geänderten Dateien mit einer
      plugin.json-Kopie auf `5.0.0` (Umgebungsvariable `OPENSPEC_TEST_PLUGIN_JSON` im
      Helfer) → grün; nur die zentralen Versions-Tests lesen die echte Datei.

## Acceptance Criteria

- **AC-1:** Kein Test unter `tests/` (außer #818-Datei) prüft mehr einen festen
  CHANGELOG-Versionsabschnitt, den `[Unreleased]`-Anker, einen `### Added`-Unterabschnitt
  oder einen `- **#NNN`-Zeilenanfang; Nachweis: `grep` auf diese Muster in `tests/` leer
  (außer Helfer-Selbsttest und Fixture-Daten).
- **AC-2:** Kein Einzeltest prüft mehr eine Versions-Untergrenze oder die
  `**Version**:`-Zeile; das tun nur noch `tests/test_readme_version_195.py` und
  `scripts/release_check.py`.
- **AC-3:** Neuer zentraler Test: oberster CHANGELOG-Abschnitt == plugin.json-Version.
- **AC-4:** Robustheitsprobe: die umgestellten A-Tests laufen grün gegen eine CHANGELOG-Kopie
  mit umbenannten Versionsüberschriften und ohne `[Unreleased]`.
- **AC-5:** Jede umgestellte Datei prüft weiter, dass ihr Issue im CHANGELOG steht (ggf.
  mit tragenden Stichwörtern); kein Test ohne Ersatz gelöscht.
- **AC-6:** Bewusst behaltene Wortlaut-Tests tragen den Kommentar
  `# Wortlaut bewusst festgeschrieben (#817)`.
- **AC-7:** Bestandsliste liegt im Repo; Folge-Issues für Kategorie C sind angelegt und im
  Epic #734 verlinkt.
- **AC-8:** Volle Suite grün mit `pytest -n 4`.

## Definition of Done

- AC-1 bis AC-8 erfüllt, CHANGELOG-Eintrag und Patch-Version, ausgeliefert und Version
  veröffentlicht.
