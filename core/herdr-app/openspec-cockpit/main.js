// Leitstand (#1229): Entscheidungsstapel, Cockpit oder beide. Dieselbe Datei zeichnet Kopf (props.teil "kopf") und Bühne.
// Antworten gehen nur auf Klick oder Taste des PO hinaus, und erst nach Ablauf der Frist für „Rückgängig“.
// Unten liegt fest das Eingabefeld für den Leitstand (#1257); es sendet sofort auf Enter.
import { View, div, svg, PathBuilder } from "gpui-kit";
import { h_flex, v_flex, InputState, Input, TextView } from "gpui-base";
import { agents, terminals, panes, machines, focused, hc, exec, run, theme, settings, window as fenster, checking, readTextFile, appHome, home,
  props, shared, setShared, nextCommand } from "herdr";
import { sitzungen, cockpit, gefiltert, letzteAusgabe, nachVorn, ausGithub, tagesbeginn, uhr, ABFRAGE } from "./modell.js";
import { stapel, lesauftraege, standVon, zustellen, taste, FRIST } from "./entscheidungen.js";
import { empfaenger, empfaengerVon, lage, start, senden, doppelt, gehoert, antwortVom, standVon as nachrichtStand } from "./gespraech.js";
import { rolleAus } from "./leitstand.js";

const MERKE = "openspec.leitstand", ANSICHTEN = [["entscheidungen", "Entscheidungen", "⌘1"], ["cockpit", "Cockpit", "⌘2"], ["beide", "Beide", "⌘3"]];
const ICON = "mods/workspace-chrome/", START_FRIST = 90000;
const stand = () => ({ ansicht: "beide", arbeit: false, zahl: 0, ...shared(MERKE) });
const merke = neu => { if (Object.entries(neu).some(([k, v]) => stand()[k] !== v)) setShared(MERKE, { ...stand(), ...neu }); };
const zeigen = (ansicht, feld = false) => { merke({ ansicht, arbeit: false, ruf: Date.now(), feld }); run("layout.select", { stack: "leitstand", child: "buehne" }); };
const nachArbeit = () => { merke({ arbeit: true }); run("layout.select", { stack: "leitstand", child: "arbeit" }); };
const oeffnen = s => {
  if (!s.pane) return run("terminal.peek", { terminal: s.address });
  nachArbeit();
  return run("pane.focus", { pane: s.pane });
};

export default class OpenspecCockpit extends View {
  init(_props, cx) {
    Object.assign(this, { kopf: props()?.teil === "kopf", lesen: {}, unterwegs: new Set(), weg: new Set(), spaeter: {}, vorn: null,
      gesendet: [], meldung: "", anders: null, projekt: null, filter: null, github: null, ghFehler: false, rechnerJson: null,
      ausgabe: "", breite: 1300, fokus: null, ruf: null,
      rolle: null, zuordnung: {}, schreibt: false, imFeld: false, auswahl: false, grund: "", gelesen: null, leseStand: null, leseBis: 0 });
    this.h = cx.focus_handle();
    if (!this.kopf) {
      this.feld = InputState.new({ placeholder: "Deine Antwort, Enter sendet" });
      this.feld.on("submit", (_e, cx) => {
        const x = this.stapel().find(e => e.id === this.anders), text = this.feld.value().trim();
        if (x && text) this.antworten(x, { text }, cx);
      });
      this.eingabe = InputState.new({ placeholder: "Frage oder Auftrag, Enter sendet", value: stand().entwurf ?? "" });
      this.eingabe.on("submit", (_e, cx) => this.abschicken(cx));
      this.eingabe.on("focus", (_e, cx) => { this.schreibt = true; cx.notify(); });
      this.eingabe.on("blur", (_e, cx) => { this.schreibt = false; cx.notify(); });
      if (stand().nachricht?.phase === "zustellung") { // die App endete mitten im Senden
        merke({ nachricht: null });
        this.grund = "Ob deine letzte Nachricht ankam, ist offen. Sieh vor dem erneuten Senden im Gespräch nach.";
      }
    }
    if (checking()) return;
    cx.spawn(async cx => { for (;;) { this.befehl(await nextCommand()); cx.notify(); } });
    if (this.kopf) return;
    this.laden(cx);
    cx.timer.every(500, () => { this.fokusPruefen(); merke({ entwurf: this.eingabe.value() }); });
    cx.timer.every(2000, cx => { this.startPruefen(cx); if (fenster()?.visible) { this.bildschirmeLesen(cx); this.antwortLesen(cx); } merke({ zahl: this.stapel().length }); });
    cx.timer.every(30000, cx => { if (fenster()?.visible) cx.notify(); });
    cx.timer.every(60000, cx => { if (fenster()?.visible) this.laden(cx); });
  }

  befehl(name) {
    if (ANSICHTEN.some(([id]) => id === name)) zeigen(name);
    if (name === "fragen" && stand().arbeit) zeigen(stand().ansicht, true); // sonst nur den Cursor setzen, sofort
    if (!this.kopf) (name === "fragen" ? this.eingabe : this.h).focus(); // auch „focus“ der App
  }

  // Wählt der PO anderswo eine Sitzung (Mitteilung, Suche), kommt sie nach vorn statt hinter der Bühne zu bleiben.
  fokusPruefen() {
    const jetzt = focused()?.terminal ?? null;
    if (!stand().arbeit && nachVorn(this.fokus, jetzt, terminals())) nachArbeit();
    if (jetzt) this.fokus = jetzt;
    if (stand().ruf !== this.ruf) { this.ruf = stand().ruf; (stand().feld ? this.eingabe : this.h).focus(); } // Ansicht gewählt: Tasten gelten der Bühne
  }

