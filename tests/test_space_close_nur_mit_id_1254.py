"""#1254: `space.close` nur mit --id: Start-Hinweis und Plugin-Anleitungen."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core" / "hooks"))
import herdr_env  # noqa: E402


def test_banner_nennt_close_nur_mit_id(monkeypatch):
    monkeypatch.setenv("HC_TERMINAL_ID", "t6x")
    monkeypatch.setattr(herdr_env, "umgebung", lambda: "hc")
    text = herdr_env.start_hinweis()
    assert "space.close --id" in text and "--confirmed true" in text
    assert "herdr.space" in text and "nie ohne --id" in text
    assert len(text) <= 800


def test_keine_anleitung_ohne_id():
    files = subprocess.run(["git", "ls-files", "core", "docs", "skills", "README.md", ".claude/agents"],
                           cwd=ROOT, capture_output=True, text=True).stdout.split()
    bad = []
    for f in files:
        p = ROOT / f
        if "artifacts" in f or "specs" in f or not p.suffix in (".md", ".py", ".js", ".json"):
            continue
        for n, line in enumerate(p.read_text(errors="ignore").splitlines(), 1):
            for m in re.finditer(r"space\.close", line):
                if "--id" not in line[m.start():m.start() + 120] and "nie ohne" not in line:
                    bad.append(f"{f}:{n}")
    assert not bad, bad


def test_leitstand_nennt_close_mit_id():
    t = (ROOT / "core/agents/leitstand.md").read_text()
    assert "space.close --id" in t


def test_selbst_schliessen_trifft_nur_eigenes_terminal():
    """AC-4 (#1247): nur `hc kill <Terminal>`/`hc rm <Terminal>`, nie ein Befehl ohne Ziel."""
    q = (ROOT / "core/hooks/herdr_selbst_schliessen.py").read_text()
    assert "space.close" not in q and "workspace close" not in q
    assert '_hc(binary, "kill", term)' in q and '_hc(binary, "rm", term)' in q
