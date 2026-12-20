// Grundlage einer Entscheidung (#1297): prüfen und Antworten ableiten. Rein, ohne Import.
// Form: { version, id, art: "frage"|"gestaltung", frage, heute, danach, wegfall, moeglichkeiten: [{ id, titel, folge }],
//         empfehlung: { id, grund }, tickets: [{ repo, nr }], bilder: [{ titel, url }] }

const text = x => (typeof x === "string" ? x.trim() : "");
const reihe = x => (Array.isArray(x) ? x : []);
const moeglichkeiten = g => reihe(g?.moeglichkeiten).filter(m => text(m?.id) && text(m?.titel));

// Fehlende Pflichtteile als Liste; null, leer oder unlesbar heißt: alles fehlt.
export function pruefen(g) {
  if (!g || typeof g !== "object" || Array.isArray(g)) g = {};
  const fehlend = [];
  if (!text(g.frage)) fehlend.push("Frage");
  if (!text(g.heute)) fehlend.push("Heute");
  if (!text(g.danach)) fehlend.push("Danach");
  if (!text(g.wegfall)) fehlend.push("Was wegfällt");
  const ms = moeglichkeiten(g);
  if (ms.length < 2) fehlend.push("Möglichkeiten (mindestens zwei, je mit Folge)");
  if (!ms.some(m => m.id === g.empfehlung?.id)) fehlend.push("Empfehlung");
  if (!text(g.empfehlung?.grund)) fehlend.push("Grund der Empfehlung");
  return fehlend;
}

// Antworten aus den Möglichkeiten; bei Gestaltung „Vorschlag n: Titel“, die Empfehlung trägt den Grund.
export function antworten(g) {
  const gestaltung = g?.art === "gestaltung";
  return moeglichkeiten(g).map((m, i) => {
    const empfohlen = m.id === g.empfehlung?.id;
    return { n: i + 1, id: m.id, text: gestaltung ? `Vorschlag ${i + 1}: ${m.titel}` : m.titel, beschreibung: text(m.folge), empfohlen,
      ...(empfohlen ? { grund: text(g.empfehlung.grund) } : {}) };
  });
}
