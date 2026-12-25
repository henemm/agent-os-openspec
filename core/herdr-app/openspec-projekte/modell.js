// Leiste „Projekte“ (#1207): gliedert Sitzungen nach Projekt, Epic und Dringlichkeit. Rein, ohne App-Zugriff.
import { liesDatei, epicVon } from "./lagebild.js";

export const OHNE_PROJEKT = "Ohne Projekt";
const RANG = { blocked: 0, done: 1, working: 2, idle: 3 };
const objekt = x => x !== null && typeof x === "object" && !Array.isArray(x);
const text = x => (typeof x === "string" ? x : "");
// „Server“ ist nur der Schlüssel der Rechnerliste; angezeigt wird der Name des Rechners (#1545, wie #1532).
export const rechnerAnzeige = name => (name === "Server" ? "rennwienix" : name);

function json(roh) {
  try { return typeof roh === "string" ? JSON.parse(roh) : null; } catch { return null; }
}

// Ordner aus rechner.json: für fremde Rechner nur deren Einträge, für diesen Rechner (vorsatz "") alle.
function ordnerListe(rechnerJson, vorsatz, home) {
  const daten = json(rechnerJson);
  if (!objekt(daten)) return [];
  const eintraege = vorsatz ? [daten[vorsatz]] : Object.values(daten);
  const erg = [];
  for (const e of eintraege) {
    if (!objekt(e) || !objekt(e.ordner)) continue;
    for (const [name, pfad] of Object.entries(e.ordner)) {
      if (typeof pfad !== "string" || !pfad) continue;
      const voll = pfad.startsWith("~/") ? `${home}/${pfad.slice(2)}` : pfad;
      erg.push({ name, pfad: voll.replace(/\/+$/, "") });
    }
  }
  return erg;
}

function ausRechnerJson(cwd, ordner) {
  const passend = ordner.filter(o => o.pfad && (cwd === o.pfad || cwd.startsWith(`${o.pfad}/`)));
  passend.sort((a, b) => b.pfad.length - a.pfad.length);
  return passend[0]?.name ?? null;
}

// Regel (c): Teil vor /.claude/worktrees/, sonst erster Ordner unter <home>/Developer/ bzw. <home>/.
function ausOrdner(cwd, home) {
  const wt = cwd.indexOf("/.claude/worktrees/");
  if (wt > 0) return cwd.slice(0, wt).split("/").filter(Boolean).pop() ?? null;
  if (!home) return null;
  for (const basis of [`${home}/Developer/`, `${home}/`]) {
    if (!cwd.startsWith(basis)) continue;
    const erster = cwd.slice(basis.length).split("/")[0];
    return erster && erster !== "Developer" ? erster : null;
  }
  return null;
}

// `repo`: GitHub-Ziel der Arbeitskopie (#1244), nur Rückfall für Ordner, die sonst nirgends zuordenbar sind.
export function projektVon(labels, cwd, vorsatz, rechnerJson, home, repo = null) {
  const label = text(labels["openspec.projekt"]).trim();
  if (label) return label;
  if (!cwd) return OHNE_PROJEKT;
  return ausRechnerJson(cwd, ordnerListe(rechnerJson, vorsatz, home)) ?? ausOrdner(cwd, home) ?? (repo || OHNE_PROJEKT);
}

function eintragVon(s, rechnerJson, home, repoVon) {
  const agent = objekt(s?.agent) ? s.agent : {}, terminal = objekt(s?.terminal) ? s.terminal : {};
  const labels = objekt(terminal.labels) ? terminal.labels : {};
  const address = text(agent.address) || text(terminal.address);
  const schnitt = address.lastIndexOf("/"), vorsatz = schnitt > 0 ? address.slice(0, schnitt) : "";
  const titel = [agent.pane_name, agent.title, agent.space_name, address].map(text).find(x => x.trim()) || "Sitzung";
  return {
    projekt: projektVon(labels, text(terminal.cwd), vorsatz, rechnerJson, home, repoVon(vorsatz, text(terminal.cwd))),
    leitstand: labels["openspec.rolle"] === "leitstand", ticket: text(labels["openspec.ticket"]).trim(),
    since: typeof agent.since === "number" ? agent.since : null,
    zeile: { art: "sitzung", address, pane: agent.pane ?? null, rechner: rechnerAnzeige(vorsatz) || "hier", titel, status: text(agent.status) },
  };
}

