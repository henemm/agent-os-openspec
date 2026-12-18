// Lagebild des Dirigenten (#1118): ordnet die Datei des Dienstes dem Epic der fokussierten Sitzung zu.
// Reine Funktionen ohne Import; main.js liest die Datei und zeichnet nur.
const SCHRITTE = { phase1_context: "Kontext", phase2_analyse: "Analyse", phase3_spec: "Spezifikation",
  phase4_approved: "Freigegeben", phase5_tdd_red: "Tests", phase6_implement: "Umsetzung",
  phase6b_adversary: "Gegenprüfung", phase7_validate: "Abnahme", phase8_complete: "Auslieferung" };
const REIHE = ["wartet_auf_po", "haengt_fest", "steht", "arbeitet", "ausgeliefert", "als_naechstes", "wartet"];
const SYMBOL = { wartet_auf_po: "du", haengt_fest: "du", steht: "du", arbeitet: "arbeitet", ausgeliefert: "ring",
  als_naechstes: "ring" };
const ZEITABLAUF = 60000;

const objekt = x => x !== null && typeof x === "object" && !Array.isArray(x);
const liste = x => (Array.isArray(x) ? x : []);
export const zeilenVon = v => liste(v.zeilen).filter(objekt);
const aus = (tabelle, schluessel) => (Object.hasOwn(tabelle, schluessel) ? tabelle[schluessel] : undefined);

function uhr(sekunden) {
  if (typeof sekunden !== "number") return "?";
  const d = new Date(sekunden * 1000), zwei = n => String(n).padStart(2, "0");
  return `${zwei(d.getHours())}:${zwei(d.getMinutes())}`;
}

function dauer(seit, jetzt) {
  if (typeof seit !== "number") return "";
  const min = Math.floor((jetzt - seit * 1000) / 60000);
  return min < 1 ? "<1m" : min < 60 ? `${min}m` : min < 1440 ? `${Math.floor(min / 60)}h` : `${Math.floor(min / 1440)}d`;
}

// Datei-Inhalt (null = fehlt) zu { daten, fehler }; fehler: "fehlt", "unlesbar" oder null.
export function liesDatei(text) {
  if (text == null) return { daten: null, fehler: "fehlt" };
  let daten = null;
  try { daten = JSON.parse(text); } catch { daten = null; }
  const gut = objekt(daten) && typeof daten.zeitpunkt === "number" && Array.isArray(daten.vorhaben);
  return gut ? { daten, fehler: null } : { daten: null, fehler: "unlesbar" };
}

