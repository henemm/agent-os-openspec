// Backlog-Reihenfolge und Epic-Zuordnung (#1266): Sortierung, Pläne für GitHub und Datei, Rückgängig, Bedienung. Rein.
// Verglichen wird immer Repo + Nummer ("repo#nr"), nie die Nummer allein. Plätze sind 0-basiert, Texte zählen ab 1.

const OHNE = "Ohne Epic", RANG = { hoch: 0, mittel: 1, niedrig: 2 };
const text = x => (typeof x === "string" ? x : ""), reihe = x => (Array.isArray(x) ? x : []);
const idVon = k => `${k.repo}#${k.nr}`, repoVon = x => text(x).slice(0, text(x).lastIndexOf("#"));
const gleich = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
const nrVon = id => text(id).slice(text(id).lastIndexOf("#") + 1);

// Einsortiertes zuerst in der Folge von `folge`, danach Priorität (hoch, mittel, niedrig, ohne), dann Nummer.
function ordne(liste, folge) {
  const platz = new Map();
  reihe(folge).forEach((x, i) => { if (!platz.has(x)) platz.set(x, i); });
  const wert = k => (platz.has(idVon(k)) ? [0, platz.get(idVon(k)), 0] : [1, RANG[k.prio] ?? 3, Number(k.nr) || 0]);
  const vergleich = (a, b) => { const x = wert(a), y = wert(b); return x[0] - y[0] || x[1] - y[1] || x[2] - y[2]; };
  return [...reihe(liste)].sort(vergleich);
}

const mitTeilen = (e, teile) => ({ ...e, unter: reihe(e.unter).map(u => mitTeilen(u, teile)), issues: ordne(e.issues, teile?.[idVon(e)]) });
const oben = (p, datei) => ({ ...p, epics: ordne(p.epics, datei?.epics), ohneEpic: ordne(p.ohneEpic, datei?.ohneEpic) });

export function sortieren(projekte, datei, teile) {
  return reihe(projekte).map(p => oben({ ...p, epics: p.epics.map(e => mitTeilen(e, teile)) }, datei));
}

// Fundstelle in Teilen eines Epics (issues) oder unter seinen Unter-Epics (unter).
function imBaum(epics, id, besucht = new Set()) {
  for (const e of reihe(epics)) {
    if (besucht.has(e)) continue;
    besucht.add(e);
    for (const [liste, unter] of [[reihe(e.issues), false], [reihe(e.unter), true]]) {
      const i = liste.findIndex(k => idVon(k) === id);
      if (i >= 0) return { key: null, epic: e, liste, label: e.titel, platz: i, knoten: liste[i], unter };
    }
    const t = imBaum(e.unter, id, besucht);
    if (t) return t;
  }
  return null;
}

// Gruppe eines Eintrags: { p, key ("epics" | "ohneEpic" | null), epic, liste, label, platz, knoten, unter }.
function gruppeVon(projekte, id) {
  if (!id) return null;
  for (const p of reihe(projekte)) {
    for (const [key, liste, label] of [["epics", p.epics, p.name], ["ohneEpic", p.ohneEpic, OHNE]]) {
      const i = reihe(liste).findIndex(k => idVon(k) === id);
      if (i >= 0) return { p, key, epic: null, liste, label, platz: i, knoten: liste[i], unter: false };
    }
    const t = imBaum(p.epics, id);
    if (t) return { p, ...t };
  }
  return null;
}

const alleEpics = (epics, besucht = new Set()) =>
  reihe(epics).filter(e => !besucht.has(e) && besucht.add(e)).flatMap(e => [e, ...alleEpics(e.unter, besucht)]);
const epicIm = (p, epicId) => alleEpics(p.epics).find(e => idVon(e) === epicId) ?? null;

export function wo(projekte, id) {
  const g = gruppeVon(projekte, id);
  return g ? { epic: g.epic ? idVon(g.epic) : null, platz: g.platz } : { epic: null, platz: null };
}

export function platzText(projekte, id) {
  const g = gruppeVon(projekte, id);
  return g ? `Platz ${g.platz + 1} von ${g.liste.length} in „${g.label}“` : null;
}

// Datei-Prüfung: vollständig geladene Repos und gültige Einträge je Liste (für das Entfernen veralteter Einträge).
const pruefung = projekte => ({
  voll: reihe(projekte).flatMap(p => p.repos.filter(r => !reihe(p.hinweise).some(h => h.repo === r))),
  gueltig: { epics: reihe(projekte).flatMap(p => p.epics.map(idVon)), ohneEpic: reihe(projekte).flatMap(p => p.ohneEpic.map(idVon)) },
});
const veraltet = (x, key, pr) => pr.voll.includes(repoVon(x)) && !pr.gueltig[key].includes(x);
const teilfolge = (datei, key, repos) => reihe(datei?.[key]).filter(x => repos.includes(repoVon(x)));

