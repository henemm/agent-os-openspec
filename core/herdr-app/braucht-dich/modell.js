// Liste „Braucht dich“ (#1172): was auf den PO wartet, über alle Rechner. Reine Funktionen, main.js zeichnet nur.
const FREIGEBEN = "Freigeben", ANDERE = "Andere Antwort …", OEFFNEN = "Öffnen";
const ERLEDIGT = "Hat sich erledigt", NICHT_ANGEKOMMEN = "Nicht angekommen";

function dauer(seit, jetzt) {
  const min = Math.floor((jetzt - seit) / 60000);
  if (seit == null || min < 1) return seit == null ? "" : "<1m";
  return min < 60 ? `${min}m` : min < 1440 ? `${Math.floor(min / 60)}h` : `${Math.floor(min / 1440)}d`;
}
const projekt = cwd => (cwd ?? "").replaceAll("\\", "/").split("/.claude/worktrees/")[0].replace(/\/+$/, "").split("/").pop();
const titel = a => [a.pane_name, a.space_name, a.title].map(n => (n ?? "").trim()).find(Boolean) ?? "";
const glatt = s => String(s ?? "").toLowerCase().replace(/[\p{P}\p{S}]/gu, " ").replace(/\s+/g, " ").trim();
const claude = (a, t) => a.app === "claude-code" && t && !t.parent;
// Gelesener Bildschirm gilt nur für denselben Zug (und denselben Dialog).
const gilt = (l, t) => Boolean(l) && l.turn === t.turn && (l.status ?? t.status) === t.status && (l.msg ?? t.report?.msg ?? "") === (t.report?.msg ?? "");

