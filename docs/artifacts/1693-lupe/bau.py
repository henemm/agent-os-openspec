"""Baut den Entwurf #1693 (erfundene Daten): python3 bau.py > entwurf.html"""
def karte(titel, farbe, n):
    zeilen = "".join(f'<i style="width:{w}px"></i>' for w in (70, 88, 60)[:n])
    return (f'<div class="bild"><b style="background:{farbe}">{titel}</b>{zeilen}'
            f'<u style="background:{farbe}"></u></div>')
ROUTE, LISTE, WOCHE = karte("Radtour", "#2f7d6b", 3), karte("Packliste", "#a8572b", 3), karte("Wochenplan", "#3f6fb0", 2)
def spalte(kopf, unter, art):
    def lupe(text): return f'<div class="lupe">🔍 {text}</div>' if art == "unten" else ""
    def rechts(): return '<span class="lupe r">🔍 Groß ansehen</span>' if art == "rechts" else ""
    return f'''<section class="{art}"><h2>{kopf}</h2><p>{unter}</p><div class="fenster">
<div class="tab">✳ Radtouren-App</div>
<div class="z">&gt; Zeig mir die Entwürfe</div>
<div class="z k"><span>● 2 Bilder gelesen</span>{rechts()}</div>
<div class="reihe">{ROUTE}{LISTE}</div>{lupe("Groß ansehen (2 Bilder)")}
<div class="z k"><span>● Bild geschickt</span>{rechts()}</div>
<div class="reihe">{WOCHE}</div><div class="z pfad">wochenplan.png</div>{lupe("Groß ansehen")}
<div class="z">● Das sind die drei Entwürfe.</div></div></section>'''
print('''<!doctype html><html lang="de"><meta charset="utf-8"><title>Entwurf: Bilder groß ansehen</title><style>
:root{color-scheme:light}body{margin:0;padding:28px;background:#fff;color:#1d1d1b;font:15px -apple-system,sans-serif;width:1484px}
h1{font-size:24px;margin:0 0 20px}main{display:grid;grid-template-columns:repeat(3,1fr);gap:22px}
h2{font-size:18px;margin:0 0 4px}p{margin:0 0 12px;min-height:42px;color:#55554f;line-height:1.4}
.fenster{background:#fff;border:10px solid #f0f1ed;border-radius:12px;padding:0 14px 16px;font:14px/21px Menlo,monospace}
.tab{margin:0 -14px 12px;padding:8px 14px;border-bottom:1px solid #e4e5e0;font:13px -apple-system,sans-serif}
.k{margin-top:14px;display:flex;justify-content:space-between}.z:last-child{margin-top:14px}
.reihe{display:flex;gap:12px;padding:8px 0 8px 18px}.pfad{padding-left:18px;color:#6b6b65}
.bild{width:138px;height:132px;border:1px solid #cfd0ca;box-sizing:border-box;padding:0 0 8px;background:#fafaf7}
.bild b{display:block;color:#fff;font:600 9px/18px -apple-system,sans-serif;padding-left:8px;margin-bottom:10px}
.bild i{display:block;height:4px;margin:0 8px 7px;background:#c9cac4}.bild u{display:block;height:36px;margin:10px 8px;opacity:.3}
.lupe{margin-left:18px;color:#1d1d1b}.lupe.r{margin:0}
</style><h1>Bilder in der Sitzung groß ansehen</h1><main>'''
 + spalte("Heute", "Kein sichtbarer Weg zur großen Ansicht.", "heute")
 + spalte("Entwurf (Empfehlung)", "Lupe direkt unter dem Bild. Ein Klick zeigt es im ganzen Fenster.", "unten")
 + spalte("Alternative", "Lupe rechts in der Zeile über dem Bild. Spart eine Zeile, steht aber weit weg vom Bild.", "rechts")
 + "</main></html>")
