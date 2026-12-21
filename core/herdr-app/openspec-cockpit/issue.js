// Kontext einer Entscheidung aus ihrem GitHub-Issue (#1261): worum es geht, Ziel, Epic, letzter Stand, Entwurfsbilder. Rein.
import { gleicheGruppe } from "./projekte.js"; // Projektgruppe samt Anzeigename (#1264)
import { uhr } from "./modell.js";
export const ISSUE_ABFRAGE = `query($owner: String!, $repo: String!, $nr: Int!) {
  repository(owner: $owner, name: $repo) { issue(number: $nr) { number title url state body
    parent { number title subIssuesSummary { total completed } }
    comments(last: 20) { nodes { createdAt body } } } }
}`;

const text = x => (typeof x === "string" ? x : ""), reihe = x => (Array.isArray(x) ? x : []);
const gleichnamig = name => text(name).toLowerCase().replace(/[-_]/g, "");
// Echtes Repo einer Gruppe oder Sitzung (#1264), sonst nach Ordnername.
export const repoVon = (x, repos) => (x && typeof x === "object" ? text(x.repo) || repoVon(text(x.projekt || x.name), repos)
  : reihe(repos).find(r => gleichnamig(r) === gleichnamig(x)) ?? x);

// Issue-Repos in Reihenfolge, "besitzer/repo" (#1264). Einstellung in rechner.json je Rechner:
// "issues": { "<Ordner- oder Projektname>": ["besitzer/repo", "repo"] }, ohne Besitzer gilt henemm. Ohne Eintrag das Repo der Sitzung.
export function issueRepos(x, rechnerJson, repos) {
  let daten = null;
  try { daten = JSON.parse(rechnerJson); } catch { daten = null; }
  const namen = [x?.projekt, x?.repo].map(gleichnamig).filter(Boolean), liste = [];
  for (const e of Object.values(daten && typeof daten === "object" ? daten : {})) {
    for (const [name, eintrag] of Object.entries(e?.issues && typeof e.issues === "object" ? e.issues : {})) {
      if (namen.includes(gleichnamig(name)) || gleicheGruppe({ projekt: name }, x)) liste.push(...reihe(eintrag).map(text).filter(r => /^([\w.-]+\/)?[\w.-]+$/.test(r)));
    }
  }
  // Ohne Einstellung nur das GitHub-Ziel oder ein bekanntes Repo, nie ein aus dem Ordnernamen geratener Name (#1367 AC-2).
  const bekannt = text(x?.repo) || reihe(repos).find(r => gleichnamig(r) === gleichnamig(x?.projekt || x?.name));
  const voll = [...liste, ...(liste.length || !bekannt ? [] : [bekannt])].map(r => (r.includes("/") ? r : `henemm/${r}`));
  return [...new Set(voll)];
}

// Ort eines Tickets { repos, nr, key }; null ohne Nummer oder ohne Repo (dann geht keine Abfrage hinaus, #1367).
export function issueOrt(x, nr, rechnerJson, repos) {
  const liste = issueRepos(x, rechnerJson, repos);
  return /^\d+$/.test(text(nr)) && liste.length ? { repos: liste, nr, key: `${liste.join(",")}#${nr}` } : null;
}

