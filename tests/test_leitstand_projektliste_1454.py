"""Leitstand-Label openspec.projekt als kommagetrennte Liste (#1454), AC-5.

Spec: docs/specs/fast/fix-1454-mehrere-projekte.md
"""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_doku_und_agent_nennen_liste():
    assert "repo-a,repo-b" in (REPO / "core" / "agents" / "leitstand.md").read_text()
