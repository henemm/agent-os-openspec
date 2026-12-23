// Offene Themen der Leitstände für die Übersicht (#1380): aus gelesenen thema.json (#1379) die Zeilen „Mit dir zu klären“
// und „Für dich entschieden“, die Vorbelegungen des Eingabefelds und das Lesen je Rechner. Rein, ohne Import; main.js zeichnet nur.
export const LESEABSTAND = 15000;
const STIL = "rahmen"; // alle Möglichkeiten gleich gezeichnet, die empfohlene nie anders (AC-3)
const ALTER = 24 * 3600000, HOECHSTENS = 5; // #1490: nur Entscheidungen des Leitstands der letzten 24 Stunden
const PRUEFFRIST = 4 * 3600000; // #1489: offen nur, wenn zuletzt vor höchstens 4 Stunden geprüft

const text = x => (typeof x === "string" ? x.trim() : "");
const kurz = t => text(t).replace(/^[^#]*\//, "").toLowerCase(); // „henemm/beispiel#812“ und „beispiel#812“ sind dasselbe Ticket
export const gleichesTicket = (a, b) => Boolean(text(a) && text(b)) && kurz(a) === kurz(b);
const objekt = s => { try { const d = JSON.parse(s); return d && typeof d === "object" && !Array.isArray(d) ? d : null; } catch { return null; } };
const lesbar = s => typeof s === "string" && objekt(s) !== null;
// „YYYY-MM-DD HH:MM“ in Ortszeit, wie entscheidung.py es schreibt.
const zeitpunkt = s => { const m = /^(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d)$/.exec(text(s)); return m ? new Date(m[1], m[2] - 1, m[3], m[4], m[5]).getTime() : NaN; };

// Ein vollständiges Thema (Thema-Text, Ticket, mindestens eine Möglichkeit mit Titel), sonst null.
function thema(rechner, { schluessel, text: roh }) {
  const d = typeof roh === "string" ? objekt(roh) : null;
  const moeglich = Array.isArray(d?.moeglichkeiten) ? d.moeglichkeiten.filter(m => m && text(m.titel)) : [];
  if (!d || !text(d.thema) || !text(d.ticket) || !moeglich.length) return null;
  return { d, moeglich, kopf: { schluessel, rechner, ticket: text(d.ticket), thema: text(d.thema) } };
}

function offenZeile({ d, moeglich, kopf }, jetzt) {
  const seit = Math.round(Number(d.abgelegt) * 1000), emp = d.empfehlung ?? {};
  const moeglichkeiten = moeglich.map(m => ({ id: m.id, titel: text(m.titel), folge: text(m.folge), stil: STIL,
    zusatz: m.id === emp.id ? (text(emp.grund) ? `Empfehlung: ${text(emp.grund)}` : "Empfehlung") : "" }));
  return Number.isFinite(seit) ? { ...kopf, seit, wartet: jetzt - seit, von: "", moeglichkeiten } : null;
}

function entschiedenZeile({ d, kopf }, jetzt) {
  const um = zeitpunkt(d.entschieden);
  return text(d.entschieden_von) === "Leitstand" && text(d.satz) && Number.isFinite(um) && jetzt - um <= ALTER ? { ...kopf, satz: text(d.satz), um } : null;
}

// roh = { <rechner>: [ { schluessel, text } ] }; ältestes offenes Thema zuerst, das zum Ticket `vorn` davor (AC-7).
export function zeilen(roh, jetzt, vorn = null) {
  const alle = Object.entries(roh ?? {}).flatMap(([rechner, liste]) => (Array.isArray(liste) ? liste : []).map(f => f && thema(rechner, f)).filter(Boolean));
  const geprueft = d => jetzt - Number(d.geprueft ?? d.abgelegt) * 1000 <= PRUEFFRIST;
  const offen = alle.filter(x => x.d.zustand === "offen" && geprueft(x.d)).map(x => offenZeile(x, jetzt)).filter(Boolean)
    .sort((a, b) => a.seit - b.seit).sort((a, b) => Number(gleichesTicket(b.ticket, vorn)) - Number(gleichesTicket(a.ticket, vorn)));
  const entschieden = alle.filter(x => x.d.zustand === "entschieden").map(x => entschiedenZeile(x, jetzt)).filter(Boolean)
    .sort((a, b) => b.um - a.um).slice(0, HOECHSTENS);
  return { offen: offen.map((x, i) => ({ ...x, von: offen.length > 1 ? `Thema ${i + 1} von ${offen.length}` : "" })), entschieden };
}

export const nachfragenText = schluessel => `[Thema ${schluessel}] `;
export const wahlText = (schluessel, titel) => `[Thema ${schluessel}] Ich wähle: ${titel}`;
export const andersText = (thema, ticket) => `Zu „${thema}“ (${ticket}) möchte ich es anders: `;

// Erreichbar und zuletzt vor mindestens 15 Sekunden (oder nie) gelesen.
export function lesenGate(stand, rechner, jetzt, erreichbar) {
  const zuletzt = stand?.zeit?.[rechner];
  return Boolean(erreichbar) && (zuletzt == null || jetzt - zuletzt >= LESEABSTAND);
}

// Liest die fälligen Rechner über `ausfuehren(rechner)` (hc exec); bei Fehler bleibt der alte Stand des Rechners,
// eine unlesbare Datei behält ihren letzten guten Text, fremde Rechner bleiben unberührt.
export async function lesen(stand, rechnerListe, jetzt, ausfuehren) {
  const zeit = { ...(stand?.zeit ?? {}) }, roh = { ...(stand?.roh ?? {}) };
  await Promise.all((rechnerListe ?? []).filter(r => lesenGate(stand, r.rechner, jetzt, r.erreichbar)).map(async ({ rechner }) => {
    let neu = null;
    try { neu = await ausfuehren(rechner); } catch { neu = null; }
    zeit[rechner] = jetzt;
    if (!Array.isArray(neu)) return;
    const alt = new Map((roh[rechner] ?? []).map(f => [f?.schluessel, f]));
    roh[rechner] = neu.filter(f => f && f.schluessel).map(f => (lesbar(f.text) || !alt.has(f.schluessel) ? f : alt.get(f.schluessel)));
  }));
  return { zeit, roh };
}
