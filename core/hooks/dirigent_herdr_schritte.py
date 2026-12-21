"""Schritte innerhalb einer Aufgabe im neuen Dirigenten (#1159): aus dem Workflow-Stand auf der
Platte folgt der naechste Schritt (klaeren, bauen, pruefen, ausliefern); der Dirigent startet ihn.
Die Freigabe der Spec bleibt beim PO. Ausliefern laeuft ohne Modell als `ship.py`-Lauf, ein
Fehlschlag bekommt einmal eine `60-validate`-Sitzung. Siehe docs/dirigent.md."""
import inspect
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent_abnahme as da  # noqa: E402
import dirigent_dienst as dd  # noqa: E402
import dirigent_rechner as dr  # noqa: E402

L_SCHRITT = "openspec.dirigent_schritt"
HAENGT_S = 5 * 60  # ship.py ohne Terminal
M_START, M_NEU = "Ausliefern: Start", "Ausliefern: neu"
M_WIEDER = "Abnahme: wieder geöffnet"
LIEFERN = ("ausliefern", "validate")
_PHASE_RE = re.compile(r"^phase(\d+)([a-z]?)(?:_|$)")


# --- Austauschbare Stellen (im Test ersetzt) --------------------------------------------

def kommentare_lesen(repo: str, n: int) -> list:
    return da.kommentare(repo, n)


def kommentieren(repo: str, n: int, text: str) -> bool:
    return dd.issue_kommentar(repo, n, text)[0]


def soll_einzeln(repo: str, n: int) -> "list | None":
    """Soll-Liste fuer `--aufgabe`: nur dieses Issue; None, wenn GitHub nicht lesbar."""
    try:
        i = dd.issue_status(repo, n)
    except Exception:
        return None
    return [{"n": int(n), "status": i["status"], "titel": i.get("titel", ""),
             "labels": i.get("labels") or [], "pr_offen": i.get("pr_offen", False),
             "grund": i.get("grund"), "vorgaenger": []}]


# --- Stand lesen (je Rechner; nur Standardbibliothek, laeuft auch per `python3 -c`) ------

def _wf_nummer(d, stem):
    """Issue-Nummer eines Stands wie `hook_utils.workflow_issue_number`."""
    v = d.get("issue_number")
    v = None if isinstance(v, bool) or v is None else str(v).lstrip("#")
    if v and v.isdigit() and v.isascii() and int(v) > 0:
        return int(v)
    teile = [t for t in re.split(r"[-_]", str(d.get("name") or stem)) if t]
    zahl = [t.isdigit() and t.isascii() for t in teile]
    if teile and zahl[0]:
        return int(teile[0])
    if len(teile) >= 2 and teile[0].lower() in (
            "fix", "feat", "feature", "bug", "issue", "gh") and zahl[1]:
        return int(teile[1])
    if teile and zahl[-1] and (len(teile) < 2 or not zahl[-2]):
        return int(teile[-1])
    return None


def _wf_treffer(ordner, n):
    """(Pfad, Stand) des juengsten Stands zu #n im Ordner; wirft bei kaputter Datei."""
    if not ordner.is_dir():
        return None, None
    muster = re.compile(rf"(?<![0-9]){int(n)}(?![0-9])")
    dateien = [f for f in ordner.glob("*.json") if muster.search(f.stem)]
    for f in sorted(dateien, key=lambda f: f.stat().st_mtime, reverse=True):
        d = json.loads(f.read_text(encoding="utf-8"))
        if isinstance(d, dict) and _wf_nummer(d, f.stem) == int(n):
            return f, d
    return None, None


def _wf_arbeitsordner(root, stand):
    """Worktree des Stands: `.claude/active_workflow` == Name, sonst Branch wie
    `ship._branch_match`; nicht eindeutig oder unlesbar: None."""
    try:
        res = subprocess.run(["git", "-C", str(root), "worktree", "list", "--porcelain"],
                             capture_output=True, text=True, timeout=20)
    except Exception:
        return None
    if res.returncode != 0:
        return None
    name, nr = str(stand.get("name") or ""), _wf_nummer(stand, "")
    wt, punkte = None, {}
    for zeile in res.stdout.splitlines() + [""]:
        if zeile.startswith("worktree "):
            wt = zeile[len("worktree "):]
            aktiv = Path(wt) / ".claude" / "active_workflow"
            if name and aktiv.is_file() and aktiv.read_text(encoding="utf-8").strip() == name:
                punkte[wt] = 3
        elif zeile.startswith("branch ") and wt:
            b = zeile[len("branch "):].replace("refs/heads/", "", 1)
            p = 2 if name and (b in (name, f"worktree-{name}") or b.endswith(f"/{name}")) \
                else 1 if nr and re.search(rf"(?<![0-9]){nr}(?![0-9])", b) else 0
            punkte[wt] = max(punkte.get(wt, 0), p)
    beste = max(punkte.values(), default=0)
    treffer = [w for w, p in punkte.items() if p == beste and p]
    return treffer[0] if len(treffer) == 1 else None


