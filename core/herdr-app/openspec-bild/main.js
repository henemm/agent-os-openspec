// Bild-Links (#1311): das Bild im Dialog, so groß wie möglich, nie größer als seine Pixel.
// Esc oder ein Klick irgendwo schließt.
import { View, div, image } from "gpui-kit";
import { theme, props, closeOverlay } from "herdr";
import { passt } from "./bild.js";

export default class OpenspecBild extends View {
  init(p, cx) {
    this.bild = { ...(p ?? {}), ...(props() ?? {}) };
    this.flaeche = { width: 0, height: 0 };
    this.handle = cx.focus_handle();
    this.handle.focus();
  }

  schliessen() {
    closeOverlay(props()?.overlay);
  }

  render() {
    const t = theme();
    const { pfad, breite, hoehe } = this.bild;
    const m = passt(breite, hoehe, this.flaeche.width, this.flaeche.height);
    return div().id("openspec-bild").size_full().flex().items_center().justify_center()
      .bg(t.background).text_color(t.foreground).cursor_pointer()
      .track_focus(this.handle)
      .on_key_down((e, _cx) => { if (e.key === "escape") this.schliessen(); })
      .on_click(() => this.schliessen())
      .on_size_change((size, cx) => { this.flaeche = size; cx.notify(); })
      .when(Boolean(pfad) && m.breite > 0, el => el.child(image(pfad).w(m.breite).h(m.hoehe)));
  }
}
