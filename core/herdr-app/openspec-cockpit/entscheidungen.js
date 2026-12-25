// Entscheidungsstapel (#1229): was auf den PO wartet, über alle Rechner, und wie eine Antwort zugestellt wird.
// Reine Funktionen ohne Import; Erkennung und Zustellung stammen aus der früheren Liste „Braucht dich“ (#1172).
export const STEHT_AB = 60 * 60000, FRIST = 8000; // ab 1 Std. Warten „steht“; so lange geht Rückgängig

export const standVon = t => ({ turn: t.turn, status: ruhig(t.status), msg: t.report?.msg ?? "" });

export function dauer(seit, jetzt) {
  if (seit == null) return "";
  const min = Math.floor((jetzt - seit) / 60000);
  return min < 1 ? "gerade eben" : min < 60 ? `seit ${min} Min.` : min < 1440 ? `seit ${Math.floor(min / 60)} Std.` : `seit ${Math.floor(min / 1440)} Tg.`;
}

// Ein gelesener Bildschirm gilt nur für denselben Zug und denselben Dialog.
// „done“ wird beim Ansehen zu „idle“, es bleibt dieselbe Frage.
const ruhig = status => (status === "done" ? "idle" : status);
const gilt = (l, t) => Boolean(l) && l.turn === t.turn && l.status === ruhig(t.status) && l.msg === (t.report?.msg ?? "");