// Wartendes zuerst (blocked > done > working > idle), dann ältere Startzeit zuerst, ohne Startzeit zuletzt.
function vergleich(a, b) {
  const ra = RANG[a.zeile.status] ?? 4, rb = RANG[b.zeile.status] ?? 4;
  if (ra !== rb) return ra - rb;
  if (a.since === null || b.since === null) return (a.since === null) - (b.since === null);
  return a.since - b.since;
}

function epicZeile(ep) {
  const nr = text(ep.schluessel).match(/#(\d+)$/)?.[1] ?? "";
  const zeilen = Array.isArray(ep.zeilen) ? ep.zeilen.filter(objekt) : [];
  const fertig = zeilen.filter(z => z.zustand === "fertig").length;
  return { art: "epic", nr, text: `Epic #${nr} · ${fertig}/${zeilen.length}` };
}

// Aufbau eines Projekts: Leitstand zuerst, dann je Epic (nur bei mehreren), danach „Ohne Epic“.
function aufbauen(liste, daten) {
  const sortiert = [...liste].sort(vergleich);
  const kopf = sortiert.filter(e => e.leitstand).map(e => e.zeile), rest = sortiert.filter(e => !e.leitstand);
  const gruppen = new Map(), ohne = [];
  for (const e of rest) {
    const ep = epicVon(daten, { repo: e.projekt, nr: e.ticket });
    if (!ep) { ohne.push(e); continue; }
    if (!gruppen.has(ep)) gruppen.set(ep, []);
    gruppen.get(ep).push(e);
  }
  if (gruppen.size < 2) return [...kopf, ...rest.map(e => e.zeile)];
  const epics = [...gruppen.entries()].map(([ep, l]) => ({ z: epicZeile(ep), l }));
  epics.sort((a, b) => vergleich(a.l[0], b.l[0]) || Number(a.z.nr) - Number(b.z.nr));
  const teile = epics.flatMap(g => [g.z, ...g.l.map(e => e.zeile)]);
  const ohneTeil = ohne.length ? [{ art: "ohne-epic", text: "Ohne Epic" }, ...ohne.map(e => e.zeile)] : [];
  return [...kopf, ...teile, ...ohneTeil];
}

// Ergänzt Terminals mit eigenem Bereich, die die App nicht als Agent erkennt (#1232), mit leerem Status. Andere
// Programme (z. B. eine Shell) nur, wenn ihr Bereich keine erkannte Sitzung hat.
export function ergaenzt(agenten, terminals, panes) {
  const liste = Array.isArray(agenten) ? agenten : [], term = Array.isArray(terminals) ? terminals.filter(objekt) : [];
  const erkannt = new Map(liste.map(a => [a.address, a])), raum = t => text(t.labels?.["herdr.space"]);
  const belegt = new Set(term.filter(t => erkannt.has(t.address)).map(raum));
  const istClaude = t => Array.isArray(t.argv) && t.argv.some(x => /(^|\/)claude$/.test(text(x)));
  const fehlend = term.filter(t => t.state === "live" && raum(t) && !erkannt.has(t.address) && (istClaude(t) || !belegt.has(raum(t))));
  const ersatz = t => {
    const pane = (Array.isArray(panes) ? panes : []).find(p => p?.terminal === t.address);
    return { address: t.address, pane: pane?.pane ?? null, pane_name: pane?.name ?? null, status: "",
      space_name: text(t.labels.where).replace(/ \/ \d+$/, "") };
  };
  return [...liste.map(agent => ({ agent, terminal: term.find(t => t.address === agent.address) ?? null })),
    ...fehlend.map(terminal => ({ agent: ersatz(terminal), terminal }))];
}

// Auswahl nach Klick auf einen Projektkopf (#1210): gleiches Projekt hebt auf, anderes ersetzt.
export function auswahlWechsel(aktuell, projekt) {
  const name = text(projekt?.name);
  if (objekt(aktuell) && typeof aktuell.projekt === "string" && aktuell.projekt === name) return null;
  const eintraege = Array.isArray(projekt?.eintraege) ? projekt.eintraege : [];
  return { projekt: name, adressen: eintraege.filter(e => e?.art === "sitzung").map(e => e.address) };
}

// Projekte alphabetisch, „Ohne Projekt“ zuletzt. Kaputte oder fehlende Eingaben werfen nie.
export function gliedern(sitzungen, rechnerJson, lagebild, home, _jetzt, repoVon = () => null) {
  const daten = liesDatei(typeof lagebild === "string" ? lagebild : null).daten;
  const nachProjekt = new Map();
  for (const s of Array.isArray(sitzungen) ? sitzungen : []) {
    const e = eintragVon(s, rechnerJson, text(home).replace(/\/+$/, ""), repoVon);
    if (!nachProjekt.has(e.projekt)) nachProjekt.set(e.projekt, []);
    nachProjekt.get(e.projekt).push(e);
  }
  const namen = [...nachProjekt.keys()].sort((a, b) =>
    (a === OHNE_PROJEKT) - (b === OHNE_PROJEKT) || (a < b ? -1 : a > b ? 1 : 0));
  return namen.map(name => {
    const liste = nachProjekt.get(name);
    return { name, anzahl: liste.length, eintraege: aufbauen(liste, daten) };
  });
}

// Projektgruppen (#1264): GitHub-Repo der Arbeitskopie aus <Wurzel>/.git/config, nur origin und Besitzer henemm.
export function repoAusConfig(inhalt) {
  if (typeof inhalt !== "string") return null;
  let abschnitt = "", url = null;
  for (const zeile of inhalt.split(/\r?\n/)) {
    const kopf = zeile.match(/^\s*\[([^\]]*)\]/);
    if (kopf) { abschnitt = kopf[1].trim(); continue; }
    const wert = zeile.match(/^\s*url\s*=\s*(\S+)\s*$/);
    if (wert && abschnitt === 'remote "origin"' && url === null) url = wert[1];
  }
  const teile = url?.match(/^(?:https:\/\/github\.com\/|git@github\.com:|ssh:\/\/git@github\.com\/)([^/]+)\/([^/]+?)(?:\.git)?\/?$/);
  return teile && teile[1].toLowerCase() === "henemm" ? teile[2] : null;
}

