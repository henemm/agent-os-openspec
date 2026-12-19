"""Ticket-Zusammenfassung in Alltagssprache (Issue #1283).

Spec: docs/specs/fast/issue-1283-ticket-zusammenfassung.md (AC-1 bis AC-6;
AC-7 ist der Echtnachweis am Issue #1283 und wird nicht automatisch geprueft).

Aufbau
------
- Reine Funktionen (`build`, `parse`, `apply`, `validate`) werden direkt aus
  `core/hooks/ticket_zusammenfassung.py` importiert.
- Die CLI laeuft als Subprozess. `gh` ist die Netzgrenze: ein Ersatzprogramm
  (`_FAKE_GH`, Python) liegt in einem eigenen PATH-Verzeichnis, haelt den
  Issue-Text in einer JSON-Datei und protokolliert jeden Aufruf (argv).
- Offline: PATH ohne `gh`, Fake mit Exit 1, Timeout (im Prozess per
  monkeypatch auf `subprocess.run`).
"""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
MODULE_PATH = REPO_ROOT / "core" / "hooks" / "ticket_zusammenfassung.py"
COMMANDS_DIR = REPO_ROOT / "core" / "commands"
SKILLS_DIR = REPO_ROOT / "skills"
SYNC_SKILLS = REPO_ROOT / "scripts" / "sync_skills.py"
DOC = REPO_ROOT / "docs" / "ticket-zusammenfassung.md"

START = "<!-- openspec-zusammenfassung v1 -->"
END = "<!-- /openspec-zusammenfassung -->"


