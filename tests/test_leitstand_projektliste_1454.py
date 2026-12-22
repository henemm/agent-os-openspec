"""Leitstand-Label openspec.projekt als kommagetrennte Liste (#1454), AC-1 bis AC-5.

Spec: docs/specs/fast/fix-1454-mehrere-projekte.md
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HOOKS = REPO / "core" / "hooks"
sys.path.insert(0, str(HOOKS))
import leitstand_freigabe as lf  # noqa: E402


def test_liste_passt_fuer_jedes_element():
    assert lf._passt("a,b", "a") and lf._passt("a,b", "b")
    assert lf._passt("a , b", "b")


def test_liste_lehnt_fremdes_repo_ab():
    assert not lf._passt("a,b", "c")


def test_einzelwert_und_leere_elemente():
    assert lf._passt("a", "a")
    assert lf._passt("a,,b", "b")
    assert not lf._passt("", "") and not lf._passt(None, "a")


def test_pruefen_mit_liste(monkeypatch):
    monkeypatch.setattr(lf, "_kandidaten", lambda adr, bis: [("", "t6")])
    monkeypatch.setattr(lf, "_json", lambda r, a, f: {"labels": {
        lf.ROLLE: "leitstand", lf.PROJEKT: "a,b"}})
    assert lf.pruefen("t6", "b") == ""
    assert lf.pruefen("t6", "a") == ""
    assert "a,b" in lf.pruefen("t6", "c")


def test_suchen_findet_leitstand_mit_liste(monkeypatch):
    monkeypatch.setattr(lf.lw, "rechner_liste", lambda: [])

    def fake_json(rechner, args, *rest):
        if args[0] == "ls":
            return {"terminals": [{"address": "t6", "agent": "claude", "name": "x"}]}
        return {"labels": {lf.ROLLE: "leitstand", lf.PROJEKT: "a,b"}}
    monkeypatch.setattr(lf, "_json", fake_json)
    assert lf._suchen("b", "t9")[0] == [("", "t6")]
    assert lf._suchen("c", "t9")[0] == []


def test_doku_und_agent_nennen_liste():
    assert "kommagetrennte Liste" in (REPO / "docs" / "bedienung.md").read_text()
    assert "repo-a,repo-b" in (REPO / "core" / "agents" / "leitstand.md").read_text()
