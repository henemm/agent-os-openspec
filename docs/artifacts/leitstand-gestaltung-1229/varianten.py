"""Drei Bühnen-Varianten für den Leitstand (#1229), auf Basis von Entwurf 1 „Bühne“.

Gleiche Farben, Fensterhülle und erfundenen Daten wie bau.py. Aufruf: python3 varianten.py
Mit ?hell hell; Variante C mit ?karte zeigt den Zustand „es wartet etwas“.
Grundsatz aller drei: ruhiger Grundton, Farbe nur bei Abweichung (rot = wartet auf dich,
gelb gestrichelt = steht); Projekte und Rechner nur am Rand.
"""
from pathlib import Path

import bau
from bau import ICON, SPIN, CLAUDE, kopf

HIER = Path(__file__).parent

CSS2 = r"""
.stage{flex:1;margin:0 4px 4px;border-radius:13px;background:var(--bg);border:1px solid var(--border);position:relative;overflow:hidden;display:flex;min-height:0}
.kc{display:inline-flex;align-items:center;justify-content:center;min-width:20px;height:20px;padding:0 5px;border-radius:5px;
 border:1px solid var(--border);border-bottom-width:2px;font:600 11px -apple-system,sans-serif;color:var(--muted);background:var(--hover)}
.knopf .kc{background:transparent;color:inherit;border-color:currentColor;opacity:.55;margin-left:4px}
.mring{flex:none}.mring .spur{stroke:var(--sel)}.mring .wert{stroke:var(--muted);stroke-linecap:round}
.mring.du .wert{stroke:var(--blocked)}.mring.steht .wert{stroke:var(--working)}
.ab{color:var(--blocked)}.st{color:var(--working)}
.label{font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--dim)}

.etikett{bottom:auto;top:9px;right:50%;transform:translateX(50%)}
/* Rand: Projekte und Rechner, klein und grau */
.rand{width:208px;flex:none;border-right:1px solid var(--border);padding:22px 16px 18px;display:flex;flex-direction:column;gap:4px}
.rand .pz{display:flex;align-items:center;gap:10px;height:34px;padding:0 6px;border-radius:8px;color:var(--muted);font-size:12.5px}
.rand .pz b{font-weight:600;color:var(--fg);flex:1}
.rand .pz small{font-size:11px;color:var(--dim)}
.rand .pz.du b{color:var(--fg)}
.rand .sep{height:1px;background:var(--border);margin:12px 0}
.rand .rz{display:flex;align-items:center;gap:9px;height:26px;padding:0 6px;color:var(--muted);font-size:12px}
.rand .rz span{flex:1}
.fuss{position:absolute;left:0;right:0;bottom:0;height:46px;border-top:1px solid var(--border);display:flex;align-items:center;gap:22px;padding:0 22px;white-space:nowrap;
 font-size:12px;color:var(--muted)}
.fuss .pz{display:flex;align-items:center;gap:7px}.fuss .pz b{color:var(--fg);font-weight:600}
.fuss .rz{display:flex;align-items:center;gap:6px}

/* Variante A: Entscheidungsstapel */
.a-mitte{flex:1;display:flex;flex-direction:column;align-items:center;padding:34px 40px 0;position:relative;overflow:hidden}
.a-kopf{display:flex;align-items:baseline;gap:14px;width:860px}
.a-kopf h1{font-size:26px;letter-spacing:-.02em}
.a-kopf .noch{font-size:14px;color:var(--muted)}
.a-kopf .noch b{color:var(--fg)}
.a-kopf .rt{margin-left:auto;font-size:12px;color:var(--dim);display:flex;gap:12px;align-items:center}
.a-stapel{position:relative;width:860px;height:580px;margin-top:36px}
.a-k{position:absolute;left:0;right:0;background:var(--raised);border:1px solid var(--border);border-radius:24px;box-shadow:var(--schatten)}
.a-k.h2{top:0;left:64px;right:64px;height:120px;opacity:.5}
.a-k.h1{top:20px;left:32px;right:32px;height:120px;opacity:.8}
.a-k .peek{position:absolute;top:8px;left:24px;right:24px;display:flex;gap:8px;font-size:11.5px;color:var(--dim);align-items:center}
.a-k.h1 .peek{top:10px}
.a-k.vorn{top:44px;bottom:0;padding:30px 36px 28px;display:flex;flex-direction:column;gap:16px}
.a-k .z1{display:flex;align-items:center;gap:10px;font-size:13px;color:var(--muted)}
.a-k .z1 .art{font-weight:800;letter-spacing:.07em;text-transform:uppercase;font-size:12px;color:var(--fg)}
.a-k .z1 .re{margin-left:auto;display:flex;gap:6px;align-items:center}
.a-k h2{font-size:32px;letter-spacing:-.025em;line-height:1.12;max-width:720px}
.a-k .warum{font-size:15.5px;color:var(--muted);max-width:700px;line-height:1.45}
.a-k .warum b{color:var(--fg);font-weight:600}
.opts{display:flex;flex-direction:column;gap:8px;margin-top:4px}
.opt{display:flex;align-items:center;gap:14px;height:62px;padding:0 18px;border-radius:14px;border:1px solid var(--border);background:var(--hover);font-size:15px}
.opt .nr{width:22px;height:22px;border-radius:50%;border:1.5px solid var(--dim);flex:none}
.opt small{color:var(--muted);font-size:12.5px;margin-left:4px}
.opt .kc{margin-left:auto}
.opt.emp{background:var(--solid);color:var(--solidfg);border-color:transparent;box-shadow:0 0 0 4px color-mix(in srgb,var(--solid) 14%,transparent)}
.opt.emp .nr{border:6px solid var(--solidfg)}
.opt.emp small{color:color-mix(in srgb,var(--solidfg) 65%,transparent)}
.opt.emp .tag{font-size:10.5px;font-weight:800;letter-spacing:.07em;text-transform:uppercase;padding:3px 8px;border-radius:20px;background:color-mix(in srgb,var(--solidfg) 14%,transparent)}
.opt.emp .kc{color:var(--solidfg);border-color:color-mix(in srgb,var(--solidfg) 40%,transparent);background:transparent}
.a-k .unten{display:flex;align-items:center;gap:10px;margin-top:auto}
.a-k .unten .rest{margin-left:auto;font-size:12px;color:var(--dim);display:flex;gap:12px;align-items:center}
.weg{position:absolute;top:360px;left:-118px;width:260px;height:150px;transform:rotate(-12deg);opacity:.6;padding-left:128px!important;background:var(--raised);
 border:1px solid var(--border);border-radius:20px;padding:18px 20px;box-shadow:var(--schatten)}
.weg b{font-size:17px;display:block;margin-top:6px}
.weg .ok{color:var(--ok);font-weight:800;font-size:11px;letter-spacing:.07em;text-transform:uppercase}
.toast{position:absolute;left:50%;bottom:26px;transform:translateX(-50%);display:flex;align-items:center;gap:14px;background:var(--solid);color:var(--solidfg);
 border-radius:14px;padding:0 8px 0 18px;height:48px;box-shadow:var(--schatten);font-size:13.5px;overflow:hidden;white-space:nowrap}
.toast .ok{color:var(--ok);font-weight:700}
.toast .rk{height:34px;padding:0 14px;border-radius:10px;background:color-mix(in srgb,var(--solidfg) 14%,transparent);display:flex;align-items:center;gap:8px;font-weight:700}
.toast .lauf{position:absolute;left:0;bottom:0;height:3px;width:72%;background:var(--ok)}
.schmal{width:250px;flex:none;border-left:1px solid var(--border);padding:22px 18px;display:flex;flex-direction:column;gap:10px}
.schmal .tf{display:flex;gap:10px;font-size:12.5px;color:var(--muted);align-items:flex-start}
.schmal .tf b{color:var(--fg);font-weight:600;display:block}
.schmal .tf .zt{font-size:11px;color:var(--dim);width:36px;flex:none;padding-top:1px}
.schmal .lz{display:flex;gap:8px;align-items:center;font-size:12.5px;color:var(--muted);height:24px}
.schmal .gross{font-size:30px;font-weight:700;letter-spacing:-.02em;color:var(--fg)}

/* Variante B: Tagesbilanz */
.b-wrap{flex:1;display:flex;flex-direction:column;padding:22px 26px 60px;gap:20px;min-width:0}
.b-frage{display:flex;align-items:center;gap:16px;background:var(--raised);border:1px solid color-mix(in srgb,var(--blocked) 45%,var(--border));
 border-radius:18px;padding:16px 18px 16px 22px;box-shadow:0 0 0 5px var(--blockedbg)}
.b-frage .w{flex:1;min-width:0}
.b-frage .w .o{font-size:12px;color:var(--muted);display:flex;gap:8px;align-items:center}
.b-frage .w .o b{color:var(--blocked);font-weight:800;letter-spacing:.07em;text-transform:uppercase;font-size:11px}
.b-frage .w p{font-size:18px;font-weight:600;margin-top:4px;letter-spacing:-.01em}
.b-frage .w p span{font-weight:400;color:var(--muted);font-size:14px}
.b-frage .emp .tg{font-size:10px;font-weight:800;letter-spacing:.07em;text-transform:uppercase;opacity:.6;margin-right:2px}
.b-haupt{flex:1;display:flex;gap:20px;min-height:0}
.b-links{flex:1;display:flex;flex-direction:column;min-width:0}
.b-titel{display:flex;align-items:baseline;gap:16px}
.b-titel h1{font-size:44px;letter-spacing:-.03em;line-height:1}
.b-titel .sub{font-size:15px;color:var(--muted)}
.b-titel .sub b{color:var(--fg)}
.tagband{position:relative;height:58px;margin-top:22px;border-radius:12px;background:var(--hover);border:1px solid var(--border)}
.tagband .h{position:absolute;bottom:4px;font-size:10.5px;color:var(--dim);transform:translateX(-50%)}
.tagband .pk{position:absolute;top:12px;width:14px;height:14px;border-radius:50%;background:var(--ok);transform:translateX(-50%);box-shadow:0 0 0 3px var(--bg)}
.tagband .pk.gr{width:20px;height:20px;top:9px;background:var(--fg)}
.tagband .jetzt{position:absolute;top:-6px;bottom:-6px;width:2px;background:var(--fg)}
.tagband .jetzt span{position:absolute;top:-16px;left:50%;transform:translateX(-50%);font-size:10.5px;font-weight:700;white-space:nowrap}
.tagband .bald{position:absolute;top:12px;width:14px;height:14px;border-radius:50%;border:2px dashed var(--dim);transform:translateX(-50%)}
.strom{margin-top:18px;display:flex;flex-direction:column;flex:1;min-height:0;overflow:hidden}
.erfolg{display:flex;gap:16px;padding:11px 0;border-bottom:1px solid var(--border);align-items:flex-start}
.erfolg .zt{width:44px;flex:none;font-size:12.5px;color:var(--dim);padding-top:2px;font-variant-numeric:tabular-nums}
.erfolg .hk{width:22px;height:22px;border-radius:50%;flex:none;background:color-mix(in srgb,var(--ok) 22%,transparent);color:var(--ok);display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:800}
.erfolg .hk.gr{background:var(--fg);color:var(--bg)}
.erfolg .w{flex:1;min-width:0}
.erfolg .w b{font-size:15px;font-weight:600}
.erfolg .w .pj{color:var(--dim);font-size:12.5px;margin-left:6px}
.erfolg .w div{font-size:12.5px;color:var(--muted);margin-top:2px;display:flex;gap:6px;align-items:center}
.beleg{display:inline-flex;align-items:center;gap:6px;font-size:12px;color:var(--fg);background:var(--hover);border:1px solid var(--border);border-radius:8px;padding:3px 9px;white-space:nowrap;flex:none}
.beleg .rech{width:13px;height:13px}
.b-rechts{width:400px;flex:none;display:flex;flex-direction:column;gap:14px}
.box{background:var(--hover);border:1px solid var(--border);border-radius:16px;padding:16px 18px}
.box .label{margin-bottom:10px;display:flex;justify-content:space-between}
.nx{display:flex;gap:12px;padding:8px 0;align-items:flex-start}
.nx .uz{width:58px;flex:none;font-weight:700;font-size:14px;font-variant-numeric:tabular-nums}
.nx .uz small{display:block;font-weight:400;font-size:11px;color:var(--dim)}
.nx .w{flex:1;font-size:13px;color:var(--muted)}.nx .w b{display:block;color:var(--fg);font-size:14px;font-weight:600}
.lf{display:flex;align-items:center;gap:10px;height:34px;font-size:13px}
.lf span:nth-child(2){flex:1}.lf small{color:var(--dim);font-size:11.5px}
.lf .puls{width:7px;height:7px;border-radius:50%;background:var(--ok);box-shadow:0 0 0 3px color-mix(in srgb,var(--ok) 25%,transparent)}
.ringe{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.ringe .r{display:flex;align-items:center;gap:10px;font-size:12px;color:var(--muted)}
.ringe .r b{display:block;color:var(--fg);font-size:13px;font-weight:600}

/* Variante C: Ruhige Bühne mit Eingabe */
.c-mitte{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:0 60px 90px;position:relative;
 background:radial-gradient(900px 500px at 50% 38%,color-mix(in srgb,var(--ok) 6%,var(--bg)),var(--bg) 70%)}
.c-ruhe{display:flex;flex-direction:column;align-items:center;gap:12px;transition:all .3s}
.c-ruhe .atem{width:14px;height:14px;border-radius:50%;background:var(--ok);box-shadow:0 0 0 8px color-mix(in srgb,var(--ok) 16%,transparent),0 0 0 18px color-mix(in srgb,var(--ok) 7%,transparent)}
.c-ruhe h1{font-size:64px;letter-spacing:-.04em;line-height:1;margin-top:18px}
.c-ruhe .sub{font-size:17px;color:var(--muted);display:flex;gap:12px;align-items:center}
.c-ruhe .sub b{color:var(--fg);font-weight:600}
.eingabe{width:860px;margin-top:54px;background:var(--raised);border:1px solid var(--border);border-radius:22px;box-shadow:var(--schatten);padding:22px 24px 16px}
.eingabe .feld{font-size:22px;color:var(--dim);display:flex;align-items:center;gap:12px;height:40px}
.eingabe .feld .cur{width:2px;height:26px;background:var(--fg)}
.eingabe .fz{display:flex;align-items:center;gap:8px;margin-top:14px;font-size:12px;color:var(--dim)}
.eingabe .fz .sug{height:28px;padding:0 12px;border-radius:14px;background:var(--hover);border:1px solid var(--border);display:flex;align-items:center;color:var(--muted)}
.eingabe .fz .rt{margin-left:auto;display:flex;align-items:center;gap:10px}
.mic{width:34px;height:34px;border-radius:50%;background:var(--hover);border:1px solid var(--border);display:flex;align-items:center;justify-content:center;color:var(--muted)}
.senden{width:34px;height:34px;border-radius:50%;background:var(--solid);color:var(--solidfg);display:flex;align-items:center;justify-content:center;font-weight:800}
.angelegt{margin-top:16px;display:flex;align-items:center;gap:12px;font-size:13.5px;color:var(--muted);background:var(--hover);border:1px solid var(--border);border-radius:14px;padding:10px 12px 10px 16px}
.angelegt b{color:var(--fg)}
.angelegt .hk{color:var(--ok);font-weight:800}
.angelegt .knopf{height:28px;padding:0 12px;font-size:12px}
.ticker{position:absolute;left:0;right:0;bottom:62px;display:flex;justify-content:center;gap:10px;font-size:12px;color:var(--dim)}
.ticker span{display:flex;gap:6px;align-items:center}
.ticker .ok{color:var(--ok)}
.melde{position:absolute;top:18px;right:18px;display:flex;align-items:center;gap:2px;background:var(--hover);border:1px solid var(--border);border-radius:9px;padding:2px}
.melde span{height:24px;padding:0 10px;border-radius:7px;display:flex;align-items:center;gap:6px;font-size:11.5px;color:var(--muted)}
.melde span.an{background:var(--sel);color:var(--fg);font-weight:600}
/* Zustand „es wartet etwas“ */
.c-karte-n{display:none;margin-top:16px;font-size:12.5px;color:var(--dim)}
body.karte .c-karte-n{display:block}
.c-karte{display:none}
body.karte .c-karte{display:flex}
body.karte .c-ruhe{position:absolute;top:34px;gap:8px;opacity:.8}
body.karte .c-ruhe h1{font-size:26px;margin-top:6px}
body.karte .c-ruhe .sub{font-size:13px}
body.karte .c-ruhe .atem{width:10px;height:10px}
.c-ruhe .k{display:none}body.karte .c-ruhe .r{display:none}body.karte .c-ruhe .k{display:inline}
body.karte .c-ruhe .atem{background:var(--blocked);box-shadow:0 0 0 8px var(--blockedbg)}
body.karte .eingabe{position:absolute;bottom:72px;width:700px;padding:12px 18px;margin:0;opacity:.75;box-shadow:none}
body.karte .eingabe .feld{font-size:16px;height:30px}
body.karte .eingabe .fz,body.karte .angelegt,body.karte .ticker{display:none}
body.karte .c-mitte{background:radial-gradient(900px 500px at 50% 45%,color-mix(in srgb,var(--blocked) 7%,var(--bg)),var(--bg) 70%)}
.c-karte{width:820px;flex-direction:column;gap:16px;background:var(--raised);border:1px solid color-mix(in srgb,var(--blocked) 50%,var(--border));border-radius:24px;
 box-shadow:0 0 0 6px var(--blockedbg),var(--schatten);padding:28px 34px;margin-top:40px}
.c-karte .z1{display:flex;gap:10px;align-items:center;font-size:13px;color:var(--muted)}
.c-karte .z1 b{color:var(--blocked);font-weight:800;letter-spacing:.07em;text-transform:uppercase;font-size:12px}
.c-karte .z1 .re{margin-left:auto;display:flex;gap:6px;align-items:center}
.c-karte h2{font-size:30px;letter-spacing:-.025em;line-height:1.15}
.c-karte .warum{font-size:15px;color:var(--muted);line-height:1.45}
.c-karte .kn{display:flex;gap:10px;align-items:center;margin-top:6px}
.c-karte .kn .tg{font-size:10px;font-weight:800;letter-spacing:.07em;text-transform:uppercase;opacity:.6;margin-right:2px}
"""


