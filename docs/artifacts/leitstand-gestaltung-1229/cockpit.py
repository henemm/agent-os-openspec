"""Zwei Ansichten des Leitstands (#1229, PO-Wahl vom 18.12.2026): Entscheidungsstapel (A) und Cockpit.

Baut auf bau.py und varianten.py auf, alle Daten erfunden. Aufruf: python3 cockpit.py
?hell hell; Cockpit: ?detail (Projekt aufgeschlagen) oder ?neben (Stapel daneben).
"""
import varianten as v
from bau import ICON, SPIN, kopf

v.PROJ = [("wetter-app", 5, 8, "du", ""), ("shop-api", 2, 6, "du", ""), ("fotobuch", 4, 8, "steht", ""),
          ("vokabeln", 3, 9, "", ""), ("notizen", 7, 7, "", ""), ("rezepte", 0, 4, "", "")]
v.RECH = [("imac", "iMac", "2"), ("server", "Server", "1"), ("mbp", "MacBook Pro", "1")]

CSS3 = r"""
.um{display:flex;gap:2px;background:var(--hover);border:1px solid var(--border);border-radius:9px;padding:2px}
.um span{height:24px;padding:0 10px;border-radius:7px;display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--muted);font-weight:600}
.um span.an{background:var(--sel);color:var(--fg)}.um small{font-size:11px;color:var(--dim);font-weight:400}
.um em{font-style:normal;background:var(--blocked);color:#fff;border-radius:9px;font-size:11px;padding:0 6px;line-height:17px}
.etikett{display:none}
.ck{flex:1;min-width:0;display:flex;flex-direction:column;padding:20px 22px 0}
.zahlen{display:flex;gap:10px}
.zahlen>div{flex:1;background:var(--hover);border:1px solid var(--border);border-radius:14px;padding:12px 16px;display:flex;align-items:center;gap:12px;white-space:nowrap}
.zahlen b{font-size:30px;letter-spacing:-.03em;line-height:1}.zahlen span{font-size:13px;font-weight:600;line-height:1.3}
.zahlen small{display:block;font-size:11.5px;color:var(--muted);font-weight:400}
.zahlen .du{background:var(--blockedbg);border-color:color-mix(in srgb,var(--blocked) 45%,transparent)}.zahlen .du b{color:var(--blocked)}
.zahlen .steht b{color:var(--working)}
.mx{flex:1;display:flex;flex-direction:column;margin-top:14px;min-height:0}
.rw{display:grid;grid-template-columns:200px 250px 310px 280px 200px 1fr;gap:20px;align-items:center;flex:1;border-top:1px solid var(--border);padding:0 12px;min-height:0}
.rw>div{min-width:0}
.rw.hd{flex:none;height:30px;border:0}
.rw.wahl{background:var(--sel);border-radius:12px;border-color:transparent}
.pn{display:flex;align-items:center;gap:12px}.pn b{font-size:16px;letter-spacing:-.01em;display:block}.pn small,.kl{font-size:12px;color:var(--muted)}
.pn .kc{margin-left:auto}
.ep b{font-size:13px;font-weight:600;display:flex;justify-content:space-between}.ep b small{font-weight:400;color:var(--muted);font-size:12px}
.sg{display:flex;gap:3px;margin-top:8px}.sg i{flex:1;height:8px;border-radius:3px;background:var(--sel)}
.sg i.v{background:var(--ok)}.sg i.d{background:var(--blocked)}.sg i.l{background:var(--working)}.sg i.s{background:transparent;border:1.5px dashed var(--working)}
.fr{display:flex;align-items:center;gap:10px;border-radius:11px;padding:9px 10px 9px 12px;background:var(--blockedbg)}
.fr.steht{background:var(--workingbg)}.fr .w{flex:1;min-width:0}.fr b{display:block;font-size:13px;line-height:1.25}.fr small{font-size:11.5px;color:var(--muted)}
.fr .knopf{height:28px;padding:0 12px;font-size:12px}
.li{display:flex;align-items:center;gap:8px;height:25px;font-size:13px;white-space:nowrap}.li .n{flex:1;overflow:hidden;text-overflow:ellipsis}
.li small{color:var(--muted);font-size:11.5px}.li .rech{width:14px;height:14px}
.ft b{font-size:20px;letter-spacing:-.02em;margin-right:6px}.ft small{font-size:12px;color:var(--muted);display:block;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.nx2{font-size:13px;line-height:1.35}.nx2 small{display:block;color:var(--muted);font-size:12px}
.leer2{color:var(--dim);font-size:13px}
.fb{height:46px;flex:none;border-top:1px solid var(--border);display:flex;align-items:center;gap:20px;font-size:12px;color:var(--muted);white-space:nowrap;padding:0 12px;overflow:hidden}
.fb span{display:flex;align-items:center;gap:6px}.fb .re{margin-left:auto;gap:16px}
/* Schublade rechts: Projekt-Details oder Entscheidungsstapel */
.sl{display:none;width:470px;flex:none;border-left:1px solid var(--border);background:var(--raised);padding:22px 24px;flex-direction:column;gap:14px}
body.detail .sl.de,body.neben .sl.ne{display:flex}
body.detail .rw,body.neben .rw{grid-template-columns:185px 1fr 290px 240px;gap:16px}
body.detail .weit,body.neben .weit{display:none}
body.detail .zahlen>div,body.neben .zahlen>div{padding:12px}body.detail .zahlen small,body.neben .zahlen small{display:none}
body:not(.detail):not(.neben) .rw.wahl{background:none;border-radius:0;border-color:var(--border)}
body.neben .um .c{background:none;color:var(--muted)}body.neben .um .b{background:var(--sel);color:var(--fg)}
body.neben .pn .kc,body.neben .ziff{display:none!important}
.sl h2{font-size:24px;letter-spacing:-.02em;line-height:1.15}
.sl .oben{display:flex;align-items:center;gap:12px}.sl .oben .kc{margin-left:auto}
.sl .fr{padding:12px 12px 12px 14px}.sl .fr b{font-size:14px}
.sl .label{margin-top:6px}
.sl .li{height:32px;border-bottom:1px solid var(--border)}
.sl .li .zt{width:38px;color:var(--dim);font-size:12px}
.bl{background:var(--bg);border:1px solid var(--border);border-radius:11px;padding:10px 12px;font:11.5px/1.6 "SF Mono",Menlo,monospace;color:var(--muted)}
.sl .un{margin-top:auto;display:flex;gap:8px}
.sl .opt{height:auto;min-height:56px;padding:9px 14px;font-size:14px;gap:12px}.sl .opt small{display:block;margin:1px 0 0}
.sl .warum{font-size:14px;color:var(--muted);line-height:1.45}
.sl .dn{display:flex;align-items:center;gap:10px;border:1px solid var(--border);border-radius:12px;padding:10px 14px;font-size:13px}.sl .dn small{margin-left:auto;color:var(--muted)}
"""


