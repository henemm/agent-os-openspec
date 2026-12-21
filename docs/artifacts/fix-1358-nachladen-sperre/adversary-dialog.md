# Adversary Dialog — fix-1358-nachladen-sperre
Spec: docs/specs/fast/fix-1358-nachladen-sperre.md
Datum: 2026-12-21 15:32

## Checkliste
- [x] **AC-1:** Given ein Lauf hält die Sperre / When ein zweiter Lauf (`run` oder `update`) startet / Then beendet sich der zweite, hinterlässt aber einen Auftrag `plugin_refresh.rerun` (Inhalt `spread` bei `run` ohne `--local-only`, sonst `local`) und schreibt das ins Protokoll
- [x] **AC-2:** Given ein laufender Lauf und ein hinterlegter Auftrag / When die nächste Runde beginnt (oder der Lauf enden würde) / Then löscht er den Auftrag, installiert neu (`do_update`), verteilt bei `spread` erneut auf die anderen Rechner und hat für das neue Ziel wieder die volle Wiederholzeit
- [x] **AC-3:** Given eine installierte neuere Version / When auf andere Rechner verteilt wird / Then wird `core/hooks/plugin_refresh.py` aus dem Installationsordner der höchsten installierten Version kopiert; fehlt er, die eigene Datei
- [x] **AC-4:** Given ein Lauf / When er startet, installiert, verteilt, sendet oder an der Sperre scheitert / Then steht je Schritt eine Zeile mit Uhrzeit in `~/.claude/openspec/plugin_refresh.log`; die Datei bleibt klein (höchstens rund 64 KB, ältere Zeilen fallen weg)
- [x] **AC-5:** Given eine eingerückte Entwurfs-Folgezeile (zwei oder mehr führende Leerzeichen), die auf `… ─` endet / When `_is_rule` sie prüft / Then ist sie keine Trennlinie; die echte Titel-Trennlinie (höchstens ein führendes Leerzeichen) bleibt erkannt
- [x] **AC-6:** Given eine Eingabezeile unter der Titel-Trennlinie `<Titel>… ─` / When `herdr_kontext` die Eingabezeile liest / Then erkennt es sie wie `plugin_refresh` (leer bzw. getippter Text)

## Dialog

### Runde 1
**Adversary:** AC-1, AC-3, AC-4, AC-6 belegt (Tests test_1358_busy_lock_leaves_rerun_order, test_1358_spread_copies_newest_installed_module, test_1358_spread_without_installed_module_copies_own_file, test_1358_log_lines_with_time_and_bounded_size, test_1372_*; 142 passed). Befunde: F001 MEDIUM edge_case: Auftrag geht verloren, wenn er nach dem letzten take_rerun und vor release_lock abgelegt wird. F002 MEDIUM spec_violation: Schlussaufruf handle_rerun installiert/verteilt, lädt aber nicht nach. F003 LOW edge_case: Tab/NBSP-Einzug zählt als Titel-Linie. VERDICT: BROKEN
**Implementierer:** F001/F002: Schlussteil als Schleife `while (kind := take_rerun()) is not None: do_run(...)`, nach release_lock `_respawn_if_pending` (Folgelauf, Datei bleibt liegen). F003: Einzug nur aus echten Leerzeichen. Neue Tests test_1358_f001_final_order_runs_full_reload, test_1358_f002_order_after_release_spawns_follow_up (3 Fälle), test_1358_f003_tab_or_nbsp_indent_is_no_title_rule, test_1372_f003_tab_or_nbsp_indent_is_no_title_rule; zuerst rot (red-adversary.txt), dann 148 passed.
Code reference: core/hooks/plugin_refresh.py:1086
Code reference: core/hooks/plugin_refresh.py:1101
Code reference: core/hooks/plugin_refresh.py:1110
Code reference: core/hooks/plugin_refresh.py:123
Code reference: core/hooks/plugin_refresh.py:903
Code reference: core/hooks/plugin_refresh.py:628
Code reference: core/hooks/herdr_kontext.py:586

### Runde 2
**Adversary:** F001, F002, F003 behoben (plugin_refresh.py:1101-1103, :1109-1121, :628; herdr_kontext.py:586; 148 passed). Neue Angriffe: Endlosschleife while take_rerun — kein Fund (Datei wird gelöscht, do_run legt selbst keinen Auftrag ab); Doppelstart — kein Fund; spawn abwärtskompatibel; ohne Auftrag unverändert; Fehler stumm. F004 LOW edge_case: lesbare, aber nicht löschbare Auftragsdatei könnte eine Kette von Folgeläufen erzeugen (nur bei defektem Dateisystem). VERDICT: VERIFIED
**Implementierer:** F004 als Folge-Issue festgehalten (kein Fix-Loop nach VERIFIED).

## Herkunft der Vorbedingungen

Vorbedingungen stammen aus den Test-Fixtures (World-Fixture mit Fake-claude/hc/ssh); keine Produktivdaten.

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:a5534b71d441541fabb49180b0174235d0a15b12b3851e87d352a932c00ede22  core/hooks/herdr_kontext.py
- sha256:54fa1880927a2b49063ed877641f3ec52e7f2ae520b9b7fb98f4cd3cefda264e  core/hooks/plugin_refresh.py

## Prüfbasis

- base: 2e91a999afdcb967b95be39e1cdfc2270e853786
- blob:b6ffaa36d9afd708d5e908f9aba2c7e97f4b80a7  core/hooks/herdr_kontext.py
- blob:887c1b2a89f1669421e0e87a197d1b6d58ca7608  core/hooks/plugin_refresh.py
- fp:2866e27c4c92fe227342109c36d93f8ee496c4252c4e03f36163e1529000d1b0  core/hooks/herdr_kontext.py
- fp:998a86c1ce7d262444bd14e6b4872aa7ebd3db4b097d94be509e1313aee58d00  core/hooks/plugin_refresh.py
