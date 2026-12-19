// Kontext einer Entscheidung aus ihrem GitHub-Issue (#1261): worum es geht, Ziel, Epic, letzter Stand, Entwurfsbilder. Rein.
import { gleicheGruppe } from "./projekte.js"; // Projektgruppe samt Anzeigename (#1264)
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
  const voll = [...liste, ...(liste.length ? [] : [repoVon(x, repos)])].map(r => (r.includes("/") ? r : `henemm/${r}`));
  return [...new Set(voll)];
}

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

function letzterStand(kommentare) {
  for (const k of kommentare) {
    const s = saeubern(k?.body).replace(/^#{1,6}\s+(.+)$/gm, (_z, titel) => `**${titel.replace(/\*/g, "").trim()}**`);
    if (s && !/^[\s*]*Registrierung einer Claude-Sitzung/.test(s) && !/<!--\s*einordnung/.test(k.body)) return { um: Date.parse(k.createdAt) || 0, text: kuerzen(s, 600) };
  }
  return null;
}

export function ausIssue(antwort) {
  let i;
  try { i = JSON.parse(antwort).data.repository.issue; } catch { return null; }
  if (!Number.isInteger(i?.number)) return null;
  const kommentare = reihe(i.comments?.nodes).toReversed(), e = i.parent;
  return { nr: String(i.number), titel: text(i.title), url: text(i.url), ...worumUndZiel(i.body),
    epic: Number.isInteger(e?.number) ? { nr: String(e.number), titel: text(e.title).replace(/^epic:\s*/i, ""),
      fertig: e.subIssuesSummary?.completed ?? 0, gesamt: e.subIssuesSummary?.total ?? 0 } : null,
    stand: letzterStand(kommentare), bilder: bilderAus([...kommentare.map(k => k?.body), i.body]) };
}

// Ergebnis von `gh api graphql`: da, unbekannt (Issue oder Projekt gibt es nicht) oder getrennt.
export function ergebnis(r) {
  const issue = ausIssue(r?.stdout);
  return issue ? { art: "da", issue } : { art: /NOT_FOUND|Could not resolve/.test(text(r?.stdout)) ? "unbekannt" : "getrennt" };
}
