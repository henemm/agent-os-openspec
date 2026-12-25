bump: patch

### Fixed — Nachprüfung auch für Altdialoge ohne Prüfbasis (#1598)
- Ein vor 4.118.8 gestempelter Adversary-Dialog ohne `## Prüfbasis` ließ die Nachprüfung nie fällig werden (Sackgasse mit Limit #578). Mit genau einem VERIFIED und mindestens einer abweichenden Prüfling-Datei ist sie jetzt fällig; ohne Abweichung oder mit zwei VERIFIED bleibt sie zu.