export function wurzelVon(cwd) {
  const pfad = text(cwd), wt = pfad.indexOf("/.claude/worktrees/");
  return wt > 0 ? pfad.slice(0, wt) : pfad;
}

// „gitdir: <pfad>“ einer Arbeitskopie, deren .git eine Datei ist (#1367); relativ zur Wurzel möglich. Sonst null.
export function gitdirAus(inhalt, wurzel) {
  const m = text(inhalt).match(/^gitdir:[ \t]*(\S[^\n]*?)\s*$/m);
  if (!m) return null;
  const teile = [];
  for (const t of (m[1].startsWith("/") ? m[1] : `${wurzel}/${m[1]}`).split("/")) {
    if (t === "..") teile.pop(); else if (t && t !== ".") teile.push(t);
  }
  return `/${teile.join("/")}`;
}

// Ordner von `start` aufwärts (#1367), ohne die oberste Ebene (etwa /Users).
const aufwaerts = start => text(start).split("/").filter(Boolean).map((_t, n, a) => `/${a.slice(0, a.length - n).join("/")}`)
  .filter((o, n) => !n || o.split("/").length > 2);

// Datei `name` der Arbeitskopie, in der `start` liegt (#1367): .git als Ordner oder als Datei mit gitdir-Verweis; die
// Konfiguration liegt dann im gemeinsamen Ordner <repo>/.git. lesen(pfad) -> Text; ein Fehler gilt als fehlende Datei.
// `verweis`: .git ist eine Datei (eigene Arbeitskopie neben dem Haupt-Checkout).
export async function gitDatei(lesen, start, name) {
  const roh = async pfad => { try { return await lesen(pfad); } catch { return null; } };
  for (const wurzel of aufwaerts(start)) {
    const direkt = await roh(`${wurzel}/.git/${name}`);
    if (direkt !== null && direkt !== undefined) return { wurzel, inhalt: direkt, verweis: false };
    const gitdir = gitdirAus(await roh(`${wurzel}/.git`), wurzel);
    if (gitdir) return { wurzel, verweis: true, inhalt: await roh(`${name === "config" ? gitdir.replace(/\/worktrees\/[^/]+$/, "") : gitdir}/${name}`) };
  }
  return null;
}

