// Cockpit (#1229): fasst Sitzungen, offene Epics und heute Erledigtes je Projekt zusammen. Rein, main.js zeichnet nur.
// projekte.js und lagebild.js kopiert das Einrichten aus den Mods openspec-projekte und openspec-tickets daneben.
import { projektVon, ergaenzt, OHNE_PROJEKT, gruppe, anzeigeName } from "./projekte.js";

const SCHRITTE = { CONTEXT: "Kontext", ANALYSE: "Analyse", SPEC: "Spezifikation", APPROVED: "Freigegeben", "TDD-RED": "Tests",
  IMPLEMENT: "Bau", ADVERSARY: "Gegenprüfung", VALIDATE: "Abnahme", SHIP: "Auslieferung", DEPLOY: "Auslieferung" };
const EINZELN = 24; // bis dahin ein Feld je Schritt, darüber je Zustand ein Balken
const text = x => (typeof x === "string" ? x : ""), reihe = x => (Array.isArray(x) ? x : []);

export const ABFRAGE = seit => `query {
  epics: search(query: "user:henemm label:epic state:open is:issue sort:updated-desc", type: ISSUE, first: 50) {
    nodes { ... on Issue { number title repository { name } subIssues(first: 100) { nodes { number title state repository { name } } } } } }
  heute: search(query: "user:henemm is:issue reason:completed closed:>=${seit}", type: ISSUE, first: 100) {
    nodes { ... on Issue { number title closedAt repository { name } } } }
  repos: repositoryOwner(login: "henemm") { repositories(first: 100, orderBy: {field: PUSHED_AT, direction: DESC}) { nodes { name } } }
}`;

export function tagesbeginn(jetzt) { const d = new Date(jetzt); d.setHours(0, 0, 0, 0); return d.toISOString().slice(0, 19) + "Z"; }

// Antwort von GitHub zu { epics, heute, repos }; unlesbar -> null.
export function ausGithub(antwort) {
  let d;
  try { d = JSON.parse(antwort).data; } catch { return null; }
  if (!Array.isArray(d?.epics?.nodes) || !Array.isArray(d?.heute?.nodes)) return null;
  const gut = k => Number.isInteger(k?.number) && Boolean(text(k.repository?.name));
  const epics = d.epics.nodes.filter(gut).map(k => ({ repo: k.repository.name, nr: String(k.number), titel: kurz(k.title),
    teile: reihe(k.subIssues?.nodes).filter(t => Number.isInteger(t?.number))
      .map(t => ({ nr: String(t.number), titel: text(t.title), fertig: t.state === "CLOSED", repo: text(t.repository?.name) || k.repository.name })) }));
  const teil = new Set(epics.flatMap(e => e.teile.map(t => `${t.repo}#${t.nr}`)));
  return {
    epics: epics.filter(e => !teil.has(`${e.repo}#${e.nr}`)),
    heute: d.heute.nodes.filter(gut).map(k => ({ repo: k.repository.name, nr: String(k.number), titel: text(k.title), um: Date.parse(k.closedAt) || 0 }))
      .sort((a, b) => b.um - a.um),
    repos: reihe(d.repos?.repositories?.nodes).map(r => text(r?.name)).filter(Boolean),
  };
}
const kurz = titel => text(titel).replace(/^epic:\s*/i, "");
export function uhr(ms) { const d = new Date(ms), z = n => String(n).padStart(2, "0"); return `${z(d.getHours())}:${z(d.getMinutes())}`; }

function projektname(labels, cwd, vorsatz, rechnerJson, home) {
  const name = projektVon(labels, cwd, vorsatz, rechnerJson, home);
  if (name !== OHNE_PROJEKT) return name;
  return cwd.match(/^\/(?:home|Users)\/[^/]+\/(?:Developer\/)?([^/]+)/)?.[1] ?? name; // Benutzerordner eines anderen Rechners
}

function rechnername(vorsatz, rechnerJson) {
  if (!vorsatz) return "dieser Mac";
  let daten = {};
  try { daten = JSON.parse(rechnerJson) ?? {}; } catch { daten = {}; }
  const passt = ([name, e]) => [name, e?.ssh].some(n => text(n).toLowerCase() === vorsatz.toLowerCase());
  return Object.entries(daten).find(passt)?.[0] ?? (vorsatz === "rennwienix" ? "Server" : vorsatz);
}