// Ersetzt die Teilfolge des Projekts in `key`; fremde Einträge bleiben, veraltete fallen weg.
function ersetzen(datei, key, repos, liste, pr) {
  const neu = { version: 1, epics: reihe(datei?.epics), ohneEpic: reihe(datei?.ohneEpic) };
  neu[key] = [...neu[key].filter(x => !repos.includes(repoVon(x))), ...liste];
  for (const k of ["epics", "ohneEpic"]) neu[k] = neu[k].filter(x => !veraltet(x, k, pr));
  return neu;
}

function obenPlan(projekte, datei, g, nachher, platz) {
  const repos = g.p.repos, pruef = pruefung(projekte), id = idVon(g.knoten);
  return { art: "oben", id, key: g.key, repos, vorher: teilfolge(datei, g.key, repos), nachher, pruef, vonPlatz: g.platz,
    vonName: g.label, datei: ersetzen(datei, g.key, repos, nachher, pruef), schritte: [],
    meldung: `#${g.knoten.nr} steht jetzt in „${g.label}“, Platz ${platz + 1}.` };
}

const verschoben = (liste, id, platz) => { const r = liste.filter(x => x !== id); r.splice(platz, 0, id); return r; };

export function umordnen(projekte, datei, id, platz) {
  const g = gruppeVon(projekte, id);
  if (!g || g.unter) return { fehler: "Dieser Eintrag lässt sich hier nicht umordnen." };
  const ziel = Math.max(0, Math.min(Number(platz) || 0, g.liste.length - 1)), neu = verschoben(g.liste.map(idVon), id, ziel);
  if (!g.epic) {
    const drin = new Set(reihe(datei?.[g.key])), bis = Math.max(ziel, ...neu.map((x, i) => (drin.has(x) ? i : -1)));
    return obenPlan(projekte, datei, g, neu.slice(0, bis + 1), ziel);
  }
  const epic = idVon(g.epic);
  return { art: "reihen", id, vonPlatz: g.platz, vonName: g.label, datei: null, bewegung: { id, epic, platz: ziel },
    schritte: [{ art: "reihen", epic, issue: id, nach: neu[ziel - 1] ?? null, vor: neu[ziel + 1] ?? null }],
    pruefen: { [epic]: g.liste.map(idVon) }, unter: { [epic]: reihe(g.epic.unter).map(idVon) },
    meldung: `#${g.knoten.nr} steht jetzt in „${g.label}“, Platz ${ziel + 1}.` };
}

export function zuordnen(projekte, id, epicId, platz = null) {
  const g = gruppeVon(projekte, id);
  if (!g) return { fehler: "Issue nicht gefunden." };
  if (g.knoten.epic) return { fehler: "Ein Epic lässt sich keinem Epic zuordnen." };
  const alt = g.epic ? idVon(g.epic) : null, nr = g.knoten.nr;
  const basis = { art: "zuordnen", id, vonEpic: alt, vonPlatz: g.platz, vonName: g.label, datei: null };
  if (epicId == null) {
    if (!alt) return { fehler: `#${nr} gehört zu keinem Epic.` };
    return { ...basis, schritte: [{ art: "loesen", epic: alt, issue: id }], bewegung: { id, epic: null, platz: null },
      pruefen: {}, meldung: `#${nr} gehört zu keinem Epic mehr.` };
  }
  const ziel = epicIm(g.p, epicId);
  if (!ziel || ziel === g.knoten) return { fehler: "Nur Epics desselben Projekts nehmen das Issue an." };
  if (epicId === alt) return umordnen(projekte, null, id, platz ?? g.liste.length - 1);
  const teile = reihe(ziel.issues).map(idVon), p = platz == null || platz >= teile.length ? null : Math.max(0, platz);
  const schritte = [{ art: "zuordnen", epic: epicId, issue: id, ersetzen: Boolean(alt) }];
  if (p != null) schritte.push({ art: "reihen", epic: epicId, issue: id, nach: teile[p - 1] ?? null, vor: teile[p] });
  return { ...basis, schritte, bewegung: { id, epic: epicId, platz: p }, pruefen: p == null ? {} : { [epicId]: teile },
    unter: { [epicId]: reihe(ziel.unter).map(idVon) }, meldung: `#${nr} steht jetzt in „${ziel.titel}“, Platz ${(p ?? teile.length) + 1}.` };
}

const klon = k => ({ ...k, unter: reihe(k.unter).map(klon), issues: reihe(k.issues).map(klon) });

