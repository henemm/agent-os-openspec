"""Timeout und Umgebungsfehler zählen im Adversary-Limit nicht (#1569).

Spec: docs/specs/fast/fix-1569-adversary-aborted.md (AC-1 bis AC-5).
"""

import json
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
HOOKS = TESTS.parent / "core" / "hooks"
for p in (str(TESTS), str(HOOKS)):
    if p not in sys.path:
        sys.path.insert(0, p)

from test_agent_spawn_gate_578 import (  # noqa: E402
    _assert_allowed, _assert_blocked, _cli, _gate, _project, _results, _state,
)


def test_ac1_ein_broken_timeout_env_sperrt_nicht(tmp_path):
    proj = _project(tmp_path / "a", adversary_results=_results(
        "BROKEN:Befund", "ABORTED:Timeout nach 600 s", "ENV:flock fehlt"))
    _assert_allowed(_gate(proj))
    # Positiv-Kontrolle: derselbe Verlauf mit drei echten BROKEN sperrt
    echt = _project(tmp_path / "b", adversary_results=_results(
        "BROKEN:a", "BROKEN:b", "BROKEN:c"))
    _assert_blocked(_gate(echt))


def test_ac2_zaehlung_bleibt_fuer_echte_befunde(tmp_path):
    zwei = _project(tmp_path / "z", adversary_results=_results(
        "BROKEN:a", "ABORTED:t", "BROKEN:b", "ENV:x"))
    _assert_allowed(_gate(zwei))  # wie zwei BROKEN: eine enge Nachpruefung
    drei = _project(tmp_path / "d", adversary_results=_results(
        "BROKEN:a", "ABORTED:t", "BROKEN:b", "ENV:x", "BROKEN:c"))
    _assert_blocked(_gate(drei))
    verified = _project(tmp_path / "v", adversary_results=_results(
        "BROKEN:a", "VERIFIED", "ABORTED:t"))
    _assert_blocked(_gate(verified))  # Abbruch hebt VERIFIED-Sperre nicht auf


@pytest.mark.parametrize("verdict", ["ABORTED:x", "ENV:x"])
def test_ac3_cli_nimmt_aborted_env_an(tmp_path, verdict):
    proj = _project(tmp_path, adversary_results=[])
    res = _cli(proj, "set-verdict", verdict)
    assert res.returncode == 0, res.stderr
    assert [e["verdict"] for e in _state(proj)["adversary_results"]] == [verdict]
    bad = _cli(proj, "set-verdict", "VERIFIED")
    assert bad.returncode != 0


def test_ac4_timeout_ist_aborted_exitcode_bleibt_broken(tmp_path):
    from qa_gate import _judge_run
    out = tmp_path / "o.txt"
    out.write_text("")
    assert _judge_run(1, True, 60, out)[0] == "ABORTED"
    assert _judge_run(1, False, 60, out)[0] == "BROKEN"


def test_ac5_broken_count_ignoriert_aborted_env():
    import workflow
    data = {"adversary_results": _results("BROKEN:a", "ABORTED:t", "ENV:x")}
    assert workflow._broken_count(data) == 1
    assert workflow._second_broken(data) is False
    data2 = {"adversary_results": _results("BROKEN:a", "BROKEN:b", "ABORTED:t")}
    assert workflow._second_broken(data2) is True