def mring(x, y, g=22, d=3, art=""):
    r = (g - d) / 2
    u = 2 * 3.14159 * r
    m = g / 2
    return (f'<svg class="mring {art}" width="{g}" height="{g}" viewBox="0 0 {g} {g}">'
            f'<circle class="spur" cx="{m}" cy="{m}" r="{r}" fill="none" stroke-width="{d}"/>'
            f'<circle class="wert" cx="{m}" cy="{m}" r="{r}" fill="none" stroke-width="{d}" stroke-dasharray="{u * x / y:.1f} {u:.1f}"'
            f' transform="rotate(-90 {m} {m})"/></svg>')


# Erfundene Projekte: (name, fertig, gesamt, zustand, kurz)
PROJ = [("wetter-app", 5, 8, "", "läuft"), ("shop-api", 2, 6, "du", "wartet auf dich"),
        ("notizen", 7, 7, "", "fertig heute"), ("fotobuch", 4, 8, "steht", "steht seit 2 Std.")]
RECH = [("imac", "iMac", "2"), ("server", "Server", "1"), ("mbp", "MacBook Pro", "1")]


def seite(titel, rumpf):
    html = bau.seite(titel, rumpf)
    html = html.replace("</style>", CSS2 + "</style>", 1)
    return html.replace("document.body.classList.add('hell')</script>",
                        "document.body.classList.add('hell');if(location.search.includes('karte'))document.body.classList.add('karte')</script>", 1)


