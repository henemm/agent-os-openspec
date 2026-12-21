// Backlog (#1265): alle offenen Issues aller Projekte als Gliederung Projekt > Epic > Issue, Auswertung und Filter. Rein.
// Verglichen wird immer Repo + Nummer, nie die Nummer allein.
import { gruppe, anzeigeName, OHNE_PROJEKT } from "./projekte.js";

const TAG = 86_400_000;
const text = x => (typeof x === "string" ? x : ""), reihe = x => (Array.isArray(x) ? x : []);
const ISSUES = `totalCount
      nodes { number title createdAt labels(first: 10) { nodes { name } }
        parent { number repository { name } } subIssuesSummary { total completed } }
      pageInfo { hasNextPage endCursor }`;

export const ABFRAGE = `query {
  owner: repositoryOwner(login: "henemm") { repositories(first: 100, isArchived: false, isFork: false, ownerAffiliations: OWNER, orderBy: {field: PUSHED_AT, direction: DESC}) {
    nodes { name issues(states: OPEN, first: 100) { ${ISSUES} } } } }
}`;
// Nur eigene Repos (ownerAffiliations: OWNER), sonst kommen fremde mit, deren Issues unter henemm/<repo> nicht zu finden sind.
// Kinder über subIssuesSummary: eine Verbindung subIssues je Issue sprengt bei 100 Repos die Grenzen von GitHub.
// Nächste Seite eines Repos; Antwort mit `anhaengen` einlesen.
export const restAbfrage = (repo, nach) => `query {
  repo: repository(owner: "henemm", name: ${JSON.stringify(text(repo))}) { name issues(states: OPEN, first: 100, after: ${JSON.stringify(text(nach))}) { ${ISSUES} } }
}`;

function issueAus(repo, i) {
  const e = i.parent, hat = Number.isInteger(e?.number) && Boolean(text(e.repository?.name));
  return { repo, nr: String(i.number), titel: text(i.title), erstellt: Date.parse(i.createdAt) || 0,
    labels: reihe(i.labels?.nodes).map(l => text(l?.name)).filter(Boolean),
    epicRepo: hat ? e.repository.name : null, epicNr: hat ? String(e.number) : null, hatKinder: (i.subIssuesSummary?.total ?? 0) > 0 };
}

// Ein Repo der Antwort; ohne lesbare Issue-Liste null, damit nie still eine Teilmenge entsteht.
function repoAus(r) {
  const s = r?.issues, name = text(r?.name);
  if (!name || !Array.isArray(s?.nodes) || !Number.isInteger(s.totalCount)) return null;
  const knoten = s.nodes.filter(i => Number.isInteger(i?.number)), summen = {};
  for (const i of knoten) {
    const z = i.subIssuesSummary;
    if (z?.total > 0) summen[`${name}#${i.number}`] = { gesamt: z.total, fertig: z.completed ?? 0 };
  }
  const issues = knoten.map(i => issueAus(name, i));
  return { name, gesamt: s.totalCount, geladen: issues.length, weiter: s.pageInfo?.hasNextPage ? text(s.pageInfo.endCursor) || null : null, issues, summen };
}

// Mit `errors` ist die Antwort nur ein Teil (etwa bei überschrittenen Grenzen) und gilt als kaputt.
const daten = antwort => { try { const j = JSON.parse(antwort); return j?.errors ? null : j.data; } catch { return null; } };

// Antwort von GitHub zu { repos }; unlesbar -> null.
export function ausGithub(antwort) {
  const knoten = daten(antwort)?.owner?.repositories?.nodes;
  if (!Array.isArray(knoten)) return null;
  const repos = knoten.map(repoAus);
  return repos.every(Boolean) ? { repos } : null;
}

// Hängt die Antwort von `restAbfrage` an; unlesbar -> null (der alte Stand bleibt beim Aufrufer).
export function anhaengen(github, antwort) {
  const neu = repoAus(daten(antwort)?.repo);
  if (!neu || !github) return null;
  return { repos: github.repos.map(r => (r.name !== neu.name ? r : { ...r, gesamt: neu.gesamt, geladen: r.geladen + neu.geladen, weiter: neu.weiter,
    issues: [...r.issues, ...neu.issues.filter(i => !r.issues.some(a => a.nr === i.nr))], summen: { ...r.summen, ...neu.summen } })) };
}

export const ladeHinweis = r => (r.geladen < r.gesamt ? `${r.name}: ${r.geladen} von ${r.gesamt} Issues geladen. Die Zahlen sind unvollständig.` : null);

