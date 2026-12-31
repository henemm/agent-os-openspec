"""Herdr-App: Bilder dieser Sitzung fenstergroß zeigen (#1693).

Suchskript (SUCHSKRIPT aus bild.js) mit Wegwerf-HOME, echtem Prozessbaum und `hc`-Attrappe; reine Logik unter
node (zielTerminal, rechnerVon, sammle mit Attrappen, fernes Kopieren mit Größengrenze); Textprüfung
mod.json/main.js/bild.js/link.js; Kürzel in keys.json per herdr_app_bild.py einrichten/entfernen.
"""
import base64
import json
import os
import re
import shutil
import signal
import struct
import subprocess
import time
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "core" / "herdr-app" / "openspec-bild"
SKRIPT = ROOT / "scripts" / "herdr_app_bild.py"
NODE = shutil.which("node")
PYTHON = shutil.which("python3")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
braucht_python = pytest.mark.skipif(PYTHON is None, reason="python3 fehlt")
braucht_sips = pytest.mark.skipif(shutil.which("sips") is None, reason="sips fehlt (nur macOS)")
SYSTEMPFAD = "/usr/bin:/bin:/usr/sbin:/sbin"
TITEL = "Bilder dieser Sitzung groß zeigen"
KUERZEL, AKTION = "cmd-shift-i", "mod.open:openspec-bild"
KEINE_BILDER, KEINE_SITZUNG = "Keine Bilder in dieser Sitzung", "Keine Sitzung gewählt"
ZEHN_MB = 10 * 1024 * 1024


def js(ausdruck, **e):
    """Wertet `ausdruck` (async) mit `b` = Modul bild.js aus; Eingaben liegen in `e`."""
    modul = "data:text/javascript;base64," + base64.b64encode((MOD / "bild.js").read_bytes()).decode()
    code = (f"import * as b from {json.dumps(modul)};"
            "import fs from 'node:fs'; const e = JSON.parse(fs.readFileSync(0, 'utf8'));"
            f"const r = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(r ?? null));")
    lauf = subprocess.run([NODE, "--input-type=module", "-e", code], input=json.dumps(e),
                          capture_output=True, text=True, timeout=60)
    assert lauf.returncode == 0, lauf.stderr
    return json.loads(lauf.stdout)


def text(werte):
    return json.dumps(werte, ensure_ascii=False)


# --- AC-1 / AC-2: Suchskript -----------------------------------------------------------

@pytest.fixture
def suchskript():
    if NODE is None:
        pytest.skip("node fehlt")
    return js("return typeof b.SUCHSKRIPT === 'string' ? b.SUCHSKRIPT : null;")


@pytest.fixture
def baum():
    """Echter Prozessbaum: dieser Test (Terminal) → sh (Shell-PID) → … → sleep (Programm)."""
    laeufe = []

    def starte(tiefe=1):
        befehl = "/bin/sleep 60; :"
        for _ in range(tiefe - 1):
            befehl = f"/bin/sh -c '{befehl}'; :"
        lauf = subprocess.Popen(["/bin/sh", "-c", befehl], start_new_session=True)
        laeufe.append(lauf)
        programm = None
        for _ in range(100):
            ps = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,command="], capture_output=True, text=True).stdout
            eltern = {}
            for zeile in ps.splitlines():
                teile = zeile.split(None, 2)
                if len(teile) == 3:
                    eltern[int(teile[0])] = (int(teile[1]), teile[2])
            for pid, (ppid, kommando) in eltern.items():
                if "sleep 60" not in kommando or kommando.startswith("/bin/sh"):
                    continue
                p = ppid
                while p in eltern and p != lauf.pid:
                    p = eltern[p][0]
                if p == lauf.pid:
                    programm = pid
            if programm:
                break
            time.sleep(0.05)
        assert programm, "Kindprozess nicht gefunden"
        return lauf.pid, programm

    yield starte
    for lauf in laeufe:
        try:
            os.killpg(lauf.pid, signal.SIGKILL)
        except OSError:
            pass
        lauf.wait(timeout=10)


def lesen(i, pfad, name="Read"):
    return {"type": "assistant", "uuid": f"u{i}", "timestamp": f"2026-12-27T10:00:{i:02d}Z",
            "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": f"toolu_{i}", "name": name, "input": {"file_path": pfad}}]}}