  laden(cx) {
    cx.spawn(async cx => {
      try {
        const d = JSON.parse(await readTextFile(`${appHome()}/mods/openspec-cockpit/installation.json`) ?? "{}").dirigent ?? {};
        const pfad = (d.pfad || ".openspec/dirigent/lagebild.json").replace(/[^/]*$/, "rechner.json");
        this.rechnerJson = await readTextFile(d.rechner ? pfad : `${home()}/${pfad}`, { on: d.rechner ?? null });
      } catch { /* Projekte dann nur nach Ordner */ }
      try { this.rolle = rolleAus(await readTextFile(`${home()}/.config/herdr-core/leitstand-agent.json`)); } catch { this.rolle = null; }
      try { this.zuordnung = JSON.parse(await readTextFile(`${appHome()}/mods/openspec-leitstand/installation.json`) ?? "{}").maschinen ?? {}; } catch { this.zuordnung = {}; }
      cx.notify();
    });
    cx.spawn(async cx => {
      let neu = null;
      try {
        const r = await exec("gh", ["api", "graphql", "-f", `query=${ABFRAGE(tagesbeginn(Date.now()))}`], { timeout: 30000 });
        neu = r.code === 0 ? ausGithub(r.stdout) : null;
      } catch { neu = null; }
      this.ghFehler = !neu;
      this.github = neu ?? this.github;
      cx.notify();
    });
  }

  alle() { return sitzungen(agents(), terminals(), panes(), this.rechnerJson, home()); }
  stapel(alle = this.alle()) { return stapel(alle, this.lesen, { jetzt: Date.now(), weg: this.weg, spaeter: this.spaeter, vorn: this.vorn }); }
  bild(alle = this.alle()) { return cockpit(alle, this.stapel(alle), this.github); }

  async bildschirm(adresse, zeilen = 100) {
    try { const r = await hc(["read", "--lines", String(zeilen), adresse, "--json"]); return r.code === 0 ? JSON.parse(r.stdout).text ?? "" : null; } catch { return null; }
  }

  bildschirmeLesen(cx) {
    const alle = this.alle();
    for (const s of lesauftraege(alle, this.lesen).filter(s => !this.unterwegs.has(s.address))) {
      const gelesen = standVon(s.terminal);
      this.unterwegs.add(s.address);
      cx.spawn(async cx => {
        const text = await this.bildschirm(s.address);
        if (text !== null) this.lesen[s.address] = { ...gelesen, text };
        this.unterwegs.delete(s.address);
        cx.notify();
      });
    }
    const offen = this.projekt, s = offen && this.bild(alle).projekte.find(p => p.name === offen)?.laeuft[0];
    if (s) cx.spawn(async cx => {
      const text = letzteAusgabe(await this.bildschirm(s.address));
      if (text && text !== this.ausgabe && this.projekt === offen) { this.ausgabe = text; cx.notify(); }
    });
  }

  // --- Eingabefeld für den Leitstand ---------------------------------------------------------------
  empfaenger(alle = this.alle()) { return empfaengerVon(empfaenger(alle, this.rechnerJson, machines(), this.zuordnung), stand().ziel, machines()); }
  unterwegsZumLeitstand() { return ["zustellung", "start"].includes(stand().nachricht?.phase); }
  leeren(text) { // was der PO während der Zustellung weitertippt, bleibt stehen
    const rest = this.eingabe.value().trimStart();
    if (!rest.startsWith(text)) return;
    this.eingabe.set_value(rest.slice(text.length).trimStart());
    merke({ entwurf: this.eingabe.value() });
  }

  // Der Text bleibt im Feld, bis die Zustellung bestätigt ist.
  abschicken(cx) {
    const text = this.eingabe.value().trim(), e = this.empfaenger();
    if (!text || !e || this.unterwegsZumLeitstand()) return;
    const vorher = stand().nachricht ?? null, s = e.sitzung, ziel = { projekt: e.projekt, adresse: e.adresse };
    const n = { text, projekt: e.projekt, adresse: e.adresse, um: Date.now(), turn: s?.terminal.turn ?? 0, arbeitete: s?.status === "working",
      doppelt: doppelt(vorher, e.adresse, text) };
    const befehl = s ? null : start(e, this.rolle, text);
    this.grund = !lage(e).knopf ? `Nicht gesendet. Leitstand ${e.projekt}: ${lage(e).text}.`
      : !s && !befehl ? "Nicht gestartet: Die Rolle „Leitstand“ ist auf diesem Mac nicht eingerichtet. Dein Text steht noch im Feld." : "";
    cx.notify();
    if (this.grund) return;
    merke({ ziel, offen: true, nachricht: { ...n, phase: s ? "zustellung" : "start" } });
    if (befehl) { run(befehl.command, befehl.args); return; }
    cx.spawn(async cx => {
      this.grund = await senden(e.adresse, text, hc) ?? "";
      merke({ nachricht: this.grund ? vorher : { ...n, phase: "da" } });
      if (!this.grund) this.leeren(text);
      cx.notify();
    });
  }

  // Ein gestarteter Leitstand hat den Text schon als ersten Auftrag; hier wird nur gewartet, bis er erscheint.
  startPruefen(cx) {
    const n = stand().nachricht;
    if (n?.phase !== "start") return;
    const ziel = { projekt: n.projekt }, e = empfaengerVon(empfaenger(this.alle(), this.rechnerJson, machines(), this.zuordnung), ziel, machines());
    if (e.sitzung) {
      merke({ nachricht: { ...n, phase: "da", adresse: e.adresse }, ...(stand().ziel?.projekt === n.projekt ? { ziel: { ...ziel, adresse: e.adresse } } : {}) });
      this.leeren(n.text);
    } else if (Date.now() - n.um > START_FRIST) {
      merke({ nachricht: null });
      this.grund = `Der Leitstand für ${n.projekt} ist nicht erschienen. Dein Text steht noch im Feld.`;
    }
    cx.notify();
  }