const PRIO = ["hoch", "mittel", "niedrig"], PRIO_LABEL = { "priority:critical": "hoch", "priority:high": "hoch", "priority:medium": "mittel", "priority:low": "niedrig" };
export function einordnen(issue, jetzt) {
  const l = reihe(issue.labels).map(x => x.toLowerCase()), tage = (jetzt - issue.erstellt) / TAG;
  return { prio: PRIO.find(p => l.some(x => PRIO_LABEL[x] === p)) ?? "ohne",
    art: l.some(x => x === "bug" || x === "type:bug") ? "Fehler" : l.some(x => x === "enhancement" || x === "type:feature") ? "Neues" : "Sonstiges",
    alter: tage <= 30 ? "bis 30 Tage" : tage <= 90 ? "bis 90" : "älter", zurueck: l.includes("status:deferred") };
}

const id = x => `${x.repo}#${x.nr}`, gleich = (x, repo, nr) => text(x?.repo) === repo && String(x?.ticket ?? "") === nr;
// `amLeitstand`: Adressen, deren Frage beim Leitstand liegt (#1378); sie zählen als laufend.
function standVon(i, z, sitzungen, stapel, amLeitstand) {
  if (reihe(stapel).some(x => gleich(x, i.repo, i.nr))) return "braucht dich";
  if (reihe(sitzungen).some(s => (s?.status === "working" || amLeitstand?.has(s?.address)) && gleich(s, i.repo, i.nr))) return "läuft";
  return z.zurueck ? "zurückgestellt" : "frei";
}

// Projekte [{ name, repo, repos, epics: [{ ..., unter, issues, fertig, gesamt }], ohneEpic, offen, hinweise }]; jedes Issue genau einmal.
export function gliedern(github, sitzungen, stapel, jetzt, gemerkt = {}, amLeitstand = null) {
  const repos = reihe(github?.repos), summen = Object.assign({}, ...repos.map(r => r.summen ?? {})), knoten = new Map();
  for (const i of repos.flatMap(r => r.issues)) {
    const z = einordnen(i, jetzt);
    knoten.set(id(i), { ...i, ...z, stand: standVon(i, z, sitzungen, stapel, amLeitstand), epic: i.hatKinder || i.labels.map(l => l.toLowerCase()).includes("epic"), unter: [], issues: [] });
  }
  const elternteil = k => (k.epicRepo && knoten.get(`${k.epicRepo}#${k.epicNr}`)) || null;
  for (const k of knoten.values()) { const o = elternteil(k); if (o) o.epic = true; } // wer als Elternteil eines geladenen Issues genannt wird, ist ein Epic
  for (const e of knoten.values()) if (e.epic) Object.assign(e, { fertig: 0, gesamt: 0, ...summen[id(e)] });
  const tabelle = new Map(), projekt = repo => {
    const k = gruppe({ repo });
    if (!tabelle.has(k)) {
      const eigen = anzeigeName(repo);
      tabelle.set(k, { name: eigen !== repo ? eigen : (text(gemerkt?.[repo]) !== OHNE_PROJEKT && text(gemerkt?.[repo])) || repo, repo, repos: [], epics: [], ohneEpic: [], hinweise: [] });
    }
    return tabelle.get(k);
  };
  for (const r of repos) { const p = projekt(r.name); p.repos.push(r.name); const h = ladeHinweis(r); if (h) p.hinweise.push({ repo: r.name, text: h, weiter: r.weiter }); }
  const dran = new Map(); // Kind -> tatsächlich gewähltes Elternteil
  const zyklus = (oben, k) => { for (let x = oben; x; x = dran.get(x)) if (x === k) return true; return false; };
  for (const k of knoten.values()) {
    const oben = elternteil(k);
    if (oben && !zyklus(oben, k)) { // ein Zyklus wird hier aufgebrochen: k steht oben in seinem Projekt
      dran.set(k, oben);
      if (k.repo !== oben.repo) k.herkunft = id(k);
      (k.epic ? oben.unter : oben.issues).push(k);
    } else (k.epic ? projekt(k.repo).epics : projekt(k.repo).ohneEpic).push(k);
  }
  for (const e of knoten.values()) if (e.epic && !e.gesamt) e.gesamt = innen(e).length;
  return [...tabelle.values()].map(p => ({ ...p, offen: alleIssues([p]).length }));
}

const innen = (e, besucht = new Set([e])) => [...e.unter.filter(u => !besucht.has(u) && besucht.add(u)).flatMap(u => [u, ...innen(u, besucht)]), ...e.issues];
export const alleIssues = projekte => projekte.flatMap(p => [...p.epics.flatMap(e => [e, ...innen(e)]), ...p.ohneEpic]);

