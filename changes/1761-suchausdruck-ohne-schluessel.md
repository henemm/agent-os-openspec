bump: patch

### Fixed — Suchausdruck ohne Schlüssel gilt nicht mehr als eingetragener Schlüssel (#1761)
- `grep -c '^RESEND_API_KEY=' datei.txt; grep -c '^ANDERE=' b.txt` wurde als „hardcoded API key“ abgelehnt, weil das schließende Anführungszeichen des Suchausdrucks als Beginn eines Werts galt. Folgt auf das Anführungszeichen ein Leerraum oder ein Trennzeichen mit weiterem Befehlstext, ist es kein Wert mehr. Dasselbe gilt für „hardcoded password“.
- Ein ausgeschriebener Wert in Anführungszeichen bleibt gesperrt, auch mit Leerzeichen im Wert und auch neben einem Suchausdruck.
