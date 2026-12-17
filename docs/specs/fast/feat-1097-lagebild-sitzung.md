# Mini-Spec: Leitstand-Sitzung bekommt das Lagebild bei jeder Nachricht (#1097)

## Ansatz

Eigenes Modul `core/hooks/dirigent_sitzung.py`, als weiterer `UserPromptSubmit`-Hook in
`hooks/hooks.json`. **Angemeldet** ist eine Sitzung durch die bestehende Anmeldung des
Vorhabens: `/dirigent` (`auftrag add`) speichert ihren herdr-Bereich als `bereich` in
`auftraege.json`. Leitstand-Sitzung ist, wessen `HERDR_WORKSPACE_ID` dort bei mindestens einem
Vorhaben steht (oder im eigenen Lesestand, für die Fertig-Meldung). Keine zweite Anmeldung.
Weitere Sitzungen im selben Bereich (Nachfolgerin nach einer Übergabe, zweiter Tab) gehören
gewollt dazu: Sie führen dasselbe Vorhaben; Arbeitssitzungen haben je einen eigenen Bereich.
Der Stand kommt nur aus `lagebild.json`. Lesestand je Sitzung (`session_id`) in
`gelesen/<session_id>.json` im Ordner des Dienstes. `dirigent_lagebild.py` wird nicht geändert,
`hinweis()` wird wiederverwendet.

**Zu lang:** Zeilen bzw. Änderungen werden nach Dringlichkeit geordnet (wartet auf dich, hängt
fest, steht, dann der Rest). Nur ganze Einträge; was nicht passt, steht als letzte Zeile
„+N weitere: `dirigent.py lage`". So Zusammengefasstes gilt als gemeldet.

## Acceptance Criteria

- **AC-1:** Given eine Sitzung, deren Bereich bei keinem angemeldeten Vorhaben steht (oder ohne `HERDR_WORKSPACE_ID`, auch auf Rechnern mit bloßer Kopie des Lagebilds) / When der PO eine Nachricht schickt / Then gibt der Hook nichts aus und legt keinen Lesestand an.
- **AC-2:** Given eine Leitstand-Sitzung ohne Lesestand / When die erste Nachricht kommt / Then erhält sie Stand (Uhrzeit) und die Zeilen ihrer eigenen Vorhaben mit Kennung und Zustand, höchstens 1500 Zeichen, Überzähliges als „+N weitere".
- **AC-3:** Given seit der letzten Nachricht hat sich an den eigenen Vorhaben nichts geändert / When die nächste Nachricht kommt / Then erhält die Sitzung genau eine Zeile von höchstens 120 Zeichen; reines Fortschreiten von Uhrzeit, Dauer oder Modell zählt nicht als Änderung.
- **AC-4:** Given Zustand, Phase, Grund oder Warten einer eigenen Aufgabe hat sich geändert / When die nächste Nachricht kommt / Then erhält die Sitzung Stand und die Änderungen seit der letzten Nachricht, höchstens 600 Zeichen, keine Änderung wird zweimal gemeldet, Überzähliges wird als „+N weitere" gezählt.
- **AC-5:** Given das Lagebild enthält Vorhaben und Ereignisse anderer Bereiche / When die Sitzung ihr Bild bekommt / Then kommt davon nichts vor, weder Zeile noch Ereignis noch Zählung.
- **AC-6:** Given ein eigenes Vorhaben ist seit der letzten Nachricht fertig und aus dem Lagebild verschwunden / When die nächste Nachricht kommt / Then meldet der Hook das einmal; bleibt kein eigenes Vorhaben, schweigt er danach.
- **AC-7:** Given eine laut `auftraege.json` angemeldete Leitstand-Sitzung (auch ohne Lesestand) und ein veraltetes (ab 6 Min), stehendes (ab 15 Min), fehlendes oder unlesbares Lagebild / When eine Nachricht kommt / Then nennt die Ausgabe den Hinweis aus `hinweis()` und bricht die Nachricht nie ab (Exit 0, kein Traceback).
- **AC-8:** Given dieselbe `lagebild.json` zum selben Zeitpunkt / When Sitzungs-Hook und `dirigent.py lage` sie lesen / Then nennen beide für jede in der Sitzung gezeigte eigene Aufgabe dieselbe Uhrzeit, Kennung und denselben Zustandstext.
- **AC-9:** Given das Plugin ist geladen / When `hooks/hooks.json` ausgewertet wird / Then ist der neue Hook unter `UserPromptSubmit` mit Zeitgrenze registriert und als Kommando ausführbar.

## Was darf sich nicht ändern

- Der Hook liest nur; er fragt weder GitHub noch herdr und schreibt nur den Lesestand.
- Sitzungen ohne Vorhaben merken nichts vom Hook.
- `lagebild.json`, `dirigent.py lage` und die Seitenleiste bleiben unverändert.

## Manuelle Test-Schritte

Keine für den PO; alles automatisiert.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_dirigent_sitzung_1097.py` deckt AC-1 bis AC-9 ab, Aufruf des Hooks als Prozess mit erfundenen Daten
- [ ] `docs/dirigent.md`, CHANGELOG und Version im selben PR