def rand_links():
    pz = "".join(
        f'<div class="pz {z}">{mring(x, y, 22, 3, z)}<b>{n}</b>'
        + (f'<small class="{"ab" if z == "du" else "st" if z == "steht" else ""}">{x}/{y}</small>') + '</div>'
        for n, x, y, z, _ in PROJ)
    rz = "".join(f'<div class="rz">{ICON[r]}<span>{nm}</span><small class="dim">{c}</small></div>' for r, nm, c in RECH)
    return (f'<div class="rand"><div class="label" style="margin:0 6px 8px">Projekte</div>{pz}'
            f'<div class="sep"></div><div class="label" style="margin:0 6px 6px">Rechner</div>{rz}'
            '<div style="margin-top:auto;font-size:11.5px;color:var(--dim);padding:0 6px;line-height:1.5">Klick auf ein Projekt zeigt seine Sitzungen; '
            'eine Sitzung öffnet sich groß.</div></div>')


def fuss(extra=""):
    pz = "".join(f'<span class="pz">{mring(x, y, 18, 2.5, z)}<b>{n}</b>'
                 + (f'<span class="{"ab" if z == "du" else "st"}">{k}</span>' if z else f'<span>{x}/{y}</span>') + '</span>'
                 for n, x, y, z, k in PROJ)
    rz = "".join(f'<span class="rz">{ICON[r]} {nm} {c}</span>' for r, nm, c in RECH)
    return f'<div class="fuss">{pz}<span style="flex:1"></span>{rz}{extra}</div>'