  // Liest, solange der Leitstand arbeitet, und kurz nach jedem Wechsel; ruhende Sitzungen bleiben in Ruhe.
  antwortLesen(cx) {
    const n = stand().nachricht, s = n?.phase === "da" && stand().offen && this.alle().find(s => s.address === n.adresse);
    if (!s) return;
    const jetzt = `${n.um} ${s.status} ${s.terminal.turn}`;
    if (jetzt !== this.leseStand) Object.assign(this, { leseStand: jetzt, leseBis: Date.now() + 8000 });
    if (s.status !== "working" && Date.now() > this.leseBis) return;
    cx.spawn(async cx => {
      const text = await this.bildschirm(n.adresse, 400);
      if (text === null || stand().nachricht?.um !== n.um || jetzt !== this.leseStand) return;
      const alt = this.gelesen?.um === n.um ? this.gelesen : null, g = gehoert(n, s) ? antwortVom(text, n.text) : { gelesen: false, antwort: "" };
      this.gelesen = { um: n.um, gelesen: g.gelesen || Boolean(alt?.gelesen), antwort: g.antwort || (s.status === "working" && alt?.antwort) || "" };
      cx.notify();
    });
  }

  // Erst nach der Frist zustellen; bis dahin nimmt „Rückgängig“ die Antwort zurück.
  antworten(x, wahl, cx) {
    const g = { x, wahl };
    this.gesendet.push(g);
    this.weg.add(x.id);
    Object.assign(this, { anders: null, vorn: null, meldung: "" });
    this.feld.set_value("");
    this.h.focus();
    cx.timer.after(FRIST, cx => {
      if (!this.gesendet.includes(g)) return;
      this.gesendet = this.gesendet.filter(y => y !== g);
      cx.notify();
      cx.spawn(async cx => {
        const erg = await zustellen(x, wahl, { hc, schlafen: ms => new Promise(f => cx.timer.after(ms, () => f())) });
        if (erg === "fehler") { this.weg.delete(x.id); this.meldung = `Nicht angekommen: ${x.frage}`; }
        if (erg === "erledigt") this.meldung = `Hatte sich schon erledigt: ${x.frage}`;
        cx.notify();
      });
    });
    cx.notify();
  }

  rueckgaengig(cx) {
    const g = this.gesendet.pop();
    if (g) { this.weg.delete(g.x.id); this.vorn = g.x.id; }
    cx.notify();
  }

  tun(name, x, cx) {
    if (name === "oeffnen") oeffnen(x.sitzung);
    if (name === "spaeter") { this.spaeter[x.id] = Date.now(); this.vorn = null; }
    if (name === "anders") { this.anders = x.id; this.feld.set_value(""); this.feld.focus(); }
    if (name === "rueckgaengig") this.rueckgaengig(cx);
    cx.notify();
  }

  tastendruck(e, cx) {
    const m = e.modifiers ?? {}, { ansicht } = stand(), druck = e.key, imFeld = this.imFeld || this.schreibt;
    this.imFeld = false; // setzt das Eingabefeld, bevor die Taste hier ankommt
    if (e.is_held || m.platform || m.control || m.alt) return;
    if (imFeld) { // der PO schreibt dem Leitstand: keine Taste gilt den Entscheidungen
      if (druck === "escape") { this.auswahl = false; this.h.focus(); cx.notify(); }
      return;
    }
    if (druck === "escape") { Object.assign(this, { projekt: null, anders: null, filter: null }); this.h.focus(); cx.notify(); return; }
    if (this.anders) return;
    if (ansicht === "cockpit") {
      const p = /^[1-9]$/.test(druck) && gefiltert(this.bild().projekte, this.filter)[Number(druck) - 1];
      if (p) this.aufschlagen(p.name, cx);
      return;
    }
    if (ansicht === "beide" && this.projekt) return; // die Schublade zeigt ein Projekt, keine Frage
    const x = this.stapel()[0], t = taste(druck, x);
    if (t?.wahl) this.antworten(x, t.wahl, cx); else if (t) this.tun(t.tun, x, cx);
  }

  aufschlagen(name, cx) { if (this.projekt !== name) merke({ ziel: { projekt: name } }); Object.assign(this, { projekt: this.projekt === name ? null : name, ausgabe: "" }); this.h.focus(); cx.notify(); }

  // --- Bausteine -----------------------------------------------------------------------------------
  knopf(t, id, text, tun, art = "") {
    return h_flex().id(id).flex_none().h(28).px(12).items_center().rounded(8).text_size(12).font_semibold().cursor_pointer()
      .when(art === "voll", el => el.bg(t.solid).text_color(t.solid_foreground).hover(s => s.opacity(0.85)))
      .when(art === "", el => el.border(1).border_color(t.border).text_color(t.foreground).hover(s => s.bg(t.hover)))
      .when(art === "leer", el => el.text_color(t.muted).hover(s => s.bg(t.hover)))
      .on_click((e, cx) => { cx.stop_propagation(); tun(e, cx); }).child(text);
  }
  kappe(t, text, farbe = t.dim) { return div().flex_none().px(6).py(1).rounded(5).border(1).border_color(farbe).text_size(10.5).text_color(farbe).child(text); }
  label(t, text) { return div().text_size(10.5).font_semibold().text_color(t.dim).child(text.toUpperCase()); }
  laeuft(t) { return svg(`${ICON}spinner.svg`).flex_none().size(12).spin(900).text_color(t.working); }
  rechner(t, name) { return svg(`${ICON}${name === "Server" ? "server" : "monitor"}.svg`).flex_none().size(13).text_color(t.dim); }
  farbe(t, zustand) { return { fertig: t.ansi2, wartet: t.blocked, steht: t.working, laeuft: t.working }[zustand] ?? t.selected; }

  strecke(t, v) {
    return h_flex().mt(7).gap(3).w_full().children(v.strecke.map(g => div().h(7).rounded(3).flex_basis(0).flex_grow(g.n)
      .when(g.zustand === "steht", el => el.border(1.5).border_dashed().border_color(t.working))
      .when(g.zustand !== "steht", el => el.bg(this.farbe(t, g.zustand)))));
  }

