#!/usr/bin/env python3
"""Wartemeldungen erreichen den Leitstand seines Projekts (Issue #1209).

Hook bei SessionStart und Stop mit `asyncRewake`: laeuft nur in einer Sitzung mit
Herdr-Label `openspec.rolle=leitstand` (neue Herdr-App) und wartet dort als Programm
ohne Modell. Alle OPENSPEC_LEITSTAND_TAKT Sekunden (Standard 20) liest es `hc ls` auf dem
eigenen Rechner und per SSH auf den Rechnern aus ~/.openspec/leitstand.json, nur lesend.
Neue Wartestellen und beendete Projektsitzungen meldet es mit Exit 2 auf STDERR; das weckt
Claude. Sonst endet es still mit Exit 0 (auch wenn die Claude-Sitzung nicht mehr laeuft).
"""

import concurrent.futures
import fcntl
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

_HOOK_DIR = Path(__file__).resolve().parent
if str(_HOOK_DIR) not in sys.path:
    sys.path.insert(0, str(_HOOK_DIR))

import herdr_env  # noqa: E402

RECHNER_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
ADRESSE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
REPO_RE = re.compile(r"[A-Za-z0-9._-]*[A-Za-z0-9_-][A-Za-z0-9._-]*")
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5"]
ENTFERNT_HC = "~/.local/bin/hc"
LUECKE = 2          # Abfragen ohne die Sitzung, bis sie als beendet gilt
FRIST = 3           # Sekunden, die eine Runde hoechstens auf einen Rechner wartet
_ANSI_RE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)?|.)?")
OHNE_MS = "blocked"  # Wartestelle ohne status_ms
_ROLLEN = {}         # Rechner -> {Adresse: ist Leitstand}, je Terminal einmal per hc get
_PROJEKTE = {}       # Rechner -> {Adresse: Projektlabel oder ""}, fuer Sitzungen im Ordner mit anderem Namen (#1607)
_RUHE = {}           # Rechner -> {Adresse: Labels/status_ms ruhender Sitzungen} (#1613)
RUHEND = ("done", "idle")
STILLSTAND = 600     # Sekunden Ruhe, ab denen eine Sitzung mit turn=claude als Stillstand gilt
UNLESBAR = "?"       # am Ende der gemerkten Menge: `gh` war unlesbar und das ist gemeldet (#1763)
PO_RUNDEN = 3        # jede dritte Runde: Steht das Ziel, antwortet der PO nicht (#1763)?
KOPF = "Wartemeldung (automatische Meldung von Herdr, nicht vom PO):"


def _ordner() -> Path:
    return Path.home() / ".claude" / "openspec-leitstand"


def _sauber(text, laenge: int) -> str:
    """Fremder Text: ohne Steuerzeichen und ANSI, einzeilig, gekuerzt."""
    text = _ANSI_RE.sub("", text if isinstance(text, str) else "")
    text = " ".join("".join(c if c.isprintable() else " " for c in text).split())
    return text if len(text) <= laenge else text[:laenge - 1].rstrip() + "…"


def _norm(text: str) -> str:
    return text.lower().replace("-", "_")


def _hc(rechner: str, args: list):
    return json.loads(_hc_text(rechner, args))


