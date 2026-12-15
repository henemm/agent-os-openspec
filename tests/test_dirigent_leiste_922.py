"""#922: Dirigent-Dienst haelt die Seitenleiste je Auftrag (auch unter Cron).

Spec: docs/specs/fast/dirigent-leiste-922.md (AC-1 bis AC-7).
#936 (docs/specs/fast/dirigent-stand-ohne-fenster-936.md): der Dienst legt keine Bereiche mehr
an und ruft kein Leisten-Skript mehr auf; die Tests dazu sind entfernt. Hier bleiben die
Attrappen (auch von #919/#936 genutzt) und das Aufraeumen alter Bereiche.

Vertraege, die diese Tests festlegen:
- Neues Modul `core/hooks/dirigent_leiste.py`; austauschbare I/O-Stelle
  `dirigent_leiste.herdr(argv, timeout=...) -> (exit, stdout)` (zur Laufzeit nachgeschlagen,
  wirft bei fehlendem/haengendem herdr).
- Zuordnung Auftragsschluessel -> Bereich in `zustand.json` unter `leisten`:
  {schluessel: {"ws", "pane", "label"}}; Label beginnt mit `Dirigent `.
- (#922, entfaellt mit #936) Skript-Aufruf mit Umgebung des Bereichs und `--neu ...`.

Alles ueber Attrappen: kein echtes herdr, erfundene Repos und Nummern.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _protokoll, _umgebung  # noqa: E402

REPO = "repo-alpha"

# Attrappe des Leisten-Skripts: lehnt wie das echte ungueltige Filter ab (Exit 2).
SKRIPT = '''#!{python}
import json, os, re, sys
args = sys.argv[1:]
def nein(text):
    print(text, file=sys.stderr)
    sys.exit(2)
if not os.environ.get("HERDR_WORKSPACE_ID") or not os.environ.get("HERDR_PANE_ID"):
    nein("HERDR_WORKSPACE_ID fehlt")
if "--issues" in args:
    nein("unbekannte Option --issues")
for a in args:
    if not a.startswith("--") and not re.fullmatch(r"[A-Za-z0-9_.-]+ #[0-9]+", a):
        nein("ungueltiger Filter: " + a)
with open({log!r}, "a") as f:
    f.write(json.dumps({{"ws": os.environ["HERDR_WORKSPACE_ID"],
                        "pane": os.environ["HERDR_PANE_ID"], "args": args}}) + "\\n")
'''


class Herdr:
    """herdr-Attrappe: Arbeitsbereiche im Speicher, jeder Aufruf protokolliert."""

    def __init__(self):
        self.bereiche, self.aufrufe, self.kaputt, self.zaehler = {}, [], False, 0

    def __call__(self, argv, timeout=15.0):
        argv = list(argv)
        self.aufrufe.append(argv)
        if self.kaputt:
            raise RuntimeError("herdr nicht erreichbar")
        if argv[:2] == ["workspace", "create"]:
            self.zaehler += 1
            ws, pane = f"w{self.zaehler}", f"w{self.zaehler}-1"
            self.bereiche[ws] = argv[argv.index("--label") + 1]
            return 0, json.dumps({"result": {"workspace": {"workspace_id": ws},
                                             "root_pane": {"pane_id": pane}}})
        if argv[:2] == ["workspace", "list"]:
            return 0, json.dumps({"result": {"workspaces": [
                {"workspace_id": w, "label": lab} for w, lab in self.bereiche.items()]}})
        if argv[:2] == ["workspace", "close"]:
            if self.bereiche.pop(argv[2], None) is None:
                return 1, ""
            return 0, json.dumps({"result": {}})
        return 0, json.dumps({"result": {}})

    def creates(self):
        return [a for a in self.aufrufe if a[:2] == ["workspace", "create"]]

    def closes(self):
        return [a[2] for a in self.aufrufe if a[:2] == ["workspace", "close"]]


def _welt(tmp_path, monkeypatch, status=None):
    import dirigent
    import dirigent_leiste
    status = status or {888: "open", 889: "open"}
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status=status)
    for var in ("HERDR_WORKSPACE_ID", "HERDR_PANE_ID"):
        monkeypatch.delenv(var, raising=False)
    herdr = Herdr()
    monkeypatch.setattr(dirigent_leiste, "herdr", herdr)
    aufrufe = tmp_path / "leiste.jsonl"
    skript = tmp_path / "unteraufgaben-seitenleiste.sh"
    skript.write_text(SKRIPT.format(python=sys.executable, log=str(aufrufe)))
    skript.chmod(0o755)
    monkeypatch.setattr(dd, "seitenleiste_skript", lambda: skript, raising=False)
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [])  # keine Start-/Schliess-Aktion
    return dd, ordner, herdr, aufrufe


def _leiste(aufrufe: Path) -> list:
    if not aufrufe.exists():
        return []
    return [json.loads(z) for z in aufrufe.read_text().splitlines() if z.strip()]


def _leisten(ordner: Path) -> dict:
    return json.loads((ordner / "zustand.json").read_text()).get("leisten") or {}


def _ergebnisse(ordner: Path) -> list:
    return [z["ergebnis"] for z in _protokoll(ordner) if z["aktion"]["art"] == "seitenleiste"]


# --- Attrappe, Zustand ----------------------------------------------------------

def test_ac2_attrappe_lehnt_altes_format_ab(tmp_path, monkeypatch):
    import subprocess
    _dd, _ordner, _herdr, aufrufe = _welt(tmp_path, monkeypatch)
    skript = tmp_path / "unteraufgaben-seitenleiste.sh"
    env = {"HERDR_WORKSPACE_ID": "w", "HERDR_PANE_ID": "p", "PATH": "/usr/bin:/bin"}
    for args in (["--issues", f"{REPO}#888"], ["--neu", f"{REPO}#888"], ["--neu", "x #1"]):
        res = subprocess.run([str(skript)] + args, env=env, capture_output=True, text=True)
        assert res.returncode == (0 if args[-1] == "x #1" else 2), args
    assert subprocess.run([str(skript), "--neu", "x #1"], env={"PATH": "/usr/bin:/bin"},
                          capture_output=True).returncode == 2


def test_ac3_zustand_lesen_erhaelt_leisten(tmp_path, monkeypatch):
    dd, ordner, _herdr, _aufrufe = _welt(tmp_path, monkeypatch)
    ordner.mkdir(parents=True, exist_ok=True)
    eintrag = {"k": {"ws": "w9", "pane": "w9-1", "label": "Dirigent x"}}
    (ordner / "zustand.json").write_text(json.dumps({"gestartet": {}, "leisten": eintrag}))
    assert dd._zustand_lesen(JETZT)["leisten"] == eintrag


# --- Alte Bereiche schliessen (#936) ------------------------------------------

def test_ac5_fremdes_label_wird_nie_geschlossen(tmp_path, monkeypatch):
    dd, ordner, herdr, _aufrufe = _welt(tmp_path, monkeypatch)
    ordner.mkdir(parents=True, exist_ok=True)
    herdr.bereiche["w7"] = "Projekt"
    (ordner / "zustand.json").write_text(json.dumps(
        {"gestartet": {}, "leisten": {"kette:x#1>x#2": {"ws": "w7", "pane": "w7-1",
                                                       "label": "Projekt"}}}))
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert "w7" not in herdr.closes() and "w7" in herdr.bereiche


def test_936_herdr_kaputt_beim_schliessen_nur_protokoll(tmp_path, monkeypatch):
    dd, ordner, herdr, _aufrufe = _welt(tmp_path, monkeypatch)
    herdr.kaputt = True
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "zustand.json").write_text(json.dumps(
        {"gestartet": {}, "leisten": {"k": {"ws": "w3", "pane": "w3-1", "label": "Dirigent x"}}}))
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    erg = _ergebnisse(ordner)
    assert len(erg) == 1 and erg[0].startswith("fehler: ")
    assert _leisten(ordner) == {}
