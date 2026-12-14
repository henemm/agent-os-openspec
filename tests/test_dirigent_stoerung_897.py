"""#897: Dirigent-Dienst meldet unklare Faelle an eine gezielt gestartete Fragesitzung.

Spec: docs/specs/fast/dirigent-unklare-faelle-897.md (AC-1 bis AC-7).

Vertraege, die diese Tests festlegen:
- Neues Modul `core/hooks/dirigent_stoerung.py`; Ablage `stoerungen.json` und `wartet.json`
  im Datenordner des Dienstes (`$OPENSPEC_DIRIGENT_DIR`).
- Fragesitzung ueber `herdr_bridge.start_session_remote(prompt, cwd, label, machine,
  model="sonnet", track=False)`, Label beginnt mit `Frage`.
- Protokollzeile je Fragesitzung mit `aktion.art == "fragesitzung"`.
- Seitenleisten-Skript bekommt `OPENSPEC_DIRIGENT_WARTET=<Pfad zu wartet.json>`.

Laeufe ueber `dirigent_dienst.run`; Hilfen aus den #895-Tests.
"""

import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _protokoll, _umgebung  # noqa: E402

GEHEIM = "geheim-wert-4711"


def _sitzung(n, rechner, pane, **extra):
    return dict({"issue": n, "rechner": rechner, "phase": "phase6_implement",
                 "zustand": "arbeitet", "seit": JETZT, "pane": pane}, **extra)


def _haenger(n=888, rechner="iMac", pane="pA"):
    return _sitzung(n, rechner, pane, seit=JETZT - 10 * 3600)


def _starts(monkeypatch, scheitern=False) -> list:
    """Attrappe fuer `herdr_bridge.start_session_remote`; Rueckgabe: Aufrufliste."""
    import herdr_bridge
    aufrufe = []

    def start(prompt, cwd, label, machine, model=None, info=None, track=True):
        aufrufe.append({"prompt": prompt, "cwd": cwd, "label": label, "machine": machine,
                        "model": model, "track": track})
        if scheitern and str(label).startswith("Frage"):
            return False, "herdr kaputt"
        return True, "gestartet"
    monkeypatch.setattr(herdr_bridge, "start_session_remote", start)
    return aufrufe


def _fragen(aufrufe: list) -> list:
    return [a for a in aufrufe if str(a["label"]).startswith("Frage")]


def _sitzungen(monkeypatch, dd, sitzungen):
    monkeypatch.setattr(dd, "ist_sammeln", lambda auftrag, soll, jetzt: {
        "sitzungen": list(sitzungen), "claims": [], "erreichbar": {}})


# --- AC-1 / AC-2 / AC-3: Entprellung ----------------------------------------

def test_ac1_ac2_ac3_einmal_je_stoerung_und_ende_bei_gutem_zustand(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[_haenger()])
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert len(_fragen(aufrufe)) == 1
    frage = _fragen(aufrufe)[0]
    assert frage["model"] == "sonnet" and frage["track"] is False
    assert any(z["aktion"].get("art") == "fragesitzung" for z in _protokoll(ordner))
    assert (ordner / "stoerungen.json").exists()
    # AC-2: Stoerung haelt an -> keine zweite Fragesitzung
    assert dd.run(jetzt=JETZT + 60) == 0
    assert len(_fragen(aufrufe)) == 1
    # AC-3: guter Zustand -> Eintrag weg
    _sitzungen(monkeypatch, dd, [_sitzung(888, "iMac", "pA", seit=JETZT + 100)])
    assert dd.run(jetzt=JETZT + 120) == 0
    assert len(_fragen(aufrufe)) == 1
    assert "888" not in (ordner / "stoerungen.json").read_text()
    # Wiederkehr -> wieder genau eine Fragesitzung
    _sitzungen(monkeypatch, dd, [_haenger()])
    assert dd.run(jetzt=JETZT + 180) == 0
    assert len(_fragen(aufrufe)) == 2


# --- AC-1: Inhalt des Auftrags ------------------------------------------------

