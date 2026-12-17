"""Zweite Vorschau zu #1118 nach der PO-Vorgabe „immer ein Epic“: welche Karten stehen über dem Lagebild? Alles erfunden."""
import pathlib

ORT = pathlib.Path(__file__).parent
exec((ORT / "bau.py").read_text(encoding="utf-8").split("\nfor name, farben in")[0])


def nur_epic():
    return (kopf("Du bist dran", 1, "var(--blocked)")
            + karte(214, "Bon teilen", "kassenbuch", "<b>Freigabe</b> · Spezifikation 3/8", "12m", AUS, "du on", 3)
            + kopf("Claude arbeitet", 1, "var(--working)")
            + karte(221, "Export als PDF", "kassenbuch", "Umsetzung 6/8", "4m", KREIS, "", 6)
            + '<div class="we"><span>4 weitere Sitzungen</span><b>1 wartet auf dich</b><span class="k">›</span></div>')


WEITERE = ".we{display:flex;gap:6px;margin-top:8px;padding:7px 8px;font-size:11.5px;color:var(--dim);background:var(--hover);border-radius:7px}.we b{color:var(--blocked)}body{width:2420px}"


def seite_epic(farben):
    v = ";".join(f"--{k}:{w}" for k, w in farben.items())
    spalte = lambda titel, text, f: f"<div><h2>{titel}</h2><p>{text}</p>{f}</div>"
    f = lambda rechts: fenster(765, raeume(), agents_heute(), rechts)
    leer = lambda text: f'<div><div class="lk"><b>LAGEBILD</b> <span class="dim">· Stand 14:32</span></div><div class="lz" style="padding:2px 8px">{text}</div></div>'
    return (f'<!doctype html><html lang="de"><meta charset="utf-8"><title>Ein Epic</title><style>:root{{{v}}}{CSS}{MEHR}{WEITERE}</style><div class="sp">'
            + spalte("Heute (nachgebaut)", "Karten aller Sitzungen, kein Lagebild.", f(tickets(True)))
            + spalte("Variante 1: Karten nur aus diesem Epic (Empfehlung)", "Im Vordergrund ist #214, also zeigt die ganze Spalte Epic #200. Der Rest steht in einer Zeile, ein Klick klappt ihn auf.", f(nur_epic() + lage()))
            + spalte("Variante 2: Karten aller Sitzungen", "Nur das Lagebild unten folgt dem Epic. Die Karten bleiben wie heute, auch aus anderen Projekten.", f(tickets(True) + lage()))
            + "</div><h3>Sitzung im Vordergrund gehört zu keinem Epic des Dirigenten (gleich in 1 und 2, Karten dann alle wie heute)</h3><div class=zu>"
            + leer("Kein Epic für #58") + leer("Kein Epic für diese Sitzung") + "</div></html>")


for name, farben in FARBEN.items():
    (ORT / f"epic-{name}.html").write_text(seite_epic(farben), encoding="utf-8")
