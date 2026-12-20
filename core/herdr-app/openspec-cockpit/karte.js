// Entscheidungskarte (#1297): reines Kartenmodell aus der Grundlage, Aufbau wie in der Entscheidungsvorlage
// (Heute, Danach, Was wegfällt, Möglichkeiten mit Folge, Empfehlung mit Grund) und rechte Spalte „Betroffene Tickets“.
import { pruefen } from "./grundlage.js";

const web = u => (/^https?:\/\/\S+$/i.test(String(u ?? "")) ? u : ""); // nur Webadressen öffnen
const KEIN_TICKET = "Claude hat kein Ticket genannt.", OHNE_ZUSAMMENFASSUNG = "Claude hat dieses Ticket noch nicht zusammengefasst.";

// Je Ticket Kopf, Titel und Ziel aus der Zusammenfassung (Form von ausIssue() in issue.js, Schlüssel „repo#nr“).
function tickets(grundlage, zusammenfassungen) {
  return (Array.isArray(grundlage?.tickets) ? grundlage.tickets : []).map(t => {
    const z = zusammenfassungen?.[`${t.repo}#${t.nr}`], kopf = `#${t.nr} · ${t.repo}`;
    const basis = { kopf, titel: z?.titel ?? "", url: web(z?.url), oeffnen: "Ganzes Issue öffnen" };
    return z?.kurz?.ziel ? { ...basis, ziel: z.kurz.ziel } : { ...basis, text: OHNE_ZUSAMMENFASSUNG };
  });
}

export function kartenmodell({ grundlage = null, zusammenfassungen = {}, rechner = "", erreichbar = true, gesucht = false } = {}) {
  const liste = erreichbar ? tickets(grundlage, zusammenfassungen) : [];
  const spalte = { tickets: liste, ticketsLeer: liste.length ? "" : KEIN_TICKET };
  if (!erreichbar) return { art: "unerreichbar", unerreichbar: `Die Grundlage lässt sich gerade nicht laden. ${rechner} antwortet nicht.`,
    abschnitte: [], bilder: [], gesucht, ...spalte };
  const fehlend = pruefen(grundlage);
  if (fehlend.length) return { art: "fehlt", abschnitte: [], bilder: [], gesucht,
    kasten: { text: "Hier fehlt die Grundlage.", fehlend, knoepfe: ["Grundlage anfordern", "Trotzdem antworten"] }, ...spalte };
  const g = grundlage, empfohlen = g.moeglichkeiten.find(m => m.id === g.empfehlung.id);
  return { art: "karte", gesucht, abschnitte: [
    { titel: "Heute", text: `${g.heute.trim()}\nWarum jetzt: ${g.frage.trim()}` },
    { titel: "Danach", text: g.danach.trim() },
    { titel: "Was wegfällt", text: g.wegfall.trim() },
    { titel: "Möglichkeiten", text: g.moeglichkeiten.map(m => `${m.titel}: ${m.folge ?? ""}`).join("\n") },
    { titel: "Empfehlung", text: `${empfohlen.titel}. ${g.empfehlung.grund.trim()}` },
  ], bilder: (Array.isArray(g.bilder) ? g.bilder : []).filter(b => web(b?.url)).map(b => ({ titel: b.titel, url: b.url })), ...spalte };
}
