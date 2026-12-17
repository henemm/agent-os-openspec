"""Baut die Vorschau (hell/dunkel) zu #1117. Farben: Herdr-Themen graphite/paper, alle Sitzungen erfunden."""
import pathlib

HIER = pathlib.Path(__file__).parent
FARBEN = {
    "dunkel": dict(chrome="#101114", background="#17191d", fg="#eeeeef", muted="#98999b", dim="#7c7d80", border="#ffffff18",
                   hover="#ffffff0e", selected="#ffffff17", blocked="#f0705f", done="#76a8ff", working="#e5c07b",
                   idle="#696a6d", ok="#a6bd91", seite="#08090a"),
    "hell": dict(chrome="#f1f1ee", background="#ffffff", fg="#1b1b1e", muted="#69696b", dim="#7f7f81", border="#00000017",
                 hover="#0000000c", selected="#00000012", blocked="#c93c2c", done="#2f6fe4", working="#9a6700",
                 idle="#a8a8aa", ok="#1a7f37", seite="#dcdcd8"),
}
CLAUDE = '<svg class="ic" viewBox="0 0 24 24"><path fill="#D97757" fill-rule="evenodd" d="M20.998 10.949H24v3.102h-3v3.028h-1.487V20H18v-2.921h-1.487V20H15v-2.921H9V20H7.488v-2.921H6V20H4.487v-2.921H3V14.05H0V10.95h3V5h17.998v5.949zM6 10.949h1.488V8.102H6v2.847zm10.51 0H18V8.102h-1.49v2.847z"/></svg>'
KREIS = '<svg class="st w" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round"><circle cx="12" cy="12" r="9.4" stroke-opacity=".24"/><path d="M12 2.6a9.4 9.4 0 0 1 9.4 9.4"/></svg>'
UHR = '<svg class="st d" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="12" cy="12" r="9.5"/><path d="M12 6.5V12l3.5 2"/></svg>'
PUNKT = '<i class="pkt" style="background:var(--done)"></i>'
RING = '<i class="pkt" style="border:1.5px solid var(--idle)"></i>'
NEEDS = '<b class="needs">Needs you</b>'

RAEUME = [("#8cbdc3", "#214 Bon teilen", "kassenbuch", 1), ("#b5a2ce", "#221 Export als PDF", "kassenbuch", 0),
          ("#96b2d7", "#219 Suche schneller", "kassenbuch", 0), ("#d8be87", "#58 Regenkarte", "wetterfrosch", 0),
          ("#a6bd91", "#61 Windpfeile", "wetterfrosch", 0), ("#dc8c95", "Aufräumen", "kassenbuch", 0)]


def raeume():
    z = "".join(f'<div class="r {"on" if on else ""}"><i class="sq" style="background:{f}"></i>'
                f'<span class="n">{n}</span><span class="dim k">{p}</span></div>' for f, n, p, on in RAEUME)
    return f'<div class="h">Spaces<span>+</span></div><div class="m">▭&nbsp; This computer</div>{z}'


def kopf(text, zahl, farbe="var(--dim)"):
    return f'<div class="g" style="color:{farbe}">{text} <span class="dim">{zahl}</span></div>'


def alt(name, zusatz, zeit, marke, on=0):
    return (f'<div class="r {"on" if on else ""}">{CLAUDE}<span class="n">{name}</span>'
            f'<span class="dim z">· {zusatz}</span><span class="dim k">{zeit}</span>{marke}</div>')


def balken(nr):
    return '<div class="bal">' + "".join(f'<i class="{"v" if i < nr else "a" if i == nr else ""}"></i>' for i in range(1, 9)) + "</div>"


def karte(nr, titel, projekt, zeile, zeit, marke, art="", phase=0):
    t = f'<b class="nr">#{nr}</b> {titel}' if nr else titel
    return (f'<div class="c {art}"><div class="c1">{marke}<span class="n">{t}</span><span class="dim k">{zeit}</span></div>'
            f'<div class="c2"><span class="z2">{zeile}</span><span class="dim pr">{projekt}</span></div>{balken(phase) if phase else ""}</div>')