def _mod():
    assert MODULE_PATH.exists(), f"fehlt: {MODULE_PATH}"
    spec = importlib.util.spec_from_file_location("ticket_zusammenfassung_1283", MODULE_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _parts(**kw):
    p = {
        "ziel": "Der PO versteht ein Ticket auf einen Blick.",
        "warum": "Der technische Text ist für Nicht-Programmierer schwer lesbar.",
        "aendert": ["Jedes Ticket bekommt oben eine Zusammenfassung.",
                    "Nach der Freigabe wird sie geschärft."],
        "nicht_dabei": "Nichts Besonderes.",
    }
    p.update(kw)
    return p


# --------------------------------------------------------------------------
# AC-1: Form bauen und lesen (Rundlauf)
# --------------------------------------------------------------------------

def test_build_exact_form():
    m = _mod()
    text = m.build(_parts(aendert=["Punkt eins", "Punkt zwei"], ziel="Z.", warum="W.",
                          nicht_dabei="N."))
    assert text == (
        f"{START}\n"
        "## Zusammenfassung\n"
        "\n"
        "**Ziel:** Z.\n"
        "\n"
        "**Warum:** W.\n"
        "\n"
        "**Was sich ändert:**\n"
        "- Punkt eins\n"
        "- Punkt zwei\n"
        "\n"
        "**Nicht dabei:** N.\n"
        f"{END}"
    ), text


@pytest.mark.parametrize("n", [1, 2, 3])
def test_roundtrip_with_umlauts(n):
    m = _mod()
    parts = _parts(ziel="Größere Übersicht für Ärzte und Öko-Bäuerinnen.",
                   aendert=[f"Änderung Nummer {i} mit ß" for i in range(n)])
    got = m.parse(m.build(parts))
    assert got == parts, got


def test_roundtrip_newlines_become_spaces():
    m = _mod()
    parts = _parts(ziel="Zeile eins\nZeile zwei", warum="A\r\nB",
                   aendert=["Punkt\nmit Umbruch"], nicht_dabei="Nicht\n\ndas.")
    got = m.parse(m.build(parts))
    assert got == {
        "ziel": "Zeile eins Zeile zwei",
        "warum": "A B",
        "aendert": ["Punkt mit Umbruch"],
        "nicht_dabei": "Nicht das.",
    }, got
    assert "\n" not in got["ziel"]


def test_parse_without_block_is_none():
    m = _mod()
    assert m.parse("") is None
    assert m.parse("## Problem\n\nNur Text ohne Block.") is None


def test_parse_block_inside_body_with_crlf():
    m = _mod()
    block = m.build(_parts()).replace("\n", "\r\n")
    body = "Vorspann\r\n\r\n" + block + "\r\n\r\nRest"
    assert m.parse(body) == _parts()


# --------------------------------------------------------------------------
# AC-2: Einfuegen am Anfang
# --------------------------------------------------------------------------

def test_apply_inserts_at_start_body_unchanged():
    m = _mod()
    body = "## Problem\n\nDas ist   der alte Text.\n- [ ] Checkliste\n\nEnde ohne Umbruch"
    out = m.apply(body, _parts())
    block = m.build(_parts())
    assert out.startswith(block)
    assert out[len(block):] == "\n\n" + body
    assert out.endswith(body)


# --------------------------------------------------------------------------
# AC-3: Ersetzen, Doppelblock, Idempotenz
# --------------------------------------------------------------------------

def test_apply_replaces_existing_block_in_place():
    m = _mod()
    old = m.build(_parts(ziel="Altes Ziel."))
    body = "Vorher\n\n" + old + "\n\nRest\n- [x] erledigt"
    new_parts = _parts(ziel="Neues Ziel.", aendert=["Nur ein Punkt"])
    out = m.apply(body, new_parts)
    assert out == "Vorher\n\n" + m.build(new_parts) + "\n\nRest\n- [x] erledigt"
    assert out.count(START) == 1 and out.count(END) == 1
    assert m.parse(out) == new_parts


def test_apply_collapses_double_block():
    m = _mod()
    b1 = m.build(_parts(ziel="Erstes."))
    b2 = m.build(_parts(ziel="Zweites."))
    body = b1 + "\n\nText A\n\n" + b2 + "\n\nText B"
    new_parts = _parts(ziel="Neu.")
    out = m.apply(body, new_parts)
    assert out.count(START) == 1 and out.count(END) == 1, out
    assert out.startswith(m.build(new_parts))
    assert "Text A" in out and "Text B" in out
    assert "Erstes." not in out and "Zweites." not in out
    assert m.parse(out) == new_parts


def test_apply_idempotent():
    m = _mod()
    body = "Text\n\nmehr Text"
    once = m.apply(body, _parts())
    assert m.apply(once, _parts()) == once
    twice_src = m.build(_parts()) + "\n\nA\n\n" + m.build(_parts()) + "\n\nB"
    first = m.apply(twice_src, _parts())
    assert m.apply(first, _parts()) == first


# --------------------------------------------------------------------------
# AC-4: Validierung (Funktion)
# --------------------------------------------------------------------------

@pytest.mark.parametrize("kw, word", [
    ({"ziel": ""}, "Ziel"),
    ({"ziel": "   \n "}, "Ziel"),
    ({"warum": ""}, "Warum"),
    ({"nicht_dabei": ""}, "Nicht dabei"),
    ({"aendert": []}, "Punkt"),
    ({"aendert": ["a", "b", "c", "d"]}, "Punkt"),
    ({"aendert": ["a", ""]}, "Punkt"),
    ({"ziel": "x" * 401}, "400"),
    ({"aendert": ["y" * 401]}, "400"),
])
def test_validate_reports_german_defect(kw, word):
    m = _mod()
    errors = m.validate(_parts(**kw))
    assert errors, kw
    assert any(word in e for e in errors), errors


def test_validate_ok():
    m = _mod()
    assert not m.validate(_parts())
    assert not m.validate(_parts(ziel="x" * 400, aendert=["a", "b", "c"]))


# --------------------------------------------------------------------------
# CLI mit gefaelschtem gh
# --------------------------------------------------------------------------

_FAKE_GH = r'''#!{python}
import json, os, sys
state_path = os.environ["FAKE_GH_STATE"]
with open(state_path, encoding="utf-8") as f:
    state = json.load(f)
with open(os.environ["FAKE_GH_LOG"], "a", encoding="utf-8") as f:
    f.write(json.dumps(sys.argv[1:]) + "\n")
if state.get("mode") == "exit1":
    sys.stderr.write("error connecting to api.github.com\n")
    sys.exit(1)
args = sys.argv[1:]
if args[:2] == ["issue", "view"]:
    n = args[2]
    if n not in state["issues"]:
        sys.stderr.write("issue not found\n"); sys.exit(1)
    print(json.dumps({"body": state["issues"][n]}))
    sys.exit(0)
if args[:2] == ["issue", "edit"]:
    n = args[2]
    i = args.index("--body-file")
    with open(args[i + 1], encoding="utf-8") as f:
        state["issues"][n] = f.read()
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f)
    sys.exit(0)
sys.stderr.write("unsupported: %r\n" % (args,))
sys.exit(2)
'''


class Env:
    def __init__(self, tmp_path: Path, body: str = "Alter Text\n", mode: str = ""):
        self.tmp = tmp_path
        self.bin_gh = tmp_path / "bin_gh"
        self.bin_nogh = tmp_path / "bin_nogh"
        self.bin_gh.mkdir()
        self.bin_nogh.mkdir()
        gh = self.bin_gh / "gh"
        gh.write_text(_FAKE_GH.replace("{python}", sys.executable), encoding="utf-8")
        gh.chmod(0o755)
        self.state = tmp_path / "state.json"
        self.log = tmp_path / "gh.log"
        self.log.write_text("", encoding="utf-8")
        self.state.write_text(json.dumps({"mode": mode, "issues": {"7": body}}),
                              encoding="utf-8")

    def body(self) -> str:
        return json.loads(self.state.read_text(encoding="utf-8"))["issues"]["7"]

    def calls(self):
        return [json.loads(l) for l in self.log.read_text(encoding="utf-8").splitlines() if l]

    def run(self, *args, with_gh=True):
        env = {
            "PATH": str(self.bin_gh if with_gh else self.bin_nogh),
            "FAKE_GH_STATE": str(self.state),
            "FAKE_GH_LOG": str(self.log),
            "HOME": str(self.tmp),
        }
        return subprocess.run([sys.executable, str(MODULE_PATH), *args], cwd=self.tmp,
                              env=env, capture_output=True, text=True, timeout=60)


def _write_args(p):
    args = ["--ziel", p["ziel"], "--warum", p["warum"]]
    for a in p["aendert"]:
        args += ["--aendert", a]
    return args + ["--nicht-dabei", p["nicht_dabei"]]


def _kv(stdout):
    return [l for l in stdout.splitlines() if "=" in l]


def test_cli_read_missing(tmp_path):
    e = Env(tmp_path)
    r = e.run("read", "7")
    assert r.returncode == 0, r.stderr
    assert "ZUSAMMENFASSUNG=fehlt" in r.stdout.splitlines(), r.stdout
    assert ["issue", "view", "7", "--json", "body"] == e.calls()[0][:5]


def test_cli_write_then_read(tmp_path):
    e = Env(tmp_path, body="## Problem\n\nAlter Text\n")
    p = _parts(aendert=["Erstens", "Zweitens", "Drittens"])
    r = e.run("write", "7", *_write_args(p))
    assert r.returncode == 0, r.stderr
    assert "ZUSAMMENFASSUNG=geschrieben" in r.stdout.splitlines(), r.stdout
    assert e.body().endswith("\n\n## Problem\n\nAlter Text\n")
    assert e.body().startswith(START)
    edit = [c for c in e.calls() if c[:2] == ["issue", "edit"]]
    assert len(edit) == 1 and edit[0][2] == "7" and "--body-file" in edit[0]

    r = e.run("read", "7")
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert "ZUSAMMENFASSUNG=vorhanden" in lines, lines
    assert f"ZIEL={p['ziel']}" in lines
    assert f"WARUM={p['warum']}" in lines
    assert [l for l in lines if l.startswith("AENDERT=")] == [
        "AENDERT=Erstens", "AENDERT=Zweitens", "AENDERT=Drittens"]
    assert f"NICHT_DABEI={p['nicht_dabei']}" in lines


def test_cli_write_replace_and_unchanged(tmp_path):
    e = Env(tmp_path, body="Text\n")
    assert e.run("write", "7", *_write_args(_parts())).returncode == 0
    r = e.run("write", "7", *_write_args(_parts(ziel="Neues Ziel.")))
    assert r.returncode == 0, r.stderr
    assert "ZUSAMMENFASSUNG=ersetzt" in r.stdout.splitlines(), r.stdout
    assert e.body().count(START) == 1 and e.body().endswith("\n\nText\n")
    n_edits = len([c for c in e.calls() if c[:2] == ["issue", "edit"]])
    r = e.run("write", "7", *_write_args(_parts(ziel="Neues Ziel.")))
    assert r.returncode == 0, r.stderr
    assert "ZUSAMMENFASSUNG=unveraendert" in r.stdout.splitlines(), r.stdout
    assert len([c for c in e.calls() if c[:2] == ["issue", "edit"]]) == n_edits


@pytest.mark.parametrize("kw, word", [
    ({"ziel": ""}, "Ziel"),
    ({"aendert": ["a", "b", "c", "d"]}, "Punkt"),
    ({"nicht_dabei": "z" * 401}, "400"),
])
def test_cli_write_invalid_exit1_nothing_changed(tmp_path, kw, word):
    e = Env(tmp_path, body="Unberührt\n")
    r = e.run("write", "7", *_write_args(_parts(**kw)))
    assert r.returncode == 1, (r.stdout, r.stderr)
    assert word in (r.stdout + r.stderr), (r.stdout, r.stderr)
    assert e.body() == "Unberührt\n"
    assert not [c for c in e.calls() if c[:2] == ["issue", "edit"]]


def test_cli_write_without_aendert_exit1(tmp_path):
    e = Env(tmp_path, body="Unberührt\n")
    r = e.run("write", "7", "--ziel", "Z", "--warum", "W", "--nicht-dabei", "N")
    assert r.returncode == 1, (r.stdout, r.stderr)
    assert "Punkt" in (r.stdout + r.stderr)
    assert e.body() == "Unberührt\n"


# --------------------------------------------------------------------------
# AC-5: offline
# --------------------------------------------------------------------------

@pytest.mark.parametrize("cmd", ["read", "write"])
def test_cli_offline_without_gh(tmp_path, cmd):
    e = Env(tmp_path)
    args = ["read", "7"] if cmd == "read" else ["write", "7", *_write_args(_parts())]
    r = e.run(*args, with_gh=False)
    assert r.returncode == 0, (r.stdout, r.stderr)
    assert "ZUSAMMENFASSUNG=offline" in r.stdout.splitlines(), r.stdout


@pytest.mark.parametrize("cmd", ["read", "write"])
def test_cli_offline_gh_error(tmp_path, cmd):
    e = Env(tmp_path, mode="exit1")
    args = ["read", "7"] if cmd == "read" else ["write", "7", *_write_args(_parts())]
    r = e.run(*args)
    assert r.returncode == 0, (r.stdout, r.stderr)
    assert "ZUSAMMENFASSUNG=offline" in r.stdout.splitlines(), r.stdout


@pytest.mark.parametrize("cmd", ["read", "write"])
def test_offline_on_timeout(monkeypatch, capsys, cmd):
    m = _mod()
    seen = []

    def fake_run(*a, **kw):
        seen.append(kw.get("timeout"))
        raise subprocess.TimeoutExpired(a[0] if a else kw.get("args"), kw.get("timeout") or 0)

    monkeypatch.setattr(m.subprocess, "run", fake_run)
    argv = ["read", "7"] if cmd == "read" else ["write", "7", *_write_args(_parts())]
    rc = m.main(argv)
    assert rc == 0
    assert "ZUSAMMENFASSUNG=offline" in capsys.readouterr().out.splitlines()
    assert seen and all(t == 20 for t in seen), seen


# --------------------------------------------------------------------------
# AC-6: Befehlstexte, Skills, Doku
# --------------------------------------------------------------------------

def _cmd(name):
    return (COMMANDS_DIR / f"{name}.md").read_text(encoding="utf-8")


def test_intake_names_read_and_writes_only_when_missing():
    text = _cmd("00-intake")
    assert "ticket_zusammenfassung.py read <N>" in text
    assert "ZUSAMMENFASSUNG=fehlt" in text
    assert "ticket_zusammenfassung.py write" in text
    assert "offline" in text
    # Schritt liegt nach 1b
    assert text.index("### 1b.") < text.index("ticket_zusammenfassung.py read")


def test_write_spec_sharpens_after_approval():
    text = _cmd("30-write-spec")
    after = text[text.index("## After Approval"):]
    assert "ticket_zusammenfassung.py write" in after
    assert "ersetzt" in after and "doppelt" in after
    assert "offline" in after


def test_skills_in_sync_and_mention_cli():
    r = subprocess.run([sys.executable, str(SYNC_SKILLS), "--check"], cwd=REPO_ROOT,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    intake = (SKILLS_DIR / "00-intake" / "SKILL.md").read_text(encoding="utf-8")
    spec = (SKILLS_DIR / "30-write-spec" / "SKILL.md").read_text(encoding="utf-8")
    assert "ticket_zusammenfassung.py read" in intake and "ZUSAMMENFASSUNG=fehlt" in intake
    assert "ticket_zusammenfassung.py write" in spec


def test_doc_describes_form():
    text = DOC.read_text(encoding="utf-8")
    for needle in (START, END, "**Ziel:**", "**Warum:**", "**Was sich ändert:**",
                   "**Nicht dabei:**", "#1278", "#1284", "read", "write"):
        assert needle in text, needle
