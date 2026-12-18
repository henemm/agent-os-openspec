"""Baut die Gestaltungsentwürfe zu #1229 (Leitstand in der Herdr-App).

Farben: Herdr-Themen graphite (dunkel) und paper (hell), wie in #1117 gemessen.
Alle Projekte, Nummern und Fragen sind erfunden. Aufruf: python3 bau.py
Jede Seite ist dunkel; mit ?hell hell; der Knopf oben rechts wechselt.
"""
from pathlib import Path

HIER = Path(__file__).parent

CSS = r"""
:root{
 --seite:#08090a;--chrome:#101114;--bg:#17191d;--raised:#1d1f24;--fg:#eeeeef;--muted:#98999b;--dim:#7c7d80;
 --border:#ffffff18;--hover:#ffffff0e;--sel:#ffffff17;--blocked:#f0705f;--done:#76a8ff;--working:#e5c07b;--idle:#696a6d;--ok:#a6bd91;
 --solid:#eeeeef;--solidfg:#101114;--blockedbg:#f0705f1f;--workingbg:#e5c07b18;--okbg:#a6bd911a;--schatten:0 18px 50px #0009;
 --t1:#61afef;--t2:#c678dd;--t3:#98c379;--t4:#e5c07b;--glow:#f0705f55;--insel:#ffffff07;
}
body.hell{
 --seite:#dcdcd8;--chrome:#f1f1ee;--bg:#ffffff;--raised:#ffffff;--fg:#1b1b1e;--muted:#69696b;--dim:#7f7f81;
 --border:#00000017;--hover:#0000000c;--sel:#00000012;--blocked:#c93c2c;--done:#2f6fe4;--working:#9a6700;--idle:#a8a8aa;--ok:#1a7f37;
 --solid:#1b1b1e;--solidfg:#ffffff;--blockedbg:#c93c2c14;--workingbg:#9a670014;--okbg:#1a7f3714;--schatten:0 18px 40px #0002;
 --t1:#2f6fe4;--t2:#8a3fb0;--t3:#1a7f37;--t4:#9a6700;--glow:#c93c2c40;--insel:#0000000a;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%}
body{background:var(--seite);font:13px/1.35 -apple-system,"SF Pro Text","Helvetica Neue",sans-serif;color:var(--fg);
 -webkit-font-smoothing:antialiased;display:flex;padding:22px}
.fenster{width:100%;height:100%;background:var(--chrome);border-radius:14px;border:1px solid var(--border);overflow:hidden;
 display:flex;flex-direction:column;box-shadow:var(--schatten);position:relative}
.kopf{height:40px;flex:none;display:flex;align-items:center;gap:12px;padding:0 14px}
.ampel{display:flex;gap:8px;margin-right:8px}.ampel i{width:12px;height:12px;border-radius:50%;background:#ff5f57}
.ampel i:nth-child(2){background:#febc2e}.ampel i:nth-child(3){background:#28c840}
.reiter{height:28px;padding:0 12px;border-radius:8px;display:flex;align-items:center;gap:8px;color:var(--muted)}
.reiter.an{background:var(--sel);color:var(--fg)}
.suche{height:28px;width:300px;border-radius:8px;background:var(--hover);border:1px solid var(--border);display:flex;align-items:center;
 padding:0 10px;color:var(--dim);font-size:12.5px;justify-content:space-between}
.etikett{position:absolute;right:14px;bottom:10px;font-size:10.5px;letter-spacing:.05em;text-transform:uppercase;color:var(--dim);
 border:1px solid var(--border);border-radius:20px;padding:3px 10px;cursor:pointer;background:var(--chrome);z-index:9}
.dim{color:var(--dim)}.muted{color:var(--muted)}
.mono{font-family:"SF Mono",Menlo,monospace}
.term{background:var(--bg);border:1px solid var(--border);border-radius:11px;overflow:hidden;display:flex;flex-direction:column;min-width:0;min-height:0}
.term .tk{height:34px;flex:none;display:flex;align-items:center;gap:8px;padding:0 14px;border-bottom:1px solid var(--border);font-size:12.5px}
.term pre{font:12.5px/1.6 "SF Mono",Menlo,monospace;color:var(--fg);padding:16px 18px;white-space:pre-wrap;flex:1;overflow:hidden}
pre .a,.a{color:var(--t1)}pre .g,.g{color:var(--t3)}pre .y,.y{color:var(--t4)}
.cl{width:14px;height:14px;flex:none}
.pkt{width:8px;height:8px;border-radius:50%;flex:none;display:inline-block}
.p-du{background:var(--blocked)}.p-f{background:var(--done)}.p-r{border:1.5px solid var(--idle)}.p-ok{background:var(--ok)}
.spin{width:12px;height:12px;flex:none;display:inline-block;border-radius:50%;border:2px solid color-mix(in srgb,var(--working) 25%,transparent);border-top-color:var(--working)}
.rech{width:15px;height:15px;flex:none;color:var(--muted)}
.knopf{height:32px;padding:0 16px;border-radius:10px;border:1px solid var(--border);background:var(--hover);color:var(--fg);
 font:600 13px -apple-system,sans-serif;display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.knopf.prim{background:var(--solid);color:var(--solidfg);border-color:transparent}
.knopf.rot{background:var(--blocked);color:#fff;border-color:transparent}
.knopf.leer{background:transparent;border-color:transparent;color:var(--muted)}
.knopf.gross{height:44px;padding:0 22px;font-size:15px;border-radius:13px}
.ring .spur{stroke:var(--sel)}.ring .wert{stroke-linecap:round}
.ring text{fill:var(--fg);font:700 13px -apple-system,sans-serif}
.pille{font-size:10.5px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;padding:3px 9px;border-radius:20px;white-space:nowrap}
.pille.du{background:var(--blockedbg);color:var(--blocked)}.pille.l{background:var(--workingbg);color:var(--working)}
.pille.r{background:var(--sel);color:var(--muted)}
.zahl{background:var(--blocked);color:#fff;border-radius:20px;font-size:13px;font-weight:700;padding:2px 10px}

/* Heute */
.heute{flex:1;display:flex;gap:4px;padding:0 4px 4px;min-height:0}
.leiste{width:270px;flex:none;padding:6px;display:flex;flex-direction:column;gap:2px}
.leiste .h{height:28px;display:flex;align-items:center;justify-content:space-between;padding:0 8px;font-weight:600;color:var(--dim);font-size:12px}
.leiste .p{height:26px;display:flex;align-items:center;justify-content:space-between;padding:0 8px;font-size:11.5px;font-weight:600;color:var(--muted);margin-top:6px}
.leiste .e{height:22px;padding-left:28px;font-size:11px;color:var(--dim);display:flex;align-items:center}
.leiste .s{height:26px;display:flex;align-items:center;gap:8px;padding:0 8px;border-radius:6px}
.leiste .s.an{background:var(--sel)}.leiste .s span:nth-child(2){flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.leiste .s .r{font-size:11px;color:var(--dim)}
.bd{width:290px;flex:none;padding:6px 8px;display:flex;flex-direction:column;gap:6px}
.bd .gr{font-size:12px;font-weight:600;margin:8px 4px 0}
.bd .c{border-radius:9px;padding:8px 10px;display:flex;flex-direction:column;gap:3px}
.bd .c.du{background:var(--blockedbg);border:1px solid color-mix(in srgb,var(--blocked) 45%,transparent)}
.bd .c .c1{display:flex;align-items:center;gap:8px;font-weight:600}.bd .c .c1 span:nth-child(2){flex:1}
.bd .c .c2{display:flex;justify-content:space-between;padding-left:16px;font-size:12px;color:var(--muted)}
.bd .bal{display:flex;gap:3px;padding-left:16px;margin-top:3px}.bd .bal i{flex:1;height:3px;border-radius:2px;background:var(--sel)}
.bd .bal i.v{background:var(--dim)}.bd .bal i.a{background:var(--working)}

/* Entwurf 1: Bühne */
.buehne{flex:1;margin:0 4px 4px;border-radius:13px;background:radial-gradient(1200px 600px at 50% 20%,color-mix(in srgb,var(--blocked) 9%,var(--bg)),var(--bg) 70%);
 border:1px solid var(--border);display:flex;flex-direction:column;align-items:center;padding:34px 40px 26px;position:relative;overflow:hidden}
.gruss{display:flex;align-items:center;gap:14px;color:var(--muted);font-size:13.5px;align-self:stretch;justify-content:center}
.gruss b{color:var(--fg)}
.gruss span{display:flex;align-items:center;gap:6px}
.stapel{position:relative;width:820px;margin-top:30px;height:384px}
.karte{position:absolute;left:0;right:0;background:var(--raised);border:1px solid var(--border);border-radius:22px;box-shadow:var(--schatten)}
.karte.hinten2{top:0;left:70px;right:70px;height:60px;opacity:.45}
.karte.hinten1{top:16px;left:34px;right:34px;height:60px;opacity:.75}
.karte.vorn{top:34px;bottom:0;padding:28px 34px;display:flex;flex-direction:column;gap:14px;border-color:color-mix(in srgb,var(--blocked) 50%,var(--border));
 box-shadow:0 0 0 6px var(--blockedbg),var(--schatten)}
.karte .zeile1{display:flex;align-items:center;gap:10px;color:var(--muted);font-size:13px}
.karte .zeile1 .art{color:var(--blocked);font-weight:800;letter-spacing:.07em;text-transform:uppercase;font-size:12px}
.karte .zeile1 .re{margin-left:auto;display:flex;align-items:center;gap:6px}
.karte h1{font-size:34px;letter-spacing:-.025em;line-height:1.1}
.karte .frage{font-size:17px;color:var(--fg);max-width:640px}
.karte .auszug{background:var(--bg);border:1px solid var(--border);border-radius:12px;padding:12px 14px;font:12px/1.6 "SF Mono",Menlo,monospace;color:var(--muted)}
.karte .knoepfe{display:flex;gap:10px;margin-top:auto;align-items:center}
.karte .knoepfe .weiter{margin-left:auto;color:var(--dim);font-size:12.5px}
.laeuft{margin-top:auto;margin-bottom:14px;display:flex;gap:10px;align-items:center;font-size:12.5px}
.chip2{display:flex;align-items:center;gap:7px;height:30px;padding:0 12px;border-radius:15px;background:var(--hover);border:1px solid var(--border)}
.horizont{display:flex;gap:16px;align-self:stretch;justify-content:center}
.puck{width:250px;background:var(--hover);border:1px solid var(--border);border-radius:16px;padding:12px 14px;display:flex;align-items:center;gap:12px}
.puck.du{border-color:color-mix(in srgb,var(--blocked) 45%,var(--border))}
.puck .tx{flex:1;min-width:0}.puck b{font-size:14px;display:block}.puck small{font-size:11.5px;color:var(--muted);display:flex;gap:5px;align-items:center;margin-top:3px}
.ruhe{font-size:11.5px;color:var(--dim);margin-top:16px;align-self:center}
.schlange{width:820px;display:flex;gap:12px;margin-top:18px}
.schlange .q{flex:1;background:var(--hover);border:1px solid var(--border);border-radius:14px;padding:11px 14px;display:flex;align-items:center;gap:12px}
.schlange .q .w{flex:1;min-width:0}.schlange .q b{display:block;font-size:13.5px}.schlange .q span.u{font-size:12px;color:var(--muted)}
.schlange .knopf{height:28px;padding:0 12px;font-size:12px}
.strecke{display:flex;gap:4px;margin-top:auto}
.strecke i{flex:1;height:30px;border-radius:7px;background:var(--sel);font:600 10.5px -apple-system,sans-serif;font-style:normal;color:var(--muted);display:flex;align-items:center;justify-content:center}
.strecke i.v{background:color-mix(in srgb,var(--ok) 28%,transparent);color:var(--fg)}
.strecke i.du{background:var(--blocked);color:#fff}
.strecke i.l{background:var(--workingbg);color:var(--working);outline:1.5px solid color-mix(in srgb,var(--working) 55%,transparent);outline-offset:-1.5px}
.strecke i.r{background:transparent;outline:1.5px dashed var(--border);outline-offset:-1.5px}

/* Entwurf 2: Projektwand */
.wand{flex:1;margin:0 4px 4px;display:grid;grid-template-columns:1fr 1fr;grid-template-rows:auto 1fr 1fr;gap:12px;padding:6px 10px 10px}
.wandkopf{grid-column:1/3;display:flex;align-items:center;gap:14px;padding:4px 4px 2px}
.wandkopf h1{font-size:22px;letter-spacing:-.02em}
.wandkopf .ruf{display:flex;align-items:center;gap:8px;background:var(--blocked);color:#fff;border-radius:20px;padding:5px 14px 5px 6px;font-weight:600}
.wandkopf .ruf .zahl{background:#fff;color:var(--blocked)}
.wandkopf .rest{margin-left:auto;display:flex;gap:16px;color:var(--muted);font-size:12.5px;align-items:center}
.wandkopf .rest span{display:flex;gap:6px;align-items:center}
.kachel{background:var(--bg);border:1px solid var(--border);border-radius:18px;padding:18px 20px;display:flex;flex-direction:column;gap:12px;min-height:0;overflow:hidden}
.kachel.du{border-color:color-mix(in srgb,var(--blocked) 55%,transparent);box-shadow:inset 0 3px 0 var(--blocked)}
.kachel.steht{border-style:dashed}
.kachel .ko{display:flex;align-items:center;gap:16px}
.kachel .ko .tx{flex:1;min-width:0}
.kachel h2{font-size:21px;letter-spacing:-.02em;display:flex;align-items:center;gap:10px}
.kachel .ep{font-size:13px;color:var(--muted);margin-top:3px}
.aufgabe{display:flex;align-items:center;gap:12px;background:var(--blockedbg);border-radius:12px;padding:11px 12px}
.aufgabe .w{flex:1;min-width:0}.aufgabe .w b{display:block;font-size:14px}.aufgabe .w span{font-size:12.5px;color:var(--muted)}
.sitz{display:flex;flex-direction:column;gap:2px}
.sitz div{display:flex;align-items:center;gap:10px;height:30px;padding:0 8px;border-radius:8px}
.sitz div:hover,.sitz div.an{background:var(--hover)}
.sitz div span:nth-child(2){flex:1}.sitz .ph{font-size:12px;color:var(--muted)}
.blick{flex:1;min-height:60px;background:var(--chrome);border:1px solid var(--border);border-radius:12px;padding:10px 12px;font:11.5px/1.6 "SF Mono",Menlo,monospace;color:var(--muted);overflow:hidden;position:relative}
.blick .oben{display:flex;justify-content:space-between;font:600 11px -apple-system,sans-serif;color:var(--dim);margin-bottom:6px;letter-spacing:.03em;text-transform:uppercase}
.heute-fertig{display:flex;gap:6px;flex-wrap:wrap;margin-top:auto}
.heute-fertig span{font-size:11.5px;color:var(--muted);background:var(--hover);border-radius:7px;padding:3px 8px;display:flex;gap:5px;align-items:center}

/* Entwurf 3: Stadtplan */
.plan{flex:1;margin:0 4px 4px;border-radius:13px;border:1px solid var(--border);position:relative;overflow:hidden;
 background:radial-gradient(circle at 1px 1px,var(--sel) 1px,transparent 1.5px) 0 0/22px 22px,var(--bg)}
.insel{position:absolute;border-radius:48% 52% 46% 54%/55% 45% 55% 45%;background:var(--insel);border:1.5px solid var(--border)}
.insel .nm{position:absolute;top:18px;left:28px;display:flex;align-items:center;gap:8px;font-weight:700;font-size:15px;color:var(--muted)}
.insel .nm .rech{width:20px;height:20px}
.insel .nm small{font-weight:500;font-size:12px;color:var(--dim)}
.haus{position:absolute;display:flex;flex-direction:column;align-items:center;gap:6px;transform:translate(-50%,-50%)}
.haus .kugel{border-radius:50%;display:flex;align-items:center;justify-content:center;font:700 12.5px -apple-system,sans-serif;color:#fff;position:relative}
.haus.l .kugel{box-shadow:0 0 0 4px color-mix(in srgb,var(--working) 30%,transparent)}
.haus.du .kugel{box-shadow:0 0 0 6px var(--glow),0 0 30px 6px var(--glow)}
.haus.r .kugel{opacity:.55;border:2px dashed var(--idle)}
.haus .unter{font-size:12px;font-weight:600;white-space:nowrap;text-align:center}
.haus .unter small{display:block;font-weight:400;color:var(--muted);font-size:11px}
.sprech{position:absolute;width:280px;background:var(--raised);border:1px solid color-mix(in srgb,var(--blocked) 55%,var(--border));border-radius:16px;
 padding:13px 15px;box-shadow:var(--schatten);display:flex;flex-direction:column;gap:9px}
.sprech .o{display:flex;justify-content:space-between;font-size:11px;color:var(--muted)}
.sprech .o b{color:var(--blocked);letter-spacing:.06em;text-transform:uppercase;font-size:10.5px}
.sprech p{font-size:13.5px;font-weight:600}
.sprech .k{display:flex;gap:8px}.sprech .knopf{height:28px;padding:0 12px;font-size:12px}
.legende{position:absolute;left:18px;right:18px;bottom:16px;display:flex;gap:12px;justify-content:center}
.legende .p{display:flex;align-items:center;gap:10px;background:var(--raised);border:1px solid var(--border);border-radius:14px;padding:8px 14px 8px 8px;box-shadow:var(--schatten)}
.legende .p b{display:block;font-size:13px}.legende .p small{font-size:11px;color:var(--muted)}
.planruf{position:absolute;top:16px;right:18px;display:flex;align-items:center;gap:8px;background:var(--blocked);color:#fff;border-radius:20px;padding:5px 14px 5px 6px;font-weight:600}
.planruf .zahl{background:#fff;color:var(--blocked)}
"""

