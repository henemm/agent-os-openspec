bump: patch

### Fixed — Starts ohne Fenster tragen das Label herdr.space (#1536)

- Umgebungshinweis und Leitstand-Rolle nennen für Starts ohne Fenster die Form
  `hc run --bg --no-parent --keep --label herdr.space=sp<neu> --label where="<Name> / 1" --cwd <Pfad> claude "<Auftrag>"`;
  ohne `herdr.space` fehlt die Sitzung in der Seitenleiste „Klassisch“.
- `bash_gate` lehnt `hc run --bg … claude` ohne `herdr.space=`-Label ab, auch hinter
  `ssh <rechner> '…'`, und nennt den richtigen Befehl. Erwähnungen in `echo`,
  `git commit -m` und `gh` bleiben frei.
