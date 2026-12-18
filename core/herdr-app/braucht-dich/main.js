// Liste „Braucht dich“ (#1172): zeichnet, was auf den PO wartet. Antwort nur auf Klick oder Eingabe im Feld.
import { View, div } from "gpui-kit";
import { h_flex, v_flex, InputState, Input } from "gpui-base";
import { agents, terminals, machines, hc, run, theme, checking, readTextFile, appHome, home } from "herdr";
import { liste, lesauftraege, neuerZustand, gesperrt, antworten } from "./modell.js";

export default class BrauchtDich extends View {
  init(_props, cx) {
    Object.assign(this, { zustand: neuerZustand(), lesen: {}, unterwegs: new Set(), vorher: [], lagebild: null,
      offen: null, andere: null, meldung: {}, zeigeAusgeblendet: false });
    this.feld = InputState.new({ placeholder: "Andere Antwort, Enter sendet" });
    this.feld.on("submit", (_e, cx) => {
      const x = this.vorher.find(e => e.id === this.andere), text = this.feld.value().trim();
      if (x && text) this.senden(x, { text }, cx);
    });
    if (checking()) return;
    this.lagebildLaden(cx);
    cx.timer.every(2000, cx => { this.bildschirmeLesen(cx); cx.notify(); });
    cx.timer.every(30000, cx => this.lagebildLaden(cx));
  }

  // Bildschirm einmal je (Adresse, Zug): Fußzeile oder Antworten eines Dialogs.
  bildschirmeLesen(cx) {
    const term = terminals();
    for (const adresse of lesauftraege(term, agents(), this.lesen).filter(a => !this.unterwegs.has(a))) {
      const t = term.find(x => x.address === adresse), stand = { turn: t.turn, status: t.status, msg: t.report?.msg ?? "" };
      this.unterwegs.add(adresse);
      cx.spawn(async cx => {
        try {
          const r = await hc(["read", "--lines", "100", adresse, "--json"]);
          if (r.code === 0) this.lesen[adresse] = { ...stand, text: JSON.parse(r.stdout).text ?? "" };
        } catch { /* nächster Takt versucht es wieder */ }
        this.unterwegs.delete(adresse);
        cx.notify();
      });
    }
  }

  lagebildLaden(cx) {
    cx.spawn(async cx => {
      try {
        const d = JSON.parse(await readTextFile(`${appHome()}/mods/openspec-tickets/installation.json`) ?? "{}").dirigent ?? {};
        const pfad = d.pfad || ".openspec/dirigent/lagebild.json";
        const ort = d.rechner == null && !pfad.startsWith("/") ? `${home()}/${pfad}` : pfad;
        this.lagebild = JSON.parse(await readTextFile(ort, { on: d.rechner ?? null }) ?? "null");
      } catch { this.lagebild = null; }
      cx.notify();
    });
  }

  senden(x, wahl, cx) {
    cx.spawn(async cx => {
      const r = await antworten(this.zustand, x, wahl, { hc, schlafen: ms => new Promise(f => cx.timer.after(ms, () => f())) });
      if (!r.gesperrt) { this.meldung[x.id] = r.meldung; if (!r.offen.length) { this.andere = null; this.feld.set_value(""); } }
      cx.notify();
    });
    cx.notify();
  }

  knopf(t, id, text, aktiv, tun) {
    return h_flex().id(id).h(24).px(8).items_center().rounded(6).text_size(11.5).border_1().border_color(t.border)
      .text_color(aktiv ? t.foreground : t.dim).when(aktiv, el => el.cursor_pointer().hover(s => s.bg(t.hover)).on_click(tun)).child(text);
  }