function teile(text) {
  const i = text.indexOf(" — ");
  return [(i < 0 ? text : text.slice(0, i)).replace(/[`*]/g, "").trim(), i < 0 ? "" : text.slice(i + 3).trim()];
}

// Fußzeile der letzten Antwort (nur nach der letzten Eingabe des PO): { du, schritt, warum } oder null.
// #1480 R2: Satz des Hooks (phase_listener.py), wenn er die Freigabe angenommen hat; die Frage davor ist beantwortet.
const ANGENOMMEN = "Freigabe gilt; die Umsetzung läuft in einer frischen Sitzung weiter.";
// #1480 R3: ein lokaler Kurzbefehl „❯ /…“ mit bloßer Ausgabezeile „⎿“ ist keine Eingabe des PO.
const kurzbefehl = (zeilen, i) => /^❯ \//.test(zeilen[i]) && /^⎿/u.test(zeilen.slice(i + 1).find(z => z.trim())?.trim() ?? "");
function fusszeile(text) {
  const zeilen = String(text ?? "").split("\n"), eingabe = zeilen.findLastIndex((z, i) => /^❯ \S/.test(z) && !kurzbefehl(zeilen, i));
  const frage = zeilen.findLastIndex(z => /^❗ Du/u.test(z.trim()));
  if (frage >= 0 && zeilen.slice(frage + 1).some(z => z.includes(ANGENOMMEN))) return { du: false, schritt: "", warum: "" };
  const z = zeilen.slice(eingabe + 1).map(z => z.trim()).findLast(z => /^(❗ Du|⏳|✅)/u.test(z));
  if (!z) return null;
  const [schritt, warum] = teile(z.replace(/^❗ Du:?\s*/u, ""));
  // „❗ Du: nichts, …“ ist keine Frage an den PO (#1205)
  return { du: z.startsWith("❗") && !/^(nichts|keine?|nix)\b/iu.test(schritt), schritt, warum };
}

// Was eine Antworterklärung beendet: nächste Antwort, Trennlinie, Bedienhinweis.
const ENDE = /^(?:❯\s*)?\d+\.\s|^[─━╌]|^(?:Enter|Esc|Tab|↑|↓)\b.*(?:select|navigate|cancel|toggle)/u;

// Alle in einem Text genannten Tickets (#N), je einmal, in der Reihenfolge des Auftretens (#1300).
export const genannte = text => [...new Set([...String(text ?? "").matchAll(/(?<![\w&])#(\d+)\b/g)].map(m => m[1]))];

// Ticket der Entscheidung: das der Sitzung, sonst die in der Frage genannten; nie ein geratenes.
const tickets = (s, frage) => (/^\d+$/.test(s.ticket) ? [s.ticket] : genannte(frage));

// Antworten eines Dialogs vom Bildschirm; eine Reiterleiste heißt mehrere Fragen, dann nur in der Sitzung.
export function antwortenVom(text) {
  const zeilen = String(text ?? "").split("\n"), antworten = [];
  if (zeilen.some(z => /^\s*←.*☐.*→\s*$/u.test(z))) return [];
  zeilen.forEach((z, i) => {
    const m = z.match(/^\s*(?:❯\s*)?(\d+)\.\s+(.+)$/u);
    if (!m || /^(Type something|Chat about this)/.test(m[2])) return;
    if (m[1] === "1") antworten.length = 0; // nur die letzte Liste ist der Dialog, frühere stehen im Verlauf
    const roh = m[2].trim(), folge = [];
    for (let j = i + 1; j < zeilen.length && zeilen[j].trim() && !ENDE.test(zeilen[j].trim()); j++) folge.push(zeilen[j].trim()); // umbrochene Erklärung (#1300)
    antworten.push({ n: Number(m[1]), text: roh.replace(/\s*\(Recommended\)$/, ""), empfohlen: /\(Recommended\)$/.test(roh),
      beschreibung: folge.join(" ") });
  });
  return antworten;
}

// Freigabewörter als eine Antwort; nie als Empfehlung, damit die Eingabetaste sie nicht auslöst.
function freigabe(schritt, warum, name) {
  const wort = (text, wort) => [{ n: 1, text, wort, empfohlen: false, beschreibung: `sendet „${wort}“ an die Sitzung` }];
  if (schritt === "approved") return ["Freigabe", `Anforderungen für „${name}“ freigeben?`, wort("Freigeben", "approved")];
  if (schritt === "override") return ["Ausnahme", "Einmalig am Prüfschritt vorbei?", wort("Erlauben", "override")];
  if (schritt.includes("Test möglich")) return ["Gerätetest", warum || `Gerätetest für „${name}“?`, wort("Jetzt ist ein Test möglich", "jetzt ist ein Test möglich")];
  return ["Rückfrage", warum || schritt || name, []];
}

// Die angehängte Liste „(Antwort / Antwort)“ am Ende der Meldung gehört nicht zur Frage.
function frageAus(msg) {
  const frage = String(msg ?? "").replace(/^answer:\s*/, "");
  if (!frage.endsWith(")")) return frage;
  let tiefe = 0, i = frage.length - 1;
  for (; i >= 0; i--) { tiefe += frage[i] === ")" ? 1 : frage[i] === "(" ? -1 : 0; if (tiefe === 0) break; }
  return i > 0 ? frage.slice(0, i).trim() : frage;
}

function dialog(r, antworten, name) {
  if (r?.kind !== "permission") return ["Rückfrage", frageAus(r?.msg) || name, antworten];
  const m = String(r.msg).match(/^approve\s+([^:]+):\s*(.*)$/s);
  return ["Erlaubnis", m ? `Darf die Sitzung ${m[1]} benutzen: ${m[2]}?` : String(r.msg), antworten];
}

// Entscheidung einer Sitzung (siehe modell.js) oder null.
function eintrag(s, l, jetzt) {
  const t = s.terminal, r = t.report, label = n => String(t.labels?.["openspec." + n] ?? "");
  const gelesen = gilt(l, t) ? l.text : null, fuss = gelesen === null ? null : fusszeile(gelesen);
  let werte, istDialog = false;
  if (t.status === "blocked" && r?.app === "openspec") werte = freigabe(...teile(String(r.msg ?? "")), s.titel);
  else if (t.status === "blocked") { istDialog = true; werte = dialog(r, gelesen === null ? [] : antwortenVom(gelesen), s.titel); }
  else if (ruhig(t.status) !== "idle") return null;
  else if (fuss) { if (!fuss.du) return null; werte = freigabe(fuss.schritt, fuss.warum, s.titel); }
  else if (label("turn") === "du") werte = freigabe(label("next"), "", s.titel);
  else return null;
  const roh = [r?.msg, fuss?.schritt, fuss?.warum, label("next"), werte[1]].map(x => String(x ?? "")).join(" "); // #1378 F001
  // F009: Signal des Hooks (herdr_needs_you.py), der die ungekürzte „❗ Du:“-Zeile kennt
  const nurPO = label("nurpo") === "1" || NUR_PO.some(re => re.test(roh)) || werte[2].some(a => NUR_PO.some(re => re.test(a.wort ?? "")));
  const [art, frage, antworten] = werte, stand = { ...standVon(t), app: r?.app ?? "" }, nummern = tickets(s, frage);
  const briefing = !istDialog && antworten[0]?.wort === "approved" && label("briefing"); // Briefing zur Freigabe (#1344)
  return { id: JSON.stringify([s.address, stand.turn, stand.status, stand.msg]), art, frage, antworten, dialog: istDialog, nurPO,
    ...(briefing ? { grundlagePfad: briefing } : {}),
    sitzung: s, projekt: s.projekt, repo: s.repo ?? null, ticket: nummern[0] ?? "", tickets: nummern, seit: s.since, dauer: dauer(s.since, jetzt),
    steht: s.since != null && jetzt - s.since >= STEHT_AB, stand };
}

// Vom Leitstand abgelegte Entscheidungen (#1205): je Label `openspec.frage.<Unixzeit>` eine, unabhängig davon, was die Sitzung gerade tut.
// Die Grundlage dazu (#1297) nennt das Label `openspec.grundlage.<Zeit>` mit dem Pfad der Datei.
const ABGELEGT = "openspec.frage.", GRUNDLAGE = "openspec.grundlage.";
function abgelegte(s, jetzt) {
  const labels = s.terminal.labels ?? {};
  return Object.entries(labels).filter(([k, v]) => k.startsWith(ABGELEGT) && v).map(([label, frage]) => {
    const zeit = label.slice(ABGELEGT.length), seit = parseInt(zeit, 10) * 1000 || null, nummern = tickets(s, frage);
    const grundlagePfad = String(labels[GRUNDLAGE + zeit] ?? "") || null;
    return { id: JSON.stringify([s.address, label, frage]), art: "Entscheidung", frage, antworten: [], dialog: false, label, grundlagePfad,
      sitzung: s, projekt: s.projekt, repo: s.repo ?? null, ticket: nummern[0] ?? "", tickets: nummern, seit, dauer: dauer(seit, jetzt),
      steht: seit != null && jetzt - seit >= STEHT_AB, stand: standVon(s.terminal) };
  });
}

// Alles Offene einer Sitzung; neben Abgelegtem zählt nur noch ein Dialog, die Fußzeile „❗ Du“ meint dieselben Fragen.
function eintraege(s, l, jetzt) {
  const offen = abgelegte(s, jetzt), x = eintrag(s, l, jetzt);
  return x && (x.dialog || !offen.length) ? [x, ...offen] : offen;
}

// Sitzungen, deren Bildschirm für den jetzigen Zug noch zu lesen ist.
export function lesauftraege(sitzungen, lesen) {
  return sitzungen.filter(s => ruhig(s.terminal.status) === "idle" || (s.terminal.status === "blocked" && s.terminal.report?.app !== "openspec"))
    .filter(s => !gilt(lesen?.[s.address], s.terminal));
}

// #1378: Läuft im Projekt ein Leitstand (Label `openspec.rolle=leitstand`), fragen seine Arbeitssitzungen zuerst ihn.
// Ihre Karte erscheint beim PO erst nach LEITSTAND_FRIST Warten oder bei unbekanntem Wartebeginn; abgelegte Fragen,
// Karten des Leitstands selbst und Wörter, die nur der PO geben kann (override, „Test möglich“, irgendwo in der
// Meldung, im Zweifel sichtbar), bleiben sofort sichtbar. Als Leitstand zählt nur, wen Herdr als Agent führt
// (Ersatzeinträge haben keinen Status); der Platzhalter „Ohne Projekt“ (OHNE_PROJEKT in projekte.js) blendet nichts aus.
export const LEITSTAND_FRIST = 15 * 60000;
const NUR_PO = [/\boverride\b/i, /test\b.*möglich/iu], OHNE_PROJEKT = "Ohne Projekt";
const istLeitstand = s => s.terminal.labels?.["openspec.rolle"] === "leitstand";
function beimLeitstand(x, projekte, jetzt) {
  return !x.label && !x.nurPO && !istLeitstand(x.sitzung) && (projekte.has(x.projekt) || projekte.has(x.repo))
    && x.seit != null && jetzt - x.seit < LEITSTAND_FRIST;
}

// #1480 R1: Fußzeile oder Label eines Leitstands, deren Tickets alle einer anderen Arbeitssitzung gehören, ist
// doppelt oder überholt; fragt die Arbeitssitzung wirklich, hat sie ihre eigene Karte. Abgelegtes, Dialoge und Hook-Freigaben bleiben.
// K1 (F001): nur eine Sitzung desselben Projekts, die arbeitet, blockiert ist oder selbst eine Karte hat.
const gleichesProjekt = (a, b) => Boolean(a) && a !== OHNE_PROJEKT && a === b;
function verwiesen(x, sitzungen, alle) {
  if (!istLeitstand(x.sitzung) || x.label || x.dialog || (x.stand.status === "blocked" && x.stand.app === "openspec") || !x.tickets.length) return false;
  const s = x.sitzung, aktiv = o => ["working", "blocked"].includes(o.terminal.status) || alle.some(y => y.sitzung === o);
  return x.tickets.every(t => sitzungen.some(o => o !== s && !istLeitstand(o) && String(o.ticket ?? "") === t
    && (gleichesProjekt(o.projekt, s.projekt) || gleichesProjekt(o.repo, s.repo)) && aktiv(o)));
}

// Älteste zuerst; „Später“ stellt hinten an, `vorn` (angeklickt) ganz nach vorn. `weg`: beantwortete Kennungen.
// `amLeitstand` (Set, optional) bekommt die Adressen der Sitzungen, deren Karte beim Leitstand liegt (#1378 F004).
// `lebend` (#1502): Grundlage-Kennungen der Themen, die jetzt auf den PO warten (themen.js); nur deren abgelegte Karten erscheinen.
export function stapel(sitzungen, lesen, { jetzt, weg = new Set(), spaeter = {}, vorn = null, amLeitstand = null, lebend = null }) {
  const leitstaende = new Set(sitzungen.filter(s => istLeitstand(s) && String(s.status ?? "")).flatMap(s => [s.projekt, s.repo]) // Ordner oder Repo (F008)
    .filter(p => p && p !== OHNE_PROJEKT));
  const beimPO = x => !beimLeitstand(x, leitstaende, jetzt) || (amLeitstand?.add(x.sitzung.address), false);
  const alle = sitzungen.flatMap(s => eintraege(s, lesen?.[s.address], jetzt)), wartet = new Set(lebend ?? []);
  const lebt = x => !x.label || wartet.has(x.label.slice(ABGELEGT.length));
  return alle.filter(x => lebt(x) && !weg.has(x.id) && !verwiesen(x, sitzungen, alle) && beimPO(x))
    .sort((a, b) => (b.id === vorn) - (a.id === vorn) || (spaeter[a.id] ?? 0) - (spaeter[b.id] ?? 0)
      || (a.seit ?? Infinity) - (b.seit ?? Infinity) || (a.id < b.id ? -1 : 1));
}

// Was eine Taste im Stapel auslöst: { wahl } | { tun } | null.
export function taste(key, x) {
  if (key === "backspace") return { tun: "rueckgaengig" };
  if (!x) return null;
  const empfohlen = x.antworten.find(a => a.empfohlen);
  if (key === "enter") return empfohlen ? { wahl: { antwort: empfohlen } } : null;
  if (/^[1-9]$/.test(key)) { const a = x.antworten.find(a => a.n === Number(key)); return a ? { wahl: { antwort: a } } : null; }
  return { a: x.dialog ? null : { tun: "anders" }, o: { tun: "oeffnen" }, right: { tun: "spaeter" } }[key] ?? null;
}

// Löscht nach der Antwort die Grundlage einer abgelegten Frage auf dem Rechner der Sitzung (#1345), nur den
// eigenen Pfad: absolut, ohne „..“, Dateiname <Kennung>.json. Ein Fehler beim Löschen ändert nichts am Ergebnis.
async function wegraeumen(x, hc) {
  const pfad = String(x.grundlagePfad ?? ""), kennung = x.label.slice(ABGELEGT.length), a = x.sitzung.address, schnitt = a.lastIndexOf("/");
  if (!kennung || !pfad.startsWith("/") || pfad.split("/").includes("..") || !pfad.endsWith(`/${kennung}.json`)) return;
  try { await hc(["exec", ...(schnitt > 0 ? ["--on", a.slice(0, schnitt)] : []), "rm", "-f", "--", pfad]); } catch { /* bleibt liegen */ }
}

// Prüft, ob die Sitzung noch dieselbe Frage stellt, und stellt dann zu: "gesendet" | "erledigt" | "fehler".
export async function zustellen(x, wahl, { hc, schlafen }) {
  const adresse = x.sitzung.address, { status, turn, msg, app } = x.stand;
  const lies = async () => { const r = await hc(["get", adresse, "--json"]); return r.code === 0 ? JSON.parse(r.stdout) : null; };
  const gleich = g => g && g.state !== "gone" && g.turn === turn && ruhig(g.status?.state) === status && (g.status?.msg ?? "") === msg;
  try {
    const g = await lies();
    if (!g) return "fehler";
    if (x.label) {
      if (g.state === "gone" || !g.labels?.[x.label]) { await wegraeumen(x, hc); return "erledigt"; }
      if (g.labels[x.label] !== x.frage) return "erledigt"; // inzwischen eine andere Frage: Datei bleibt (#1345)
      const force = g.status?.state === "blocked" && g.status.app === "openspec" ? ["--force"] : []; // nie in einen echten Dialog tippen
      const r = await hc(["send", "--json", ...force, adresse, `Antwort auf deine Frage „${x.frage}“: ${wahl.text ?? wahl.antwort?.text}`]); // Knopf der Karte (#1297)
      if (r.code !== 0) return "fehler";
      await hc(["label", adresse, `${x.label}=`]);
      if (x.grundlagePfad) await hc(["label", adresse, `${GRUNDLAGE}${x.label.slice(ABGELEGT.length)}=`]); // #1297
      await wegraeumen(x, hc);
      return "gesendet";
    }
    if (!gleich(g)) return "erledigt";
    if (x.dialog) {
      if (!wahl.antwort || (await hc(["keys", adresse, String(wahl.antwort.n)])).code !== 0) return "fehler";
      for (let i = 0; i < 5; i++) { await schlafen(300); if (!gleich(await lies())) return "gesendet"; }
      return (await hc(["keys", adresse, "enter"])).code === 0 ? "gesendet" : "fehler";
    }
    const force = status === "blocked" && app === "openspec" ? ["--force"] : [];
    const r = await hc(["send", "--json", ...force, adresse, wahl.text ?? wahl.antwort.wort]);
    return r.code === 0 ? "gesendet" : "fehler";
  } catch { return "fehler"; }
}