// Fußzeile der letzten Antwort, nur nach der letzten Eingabe des PO: {zeichen, schritt, warum} oder null.
function fusszeile(text) {
  const zeilen = String(text ?? "").split("\n"), eingabe = zeilen.findLastIndex(z => /^❯ \S/.test(z));
  const z = zeilen.slice(eingabe + 1).map(z => z.trim()).findLast(z => /^(❗ Du|⏳|✅)/u.test(z));
  if (!z) return null;
  return { zeichen: z.startsWith("❗") ? "❗" : z.startsWith("⏳") ? "⏳" : "✅", ...teile(z.replace(/^❗ Du:?\s*/u, "")) };
}
function teile(text) {
  const i = text.indexOf(" — ");
  return { schritt: (i < 0 ? text : text.slice(0, i)).replace(/[`*]/g, "").trim(), warum: i < 0 ? "" : text.slice(i + 3).trim() };
}

// Antworten eines Dialogs vom Bildschirm; Reiterleiste ←  ☐ …  → heißt mehrere Fragen.
function antwortenVom(text) {
  const zeilen = String(text ?? "").split("\n");
  if (zeilen.some(z => /^\s*←.*☐.*→\s*$/u.test(z))) return { mehrfach: true, antworten: [] };
  const antworten = [];
  zeilen.forEach((z, i) => {
    const m = z.match(/^\s*(?:❯\s*)?(\d+)\.\s+(.+)$/u);
    if (!m || /^Type something/.test(m[2])) return;
    const weiter = (zeilen[i + 1] ?? "").trim(), roh = m[2].trim();
    antworten.push({ n: Number(m[1]), text: roh.replace(/\s*\(Recommended\)$/, ""), empfohlen: /\(Recommended\)$/.test(roh),
      beschreibung: weiter && !/^(?:❯\s*)?\d+\.\s/u.test(weiter) ? weiter : "" });
  });
  return { mehrfach: false, antworten };
}

function art(schritt, warum, name) {
  if (schritt === "approved") return ["Freigabe", `Anforderungen für „${name}“ freigeben?`, "approved"];
  if (schritt === "go") return ["Freigabe", `Ergebnis für „${name}“ freigeben?`, "go"];
  if (schritt === "override") return ["Ausnahme", "Einmalig am Prüfschritt vorbei?", "override"];
  if (schritt.includes("Test möglich")) return ["Gerätetest", warum, "jetzt ist ein Test möglich"];
  return ["Frage", warum || name, ""];
}

function dialogEintrag(r, l) {
  const { mehrfach, antworten } = antwortenVom(l?.text);
  if (r.kind === "permission") {
    const m = String(r.msg).match(/^approve\s+([^:]+):\s*(.*)$/s);
    return ["Erlaubnis", m ? `Darf die Sitzung ${m[1]} benutzen: ${m[2]}?` : r.msg, antworten];
  }
  let frage = String(r.msg ?? "").replace(/^answer:\s*/, "");
  if (frage.endsWith(")")) {
    let tiefe = 0, i = frage.length - 1;
    for (; i >= 0; i--) { tiefe += frage[i] === ")" ? 1 : frage[i] === "(" ? -1 : 0; if (tiefe === 0) break; }
    if (i > 0) frage = frage.slice(0, i).trim();
  }
  return [!mehrfach && antworten.length ? "Auswahl" : "Frage", frage, mehrfach ? [] : antworten];
}

// Eintrag einer Sitzung oder null. Meldung des Plugins und lesbare Fußzeile gehen dem Label vor.
function eintragVon(a, t, l, jetzt) {
  const label = n => t.labels?.["openspec." + n] ?? "", r = t.report, name = titel(a);
  const stand = { address: a.address, pane: a.pane, status: t.status, turn: t.turn, msg: r?.msg ?? "", app: r?.app ?? "", dialog: false };
  let werte, antworten = [];
  if (t.status === "blocked" && r?.app === "openspec") werte = art(...Object.values(teile(String(r.msg ?? ""))), name);
  else if (t.status === "blocked" && r) {
    const [dialogArt, frage, liste] = dialogEintrag(r, gilt(l, t) ? l : null);
    [werte, antworten, stand.dialog] = [[dialogArt, frage, ""], liste, true];
  }
  else if (t.status === "idle" || t.status === "done") {
    const f = gilt(l, t) ? fusszeile(l.text) : null;
    if (f) { if (f.zeichen !== "❗") return null; werte = art(f.schritt, f.warum, name); }
    else if (label("turn") === "du") werte = art(label("next"), "", name);
  }
  if (!werte) return null;
  const [artName, frage, wort] = werte, knoepfe = stand.dialog ? [OEFFNEN] : wort ? [FREIGEBEN, ANDERE, OEFFNEN] : [ANDERE, OEFFNEN];
  return { id: `${artName}:${a.address}`, art: artName, frage, warum: werte[1], wort, hinweis: wort ? `Sendet „${wort}“ an diese Sitzung` : "",
    antworten, knoepfe, sitzungen: [stand], projekt: projekt(t.cwd), ticket: label("ticket"), rechner: a.address.includes("/") ? a.address.split("/")[0] : "",
    seit: a.since, dauer: dauer(a.since, jetzt), haelt: 1, haeltText: "", ausgegraut: false, stoerung: "" };
}

function sitzungen(terminals, agents) {
  const term = new Map(terminals.map(t => [t.address, t]));
  return agents.map(a => [a, term.get(a.address)]).filter(([a, t]) => claude(a, t));
}

export function lesauftraege(terminals, agents, lesen) {
  return sitzungen(terminals, agents).filter(([, t]) => ["idle", "done"].includes(t.status) || (t.status === "blocked" && t.report && t.report.app !== "openspec"))
    .filter(([a, t]) => !gilt(lesen?.[a.address], t)).map(([a]) => a.address);
}

export function eintraege(terminals, agents, lesen, lagebild, jetzt) {
  const gruppen = new Map();
  for (const [a, t] of sitzungen(terminals, agents)) {
    const x = eintragVon(a, t, lesen?.[a.address], jetzt);
    if (!x) continue;
    const schluessel = ["Auswahl", "Frage"].includes(x.art) && x.projekt && glatt(x.frage) ? JSON.stringify([x.projekt, x.art, x.knoepfe, glatt(x.frage), x.antworten.map(o => glatt(o.text))]) : x.id;
    const da = gruppen.get(schluessel);
    if (!da) { gruppen.set(schluessel, x); continue; }
    da.sitzungen.push(...x.sitzungen);
    if (x.seit != null && (da.seit == null || x.seit < da.seit)) Object.assign(da, { seit: x.seit, dauer: x.dauer });
  }
  const reihe = w => (Array.isArray(w) ? w : []), objekt = o => o !== null && typeof o === "object";
  const offen = reihe(lagebild?.vorhaben).filter(objekt).flatMap(v => reihe(v.zeilen)).filter(z => objekt(z) && z.zustand !== "fertig");
  return [...gruppen.values()].map(x => {
    const tickets = x.ticket ? [x.ticket.includes("#") ? x.ticket : `${x.projekt}#${x.ticket}`] : [];
    const haelt = x.sitzungen.length + offen.filter(z => reihe(z.wartet_auf).some(w => tickets.includes(w))).length;
    return { ...x, id: `${x.art}:${x.sitzungen.map(s => s.address).join(",")}`, haelt, haeltText: haelt >= 2 ? `hält ${haelt} auf` : "" };
  }).sort((p, q) => q.haelt - p.haelt || (p.seit ?? Infinity) - (q.seit ?? Infinity));
}

function ausgeblendet(paare, belegt, lesen) {
  const zahl = { pausiert: 0, fertig: 0, "läuft noch": 0, unklar: 0 }, namen = [];
  for (const [a, t] of paare.filter(([a]) => !belegt.has(a.address))) {
    const l = lesen?.[a.address], f = gilt(l, t) ? fusszeile(l.text) : null, zug = t.labels?.["openspec.turn"];
    const teil = t.status === "working" || f?.zeichen === "⏳" ? "läuft noch" : f?.zeichen === "✅" ? "fertig"
      : zug === "wartet" ? "pausiert" : zug === "claude" ? "läuft noch" : "unklar";
    zahl[teil]++;
    namen.push({ address: a.address, pane: a.pane, titel: titel(a) });
  }
  const text = Object.entries(zahl).filter(([, n]) => n).map(([k, n]) => `${n} ${k}`).join(", ");
  return namen.length ? { text: `${namen.length} ausgeblendet: ${text}`, namen } : null;
}

export function liste(e) {
  const jetzt = e.jetzt, neu = eintraege(e.terminals, e.agents, e.lesen, e.lagebild, jetzt);
  const belegt = new Set(neu.flatMap(x => x.sitzungen.map(s => s.address)));
  const weg = new Set((e.machines ?? []).filter(m => m.layout === "unavailable").map(m => m.name ?? ""));
  const grau = (e.vorher ?? []).filter(x => weg.has(x.rechner) && !x.sitzungen.some(s => belegt.has(s.address)))
    .map(x => ({ ...x, ausgegraut: true, stoerung: "Rechner nicht erreichbar", knoepfe: [], antworten: [], dauer: dauer(x.seit, jetzt) }));
  const alle = [...neu, ...grau];
  return { kopf: "Braucht dich", zahl: alle.length ? String(alle.length) : "", bereich: "alle Rechner",
    leer: alle.length ? "" : "Nichts wartet auf dich", eintraege: alle, ausgeblendet: ausgeblendet(sitzungen(e.terminals, e.agents), belegt, e.lesen) };
}

export const neuerZustand = () => ({ laufend: new Set() });
export const gesperrt = (z, x) => z.laufend.has(x.id);

// Eine Sitzung: prüfen, dann senden. Ergebnis "gesendet" | "erledigt" | "fehler".
async function eineSitzung(s, x, wahl, { hc, schlafen }) {
  const lies = async () => { const r = await hc(["get", s.address, "--json"]); return r.code === 0 ? JSON.parse(r.stdout) : null; };
  const gleich = g => g && g.state !== "gone" && g.turn === s.turn && g.status?.state === s.status && (g.status?.msg ?? "") === s.msg;
  const g = await lies();
  if (!g) return "fehler";
  if (!gleich(g)) return "erledigt";
  if (wahl.auswahl != null) {
    const o = s.dialog && x.antworten.find(a => a.text === wahl.auswahl);
    if (!o || (await hc(["keys", s.address, String(o.n)])).code !== 0) return "fehler";
    for (let i = 0; i < 5; i++) { await schlafen(300); if (!gleich(await lies())) return "gesendet"; }
    return (await hc(["keys", s.address, "enter"])).code === 0 ? "gesendet" : "fehler";
  }
  if (s.dialog) return "fehler";
  const force = s.status === "blocked" && s.app === "openspec" && g.status?.app === "openspec";
  const r = await hc(["send", "--json", ...(force ? ["--force"] : []), s.address, String(wahl.text ?? "")]);
  return r.code === 0 ? "gesendet" : "fehler";
}

export async function antworten(z, x, wahl, umgebung) {
  if (gesperrt(z, x)) return { gesperrt: true, meldung: "", offen: [], ergebnisse: {} };
  z.laufend.add(x.id);
  try {
    const ergebnisse = {};
    for (const s of x.sitzungen) ergebnisse[s.address] = await eineSitzung(s, x, wahl, umgebung).catch(() => "fehler");
    const werte = Object.values(ergebnisse), offen = Object.keys(ergebnisse).filter(k => ergebnisse[k] === "fehler");
    const meldung = offen.length ? NICHT_ANGEKOMMEN : werte.every(w => w === "erledigt") ? ERLEDIGT : "";
    return { meldung, offen, ergebnisse };
  } finally {
    z.laufend.delete(x.id);
  }
}
