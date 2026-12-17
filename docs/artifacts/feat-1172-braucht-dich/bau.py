"""Baut die Vorschau (hell/dunkel) zu #1172 auf Basis von #1117. Alle Sitzungen, Projekte und Fragen erfunden."""
import pathlib

ORT = pathlib.Path(__file__).parent
exec((ORT.parent / "feat-1117-herdr-app-seitenleiste/bau.py").read_text(encoding="utf-8")
     .split("\nfor name, farben in")[0].replace("HIER = ", "_ALT = "))

# (Zustandswort, Frage, Herkunft, hält auf, Zeit)
EINTRAEGE = [
    ("Freigabe", "Anforderungen für „Bon teilen“ freigeben?", "kassenbuch #214 · iMac", "hält 3 auf", "12m"),
    ("Auswahl", "Woher kommen die Wetterkarten?", "wetterfrosch #58 und #61 · MacBook, Server", "hält 2 auf", "26m"),
    ("Ausnahme", "Einmalig am Prüfschritt vorbei?", "gartenplan #88 · Server", "hält 1 auf", "41m"),
    ("Gerätetest", "Darf der Wecker jetzt auf deinem iPhone geprüft werden?", "wecker #140 · iMac", "", "1h"),
    ("Frage", "Wie soll der neue Export heißen?", "kassenbuch #221 · MacBook", "", "18m"),
    ("Erlaubnis", "Darf die Sitzung alte Testbilder löschen?", "wetterfrosch #73 · Server · alte App", "", "7m"),
    ("Freigabe", "Anforderungen für „Beetplan drucken“ freigeben?", "gartenplan #91 · Server · alte App", "", "3h"),
]


def knopf(text, art=""):
    return f'<span class="kn {art}">{text}</span>'


def eintrag(i, offen=False, wahl=False):
    art, frage, woher, haelt, zeit = EINTRAEGE[i]
    h = f'<span class="ha">{haelt}</span>' if haelt else ""
    auf = ""
    if offen:
        auf = ('<div class="zs">Bons lassen sich als Bild verschicken. Beträge bleiben sichtbar, Notizen nicht. Umfang: klein.</div>'
               '<div class="kr">' + knopf("Freigeben", "haupt") + knopf("Andere Antwort …") + knopf("Öffnen") + '</div>'
               '<div class="hin">Sendet „approved“ an diese Sitzung</div>')
    return (f'<div class="e {"offen" if offen else ""} {"wahl" if wahl else ""}"><div class="e1"><b>{art}</b>{h}<span class="dim k">{zeit}</span></div>'
            f'<div class="fr">{frage}</div><div class="wo">{woher}</div>{auf}</div>')


WEG = '<div class="weg"><span>5 ausgeblendet: 2 pausiert, 2 fertig, 1 läuft noch</span><span class="k">›</span></div>'


def liste(offen=-1, wahl=-1):
    return ('<div class="lh"><b>Braucht dich</b> <span class="zahl">7</span><span class="dim k">alle Rechner</span></div>'
            + "".join(eintrag(i, i == offen, i == wahl) for i in range(7)) + WEG)


def asks_heute():
    def a(name, raum, art, farbe, frage, optionen, zeit):
        o = "".join(f'<div class="op"><i>{n}</i>{t}</div>' for n, t in enumerate(optionen, 1))
        return (f'<div class="as"><div class="e1">{CLAUDE}<b>{name}</b><span class="dim">· {raum}</span><span class="dim k">{zeit}</span></div>'
                f'<span class="chip" style="background:{farbe}">{art}</span><div class="fr">{frage}</div>{o}'
                f'<div class="kr">{knopf("Other answer")}{knopf("Open terminal")}{knopf("Dismiss")}</div></div>')
    return ('<div class="lh"><b>Asks</b><span class="dim k">All spaces</span></div><div class="dim kl">2 waiting · 1 answered today</div>'
            + a("#58 Regenkarte", "wetterfrosch", "DECISION", "var(--done)", "Woher kommen die Wetterkarten?", ["Wetterdienst", "Freie Karten"], "26m")
            + a("#61 Windpfeile", "wetterfrosch", "DECISION", "var(--done)", "Woher kommen die Wetterkarten?", ["Wetterdienst", "Freie Karten"], "9m")
            + '<div class="luecke">Fehlt hier: sechs weitere offene Punkte. Vier warten auf ein Wort oder eine freie Antwort, zwei stehen nur in der alten App.</div>')