  ring(t, v, farbe) {
    const teil = v?.gesamt ? v.fertig / v.gesamt : 0, w = 2 * Math.PI * Math.min(teil, 0.999);
    const p = a => [`${50 + 42 * Math.sin(a)}%`, `${50 - 42 * Math.cos(a)}%`];
    const bogen = (ende, f) => globalThis.window.paint_path(PathBuilder.stroke(2.5).move_to(...p(0))
      .arc_to("42%", "42%", 0, ende > Math.PI, true, ...p(ende)).build(), f).absolute().top(0).left(0).size_full();
    return div().relative().flex_none().size(20).child(div().absolute().top(0.5).left(0.5).size(19).rounded_full().border(2.5).border_color(t.selected)).when(w > 0, el => el.child(bogen(w, farbe)));
  }

  // --- Entscheidungen --------------------------------------------------------------------------------
  antwort(t, x, a, gross) {
    const emp = a.empfohlen, fg = emp ? t.solid_foreground : t.foreground;
    return h_flex().id(`lw-a-${a.n}`).w_full().min_h(gross ? 54 : 48).px(14).py(8).gap(12).items_center().rounded(11).cursor_pointer()
      .border(1).border_color(emp ? t.solid : t.border).bg(emp ? t.solid : t.raised).hover(s => s.opacity(0.85))
      .on_click((_e, cx) => this.antworten(x, { antwort: a }, cx))
      .child(v_flex().flex_1().min_w(0).child(div().text_size(gross ? 14.5 : 13.5).font_semibold().text_color(fg).child(a.text))
        .when(Boolean(a.beschreibung) || emp, el => el.child(div().text_size(12).text_color(fg).opacity(0.65)
          .child([emp && "Empfehlung", a.beschreibung].filter(Boolean).join(": ")))))
      .child(this.kappe(t, emp ? "⏎" : String(a.n), emp ? t.solid_foreground : t.dim));
  }

  karte(t, x, gross) {
    const ohne = !x.antworten.length;
    return v_flex().w_full().gap(12)
      .child(h_flex().gap(6).text_size(12).text_color(t.muted)
        .child(div().flex_none().font_semibold().text_color(x.steht ? t.working : t.blocked).child(x.art))
        .child(div().flex_1().min_w(0).truncate().child(["", x.projekt, x.ticket && `#${x.ticket}`, x.dauer].filter((s, i) => !i || s).join(" · ")))
        .when(gross, el => el.child(div().flex_none().child(x.sitzung.rechner))))
      .child(div().text_size(gross ? 25 : 20).line_height(gross ? "31px" : "25px").font_semibold().text_color(t.foreground).child(x.frage))
      .when(x.sitzung.titel !== x.frage, el => el.child(div().text_size(13).text_color(t.muted).child(`Sitzung „${x.sitzung.titel}“ wartet auf deine Antwort.`)))
      .child(v_flex().mt(4).gap(7).children(x.antworten.map(a => this.antwort(t, x, a, gross))))
      .when(x.dialog && ohne, el => el.child(div().text_size(12.5).text_color(t.muted).child("Diese Frage beantwortest du direkt in der Sitzung.")))
      .when(this.anders === x.id, el => el.child(Input.new(this.feld).w_full().h(36).px(12).rounded(9).border(1).border_color(t.accent)
        .text_size(13).text_color(t.foreground)))
      .child(h_flex().gap(8).mt(2)
        .when(!x.dialog, el => el.child(this.knopf(t, "lw-anders", ohne ? "Antworten …" : "Anders …", (_e, cx) => this.tun("anders", x, cx), ohne ? "voll" : "")))
        .child(this.knopf(t, "lw-oeffnen", "Sitzung öffnen", (_e, cx) => this.tun("oeffnen", x, cx), x.dialog && ohne ? "voll" : "leer"))
        .child(div().flex_1()).child(this.knopf(t, "lw-spaeter", "Später", (_e, cx) => this.tun("spaeter", x, cx), "leer")));
  }

  danach(t, liste) {
    return v_flex().w_full().gap(7).child(this.label(t, "Danach")).children(liste.map((x, i) => h_flex().id(`lw-d-${i}`).flex_none().px(13).py(9).gap(10).rounded(10)
      .border(1).border_color(t.border).cursor_pointer().hover(s => s.bg(t.hover)).on_click((_e, cx) => { this.vorn = x.id; cx.notify(); })
      .child(div().flex_1().min_w(0).truncate().text_size(12.5).text_color(t.foreground).child(x.frage))
      .child(div().flex_none().text_size(11.5).text_color(t.dim).child(x.projekt))));
  }

  leer(t) {
    return v_flex().gap(6).child(div().text_size(22).font_semibold().text_color(t.foreground).child("Nichts wartet auf dich."))
      .child(div().text_size(13).text_color(t.muted).child("Neue Fragen erscheinen hier von selbst."));
  }