AUS = '<i class="pkt" style="background:var(--blocked)"></i>'


def tickets(mit_balken):
    p = (lambda n: n) if mit_balken else (lambda n: 0)
    return (kopf("Du bist dran", 2, "var(--blocked)")
            + karte(214, "Bon teilen", "kassenbuch", "<b>Freigabe</b> · Spezifikation 3/8", "12m", AUS, "du on", p(3))
            + karte(58, "Regenkarte", "wetterfrosch", "<b>Rückfrage</b> · Umsetzung 6/8", "2m", AUS, "du", p(6))
            + kopf("Claude arbeitet", 2, "var(--working)")
            + karte(221, "Export als PDF", "kassenbuch", "Umsetzung 6/8", "4m", KREIS, "", p(6))
            + karte(61, "Windpfeile", "wetterfrosch", "Analyse 2/8", "&lt;1m", KREIS, "", p(2))
            + kopf("Wartet, nicht auf dich", 1)
            + karte(219, "Suche schneller", "kassenbuch", "Auslieferung 8/8", "9m", UHR, "", p(8))
            + kopf("Ohne Ticket", 1)
            + karte(0, "Aufräumen", "kassenbuch", "fertig", "1h", RING))


def agents_heute():
    return ('<div class="h">Agents 6<span>◷</span></div>'
            + kopf("Needs you", 1, "var(--blocked)") + alt("#58 Regenkarte", "Karte l…", "2m", NEEDS)
            + kopf("Done", 1, "var(--done)") + alt("#214 Bon teilen", "Bon al…", "12m", PUNKT, 1)
            + kopf("Working", 2, "var(--working)") + alt("#61 Windpfeile", "Pfeile…", "&lt;1m", KREIS)
            + alt("#221 Export als…", "PDF-…", "4m", KREIS)
            + '<div class="g">Idle <span class="dim">2</span><span class="k dim">›</span></div>')


def fenster(breite, oben, unten, rechts=""):
    term = ('<div class="t"><div class="th">' + CLAUDE + ' <b>Claude Code</b> <span class="dim">~/kassenbuch</span></div>'
            '<pre>Die Anforderungen für „Bon\nteilen“ stehen.\n\n<s>Antworte mit approved,\ndann baue ich es.</s>\n\n❯ ▌</pre></div>')
    suche = '<div class="su">Search or run<span>⇧⌘P</span></div>'
    return (f'<div class="f" style="width:{breite}px"><div class="sb"><div class="top"><i></i><i></i><i></i></div>{suche}'
            f'<div class="o">{oben}</div><div class="u">{unten}</div><div class="fu">▭&nbsp; This computer ⌄<span>⚙</span></div></div>'
            f'{term}{f"<div class=re>{rechts}</div>" if rechts else ""}</div>')