def agents():
    return ('<div class="h">Agents 6<span>◷</span></div>'
            + kopf("Needs you", 2, "var(--blocked)") + alt("#58 Regenkarte", "Karte…", "26m", NEEDS) + alt("#61 Windpfeile", "Pfeile…", "9m", NEEDS)
            + kopf("Done", 2, "var(--done)") + alt("#214 Bon teilen", "Bon al…", "12m", PUNKT, 1) + alt("#221 Export als…", "PDF-…", "18m", PUNKT)
            + '<div class="g">Idle <span class="dim">2</span><span class="k dim">›</span></div>')


def karten():
    """Vorhandene Ticket-Spalte, bleibt unverändert unter der Liste."""
    return ('<div class="ka">' + kopf("Du bist dran", 4, "var(--blocked)")
            + karte(214, "Bon teilen", "kassenbuch", "<b>Freigabe</b> · Spezifikation 3/8", "12m", AUS, "du on", 3)
            + karte(58, "Regenkarte", "wetterfrosch", "<b>Rückfrage</b> · Umsetzung 6/8", "26m", AUS, "du", 6)
            + karte(61, "Windpfeile", "wetterfrosch", "<b>Rückfrage</b> · Analyse 2/8", "9m", AUS, "du", 2)
            + karte(221, "Export als PDF", "kassenbuch", "<b>Rückfrage</b> · Umsetzung 6/8", "18m", AUS, "du", 6)
            + kopf("Wartet, nicht auf dich", 1) + karte(219, "Suche schneller", "kassenbuch", "Auslieferung 8/8", "9m", UHR, "", 8) + '</div>')


def links(zaehler=False):
    z = '<div class="r on bz"><i class="pkt" style="background:var(--blocked)"></i><span class="n">Braucht dich</span><span class="zahl k">7</span></div>' if zaehler else ""
    return z + raeume()


def fenster_a(rechts, zaehler=False):
    return fenster(860, links(zaehler), agents(), f'<div class="ob">{rechts}</div>' + karten())


def fenster_b():
    detail = ('<div class="dt"><div class="e1"><b class="rot">Auswahl</b><span class="ha">hält 2 auf</span><span class="dim k">26m</span></div>'
              '<h4>Woher kommen die Wetterkarten?</h4><div class="zs">Beide Sitzungen brauchen dieselbe Quelle. Die Antwort geht an beide.</div>'
              '<div class="op gr"><i>1</i><div>Wetterdienst <span class="emp">empfohlen</span><small>Genauer, aktualisiert alle fünf Minuten.</small></div></div>'
              '<div class="op gr"><i>2</i><div>Freie Karten<small>Ohne Anmeldung, dafür nur stündlich.</small></div></div>'
              '<div class="feld">Andere Antwort …</div>'
              '<div class="tr">Wartende Sitzungen</div><div class="si">#58 Regenkarte <span class="dim">· MacBook</span><span class="lnk">Öffnen</span></div>'
              '<div class="si">#61 Windpfeile <span class="dim">· Server</span><span class="lnk">Öffnen</span></div></div>')
    return (fenster(860, links(True), agents()).removesuffix("</div>")
            .replace('<div class="t">', '<div class="t weg0">') + f'<div class="pg"><div class="pl">{liste(wahl=1)}</div>{detail}</div></div>')


