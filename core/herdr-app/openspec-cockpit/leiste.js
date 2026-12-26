// Cockpit-Übersicht, Variante A (#1334): links die Landkarte (Projekte, Epics, arbeitende Sitzungen), rechts die Leiste „Jetzt gerade“, immer da.
// Methoden der Ansicht aus main.js (Object.assign auf den Prototyp); Bausteine und Klickziele kommen von dort, damit diese Datei ohne gpui/herdr lädt.
import { landkartenKopf, jetztGerade, sitzungSatz, auswahl, epicHilfe, favoritenSicht } from "./modell.js";
import { zielVon, gruppe } from "./projekte.js";

const minuten = (seit, jetzt) => { const n = Math.max(0, Math.floor((jetzt - seit) / 60000)); return n === 1 ? "1 Minute" : `${n} Minuten`; };
const klar = z => (z.gesamt > 0 ? `${z.fertig} fertig · ${z.inArbeit} in Arbeit · ${Math.max(0, z.gesamt - z.fertig - z.inArbeit)} offen` : "noch keine Issues");
const arbeit = z => z.fragenAnzahl + z.sitzungenAnzahl > 0 || z.beauftragt; // sonst eine kleine Zeile
const arbeiten = n => (n === 1 ? "1 Sitzung arbeitet" : `${n} Sitzungen arbeiten`);
const sitzWort = (n, eng) => (eng ? (n === 0 ? "keine" : n === 1 ? "1 arbeitet" : `${n} arbeiten`) : n === 0 ? "keine Sitzung arbeitet" : arbeiten(n));
const ZEILE = 40; // feste Zeilenhöhe im Projektblock der Übersicht (#1371)
const meta = (...x) => x.flat().filter(Boolean).join(" · ");
// Zoomziel eines Epics; ein Unter-Epic merkt sich das Epic darüber, damit Esc dorthin zurückgeht (#1317).
const zoomAuf = (p, z) => { const i = p.epics.indexOf(z), o = z.tiefe ? p.epics.slice(0, i).findLast(x => x.tiefe < z.tiefe) : null; return o ? { epic: z.nr, von: zoomAuf(p, o) } : { epic: z.nr }; };