function bewegen(projekte, { id, epic, platz }) {
  const g = gruppeVon(projekte, id);
  if (!g) return;
  g.liste.splice(g.platz, 1);
  const ziel = epic ? epicIm(g.p, epic) : null;
  if (g.epic !== ziel) { // Fortschrittszahl folgt der Anzeige (#1355): die GitHub-Summe ist erst nach dem Neuladen neu
    if (g.epic?.gesamt > 0) g.epic.gesamt -= 1;
    if (ziel) ziel.gesamt = (ziel.gesamt ?? 0) + 1;
  }
  if (ziel) ziel.issues.splice(platz ?? ziel.issues.length, 0, g.knoten);
  else g.p.ohneEpic.push(g.knoten);
}

// Sofortige Anzeige; die übergebenen Projekte bleiben unverändert.
export function anwenden(projekte, datei, plan) {
  if (!plan || plan.fehler) return { projekte, datei };
  const neu = reihe(projekte).map(p => ({ ...p, epics: p.epics.map(klon), ohneEpic: p.ohneEpic.map(klon) }));
  const d = plan.datei ?? datei;
  if (plan.bewegung) bewegen(neu, plan.bewegung);
  return { projekte: neu.map(p => oben(p, d)), datei: d };
}

// projekte/datei = Stand nach der Änderung; stellt vorheriges Epic und vorherigen Platz her.
export function rueckgaengig(projekte, datei, plan) {
  if (!plan || plan.fehler) return null;
  if (plan.art === "oben") {
    const g = gruppeVon(projekte, plan.id);
    return g ? obenPlan(projekte, datei, g, plan.vorher, plan.vonPlatz) : null;
  }
  if (plan.art === "reihen") return umordnen(projekte, datei, plan.id, plan.vonPlatz);
  return zuordnen(projekte, plan.id, plan.vonEpic, plan.vonEpic ? plan.vonPlatz : null);
}

const KONFLIKT = nr => `Inzwischen wurde die Reihenfolge woanders geändert. Du siehst jetzt den neuen Stand, #${nr} wurde nicht verschoben.`;
const ausfall = plan => ({ ok: false, art: "fehler", knopf: "Nochmal versuchen",
  meldung: `Nicht gespeichert: GitHub antwortet nicht. #${nrVon(plan.id)} steht wieder in „${plan.vonName}“.` });
const erfolg = (plan, mehr = {}) => ({ ok: true, meldung: plan.meldung, knopf: "Rückgängig ⌘Z", ...mehr });

async function dateiSpeichern(plan, io) {
  const konflikt = datei => ({ ok: false, art: "konflikt", meldung: KONFLIKT(nrVon(plan.id)), datei });
  let stand;
  try { stand = await io.lesen(); } catch { return ausfall(plan); }
  if (!gleich(teilfolge(stand?.datei, plan.key, plan.repos), plan.vorher)) return konflikt(stand?.datei ?? null);
  const neu = ersetzen(stand.datei, plan.key, plan.repos, plan.nachher, plan.pruef);
  try {
    const r = await io.schreiben(neu, stand.sha);
    return erfolg(plan, { datei: neu, sha: r?.sha ?? null });
  } catch (e) {
    if (e?.status !== 409) return ausfall(plan);
    try { return konflikt((await io.lesen())?.datei ?? null); } catch { return ausfall(plan); }
  }
}

// Erst den Stand der betroffenen Epics neu lesen, dann die Schritte der Reihe nach.
export async function speichern(plan, io) {
  if (!plan || plan.fehler) return { ok: false, art: "fehler", meldung: plan?.fehler ?? "" };
  if (plan.datei) return dateiSpeichern(plan, io);
  try {
    for (const [epic, soll] of Object.entries(plan.pruefen ?? {})) {
      const ist = reihe(await io.gh("teile", { epic })).filter(x => !reihe(plan.unter?.[epic]).includes(x));
      if (!gleich(ist, soll)) return { ok: false, art: "konflikt", meldung: KONFLIKT(nrVon(plan.id)) };
    }
  } catch { return ausfall(plan); }
  for (const [i, s] of plan.schritte.entries()) {
    try { await io.gh(s.art, s); } catch { return i === 0 ? ausfall(plan) : { ok: false, art: "neuLaden", neuLaden: true }; }
  }
  return erfolg(plan);
}

export function epicAuswahl(projekte, id, suche = "") {
  const g = gruppeVon(projekte, id);
  if (!g) return { suchfeld: "", eintraege: [] };
  const jetzt = g.epic ? idVon(g.epic) : null, s = text(suche).toLowerCase();
  const eintraege = alleEpics(g.p.epics).filter(e => e !== g.knoten && text(e.titel).toLowerCase().includes(s))
    .map(e => ({ epic: idVon(e), titel: e.titel, hinweis: idVon(e) === jetzt ? "jetzt hier" : null }));
  return { suchfeld: `Epic in ${g.p.name} suchen`, eintraege: [...eintraege, { epic: null, titel: OHNE, hinweis: jetzt ? null : "jetzt hier" }] };
}

