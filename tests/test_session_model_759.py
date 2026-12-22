"""Modellwahl je Sitzung beim Start der Übergabe (Issue #759, Epic #734).

Spec: docs/specs/feat-759-session-modell.md (AC-1 bis AC-11).

Schnittstellen: `autonomy.session_model: {default, deep}` in der Projekt-Config;
`herdr_bridge.start_session(..., model=None)` startet `claude --model <name> <prompt>`;
`workflow._session_model(nxt, data)`; `scripts/token_report.py` weist einen Block „Modell“ aus.
#1385: Start nur ueber die neue Herdr-App (Stub aus tests/test_herdr_app_uebergabe_1116.py);
geprueft wird der Startbefehl in `herdr-app do space.new --argv`.
"""

import importlib.util
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import REPO_ROOT, _env, _handoff, _kv, _parse  # noqa: E402
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)
from test_herdr_app_uebergabe_1116 import ENV_KEY, App  # noqa: E402

CFG = "autonomy:\n  session_model:\n{body}"
LONG = "a" * 65


def _cfg(**kw) -> str:
    body = "".join(f"    {k}: {v}\n" for k, v in kw.items())
    return CFG.format(body=body)


def _claude_argv(app: App) -> list:
    """Startbefehl ab `claude` aus dem einzigen `herdr-app do space.new`."""
    starts = app.starts()
    assert len(starts) == 1, app.calls()
    assert starts[0][1:3] == ["do", "space.new"], starts
    argv = json.loads(starts[0][3])["argv"]
    return argv[argv.index("claude"):]


def _start(tmp_path, config, name="p"):
    app = App(tmp_path / name, phase="phase8_complete", config=config)
    res = _handoff(app.proj, "--start", env=app.umwelt())
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    return app, prompt


def _same_start(tmp_path, config, phase, score, name="s"):
    app = App(tmp_path / name, auftrag=False, config=config)
    app.feld(current_phase=phase, red_test_done=False,
             **({"intake_score": score} if score is not None else {}))
    res = _handoff(app.proj, "--same", "--start", env=app.umwelt())
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    return app, _kv(lines, "NEXT"), prompt


def _model_of(argv: list):
    return argv[argv.index("--model") + 1] if "--model" in argv else None


# --- AC-1 -------------------------------------------------------------------

def test_start_passes_model_to_claude(tmp_path):
    app, prompt = _start(tmp_path, _cfg(default="sonnet"))
    argv = _claude_argv(app)
    assert argv == ["claude", "--model", "sonnet", prompt], argv


# --- AC-2 -------------------------------------------------------------------

@pytest.mark.parametrize("phase,expected", [("phase2_analyse", "/20-analyse"),
                                            ("phase3_spec", "/30-write-spec")])
def test_deep_for_stage_4_6_analyse_and_spec(tmp_path, phase, expected):
    app, nxt, _ = _same_start(tmp_path, _cfg(default="sonnet", deep="opus"), phase, 5,
                              name=phase)
    assert nxt.startswith(expected), nxt
    assert _model_of(_claude_argv(app)) == "opus", _claude_argv(app)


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
    app, nxt, _ = _same_start(tmp_path, _cfg(default="sonnet", deep="opus"), phase, score,
                              name=f"{phase}-{score}")
    assert nxt.startswith(expected), nxt
    assert _model_of(_claude_argv(app)) == "sonnet", _claude_argv(app)


def test_next_auftrag_issue_uses_default(tmp_path):
    app, _ = _start(tmp_path, _cfg(default="sonnet", deep="opus"), name="auftrag")
    assert _model_of(_claude_argv(app)) == "sonnet", _claude_argv(app)


# --- AC-4 -------------------------------------------------------------------

def test_only_default_or_only_deep(tmp_path):
    app, _, _ = _same_start(tmp_path, _cfg(default="sonnet"), "phase2_analyse", 5, name="d1")
    assert _model_of(_claude_argv(app)) == "sonnet"
    app, _, _ = _same_start(tmp_path, _cfg(deep="opus"), "phase2_analyse", 5, name="d2")
    assert _model_of(_claude_argv(app)) == "opus"
    app, _, _ = _same_start(tmp_path, _cfg(deep="opus"), "phase4_approved", 5, name="d3")
    assert _model_of(_claude_argv(app)) is None, _claude_argv(app)