ICON = {
    "imac": '<svg class="rech" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="2.5" y="3.5" width="19" height="13" rx="2"/><path d="M9 21h6M12 16.5V21"/></svg>',
    "server": '<svg class="rech" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3.5" y="3.5" width="17" height="7" rx="1.8"/><rect x="3.5" y="13.5" width="17" height="7" rx="1.8"/><path d="M7 7h.01M7 17h.01" stroke-width="2.6" stroke-linecap="round"/></svg>',
    "mbp": '<svg class="rech" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="4.5" y="5" width="15" height="10.5" rx="1.6"/><path d="M2 19h20"/></svg>',
}
NAME = {"imac": "iMac", "server": "Server", "mbp": "MacBook"}
CLAUDE = '<svg class="cl" viewBox="0 0 24 24"><path fill="#D97757" fill-rule="evenodd" d="M20.998 10.949H24v3.102h-3v3.028h-1.487V20H18v-2.921h-1.487V20H15v-2.921H9V20H7.488v-2.921H6V20H4.487v-2.921H3V14.05H0V10.95h3V5h17.998v5.949zM6 10.949h1.488V8.102H6v2.847zm10.51 0H18V8.102h-1.49v2.847z"/></svg>'
SPIN = '<i class="spin"></i>'
ZEICHEN = {"du": '<i class="pkt p-du"></i>', "l": SPIN, "f": '<i class="pkt p-f"></i>', "r": '<i class="pkt p-r"></i>'}
FARBE = {"wetter-app": "var(--t1)", "shop-api": "var(--t2)", "notizen": "var(--t3)", "fotobuch": "var(--t4)"}


