// Bild-Links (#1311): Ctrl/Cmd-Klick auf ein Bild aus einem GitHub-Issue öffnet es groß.
import { exec, appHome, openOverlay, notify } from "herdr";
import { behandle } from "./bild.js";

const ANZEIGE = "cache/openspec-bilder"; // image() liest relativ zum App-Ordner

export async function handleLink(click) {
  return behandle(click, { exec, openOverlay, notify, ordner: `${appHome()}/${ANZEIGE}`, anzeige: ANZEIGE });
}
