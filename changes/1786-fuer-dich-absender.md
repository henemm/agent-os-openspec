bump: patch

### Fixed — Meldung einer anderen Sitzung hakt keine Frage an dich mehr ab (#1786)

- „Für dich“: Meldungen anderer Sitzungen, die ohne Absenderangabe ankommen (per SSH statt `workflow.py melden` geschickt), haken offene Fragen nicht mehr ab und zählen nicht als deine Frage. Erkannt werden sie an der Terminal-Kennung am Anfang („Von imac/t1ab:“, „#120 (t1ab)“).
- Beginnt eine Eingabe ohne Frage mit einer Ticketnummer, ist die Herkunft unklar: Die offene Frage bleibt stehen, bis du sie abhakst.
- Der Hinweis beim Sitzungsstart nennt für andere Rechner `workflow.py melden`, das den Absender mitschickt.
