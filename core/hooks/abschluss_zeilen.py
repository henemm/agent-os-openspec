"""#1767: Programmcode wird nur mit `Rot vorher:` und `Benutzt:` im PR-Text zusammengefuehrt.

Leitplanke gegen Vergessen, keine Pruefung auf Taeuschung (#734): genutzt von
`scripts/ship.py` und von `bash_gate.py` (`gh pr merge`). Ist der PR nicht
lesbar, haelt nichts an. Abschalten je Projekt: `abschluss_zeilen: false`.

#1771: Ein vertagter Beleg in `Benutzt:` zaehlt als fehlend. Aendert der PR eine
Oberflaechen-Datei, muss `Benutzt:` ein Bild oder eine Aufzeichnung tragen.
Eigene Muster: `abschluss_zeilen: {oberflaeche: ["ui/*"]}` (`[]` = keine).
"""

from __future__ import annotations

import json
import re
from fnmatch import fnmatchcase
from pathlib import Path

ZEILEN = ("Rot vorher", "Benutzt")

BEISPIEL = ("  Rot vorher: test_export_leer -> AssertionError: 0 != 3\n"
            "  Benutzt: ![Export](https://github.com/<owner>/<repo>/blob/<sha>/<pfad>?raw=true)\n"
            "  (`entfällt, weil …` ist erlaubt, außer bei Änderungen an der Oberfläche.)")

# Ohne Programmcode: Doku, Konfiguration, Daten, Bilder, Release.
_OHNE_CODE_ORDNER = ("docs/", "changes/", ".github/")
_OHNE_CODE_ENDUNGEN = {
    ".md", ".txt", ".rst", ".yml", ".yaml", ".json", ".toml", ".ini", ".cfg", ".lock",
    ".csv", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".pdf",
}
_OHNE_CODE_NAMEN = {"LICENSE", "VERSION", ".gitignore", ".gitattributes"}


def _hat_zeile(body: str, name: str) -> bool:
    return bool(re.search(rf"^[ \t>*_-]*{name}[*_`]*:[*_`]*[ \t]*`*[^\s*_`]", body,
                          re.IGNORECASE | re.MULTILINE))


# #1771: Woerter, mit denen ein Beleg auf spaeter verschoben wird. "offen" und
# "gesperrt" nur im Zusammenhang, sonst hielte ein echter Lauf an.
_VERTAGT = re.compile("|".join((
    r"\bausstehend\w*", r"\bsteht\s+(?:noch\s+)?aus\b", r"(?<!wie )(?<!daraus )\bfolgt\b",
    r"\b(?:nachgereicht|nachzureichen|nachzuholen)\b", r"\bwird\s+(?:noch\s+)?nachge\w+",
    r"\b(?:wird|erst|kommt)\s+später\b", r"^(?:später|tbd|todo|pending)\b",
    r"\bzeigt\s+(?:sich\s+)?erst\b",
    r"\bnach\s+(?:der\s+|dem\s+)?(?:auslieferung|veröffentlichung|release|merge)\b",
    r"\bbeim\s+(?:ersten|nächsten)\s+(?:einsatz|lauf|mal)\b",
    r"\b(?:\w*mac\w*|bildschirm|rechner|gerät)\b[^.;\n]{0,30}\bgesperrt\b",
    r"\bgesperrte[rnm]?\s+(?:i?mac|bildschirm|rechner|gerät)",
    r"\bnicht\s+(?:geprüft|belegt|belegbar|getestet)\b", r"\bungeprüft\b",
    r"(?:beleg|nachweis|aufnahme|aufzeichnung|prüfung|\bac-?\d+)\s+"
    r"(?:(?:ist|bleibt|noch)\s+)*offen\b",
    r"^offen\b(?=\s*(?:[.,;:]|$))",
)), re.IGNORECASE)

# Ein Zitat ist keine Vertagung; ein Bild in Code-Zeichen ist kein Bild.
_CODE_SPANNE = re.compile(r"```.*?```|`[^`\n]*`", re.DOTALL)
_ZITAT = re.compile(r'„[^“\n]*“|"[^"\n]*"|!?\[[^\]\n]*\]\([^)\n]*\)|<[^>\n]*>|https?://\S+')
_BILD = re.compile(r"!\[[^\]\n]*\]\([^)\s]+|<(?:img|video)\s|github\.com/user-attachments/assets/"
                   r"|https?://\S+\.(?:png|jpe?g|gif|webp|mp4|mov|webm)\b", re.IGNORECASE)

