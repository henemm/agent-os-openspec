"""Klick auf den Dateinamen eines Bildes (#1693): hooks/klick/bin/open öffnet die Großansicht."""
import json
import os
import subprocess
import urllib.parse
from pathlib import Path

import pytest

BIN = Path(__file__).resolve().parent.parent / "hooks/klick/bin"


def skript(pfad, text):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text("#!/bin/sh\n" + text)
    pfad.chmod(0o755)
    return pfad


@pytest.fixture
def klick(tmp_path):
    """Ruft den Vorschalter mit nachgebautem hc auf; liefert (Exit, Marken, Argumente des echten open)."""
    def lies(name):
        datei = tmp_path / name
        return datei.read_text().splitlines() if datei.exists() else []

    def lauf(*args, holt_ab=True, programm="open", **umgebung):
        hc = '[ "$1" = label ] && printf "%s\\n" "$2 $3" >> "$HOME/marken"\n'
        hc += "exit 0\n" if holt_ab else '[ "$1" = get ] && echo \'{"openspec.bild":"x"}\'\nexit 0\n'
        skript(tmp_path / ".local/bin/hc", hc)
        echt = skript(tmp_path / "echt", 'for a; do printf "%s\\n" "$a"; done > "$HOME/echt.log"\nexit 7\n')
        env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path), "HC_TERMINAL_ID": "t1",
               "OPENSPEC_ECHTES_OPEN": str(echt)} | umgebung
        r = subprocess.run([str(BIN / programm), *args], env=env, timeout=30)
        return r.returncode, lies("marken"), lies("echt.log")
    return lauf


@pytest.fixture
def bild(tmp_path):
    p = tmp_path / 'Mein "Bild" \\ é 1.PNG'
    p.write_bytes(b"x")
    return str(p)


def test_klick_auf_bildnamen_ruft_die_grossansicht(klick, bild):
    code, marken, echt = klick("-R", "--", bild)
    assert (code, echt) == (0, [])
    ziel, marke = marken[0].split(" ", 1)
    assert ziel == "t1"
    marke = json.loads(marke.removeprefix("openspec.bild="))
    assert marke["p"] == [bild] and isinstance(marke["n"], str) and marke["n"]


def test_holt_die_app_die_marke_nicht_ab_zeigt_der_finder_die_datei(klick, bild):
    code, marken, echt = klick("-R", "--", bild, holt_ab=False)
    assert (code, echt) == (7, ["-R", "--", bild])
    assert marken[-1] == "t1 openspec.bild="


@pytest.mark.parametrize("args, umgebung", [
    (["-R", "--", "BILD"], {"CLAUDECODE": "1"}),
    (["-R", "--", "BILD"], {"HC_TERMINAL_ID": ""}),
    (["BILD"], {}),
    (["-R", "BILD"], {}),
    (["-R", "--", "/etc/hosts"], {}),
    (["-R", "--", "/gibt/es/nicht.png"], {}),
    (["https://example.com/a.png"], {}),
    ([], {}),
])
def test_alles_andere_geht_unveraendert_an_das_system(klick, bild, args, umgebung):
    args = [bild if a == "BILD" else a for a in args]
    assert klick(*args, **umgebung) == (7, [], args)


def zeige_im_dateimanager(url):
    """Der Aufruf von Claude Code 2.1.358 unter Linux, gemessen im Prüffenster."""
    return ["--session", "--print-reply", "--dest=org.freedesktop.FileManager1", "--type=method_call",
            "/org/freedesktop/FileManager1", "org.freedesktop.FileManager1.ShowItems",
            f"array:string:{url}", "string:"]


def test_linux_klick_auf_bildnamen_ruft_die_grossansicht(klick, bild):
    args = zeige_im_dateimanager("file://" + urllib.parse.quote(bild))
    code, marken, echt = klick(*args, programm="dbus-send")
    assert (code, echt) == (0, [])
    assert json.loads(marken[0].split("openspec.bild=", 1)[1])["p"] == [bild]


@pytest.mark.parametrize("args", [
    zeige_im_dateimanager("file:///etc/hosts"),
    ["--session", "--dest=org.freedesktop.Notifications", "/org/x", "org.x.Notify", "string:a.png"],
])
def test_linux_alles_andere_geht_unveraendert_an_das_system(klick, args):
    assert klick(*args, programm="dbus-send") == (7, [], args)
