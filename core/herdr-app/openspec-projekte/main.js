// Leiste „Projekte“ (#1207): Sitzungen aller Rechner nach Projekt, Epic und Dringlichkeit. Zeichnet nur, ändert nichts.
import { View, div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { agents, terminals, panes, focused, home, appHome, run, theme, window, checking, readTextFile, shared, setShared } from "herdr";
import { gliedern, ergaenzt, auswahlWechsel, repoZwischenspeicher } from "./modell.js";

const PLUS_PLATZ = 24; // freier Platz rechts in der Kopfzeile für den „+“-Knopf (#1208)
const AUSWAHL = "openspec.auswahl"; // gewähltes Projekt für die Ticket-Spalte (#1210)

// GitHub-Ziel je Arbeitskopie aus <Wurzel>/.git/config auf dem Rechner der Sitzung, je Wurzel einmal gelesen (#1244).
let gitStand = 0; // zählt fertige Lesevorgänge; die Leiste zeichnet danach neu
const GIT = repoZwischenspeicher(async (pfad, rechner) => {
  try { return await readTextFile(pfad, { on: rechner || null }); } finally { gitStand += 1; }
});

export default class OpenspecProjekte extends View {
  init(_props, cx) {
    this.rechnerJson = null;
    this.lagebild = null;
    this.liest = false;
    if (checking()) return;
    this.laden(cx);
    // rechner.json und Lagebild; Sitzungen zeichnet die App bei Änderungen selbst neu.
    cx.timer.every(30000, cx => { if (window()?.visible) this.laden(cx); });
    cx.timer.every(1000, cx => { if (this.gitGesehen !== gitStand) { this.gitGesehen = gitStand; cx.notify(); } });
  }

  // Ort des Dirigenten aus installation.json, sonst eigener Rechner (wie openspec-tickets).
  ort(text) {
    let d = null;
    try { d = JSON.parse(text ?? "null")?.dirigent; } catch { d = null; }
    const rechner = d?.rechner ?? null, pfad = d?.pfad || ".openspec/dirigent/lagebild.json";
    const voll = rechner === null && !pfad.startsWith("/") ? `${home()}/${pfad}` : pfad;
    return { rechner, lagebild: voll, rechnerJson: voll.replace(/[^/]*$/, "rechner.json") };
  }

  laden(cx) {
    if (this.liest) return;
    this.liest = true;
    cx.spawn(async cx => {
      let ort = null;
      try { ort = this.ort(await readTextFile(`${appHome()}/mods/openspec-projekte/installation.json`)); } catch { ort = this.ort(null); }
      const lies = async pfad => { try { return await readTextFile(pfad, { on: ort.rechner }); } catch { return null; } };
      this.rechnerJson = await lies(ort.rechnerJson);
      this.lagebild = await lies(ort.lagebild);
      this.liest = false;
      cx.notify();
    });
  }

  zeichen(t, status) {
    const platz = h_flex().size(12).flex_none().items_center().justify_center();
    if (status === "working") return platz.child(svg("mods/workspace-chrome/spinner.svg").size(12).spin(900).text_color(t.working));
    const punkt = div().size(8).rounded_full();
    if (status === "blocked") return platz.child(punkt.bg(t.blocked));
    if (status === "done") return platz.child(punkt.bg(t.done ?? t.working));
    return platz.child(punkt.border(1.5).border_color(t.idle ?? t.dim));
  }

  // Klick holt die Sitzung nach vorn: eigene per pane.focus, fremde Rechner per terminal.peek;
  // dazu wählt er ihr Projekt, ohne es abzuwählen (#1210).
  sitzung(t, e, fokus, p) {
    const holen = () => {
      setShared(AUSWAHL, auswahlWechsel(null, p));
      return e.rechner === "hier" && e.pane ? run("pane.focus", { pane: e.pane }) : run("terminal.peek", { terminal: e.address });
    };
    return h_flex().id(`projekt-${e.address}`).flex_none().h(26).px(8).gap(8).items_center().rounded(6).text_size(13)
      .text_color(t.foreground).when(fokus, el => el.bg(t.selected)).hover(s => s.bg(t.hover)).cursor_pointer().on_click(holen)
      .child(this.zeichen(t, e.status))
      .child(div().flex_1().min_w(0).truncate().child(e.titel))
      .child(div().flex_none().text_size(11).text_color(t.dim).child(e.rechner));
  }

  zwischen(t, e) {
    return h_flex().flex_none().h(22).pl(28).pr(8).items_center().text_size(11).text_color(t.dim).child(div().truncate().child(e.text));
  }

  // Kopf-Klick wählt das Projekt für die Ticket-Spalte, erneuter Klick hebt auf (#1210).
  projekt(t, p, fokus, gewaehlt) {
    return v_flex().flex_none().mb(4)
      .child(h_flex().id(`projekt-kopf-${p.name}`).h(26).px(8).gap(6).items_center().rounded(6).text_size(11.5)
        .when(gewaehlt, el => el.bg(t.selected)).hover(s => s.bg(t.hover)).cursor_pointer()
        .on_click(() => setShared(AUSWAHL, auswahlWechsel(shared(AUSWAHL), p)))
        .child(div().flex_1().min_w(0).truncate().font_semibold().text_color(t.muted).child(p.name))
        .child(div().flex_none().text_color(t.dim).child(String(p.anzahl))))
      .children(p.eintraege.map(e => (e.art === "sitzung" ? this.sitzung(t, e, e.address === fokus, p) : this.zwischen(t, e))));
  }

  render() {
    const t = theme(), liste = agents();
    const gegliedert = gliedern(ergaenzt(liste, terminals(), panes()), this.rechnerJson, this.lagebild, home(), Date.now(), (v, c) => GIT.repo(v, c));
    const fokus = liste.find(a => a.focused)?.address ?? focused()?.terminal ?? null, gewaehlt = shared(AUSWAHL)?.projekt;
    return v_flex().size_full().text_color(t.foreground)
      .child(h_flex().flex_none().h(28).px(8).items_center().text_size(12)
        .child(div().flex_1().font_semibold().text_color(t.dim).child("Projekte"))
        .child(h_flex().id("projekte-plus").flex_none().w(PLUS_PLATZ).h(PLUS_PLATZ).items_center().justify_center().rounded(6)
          .text_size(16).text_color(t.dim).hover(s => s.bg(t.hover)).cursor_pointer()
          .on_click(() => run("mod.open", { name: "openspec-leitstand" })).child("+")))
      .child(v_flex().id("openspec-projekte").flex_1().min_h(0).overflow_y_scrollbar().mode("hover")
        .children(gegliedert.map(p => this.projekt(t, p, fokus, p.name === gewaehlt))));
  }
}