def umschalter(aktiv):
    def r(k, t, taste, zahl=""):
        return f'<span class="{k} {"an" if k == aktiv else ""}">{t}{zahl}<small>{taste}</small></span>'
    return ('<div class="um">' + r("a", "Entscheidungen", "⌘1", "<em>3</em>") + r("c", "Cockpit", "⌘2")
            + r("b", "Beide", "⌘3") + '</div>')


def fertig(html):
    html = html.replace("</style>", CSS3 + "</style>", 1)
    return html.replace("<div class=\"fenster\">", "<script>for(const k of ['detail','neben'])if(location.search.includes(k))"
                        "document.body.classList.add(k)</script><div class=\"fenster\">", 1)


def stapel():
    html = v.variante_a().replace(v.LEITSTAND, umschalter("a"), 1)
    for alt, neu in [("#46 Windpfeile analysiert", "#45 Luftdruck eingeschaltet"),
                     ("#118 Rechnung als PDF</div>", "#118 Rechnung als PDF · Prüfung</div>"),
                     ("#44 Regenkarte · Bau</div></div>", "#44 Regenkarte · Bau</div><div class=\"lz\">" + SPIN + " #12 Aussprache · Analyse</div></div>"),
                     ("Klick auf ein Projekt zeigt seine Sitzungen; eine Sitzung öffnet sich groß.", "Klick auf ein Projekt schlägt es im Cockpit auf.")]:
        assert alt in html, alt
        html = html.replace(alt, neu, 1)
    return fertig(html)