MEHR = """
body{width:2692px}.f{height:1000px}p{height:66px;max-width:850px}.re{width:320px;overflow:hidden;display:flex;flex-direction:column}.ob{flex:none}.ka{flex:1;min-height:0;overflow:hidden;border-top:1px solid var(--border);margin-top:8px}.rot{color:var(--blocked)}.weg0{display:none}
.lh{display:flex;align-items:center;gap:7px;padding:8px 8px 10px;font-size:14px}.zahl{background:var(--blocked);color:var(--background);border-radius:9px;font-size:11px;font-weight:700;padding:1px 7px}.lh .k,.e1 .k{margin-left:auto;font-size:11.5px;flex:none}
.e{padding:8px 10px;border-radius:8px;border-top:1px solid var(--border)}.e1{display:flex;align-items:center;gap:8px;font-size:11.5px}.e .e1 b{color:var(--blocked)}
.ha{font-size:11px;font-weight:600;color:var(--working);background:color-mix(in srgb,var(--working) 15%,transparent);border-radius:5px;padding:1px 6px}
.fr{font-size:13px;font-weight:500;margin-top:3px}.wo{font-size:11.5px;color:var(--muted);margin-top:2px}.offen{background:var(--background);border:1px solid var(--border);padding:12px 10px;margin-bottom:4px}.wahl{background:var(--selected)}
.zs{font-size:12.5px;line-height:1.45;color:var(--muted);margin-top:8px}.kr{display:flex;gap:6px;margin-top:10px}.kn{border:1px solid var(--border);border-radius:7px;padding:5px 9px;font-size:12px;color:var(--fg);white-space:nowrap}.haupt{background:var(--fg);color:var(--background);font-weight:600}
.hin{font-size:11px;color:var(--dim);margin-top:7px}.weg{display:flex;font-size:11.5px;color:var(--dim);background:var(--hover);border-radius:7px;padding:8px 10px;margin-top:8px}
.as{border:1px solid var(--border);background:var(--background);border-radius:10px;padding:11px;margin:0 0 8px}.chip{display:inline-block;margin:8px 0 4px;font-size:10px;font-weight:700;color:var(--background);border-radius:4px;padding:2px 5px}.kl{font-size:11.5px;padding:0 8px 9px}
.op{display:flex;gap:8px;border:1px solid var(--border);border-radius:8px;padding:6px 9px;margin-top:6px;font-size:12.5px}.op i{font-style:normal;font-size:10.5px;font-weight:600;background:var(--hover);color:var(--muted);border-radius:4px;width:18px;height:18px;text-align:center;line-height:18px;flex:none}
.luecke{border:1px dashed var(--blocked);color:var(--blocked);border-radius:8px;padding:10px;font-size:12.5px;line-height:1.4;margin-top:14px}.bz{margin-bottom:4px;font-weight:600}.bz .zahl{font-size:11px;margin-left:auto}
.pg{flex:1;display:flex;min-width:0;margin:38px 8px 8px 0;background:var(--background);border:1px solid var(--border);border-radius:11px;overflow:hidden}.pl{width:300px;flex:none;border-right:1px solid var(--border);padding:8px}.dt{flex:1;padding:18px 16px;min-width:0}
h4{font-size:17px;line-height:1.3;margin-top:8px}.gr{padding:10px;margin-top:9px;font-weight:500}.gr small{display:block;font-size:11.5px;font-weight:400;color:var(--muted);margin-top:3px;line-height:1.35}.emp{font-size:10.5px;color:var(--done);margin-left:4px}
.feld{border:1px solid var(--border);border-radius:8px;padding:9px 10px;margin-top:9px;color:var(--dim);font-size:12.5px}.tr{font-size:11.5px;color:var(--dim);margin:20px 0 4px}.si{display:flex;gap:5px;font-size:12.5px;padding:6px 0;border-top:1px solid var(--border)}.lnk{margin-left:auto;color:var(--done)}"""


def seite1172(farben):
    v = ";".join(f"--{k}:{w}" for k, w in farben.items())
    spalte = lambda titel, text, f: f"<div><h2>{titel}</h2><p>{text}</p>{f}</div>"
    return (f'<!doctype html><html lang="de"><meta charset="utf-8"><title>Braucht dich</title><style>:root{{{v}}}{CSS}{MEHR}</style><div class="sp">'
            + spalte("Heute (nachgebaut)", "Von sieben offenen Punkten ist oben rechts nur einer zu sehen, und der steht doppelt da. Darunter die Ticket-Karten.", fenster_a(asks_heute()))
            + spalte("Entwurf A: Spalte rechts (Empfehlung)", "Immer sichtbar. Oben steht, was am meisten aufhält. Ein Klick klappt einen Eintrag auf, dort antwortest du. Für die Ticket-Karten darunter bleibt bei vielen Fragen wenig Platz.", fenster_a(liste(offen=0)))
            + spalte("Entwurf B: eigene Seite", "Links nur ein Zähler. Ein Klick öffnet die Seite: mehr Platz für den Zusammenhang, dafür verdeckt sie das Gespräch, solange sie offen ist.", fenster_b())
            + "</div></html>")


for name, farben in FARBEN.items():
    (ORT / f"{name}.html").write_text(seite1172(farben), encoding="utf-8")
