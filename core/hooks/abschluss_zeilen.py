"""#1767: Programmcode wird nur mit `Rot vorher:` und `Benutzt:` im PR-Text zusammengefuehrt.

Leitplanke gegen Vergessen, keine Pruefung auf Taeuschung (#734): genutzt von
`scripts/ship.py` und von `bash_gate.py` (`gh pr merge`). Ist der PR nicht
lesbar, haelt nichts an. Abschalten je Projekt: `abschluss_zeilen: false`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ZEILEN = ("Rot vorher", "Benutzt")

BEISPIEL = ("  Rot vorher: test_export_leer -> AssertionError: 0 != 3\n"
            "  Benutzt: ![Export](https://github.com/<owner>/<repo>/blob/<sha>/<pfad>?raw=true)\n"
            "  (`entfällt, weil …` ist als Inhalt erlaubt.)")

# Ohne Programmcode: Doku, Konfiguration, Daten, Bilder, Release.
_OHNE_CODE_ORDNER = ("docs/", "changes/", ".github/")
_OHNE_CODE_ENDUNGEN = {
    ".md", ".txt", ".rst", ".yml", ".yaml", ".json", ".toml", ".ini", ".cfg", ".lock",
    ".csv", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".pdf",
}
_OHNE_CODE_NAMEN = {"LICENSE", "VERSION", ".gitignore", ".gitattributes"}


def _hat_zeile(body: str, name: str) -> bool:
    return bool(re.search(rf"^[ \t>*_-]*{name}[*_`]*:[*_`]*[ \t]*[^\s*_`]", body,
                          re.IGNORECASE | re.MULTILINE))


def _ist_code(path: str) -> bool:
    p = Path(path)
    return not (path.startswith(_OHNE_CODE_ORDNER) or p.name in _OHNE_CODE_NAMEN
                or p.suffix.lower() in _OHNE_CODE_ENDUNGEN)


def aktiv() -> bool:
    try:
        from config_loader import load_config
        wert = load_config().get("abschluss_zeilen", True)
    except Exception:
        return True
    if isinstance(wert, dict):
        wert = wert.get("enabled", True)
    return wert is not False


def hindernis(selektor: "str | None", gh, repo: "str | None" = None) -> "str | None":
    """Meldung, warum der PR nicht zusammengefuehrt wird; None = frei.

    `gh(*args)` liefert ein CompletedProcess; `selektor` None = PR des Zweigs.
    """
    if not aktiv():
        return None
    args = ["pr", "view", *([selektor] if selektor else []), *(["-R", repo] if repo else [])]
    try:
        res = gh(*args, "--json", "body,files,changedFiles")
        data = json.loads(res.stdout) if res.returncode == 0 else {}
        files = [str(f["path"]) for f in data.get("files") or []]
        body = str(data.get("body") or "")
        unvollstaendig = int(data.get("changedFiles") or 0) > len(files)
    except Exception:
        return None
    if not unvollstaendig and not any(_ist_code(f) for f in files):
        return None
    fehlt = [f"`{n}:`" for n in ZEILEN if not _hat_zeile(body, n)]
    if not fehlt:
        return None
    return (f"Im PR-Text fehlt {' und '.join(fehlt)} (#1767): nicht zusammengeführt.\n"
            f"Beide Zeilen mit Inhalt in den PR-Text (`gh pr edit`), dann erneut:\n{BEISPIEL}")


# --- `gh pr merge` in einem Bash-Befehl ---------------------------------------

_UMLEITUNG = re.compile(r"\d?>&\d|&?\d?>>?[ \t]*[^\s;&|]+")
_WERT_FLAGS = {"-t", "--subject", "-b", "--body", "-F", "--body-file", "-A",
               "--author-email", "--match-head-commit"}
_KEIN_MERGE = {"--help", "-h", "--disable-auto"}


def _merge_ziel(args: list) -> "tuple[str | None, str | None] | None":
    """(Selektor, Repo) aus den Argumenten hinter `gh pr merge`; None = kein Merge."""
    selektor = repo = None
    it = iter(args)
    for tok in it:
        if tok in _KEIN_MERGE:
            return None
        if tok in {"-R", "--repo"}:
            repo = next(it, None)
        elif tok.startswith("--repo="):
            repo = tok.split("=", 1)[1]
        elif tok in _WERT_FLAGS:
            next(it, None)
        elif not tok.startswith("-") and selektor is None:
            selektor = tok
    return selektor, repo


def befehl_hindernis(command: str, cwd: Path) -> "str | None":
    """Wie `hindernis`, fuer jedes `gh pr merge` eines Befehls (`cd` davor zaehlt)."""
    if "merge" not in command:
        return None
    import subprocess
    from hook_utils import _git_segments

    for seg in _git_segments(_UMLEITUNG.sub(" ", command)) or []:
        if seg[:1] == ["cd"] and len(seg) > 1:
            ziel = cwd / Path(seg[1]).expanduser()
            cwd = ziel if ziel.is_dir() else cwd
            continue
        i = next((k for k in range(len(seg) - 2) if Path(seg[k]).name == "gh"
                  and seg[k + 1:k + 3] == ["pr", "merge"]), None)
        ziel = None if i is None else _merge_ziel(seg[i + 3:])
        if ziel is None:
            continue
        meldung = hindernis(ziel[0], lambda *a: subprocess.run(
            ["gh", *a], cwd=cwd, capture_output=True, text=True, timeout=15,
            stdin=subprocess.DEVNULL), ziel[1])
        if meldung:
            return meldung
    return None