def li(name, phase, rechner):
    return f'<div class="li">{SPIN}<span class="n">{name}</span><small>{phase}</small>{ICON[rechner]}</div>'


def frage(text, sub, knopf, art=""):
    return f'<div class="fr {art}"><div class="w"><b>{text}</b><small>{sub}</small></div><span class="knopf prim">{knopf}</span></div>'


NIX = '<span class="leer2">–</span>'
# Projekt: Zustand, Vorhaben, Strecke (v fertig, l läuft, d wartet auf dich, s steht, o offen), Frage, läuft, fertig heute, als Nächstes
ZEILEN = {
    "wetter-app": ("wartet auf dich", "Warnungen", "vvvvvlld", frage("Regenwarnung so bauen?", "#47 · Freigabe · seit 12 Min.", "Ansehen"),
                   li("#46 Windpfeile", "Bau", "imac") + li("#44 Regenkarte", "Bau", "imac"), ("2", "#45 Luftdruck · 20:40"), ("#48 Sturmstufen", "nach #46")),
    "shop-api": ("wartet auf dich", "Bezahlen", "vvdloo", frage("Gutscheine auf reduzierte Ware?", "#120 · Rückfrage · seit 3 Min.", "Antworten"),
                 li("#118 Rechnung als PDF", "Prüfung", "server"), ("3", "#115 Kartenzahlung · 19:55"), ("#121 Rückerstattung", "nach #120")),
    "fotobuch": ("steht seit 2 Std.", "Druck", "vvvvsooo", frage("Welcher Weg für die Vorschau?", "#31 · steht seit 2 Std.", "Wählen", "steht"),
                 NIX, ("0", "zuletzt gestern"), ("#32 Papierwahl", "nach #31")),
    "vokabeln": ("läuft", "Hören", "vvvlooooo", NIX, li("#12 Aussprache", "Analyse", "mbp"), ("1", "#11 Lautschrift · 17:30"), ("#13 Hörtest", "nach #12")),
    "notizen": ("alles fertig", "Suche", "vvvvvvv", NIX, NIX, ("3", "Version 4.80 · 21:12"), ("Kein Vorhaben offen", "")),
    "rezepte": ("geplant", "Einkaufsliste", "oooo", NIX, NIX, ("0", "noch nichts"), ("#1 Zutaten sammeln", "startet, sobald Platz ist")),
}


def zeile(nr, name, x, y, art):
    zust, ep, st, fr, lauf, ft, nx = ZEILEN[name]
    assert len(st) == y and st.count("v") == x, name
    far = {"du": "ab", "steht": "st"}.get(art, "")
    seg = "".join(f'<i class="{c}"></i>' for c in st)
    return (f'<div class="rw {"wahl" if name == "shop-api" else ""}"><div class="pn"><div><b>{name}</b><small class="{far}">{zust}</small></div><span class="kc">{nr}</span></div>'
            f'<div class="ep"><b>{ep}<small>{x} von {y}</small></b><div class="sg">{seg}</div></div><div>{fr}</div><div>{lauf}</div>'
            f'<div class="ft weit"><b>{ft[0]}</b><small>{ft[1]}</small></div><div class="nx2 weit">{nx[0]}<small>{nx[1]}</small></div></div>')


