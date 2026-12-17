"""Baut die Vorschau (hell/dunkel) zu #1118 auf Basis von #1117. Alle Sitzungen und Vorhaben erfunden."""
import pathlib

HIER = pathlib.Path(__file__).parent
basis = (HIER.parent / "feat-1117-herdr-app-seitenleiste/bau.py").read_text(encoding="utf-8")
exec(basis.split("\nfor name, farben in")[0].replace("HIER = ", "_ALT = "))


def z(k, nr, titel, text, marke, art=""):
    return (f'<div class="l {art}">{marke}<div class="lt"><div class="c1"><span class="n"><b class="nr">#{nr}</b> {titel}</span>'
            f'<span class="dim k">{k}</span></div><div class="lz">{text}</div></div></div>')


def lage(hinweis="", zeit="14:32", art=""):
    kopf_ = f'<div class="lk"><b>LAGEBILD</b> <span class="dim">· Stand {zeit}</span></div>'
    return (f'<div class="lb {art}">{kopf_}{hinweis}<div class="lv"><span class="n">Epic #200 Belege teilen</span><span class="dim k">3 fertig</span></div>'
            + z(1, 214, "Bon teilen", "<b>wartet auf dich</b> · Spezifikation · 12m", AUS, "rot")
            + z(2, 221, "Export als PDF", "Umsetzung · Opus · iMac · 4m", KREIS)
            + z(3, 223, "Druckansicht", "als Nächstes", RING)
            + z(4, 224, "Teilen per Mail", "wartet auf #221, #223", UHR) + "</div>")


VERALTET = '<div class="lw gelb">VERALTET, Stand vor 8 Min</div>'
STEHT = '<div class="lw rotw">Dienst steht, Stand vor 21 Min</div>'
MEHR = """
body{width:2730px}.f{height:860px}p{height:66px;max-width:760px}.re.zwei{border-left:1px solid var(--border)}
.lb{border-top:1px solid var(--border);margin-top:10px;padding-top:6px}.solo{border:0;margin:0;padding:0}
.lk{padding:6px 8px;font-size:11.5px}.lv{display:flex;padding:5px 8px;font-size:12px;font-weight:600;color:var(--muted);gap:8px;align-items:center}.lv .n{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.lv .k{font-weight:400;font-size:11.5px}
.l{display:flex;gap:8px;padding:4px 8px;border-radius:7px}.l>.st,.l>.pkt{margin-top:4px}.lt{flex:1;min-width:0}.l .n{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.l .k{font-size:11px}
.lz{font-size:11.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:1px}.rot b{color:var(--blocked)}.rot .nr{color:inherit}
.lw{margin:2px 8px 4px;padding:5px 8px;border-radius:6px;font-size:12px;font-weight:600}.gelb{color:var(--working);background:color-mix(in srgb,var(--working) 14%,transparent)}.rotw{color:var(--blocked);background:color-mix(in srgb,var(--blocked) 14%,transparent)}
.alt .lv,.alt .l{opacity:.5}.zu{display:flex;gap:28px;margin-top:26px}.zu>div{width:268px;background:var(--chrome);border:1px solid var(--border);border-radius:12px;padding:8px}h3{font-size:15px;margin:26px 0 -14px}"""


def seite118(farben):
    v = ";".join(f"--{k}:{w}" for k, w in farben.items())
    spalte = lambda titel, text, f: f"<div><h2>{titel}</h2><p>{text}</p>{f}</div>"
    b = fenster(1033, raeume(), agents_heute(), tickets(True)).removesuffix("</div>") + f'<div class="re zwei">{lage(art="solo")}</div></div>'
    return (f'<!doctype html><html lang="de"><meta charset="utf-8"><title>Lagebild</title><style>:root{{{v}}}{CSS}{MEHR}</style><div class="sp">'
            + spalte("Heute (nachgebaut)", "Rechts stehen nur offene Sitzungen. Was der Dirigent als Nächstes startet und was worauf wartet, fehlt.", fenster(765, raeume(), agents_heute(), tickets(True)))
            + spalte("Entwurf A: Abschnitt in der Spalte (Empfehlung)", "Das Lagebild steht unter den Karten. Kein zusätzlicher Platz; bei vielen Karten muss man scrollen.", fenster(765, raeume(), agents_heute(), tickets(True) + lage()))
            + spalte("Entwurf B: eigene zweite Spalte", "Immer ohne Scrollen sichtbar. Das Gespräch verliert dafür 268 Punkte Breite.", b)
            + "</div><h3>Wenn etwas nicht stimmt (gleich in A und B)</h3><div class=zu>"
            + f'<div>{lage(VERALTET, "14:24", "solo alt")}</div><div>{lage(STEHT, "14:11", "solo alt")}</div>'
            + '<div><div class="lk"><b>LAGEBILD</b></div><div class="lz" style="padding:2px 8px">Kein Lagebild vorhanden</div></div>'
            + '<div><div class="lk"><b>LAGEBILD</b></div><div class="lz" style="padding:2px 8px">Rechner des Dirigenten nicht erreichbar</div></div>'
            + '<div><div class="lk"><b>LAGEBILD</b> <span class="dim">· Stand 14:32</span></div><div class="lz" style="padding:2px 8px">Kein Vorhaben für kassenbuch</div></div>'
            + "</div></html>")


for name, farben in FARBEN.items():
    (HIER / f"{name}.html").write_text(seite118(farben), encoding="utf-8")