export const VERTEILUNGEN = [["prio", "Priorität", ["hoch", "mittel", "niedrig", "ohne"]], ["art", "Art", ["Fehler", "Neues", "Sonstiges"]],
  ["alter", "Alter", ["bis 30 Tage", "bis 90", "älter"]], ["stand", "Stand", ["braucht dich", "läuft", "frei", "zurückgestellt"]]];
export function auswertung(issues) {
  return Object.fromEntries(VERTEILUNGEN.map(([k, , werte]) => [k, Object.fromEntries(werte.map(w => [w, issues.filter(i => i[k] === w).length]))]));
}

const passt = (i, filter) => Object.entries(filter ?? {}).every(([k, v]) => !v || i[k] === v);
// Treffer bei UND-verbundenen Filtern { prio, art, alter, stand }: { kopf, liste, projekte } mit „x von y“ je Projekt und Epic.
export function filtern(projekte, filter) {
  const liste = [], von = (alle, n) => `${n} von ${alle.length}`;
  const epic = e => {
    const unter = e.unter.map(epic).filter(Boolean), issues = e.issues.filter(i => passt(i, filter)), selbst = passt(e, filter);
    if (selbst) liste.push(e);
    liste.push(...issues);
    const n = innen(e).filter(i => passt(i, filter)).length;
    return selbst || n ? { ...e, unter, issues, zahl: von(innen(e), n) } : null;
  };
  const neu = projekte.map(p => {
    const epics = p.epics.map(epic).filter(Boolean), ohneEpic = p.ohneEpic.filter(i => passt(i, filter)), alle = alleIssues([p]);
    liste.push(...ohneEpic);
    const n = alle.filter(i => passt(i, filter)).length;
    return n ? { ...p, epics, ohneEpic, zahl: von(alle, n) } : null;
  }).filter(Boolean);
  const gesamt = alleIssues(projekte).length;
  return { kopf: liste.length ? `${liste.length} von ${gesamt} Issues` : "Kein Issue passt dazu.", liste, projekte: neu };
}

// --- Reihenfolge (#1266): Datei im Daten-Repo, Teile der Epics, Schreiben auf GitHub ---------------------
export const REIHENFOLGE = { repo: "henemm/gate-audit-data", pfad: "backlog-reihenfolge.json", zweig: "backlog-reihenfolge" };
const teilId = n => `${text(n?.repository?.name)}#${n?.number}`;
const issueSel = ([repo, nr], k, innen) => `${k}: repository(owner: "henemm", name: ${JSON.stringify(repo)}) { issue(number: ${Number(nr) || 0}) { ${innen} } }`;
const zerlegt = i => [text(i).slice(0, text(i).lastIndexOf("#")), text(i).slice(text(i).lastIndexOf("#") + 1)];

// Epics der geladenen Issues ("repo#nr"), für die Abfrage ihrer Teile.
export const epicIds = github => alleIssues(gliedern(github, [], [], 0)).filter(k => k.epic).map(id);
// Offene Teile je Epic in der Reihenfolge von GitHub; geschlossene zählen nicht (die Anzeige kennt sie nicht).
export const teileAbfrage = epics => `query {\n${reihe(epics).map((e, n) =>
  issueSel(zerlegt(e), `e${n}`, "subIssues(first: 100) { nodes { number state repository { name } } }")).join("\n")}\n}`;
export function teileAus(antwort, epics) {
  const d = daten(antwort);
  if (!d) return null;
  return Object.fromEntries(reihe(epics).map((e, n) => [e, reihe(d[`e${n}`]?.issue?.subIssues?.nodes).filter(x => x?.state === "OPEN").map(teilId)]));
}
// Inhalt aus `gh api …/contents` mit --jq '{sha, inhalt: (.content | @base64d)}'; unlesbar -> null.
export function dateiAus(stdout) {
  try {
    const j = JSON.parse(stdout), d = JSON.parse(text(j?.inhalt));
    return d && Array.isArray(d.epics) && Array.isArray(d.ohneEpic) ? { datei: d, sha: text(j.sha) || null } : null;
  } catch { return null; }
}
// Knoten-IDs der Issues eines Schritts, dann die passende Änderung.
export const idAbfrage = ids => `query {\n${reihe(ids).map((x, n) => issueSel(zerlegt(x), `n${n}`, "id")).join("\n")}\n}`;
export function idsAus(antwort, ids) {
  const d = daten(antwort), aus = Object.fromEntries(reihe(ids).map((x, n) => [x, d?.[`n${n}`]?.issue?.id ?? null]));
  return Object.values(aus).every(Boolean) ? aus : null;
}
export const schrittIds = s => [s.epic, s.issue, s.nach, s.vor].filter(Boolean);
export function aenderung(s, k) {
  const basis = `issueId: ${JSON.stringify(k[s.epic])}, subIssueId: ${JSON.stringify(k[s.issue])}`;
  if (s.art === "zuordnen") return `mutation { addSubIssue(input: {${basis}, replaceParent: ${Boolean(s.ersetzen)}}) { clientMutationId } }`;
  if (s.art === "loesen") return `mutation { removeSubIssue(input: {${basis}}) { clientMutationId } }`;
  const nachbar = s.nach ? `afterId: ${JSON.stringify(k[s.nach])}` : s.vor ? `beforeId: ${JSON.stringify(k[s.vor])}` : null;
  return nachbar && `mutation { reprioritizeSubIssue(input: {${basis}, ${nachbar}}) { clientMutationId } }`;
}