// Was ein Ziehen auf `ziel` bedeutet (ohne Sperren): { art, g, epic, platz, label } oder null.
// ziel.gruppe "ohneEpic" (optional) trennt „Ohne Epic“ von der Epic-Liste, beide haben epic null; Epics nimmt sie nicht an.
function zielVon(projekte, id, ziel) {
  const g = gruppeVon(projekte, id);
  if (!g || !ziel || ziel.projekt !== g.p.name || (ziel.gruppe === "ohneEpic" && g.knoten.epic)) return null;
  const jetzt = g.epic ? idVon(g.epic) : null, platz = ziel.platz ?? null;
  if (ziel.epic == null) {
    if (jetzt) return { art: "zuordnen", g, epic: null, platz, label: OHNE };
    return platz == null ? null : { art: "umordnen", g, platz, label: g.label };
  }
  if (g.knoten.epic) return null;
  if (ziel.epic === jetzt) return platz == null ? null : { art: "umordnen", g, platz, label: g.label };
  const e = epicIm(g.p, ziel.epic);
  return e ? { art: "zuordnen", g, epic: ziel.epic, platz, label: e.titel, laenge: reihe(e.issues).length } : null;
}

export function vorschau(projekte, id, ziel) {
  const z = zielVon(projekte, id, ziel);
  if (!z) return null;
  const platz = z.platz ?? z.laenge;
  return platz == null ? `In „${z.label}“ einordnen` : `In „${z.label}“ einordnen, Platz ${platz + 1}`;
}

const filterAn = z => Object.values(z.filter ?? {}).some(Boolean);
function sperre(z, p, umordnen) {
  const zu = meldung => ({ art: "gesperrt", meldung });
  if (z.erreichbar === false) return zu(`GitHub ist nicht erreichbar. Stand von ${z.stand ?? "?"} Uhr, Ändern ist gesperrt.`);
  if (!z.geladen) return zu("Die Reihenfolge ist noch nicht geladen, Ändern ist gesperrt.");
  if (z.speichert) return zu("Die letzte Änderung wird noch gespeichert.");
  if (umordnen && filterAn(z)) return zu("Reihenfolge ändern geht nur ohne Filter");
  if (umordnen && reihe(p?.hinweise).length) return zu("Reihenfolge ändern geht erst, wenn alle Issues geladen sind („Rest laden“).");
  return null;
}

function umordnenAktion(z, g, platz) {
  if (!g || g.unter || platz == null || platz < 0 || platz >= g.liste.length || platz === g.platz) return null;
  return sperre(z, g.p, true) ?? { art: "umordnen", id: idVon(g.knoten), platz };
}

function epicAktion(z) {
  const g = gruppeVon(z.projekte, z.gewaehlt);
  if (!g || g.knoten.epic) return null;
  return sperre(z, g.p, false) ?? { art: "epic-waehlen", id: idVon(g.knoten) };
}

// ⌥↑/⌥↓ umordnen, E Epic wählen, ⌘Z Rückgängig; alles andere und andere Ansichten: null.
export function taste(e, z) {
  if (!e || z?.ansicht !== "backlog") return null;
  const key = text(e.key), alt = e.altKey && !e.metaKey && !e.ctrlKey, ohne = !e.altKey && !e.metaKey && !e.ctrlKey;
  if (alt && (key === "ArrowUp" || key === "ArrowDown")) {
    const g = gruppeVon(z.projekte, z.gewaehlt);
    return g ? umordnenAktion(z, g, g.platz + (key === "ArrowUp" ? -1 : 1)) : null;
  }
  if (ohne && key.toLowerCase() === "e") return epicAktion(z);
  if (e.metaKey && !e.altKey && !e.ctrlKey && !e.shiftKey && key.toLowerCase() === "z")
    return z.letzte ? sperre(z, null, false) ?? { art: "rueckgaengig" } : null;
  return null;
}

export function ziehen(z, id, ziel) {
  const w = zielVon(z?.projekte, id, ziel);
  if (!w) return null;
  if (w.art === "umordnen") return umordnenAktion(z, w.g, w.platz);
  return sperre(z, w.g.p, false) ?? { art: "zuordnen", id, epic: w.epic, platz: w.platz };
}

export function knoepfe(z) {
  const g = gruppeVon(z?.projekte, z?.gewaehlt);
  if (!g) return [];
  return [["↑ Höher", g.platz - 1], ["↓ Tiefer", g.platz + 1], ["Ganz nach oben", 0]]
    .map(([text, platz]) => ({ text, aktion: umordnenAktion(z, g, platz) }))
    .concat({ text: "Epic zuordnen", aktion: epicAktion(z) });
}
