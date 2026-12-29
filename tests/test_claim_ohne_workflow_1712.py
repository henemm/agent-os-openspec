"""Am Issue eintragen ohne Workflow-Datei (#1712, Teil 3).

`workflow.py claim <N>` traegt die Sitzung am Issue ein, ohne dass ein Workflow
existiert; `claim status [<N>]` und `claim freigeben [<N>]` lesen bzw. geben den
eigenen Eintrag frei. Die Netzgrenze (`issue_claim.register/status_lines/release`)
wird ersetzt; geprueft werden Stand-Datei, Exit-Codes, Texte und die Delegation
aus `workflow.py`.
"""

import json
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS))

import claim_issue  # noqa: E402
import issue_claim  # noqa: E402


@pytest.fixture
def projekt(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    (root / ".git").mkdir(parents=True)
    (root / ".claude").mkdir()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(root))
    monkeypatch.chdir(root)
    monkeypatch.setattr(claim_issue, "session_name", lambda: "arbeitskopie-x")
    monkeypatch.setattr(issue_claim, "settings",
                        lambda: {"enabled": True, "timeout": 1})
    return root


def _state(root, n):
    return json.loads((root / ".claude" / "claims" / f"{n}.json").read_text())


def test_register_ok_schreibt_stand(projekt, monkeypatch, capsys):
    calls = []

    def fake_register(issue, name, phase, take_over, existing, cfg):
        calls.append((issue, name, phase, take_over, existing))
        return {"result": "ok", "claim": {"issue": issue, "comment_id": 7,
                                          "status": "aktiv"}}

    monkeypatch.setattr(issue_claim, "register", fake_register)
    assert claim_issue.main(["#42"]) == 0
    assert calls == [("42", "arbeitskopie-x", "", False, None)]
    assert _state(projekt, "42")["comment_id"] == 7
    assert "Eingetragen an Issue #42" in capsys.readouterr().out


def test_register_reicht_vorigen_stand_und_uebernahme_weiter(projekt, monkeypatch):
    seen = []
    monkeypatch.setattr(issue_claim, "register",
                        lambda i, n, p, t, e, c: seen.append((t, e)) or
                        {"result": "ok", "claim": {"comment_id": 9}})
    claim_issue.main(["42"])
    claim_issue.main(["42", "--uebernehmen"])
    assert seen[1] == (True, {"comment_id": 9})


def test_konflikt_exit_1_mit_claim_befehl(projekt, monkeypatch, capsys):
    monkeypatch.setattr(issue_claim, "register", lambda *a: {
        "result": "conflict", "claim": {"comment_id": 3, "status": "zurückgezogen"},
        "winner": {"fields": {"session": "andere", "place": "iMac"}}})
    assert claim_issue.main(["42"]) == 1
    err = capsys.readouterr().err
    assert "workflow.py claim 42 --uebernehmen" in err
    assert "workflow.py start" not in err
    assert "kein Workflow angelegt" not in err
    assert _state(projekt, "42")["status"] == "zurückgezogen"


def test_pending_warnt_exit_0(projekt, monkeypatch, capsys):
    monkeypatch.setattr(issue_claim, "register", lambda *a: {
        "result": "pending", "claim": {"status": "pending"}, "error": "Netz weg"})
    assert claim_issue.main(["42"]) == 0
    assert "Netz weg" in capsys.readouterr().err


def test_status_liest_stand(projekt, monkeypatch, capsys):
    (projekt / ".claude" / "claims").mkdir()
    (projekt / ".claude" / "claims" / "42.json").write_text('{"comment_id": 5}')
    seen = []
    monkeypatch.setattr(issue_claim, "status_lines",
                        lambda i, c, cfg=None: seen.append((i, c)) or ["Zeile A"])
    assert claim_issue.main(["status", "42"]) == 0
    assert seen == [("42", {"comment_id": 5})]
    assert "Zeile A" in capsys.readouterr().out


def test_freigeben_ohne_eintrag(projekt, monkeypatch, capsys):
    monkeypatch.setattr(issue_claim, "release",
                        lambda *a, **k: pytest.fail("darf nicht freigeben"))
    assert claim_issue.main(["freigeben", "42"]) == 0
    assert "Kein eigener Eintrag" in capsys.readouterr().out


def test_freigeben_schreibt_neuen_stand(projekt, monkeypatch):
    (projekt / ".claude" / "claims").mkdir()
    (projekt / ".claude" / "claims" / "42.json").write_text('{"comment_id": 5}')
    monkeypatch.setattr(issue_claim, "release", lambda c, n, p, cfg=None: (
        {**c, "status": "freigegeben"}, None))
    assert claim_issue.main(["freigeben", "42"]) == 0
    assert _state(projekt, "42")["status"] == "freigegeben"


def test_nummer_aus_sitzungsregister(projekt, monkeypatch):
    import session_singleton_guard as guard
    monkeypatch.setattr(guard, "_find_claim_target",
                        lambda locks: ("sid", None, {"issue": "#1712, #1709"}))
    seen = []
    monkeypatch.setattr(issue_claim, "status_lines",
                        lambda i, c, cfg=None: seen.append(i) or [])
    assert claim_issue.main(["status"]) == 0
    assert seen == ["1712"]


def test_ohne_nummer_usage_exit_1(projekt, monkeypatch, capsys):
    monkeypatch.setattr(claim_issue, "issue_from_register", lambda: None)
    assert claim_issue.main([]) == 1
    assert "Usage" in capsys.readouterr().err


def test_abgeschaltet(projekt, monkeypatch, capsys):
    monkeypatch.setattr(issue_claim, "settings", lambda: {"enabled": False})
    monkeypatch.setattr(issue_claim, "register", lambda *a: pytest.fail("aus"))
    assert claim_issue.main(["42"]) == 0
    assert "abgeschaltet" in capsys.readouterr().out


@pytest.mark.parametrize("rest,active,expected", [
    (["42"], None, True),
    (["#42"], ("wf", {}), True),
    (["freigeben"], ("wf", {}), True),
    (["status", "42"], ("wf", {}), True),
    (["status"], None, True),
    (["status"], ("wf", {}), False),
    (["status", "feat-x"], None, False),
    (["nachholen"], None, False),
    ([], None, False),
])
def test_delegation_aus_workflow_py(monkeypatch, rest, active, expected):
    import workflow
    monkeypatch.setattr(workflow, "read_active_workflow_fast", lambda: active)
    assert workflow._claim_without_workflow(rest) is expected


def test_cmd_claim_ruft_claim_issue(monkeypatch):
    import workflow
    monkeypatch.setattr(claim_issue, "main", lambda args: 0 if args == ["42"] else 9)
    with pytest.raises(SystemExit) as exc:
        workflow.cmd_claim(["42"])
    assert exc.value.code == 0


@pytest.mark.parametrize("arg,expected", [("007", "7"), ("#12", "12"), ("0", None), ("x", None)])
def test_nummer_normalisiert(arg, expected):
    assert claim_issue._issue_arg([arg]) == expected