LEITSTAND = '<span class="muted" style="font-weight:600">Leitstand</span>'


# ---------- Variante A ----------
def variante_a():
    def opt(text, sub, kc, emp=False):
        tag = '<span class="tag">Empfehlung</span>' if emp else ""
        return (f'<div class="opt {"emp" if emp else ""}"><span class="nr"></span><b>{text}</b>{tag}<small>{sub}</small>'
                f'<span class="kc">{kc}</span></div>')
    vorn = ('<div class="a-k vorn"><div class="z1"><span class="art">Rückfrage</span>·<span>shop-api · Bezahlen</span>'
            '<span class="re">' + ICON["imac"] + ' iMac · seit 3 Min.</span></div>'
            '<h2>Sollen Gutscheine auch auf reduzierte Ware gelten?</h2>'
            '<div class="warum"><b>Warum jetzt:</b> Claude baut gerade die Kasse für #120 Gutscheine. Ohne Antwort bleibt das Thema heute Abend stehen; '
            'alles andere läuft weiter.</div>'
            '<div class="opts">' + opt("Nein, nur auf volle Preise", "üblich im Handel, schützt den Gewinn", "⏎", True)
            + opt("Ja, auf alles", "einfacher zu erklären", "2") + opt("Nur bis 20 % Rabatt", "Mittelweg", "3") + '</div>'
            '<div class="unten"><span class="knopf">Anders … <span class="kc">A</span></span>'
            '<span class="knopf leer">Sitzung öffnen ↗ <span class="kc">O</span></span>'
            '<span class="rest">Später <span class="kc">→</span></span></div></div>')
    stapel = ('<div class="a-stapel">'
              '<div class="a-k h2"><div class="peek">' + '<i class="pkt p-r"></i> #31 Druckvorschau · steht seit 2 Std. · Weg wählen</div></div>'
              '<div class="a-k h1"><div class="peek">Freigabe · #47 Regenwarnung · wetter-app</div></div>'
              + vorn + '</div>')
    weg = ('<div class="weg"><span class="ok">✓ Frei&shy;gegeben</span><b>#44</b>'
           '<span class="muted" style="font-size:12px">Regenkarte</span></div>')
    toast = ('<div class="toast"><span class="ok">✓</span><span>#44 Regenkarte freigegeben · Claude baut auf dem iMac</span>'
             '<span class="rk">Rückgängig · 8 s <span class="kc" style="color:inherit;border-color:currentColor;background:transparent">⌫</span></span>'
             '<i class="lauf"></i></div>')
    kopf_a = ('<div class="a-kopf"><h1>Deine Entscheidungen</h1><span class="noch"><b>noch 3 heute</b> · etwa 1 Minute</span>'
              '<span class="rt"><span class="kc">⏎</span> Empfehlung <span class="kc">2</span><span class="kc">3</span> andere '
              '<span class="kc">⌫</span> rückgängig</span></div>')
    mitte = '<div class="a-mitte">' + weg + kopf_a + stapel + toast + '</div>'
    schmal = ('<div class="schmal"><div class="label">Heute fertig</div><div class="gross">9</div>'
              '<div class="tf"><span class="zt">21:12</span><div><b>notizen ausgeliefert 4.80</b>eingeschaltet auf MacBook Pro</div></div>'
              '<div class="tf"><span class="zt">20:40</span><div><b>#46 Windpfeile analysiert</b>wetter-app</div></div>'
              '<div class="tf"><span class="zt">19:55</span><div><b>#115 Kartenzahlung</b>shop-api · ausgeliefert</div></div>'
              '<div class="dim" style="font-size:11.5px">+ 6 weitere</div>'
              '<div class="sep" style="height:1px;background:var(--border);margin:10px 0"></div>'
              '<div class="label">Läuft von selbst</div>'
              '<div class="lz">' + SPIN + ' #46 Windpfeile · Bau</div>'
              '<div class="lz">' + SPIN + ' #118 Rechnung als PDF</div>'
              '<div class="lz">' + SPIN + ' #44 Regenkarte · Bau</div></div>')
    return seite("Variante A · Entscheidungsstapel", kopf(LEITSTAND) + '<div class="stage">' + rand_links() + mitte + schmal + '</div>')


