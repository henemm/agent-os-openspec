"""Modellwahl je Sitzung beim Start der Übergabe (Issue #759, Epic #734).

Spec: docs/specs/feat-759-session-modell.md (AC-1 bis AC-11).

Schnittstellen: `autonomy.session_model: {default, deep}` in der Projekt-Config;
`herdr_bridge.start_session(..., model=None)` baut `exec claude --model <quoted> <prompt>`;
`workflow._session_model(nxt, data)`; `scripts/token_report.py` weist einen Block „Modell“ aus.
Fake-herdr wie in tests/test_handoff_workspace_743.py.
"""

import importlib.util
import json
import shlex
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import REPO_ROOT, _calls, _handoff, _kv, _of, _parse, _project  # noqa: E402
from test_handoff_workspace_743 import _fake, _start_env  # noqa: E402
from test_feat_696_handoff_same import _full_env, _same, _set_state, _wf_project  # noqa: E402

CFG = "autonomy:\n  session_model:\n{body}"
LONG = "a" * 65


def _cfg(**kw) -> str:
    body = "".join(f"    {k}: {v}\n" for k, v in kw.items())
    return CFG.format(body=body)


def _run_line(proj: Path) -> str:
    runs = _of(_calls(proj), "pane run")
    assert len(runs) == 1, _calls(proj)
    return runs[0][3]


def _start(tmp_path, config, name="p"):
    proj = _project(tmp_path / name, config=config)
    herdr = _fake(tmp_path / name)
    res = _handoff(proj, "--start", env=_start_env(proj, herdr))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    return proj, prompt


def _same_start(tmp_path, config, phase, score, name="s"):
    proj = _wf_project(tmp_path / name, config=config)
    _set_state(proj, current_phase=phase, red_test_done=False,
               **({"intake_score": score} if score is not None else {}))
    herdr = _fake(tmp_path / name)
    res = _same(proj, "--start", env=_full_env(proj, herdr))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    return proj, _kv(lines, "NEXT"), prompt


def _model_of(line: str):
    parts = shlex.split(line)
    return parts[parts.index("--model") + 1] if "--model" in parts else None


# --- AC-1 -------------------------------------------------------------------

def test_start_passes_model_to_claude(tmp_path):
    proj, prompt = _start(tmp_path, _cfg(default="sonnet"))
    line = _run_line(proj)
    assert line.startswith("exec claude --model sonnet "), line
    assert shlex.split(line) == ["exec", "claude", "--model", "sonnet", prompt], line


# --- AC-2 -------------------------------------------------------------------

@pytest.mark.parametrize("phase,expected", [("phase2_analyse", "/20-analyse"),
                                            ("phase3_spec", "/30-write-spec")])
def test_deep_for_stage_4_6_analyse_and_spec(tmp_path, phase, expected):
    proj, nxt, _ = _same_start(tmp_path, _cfg(default="sonnet", deep="opus"), phase, 5,
                               name=phase)
    assert nxt.startswith(expected), nxt
    assert _model_of(_run_line(proj)) == "opus", _run_line(proj)


# --- AC-3 -------------------------------------------------------------------

@pytest.mark.parametrize("phase,score,expected", [
    ("phase2_analyse", 2, "/20-analyse"),       # Stufe 1-3
    ("phase3_spec", 0, "/30-write-spec"),       # Stufe 0
    ("phase2_analyse", None, "/20-analyse"),    # Score unbekannt
    ("phase1_context", 5, "/10-context"),
    ("phase0_idle", 5, "/00-intake"),
    ("phase4_approved", 5, "/40-tdd-red"),
    ("phase6_implement", 5, "/50-implement"),
    ("phase7_validate", 5, "/60-validate"),
])
def test_default_for_all_other_phases_and_stages(tmp_path, phase, score, expected):
    proj, nxt, _ = _same_start(tmp_path, _cfg(default="sonnet", deep="opus"), phase, score,
                               name=f"{phase}-{score}")
    assert nxt.startswith(expected), nxt
    assert _model_of(_run_line(proj)) == "sonnet", _run_line(proj)