def _wf_ship(root):
    """`ship.py` des installierten Plugins laut `installed_plugins.json`, sonst
    `.claude/scripts/ship.py` im Repo."""
    reg = Path(os.path.expanduser("~/.claude/plugins/installed_plugins.json"))
    try:
        plugins = json.loads(reg.read_text(encoding="utf-8")).get("plugins") or {}
        for key, eintraege in plugins.items():
            for e in eintraege if key.startswith("agent-os-openspec@") else []:
                pfad = Path(str(e.get("installPath") or "")) / "scripts" / "ship.py"
                if e.get("installPath") and pfad.is_file():
                    return str(pfad)
    except Exception:
        pass
    return str(root / ".claude" / "scripts" / "ship.py")


def _stand_holen(ordner, n):
    """{"stand", "cwd", "ship", "pfad"} zu #n im Repo-Ordner; erst laufende, dann archivierte
    Staende, jeweils der juengste. Wirft bei kaputter Datei."""
    root = Path(os.path.expanduser(str(ordner)))
    ablage = root / ".claude" / "workflows"
    pfad, stand = _wf_treffer(ablage, n)
    archiv = stand is None
    if archiv:
        pfad, stand = _wf_treffer(ablage / "_archive", n)
    return {"stand": stand, "cwd": _wf_arbeitsordner(root, stand) if stand else None,
            "ship": _wf_ship(root), "pfad": str(pfad) if pfad else None,
            "archiv": archiv, "zeit": pfad.stat().st_mtime if pfad else None}


_QUELLE = (_wf_nummer, _wf_treffer, _wf_arbeitsordner, _wf_ship, _stand_holen)


def _fehlerart(res) -> str:
    for text in res[1:]:
        try:
            fehler = (json.loads(text or "{}") or {}).get("error") or {}
        except (ValueError, AttributeError):
            continue
        if isinstance(fehler, dict) and fehler.get("kind"):
            return str(fehler["kind"])
    return ""


def _fremd_lesen(repo: str, n: int, r: str, cfg: dict, hc) -> tuple:
    """("ok", Stand-Dict) | ("weg", None) | ("unlesbar", None) vom Rechner `r` per `hc exec`.
    "weg": `hc` kennt `exec` nicht, oder ein mobiler Rechner ist ausgeschaltet."""
    w = cfg.get(r) or {}
    name, pfad = w.get("hc") or w.get("ssh"), dr.ordner(repo, r, cfg)
    if not (name and pfad and hc):
        return "unlesbar", None
    quelle = ("import json, os, re, subprocess\nfrom pathlib import Path\n"
              + "\n".join(inspect.getsource(f) for f in _QUELLE)
              + f"\nprint(json.dumps(_stand_holen({pfad!r}, {int(n)})))\n")
    res = hc(["exec", "--on", name, "--cwd", pfad, "python3", "-c", quelle])
    if res is None:
        return "unlesbar", None
    if res[0] != 0:
        art = _fehlerart(res)
        weg = art == "usage" or (art == "machine_unavailable" and w.get("mobil"))
        return ("weg" if weg else "unlesbar"), None
    d = json.loads(res[1])
    return ("ok", d) if isinstance(d, dict) else ("unlesbar", None)


def _juengster(funde: list) -> dict:
    """Laufend vor archiviert, dann der juengste; ohne Stand der lokale Fund."""
    mit = [f for f in funde if f.get("stand")]
    if not mit:
        return funde[0]
    return max(mit, key=lambda f: (not f.get("archiv"), f.get("zeit") or 0.0))


def _stand_lesen(repo: str, n: int, ort=None, hc=None) -> "dict | None":
    """Stand zu #n mit `rechner`; None = unlesbar. Mit `ort` nur auf diesem Rechner, sonst
    (nach einem Neustart) auf allen Rechnern mit Ordner fuer das Repo: lokal direkt, andere
    per `hc exec`; ein unlesbarer Rechner macht den Stand unlesbar."""
    try:
        cfg = dr.laden()
        eigen = dr.eigener(cfg)
        if ort is not None and ort != eigen:
            art, d = _fremd_lesen(repo, n, ort, cfg, hc)
            return dict(d, rechner=ort) if art == "ok" else None
        funde = [dict(_stand_holen(dd.repo_ordner(repo), n), rechner=eigen)]
        for r in [] if ort is not None else [r for r in cfg if r != eigen
                                             and dr.ordner(repo, r, cfg)]:
            art, d = _fremd_lesen(repo, n, r, cfg, hc)
            if art == "unlesbar":
                return None
            funde += [dict(d, rechner=r)] if d else []
        return _juengster(funde)
    except Exception:
        return None


