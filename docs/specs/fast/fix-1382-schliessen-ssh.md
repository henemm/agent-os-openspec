---
entity_id: fix-1382-schliessen-ssh
type: bugfix
created: 2026-12-21
status: draft
---

# Übergabe über Rechnergrenzen: Vorgängerin über die neue Herdr-App schließen (#1382)

## Problem

`workflow.py` `_handoff_close_ssh` baut den Schließ-Befehl mit `HERDR_ENV=1` und
`HERDR_BIN_PATH=<leer>`. `handoff --close-prev` antwortet darauf
`CLOSED=no REASON=kein herdr auf diesem Rechner (HERDR_BIN_PATH)`. Ohne diese Variablen
ebenso: über ssh fehlt `HC_TERMINAL_ID`, und `~/.local/bin` liegt nicht im `PATH`.

## Lösung

- `_handoff_close_ssh` setzt keine alten herdr-Variablen mehr. Es übergibt den auf dem
  Quell-Rechner ermittelten absoluten `hc`-Pfad als `OPENSPEC_HC_BIN`.
- `herdr_bridge.close_predecessor` nutzt `OPENSPEC_HC_BIN` (absolut, ausführbar, Name `hc`),
  wenn keine eigene App-Sitzung erkannt wird; es gibt dann keine eigene Sitzung.
- Ohne diese Variable bleibt das Verhalten unverändert.

## Geprüfte Aufrufstellen (`core/hooks/workflow.py`)

Beide Stellen bauen den Befehl mit `_handoff_close_ssh(root, pane, cfg["quelle"])`, `pane` ist in
der neuen App die eigene Terminal-ID; beide sind betroffen und durch die eine Korrektur abgedeckt.

- Z. 8700 `_handoff_start_mac` (Ziel MacBook, neue App): der wirksame Weg.
- Z. 8743 `_handoff_try_remote` (anderes Ziel): der Start selbst läuft noch über das alte herdr,
  scheitert ohne dieses (`kein herdr`) und fällt auf den lokalen Start zurück; der Befehl wird
  dort derzeit nie ausgeführt. Der Start-Weg bleibt bei Epic #1217.

## Scope

Betroffen: `core/hooks/workflow.py`, `core/hooks/herdr_bridge.py`, Test, Notizdatei.

Nicht dabei: der Fernstart über altes herdr und sonstige Reste (Epic #1217), `dirigent_*.py`.

Alternative: `hc`-Pfad in `HERDR_BIN_PATH` mitgeben (nur `workflow.py`). Verworfen, weil es
eine Variable des abgeschalteten Programms weiterführt.

## Acceptance Criteria

- **AC-1:** Der Schließ-Befehl des Fernstarts enthält weder `HERDR_ENV` noch `HERDR_BIN_PATH`, sondern den absoluten `hc`-Pfad des Quell-Rechners als `OPENSPEC_HC_BIN`.
- **AC-2:** Mit dieser Befehlsumgebung, ohne `HC_TERMINAL_ID` und ohne `hc` im `PATH`, beendet `handoff --close-prev <Terminal>` eine ruhende, belegte Vorgängerin per `hc kill` und meldet `CLOSED=yes`.
- **AC-3:** Ohne Übergabe-Beleg wird auch auf diesem Weg nichts geschlossen; der Befehl meldet `CLOSED=no` mit dem Grund `kein Beleg`.
- **AC-4:** Ohne `OPENSPEC_HC_BIN` oder mit unbrauchbarem Wert (relativ, anderer Programmname, nicht ausführbar) bleibt die Antwort `CLOSED=no` wie bisher.
- **AC-5:** Beide Aufrufstellen (`_handoff_start_mac` und `_handoff_try_remote`) übergeben in den Startauftrag den Schließ-Befehl mit `OPENSPEC_HC_BIN` und ohne alte herdr-Variablen; je ein Test belegt das.
- **AC-6:** Echter Lauf: eine selbst angelegte Wegwerf-Sitzung dient als belegte Vorgängerin auf einem Rechner, der erzeugte Befehl schließt sie per ssh vom anderen Rechner aus (`CLOSED=yes`, nicht mehr in `hc ls`); Befehl und Ausgabe stehen als Kommentar in #1382.

## Test Plan

Automatisierte Tests mit einem `hc`-Attrappenskript in einem Temp-Ordner (nie das echte `hc`):
Befehlszeile aus `_handoff_close_ssh` prüfen und `handoff --close-prev` mit genau dieser
Umgebung ausführen.

Echter Lauf (AC-6): Quelle ist der Server, Ziel ein Mac, mit dem Stand dieser Änderung in einem
eigenen Temp-Ordner auf der Quelle. Geschlossen und aufgeräumt werden nur selbst angelegte
Sitzungen und Dateien.

## Definition of Done

Die Tests zu AC-1 bis AC-5 sind erst rot, dann grün, die Vollsuite ist grün, der echte Lauf
(AC-6) ist in #1382 belegt, die Änderung ist veröffentlicht.
