"""#1574: `workflow.py close-self` waehlt den Weg, die eigene Sitzung zu schliessen."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core" / "hooks"))
import selbst_schliessen as ss  # noqa: E402

SPACE = "sp9"


def _hc(terminals):
    """Simuliertes `hc`: get -> eigenes Terminal, ls --json -> Liste."""
    def run(args):
        if args[0] == "get":
            return json.dumps({"labels": {"herdr.space": SPACE}} if SPACE else {})
        return json.dumps({"terminals": terminals})
    return run


def _plan(tmp_path, socket=True, terminals=None, same=False, run=None):
    sock = tmp_path / "app.sock"
    if socket:
        sock.write_text("")
    terms = terminals if terminals is not None else [{"address": "t1", "labels": {"herdr.space": SPACE}}]
    return ss.plan("t1", same=same, sock=sock, hc_run=run or _hc(terms))


def test_ac1_ohne_socket_hc_kill(tmp_path):
    art, cmd = _plan(tmp_path, socket=False)
    assert art == "hc-kill" and cmd == ["hc", "kill", "t1"]


def test_ac2_mit_socket_allein_space_close_mit_id(tmp_path):
    art, cmd = _plan(tmp_path)
    assert art == "space-close"
    assert cmd == ["herdr-app", "do", "space.close", "--id", SPACE, "--confirmed", "true"]


def test_ac2_ohne_kennung_nie_space_close(tmp_path):
    art, cmd = _plan(tmp_path, run=lambda a: json.dumps({"labels": {}}))
    assert art == "hc-kill" and "space.close" not in cmd


def test_ac3_weitere_terminals_im_bereich_bleiben(tmp_path):
    terms = [{"address": "t1", "labels": {"herdr.space": SPACE}},
             {"address": "t2", "labels": {"herdr.space": SPACE}}]
    art, cmd = _plan(tmp_path, terminals=terms)
    assert art == "hc-kill" and cmd == ["hc", "kill", "t1"]


def test_ac3_same_immer_hc_kill(tmp_path):
    art, _ = _plan(tmp_path, same=True)
    assert art == "hc-kill"


def test_ac3_hc_fehler_faellt_auf_hc_kill(tmp_path):
    def boom(args):
        raise OSError("hc fehlt")
    art, _ = _plan(tmp_path, run=boom)
    assert art == "hc-kill"


def test_cli_dry_run_ohne_terminal_fehler():
    env = {"PATH": "/usr/bin:/bin"}
    r = subprocess.run([sys.executable, str(ROOT / "core/hooks/workflow.py"), "close-self", "--dry-run"],
                       capture_output=True, text=True, env=env, cwd=ROOT)
    assert r.returncode == 1


def test_cli_dry_run_ausgabe(tmp_path):
    env = {"PATH": "/usr/bin:/bin", "HC_TERMINAL_ID": "t1", "HERDR_APP_SOCK": str(tmp_path / "nein")}
    r = subprocess.run([sys.executable, str(ROOT / "core/hooks/workflow.py"), "close-self", "--dry-run"],
                       capture_output=True, text=True, env=env, cwd=ROOT)
    assert r.returncode == 0
    assert "CLOSE=hc-kill" in r.stdout and "hc kill t1" in r.stdout


def test_ac4_texte_nennen_close_self(monkeypatch):
    import herdr_env
    monkeypatch.setenv("HC_TERMINAL_ID", "t6x")
    monkeypatch.setattr(herdr_env, "umgebung", lambda: "hc")
    text = herdr_env.start_hinweis()
    assert "close-self" in text and len(text) <= 800
    assert "close-self" in (ROOT / "core/agents/leitstand.md").read_text()
    import re
    wf = (ROOT / "core/hooks/workflow.py").read_text()
    assert "close-self" in re.search(r"SCHLIESSEN_EIGENES = \((.*?)\)\n", wf, re.S).group(1)
