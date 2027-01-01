// Lupe unter Bildern (#1693): reine Logik. Die Marke openspec.bild={"n":…,"p":[Pfade]} setzt hooks/lupe.tsx
// am Terminal der Sitzung; geöffnet wird nur in dem Fenster, in dem dieses Terminal gerade bedient wird.
export const MARKE = "openspec.bild";

// {adresse, n, start} für den neuen Klick, sonst null. `kurz(adresse)`: Das Terminal liegt gerade als
// Kurzansicht über dem Fenster; `focused()` der App nennt es dann nicht.
export function bildklick(liste, { aktiv, terminal, kurz = () => false }, zuletzt) {
  if (!aktiv) return null;
  for (const t of Array.isArray(liste) ? liste : []) {
    const roh = t?.labels?.[MARKE];
    if (typeof roh !== "string" || !roh || !(t.address === terminal || kurz(t.address))) continue;
    let marke;
    try { marke = JSON.parse(roh); } catch { continue; }
    const start = Array.isArray(marke?.p) ? marke.p.filter(p => typeof p === "string" && p.startsWith("/")) : [];
    if (start.length && typeof marke.n === "string" && marke.n !== zuletzt) return { adresse: t.address, n: marke.n, start };
  }
  return null;
}