# ---------- Variante B ----------
def variante_b():
    frage = ('<div class="b-frage"><div class="w"><div class="o"><b>Wartet auf dich</b><span>shop-api · #120 Gutscheine · seit 3 Min. · danach noch 1</span></div>'
             '<p>Gutscheine auch auf reduzierte Ware? <span>Claude baut gerade die Kasse.</span></p></div>'
             '<span class="knopf prim gross emp"><span class="tg">Empfehlung</span> Nein, nur volle Preise <span class="kc">⏎</span></span>'
             '<span class="knopf gross">Ja, auf alles</span><span class="knopf leer gross">Anders …</span><span class="knopf leer gross">↗</span></div>')

    def x(stunde):  # 8 bis 23 Uhr auf 0..100 %
        return f"{(stunde - 8) / 15 * 100:.1f}%"
    band = '<div class="tagband">'
    for h in (8, 10, 12, 14, 16, 18, 20, 22):
        band += f'<span class="h" style="left:{x(h)}">{h}</span>'
    for h, gr in ((9.3, 0), (10.1, 0), (11.6, 1), (13.4, 0), (15.2, 0), (16.8, 0), (19.9, 1), (20.66, 0), (21.2, 1)):
        band += f'<i class="pk {"gr" if gr else ""}" style="left:{x(h)}"></i>'
    for h in (21.85, 22.5):
        band += f'<i class="bald" style="left:{x(h)}"></i>'
    band += f'<i class="jetzt" style="left:{x(21.5)}"><span>jetzt 21:30</span></i></div>'

    def erfolg(zt, titel, proj, was, beleg, gr=False):
        return (f'<div class="erfolg"><span class="zt">{zt}</span><span class="hk {"gr" if gr else ""}">✓</span>'
                f'<div class="w"><b>{titel}</b><span class="pj">{proj}</span><div>{was}</div></div>{beleg}</div>')
    strom = ('<div class="strom">'
             + erfolg("21:12", "Export als PDF und Markdown", "notizen", "Epic „Teilen“ abgeschlossen, 7 von 7",
                      '<span class="beleg">' + ICON["mbp"] + ' ausgeliefert 4.80 · eingeschaltet auf MacBook Pro</span>', True)
             + erfolg("20:40", "#46 Windpfeile: Analyse fertig", "wetter-app", "Weg festgelegt, Bau hat begonnen",
                      '<span class="beleg">Plan im Ticket</span>')
             + erfolg("19:55", "#115 Kartenzahlung", "shop-api", "Kunden können mit Karte zahlen",
                      '<span class="beleg">' + ICON["server"] + ' live auf dem Server</span>', True)
             + erfolg("16:48", "#8 Teilen per Link", "notizen", "Link öffnet die Notiz auch ohne App",
                      '<span class="beleg">ausgeliefert 4.79</span>')
             + erfolg("15:12", "#29 Seitenränder", "fotobuch", "Druckränder stimmen jetzt mit der Druckerei überein",
                      '<span class="beleg">22 Prüfungen grün</span>')
             + erfolg("13:20", "#7 Teilen-Knopf", "notizen", "Knopf sitzt jetzt oben rechts, wie gewünscht",
                      '<span class="beleg">ausgeliefert 4.78</span>')
             + erfolg("11:35", "#113 Warenkorb merkt sich Inhalt", "shop-api", "Nichts geht mehr verloren, wenn man die Seite schließt",
                      '<span class="beleg">' + ICON["server"] + ' live auf dem Server</span>', True)
             + '<div class="dim" style="font-size:12.5px;padding-top:10px">+ 2 weitere heute früher</div></div>')
    links = ('<div class="b-links"><div class="b-titel"><h1>Heute geschafft: 9</h1>'
             '<span class="sub"><b>3 ausgeliefert</b> · gestern 6 · diese Woche 31</span>'
             '<span class="sub" style="margin-left:auto;font-size:12px;display:flex;gap:12px;align-items:center">'
             '<span><i class="pkt p-ok"></i> fertig</span><span><i class="pkt" style="background:var(--fg)"></i> ausgeliefert</span>'
             '<span><i class="pkt p-r"></i> erwartet</span></span></div>' + band + strom + '</div>')

    def nx(uz, sub, titel, was):
        return f'<div class="nx"><span class="uz">{uz}<small>{sub}</small></span><div class="w"><b>{titel}</b>{was}</div></div>'
    rechts = ('<div class="b-rechts"><div class="box"><div class="label"><span>Kommt als Nächstes</span><span>geschätzt</span></div>'
              + nx("21:50", "in 20 Min.", "#118 Rechnung als PDF fertig", "shop-api · wird auf dem Server eingeschaltet")
              + nx("22:30", "etwa", "Nächste Rückfrage an dich", "wetter-app · #47 Regenwarnung freigeben")
              + nx("morgen", "vormittags", "Epic „Regenradar“ 7 von 8", "wetter-app · wenn #46 heute Nacht durchläuft")
              + '</div><div class="box"><div class="label"><span>Arbeitet gerade</span><span>3</span></div>'
              '<div class="lf"><i class="puls"></i><span>#46 Windpfeile · Bau</span><small>vor 1 Min. aktiv</small></div>'
              '<div class="lf"><i class="puls"></i><span>#118 Rechnung als PDF</span><small>vor 2 Min. aktiv</small></div>'
              '<div class="lf"><i class="pkt" style="background:var(--working)"></i><span>#31 Druckvorschau</span><small class="st">steht seit 2 Std.</small></div>'
              '</div><div class="box"><div class="label"><span>Projekte</span></div><div class="ringe">'
              + "".join(f'<div class="r">{mring(fx, fy, 30, 3.5, z)}<div><b>{n}</b>'
                        f'<span class="{"ab" if z == "du" else "st" if z == "steht" else ""}">{fx}/{fy} · {k}</span></div></div>'
                        for n, fx, fy, z, k in PROJ)
              + '</div></div></div>')
    rz = "".join(f'<span class="rz">{ICON[r]} {nm} {c}</span>' for r, nm, c in RECH)
    fz = (f'<div class="fuss"><span><i class="pkt p-ok"></i> Alle Rechner erreichbar</span>{rz}<span style="flex:1"></span>'
          '<span>Meldungen aufs iPhone: nur Entscheidungen</span></div>')
    rumpf = '<div class="stage"><div class="b-wrap">' + frage + '<div class="b-haupt">' + links + rechts + '</div></div>' + fz + '</div>'
    return seite("Variante B · Tagesbilanz", kopf(LEITSTAND) + rumpf)