  stapelSeite(t, bild, liste) {
    const block = (titel, kinder) => v_flex().gap(4).child(div().px(8).pb(4).child(this.label(t, titel))).children(kinder);
    const zeile = (id, tun) => h_flex().id(id).h(32).px(8).gap(10).items_center().rounded(7).text_size(12.5).text_color(t.foreground)
      .cursor_pointer().hover(s => s.bg(t.hover)).on_click(tun);
    const heute = this.github?.heute ?? [], laufend = bild.projekte.flatMap(p => p.laeuft);
    const links = v_flex().id("lw-links").w(210).h_full().flex_none().p(14).border_r(1).border_color(t.border).overflow_y_scrollbar()
      .child(block("Projekte", bild.projekte.map(p => zeile(`lw-p-${p.name}`, () => { this.projekt = p.name; merke({ ziel: { projekt: p.name } }); zeigen("cockpit"); })
        .child(this.ring(t, p.vorhaben[0], { wartet: t.blocked, steht: t.working }[p.zustand] ?? t.muted))
        .child(div().flex_1().min_w(0).truncate().font_semibold().child(p.name))
        .child(div().flex_none().text_size(11).text_color(t.dim).child(p.vorhaben[0] ? `${p.vorhaben[0].fertig}/${p.vorhaben[0].gesamt}` : "")))));
    const rechts = v_flex().id("lw-rechts").w(250).h_full().flex_none().p(16).gap(20).border_l(1).border_color(t.border).overflow_y_scrollbar()
      .child(v_flex().gap(8).child(this.label(t, "Heute fertig"))
        .child(div().text_size(26).line_height("30px").font_semibold().text_color(t.foreground).child(this.github ? String(heute.length) : "–"))
        .children(heute.slice(0, 6).map(h => h_flex().gap(10).items_start().text_size(12).child(div().flex_none().w(36).text_color(t.dim).child(uhr(h.um)))
          .child(v_flex().flex_1().min_w(0).child(div().truncate().font_semibold().text_color(t.foreground).child(`#${h.nr} ${h.titel}`))
            .child(div().truncate().text_color(t.dim).child(h.repo)))))
        .when(heute.length > 6, el => el.child(div().text_size(11.5).text_color(t.dim).child(`+ ${heute.length - 6} weitere`))))
      .child(block("Läuft von selbst", laufend.map(s => zeile(`lw-l-${s.address}`, () => oeffnen(s)).child(this.laeuft(t))
        .child(div().flex_1().min_w(0).truncate().child([s.ticket && `#${s.ticket}`, s.titel].filter(Boolean).join(" "))))));
    const mitte = v_flex().id("lw-mitte").flex_1().min_w(0).h_full().px(28).pt(26).pb(80).items_center().overflow_y_scrollbar()
      .child(v_flex().w_full().max_w(780).gap(18)
        .child(h_flex().gap(12).items_center().child(div().flex_none().text_size(22).font_semibold().text_color(t.foreground).child("Deine Entscheidungen"))
          .child(div().flex_1().text_size(13).text_color(t.muted).child(liste.length ? `noch ${liste.length}` : ""))
          .child(div().min_w(0).truncate().text_size(11.5).text_color(t.dim).child("⏎ Empfehlung · Ziffer andere · ⌫ rückgängig")))
        .child(v_flex().w_full().p(28).rounded(18).border(1).border_color(t.border).bg(t.surface).shadow_lg()
          .child(liste.length ? this.karte(t, liste[0], true) : this.leer(t)))
        .when(liste.length > 1, el => el.child(this.danach(t, liste.slice(1)))));
    return h_flex().size_full().items_start().child(links).child(mitte).when(this.breite >= 1080, el => el.child(rechts));
  }

  // --- Cockpit ---------------------------------------------------------------------------------------
  zahl(t, z, eng) {
    const an = this.filter === z.id, rot = z.id === "wartet" && z.n > 0;
    return h_flex().id(`lw-z-${z.id}`).flex_1().min_w(0).h(58).px(eng ? 10 : 13).gap(eng ? 7 : 10).items_center().rounded(12).border(1).cursor_pointer()
      .border_color(an ? t.accent : rot ? `${t.blocked}77` : t.border).bg(rot ? `${t.blocked}1c` : t.raised).hover(s => s.opacity(0.85))
      .on_click((_e, cx) => { this.filter = an ? null : z.id; this.h.focus(); cx.notify(); })
      .child(div().flex_none().text_size(eng ? 22 : 26).line_height("28px").font_semibold()
        .text_color(rot ? t.blocked : z.id === "steht" && z.n ? t.working : t.foreground).child(z.n === null ? "–" : String(z.n)))
      .child(v_flex().flex_1().min_w(0).child(div().truncate().text_size(12.5).font_semibold().text_color(t.foreground).child(z.text))
        .when(Boolean(z.zusatz) && !eng, el => el.child(div().truncate().text_size(11).text_color(t.muted).child(z.zusatz))));
  }

  frage(t, x, i = 0) {
    return h_flex().w_full().px(11).py(8).gap(8).items_center().rounded(10).bg(`${x.steht ? t.working : t.blocked}22`)
      .child(v_flex().flex_1().min_w(0).child(div().max_h(32).overflow_hidden().text_size(12.5).line_height("16px").font_semibold().text_color(t.foreground).child(x.frage))
        .child(div().truncate().text_size(11).text_color(t.muted).child([x.ticket && `#${x.ticket}`, x.art, x.dauer].filter(Boolean).join(" · "))))
      .child(this.knopf(t, `lw-f-${i}-${x.sitzung.address}`, "Antworten", (_e, cx) => {
        Object.assign(this, { vorn: x.id, projekt: null });
        if (stand().ansicht !== "beide") zeigen("entscheidungen");
        this.h.focus();
        cx.notify();
      }, "voll"));
  }

  laufzeile(t, s, i = 0) {
    return h_flex().id(`lw-s-${i}-${s.address}`).h(24).px(4).gap(7).items_center().rounded(6).cursor_pointer().hover(st => st.bg(t.hover))
      .on_click((_e, cx) => { cx.stop_propagation(); oeffnen(s); }).child(s.status === "working" ? this.laeuft(t)
        : div().flex_none().size(8).mx(2).rounded_full().border(1.5).border_color(t.dim))
      .child(div().flex_1().min_w(0).truncate().text_size(12.5).text_color(t.foreground).child([s.ticket && `#${s.ticket}`, s.titel].filter(Boolean).join(" ")))
      .child(div().flex_none().text_size(11).text_color(t.muted).child(s.schritt)).child(this.rechner(t, s.rechner));
  }

  // Spaltenbreiten; bei offener Schublade entfallen „Heute fertig“ und „Als Nächstes“, bei wenig Platz auch „Läuft gerade“.
  spalten(schublade, breite) {
    const voll = !schublade && breite > 1120;
    return { voll, laeuft: breite > 700, projekt: el => el.flex_none().w(voll ? 160 : 135), vorhaben: el => el.flex_1(),
      frage: el => el.flex_none().w(voll ? 270 : Math.min(250, breite * 0.36)), lauf: el => el.flex_none().w(voll ? 230 : 195), mehr: el => el.flex_none().w(140) };
  }

