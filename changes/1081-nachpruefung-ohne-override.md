bump: minor

### Changed — Nachprüfung ohne override (#1081)

- Nach dem zweiten BROKEN folgt genau eine enge Nachprüfung der behobenen Befunde („Auto-Nachprüfung der behobenen Befunde“, Claude führt sie selbst aus); `agent_spawn_gate` lässt diesen dritten Start ohne `override` zu. Betrifft ein Befund Produktumfang oder sichtbares Verhalten, fragt die Sitzung stattdessen den PO.
- Ab dem dritten BROKEN (oder einem anderen Urteil als BROKEN/VERIFIED nach zwei BROKEN) sperrt das Gate; die Meldung verweist auf die Entscheidung des Leitstands, ohne Leitstand an den PO in Alltagssprache. `override` bleibt allein das Wort des PO, keine Sitzung tippt es.
- Eine eigene Änderung nach VERIFIED (geprüfte Datei geändert oder ungeprüfte Code-Datei hinzugekommen) öffnet bei genau einem VERIFIED die Nachprüfung wie ein neuer Hauptstand (#1006); laufender Rebase, ungelöste Dateien oder fehlende Prüfbasis öffnen nichts.
- Regelwortlaut in CLAUDE.md („Adversary-Limit“), 50-implement, pruefen, Rollen- und Architektur-Doku angeglichen.