# ---------- Variante C ----------
def variante_c():
    ruhe = ('<div class="c-ruhe"><i class="atem"></i><h1><span class="r">Alles läuft.</span><span class="k">Eine Antwort fehlt, sonst läuft alles.</span></h1>'
            '<div class="sub"><span><b>9</b> heute fertig</span>·<span>' + SPIN + ' 3 arbeiten von selbst</span>·'
            '<span>nächste Rückfrage etwa <b>22 Uhr</b></span></div></div>')
    karte = ('<div class="c-karte"><div class="z1"><b>Rückfrage</b>·<span>shop-api · #120 Gutscheine</span>'
             '<span class="re">' + ICON["imac"] + ' iMac · gerade eben</span></div>'
             '<h2>Sollen Gutscheine auch auf reduzierte Ware gelten?</h2>'
             '<div class="warum">Claude baut die Kasse und braucht diese eine Antwort, sonst bleibt #120 heute Abend stehen. '
             'Empfohlen: nur auf volle Preise, so ist es im Handel üblich und schützt den Gewinn.</div>'
             '<div class="kn"><span class="knopf prim gross"><span class="tg">Empfehlung</span> Nein, nur volle Preise <span class="kc">⏎</span></span>'
             '<span class="knopf gross">Ja, auf alles</span><span class="knopf leer gross">Anders …</span>'
             '<span class="knopf leer gross" style="margin-left:auto">Sitzung öffnen ↗</span></div></div>')
    eingabe = ('<div class="eingabe"><div class="feld"><i class="cur"></i>Was soll als Nächstes passieren?</div>'
               '<div class="fz"><span>Zum Beispiel</span><span class="sug">notizen soll offline gehen</span>'
               '<span class="sug">Rechnungen auch auf Englisch</span><span class="sug">fotobuch: warum steht es?</span>'
               '<span class="rt"><span class="mic">●</span><span class="senden">↑</span></span></div></div>')
    angelegt = ('<div class="angelegt"><span class="hk">✓</span><span><b>Angelegt: #123 Offline-Modus</b> · notizen · '
                'startet auf dem iMac, erste Rückfrage etwa morgen 10 Uhr</span><span class="knopf leer">Rückgängig · 6 s</span>'
                '<span class="knopf">Ansehen</span></div>')
    ticker = ('<div class="ticker"><span class="ok">✓</span><span>21:12 notizen 4.80 eingeschaltet auf MacBook Pro</span>·'
              '<span>20:40 #46 Windpfeile analysiert</span>·<span>19:55 #115 Kartenzahlung live</span>·<span>+ 6 heute</span></div>')
    melde = ('<span class="melde"><span>Meldungen</span><span>Still</span><span class="an">iPhone: nur Entscheidungen</span><span>Alles</span></span>')
    danach = '<div class="c-karte-n">Danach wartet nichts weiter. Neues einwerfen geht unten jederzeit.</div>'
    mitte = '<div class="c-mitte">' + melde + ruhe + karte + danach + eingabe + angelegt + ticker + '</div>'
    return seite("Variante C · Ruhige Bühne mit Eingabe", kopf(LEITSTAND) + '<div class="stage">' + mitte + fuss() + '</div>')


SEITEN = {"variante-a-stapel": variante_a, "variante-b-bilanz": variante_b, "variante-c-eingabe": variante_c}

if __name__ == "__main__":
    for name, bauf in SEITEN.items():
        (HIER / f"{name}.html").write_text(bauf(), encoding="utf-8")
    alle = list(bau.SEITEN) + list(SEITEN)
    links = "".join(f'<li><a href="{n}.html">{n}</a> · <a href="{n}.html?hell">hell</a></li>' for n in alle)
    links += '<li><a href="variante-c-eingabe.html?karte">variante-c-eingabe mit Entscheidung</a></li>'
    (HIER / "index.html").write_text('<!DOCTYPE html><html lang="de"><meta charset="utf-8"><title>Leitstand #1229</title>'
                                     f'<body style="font:15px -apple-system;padding:30px"><h1>Leitstand: Entwürfe (#1229)</h1><ul>{links}</ul></body></html>',
                                     encoding="utf-8")