  zeile(t, p, i, sp, ziffer, hell) {
    const v = p.vorhaben[0], strich = () => div().text_color(t.dim).child("–"), zelle = (b, kind) => b(v_flex().min_w(0)).child(kind);
    const mehr = n => (n > 0 ? [div().px(4).text_size(11).text_color(t.dim).child(`+ ${n} weitere`)] : []);
    return h_flex().id(`lw-r-${p.name}`).flex_none().w_full().min_h(78).px(12).py(8).gap(18).items_center().border_t(1).border_color(t.border).cursor_pointer()
      .when(hell, el => el.bg(t.selected).rounded(11)).hover(s => s.bg(t.hover)).on_click((_e, cx) => this.aufschlagen(p.name, cx))
      .child(zelle(sp.projekt, h_flex().gap(8).items_center()
        .child(v_flex().flex_1().min_w(0).child(div().truncate().text_size(14.5).font_semibold().text_color(t.foreground).child(p.name))
          .child(div().truncate().text_size(11.5).text_color(p.zustand === "steht" ? t.working : t.muted).child(p.zustandText)))
        .when(ziffer && i < 9, el => el.child(this.kappe(t, String(i + 1))))))
      .child(zelle(sp.vorhaben, v ? v_flex().child(h_flex().gap(8).text_size(12.5)
        .child(div().flex_1().min_w(0).truncate().font_semibold().text_color(t.foreground).child(v.titel))
        .child(div().flex_none().text_size(11.5).text_color(t.muted).child(`${v.fertig} von ${v.gesamt}${p.vorhaben.length > 1 ? ` · +${p.vorhaben.length - 1}` : ""}`)))
        .child(this.strecke(t, v)) : div().text_size(12.5).text_color(t.dim).child("Kein Vorhaben offen")))
      .child(zelle(sp.frage, p.wartet.length ? v_flex().gap(3).child(this.frage(t, p.wartet[0])).children(mehr(p.wartet.length - 1)) : strich()))
      .when(sp.laeuft, el => el.child(zelle(sp.lauf, p.laeuft.length
        ? v_flex().children(p.laeuft.slice(0, 2).map(s => this.laufzeile(t, s))).children(mehr(p.laeuft.length - 2)) : strich())))
      .when(sp.voll, el => el.child(zelle(sp.mehr, v_flex().child(div().text_size(18).line_height("22px").font_semibold().text_color(p.heute.length ? t.foreground : t.dim).child(String(p.heute.length)))
        .child(div().truncate().text_size(11.5).text_color(t.muted).child(p.heute[0] ? `#${p.heute[0].nr} · ${uhr(p.heute[0].um)}` : "heute noch nichts"))))
        .child(zelle(sp.mehr, v?.naechstes ? v_flex().child(div().text_size(12.5).text_color(t.foreground).child(`#${v.naechstes.nr}`))
          .child(div().truncate().text_size(11.5).text_color(t.muted).child(v.naechstes.titel)) : strich())));
  }

  cockpitSeite(t, bild, schublade, breite, hell) {
    const sp = this.spalten(schublade, breite), kopf = (b, text) => b(div().min_w(0)).child(this.label(t, text)), liste = gefiltert(bild.projekte, this.filter);
    return v_flex().flex_1().min_w(0).h_full().px(18).pt(16)
      .child(h_flex().flex_none().gap(8).children(bild.zahlen.map(z => this.zahl(t, z, schublade))))
      .when(this.ghFehler, el => el.child(div().pt(8).text_size(12).text_color(t.blocked).child("GitHub ist gerade nicht erreichbar, Fortschritt und „Heute fertig“ können veraltet sein.")))
      .child(h_flex().flex_none().h(34).mt(6).px(12).gap(18).items_center().child(kopf(sp.projekt, "Projekt")).child(kopf(sp.vorhaben, "Vorhaben")).child(kopf(sp.frage, "Braucht dich"))
        .when(sp.laeuft, el => el.child(kopf(sp.lauf, "Läuft gerade")))
        .when(sp.voll, el => el.child(kopf(sp.mehr, "Heute fertig")).child(kopf(sp.mehr, "Als Nächstes"))))
      .child(v_flex().id("lw-zeilen").flex_1().min_h(0).overflow_y_scrollbar()
        .children(liste.map((p, i) => this.zeile(t, p, i, sp, stand().ansicht === "cockpit", p.name === hell)))
        .when(!liste.length, el => el.child(div().p(12).text_size(13).text_color(t.dim).child("Kein Projekt passt dazu."))))
      .child(h_flex().flex_none().h(38).px(12).gap(16).items_center().border_t(1).border_color(t.border).text_size(11.5).text_color(t.muted)
        .child(div().flex_1().min_w(0).truncate().child(this.filter ? "Auswahl aktiv, esc zeigt wieder alle" : "Klick auf ein Projekt zeigt die Einzelheiten"))
        .children(bild.rechner.map(r => h_flex().flex_none().gap(5).items_center().child(this.rechner(t, r.name)).child(`${r.name} ${r.n}`))));
  }