def ergebnis(i):
    return {"type": "user", "uuid": f"r{i}", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": f"toolu_{i}", "content": "ok /x/schein.png"}]}}


def schreibe_verlauf(datei, eintraege):
    datei.parent.mkdir(parents=True, exist_ok=True)
    zeilen = [e if isinstance(e, str) else json.dumps(e) for e in eintraege]
    datei.write_text("\n".join(zeilen) + "\n", encoding="utf-8")


@pytest.fixture
def heim(tmp_path):
    """Wegwerf-HOME mit Bildern, Verlauf der Sitzung und einem alten Verlauf (vor /clear) als Köder."""
    home = tmp_path / "home"
    bilder = tmp_path / "bilder"
    bilder.mkdir()
    for name in ("a.png", "b.JPG", "c.webp", "alt.png", "notiz.md", "gesperrt.png", "neu.gif"):
        (bilder / name).write_bytes(b"x")
    (bilder / "gesperrt.png").chmod(0)
    p = {n: str(bilder / n) for n in ("a.png", "b.JPG", "c.webp", "alt.png", "notiz.md", "gesperrt.png",
                                      "weg.png", "neu.gif")}
    sid, alt = "11111111-2222-3333-4444-555555555555", "99999999-8888-7777-6666-555555555555"
    schreibe_verlauf(home / ".claude/projects/-w-projekt" / f"{sid}.jsonl", [
        {"type": "user", "message": {"role": "user", "content": "zeig mir die Bilder"}},
        lesen(1, p["a.png"]), ergebnis(1),
        lesen(2, p["notiz.md"]), ergebnis(2),
        "{kaputte zeile",
        lesen(3, p["b.JPG"]), ergebnis(3),
        lesen(4, p["a.png"]), ergebnis(4),
        lesen(5, p["weg.png"]), ergebnis(5),
        lesen(6, p["gesperrt.png"]), ergebnis(6),
        lesen(7, p["c.webp"]), ergebnis(7),
        lesen(8, p["neu.gif"], name="Write"), ergebnis(8),
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "fertig"}]}},
    ])
    schreibe_verlauf(home / ".claude/projects/-w-projekt" / f"{alt}.jsonl", [lesen(1, p["alt.png"])])
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    hc_log = tmp_path / "hc.txt"
    (bin_ / "hc").write_text(f"""#!/bin/sh
printf '%s\\n' "$*" >> "{hc_log}"
[ "$1" = get ] || exit 2
[ -n "${{HC_FEHLER:-}}" ] && {{ echo "kein solches Terminal" >&2; exit 1; }}
printf '{{"address": "t5", "pid": %s, "state": "live", "cwd": "/w/projekt"}}\\n' "$HC_PID"
""")
    (bin_ / "hc").chmod(0o755)
    yield {"home": home, "bin": bin_, "hc_log": hc_log, "sid": sid, "alt": alt, "p": p}
    (bilder / "gesperrt.png").chmod(0o644)


def sitzung(heim, pid, sid):
    datei = heim["home"] / ".claude/sessions" / f"{pid}.json"
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(json.dumps({"pid": pid, "sessionId": sid, "cwd": "/w/projekt", "startedAt": 1798375304547}))
    return datei


def suche(skript, heim, shell_pid, kennung="t5", mit_hc=True, **env):
    assert skript, "bild.js exportiert SUCHSKRIPT (Python-Quelltext) nicht"
    pfad = f"{heim['bin']}:{SYSTEMPFAD}" if mit_hc else SYSTEMPFAD
    umgebung = {"HOME": str(heim["home"]), "PATH": pfad, "HC_PID": str(shell_pid), "LANG": "C.UTF-8", **env}
    return subprocess.run([PYTHON, "-I", "-c", skript, kennung], capture_output=True, text=True, timeout=30,
                          env=umgebung)


@braucht_python
@pytest.mark.parametrize("tiefe", [1, 2], ids=["kind", "enkel"])
def test_ac1_suchskript_liefert_lesbare_bilder_neuestes_zuerst(suchskript, heim, baum, tiefe):
    shell, programm = baum(tiefe)
    sitzung(heim, programm, heim["sid"])
    sitzung(heim, os.getpid(), heim["alt"])  # Vorfahr (Terminal), kein Nachfahre: zählt nicht
    lauf = suche(suchskript, heim, shell)
    assert lauf.returncode == 0, lauf.stderr
    p = heim["p"]
    assert lauf.stdout.splitlines() == [p["c.webp"], p["a.png"], p["b.JPG"]], lauf.stdout + lauf.stderr
    assert "Traceback" not in lauf.stderr
    assert "t5" in heim["hc_log"].read_text(), "hc get mit der Terminal-Kennung"


def schicken(i, dateien, cwd=None):
    e = {"type": "assistant", "uuid": f"u{i}", "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": f"toolu_{i}", "name": "SendUserFile",
         "input": {"files": dateien, "caption": "Entwurf", "status": "normal"}}]}}
    return {**e, "cwd": cwd} if cwd else e


