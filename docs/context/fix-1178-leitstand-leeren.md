# Analyse #1178: Selbst-Leeren beim Leitstand (Stand 19.12.2026, 17:50 MEZ)

Umfang: Soll und Fertig-wenn aus dem Issue-Kommentar vom 19.12.2026, 16:41 UTC. Code: `core/hooks/herdr_kontext.py`, Tests: `tests/test_herdr_kontext_1178.py`.

## Befund aus dem Betrieb (iMac, nur gelesen)

- Ursache 3 ist anders als im Kommentar vermutet: Um 16:04:52 **wurde** t6f geleert. Das Transkript `25717f70…` beginnt mit `/clear` um 16:04:52,5, die Marke `t6f.geleert` trägt dieselbe Sekunde. `hc keys enter` meldete trotzdem einen Fehler, also wurde der Fortsetzungsauftrag nie gesendet. Der Leitstand stand leer da, bis der PO um 16:05:42 schrieb. Warum `hc` einen Fehler meldete, ist offen (Fehlertext wurde nicht protokolliert).
- Ersatzsitzungen um 17:31 (t6n) und 17:41 (t6p), während der PO in t6f weiterschrieb. t6p ist jetzt der Leitstand.
- Vierte Hürde: Nach „❗ Du: …“ meldet `herdr_needs_you.py` das Terminal als `blocked` (`status.app == "openspec"`). `_warte_fertig` und `_leeren` brechen bei `blocked` ab, `hc send` verweigert (Exit 9) ohne `--force`. Nur `_wartet` zu lockern reicht also nicht.

## Stand #1205 (nichts doppelt bauen)

PR #1296 (4.93.0, offen) legt Entscheidungen als Label `openspec.frage.<Unixzeit>` am Terminal ab; Labels überleben `/clear`. Er ändert `core/agents/leitstand.md`, `entscheidungen.js`, `docs/bedienung.md`, CHANGELOG und Version, nicht `herdr_kontext.py` oder `herdr_needs_you.py`. Vor dem Ausliefern auf dessen Stand aufsetzen und die nächste Version nehmen. Im Text von #1296 steht „Closes #1205“, obwohl die Messreihe dort offen ist.

## Entwurf

1. **Offene Entscheidung:** Trägt das eigene Terminal `openspec.rolle=leitstand` (`hc get`), hält `_wartet` das Leeren nicht auf. Für alle anderen Sitzungen bleibt es wie heute. Im Helfer zählt für den Leitstand `blocked` mit `status.app == "openspec"` als ruhend; ein echter Dialog von Claude Code nie.
2. **Entscheidung im Stand:** Der Hook hängt die letzte Antwort an den PO wörtlich und die Labels `openspec.frage.*` an den gesicherten Stand an (Regel, nicht Modell). Der Auftrag nach dem Leeren sagt: Die Entscheidung ist offen, nicht selbst entscheiden, Frage als letzte Zeile „❗ Du: …“ wiederholen, dann auf die Antwort des PO warten.
3. **Frischer Stand:** Ein Stand gilt für genau einen Versuch und nur, wenn seit der letzten Eingabe geschrieben. Sonst fragt das nächste Zugende einmal neu nach. Achtung: `leeren_starten` (`handoff --same`) läuft mitten im Zug, das Stop-Ereignis desselben Zugs darf diesen Helfer nicht abbrechen.
4. **`enter` mit Fehlermeldung:** Trotzdem auf `SessionStart` (source=clear) warten. Kam er, Auftrag senden; kam er nicht, `/clear` zurücknehmen. Fehlertext und Exit-Code von `hc` ins Protokoll. `hc send` nur bei Exit 9 (blocked) wiederholen, sonst nie (könnte angekommen sein).
5. **Nach jedem Fehlschlag** neuer Versuch beim nächsten Zugende.
6. **PO tippt:** Bei Text in der Eingabezeile keine Taste und keine sofortige Ersatzsitzung. Weiter beobachten; wird die Zeile leer, leeren. Ersatzsitzung nur, wenn der Text 10 Minuten unverändert steht (`OPENSPEC_KONTEXT_RUHE`, Tests 0) und keine Entscheidung offen ist. Unlesbarer oder fehlender Bildschirm: gleicher Weg. Bildschirm außerhalb der Sperre lesen, Marke danach unter der Sperre prüfen.
7. **`uebergeben`** speichert die Terminal-ID der Ersatzsitzung und gilt nur, solange sie lebt (`hc get`). Eine Eingabe in der alten Sitzung hebt es auf; die Ersatzsitzung bekommt losgelöst die Nachricht, dass sie nicht mehr zuständig ist und ihren Stand melden soll.

Alternative, verworfen: Leitstand schreibt bei offener Entscheidung kein „❗ Du“. Dann fiele die Anzeige „wartet auf dich“ weg (#1205).

Bestehende Tests, die sich bewusst ändern: `test_after_abort_by_new_input_next_stop_starts_helper_again` (neuer Stand nötig), AC-5-Tests (Ruhezeit 0). Anpassen: Anleitung `docs/bedienung.md`, CHANGELOG, Version.
