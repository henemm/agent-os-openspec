"""Gespräch zum Thema beim Leitstand: Ablage je Thema, Verlauf, Rückfrage, geänderter Vorschlag,
Entscheidung, Selbst-Schließen und Übergabe (#1379), AC-1 bis AC-8, AC-10, AC-11
(AC-9 Aufräumen ist nach #1396 abgetrennt).

Spec: docs/specs/fast/leitstand-gespraech-1379.md

Nur erfundene Daten (Ticket beispiel#812, Themen „Beetplan teilen“ und „Link gültig“). Themen-,
Entscheidungs-Ordner und HOME liegen im Temp-Ordner; `hc` und `gh` sind Attrappen, die jeden
Aufruf protokollieren. Nie echtes gh, hc, herdr-app oder echtes HOME.

Festlegungen, die die Spec offen lässt (die Prüfungen sind bewusst tolerant):
- Ablage: <OPENSPEC_THEMEN_DIR>/<schlüssel>/thema.json, Bilder in <schlüssel>/bilder/.
- Schlüssel: Ordnername, nur [A-Za-z0-9._-], enthält Repo und Nummer (beispiel, 812).
- thema.json: "ticket" (Text "beispiel#812" oder {"repo","nr"}), "thema", "zustand"
  (offen|entschieden|erledigt), "moeglichkeiten" (wie in der Grundlage), "empfehlung"
  ({"id","grund"}), "grundlage" (Id der Grundlage), "verlauf" (Liste von Einträgen mit "von"
  = "Leitstand"|"PO", "text", optional "bilder" = Pfade relativ zum Themenordner, als Text oder
  {"pfad": …}), "satz" (bei entschieden), Uhrzeit/Vermerk in Feldern, deren Name „entschieden“
  bzw. „erledigt“ enthält; Bindung aus --fuer steht in "fuer".
- Grundlage: Feld "thema_pfad" = Themenordner.
- Der Hook erkennt „in diesem Zug lief `ablegen` bzw. `zuordnen`“ über eine Spur je Terminal
  (HC_TERMINAL_ID) oder über das Protokoll (transcript_path); die Tests liefern beides.
- AC-8 Beleg: <Hauptordner der Sitzung (cwd vor /.claude/worktrees/)>/.claude/workflows/*.json und
  .../_archive/*.json, Ticket über "issue_number" oder die Nummer am Ende von "name",
  "approvals": [{"gate", "by", "at" (lokale ISO-Zeit wie workflow.record_approval)}]; andere
  Rechner über die ssh-Attrappe aus #1209 (führt den Befehl lokal aus).
"""