CSS = """*{box-sizing:border-box;margin:0}body{background:var(--seite);color:var(--fg);font:13px/1.3 -apple-system,system-ui,sans-serif;padding:28px;width:1960px}
.sp{display:flex;gap:28px;align-items:flex-start}h2{font-size:21px;margin-bottom:4px}p{color:var(--muted);font-size:15px;line-height:1.4;margin-bottom:14px;height:64px}
.f{display:flex;height:830px;background:var(--chrome);border:1px solid var(--border);border-radius:12px;overflow:hidden}
.sb,.re{width:268px;flex:none;display:flex;flex-direction:column}.re{padding:8px;border-left:1px solid var(--border);display:block}
.top{height:38px;padding:13px;display:flex;gap:7px}.top i{width:11px;height:11px;border-radius:9px;background:var(--idle);opacity:.6}
.su{margin:0 8px 4px;background:var(--hover);border-radius:7px;height:28px;padding:6px 10px;color:var(--dim);font-size:12.5px}
.su span,.h span,.fu span,.k{margin-left:auto;float:right}.o{padding:0 8px}.u{flex:1;border-top:1px solid var(--border);padding:4px 8px;margin-top:6px}
.fu{border-top:1px solid var(--border);padding:8px 16px;height:33px;color:var(--muted);font-size:12.5px}
.h{height:30px;padding:8px;font-size:11.5px;color:var(--dim);font-weight:500}.m{font-size:11px;color:var(--dim);padding:5px 8px;height:26px}
.g{height:26px;margin-top:4px;padding:6px 8px;font-size:11.5px;font-weight:600}.g .dim{font-weight:400}.dim{color:var(--dim)}
.r{display:flex;align-items:center;gap:7px;height:30px;padding:0 8px;border-radius:7px;white-space:nowrap;overflow:hidden}.on{background:var(--selected)}
.r .n{overflow:hidden;text-overflow:ellipsis;min-width:0}.sq+.n{color:var(--muted)}.on .sq+.n{color:var(--fg)}.r .k{font-size:11.5px;flex:none}.z{font-size:13px}
.sq{width:9px;height:9px;border-radius:3px;margin:0 3px;flex:none}.ic{width:15px;height:15px;flex:none}.st{width:12px;height:12px;flex:none}.w{color:var(--working)}.d{color:var(--dim)}
.pkt{width:8px;height:8px;border-radius:9px;margin:0 2px;flex:none}.needs{font-size:10.5px;color:var(--blocked);background:color-mix(in srgb,var(--blocked) 15%,transparent);border-radius:5px;padding:2px 6px}
.c{padding:6px 8px;border-radius:7px;margin-bottom:2px}.c1{display:flex;align-items:center;gap:8px}.c1 .n{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.c .k{font-size:11.5px;flex:none}
.c2{display:flex;padding-left:20px;font-size:12px;color:var(--muted);margin-top:2px;white-space:nowrap}.z2{flex:none}.pr{margin-left:auto;padding-left:8px;min-width:0;overflow:hidden;text-overflow:ellipsis;font-size:11px}.nr{font-weight:600}
.du{background:color-mix(in srgb,var(--blocked) 11%,transparent);box-shadow:inset 2px 0 var(--blocked)}.du.on{background:color-mix(in srgb,var(--blocked) 20%,transparent)}.du b{color:var(--blocked)}.du .nr{color:inherit}
.bal{display:flex;gap:3px;padding:6px 0 1px 20px}.bal i{height:3px;flex:1;border-radius:2px;background:var(--selected)}.bal .v{background:var(--idle)}.bal .a{background:var(--working)}.du .bal .a{background:var(--blocked)}
.t{flex:1;min-width:0;margin:38px 8px 8px 0;background:var(--background);border:1px solid var(--border);border-radius:11px;padding:10px 14px}.th{display:flex;gap:7px;white-space:nowrap;overflow:hidden;align-items:center}
pre{font:12.5px/1.6 ui-monospace,Menlo,monospace;margin-top:22px;color:var(--fg)}s{text-decoration:none;color:var(--ok)}"""


def seite(farben):
    v = ";".join(f"--{k}:{w}" for k, w in farben.items())
    spalte = lambda titel, text, f: f"<div><h2>{titel}</h2><p>{text}</p>{f}</div>"
    return (f'<!doctype html><html lang="de"><meta charset="utf-8"><title>Seitenleiste</title><style>:root{{{v}}}{CSS}</style><div class="sp">'
            + spalte("Heute (nachgebaut)", "#214 wartet auf deine Freigabe, steht aber unter „Done“. Phase und Warten fehlen.", fenster(540, raeume(), agents_heute()))
            + spalte("Entwurf A: eine Liste, Wartendes oben", "Ersetzt die Liste „Agents“ und steht oben, die Spaces rücken darunter. Keine zusätzliche Fläche.", fenster(540, tickets(False), raeume()))
            + spalte("Entwurf B: eigene Spalte rechts", "Linke Seite bleibt wie heute, dazu eine Spalte mit Fortschrittsbalken. Kostet Platz neben dem Gespräch.", fenster(765, raeume(), agents_heute(), tickets(True)))
            + "</div></html>")


for name, farben in FARBEN.items():
    (HIER / f"{name}.html").write_text(seite(farben), encoding="utf-8")