  details(t, p) {
    const erstes = p.vorhaben[0], zeichen = z => (z === "laeuft" ? this.laeuft(t) : div().flex_none().size(8).mx(2).rounded_full()
      .when(z === "offen", el => el.border(1.5).border_color(t.dim)).when(z !== "offen", el => el.bg(this.farbe(t, z))));
    const wort = { fertig: "fertig", wartet: "wartet auf dich", steht: "steht", laeuft: "läuft", offen: "offen" };
    const block = (titel, kinder) => (kinder.length ? [v_flex().gap(3).child(div().pb(3).child(this.label(t, titel))).children(kinder)] : []);
    const schritt = s => h_flex().h(26).gap(8).items_center().text_size(12.5).child(zeichen(s.zustand))
      .child(div().flex_1().min_w(0).truncate().text_color(s.zustand === "fertig" ? t.muted : t.foreground).child(`#${s.nr} ${s.titel}`))
      .child(div().flex_none().text_size(11).text_color(t.dim).child(wort[s.zustand]));
    return v_flex().gap(16)
      .child(h_flex().items_start().child(v_flex().flex_1().min_w(0).child(div().truncate().text_size(21).font_semibold().text_color(t.foreground).child(p.name))
        .child(div().text_size(12).text_color(t.muted).child(erstes ? `${erstes.titel} · ${erstes.fertig} von ${erstes.gesamt} Schritten` : p.zustandText)))
        .child(this.knopf(t, "lw-zu", "Schließen · esc", (_e, cx) => { this.projekt = null; this.h.focus(); cx.notify(); }, "leer")))
      .children(p.wartet.map(x => this.frage(t, x, "d")))
      .children(block("Sitzungen", p.sitzungen.map(s => this.laufzeile(t, s, "d"))))
      .when(Boolean(this.ausgabe) && p.laeuft.length > 0, el => el.child(div().p(11).rounded(10).border(1).border_color(t.border).bg(t.background)
        .text_size(11.5).text_color(t.muted).child(this.ausgabe)))
      .children(p.vorhaben.flatMap((v, i) => block(i ? `${v.titel} · ${v.fertig}/${v.gesamt}` : "Alle Schritte",
        v.schritte.filter(s => !i || s.zustand !== "fertig").map(schritt))))
      .children(block("Heute fertig", p.heute.map(h => h_flex().h(26).gap(8).items_center().text_size(12.5).child(div().flex_none().w(38).text_color(t.dim).child(uhr(h.um)))
        .child(div().flex_1().min_w(0).truncate().text_color(t.foreground).child(`#${h.nr} ${h.titel}`)))));
  }

  // --- Rahmen ----------------------------------------------------------------------------------------
  kopfzeile(t) {
    const { ansicht, arbeit, zahl } = stand();
    return h_flex().size_full().pl(84).pr(10).gap(10).items_center().bg(t.chrome)
      .child(h_flex().flex_none().p(2).gap(2).rounded(9).border(1).border_color(t.border).bg(t.hover).children(ANSICHTEN.map(([id, name, kuerzel]) => h_flex().id(`lw-k-${id}`)
        .h(24).px(10).gap(7).items_center().rounded(7).cursor_pointer().text_size(12).font_semibold().hover(s => s.text_color(t.foreground))
        .text_color(!arbeit && id === ansicht ? t.foreground : t.muted).when(!arbeit && id === ansicht, el => el.bg(t.selected)).on_click(() => zeigen(id)).child(name)
        .when(id === "entscheidungen" && zahl > 0, el => el.child(div().px(6).rounded(8).bg(t.blocked).text_color(t.background).text_size(10.5).child(String(zahl))))
        .child(div().text_size(10.5).text_color(t.dim).child(kuerzel)))))
      .child(div().flex_1().min_w(0).truncate().text_size(12).text_color(t.muted).child(arbeit ? "Sitzung geöffnet, ein Klick links führt zurück" : ""))
      .child(h_flex().id("lw-suche").flex_none().h(26).w(230).px(10).items_center().rounded(8).border(1).border_color(t.border).cursor_pointer().text_size(12).text_color(t.dim)
        .hover(s => s.bg(t.hover)).on_click(() => run("app.palette")).child(div().flex_1().child("Suchen oder starten")).child("⇧⌘P"));
  }

  hinweis(t) {
    const g = this.gesendet.at(-1), text = g ? `${g.wahl.text ?? g.wahl.antwort.text} · ${g.x.projekt}` : this.meldung;
    if (!text) return [];
    return [h_flex().absolute().bottom(18).left(0).right(0).justify_center().child(h_flex().max_w(620).pl(16).pr(7).py(7).gap(14).items_center().rounded(12).shadow_lg()
      .bg(t.solid).text_color(t.solid_foreground).text_size(13).child(div().min_w(0).truncate().child(text))
      .child(h_flex().id("lw-zurueck").flex_none().px(12).h(28).items_center().rounded(8).bg(`${t.solid_foreground}22`).font_semibold().cursor_pointer()
        .on_click((_e, cx) => { if (g) this.rueckgaengig(cx); else { this.meldung = ""; cx.notify(); } }).child(g ? "Rückgängig · ⌫" : "OK")))];
  }

  punkt(t, art) {
    return div().flex_none().size(8).rounded_full().bg({ bereit: t.ansi2, arbeitet: t.working, rueckfrage: t.blocked, getrennt: t.blocked }[art] ?? t.dim);
  }

  empfaengerAuswahl(t, alle) {
    const zeile = e => h_flex().id(`lw-e-${e.adresse ?? e.projekt}`).flex_none().h(30).px(10).gap(9).items_center().rounded(7).cursor_pointer().hover(s => s.bg(t.hover))
      .on_click((_e, cx) => { merke({ ziel: { projekt: e.projekt, adresse: e.adresse } }); Object.assign(this, { auswahl: false, grund: "" }); this.eingabe.focus(); cx.notify(); })
      .child(this.punkt(t, lage(e).art)).child(div().flex_none().text_size(13).font_semibold().text_color(t.foreground).child(e.projekt))
      .child(div().flex_1().min_w(0).truncate().text_size(11.5).text_color(t.muted).child([e.sitzung && e.rechner, lage(e).text].filter(Boolean).join(" · ")));
    return v_flex().id("lw-empfaenger").w_full().max_h(260).p(6).rounded(10).border(1).border_color(t.border).bg(t.raised).overflow_y_scrollbar()
      .children(empfaenger(alle, this.rechnerJson, machines(), this.zuordnung).map(zeile));
  }

