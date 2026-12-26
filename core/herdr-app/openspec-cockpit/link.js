// Verweis `http://sitzung/<repo>/<ticket>` (#1652): Ctrl/Cmd-Klick zeigt die Sitzung. Läuft ohne offene Ansicht.
import { terminals, agents, panes, run, notify, readTextFile, shared, setShared } from "herdr";
import { repoZwischenspeicher } from "./projekte.js";
import { leseVerweis, waehleSitzung, vorsatzVon } from "./sitzung.js";

const MERKE = "openspec.leitstand";

// Mit Fenster wie `oeffnen` in main.js (Ansicht „Klassisch“), sonst über den Tab blicken.
function zeige(sitzung) {
  const pane = panes().find(p => p.terminal === sitzung.address)?.pane;
  if (!pane) return run("terminal.peek", { terminal: sitzung.address });
  setShared(MERKE, { ...shared(MERKE), ansicht: "klassisch", ruf: Date.now() });
  run("layout.select", { stack: "leitstand", child: "arbeit" });
  run("pane.focus", { pane });
}

export async function handleLink(click) {
  const verweis = leseVerweis(click?.link?.url);
  if (!verweis) return "pass";
  const git = repoZwischenspeicher((pfad, rechner) => readTextFile(pfad, { on: rechner || null }));
  const alle = terminals();
  await Promise.all(alle.map(t => git.lies(vorsatzVon(t.address), t.cwd)));
  const sitzung = waehleSitzung(alle, verweis, git.repo, agents());
  if (sitzung) zeige(sitzung);
  else notify({ title: `Keine Sitzung zu ${verweis.repo} #${verweis.ticket}`, body: "Zu diesem Ticket läuft gerade keine Sitzung.", level: "warning" });
  return "handled"; // nie in den Browser
}