def test_ac1_auftrag_nennt_issue_beleg_und_entscheidung(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[_haenger()])
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    dd.run(jetzt=JETZT)
    prompt = _fragen(aufrufe)[0]["prompt"]
    assert "henemm-infra#888" in prompt
    assert "melden_haenger" in prompt and "600" in prompt  # Aktion samt Minuten
    assert "Protokoll" in prompt
    assert "Entscheidung" in prompt
    assert "\n" not in prompt
    assert _fragen(aufrufe)[0]["cwd"] == "/home/hem/henemm-infra"


def test_ac1_fehler_soll_ist_startet_fragesitzung_mit_fehlertext(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch)

    def kaputt(repo, n):
        raise RuntimeError("gh weg")
    monkeypatch.setattr(dd, "issue_status", kaputt)
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 1
    fragen = _fragen(aufrufe)
    assert len(fragen) == 1
    assert "Soll/Ist nicht ermittelt" in fragen[0]["prompt"]
    dd.run(jetzt=JETZT + 60)
    assert len(_fragen(aufrufe)) == 1


def test_ac1_unbekannte_art_ist_unklar(tmp_path, monkeypatch):
    import dirigent
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [{"art": "raetsel", "issue": 888}])
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    dd.run(jetzt=JETZT)
    assert len(_fragen(aufrufe)) == 1


def test_auftrag_ohne_umgebungswerte(tmp_path, monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", GEHEIM)
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[_haenger()])
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    dd.run(jetzt=JETZT)
    prompt = _fragen(aufrufe)[0]["prompt"]
    assert GEHEIM not in prompt
    assert "RESEND_API_KEY" not in prompt
    assert str(ordner) not in prompt


# --- AC-4: Start scheitert ----------------------------------------------------

def test_ac4_start_fehler_protokolliert_und_wiederholt(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[_haenger()])
    aufrufe = _starts(monkeypatch, scheitern=True)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 1
    zeilen = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "fragesitzung"]
    assert zeilen and "herdr kaputt" in zeilen[-1]["ergebnis"]
    assert dd.run(jetzt=JETZT + 60) == 1
    assert len(_fragen(aufrufe)) == 2


def test_ac4_ausnahme_der_stoerungsbehandlung_bricht_nicht_ab(tmp_path, monkeypatch):
    import herdr_bridge
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[_haenger(rechner="Server")])

    def wirft(*a, **k):
        raise RuntimeError("boom")
    monkeypatch.setattr(herdr_bridge, "start_session_remote", wirft)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 1  # kein Absturz


# --- AC-5 / AC-7: keine Fragesitzung fuer klare Arten ------------------------

def test_ac5_ac7_klare_arten_ohne_fragesitzung(tmp_path, monkeypatch):
    import dirigent
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    plan = [{"art": "starten", "issue": 889, "rechner": "iMac"},
            {"art": "schliessen", "issue": 888, "rechner": "iMac", "pane": "pA"},
            {"art": "melden_wartet", "issue": 888, "rechner": "iMac"},
            {"art": "melden_steht", "issue": 888, "rechner": "iMac", "minuten": 30},
            {"art": "melden_rechner", "rechner": "MacBook Pro"}]
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: list(plan))
    import herdr_bridge
    monkeypatch.setattr(herdr_bridge, "close_pane_workspace", lambda pane, machine=None:
                        (True, "zu"))
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert _fragen(aufrufe) == []
    assert [a["label"] for a in aufrufe] == ["#889"]
    arten = [z["aktion"].get("art") for z in _protokoll(ordner)]
    assert "melden_rechner" in arten and "fragesitzung" not in arten


def test_frage_auf_eigenem_rechner_wenn_imac_ausgefallen(tmp_path, monkeypatch):
    import dirigent
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 rechner="Server")
    plan = [{"art": "melden_rechner", "rechner": "iMac"},
            {"art": "melden_haenger", "issue": 888, "rechner": "Server", "minuten": 50}]
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: list(plan))
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    dd.run(jetzt=JETZT)
    assert [a["machine"] for a in _fragen(aufrufe)] == [None]