def _hc_text(rechner: str, args: list) -> str:
    """`hc`-Aufruf lokal oder per SSH; stdout als Text, Exit != 0: OSError."""
    if rechner:
        argv = SSH + [rechner, " ".join([ENTFERNT_HC] + args)]
    else:
        lokal = Path.home() / ".local" / "bin" / "hc"
        argv = [str(lokal) if lokal.exists() else (herdr_env.hc_binary() or "hc")] + args
    r = subprocess.run(argv, capture_output=True, text=True, errors="replace", timeout=20,
                       stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise OSError(f"hc {args[0]}: Exit {r.returncode}")
    return r.stdout


def rechner_liste() -> list:
    """Gueltige Rechnernamen aus ~/.openspec/leitstand.json; unlesbar: keine."""
    try:
        daten = json.loads((Path.home() / ".openspec" / "leitstand.json").read_text())
        namen = daten.get("rechner", []) if isinstance(daten, dict) else []
    except (OSError, ValueError):
        return []
    liste = []
    for n in namen if isinstance(namen, list) else []:
        if isinstance(n, str) and RECHNER_RE.fullmatch(n) and n not in liste:
            liste.append(n)
    return liste


def _status(term: dict):
    st = term.get("status")
    return st.get("state") if isinstance(st, dict) else st


def _passt(t: dict, namen: set) -> bool:
    """#1378 F008/F011: Projektlabel aus `hc ls` (falls mitgeliefert) entscheidet, sonst ein
    Ordner des Arbeitsordners; ohne zusaetzliche Abfrage."""
    label = projekt_von(t.get("labels"), "") if isinstance(t.get("labels"), dict) else ""
    if label:
        return label in namen
    cwd = t.get("cwd")
    return isinstance(cwd, str) and bool(namen & set(_norm(cwd).split("/")))


def lesen(rechner: str, projekt, selbst: str) -> dict:
    """{Adresse: {name, wartet, grund}} der Projektsitzungen eines Rechners. `projekt`: Name
    oder Menge der Namen des Projekts (Label und Haupt-Repo-Ordner des Leitstands, F008)."""
    namen = {projekt} if isinstance(projekt, str) else set(projekt)
    daten = _hc(rechner, ["ls", "--json"])
    terms = daten.get("terminals") if isinstance(daten, dict) else None
    if not isinstance(terms, list):
        raise OSError("hc ls: keine Terminals")
    ergebnis, gesehen = {}, set()
    rollen = _ROLLEN.setdefault(rechner, {})  # je Rechner nur ein Thread zugleich
    for t in terms:
        if not isinstance(t, dict):
            continue
        adr = t.get("address")
        if not isinstance(adr, str) or not ADRESSE_RE.fullmatch(adr) or not t.get("agent"):
            continue
        if not rechner and adr == selbst:
            continue
        if not _passt(t, namen) and not _label_passt(rechner, adr, t, namen):
            continue
        gesehen.add(adr)
        blocked = _status(t) == "blocked"
        eintrag = {"name": t.get("where") or "", "wartet": None, "grund": "", "cwd": t.get("cwd"),
                   "status": _status(t)}
        g = _abfrage(rechner, adr, eintrag, rollen, namen) if blocked or adr not in rollen else None
        if rollen.get(adr):
            continue  # andere Leitstaende und Sitzungen mit fremdem Projektlabel werden nie gemeldet
        if eintrag["status"] in RUHEND:
            _stillstand(rechner, adr, t, eintrag, g)
        ergebnis[adr] = eintrag
    for adr in [a for a in rollen if a not in gesehen]:
        del rollen[adr]
    ruhe = _RUHE.get(rechner, {})
    for adr in [a for a in ruhe if a not in ergebnis or ergebnis[a]["status"] not in RUHEND]:
        del ruhe[adr]
    vorhanden = {t.get("address") for t in terms if isinstance(t, dict)}
    cache = _PROJEKTE.get(rechner, {})
    for adr in [a for a in cache if a not in vorhanden]:
        del cache[adr]
    return ergebnis


def _abfrage(rechner: str, adr: str, eintrag: dict, rollen: dict, namen: set):
    """`hc get` einer Sitzung: Rolle merken, bei blocked die Wartestelle; None bei Fehler."""
    blocked = eintrag["status"] == "blocked"
    try:
        g = _hc(rechner, ["get", adr, "--json"])
        g = g if isinstance(g, dict) else {}
        labels = g.get("labels") if isinstance(g.get("labels"), dict) else {}
        eigenes = projekt_von(labels, "")  # #1378 F002: Projektlabel geht vor dem Ordner
        rollen[adr] = labels.get("openspec.rolle") == "leitstand" or bool(eigenes and eigenes not in namen)
        if blocked:
            st = g.get("status")
            eintrag["grund"] = (st.get("msg") if isinstance(st, dict) else "") or ""
            ms = g.get("status_ms")
            eintrag["wartet"] = ms if ms is not None else OHNE_MS
            eintrag["antwort"] = antwortdatei(rechner, adr)
        return g
    except (OSError, ValueError, subprocess.SubprocessError):
        eintrag["blocked"] = blocked  # Wartestelle unbekannt: Stand nicht aendern
        return None


def _stillstand_s() -> float:
    try:
        wert = float(os.environ.get("OPENSPEC_LEITSTAND_STILLSTAND", str(STILLSTAND)))
        return wert if wert > 0 else STILLSTAND
    except ValueError:
        return STILLSTAND


def _ruhe_daten(g, schluessel) -> dict:
    labels = g.get("labels") if isinstance(g, dict) and isinstance(g.get("labels"), dict) else {}
    ms = g.get("status_ms") if isinstance(g, dict) else None
    return {"schluessel": schluessel, "turn": labels.get("openspec.turn"),
            "next": str(labels.get("openspec.next") or "").strip(),
            "ms": ms if isinstance(ms, (int, float)) and not isinstance(ms, bool) else None}


def _ruht_zu_lange(c: dict) -> bool:
    """#1613 B.2/B.3: Claude am Zug, naechster Schritt bekannt, Ruhe seit der Frist."""
    return (c["turn"] == "claude" and bool(c["next"]) and c["ms"] is not None
            and time.time() * 1000 - c["ms"] >= _stillstand_s() * 1000)


def _rueckfrage(rechner: str, adr: str, c: dict, eintrag: dict) -> bool:
    """#1633: Rueckfrage „Run anyway?“ des Auto-Modus am Bildschirm: wartet auf den PO.
    Liest nur den Bildschirm und setzt das Label; sendet nie Tasten oder Text."""
    if c["turn"] != "claude":
        return False
    if not c.get("rueckfrage"):
        try:
            schirm = _hc_text(rechner, ["read", adr])  # nur sichtbarer Bildschirm
        except (OSError, subprocess.SubprocessError):
            return False  # Bildschirm unlesbar: bisheriges Verhalten (#1613)
        if "Run anyway?" not in schirm:
            return False
        c["rueckfrage"] = True
        try:
            _hc_text(rechner, ["label", adr, "openspec.turn=du"])
        except (OSError, subprocess.SubprocessError):
            pass
    eintrag["wartet"] = c["ms"] if c["ms"] is not None else OHNE_MS
    eintrag["grund"] = "wartet auf Erlaubnis des PO (Rückfrage „Run anyway?“ des Auto-Modus)"
    return True


def _stillstand(rechner: str, adr: str, t: dict, eintrag: dict, g) -> None:
    """#1613: ruhende Sitzung (done/idle), in der Claude am Zug ist, als Wartestelle melden;
    `hc get` nur bei neuem (Status, turn) und einmal frisch, bevor gemeldet wird."""
    cache = _RUHE.setdefault(rechner, {})
    schluessel = [eintrag["status"], t.get("turn")]
    c, frisch = cache.get(adr), g is not None
    try:
        if not frisch and (c is None or c["schluessel"] != schluessel):
            g, frisch = _hc(rechner, ["get", adr, "--json"]), True
        if frisch:
            c = cache[adr] = _ruhe_daten(g, schluessel)
        if _rueckfrage(rechner, adr, c, eintrag):
            return
        if not _ruht_zu_lange(c):
            return
        if not frisch and not c.get("geprueft"):
            c = cache[adr] = _ruhe_daten(_hc(rechner, ["get", adr, "--json"]), schluessel)
            if not _ruht_zu_lange(c):
                return
    except (OSError, ValueError, subprocess.SubprocessError):
        return
    c["geprueft"] = True
    minuten = int((time.time() * 1000 - c["ms"]) // 60_000)
    eintrag["wartet"] = c["ms"]
    eintrag["grund"] = (f"steht still seit {minuten} Min, obwohl Claude am Zug ist; "
                        f"nächster Schritt: {c['next']}")


def _label_passt(rechner: str, adr: str, t: dict, namen: set) -> bool:
    """#1607: `hc ls` liefert keine Labels und der Ordner heisst anders als das Repo (buha in
    ~/henemm-buchfuhrung): dann entscheidet einmal je Adresse das Label `openspec.projekt` aus
    `hc get`. Ein Label in `hc ls` oder ein Ordnertreffer wurde schon in `_passt` beachtet."""
    if isinstance(t.get("labels"), dict) and projekt_von(t.get("labels"), ""):
        return False
    cache = _PROJEKTE.setdefault(rechner, {})
    if adr not in cache:
        try:
            g = _hc(rechner, ["get", adr, "--json"])
            labels = g.get("labels") if isinstance(g, dict) and isinstance(g.get("labels"), dict) else {}
            cache[adr] = projekt_von(labels, "") if labels.get("openspec.projekt") else ""
        except (OSError, ValueError, subprocess.SubprocessError):
            return False  # unbekannt: nicht zuordnen, naechste Runde fragt erneut
    return bool(cache[adr]) and cache[adr] in namen


def projekt_von(labels, cwd) -> str:
    """Projekt wie projektVon im Cockpit (#1378 F002): Label `openspec.projekt`, sonst der
    Haupt-Repo-Ordner (Teil vor /.claude/worktrees/), sonst der Ordnername; normalisiert."""
    label = labels.get("openspec.projekt") if isinstance(labels, dict) else None
    if isinstance(label, str) and label.strip():
        return _norm(label.strip())
    cwd = (cwd if isinstance(cwd, str) else "").rstrip("/")
    wt = cwd.find("/.claude/worktrees/")
    return _norm(os.path.basename(cwd[:wt] if wt > 0 else cwd))


def antwortdatei(rechner: str, adr: str) -> str:
    """~-Pfad der Antwortdatei (#1378, herdr_needs_you.antwort_pfad) auf dem Rechner der
    Sitzung. Eigener Rechner: nur wenn sie da ist; anderer Rechner: ungeprueft (kein SSH mehr)."""
    name = re.sub(r"[^A-Za-z0-9._-]", "_", adr) + ".json"
    if not rechner and not (Path.home() / ".openspec" / "antworten" / name).is_file():
        return ""
    return f"~/.openspec/antworten/{name}"


def _anzeige(rechner: str, adr: str) -> str:
    return f"{rechner}/{adr}" if rechner else adr


def abgleich(stand: dict, gelesen: dict):
    """(neuer Stand, Meldezeilen). Rechner, die in `gelesen` fehlen, bleiben unveraendert."""
    stand = {r: dict(s) for r, s in (stand or {}).items() if isinstance(s, dict)}
    zeilen = []
    for rechner, sitzungen in gelesen.items():
        alt, neu = stand.get(rechner, {}), {}
        for adr, info in sitzungen.items():
            a = alt.get(adr) if isinstance(alt.get(adr), dict) else {}
            name = _sauber(info.get("name"), 80)
            gemeldet = a.get("gemeldet")
            wartet = info.get("wartet")
            if wartet is not None and wartet != gemeldet:
                grund = _sauber(info.get("grund"), 200) or "wartet"
                antwort = info.get("antwort")
                if isinstance(antwort, str) and antwort:  # #1378: ganze Antwort liegt dort
                    grund += f" (ganze Antwort: Rechner {rechner or 'eigener Rechner'}, Datei {antwort})"
                zeilen.append(f"- {_anzeige(rechner, adr)}: {name}: {grund}")
                gemeldet = wartet
            elif wartet is None and not info.get("blocked") and gemeldet == OHNE_MS:
                gemeldet = None  # wartet nicht mehr: erneutes Warten ohne status_ms melden
            neu[adr] = {"name": name, "gemeldet": gemeldet, "luecke": 0}
        for adr, a in alt.items():
            if adr in sitzungen or not isinstance(a, dict):
                continue
            luecke = int(a.get("luecke") or 0) + 1
            if luecke >= LUECKE:
                zeilen.append(f"- {_anzeige(rechner, adr)}: {a.get('name', '')}: beendet")
            else:
                neu[adr] = dict(a, luecke=luecke)
        stand[rechner] = neu
    return stand, zeilen


def _thema_pruefen(e, pfad: Path, t: dict, gelesen: dict, selbst: str):
    """Ein gebundenes Thema abgleichen: Projekt der Sitzung merken; Meldezeile gibt es keine mehr."""
    rechner, _, adr = t["fuer"].rpartition("/") if isinstance(t.get("fuer"), str) else ("", "", "")
    if rechner and rechner not in gelesen:
        import dirigent_rechner
        rechner = "" if rechner.lower() == dirigent_rechner.eigener().lower() else rechner
    if not adr or rechner not in gelesen:
        return None
    info = gelesen[rechner].get(adr) or {}
    projekt = t.get("projekt")
    if isinstance(info.get("cwd"), str) and not projekt:
        wt = info["cwd"].find("/.claude/worktrees/")
        projekt = info["cwd"][:wt] if wt > 0 else info["cwd"]
    with e.gesperrt(pfad) as neu:  # während der Abfragen kann das Thema sich geändert haben
        if not neu or neu.get("zustand") != "offen" or neu.get("abgelegt") != t.get("abgelegt"):
            return None
        if neu.get("projekt") != projekt:
            neu["projekt"] = projekt
            e.thema_schreiben(pfad, neu)
    return None


def themen_erledigen(stand: dict, gelesen: dict, selbst: str, projekt=None) -> list:
    """#1489: Ticketabgleich offener Themen; gebundenes Thema (`--fuer <rechner>/<adresse>`) merkt sich
    das Projekt der Sitzung. #1502: nur Themen, deren Ticket-Repo zu `projekt` (Projektnamen des
    Leitstands) gehört; keine Mahnung und kein „selbst schliessen“ mehr, die Karte leitet das Cockpit ab.
    #1712: kein Freigabe-Beleg aus alten Zustandsdateien mehr. Meldezeilen; fail-open je Thema."""
    zeilen = []
    namen = None if projekt is None else ({projekt} if isinstance(projekt, str) else set(projekt))
    try:
        skripte = str(_HOOK_DIR.parents[1] / "scripts")
        if skripte not in sys.path:
            sys.path.insert(0, skripte)
        import entscheidung as e
        try:  # #1489 AC-1: Ticketzustand abgleichen, fail-open
            e.tickets_pruefen(selbst, namen)
        except Exception:
            pass
        for pfad, t in list(e.offene_themen()):
            if namen is not None and e.ticket_projekt(t.get("ticket")) not in namen:
                continue
            try:
                zeile = _thema_pruefen(e, pfad, t, gelesen, selbst)
            except Exception:
                continue
            if zeile:
                zeilen.append(zeile)
    except Exception:
        pass
    return zeilen


def _laden(pfad: Path) -> dict:
    try:
        daten = json.loads(pfad.read_text())
        return daten if isinstance(daten, dict) else {}
    except (OSError, ValueError):
        return {}


def _speichern(pfad: Path, stand: dict) -> None:
    tmp = pfad.with_name(pfad.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(stand))
    os.replace(tmp, pfad)


def _lebt(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def _claude_pid():
    try:
        import herdr_resume
        gefunden = herdr_resume.find_claude(herdr_resume.process_table(), os.getpid())
        return gefunden[0] if gefunden else None
    except Exception:
        return None


def _takt() -> float:
    try:
        wert = float(os.environ.get("OPENSPEC_LEITSTAND_TAKT", "20"))
        return wert if wert > 0 else 20.0
    except ValueError:
        return 20.0


def ist_bauend(status, turn) -> bool:
    """#1560 AC-1: bauend = Status `working` und `openspec.turn` weder `wartet` noch `du`."""
    return status == "working" and turn not in ("wartet", "du")


def soll() -> int:
    """#1560 AC-2: Soll bauender Sitzungen aus OPENSPEC_LEITSTAND_SOLL, sonst `soll` in
    ~/.openspec/leitstand.json, sonst 3."""
    wert = os.environ.get("OPENSPEC_LEITSTAND_SOLL")
    if wert is None:
        try:
            daten = json.loads((Path.home() / ".openspec" / "leitstand.json").read_text())
            wert = daten.get("soll") if isinstance(daten, dict) else None
        except (OSError, ValueError):
            wert = None
    try:
        n = int(wert)
    except (TypeError, ValueError):
        return 3
    return n if n > 0 else 3


def pruef_frist() -> float:
    """#1560 AC-3: Sekunden zwischen zwei Auslastungsprüfungen (Standard 1800)."""
    try:
        wert = float(os.environ.get("OPENSPEC_LEITSTAND_AUSLASTUNG", "1800"))
        return wert if wert > 0 else 1800
    except ValueError:
        return 1800


def faellig(letzte, jetzt, bauend, soll, frist) -> bool:
    """#1560 AC-3: Prüfung fällig, wenn weniger als Soll bauen und seit `frist` Sekunden
    nicht geprüft wurde (`letzte` None: nie geprüft, sofort fällig)."""
    return bauend < soll and (letzte is None or jetzt - letzte >= frist)


def bauend_zaehlen(gelesen: dict) -> int:
    """#1560 AC-1: bauende Sitzungen; `turn` per `hc get` nur für `working`-Sitzungen.
    Unlesbares `turn` gilt als bauend (lieber kein Wecken als ein falsches)."""
    n = 0
    for rechner, sitzungen in gelesen.items():
        for adr, info in sitzungen.items():
            if not isinstance(info, dict) or info.get("status") != "working":
                continue
            try:
                g = _hc(rechner, ["get", adr, "--json"])
                labels = g.get("labels") if isinstance(g, dict) else None
                turn = labels.get("openspec.turn") if isinstance(labels, dict) else None
            except (OSError, ValueError, subprocess.SubprocessError):
                turn = None
            n += ist_bauend("working", turn)
    return n


def auslastung(bauend: int, soll_: int) -> str:
    return f"Auslastung: bauend {bauend} von {soll_}, {max(0, soll_ - bauend)} Plätze frei"


def _pruef_zeilen(pfad: Path) -> list:
    try:
        return pfad.read_text().split("\n")
    except OSError:
        return []


def _pruef_laden(pfad: Path):
    try:
        return float(_pruef_zeilen(pfad)[0])
    except (IndexError, ValueError):
        return None


def _sig_laden(pfad: Path):
    """#1642: Signatur der startbaren Tickets bei der letzten Prüfung (Zeile 2), sonst None."""
    z = _pruef_zeilen(pfad)
    return z[1] if len(z) > 1 else None  # leere Menge ("") ist eine gültige Signatur


def _labels(d: dict) -> set:
    return {str(x.get("name")).lower() for x in d.get("labels") or []}


def _offene_issues(repo: str = "{repo}"):
    """Offene Issues eines Repos mit `number`, `labels`, `url`, `parent_issue_url`; None: nicht
    lesbar. #1763: über die REST-Schnittstelle, denn `gh issue list --json parent` kennt gh 2.46
    nicht. #1703: `repo` ist ein Repo desselben Besitzers wie das des Arbeitsordners."""
    try:
        r = subprocess.run(["gh", "api", f"repos/{{owner}}/{repo}/issues?state=open&per_page=100",
                            "--paginate", "--jq", ".[] | select(.pull_request == null) | "
                            "{number, labels, url, parent_issue_url}"],
                           capture_output=True, text=True, timeout=30)
        return [json.loads(z) for z in r.stdout.splitlines() if z.strip()] if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def repo_namen(ich: dict) -> list:
    """#1703: Repo-Namen aus dem Label `openspec.projekt` in der Schreibweise von GitHub; was kein
    Repo-Name sein kann, wird nie Teil einer Abfrage."""
    labels = ich.get("labels") if isinstance(ich.get("labels"), dict) else {}
    teile = [t.strip() for t in str(labels.get("openspec.projekt") or "").split(",")]
    return [t for t in teile if REPO_RE.fullmatch(t)]


def _issues_je_repo(repos):
    """({Repo: Issues oder None}, mehrere): das Repo des Arbeitsordners und die übrigen der Liste."""
    ordner = os.path.basename(os.getcwd().split("/.claude/worktrees/")[0])
    eigen = next((n for n in repos if _norm(n) == _norm(ordner)), ordner)  # Schreibweise der Liste
    je_repo = {eigen: _offene_issues()}
    for name in repos:
        if _norm(name) not in {_norm(n) for n in je_repo}:
            je_repo[name] = _offene_issues(name)
    return je_repo, len(je_repo) > 1


def _belegt(gelesen: dict, repos) -> set:
    """{(Repo oder "", Nummer)} aus den Sitzungsnamen mit `#N`; "": Repo der Sitzung unbekannt,
    die Nummer gilt dann in jedem Repo als belegt."""
    bekannt = {_norm(n) for n in repos}
    belegt = set()
    for rechner, sitzungen in gelesen.items():
        for adr, info in sitzungen.items():
            if not isinstance(info, dict):
                continue
            projekt = _PROJEKTE.get(rechner, {}).get(adr) or projekt_von({}, info.get("cwd"))
            projekt = _norm(projekt) if _norm(projekt) in bekannt else ""
            belegt.update((projekt, int(n)) for n in re.findall(r"#(\d+)", str(info.get("name") or "")))
    return belegt


def startbar_signatur(gelesen: dict, repos=()):
    """#1642/#1694: Menge der startbaren Teile als Text: offene Issues ohne Label `epic`/`ruht`
    und ohne Sitzung (Sitzungsname nennt `#N`), deren Epic offen ist und das Label
    `epic:freigegeben` trägt. #1703: über alle `repos`, dann je Teil als `repo#N`, ein nicht
    lesbares Repo als `!repo`. None, wenn `gh` für kein Repo etwas Lesbares liefert."""
    je_repo, mehrere = _issues_je_repo(repos)
    if all(daten is None for daten in je_repo.values()):
        return None
    belegt = _belegt(gelesen, je_repo)
    try:
        alle = [(repo, d) for repo, daten in je_repo.items() for d in daten or []]
        frei = {d["url"] for _, d in alle if "epic:freigegeben" in _labels(d)}
        offen = {d["url"]: (repo, d["number"]) for repo, d in alle  # je Issue einmal
                 if not _labels(d) & {"epic", "ruht"} and d.get("parent_issue_url") in frei}
    except (KeyError, TypeError, AttributeError):
        return None
    teile = [f"{repo}#{n}" if mehrere else str(n) for repo, n in sorted(offen.values())
             if not {("", n), (_norm(repo), n)} & belegt]
    return ",".join(teile + [f"!{repo}" for repo, daten in je_repo.items() if daten is None])


def startbar_zeile(sig):
    """#1694 AC-3: Zusatzzeile zur Auslastung; None, wenn `gh` nichts Lesbares lieferte."""
    if sig is None:
        return None
    teile = sig.split(",") if sig else []
    startbar = [t if "#" in t else "#" + t for t in teile if not t.startswith("!")]
    unlesbar = [t[1:] for t in teile if t.startswith("!")]
    zeile = ("startbar: " + ", ".join(startbar) if startbar
             else "kein Teil eines freigegebenen Epics startbar, nichts zu füllen")
    return zeile + ("; nicht lesbar: " + ", ".join(unlesbar) if unlesbar else "")


def _gemeldet(sig_alt) -> bool:
    """#1763: Wurde schon gemeldet, dass `gh` nichts Lesbares liefert?"""
    return (sig_alt or "").endswith(UNLESBAR)


def _bleibt_stumm(sig, sig_alt) -> bool:
    """#1642: gleiche startbare Menge wie bei der letzten Prüfung; #1694: leere Menge (kein Teil
    eines freigegebenen Epics) weckt nie; #1763: nicht Lesbares weckt nur einmal, bis sich die
    Menge ändert."""
    if sig is None:
        return _gemeldet(sig_alt)
    return not sig or sig_alt is not None and sig == sig_alt.removesuffix(UNLESBAR)


def _pruef_text(frei: int, sig) -> str:
    if sig is None:
        return ("Auslastungsprüfung (automatische Meldung von Herdr, nicht vom PO): Welche Teile startbar sind, "
                "ließ sich nicht lesen (`gh api` scheitert in diesem Projekt). Behebe das; freie Plätze "
                f"laut Zählung: {frei}. Gemeldet wird es nur einmal.")
    return (f"Auslastungsprüfung: {frei} Plätze frei (automatische Meldung von Herdr, nicht vom PO); nur Teile "
            "freigegebener Epics (Label epic:freigegeben) ohne Sitzung prüfen und starten, siehe Abschnitt "
            "„Auslasten“ in leitstand.md.")


def _pruef_speichern(pfad: Path, zeit: float, sig=None) -> None:
    try:
        tmp = pfad.with_name(pfad.name + f".{os.getpid()}.tmp")
        tmp.write_text(repr(zeit) + ("\n" + sig if sig is not None else ""))
        os.replace(tmp, pfad)
    except OSError:
        pass


_POOL = {}
_LAUFEND = {}  # Rechner -> laufende Abfrage; ein Haenger wird nicht erneut gestartet


def _runde(rechner: list, projekt, selbst: str):
    """(gelesen, nicht erreichbar); jeder Rechner parallel. Gewartet wird nur auf die in
    dieser Runde gestarteten Abfragen und hoechstens FRIST Sekunden; eine haengende Abfrage
    laeuft weiter, ihr Rechner gilt bis zum Eintreffen als nicht erreichbar."""
    pool = _POOL.setdefault("pool", concurrent.futures.ThreadPoolExecutor(
        max_workers=len(rechner) + 1))
    neu = []
    for r in [""] + rechner:
        if r not in _LAUFEND:
            _LAUFEND[r] = pool.submit(lesen, r, projekt, selbst)
            neu.append(_LAUFEND[r])
    concurrent.futures.wait(neu, timeout=FRIST)
    gelesen, aus = {}, []
    for r in [""] + rechner:
        f = _LAUFEND[r]
        if not f.done():
            aus.append(r or "eigener Rechner")
            continue
        del _LAUFEND[r]
        try:
            gelesen[r] = f.result()
        except Exception:
            aus.append(r or "eigener Rechner")
    return gelesen, aus


def projektnamen(ich: dict) -> frozenset:
    """Namen des Projekts aus `hc get` des Leitstands. #1378 F002/F008: Label (Repo-Name) und
    Haupt-Repo-Ordner gelten beide, wie im Cockpit; mehrere Repos stehen mit Komma im Label."""
    cwd = ich.get("cwd") if isinstance(ich.get("cwd"), str) and ich.get("cwd") else os.getcwd()
    namen = projekt_von(ich.get("labels"), cwd).split(",") + [projekt_von({}, cwd)]
    return frozenset(p.strip() for p in namen if p.strip())


def projekt_arbeitet(ich: dict, selbst: str, frist: float = 8) -> bool:
    """#1763: Baut gerade eine Sitzung des Projekts? Ein anderer Rechner, der die Verbindung ablehnt
    (ssh gibt nach 5 s auf), zählt nicht; ist der eigene unlesbar oder einer nach `frist` nicht
    fertig gelesen, gilt ja. Einzeln abgefragt werden nur Sitzungen mit Status `working`."""
    namen, rechner = projektnamen(ich), [""] + rechner_liste()

    def baut(r: str) -> bool:
        for t in _hc(r, ["ls", "--json"])["terminals"]:
            adr = t.get("address")
            if (_status(t) != "working" or not t.get("agent") or not isinstance(adr, str)
                    or not ADRESSE_RE.fullmatch(adr) or not r and adr == selbst):
                continue
            try:
                labels = _hc(r, ["get", adr, "--json"]).get("labels") or {}
            except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
                if _passt(t, namen):
                    return True
                continue
            passt = projekt_von(labels, "") in namen if labels.get("openspec.projekt") else _passt(t, namen)
            if passt and labels.get("openspec.rolle") != "leitstand" and ist_bauend("working", labels.get("openspec.turn")):
                return True
        return False

    pool = concurrent.futures.ThreadPoolExecutor(max_workers=len(rechner))
    laeufe = {pool.submit(baut, r): r for r in rechner}
    try:
        for f in concurrent.futures.as_completed(laeufe, timeout=frist):
            if f.exception() is not None and not laeufe[f] or f.exception() is None and f.result():
                return True
    except concurrent.futures.TimeoutError:
        return True
    return False


def _po_wecken(selbst: str) -> "str | None":
    """#1763: Wecktext, wenn das Ziel steht oder der PO nicht antwortet. Fail-open."""
    ich = {}

    def ruht() -> bool:
        ich.update(_hc("", ["get", selbst, "--json"]))
        return _status(ich) in RUHEND

    try:
        import leitstand_wecken
        return leitstand_wecken.wecken(selbst, ruht, lambda: projekt_arbeitet(ich, selbst))
    except Exception:
        return None


def main() -> int:
    ereignis = None
    try:
        eingabe = json.loads(sys.stdin.read() or "{}")
        ereignis = eingabe.get("hook_event_name") if isinstance(eingabe, dict) else None
    except Exception:
        pass
    if herdr_env.umgebung() != "hc":
        return 0
    selbst = herdr_env.hc_terminal()
    try:
        ich = _hc("", ["get", selbst, "--json"])
        labels = ich.get("labels") if isinstance(ich, dict) else None
        if not isinstance(labels, dict) or labels.get("openspec.rolle") != "leitstand":
            return 0
    except Exception:
        return 0
    projekt = projektnamen(ich)
    if not projekt:
        return 0

    ordner = _ordner()
    datei = re.sub(r"[^A-Za-z0-9._-]", "_", selbst)
    try:
        ordner.mkdir(parents=True, exist_ok=True)
        sperre = open(ordner / f"{datei}.lock", "w")
        fcntl.flock(sperre, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return 0  # ein anderes Programm wartet schon fuer diesen Leitstand

    return _warten(ordner, datei, projekt, selbst, ereignis, repo_namen(ich))


def _letzte_pruefung(ppfad: Path, ereignis):
    """#1560: die gespeicherte Zeit, ohne sie beginnt die Frist jetzt (der Prozess startet nach
    jedem Wecken neu). #1642: auch beim Sitzungsstart (Neuladen der Plugins) gilt die
    gespeicherte Zeit; nur ohne sie ist die Prüfung dort sofort fällig."""
    if ereignis == "SessionStart":
        return _pruef_laden(ppfad)
    letzte = _pruef_laden(ppfad)
    if letzte is None:
        letzte = time.time()
        _pruef_speichern(ppfad, letzte)
    return letzte


def _warten(ordner: Path, datei: str, projekt, selbst: str, ereignis, repos: list) -> int:
    eltern, claude = os.getppid(), _claude_pid()
    rechner, takt = rechner_liste(), _takt()
    pfad, ppfad = ordner / f"{datei}.json", ordner / f"{datei}.pruefung"
    stand, soll_, frist = _laden(pfad), soll(), pruef_frist()
    letzte = _letzte_pruefung(ppfad, ereignis)
    sig_alt, runde = _sig_laden(ppfad), 0
    while True:
        if os.getppid() != eltern or (claude and not _lebt(claude)):
            return 0
        gelesen, aus = _runde(rechner, projekt, selbst)
        neu, zeilen = abgleich(stand, gelesen)
        try:
            _speichern(pfad, neu)
        except OSError:
            # Ohne gespeicherten Stand keine Meldung (sonst doppelt nach Neustart);
            # der alte Stand bleibt, die naechste Runde versucht es erneut.
            time.sleep(takt)
            continue
        stand = neu
        zeilen += themen_erledigen(neu, gelesen, selbst, projekt=projekt)
        runde += 1
        po_text = _po_wecken(selbst) if not zeilen and runde % PO_RUNDEN == 0 else None
        if po_text:
            sys.stderr.write(po_text + "\n")
            sys.stderr.flush()
            return 2
        jetzt = time.time()
        frist_um = letzte is None or jetzt - letzte >= frist
        sig = startbar_signatur(gelesen, repos) if frist_um or zeilen else None
        if frist_um and not zeilen and _bleibt_stumm(sig, sig_alt):
            letzte = jetzt
            sig_alt = sig_alt if sig is None else sig + (UNLESBAR if _gemeldet(sig_alt) else "")
            _pruef_speichern(ppfad, jetzt, sig_alt)
        elif zeilen or frist_um:  # #1560 AC-1: turn nur bei Meldung oder fälliger Prüfung
            bauend = bauend_zaehlen(gelesen)
            text = [KOPF] + zeilen if zeilen else None
            if not zeilen and faellig(letzte, jetzt, bauend, soll_, frist):
                text = [_pruef_text(soll_ - bauend, sig)]
                if sig is None:
                    sig_alt = (sig_alt or "") + UNLESBAR
            letzte = jetzt
            if sig is not None and not zeilen:  # nur die Prüfung selbst merkt die Menge
                sig_alt = sig
            _pruef_speichern(ppfad, jetzt, sig_alt)
            if text:
                text.append(auslastung(bauend, soll_))
                if startbar_zeile(sig):
                    text.append(startbar_zeile(sig))
                if aus:
                    text.append("- nicht erreichbar: " + ", ".join(aus))
                sys.stderr.write("\n".join(text) + "\n")
                sys.stderr.flush()
                return 2
        time.sleep(takt)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: os._exit(0))
    os._exit(main())