@braucht_python
def test_geschickte_bilder_zaehlen_mit(suchskript, heim, baum):
    """PO 31.12.2026: nur mit SendUserFile geschickte Bilder ergaben „Keine Bilder in dieser Sitzung“."""
    shell, programm = baum(1)
    sitzung(heim, programm, heim["sid"])
    p, ordner = heim["p"], os.path.dirname(heim["p"]["a.png"])
    schreibe_verlauf(heim["home"] / ".claude/projects/-w-projekt" / f"{heim['sid']}.jsonl", [
        schicken(1, [p["alt.png"], p["notiz.md"]]),
        lesen(2, p["a.png"]),
        schicken(3, ["./c.webp", "../bilder/b.JPG", "weg.png"], cwd=ordner),
        schicken(4, ["neu.gif"]),            # relativ ohne Arbeitsordner: nicht auffindbar
        schicken(5, "neu.gif", cwd=ordner),  # unerwartete Form
        schicken(6, [None, 7], cwd=ordner),
        schicken(7, [p["alt.png"]]),
        lesen(8, p["a.png"]),
        schicken(9, ["a.png"], cwd=ordner),  # dasselbe Bild relativ: nur einmal
    ])
    lauf = suche(suchskript, heim, shell)
    assert lauf.stdout.splitlines() == [p["a.png"], p["alt.png"], p["c.webp"], p["b.JPG"]], lauf.stdout + lauf.stderr


@braucht_python
def test_ac1_neuer_verlauf_nach_clear_gilt(suchskript, heim, baum):
    shell, programm = baum()
    sitzung(heim, programm, heim["alt"])
    lauf = suche(suchskript, heim, shell)
    assert lauf.returncode == 0, lauf.stderr
    assert lauf.stdout.splitlines() == [heim["p"]["alt.png"]]


@braucht_python
def test_suchskript_findet_hc_ausserhalb_des_suchpfads(suchskript, heim, baum):
    """Ferne Sitzung: `hc` liegt in ~/.local/bin, der Suchpfad kennt den Ordner nicht (Blättern blieb bei „1 / 1“)."""
    shell, programm = baum()
    sitzung(heim, programm, heim["sid"])
    ziel = heim["home"] / ".local/bin/hc"
    ziel.parent.mkdir(parents=True)
    ziel.symlink_to(heim["bin"] / "hc")
    lauf = suche(suchskript, heim, shell, mit_hc=False)
    p = heim["p"]
    assert lauf.stdout.splitlines() == [p["c.webp"], p["a.png"], p["b.JPG"]], lauf.stdout + lauf.stderr


@braucht_python
@pytest.mark.parametrize("fall", ["kein-programm", "kein-verlauf", "hc-fehler", "hc-fehlt", "sitzung-kaputt"])
def test_ac2_suchskript_ohne_treffer_still(suchskript, heim, baum, fall):
    shell, programm = baum()
    sitzung(heim, os.getpid(), heim["sid"])  # nur der Vorfahr hat eine Sitzung
    env, mit_hc = {}, True
    if fall == "kein-verlauf":
        sitzung(heim, programm, "00000000-0000-0000-0000-000000000000")
    elif fall == "hc-fehler":
        sitzung(heim, programm, heim["sid"])
        env["HC_FEHLER"] = "1"
    elif fall == "hc-fehlt":
        sitzung(heim, programm, heim["sid"])
        mit_hc = False
    elif fall == "sitzung-kaputt":
        (sitzung(heim, programm, heim["sid"])).write_text("{kaputt")
    lauf = suche(suchskript, heim, shell, mit_hc=mit_hc, **env)
    assert lauf.returncode == 0, lauf.stderr
    assert lauf.stdout == ""
    assert "Traceback" not in lauf.stderr and "Error" not in lauf.stderr, lauf.stderr


# --- AC-3: zielTerminal / rechnerVon ---------------------------------------------------

PANES = [
    {"pane": "p1", "terminal": "t1", "tab": "1", "focused": False},
    {"pane": "p2", "terminal": "imac/t9", "tab": "1", "focused": True},
    {"pane": "p3", "terminal": None, "mod": "openspec-cockpit", "tab": "1", "focused": False},
]
MOD_FOKUS = [
    {"pane": "p1", "terminal": "t1", "tab": "1", "focused": False},
    {"pane": "p3", "terminal": None, "mod": "openspec-cockpit", "tab": "1", "focused": True},
]


