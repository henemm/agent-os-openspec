// Auslastung der Rechner (#1262): rein, rechnet nur. Messung kommt aus core/hooks/dirigent_auslastung.py.
const STATUS = { working: "arbeiten", blocked: "wartet" };
const gueltig = m => Boolean(m) && typeof m === "object" && m.rechner && typeof m.rechner === "object";

const zahl = x => Number.isInteger(x) && x >= 0;
// #1521: „still running“ = Turn vorbei, wartet nur auf Hintergrund-Shell/Teilagent -> ruht.
const wartetNurHinten = s => /\bstill running\s*$/.test(String(s.terminal?.report?.msg ?? ""));

function zustandVon(r, belegt) {
  if (!r.erreichbar) return "aus";
  if (r.sperre) return "ausgelastet";
  return belegt >= (r.plaetze ?? 0) ? "voll" : "frei";
}

function hinweisVon(zustand, r, ruht, alterMin) {
  if (zustand === "voll") return ruht > 0 ? `${ruht} ruhen zusätzlich` : "";
  if (zustand === "ausgelastet") {
    return [r.load != null && r.kerne != null && r.load >= r.kerne ? "Prozessor über Grenze" : "",
      r.druck === "kritisch" ? "Speicher kritisch" : ""].filter(Boolean).join(" · ");
  }
  if (zustand === "aus") return alterMin === null ? "nicht erreichbar" : `nicht erreichbar, letzter Stand vor ${alterMin} Min.`;
  return "";
}

function zaehlen(r, namen, liste) {
  if (zahl(r.arbeitend) && zahl(r.gesamt) && zahl(r.wartet)) {  // gemessene Zählung gilt
    return { arbeiten: r.arbeitend, wartet: r.wartet, ruht: Math.max(0, r.gesamt - r.arbeitend - r.wartet) };
  }
  const z = { arbeiten: 0, wartet: 0, ruht: 0 };  // Rückfall: Sitzungen im Fenster
  for (const s of liste) {
    if (!s || !namen.includes(s.rechner)) continue;
    z[s.status === "working" && wartetNurHinten(s) ? "ruht" : STATUS[s.status] ?? "ruht"] += 1;
  }
  return z;
}

function zeile(name, r, eigener, liste, jetzt, letzter) {
  const namen = name === eigener ? [name, "dieser Mac"] : [name];
  const z = zaehlen(r, namen, liste);
  const belegt = z.arbeiten, zustand = zustandVon(r, belegt);
  const alt = zustand === "aus" ? letzter[name] : null, alterMin = alt ? Math.round((jetzt - alt.zeit) / 60000) : null;
  const w = alt?.stand ?? r;
  return { name, namen, plaetze: r.plaetze ?? 0, belegt, ...z, prozent: w.prozent ?? null, load: w.load ?? null, kerne: w.kerne ?? null,
    druck: w.druck ?? null, erreichbar: Boolean(r.erreichbar), zustand, hinweis: hinweisVon(zustand, r, z.ruht, alterMin), alterMin };
}

// Feste Reihenfolge (#1370): iMac, MacBook Pro, rennwienix, danach die übrigen in der Reihenfolge der Messung.
const VORN = ["iMac", "MacBook Pro", "rennwienix"], rang = name => (VORN.includes(name) ? VORN.indexOf(name) : VORN.length);

// (messung, sitzungen, jetzt, letzter) -> Zeilen je Rechner; ungültige Eingaben -> [].
export function zeilen(messung, sitzungen, jetzt, letzter) {
  if (!gueltig(messung) || !Array.isArray(sitzungen) || !letzter || typeof letzter !== "object") return [];
  return Object.entries(messung.rechner).filter(([, r]) => r && typeof r === "object")
    .map(([name, r]) => zeile(name, r, messung.eigener, sitzungen, jetzt, letzter))
    .map((z, i) => [z, i]).sort(([a, i], [b, j]) => rang(a.name) - rang(b.name) || i - j).map(([z]) => z);
}

// Marke der eingeklappten Zeile (#1370): „<Name> <belegt>/<Plätze> <Zustand>“, unter 760 kürzer („MB Pro“, „weg“).
export function marke(z, breite) {
  const schmal = breite < 760, name = schmal && z.name === "MacBook Pro" ? "MB Pro" : z.name;
  const wort = z.zustand === "aus" ? (schmal ? "weg" : "nicht erreichbar") : z.zustand;
  return { name, wort, text: `${name} ${z.belegt}/${z.plaetze} ${wort}` };
}

// Letzter Stand je erreichbarem Rechner; nicht erreichbare behalten den alten Eintrag.
export function merken(letzter, messung, jetzt) {
  const neu = { ...(letzter ?? {}) };
  if (!gueltig(messung)) return neu;
  for (const [name, r] of Object.entries(messung.rechner)) if (r?.erreichbar) neu[name] = { zeit: jetzt, stand: r };
  return neu;
}