// Ticketnummer aus einem Namen (#1367): „#N …“ vorn, sonst „…issue-N…“ oder „…-N“ (kein Datum JJJJ-MM-TT); sonst "".
const vornNr = name => text(name).trim().match(/^#(\d+)/)?.[1] ?? "";
function restNr(name) {
  const s = text(name).trim(), issue = s.match(/(?:^|[^\p{L}\d])issue-?(\d+)/iu)?.[1];
  return issue ?? (/(^|\D)\d{4}-\d{1,2}-\d{1,2}$/.test(s) ? "" : s.match(/-(\d+)$/)?.[1] ?? "");
}
export const nummerAus = name => vornNr(name) || restNr(name);
const labelNr = s => text(s?.terminal?.labels?.["openspec.ticket"]).replace(/^.*#/, "").trim();
export const istLeitstand = s => s?.terminal?.labels?.["openspec.rolle"] === "leitstand";

// Mögliche Tickets einer Sitzung in Rangfolge (#1367): Label, „#N“ vorn im Namen, Workflow der eigenen Arbeitskopie, das
// zuletzt gezeigte Ticket `gemerkt` (AC-4), der geteilte Workflow-Zeiger des Haupt-Checkouts (F010), Zweig, übriger Name.
export function ticketKandidaten(s, ort, gemerkt) {
  if (!s) return [];
  const name = s.name ?? s.titel, workflow = nummerAus(ort?.workflow), eigen = Boolean(ort?.eigen);
  const liste = [labelNr(s), vornNr(name), eigen ? workflow : "", text(gemerkt), eigen ? "" : workflow, nummerAus(ort?.zweig), restNr(name)];
  return [...new Set(liste.filter(n => /^\d+$/.test(n)))];
}

// Ticket der Leiste (#1367): das erste, das es gibt; ladend oder „nicht erreichbar“ zählt als Treffer, unbekannte entfallen.
// `ort` { zweig, workflow, eigen } ist undefined, solange er nicht gelesen ist. `gemerkt` ({ adresse: { nr, zweig } }) behält
// jedes bestätigte Ticket samt Zweig, aber erst mit gelesenem Ort, und gilt nur auf demselben Zweig (F009).
// `getrennt`: GitHub nicht erreichbar, ohne Repo-Liste. `art` des gezeigten Tickets, `da`: bestätigt (nur dann in den Verlauf).
export function sitzungsTicket(s, { ort, gemerkt = {}, issues = {}, issueVon, getrennt = false }) {
  const a = text(s?.address), zweig = text(ort?.zweig), alt = gemerkt[a];
  const nummern = ticketKandidaten(s, ort, alt && text(alt.zweig) === zweig ? alt.nr : "");
  const liste = nummern.map(nr => issueVon(s, nr)).filter(Boolean), i = liste.find(k => issues[k.key]?.art !== "unbekannt") ?? null;
  const art = text(i && issues[i.key]?.art), merken = art === "da" && Boolean(ort) && (alt?.nr !== i.nr || text(alt?.zweig) !== zweig);
  return { i, liste, art, da: art === "da", gemerkt: merken ? { ...gemerkt, [a]: { nr: i.nr, zweig } } : gemerkt,
    getrennt: !i && Boolean(getrennt) && nummern.length > 0 && !liste.length };
}

// Zustand der Spalte (#1367): "da" (Ticket bestätigt, nicht erreichbar, Leitstand oder zurückgeblättert), "offen" (wird noch
// geprüft: Repo-Namen, Zweig/Workflow oder Ticket laden) oder "leer" (kein Ticket: die Spalte klappt weg).
export function spalteZustand({ s, wahl, aelter, bereit, ortGeladen }) {
  if (aelter || istLeitstand(s)) return "da";
  if (!bereit) return "offen";
  if (wahl?.getrennt) return "da";
  if (wahl?.i) return ["da", "getrennt"].includes(wahl.art) ? "da" : "offen";
  return s && !ortGeladen ? "offen" : "leer";
}
export const spalteLeer = x => spalteZustand(x) === "leer";

// Nachschlagen fällig (#1367): nicht während des Ladens; nach einem Fehler nach 15 s, sonst (auch „unbekannt“) nach einer Minute.
export const issueFaellig = (e, jetzt) => !e?.laedt && jetzt - (e?.um ?? 0) >= (e?.art === "getrennt" ? 15000 : 60000);
// GitHub-Stand neu holen (#1367): solange er fehlt oder ein Leitstand gezeigt wird (Epics und Fortschritt).
export const githubFaellig = ({ github, leitstand }) => !github || Boolean(leitstand);
// Meldung über „Stand des Projekts“, wenn GitHub nicht erreichbar ist, mit Uhrzeit des letzten Stands (#1367).
export const standLage = ({ ghFehler, github, um }) => (ghFehler ? `GitHub ist gerade nicht erreichbar.${github ? ` Stand von ${uhr(um)}.` : ""}` : "");

// Fragt die Issue-Repos in Reihenfolge; weiter nur, wenn es die Nummer dort nicht gibt. frage(besitzer, repo) -> ergebnis().
export async function issueSuche(liste, frage) {
  for (const repo of liste) {
    const [besitzer, name] = repo.split("/"), r = await frage(besitzer, name);
    if (r?.art !== "unbekannt") return { ...(r ?? { art: "getrennt" }), repo };
  }
  return { art: "unbekannt", repo: liste[0] ?? null };
}

const saeubern = s => text(s).replace(/\r/g, "").replace(/<!--[\s\S]*?(-->|$)/g, "").replace(/!\[[^\]]*\]\([^)]*\)/g, "").replace(/\[\s*\]\([^)]*\)/g, "")
  .replace(/^[ \t]*\|.*$/gm, "").replace(/<br\s*\/?>/gi, "\n").replace(/<\/?[a-z][a-z0-9]*(\s[^<>]*)?\/?>/gi, "")
  .replace(/^[ \t]*[-*+] \[ \][ \t]*/gm, "☐ ").replace(/^[ \t]*[-*+] \[x\][ \t]*/gim, "☑ ").replace(/\n\s*\n/g, "\n\n").trim();

