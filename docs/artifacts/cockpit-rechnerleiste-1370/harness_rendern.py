#!/usr/bin/env python3
"""Durchlauf als Nutzer im Zeichen-Harness (#1370): echter Zeichenweg aus main.js/leiste.js mit erfundenen Daten
(vier Rechner), Baum nach HTML übersetzt und hell mit Chrome headless gerendert. Kein echtes Fenster.

Aufruf: python3 harness_rendern.py [CHROME]  -> harness-eingeklappt-hell.png, harness-ausgeklappt-hell.png,
harness-schmal-hell.png, harness-schmal-ausgeklappt-hell.png neben diesem Skript."""
import html
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[2]
sys.path.insert(0, str(ROOT / "tests"))

import test_herdr_app_cockpit_1334 as t1334  # noqa: E402
from test_herdr_app_cockpit_1370 import HARNESS, K, SITZUNGEN, farbe  # noqa: E402
from test_herdr_app_cockpit_1371 import GH, finde  # noqa: E402

HELL = {"foreground": "#1f2328", "muted": "#59636e", "dim": "#8c959f", "border": "#d0d7de", "ansi2": "#1a7f37",
        "working": "#9a6700", "blocked": "#cf222e", "accent": "#0969da", "selected": "#e7ecf0", "raised": "#f3f4f6",
        "background": "#ffffff", "surface": "#f6f8fa", "hover": "#eef1f4", "assign": "#8250df", "solid": "#0969da",
        "solid_foreground": "#ffffff"}
FARBEN = {farbe("hell", k): v for k, v in HELL.items()}


def css_farbe(x):
    return FARBEN.get(x[:7], "#888") + x[7:] if isinstance(x, str) and x.startswith("#") else "inherit"


def stil(name, s):
    c = ["display:flex", "flex-direction:" + ("row" if name == "h" else "column")] if name in ("h", "v") else ["display:block"]
    px = lambda v: f"{v}px"  # noqa: E731
    for k, v in s.items():
        if k in ("p", "px", "py", "pt", "pb", "pl", "pr", "mx", "my", "mt", "mb", "ml", "mr"):
            mehr = {"p": ["top", "right", "bottom", "left"], "px": ["left", "right"], "py": ["top", "bottom"], "mx": ["left", "right"],
                    "my": ["top", "bottom"]}
            seiten = mehr[k] if k in mehr else [{"t": "top", "b": "bottom", "l": "left", "r": "right"}[k[1]]]
            art = "padding" if k[0] == "p" else "margin"
            c += [f"{art}-{x}:{px(v)}" for x in seiten]
        elif k == "gap":
            c.append(f"gap:{px(v)}")
        elif k in ("w", "h", "min_h", "min_w") and isinstance(v, (int, float)):
            c.append({"w": "width", "h": "height", "min_h": "min-height", "min_w": "min-width"}[k] + ":" + px(v))
        elif k == "flex_none":
            c.append("flex:none")
        elif k == "flex_1":
            c.append("flex:1 1 auto;min-width:0")
        elif k == "items_center":
            c.append("align-items:center")
        elif k == "items_start":
            c.append("align-items:flex-start")
        elif k == "rounded":
            c.append(f"border-radius:{px(v)}")
        elif k == "border":
            c.append(f"border:{px(v)} solid")
        elif k in ("border_t", "border_b", "border_l", "border_r"):
            c.append(f"border-{ {'t': 'top', 'b': 'bottom', 'l': 'left', 'r': 'right'}[k[-1]] }:{px(v)} solid")
        elif k == "border_color":
            c.append(f"border-color:{css_farbe(v)}")
        elif k == "bg":
            c.append(f"background:{css_farbe(v)}")
        elif k == "text_color":
            c.append(f"color:{css_farbe(v)}")
        elif k == "text_size":
            c.append(f"font-size:{px(v)}")
        elif k == "font_semibold":
            c.append("font-weight:600")
        elif k == "truncate":
            c.append("overflow:hidden;white-space:nowrap;text-overflow:ellipsis")
        elif k == "overflow_hidden":
            c.append("overflow:hidden")
        elif k == "cursor_pointer":
            c.append("cursor:pointer")
    return ";".join(c)


def nach_html(n):
    if isinstance(n, str):
        return html.escape(n)
    if n["name"] in ("svg", "image"):
        return '<span style="display:inline-block;width:12px;height:12px;border-radius:3px;background:#d0d7de"></span>'
    return f'<div style="{stil(n["name"], n["s"])}">' + "".join(nach_html(k) for k in n["kids"]) + "</div>"


def eltern_von(n, id):
    for k in n["kids"]:
        if not isinstance(k, str):
            if k["id"] == id:
                return n
            e = eltern_von(k, id)
            if e:
                return e
    return None


def bilder(**kw):
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "package.json").write_text('{"type": "module"}', encoding="utf-8")  # node 18
        ziel = Path(d) / "x"
        ziel.mkdir()
        t1334.HARNESS = HARNESS
        return t1334.zeichnen(ziel, gh=GH, t=[t1334.leitstand("45", projekt="garten")], s=SITZUNGEN, thema="hell", k=K, **kw)


def main():
    chrome = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CHROME", "chrome")
    faelle = {"eingeklappt": dict(breite=1400), "ausgeklappt": dict(breite=1400, aktionen=[{"klick": "lw-rl-details"}]),
              "schmal": dict(breite=700), "schmal-ausgeklappt": dict(breite=700, geteilt={"rechnerOffen": True})}
    for name, kw in faelle.items():
        b = bilder(**kw)[-1]["baum"]
        unten = finde(b, "lw-rl") or finde(b, "lw-ra")
        landkarte = eltern_von(b, unten["id"])
        breite = 980 if kw["breite"] >= 1000 else 700
        seite = (f'<html><body style="margin:0;background:#eaeaea;font-family:-apple-system,Helvetica,Arial,sans-serif;font-size:13px;'
                 f'color:#1f2328"><div style="width:{breite}px;margin:12px;background:#fff;border:1px solid #d0d7de;border-radius:10px">'
                 f'{nach_html(landkarte)}</div></body></html>')
        datei = HIER / f"harness-{name}-hell.html"
        datei.write_text(seite, encoding="utf-8")
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", f"--window-size={breite + 24},1400",
                        f"--screenshot={HIER / f'harness-{name}-hell.png'}", f"file://{datei}"], check=True, capture_output=True, timeout=60)
        print(name, json.dumps([x for x in (unten.get("id"),)]))


if __name__ == "__main__":
    main()
