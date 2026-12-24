# Mini-Spec: Übergabe startet genau eine Nachfolgerin (#1504)

Befund (23.12.2026): `herdr_app._anlegen` wertete Exit ≠ 0 von `herdr-app do space.new` als
"nichts angelegt" und startete sofort per `hc run` ein zweites Terminal, obwohl `space.new`
den Bereich trotzdem angelegt hatte (t165 neben t164). Zwei Nachfolgerinnen am selben Worktree.

Alternative (verworfen): Sperre "ein Start je Workflow" über `handoff_same.to`; sie greift
erst nach dem Vermerk, der Doppelstart entsteht aber innerhalb eines einzigen Startaufrufs.

## Acceptance Criteria
- **AC-1:** Given `herdr-app do space.new` meldet Exit ≠ 0, hat aber ein lebendes Terminal im
  selben Ordner mit dem Auftrag im Startbefehl angelegt (angelegt nach dem Aufruf) / When
  `starten` läuft / Then wird dieses Terminal übernommen und `hc run` nicht aufgerufen.
- **AC-2:** Given `space.new` meldet Exit ≠ 0 und es existiert kein solches Terminal / When
  `starten` läuft / Then startet wie bisher genau ein `hc run` im eigenen Bereich.
- **AC-3:** Given ein Terminal mit anderem Auftrag, anderem Ordner, beendetem Zustand oder
  älterer Anlegezeit / When nach gemeldetem Fehler gesucht wird / Then wird es nicht übernommen.
- **AC-4:** Given `space.new` gelingt (Exit 0) oder hängt (Zeitlimit) / When `starten` läuft /
  Then bleibt das Verhalten unverändert (keine Suche, bei Zeitlimit kein zweiter Start).

## Was darf sich nicht aendern
- Erfolgsweg, Zeitlimit-Verhalten und der Rückfall ohne `herdr-app`.

## Inline-Test
- [ ] Stub `STUB_APP=fehler_angelegt` in `tests/test_herdr_app_uebergabe_1116.py`: kein `hc run`, Terminal übernommen
- [ ] Fall `fehler` ohne angelegtes Terminal: genau ein `hc run`
- [ ] Fremdes Terminal (anderer Auftrag/Ordner/beendet/älter) wird nicht übernommen

## Scope
`core/hooks/herdr_app.py` (`_anlegen`, neue Hilfsfunktion zur Suche) und Tests in
`tests/test_herdr_app_uebergabe_1116.py`; höchstens ~35 Zeilen App-Code, keine neue Abhängigkeit,
keine neuen Schlüssel oder Berechtigungen.

## Definition of Done
- [ ] Neue Tests zuerst rot, dann grün; betroffene Tests (`test_herdr_app_uebergabe_1116.py`, `test_feat_696_handoff_same.py`) grün.
- [ ] Notizdatei `changes/1504-uebergabe-doppelstart.md`.

## Test Plan
Stub-Terminalwelt der bestehenden Testdatei: Modus `fehler_angelegt` (Exit 1, Terminal trotzdem
angelegt) und `fehler` (nichts angelegt); Prüfung der Aufrufe in `calls.log`.
