// Leitstand starten (#1208): reine Funktionen ohne Import; main.js liest die Dateien und zeichnet.
// Projektliste aus rechner.json des Dirigenten, Startbefehl für `space.new`, Doppelstart-Erkennung.

const objekt = x => x !== null && typeof x === "object" && !Array.isArray(x);
const text = x => (typeof x === "string" ? x.trim() : "");

// „Server“ ist nur der Schlüssel der Rechnerliste; angezeigt wird der Name des Rechners (#1545, wie #1532).
export const rechnerAnzeige = name => (name === "Server" ? "rennwienix" : name);

const HINWEIS = {
  fehlt: "Die Rechnerliste des Dirigenten fehlt. Ohne sie weiß ich nicht, wo ein Leitstand laufen kann.",
  unlesbar: "Die Rechnerliste des Dirigenten ist nicht lesbar. Bitte die Datei rechner.json prüfen.",
  weg: "Der Rechner mit der Rechnerliste ist gerade nicht erreichbar.",
  leer: "Kein Projekt hat einen Ordner auf einem festen Rechner. Ordner stehen in rechner.json unter „ordner“.",
  rolle: "Die Leitstand-Rolle ist nicht eingerichtet. Bitte scripts/herdr_app_leitstand.py einrichten ausführen.",
};

export function liesRechner(inhalt) {
  if (inhalt == null) return { rechner: null, fehler: "fehlt" };
  let daten = null;
  try { daten = JSON.parse(inhalt); } catch { daten = null; }
  return objekt(daten) ? { rechner: daten, fehler: null } : { rechner: null, fehler: "unlesbar" };
}

export function maschineVon(name, eintrag, maschinen) {
  if (objekt(maschinen) && Object.hasOwn(maschinen, name) && typeof maschinen[name] === "string") return maschinen[name];
  return text(eintrag?.ssh) || name;
}

export function projekte(rechner, maschinen) {
  if (!objekt(rechner)) return [];
  const orte = new Map();
  for (const [name, eintrag] of Object.entries(rechner)) {
    if (!objekt(eintrag) || eintrag.mobil === true || !objekt(eintrag.ordner)) continue;
    for (const [repo, ordner] of Object.entries(eintrag.ordner)) {
      if (!repo || !text(ordner) || orte.has(repo)) continue;
      orte.set(repo, { repo, rechner: name, maschine: maschineVon(name, eintrag, maschinen), ordner: text(ordner) });
    }
  }
  return [...orte.values()].sort((a, b) => (a.repo < b.repo ? -1 : a.repo > b.repo ? 1 : 0));
}

export function auswahl(stand, maschinen, rolle) {
  const { rechner, fehler } = stand ?? {};
  if (fehler) return { hinweis: HINWEIS[fehler] ?? HINWEIS.unlesbar, projekte: [] };
  const liste = projekte(rechner, maschinen);
  if (!liste.length) return { hinweis: HINWEIS.leer, projekte: [] };
  if (!rolle) return { hinweis: HINWEIS.rolle, projekte: liste };
  return { hinweis: "", projekte: liste };
}

export function rolleAus(inhalt) {
  if (inhalt == null) return null;
  let daten = null;
  try { daten = JSON.parse(inhalt); } catch { return null; }
  const r = objekt(daten) ? daten.leitstand : null;
  if (!objekt(r) || !text(r.prompt) || !text(r.description)) return null;
  return JSON.stringify({ leitstand: r });
}

export const bereichsName = repo => `Leitstand ${repo}`;

export function vorhanden(spaces, repo) {
  const name = bereichsName(repo);
  const treffer = (Array.isArray(spaces) ? spaces : []).find(s => objekt(s) && s.name === name);
  return treffer ? String(treffer.id) : null;
}

export function startbefehl(projekt, rolle) {
  return { command: "space.new", args: {
    name: bereichsName(projekt.repo), machine: projekt.maschine, folder: projekt.ordner,
    argv: ["claude", "--agents", rolle, "--agent", "leitstand"],
    task: `Du bist der Leitstand für das Projekt ${projekt.repo}. Setze zuerst deine Labels `
      + `(openspec.rolle=leitstand, openspec.projekt=${projekt.repo}) und verschaffe dir einen Überblick.`,
  } };
}

export function starten(spaces, projekt, rolle) {
  const id = vorhanden(spaces, projekt?.repo);
  if (id !== null) return { command: "space.select", args: { id } };
  return rolle && projekt ? startbefehl(projekt, rolle) : null;
}
