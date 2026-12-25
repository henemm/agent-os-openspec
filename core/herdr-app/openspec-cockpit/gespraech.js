// Eingabefeld für den Leitstand (#1257): an wen eine Nachricht geht, ob sie ankam und was er antwortet. Rein, main.js zeichnet nur.
// leitstand.js kopiert das Einrichten aus dem Mod openspec-leitstand daneben.
import { liesRechner, projekte, startbefehl, bereichsName } from "./leitstand.js";
import { gruppe, anzeigeName } from "./projekte.js";
import { rechnerAnzeige } from "./modell.js";

const gleich = (a, b) => Boolean(a && b) && gruppe(a) === gruppe(b); // dieselbe Projektgruppe wie im Cockpit (#1264)
const maschineAus = adresse => (adresse?.includes("/") ? adresse.slice(0, adresse.lastIndexOf("/")) : null);
const verbunden = (maschinen, name) => maschinen.some(m => m.name === name && m.layout === "ready");

// Alle möglichen Empfänger: laufende Leitstände, danach Projekte, für die einer gestartet werden kann.
// `zuordnung`: Rechnername der Liste zu Name in der App, aus der Einrichtung von openspec-leitstand.
// Leitstände per Label oder Bereichsname; ohne beides am Bereichsnamen mit „Leitstand“, dann höchstens einer je Projektgruppe (#1264).
export function empfaenger(sitzungen, rechnerJson, maschinen, zuordnung = {}) {
  const sicher = s => s.terminal.labels?.["openspec.rolle"] === "leitstand" || s.titel === bereichsName(s.projekt);
  const name = s => String(s.bereich || s.titel || "").trim(); // Bereichsname vor Pane-Titel
  const benannt = sitzungen.filter(s => !sicher(s) && !s.ticket && !/#\d+/.test(name(s)) && /(^|\s)leitstand$|^leitstand\s/i.test(name(s)));
  const kandidaten = [...sitzungen.filter(sicher), ...benannt.filter((s, i) => !benannt.slice(0, i).some(a => gleich(a, s)))];
  const laufend = kandidaten.filter(s => sicher(s) || !kandidaten.some(a => sicher(a) && gleich(a, s)))
    .map(s => ({ projekt: anzeigeName(s.projekt), repo: s.repo ?? null, adresse: s.address, rechner: s.rechner, sitzung: s, ort: null, erreichbar: verbunden(maschinen, maschineAus(s.address)) }));
  const startbar = projekte(liesRechner(rechnerJson).rechner, zuordnung).filter(p => !laufend.some(e => gleich(e, { repo: p.repo })))
    .filter((p, i, alle) => !alle.slice(0, i).some(a => gleich({ repo: a.repo }, { repo: p.repo }))) // ein Eintrag je Gruppe (#1264)
    .map(p => ({ projekt: anzeigeName(p.repo), repo: p.repo, adresse: null, rechner: rechnerAnzeige(p.rechner), sitzung: null, ort: p, erreichbar: verbunden(maschinen, p.maschine) }));
  return [...laufend, ...startbar];
}

// Der gewählte Empfänger; fehlt er, wird das gesagt und nie ein anderer genommen. Ohne Wahl der erste laufende.
export function empfaengerVon(liste, ziel, maschinen) {
  if (!ziel) return liste[0] ?? null;
  return liste.find(e => e.adresse && e.adresse === ziel.adresse) ?? liste.find(e => gleich(e, ziel))
    ?? { projekt: ziel.projekt, repo: ziel.repo ?? null, adresse: null, rechner: "", sitzung: null, ort: null, erreichbar: !ziel.adresse || verbunden(maschinen, maschineAus(ziel.adresse)) };
}

export function lage(e) {
  if (!e.erreichbar) return { art: "getrennt", knopf: "", text: `${e.rechner || "Der Rechner"} ist gerade nicht erreichbar, dein Text bleibt hier stehen` };
  if (!e.sitzung) return e.ort ? { art: "startbar", knopf: "Starten und senden", text: `läuft noch nicht, Enter startet ihn (${e.rechner}) mit deinem Text` }
    : { art: "unmoeglich", knopf: "", text: "läuft nicht und lässt sich von hier nicht starten, weil kein Ordner hinterlegt ist" };
  return { working: { art: "arbeitet", knopf: "Senden", text: "arbeitet gerade, liest deine Nachricht danach" },
    blocked: { art: "rueckfrage", knopf: "", text: "wartet auf deine Antwort zu einer Rückfrage, beantworte sie zuerst" } }[e.sitzung.status]
    ?? { art: "bereit", knopf: "Senden", text: "bereit" };
}

export function start(e, rolle, text) {
  if (!rolle || !e.ort) return null;
  const { command, args } = startbefehl(e.ort, rolle);
  return { command, args: { ...args, focus: false, task: `${args.task} Danach bearbeite diesen Auftrag, den der PO selbst getippt hat: ${text}` } };
}

// Stellt genau einmal zu; null oder der Grund, warum die Zustellung nicht bestätigt ist.
export async function senden(adresse, text, hc) {
  const unklar = "Zustellung nicht bestätigt. Dein Text steht noch im Feld; sieh vor dem nächsten Versuch im Gespräch nach, ob er doch ankam.";
  try {
    const r = await hc(["send", "--json", "--", adresse, text]);
    if (r.code === 0) return null;
    return /"kind":\s*"blocked"/.test(r.stderr + r.stdout) ? "Nicht gesendet: Der Leitstand hat gerade eine Rückfrage an dich. Dein Text steht noch im Feld." : unklar;
  } catch { return unklar; }
}

const ohneLeer = s => s.replace(/\s+/g, ""), merkmal = text => ohneLeer(text).slice(0, 60); // daran wird eine Nachricht wiedererkannt
const LISTE = /^\s*([-•*]|\d+[.)])\s/, WERKZEUG = /^⏺ \w+\(/;
const KEIN_TEXT = /^\s*[✻✽✶✳✢※⎿]|^ {2}(Ran|Read|Searched|Listed|Edited|Wrote) \d|^❯/u;

// Claude bricht Text am Fensterrand um; hier werden daraus wieder ganze Absätze.
function absaetze(zeilen, breite) {
  const erg = [];
  let vorher = null;
  for (const roh of zeilen) {
    const z = roh.trim(), wort = z.split(/\s/)[0];
    if (vorher && z && !LISTE.test(roh) && vorher.trimEnd().length + 1 + wort.length > breite - 3) erg.push(`${erg.pop()} ${z}`);
    else erg.push(z);
    vorher = z ? roh : null;
  }
  return erg.join("\n").trim();
}

// Letzter Text des Leitstands auf genau diese Nachricht; `gelesen`: sie steht schon im Gespräch.
export function antwortVom(bildschirm, nachricht) {
  const zeilen = String(bildschirm ?? "").split("\n"), rahmen = zeilen.flatMap((z, i) => (/^─{20,}/.test(z) ? [i] : []));
  const ende = rahmen.at(-2) ?? zeilen.length, breite = rahmen.length ? zeilen[rahmen.at(-1)].trimEnd().length : 200;
  const eingaben = zeilen.flatMap((z, i) => (i < ende && /^❯ \S/.test(z) ? [i] : [])), gesucht = merkmal(nachricht);
  const bis = i => eingaben.find(k => k > i) ?? ende;
  const i = eingaben.findLast(i => ohneLeer(zeilen.slice(i, Math.min(i + 16, bis(i))).join("")).includes(gesucht));
  if (i === undefined) return { gelesen: false, antwort: "" };
  const teil = zeilen.slice(i + 1, bis(i)), ab = teil.findLastIndex(z => /^⏺ /.test(z) && !WERKZEUG.test(z));
  if (ab < 0) return { gelesen: true, antwort: "" };
  const text = teil.slice(ab).map((z, k) => (k ? z : z.replace("⏺", " "))), schluss = text.findIndex(z => KEIN_TEXT.test(z));
  return { gelesen: true, antwort: absaetze(schluss < 0 ? text : text.slice(0, schluss), breite) };
}

export const doppelt = (vorher, adresse, text) => Boolean(vorher) && vorher.adresse === adresse && merkmal(vorher.text) === merkmal(text);

// Kann ein Fund auf dem Bildschirm schon zu dieser Nachricht gehören? Sonst gälte die alte Antwort auf denselben Text als neue.
export function gehoert(n, s) {
  const neuerZug = (s.terminal.turn ?? 0) > (n.turn ?? 0);
  return neuerZug || Boolean(n.arbeitete && !(n.doppelt && s.status === "working"));
}

// Die Antwort ist fertig: Text da, neuer Zug seit dem Senden, und kein Zug, der schon beim Senden lief.
export function endgueltig(n, s, g) {
  return Boolean(g?.antwort) && (s.terminal?.turn ?? 0) > (n.turn ?? 0) && (s.status !== "working" || !n.arbeitete);
}

// Gelesene Antwort vor gemerkter; beides nur zur selben Nachricht (um).
export function antwortFuer(n, gelesen, gespeichert) {
  if (gelesen?.um === n.um && gelesen.antwort) return gelesen;
  if (gespeichert?.um === n.um && gespeichert.text) return { um: n.um, gelesen: true, antwort: gespeichert.text };
  return gelesen?.um === n.um ? gelesen : { gelesen: false, antwort: "" };
}

// Wo die letzte Nachricht steht. n: { text, phase, turn, arbeitete }, s: Sitzung oder null, g: Ergebnis von antwortVom.
export function standVon(n, s, g) {
  if (n.phase === "start") return { art: "start", text: "Leitstand wird gestartet …" };
  if (n.phase === "zustellung") return { art: "zustellung", text: "Wird zugestellt …" };
  if (!s) return { art: "weg", text: "Angekommen, aber der Leitstand ist gerade nicht zu sehen." };
  if (s.status === "blocked") return { art: "rueckfrage", text: "Der Leitstand hat eine Rückfrage an dich." };
  if (endgueltig(n, s, g)) return { art: "antwort", text: "Der Leitstand hat geantwortet." };
  if (s.status === "working") return n.arbeitete && !g.gelesen ? { art: "wartet", text: "Angekommen. Der Leitstand liest sie nach der laufenden Arbeit." }
    : { art: "arbeitet", text: "Angekommen. Der Leitstand arbeitet …" };
  if (g.antwort) return { art: "antwort", text: "Der Leitstand hat geantwortet." };
  return (s.terminal.turn ?? 0) > (n.turn ?? 0) ? { art: "ohne", text: "Der Leitstand ist fertig. Seine Antwort steht im ganzen Gespräch." } : { art: "angekommen", text: "Angekommen." };
}