@braucht_node
@pytest.mark.parametrize("fokus,panes,erwartet", [
    ({"space": "s", "tab": "1", "pane": "p1", "terminal": "t5", "cwd": "/w"}, PANES, "t5"),
    ({"space": "s", "tab": "1", "pane": "p2", "terminal": None, "cwd": None}, PANES, "imac/t9"),
    (None, PANES, "imac/t9"),
    ({"space": "s", "tab": "1", "pane": "p3", "terminal": None, "cwd": None}, MOD_FOKUS, None),
    (None, [], None),
    (None, None, None),
], ids=["terminal-fokus", "nur-pane", "kein-fokus-pane", "mod-pane", "nichts", "ungueltig"])
def test_ac3_zielterminal(fokus, panes, erwartet):
    assert js("return b.zielTerminal(e.f, e.p);", f=fokus, p=panes) == erwartet


@braucht_node
@pytest.mark.parametrize("adresse,erwartet", [("imac/t5", "imac"), ("t5", None), ("", None), (None, None),
                                              ("macbook-pro/t1g7", "macbook-pro")])
def test_ac3_rechnervon(adresse, erwartet):
    assert js("return b.rechnerVon(e.a);", a=adresse) == erwartet


# --- AC-4: sammle mit Attrappen ----------------------------------------------------------

OK = {"code": 0, "stdout": "1600 900\n", "stderr": ""}
TREFFER = {"code": 0, "stdout": "/a/neu.png\n/a/alt.jpg\n", "stderr": ""}
LEER = {"code": 0, "stdout": "", "stderr": ""}
ZEILEN = ["⏺ Read(docs/a.png)", "  siehe /abs/b.jpg", "notiz a.md"]
LESBAR = ["/w/docs/a.png", "/abs/b.jpg"]


def sammle(terminal, suche_erg=TREFFER, kopie=OK, suche_wirft=False, zeilen=ZEILEN):
    return js("""
const log = {exec: [], notify: []};
const deps = {
  ordner: '/app/cache/openspec-bilder', anzeige: 'cache/openspec-bilder',
  zeilen: e.zeilen, cwd: '/w', lesbar: async p => e.lesbar.includes(p),
  exec: async (c, a, o) => {
    log.exec.push([c, a, o ?? null]);
    if (c === 'python3') { if (e.wirft) throw new Error('weg'); return e.suche; }
    return e.kopie;
  },
  notify: n => { log.notify.push(n); return 'n1'; },
};
const r = await b.sammle(e.t, deps);
return {r, log, skript: b.SUCHSKRIPT ?? null};""", t=terminal, suche=suche_erg, kopie=kopie, wirft=suche_wirft,
              zeilen=zeilen, lesbar=LESBAR)


def suchlaeufe(a):
    return [x for x in a["log"]["exec"] if x[0] == "python3"]


def kopierlaeufe(a):
    return [x for x in a["log"]["exec"] if x[0] != "python3"]


@braucht_node
def test_ac4_lokal_sucht_und_kopiert_erstes_bild():
    a = sammle("t5")
    (lauf,) = suchlaeufe(a)
    assert lauf[1][:3] == ["-I", "-c", a["skript"]] and lauf[1][-1] == "t5"
    assert not (lauf[2] or {}).get("on"), "lokal ohne on"
    kopie = kopierlaeufe(a)[0]
    befehl = " ".join([kopie[0], *map(str, kopie[1])])
    assert "/a/neu.png" in kopie[1] and re.search(r"(?:^|\s)cp\s", befehl), befehl
    assert "hc exec" not in text(kopie)
    r = a["r"]
    assert r["pfad"].startswith("cache/openspec-bilder/")
    assert (r["breite"], r["hoehe"]) == (1600, 900)
    assert r["liste"] == ["/a/neu.png", "/a/alt.jpg"] and r["index"] == 0
    assert a["log"]["notify"] == []


@braucht_node
def test_ac4_fern_sucht_dort_und_holt_per_hc_exec():
    a = sammle("imac/t5")
    (lauf,) = suchlaeufe(a)
    assert lauf[2]["on"] == "imac"
    assert lauf[1][:3] == ["-I", "-c", a["skript"]] and lauf[1][-1].endswith("t5")
    kopie = text(kopierlaeufe(a)[0])
    for teil in ("hc", "exec", "--on", "imac", "/bin/cat", "/a/neu.png"):
        assert teil in kopie, (teil, kopie)
    r = a["r"]
    assert r["pfad"].startswith("cache/openspec-bilder/") and (r["breite"], r["hoehe"]) == (1600, 900)
    assert r["liste"] == ["/a/neu.png", "/a/alt.jpg"] and r["index"] == 0


