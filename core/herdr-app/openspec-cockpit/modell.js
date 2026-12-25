// Cockpit (#1229): fasst Sitzungen, offene Epics und heute Erledigtes je Projekt zusammen. Rein, main.js zeichnet nur.
// projekte.js und lagebild.js kopiert das Einrichten aus den Mods openspec-projekte und openspec-tickets daneben.
import { projektVon, ergaenzt, OHNE_PROJEKT, gruppe, anzeigeName } from "./projekte.js";
import { fortschritt } from "./backlog.js";
import { balken } from "./balken.js";
import { dauer } from "./entscheidungen.js";

const SCHRITTE = { CONTEXT: "Kontext", ANALYSE: "Analyse", SPEC: "Spezifikation", APPROVED: "Freigegeben", "TDD-RED": "Tests",
  IMPLEMENT: "Bau", ADVERSARY: "Gegenprüfung", VALIDATE: "Abnahme", SHIP: "Auslieferung", DEPLOY: "Auslieferung" };
const text = x => (typeof x === "string" ? x : ""), reihe = x => (Array.isArray(x) ? x : []);

export const ABFRAGE = seit => `query {
  epics: search(query: "user:henemm label:epic state:open is:issue sort:updated-desc", type: ISSUE, first: 50) {
    nodes { ... on Issue { number title body repository { name } subIssues(first: 100) { nodes { number title state repository { name } } } } } }
  heute: search(query: "user:henemm is:issue reason:completed closed:>=${seit}", type: ISSUE, first: 100) {
    nodes { ... on Issue { number title closedAt repository { name } } } }
  repos: repositoryOwner(login: "henemm") { repositories(first: 100, orderBy: {field: PUSHED_AT, direction: DESC}) { nodes { name isArchived } } }
}`;

export function tagesbeginn(jetzt) { const d = new Date(jetzt); d.setHours(0, 0, 0, 0); return d.toISOString().slice(0, 19) + "Z"; }

// Antwort von GitHub zu { epics, heute, repos, archiviert }; unlesbar -> null. Ohne Repo-Auskunft ist keines archiviert (#1373).
export function ausGithub(antwort) {
  let d;
  try { d = JSON.parse(antwort).data; } catch { return null; }
  if (!Array.isArray(d?.epics?.nodes) || !Array.isArray(d?.heute?.nodes)) return null;
  const gut = k => Number.isInteger(k?.number) && Boolean(text(k.repository?.name));
  const epics = d.epics.nodes.filter(gut).map(k => ({ repo: k.repository.name, nr: String(k.number), titel: kurz(k.title), ziel: text(k.body).match(/\*\*Ziel:\*\*[ \t]*([^\n]*)/)?.[1].trim() ?? "",
    teile: reihe(k.subIssues?.nodes).filter(t => Number.isInteger(t?.number))
      .map(t => ({ nr: String(t.number), titel: text(t.title), fertig: t.state === "CLOSED", repo: text(t.repository?.name) || k.repository.name })) }));
  const teil = new Set(epics.flatMap(e => e.teile.map(t => `${t.repo}#${t.nr}`)));
  for (const e of epics) e.unter = epics.filter(u => u !== e && e.teile.some(t => t.repo === u.repo && t.nr === u.nr)); // Unter-Epics bleiben (#1282)
  return {
    epics: epics.filter(e => !teil.has(`${e.repo}#${e.nr}`)),
    heute: d.heute.nodes.filter(gut).map(k => ({ repo: k.repository.name, nr: String(k.number), titel: text(k.title), um: Date.parse(k.closedAt) || 0 }))
      .sort((a, b) => b.um - a.um),
    repos: reihe(d.repos?.repositories?.nodes).map(r => text(r?.name)).filter(Boolean),
    archiviert: reihe(d.repos?.repositories?.nodes).filter(r => r?.isArchived === true).map(r => text(r.name)).filter(Boolean),
  };
}
const kurz = titel => text(titel).replace(/^epic:\s*/i, "");
export function uhr(ms) { const d = new Date(ms), z = n => String(n).padStart(2, "0"); return `${z(d.getHours())}:${z(d.getMinutes())}`; }

