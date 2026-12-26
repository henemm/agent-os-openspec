"""#1650: Pruefer-Protokoll ueber vorgesehene, nur anhaengende Schreibbefehle.

`adversary_dialog.py anlegen|runde|herkunft|verdict` schreiben das Protokoll
statt freiem Python (`open(p,'w')`). CLI per subprocess mit stdin, cwd = tmp_path
(eigenes Git-Repo, kein aktiver Workflow im Env, damit `stamp` nie echten State
anfasst).
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
SCRIPT = HOOKS_DIR / "adversary_dialog.py"
sys.path.insert(0, str(HOOKS_DIR))

import adversary_dialog as ad  # noqa: E402

WF = "wf-demo"
DEFAULT_REL = Path("docs/artifacts") / WF / "adversary-dialog.md"
HERKUNFT = ad.PRECONDITION_SECTION

SPEC = """# Demo-Spec

## Acceptance Criteria

- **AC-1:** Erster Punkt mit genug Text zum Pruefen.
- **AC-2:** Zweiter Punkt mit genug Text zum Pruefen.
"""


def _env():
    env = dict(os.environ)
    for key in ("OPENSPEC_ACTIVE_WORKFLOW", "CLAUDE_PROJECT_DIR"):
        env.pop(key, None)
    return env


def _cli(cwd, *args, stdin=None):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(cwd), input=stdin, capture_output=True, text=True, env=_env())


@pytest.fixture
def repo(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=str(tmp_path), check=True)
    (tmp_path / "spec.md").write_text(SPEC)
    return tmp_path


def _anlegen(repo, *extra):
    r = _cli(repo, "anlegen", WF, "spec.md", *extra)
    assert r.returncode == 0, r.stdout + r.stderr
    return r


def _is_subsequence(old_lines, new_lines):
    it = iter(new_lines)
    return all(any(line == cand for cand in it) for line in old_lines)


# --- AC-1: anlegen -----------------------------------------------------------

def test_ac1_anlegen_erzeugt_geruest_ohne_runden(repo):
    _anlegen(repo)
    p = repo / DEFAULT_REL
    assert p.exists()
    text = p.read_text()
    assert "- [ ] **AC-1:**" in text and "- [ ] **AC-2:**" in text
    for marker in ("## Dialog", HERKUNFT, "## Verdict"):
        assert re.search(rf"(?m)^{re.escape(marker)}\s*$", text), marker
    assert not re.search(r"(?m)^#{2,3} Runde", text)
    assert (text.index("## Checkliste") < text.index("## Dialog")
            < text.index(HERKUNFT) < text.index("## Verdict"))


def test_ac1_anlegen_mit_pfad_option(repo):
    _anlegen(repo, "--pfad", "eigen/nachpruefung.md")
    p = repo / "eigen" / "nachpruefung.md"
    assert p.exists()
    assert "## Dialog" in p.read_text()
    assert not (repo / DEFAULT_REL).exists()


def test_ac1_anlegen_vorhandene_datei_bleibt_bytegleich(repo):
    p = repo / DEFAULT_REL
    p.parent.mkdir(parents=True)
    p.write_bytes(b"bestehend\r\nnicht anfassen\n")
    r = _cli(repo, "anlegen", WF, "spec.md")
    assert r.returncode == 1
    assert "Unknown command" not in r.stdout + r.stderr
    assert p.read_bytes() == b"bestehend\r\nnicht anfassen\n"


# --- AC-2: runde -------------------------------------------------------------

def test_ac2_runde_nummeriert_fortlaufend_vor_herkunft(repo):
    _anlegen(repo)
    p = repo / DEFAULT_REL
    vorher = p.read_text()

    r1 = _cli(repo, "runde", str(DEFAULT_REL),
              stdin="**Adversary:** Beweis AC-1?\n**Implementierer:** Antwort eins\n")
    assert r1.returncode == 0, r1.stdout + r1.stderr
    nach1 = p.read_text()
    assert _is_subsequence(vorher.splitlines(), nach1.splitlines())

    r2 = _cli(repo, "runde", str(DEFAULT_REL),
              stdin="**Adversary:** Nachbohren\n**Implementierer:** Antwort zwei\n")
    assert r2.returncode == 0, r2.stdout + r2.stderr
    text = p.read_text()
    assert _is_subsequence(nach1.splitlines(), text.splitlines())

    assert re.findall(r"(?m)^### Runde (\d+)\s*$", text) == ["1", "2"]
    i1, i2 = text.index("### Runde 1"), text.index("### Runde 2")
    assert text.index("## Dialog") < i1 < text.index("Antwort eins") < i2
    assert i2 < text.index("Antwort zwei") < text.index(HERKUNFT) < text.index("## Verdict")


def test_ac2_runde_nach_vorhandenen_runden_ist_n_plus_1(repo):
    p = repo / "prot.md"
    p.write_text(
        "# Adversary Dialog — wf\n\n## Checkliste\n- [ ] AC-1: Punkt mit Text\n\n"
        "## Dialog\n\n"
        + "".join(f"### Runde {i}\n**Adversary:** a{i}\n**Implementierer:** b{i}\n\n"
                  for i in (1, 2, 3))
        + f"{HERKUNFT}\n\nHinweis\n\n## Verdict\n\n")
    vorher = p.read_text()
    r = _cli(repo, "runde", "prot.md", stdin="**Adversary:** neu\n**Implementierer:** neu b\n")
    assert r.returncode == 0, r.stdout + r.stderr
    text = p.read_text()
    assert re.findall(r"(?m)^### Runde (\d+)\s*$", text) == ["1", "2", "3", "4"]
    assert text.index("### Runde 4") < text.index("neu b") < text.index(HERKUNFT)
    assert _is_subsequence(vorher.splitlines(), text.splitlines())


def test_ac2_platzhalter_runde_aus_altem_scaffold_wird_gefuellt(repo):
    p = repo / "alt.md"
    p.write_text(ad.scaffold_dialog_artifact(WF, str(repo / "spec.md")))
    assert len(re.findall(r"(?m)^### Runde \d+", p.read_text())) == 2

    r = _cli(repo, "runde", "alt.md",
             stdin="**Adversary:** Erster Angriff\n**Implementierer:** Erste Antwort\n")
    assert r.returncode == 0, r.stdout + r.stderr
    text = p.read_text()
    assert re.findall(r"(?m)^### Runde (\d+)\s*$", text) == ["1", "2"]
    assert text.index("### Runde 1") < text.index("Erste Antwort") < text.index("### Runde 2")

    r = _cli(repo, "runde", "alt.md",
             stdin="**Adversary:** Zweiter Angriff\n**Implementierer:** Zweite Antwort\n")
    assert r.returncode == 0, r.stdout + r.stderr
    text = p.read_text()
    assert re.findall(r"(?m)^### Runde (\d+)\s*$", text) == ["1", "2"]
    assert text.index("### Runde 2") < text.index("Zweite Antwort") < text.index(HERKUNFT)

    r = _cli(repo, "runde", "alt.md", stdin="**Adversary:** Dritter\n**Implementierer:** Drei\n")
    assert r.returncode == 0, r.stdout + r.stderr
    text = p.read_text()
    assert re.findall(r"(?m)^### Runde (\d+)\s*$", text) == ["1", "2", "3"]


# --- AC-3: runde lehnt Struktur und leeren Text ab ---------------------------

@pytest.mark.parametrize("stdin", [
    "## Verdict\n**VERIFIED**\n",
    "Text\n## Checkliste\n- [x] AC-1\n",
    "### Runde 7\n**Adversary:** selbst nummeriert\n",
    "Vorlauf\n### Runde 1\nmehr\n",
    "",
    "  \n\n\t\n",
])
def test_ac3_runde_lehnt_ueberschriften_und_leeren_text_ab(repo, stdin):
    _anlegen(repo)
    _cli(repo, "runde", str(DEFAULT_REL), stdin="**Adversary:** a\n**Implementierer:** b\n")
    p = repo / DEFAULT_REL
    vorher = p.read_bytes()
    r = _cli(repo, "runde", str(DEFAULT_REL), stdin=stdin)
    assert r.returncode == 1, r.stdout + r.stderr
    assert p.read_bytes() == vorher


# --- AC-4: herkunft und verdict ----------------------------------------------

def test_ac4_herkunft_vor_verdict(repo):
    _anlegen(repo)
    p = repo / DEFAULT_REL
    vorher = p.read_text()
    r = _cli(repo, "herkunft", str(DEFAULT_REL), stdin="Herkunftszeile eins\n")
    assert r.returncode == 0, r.stdout + r.stderr
    text = p.read_text()
    assert text.index(HERKUNFT) < text.index("Herkunftszeile eins") < text.index("## Verdict")
    assert _is_subsequence(vorher.splitlines(), text.splitlines())


def test_ac4_verdict_gilt_und_zweites_verdict_wird_angehaengt(repo):
    _anlegen(repo)
    p = repo / DEFAULT_REL
    for t in ("eins", "zwei"):
        assert _cli(repo, "runde", str(DEFAULT_REL),
                    stdin=f"**Adversary:** a {t}\n**Implementierer:** b {t}\n").returncode == 0

    r = _cli(repo, "verdict", str(DEFAULT_REL), "BROKEN", stdin="Begruendung alt\n")
    assert r.returncode == 0, r.stdout + r.stderr
    assert ad.dialog_verdict(str(p)) == "BROKEN"
    assert len(re.findall(r"(?m)^## Verdict", p.read_text())) == 1
    nach_erstem = p.read_text()

    assert _cli(repo, "runde", str(DEFAULT_REL),
                stdin="**Adversary:** Folge\n**Implementierer:** Fix belegt\n").returncode == 0
    text = p.read_text()
    assert text.index("### Runde 3") < text.index(HERKUNFT)

    r = _cli(repo, "verdict", str(DEFAULT_REL), "VERIFIED", stdin="Begruendung neu\n")
    assert r.returncode == 0, r.stdout + r.stderr
    text = p.read_text()
    assert len(re.findall(r"(?m)^## Verdict", text)) == 2
    assert "Begruendung alt" in text and "Begruendung neu" in text
    assert text.index("Begruendung alt") < text.index("Begruendung neu")
    assert _is_subsequence(
        [ln for ln in nach_erstem.splitlines()], text.splitlines())
    assert ad.dialog_verdict(str(p)) == "VERIFIED"


# --- AC-5: vollstaendiger Ablauf --------------------------------------------

def test_ac5_vollstaendiger_ablauf_ist_gueltig(repo):
    src = repo / "src" / "modul.py"
    src.parent.mkdir()
    src.write_text("WERT = 1\n")
    rel = str(DEFAULT_REL)

    _anlegen(repo)
    steps = [
        ("runde", rel, "**Adversary:** Beweis fuer AC-1?\n"
                       "**Implementierer:** Beleg eins: WERT ist gesetzt\n"
                       "Code reference: src/modul.py:1\n"),
        ("runde", rel, "**Adversary:** Beweis fuer AC-2?\n"
                       "**Implementierer:** Beleg zwei: Test liefert 2 passed\n"),
        ("herkunft", rel, "Kein Feld mit Test-Zuweisung gefunden — nichts zu pruefen.\n"),
    ]
    for cmd, path, stdin in steps:
        r = _cli(repo, cmd, path, stdin=stdin)
        assert r.returncode == 0, f"{cmd}: {r.stdout}{r.stderr}"
    r = _cli(repo, "verdict", rel, "VERIFIED", stdin="Alle Punkte belegt.\n")
    assert r.returncode == 0, r.stdout + r.stderr
    for punkt, beleg in (("AC-1", "Beleg eins: WERT ist gesetzt"),
                         ("AC-2", "Beleg zwei: Test liefert 2 passed")):
        r = _cli(repo, "tick", rel, punkt, "--beleg", beleg)
        assert r.returncode == 0, r.stdout + r.stderr
    r = _cli(repo, "stamp", rel)
    assert r.returncode == 0, r.stdout + r.stderr
    r = _cli(repo, "validate", rel)
    assert r.returncode == 0, r.stdout + r.stderr


# --- AC-6 / AC-8: Anleitungstexte -------------------------------------------

SCAFFOLD_REDIRECT = re.compile(r"scaffold[^\n]*(?:\\\s*\n\s*)?>\s*\S*adversary-dialog")
NEW_CMDS = ("anlegen", "runde", "herkunft", "verdict", "tick", "stamp")


def _section(text, start_re, end_re):
    m = re.search(start_re, text, re.M)
    assert m, start_re
    rest = text[m.end():]
    e = re.search(end_re, rest, re.M)
    return rest[:e.start()] if e else rest


def test_ac6_pruefer_anleitung_beschreibt_schreibweg():
    text = (REPO_ROOT / "core" / "agents" / "implementation-validator.md").read_text()
    for cmd in NEW_CMDS:
        assert re.search(rf"adversary_dialog\.py {cmd}\b", text), cmd
    pos = [re.search(rf"adversary_dialog\.py {c}\b", text).start()
           for c in ("anlegen", "runde", "herkunft", "verdict")]
    assert pos == sorted(pos)
    assert "open()" in text
    assert re.search(r"Umleitung|redirect", text, re.I)
    assert not SCAFFOLD_REDIRECT.search(text)


@pytest.mark.parametrize("rel", ["core/commands/50-implement.md", "docs/befehle/50-implement.md"])
def test_ac8_step8a_ohne_scaffold_und_8b_nennt_befehle(rel):
    text = (REPO_ROOT / rel).read_text()
    assert not SCAFFOLD_REDIRECT.search(text)
    sec_8a = _section(text, r"^#### 8a\.", r"^#### 8b\.")
    assert "scaffold" not in sec_8a
    sec_8b = _section(text, r"^#### 8b\.", r"^#### 8c\.")
    for cmd in ("anlegen", "runde", "tick", "stamp"):
        assert re.search(rf"\b{cmd}\b", sec_8b), f"{rel} 8b: {cmd}"


# --- Befunde der Gegenpruefung (F001-F003) -----------------------------------

def _prot_mit_runde(repo):
    _anlegen(repo)
    assert _cli(repo, "runde", str(DEFAULT_REL),
                stdin="**Adversary:** a\n**Implementierer:** b\n").returncode == 0
    return repo / DEFAULT_REL


@pytest.mark.parametrize("cmd", [("runde",), ("herkunft",), ("verdict", "VERIFIED")])
def test_f001_ungeschlossener_codeblock_abgelehnt(repo, cmd):
    p = _prot_mit_runde(repo)
    vorher = p.read_bytes()
    r = _cli(repo, cmd[0], str(DEFAULT_REL), *cmd[1:], stdin="Text\n```\nnoch offen\n")
    assert r.returncode == 1, r.stdout + r.stderr
    assert p.read_bytes() == vorher


@pytest.mark.parametrize("cmd", [("herkunft",), ("verdict", "VERIFIED")])
def test_f002_rundenzeile_in_herkunft_und_verdict_abgelehnt(repo, cmd):
    p = _prot_mit_runde(repo)
    vorher = p.read_bytes()
    r = _cli(repo, cmd[0], str(DEFAULT_REL), *cmd[1:], stdin="Vorlauf\n### Runde 9\nmehr\n")
    assert r.returncode == 1, r.stdout + r.stderr
    assert p.read_bytes() == vorher


def test_f003_parallele_runden_verlieren_nichts(repo):
    _anlegen(repo)
    procs = [subprocess.Popen(
        [sys.executable, str(SCRIPT), "runde", str(DEFAULT_REL)],
        cwd=str(repo), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True, env=_env()) for _ in range(6)]
    time.sleep(1.0)  # alle Prozesse warten auf stdin, danach gleichzeitiger Start
    for i, pr in enumerate(procs):
        pr.stdin.write(f"**Adversary:** parallel {i}\n**Implementierer:** antwort {i}\n")
    for pr in procs:
        pr.stdin.close()
    for pr in procs:
        assert pr.wait(timeout=60) == 0, pr.stdout.read() + pr.stderr.read()
        pr.stdout.close()
        pr.stderr.close()
    text = (repo / DEFAULT_REL).read_text()
    assert re.findall(r"(?m)^### Runde (\d+)\s*$", text) == [str(n) for n in range(1, 7)]
    for i in range(6):
        assert f"antwort {i}" in text
    assert [f.name for f in (repo / DEFAULT_REL).parent.iterdir()] == ["adversary-dialog.md"]
