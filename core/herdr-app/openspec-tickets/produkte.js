// Ansicht „Produkte“ (#1137): Produkt (Repo) -> Epic -> Sitzungskarten, Epics direkt aus GitHub.
// Reine Funktionen, main.js holt die Daten und zeichnet nur.

const OHNE = "Ohne Produkt";
const objekt = x => x !== null && typeof x === "object" && !Array.isArray(x);
const vorn = (a, b) => Number(b.wartet) - Number(a.wartet);
const zahl = x => (Number.isInteger(x) && x >= 0 ? x : 0);

// Antworttext der GraphQL-Suche -> Liste der offenen Epics; unlesbar -> null, kaputte Knoten fallen weg.
export function epicsAusAntwort(text) {
  let d;
  try { d = JSON.parse(typeof text === "string" ? text : ""); } catch { return null; }
  const knoten = objekt(d) && objekt(d.data) && objekt(d.data.search) ? d.data.search.nodes : null;
  if (!Array.isArray(knoten)) return null;
  const epics = [];
  for (const k of knoten) {
    if (!objekt(k) || !Number.isInteger(k.number) || !objekt(k.repository)) continue;
    const repo = k.repository.name;
    if (typeof repo !== "string" || !repo) continue;
    const summe = objekt(k.subIssuesSummary) ? k.subIssuesSummary : {};
    const gesamt = zahl(summe.total), fertig = zahl(summe.completed);
    const teile = objekt(k.subIssues) && Array.isArray(k.subIssues.nodes)
      ? k.subIssues.nodes.filter(t => objekt(t) && Number.isInteger(t.number)).map(t => t.number) : [];
    epics.push({ repo, n: k.number, nr: `#${k.number}`, titel: String(k.title ?? ""),
      fortschritt: `${fertig} von ${gesamt}`, prozent: gesamt > 0 ? Math.min(100, Math.max(0, Math.round((fertig / gesamt) * 100))) : 0,
      teile, wartet: false, karten: [] });
  }
  return epics;
}

function produktVon(tabelle, name) {
  if (!tabelle.has(name)) tabelle.set(name, { name, wartet: false, epics: [], karten: [] });
  return tabelle.get(name);
}

// Epic einer Karte: gleiches Produkt, Nummer ist das Epic selbst (bevorzugt) oder eine seiner Teilaufgaben.
function epicFuer(epics, k) {
  const nr = typeof k.nr === "string" && /^\d+$/.test(k.nr) ? Number(k.nr) : null;
  if (nr === null || !k.projekt) return null;
  const eigene = epics.filter(e => e.repo === k.projekt);
  return eigene.find(e => e.n === nr)
    ?? eigene.filter(e => e.teile.includes(nr)).sort((a, b) => a.n - b.n)[0] ?? null;
}

// Alles, was die Ansicht „Produkte“ zeigt: stand = { epics: Liste | null, fehler: bool }, Karten aus modell.js.
export function produkte(stand, karten, jetzt) {
  const s = objekt(stand) ? stand : {}, fehler = s.fehler === true;
  const geladen = Array.isArray(s.epics) ? s.epics : null, tabelle = new Map();
  const epics = (geladen ?? []).filter(e => objekt(e) && typeof e.repo === "string" && e.repo && Number.isInteger(e.n))
    .map(e => ({ ...e, teile: Array.isArray(e.teile) ? e.teile : [], wartet: false, karten: [] }));
  for (const e of epics) produktVon(tabelle, e.repo).epics.push(e);
  for (const k of (Array.isArray(karten) ? karten : []).filter(objekt)) {
    const e = epicFuer(epics, k);
    (e ? e.karten : produktVon(tabelle, k.projekt || OHNE).karten).push(k);
    if (e && k.id === "du") e.wartet = true;
  }
  const liste = [...tabelle.values()].map(p => {
    const eigene = p.epics.sort((a, b) => vorn(a, b) || a.n - b.n);
    return { ...p, epics: eigene, wartet: eigene.some(e => e.wartet) || p.karten.some(k => k.id === "du") };
  });
  liste.sort((a, b) => vorn(a, b) || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
  const meldungen = fehler ? ["GitHub nicht erreichbar"] : geladen === null ? ["Epics werden geladen …"] : [];
  return { kopf: "PRODUKTE", meldungen, blass: fehler && geladen !== null, produkte: liste };
}
