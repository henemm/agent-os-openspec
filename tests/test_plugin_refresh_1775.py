"""#1775: Hauptordner bleiben nicht alt, Fehlschläge stehen im Protokoll, Verteilen ohne hc-Liste.

Die claude-Attrappe verhält sich wie gemessen (Claude Code 2.1.352, anthropics/claude-code#92121):
`plugin update --scope s` aktualisiert den ersten Eintrag desselben Repos und Scopes, egal aus
welchem Ordner; ein Netzfehler endet mit Exit 1 und `outcome: failed`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_plugin_refresh_746 import (  # noqa: E402
    PLUGIN_ID, World, _fake, _refresh_log, ok)

NEU, ALT = "4.150.0", "4.148.0"

CLAUDE = r'''#!__PY__
import json, os, sys
LOG, FX, FILE = __LOG__, __FX__, __FILE__
args = sys.argv[1:]
https = os.environ.get("CLAUDE_CODE_PLUGIN_PREFER_HTTPS") == "1"
with open(LOG, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"args": args, "cwd": os.getcwd(), "https": https}) + "\n")
fx = json.load(open(FX, encoding="utf-8"))
root = lambda p: p.split("/.claude/worktrees/", 1)[0]
broken = fx.get("ssh_kaputt") and not https or fx.get("alles_kaputt")
if args[:3] == ["plugin", "marketplace", "update"]:
    if broken:
        sys.stderr.write("Failed to refresh marketplace\n")
        sys.exit(1)
    sys.exit(0)
if broken or os.path.basename(os.getcwd()) == fx.get("kaputter_ordner"):
    print(json.dumps({"outcome": "failed", "failureCode": "error_network",
                      "message": "ssh: connect to host github.com port 22: Operation timed out"}))
    sys.exit(1)
scope = args[args.index("--scope") + 1]
data = json.load(open(FILE, encoding="utf-8"))
for e in data["plugins"][args[2]]:
    p = e.get("projectPath")
    if e["scope"] == scope and (p is None or root(p) == os.getcwd()):
        old, e["version"] = e["version"], fx["version"]
        break
with open(FILE, "w", encoding="utf-8") as fh:
    json.dump(data, fh)
print(json.dumps({"outcome": "ok", "oldVersion": old, "newVersion": fx["version"],
                  "updateOutcome": "up_to_date" if old == fx["version"] else "updated"}))
'''

SSH = r'''#!__PY__
import json, sys
args = sys.argv[1:]
data = b"" if "-G" in args else sys.stdin.buffer.read()
with open(__LOG__, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"args": args, "stdin_len": len(data)}) + "\n")
if "-G" in args:
    host = args[-1]
    print("user hem\nhostname " + json.load(open(__FX__, encoding="utf-8")).get(host, host))
'''


@pytest.fixture
def world(tmp_path) -> World:
    w = World(tmp_path / "w")
    _fake(w.bin / "claude", CLAUDE, log=w.claude_log, fx=w.claude_fx, file=w.installed)
    w.set_claude(version=NEU)
    return w


def _projekt(tmp_path, name="proj"):
    root = tmp_path / name
    wt = root / ".claude" / "worktrees" / "wt1"
    wt.mkdir(parents=True)
    return root, wt


def _stand(world) -> dict:
    data = json.loads(world.installed.read_text(encoding="utf-8"))
    return {e.get("projectPath"): e["version"] for e in data["plugins"][PLUGIN_ID]}


def _log(world) -> str:
    return _refresh_log(world).read_text(encoding="utf-8")


def _updates(world) -> list:
    return [c for c in world.claude_calls() if c["args"][:2] == ["plugin", "update"]]


def test_hauptordner_wird_aktualisiert_auch_wenn_arbeitskopie_vorn_steht(world, tmp_path):
    root, wt = _projekt(tmp_path)
    world.write_installed([world.entry("local", wt, ALT), world.entry("user", version=ALT),
                           world.entry("local", root, ALT)])
    original = world.installed.read_bytes()
    ok(world.run("update"))
    assert _stand(world) == {str(wt): ALT, None: NEU, str(root): NEU}
    assert f"installiert: {NEU}\n" in _log(world)
    assert "nicht aktualisiert" not in _log(world)
    assert any(b.read_bytes() == original
               for b in world.installed.parent.glob("installed_plugins.json.bak*"))


def test_reihenfolge_bleibt_unberuehrt_wenn_hauptordner_vorn_steht(world, tmp_path):
    root, wt = _projekt(tmp_path)
    world.write_installed([world.entry("local", root, NEU), world.entry("local", wt, ALT)])
    ok(world.run("update"))
    assert list(_stand(world)) == [str(root), str(wt)]
    assert not list(world.installed.parent.glob("installed_plugins.json.bak*"))


def test_umsortieren_laesst_andere_projekte_und_scopes_an_ihrem_platz(world, tmp_path):
    root, wt = _projekt(tmp_path)
    other, other_wt = _projekt(tmp_path, "anderes")
    vorher = [world.entry("local", wt, ALT), world.entry("local", other, NEU),
              world.entry("project", wt, NEU), world.entry("local", root, ALT),
              world.entry("local", other_wt, ALT)]
    world.write_installed(vorher)
    ok(world.run("update"))
    data = json.loads(world.installed.read_text(encoding="utf-8"))["plugins"][PLUGIN_ID]
    assert [(e["scope"], e["projectPath"]) for e in data] == [
        ("local", str(root)), ("local", str(other)), ("project", str(wt)),
        ("local", str(wt)), ("local", str(other_wt))]
    assert data[3] == vorher[0], "Arbeitskopie-Eintrag verändert"


def test_ssh_ausfall_wird_ueber_https_wiederholt(world, tmp_path):
    root, _wt = _projekt(tmp_path)
    world.write_installed([world.entry("user", version=ALT), world.entry("local", root, ALT)])
    world.set_claude(version=NEU, ssh_kaputt=True)
    ok(world.run("update"))
    assert _stand(world) == {None: NEU, str(root): NEU}
    assert "nicht aktualisiert" not in _log(world)
    # Nach dem ersten Erfolg bleibt es bei HTTPS, statt je Projekt erneut auf SSH zu warten.
    assert [c["https"] for c in world.claude_calls()] == [False, True, True, True]


def test_zurueckgebliebener_ordner_steht_im_protokoll(world, tmp_path):
    root, _wt = _projekt(tmp_path)
    world.write_installed([world.entry("user", version=ALT), world.entry("local", root, ALT)])
    world.set_claude(version=NEU, kaputter_ordner=root.name)
    ok(world.run("update"))
    assert _stand(world) == {None: NEU, str(root): ALT}
    zeile = [ln for ln in _log(world).splitlines() if "nicht aktualisiert:" in ln]
    assert len(zeile) == 1, _log(world)
    for teil in (str(root), "(local)", ALT, f"statt {NEU}", "port 22: Operation timed out"):
        assert teil in zeile[0]
    assert "\n" not in zeile[0]


def test_kein_erfolg_gemeldet_wenn_alles_scheitert(world):
    world.write_installed([world.entry("user", version=ALT)])
    world.set_claude(version=NEU, alles_kaputt=True)
    ok(world.run("update"))
    log = _log(world)
    assert f"installiert: {NEU}" not in log
    assert "Marktplatz testmarkt nicht aktualisiert: Failed to refresh marketplace" in log
    assert f"nicht aktualisiert: Nutzer (user) {ALT}" in log
    assert not world.state.exists() or "target_version" not in world.read_state()


def _ssh_world(world, hosts: dict, machines=None) -> None:
    fx = world.fx / "ssh.json"
    fx.write_text(json.dumps(hosts), encoding="utf-8")
    _fake(world.ssh_bin, SSH, log=world.ssh_log, fx=fx)
    world.write_installed([world.entry("user", version=NEU)])
    world.set_herdr(agent_list=[[]], machines=machines)


def _ziele(world) -> list:
    return [c["args"][-2] for c in world.ssh_calls() if "run --local-only" in c["args"][-1]]


def test_ohne_hc_rechnerliste_gehen_die_bekannten_ssh_ziele(world):
    """mba und imac kennt die ssh-Konfiguration nicht, henemm ist dieser Rechner selbst."""
    _ssh_world(world, {"mbp": "192.0.2.7", "henemm": "127.0.0.1"})
    ok(world.run("run"))
    assert _ziele(world) == ["mbp"]


def test_mit_hc_rechnerliste_gilt_nur_sie(world):
    _ssh_world(world, {"mbp": "192.0.2.7"}, [
        {"name": "imac", "target": "imac", "state": "connected"},
        {"name": "alt", "target": "alt", "state": "disconnected"}])
    ok(world.run("run"))
    assert _ziele(world) == ["imac"]


def test_nur_getrennte_rechner_loesen_keinen_rueckfall_aus(world):
    _ssh_world(world, {"mbp": "192.0.2.7"}, [
        {"name": "alt", "target": "alt", "state": "disconnected"}])
    ok(world.run("run"))
    assert world.ssh_calls() == []


def test_local_only_verteilt_auch_ohne_rechnerliste_nicht(world):
    _ssh_world(world, {"mbp": "192.0.2.7"})
    ok(world.run("run", "--local-only"))
    assert world.ssh_calls() == []


# --- Befunde der Gegenprüfung

def test_unlesbare_datei_nach_marktplatz_bricht_den_lauf_nicht_ab(world):
    """Liest sich die Datei nach `marketplace update` nicht, gilt der Stand von davor."""
    world.write_installed([world.entry("user", version=ALT)])
    fake = world.bin / "claude"
    fake.write_text(fake.read_text(encoding="utf-8").replace(
        "    sys.exit(0)\nif broken", "    open(FILE, 'w').write('{\"plug')\n    sys.exit(0)\nif broken"),
        encoding="utf-8")
    ok(world.run("update"))
    assert len(_updates(world)) >= 1
    assert "nicht aktualisiert: Nutzer (user)" in _log(world)


def test_protokoll_nennt_die_ursache_einer_mehrzeiligen_git_meldung(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "core" / "hooks"))
    import plugin_refresh as pr
    text = ("Failed to clone\nssh: connect to host github.com port 22: Operation timed out\n"
            "fatal: Could not read from remote repository.\n\nPlease make sure you have the "
            "correct access rights\nand the repository exists.\n")
    assert pr._cause(text) == "ssh: connect to host github.com port 22: Operation timed out"
    assert pr._cause("Traceback (most recent call last):\n  x\nValueError: kaputt\n") == "ValueError: kaputt"


def test_nach_ablauf_der_frist_keine_zweiten_versuche(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "core" / "hooks"))
    import plugin_refresh as pr
    calls = []
    monkeypatch.setattr(pr, "_call", lambda *a, **k: calls.append(a))
    updater = pr._Updater("claude")
    assert updater.call(["x"], 1, "/")[1] and len(calls) == 2
    updater.retry_until = 0
    assert updater.call(["x"], 1, "/")[1] and len(calls) == 3


def test_umsortieren_erhaelt_verweis_und_dateirechte(world, tmp_path):
    root, wt = _projekt(tmp_path)
    world.write_installed([world.entry("local", wt, ALT), world.entry("local", root, ALT)])
    echt = tmp_path / "echt.json"
    world.installed.rename(echt)
    echt.chmod(0o600)
    world.installed.symlink_to(echt)
    ok(world.run("update"))
    assert _stand(world)[str(root)] == NEU
    assert world.installed.is_symlink() and echt.stat().st_mode & 0o777 == 0o600


# --- #1792: über SSH gestartet fehlt ~/.local/bin im PATH

def _einrichter(tmp_path, monkeypatch, quelle):
    """Installation mit beiden Einrichtern; PATH wie über SSH, `herdr-app` nur in ~/.local/bin."""
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "core" / "hooks"))
    import plugin_refresh as pr
    home, scripts = tmp_path / "home", tmp_path / "plugin" / "scripts"
    for ordner in (scripts, home / ".local/bin", home / ".claude/plugins",
                   home / ".config/herdr-app/mods/openspec-cockpit"):
        ordner.mkdir(parents=True)
    for name in ("herdr_app_cockpit.py", "herdr_app_leitstand.py"):
        (scripts / name).write_text(quelle, encoding="utf-8")
    app = home / ".local/bin/herdr-app"
    app.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    app.chmod(0o755)
    (home / ".config/herdr-app/mods/openspec-cockpit/installation.json").write_text("{}")
    (home / ".claude/plugins/installed_plugins.json").write_text(json.dumps({"plugins": {
        PLUGIN_ID: [{"scope": "user", "version": NEU, "installPath": str(tmp_path / "plugin")}]}}))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    monkeypatch.delenv("HERDR_APP_HOME", raising=False)
    monkeypatch.delenv("OPENSPEC_PLUGIN_REFRESH_BIN_DIRS", raising=False)
    return pr, home / ".claude/openspec/plugin_refresh.log"


def test_einrichten_findet_herdr_app_ohne_local_bin_im_path(tmp_path, monkeypatch):
    pr, log = _einrichter(tmp_path, monkeypatch,
                          "import subprocess\nsubprocess.run(['herdr-app', 'check'], check=True)\n")
    assert pr.sync_cockpit() is True and pr.sync_leitstand() is True
    assert "Cockpit neu eingerichtet\n" in log.read_text(encoding="utf-8")


def test_gescheitertes_einrichten_nennt_den_grund(tmp_path, monkeypatch):
    pr, log = _einrichter(tmp_path, monkeypatch, "raise SystemExit('Fehler: Layout kaputt\\n  x = {\\n  }')\n")
    assert pr.sync_cockpit() is False and pr.sync_leitstand() is False
    text = log.read_text(encoding="utf-8")
    assert "Cockpit nicht neu eingerichtet: Fehler: Layout kaputt\n" in text
    assert "Leitstand-Vorlage nicht erneuert: Fehler: Layout kaputt\n" in text
