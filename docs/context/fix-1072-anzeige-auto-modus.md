# Context: fix-1072-anzeige-auto-modus (Issue #1072, Epic #1060)

## Ziel
Im Auto-Modus verlangt keine Anzeige vom PO einen Slash-Befehl, den Claude selbst
ausführt. Fehlgeschlagene Auslieferung: ⏳ „Claude behebt …“, ein neuerer
Wartevermerk geht vor. ❗ nur bei Entscheidung, Freigabe, `override`. Ruht die
Sitzung, stößt der Dirigent genau einmal an. `manual` bleibt unverändert.

## Fundstellen (`core/hooks/workflow.py`)
| Stelle | Heute |
|---|---|
| `end_state` 741-782 | eine Quelle für Leiste, Fußzeile, Token; bei `failed` wird `waiting_on` übergangen (772-781) |
| `_end_state_ship` 541-564 | `failed` immer ❗ `/60-validate #N`, `auto_mode` unbeachtet |
| `_end_state_final` 575-616 | Deploy `failed` immer ❗ `/70-deploy #N`; Deploy offen ohne `autonomous` ❗ `/70-deploy` |
| `_end_state_shipped` 673-680 (#1015) | ❗ mit Befehl, auch im Auto-Modus; Aufruf ohne `auto_mode` |
| `_end_state_steps` 683-700 | im Auto-Modus schon ⏳, außer `/00-intake` |
| `_end_state_queue` 714-719 | nicht autark ❗ `/00-intake #N` |
| `_ship_write` ~6166-6191 | setzt `ship_at`; räumt `waiting_on` nur bei done/skipped |
| `cmd_waiting` 6395-6425 | setzt `waiting_at` (Vergleich „neuer als Fehlschlag“ möglich) |

## Abnehmer
- `render_plan` (907-930), `cmd_endstate` (6706-6750)
- `herdr_bridge.py` `build_report` 268-312: Tokens `state` (`du`) und `next`
- `footer_gate.py` 210-291: prüft „❗ Du:“-Befehl gegen `expected_footer_command` (aus `next_step`, nicht aus `end_state`)

## Dirigent
- `dirigent.py` `stehend()` 116-119: nur wenn `next` mit `/` beginnt; `_anstoss_aktion` 139-152: nach 5 min einmal je `next`, danach `melden_haenger` → Fragesitzung
- `dirigent_dienst.py` `_anstossen` 363-378: sendet nur Slash-Befehle
- Folge: ein bloßes ⏳ ohne Befehl im Token `next` würde das Anstoßen abschalten. Der Befehl muss für den Dirigenten erhalten bleiben (`cmd` in `end_state`, wie in Zeile 698), und `wartet`/Hintergrundlauf muss das Anstoßen unterdrücken.

## Tests, die das heutige Verhalten festschreiben
- `tests/test_plan_kopf_und_auslieferung_612.py` 398-442, 588-602 (failed → ❗, `du`)
- `tests/test_endzustand_550.py` 202-222 (Deploy failed autonom → ❗)
- Verwandt: `test_du_zeile_773.py`, `test_ship_endstate_1015.py`, `test_ship_waiting_1011.py`, `test_dirigent_anstossen_913.py`

## Specs und Doku
- `docs/specs/fast/fix-773-du-zeile.md` nahm Fehlschläge ausdrücklich als „echter PO-Punkt“ aus; #1072 kippt diese Entscheidung.
- `docs/specs/fast/endstand-nach-auslieferung-1015.md`, `docs/specs/modules/eskalation-nach-auslieferung.md` (#1038)
- `docs/bedienung.md` 68-72, `docs/dirigent.md` 31-40

## Risiken
- Ein `manual`-Lauf darf sich nicht ändern (auch Deploy-Pfad).
- Wiederholt fehlschlagende Auslieferung darf nicht endlos angestoßen werden (`dirigent_wiederholung.py`: Schwelle 10 je 60 min).
- Ein alter Wartevermerk von vor dem Fehlschlag darf den Fehlschlag nicht verdecken.

## Analysis

**Art:** Bug. Nachgestellt am 2026-12-17: `ship_status: failed` im Auto-Modus ergibt
„❗ Du: /60-validate …“, auch mit neuerem Wartevermerk. Ursache ist gewollt gebautes
Verhalten (#612, #773 nahmen Fehlschläge aus), das #1072 kippt.

**Zusatzbefunde:** Eine gescheiterte Auslieferung wird heute nie angestoßen (Phase 8:
Token `next` leer). Ein gescheitertes Deploy sieht der Dirigent gar nicht.

### Varianten
| Variante | App-Dateien | Zeilen | Erfüllt die Kriterien |
|---|---|---|---|
| A nur Text | 1 | ~60 | nein (kein Anstoßen) |
| B A + `next` aus `cmd` + Altersregel | 2 | ~90 | Deploy wird nie angestoßen |
| **C** B + Seitenleisten-Meldung bei Deploy-Fehler | 2 | ~110 | ja |
| D eigener Dirigent-Zustand | 5 | ~180 | ja, hohes Risiko |

### Empfehlung: C (entschieden)
- `end_state`: im Auto-Modus Fehlschlag → ⏳ „Claude behebt …“ mit `cmd`. Ein Vermerk
  geht vor, wenn `waiting_at >= ship_at` bzw. `deploy_at`; ohne `waiting_at` ist er alt.
- `herdr_bridge.build_report`: ⏳ mit `cmd` → Token `next = cmd`, `wartet` leer. Der
  Dirigent bleibt unverändert: einmal anstoßen, dann `melden_haenger`.
- Deploy: ⏳ nur bei `auto_mode` **und** `autonomous`. Ohne `autonomous` ❗ als Frage
  ohne Befehl (ein Anstoß mit `/70-deploy` würde sonst wie eine Freigabe wirken).
- Weitere ❗-Zeilen mit Befehl im Auto-Modus: ausgeliefert-nicht-abgeschlossen → ⏳;
  nächstes Issue (nicht autark) und `/00-intake` → ❗ als Frage ohne Befehl.
- `manual`: unverändert. `footer_gate`: keine Änderung.
- Befehlstexte `60-validate`, `70-deploy` und `docs/bedienung.md`, `docs/dirigent.md`.

### Grenzen
- Sitzungen geschlossener Issues schließt der Dirigent zuerst; dort greift die Abnahme.
- #1038 wird nicht berührt, separat prüfen.
- `ship_note` bleibt wörtlich; Alltagssprache der Gründe in der Spec klären.
- Nachtrag Spec: ohne `deploy.autonomous` bleibt die heutige Zeile mit `/70-deploy` (nur der PO kann dort deployen, #707); ersetzt oben „Frage ohne Befehl“.