# --- AC-5 -------------------------------------------------------------------

INVALID = ['""', '"   "', "123", "[sonnet]", "{a: b}", f'"{LONG}"', '"; rm -rf /"',
           '"$(touch PWNED)"', '"a b"', "\"'x'\"", '"x`id`"', '"-sonnet"', '"a\\nb"']


@pytest.mark.parametrize("value", INVALID)
def test_invalid_model_starts_without_model_flag(tmp_path, value):
    app, prompt = _start(tmp_path, _cfg(default=value), name="inv")
    argv = _claude_argv(app)
    assert "--model" not in argv, argv
    assert argv == ["claude", prompt], argv
    assert not (app.proj / "PWNED").exists()


# --- AC-6 -------------------------------------------------------------------

@pytest.mark.parametrize("config", [None, "autonomy:\n  mode: auto\n",
                                    "autonomy:\n  session_model: false\n",
                                    "autonomy:\n  session_model: sonnet\n",
                                    "autonomy:\n  session_model: [a, b]\n"])
def test_absent_disabled_or_broken_config_unchanged(tmp_path, config):
    app, prompt = _start(tmp_path, config, name="cfg")
    assert _claude_argv(app) == ["claude", prompt], _claude_argv(app)


def test_start_session_without_model_builds_old_command(tmp_path, monkeypatch):
    app = App(tmp_path / "p", auftrag=False)
    for key, value in app.umwelt().items():
        monkeypatch.setenv(key, value)
    for key in ("HERDR_WORKSPACE_ID", ENV_KEY):
        monkeypatch.delenv(key, raising=False)
    sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
    import herdr_bridge
    assert herdr_bridge.start_session("PROMPT", app.proj, "l", track=False)[0]
    assert herdr_bridge.start_session("PROMPT", app.proj, "l", model="sonnet", track=False)[0]
    argvs = [json.loads(c[3])["argv"] for c in app.calls("herdr-app")]
    assert len(argvs) == 2, app.calls()
    assert argvs[0][argvs[0].index("claude"):] == ["claude", "PROMPT"], argvs
    assert argvs[1][argvs[1].index("claude"):] == ["claude", "--model", "sonnet", "PROMPT"], argvs


# --- AC-7 -------------------------------------------------------------------

def test_full_model_id_accepted_and_quoted(tmp_path):
    app, prompt = _start(tmp_path, _cfg(default="claude-sonnet-5-5.v1_2"), name="full")
    argv = _claude_argv(app)
    assert argv == ["claude", "--model", "claude-sonnet-5-5.v1_2", prompt], argv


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
    # #825: nur Schnittstellen-Tokens (Konfig-Schlüssel, Befehle), keine Prosa.
    for word in ("session_model", "/20-analyse", "/30-write-spec"):
        assert word in doc, word
    cfg = (REPO_ROOT / "config.yaml").read_text(encoding="utf-8")
    assert "session_model" in cfg
    import yaml
    loaded = yaml.safe_load(cfg)
    # #782: im Framework-Repo eingeschaltet (vorher auskommentiertes Beispiel)
    assert (loaded.get("autonomy") or {}).get("session_model") == \
        {"default": "sonnet", "deep": "opus"}, loaded.get("autonomy")


# --- AC-10 ------------------------------------------------------------------

def test_without_herdr_cloud_inline_unchanged(tmp_path):
    app = App(tmp_path / "p", config=_cfg(default="sonnet"))
    proj = app.proj
    for kw in ({}, {"remote": True}):
        env = _env(proj, claude=True, **kw)
        env["PATH"] = str(app.root / "appbin") + os.pathsep + env["PATH"]
        res = _handoff(proj, "--start", env=env)
        assert res.returncode == 0, (res.stdout, res.stderr)
        assert "--model" not in res.stdout, res.stdout
        assert _kv(_parse(res.stdout)[0], "STARTED") == "no", res.stdout
    assert app.calls() == [], app.calls()


# --- AC-11 ------------------------------------------------------------------

def test_changelog_mentions_759():
    # #817: Versionen prueft zentral tests/test_readme_version_195.py.
    assert_changelog_mentions(759)
