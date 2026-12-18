// Ticket-Spalte (#1117): ordnet Sitzungen zu Karten und Gruppen. Reine Funktionen, main.js zeichnet nur.
const GRUPPEN = { du: "Du bist dran", claude: "Claude arbeitet", wartet: "Wartet, nicht auf dich", ohne: "Ohne Ticket" };
const SCHRITTE = { CONTEXT: "Kontext", ANALYSE: "Analyse", SPEC: "Spezifikation", APPROVED: "Freigegeben", "TDD-RED": "Tests",
  IMPLEMENT: "Umsetzung", ADVERSARY: "Gegenprüfung", VALIDATE: "Abnahme", SHIP: "Auslieferung", DEPLOY: "Deploy" };
const RANG = { blocked: 2, working: 1 };

function dauer(seit, jetzt) {
  const min = Math.floor((jetzt - seit) / 60000);
  if (seit == null || min < 1) return seit == null ? "" : "<1m";
  return min < 60 ? `${min}m` : min < 1440 ? `${Math.floor(min / 60)}h` : `${Math.floor(min / 1440)}d`;
}

function projekt(cwd, home) {
  const glatt = pfad => (pfad ?? "").replaceAll("\\", "/").replace(/\/+$/, "");
  const ordner = glatt(glatt(cwd).split("/.claude/worktrees/")[0]);
  return ordner && ordner === glatt(home) ? "~" : ordner.split("/").pop();
}

function titel(agent, tab, nr) {
  const namen = [agent.pane_name, tab?.named ? tab.name : "", agent.space_name, agent.title];
  const name = namen.map(n => (n ?? "").trim()).find(Boolean) ?? "";
  const vorn = name.match(/^#(\d+)\s*/);
  return nr && vorn?.[1] === nr ? name.slice(vorn[0].length) : name;
}

// Sitzung, deren Karte den Zustand zeigt. Ein eigener Arbeitsstand beendet die Suche nach oben;
// in einem Ring aus Eltern behält jede Sitzung ihre Karte.
function kartenSitzung(agent, eltern, stand) {
  const weg = [], eigene = a => a.app === "claude-code" || Boolean(stand(a));
  for (let a = agent; a; a = stand(a) ? null : eltern(a)) {
    if (weg.includes(a)) return eigene(agent) ? agent : undefined;
    weg.push(a);
  }
  return weg.filter(eigene).pop();
}

function karte(agent, terminal, status, tab, home, jetzt) {
  const label = name => String(terminal?.labels?.["openspec." + name] ?? "");
  const zug = label("turn"), nr = label("ticket"), step = label("step");
  const schritt = Object.hasOwn(SCHRITTE, step) ? SCHRITTE[step] : step;
  const id = { blocked: "du", working: "claude" }[status] ?? (Object.hasOwn(GRUPPEN, zug) ? zug : "ohne");
  const phase = Number(label("phase").match(/^([1-8])\/8$/)?.[1] ?? 0);
  return { id, address: agent.address, pane: agent.pane, focused: agent.focused, nr, titel: titel(agent, tab, nr),
    dauer: dauer(agent.since, jetzt), projekt: projekt(terminal?.cwd, home), phase,
    zusatz: status === "blocked" ? "Rückfrage" : id === "du" && label("next") === "approved" ? "Freigabe" : "",
    schritt: id === "ohne" ? "fertig" : [schritt, phase ? `${phase}/8` : ""].filter(Boolean).join(" "),
    symbol: status === "working" ? "arbeitet" : id === "claude" ? "wartet" : id };
}

// Zu jeder Sitzung die Sitzung ihrer Karte.
function zuordnung(agents, terminals) {
  const gelistet = new Map(agents.map(a => [a.address, a])), terminal = new Map(terminals.map(t => [t.address, t]));
  return { terminal, ziel: a => kartenSitzung(a, k => gelistet.get(terminal.get(k.address)?.parent),
    k => terminal.get(k.address)?.labels?.["openspec.turn"]) };
}

// Karte, auf die sich das Lagebild bezieht (#1118): die der fokussierten Sitzung, sonst die zuletzt
// fokussierte, solange es ihre Karte gibt.
export function fokusKarte(agents, terminals, fokus, letzte) {
  const { ziel } = zuordnung(agents, terminals), agent = agents.find(a => a.address === fokus);
  const karte = agent && ziel(agent);
  if (karte) return karte.address;
  return agents.some(a => ziel(a)?.address === letzte) ? letzte : null;
}

// Mit Epic (#1118): nur dessen Karten, die übrigen hinter der Zeile „N weitere Sitzungen“.
export function teile(gruppen, imEpic, offen) {
  if (!imEpic) return { gruppen, weitere: null };
  const rest = gruppen.flatMap(g => g.karten.filter(k => !imEpic(k)).map(() => g.id));
  if (!rest.length) return { gruppen, weitere: null };
  const du = rest.filter(id => id === "du").length;
  const weitere = { text: `${rest.length} weitere ${rest.length === 1 ? "Sitzung" : "Sitzungen"}`,
    wartet: du ? `${du} ${du === 1 ? "wartet" : "warten"} auf dich` : "" };
  return { weitere, gruppen: offen ? gruppen
    : gruppen.map(g => ({ ...g, karten: g.karten.filter(imEpic) })).filter(g => g.karten.length) };
}

// Auswahl der Leiste (#1210): außer „Du bist dran“ nur Karten des gewählten Projekts; ungültig = alles.
export function nachAuswahl(gruppen, auswahl) {
  const gueltig = auswahl !== null && typeof auswahl === "object" && typeof auswahl.projekt === "string"
    && Array.isArray(auswahl.adressen);
  if (!gueltig) return gruppen;
  const drin = new Set(auswahl.adressen);
  return gruppen.map(g => (g.id === "du" ? g : { ...g, karten: g.karten.filter(k => drin.has(k.address)) }))
    .filter(g => g.karten.length);
}

export function gruppen(agents, terminals, spaces, home, jetzt) {
  const { terminal, ziel: zielVon } = zuordnung(agents, terminals);
  const tabs = new Map(spaces.flatMap(s => s.tabs).map(tab => [tab.id, tab])), status = new Map();
  for (const a of agents) {
    const ziel = zielVon(a);
    if (ziel && (RANG[a.status] ?? 0) >= (RANG[status.get(ziel)] ?? 0)) status.set(ziel, a.status);
  }
  const alle = agents.filter(a => status.has(a)).sort((a, b) => (a.since ?? Number.MAX_VALUE) - (b.since ?? Number.MAX_VALUE))
    .map(a => karte(a, terminal.get(a.address), status.get(a), tabs.get(a.tab), home, jetzt));
  return Object.entries(GRUPPEN).map(([id, label]) => ({ id, label, karten: alle.filter(k => k.id === id) }))
    .filter(g => g.karten.length);
}
