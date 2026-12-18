# Mini-Spec: Abnahme kann mit „warten bis <Zeitpunkt>“ enden (#1189)

Teil von #1149, aus #1152 herausgeschnitten (Anforderung aus #1043). Manche Nachweise sind erst ab
einem Zeitpunkt möglich (z. B. nach dem nächsten Cron-Lauf). Heute gilt eine Prüfung ohne
Urteil nach 30 Minuten als „ohne Ergebnis“ und meldet Stillstand.

Lösung: Die Prüfsitzung darf statt eines Urteils einen Kommentar schreiben, dessen erste Zeile
`Abnahme: warten bis <ISO-Zeit mit Zone>` lautet (z. B. `2026-12-19T07:45:00+01:00`). Der
Dirigent wertet diese Zeile in `dirigent_herdr_abnahme._auswerten` selbst aus; `da.ergebnis` und
`da.auftrag_text` bleiben unverändert (der alte Dirigent nutzt sie).

Verworfen: Wartezeit als Label oder im Dirigent-Zustand (geht beim Neustart verloren; GitHub-Kommentar
ist wie alle Marker die einzige Quelle) und eine feste Wartefrist (der Nachweis-Zeitpunkt ist je Aufgabe verschieden).

## Scope
- `core/hooks/dirigent_herdr_abnahme.py`: neuer Stand `wartet`; `_auswerten` bekommt `jetzt` (Vorgabe: aktuelle Zeit); `dha.auftrag` hängt die Option an den Auftragstext; `_sitzungen`/`_gruende` kennen `wartet`.
- `core/hooks/dirigent_herdr.py`: `_planen` (`fertig`) und `_gruende` zählen `wartet` als offen, damit nie „keine Aufgabe startbar“ erscheint.
- `tests/test_dirigent_herdr_1152.py`, `docs/dirigent.md` (Markertabelle, Abschnitt Abnahme), CHANGELOG, Version.

## Acceptance Criteria
- **AC-1:** Given eine Prüfung mit Startmarke und danach ein Kommentar eines Autors mit Schreibrecht, dessen erste Zeile `Abnahme: warten bis <ISO-Zeit mit Zone>` lautet / When `jetzt` vor diesem Zeitpunkt liegt / Then ist der Stand `wartet`: kein neuer Start, keine Meldung „ohne Ergebnis“ und keine Meldung „keine Aufgabe startbar“.
- **AC-2:** Given derselbe Kommentar / When `jetzt` auf oder nach dem Zeitpunkt liegt und kein Urteil folgt / Then ist der Stand `pruefen`: der Dirigent schreibt eine neue Startmarke und startet eine frische Prüfsitzung ohne Handarbeit; der alte Warte-Kommentar zählt danach nicht mehr.
- **AC-3:** Given Stand `wartet` und eine noch lebende, ruhende Prüfsitzung / When die Runde läuft / Then wird sie als „Urteil liegt vor“ beendet; eine nicht ruhende Sitzung bleibt unberührt.
- **AC-4:** Given ein Kommentar `Abnahme: warten bis …` von einem Autor ohne Schreibrecht, mit Zeit ohne Zone oder mit unlesbarer Zeit / When die Runde läuft / Then wird er ignoriert (Stand wie ohne Kommentar: „ohne Ergebnis“ nach 30 Minuten).
- **AC-5:** Given ein Urteil `Abnahme: erreicht` oder `nicht erreicht` nach der Startmarke / When zugleich ein Warte-Kommentar existiert / Then gilt das Urteil, nicht das Warten.
- **AC-6:** Given der Auftrag der Prüfsitzung / When `dha.auftrag` ihn baut / Then enthält er die Option: Ist der Nachweis erst ab einem Zeitpunkt möglich, als erste Zeile `Abnahme: warten bis <ISO-Zeit mit Zone>` kommentieren statt eines Urteils; `da.auftrag_text` selbst bleibt unverändert.
- **AC-7:** Given Stand `wartet` / When der Lagebericht entsteht / Then zählt die Aufgabe als offen (das Epic endet nicht), und es erscheint ein Hinweis „Abnahme von #N wartet bis <Zeit>“ unter den Gründen, nicht unter „Needs you“.

## Was darf sich nicht aendern
- `da.ergebnis`, `da.auftrag_text` und das Verhalten des alten Dirigenten.
- Alle bestehenden Tests in `tests/test_dirigent_herdr_1152.py` bleiben grün (zählt als Nachweis, dass Stände `pruefen`, `laeuft`, `erreicht`, `po` unverändert sind).

## Definition of Done
- Alle ACs durch Tests belegt, Tests zuerst rot, dann grün; `tests/test_dirigent_herdr_1152.py` und die übrigen Dirigent-Tests grün.
- `docs/dirigent.md` beschreibt die neue Markerzeile und das Verhalten; CHANGELOG und Version erhöht.
- Beide Zustände (vor und nach dem Zeitpunkt) sind im Test belegt (Kriterium aus #1189).

## Test Plan
- Reiner Stand (`abnahme_stand`/`_auswerten`): vor Zeitpunkt `wartet`, ab Zeitpunkt `pruefen`, ohne Schreibrecht/ohne Zone/unlesbar ignoriert, Urteil schlägt Warten.
- Runde mit Ersatz-`hc` und Ersatz-gh: vor Zeitpunkt kein Start, kein „ohne Ergebnis“, kein „keine Aufgabe startbar“, Prüfsitzung als „Urteil liegt vor“ beendet; nach Zeitpunkt neue Startmarke und genau eine neue Prüfsitzung.
- Auftrag: `dha.auftrag` enthält die Option, `da.auftrag_text` unverändert.
- Lagebericht (AC-7): Test, dass bei Stand `wartet` der Hinweis „Abnahme von #N wartet bis <Zeit>“ unter den Gründen steht, nicht unter „Needs you“, und das Epic nicht als fertig gilt.
