// „Für dich“ (#1779): Antworten auf Fragen des PO und Fragen an ihn, je Terminal abgelegt von core/hooks/fuer_dich.py. Rein, main.js zeichnet nur.
import { uhr } from "./modell.js";

const HOECHSTENS = 120, NACHLAUF = 600000; // etwa drei Zeilen; so lange bleibt die Spalte nach dem letzten Haken stehen
export const ART = { frage: "Frage an dich", antwort: "Antwort für dich" };
const text = x => (typeof x === "string" ? x : "");

// Dateiname wie `pfad` im Hook: Name des Terminals ohne Rechner.
export const ablageName = adresse => adresse.slice(adresse.lastIndexOf("/") + 1).replace(/[^A-Za-z0-9._-]/g, "_");

// $1 Terminal, $2 Kennung, $3 "1" abhaken oder "0" zurückholen; dieselbe Sperre wie der Hook, gibt den neuen Stand aus.
export const HAKEN = ["import fcntl, json, os, pathlib, sys, time", "name, kennung, an = sys.argv[1:4]",
  "p = pathlib.Path.home() / '.openspec' / 'fuer-dich' / (name + '.json')",
  "with open(p.with_suffix('.lock'), 'a') as sperre:", "    fcntl.flock(sperre, fcntl.LOCK_EX)", "    stand = json.loads(p.read_text(encoding='utf-8'))",
  "    treffer = [e for e in stand['eintraege'] if e.get('id') == kennung]", "    if not treffer: sys.exit(3)",
  "    treffer[0]['abgehakt'] = int(time.time()) if an == '1' else 0", "    neu = json.dumps(stand, ensure_ascii=False)",
  "    tmp = p.with_name(p.name + '.%d.tmp' % os.getpid())",
  "    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f: f.write(neu)",
  "    os.replace(tmp, p)", "sys.stdout.buffer.write(neu.encode('utf-8'))"].join("\n");

// Inhalt der Ablage zu ihrer Liste; fehlt sie, leer; unlesbar null (der letzte Stand bleibt).
export function lesen(roh) {
  if (roh == null) return [];
  try {
    const l = JSON.parse(roh)?.eintraege;
    return Array.isArray(l) ? l.filter(e => e && ART[e.art] && text(e.id) && text(e.text)) : null;
  } catch { return null; }
}

// Offene Fragen vor offenen Antworten, je das Neueste zuerst; Abgehaktes nach dem Haken. `zeigen`: die Spalte bleibt auch ohne Ticket stehen.
export function gliedern(liste, jetzt) {
  const offen = liste.filter(e => !e.abgehakt).sort((a, b) => (b.art === "frage") - (a.art === "frage") || b.zeit - a.zeit);
  const alte = liste.filter(e => e.abgehakt).sort((a, b) => b.abgehakt - a.abgehakt);
  return { offen, alte, zeigen: offen.length > 0 || (alte.length > 0 && jetzt - alte[0].abgehakt * 1000 < NACHLAUF) };
}

const einfach = s => text(s).replace(/```\w*/g, "").replace(/!?\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/^\s*(#{1,6}|[-*+]|>)\s+/gm, "").replace(/\*\*|__|`/g, "").replace(/\s+/g, " ").trim();
const tag = ms => { const d = new Date(ms); return `${d.getDate()}.${d.getMonth() + 1}.`; };

// Was eine Karte zeigt; `mehr`: es gibt mehr zu lesen als die Kurzfassung.
export function karte(e, jetzt) {
  const kurz = einfach(e.text), ganz = text(e.ganz) || e.text, ms = e.zeit * 1000;
  const teil = kurz.slice(0, HOECHSTENS), ende = teil.lastIndexOf(" ");
  return { art: ART[e.art], um: `${tag(ms) === tag(jetzt) ? "" : `${tag(ms)} `}${uhr(ms)}`, du: einfach(e.du), vorig: e.vorig === true, ganz,
    kurz: kurz.length > HOECHSTENS ? `${teil.slice(0, ende > 0 ? ende : HOECHSTENS).replace(/[\s.,;:…–-]+$/, "")}…` : kurz, mehr: kurz.length > HOECHSTENS || einfach(ganz) !== kurz };
}

// Bilder einer Karte (#1784), je { datei, titel, zu }; einen Tag nach dem Abhaken räumt der Hook sie weg, dann zeigt auch die Karte sie nicht mehr.
export function bilder(e, jetzt) {
  if (!Array.isArray(e.bilder) || (e.abgehakt && jetzt - e.abgehakt * 1000 > 86400000)) return [];
  return e.bilder.filter(b => /^[0-9a-f]{24}\.(png|jpe?g|gif|webp)$/.test(text(b?.datei))).map(b => ({ datei: b.datei, titel: text(b.titel), zu: text(b.zu) }));
}

// Zeilen der Kacheln: { zu } ist die Zeile über den Bildern einer Sendung, { bilder, einzeln } eine Reihe mit höchstens zweien.
export function bildZeilen(liste) {
  const gruppen = [], raus = [];
  for (const b of liste) { if (gruppen.at(-1)?.[0].zu === b.zu) gruppen.at(-1).push(b); else gruppen.push([b]); }
  for (const g of gruppen) {
    if (g[0].zu) raus.push({ zu: g[0].zu });
    for (let n = 0; n < g.length; n += 2) raus.push({ bilder: g.slice(n, n + 2), einzeln: g.length === 1 });
  }
  return raus;
}

// Alle Ablagen eines Rechners (#1780): Terminal, Name, Zahl und jüngste Zeit des Offenen, keine Inhalte.
export const OFFENE = ["import json, pathlib", "aus = []", "for p in sorted((pathlib.Path.home() / '.openspec' / 'fuer-dich').glob('*.json')):",
  "    try:", "        d = json.loads(p.read_text(encoding='utf-8'))",
  "        z = [e.get('zeit') or 0 for e in d['eintraege'] if e.get('art') in ('frage', 'antwort') and e.get('id') and e.get('text') and not e.get('abgehakt')]",
  "        if z: aus.append({'terminal': p.stem, 'name': d.get('name') or '', 'n': len(z), 'zeit': max(z)})",
  "    except Exception: pass", "print(json.dumps(aus))"].join("\n");

// Zeilen von „Noch offen“: laufende vor geschlossenen, je das Neueste zuerst. `sitzung(adresse)`: laufende Sitzung oder null;
// auf einem nicht erreichbaren Rechner gilt keine Sitzung als geschlossen.
export function offeneZeilen(offene, sitzung, erreichbar) {
  return Object.entries(offene).flatMap(([rechner, liste]) => liste.map(o => {
    const adresse = rechner ? `${rechner}/${o.terminal}` : o.terminal, s = sitzung(adresse), ms = o.zeit * 1000;
    return { adresse, pane: s?.pane ?? null, n: o.n, zeit: o.zeit, zu: !s && erreichbar(rechner), name: s?.name || text(o.name) || `Sitzung vom ${tag(ms)}, ${uhr(ms)}` };
  })).sort((a, b) => a.zu - b.zu || b.zeit - a.zeit);
}
