// Ticket-Spalte (#1117): je Claude-Sitzung eine Karte, Wartendes zuerst. Zeichnet nur, ändert nichts.
import { View, div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { agents, terminals, spaces, home, appHome, run, theme, window, checking, readTextFile, shared } from "herdr";
import { gruppen, teile, fokusKarte, nachAuswahl } from "./modell.js";
import { abschnitt, bezugVon, epicVon, neuerLader, takt, antwort } from "./lagebild.js";
import { produkte, epicsAusAntwort } from "./produkte.js";
import { epicsLaden } from "./github.js";

export default class OpenspecTickets extends View {
  init(_props, cx) {
    this.lader = neuerLader();
    this.offen = false;
    this.letzte = null;
    this.ansicht = "Tickets";
    // Offene Epics aus GitHub für die Ansicht „Produkte“ (#1137); bei Fehler bleibt der alte Stand.
    this.gh = { epics: null, fehler: false };
    this.holt = false;
    if (checking()) return;
    this.laden(cx);
    this.abrufen(cx);
    // Dauer und Lagebild; alles andere zeichnet die App bei Änderungen selbst neu.
    cx.timer.every(30000, cx => { if (window()?.visible) { this.laden(cx); cx.notify(); } });
    cx.timer.every(60000, cx => { if (window()?.visible) this.abrufen(cx); });
  }

  // Ein Abruf zur Zeit, nie im Check-Lauf.
  abrufen(cx) {
    if (this.holt || checking()) return;
    this.holt = true;
    cx.spawn(async cx => {
      let epics = null;
      try { epics = epicsAusAntwort(await epicsLaden()); } catch { epics = null; }
      this.gh = epics ? { epics, fehler: false } : { epics: this.gh.epics, fehler: true };
      this.holt = false;
      cx.notify();
    });
  }

  // Lagebild des Dirigenten (#1118): Ort aus installation.json, sonst eigener Rechner.
  laden(cx) {
    const marke = takt(this.lader, Date.now(), Boolean(window()?.visible), checking());
    if (marke === null) return;
    cx.spawn(async cx => {
      let erg;
      try {
        const ort = this.ort(await readTextFile(`${appHome()}/mods/openspec-tickets/installation.json`));
        erg = { text: await readTextFile(ort.pfad, { on: ort.rechner }) };
      } catch {
        erg = { abgelehnt: true };
      }
      antwort(this.lader, marke, erg);
      cx.notify();
    });
  }

  ort(text) {
    let d = null;
    try { d = JSON.parse(text ?? "null")?.dirigent; } catch { d = null; }
    const rechner = d?.rechner ?? null, pfad = d?.pfad || ".openspec/dirigent/lagebild.json";
    return { rechner, pfad: rechner === null && !pfad.startsWith("/") ? `${home()}/${pfad}` : pfad };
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

  weitere(t, w) {
    return h_flex().id("openspec-weitere").flex_none().h(26).mt(4).px(8).gap(6).items_center().rounded(7).text_size(11.5)
      .text_color(t.dim).cursor_pointer().hover(s => s.bg(t.hover))
      .on_click((_e, cx) => { this.offen = !this.offen; cx.notify(); })
      .child(div().child(w.text)).when(Boolean(w.wartet), el => el.child(div().font_semibold().text_color(t.blocked).child(w.wartet)));
  }

  lagezeile(t, z) {
    return v_flex().flex_none().px(8).py(4).text_color(t.foreground)
      .child(h_flex().gap(8).items_center().text_size(13).line_height("17px").child(this.symbol(t, z.symbol))
        .child(div().flex_none().font_semibold().child(z.nr)).child(div().flex_1().min_w(0).truncate().child(z.titel))
        .child(div().flex_none().text_size(11.5).text_color(t.dim).child(z.kennung)))
      .child(div().mt(2).pl(20).truncate().text_size(12).line_height("16px").text_color(t.muted).child(z.text));
  }

  lagebild(t, a) {
    const zeile = (text, farbe) => div().px(8).text_size(12).text_color(farbe).child(text);
    return v_flex().flex_none().mt(8).pt(6).border_t(1).border_color(t.border)
      .child(h_flex().h(26).px(8).items_center().text_size(11.5).font_semibold().text_color(t.dim).child(a.kopf))
      .children(a.meldungen.map(m => zeile(m, t.blocked)))
      .when(Boolean(a.kein), el => el.child(zeile(a.kein, t.dim)))
      .when(Boolean(a.epic), el => el.child(h_flex().px(8).py(2).gap(6).items_center().text_size(12.5)
        .child(div().font_semibold().text_color(t.foreground).child(a.epic)).child(div().flex_1().text_color(t.dim).child(a.repo))
        .child(div().text_color(t.dim).child(a.fertig))))
      .when(Boolean(a.ausfall), el => el.child(zeile(a.ausfall, t.blocked)))
      .child(v_flex().when(a.blass, el => el.opacity(0.5)).children(a.zeilen.map(z => this.lagezeile(t, z))));
  }

  // Umschalter am Kopf der Spalte (#1137): „Tickets“ (Standard) oder „Produkte“.
  umschalter(t) {
    const knopf = name => div().id(`openspec-ansicht-${name}`).px(8).py(2).rounded(6).cursor_pointer()
      .text_color(this.ansicht === name ? t.foreground : t.dim).when(this.ansicht === name, el => el.bg(t.selected))
      .hover(s => s.bg(t.hover)).on_click((_e, cx) => { this.ansicht = name; cx.notify(); }).child(name);
    return h_flex().flex_none().gap(4).mb(6).px(4).text_size(11.5).font_semibold()
      .child(knopf("Tickets")).child(knopf("Produkte"));
  }

  epiczeile(t, e) {
    return v_flex().flex_none().mt(2)
      .child(h_flex().px(8).py(2).gap(6).items_center().text_size(12.5)
        .child(div().flex_none().font_semibold().text_color(e.wartet ? t.blocked : t.foreground).child(e.nr))
        .child(div().flex_1().min_w(0).truncate().text_color(t.foreground).child(e.titel))
        .child(div().flex_none().text_color(t.dim).child(e.fortschritt)))
      // Fortschrittsbalken: Breite = Anteil erledigter Teilaufgaben in Prozent.
      .child(div().mx(8).mt(2).mb(2).h(3).rounded(2).bg(t.selected)
        .child(div().h_full().rounded(2).w(`${e.prozent}%`).bg(e.wartet ? t.blocked : t.working)))
      .child(v_flex().pl(8).children(e.karten.map(k => this.karte(t, k, k.id === "du"))));
  }

  produkt(t, p, blass) {
    return v_flex().flex_none().mt(6)
      .child(h_flex().h(26).px(8).items_center().text_size(11.5).font_semibold()
        .text_color(p.wartet ? t.blocked : t.dim).child(p.name))
      .child(v_flex().when(blass, el => el.opacity(0.5)).children(p.epics.map(e => this.epiczeile(t, e))))
      .children(p.karten.map(k => this.karte(t, k, k.id === "du")));
  }

  produktliste(t, a) {
    return v_flex().id("openspec-produkte").flex_1().min_h(0).overflow_y_scrollbar().mode("hover")
      .child(h_flex().h(26).px(8).items_center().text_size(11.5).font_semibold().text_color(t.dim).child(a.kopf))
      .children(a.meldungen.map(m => div().px(8).text_size(12).text_color(t.blocked).child(m)))
      .children(a.produkte.map(p => this.produkt(t, p, a.blass)));
  }

  render() {
    const t = theme(), jetzt = Date.now(), liste = agents(), term = terminals();
    // Auswahl der Leiste (#1210); setzt die Leiste den Wert, zeichnet die App alle Mods sofort neu.
    const alle = nachAuswahl(gruppen(liste, term, spaces(), home(), jetzt), shared("openspec.auswahl")), stand = this.lader.stand;
    this.letzte = fokusKarte(liste, term, liste.find(a => a.focused)?.address ?? null, this.letzte);
    const bezug = bezugVon(alle.flatMap(g => g.karten).find(k => k.address === this.letzte));
    const ep = epicVon(stand.daten, bezug);
    const sicht = teile(alle, ep && (k => epicVon(stand.daten, bezugVon(k)) === ep), this.offen);
    if (this.ansicht === "Produkte") {
      return v_flex().size_full().border_l(1).border_color(t.border).p(8).pt(11).child(this.umschalter(t))
        .child(this.produktliste(t, produkte(this.gh, alle.flatMap(g => g.karten), jetzt)));
    }
    return v_flex().size_full().border_l(1).border_color(t.border).p(8).pt(11).child(this.umschalter(t))
      .child(v_flex().id("openspec-tickets").flex_1().min_h(0).overflow_y_scrollbar().mode("hover")
        .children(sicht.gruppen.map(g => this.gruppe(t, g)))
        .when(Boolean(sicht.weitere), el => el.child(this.weitere(t, sicht.weitere)))
        .child(this.lagebild(t, abschnitt(stand, bezug, jetzt))));
  }
}
