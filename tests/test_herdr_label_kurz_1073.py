"""Kurze Arbeitsbereichs-Namen in der Herdr-App (Issue #1073).

Spec: docs/specs/fast/feat-1073-herdr-label-kurz.md (AC-1 bis AC-5).
"""

import importlib
import json
import sys
from pathlib import Path

import pytest

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"


def _wf():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    return importlib.import_module("workflow")


def _titel(monkeypatch, title, label_max=None):
    wf = _wf()
    monkeypatch.setattr(wf, "cached_issue_brief", lambda n: {"title": title})
    import config_loader
    cfg = {"herdr": {"label_max": label_max}} if label_max is not None else {}
    monkeypatch.setattr(config_loader, "load_config", lambda: cfg)
    return wf


def test_ac1_titel_bis_doppelpunkt(monkeypatch):
    wf = _titel(monkeypatch, "Kunde: Umbau U7 – Weiteres")
    assert wf._handoff_label(92) == "#92 Kunde"


def test_ac2_langer_titel_hoechstens_16(monkeypatch):
    wf = _titel(monkeypatch, "Herdr-Fensternamen kurz halten und mehr")
    label = wf._handoff_label(1073)
    assert len(label) <= 16
    assert label == label.rstrip()
    assert label.startswith("#1073 Herdr")


@pytest.mark.parametrize("wert,erwartet", [(24, 24), (3, 16), ("x", 16), (True, 16)])
def test_ac3_label_max(monkeypatch, wert, erwartet):
    wf = _titel(monkeypatch, "A" * 60, label_max=wert)
    assert len(wf._handoff_label(1)) == erwartet


def _stub_app(tmp_path, monkeypatch, body: str):
    stub = tmp_path / "herdr-app"
    stub.write_text("#!/bin/bash\n" + body)
    stub.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    monkeypatch.setenv("HC_TERMINAL_ID", "t9")


def _ls(name):
    return json.dumps({"spaces": [
        {"id": "sp1", "name": "anderer", "tabs": [{"terminals": [{"terminal": "t1"}]}]},
        {"id": "sp2", "name": name, "tabs": [{"terminals": [{"terminal": "t9"}]}]}]})


@pytest.mark.parametrize("name,erwartet", [("mein-name", "mein-name"), ("#5 Kunde", None),
                                           ("", None), (None, None)])
def test_ac4_eigener_name(tmp_path, monkeypatch, name, erwartet):
    _stub_app(tmp_path, monkeypatch, f"cat <<'EOF'\n{_ls(name)}\nEOF\n")
    assert _wf()._eigener_bereichsname() == erwartet


def test_ac4_fehler_und_fehlendes_programm(tmp_path, monkeypatch):
    _stub_app(tmp_path, monkeypatch, "exit 3\n")
    assert _wf()._eigener_bereichsname() is None
    monkeypatch.setenv("PATH", str(tmp_path / "leer"))
    assert _wf()._eigener_bereichsname() is None


def test_ac5_same_start_nutzt_nutzernamen(monkeypatch):
    wf = _wf()
    import herdr_bridge
    seen = {}
    monkeypatch.setattr(wf, "_eigener_bereichsname", lambda: "mein-name")
    monkeypatch.setattr(herdr_bridge, "start_session",
                        lambda prompt, cwd, label, **kw: seen.setdefault("label", label) and (False, "x"))
    monkeypatch.setattr(wf, "_worktree_toplevel", lambda: Path("."))
    monkeypatch.setattr(wf, "_handover_note", lambda *a, **k: None)
    wf._handoff_same_start("herdr-label-kurz", {"issue": 1073}, "/50-implement", "p")
    assert seen.get("label") == "mein-name"
