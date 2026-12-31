// Lupe unter Bildern (#1693): reine Logik. Die Marke openspec.bild={"n":…,"p":[Pfade]} setzt hooks/lupe.tsx
// am Terminal der Sitzung; geöffnet wird nur in dem Fenster, in dem dieses Terminal gerade bedient wird.
export const MARKE = "openspec.bild";

// {adresse, n, start} für den neuen Klick im bedienten Terminal, sonst null.
export function bildklick(liste, { aktiv, terminal }, zuletzt) {
  if (!aktiv || !terminal) return null;
  const roh = (Array.isArray(liste) ? liste : []).find(t => t?.address === terminal)?.labels?.[MARKE];
  if (typeof roh !== "string" || !roh) return null;
  let marke;
  try { marke = JSON.parse(roh); } catch { return null; }
  const start = Array.isArray(marke?.p) ? marke.p.filter(p => typeof p === "string" && p.startsWith("/")) : [];
  if (!start.length || typeof marke.n !== "string" || marke.n === zuletzt) return null;
  return { adresse: terminal, n: marke.n, start };
}
