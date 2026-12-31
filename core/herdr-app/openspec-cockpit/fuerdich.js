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
  return { art: ART[e.art], um: `${tag(ms) === tag(jetzt) ? "" : `${tag(ms)} `}${uhr(ms)}`, du: einfach(e.du), ganz,
    kurz: kurz.length > HOECHSTENS ? `${teil.slice(0, ende > 0 ? ende : HOECHSTENS).replace(/[\s.,;:…–-]+$/, "")}…` : kurz, mehr: kurz.length > HOECHSTENS || einfach(ganz) !== kurz };
}