export const leisteTeile = ({ div, h_flex, v_flex, oeffnen, merke, stand }) => ({
  // Spalten „Projekt und Epics“ / „Fortschritt“ / „Sitzungen“; schmal kürzer.
  lkSpalten() {
    const eng = this.breite < 1150;
    return { eng, b: [el => el.flex_1(), el => el.flex_none().w(eng ? 150 : 230), el => el.flex_none().w(eng ? 80 : 160)] };
  },

  lkTitel(t, krume, titel, k) {
    return v_flex().flex_none().px(12).pb(8).child(krume).child(div().truncate().text_size(21).font_semibold().text_color(t.foreground).child(titel))
      .child(div().truncate().text_size(12).text_color(t.muted).child([k.auftrag, k.offen, k.fertig].filter(Boolean).join(" · ")));
  },

  // Eine Epic-Zeile: Titel, Marken „beauftragt“ und „1 Frage“, „Epic #N“, Balken mit Zahlen, arbeitende Sitzungen. Ohne Arbeit klein.
  // `flach` (Übersicht, #1371): feste Höhe, „Titel #N Marken“ auf einer Zeile, Balken immer.
  lkZeile(t, p, z, sp, tun, flach = false) {
    const ohne = !z.nr, n = ohne ? z.laeuft.length : z.sitzungenAnzahl, f = ohne ? z.wartet.length : z.fragenAnzahl, gross = ohne || arbeit(z);
    const marke = (text, farbe) => div().flex_none().px(6).rounded(5).border(1).border_color(farbe).text_size(10.5).text_color(farbe).child(text);
    return h_flex().id(`lw-le-${p.name}-${z.nr || "o"}`).flex_none().w_full().when(flach, el => el.h(ZEILE)).when(!flach, el => el.min_h(gross ? 50 : 32).py(4)).pl(12 + (z.tiefe ?? 0) * 20).pr(12).gap(18).items_center()
      .when(Boolean(tun), el => el.cursor_pointer().hover(s => s.bg(t.hover)).on_click(tun))
      .child(sp.b[0](v_flex().min_w(0)).child(h_flex().min_w(0).gap(8).items_center()
        .child(div().min_w(0).truncate().text_size(gross ? 13 : 12.5).when(gross && !ohne, el => el.font_semibold()).text_color(gross && !ohne ? t.foreground : t.muted).child(ohne ? "Ohne Epic" : z.titel))
        .when(flach && !ohne, el => el.child(div().flex_none().text_size(11).text_color(t.dim).child(`#${z.nr}`)))
        .when(Boolean(z.beauftragt), el => el.child(marke("beauftragt", t.accent))).when(f > 0, el => el.child(marke(f === 1 ? "1 Frage" : `${f} Fragen`, t.blocked))))
        .when(!ohne && !flach, el => el.child(div().text_size(11).text_color(t.dim).child(`${z.tiefe ? "Unter-Epic" : "Epic"} #${z.nr}`))))
      .child(sp.b[1](v_flex().min_w(0).gap(4)).when(!ohne && (gross || flach), el => el.child(this.blBalken(t, `lw-lb-${p.name}-${z.nr}`, z, epicHilfe(z))))
        .child(div().truncate().text_size(11.5).text_color(t.muted).child(ohne ? "–" : klar(z))))
      .child(sp.b[2](h_flex().min_w(0).gap(6).items_center()).when(n > 0, el => el.child(this.laeuft(t)))
        .child(div().min_w(0).truncate().text_size(11.5).text_color(n ? t.foreground : z.beauftragt ? t.working : t.dim).child(sitzWort(n, sp.eng))));
  },

  ohneZeilen(p) { return p.ohneEpic.wartet.length + p.ohneEpic.laeuft.length ? [{ wartet: p.ohneEpic.wartet, laeuft: p.ohneEpic.laeuft }] : []; },

  // Projekt als eigener Block (#1371): Kopf, eingeklappt genau zwei Zeilen fester Höhe (zweiZeilen() aus modell.js) und eine Fußzeile.
  // Die Fußzeile klappt alle Epics auf, „weniger zeigen“ wieder zu; „Kein Epic offen“ steht nur in der Zeile.
  lkProjekt(t, p, i, sp) {
    const auf = Boolean(this.epicsAuf[p.name]), klapp = (_e, cx) => { cx.stop_propagation(); this.epicsAuf[p.name] = !auf; this.h.focus(); cx.notify(); };
    const klick = z => (_e, cx) => { cx.stop_propagation(); this.projekt = zielVon(p); this.zoom = zoomAuf(p, z); merke({ ziel: this.projekt }); this.h.focus(); cx.notify(); };
    const platz = text => h_flex().flex_none().h(ZEILE).px(12).items_center().text_size(12.5).text_color(t.muted).when(Boolean(text), el => el.child(text));
    const zeilen = (auf ? [...p.epics, ...this.ohneZeilen(p)] : p.zwei).map(z => this.lkZeile(t, p, z, sp, z.nr ? klick(z) : null, true));
    if (!p.epics.length) zeilen.push(platz("Kein Epic offen"));
    while (!auf && zeilen.length < 2) zeilen.push(platz(""));
    const mehr = auf || p.weitere > 0;
    const fuss = h_flex().id(`lw-rw-${p.name}`).flex_none().h(28).px(12).items_center().border_t(1).border_color(t.border).text_size(11.5)
      .text_color(mehr ? t.accent : t.dim).when(mehr, el => el.cursor_pointer().hover(s => s.opacity(0.75)).on_click(klapp)).child(auf ? "weniger zeigen" : p.fussText);
    const kopf = h_flex().flex_none().h(ZEILE).px(12).gap(10).items_center().bg(t.surface).border_b(1).border_color(t.border)
      .child(div().flex_none().text_size(16).font_semibold().text_color(t.foreground).child(p.name))
      .child(div().flex_1().min_w(0).truncate().text_size(11.5).text_color(p.zustand === "steht" ? t.working : t.muted)
        .child(p.epics.length ? p.ruhText ?? p.zustandText : p.ruhText ? "ruht" : p.zustandText))
      .child(this.stern(t, p)).when(i < 9, el => el.child(this.kappe(t, String(i + 1))));
    return v_flex().id(`lw-r-${p.name}`).flex_none().w_full().mb(12).border(1).border_color(t.border).rounded(12).overflow_hidden().cursor_pointer()
      .hover(s => s.border_color(t.accent)).on_click((_e, cx) => this.aufschlagen(p, cx)).child(kopf).children(zeilen).child(fuss);
  },

  // Stern (#1373): ★ Favorit, ☆ nicht; setzt oder löst den Favoriten (gruppe()-Schlüssel in `openspec.leitstand`), öffnet nichts.
  stern(t, p) {
    const k = gruppe(p), alt = Array.isArray(stand().favoriten) ? stand().favoriten : [], an = alt.includes(k);
    return div().id(`lw-stern-${p.name}`).flex_none().text_size(15).text_color(an ? t.accent : t.dim).cursor_pointer().hover(s => s.opacity(0.75))
      .on_click((_e, cx) => { cx.stop_propagation(); merke({ favoriten: an ? alt.filter(x => x !== k) : [...alt, k] }); this.h.focus(); cx.notify(); }).child(an ? "★" : "☆");
  },

  // Zeile „N weitere Projekte“ (#1373) unter den Favoriten; Klick zeigt die übrigen als Einzeilen (nur für diese Sitzung), „weniger zeigen“ verbirgt sie.
  lkWeitere(t, sicht) {
    if (!sicht.zeile) return [];
    const key = "projekte:weitere", auf = Boolean(this.epicsAuf[key]), klapp = (_e, cx) => { cx.stop_propagation(); this.epicsAuf[key] = !auf; this.h.focus(); cx.notify(); };
    const zeile = h_flex().id("lw-weitere").flex_none().w_full().h(36).px(12).gap(10).items_center().mb(auf ? 4 : 12).border(1).border_dashed().border_color(t.border)
      .rounded(12).cursor_pointer().hover(s => s.border_color(t.accent)).on_click(klapp)
      .child(div().flex_none().text_size(13).font_semibold().text_color(t.foreground).child(sicht.zeile.text))
      .child(div().flex_1().min_w(0).truncate().text_size(11.5).text_color(t.muted).when(Boolean(sicht.zeile.hinweis), el => el.child(sicht.zeile.hinweis)))
      .when(auf, el => el.child(div().flex_none().text_size(11.5).text_color(t.accent).child("weniger zeigen")));
    const einzeile = (e, p) => h_flex().id(`lw-e-${p.name}`).flex_none().w_full().h(32).px(12).gap(10).items_center().rounded(8).cursor_pointer()
      .hover(s => s.bg(t.hover)).on_click((_e, cx) => this.aufschlagen(p, cx)).child(this.stern(t, p))
      .child(div().flex_none().text_size(13).text_color(t.foreground).child(e.name))
      .child(div().flex_1().min_w(0).truncate().text_size(11.5).text_color(t.muted).child(e.text));
    return [zeile, ...sicht.einzeilen.map((e, i) => einzeile(e, sicht.uebrige[i]))];
  },

  // Stufe 1: alle Projekte.
  landkarte(t, bild) {
    const sp = this.lkSpalten(), { liste, filter } = auswahl(bild.projekte, this.filter); // nur noch der Rechner-Filter aus der Auslastung (#1262)
    const rechner = filter?.slice("rechner:".length).split("|")[0], weg = bild.projekte.length - liste.length; // wirksame Auswahl sichtbar machen (#1388)
    const alle = (_e, cx) => { this.filter = null; this.h.focus(); cx.notify(); }, sicht = favoritenSicht(liste, stand().favoriten, Boolean(this.epicsAuf["projekte:weitere"]));
    const hinweis = () => h_flex().flex_none().mx(12).mb(8).px(10).py(5).gap(12).items_center().rounded(8).bg(`${t.working}22`).text_size(12.5).text_color(t.foreground)
      .child(div().flex_1().min_w(0).truncate().child(`Nur Sitzungen auf ${rechner}. ${weg === 0 ? "Kein Projekt" : weg === 1 ? "1 Projekt" : `${weg} Projekte`} ausgeblendet.`))
      .child(this.knopf(t, "lw-alle-rechner", "← Alle Projekte · esc", alle, "leer"));
    return v_flex().flex_1().min_w(0).h_full().px(18).pt(12)
      .children(this.themenBloecke(t)) // offene Themen der Leitstände über den Projekten (#1380)
      .when(Boolean(rechner), el => el.child(hinweis()))
      .child(this.lkTitel(t, div().text_size(12).text_color(t.muted).child("Übersicht"), rechner ? `Projekte auf ${rechner}` : "Alle Projekte", landkartenKopf({ ...bild, projekte: liste })))
      .when(this.ghFehler, el => el.child(div().px(12).pb(6).text_size(12).text_color(t.blocked).child("GitHub ist gerade nicht erreichbar, Fortschritt und „Heute fertig“ können veraltet sein.")))
      .child(this.spaltenKopf(t, "Projekt und Epics / Fortschritt / Sitzungen", sp.b))
      .child(v_flex().id("lw-zeilen").flex_1().min_h(180).overflow_y_scrollbar().children(sicht.bloecke.map((p, i) => this.lkProjekt(t, p, i, sp))).children(this.lkWeitere(t, sicht))
        .when(!liste.length, el => el.child(div().p(12).text_size(13).text_color(t.dim).child("Kein Projekt passt dazu."))))
      .child(this.zoomFuss(t, "Klick auf ein Projekt zeigt alle seine Epics")).children(this.auslastungUnten(t, bild));
  },

  // Stufe 2: ein Projekt, Epics mit Arbeit oben, danach die ruhenden (Unter-Epics bleiben bei ihrem Epic).
  projektKarte(t, bild, p) {
    const sp = this.lkSpalten(), gruppen = this.epicGruppen(p), an = g => [g.z, ...g.unter].some(arbeit);
    const reihe = l => l.flatMap(g => [g.z, ...g.unter]).map(e => this.lkZeile(t, p, e, sp, (_e, cx) => { cx.stop_propagation(); this.zoom = zoomAuf(p, e); this.h.focus(); cx.notify(); }));
    return v_flex().flex_1().min_w(0).h_full().px(18).pt(8)
      .child(this.lkTitel(t, this.brotkrume(t, p, null), p.name, landkartenKopf(bild, p.name)))
      .child(this.spaltenKopf(t, "Epic / Fortschritt / Sitzungen", sp.b))
      .child(v_flex().id("lw-zoom2").flex_1().min_h(0).overflow_y_scrollbar()
        .children(reihe(gruppen.filter(an))).children(this.ohneZeilen(p).map(z => this.lkZeile(t, p, z, sp, null)))
        .when(gruppen.some(g => !an(g)), el => el.child(div().flex_none().px(12).pt(12).pb(4).text_size(11.5).font_semibold().text_color(t.dim).child("Ruhen · kein Issue in Arbeit")))
        .children(reihe(gruppen.filter(g => !an(g)))))
      .child(this.zoomFuss(t, "Klick auf ein Epic zeigt seine Issues"));
  },

  // Rechts „Jetzt gerade“, immer da; bei einer Auswahl nur deren Ausschnitt, der Rest zählt als „Anderswo“.
  jetzt(t, bild, p, breite, stapelt) {
    const schluessel = JSON.stringify([this.projekt, this.zoom]), alle = !p || this.jetztAlle === schluessel, jetzt = Date.now();
    const e = p && this.zoom ? p.epics.find(z => z.nr === this.zoom.epic) : null;
    const j = jetztGerade(bild, alle ? {} : { projekt: p.name, epic: e?.nr });
    const wo = new Map();
    for (const q of bild.projekte) {
      for (const z of q.epics) for (const x of [...z.wartet, ...z.laeuft]) wo.set(x, [q.name, z.titel]);
      for (const x of [...q.ohneEpic.wartet, ...q.ohneEpic.laeuft]) wo.set(x, [q.name, "Ohne Epic"]);
      for (const h of q.heute) wo.set(h, [q.name]);
    }
    const woher = (x, [pn, et] = wo.get(x) ?? [x.projekt, x.epic]) => (alle ? [pn, et] : e ? [et !== e.titel && et] : [et]);
    const klein = s => div().text_size(11).text_color(t.muted).child(s), satz = s => div().text_size(12.5).text_color(t.foreground).child(s);
    const frage = (x, i) => h_flex().w_full().px(10).py(8).gap(8).items_center().rounded(10).bg(`${x.steht ? t.working : t.blocked}22`)
      .child(v_flex().flex_1().min_w(0).child(div().max_h(32).overflow_hidden().text_size(12.5).line_height("16px").font_semibold().text_color(t.foreground).child(x.frage))
        .child(klein(meta(woher(x), x.ticket && `#${x.ticket}`, x.seit != null && `wartet ${minuten(x.seit, jetzt)}`))))
      .child(v_flex().flex_none().gap(4).items_end()
        .child(this.knopf(t, `lw-jf-${i}-${x.sitzung?.address}`, "Antworten", (_e, cx) => this.zurFrage(x, cx), "voll"))
        .when(Boolean(x.sitzung), el => el.child(this.knopf(t, `lw-js-${i}-${x.sitzung.address}`, "Sitzung öffnen ›", () => oeffnen(x.sitzung), "leer"))));
    const lauf = (s, i) => h_flex().w_full().gap(8).items_start().child(this.laeuft(t))
      .child(v_flex().flex_1().min_w(0).child(satz(sitzungSatz(s))).child(klein(meta(woher(s), s.ticket && `#${s.ticket}`, s.since != null && `seit ${minuten(s.since, jetzt)}`, s.rechner))))
      .child(this.knopf(t, `lw-jo-${i}-${s.address}`, "öffnen ›", () => oeffnen(s), "leer"));
    const punkt = (farbe, voll) => div().flex_none().size(8).mt(5).rounded_full().when(voll, el => el.bg(farbe)).when(!voll, el => el.border(1.5).border_color(farbe));
    const eintrag = (farbe, voll, text, unten) => h_flex().w_full().gap(8).items_start().child(punkt(farbe, voll)).child(v_flex().flex_1().min_w(0).child(satz(text)).child(klein(unten)));
    const abschnitt = (id, titel, n, kinder, leer, zu) => {
      const key = `jetzt:${id}`, offen = this.epicsAuf[key] ?? !zu;
      const klapp = (_e, cx) => { cx.stop_propagation(); this.epicsAuf[key] = !offen; this.h.focus(); cx.notify(); };
      return v_flex().w_full().gap(8).child(h_flex().id(`lw-ja-${id}`).gap(6).items_center().cursor_pointer().on_click(klapp)
        .child(div().flex_none().w(10).text_size(9).text_color(t.dim).child(offen ? "▼" : "▶"))
        .child(div().text_size(13).font_semibold().text_color(t.foreground).child(titel)).child(div().text_size(12).text_color(t.muted).child(String(n))))
        .when(offen, el => el.children(n ? kinder : leer ? [div().text_size(12.5).text_color(t.muted).child(leer)] : []));
    };
    const a = j.anderswo, anders = !alle && a.fragen + a.sitzungen > 0;
    return v_flex().id("lw-jetzt").flex_none().bg(t.surface).border_color(t.border)
      .when(!stapelt, el => el.w(breite).h_full().border_l(1)).when(stapelt, el => el.w_full().max_h(300).border_t(1))
      .child(v_flex().id("lw-jetzt-liste").flex_1().min_h(0).overflow_y_scrollbar().px(18).pt(16).pb(12).gap(16)
        .child(h_flex().gap(8).items_end().child(div().flex_none().text_size(17).font_semibold().text_color(t.foreground).child("Jetzt gerade"))
          .child(div().min_w(0).truncate().text_size(12).text_color(t.muted).child(alle ? "in allen Projekten" : e ? `in ${p.name} › ${e.titel}` : `in ${p.name}`)))
        .child(abschnitt("braucht", "Braucht dich", j.braucht.length, j.braucht.map(frage), j.leer.braucht, false))
        .child(abschnitt("laeuft", "Läuft gerade", j.laeuft.length, j.laeuft.map(lauf), j.leer.laeuft, stapelt))
        .child(abschnitt("naechstes", "Als Nächstes", j.naechstes.length,
          j.naechstes.map(n => eintrag(t.dim, false, n.titel, meta(alle ? [n.projekt, n.epic] : e ? [] : [n.epic], `#${n.nr}`))), "", stapelt))
        .child(abschnitt("heute", "Heute fertig", j.heute.length, j.heute.map(h => eintrag(t.ansi2, true, h.titel, meta(alle && woher(h)[0], `#${h.nr}`))), "", true)))
      .when(anders, el => el.child(h_flex().flex_none().px(18).py(6).gap(8).items_center().border_t(1).border_color(t.border).text_size(12).text_color(t.muted)
        .child(div().flex_1().min_w(0).truncate().child(`Anderswo: ${a.fragen === 1 ? "1 Frage" : `${a.fragen} Fragen`}, ${arbeiten(a.sitzungen)}`))
        .child(this.knopf(t, "lw-alle-zeigen", "alle zeigen ›", (_e, cx) => { this.jetztAlle = schluessel; this.h.focus(); cx.notify(); }, "leer"))))
      .when(j.rechner.length > 0, el => el.child(h_flex().flex_none().flex_wrap().px(18).py(6).gap(10).items_center().border_t(1).border_color(t.border).text_size(11.5).text_color(t.muted)
        .child("Es arbeiten:").children(j.rechner.map(r => h_flex().gap(5).items_center().child(this.rechner(t, r.name)).child(`${r.name} ${r.n}`)))));
  },
});