def cockpit():
    zahlen = ('<div class="zahlen"><div class="du"><b>3</b><span>brauchen dich<small>älteste seit 2 Std.</small></span></div>'
              '<div class="steht"><b>1</b><span>davon steht<small>fotobuch, 2 Std.</small></span></div>'
              '<div><b>4</b><span>laufen<small>in 3 Projekten</small></span></div>'
              '<div><b>9</b><span>heute fertig<small>in 4 Projekten</small></span></div>'
              '<div><b>21</b><span>von 42<small>Schritten geschafft</small></span></div></div>')
    kopfz = ('<div class="rw hd"><div class="label">Projekt</div><div class="label">Vorhaben</div><div class="label">Braucht dich</div>'
             '<div class="label">Läuft gerade</div><div class="label weit">Heute fertig</div><div class="label weit">Als Nächstes</div></div>')
    zeilen = "".join(zeile(i, n, x, y, z) for i, (n, x, y, z, _) in enumerate(v.PROJ, 1))
    rech = "".join(f'<span>{ICON[r]} {n} {c}</span>' for r, n, c in v.RECH)
    fb = ('<div class="fb"><span class="ziff"><span class="kc">1</span>–<span class="kc">6</span> Projekt aufschlagen</span>'
          '<span class="ziff"><span class="kc">⏎</span> Sitzung öffnen</span><span class="weit"><span class="kc">esc</span> zurück</span><span class="re">' + rech + '</span></div>')
    detail = ('<div class="sl de"><div class="oben"><div><h2>shop-api</h2><span class="kl">Bezahlen · 2 von 6 Schritten</span></div><span class="kc">esc</span></div>'
              + frage("Gutscheine auf reduzierte Ware?", "Empfehlung: nein, nur auf volle Preise", "Antworten")
              + '<div class="label">Sitzungen</div><div><div class="li"><i class="pkt p-du"></i><span class="n">#120 Gutscheine</span><small>wartet · iMac</small><span class="knopf leer" style="padding:0 4px">Öffnen ↗</span></div>'
              '<div class="li">' + SPIN + '<span class="n">#118 Rechnung als PDF</span><small>Prüfung · Server</small><span class="knopf leer" style="padding:0 4px">Öffnen ↗</span></div></div>'
              '<div class="bl">#118, gerade eben<br>Rechnung mit 3 Posten erzeugt<br>Prüfe Umlaute und Seitenumbruch …</div>'
              '<div class="label">Alle Schritte</div><div>'
              + "".join(f'<div class="li">{p}<span class="n">{n}</span><small>{s}</small></div>' for p, n, s in [
                  ('<i class="pkt p-ok"></i>', "#115 Kartenzahlung", "fertig 19:55"), ('<i class="pkt p-ok"></i>', "#116 Warenkorb", "fertig 16:10"),
                  ('<i class="pkt p-du"></i>', "#120 Gutscheine", "wartet auf dich"), (SPIN, "#118 Rechnung als PDF", "Prüfung"),
                  ('<i class="pkt p-r"></i>', "#121 Rückerstattung", "nach #120"), ('<i class="pkt p-r"></i>', "#122 Mahnungen", "offen")])
              + '</div><div class="un"><span class="knopf">Neue Aufgabe</span><span class="knopf leer">Verlauf heute</span></div></div>')

    def opt(t, s, k, emp=False):
        return f'<div class="opt {"emp" if emp else ""}"><span class="nr"></span><div><b>{t}</b><small>{s}</small></div><span class="kc">{k}</span></div>'
    neben = ('<div class="sl ne"><div class="oben"><b style="font-size:16px">Deine Entscheidungen</b><span class="kl" style="margin-left:auto">1 von 3</span></div>'
             '<div class="kl" style="margin-top:14px">Rückfrage · shop-api · #120 · seit 3 Min.</div>'
             '<h2>Sollen Gutscheine auch auf reduzierte Ware gelten?</h2>'
             '<div class="warum">Claude baut gerade die Kasse. Ohne Antwort bleibt das Thema heute Abend stehen.</div><div class="opts">'
             + opt("Nein, nur auf volle Preise", "Empfehlung: üblich im Handel, schützt den Gewinn", "⏎", True) + opt("Ja, auf alles", "einfacher zu erklären", "2")
             + opt("Nur bis 20 % Rabatt", "Mittelweg", "3") + '</div><div style="display:flex;gap:8px"><span class="knopf">Anders …</span>'
             '<span class="knopf leer">Sitzung öffnen ↗</span><span class="knopf leer" style="margin-left:auto">Später</span></div>'
             '<div class="label" style="margin-top:auto">Danach</div><div class="dn">Regenwarnung so bauen?<small>wetter-app</small></div>'
             '<div class="dn">Welcher Weg für die Vorschau?<small>fotobuch</small></div></div>')
    return fertig(v.seite("Cockpit", kopf(umschalter("c")) + '<div class="stage"><div class="ck">' + zahlen + '<div class="mx">' + kopfz + zeilen + '</div>' + fb
                          + '</div>' + detail + neben + '</div>'))


if __name__ == "__main__":
    for name, f in {"ansicht-1-stapel": stapel, "ansicht-2-cockpit": cockpit}.items():
        (v.HIER / f"{name}.html").write_text(f(), encoding="utf-8")