def ring(x, y, groesse=50, dicke=5, farbe="var(--ok)"):
    r = (groesse - dicke) / 2
    umfang = 2 * 3.14159 * r
    m = groesse / 2
    return (f'<svg class="ring" width="{groesse}" height="{groesse}" viewBox="0 0 {groesse} {groesse}" style="flex:none">'
            f'<circle class="spur" cx="{m}" cy="{m}" r="{r}" fill="none" stroke-width="{dicke}"/>'
            f'<circle class="wert" cx="{m}" cy="{m}" r="{r}" fill="none" stroke="{farbe}" stroke-width="{dicke}"'
            f' stroke-dasharray="{umfang * x / y:.1f} {umfang:.1f}" transform="rotate(-90 {m} {m})"/>'
            f'<text x="{m}" y="{m + 4.5}" text-anchor="middle">{x}/{y}</text></svg>')


def kopf(mitte=""):
    return (f'<div class="kopf"><div class="ampel"><i></i><i></i><i></i></div>{mitte}'
            '<div style="flex:1"></div><div class="suche">Suchen oder starten<span>⇧⌘P</span></div></div>')


def rechnerzeile():
    return ('<span>' + ICON["imac"] + ' iMac 2</span><span>' + ICON["server"] + ' Server 1</span><span>'
            + ICON["mbp"] + ' MacBook 1</span>')