function kuerzen(s, max) {
  if (s.length <= max) return s;
  const teil = s.slice(0, max - 1), zeile = teil.lastIndexOf("\n"), wort = teil.lastIndexOf(" ");
  return `${teil.slice(0, zeile > max / 2 ? zeile : wort > 0 ? wort : max - 1).trimEnd()}…`;
}

const ZIEL = /(^|[^\p{L}])(Ziel|Soll|Fertig|Akzeptanz|Acceptance|Definition)/iu, NICHT = /^Nicht/i;
// Fette Zeile oder „**Titel:** Text“ als Überschrift [, ebene, titel, text]; ein fetter Satzanfang ist keine.
function fett(z) {
  const m = z.match(/^()\s*\*\*([^*]+)\*\*(:?)\s*(.*)$/);
  return m && (!m[4] || m[3] || m[2].endsWith(":") || ZIEL.test(m[2])) ? [m[0], m[1], m[2], m[4]] : null;
}
// Abschnitte { titel, ziel, inhalt }; Unterüberschriften eines Ziels gehören zu ihm, Rauten in Codeblöcken sind keine Überschrift.
function abschnitte(s) {
  const alle = [{ titel: "", ebene: 0, ziel: false, zeilen: [] }];
  let code = false;
  for (const z of s.split("\n")) {
    if (/^\s*```/.test(z)) code = !code;
    const m = code ? null : z.match(/^(#{1,6})\s+(.+)$/) ?? fett(z), jetzt = alle.at(-1);
    const titel = m?.[2].replace(/[*#]/g, "").trim().replace(/:$/, ""), ebene = m?.[1].length;
    if (!titel) jetzt.zeilen.push(z);
    else if (jetzt.ziel && jetzt.ebene && ebene > jetzt.ebene && !NICHT.test(titel)) jetzt.zeilen.push(`**${titel}**`);
    else alle.push({ titel, ebene, ziel: ZIEL.test(titel) && !NICHT.test(titel), zeilen: m[3] ? [m[3]] : [] });
  }
  return alle.map(a => ({ ...a, inhalt: a.zeilen.join("\n").trim() })).filter(a => a.inhalt);
}
const mitTitel = liste => liste.map(a => (a.titel ? `**${a.titel}**\n${a.inhalt}` : a.inhalt)).join("\n\n");

function worumUndZiel(body) {
  const alle = abschnitte(saeubern(body)), ziele = alle.filter(a => a.ziel), erstes = alle.findIndex(a => a.ziel);
  const vorher = erstes < 0 ? alle : alle.slice(0, erstes), rest = alle.filter(a => !a.ziel && !NICHT.test(a.titel));
  const teil = Math.max(400, Math.floor(1400 / ziele.length)); // jeder Abschnitt einzeln, sonst verdrängt ein langes „Soll“ das „Fertig, wenn“
  const knapp = ziele.map(a => ({ ...a, inhalt: kuerzen(a.inhalt, teil) }));
  return { worum: kuerzen(mitTitel(vorher.length ? vorher : rest), 900), ziel: knapp.length > 1 ? mitTitel(knapp) : knapp[0]?.inhalt ?? "" };
}

const BILD = new RegExp("https://(?:github\\.com/([\\w.-]+)/([\\w.-]+)/blob|raw\\.githubusercontent\\.com/([\\w.-]+)/([\\w.-]+))"
  + "/([\\w.-]+)/([\\w./-]+?\\.(?:png|jpe?g|webp|gif))(?![\\w/-]|\\.\\w)", "gi");
// Nur Bilder aus GitHub-Repos mit harmlosen Zeichen, jüngste Fundstelle zuerst.
function bilderAus(texte) {
  const erg = new Map();
  for (const m of texte.flatMap(s => [...text(s).matchAll(BILD)])) {
    const ort = [m[1] ?? m[3], m[2] ?? m[4], m[5], m[6]], datei = ort.join("/").replace(/_/g, "_u").replace(/\//g, "_s"); // eindeutig und flach
    if (!m[0].includes("..") && !erg.has(datei)) erg.set(datei, { datei, pfad: `repos/${ort[0]}/${ort[1]}/contents/${ort[3]}?ref=${ort[2]}`, url: m[0] });
  }
  return [...erg.values()].slice(0, 4);
}

// Eine einzelne Bild-Adresse (GitHub blob/raw) als ladbares Bild {datei, pfad, url}, sonst null (#1343).
export const bildVon = url => bilderAus([url])[0] ?? null;

function letzterStand(kommentare) {
  for (const k of kommentare) {
    const s = saeubern(k?.body).replace(/^#{1,6}\s+(.+)$/gm, (_z, titel) => `**${titel.replace(/\*/g, "").trim()}**`);
    if (s && !/^[\s*]*Registrierung einer Claude-Sitzung/.test(s) && !/<!--\s*einordnung/.test(k.body)) return { um: Date.parse(k.createdAt) || 0, text: kuerzen(s, 600) };
  }
  return null;
}

// Zusammenfassung in Alltagssprache (#1278, Form aus #1283); der Block wird für worumUndZiel herausgenommen (AC-8).
const KURZ = /<!-- openspec-zusammenfassung v1 -->([\s\S]*?)<!-- \/openspec-zusammenfassung -->\n?/;
const FELDER = { "Ziel": "ziel", "Warum": "warum", "Was sich ändert": "aendert", "Nicht dabei": "nicht" };
function zusammenfassung(body) {
  const m = text(body).match(KURZ);
  if (!m) return { kurz: null, rest: text(body) };
  const teile = { ziel: [], warum: [], aendert: [], nicht: [] };
  let feld = null;
  for (const z of m[1].replace(/\r/g, "").split("\n")) {
    const f = z.match(/^\s*\*\*([^*]+?):\*\*\s*(.*)$/);
    if (f) feld = FELDER[f[1].trim()] ?? null;
    const inhalt = (f ? f[2] : z).trim();
    if (feld && inhalt && !/^#{1,6}\s/.test(inhalt)) teile[feld].push(feld === "aendert" ? inhalt.replace(/^[-*+]\s+/, "") : inhalt);
  }
  const satz = k => teile[k].join(" ");
  const kurz = satz("ziel") ? { ziel: satz("ziel"), warum: satz("warum"), aendert: teile.aendert.slice(0, 3), nicht: satz("nicht") } : null;
  return { kurz, rest: text(body).replace(KURZ, "") };
}

export function ausIssue(antwort) {
  let i;
  try { i = JSON.parse(antwort).data.repository.issue; } catch { return null; }
  if (!Number.isInteger(i?.number)) return null;
  const kommentare = reihe(i.comments?.nodes).toReversed(), e = i.parent, { kurz, rest } = zusammenfassung(i.body);
  return { nr: String(i.number), titel: text(i.title), url: text(i.url), ...worumUndZiel(rest), kurz,
    epic: Number.isInteger(e?.number) ? { nr: String(e.number), titel: text(e.title).replace(/^epic:\s*/i, ""),
      fertig: e.subIssuesSummary?.completed ?? 0, gesamt: e.subIssuesSummary?.total ?? 0 } : null,
    stand: letzterStand(kommentare), bilder: bilderAus([...kommentare.map(k => k?.body), rest]) };
}

// Ergebnis von `gh api graphql`: da, unbekannt (Issue oder Projekt gibt es nicht) oder getrennt.
export function ergebnis(r) {
  const issue = ausIssue(r?.stdout);
  return issue ? { art: "da", issue } : { art: /NOT_FOUND|Could not resolve/.test(text(r?.stdout)) ? "unbekannt" : "getrennt" };
}

// Lage eines geladenen oder ladenden Issues, gemeinsam für „Entscheidungen“, Backlog und die Ticket-Leiste (#1278).
export function issueLage(i, e) {
  const d = e?.issue;
  return e?.art === "unbekannt" ? `Issue #${i.nr} gibt es in ${i.repos.join(", ")} nicht.`
    : e?.art === "getrennt" ? `GitHub ist gerade nicht erreichbar.${d ? ` Stand von ${uhr(e.geladen)}.` : ""}` : d ? "" : `Issue #${i.nr} wird geladen …`;
}

// Ticket-Leiste in „Klassisch“ (#1278): i wie aus issueVon, e der Eintrag in issues[i.key].
export function ticketLage(i, e) {
  const d = (i && e?.issue) || null;
  return { lage: i ? issueLage(i, e) : "Diese Sitzung gehört zu keinem Ticket.", hinweis: d && !d.kurz ? "Claude hat dieses Ticket noch nicht zusammengefasst." : "",
    inhalt: Boolean(d) };
}

// Die fokussierte Sitzung; im Eingabefeld (kein Fokus) die zuletzt gewählte, solange es sie gibt.
export function gewaehlteSitzung(fokus, zuletzt, sitzungen) {
  const adresse = fokus ?? zuletzt;
  return (adresse && reihe(sitzungen).find(s => s.address === adresse)) || null;
}

// Ab 1200 px gilt die gemerkte Wahl (ohne Wahl sichtbar), darunter weicht die Leiste, außer „Ticket zeigen“ holte sie.
// Ohne Ticket (`leer`, #1367) klappt sie immer weg.
export const ticketSichtbar = ({ gemerkt, breite, trotzdem, leer }) => !leer && (breite >= 1200 ? gemerkt !== false : Boolean(trotzdem));
// „Ticket zeigen“ nur bei ausgeblendeter Leiste mit bestätigtem Inhalt (#1367).
export const ticketKnopf = ({ an, zustand }) => an === false && zustand === "da";

// Hauptüberschrift der Ticket-Leiste (#1278): das Projekt der gewählten Sitzung; leer, wenn keines bekannt ist.
export const ticketProjekt = s => (text(s?.projekt) === "Ohne Projekt" ? "" : text(s?.projekt).trim());

// Ticket-Verlauf der Leiste (#1310), wie im Browser: Zustand { liste, pos }, nie verändert, immer neu geliefert.
const VERLAUF_MAX = 50;
export const verlaufNeu = () => ({ liste: [], pos: -1 });
export function verlaufErfassen(v, eintrag) {
  if (!text(eintrag?.key) || v.liste[v.pos]?.key === eintrag.key) return v; // ohne Ticket nichts, Doppelte direkt hintereinander einmal
  const liste = [...v.liste.slice(0, v.pos + 1), eintrag].slice(-VERLAUF_MAX); // der Teil hinter pos fällt weg
  return { liste, pos: liste.length - 1 };
}
export const verlaufSpringen = (v, schritt) => ({ ...v, pos: Math.max(Math.min(0, v.liste.length - 1), Math.min(v.liste.length - 1, v.pos + schritt)) });
export const verlaufEnde = v => ({ ...v, pos: v.liste.length - 1 });
export const verlaufEintrag = v => v.liste[v.pos] ?? null;
export const verlaufZeigt = v => ({ zurueck: v.pos > 0, vor: v.pos < v.liste.length - 1, aelter: v.pos < v.liste.length - 1, nr: v.pos + 1, von: v.liste.length });
