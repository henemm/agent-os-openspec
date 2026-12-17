# Mini-Spec: Taktgeber ins Plugin (#1082, Dirigent-Umzug 2/6)

Vorlage ist `henemm-infra/scripts/dirigent-takt.sh`; dort wird nichts geändert.

## Acceptance Criteria

- **AC-1:** Given eine Installation mit dem Plugin / When man im Plugin-Ordner nachsieht / Then liegt der Taktgeber als `scripts/dirigent-takt.sh` dort, ohne festen Secrets-Pfad und ohne Verweis auf private Repos oder Dienste.
- **AC-2:** Given das neue Skript / When ein Lauf gelingt oder scheitert / Then verhält es sich wie die Vorlage (eigener Checkout, ein `dirigent.py run`, Sperre, Erfolgsstempel nur bei Erfolg); die Variablen `DIRIGENT_TAKT_CHECKOUT`, `_REPO`, `_STAMP`, `_LOCK` und ihre Standardwerte bleiben gleich.
- **AC-3:** Given ein gelungener Lauf / When `DIRIGENT_TAKT_HEARTBEAT_URL` gesetzt ist / Then wird genau einmal gepingt; ohne diese Variable gibt es keinen Ping und es wird keine Secrets-Datei gelesen.
- **AC-4:** Given die Tests im Repo / When sie laufen / Then prüfen sie das Skript aus dem Repo (nicht aus einem fremden Ordner) und werden nur ohne `flock` übersprungen (#973); die zwei Tests zum Befehlstext `dirigent.md` bleiben.
- **AC-5:** Given eine frische Installation unter Linux / When man `docs/dirigent.md` folgt / Then lässt sich der Takt allein aus dem Plugin per Cron einrichten (erster Lauf, Cron-Zeile mit Protokoll, dauerhafter Pfad im eigenen Checkout, Voraussetzungen `flock`, `timeout`, `git`, `python3`, `herdr`).

## Was darf sich nicht ändern

- Der laufende Takt auf dem Server (Skript, Cron-Zeile, Überwachung in `henemm-infra`) bleibt unberührt.
- Stempel- und Sperrpfad sowie das Verhalten von `dirigent.py`.

## Scope

- `scripts/dirigent-takt.sh` (neu), `tests/test_dirigent_takt_896.py` (ersetzt durch den zum Skript passenden Test), `docs/dirigent.md`, `core/commands/dirigent.md` (danach `scripts/sync_skills.py`), CHANGELOG und Version.
- Nicht dabei: Umstellung des Servers auf das Plugin-Skript (henemm-infra#761) und die Seitenleiste.

## Manuelle Test-Schritte

1. Keine; alles wird automatisch geprüft.

## Test Plan

- [ ] AC-1: Test, dass `scripts/dirigent-takt.sh` existiert und weder Secrets-Pfad noch private Verweise enthält.
- [ ] AC-2: Takt-Tests gegen dieses Skript (Erfolg, Fehlerfälle, Sperre, Standardpfade).
- [ ] AC-3: mit URL-Variable genau ein Ping, ohne sie keiner.
- [ ] AC-4: dieselbe Testdatei, übersprungen nur ohne `flock`.
- [ ] AC-5: Einrichtungstest auf leerem Home: erster Lauf des Skripts aus einem Plugin-Ordner legt den eigenen Checkout an; die Cron-Zeile wird aus `docs/dirigent.md` gelesen, unter Cron-Umgebung (`PATH=/usr/bin:/bin`) ausgeführt und muss Erfolgsstempel und Protokoll erzeugen. Die Doku nennt alle Voraussetzungen.

## Definition of Done

- Alle Akzeptanzkriterien sind durch automatische Tests oder die Doku belegt, die Testsuite ist grün.
- CHANGELOG und Version sind nachgezogen, die neue Version ist veröffentlicht.