function projektname(labels, cwd, vorsatz, rechnerJson, home) {
  const name = projektVon(labels, cwd, vorsatz, rechnerJson, home);
  if (name !== OHNE_PROJEKT) return name;
  return cwd.match(/^\/(?:home|Users)\/[^/]+\/(?:Developer\/)?([^/]+)/)?.[1] ?? name; // Benutzerordner eines anderen Rechners
}

// „Server“ ist nur der Schlüssel der Rechnerliste; angezeigt wird der Name des Rechners (#1532).
export const rechnerAnzeige = name => (name === "Server" ? "rennwienix" : name);

function rechnername(vorsatz, rechnerJson) {
  if (!vorsatz) return "dieser Mac";
  let daten = {};
  try { daten = JSON.parse(rechnerJson) ?? {}; } catch { daten = {}; }
  const passt = ([name, e]) => [name, e?.ssh].some(n => text(n).toLowerCase() === vorsatz.toLowerCase());
  return rechnerAnzeige(Object.entries(daten).find(passt)?.[0] ?? vorsatz);
}

// Claude-Sitzungen aller Rechner, ohne Teilagenten und Shells. `repoVon(vorsatz, cwd)`: GitHub-Repo der Arbeitskopie (#1264).
export function sitzungen(agents, terminals, panes, rechnerJson, home, repoVon = () => null) {
  const claude = s => s.terminal && !s.terminal.parent && (s.agent.app === "claude-code"
    || reihe(s.terminal.argv).some(x => /(^|\/)claude$/.test(text(x)))
    || text(s.terminal.labels?.["openspec.rolle"]) === "leitstand" // #1565: Leitstand aus der Vorlage (`sh -c "claude …"`)
    || reihe(s.terminal.argv).some(x => /(^|[\s\/'"])claude(\s|$)/.test(text(x))));
  return ergaenzt(agents, terminals, panes).filter(claude).map(({ agent, terminal }) => {
    const labels = terminal.labels ?? {}, address = agent.address, schnitt = address.lastIndexOf("/");
    const vorsatz = schnitt > 0 ? address.slice(0, schnitt) : "", step = text(labels["openspec.step"]);
    const name = [agent.pane_name, agent.space_name, agent.title].map(n => text(n).trim()).find(Boolean) ?? "Sitzung";
    const ticket = text(labels["openspec.ticket"]).replace(/^.*#/, "").trim() || (name.match(/^#(\d+)/)?.[1] ?? "");
    return { address, pane: agent.pane ?? null, status: text(agent.status), since: agent.since ?? null, terminal, ticket, name, // name: Ticketnummer der Leiste (#1367)
      titel: name.replace(/^#\d+\s*/, "") || name, schritt: SCHRITTE[step] ?? step, rechner: rechnername(vorsatz, rechnerJson), bereich: text(agent.space_name).trim(),
      projekt: projektname(labels, text(terminal.cwd), vorsatz, rechnerJson, home), repo: repoVon(vorsatz, text(terminal.cwd)) || null };
  });
}

// Epic-Zeilen (#1282): Epic, direkt danach seine Unter-Epics. Frage und Sitzung gehören zum Epic ihres Tickets (Epic selbst oder offenes Teil).
// „In Arbeit“ nur aus laufender Sitzung; eine Frage zählt als offen und steht im Hilfetext.
function epicZeilen(epics, wartet, laeuft, eigene, auftraege = []) {
  const zustand = t => {
    if (t.fertig) return "fertig";
    const w = wartet.find(x => x.ticket === t.nr);
    return w ? (w.steht ? "steht" : "wartet") : laeuft.some(s => s.ticket === t.nr) ? "laeuft" : "offen";
  };
  const stand = t => { // #1317: Stand, Phase und Wer je Issue; Phase nur aus einer Sitzung am Issue
    const w = t.fertig ? null : wartet.find(x => x.ticket === t.nr), l = t.fertig || w ? null : laeuft.find(s => s.ticket === t.nr);
    const s = l ?? w?.sitzung ?? null;
    return { stand: t.fertig ? "fertig" : w ? "wartet" : l ? "laeuft" : "offen", phase: text(s?.schritt), wer: l ? { rechner: l.rechner, since: l.since } : null };
  };
  const fuer = (e, besucht) => { // Eingabe für fortschritt(): Unter-Epics über ihre Blätter, wie im Backlog
    besucht.add(e);
    const unter = e.unter.filter(u => !besucht.has(u));
    return { fertig: e.teile.filter(t => t.fertig).length, gesamt: e.teile.length, unter: unter.map(u => fuer(u, besucht)),
      issues: e.teile.filter(t => !t.fertig && laeuft.some(s => s.ticket === t.nr)).map(t => ({ stand: "läuft", epic: e.unter.some(u => u.nr === t.nr) })) };
  };
  const auftrag = nr => auftraege.some(a => a.nr === nr);
  const zeile = (e, tiefe) => {
    const schritte = e.teile.map(t => ({ ...t, zustand: zustand(t), ...stand(t) }));
    const beauftragt = auftrag(e.nr) || (tiefe === 0 && e.teile.some(t => !t.fertig && !e.unter.some(u => u.nr === t.nr) && auftrag(t.nr))); // #1334: Epic oder offenes Teil führend
    return { nr: e.nr, titel: e.titel, tiefe, ziel: e.ziel ?? "", ...fortschritt(fuer(e, new Set())), schritte, wartet: [], laeuft: [], aktiv: false, beauftragt,
      naechstes: schritte.find(s => s.zustand === "offen" && !e.unter.some(u => u.nr === s.nr) && !eigene.some(x => x.ticket === s.nr)) ?? null, epic: e };
  };
  const gruppe = (e, tiefe, besucht) => (besucht.has(e) ? [] : (besucht.add(e), [zeile(e, tiefe), ...e.unter.flatMap(u => gruppe(u, tiefe + 1, besucht))]));
  const gruppen = epics.map(e => gruppe(e, 0, new Set())), zeilen = gruppen.flat(), ohneEpic = { wartet: [], laeuft: [] };
  const zu = (tickets, x, art) => {
    const z = zeilen.find(r => tickets.includes(r.nr)) ?? zeilen.find(r => r.epic.teile.some(t => !t.fertig && tickets.includes(t.nr)));
    (z ?? ohneEpic)[art].push(x);
  };
  for (const x of wartet) zu([x.ticket, ...reihe(x.tickets)].filter(Boolean), x, "wartet");
  for (const s of laeuft) zu(s.ticket ? [s.ticket] : [], s, "laeuft");
  for (const z of zeilen) { z.aktiv = z.wartet.length + z.laeuft.length > 0; delete z.epic; z.sitzungenAnzahl = z.laeuft.length; z.fragenAnzahl = z.wartet.length; }
  for (const g of gruppen) for (const z of g.slice(1)) { g[0].sitzungenAnzahl += z.laeuft.length; g[0].fragenAnzahl += z.wartet.length; } // #1334: Unter-Epics zählen beim Epic darüber
  const aktiv = g => g.some(z => z.aktiv), offen = g => g[0].gesamt > g[0].fertig, auf = g => g.some(z => z.beauftragt);
  gruppen.sort((a, b) => auf(b) - auf(a) || aktiv(b) - aktiv(a) || offen(b) - offen(a)); // beauftragte zuerst (#1334), sonst zuletzt geändert zuerst
  return { zeilen: gruppen.flat(), gruppen, ohneEpic };
}

// Zwei Zeilen je Projektblock (#1371): beauftragt vor Frage vor arbeitender Sitzung, sonst bisherige Reihenfolge (stabil).
// „Ohne Epic“ belegt die zweite Zeile, ohne Epics die erste. Die Fußzeile zählt die übrigen Epics samt Unter-Epics;
// „davon M mit Frage“ zählt verdeckte Epics mit eigener Frage, deren Epic darüber auch verdeckt ist.
export function zweiZeilen(epics, ohneEpic) {
  const rang = z => (z.beauftragt ? 0 : z.fragenAnzahl ? 1 : z.sitzungenAnzahl ? 2 : 3), ohne = ohneEpic.wartet.length + ohneEpic.laeuft.length > 0;
  const sichtbar = epics.map((z, i) => [rang(z), i, z]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).slice(0, ohne ? 1 : 2).map(x => x[2]);
  const gezeigt = new Set(sichtbar), oben = i => epics.slice(0, i).findLast(x => x.tiefe < epics[i].tiefe), weitere = epics.length - sichtbar.length;
  const fragen = epics.filter((z, i) => !gezeigt.has(z) && z.wartet.length > 0 && !gezeigt.has(oben(i))).length;
  const fussText = !weitere ? "Alle Epics sichtbar" : (weitere === 1 ? "+ 1 weiteres Epic" : `+ ${weitere} weitere Epics`) + (fragen ? ` · davon ${fragen} mit Frage` : "");
  return { sichtbar, zwei: ohne ? [...sichtbar, ohneEpic] : sichtbar, weitere, fussText };
}

const ruhText = n => `ruht · ${n === 0 ? "kein Epic offen" : n === 1 ? "1 Epic, nicht in Arbeit" : `${n} Epics, keines in Arbeit`}`;

// Klartext zum Balken einer Epic-Zeile (#1282): Zahlen aus balken(), dazu die Fragen; danach die Legende.
export function epicHilfe(z) {
  const k = balken(z), w = reihe(z.wartet).length;
  if (z.gesamt > 0 && z.fertig === z.gesamt) return [`${z.fertig} fertig. Das Epic selbst ist noch offen.`, k.hilfe[1]];
  return [k.hilfe[0] + (w ? `, davon wartet ${w} auf dich` : ""), k.hilfe[1]];
}

// Stand eines Issues in Klartext (#1317).
// Phasenspur (#1317, #1600): acht Segmente von „Kontext“ bis „Abnahme“; „Auslieferung“ füllt alle. -1, wenn die Phase unbekannt ist.
export const SPUR = ["Kontext", "Analyse", "Spezifikation", "Freigegeben", "Tests", "Bau", "Gegenprüfung", "Abnahme"];
export const spurStand = phase => (phase === "Auslieferung" ? SPUR.length - 1 : SPUR.indexOf(text(phase)));

export const standText = i => (i.stand === "wartet" ? (i.phase ? `wartet auf dich · ${i.phase}` : "wartet auf dich") : i.stand === "laeuft" ? (i.phase || "läuft") : i.stand);

const ZUSTAND = { wartet: "wartet auf dich", laeuft: "läuft", fertig: "heute fertig geworden", ruht: "ruht" };
const RANG = { wartet: 0, steht: 0, laeuft: 1, fertig: 2, ruht: 3 };

// Arbeitende Sitzungen; bei einer Übergabe arbeiten kurz zwei am selben Ticket, es gilt die jüngste.
// Wer mit seiner Frage beim Leitstand wartet (`amLeitstand`, #1378 F004), gilt als in Arbeit, nur ohne Karte.
function laufende(alle, amLeitstand) {
  const arbeitet = alle.filter(s => s.status === "working" || amLeitstand?.has(s.address)), seit = s => s.terminal.created_ms ?? 0;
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
// `auftraege` aus beauftragt() (#1334): Projekte mit beauftragtem Epic stehen oben.
export function cockpit(alle, stapel, github, gemerkt = {}, auftraege = [], amLeitstand = null) {
  const weg = new Set(reihe(github?.archiviert).map(r => text(r).toLowerCase())), da = x => !weg.has(text(x.repo || x.projekt || x.name).toLowerCase()); // archivierte Repos fehlen überall, je Repo, nicht je Gruppe (#1373)
  if (weg.size) [alle, stapel, github] = [alle.filter(da), stapel.filter(da), { ...github, epics: github.epics.filter(da), heute: github.heute.filter(da) }];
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
  const namen = {}, erste = new Map(); // #1334: Auftrag ohne Projekt/Repo gilt nur in der ersten Gruppe mit dieser Epic-Nummer
  for (const a of reihe(auftraege)) if (!a.repo && !a.projekt) erste.set(a, [...tabelle.values()].find(p => hatNummer(p.epics, a.nr)));
  const projekte = [...tabelle.values()].map(p => {
    const name = anzeigename(p, gemerkt);
    if (p.repo && p.sitzungen.length && name !== OHNE_PROJEKT) namen[p.repo] = name;
    const laeuft = laufende(p.sitzungen, amLeitstand), aeltestes = p.wartet.find(x => x.steht);
    const fuer = reihe(auftraege).filter(a => (a.repo ? a.repo === p.repo : a.projekt ? [name, p.repo].some(n => gleich(n, a.projekt)) : erste.get(a) === p));
    const { zeilen, ohneEpic } = epicZeilen(p.epics, p.wartet, laeuft, p.sitzungen, fuer), ruht = !p.wartet.length && !laeuft.length;
    const zustand = aeltestes ? "steht" : p.wartet.length ? "wartet" : laeuft.length ? "laeuft" : p.heute.length ? "fertig" : "ruht";
    return { name, repo: p.repo, zustand, zustandText: aeltestes ? `steht ${aeltestes.dauer}` : ZUSTAND[zustand], wartet: p.wartet, laeuft, beauftragt: zeilen.filter(z => z.beauftragt).length,
      sitzungen: p.sitzungen, heute: p.heute, epics: zeilen, ...zweiZeilen(zeilen, ohneEpic), ohneEpic, ruhText: ruht ? ruhText(zeilen.filter(z => !z.tiefe).length) : null };
  }).sort((a, b) => (b.beauftragt > 0) - (a.beauftragt > 0) || RANG[a.zustand] - RANG[b.zustand] || (a.name.toLowerCase() < b.name.toLowerCase() ? -1 : 1));
  const laufend = laufende(alle, amLeitstand), rechner = new Map();
  for (const s of laufend) rechner.set(s.rechner, (rechner.get(s.rechner) ?? 0) + 1);
  const zeilen = projekte.flatMap(p => p.epics), summe = f => zeilen.filter(z => !z.tiefe).reduce((n, v) => n + v[f], 0); // Unter-Epics stecken im Epic
  return { projekte, namen, rechner: [...rechner].map(([name, n]) => ({ name, n })), zahlen: [
    { id: "wartet", n: stapel.length, text: stapel.length === 1 ? "braucht dich" : "brauchen dich" },
    { id: "steht", n: stapel.filter(x => x.steht).length, text: "davon steht" },
    { id: "laeuft", n: laufend.length, text: laufend.length === 1 ? "läuft" : "laufen" },
    { id: "heute", n: github ? github.heute.length : null, text: "heute fertig" },
    { id: "offen", n: github ? summe("fertig") : null, text: `von ${summe("gesamt")} fertig`, zusatz: `in ${zeilen.filter(z => !z.tiefe).length} offenen Epics` },
  ] };
}

// „Stand des Projekts“ einer Leitstand-Sitzung (#1367, Entwurf B): zuerst was wartet (Ticket, Wartedauer), dann was läuft
// (Ticket, Schritt), darunter die Epics mit Fortschritt. `bild` aus cockpit(), `s` die Leitstand-Sitzung.
export function projektStand(bild, s) {
  const p = reihe(bild?.projekte).find(q => q.sitzungen.some(x => x.address === s?.address));
  const teile = reihe(p?.epics).flatMap(z => z.schritte), titel = (nr, sonst) => teile.find(t => t.nr === nr)?.titel || text(sonst);
  const wartet = reihe(p?.wartet).map(x => ({ nr: x.ticket, titel: titel(x.ticket, x.sitzung?.titel), dauer: text(x.dauer).replace(/^seit\s+/, "") }));
  const laeuft = reihe(p?.laeuft).filter(x => x.terminal?.labels?.["openspec.rolle"] !== "leitstand")
    .map(x => ({ nr: x.ticket, titel: titel(x.ticket, x.titel), schritt: x.schritt }));
  return { projekt: p?.name ?? text(s?.projekt), wartetKopf: `Wartet auf dich · ${wartet.length}`, wartet, laeuftKopf: `Läuft · ${laeuft.length}`, laeuft,
    epics: reihe(p?.epics).filter(z => !z.tiefe).map(z => ({ nr: z.nr, titel: z.titel, fertig: z.fertig, gesamt: z.gesamt, text: `${z.fertig} von ${z.gesamt} fertig` })) };
}

// Epic selbst oder offenes Teil (kein Unter-Epic) mit dieser Nummer, wie epicZeilen() „beauftragt“ prüft.
const hatNummer = (epics, nr) => epics.some(e => e.nr === nr || e.teile.some(t => !t.fertig && t.nr === nr && !e.unter.some(u => u.nr === t.nr)));

const gleich = (a, b) => Boolean(text(a)) && text(a).toLowerCase() === text(b).toLowerCase();

// Beauftragte Epics aus Terminal-Labels (#1334), nur lebende Terminals: Leitstand (Rolle, Stand als Nummer oder Liste, Projekt), Dirigent (<Repo>#<Epic>).
export function beauftragt(terminals) {
  const erg = [];
  for (const t of reihe(terminals)) {
    const l = t?.labels ?? {};
    if (t?.state !== "live") continue;
    if (text(l["openspec.rolle"]).trim()) for (const nr of text(l["openspec.stand"]).split(/[\s,]+/).filter(n => /^\d+$/.test(n)))
      erg.push({ nr, projekt: text(l["openspec.projekt"]).trim() || null, repo: null });
    const d = text(l["openspec.dirigent"]).trim().match(/^(.+)#(\d+)$/);
    if (d) erg.push({ nr: d[2], projekt: null, repo: d[1] });
  }
  return erg;
}

// Kopfzeile der Landkarte (#1334) aus denselben Zeilen wie die Liste; `projektName` schränkt auf ein Projekt ein.
export function landkartenKopf(bild, projektName = null) {
  const projekte = reihe(bild?.projekte).filter(p => !projektName || gleich(projektName, p.name) || gleich(projektName, p.repo));
  const zeilen = projekte.flatMap(p => p.epics).filter(z => !z.tiefe), summe = f => zeilen.reduce((n, z) => n + z[f], 0);
  const auf = zeilen.filter(z => z.beauftragt), n = auf.length, a = auf.filter(z => z.sitzungenAnzahl > 0).length;
  const auftrag = !n ? "" : n === 1 && a === 1 ? "1 Epic beauftragt, daran wird gearbeitet"
    : !a ? `${n === 1 ? "1 Epic" : `${n} Epics`} beauftragt, noch ohne Sitzung` : `${n} Epics beauftragt, an ${a} wird gearbeitet`;
  return { auftrag, offen: zeilen.length === 1 ? "1 offenes Epic" : `${zeilen.length} offene Epics`, fertig: `${summe("fertig")} von ${summe("gesamt")} Issues fertig` };
}

// Zeilen eines Epics samt seiner Unter-Epics (folgende Zeilen mit größerer Tiefe).
function epicGruppe(zeilen, nr) {
  const i = zeilen.findIndex(z => z.nr === String(nr));
  if (i < 0) return [];
  const ende = zeilen.findIndex((z, k) => k > i && z.tiefe <= zeilen[i].tiefe);
  return zeilen.slice(i, ende < 0 ? undefined : ende);
}

// Leiste „Jetzt gerade“ (#1334) je Auswahl { projekt?, epic? }; was außerhalb liegt, zählt als „Anderswo“, nichts geht verloren.
export function jetztGerade(bild, wahl = {}) {
  const projekte = reihe(bild?.projekte), w = wahl ?? {};
  const arbeit = l => l.filter(s => s.terminal?.labels?.["openspec.rolle"] !== "leitstand"); // Leitstand ist keine Arbeit (#1490)
  const teil = (p, zeilen, ohne) => ({ p, zeilen, wartet: [...zeilen.flatMap(z => z.wartet), ...(ohne?.wartet ?? [])], laeuft: arbeit([...zeilen.flatMap(z => z.laeuft), ...(ohne?.laeuft ?? [])]) });
  const gesamt = projekte.map(p => teil(p, p.epics, p.ohneEpic));
  const innen = projekte.filter(p => !w.projekt || gleich(w.projekt, p.name) || gleich(w.projekt, p.repo))
    .map(p => (w.epic ? teil(p, epicGruppe(p.epics, w.epic), null) : teil(p, p.epics, p.ohneEpic))).filter(x => !w.epic || x.zeilen.length);
  // Titel aus GitHub statt Sitzungsname; Namen von Arbeitskopien nie zeigen (#1490)
  const titel = new Map(projekte.flatMap(p => p.epics.flatMap(z => z.schritte.map(t => [String(t.nr), t.titel]))));
  const kopie = n => /^[a-z0-9_]+(-[a-z0-9_]+)+$/.test(text(n));
  const benannt = s => ({ ...s, titel: titel.get(String(s.ticket)) || (kopie(s.titel) ? (s.ticket ? `#${s.ticket}` : "einer Sitzung") : s.titel) });
  const braucht = innen.flatMap(x => x.wartet), laeuft = innen.flatMap(x => x.laeuft).map(benannt);
  const quelle = x => (w.epic ? x.zeilen.slice(0, 1) : w.projekt ? x.zeilen.filter(z => z.aktiv) : x.zeilen.filter(z => !z.tiefe && z.beauftragt));
  const naechstes = innen.flatMap(x => quelle(x).filter(z => z.naechstes).map(z => ({ projekt: x.p.name, epic: z.titel, nr: z.naechstes.nr, titel: z.naechstes.titel })));
  const heute = innen.flatMap(x => {
    if (!w.epic) return x.p.heute;
    const nrn = new Set(x.zeilen.flatMap(z => z.schritte.map(s => s.nr)));
    return x.p.heute.filter(h => nrn.has(h.nr));
  });
  const rechner = new Map();
  for (const s of laeuft) rechner.set(s.rechner, (rechner.get(s.rechner) ?? 0) + 1);
  const zahl = (l, f) => l.reduce((n, x) => n + x[f].length, 0);
  const n = projekte.flatMap(p => p.epics).filter(z => !z.tiefe && z.beauftragt).length;
  return { braucht, laeuft, naechstes, heute, rechner: [...rechner].map(([name, k]) => ({ name, n: k })),
    anderswo: { fragen: zahl(gesamt, "wartet") - braucht.length, sitzungen: zahl(gesamt, "laeuft") - laeuft.length },
    leer: { braucht: braucht.length ? "" : "Nichts. Keine Frage ist offen.",
      laeuft: laeuft.length || !n ? "" : `Keine Sitzung arbeitet, obwohl ${n === 1 ? "1 Epic beauftragt ist" : `${n} Epics beauftragt sind`}.` } };
}

// Favoriten (#1373): mit einem vorhandenen Favoriten (gruppe()-Schlüssel) sind nur die Favoriten volle Blöcke, die übrigen stehen
// hinter der Zeile „N weitere Projekte“ (Hinweise auf Fragen und Sitzungen), bei `auf` als Einzeilen. Sonst alles wie bisher.
export function favoritenSicht(projekte, favoriten, auf) {
  const fav = new Set(reihe(favoriten)), alle = reihe(projekte), bloecke = alle.filter(p => fav.has(gruppe(p))), uebrige = alle.filter(p => !fav.has(gruppe(p)));
  if (!bloecke.length || !uebrige.length) return { bloecke: alle, uebrige: [], zeile: null, einzeilen: [] };
  const zahl = f => uebrige.reduce((n, p) => n + p[f].length, 0), f = zahl("wartet"), l = zahl("laeuft"), n = uebrige.length;
  const hinweis = [f && (f === 1 ? "1 Frage wartet" : `${f} Fragen warten`), l && (l === 1 ? "1 Sitzung arbeitet" : `${l} Sitzungen arbeiten`)].filter(Boolean).join(" · ");
  const epics = e => (!e ? "Kein Epic offen" : e === 1 ? "1 offenes Epic" : `${e} offene Epics`);
  return { bloecke, uebrige, zeile: { text: n === 1 ? "1 weiteres Projekt" : `${n} weitere Projekte`, hinweis },
    einzeilen: auf ? uebrige.map(p => ({ name: p.name, text: `${p.zustandText} · ${epics(epicAnzahl(p))}` })) : [] };
}

// Klick auf eine Zahl: nur die passenden Projekte.
export function gefiltert(projekte, filter) {
  const passt = { wartet: p => p.wartet.length, steht: p => p.wartet.some(x => x.steht), laeuft: p => p.laeuft.length,
    heute: p => p.heute.length, offen: p => p.epics.some(v => v.gesamt > v.fertig) }[filter];
  if (typeof filter === "string" && filter.startsWith("rechner:")) { // Zeile der Auslastung (#1262)
    const namen = filter.slice(8).split("|");
    return projekte.filter(p => (p.sitzungen ?? []).some(s => namen.includes(s.rechner)));
  }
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

// Texte der rechten Ansicht (#1314).
const SATZ = { Kontext: t => `Liest sich ein in „${t}“`, Analyse: t => `Untersucht gerade „${t}“`, Spezifikation: t => `Beschreibt die Lösung für „${t}“`,
  Freigegeben: t => `Beginnt nach deiner Freigabe mit „${t}“`, Tests: t => `Schreibt die Prüfungen für „${t}“`, Bau: t => `Baut gerade „${t}“`,
  Gegenprüfung: t => `Lässt „${t}“ gegenprüfen`, Abnahme: t => `Prüft das Ergebnis von „${t}“`, Auslieferung: t => `Liefert „${t}“ aus` };
export const sitzungSatz = s => (SATZ[s.schritt] ?? (t => `Arbeitet an „${t}“`))(s.titel);
export const sitzungMeta = (s, jetzt) => [s.ticket && `#${s.ticket}`, dauer(s.since, jetzt), s.rechner].filter(Boolean).join(" · ");
// Unter-Epics stehen im Epic darüber und zählen nicht extra: Zahl und Liste passen zusammen.
export const epicAnzahl = p => p.epics.filter(e => !e.tiefe).length;
// Eine Zoomstufe zurück (Esc und „‹ Zurück“): vom Unter-Epic zum Epic darüber, vom Epic zum Projekt, vom Projekt zur Übersicht.
export const zoomZurueck = ({ projekt, zoom }) => zoom ? { projekt, zoom: zoom.von ?? null } : { projekt: null, zoom: null };
export const rechtsKopf = p => `${epicAnzahl(p)} offene Epics · ${p.wartet.length === 1 ? "1 Frage" : `${p.wartet.length} Fragen`} an dich · ${p.laeuft.length} in Arbeit`;
export function rechtsFuss(p) {
  const r = p.sitzungen.filter(s => !p.laeuft.includes(s) && !p.wartet.some(x => x.sitzung === s)).length; // ruhend: weder laufend noch mit offener Frage
  return `Heute fertig: ${p.heute.length} · ${r} ruhende ${r === 1 ? "Sitzung" : "Sitzungen"}`;
}
