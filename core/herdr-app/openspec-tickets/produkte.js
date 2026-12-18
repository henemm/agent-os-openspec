// Ansicht „Produkte“ (#1137): Produkt (Repo) -> Epic -> Sitzungskarten. Reine Funktionen, main.js zeichnet nur.
import { alter, bezugVon, epicVon, zeilenVon } from "./lagebild.js";

const OHNE = "Ohne Produkt";
const objekt = x => x !== null && typeof x === "object" && !Array.isArray(x);
const vorn = (a, b) => Number(b.wartet) - Number(a.wartet);

// Hinweise wie im Abschnitt „Lagebild“; zeigen = die Datei darf ausgewertet werden.
function lage(stand, jetzt) {
  const { daten, fehler } = objekt(stand) ? stand : {}, zeigen = Boolean(daten) && (fehler == null || fehler === "weg");
  const alt = zeigen ? alter(daten, jetzt) : "";
  const meldung = { fehlt: "Kein Lagebild vorhanden", unlesbar: "Lagebild nicht lesbar",
    weg: "Rechner des Dirigenten nicht erreichbar" }[fehler];
  return { daten: zeigen ? daten : null, meldungen: [meldung, alt].filter(Boolean), blass: Boolean(alt) };
}

// Ein Epic als Zeile: Nummer, Titel, Fortschritt, Wartezahl, Ausfall; Karten kommen später dazu.
function epicZeile(ep) {
  const kopf = typeof ep.schluessel === "string" ? ep.schluessel.match(/^epic:(.*)#(\d+)$/) : null;
  if (!kopf) return null;
  const zeilen = zeilenVon(ep), fertig = zeilen.filter(z => z.zustand === "fertig").length;
  const po = zeilen.filter(z => z.zustand === "wartet_auf_po").length;
  return { ep, repo: kopf[1], n: Number(kopf[2]), nr: `#${kopf[2]}`, titel: String(ep.titel ?? ""),
    fortschritt: `${fertig} von ${zeilen.length} fertig`, wartetAufPo: po,
    hinweis: po ? `${po} ${po === 1 ? "wartet" : "warten"} auf dich` : "", ausfall: ep.ausfall ? "Ausfall" : "",
    wartet: po > 0, karten: [] };
}

function produktVon(tabelle, name) {
  if (!tabelle.has(name)) tabelle.set(name, { name, wartet: false, epics: [], karten: [] });
  return tabelle.get(name);
}

// Alles, was die Ansicht „Produkte“ zeigt, aus dem geladenen Stand und den Karten aus modell.js.
export function produkte(stand, karten, jetzt) {
  const { daten, meldungen, blass } = lage(stand, jetzt), tabelle = new Map();
  const vorhaben = daten && Array.isArray(daten.vorhaben) ? daten.vorhaben : [];
  const epics = vorhaben.filter(v => objekt(v) && v.art === "epic").map(epicZeile).filter(Boolean);
  for (const e of epics) produktVon(tabelle, e.repo).epics.push(e);
  for (const k of (Array.isArray(karten) ? karten : []).filter(objekt)) {
    const ep = daten ? epicVon(daten, bezugVon(k)) : null, e = ep && epics.find(x => x.ep === ep);
    const ziel = e ? e.karten : produktVon(tabelle, k.projekt || OHNE).karten;
    ziel.push(k);
    if (e && k.id === "du") e.wartet = true;
  }
  const liste = [...tabelle.values()].map(p => {
    const eigene = p.epics.sort((a, b) => vorn(a, b) || a.n - b.n).map(({ ep, repo, n, ...rest }) => rest);
    return { ...p, epics: eigene, wartet: eigene.some(e => e.wartet) || p.karten.some(k => k.id === "du") };
  });
  liste.sort((a, b) => vorn(a, b) || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
  return { kopf: "PRODUKTE", meldungen, blass, produkte: liste };
}
