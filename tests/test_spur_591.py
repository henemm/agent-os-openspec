"""Spur als Stufe 3 des naechsten Vorschlags (Issue #591, Teil B von #589).

Spec: docs/specs/feat-591-spur.md (AC-1 bis AC-14).

Vertraege, die diese Tests festlegen (die Spec laesst sie offen, der Test entscheidet):

- Fundort der Namensregel: `hook_utils.normalize_spur(value) -> str | None`
  (`[a-z0-9-]`, ohne Rand-/Doppel-Bindestriche, hoechstens 40 Zeichen; ungueltig -> None).
- `hook_utils._normalize_auftrag(raw)` liefert immer den Schluessel `spur` (str, "" = keine).
- CLI `workflow.py spur [NAME | --clear]`: stdout ist GENAU eine Zeile
  `SPUR=<name>` bzw. `SPUR=none` (Kill-Switch: genau `SPUR=disabled`). Ungueltiger
  Name: Exit 1, stderr enthaelt "usage" (gross/klein egal), keine Schreibung.
  `spur` steht in `COMMANDS` (also auch per `batch` erreichbar).
- `queue add ... --spur NAME`: `--spur` ohne Wert oder mit ungueltigem Namen ->
  Exit 1, Usage auf stderr, keine Schreibung. `_print_queue` gibt eine Zeile
  `SPUR=<name>|none` aus (Position frei).
- `next_suggestion.choose(raw, done, claimed, spur=...)`: Stufe `source="spur"`,
  `SOURCE_TEXT["spur"] == "gleiche Spur"`, `reason == "gleiche Spur: <title>"`;
  `spur=None` und `spur=""` gelten als "keine Spur".
- `workflow.cached_suggestion` und `workflow._refresh_suggestion` reichen die Spur an
  `next_suggestion.choose` durch (als Keyword `spur=` oder viertes Positionsargument).
- Seitenleiste: `herdr_bridge.TOKEN_NAMES` enthaelt `spur`; `build_report(data)["tokens"]
  ["spur"]` ist der Spurname aus dem Auftrag oder "" (wie `next`), gemeldet als
  `--token spur=<name>` bzw. `--token spur=`; `clear()` sendet `--clear-token spur`.
  Die Spur kommt ueber `hook_utils.read_auftrag` (bzw. dessen Import in `workflow`);
  wirft der Leser, bleibt der Report bestehen und das Token leer (fail-open).
  `herdr_bridge.py` enthaelt keinen Schreibpfad (`write_auftrag`, `auftrag_set_spur`).

Kein Netz: `gh` ist der Stub aus tests/test_naechster_vorschlag_589.py, der jeden
Aufruf protokolliert. Neue Funktionen werden erst im Testkoerper (bzw. im
Subprozess) angesprochen: Fehlendes erscheint als Test-FAIL, nicht als
Collection-Error. TestRegression (AC-14) ist bewusst schon vor der Umsetzung
gruen: sie haelt das heutige Verhalten ohne Spur fest und blendet nur die neuen
`SPUR=`-Zeilen bzw. das leere Token aus.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_auftrag_551 import (  # noqa: E402
    AUTARK_SUFFIX, KILL_CFG, _auftrag_path, _cli, _data, _env, _hu, _kv, _plain_project,
    _read_auftrag, _write_auftrag,
)
from test_naechster_vorschlag_589 import (  # noqa: E402
    DONE, EXPECT, HOOKS_DIR, MS3, MS_EARLY, MS_LATE, REPO_ROOT, SKILLS_DIR, COMMANDS_DIR,
    _base_raw, _calls, _case, _iss, _ns, _plan_tail, _raw, _section, _suggest_line, _world,
)
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)

SPUR_N = 650
OTHER_N = 670
WAIT = ("⏳ Läuft noch: Claude startet #{n} aus deinem Auftrag. "
        "Du musst nichts tun, ich melde mich.")
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
OLD_TOKENS = {"workflow", "issue", "phase", "step", "next", "state"}


# --- Helfer ------------------------------------------------------------------

def _spur_world(kind: str = "related", spur: str = "thema") -> dict:
    """Welt aus #589 plus ein Issue mit `spur:<spur>` und eines mit `spur:anders`."""
    fx = _world(kind)
    fx["issues"] = fx["issues"] + [
        _iss(SPUR_N, "Naechster Schritt der Reihe", labels=[f"spur:{spur}"]),
        _iss(OTHER_N, "Andere Reihe", labels=["spur:anders"]),
    ]
    return fx


def _spur_case(tmp_path: Path, label: str, kind: str = "related"):
    proj, log, env = _case(tmp_path, label, kind=kind)
    Path(env["GH_FIXTURES"]).write_text(json.dumps(_spur_world(kind)))
    return proj, log, env


def _write_spur_auftrag(root: Path, issues, spur, autark: bool = False,
                        note: str = "") -> Path:
    path = _write_auftrag(root, issues, autark=autark, note=note)
    data = json.loads(path.read_text())
    data["spur"] = spur
    path.write_text(json.dumps(data))
    return path


def _py(proj: Path, code: str, env: "dict | None" = None):
    """Python-Schnipsel im Projekt (frischer Config-Cache); letzte stdout-Zeile als JSON."""
    prelude = f"import json, sys\nsys.path.insert(0, {str(HOOKS_DIR)!r})\n"
    res = subprocess.run([sys.executable, "-c", prelude + code], capture_output=True,
                         text=True, env=env if env is not None else _env(proj),
                         cwd=str(proj), timeout=60)
    assert res.returncode == 0, (res.stdout, res.stderr)
    return json.loads(res.stdout.strip().splitlines()[-1])