  gespraech(t, n, alle) {
    const s = alle.find(s => s.address === n.adresse), g = this.gelesen?.um === n.um ? this.gelesen : { gelesen: false, antwort: "" }, st = nachrichtStand(n, s, g);
    const dreht = ["start", "zustellung", "wartet", "arbeitet"].includes(st.art);
    return v_flex().w_full().p(14).gap(8).rounded(12).border(1).border_color(t.border).bg(t.background)
      .child(h_flex().w_full().gap(10).items_center()
        .child(div().flex_1().min_w(0).truncate().text_size(12.5).text_color(t.muted).child(`Du an Leitstand ${n.projekt}: ${n.text}`))
        .when(Boolean(s), el => el.child(this.knopf(t, "lw-ganz", "Ganzes Gespräch öffnen", () => oeffnen(s))))
        .child(this.knopf(t, "lw-aus", "Ausblenden", (_e, cx) => { merke({ offen: false }); cx.notify(); }, "leer")))
      .child(h_flex().gap(8).items_center().text_size(12.5).font_semibold().text_color(st.art === "rueckfrage" ? t.blocked : t.foreground)
        .child(dreht ? this.laeuft(t) : this.punkt(t, { antwort: "bereit", rueckfrage: "rueckfrage" }[st.art])).child(st.text))
      .when(Boolean(g.antwort), el => el.child(div().id("lw-antwort").w_full().max_h(240).overflow_y_scrollbar().text_size(13.5).text_color(st.art === "antwort" ? t.foreground : t.muted)
        .child(TextView.markdown(`lw-md-${n.um}`, g.antwort.replace(/\n(?!\n)/g, "  \n")).raw_html(false).selectable(true))));
  }

  leiste(t, alle) {
    const e = this.empfaenger(alle), l = e && lage(e), { nachricht: n, offen } = stand(), wartet = this.unterwegsZumLeitstand();
    const hinweis = this.grund || (e ? `${e.sitzung ? `${e.rechner} · ` : ""}${l.text}` : "Kein Leitstand läuft, und die Rechnerliste zum Starten fehlt.");
    return v_flex().flex_none().w_full().px(18).pt(10).pb(12).gap(8).border_t(1).border_color(t.border).bg(t.surface)
      .when(Boolean(n) && offen, el => el.child(this.gespraech(t, n, alle))).when(this.auswahl, el => el.child(this.empfaengerAuswahl(t, alle)))
      .child(h_flex().w_full().gap(10).items_center().child(div().flex_none().text_size(13).font_semibold().text_color(t.foreground).child("Leitstand fragen oder beauftragen")).child(this.kappe(t, "⌘L"))
        .child(div().flex_1().min_w(0).truncate().text_size(12).text_color(this.grund ? t.blocked : t.muted).child(hinweis))
        .when(Boolean(n) && !offen, el => el.child(this.knopf(t, "lw-an", "Letzte Antwort zeigen", (_e, cx) => { merke({ offen: true }); this.leseStand = null; cx.notify(); }, "leer"))))
      .child(h_flex().w_full().gap(10).items_center()
        .child(h_flex().id("lw-an-wen").flex_none().max_w(this.breite * 0.35).h(42).px(12).gap(8).items_center().rounded(10).border(1).border_color(t.border).bg(t.raised).cursor_pointer()
          .hover(s => s.bg(t.hover)).on_click((_e, cx) => { this.auswahl = !this.auswahl; cx.notify(); }).child(this.punkt(t, l?.art))
          .child(div().min_w(0).truncate().text_size(13).font_semibold().text_color(t.foreground).child(e ? `An Leitstand ${e.projekt}` : "Kein Empfänger"))
          .child(div().flex_none().text_size(11).text_color(t.dim).child(this.auswahl ? "▴" : "▾")))
        .child(div().flex_1().min_w(0).on_key_down(() => { this.imFeld = true; }).child(Input.new(this.eingabe).w_full().min_w(0).h(42).px(14).rounded(10).border(1.5).border_color(this.schreibt ? t.accent : t.input).bg(t.background)
          .text_size(14).text_color(t.foreground)))
        .when(Boolean(l?.knopf), el => el.child(this.knopf(t, "lw-senden", wartet ? "Wird gesendet …" : `${l.knopf} ⏎`, (_e, cx) => this.abschicken(cx), "voll").h(42).px(16).when(wartet, k => k.opacity(0.5)))));
  }

  schublade(t, p, liste, breite) {
    const inhalt = p ? this.details(t, p) : v_flex().gap(18)
      .child(h_flex().child(div().flex_1().text_size(14).font_semibold().text_color(t.foreground).child("Deine Entscheidungen"))
        .child(div().flex_none().text_size(12).text_color(t.muted).child(liste.length ? `1 von ${liste.length}` : "")))
      .child(liste.length ? this.karte(t, liste[0], false) : this.leer(t)).when(liste.length > 1, el => el.child(this.danach(t, liste.slice(1))));
    return v_flex().id("lw-schublade").w(breite).h_full().flex_none().p(20).pb(80).border_l(1).border_color(t.border).bg(t.surface)
      .overflow_y_scrollbar().child(inhalt);
  }

  render() {
    const t = theme();
    if (this.kopf) return this.kopfzeile(t);
    const alle = this.alle(), liste = this.stapel(alle), bild = cockpit(alle, liste, this.github), { ansicht } = stand();
    const p = ansicht === "entscheidungen" ? null : bild.projekte.find(p => p.name === this.projekt), offen = Boolean(p) || ansicht === "beide";
    const rechts = offen ? Math.max(330, Math.min(470, this.breite * 0.34)) : 0;
    const hell = p?.name ?? (ansicht === "beide" ? bild.projekte.find(p => p.wartet.includes(liste[0]))?.name : null);
    const seite = ansicht === "entscheidungen" ? this.stapelSeite(t, bild, liste)
      : h_flex().size_full().items_start().child(this.cockpitSeite(t, bild, offen, this.breite - rechts - 36, hell))
        .when(offen, el => el.child(this.schublade(t, p, liste, rechts)));
    return v_flex().id("openspec-cockpit").size_full().overflow_hidden().bg(t.background).text_color(t.foreground).track_focus(this.h)
      .on_size_change((g, cx) => { const b = g.width / (settings()?.zoom || 1); if (Math.abs(b - this.breite) > 1) { this.breite = b; cx.notify(); } })
      .on_key_down((e, cx) => this.tastendruck(e, cx))
      .child(div().relative().flex_1().min_h(0).w_full().overflow_hidden().child(seite).children(this.hinweis(t))).child(this.leiste(t, alle));
  }
}