@braucht_node
@pytest.mark.parametrize("suche_erg,wirft", [(LEER, False), ({"code": 1, "stdout": "", "stderr": "x"}, False),
                                             (None, True)], ids=["leer", "fehler", "wirft"])
def test_ac4_rueckfall_terminaltext_lokal(suche_erg, wirft):
    a = sammle("t5", suche_erg=suche_erg, suche_wirft=wirft)
    r = a["r"]
    assert r is not None, a["log"]
    assert sorted(r["liste"]) == sorted(LESBAR)
    assert r["liste"][r["index"]] in kopierlaeufe(a)[0][1]
    assert (r["breite"], r["hoehe"]) == (1600, 900)


@braucht_node
def test_ac4_fern_ohne_treffer_kein_textrueckfall():
    a = sammle("imac/t5", suche_erg=LEER)
    assert a["r"] is None
    assert kopierlaeufe(a) == []
    assert KEINE_BILDER in text(a["log"]["notify"])


@braucht_node
def test_ac4_ganz_ohne_bild_meldung():
    a = sammle("t5", suche_erg=LEER, zeilen=[])
    assert a["r"] is None
    assert kopierlaeufe(a) == []
    assert KEINE_BILDER in text(a["log"]["notify"])


@braucht_node
@pytest.mark.parametrize("terminal", [None, ""])
def test_ac4_ohne_terminal_meldung_ohne_lauf(terminal):
    a = sammle(terminal)
    assert a["r"] is None
    assert a["log"]["exec"] == []
    assert KEINE_SITZUNG in text(a["log"]["notify"])


@braucht_node
def test_ac4_kopie_scheitert_ueberall_null():
    a = sammle("t5", kopie={"code": 1, "stdout": "", "stderr": "x"}, zeilen=[])
    assert a["r"] is None
    assert a["log"]["notify"], "die Ansicht schließt nicht stumm"


# --- AC-5: fernes Kopieren, Größengrenze, Fehler, Zeitgrenze -----------------------------