def _report(proj: Path, data: dict, env: "dict | None" = None):
    return _py(proj, ("import herdr_bridge\n"
                      f"rep = herdr_bridge.build_report({data!r})\n"
                      "print(json.dumps({'rep': rep, 'names': list(herdr_bridge.TOKEN_NAMES)}))\n"),
               env=env)


def _no_spur(lines: list) -> list:
    return [ln for ln in lines if not ln.startswith("SPUR=")]


# --- AC-1 ----------------------------------------------------------------------

class TestNamensregel:
    def test_normalisierung_und_ungueltige_werte(self):
        hu = _hu()
        cases = {
            "  Mein Thema_2 ": "mein-thema-2",
            "Mein Thema": "mein-thema",
            "a_b c": "a-b-c",
            "Fix #591: Spur!": "fix-591-spur",
            "spur:release-1": "release-1",
            "spur:Mein Thema": "mein-thema",
            "a--b---c": "a-b-c",
            "--x--": "x",
            "  - x _ y -  ": "x-y",
            "x" * 50: "x" * 40,
            "a" * 39 + " bcd": "a" * 39,      # Schnitt nach 40 -> Rand erneut gestrippt
            "thema": "thema",
        }
        for raw, want in cases.items():
            got = hu.normalize_spur(raw)
            assert got == want, (raw, got, want)
            assert NAME_RE.match(got) and len(got) <= 40, (raw, got)
            assert hu.normalize_spur(got) == got, ("nicht idempotent", raw, got)

        for bad in ("", "   ", "!!!", "--", "spur:", "spur:!!", "Ä Ö ü", None, 5, 1.5,
                    True, ["x"], {"x": 1}):
            assert hu.normalize_spur(bad) is None, bad


# --- AC-2 ----------------------------------------------------------------------


# --- AC-3, AC-4 -------------------------------------------------------------------


# --- AC-5 ----------------------------------------------------------------------------


# --- AC-6, AC-7 ------------------------------------------------------------------------


# --- AC-8 ---------------------------------------------------------------------------

SPY = ("import next_suggestion, workflow\n"
       "seen = []\n"
       "orig = next_suggestion.choose\n"
       "def spy(*a, **kw):\n"
       "    seen.append(kw['spur'] if 'spur' in kw else (a[3] if len(a) > 3 else None))\n"
       "    return orig(*a, **kw)\n"
       "next_suggestion.choose = spy\n")


# --- AC-9 ------------------------------------------------------------------------------


# --- AC-10 -----------------------------------------------------------------------------


# --- AC-11 ------------------------------------------------------------------------------

class TestHerdrAnzeige:
    def test_token_spur_nur_anzeige_fail_open(self, tmp_path):
        data = _data(phase="phase6_implement")

        mit = _plain_project(tmp_path / "mit")
        path = _write_spur_auftrag(mit, [(548, "open")], "mein-thema")
        before = path.read_bytes()
        got = _report(mit, data)
        assert "spur" in got["names"], got["names"]
        assert got["rep"] is not None, got
        assert set(got["rep"]["tokens"]) == set(got["names"]), got
        assert got["rep"]["tokens"]["spur"] == "mein-thema", got
        assert path.read_bytes() == before

        for label, setup in (("ohne-spur", lambda p: _write_auftrag(p, [(548, "open")])),
                             ("ohne-auftrag", lambda p: None),
                             ("kaputt", lambda p: _auftrag_path(p).write_text("{kaputt"))):
            proj = _plain_project(tmp_path / label)
            setup(proj)
            got = _report(proj, data)
            assert got["rep"] is not None, (label, got)
            assert got["rep"]["tokens"].get("spur") == "", (label, got)

        # Leser wirft: Report bleibt, Token leer
        got = _py(mit, (
            "import hook_utils\n"
            "def boom(*a, **k):\n"
            "    raise RuntimeError('kaputt')\n"
            "hook_utils.read_auftrag = boom\n"
            "import workflow, herdr_bridge\n"
            "workflow.read_auftrag = boom\n"
            f"rep = herdr_bridge.build_report({data!r})\n"
            "print(json.dumps(rep))\n"))
        assert got is not None, "build_report bleibt fail-open"
        assert got["tokens"].get("spur") == "", got

        # #1386: die Meldung per `pane report-metadata` (altes herdr) ist entfernt; die neue
        # App zeigt die Spur nicht als Label, `build_report` liefert das Token weiter
        assert path.read_bytes() == before, "herdr schreibt nie in den Auftrag"

        src = (HOOKS_DIR / "herdr_bridge.py").read_text(encoding="utf-8")
        for writer in ("write_auftrag", "auftrag_set_spur", "auftrag_mark_done"):
            assert writer not in src, writer


# --- AC-12, AC-13 ------------------------------------------------------------------------

class TestDokumentation:
    def test_skill_synchron(self):
        # #1711: der neue /00-intake nennt die Spur nicht mehr; Skill-Sync bleibt geprueft.
        res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                              "--check"], capture_output=True, text=True,
                             cwd=str(REPO_ROOT), timeout=60)
        assert res.returncode == 0, (res.stdout, res.stderr)

    def test_changelog_nennt_591(self):
        # #817: ohne [Unreleased]-Anker, ### Added und Zeilenanfang; tragend bleibt
        # die Spur. Oberster Abschnitt == plugin.json prueft zentral
        # tests/test_readme_version_195.py.
        assert_changelog_mentions(591, "spur")


# --- AC-14 --------------------------------------------------------------------------------

