"""#980 — keine __pycache__/*.pyc im Git-Index (.gitignore wirkt nicht auf schon erfasste Dateien)."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_keine_pycache_dateien_versioniert():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    treffer = [p for p in out.splitlines() if "__pycache__/" in p or p.endswith(".pyc")]
    assert treffer == []


def test_gitignore_nennt_pycache():
    assert "__pycache__/" in (ROOT / ".gitignore").read_text().splitlines()