def seite(titel, rumpf):
    return f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><title>{titel}</title><style>{CSS}</style></head>
<body><script>if(location.search.includes('hell'))document.body.classList.add('hell')</script>
<div class="fenster">{rumpf}
<div class="etikett" onclick="document.body.classList.toggle('hell')">{titel} · hell/dunkel</div></div></body></html>"""


# ---------- Heute ----------
def heute():
    def s(z, t, r, an=False):
        return f'<div class="s {"an" if an else ""}">{ZEICHEN[z]}<span>{t}</span><span class="r">{NAME[r]}</span></div>'
    leiste = ('<div class="leiste"><div class="h">Projekte <span>+</span></div>'
              '<div class="p">wetter-app <span>2</span></div><div class="e">Epic #40 Regenradar</div>'
              + s("du", "#44 Regenkarte", "imac", True) + s("l", "#46 Windpfeile", "server")
              + '<div class="p">shop-api <span>2</span></div><div class="e">Epic #112 Bezahlen</div>'
              + s("du", "#120 Gutscheine", "imac") + s("l", "#118 Rechnung als PDF", "mbp")
              + '<div class="p">notizen <span>1</span></div><div class="e">Epic #7 Teilen</div>'
              + s("l", "#9 Export", "imac")
              + '<div class="p">fotobuch <span>1</span></div>' + s("r", "#31 Druckvorschau", "server") + '</div>')

    def k(nr, t, zeile, proj, z, du=False, phase=0):
        bal = "".join(f'<i class="{"v" if i < phase else "a" if i == phase else ""}"></i>' for i in range(1, 9))
        return (f'<div class="c {"du" if du else ""}"><div class="c1">{ZEICHEN[z]}<span>#{nr} {t}</span><span class="dim" style="font-size:11px">4m</span></div>'
                f'<div class="c2"><span>{zeile}</span><span class="dim">{proj}</span></div><div class="bal">{bal}</div></div>')
    bd = ('<div class="bd"><div class="gr" style="color:var(--blocked)">Du bist dran 2</div>'
          + k(44, "Regenkarte", "Freigabe · Spezifikation 3/8", "wetter-app", "du", True, 3)
          + k(120, "Gutscheine", "Rückfrage · Umsetzung 6/8", "shop-api", "du", True, 6)
          + '<div class="gr" style="color:var(--working)">Claude arbeitet 3</div>'
          + k(46, "Windpfeile", "Analyse 2/8", "wetter-app", "l", False, 2)
          + k(118, "Rechnung als PDF", "Umsetzung 6/8", "shop-api", "l", False, 6)
          + k(9, "Export", "Abnahme 7/8", "notizen", "l", False, 7)
          + '<div class="gr dim">Wartet, nicht auf dich 1</div>'
          + k(31, "Druckvorschau", "Tests 5/8", "fotobuch", "r", False, 5) + '</div>')
    term = ('<div class="term" style="flex:1"><div class="tk">' + CLAUDE + ' <b>Claude Code</b> <span class="dim">~/wetter-app</span></div>'
            '<pre><span class="a">⏺</span> Analyse für #44 Regenkarte abgeschlossen.\n\n'
            '  Die Karte zeigt künftig den Regen der nächsten zwei Stunden\n  als Film, mit Schieberegler für die Uhrzeit.\n\n'
            '<span class="y">❗ Du:</span> approved — Anforderungen für „Regenkarte“ freigeben\n\n<span class="dim">❯</span> ▌</pre></div>')
    mitte = f'<div class="reiter an">{CLAUDE} #44 Regenkarte</div><div class="reiter">+</div>'
    return seite("Heute", kopf(mitte) + f'<div class="heute">{leiste}{term}{bd}</div>')


# ---------- Entwurf 1: Bühne ----------
def entwurf1():
    def puck(name, x, y, unter, du=False):
        return (f'<div class="puck {"du" if du else ""}">{ring(x, y, 46, 5, FARBE[name])}<div class="tx"><b>{name}</b>'
                f'<small>{unter}</small></div></div>')
    vorn = ('<div class="karte vorn"><div class="zeile1"><span class="art">Freigabe</span>·<span>wetter-app · Regenradar</span>'
            '<span class="re">' + ICON["imac"] + ' iMac · wartet seit 12 Min.</span></div>'
            '<h1>#44 Regenkarte</h1>'
            '<div class="frage">Die Anforderungen stehen: Die Karte zeigt den Regen der nächsten zwei Stunden als kleinen Film, '
            'mit Schieberegler für die Uhrzeit. Soll Claude so bauen?</div>'
            '<div class="auszug"><span class="g">✓</span> Vorschau hell und dunkel liegt im Ticket<br>'
            '<span class="g">✓</span> 6 Anforderungen geschrieben, 1 Alternative verworfen</div>'
            '<div class="knoepfe"><span class="knopf prim gross">Freigeben</span><span class="knopf gross">Andere Antwort …</span>'
            '<span class="knopf leer gross">Sitzung öffnen ↗</span><span class="weiter">Danach: #120 Gutscheine →</span></div></div>')
    stapel = ('<div class="stapel"><div class="karte hinten2"></div><div class="karte hinten1"></div>' + vorn + '</div>')
    gruss = ('<div class="gruss"><span><b>Du bist dran</b></span><span class="zahl">2</span><span>·</span>'
             '<span>' + SPIN + ' 3 Sitzungen arbeiten von selbst</span><span>·</span>' + rechnerzeile() + '</div>')
    schlange = ('<div class="schlange"><div class="q"><i class="pkt p-du"></i><div class="w"><b>#120 Gutscheine · Rückfrage</b>'
                '<span class="u">shop-api · reduzierte Ware auch? · 3 Min.</span></div><span class="knopf prim">Ja</span><span class="knopf">Nein</span></div>'
                '<div class="q"><i class="pkt p-r"></i><div class="w"><b>#31 Druckvorschau · steht</b>'
                '<span class="u">fotobuch · Abnahme zweimal rot · seit 2 Std.</span></div><span class="knopf">Ansehen</span></div></div>')
    laeuft = ('<div class="laeuft"><span class="dim">Läuft von selbst</span>'
              '<span class="chip2">' + SPIN + ' #46 Windpfeile · Analyse ' + ICON["server"] + '</span>'
              '<span class="chip2">' + SPIN + ' #118 Rechnung als PDF · Umsetzung ' + ICON["mbp"] + '</span>'
              '<span class="chip2">' + SPIN + ' #9 Export · Abnahme ' + ICON["imac"] + '</span>'
              '<span class="dim">· heute 9 fertig</span></div>')
    horizont = ('<div class="horizont">'
                + puck("wetter-app", 5, 8, '<i class="pkt p-du"></i> 1 wartet · ' + SPIN + ' 1 läuft', True)
                + puck("shop-api", 2, 6, '<i class="pkt p-du"></i> 1 wartet · ' + SPIN + ' 1 läuft', True)
                + puck("notizen", 6, 7, SPIN + ' läuft · heute 2 fertig')
                + puck("fotobuch", 4, 8, '<i class="pkt p-r"></i> steht seit 2 Std.') + '</div>')
    rumpf = (kopf('<span class="muted" style="font-weight:600">Leitstand</span>')
             + '<div class="buehne">' + gruss + stapel + schlange + '<div class="ruhe">Wartet nichts mehr, wird die Bühne still: „Alles läuft“, darunter nur die Projekte.</div>'
             + laeuft + horizont + '</div>')
    return seite("Entwurf 1 · Bühne", rumpf)


# ---------- Entwurf 2: Projektwand ----------
def strecke(teile):
    return '<div class="strecke">' + "".join(f'<i class="{a}">{n}</i>' for a, n in teile) + '</div>'


def blick(wer, text):
    return (f'<div class="blick"><div class="oben"><span>Live · {wer}</span><span>Klick öffnet groß ↗</span></div>{text}</div>')


def entwurf2():
    def kachel(name, x, y, pille, ep, innen, art=""):
        return (f'<div class="kachel {art}"><div class="ko">{ring(x, y, 64, 6, FARBE[name])}<div class="tx"><h2>{name} {pille}</h2>'
                f'<div class="ep">{ep}</div></div></div>{innen}</div>')

    def sitz(z, t, ph, r, an=False):
        return f'<div class="{"an" if an else ""}">{ZEICHEN[z]}<span>{t}</span><span class="ph">{ph}</span>{ICON[r]}</div>'
    w = kachel("wetter-app", 5, 8, '<span class="pille du">wartet auf dich</span>', "Epic Regenradar · 5 von 8 fertig",
               '<div class="aufgabe">' + ICON["imac"] + '<div class="w"><b>#44 Regenkarte · Freigabe</b><span>Anforderungen freigeben? · seit 12 Min.</span></div>'
               '<span class="knopf rot">Freigeben</span><span class="knopf leer">Öffnen</span></div>'
               '<div class="sitz">' + sitz("l", "#46 Windpfeile", "Analyse", "server") + '</div>'
               + blick("#46 Windpfeile", '<span class="a">⏺</span> Lese Wetterdaten-Schnittstelle für Windrichtung<br>  <span class="g">✓</span> Pfeile drehen sich mit, Stärke als Länge')
               + strecke([("v","#38"),("v","#39"),("v","#41"),("v","#42"),("v","#43"),("du","#44"),("l","#46"),("r","#47")]), "du")
    s = kachel("shop-api", 2, 6, '<span class="pille du">wartet auf dich</span>', "Epic Bezahlen · 2 von 6 fertig",
               '<div class="aufgabe">' + ICON["imac"] + '<div class="w"><b>#120 Gutscheine · Rückfrage</b><span>Auch auf reduzierte Ware? · seit 3 Min.</span></div>'
               '<span class="knopf rot">Ja</span><span class="knopf">Nein</span></div>'
               '<div class="sitz">' + sitz("l", "#118 Rechnung als PDF", "Umsetzung", "mbp") + '</div>'
               + blick("#118 Rechnung als PDF", '<span class="a">⏺</span> Baue Seitenkopf mit Logo und Rechnungsnummer<br>  <span class="g">✓</span> 9 von 12 Tests grün')
               + strecke([("v","#113"),("v","#115"),("l","#118"),("du","#120"),("r","#121"),("r","#122")]), "du")
    n = kachel("notizen", 6, 7, '<span class="pille l">läuft</span>', "Epic Teilen · 6 von 7 fertig · heute 2 fertig",
               '<div class="sitz">' + sitz("l", "#9 Export", "Abnahme", "imac", True) + '</div>'
               '<div class="blick"><div class="oben"><span>Live · #9 Export</span><span>Klick öffnet groß ↗</span></div>'
               '<span class="a">⏺</span> Abnahme läuft: Export als PDF und Markdown\n<br>  <span class="g">✓</span> 14 von 16 Prüfungen grün\n<br>'
               '  <span class="y">…</span> Prüfe Umlaute im Dateinamen</div>'
               + strecke([("v","#2"),("v","#3"),("v","#4"),("v","#5"),("v","#6"),("v","#8"),("l","#9")]))
    f = kachel("fotobuch", 4, 8, '<span class="pille r">steht seit 2 Std.</span>', "Epic Druck · 4 von 8 fertig",
               '<div class="sitz">' + sitz("r", "#31 Druckvorschau", "Abnahme zweimal rot", "server") + '</div>'
               '<div class="aufgabe" style="background:var(--hover)"><div class="w"><b>Leitstand schlägt vor</b><span>Anderen Weg probieren oder anhalten</span></div>'
               '<span class="knopf">Ansehen</span></div>'
               + strecke([("v","#25"),("v","#27"),("v","#28"),("v","#29"),("r","#31"),("r","#32"),("r","#33"),("r","#34")]), "steht")
    wk = ('<div class="wandkopf"><h1>Meine Projekte</h1><span class="ruf"><span class="zahl">2</span> warten auf dich</span>'
          '<div class="rest"><span>' + SPIN + ' 3 laufen</span><span><i class="pkt p-ok"></i> heute 9 fertig</span>' + rechnerzeile() + '</div></div>')
    return seite("Entwurf 2 · Projektwand", kopf('<span class="muted" style="font-weight:600">Leitstand</span>')
                 + '<div class="wand">' + wk + w + s + n + f + '</div>')


# ---------- Entwurf 3: Stadtplan ----------
def entwurf3():
    def insel(r, links, oben, breite, hoehe, anzahl):
        return (f'<div class="insel" style="left:{links}px;top:{oben}px;width:{breite}px;height:{hoehe}px">'
                f'<div class="nm">{ICON[r]} {NAME[r]} <small>{anzahl}</small></div></div>')

    def haus(z, projekt, nr, titel, ph, x, y, gr=54):
        return (f'<div class="haus {z}" style="left:{x}px;top:{y}px"><div class="kugel" style="width:{gr}px;height:{gr}px;background:{FARBE[projekt]}">'
                f'#{nr}</div><div class="unter">{titel}<small>{projekt} · {ph}</small></div></div>')

    def sprech(x, y, art, kopf_, frage, knoepfe):
        return (f'<div class="sprech" style="left:{x}px;top:{y}px"><div class="o"><b>{art}</b><span>{kopf_}</span></div>'
                f'<p>{frage}</p><div class="k">{knoepfe}</div></div>')

    def leg(name, x, y, unter):
        return f'<div class="p">{ring(x, y, 40, 4, FARBE[name])}<div><b>{name}</b><small>{unter}</small></div></div>'
    plan = ('<div class="plan">'
            + insel("imac", 40, 50, 760, 640, "3 Sitzungen") + insel("server", 850, 40, 660, 360, "2 Sitzungen")
            + insel("mbp", 900, 440, 600, 330, "1 Sitzung")
            + haus("du", "wetter-app", 44, "Regenkarte", "Spezifikation", 210, 240, 66)
            + haus("du", "shop-api", 120, "Gutscheine", "Umsetzung", 260, 480, 66)
            + haus("l", "notizen", 9, "Export", "Abnahme", 620, 330)
            + haus("l", "wetter-app", 46, "Windpfeile", "Analyse", 1020, 220)
            + haus("r", "fotobuch", 31, "Druckvorschau", "steht seit 2 Std.", 1300, 230, 48)
            + haus("l", "shop-api", 118, "Rechnung als PDF", "Umsetzung", 1200, 610)
            + sprech(280, 120, "Freigabe · 12 Min.", "wetter-app", "Anforderungen für die Regenkarte freigeben?",
                     '<span class="knopf rot">Freigeben</span><span class="knopf leer">Öffnen</span>')
            + sprech(340, 430, "Rückfrage · 3 Min.", "shop-api", "Sollen Gutscheine auch auf reduzierte Ware gelten?",
                     '<span class="knopf rot">Ja</span><span class="knopf">Nein</span>')
            + '<div class="planruf"><span class="zahl">2</span> warten auf dich</div>'
            + '<div class="legende">' + leg("wetter-app", 5, 8, "Regenradar") + leg("shop-api", 2, 6, "Bezahlen")
            + leg("notizen", 6, 7, "Teilen") + leg("fotobuch", 4, 8, "Druck") + '</div></div>')
    return seite("Entwurf 3 · Stadtplan", kopf('<span class="muted" style="font-weight:600">Leitstand</span>') + plan)


SEITEN = {"heute": heute, "entwurf-1-buehne": entwurf1, "entwurf-2-projektwand": entwurf2, "entwurf-3-stadtplan": entwurf3}

if __name__ == "__main__":
    for name, bau in SEITEN.items():
        (HIER / f"{name}.html").write_text(bau(), encoding="utf-8")
    links = "".join(f'<li><a href="{n}.html">{n}</a> · <a href="{n}.html?hell">hell</a></li>' for n in SEITEN)
    (HIER / "index.html").write_text('<!DOCTYPE html><html lang="de"><meta charset="utf-8"><title>Leitstand #1229</title>'
                                     f'<body style="font:15px -apple-system;padding:30px"><h1>Leitstand: Entwürfe (#1229)</h1><ul>{links}</ul></body></html>',
                                     encoding="utf-8")