def png(breite, hoehe, roh=None):
    roh = roh if roh is not None else b"".join(b"\0" + b"\x80" * (3 * breite) for _ in range(hoehe))

    def block(art, daten):
        return struct.pack(">I", len(daten)) + art + daten + struct.pack(">I", zlib.crc32(art + daten))

    kopf = struct.pack(">IIBBBBB", breite, hoehe, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + block(b"IHDR", kopf) + block(b"IDAT", zlib.compress(roh, 0)) + block(b"IEND", b"")


@pytest.fixture
def fern(tmp_path):
    """Bilder „auf dem iMac“ (hier lokale Dateien), geholt nur über die hc-Attrappe."""
    quelle = tmp_path / "imac"
    quelle.mkdir()
    klein = quelle / "klein.png"
    klein.write_bytes(png(3, 2))
    breite, hoehe = 2200, 1700  # Zufallspixel, kaum komprimierbar: über 10 MB
    gross = quelle / "gross.png"
    gross.write_bytes(png(breite, hoehe, b"".join(b"\0" + os.urandom(3 * breite) for _ in range(hoehe))))
    assert gross.stat().st_size > ZEHN_MB
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    log = tmp_path / "hc.txt"
    (bin_ / "hc").write_text(f"""#!/bin/sh
printf '%s\\n' "$*" >> "{log}"
[ "$1" = exec ] || exit 2
case "$*" in *--on\\ imac*) ;; *) exit 2 ;; esac
while [ $# -gt 0 ] && [ "$1" != /bin/cat ]; do shift; done
[ "$1" = /bin/cat ] || exit 2
shift
[ "$1" = -- ] && shift
case "$1" in */kaputt.png) echo "Verbindung weg" >&2; exit 1 ;; esac
exec /bin/cat "$@"
""")
    (bin_ / "hc").chmod(0o755)
    ordner = tmp_path / "app/cache/openspec-bilder"
    return {"klein": str(klein), "gross": str(gross), "kaputt": str(quelle / "kaputt.png"), "bin": bin_,
            "log": log, "ordner": ordner, "klein_bytes": klein.read_bytes()}


def sammle_fern(fern, liste):
    return js("""
const cp = await import('node:child_process');
const log = {exec: [], notify: []};
const deps = {
  ordner: e.ordner, anzeige: 'cache/openspec-bilder', zeilen: [], cwd: null, lesbar: async () => true,
  exec: async (c, a, o) => {
    log.exec.push([c, a, o ?? null]);
    if (c === 'python3') return {code: 0, stdout: e.liste.join('\\n') + '\\n', stderr: ''};
    const r = cp.spawnSync(c, a, {env: {...process.env, PATH: e.path}, timeout: o?.timeout ?? 0,
                                  encoding: 'utf8', maxBuffer: 64 * 1024 * 1024});
    return {code: r.status ?? -1, stdout: r.stdout ?? '', stderr: r.stderr ?? ''};
  },
  notify: n => { log.notify.push(n); },
};
const r = await b.sammle('imac/t5', deps);
return {r, log};""", ordner=str(fern["ordner"]), liste=liste, path=f"{fern['bin']}:{os.environ['PATH']}")


def dateien(ordner):
    return [p for p in ordner.rglob("*") if p.is_file()] if ordner.exists() else []


def pruefe_zeitgrenze(a):
    for c, _args, opt in a["log"]["exec"]:
        assert opt and isinstance(opt.get("timeout"), (int, float)), (c, opt)
        assert 0 < opt["timeout"] <= 25000, (c, opt)


@braucht_node
@braucht_sips
def test_ac5_fernes_bild_kommt_ueber_hc_exec(fern):
    a = sammle_fern(fern, [fern["klein"]])
    r = a["r"]
    assert r is not None, a["log"]
    assert (r["breite"], r["hoehe"]) == (3, 2)
    assert r["pfad"].startswith("cache/openspec-bilder/") and r["liste"][r["index"]] == fern["klein"]
    name = r["pfad"].split("/", 2)[2]
    assert (fern["ordner"] / name).read_bytes() == fern["klein_bytes"]
    hc = fern["log"].read_text()
    assert "--on imac" in hc and "/bin/cat" in hc and fern["klein"] in hc
    pruefe_zeitgrenze(a)


@braucht_node
@braucht_sips
def test_ac5_zu_gross_und_kaputt_uebersprungen(fern):
    a = sammle_fern(fern, [fern["kaputt"], fern["gross"], fern["klein"]])
    r = a["r"]
    assert r is not None, a["log"]
    assert r["liste"][r["index"]] == fern["klein"] and (r["breite"], r["hoehe"]) == (3, 2)
    assert all(p.stat().st_size <= ZEHN_MB for p in dateien(fern["ordner"])), "nichts über 10 MB im Speicher"
    pruefe_zeitgrenze(a)


@braucht_node
@braucht_sips
def test_ac5_nur_zu_gross_kein_bild(fern):
    a = sammle_fern(fern, [fern["gross"]])
    assert a["r"] is None
    assert a["log"]["notify"]
    assert all(p.stat().st_size <= ZEHN_MB for p in dateien(fern["ordner"]))
    pruefe_zeitgrenze(a)


@braucht_node
def test_ac5_zeitgrenze_an_jedem_lauf():
    pruefe_zeitgrenze(sammle("imac/t5"))
    pruefe_zeitgrenze(sammle("t5"))


# --- AC-6: mod.json ----------------------------------------------------------------------

LINK_REGELN = [
    {"kind": "url", "pattern": "^https://github\\.com/user-attachments/assets/[0-9A-Za-z-]+(?:[?#].*)?$"},
    {"kind": "url", "pattern": "^https://private-user-images\\.githubusercontent\\.com/.+"},
    {"kind": "url", "pattern": "^https://github\\.com/[^/]+/[^/]+/assets/[0-9]+/[0-9A-Za-z-]+(?:[?#].*)?$"},
    {"kind": "file", "pattern": "\\.(?:[pP][nN][gG]|[jJ][pP][eE]?[gG]|[gG][iI][fF]|[wW][eE][bB][pP])$"},
]


def mod_json():
    return json.loads((MOD / "mod.json").read_text(encoding="utf-8"))


def test_ac6_befehlssuche_eintrag():
    eintraege = [p for p in mod_json().get("palette", []) if p.get("title") == TITEL]
    assert len(eintraege) == 1, mod_json().get("palette")
    (p,) = eintraege
    assert p["command"] == "mod.open" and p["args"] == {"name": "openspec-bild"}
    assert isinstance(p.get("words"), str) and len(p["words"].split()) >= 2, "Suchwörter"


def test_ac6_overlay_fenstergross():
    assert mod_json().get("overlay") == {"kind": "dialog", "width": 1, "height": 1}


def test_ac6_link_regeln_unveraendert():
    m = mod_json()
    assert m["link_handlers"] == LINK_REGELN
    assert m["place"] == "none"


def test_ac6_mod_check_gruen(tmp_path):
    if shutil.which("herdr-app") is None:
        pytest.skip("herdr-app fehlt")
    kopie = shutil.copytree(MOD, tmp_path / "openspec-bild")
    lauf = subprocess.run(["herdr-app", "check", str(kopie)], capture_output=True, text=True, timeout=60)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr


# --- AC-7: main.js / bild.js / link.js ---------------------------------------------------

def quelle(name):
    return (MOD / name).read_text(encoding="utf-8")


def test_ac7_main_js_sucht_ohne_startbild():
    main = quelle("main.js")
    assert re.search(r"import\s*\{[^}]*\bsammle\b[^}]*\}\s*from\s*\"\./bild\.js\"", main)
    assert re.search(r"import\s*\{[^}]*\bzielTerminal\b[^}]*\}\s*from\s*\"\./bild\.js\"", main)
    assert "sammle(" in main and "zielTerminal(" in main
    assert "focused(" in main and "panes(" in main
    assert "Bilder werden gesucht" in main


def test_ac7_main_js_schliesst_ohne_ergebnis():
    main = quelle("main.js")
    stelle = main.find("sammle(")
    assert stelle >= 0
    assert re.search(r"schliessen\(|closeOverlay\(", main[stelle:stelle + 600]), "ohne Ergebnis schließt sie"


def test_ac7_alle_overlays_fenstergross():
    for name in ("bild.js", "link.js", "main.js"):
        q = quelle(name)
        assert not re.search(r"\b0\.9\b", q), f"{name}: noch 0.9"
        for aufruf in re.findall(r"openOverlay\(\{[^}]*", q):
            assert re.search(r"width:\s*1\b(?!\.)", aufruf) and re.search(r"height:\s*1\b(?!\.)", aufruf), aufruf


@braucht_node
def test_ac7_klickwege_oeffnen_fenstergross():
    url = "https://github.com/user-attachments/assets/0f3c2a1e-7b6d-4c11-9a2e-5d8f0b1c2d3e"
    a = js("""
const log = [];
const deps = { ordner: '/app/cache/openspec-bilder', anzeige: 'cache/openspec-bilder', zeilen: [], cwd: '/w',
  lesbar: () => true, exec: async () => e.erg, openOverlay: s => { log.push(s); }, notify: () => {} };
await b.behandle({link: {kind: 'url', raw: e.url, url: e.url}, source: {}}, deps);
await b.behandleDatei({link: {kind: 'file', raw: 'x.png', path: '/w/x.png'}, source: {cwd: '/w'}}, deps);
return log;""", url=url, erg=OK)
    assert len(a) == 2
    for spec in a:
        assert (spec["width"], spec["height"]) == (1, 1), spec
        assert spec["mod"] == "openspec-bild" and spec["kind"] == "dialog"


# --- AC-8: Kürzel in keys.json -------------------------------------------------------------

@pytest.fixture
def app(tmp_path):
    app = tmp_path / "app"
    (app / "layouts").mkdir(parents=True)
    (app / "layouts/openspec.json").write_text(json.dumps({"root": {"type": "block"}}))
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "herdr-app").write_text("""#!/bin/sh
[ "$1" = check ] && [ -f "$2/link.js" ] && [ -f "$2/mod.json" ] && exit 0
exit 3
""")
    (bin_ / "herdr-app").chmod(0o755)
    return {"app": app, "bin": bin_, "keys": app / "keys.json"}