# --- Entscheidung (rein) -----------------------------------------------------------------

def _ts(wert) -> "float | None":
    if isinstance(wert, (int, float)) and not isinstance(wert, bool):
        return float(wert)
    try:
        return datetime.fromisoformat(str(wert).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _urteile(stand: dict) -> list:
    erg = stand.get("adversary_results")
    return [e["verdict"].strip().upper() for e in erg if isinstance(e, dict)
            and isinstance(e.get("verdict"), str)] if isinstance(erg, list) else []


def _drittes_broken(stand: dict) -> bool:
    """Wie `workflow.next_step` -> ESCALATION_STEP: drei BROKEN, das letzte BROKEN (#1081)."""
    u = _urteile(stand)
    return len([v for v in u if v.startswith("BROKEN")]) >= 3 and u[-1].startswith("BROKEN")


def _auto_freigabe(stand: dict) -> bool:
    for e in reversed(stand.get("approvals") or []):
        if isinstance(e, dict) and e.get("gate") == "spec":
            return e.get("by") == "auto"
    return False


def _phase(stand: dict) -> tuple:
    m = _PHASE_RE.match(str(stand.get("current_phase") or ""))
    return (int(m.group(1)), m.group(2)) if m else (None, "")


def naechster_schritt(stand, offen=True, jetzt=0.0, lieferung=None, wieder=False) -> tuple:
    """(Schritt, Grund) aus dem Workflow-Stand. Schritte: klaeren, bauen, pruefen, ausliefern,
    validate, needs_you, fertig, nichts; `alt` = Stand ohne `ablauf=rollen` (Start wie bisher).
    `lieferung` = {"versuche", "seit", "lebt"} aus Markern und Terminals (nur Phase 8).
    `wieder` = die Abnahme hat das Issue nach der Lieferung wieder geöffnet (#1306)."""
    if not isinstance(stand, dict) or stand.get("status") == "abandoned":
        return ("klaeren", "neu") if offen else ("fertig", "")
    if stand.get("ablauf") != "rollen":
        return "alt", ""
    if stand.get("no_build_reason") and not offen:
        return "fertig", ""
    if stand.get("no_build_reason"):
        return "needs_you", (f"laut Klärung wird nichts gebaut ({stand['no_build_reason']}); "
                             "bitte entscheide, wie es weitergeht")
    if stand.get("ship_status") in ("done", "skipped"):
        return _nach_lieferung(stand, offen, wieder)
    if not offen:
        return "fertig", ""
    if _drittes_broken(stand):
        return "needs_you", "die Prüfung ist dreimal gescheitert; bitte entscheide, wie es weitergeht"
    p, b = _phase(stand)
    if p is not None and p <= 3:
        if stand.get("spec_file") and not stand.get("spec_approved"):
            return "needs_you", "die Spec wartet auf deine Freigabe"
        return "klaeren", ""
    if _auto_freigabe(stand):
        return "needs_you", "die Spec ist nur automatisch freigegeben; bitte gib sie selbst frei"
    if p in (4, 5, 6) and not b and stand.get("spec_approved"):
        return "bauen", ""
    if p in (6, 7) and (b or p == 7):
        return "pruefen", ""
    if p == 8:
        return _ausliefern(stand, lieferung or {})
    return "needs_you", "der Stand passt zu keinem Schritt; bitte nachsehen"


def _nach_lieferung(stand: dict, offen: bool, wieder: bool) -> tuple:
    """Ausgeliefert: Deploy abwarten, fertig; neuer Anlauf nur, wenn die Abnahme wieder geöffnet hat."""
    deploy = stand.get("deploy_status")
    if deploy == "failed":
        return "needs_you", "ausgeliefert, aber das Deploy ist gescheitert; bitte nachsehen"
    if deploy == "running":
        return "nichts", "ausgeliefert, Deploy läuft"
    if not offen:
        return "fertig", ""
    if wieder:
        return "klaeren", "neu"
    return "nichts", "ausgeliefert, Issue noch offen"


def _wieder_geoeffnet(repo: str, n: int, stand: dict) -> bool:
    """Marker „Abnahme: wieder geöffnet“ (Schreibrecht) jünger als die Lieferung (#1306)."""
    try:
        komm = kommentare_lesen(repo, n) or []
    except Exception:
        return False
    ab = _ts(stand.get("ship_at")) or 0.0
    for k in komm:
        zeit = _ts(k.get("zeit"))
        if (str(k.get("rolle") or "").upper() in da.SCHREIBRECHT and zeit is not None
                and zeit > ab and str(k.get("text") or "").strip().startswith(M_WIEDER)):
            return True
    return False


def _ausliefern(stand: dict, lief: dict) -> tuple:
    """Phase 8: ship.py starten, abwarten, einmal 60-validate, danach der PO."""
    u = _urteile(stand)
    if not stand.get("spec_approved") or not u or not u[-1].startswith("VERIFIED"):
        return "needs_you", "fertig gebaut, aber ohne bestandene Prüfung oder Freigabe; bitte nachsehen"
    status, versuche = stand.get("ship_status") or "open", lief.get("versuche", 0)
    note = f" ({stand['ship_note']})" if stand.get("ship_note") else ""
    if lief.get("lebt"):
        return "nichts", f"Ausliefern läuft{note}"
    haengt = versuche and isinstance(lief.get("seit"), (int, float)) and lief["seit"] >= HAENGT_S
    if status != "failed" and not haengt:
        return ("ausliefern", "") if not versuche and status == "open" else (
            "nichts", f"Ausliefern läuft{note}")
    if not versuche:
        return "ausliefern", ""
    if versuche == 1:
        return "validate", str(stand.get("ship_note") or "Ausliefern gescheitert")
    return "needs_you", (f"das Ausliefern hat zweimal nicht geklappt. Schreib „{M_NEU}“ ins "
                         "Issue, dann versucht es der Dirigent noch einmal")


# --- Lieferung: Marker und Terminals ----------------------------------------------------

def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def _lieferung(repo: str, n: int, sitzungen: list, jetzt: float) -> "dict | None":
    """{"versuche", "seit", "lebt"}: Start-Marker seit dem letzten `Ausliefern: neu`;
    None, wenn die Kommentare nicht lesbar sind."""
    try:
        komm = kommentare_lesen(repo, n)
    except Exception:
        return None
    starts = []
    for k in komm or []:
        erste = (str(k.get("text") or "").strip().splitlines() or [""])[0].strip()
        zeit = _ts(k.get("zeit"))
        if str(k.get("rolle") or "").upper() not in da.SCHREIBRECHT or zeit is None:
            continue
        if erste == M_NEU or erste.startswith(M_NEU + " "):
            starts = []
        elif erste.startswith(M_START + " "):
            starts.append(zeit)
    lebt = any(i["labels"].get(L_SCHRITT) in LIEFERN for i in sitzungen)
    return {"versuche": len(starts), "seit": jetzt - max(starts) if starts else None,
            "lebt": lebt}


def _braucht_lieferung(stand) -> bool:
    return (isinstance(stand, dict) and stand.get("ablauf") == "rollen"
            and _phase(stand)[0] == 8 and stand.get("ship_status") not in ("done", "skipped"))


# --- Einhaengepunkt aus `dirigent_herdr._planen` ----------------------------------------

def _ruht(info: dict, jetzt: float, ruhe_s: float) -> bool:
    st = info.get("status") if isinstance(info.get("status"), dict) else {}
    ms = info.get("status_ms")
    return (st.get("state") in ("idle", "done") and isinstance(ms, (int, float))
            and jetzt - ms / 1000 >= ruhe_s)


def _wechsel(dh, n: int, sch: str, sitzungen: list, laufend: set, zustand: dict,
             jetzt: float, out: list) -> None:
    """Ruhende Sitzungen mit anderem Schrittlabel beenden; bei Schrittwechsel beginnen
    `starts[n]` (und ein Aufgeben) neu."""
    alt = zustand.setdefault("schritt", {}).get(n)
    neu, bleiben = alt is not None and alt != sch, 0
    for info in sitzungen:
        lab, adr = info["labels"].get(L_SCHRITT), info.get("address")
        res = (dh._hc(["kill", adr]) if lab and lab != sch and _ruht(info, jetzt, dh.RUHE_S)
               else None)
        if res is not None and res[0] == 0:
            out.append(f"#{n}: Sitzung {adr} beendet (Schritt {lab} vorbei, weiter mit {sch})")
            neu = True
        else:
            bleiben += 1
    if sitzungen and not bleiben:
        laufend.discard(n)
    if neu:
        zustand.setdefault("starts", {})[n] = 0
        zustand.setdefault("aufgegeben", set()).discard(n)
    zustand["schritt"][n] = sch


def _needs(n: int, grund: str, zustand: dict, out: list) -> None:
    zeile = f"#{n}: Needs you – {grund}"
    out.append(zeile)
    zustand.setdefault("schritt_gruende", []).append(zeile)


def _aufgabe(dh, repo: str, s: dict, sitzungen: list, laufend: set, zustand: dict,
             jetzt: float, out: list) -> "dict | None":
    """Plan fuer eine Aufgabe: {"schritt": None} = Start wie bisher, {"schritt": ...} = dieser
    Schritt, None = nichts starten."""
    n, offen = s["n"], s.get("status") == "open"
    gelesen = _stand_lesen(repo, n, (zustand.get("ort") or {}).get(n), dh._hc)
    if gelesen is None:
        out.append(f"#{n}: Workflow-Stand nicht lesbar, diese Aufgabe startet nicht")
        return None
    stand = gelesen.get("stand")
    lief = _lieferung(repo, n, sitzungen, jetzt) if _braucht_lieferung(stand) else {}
    if lief is None:
        out.append(f"#{n}: Issue-Kommentare nicht lesbar, diese Aufgabe startet nicht")
        return None
    wieder = (offen and isinstance(stand, dict) and stand.get("ship_status") in ("done", "skipped")
              and _wieder_geoeffnet(repo, n, stand))
    sch, grund = naechster_schritt(stand, offen, jetzt, lief, wieder)
    if sch == "alt":
        return {"schritt": None}
    if sch == "needs_you":
        _needs(n, grund, zustand, out)
        return None
    if sch in ("nichts", "fertig"):
        out += [f"#{n}: {grund}"] if grund else []
        return None
    cwd = None if grund == "neu" else gelesen.get("cwd")
    if sch in LIEFERN and not cwd:
        _needs(n, "der Arbeitsordner ist nicht eindeutig, das Ausliefern wartet; bitte nachsehen",
               zustand, out)
        return None
    if cwd and gelesen.get("rechner"):  # Folgeschritte bleiben auf diesem Rechner
        zustand.setdefault("ort", {}).setdefault(n, gelesen["rechner"])
    _wechsel(dh, n, sch, sitzungen, laufend, zustand, jetzt, out)
    return {"schritt": sch, "cwd": cwd, "ship": gelesen.get("ship"), "note": grund,
            "jetzt": jetzt}


def schritt(dh, repo, epic, soll, terms, eigen, belegt, zustand, jetzt, out) -> dict:
    """Plaene {n: Plan | None} aller eigenen Aufgaben; `belegt` (laufende Aufgaben) verliert
    Aufgaben, deren Sitzungen wegen Schrittwechsel beendet wurden."""
    zustand["schritt_gruende"] = []
    sitz = {}
    for info, n in eigen:
        sitz.setdefault(n, []).append(info)
    return {s["n"]: _aufgabe(dh, repo, s, sitz.get(s["n"], []), belegt, zustand, jetzt, out)
            for s in soll if not s.get("fremd")}


def bereit_soll(soll: list, plaene: dict) -> list:
    """Soll fuer `_bereit`: beim Ausliefern haelt ein offener PR die Aufgabe nicht auf."""
    return [dict(s, pr_offen=False) if (plaene.get(s["n"]) or {}).get("schritt") in LIEFERN
            else s for s in soll]


# --- Starten -----------------------------------------------------------------------------

def programm(epic: int, n: int, plan: dict) -> list:
    """Programm der Sitzung bzw. des Laufs fuer den Schritt im Plan."""
    sch = plan["schritt"]
    if sch == "ausliefern":
        return ["python3", str(plan.get("ship")), "--merge", "squash"]
    if sch == "validate":
        return ["claude", f"/agent-os-openspec:60-validate #{n} - Ausliefern gescheitert: "
                f"{plan.get('note')}. Behebe die Ursache und liefere aus; starte keine weiteren "
                "Aufgaben oder Sitzungen."]
    return ["claude", f"/agent-os-openspec:{sch} #{n} Auftraggeber dirigent"]


def vor_start(repo: str, n: int, plan: "dict | None") -> bool:
    """Vor jedem Auslieferungsversuch der Marker `Ausliefern: Start <Zeit>` (ueberlebt einen
    Neustart); False, wenn er nicht geschrieben werden konnte (dann kein Start)."""
    if not plan or plan.get("schritt") not in LIEFERN:
        return True
    try:
        return bool(kommentieren(repo, n, f"{M_START} {_iso(plan.get('jetzt') or 0.0)}"))
    except Exception:
        return False
