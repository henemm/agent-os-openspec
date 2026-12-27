bump: patch

### Changed — Leitstand füllt freie Plätze nur mit Teilen freigegebener Epics (#1694)

- Startbar ist nur ein offenes Issue ohne Sitzung und ohne Label `ruht`, dessen Epic das Label
  `epic:freigegeben` trägt; die Auslastungsprüfung weckt den Leitstand nur, wenn es solche Teile gibt.
- Jede Wartemeldung nennt die startbaren Teile („startbar: #7, #9“) oder „kein Teil eines
  freigegebenen Epics startbar, nichts zu füllen“.
- `leitstand.md` (Abschnitt „Auslasten“) nennt die Ausnahmen (direkter PO-Auftrag, laufender Ausfall),
  die Epic-Zuordnung jedes neuen Issues und die Ruhe-Regel für selbst angehängte Teile.