def test_next_auftrag_issue_uses_default(tmp_path):
    proj, _ = _start(tmp_path, _cfg(default="sonnet", deep="opus"), name="auftrag")
    assert _model_of(_run_line(proj)) == "sonnet", _run_line(proj)


# --- AC-4 -------------------------------------------------------------------

def test_only_default_or_only_deep(tmp_path):
    proj, _, _ = _same_start(tmp_path, _cfg(default="sonnet"), "phase2_analyse", 5, name="d1")
    assert _model_of(_run_line(proj)) == "sonnet"
    proj, _, _ = _same_start(tmp_path, _cfg(deep="opus"), "phase2_analyse", 5, name="d2")
    assert _model_of(_run_line(proj)) == "opus"
    proj, _, _ = _same_start(tmp_path, _cfg(deep="opus"), "phase4_approved", 5, name="d3")
    assert _model_of(_run_line(proj)) is None, _run_line(proj)


# --- AC-5 -------------------------------------------------------------------

INVALID = ['""', '"   "', "123", "[sonnet]", "{a: b}", f'"{LONG}"', '"; rm -rf /"',
           '"$(touch PWNED)"', '"a b"', "\"'x'\"", '"x`id`"', '"-sonnet"', '"a\\nb"']


@pytest.mark.parametrize("value", INVALID)
def test_invalid_model_starts_without_model_flag(tmp_path, value):
    proj, prompt = _start(tmp_path, _cfg(default=value), name="inv")
    line = _run_line(proj)
    assert "--model" not in shlex.split(line), line
    assert shlex.split(line) == ["exec", "claude", prompt], line
    assert not (proj / "PWNED").exists()


# --- AC-6 -------------------------------------------------------------------

@pytest.mark.parametrize("config", [None, "autonomy:\n  mode: auto\n",
                                    "autonomy:\n  session_model: false\n",
                                    "autonomy:\n  session_model: sonnet\n",
                                    "autonomy:\n  session_model: [a, b]\n"])
def test_absent_disabled_or_broken_config_unchanged(tmp_path, config):
    proj, prompt = _start(tmp_path, config, name="cfg")
    assert shlex.split(_run_line(proj)) == ["exec", "claude", prompt]


def test_start_session_without_model_builds_old_command(tmp_path, monkeypatch):
    sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
    import herdr_bridge
    seen = []
    monkeypatch.setattr(herdr_bridge, "_pane", lambda: "pane-x")
    monkeypatch.setattr(herdr_bridge, "_binary", lambda: "/nonexistent-herdr")
    monkeypatch.setattr(herdr_bridge, "ensure_plugin_enabled", lambda cwd: None)
    monkeypatch.setattr(herdr_bridge, "_ss_tab", lambda *a: ("t", "new"))
    monkeypatch.setattr(herdr_bridge, "_ss_verified", lambda *a, **k: (True, "ok"))

    class R:
        returncode = 0

    monkeypatch.setattr(herdr_bridge, "_pp_call",
                        lambda binary, args, t: seen.append(args) or R())
    herdr_bridge.start_session("PROMPT", tmp_path, "l")
    assert seen[0][3] == "exec claude PROMPT", seen
    seen.clear()
    herdr_bridge.start_session("PROMPT", tmp_path, "l", model="sonnet")
    assert seen[0][3] == "exec claude --model sonnet PROMPT", seen


# --- AC-7 -------------------------------------------------------------------

def test_full_model_id_accepted_and_quoted(tmp_path):
    proj, prompt = _start(tmp_path, _cfg(default="claude-sonnet-5-5.v1_2"), name="full")
    line = _run_line(proj)
    assert shlex.split(line) == ["exec", "claude", "--model", "claude-sonnet-5-5.v1_2",
                                 prompt], line
    assert "--model claude-sonnet-5-5.v1_2 " in line, line


