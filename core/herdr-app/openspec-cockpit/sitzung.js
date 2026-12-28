// Sitzung finden (#1652): Verweis `http://sitzung/<repo>/<ticket>` lesen, Sitzung wählen, Suchliste bilden.
// Rein (ohne App-Import), für link.js und main.js; `terminals` wie terminals() der App, `repoVon(vorsatz, cwd)` wie im Cockpit.
import { wurzelVon } from "./projekte.js";
import { rechnername, istClaude } from "./modell.js";

const text = x => (typeof x === "string" ? x : "");
export const vorsatzVon = adresse => { const a = text(adresse), i = a.lastIndexOf("/"); return i > 0 ? a.slice(0, i) : ""; };

export function leseVerweis(url) {
  const m = /^http:\/\/sitzung\/([A-Za-z0-9._-]+)\/([0-9]+)\/?$/.exec(text(url));
  return m ? { repo: m[1], ticket: m[2] } : null;
}

// Im Cockpit-Text (Leitstand-Antwort, Themen, Issue-Stand) den nackten oder in Backticks stehenden Verweis zum Link machen;
// ein Markdown-Link `[..](url)` oder `<url>` bleibt, wie er ist.
export const verlinkeVerweise = md => text(md)
  .replace(/(?<![(\[<])(`?)(http:\/\/sitzung\/[A-Za-z0-9._-]+\/[0-9]+\/?)\1/g, (_m, _b, url) => `[${url}](${url})`);

// Name oder `where` („#412 Titel / 1“), bevorzugt der mit Ticketnummer.
function name(t) {
  const namen = [t.name, t.where ?? t.labels?.where].map(n => text(n).replace(/ \/ \d+$/, "").trim()).filter(Boolean);
  return namen.find(n => n.startsWith("#")) ?? namen.at(-1) ?? "";
}

const ticketVon = t => text(t.labels?.["openspec.ticket"]).replace(/^.*#/, "").trim() || (name(t).match(/^#(\d+)/)?.[1] ?? "");
// Lebend, kein Teilagent, nicht schon übergeben; Claude wie im Cockpit, damit eine Shell im selben Bereich nicht über
// dessen `where` zur Sitzung wird. Ein eigenes Ticket-Label genügt: eine frische Nachfolgerin ist noch nicht erkannt.
function kandidaten(terminals, agenten) {
  const apps = new Map(agenten.map(a => [a.address, a.app]));
  return terminals.filter(t => t?.state === "live" && !t.parent && !t.labels?.["openspec.nachfolge"]
    && (t.labels?.["openspec.ticket"] || istClaude(t, apps.get(t.address) ?? t.report?.app)));
}
const wartet = t => t.status === "blocked" || t.labels?.["openspec.turn"] === "du";
// Zuerst die auf den PO wartende, sonst die jüngste.
const rang = (a, b) => Number(wartet(b)) - Number(wartet(a)) || (b.created_ms ?? 0) - (a.created_ms ?? 0);

// GitHub-Ziel der Arbeitskopie, ersatzweise ein Ordnername im cwd; ohne Groß-/Kleinschreibung.
function imRepo(t, repo, repoVon) {
  const gesucht = repo.toLowerCase(), ziel = repoVon(vorsatzVon(t.address), text(t.cwd));
  return ziel ? ziel.toLowerCase() === gesucht : text(t.cwd).toLowerCase().split("/").includes(gesucht);
}

export function waehleSitzung(terminals, { repo, ticket }, repoVon = () => null, agenten = []) {
  return kandidaten(terminals, agenten).filter(t => ticketVon(t) === ticket && imRepo(t, repo, repoVon)).sort(rang)[0] ?? null;
}

// Anzeigename einer Sitzung mit Ticketnummer („#118 Versandkosten“, #1707); ohne Ticket nur der Name.
export const sitzungsName = t => [ticketVon(t) && `#${ticketVon(t)}`, name(t).replace(/^#\d+\s*/, "")].filter(Boolean).join(" ") || "Sitzung";

const zustand = t => (wartet(t) ? "wartet auf dich" : t.status === "working" ? "arbeitet" : "fertig");

// Einträge der Befehlssuche: je Repo und Ticket einer, gewählt wie beim Verweis.
export function suchliste(terminals, { repoVon = () => null, rechnerJson = null, agenten = [] } = {}) {
  const gruppen = new Map();
  for (const t of kandidaten(terminals, agenten).filter(ticketVon)) {
    const repo = repoVon(vorsatzVon(t.address), text(t.cwd)) || wurzelVon(t.cwd).split("/").pop();
    const k = `${repo.toLowerCase()}#${ticketVon(t)}`;
    gruppen.set(k, { repo, liste: [...(gruppen.get(k)?.liste ?? []), t] });
  }
  return [...gruppen.values()].map(({ repo, liste }) => {
    const t = [...liste].sort(rang)[0], nr = ticketVon(t), titel = name(t).replace(/^#\d+\s*/, "") || "Sitzung";
    return { title: `Sitzung #${nr} · ${titel} · ${rechnername(vorsatzVon(t.address), rechnerJson)} · ${zustand(t)}`,
      group: "Sitzungen", words: `${nr} #${nr} ${repo} ${titel}`, command: "terminal.peek", args: { terminal: t.address } };
  });
}

// Lebende Sitzung der Wartestelle eines Themas; eine Adresse ohne Rechner gilt auf dem Rechner des Themas.
// `eigen`: `hostname -s` dieses Rechners; nur er wird abgestreift (die App führt eigene Sitzungen ohne Rechnernamen),
// nie ein Name, unter dem die App einen anderen Rechner kennt (`fremde`).
export function wartestelleSitzung(terminals, adresse, rechner = "", { eigen = "", fremde = [] } = {}) {
  if (!text(adresse)) return null;
  const voll = adresse.includes("/") || !rechner ? adresse : `${rechner}/${adresse}`;
  const vorsatz = vorsatzVon(voll).toLowerCase(), belegt = fremde.map(n => text(n).toLowerCase());
  const hier = vorsatz && vorsatz === eigen.toLowerCase() && !belegt.includes(vorsatz) ? voll.slice(vorsatz.length + 1) : null;
  const finde = gesucht => terminals.find(t => t.address === gesucht && t.state === "live");
  return finde(voll) ?? (hier && finde(hier)) ?? null;
}
