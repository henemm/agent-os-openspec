// Bild-Links (#1311): das Bild im Dialog, passend so groß wie möglich, nie größer als seine Pixel.
// #1448: Zoom (Pinch, Strg/Cmd+Scrollen, + − 0, Leiste), Verschieben (Ziehen, Scrollen),
// Blättern (← →, Leiste), Esc schließt; ein Klick ohne Ziehen schließt nur bei passend.
// #1693: mit `start` und `terminal` (Lupe unter dem Bild) das angeklickte Bild, die übrigen zum Blättern;
// ohne Startbild (Kürzel, Befehlssuche) alle Bilder der fokussierten Sitzung, neuestes zuerst.
import { View, div, image } from "gpui-kit";
import { theme, props, closeOverlay, exec, appHome, focused, panes, terminalRows, notify } from "herdr";
import { passt, zoomen, verschieben, blaettern, hole, sammle, startbild, ergaenze, zielTerminal, rechnerVon } from "./bild.js";

const ANZEIGE = "cache/openspec-bilder";
const SCHRITT = 1.25;
const deps = () => ({ exec, ordner: `${appHome()}/${ANZEIGE}`, anzeige: ANZEIGE });

// Text der letzten Terminalzeilen (Rückfall ohne Claude-Verlauf, #1448).
function zeilenVon(terminal) {
  try {
    const gesamt = terminalRows(terminal, 0, 0)?.total ?? 0;
    const text = [];
    let laufend = "";
    for (const z of terminalRows(terminal, Math.max(0, gesamt - 128), 128)?.rows ?? []) {
      laufend += z.cells.map(c => c.text).join("");
      if (!z.wrapped) { text.push(laufend); laufend = ""; }
    }
    return laufend ? [...text, laufend] : text;
  } catch {
    return [];
  }
}

const lesbar = async pfad => (await exec("test", ["-r", pfad], { timeout: 5000 }))?.code === 0;

export default class OpenspecBild extends View {
  init(p, cx) {
    const start = { ...(p ?? {}), ...(props() ?? {}) };
    this.bild = { pfad: start.pfad, breite: start.breite, hoehe: start.hoehe };
    this.liste = Array.isArray(start.liste) && start.liste.length ? start.liste : [start.pfad];
    this.index = Number.isInteger(start.index) ? start.index : 0;
    this.rechner = null;
    this.zoom = 1;
    this.versatz = { x: 0, y: 0 };
    this.ziehen = null;
    this.gezogen = false;
    this.flaeche = { width: 0, height: 0 };
    this.handle = cx.focus_handle();
    this.handle.focus();
    if (!this.bild.pfad) this.suchen(cx);
  }

  suchen(cx) {
    this.liste = [];
    cx.spawn(async cx => {
      const { start, terminal: ziel } = props() ?? {};
      const fokus = focused(), terminal = ziel ?? zielTerminal(fokus, panes());
      this.rechner = rechnerVon(terminal);
      const cwd = fokus?.terminal === terminal ? fokus?.cwd ?? null : null;
      const d = { ...deps(), notify, lesbar, cwd, zeilen: terminal && !this.rechner ? zeilenVon(terminal) : [] };
      const angeklickt = Array.isArray(start) && start.length > 0;
      const r = await (angeklickt ? startbild(start, terminal, d) : sammle(terminal, d)).catch(() => null);
      if (!r) { this.schliessen(); return; }
      this.bild = { pfad: r.pfad, breite: r.breite, hoehe: r.hoehe };
      this.liste = r.liste;
      this.index = r.index;
      cx.notify();
      if (!angeklickt) return;
      this.liste = await ergaenze(start, terminal, d).catch(() => start);
      cx.notify();
    });
  }

  schliessen() {
    closeOverlay(props()?.overlay);
  }

  masse() {
    return { breite: this.flaeche.width, hoehe: this.flaeche.height };
  }

  setzeZoom(schritt, cx) {
    this.zoom = zoomen(this.zoom, schritt);
    this.schiebe(this.versatz, cx);
  }

  schiebe(versatz, cx) {
    this.versatz = verschieben(this.zoom, versatz, this.bild, this.masse());
    cx.notify();
  }

  blaettere(richtung, cx) {
    const neu = blaettern(this.liste, this.index, richtung);
    if (neu === this.index) return;
    const ziel = this.liste[neu];
    cx.spawn(async cx => {
      const bild = await hole(ziel, this.rechner, deps()).catch(() => null);
      if (!bild) return;
      this.bild = bild;
      this.index = neu;
      this.zoom = 1;
      this.versatz = { x: 0, y: 0 };
      cx.notify();
    });
  }

