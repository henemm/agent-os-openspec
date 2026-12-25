// Bild-Links (#1311): Ctrl/Cmd-Klick auf ein Bild aus einem GitHub-Issue öffnet es groß.
// Bild-Dateipfade (#1448): öffnen ebenso, mit den übrigen Bildern der Ausgabe zum Blättern.
import { exec, appHome, openOverlay, notify, terminalRows } from "herdr";
import { behandle, behandleDatei } from "./bild.js";

const ANZEIGE = "cache/openspec-bilder"; // image() liest relativ zum App-Ordner
const ZEILEN = 128; // höchstens so viele liefert terminalRows je Aufruf

// Die letzten Zeilen des Terminals als Text; umbrochene Zeilen zusammengefügt.
function letzteZeilen(terminal) {
  if (!terminal) return [];
  try {
    const gesamt = terminalRows(terminal, 0, 0)?.total ?? 0;
    const zeilen = terminalRows(terminal, Math.max(0, gesamt - ZEILEN), ZEILEN)?.rows ?? [];
    const text = [];
    let laufend = "";
    for (const z of zeilen) {
      laufend += z.cells.map(c => c.text).join("");
      if (!z.wrapped) { text.push(laufend); laufend = ""; }
    }
    if (laufend) text.push(laufend);
    return text;
  } catch {
    return [];
  }
}

const lesbar = async pfad => (await exec("test", ["-r", pfad], { timeout: 5000 }))?.code === 0;

export async function handleLink(click) {
  const deps = { exec, openOverlay, notify, ordner: `${appHome()}/${ANZEIGE}`, anzeige: ANZEIGE };
  if (click?.link?.kind !== "file") return behandle(click, deps);
  return behandleDatei(click, { ...deps, zeilen: letzteZeilen(click.source?.terminal), lesbar,
                                cwd: click.source?.cwd ?? null });
}