import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
HOOKS = REPO / "core" / "hooks"
SKRIPT = REPO / "scripts" / "entscheidung.py"
for _p in (HOOKS, TESTS, SKRIPT.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import workflow  # noqa: E402
from test_herdr_needs_you_1176 import hnu  # noqa: E402,F401
from test_herdr_needs_you_1205 import wf  # noqa: E402,F401
from test_leitstand_warten_1209 import HC as WELT_HC, welt  # noqa: E402,F401

TICKET = "beispiel#812"
BEET, LINK = "Beetplan teilen", "Link gültig"

HC_FAKE = (f"#!{sys.executable}\nimport json, os, sys\n"
           "log = os.environ['FAKE_HC_LOG']\n"
           "open(log, 'a', encoding='utf-8').write(json.dumps(sys.argv[1:]) + '\\n')\n"
           "if sys.argv[1:3] == ['get', os.environ.get('FAKE_LEITSTAND', 't9')]:\n"  # #1401: Leitstand-Terminal
           "    print(json.dumps({'labels': {'openspec.rolle': 'leitstand'}}))\n")
GH_FAKE = (f"#!{sys.executable}\nimport json, os, sys\n"
           "a = sys.argv[1:]\nbody = None\n"
           "for i, x in enumerate(a[:-1]):\n"
           "    if x in ('--body', '-b'): body = a[i + 1]\n"
           "    if x in ('--body-file', '-F'):\n"
           "        body = sys.stdin.read() if a[i + 1] == '-' else open(a[i + 1], encoding='utf-8').read()\n"
           "open(os.environ['FAKE_GH_LOG'], 'a', encoding='utf-8').write(json.dumps({'argv': a, 'body': body}) + '\\n')\n"
           "if os.environ.get('GH_FEHLER'): print('gh kaputt', file=sys.stderr); sys.exit(1)\n"
           "print('https://github.com/henemm/beispiel/issues/812#issuecomment-1')\n")


def frage_beet(ident="g1", fuer=None, **anders):
    teile = {
        "--id": ident, "--frage": "Soll der Beetplan per Link geteilt werden können?",
        "--heute": "Den Beetplan sieht nur, wer im Konto angemeldet ist.",
        "--danach": "Beispiel: Oma bekommt einen Link und sieht das Hochbeet ohne Konto.",
        "--wegfall": "Die Sicherheit, dass nur Angemeldete den Plan sehen.",
        "--moeglichkeit": ["link|Teilen per Link|Jeder mit dem Link sieht den Plan.",
                           "konto|Nur mit Konto|Gäste müssen sich zuerst anmelden."],
        "--empfehlung": "link", "--grund": "Familie und Nachbarn haben selten ein Konto.",
        "--ticket": TICKET, "--thema": BEET,
    }
    if fuer:
        teile["--fuer"] = fuer
    teile.update(anders)
    return _argv(teile)


def frage_link(ident="g2", ticket=TICKET, thema=LINK, **anders):
    teile = {
        "--id": ident, "--frage": "Wie lange soll ein geteilter Link gültig sein?",
        "--heute": "Es gibt noch keine geteilten Links.",
        "--danach": "Beispiel: Ein Link von Montag geht am Dienstag nicht mehr.",
        "--wegfall": "Links, die für immer gelten.",
        "--moeglichkeit": ["tag|Einen Tag|Alte Links laufen von selbst ab.",
                           "immer|Unbegrenzt|Ein Link bleibt offen, bis man ihn löscht."],
        "--empfehlung": "tag", "--grund": "Ein vergessener Link verrät nicht ewig den Garten.",
        "--ticket": ticket, "--thema": thema,
    }
    teile.update(anders)
    return _argv(teile)


def _argv(teile):
    out = []
    for k, v in teile.items():
        for w in (v if isinstance(v, list) else [v]):
            out += [k, w]
    return out


# --- Ablage und Befehle ------------------------------------------------------------------

class Ablage:
    def __init__(self, tmp):
        self.tmp = tmp
        self.home = tmp / "home"
        self.home.mkdir(exist_ok=True)
        self.themen = tmp / "themen"
        self.entscheidungen = tmp / "entscheidungen"
        self.hc_log, self.gh_log = tmp / "hc.log", tmp / "gh.log"
        self.hc, self.gh = tmp / "fake-hc", tmp / "fake-gh"
        self.hc.write_text(HC_FAKE, encoding="utf-8")
        self.gh.write_text(GH_FAKE, encoding="utf-8")
        self.hc.chmod(0o755)
        self.gh.chmod(0o755)

    def env(self, terminal="t6", **extra):
        basis = {k: v for k, v in os.environ.items() if not k.startswith(("OPENSPEC_", "HERDR_", "HC_", "GH_"))}
        basis.update(HOME=str(self.home), OPENSPEC_THEMEN_DIR=str(self.themen),
                     OPENSPEC_ENTSCHEIDUNGEN_DIR=str(self.entscheidungen), HC=str(self.hc), GH=str(self.gh),
                     FAKE_HC_LOG=str(self.hc_log), FAKE_GH_LOG=str(self.gh_log), HC_TERMINAL_ID=terminal)
        basis.update(extra)
        return basis

    def befehl(self, *argv, terminal="t6", **extra):
        return subprocess.run([sys.executable, str(SKRIPT), *argv], capture_output=True, text=True,
                              timeout=30, env=self.env(terminal, **extra), stdin=subprocess.DEVNULL)

    def ablegen(self, *argv, terminal="t6", **extra):
        return self.befehl("ablegen", *argv, terminal=terminal, **extra)

    def schliessen(self, satz=None, ticket=TICKET, thema=BEET, **extra):
        argv = ["schliessen", "--ticket", ticket, "--thema", thema]
        if satz is not None:
            argv += ["--satz", satz]
        return self.befehl(*argv, **extra)

    def ordner(self):
        if not self.themen.is_dir():
            return []
        return sorted(d for d in self.themen.iterdir() if (d / "thema.json").is_file())

    def ordner_von(self, thema=BEET):
        treffer = [d for d in self.ordner() if lies(d).get("thema") == thema]
        assert len(treffer) == 1, (thema, [d.name for d in self.ordner()])
        return treffer[0]

    def schluessel(self, thema=BEET):
        return self.ordner_von(thema).name

    def thema(self, thema=BEET):
        return lies(self.ordner_von(thema))

    def hc_aufrufe(self):
        if not self.hc_log.exists():
            return []
        return [json.loads(z) for z in self.hc_log.read_text(encoding="utf-8").splitlines()]

    def gh_aufrufe(self):
        if not self.gh_log.exists():
            return []
        return [json.loads(z) for z in self.gh_log.read_text(encoding="utf-8").splitlines()]

    def geleert(self, label, terminal="t6"):
        """Wurde `label` am Terminal per `hc label <t> <label>=` geleert?"""
        return any(a[:1] == ["label"] and terminal in a and f"{label}=" in a for a in self.hc_aufrufe())


def lies(ordner: Path) -> dict:
    return json.loads((ordner / "thema.json").read_text(encoding="utf-8"))


def verlauf(t: dict) -> list:
    v = t.get("verlauf")
    assert isinstance(v, list), t
    return v


def text_von(e: dict) -> str:
    return e.get("text") if isinstance(e.get("text"), str) else ""


def grundlage_id(t: dict) -> str:
    g = t.get("grundlage")
    return g.get("id") if isinstance(g, dict) else g


def vermerk(t: dict, wort: str) -> str:
    """Alle Felder (ausser zustand), deren Name `wort` enthält, als Text."""
    return json.dumps({k: v for k, v in t.items() if wort in k.lower() and k != "zustand"}, ensure_ascii=False)


@pytest.fixture
def ablage(tmp_path, monkeypatch):
    a = Ablage(tmp_path)
    monkeypatch.setenv("OPENSPEC_THEMEN_DIR", str(a.themen))
    monkeypatch.setenv("OPENSPEC_ENTSCHEIDUNGEN_DIR", str(a.entscheidungen))
    monkeypatch.setenv("FAKE_HC_LOG", str(a.hc_log))
    monkeypatch.setattr(workflow, "cached_issue_title", lambda n: None)
    return a


def abgelegt(ablage, argv, terminal="t6"):
    r = ablage.ablegen(*argv, terminal=terminal)
    assert r.returncode == 0, r.stderr
    return r


# --- Züge des Leitstands im Hook (in-process, Attrappen aus #1176) -------------------------------

class Protokoll:
    """Protokoll der Sitzung (transcript_path), Zug für Zug."""

    def __init__(self, pfad: Path):
        self.pfad = pfad

    def schreibe(self, *eintraege):
        with open(self.pfad, "a", encoding="utf-8") as f:
            for e in eintraege:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")


def eingabe(hnu, protokoll, prompt):  # noqa: F811
    protokoll.schreibe({"type": "user", "message": {"role": "user", "content": prompt}})
    hnu.handle({"hook_event_name": "UserPromptSubmit", "prompt": prompt,
                "transcript_path": str(protokoll.pfad)})


def anhalten(hnu, protokoll, antwort):  # noqa: F811
    protokoll.schreibe({"type": "assistant", "message": {"role": "assistant",
                                                         "content": [{"type": "text", "text": antwort}]}})
    hnu.handle({"hook_event_name": "Stop", "last_assistant_message": antwort,
                "transcript_path": str(protokoll.pfad)})


def zug(hnu, ablage, protokoll, prompt, antwort, ablegen=None, terminal="t9"):  # noqa: F811
    """Ein Zug: Eingabe, optional `entscheidung.py ablegen` (Bash), Anhalten."""
    eingabe(hnu, protokoll, prompt)
    if ablegen is not None:
        r = abgelegt(ablage, ablegen, terminal=terminal)
        befehl = shlex.join(["python3", "scripts/entscheidung.py", "ablegen", *ablegen])
        protokoll.schreibe(
            {"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "tu1", "name": "Bash", "input": {"command": befehl}}]}},
            {"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "tu1", "content": r.stdout}]}})
    anhalten(hnu, protokoll, antwort)


@pytest.fixture
def protokoll(tmp_path):
    return Protokoll(tmp_path / "transcript.jsonl")


@pytest.fixture
def hook(hnu, wf, ablage, monkeypatch):  # noqa: F811
    monkeypatch.setattr(hnu.herdr_env, "hc_binary", lambda: str(ablage.hc))  # #1401: `get` liefert das Label
    monkeypatch.setattr(hnu, "hc_status", lambda *a, **k: None)
    return hnu


ANTWORT_BEET = ("Die Sitzung zu #812 fragt, ob der Beetplan per Link geteilt werden soll.\n\n"
                "Heute sieht ihn nur, wer angemeldet ist. Danach reicht ein Link.\n\n"
                "❗ Du: Soll der Beetplan per Link teilbar sein?")


def marke(schluessel, text):
    return f"[Thema {schluessel}] {text}"


# =================================================================================================
# AC-1: ablegen legt ein Thema an
# =================================================================================================

class TestAC1Ablage:
    def test_ablegen_legt_thema_mit_allen_teilen_an(self, ablage):
        # GIVEN kein offenes Thema / WHEN ablegen mit Ticket und Thema / THEN thema.json mit allen Teilen
        abgelegt(ablage, frage_beet())
        [ordner] = ablage.ordner()
        t = lies(ordner)
        assert "beispiel" in json.dumps(t.get("ticket")) and "812" in json.dumps(t.get("ticket"))
        assert t["thema"] == BEET
        assert t["zustand"] == "offen"
        assert [m["id"] for m in t["moeglichkeiten"]] == ["link", "konto"]
        assert t["moeglichkeiten"][0]["folge"] == "Jeder mit dem Link sieht den Plan."
        assert t["empfehlung"]["id"] == "link"
        assert t["empfehlung"]["grund"] == "Familie und Nachbarn haben selten ein Konto."
        assert grundlage_id(t) == "g1"
        [erster] = verlauf(t)
        assert erster["von"] == "Leitstand"

    def test_grundlage_nennt_themenordner(self, ablage):
        abgelegt(ablage, frage_beet())
        g = json.loads((ablage.entscheidungen / "g1.json").read_text(encoding="utf-8"))
        assert Path(g["thema_pfad"]).resolve() == ablage.ordner_von(BEET).resolve()

    def test_nur_eigener_benutzer_liest(self, ablage):
        abgelegt(ablage, frage_beet())
        ordner = ablage.ordner_von(BEET)
        assert stat.S_IMODE((ordner / "thema.json").stat().st_mode) & 0o077 == 0
        assert stat.S_IMODE(ordner.stat().st_mode) & 0o077 == 0

    def test_schluessel_aus_repo_nummer_und_thema(self, ablage):
        abgelegt(ablage, frage_beet())
        s = ablage.schluessel(BEET)
        assert re.fullmatch(r"[A-Za-z0-9._-]+", s), s
        assert "812" in s and "beispiel" in s.lower(), s

    def test_zwei_themen_zum_selben_ticket_zwei_ablagen(self, ablage):
        abgelegt(ablage, frage_beet())
        abgelegt(ablage, frage_link())
        assert len(ablage.ordner()) == 2
        assert ablage.schluessel(BEET) != ablage.schluessel(LINK)

    @pytest.mark.parametrize("erstes, zweites", [
        ("Beetplan teilen", "Beetplan teilen!"),                       # Sonderzeichen
        ("Beetplän teilen", "Beetplan teilen"),                        # Umlaut
        ("Beetplan für die ganze Familie und alle Nachbarn im Haus teilen, Variante Sommer",
         "Beetplan für die ganze Familie und alle Nachbarn im Haus teilen, Variante Winter"),  # langer Titel
    ])
    def test_gleiche_kurzform_ergibt_getrennte_ablagen(self, ablage, erstes, zweites):
        abgelegt(ablage, frage_beet(ident="g1", **{"--thema": erstes}))
        abgelegt(ablage, frage_beet(ident="g2", **{"--thema": zweites}))
        assert len(ablage.ordner()) == 2
        assert ablage.schluessel(erstes) != ablage.schluessel(zweites)
        for name in (erstes, zweites):
            s = ablage.schluessel(name)
            assert re.fullmatch(r"[A-Za-z0-9._-]+", s), s
            assert grundlage_id(ablage.thema(name)) == ("g1" if name == erstes else "g2")

    def test_dasselbe_thema_trifft_dieselbe_ablage(self, ablage):
        abgelegt(ablage, frage_beet(ident="g1"))
        s = ablage.schluessel(BEET)
        abgelegt(ablage, frage_beet(ident="g2"))
        assert [d.name for d in ablage.ordner()] == [s]

    def test_unvollstaendige_frage_legt_kein_thema_an(self, ablage):
        # Pflichtteile von ablegen unverändert (#1297, #1378): abgelehnt heisst auch kein Thema
        r = ablage.ablegen(*frage_beet(**{"--grund": ""}))
        assert r.returncode == 1
        assert ablage.ordner() == []


# =================================================================================================
# AC-2: ganze letzte Antwort als Eintrag „Leitstand“, Bilder kopiert
# =================================================================================================

BILDER = {"a.png": b"\x89PNG\r\n\x1a\nbeet-a", "b.jpg": b"\xff\xd8\xffbeet-b", "c.jpeg": b"\xff\xd8\xffbeet-c",
          "d.gif": b"GIF89abeet-d", "e.webp": b"RIFF\x00\x00\x00\x00WEBPbeet-e", "f.png": b"\x89PNG\r\n\x1a\nbeet-f"}


def bildantwort(tmp_path):
    quelle = tmp_path / "entwuerfe"
    quelle.mkdir()
    for name, inhalt in BILDER.items():
        (quelle / name).write_bytes(inhalt)
    gross = quelle / "gross.png"
    with open(gross, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.truncate(11 * 1024 * 1024)
    (quelle / "notiz.txt").write_text("keine Bilddatei")
    zeilen = [f"![Entwurf {n}]({quelle / n})" for n in BILDER]
    return "\n".join([
        "Hier sind sechs Entwürfe zum Teilen des Beetplans:", *zeilen,
        "![Vorbild im Netz](https://example.org/beet.png)",
        f"![Zu gross]({gross})", f"[Notiz]({quelle / 'notiz.txt'})",
        "", "❗ Du: Welcher Entwurf soll es werden?"])


def bildpfade(e: dict) -> list:
    erg = []
    for b in e.get("bilder") or []:
        erg.append(b if isinstance(b, str) else (b.get("pfad") or b.get("datei") or b.get("kopie") or ""))
    return erg


class TestAC2Antwort:
    def test_zug_mit_ablegen_haengt_ganze_antwort_an(self, hook, ablage, protokoll):
        # GIVEN ein Zug, in dem ablegen lief / WHEN Stop / THEN ganze Antwort zeichengleich als „Leitstand“
        zug(hook, ablage, protokoll, "Nachricht von t5: Frage zu #812", ANTWORT_BEET, ablegen=frage_beet())
        v = verlauf(ablage.thema(BEET))
        assert v[-1]["von"] == "Leitstand"
        assert text_von(v[-1]) == ANTWORT_BEET
        assert len(v) == 2  # erster Eintrag aus ablegen, dann die ganze Antwort

    def test_zug_mit_marke_haengt_ganze_antwort_an(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        s = ablage.schluessel(BEET)
        antwort = "Ein Link gilt bisher unbegrenzt.\n\n```\nbeispiel\n```\n\n❗ Du: Soll der Link ablaufen?"
        zug(hook, ablage, protokoll, marke(s, "Wie lange gilt der Link?"), antwort)
        v = verlauf(ablage.thema(BEET))
        assert v[-1]["von"] == "Leitstand" and text_von(v[-1]) == antwort

    def test_lokale_bilder_werden_kopiert_web_adressen_bleiben(self, hook, ablage, protokoll, tmp_path):
        antwort = bildantwort(tmp_path)
        zug(hook, ablage, protokoll, "Nachricht von t5: Entwürfe zu #812", antwort, ablegen=frage_beet())
        ordner = ablage.ordner_von(BEET)
        e = verlauf(lies(ordner))[-1]
        assert text_von(e) == antwort  # zeichengleich, die Kopien stehen im Eintrag daneben
        kopien = sorted(p for p in (ordner / "bilder").rglob("*") if p.is_file())
        assert sorted(p.read_bytes() for p in kopien) == sorted(BILDER.values())  # sechs, ohne zu gross, ohne txt
        lokal = [p for p in bildpfade(e) if not re.match(r"https?://", p)]
        assert len(lokal) == len(BILDER)
        for p in lokal:
            assert not Path(p).is_absolute(), p  # relativ zum Themenordner (#1394 liest vom Rechner des Leitstands)
            assert (ordner / p).is_file(), p
        assert sorted((ordner / p).read_bytes() for p in lokal) == sorted(BILDER.values())
        web = [p for p in bildpfade(e) if re.match(r"https?://", p)]
        assert web in ([], ["https://example.org/beet.png"])

    def test_zug_ohne_marke_und_ohne_ablegen_schreibt_nichts(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        vorher = (ablage.ordner_von(BEET) / "thema.json").read_bytes()
        zug(hook, ablage, protokoll, "Wie viele Sitzungen laufen gerade?", "Drei Sitzungen laufen.")
        assert (ablage.ordner_von(BEET) / "thema.json").read_bytes() == vorher

    def test_spaeterer_zug_ohne_marke_schreibt_nichts(self, hook, ablage, protokoll):
        zug(hook, ablage, protokoll, "Nachricht von t5: Frage zu #812", ANTWORT_BEET, ablegen=frage_beet())
        vorher = (ablage.ordner_von(BEET) / "thema.json").read_bytes()
        zug(hook, ablage, protokoll, "Nachricht von t7: Build ist grün.", "Gut, ich warte weiter.")
        assert (ablage.ordner_von(BEET) / "thema.json").read_bytes() == vorher


# =================================================================================================
# AC-3: fremde Eingabe dazwischen lässt das Thema stehen
# =================================================================================================

def test_ac3_fremde_eingabe_laesst_thema_unveraendert(hook, ablage, protokoll, tmp_path):
    # GIVEN offenes Thema mit Bildern / WHEN Eingabe ohne Marke, Antwortdatei verschwindet / THEN Thema bleibt
    zug(hook, ablage, protokoll, "Nachricht von t5: Entwürfe zu #812", bildantwort(tmp_path), ablegen=frage_beet())
    ordner = ablage.ordner_von(BEET)
    antwortdatei = ablage.home / ".openspec" / "antworten" / "t9.json"
    assert antwortdatei.exists()
    vorher = {p: p.read_bytes() for p in ordner.rglob("*") if p.is_file()}
    eingabe(hook, protokoll, "Nachricht von t7: Der Build ist grün.")
    assert not antwortdatei.exists()  # #1378 unverändert
    anhalten(hook, protokoll, "Danke, notiert.")
    nachher = {p: p.read_bytes() for p in ordner.rglob("*") if p.is_file()}
    assert nachher == vorher
    assert lies(ordner)["zustand"] == "offen"


# =================================================================================================
# AC-4: Marke bei UserPromptSubmit ergibt Eintrag „PO“
# =================================================================================================

class TestAC4Marke:
    def test_marke_ergibt_po_eintrag_ohne_marke(self, hook, ablage, protokoll, capsys):
        abgelegt(ablage, frage_beet())
        s = ablage.schluessel(BEET)
        eingabe(hook, protokoll, marke(s, "Können Gäste den Plan auch ausdrucken?"))
        v = verlauf(ablage.thema(BEET))
        assert v[-1]["von"] == "PO"
        assert text_von(v[-1]).strip() == "Können Gäste den Plan auch ausdrucken?"
        assert "[Thema" not in text_von(v[-1])
        assert "block" not in capsys.readouterr().out

    def test_unbekannte_marke_legt_nichts_an_und_haelt_nicht_an(self, hook, ablage, protokoll, capsys):
        abgelegt(ablage, frage_beet())
        vorher = (ablage.ordner_von(BEET) / "thema.json").read_bytes()
        eingabe(hook, protokoll, marke("beispiel-812-gibt-es-nicht", "Hallo?"))
        assert [d.name for d in ablage.ordner()] == [ablage.schluessel(BEET)]
        assert not (ablage.themen / "beispiel-812-gibt-es-nicht").exists()
        assert (ablage.ordner_von(BEET) / "thema.json").read_bytes() == vorher
        out = capsys.readouterr().out
        assert "block" not in out and "decision" not in out

    def test_marke_zu_entschiedenem_thema_haengt_nichts_an(self, hook, ablage, protokoll, capsys):
        abgelegt(ablage, frage_beet())
        s = ablage.schluessel(BEET)
        r = ablage.schliessen("Der Beetplan wird per Link geteilt.")
        assert r.returncode == 0, r.stderr
        vorher = len(verlauf(ablage.thema(BEET)))
        eingabe(hook, protokoll, marke(s, "Doch lieber nicht?"))
        assert len(verlauf(ablage.thema(BEET))) == vorher
        assert ablage.thema(BEET)["zustand"] == "entschieden"
        assert "block" not in capsys.readouterr().out

    def test_marke_trifft_nur_ihr_thema(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        abgelegt(ablage, frage_link())
        link_vorher = (ablage.ordner_von(LINK) / "thema.json").read_bytes()
        eingabe(hook, protokoll, marke(ablage.schluessel(BEET), "Auch für Nachbarn?"))
        assert verlauf(ablage.thema(BEET))[-1]["von"] == "PO"
        assert (ablage.ordner_von(LINK) / "thema.json").read_bytes() == link_vorher


# =================================================================================================
# AC-5: Übergabe an Nachfolgerin / nach /clear
# =================================================================================================

class TestAC5Uebergabe:
    def _drei_eintraege(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())  # frühere Leitstand-Sitzung (Terminal t6)
        s = ablage.schluessel(BEET)
        zug(hook, ablage, protokoll, marke(s, "Sieht man den Plan ohne Konto?"),
            "Ja, mit dem Link sieht man ihn ohne Konto.\n\n❗ Du: Soll der Beetplan per Link teilbar sein?")
        hook.handle({"hook_event_name": "SessionEnd", "reason": "clear"})
        return s

    def test_themen_listet_offene_themen_mit_zahl_der_eintraege(self, hook, ablage, protokoll):
        s = self._drei_eintraege(hook, ablage, protokoll)
        abgelegt(ablage, frage_link())
        r = ablage.befehl("themen")
        assert r.returncode == 0, r.stderr
        [zeile] = [z for z in r.stdout.splitlines() if s in z]
        assert "812" in zeile and BEET in zeile
        assert re.search(r"(?<![\d#])3(?!\d)", zeile), zeile
        assert any(ablage.schluessel(LINK) in z for z in r.stdout.splitlines())

    def test_themen_ohne_entschiedene(self, ablage):
        abgelegt(ablage, frage_beet())
        abgelegt(ablage, frage_link())
        assert ablage.schliessen("Der Beetplan wird per Link geteilt.").returncode == 0
        r = ablage.befehl("themen")
        assert r.returncode == 0, r.stderr
        assert ablage.schluessel(BEET) not in r.stdout
        assert ablage.schluessel(LINK) in r.stdout

    def test_zeigen_gibt_moeglichkeiten_empfehlung_und_ganzen_verlauf(self, hook, ablage, protokoll):
        s = self._drei_eintraege(hook, ablage, protokoll)
        r = ablage.befehl("zeigen", s)
        assert r.returncode == 0, r.stderr
        for teil in ("Teilen per Link", "Nur mit Konto", "Jeder mit dem Link sieht den Plan.",
                     "Familie und Nachbarn haben selten ein Konto.", "Leitstand", "PO"):
            assert teil in r.stdout, teil
        stellen = []
        for e in verlauf(ablage.thema(BEET)):
            assert text_von(e) in r.stdout, text_von(e)
            stellen.append(r.stdout.index(text_von(e)))
        assert stellen == sorted(stellen)  # Reihenfolge des Verlaufs

    def test_marke_aus_neuem_terminal_haengt_an_dasselbe_thema(self, hook, ablage, protokoll, monkeypatch):
        s = self._drei_eintraege(hook, ablage, protokoll)
        monkeypatch.setenv("HC_TERMINAL_ID", "t10")  # Nachfolgerin in einem neuen Terminal
        eingabe(hook, protokoll, marke(s, "Und wer darf den Link weitergeben?"))
        assert len(ablage.ordner()) == 1
        v = verlauf(ablage.thema(BEET))
        assert len(v) == 4 and v[-1]["von"] == "PO"
        assert text_von(v[-1]).strip() == "Und wer darf den Link weitergeben?"


# =================================================================================================
# AC-6: Rückfrage bleibt offen, geänderter Vorschlag ersetzt
# =================================================================================================

class TestAC6Rueckfrage:
    def test_po_eintrag_mit_entschieden_im_text_bleibt_offen(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        s = ablage.schluessel(BEET)
        zug(hook, ablage, protokoll, marke(s, "Ich habe mich entschieden: erst noch die Frage, wer den Link sieht."),
            "Den Link sieht jeder, der ihn hat.")
        t = ablage.thema(BEET)
        assert t["zustand"] == "offen"
        assert ablage.gh_aufrufe() == []
        assert not ablage.geleert("openspec.frage.g1")

    def test_erneutes_ablegen_ersetzt_vorschlag_und_behaelt_verlauf(self, ablage):
        abgelegt(ablage, frage_beet())
        vorher = verlauf(ablage.thema(BEET))
        abgelegt(ablage, frage_beet(
            ident="g3", **{"--moeglichkeit": ["tag|Link einen Tag|Der Link läuft nach einem Tag ab.",
                                              "konto|Nur mit Konto|Gäste müssen sich zuerst anmelden."],
                           "--empfehlung": "tag", "--grund": "So bleibt der Plan nicht ewig offen."}))
        assert len(ablage.ordner()) == 1  # dasselbe Thema
        t = ablage.thema(BEET)
        assert [m["id"] for m in t["moeglichkeiten"]] == ["tag", "konto"]
        assert t["empfehlung"] == {"id": "tag", "grund": "So bleibt der Plan nicht ewig offen."} or (
            t["empfehlung"]["id"] == "tag" and t["empfehlung"]["grund"] == "So bleibt der Plan nicht ewig offen.")
        assert grundlage_id(t) == "g3"
        assert t["zustand"] == "offen"
        v = verlauf(t)
        assert v[:len(vorher)] == vorher
        assert any("Vorschlag geändert" in json.dumps(e, ensure_ascii=False) for e in v[len(vorher):])

    def test_erneutes_ablegen_entfernt_labels_der_vorigen_grundlage(self, ablage):
        abgelegt(ablage, frage_beet())
        assert not ablage.geleert("openspec.frage.g1")
        abgelegt(ablage, frage_beet(ident="g3", **{"--empfehlung": "konto"}))
        assert ablage.geleert("openspec.frage.g1")
        assert ablage.geleert("openspec.grundlage.g1")
        assert not ablage.geleert("openspec.frage.g3")

    def test_anderes_thema_bleibt_beim_erneuten_ablegen_unberuehrt(self, ablage):
        abgelegt(ablage, frage_beet())
        abgelegt(ablage, frage_link())
        link_vorher = (ablage.ordner_von(LINK) / "thema.json").read_bytes()
        abgelegt(ablage, frage_beet(ident="g3", **{"--empfehlung": "konto"}))
        assert (ablage.ordner_von(LINK) / "thema.json").read_bytes() == link_vorher
        assert not ablage.geleert("openspec.frage.g2")


# =================================================================================================
# AC-7: schliessen
# =================================================================================================

SATZ = "Der Beetplan wird per Link geteilt, der Link gilt einen Tag."


class TestAC7Schliessen:
    def test_satz_als_kommentar_thema_entschieden_labels_weg(self, ablage):
        abgelegt(ablage, frage_beet())
        vor = time.time()
        r = ablage.schliessen(SATZ)
        assert r.returncode == 0, r.stderr
        [aufruf] = ablage.gh_aufrufe()
        argv = aufruf["argv"]
        assert "comment" in argv and "812" in " ".join(argv)
        assert "henemm/beispiel" in " ".join(argv)  # Ticket ohne Besitzer wie im Cockpit
        assert aufruf["body"] is not None and SATZ in aufruf["body"]
        t = ablage.thema(BEET)
        assert t["zustand"] == "entschieden"
        assert t["satz"] == SATZ
        assert re.search(r"\d", vermerk(t, "entschieden")), t  # Uhrzeit der Entscheidung
        assert time.time() - vor < 60
        assert ablage.geleert("openspec.frage.g1") and ablage.geleert("openspec.grundlage.g1")

    @pytest.mark.parametrize("satz", [None, "", "   ", "Erster Teil.\nZweiter Teil."])
    def test_ohne_satz_oder_mit_umbruch_exit_1_nichts_geaendert(self, ablage, satz):
        abgelegt(ablage, frage_beet())
        vorher = (ablage.ordner_von(BEET) / "thema.json").read_bytes()
        hc_vorher = ablage.hc_aufrufe()
        r = ablage.schliessen(satz)
        assert r.returncode == 1
        assert ablage.gh_aufrufe() == []
        assert (ablage.ordner_von(BEET) / "thema.json").read_bytes() == vorher
        assert ablage.hc_aufrufe() == hc_vorher

    def test_kommentar_scheitert_thema_bleibt_offen(self, ablage):
        abgelegt(ablage, frage_beet())
        r = ablage.schliessen(SATZ, GH_FEHLER="1")
        assert r.returncode == 1
        assert len(ablage.gh_aufrufe()) == 1
        assert ablage.thema(BEET)["zustand"] == "offen"

    def test_schliessen_trifft_nur_sein_thema(self, ablage):
        abgelegt(ablage, frage_beet())
        abgelegt(ablage, frage_link())
        assert ablage.schliessen(SATZ).returncode == 0
        assert ablage.thema(LINK)["zustand"] == "offen"
        assert not ablage.geleert("openspec.frage.g2")


# =================================================================================================
# AC-8: an eine Wartestelle gebundenes Thema wird erledigt
# =================================================================================================

@pytest.fixture
def bindung(welt, tmp_path):  # noqa: F811
    """Welt aus #1209 mit Themenordner und protokollierendem `hc` (auch für `label`)."""
    hc = welt.home / ".local" / "bin" / "hc"
    hc.write_text(WELT_HC.replace("#!/bin/sh\n", '#!/bin/sh\necho "$*" >> "$FAKE/hc.log"\n', 1))
    hc.chmod(0o755)
    welt.themen = welt.home / ".openspec" / "themen"
    welt.umgebung.update(OPENSPEC_THEMEN_DIR=str(welt.themen),
                         OPENSPEC_ENTSCHEIDUNGEN_DIR=str(welt.home / ".openspec" / "entscheidungen"),
                         HC=str(hc))
    gh = tmp_path / "fake-gh-bindung"  # #1489: Ticketprüfung im Takt nie gegen das echte gh
    gh.write_text("#!/bin/sh\nexit 1\n")
    gh.chmod(0o755)
    welt.umgebung["GH"] = str(gh)
    welt.rechner("mbp")
    welt.setze("mbp", "t9", "working", where="#812 Beetplan / 1")

    def ablegen(argv):
        r = subprocess.run([sys.executable, str(SKRIPT), "ablegen", *argv], capture_output=True, text=True,
                           timeout=30, env=dict(welt.umgebung), stdin=subprocess.DEVNULL)
        assert r.returncode == 0, r.stderr
        time.sleep(1.1)  # Sichtung danach liegt sicher später als das Ablegen

    def thema(name):
        treffer = [json.loads((d / "thema.json").read_text(encoding="utf-8"))
                   for d in welt.themen.iterdir() if (d / "thema.json").is_file()]
        [t] = [t for t in treffer if t.get("thema") == name]
        return t

    def geleert(label):
        try:
            zeilen = (welt.fake / "hc.log").read_text().splitlines()
        except OSError:
            return False
        return any(z.split()[:1] == ["label"] and "t1" in z.split() and f"{label}=" in z.split() for z in zeilen)

    welt.ablegen, welt.thema, welt.geleert = ablegen, thema, geleert
    return welt


def lauf(welt, sekunden=10):  # noqa: F811
    p = welt.start()
    try:
        out, err = p.communicate(timeout=sekunden)
    except subprocess.TimeoutExpired:
        p.kill()
        out, err = p.communicate()
        return None, out, err
    return p.returncode, out, err


def ruhig(welt):  # noqa: F811
    """Eine Runde ohne Meldung laufen lassen und beenden."""
    p = welt.start()
    welt.still(p)
    welt.runden(4, "mbp")
    p.kill()
    p.communicate()


WT = (".claude", "worktrees", "issue-812-beetplan")
ZUSTAND = (".claude", "workflows")  # Zustandsdateien im Projekt-Hauptordner, archivierte in _archive/


def setze_t9(w, status, msg=None, ms=1):
    """Arbeitssitzung mbp/t9 im Worktree des Projekts (Hauptordner = w.projekt)."""
    w.setze("mbp", "t9", status, msg, ms=ms, cwd=w.projekt.joinpath(*WT), where="#812 Beetplan / 1")


def zustand(w, name="beetplan-teilen-812", archiv=False, approvals=(), **felder):
    """Zustandsdatei des Workflows im Projekt-Hauptordner der gebundenen Sitzung."""
    ordner = w.projekt.joinpath(*ZUSTAND)
    if archiv:
        ordner = ordner / "_archive"
    ordner.mkdir(parents=True, exist_ok=True)
    daten = dict({"name": name, "current_phase": "phase4_approved", "approvals": list(approvals)}, **felder)
    (ordner / f"{name}.json").write_text(json.dumps(daten), encoding="utf-8")


def freigabe(by="po", vor_s=0, gate="spec"):
    return {"gate": gate, "by": by, "mode": "manual", "reason": "approved",
            "at": datetime.fromtimestamp(time.time() - vor_s).isoformat()}


def zeilen_mit_thema(err):
    return [z for z in err.splitlines() if BEET in z]


class TestAC8Erledigt:
    def _abgelegt(self, w):
        """t9 wartet (Weckmeldung), Leitstand legt die Frage gebunden ab, t9 wartet weiter."""
        setze_t9(w, "blocked", "Darf der Beetplan geteilt werden?", ms=5)
        code, _, err = lauf(w)
        assert code == 2 and "Darf der Beetplan geteilt werden?" in err  # Wartemeldung unverändert
        w.ablegen(frage_beet(fuer="mbp/t9"))
        w.ablegen(frage_link())  # ohne Bindung
        ruhig(w)

    @pytest.mark.parametrize("ablage_art, t9_danach", [("aktiv mit issue_number", "working"),
                                                      ("archiviert nur name", "working"),
                                                      ("aktiv mit issue_number", "blocked")])
    def test_po_freigabe_nach_dem_ablegen_erledigt_das_thema(self, bindung, ablage_art, t9_danach):
        w = bindung
        self._abgelegt(w)
        assert w.thema(BEET)["zustand"] == "offen"
        if ablage_art == "aktiv mit issue_number":
            zustand(w, name="beet-teilen", issue_number=812, approvals=[freigabe("po")])
        else:
            zustand(w, name="beetplan-teilen-812", archiv=True, approvals=[freigabe("po")])
        if t9_danach == "working":
            setze_t9(w, "working")  # sonst wartet t9 weiter: der Beleg allein entscheidet beim nächsten Abgleich
        code, _, err = lauf(w)
        assert code == 2, err
        t = w.thema(BEET)
        assert t["zustand"] == "erledigt"
        notiz = vermerk(t, "erledigt")
        assert "t9" in notiz and re.search(r"\d", notiz), t  # wo und wann
        assert zeilen_mit_thema(err), err  # Weckmeldung nennt das Thema
        assert w.geleert("openspec.frage.g1") and w.geleert("openspec.grundlage.g1")
        assert w.thema(LINK)["zustand"] == "offen"  # ohne Bindung bleibt offen
        assert not w.geleert("openspec.frage.g2")

    @pytest.mark.parametrize("fall", ["nachricht", "ende", "uebergabe"])
    def test_ohne_beleg_bleibt_offen_und_wird_einmal_genannt(self, bindung, fall):
        w = bindung
        self._abgelegt(w)
        if fall == "nachricht":  # Nachricht einer anderen Sitzung beantwortet, t9 arbeitet weiter
            setze_t9(w, "working")
        elif fall == "ende":  # Abbruch ohne Freigabe
            w.weg("mbp", "t9")
        else:  # Übergabe bzw. /clear: Zustand ohne Freigabe, Sitzung weg
            zustand(w, issue_number=812, approvals=[])
            w.weg("mbp", "t9")
        code, _, err = lauf(w)
        assert code == 2, err
        assert w.thema(BEET)["zustand"] == "offen"
        assert not w.geleert("openspec.frage.g1")
        [zeile] = zeilen_mit_thema(err)  # genau einmal genannt
        assert re.search(r"nachseh|nachzuseh|schlie(ß|ss)", zeile, re.I), zeile
        if fall == "nachricht":
            ruhig(w)  # nächste Runden nennen es nicht noch einmal
        else:
            _, _, err = lauf(w, sekunden=3)
            assert BEET not in err
        assert w.thema(BEET)["zustand"] == "offen"

    @pytest.mark.parametrize("fall", ["by auto", "freigabe vor dem ablegen", "anderes ticket", "unlesbar"])
    def test_kein_po_beleg_bleibt_offen(self, bindung, fall):
        w = bindung
        self._abgelegt(w)
        if fall == "by auto":
            zustand(w, issue_number=812, approvals=[freigabe("auto")])
        elif fall == "freigabe vor dem ablegen":
            zustand(w, issue_number=812, approvals=[freigabe("po", vor_s=3600)])
        elif fall == "anderes ticket":
            zustand(w, name="link-gueltig-813", issue_number=813, approvals=[freigabe("po")])
        else:
            ordner = w.projekt.joinpath(*ZUSTAND)
            ordner.mkdir(parents=True, exist_ok=True)
            (ordner / "beetplan-teilen-812.json").write_text('{"name": "beetplan-teilen-812", "approvals": [',
                                                             encoding="utf-8")
        setze_t9(w, "working")
        lauf(w)
        assert w.thema(BEET)["zustand"] == "offen"
        assert not w.geleert("openspec.frage.g1")

    def test_ablegen_merkt_die_bindung(self, bindung):
        bindung.ablegen(frage_beet(fuer="mbp/t9"))
        assert "mbp/t9" in json.dumps(bindung.thema(BEET).get("fuer"))


# =================================================================================================
# AC-11: zuordnen
# =================================================================================================

def zug_zuordnen(hook, ablage, protokoll, prompt, antwort, schluessel, terminal="t9"):
    """Eingabe ohne Marke, im Zug `entscheidung.py zuordnen <schlüssel>`, dann Anhalten; liefert den Lauf."""
    eingabe(hook, protokoll, prompt)
    r = ablage.befehl("zuordnen", schluessel, terminal=terminal)
    befehl = shlex.join(["python3", "scripts/entscheidung.py", "zuordnen", schluessel])
    protokoll.schreibe(
        {"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "tu2", "name": "Bash", "input": {"command": befehl}}]}},
        {"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "tu2", "content": r.stdout + r.stderr}]}})
    anhalten(hook, protokoll, antwort)
    return r


class TestAC11Zuordnen:
    def test_po_eingabe_ohne_marke_und_antwort_kommen_in_den_verlauf(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        s = ablage.schluessel(BEET)
        vorher = len(verlauf(ablage.thema(BEET)))
        prompt = "Nimm den Link, aber nur für die Familie."
        antwort = "Verstanden: Link nur für die Familie.\n\n❗ Du: Soll der Link einen Tag gelten?"
        r = zug_zuordnen(hook, ablage, protokoll, prompt, antwort, s)
        assert r.returncode == 0, r.stderr
        neu = verlauf(ablage.thema(BEET))[vorher:]
        assert [e["von"] for e in neu] == ["PO", "Leitstand"]
        assert text_von(neu[0]).strip() == prompt
        assert text_von(neu[1]) == antwort
        assert ablage.thema(BEET)["zustand"] == "offen"

    @pytest.mark.parametrize("prompt", [
        '<hc from="mbp/t5">Die Tests sind grün.</hc>',
        '<cross-session-message from="t5">Die Tests sind grün.</cross-session-message>',
        '<agent-message from="t5">Die Tests sind grün.</agent-message>',
        "<task-notification>Hintergrundlauf fertig.</task-notification>",
        "<system-reminder>Erinnerung.</system-reminder>",
        "Wartemeldung (automatische Meldung von Herdr, nicht vom PO):\n- mbp/t9: Sitzung: wartet",
    ])
    def test_fremde_oder_automatische_eingabe_ergibt_keinen_po_eintrag(self, hook, ablage, protokoll, prompt):
        abgelegt(ablage, frage_beet())
        s = ablage.schluessel(BEET)
        vorher = len(verlauf(ablage.thema(BEET)))
        antwort = "Die Sitzung meldet grüne Tests, die Frage zum Beetplan bleibt offen."
        r = zug_zuordnen(hook, ablage, protokoll, prompt, antwort, s)
        assert r.returncode == 0, r.stderr
        neu = verlauf(ablage.thema(BEET))[vorher:]
        assert [e["von"] for e in neu] == ["Leitstand"]
        assert text_von(neu[0]) == antwort

    def test_unbekannter_schluessel_exit_1_nichts_geaendert(self, ablage):
        abgelegt(ablage, frage_beet())
        vorher = (ablage.ordner_von(BEET) / "thema.json").read_bytes()
        r = ablage.befehl("zuordnen", "beispiel-812-gibt-es-nicht", terminal="t9")
        assert r.returncode == 1
        assert (ablage.ordner_von(BEET) / "thema.json").read_bytes() == vorher
        assert not (ablage.themen / "beispiel-812-gibt-es-nicht").exists()

    def test_entschiedener_schluessel_exit_1_nichts_geaendert(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        s = ablage.schluessel(BEET)
        assert ablage.schliessen(SATZ).returncode == 0
        vorher = (ablage.ordner_von(BEET) / "thema.json").read_bytes()
        r = zug_zuordnen(hook, ablage, protokoll, "Doch lieber mit Konto.", "Das Thema ist schon entschieden.", s)
        assert r.returncode == 1
        assert (ablage.ordner_von(BEET) / "thema.json").read_bytes() == vorher

    def test_zuordnung_gilt_nur_fuer_ihren_zug(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        s = ablage.schluessel(BEET)
        assert zug_zuordnen(hook, ablage, protokoll, "Nimm den Link.", "Gut, der Link.", s).returncode == 0
        vorher = (ablage.ordner_von(BEET) / "thema.json").read_bytes()
        zug(hook, ablage, protokoll, "Wie viele Sitzungen laufen?", "Drei.")
        assert (ablage.ordner_von(BEET) / "thema.json").read_bytes() == vorher


# =================================================================================================
# AC-10: Anleitung des Leitstands
# =================================================================================================

def test_ac10_anleitung_des_leitstands():
    text = (REPO / "core/agents/leitstand.md").read_text(encoding="utf-8")
    start = text.split("## Beim Start", 1)[1].split("\n## ", 1)[0]
    assert "entscheidung.py themen" in start and "zeigen" in start  # beim Start offene Themen laden
    for teil in ("entscheidung.py themen", "entscheidung.py zeigen", "--fuer", "Rückfrage",
                 "entscheidung.py schliessen", "--satz"):
        assert teil in text, teil
    assert re.search(r"Rückfrage.{0,200}?\bnie\b.{0,200}?Entscheidung|\bnie\b.{0,200}?Rückfrage.{0,200}?Entscheidung",
                     text, re.S), "Rückfrage nie als Entscheidung werten"
    assert re.search(r"(geändert|neu)\w*\s+Vorschlag.{0,300}?ablegen|ablegen.{0,300}?(geändert|neu)\w*\s+Vorschlag",
                     text, re.S | re.I), "geänderter Vorschlag mit erneutem ablegen"
    assert re.search(r"erneut\w*.{0,120}?ablegen|ablegen.{0,120}?erneut", text, re.S | re.I)
    assert re.search(r"schliessen.{0,400}?benachrichtig|benachrichtig.{0,400}?schliessen", text, re.S | re.I), \
        "nach der Entscheidung die Arbeitssitzung benachrichtigen"
    assert re.search(r"Arbeitssitzung.{0,200}?--fuer|--fuer.{0,200}?Arbeitssitzung", text, re.S)
    assert "entscheidung.py zuordnen" in text  # PO antwortet ohne Marke direkt im Terminal
    assert re.search(r"zuordnen.{0,300}?Verdacht|Verdacht.{0,300}?zuordnen", text, re.S | re.I), "nie auf Verdacht"
    assert re.search(r"ohne\s+Marke.{0,300}?zuordnen|zuordnen.{0,300}?ohne\s+Marke", text, re.S | re.I)


# =================================================================================================
# Befunde der Gegenprüfung (F001, F003 bis F014)
# =================================================================================================

def huelle(text):
    return f'<pasted_content id="a1">\n{text}\n</pasted_content id="a1">'


def anhalten_erneut(hnu, antwort):  # noqa: F811
    hnu.handle({"hook_event_name": "Stop", "last_assistant_message": antwort, "stop_hook_active": True})


def _themen_verlauf(ablage, name=BEET):
    return [(e["von"], e["text"]) for e in verlauf(ablage.thema(name))]


class TestBefunde:
    def test_f001_marke_in_huelle(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        eingabe(hook, protokoll, huelle(marke(ablage.schluessel(BEET), "Auch für Gäste?")))
        assert _themen_verlauf(ablage)[-1] == ("PO", "Auch für Gäste?")

    def test_f001_fremde_eingabe_in_huelle(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        zug_zuordnen(hook, ablage, protokoll, huelle('<hc from="mbp/t5">Grün.</hc>'), "Gut.", ablage.schluessel(BEET))
        assert [v for v, _ in _themen_verlauf(ablage)] == ["Leitstand", "Leitstand"]

    @pytest.mark.parametrize("prompt", ["<ci-monitor-event>rot</ci-monitor-event>",
                                        "[SYSTEM NOTIFICATION - NOT USER INPUT] fertig",
                                        "[Subagent hand-back] fertig"])
    def test_f008_weitere_automatische_meldungen(self, hook, ablage, protokoll, prompt):
        abgelegt(ablage, frage_beet())
        zug_zuordnen(hook, ablage, protokoll, prompt, "Gut.", ablage.schluessel(BEET))
        assert [v for v, _ in _themen_verlauf(ablage)] == ["Leitstand", "Leitstand"]

    def test_f003_fremde_eingabe_mitten_im_zug(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        eingabe(hook, protokoll, marke(ablage.schluessel(BEET), "Auch für Gäste?"))
        eingabe(hook, protokoll, '<hc from="mbp/t5">Grün.</hc>')
        anhalten(hook, protokoll, "Ja, auch für Gäste.")
        assert _themen_verlauf(ablage)[-1] == ("Leitstand", "Ja, auch für Gäste.")

    def test_f003_gemerkte_eingabe_bleibt(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        eingabe(hook, protokoll, "Nimm den Link.")
        eingabe(hook, protokoll, "<task-notification>fertig</task-notification>")
        assert ablage.befehl("zuordnen", ablage.schluessel(BEET), terminal="t9").returncode == 0
        assert _themen_verlauf(ablage)[-1] == ("PO", "Nimm den Link.")

    def test_f004_blockierter_stop_behaelt_die_antwort_und_haengt_an(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        eingabe(hook, protokoll, marke(ablage.schluessel(BEET), "Auch für Gäste?"))
        anhalten(hook, protokoll, "verworfen")
        anhalten_erneut(hook, "korrigiert")
        anhalten_erneut(hook, "korrigiert")  # identisch: nicht doppeln
        assert [t for _, t in _themen_verlauf(ablage)[1:]] == ["Auch für Gäste?", "verworfen\n\nkorrigiert"]

    def test_f009_mehrere_themen_in_einem_zug(self, hook, ablage, protokoll):
        eingabe(hook, protokoll, "Zwei Fragen von t5")
        abgelegt(ablage, frage_beet(), terminal="t9")
        abgelegt(ablage, frage_link(), terminal="t9")
        anhalten(hook, protokoll, "Beides vorgelegt.")
        for name in (BEET, LINK):
            assert _themen_verlauf(ablage, name)[-1] == ("Leitstand", "Beides vorgelegt.")

    def test_f010_erneutes_ablegen_nach_entscheidung(self, hook, ablage, protokoll, tmp_path):
        bild = tmp_path / "a.png"
        bild.write_bytes(b"alt")
        zug(hook, ablage, protokoll, "Frage von t5", f"![a]({bild})", ablegen=frage_beet())
        assert ablage.schliessen(SATZ).returncode == 0
        vorher = verlauf(ablage.thema(BEET))
        bild.write_bytes(b"neu")
        zug(hook, ablage, protokoll, "Frage von t5", f"![a]({bild})", ablegen=frage_beet(ident="g3"))
        t = ablage.thema(BEET)
        assert t["zustand"] == "offen" and t["satz"] == SATZ
        assert verlauf(t)[:len(vorher)] == vorher
        ordner = ablage.ordner_von(BEET)
        assert (ordner / vorher[-1]["bilder"][0]).read_bytes() == b"alt"

    def test_f011_bildpfad_mit_leerzeichen_und_klammern(self, hook, ablage, protokoll, tmp_path):
        ordner = tmp_path / "Mein Ordner (neu)"
        ordner.mkdir()
        (ordner / "Entwurf (1).png").write_bytes(b"x")
        zug(hook, ablage, protokoll, "Frage von t5", f"![a]({ordner / 'Entwurf (1).png'}) (siehe oben)",
            ablegen=frage_beet())
        assert len(verlauf(ablage.thema(BEET))[-1].get("bilder") or []) == 1

    def test_f012_unbrauchbarer_themenordner(self, ablage):
        ablage.themen.write_text("keine Ablage")
        r = ablage.ablegen(*frage_beet())
        assert r.returncode == 0, r.stderr
        assert "GRUNDLAGE=" in r.stdout and "Thema" in r.stderr and "Traceback" not in r.stderr

    def test_f014_surrogat_in_der_antwort(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        eingabe(hook, protokoll, marke(ablage.schluessel(BEET), "Und?"))
        hook.handle({"hook_event_name": "Stop", "last_assistant_message": "Ja \ud800 so."})
        von, text = _themen_verlauf(ablage)[-1]
        assert von == "Leitstand" and text.startswith("Ja ") and text.endswith(" so.")


class TestBefundeAbgleich(TestAC8Erledigt):
    test_po_freigabe_nach_dem_ablegen_erledigt_das_thema = None
    test_ohne_beleg_bleibt_offen_und_wird_einmal_genannt = None
    test_kein_po_beleg_bleibt_offen = None
    test_ablegen_merkt_die_bindung = None

    @pytest.mark.parametrize("fall", ["by leitstand", "andere nummer im zustand", "anderes repo"])
    def test_f005_f006_kein_beleg(self, bindung, fall):
        w = bindung
        self._abgelegt(w)
        if fall == "by leitstand":
            zustand(w, issue_number=812, approvals=[freigabe("leitstand")])
        elif fall == "andere nummer im zustand":
            zustand(w, name="beetplan-teilen-812", issue_number=813, approvals=[freigabe("po")])
        else:
            for argv in (["init", "-q"], ["remote", "add", "origin", "git@github.com:henemm/anderes.git"]):
                subprocess.run(["git", "-C", str(w.projekt), *argv], check=True)
            zustand(w, issue_number=812, approvals=[freigabe("po")])
        setze_t9(w, "working")
        lauf(w)
        assert w.thema(BEET)["zustand"] == "offen"

    def test_f014_eigener_rechnername_in_fuer(self, bindung):
        w = bindung
        w.umgebung["OPENSPEC_DIRIGENT_RECHNER"] = "dieser"
        w.setze("lokal", "t5", "working")
        w.ablegen(frage_beet(fuer="dieser/t5"))
        zustand(w, issue_number=812, approvals=[freigabe("po")])
        code, _, err = lauf(w)
        assert code == 2 and w.thema(BEET)["zustand"] == "erledigt", err


class TestBefundeSperre:
    def _welt(self, ablage, monkeypatch, fuer="t5"):
        import entscheidung
        import leitstand_warten
        for name in (BEET, LINK):
            argv = frage_beet(fuer=fuer) if name == BEET else frage_link(**{"--fuer": fuer})
            abgelegt(ablage, argv)
        return entscheidung, leitstand_warten

    def test_f007_eintrag_waehrend_des_abgleichs_bleibt(self, ablage, monkeypatch):
        e, lw = self._welt(ablage, monkeypatch)
        s = ablage.schluessel(BEET)
        monkeypatch.setattr(lw, "freigegeben",
                            lambda r, t: t["thema"] == BEET and e.eintragen(s, "PO", "dazwischen") is None)
        lw.themen_erledigen({}, {"": {}}, "t1")
        assert _themen_verlauf(ablage)[-1] == ("PO", "dazwischen")

    def test_f013_ein_kaputtes_thema_stoppt_die_anderen_nicht(self, ablage, monkeypatch):
        _, lw = self._welt(ablage, monkeypatch)
        erstes = lies(ablage.ordner()[0])["thema"]

        def beleg(rechner, t):
            if t["thema"] == erstes:
                raise OSError("kaputt")
            return True
        monkeypatch.setattr(lw, "freigegeben", beleg)
        zeilen = lw.themen_erledigen({}, {"": {}}, "")
        assert len(zeilen) == 1
        assert sorted(ablage.thema(n)["zustand"] for n in (BEET, LINK)) == ["erledigt", "offen"]


# =================================================================================================
# Zweite Prüfrunde (F101 bis F104)
# =================================================================================================

def esc(protokoll):
    """Abbruch mit Esc im Format des Protokolls: Antwort begonnen, dann die Abbruchzeile, kein Stop."""
    protokoll.schreibe(
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Ich"}]}},
        {"type": "user", "message": {"role": "user", "content": [
            {"type": "text", "text": "[Request interrupted by user]"}]}})


class TestRunde2:
    @pytest.mark.skipif(not shutil.which("zsh"), reason="ohne zsh")
    @pytest.mark.parametrize("archiv", [False, True])
    def test_f101_fernbefehl_laeuft_in_zsh(self, tmp_path, monkeypatch, archiv):
        import leitstand_warten as lw
        monkeypatch.setattr(lw, "SSH", ["sh", "-c", 'exec zsh -f -c "$2"', "ssh"])
        projekt = tmp_path / "mein projekt"
        ordner = projekt.joinpath(*ZUSTAND, *(["_archive"] if archiv else []))
        ordner.mkdir(parents=True)
        (ordner / "x-812.json").write_text(json.dumps({"issue_number": 812, "approvals": [freigabe("po")]}))
        assert lw.freigegeben("mbp", {"ticket": TICKET, "projekt": str(projekt), "abgelegt": time.time() - 60})

    def test_f102_abbruch_dann_fremde_eingabe(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        eingabe(hook, protokoll, marke(ablage.schluessel(BEET), "Auch für Gäste?"))
        esc(protokoll)
        eingabe(hook, protokoll, '<hc from="mbp/t5">Grün.</hc>')
        anhalten(hook, protokoll, "Danke.")
        assert _themen_verlauf(ablage)[-1] == ("PO", "Auch für Gäste?")

    def test_f102_abbruch_verwirft_die_gemerkte_eingabe(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        eingabe(hook, protokoll, "Nimm den Link.")
        esc(protokoll)
        zug_zuordnen(hook, ablage, protokoll, "<task-notification>x</task-notification>", "Gut.",
                     ablage.schluessel(BEET))
        assert [v for v, _ in _themen_verlauf(ablage)] == ["Leitstand", "Leitstand"]

    def test_f103_zweite_nachricht_ohne_marke(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        s = ablage.schluessel(BEET)
        eingabe(hook, protokoll, marke(s, "Auch für Gäste?"))
        eingabe(hook, protokoll, "Und für Nachbarn?")
        anhalten(hook, protokoll, "Ja, für beide.")
        assert [t for _, t in _themen_verlauf(ablage)[1:]] == ["Auch für Gäste?", "Ja, für beide."]

    def test_f103_zweite_marke_verdraengt_das_erste_thema_nicht(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        abgelegt(ablage, frage_link())
        eingabe(hook, protokoll, marke(ablage.schluessel(BEET), "Gäste?"))
        eingabe(hook, protokoll, marke(ablage.schluessel(LINK), "Wie lange?"))
        anhalten(hook, protokoll, "Beides.")
        for name in (BEET, LINK):
            assert _themen_verlauf(ablage, name)[-1] == ("Leitstand", "Beides.")

    def test_f103_zwei_nachrichten_vor_dem_zuordnen(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        s = ablage.schluessel(BEET)
        eingabe(hook, protokoll, "Nimm den Link.")
        eingabe(hook, protokoll, "Aber nur einen Tag.")
        for _ in range(2):
            assert ablage.befehl("zuordnen", s, terminal="t9").returncode == 0
        assert _themen_verlauf(ablage)[1:] == [("PO", "Nimm den Link.\n\nAber nur einen Tag.")]

    def test_f103_sitzungsende_verwirft_die_spur(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        eingabe(hook, protokoll, marke(ablage.schluessel(BEET), "Gäste?"))
        hook.handle({"hook_event_name": "SessionEnd", "reason": "clear"})
        eingabe(hook, protokoll, "Wie viele Sitzungen laufen?")
        anhalten(hook, protokoll, "Drei.")
        assert _themen_verlauf(ablage)[-1] == ("PO", "Gäste?")

    def test_f102_synthetische_zeile_nach_dem_abbruch(self, hook, ablage, protokoll):
        abgelegt(ablage, frage_beet())
        eingabe(hook, protokoll, marke(ablage.schluessel(BEET), "Auch für Gäste?"))
        esc(protokoll)
        protokoll.schreibe({"type": "assistant", "message": {
            "role": "assistant", "model": "<synthetic>",
            "content": [{"type": "text", "text": "No response requested."}]}})
        eingabe(hook, protokoll, '<hc from="mbp/t5">Grün.</hc>')
        anhalten(hook, protokoll, "Danke.")
        assert _themen_verlauf(ablage)[-1] == ("PO", "Auch für Gäste?")

    def test_weckung_nach_dem_stop_eines_themenzugs(self, hook, ablage, protokoll):
        # Wortlaut einer echten asyncRewake-Weckung
        weckung = ("<task-notification>\n<summary>Stop hook feedback</summary>\n</task-notification>\n"
                   "<system-reminder>\nStop hook blocking error ...")
        abgelegt(ablage, frage_beet())
        eingabe(hook, protokoll, "Nimm den Link.")
        eingabe(hook, protokoll, marke(ablage.schluessel(BEET), "Auch für Gäste?"))
        anhalten(hook, protokoll, "Ja.")
        vorher = _themen_verlauf(ablage)
        eingabe(hook, protokoll, weckung)
        assert not (ablage.themen / ".zug-t9").exists() and not (ablage.themen / ".eingabe-t9").exists()
        abgelegt(ablage, frage_link(), terminal="t9")
        anhalten(hook, protokoll, "Neue Frage vorgelegt.")
        assert _themen_verlauf(ablage) == vorher
        assert _themen_verlauf(ablage, LINK)[-1] == ("Leitstand", "Neue Frage vorgelegt.")


# --- #1396: alte entschiedene und erledigte Themen räumt `ablegen` weg -------------------------

def test_alte_themen_nach_30_tagen_weg_offene_bleiben(ablage):
    for name, zustand, tage in (("alt-entschieden", "entschieden", 31), ("alt-erledigt", "erledigt", 31),
                                ("alt-offen", "offen", 400), ("neu-entschieden", "entschieden", 5)):
        d = ablage.themen / name
        d.mkdir(parents=True)
        (d / "thema.json").write_text(json.dumps({"thema": name, "zustand": zustand, "verlauf": []}), encoding="utf-8")
        alt = time.time() - tage * 86400
        os.utime(d / "thema.json", (alt, alt))
    abgelegt(ablage, frage_beet())
    übrig = {d.name for d in ablage.themen.iterdir() if d.is_dir()}
    assert "alt-entschieden" not in übrig and "alt-erledigt" not in übrig
    assert {"alt-offen", "neu-entschieden"} <= übrig