  eintrag(t, x) {
    const auf = this.offen === x.id, frei = !gesperrt(this.zustand, x) && !x.ausgegraut;
    const fokus = () => run("pane.focus", { pane: x.sitzungen[0].pane });
    const tun = { "Freigeben": (_e, cx) => this.senden(x, { text: x.wort }, cx), "Öffnen": fokus,
      "Andere Antwort …": (_e, cx) => { this.andere = x.id; this.feld.set_value(""); this.feld.focus(); cx.notify(); } };
    const fuss = [x.projekt, x.ticket && `#${x.ticket}`, x.rechner].filter(Boolean).join(" · ");
    return v_flex().id(`bd-${x.id}`).flex_none().mb(4).px(8).py(6).rounded(7).gap(3).bg(t.surface).when(x.ausgegraut, el => el.opacity(0.5))
      .child(h_flex().id(`bd-kopf-${x.id}`).gap(6).items_center().text_size(11.5).cursor_pointer()
        .on_click((_e, cx) => { this.offen = auf ? null : x.id; cx.notify(); })
        .child(div().font_semibold().text_color(t.blocked).child(x.art)).child(div().text_color(t.dim).child(x.dauer))
        .child(div().flex_1()).child(div().text_color(t.blocked).child(x.haeltText)))
      .child(div().text_size(13).text_color(t.foreground).child(x.frage))
      .child(div().text_size(11).text_color(t.dim).child([fuss, x.stoerung].filter(Boolean).join(" · ")))
      .when(auf && Boolean(x.warum) && x.warum !== x.frage, el => el.child(div().text_size(12).text_color(t.muted).child(x.warum)))
      .children(x.antworten.map(o => this.knopf(t, `bd-a-${x.id}-${o.n}`, `${o.n}. ${o.text}${o.empfohlen ? " · empfohlen" : ""}`, frei,
        (_e, cx) => this.senden(x, { auswahl: o.text }, cx))))
      .when(x.knoepfe.length > 0, el => el.child(h_flex().gap(6).flex_wrap()
        .children(x.knoepfe.map(k => this.knopf(t, `bd-k-${x.id}-${k}`, k, frei || k === "Öffnen", tun[k])))))
      .when(Boolean(x.hinweis) && !x.ausgegraut, el => el.child(div().text_size(11).text_color(t.dim).child(x.hinweis)))
      .when(this.andere === x.id && frei, el => el.child(Input.new(this.feld).w_full().h(28).px(8).rounded(6).border_1()
        .border_color(t.border).text_size(12).text_color(t.foreground)))
      .when(Boolean(this.meldung[x.id]), el => el.child(div().text_size(11.5).text_color(t.blocked).child(this.meldung[x.id])));
  }

  ausgeblendet(t, a) {
    return v_flex().flex_none().mt(4).text_size(11.5).text_color(t.dim)
      .child(div().id("bd-ausgeblendet").px(8).cursor_pointer().on_click((_e, cx) => { this.zeigeAusgeblendet = !this.zeigeAusgeblendet; cx.notify(); }).child(a.text))
      .when(this.zeigeAusgeblendet, el => el.children(a.namen.map(n => div().id(`bd-n-${n.address}`).px(16).cursor_pointer()
        .hover(s => s.text_color(t.foreground)).on_click(() => run("pane.focus", { pane: n.pane })).child(n.titel || n.address))));
  }

  render() {
    const t = theme(), l = liste({ terminals: terminals(), agents: agents(), machines: machines(), lesen: this.lesen,
      lagebild: this.lagebild, jetzt: Date.now(), vorher: this.vorher });
    this.vorher = l.eintraege;
    return v_flex().size_full().border_l(1).border_color(t.border).p(8).pt(11).text_color(t.foreground)
      .child(h_flex().h(26).px(8).gap(6).items_center().text_size(12).child(div().font_semibold().child(l.kopf))
        .child(div().text_color(t.blocked).child(l.zahl)).child(div().flex_1()).child(div().text_color(t.dim).child(l.bereich)))
      .child(v_flex().id("braucht-dich").flex_1().min_h(0).overflow_y_scrollbar().mode("hover")
        .when(Boolean(l.leer), el => el.child(div().px(8).py(6).text_size(12).text_color(t.dim).child(l.leer)))
        .children(l.eintraege.map(x => this.eintrag(t, x)))
        .when(Boolean(l.ausgeblendet), el => el.child(this.ausgeblendet(t, l.ausgeblendet))));
  }
}