def skript(app, befehl):
    umgebung = dict(os.environ, HERDR_APP_HOME=str(app["app"]), PATH=f"{app['bin']}:{os.environ['PATH']}")
    lauf = subprocess.run(["python3", str(SKRIPT), befehl], capture_output=True, text=True, timeout=60, env=umgebung)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    return lauf


KEYS = {
    "global": {"cmd-q": "app.quit", "cmd-t": "tab.new"},
    "terminal": {"cmd-f": "terminal.search", "cmd-shift-i": "terminal.search"},
    "layout:leitstand": {"cmd-1": "openspec-cockpit.cockpit"},
}


def schreibe_keys(app, daten):
    app["keys"].write_text(json.dumps(daten, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    return app["keys"].read_bytes()


def test_ac8_frei_eintragen_und_entfernen(app):
    schreibe_keys(app, KEYS)
    skript(app, "einrichten")
    neu = json.loads(app["keys"].read_text(encoding="utf-8"))
    assert neu["global"] == {**KEYS["global"], KUERZEL: AKTION}
    assert {k: v for k, v in neu.items() if k != "global"} == {k: v for k, v in KEYS.items() if k != "global"}
    nach_erstem = app["keys"].read_bytes()
    skript(app, "einrichten")
    assert app["keys"].read_bytes() == nach_erstem, "zweites Einrichten ändert nichts"
    skript(app, "entfernen")
    assert json.loads(app["keys"].read_text(encoding="utf-8")) == KEYS


def test_ac8_anders_belegt_bleibt_bytegleich(app):
    daten = {**KEYS, "global": {**KEYS["global"], KUERZEL: "app.theme"}}
    vorher = schreibe_keys(app, daten)
    lauf = skript(app, "einrichten")
    assert app["keys"].read_bytes() == vorher
    assert "Hinweis" in lauf.stdout and KUERZEL in lauf.stdout, lauf.stdout
    skript(app, "entfernen")
    assert app["keys"].read_bytes() == vorher, "fremde Belegung bleibt beim Entfernen"


def test_ac8_ohne_keys_json_keine_neue(app):
    lauf = skript(app, "einrichten")
    assert not app["keys"].exists()
    assert "Befehlssuche" in lauf.stdout, lauf.stdout
    skript(app, "entfernen")
    assert not app["keys"].exists()


# --- Lupe unter dem Bild: Marke am Terminal → Großansicht -------------------------------

def startbild(terminal, start, kopie=OK):
    return js("""
const notify = [];
const deps = {
  ordner: '/app/cache/openspec-bilder', anzeige: 'cache/openspec-bilder', zeilen: [], cwd: null,
  lesbar: async () => true, notify: n => { notify.push(n); },
  exec: async c => c === 'python3' ? {code: 0, stdout: '/x/c.png\\n/x/a.png\\n', stderr: ''} : e.kopie,
};
return {bild: await b.startbild(e.start, e.t, deps), alle: await b.ergaenze(e.start, e.t, deps), notify};""",
              t=terminal, start=start, kopie=kopie)


@braucht_node
@pytest.mark.parametrize("terminal", ["t5", "imac/t5"])
def test_lupe_zeigt_das_angeklickte_bild_die_uebrigen_dahinter(terminal):
    a = startbild(terminal, ["/x/a.png", "/x/b.png"])
    assert a["bild"]["index"] == 0 and a["bild"]["liste"] == ["/x/a.png", "/x/b.png"]
    assert a["alle"] == ["/x/a.png", "/x/b.png", "/x/c.png"]
    assert not a["notify"]


@braucht_node
def test_lupe_nimmt_nie_ersatzweise_ein_anderes_bild():
    a = startbild("t5", ["/x/a.png", "/x/b.png"], kopie={"code": 1, "stdout": "", "stderr": ""})
    assert a["bild"] is None and "nicht geladen" in text(a["notify"])


def bildklick(marke, terminal="t5", aktiv=True, zuletzt=None, kurz=None):
    modul = ROOT / "core/herdr-app/openspec-cockpit/bildklick.js"
    url = "data:text/javascript;base64," + base64.b64encode(modul.read_bytes()).decode()
    return js("const k = await import(e.url);"
              "return k.bildklick([{address: 't4'}, {address: 't5', labels: {[k.MARKE]: e.marke}}],"
              " {aktiv: e.aktiv, terminal: e.t, kurz: a => a === e.kurz}, e.z);",
              url=url, marke=marke, t=terminal, aktiv=aktiv, z=zuletzt, kurz=kurz)


MARKE = json.dumps({"n": "7", "p": ["/x/a.png"]})


@braucht_node
def test_marke_oeffnet_nur_im_bedienten_terminal_und_nur_einmal():
    assert bildklick(MARKE) == {"adresse": "t5", "n": "7", "start": ["/x/a.png"]}
    assert bildklick(MARKE, terminal="t4") is None, "anderes Terminal bedient"
    assert bildklick(MARKE, aktiv=False) is None, "Fenster im Hintergrund"
    assert bildklick(MARKE, zuletzt="7") is None, "derselbe Klick noch einmal"


@braucht_node
@pytest.mark.parametrize("darunter", [None, "t4"])
def test_marke_oeffnet_auch_in_der_kurzansicht(darunter):
    """focused() der App nennt eine Kurzansicht nicht, sondern nichts oder das Terminal darunter."""
    assert bildklick(MARKE, terminal=darunter, kurz="t5") == {"adresse": "t5", "n": "7", "start": ["/x/a.png"]}
    assert bildklick(MARKE, terminal=darunter, kurz="t5", aktiv=False) is None


@braucht_node
@pytest.mark.parametrize("marke", ["", "kaputt", "null", '{"n":"1","p":[]}', '{"n":"1","p":["rel.png"]}', '{"p":["/x/a.png"]}'])
def test_unbrauchbare_marke_oeffnet_nichts(marke):
    assert bildklick(marke) is None
