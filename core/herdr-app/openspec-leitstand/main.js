// Neuer Leitstand (#1208): Projektauswahl als Dialog (Befehlssuche „Neuer Leitstand“).
// Ein Klick startet den Leitstand des Projekts oder springt zum schon laufenden.
import { View, div } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { spaces, home, appHome, run, theme, checking, readTextFile, props, closeOverlay } from "herdr";
import { liesRechner, auswahl, rolleAus, starten, vorhanden, rechnerAnzeige } from "./leitstand.js";

const lies = (pfad, on) => readTextFile(pfad, on == null ? undefined : { on }).catch(() => null);

export default class OpenspecLeitstand extends View {
  init(_props, cx) {
    this.stand = null;
    this.maschinen = {};
    this.rolle = null;
    if (checking()) return;
    cx.spawn(async cx => {
      let info = {};
      try { info = JSON.parse((await lies(`${appHome()}/mods/openspec-leitstand/installation.json`)) ?? "{}") ?? {}; } catch { info = {}; }
      const ort = info.rechnerliste ?? {}, rechner = ort.rechner || null;
      const pfad = ort.pfad || ".openspec/dirigent/rechner.json";
      const voll = rechner === null && !pfad.startsWith("/") ? `${home()}/${pfad}` : pfad;
      this.maschinen = info.maschinen ?? {};
      this.rolle = rolleAus(await lies(`${home()}/.config/herdr-core/leitstand-agent.json`));
      this.stand = liesRechner(await lies(voll, rechner));
      cx.notify();
    });
  }

  waehlen(p) {
    const befehl = starten(spaces(), p, this.rolle);
    if (befehl) run(befehl.command, befehl.args);
    closeOverlay(props()?.overlay);
  }

  zeile(t, p, laeuft) {
    return h_flex().id(`leitstand-${p.repo}`).px(10).py(7).gap(8).items_center().rounded(7).cursor_pointer()
      .hover(s => s.bg(t.hover)).on_click(() => this.waehlen(p))
      .child(div().flex_1().min_w(0).truncate().text_size(13).text_color(t.foreground).child(p.repo))
      .child(div().flex_none().text_size(11.5).text_color(t.dim).child(laeuft ? "läuft schon" : rechnerAnzeige(p.rechner)));
  }

  render() {
    const t = theme();
    const a = this.stand ? auswahl(this.stand, this.maschinen, this.rolle) : { hinweis: "Projekte werden geladen …", projekte: [] };
    const liste = spaces();
    return v_flex().size_full().p(12).gap(6).bg(t.popover).text_color(t.foreground)
      .child(div().text_size(14).font_semibold().child("Neuer Leitstand"))
      .when(Boolean(a.hinweis), el => el.child(div().text_size(12.5).text_color(this.stand ? t.blocked : t.dim).child(a.hinweis)))
      .child(v_flex().id("leitstand-projekte").flex_1().min_h(0).overflow_y_scrollbar()
        .children((this.rolle ? a.projekte : []).map(p => this.zeile(t, p, vorhanden(liste, p.repo) !== null))));
  }
}