// Wo steht jedes Issue: id -> { k, eltern, p } (eltern = direktes Epic in der Gliederung oder null).
function orte(projekte) {
  const ort = new Map(), geh = (k, eltern, p) => {
    if (ort.has(id(k))) return;
    ort.set(id(k), { k, eltern, p });
    for (const x of [...reihe(k.unter), ...reihe(k.issues)]) geh(x, k, p);
  };
  for (const p of projekte) { for (const e of p.epics) geh(e, null, p); for (const i of p.ohneEpic) geh(i, null, p); }
  return ort;
}

// Auswahl (#1290): { art, projekt, epic, issue, menge }; `menge` sind die Issues, für die oben gerechnet wird. Die Liste bleibt unberührt.
export function auswahl(projekte, projekt, wahl) {
  const alle = alleIssues(projekte), ort = orte(projekte), o = wahl ? ort.get(`${text(wahl.repo)}#${String(wahl.nr ?? "")}`) : null;
  const vomProjekt = p => alleIssues([p]); // der Baum des Projekts, wie die Projektzeile: auch Teile aus fremdem Repo unter seinen Epics
  if (o?.k.epic) return { art: "epic", projekt: o.p.name, epic: id(o.k), issue: null, menge: innen(o.k) };
  if (o && o.eltern) return { art: "issue", projekt: o.p.name, epic: id(o.eltern), issue: id(o.k), menge: innen(o.eltern) };
  if (o) return { art: "issue-ohne-epic", projekt: o.p.name, epic: null, issue: id(o.k), menge: vomProjekt(o.p) };
  const g = typeof projekt === "string" ? gruppe({ repo: projekt }) : projekt ? gruppe(projekt) : null, p = g && projekte.find(x => gruppe(x) === g);
  if (p) return { art: "projekt", projekt: p.name, epic: null, issue: null, menge: vomProjekt(p) };
  return { art: "alle", projekt: null, epic: null, issue: null, menge: alle };
}

// Fortschritt eines Epics (#1290): fertig/gesamt von GitHub, Unter-Epics über ihre Blätter, „in Arbeit“ nur aus Sitzung oder offener Frage.
export function fortschritt(e, besucht = new Set()) {
  besucht.add(e);
  let fertig = e.fertig ?? 0, gesamt = e.gesamt ?? 0, arbeit = 0;
  for (const u of reihe(e.unter)) {
    if (besucht.has(u)) continue;
    const z = fortschritt(u, besucht);
    gesamt += (z.gesamt || 1) - 1; // das Unter-Epic selbst ist ein Teil; ohne Teile zählt es als ein offenes
    fertig += z.fertig; arbeit += z.inArbeit;
  }
  arbeit += reihe(e.issues).filter(i => !i.epic && (i.stand === "läuft" || i.stand === "braucht dich")).length;
  gesamt = Math.max(gesamt, fertig);
  const inArbeit = Math.min(arbeit, gesamt - fertig);
  return { fertig, inArbeit, offen: gesamt - fertig - inArbeit, gesamt };
}

// Hinweise „unvollständig“ (#1290) nur für die gezeigte Auswahl, in der Wortwahl der drei Fälle.
const SATZ = "Die Zahlen sind unvollständig.";
export function hinweiseFuer(projekte, a) {
  const p = a?.projekt != null ? projekte.find(x => x.name === a.projekt) : null;
  if (!p) return a?.art === "alle" ? projekte.flatMap(x => x.hinweise) : [];
  const satz = a.art === "epic" || a.art === "issue" ? "Die Zahlen für dieses Epic können unvollständig sein." : "Die Zahlen für dieses Projekt sind unvollständig.";
  return p.hinweise.map(h => ({ ...h, text: h.text.replace(SATZ, satz) }));
}
