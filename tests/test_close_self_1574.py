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


# --- #1646: space.close scheitert (Label ohne App-Bereich) -> hc kill + sichtbare Meldung

def test_1646_shell_zeile_faellt_bei_space_close_fehler_auf_hc_kill(tmp_path):
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "herdr-app").write_text('#!/bin/sh\necho \'{"error":"no space"}\'\nexit 1\n')
    (fake / "hc").write_text(f'#!/bin/sh\necho "$@" > {tmp_path}/hc.out\n')
    for f in fake.iterdir():
        f.chmod(0o755)
    log = tmp_path / "close-self.log"
    cmd = ["herdr-app", "do", "space.close", "--id", "spX", "--confirmed", "true"]
    line = ss.shell_line("space-close", cmd, "t1", 0, str(log))
    r = subprocess.run(["sh", "-c", line], env={"PATH": f"{fake}:/usr/bin:/bin"},
                       capture_output=True, text=True)
    assert (tmp_path / "hc.out").read_text().strip() == "kill t1"
    text = log.read_text()
    assert "space.close" in text and "no space" in text and "hc kill t1" in text


def test_1646_shell_zeile_ohne_fehler_kein_hc_kill(tmp_path):
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "herdr-app").write_text("#!/bin/sh\nexit 0\n")
    (fake / "hc").write_text(f'#!/bin/sh\necho "$@" > {tmp_path}/hc.out\n')
    for f in fake.iterdir():
        f.chmod(0o755)
    line = ss.shell_line("space-close", ["herdr-app", "do", "space.close"], "t1", 0,
                         str(tmp_path / "l.log"))
    subprocess.run(["sh", "-c", line], env={"PATH": f"{fake}:/usr/bin:/bin"})
    assert not (tmp_path / "hc.out").exists()