# --- AC-8 -------------------------------------------------------------------

def _load_report():
    spec = importlib.util.spec_from_file_location(
        "token_report_759", REPO_ROOT / "scripts" / "token_report.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _line(mid, minute, model, out, session="S1"):
    base = datetime(2026, 10, 1, 9, 0, tzinfo=timezone.utc)
    message = {"id": mid, "usage": {"input_tokens": 1, "cache_creation_input_tokens": 0,
                                    "cache_read_input_tokens": 0, "output_tokens": out},
               "content": [{"type": "text", "text": "x"}]}
    if model is not None:
        message["model"] = model
    return {"type": "assistant", "sessionId": session, "gitBranch": "feat-x",
            "timestamp": (base + timedelta(minutes=minute)).isoformat().replace("+00:00", "Z"),
            "message": message}


def test_token_report_shows_model_per_session(tmp_path, capsys):
    mod = _load_report()
    proj = tmp_path / "projekt"
    proj.mkdir()
    rows = [_line("m1", 0, "claude-sonnet-5-5", 100), _line("m2", 1, "claude-sonnet-5-5", 50),
            _line("m3", 2, "claude-opus-5-5", 400), _line("m4", 3, None, 7)]
    (proj / "S1.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert mod.main([str(proj)]) == 0
    out = capsys.readouterr().out
    assert "Modell" in out, out
    assert "claude-sonnet-5-5" in out and "claude-opus-5-5" in out and "unbekannt" in out, out
    block = out[out.index("Modell"):]
    sonnet = next(l for l in block.splitlines() if "claude-sonnet-5-5" in l)
    assert "150" in sonnet, sonnet          # 2 Nachrichten, 100+50 Output
    opus = next(l for l in block.splitlines() if "claude-opus-5-5" in l)
    assert "400" in opus, opus
    # bisherige Blöcke unverändert
    assert "Je Phase" in out and "Je Akteur" in out


# --- AC-9 -------------------------------------------------------------------

def test_docs_and_config_example_present():
    doc = (REPO_ROOT / "docs" / "modell-je-sitzung.md").read_text(encoding="utf-8")
    for word in ("default", "deep", "4-6", "/20-analyse", "/30-write-spec", "Alias",
                 "Cloud", "session_model: false"):
        assert word in doc, word
    cfg = (REPO_ROOT / "config.yaml").read_text(encoding="utf-8")
    assert "session_model" in cfg
    for line in cfg.splitlines():
        if "session_model" in line or line.strip().startswith(("default:", "deep:")):
            assert line.lstrip().startswith("#") or "# " in line.split("session_model")[0], line
    import yaml
    loaded = yaml.safe_load(cfg)
    assert "session_model" not in (loaded.get("autonomy") or {}), loaded.get("autonomy")


# --- AC-10 ------------------------------------------------------------------

def test_without_herdr_cloud_inline_unchanged(tmp_path):
    from test_handoff_667 import _env
    proj = _project(tmp_path / "p", config=_cfg(default="sonnet"))
    for kw in ({}, {"remote": True}):
        res = _handoff(proj, "--start", env=_env(proj, claude=True, **kw))
        assert res.returncode == 0, (res.stdout, res.stderr)
        assert "--model" not in res.stdout, res.stdout
        assert _kv(_parse(res.stdout)[0], "STARTED") == "no", res.stdout
    assert _calls(proj) == []


# --- AC-11 ------------------------------------------------------------------

def test_version_4_39_0_consistent():
    # Ab 4.40.0 konsistent (spätere Versionen dürfen folgen, #741)
    plugin = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())
    ver = plugin["version"]
    assert tuple(int(x) for x in ver.split(".")) >= (4, 40, 0)
    assert f"**Version**: {ver}" in (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "## [4.40.0]" in (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
