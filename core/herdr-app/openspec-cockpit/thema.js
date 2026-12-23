// Ein Thema groß (#1394): Kopf, ganzer Verlauf mit den Bildern an ihren Verweisen, Name im Bildspeicher und Maße des großen Bildes.
// Rein, ohne App-Import; main.js zeichnet nur. Ablage und Bildnamen wie scripts/entscheidung.py (#1379).
import { zeilen, nachfragenText } from "./themen.js";

export const BILD_HOECHSTENS = 10 * 1024 * 1024, DIALOG = 420;
const RAND = 60; // Abstände der Bühne links, zwischen Bild und Dialog und rechts
// Markdown-Bildverweis wie BILD in entscheidung.py; Gruppe 1 Alt-Text, Gruppe 2 Ziel.
const TEIL = String.raw`(?:[^ \t\n()<>"]|\([^()\n]*\))`;
const BILD = new RegExp(String.raw`!\[([^\]]*)\]\([ \t\n]*<?(${TEIL}(?:[ \t]*${TEIL})*)>?(?:[ \t\n]+"[^"\n]*")?[ \t\n]*\)`, "g");
const KOPIE = /^bilder\/(\d+)-(\d+)-(\d+)-(.+)$/, WEB = /^https?:\/\//i;

const dateiname = s => String(s).split(/[?#]/)[0].split("/").pop().replace(/^\d+-\d+-\d+-/, "");

// Zu jedem Bild aus `bilder` sein Verweis: Kopie über Versatz und Nummer, Web-Adresse über das Ziel; der Rest kommt ans Ende.
function zuordnen(verweise, liste) {
  const zu = new Map(), rest = [];
  for (const b of liste) {
    const k = KOPIE.exec(b);
    const v = k ? verweise.filter(r => r.start >= Number(k[2]))[Number(k[3])] : verweise.find(r => r.ziel === b && !zu.has(r));
    if (v && !zu.has(v)) zu.set(v, b); else rest.push(b);
  }
  return { zu, rest };
}

const bildTeil = (titel, b) => ({ art: "bild", titel, datei: b && !WEB.test(b) ? b : null, url: b && WEB.test(b) ? b : null });

// Text und Bilder eines Eintrags in Reihenfolge; ein Verweis ohne Bild bleibt als Unterschrift.
export function teile(e) {
  const text = typeof e?.text === "string" ? e.text : "", liste = (Array.isArray(e?.bilder) ? e.bilder : []).filter(b => typeof b === "string" && b);
  const verweise = [...text.matchAll(BILD)].map(m => ({ von: m.index, ende: m.index + m[0].length, alt: m[1].trim(), ziel: m[2],
    start: [...text.slice(0, m.index)].length })); // start in Zeichen wie der Versatz in Python, von/ende für slice (UTF-16)
  const { zu, rest } = zuordnen(verweise, liste), erg = [];
  const textTeil = s => { if (s.trim()) erg.push({ art: "text", text: s.trim() }); };
  let ab = 0;
  for (const v of verweise) {
    textTeil(text.slice(ab, v.von));
    erg.push(bildTeil(v.alt || dateiname(v.ziel), zu.get(v)));
    ab = v.ende;
  }
  textTeil(text.slice(ab));
  return [...erg, ...rest.map(b => bildTeil(dateiname(b), b))];
}

const eintrag = e => {
  const po = e.von === "PO";
  return { von: po ? "PO" : "Leitstand", seite: po ? "rechts" : "links", marke: po ? "" : "Leitstand", zeit: e.zeit ?? null, teile: teile(e) };
};

// Das gewählte Thema, wie es in der Übersicht steht; null, wenn es dort nicht (mehr) offen ist.
export function ansicht(roh, jetzt, wahl, { vorn = null, name = r => r, weg = null } = {}) {
  if (!wahl?.schluessel) return null;
  const z = zeilen(roh, jetzt, vorn, weg).offen.find(x => x.schluessel === wahl.schluessel && x.rechner === (wahl.rechner ?? ""));
  const f = z && (roh[z.rechner] ?? []).find(x => x?.schluessel === z.schluessel);
  if (!f) return null;
  const verlauf = JSON.parse(f.text).verlauf, repo = z.ticket.split("#")[0].split("/").pop();
  return { schluessel: z.schluessel, rechner: z.rechner, grundlage: z.grundlage, ticket: z.ticket, thema: z.thema, leitstand: `Leitstand ${name(repo)}`, von: z.von,
    moeglichkeiten: z.moeglichkeiten, eintraege: (Array.isArray(verlauf) ? verlauf : []).filter(e => e && typeof e === "object").map(eintrag) };
}

// Flacher, eindeutiger Name im Bildspeicher; „_“ wird „_u“, sonst Fremdes „_<hex>_“, Trenner „_s“ (wie die GitHub-Bilder, Vorsilbe „th__“).
const flach = s => String(s).replace(/_/g, "_u").replace(/[^A-Za-z0-9._-]/g, c => `_${c.codePointAt(0).toString(16)}_`);
export function speicherName(rechner, schluessel, datei) {
  if (typeof datei !== "string" || !/^bilder\/[^/]+$/.test(datei) || datei.includes("..") || !/^[A-Za-z0-9._-]+$/.test(String(schluessel ?? "")) || String(schluessel).includes("..")) return null;
  return `th__${flach(rechner ?? "")}_s${flach(schluessel)}_s${flach(datei.slice(7))}`;
}

// Großes Bild über die frei bleibende Breite neben dem Dialog, Höhe nach Seitenverhältnis.
export function grossMasse(buehne, breite, hoehe) {
  const b = Math.max(0, Math.round(buehne - DIALOG - RAND));
  return { bild: { breite: b, hoehe: breite > 0 && hoehe > 0 ? Math.round(b * hoehe / breite) : null }, dialog: DIALOG };
}

export const umschalten = (aktuell, id) => (aktuell === id ? null : id);

// Getippter Text an den Leitstand des Themas; nie eine Wahl.
export function sendeText(schluessel, eingabe) {
  const t = String(eingabe ?? "").trim();
  return t ? nachfragenText(schluessel) + t : null;
}