// Zweig und Workflow der Arbeitskopie einer Sitzung (#1367), für die Ticketnummer; fehlt etwas, "". `eigen`: eigene Arbeitskopie
// (.git ist eine Datei), deren .claude/active_workflow nur ihr gehört; im Haupt-Checkout teilen ihn alle Sitzungen dort (F010).
export async function ortVon(lesen, cwd) {
  const head = await gitDatei(lesen, cwd, "HEAD");
  let workflow = null;
  try { workflow = head ? await lesen(`${head.wurzel}/.claude/active_workflow`) : null; } catch { workflow = null; }
  return { zweig: text(head?.inhalt).match(/^ref:\s*refs\/heads\/(\S+)/)?.[1] ?? "", workflow: text(workflow).trim(), eigen: Boolean(head?.verweis) };
}

// Liest die Git-Konfiguration je Rechner und Wurzel genau einmal, auch einen Fehlschlag. lesen(pfad, rechner) -> Text oder null.
export function repoZwischenspeicher(lesen) {
  const fertig = new Map(), laufend = new Map(), schluessel = (rechner, cwd) => `${text(rechner)}\u0000${wurzelVon(cwd)}`;
  const lies = (rechner, cwd) => {
    const k = schluessel(rechner, cwd), wurzel = wurzelVon(cwd);
    if (fertig.has(k)) return Promise.resolve(fertig.get(k));
    if (!laufend.has(k)) laufend.set(k, (async () => {
      let repo = null;
      try { repo = wurzel ? repoAusConfig((await gitDatei(p => lesen(p, text(rechner)), wurzel, "config"))?.inhalt) : null; } catch { repo = null; }
      fertig.set(k, repo);
      laufend.delete(k);
      return repo;
    })());
    return laufend.get(k);
  };
  const repo = (rechner, cwd) => {
    const k = schluessel(rechner, cwd);
    if (fertig.has(k)) return fertig.get(k);
    lies(rechner, cwd);
    return null;
  };
  return { lies, repo };
}

// Anzeigenamen (#1264): "anzeige": { "<Anzeigename>": ["<Ordner- oder Repo-Name>", ...] } je Rechner in rechner.json.
const schluessel = x => text(x).toLowerCase().replace(/[-_]/g, "");
let anzeige = new Map();
export function anzeigeSetzen(rechnerJson) {
  const daten = json(rechnerJson), neu = new Map();
  for (const e of objekt(daten) ? Object.values(daten) : []) {
    for (const [name, liste] of Object.entries(objekt(e?.anzeige) ? e.anzeige : {})) {
      if (!name.trim() || !Array.isArray(liste)) continue;
      for (const n of [name, ...liste.map(text)]) if (schluessel(n) && !neu.has(schluessel(n))) neu.set(schluessel(n), name);
    }
  }
  anzeige = neu;
}
export const anzeigeName = name => anzeige.get(schluessel(name)) ?? name;

// Eine Zuordnung für Sitzung, Projekt, Empfänger und Ziel: Anzeigename der Gruppe, sonst echtes Repo, sonst der Name (nur -/_ und Groß/Klein).
export const gruppe = x => {
  const eigen = [x?.repo, x?.projekt, x?.name].map(schluessel).find(k => k && anzeige.has(k));
  return eigen ? schluessel(anzeige.get(eigen)) : schluessel(x?.repo || x?.projekt || x?.name);
};
export const gleicheGruppe = (a, b) => Boolean(a && b) && gruppe(a) === gruppe(b);
export const zielVon = p => ({ projekt: text(p?.name || p?.projekt), repo: p?.repo || null });