OBERFLAECHE = ("core/herdr-app/*", "*.html", "*.css", "*.scss", "*.jsx", "*.tsx", "*.vue",
               "*.svelte", "*.astro", "*.storyboard", "*.xib", "*View.swift", "*Screen.swift",
               "Views/*.swift", "*/Views/*.swift")
_TESTDATEI = re.compile(
    r"(?:^|/)(?:tests?|__tests__)/|Tests?/|Tests?\.swift$|\.(?:test|spec)\.\w+$")


def _benutzt_abschnitte(body: str) -> list:
    """Text hinter jedem `Benutzt:` bis zur naechsten Ueberschrift oder `Rot vorher:`."""
    teile = re.split(r"^[ \t>*_-]*Benutzt[*_`]*:[*_`]*[ \t]*", body,
                     flags=re.IGNORECASE | re.MULTILINE)[1:]
    ende = re.compile(r"^(?:#{1,6}\s|[ \t>*_-]*Rot vorher[*_`]*:)", re.IGNORECASE | re.MULTILINE)
    return [ende.split(t, maxsplit=1)[0] for t in teile]


def _vertagt(body: str) -> "str | None":
    """Das Wort, mit dem ein `Benutzt:`-Absatz den Beleg verschiebt."""
    for abschnitt in _benutzt_abschnitte(body):
        absatz = re.split(r"\n[ \t]*\n", abschnitt.replace("\r", ""), maxsplit=1)[0]
        for zeile in _ZITAT.sub(" ", _CODE_SPANNE.sub(" ", absatz)).split("\n"):
            treffer = _VERTAGT.search(zeile.strip(" \t>*_-"))
            if treffer:
                return treffer.group(0)
    return None


def _ohne_bild(body: str, files: list) -> list:
    """Oberflaechen-Dateien des PR, wenn in `Benutzt:` kein Bild steht."""
    if any(_BILD.search(_CODE_SPANNE.sub(" ", a)) for a in _benutzt_abschnitte(body)):
        return []
    muster = _einstellung().get("oberflaeche", OBERFLAECHE) or ()
    return [f for f in files if _ist_code(f) and not _TESTDATEI.search(f)
            and any(fnmatchcase(f, str(m)) for m in muster)]


def _maengel(body: str, files: list) -> list:
    """Saetze dazu, was an den zwei Zeilen fehlt; leer = in Ordnung."""
    fehlt = [f"`{n}:`" for n in ZEILEN if not _hat_zeile(body, n)]
    maengel = [f"Im PR-Text fehlt {' und '.join(fehlt)} (#1767)."] if fehlt else []
    wort = _vertagt(body)
    if wort:
        maengel.append(f"`Benutzt:` ist vertagt („{wort}“) und zählt als fehlend (#1771): "
                       "erst belegen, dann ausliefern. Geht das nicht, erfährt das der PO.")
    sichtbar = [] if "`Benutzt:`" in fehlt else _ohne_bild(body, files)
    if sichtbar:
        maengel.append(f"Sichtbare Änderung ({', '.join(sichtbar[:3])}): `Benutzt:` braucht ein "
                       "Bild oder eine Aufzeichnung des echten Ablaufs (#1771), "
                       "`entfällt, weil …` genügt nicht.")
    return maengel


def _ist_code(path: str) -> bool:
    p = Path(path)
    return not (path.startswith(_OHNE_CODE_ORDNER) or p.name in _OHNE_CODE_NAMEN
                or p.suffix.lower() in _OHNE_CODE_ENDUNGEN)


def _einstellung() -> dict:
    try:
        from config_loader import load_config
        wert = load_config().get("abschluss_zeilen", True)
    except Exception:
        return {}
    return wert if isinstance(wert, dict) else {"enabled": wert}


def aktiv() -> bool:
    return _einstellung().get("enabled", True) is not False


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
    maengel = _maengel(body, files)
    if not maengel:
        return None
    return ("Nicht zusammengeführt.\n" + "\n".join(maengel) + "\n"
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
