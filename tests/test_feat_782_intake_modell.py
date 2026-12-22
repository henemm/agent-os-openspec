"""Intake setzt das Modell sofort (Issue #782).

Spec: docs/specs/fast/feat-782-intake-modell-herdr.md (Inline-Tests).

`workflow.py model-switch [--start]` vergleicht das Ziel-Modell (`_session_model`) mit dem
Modell der laufenden Sitzung (juengste Assistenten-Zeile im eigenen Transcript). #1385: Start
nur ueber die neue Herdr-App (Stub aus tests/test_herdr_app_uebergabe_1116.py).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import _kv, _parse  # noqa: E402
from test_feat_696_handoff_same import SID, STATE_RED_DONE, _ctx_env  # noqa: E402
from test_herdr_app_uebergabe_1116 import App  # noqa: E402

CFG = "autonomy:\n  session_model:\n{body}"


def _cfg(**kw) -> str:
    return CFG.format(body="".join(f"    {k}: {v}\n" for k, v in kw.items()))


def _transcript(root: Path, model: "str | None") -> Path:
    """CLAUDE_CONFIG_DIR mit `projects/x/<SID>.jsonl`; model None -> kein Transcript."""
    config = root / "claude-config"
    (config / "projects" / "x").mkdir(parents=True, exist_ok=True)
    if model is not None:
        lines = [{"type": "user", "message": {"content": "hallo"}},
                 {"type": "assistant", "message": {"model": model, "content": []}},
                 {"type": "assistant", "message": {"model": "<synthetic>", "content": []}},
                 "kaputt{"]
        (config / "projects" / "x" / f"{SID}.jsonl").write_text(
            "\n".join(l if isinstance(l, str) else json.dumps(l) for l in lines) + "\n")
    return config


def _ms(proj: Path, *args: str, env: dict):
    res = subprocess.run([sys.executable, str(proj / ".claude" / "hooks" / "workflow.py"),
                          "model-switch", *args], capture_output=True, text=True, env=env,
                         cwd=str(proj), timeout=60)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "Traceback" not in res.stderr, res.stderr
    return _parse(res.stdout)[0], res.stdout


def _setup(tmp_path, config, model, *, herdr=True, phase="phase5_tdd_red", score=None):
    app = App(tmp_path / "p", auftrag=False, config=config)
    app.feld(**STATE_RED_DONE)
    if phase != "phase5_tdd_red" or score is not None:
        app.feld(current_phase=phase, red_test_done=False,
                 **({"intake_score": score} if score is not None else {}))
    config_dir = _transcript(tmp_path, model)
    if herdr:
        env = app.umwelt(CLAUDE_CODE_SESSION_ID=SID)
    else:
        env = _ctx_env(app.proj, claude=True)
        env["PATH"] = str(app.root / "appbin") + os.pathsep + env["PATH"]
    env["CLAUDE_CONFIG_DIR"] = str(config_dir)
    return app, env


def _no_start(app: App) -> None:
    assert app.starts() == [], app.calls()


def test_opus_session_sonnet_target_starts_with_model(tmp_path):
    app, env = _setup(tmp_path, _cfg(default="sonnet", deep="opus"), "claude-opus-5-5")
    lines, out = _ms(app.proj, "--start", env=env)
    assert _kv(lines, "TARGET") == "sonnet", out
    assert _kv(lines, "CURRENT") == "opus", out
    assert _kv(lines, "SWITCH") == "yes", out
    assert _kv(lines, "STARTED") == "yes", out
    assert _kv(lines, "FOOTER").startswith("⏳"), out
    starts = app.starts()
    assert len(starts) == 1, app.calls()
    assert starts[0][1:3] == ["do", "space.new"], starts
    argv = json.loads(starts[0][3])["argv"]
    assert argv[argv.index("--model") + 1] == "sonnet", argv


def test_without_start_only_reports(tmp_path):
    app, env = _setup(tmp_path, _cfg(default="sonnet"), "claude-opus-5-5")
    lines, out = _ms(app.proj, env=env)
    assert _kv(lines, "SWITCH") == "yes", out
    assert _kv(lines, "STARTED") is None, out
    _no_start(app)


def test_same_family_no_switch(tmp_path):
    app, env = _setup(tmp_path, _cfg(default="sonnet"), "claude-sonnet-5-5")
    lines, out = _ms(app.proj, "--start", env=env)
    assert _kv(lines, "TARGET") == "sonnet", out
    assert _kv(lines, "CURRENT") == "sonnet", out
    assert _kv(lines, "SWITCH") == "no", out
    assert _kv(lines, "STARTED") is None, out
    _no_start(app)


def test_fable_default_gives_none(tmp_path):
    app, env = _setup(tmp_path, _cfg(default="Fable"), "claude-opus-5-5")
    lines, out = _ms(app.proj, "--start", env=env)
    assert _kv(lines, "TARGET") == "none", out
    assert _kv(lines, "SWITCH") == "no", out
    _no_start(app)


def test_fable_deep_falls_back_to_default(tmp_path):
    app, env = _setup(tmp_path, _cfg(default="sonnet", deep="claude-fable-1"),
                       "claude-sonnet-5-5", phase="phase2_analyse", score=5)
    lines, out = _ms(app.proj, env=env)
    assert _kv(lines, "TARGET") == "sonnet", out
    assert _kv(lines, "SWITCH") == "no", out


def test_fable_deep_and_default_none(tmp_path):
    app, env = _setup(tmp_path, _cfg(default="fable", deep="fable"), "claude-opus-5-5",
                       phase="phase2_analyse", score=5)
    lines, out = _ms(app.proj, env=env)
    assert _kv(lines, "TARGET") == "none", out


def test_deep_opus_still_chosen(tmp_path):
    app, env = _setup(tmp_path, _cfg(default="sonnet", deep="opus"), "claude-opus-5-5",
                       phase="phase2_analyse", score=5)
    lines, out = _ms(app.proj, env=env)
    assert _kv(lines, "TARGET") == "opus", out
    assert _kv(lines, "SWITCH") == "no", out


def test_without_session_model_block(tmp_path):
    app, env = _setup(tmp_path, None, "claude-opus-5-5")
    lines, out = _ms(app.proj, "--start", env=env)
    assert _kv(lines, "TARGET") == "none", out
    assert _kv(lines, "SWITCH") == "no", out
    _no_start(app)


def test_mismatch_without_herdr_gives_hint(tmp_path):
    app, env = _setup(tmp_path, _cfg(default="sonnet"), "claude-opus-5-5", herdr=False)
    lines, out = _ms(app.proj, "--start", env=env)
    assert _kv(lines, "SWITCH") == "hint", out
    hint = _kv(lines, "HINT")
    assert hint and "sonnet" in hint and "opus" in hint, out
    assert _kv(lines, "STARTED") is None, out
    _no_start(app)


def test_missing_transcript_unknown(tmp_path):
    app, env = _setup(tmp_path, _cfg(default="sonnet"), None)
    lines, out = _ms(app.proj, "--start", env=env)
    assert _kv(lines, "CURRENT") == "unknown", out
    assert _kv(lines, "SWITCH") == "no", out
    _no_start(app)


def test_unknown_family_full_name_lowercase(tmp_path):
    app, env = _setup(tmp_path, _cfg(default="sonnet"), "Claude-Mystery-9", herdr=False)
    lines, out = _ms(app.proj, env=env)
    assert _kv(lines, "CURRENT") == "claude-mystery-9", out
    assert _kv(lines, "SWITCH") == "hint", out


def test_intake_command_mentions_model_switch():
    repo = Path(__file__).resolve().parent.parent
    for path in ("core/commands/00-intake.md", "skills/00-intake/SKILL.md"):
        assert "model-switch --start" in (repo / path).read_text(encoding="utf-8"), path
