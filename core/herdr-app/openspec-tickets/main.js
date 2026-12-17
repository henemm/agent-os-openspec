// Ticket-Spalte (#1117): je Claude-Sitzung eine Karte, Wartendes zuerst. Zeichnet nur, ändert nichts.
import { View, div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { agents, terminals, spaces, home, run, theme, window, checking } from "herdr";
import { gruppen } from "./modell.js";

export default class OpenspecTickets extends View {
  init(_props, cx) {
    // Nur für die Dauer; alles andere zeichnet die App bei Änderungen selbst neu.
    if (!checking()) cx.timer.every(30000, cx => { if (window()?.visible) cx.notify(); });
  }

  symbol(t, art) {
    const platz = h_flex().size(12).flex_none().items_center().justify_center();
    if (art === "arbeitet") return platz.child(svg("mods/workspace-chrome/spinner.svg").size(12).spin(900).text_color(t.working));
    if (art === "wartet") return platz.child(svg("mods/workspace-chrome/clock.svg").size(12).text_color(t.dim));
    const punkt = div().size(8).rounded_full();
    return platz.child(art === "du" ? punkt.bg(t.blocked) : punkt.border(1.5).border_color(t.idle ?? t.dim));
  }

  balken(t, phase, farbe) {
    return h_flex().gap(3).pt(6).pb(1).pl(20).children([1, 2, 3, 4, 5, 6, 7, 8].map(i => div().h(3).flex_1().rounded(2).bg(i < phase ? t.idle ?? t.dim : i === phase ? farbe : t.selected)));
  }

  karte(t, k, du) {
    const zeile1 = h_flex().gap(8).items_center().text_size(13).line_height("17px").child(this.symbol(t, k.symbol))
      .child(h_flex().flex_1().min_w(0).gap(4)
        .when(Boolean(k.nr), el => el.child(div().flex_none().font_semibold().child(`#${k.nr}`)))
        .child(div().flex_1().min_w(0).truncate().child(k.titel)))
      .child(div().flex_none().text_size(11.5).text_color(t.dim).child(k.dauer));
    const zeile2 = h_flex().mt(2).pl(20).gap(8).justify_between().text_size(12).line_height("16px").text_color(t.muted)
      .child(h_flex().flex_none()
        .when(Boolean(k.zusatz), el => el.child(div().font_semibold().text_color(t.blocked).child(k.zusatz)))
        .child([k.zusatz && k.schritt ? " · " : "", k.schritt].join("")))
      .child(div().min_w(0).truncate().text_size(11).text_color(t.dim).child(k.projekt));
    return v_flex().id(`ticket-${k.address}`).flex_none().mb(2).px(8).py(6).rounded(7).text_color(t.foreground)
      .when(du, el => el.pl(6).border_l(2).border_color(t.blocked).bg(t.blocked + (k.focused ? "33" : "1c")))
      .when(!du && k.focused, el => el.bg(t.selected)).hover(s => s.bg(du ? t.blocked + "33" : t.hover)).cursor_pointer()
      .on_click(() => run("pane.focus", { pane: k.pane }))
      .child(zeile1).child(zeile2).when(k.phase > 0, el => el.child(this.balken(t, k.phase, du ? t.blocked : t.working)));
  }

  gruppe(t, g) {
    return v_flex().flex_none()
      .child(h_flex().h(26).mt(4).px(8).gap(4).items_center().text_size(11.5)
        .child(div().text_color({ du: t.blocked, claude: t.working }[g.id] ?? t.dim).font_semibold().child(g.label))
        .child(div().text_color(t.dim).child(String(g.karten.length))))
      .children(g.karten.map(k => this.karte(t, k, g.id === "du")));
  }

  render() {
    const t = theme();
    return v_flex().size_full().border_l(1).border_color(t.border).p(8).pt(11)
      .child(v_flex().id("openspec-tickets").flex_1().min_h(0).overflow_y_scrollbar().mode("hover").children(
        gruppen(agents(), terminals(), spaces(), home(), Date.now()).map(g => this.gruppe(t, g))));
  }
}
