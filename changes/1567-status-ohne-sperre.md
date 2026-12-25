bump: patch

### Fixed — Sitzungsstart hinterlässt keine leere Git-Sperre mehr (#1567)
- `session_banner._status()` ruft `git status` mit `--no-optional-locks` auf; ein Abbruch bei Zeitüberschreitung kann keine leere `index.lock` mehr zurücklassen.