  taste(e, cx) {
    const k = e.key, z = e.key_char;
    if (e.key === "escape") this.schliessen();
    else if (k === "+" || z === "+" || k === "=") this.setzeZoom(SCHRITT, cx);
    else if (k === "-" || k === "−" || z === "-") this.setzeZoom(1 / SCHRITT, cx);
    else if (k === "0") this.setzeZoom(0, cx);
    else if (k === "left" || k === "arrowleft") this.blaettere(-1, cx);
    else if (k === "right" || k === "arrowright") this.blaettere(1, cx);
  }

  scrollen(e, cx) {
    const m = e.modifiers ?? {};
    if (m.control || m.platform) {
      if (e.delta.y) this.setzeZoom(e.delta.y > 0 ? 1.1 : 1 / 1.1, cx);
    } else if (this.zoom > 1) {
      this.schiebe({ x: this.versatz.x + e.delta.x, y: this.versatz.y + e.delta.y }, cx);
    }
  }

  bewegen(e, cx) {
    const z = this.ziehen;
    if (!z) return;
    if (e.pressed_button !== "left") { this.ziehen = null; return; }
    const dx = e.position.x - z.x, dy = e.position.y - z.y;
    if (Math.abs(dx) + Math.abs(dy) > 3) this.gezogen = true;
    if (this.gezogen) this.schiebe({ x: z.v.x + dx, y: z.v.y + dy }, cx);
  }

  klicken() {
    if (this.gezogen) { this.gezogen = false; return; }
    if (this.zoom <= 1) this.schliessen();
  }

  knopf(id, text, aktion, t) {
    return div().id(id).px(10).py(2).rounded(4).cursor_pointer().bg(t.raised)
      .child(text).on_click((_e, cx) => aktion(cx));
  }

  leiste(t) {
    const anteil = `${Math.round(this.zoom * 100)} %`;
    return div().flex().flex_row().id("openspec-bild-leiste").w_full().flex_none().justify_center().items_center().gap(8)
      .py(6).bg(t.chrome).text_color(t.foreground).border_t_1().border_color(t.border)
      .child(this.knopf("bild-zurueck", "←", cx => this.blaettere(-1, cx), t))
      .child(`${this.index + 1} / ${this.liste.length}`)
      .child(this.knopf("bild-vor", "→", cx => this.blaettere(1, cx), t))
      .child(this.knopf("bild-kleiner", "−", cx => this.setzeZoom(1 / SCHRITT, cx), t))
      .child(anteil)
      .child(this.knopf("bild-groesser", "+", cx => this.setzeZoom(SCHRITT, cx), t));
  }

  flaecheMitBild() {
    const { pfad, breite, hoehe } = this.bild;
    const m = passt(breite, hoehe, this.flaeche.width, this.flaeche.height);
    const b = Math.round(m.breite * this.zoom), h = Math.round(m.hoehe * this.zoom);
    const links = (this.flaeche.width - b) / 2 + this.versatz.x;
    const oben = (this.flaeche.height - h) / 2 + this.versatz.y;
    return div().id("openspec-bild-flaeche").relative().w_full().flex_1().min_h(0).overflow_hidden()
      .cursor_pointer()
      .on_size_change((size, cx) => { this.flaeche = size; this.schiebe(this.versatz, cx); })
      .on_mouse_down("left", e => {
        this.ziehen = { x: e.position.x, y: e.position.y, v: { ...this.versatz } };
        this.gezogen = false;
      })
      .on_scroll_wheel((e, cx) => this.scrollen(e, cx))
      .on_pinch((e, cx) => { if (e.delta > -1) this.setzeZoom(1 + e.delta, cx); })
      .on_click(() => this.klicken())
      .when(Boolean(pfad) && m.breite > 0, el =>
        el.child(image(pfad).absolute().left(links).top(oben).w(b).h(h)));
  }

  warten() {
    return div().id("openspec-bild-warten").w_full().flex_1().flex().justify_center().items_center()
      .cursor_pointer().on_click(() => this.schliessen()).child("Bilder werden gesucht …");
  }

  render() {
    const t = theme();
    const wurzel = div().flex().flex_col().id("openspec-bild").size_full()
      .bg(t.background).text_color(t.foreground)
      .track_focus(this.handle)
      .on_key_down((e, cx) => this.taste(e, cx))
      .on_window_mouse_move((e, cx) => this.bewegen(e, cx))
      .on_window_mouse_up("left", () => { this.ziehen = null; });
    if (!this.bild.pfad) return wurzel.child(this.warten());
    return wurzel.child(this.flaecheMitBild()).child(this.leiste(t));
  }
}