def test_frage_bevorzugt_imac(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[_haenger(rechner="Server")], rechner="Server")
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    dd.run(jetzt=JETZT)
    assert [a["machine"] for a in _fragen(aufrufe)] == ["iMac"]


# --- AC-6: wartet.json und Umgebungsvariable ---------------------------------

def test_ac6_wartet_json_mit_und_ohne_wartende(tmp_path, monkeypatch):
    wartet = _sitzung(888, "Server", "pA", zustand="wartet_auf_dich")
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[wartet])
    _starts(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    daten = json.loads((ordner / "wartet.json").read_text())
    assert daten == [{"issue": "henemm-infra#888", "rechner": "Server"}]
    _sitzungen(monkeypatch, dd, [_sitzung(888, "Server", "pA")])
    assert dd.run(jetzt=JETZT + 60) == 0
    assert json.loads((ordner / "wartet.json").read_text()) == []


def test_ac6_seitenleiste_bekommt_pfad_in_umgebung(tmp_path, monkeypatch):
    import dirigent
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    plan = [{"art": "melden_wartet", "issue": 888, "rechner": "Server", "pane": "pA"},
            {"art": "starten", "issue": 889, "rechner": "iMac"}]
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: list(plan))
    _starts(monkeypatch)
    aus = tmp_path / "leiste.txt"
    skript = tmp_path / "unteraufgaben-seitenleiste.sh"
    skript.write_text(f'#!/bin/sh\necho "$OPENSPEC_DIRIGENT_WARTET" > {aus}\n'
                      f'cat "$OPENSPEC_DIRIGENT_WARTET" >> {aus}\n')
    skript.chmod(0o755)
    monkeypatch.setattr(dd, "seitenleiste_skript", lambda: skript)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])  # Start -> Seitenleiste
    assert dd.run(jetzt=JETZT) == 0
    text = aus.read_text()
    assert text.splitlines()[0] == str(ordner / "wartet.json")
    assert "henemm-infra#888" in text
    assert os.environ.get("OPENSPEC_DIRIGENT_WARTET") is None


# --- Adversary F001 / F002 ----------------------------------------------------

def test_f001_soll_ist_ausfall_loescht_andere_stoerungen_nicht(tmp_path, monkeypatch):
    wartet = _sitzung(889, "Server", "pB", zustand="wartet_auf_dich")
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[_haenger(), wartet])
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    dd.run(jetzt=JETZT)
    assert len(_fragen(aufrufe)) == 1
    wartet_vorher = (ordner / "wartet.json").read_text()
    gut = dd.issue_status

    def kaputt(repo, n):
        raise RuntimeError("gh weg")
    monkeypatch.setattr(dd, "issue_status", kaputt)
    assert dd.run(jetzt=JETZT + 60) == 1
    fragen = _fragen(aufrufe)
    assert len(fragen) == 2 and "Soll/Ist nicht ermittelt" in fragen[1]["prompt"]
    assert (ordner / "wartet.json").read_text() == wartet_vorher  # letzter Stand bleibt
    monkeypatch.setattr(dd, "issue_status", gut)
    assert dd.run(jetzt=JETZT + 120) == 0
    assert len(_fragen(aufrufe)) == 2  # Haenger besteht fort: keine zweite Frage
    ablage = (ordner / "stoerungen.json").read_text()
    assert "melden_haenger" in ablage and "fehler" not in ablage


def test_f002_ablage_nicht_schreibbar_protokoll_und_exit_1(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[_haenger()])
    aufrufe = _starts(monkeypatch)
    echt = dd._schreiben

    def schreiben(name, daten):
        if name == "stoerungen.json":
            raise OSError("schreibgeschuetzt")
        return echt(name, daten)
    monkeypatch.setattr(dd, "_schreiben", schreiben)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 1
    assert len(_fragen(aufrufe)) == 1
    zeilen = _protokoll(ordner)
    assert any(z["aktion"].get("art") == "fragesitzung" and z["ergebnis"] == "ok"
               for z in zeilen)
    assert any(z["aktion"].get("art") == "stoerungen" and "schreibgeschuetzt" in z["ergebnis"]
               for z in zeilen)