// Claude-Sitzungen aller Rechner, ohne Teilagenten und Shells. `repoVon(vorsatz, cwd)`: GitHub-Repo der Arbeitskopie (#1264).
export function sitzungen(agents, terminals, panes, rechnerJson, home, repoVon = () => null) {
  const claude = s => s.terminal && !s.terminal.parent && (s.agent.app === "claude-code"
    || reihe(s.terminal.argv).some(x => /(^|\/)claude$/.test(text(x))));
  return ergaenzt(agents, terminals, panes).filter(claude).map(({ agent, terminal }) => {
    const labels = terminal.labels ?? {}, address = agent.address, schnitt = address.lastIndexOf("/");
    const vorsatz = schnitt > 0 ? address.slice(0, schnitt) : "", step = text(labels["openspec.step"]);
    const name = [agent.pane_name, agent.space_name, agent.title].map(n => text(n).trim()).find(Boolean) ?? "Sitzung";
    const ticket = text(labels["openspec.ticket"]).replace(/^.*#/, "").trim() || (name.match(/^#(\d+)/)?.[1] ?? "");
    return { address, pane: agent.pane ?? null, status: text(agent.status), since: agent.since ?? null, terminal, ticket,
      titel: name.replace(/^#\d+\s*/, "") || name, schritt: SCHRITTE[step] ?? step, rechner: rechnername(vorsatz, rechnerJson), bereich: text(agent.space_name).trim(),
      projekt: projektname(labels, text(terminal.cwd), vorsatz, rechnerJson, home), repo: repoVon(vorsatz, text(terminal.cwd)) || null };
  });
}

function strecke(schritte) {
  const reihenfolge = ["fertig", "steht", "wartet", "laeuft", "offen"];
  const zahl = reihenfolge.map(zustand => ({ zustand, n: schritte.filter(s => s.zustand === zustand).length })).filter(g => g.n);
  return schritte.length > EINZELN ? zahl : zahl.flatMap(g => Array.from({ length: g.n }, () => ({ zustand: g.zustand, n: 1 })));
}

function vorhabenVon(epics, wartet, eigene) {
  const zustand = t => {
    if (t.fertig) return "fertig";
    const w = wartet.find(x => x.ticket === t.nr);
    return w ? (w.steht ? "steht" : "wartet") : eigene.some(s => s.ticket === t.nr && s.status === "working") ? "laeuft" : "offen";
  };
  const aktiv = e => eigene.some(s => s.ticket && (s.ticket === e.nr || e.teile.some(t => t.nr === s.ticket && !t.fertig)));
  return epics.map(e => {
    const schritte = e.teile.map(t => ({ ...t, zustand: zustand(t) }));
    return { nr: e.nr, titel: e.titel, aktiv: aktiv(e), fertig: schritte.filter(s => s.zustand === "fertig").length, gesamt: schritte.length,
      schritte, strecke: strecke(schritte), naechstes: schritte.find(s => s.zustand === "offen" && !eigene.some(x => x.ticket === s.nr)) ?? null };
  }).sort((a, b) => b.aktiv - a.aktiv || (b.gesamt > b.fertig) - (a.gesamt > a.fertig)); // sonst zuletzt geändert zuerst
}

const ZUSTAND = { wartet: "wartet auf dich", laeuft: "läuft", fertig: "heute fertig geworden", ruht: "ruht" };
const RANG = { wartet: 0, steht: 0, laeuft: 1, fertig: 2, ruht: 3 };

// Arbeitende Sitzungen; bei einer Übergabe arbeiten kurz zwei am selben Ticket, es gilt die jüngste.
function laufende(alle) {
  const arbeitet = alle.filter(s => s.status === "working"), seit = s => s.terminal.created_ms ?? 0;
  const juenger = (a, b) => seit(a) - seit(b) || (a.address > b.address ? 1 : -1);
  return arbeitet.filter(s => !s.ticket || !arbeitet.some(a => a !== s && a.ticket === s.ticket && gruppe(a) === gruppe(s) && juenger(a, s) > 0));
}

// Anzeigename der Gruppe, sonst häufigster Ordnername der Sitzungen, sonst der gemerkte, sonst der Repo-Name (#1264).
function anzeigename(p, gemerkt) {
  const eigen = [p.repo, p.name, ...p.sitzungen.map(s => s.projekt)].find(n => n && anzeigeName(n) !== n);
  if (eigen) return anzeigeName(eigen); // Anzeigename aus rechner.json
  const zahl = new Map();
  for (const s of p.sitzungen) if (s.projekt !== OHNE_PROJEKT) zahl.set(s.projekt, (zahl.get(s.projekt) ?? 0) + 1); // der Platzhalter ist kein Name (#1244)
  const haeufig = [...zahl].reduce((a, b) => (b[1] > a[1] ? b : a), [null, 0])[0];
  const alt = p.repo && text(gemerkt?.[p.repo]);
  return haeufig ?? ((alt && alt !== OHNE_PROJEKT && alt) || p.repo || p.name);
}

// Alles, was das Cockpit zeigt: { zahlen, projekte, rechner, namen }. `stapel` ist die Liste aus entscheidungen.js.
// Eine Zeile je Gruppe (#1264); `gemerkt` und `namen`: { repo: zuletzt gesehener Ordnername }.
export function cockpit(alle, stapel, github, gemerkt = {}) {
  const tabelle = new Map();
  const von = x => {
    const k = gruppe(x);
    if (!tabelle.has(k)) tabelle.set(k, { name: text(x.repo || x.projekt), repo: null, epics: [], sitzungen: [], wartet: [], heute: [] });
    const p = tabelle.get(k);
    p.repo ??= x.repo || null;
    return p;
  };
  for (const s of alle) von(s).sitzungen.push(s);
  for (const x of stapel) von(x).wartet.push(x);
  for (const e of github?.epics ?? []) von(e).epics.push(e);
  for (const h of github?.heute ?? []) von(h).heute.push(h);
  const namen = {};
  const projekte = [...tabelle.values()].map(p => {
    const name = anzeigename(p, gemerkt);
    if (p.repo && p.sitzungen.length && name !== OHNE_PROJEKT) namen[p.repo] = name;
    const laeuft = laufende(p.sitzungen), aeltestes = p.wartet.find(x => x.steht);
    const zustand = aeltestes ? "steht" : p.wartet.length ? "wartet" : laeuft.length ? "laeuft" : p.heute.length ? "fertig" : "ruht";
    return { name, repo: p.repo, zustand, zustandText: aeltestes ? `steht ${aeltestes.dauer}` : ZUSTAND[zustand], wartet: p.wartet, laeuft,
      sitzungen: p.sitzungen, heute: p.heute, vorhaben: vorhabenVon(p.epics, p.wartet, p.sitzungen) };
  }).sort((a, b) => RANG[a.zustand] - RANG[b.zustand] || (a.name.toLowerCase() < b.name.toLowerCase() ? -1 : 1));
  const laufend = laufende(alle), rechner = new Map();
  for (const s of laufend) rechner.set(s.rechner, (rechner.get(s.rechner) ?? 0) + 1);
  const summe = f => projekte.flatMap(p => p.vorhaben).reduce((n, v) => n + v[f], 0);
  return { projekte, namen, rechner: [...rechner].map(([name, n]) => ({ name, n })), zahlen: [
    { id: "wartet", n: stapel.length, text: stapel.length === 1 ? "braucht dich" : "brauchen dich" },
    { id: "steht", n: stapel.filter(x => x.steht).length, text: "davon steht" },
    { id: "laeuft", n: laufend.length, text: laufend.length === 1 ? "läuft" : "laufen" },
    { id: "heute", n: github ? github.heute.length : null, text: "heute fertig" },
    { id: "offen", n: github ? summe("fertig") : null, text: `von ${summe("gesamt")} Teilaufgaben`, zusatz: "fertig, in offenen Vorhaben" },
  ] };
}

// Klick auf eine Zahl: nur die passenden Projekte.
export function gefiltert(projekte, filter) {
  const passt = { wartet: p => p.wartet.length, steht: p => p.wartet.some(x => x.steht), laeuft: p => p.laeuft.length,
    heute: p => p.heute.length, offen: p => p.vorhaben.some(v => v.gesamt > v.fertig) }[filter];
  return passt ? projekte.filter(passt) : projekte;
}

// Nur Kacheln mit Treffern lassen sich einschalten; die aktive lässt sich immer abschalten.
export const waehlbar = (z, aktiv) => z.id === aktiv || (typeof z.n === "number" && z.n > 0);

// Wirksame Auswahl: ohne Treffer gelten wieder alle Projekte.
export function auswahl(projekte, filter) {
  const liste = gefiltert(projekte, filter);
  return filter && liste.length ? { filter, liste } : { filter: null, liste: projekte };
}

// Letzte Textausgabe einer Sitzung vom Bildschirm, höchstens drei Zeilen.
export function letzteAusgabe(bildschirm) {
  const zeilen = text(bildschirm).split("\n"), i = zeilen.findLastIndex(z => /^\s*⏺\s/.test(z));
  if (i < 0) return "";
  const ende = zeilen.findIndex((z, k) => k > i && !z.trim());
  return zeilen.slice(i, Math.min(i + 3, ende < 0 ? Infinity : ende)).map(z => z.replace(/^\s*⏺\s*/, "").trim()).join("\n");
}

// Neu gewähltes Terminal (Mitteilung, Suche, neuer Tab) gehört nach vorn. Verschwand das alte nur, bleibt die Übersicht.
export const nachVorn = (vorher, fokus, terminals) => Boolean(vorher && fokus && vorher !== fokus && terminals.some(t => t.address === vorher && t.state === "live"));