// Bezug einer Karte: Nummer aus dem Label, sonst „#N“ am Anfang des Namens; Repo = Projekt.
export function bezugVon(karte) {
  if (!karte) return null;
  return { repo: karte.projekt ?? "", nr: karte.nr || (String(karte.titel ?? "").match(/^#(\d+)/)?.[1] ?? "") };
}

// Epic zum Bezug: das Epic selbst, dann eines mit offener Zeile, dann das erste Treffer-Epic.
export function epicVon(daten, bezug) {
  if (!objekt(daten) || !bezug?.nr) return null;
  const eigen = z => z.repo === bezug.repo && String(z.n) === bezug.nr;
  const epics = liste(daten.vorhaben).filter(v => objekt(v) && v.art === "epic");
  const selbst = epics.find(v => v.schluessel === `epic:${bezug.repo}#${bezug.nr}`);
  const treffer = epics.filter(v => zeilenVon(v).some(eigen));
  return selbst ?? treffer.find(v => zeilenVon(v).some(z => eigen(z) && z.zustand !== "fertig")) ?? treffer[0] ?? null;
}

function verweise(z) {
  const fremd = liste(z.fremde_vorgaenger), alle = fremd.length ? fremd : liste(z.wartet_auf);
  const eigen = `${z.repo}#`;
  return alle.filter(x => x != null).map(String).map(x => (x.startsWith(eigen) ? x.slice(eigen.length - 1) : x)).join(", ");
}

// Text unter einer Lagebild-Zeile; fehlende Teile entfallen.
export function zeilenText(z, jetzt) {
  const phase = aus(SCHRITTE, z.phase), zeit = dauer(z.seit, jetzt), vor = verweise(z);
  const teile = {
    wartet_auf_po: ["wartet auf dich", phase, zeit],
    haengt_fest: ["hängt fest", vor && `wartet auf ${vor}`],
    steht: ["steht", phase || z.grund, z.modell, z.rechner, zeit],
    arbeitet: [phase || "arbeitet", z.modell, z.rechner, zeit],
    ausgeliefert: ["ausgeliefert"],
    als_naechstes: ["als Nächstes"],
    wartet: vor ? [`wartet auf ${vor}`] : ["wartet", z.grund],
  };
  return (aus(teile, z.zustand) ?? [String(z.zustand)]).filter(Boolean).join(" · ");
}

export function alter(daten, jetzt) {
  const s = jetzt / 1000 - daten.zeitpunkt, min = Math.floor(s / 60);
  return s >= 900 ? `Dienst steht, Stand vor ${min} Min` : s >= 360 ? `VERALTET, Stand vor ${min} Min` : "";
}

function zeilen(ep, jetzt) {
  const rang = z => (REIHE.includes(z.zustand) ? REIHE.indexOf(z.zustand) : REIHE.length);
  return zeilenVon(ep).filter(z => z.zustand !== "fertig").map((z, i) => [rang(z), i, z])
    .sort((a, b) => a[0] - b[0] || a[1] - b[1])
    .map(([, , z]) => ({ nr: `#${z.n}`, titel: String(z.titel ?? ""), kennung: String(z.kennung ?? ""),
      text: zeilenText(z, jetzt), symbol: aus(SYMBOL, z.zustand) ?? "wartet" }));
}

// Alles, was der Abschnitt „Lagebild“ zeigt, aus dem geladenen Stand.
export function abschnitt(stand, bezug, jetzt) {
  const { daten, fehler } = stand ?? {}, zeigen = Boolean(daten) && (fehler == null || fehler === "weg");
  const meldungen = [{ fehlt: "Kein Lagebild vorhanden", unlesbar: "Lagebild nicht lesbar",
    weg: "Rechner des Dirigenten nicht erreichbar" }[fehler]];
  const alt = zeigen ? alter(daten, jetzt) : "";
  const aus = { kopf: zeigen ? `LAGEBILD · Stand ${uhr(daten.zeitpunkt)}` : "LAGEBILD", meldungen: [...meldungen, alt]
    .filter(Boolean), blass: Boolean(alt), kein: "", epic: "", repo: "", fertig: "", ausfall: "", zeilen: [] };
  const ep = zeigen ? epicVon(daten, bezug) : null;
  if (zeigen && !ep) aus.kein = bezug?.nr ? `Kein Epic für #${bezug.nr}` : "Kein Epic für diese Sitzung";
  if (!ep) return aus;
  const kopf = String(ep.schluessel).match(/^epic:(.*)#(\d+)$/), fertig = zeilenVon(ep).filter(z => z.zustand === "fertig");
  return Object.assign(aus, { epic: `Epic #${kopf?.[2] ?? ""}`, repo: kopf?.[1] ?? "", zeilen: zeilen(ep, jetzt),
    fertig: fertig.length ? `${fertig.length} fertig` : "", ausfall: ep.ausfall ? `Ausfall, Stand ${uhr(ep.zeitpunkt)}` : "" });
}

// Laden: nie zwei Lesungen zugleich; nach 60 s ohne Antwort gilt der Rechner als nicht erreichbar.
export function neuerLader() {
  return { stand: { daten: null, fehler: null }, lesung: null, seit: 0, zaehler: 0 };
}

// Gibt die Marke einer neuen Lesung zurück oder null, wenn nicht gelesen werden soll.
export function takt(l, jetzt, sichtbar, pruefen) {
  if (!sichtbar || pruefen || (l.lesung !== null && jetzt - l.seit < ZEITABLAUF)) return null;
  if (l.lesung !== null) l.stand = { daten: l.stand.daten, fehler: "weg" };
  l.lesung = ++l.zaehler;
  l.seit = jetzt;
  return l.lesung;
}

// Antwort einer Lesung: { text } oder { abgelehnt: true }; verspätete Antworten werden verworfen.
export function antwort(l, marke, erg) {
  if (marke === null || marke !== l.lesung) return;
  l.lesung = null;
  l.stand = erg.abgelehnt ? { daten: l.stand.daten, fehler: "weg" } : liesDatei(erg.text);
}
