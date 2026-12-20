// Leitstand (#1229): Entscheidungen, Cockpit, die klassische Ansicht (#1261) oder der Backlog (#1265). Diese Datei zeichnet Kopf, Bühne und Leiste (props.teil).
// Antworten gehen nur auf Klick oder Taste des PO hinaus, und erst nach Ablauf der Frist für „Rückgängig“.
// Die Leiste unten ist das eine Eingabefeld für den Leitstand (#1257); es sendet sofort auf Enter.
import { View, div, svg, image } from "gpui-kit";
import { h_flex, v_flex, InputState, Input, TextView } from "gpui-base";
import { agents, terminals, panes, machines, focused, hc, exec, run, theme, settings, window as fenster, checking, readTextFile, appHome, home,
  props, shared, setShared, nextCommand, openOverlay } from "herdr";
import { sitzungen, cockpit, auswahl, waehlbar, nachVorn, sitzungSatz, sitzungMeta, rechtsKopf, rechtsFuss, epicAnzahl, zoomZurueck, ausGithub, tagesbeginn, uhr, ABFRAGE, epicHilfe, standText } from "./modell.js";
import { stapel, lesauftraege, standVon, zustellen, taste, FRIST, dauer } from "./entscheidungen.js";
import { empfaenger, empfaengerVon, lage, start, senden, doppelt, gehoert, antwortVom, endgueltig, antwortFuer, standVon as nachrichtStand } from "./gespraech.js";
import { ISSUE_ABFRAGE, issueRepos, issueSuche, ergebnis, issueLage, ticketLage, bildVon, ticketProjekt, ticketSichtbar, gewaehlteSitzung } from "./issue.js";
import { repoZwischenspeicher, zielVon, gleicheGruppe, anzeigeSetzen } from "./projekte.js";
import { rolleAus } from "./leitstand.js";
import { ABFRAGE as BACKLOG, restAbfrage, ausGithub as backlogAus, anhaengen, gliedern, auswertung, filtern, alleIssues, VERTEILUNGEN, auswahl as blAuswahl, fortschritt, hinweiseFuer } from "./backlog.js";
import { balken } from "./balken.js";
import { zeilen as auslastungZeilen, merken } from "./auslastung.js";
import { kartenmodell } from "./karte.js";
import { pruefen, antworten as grundlageAntworten } from "./grundlage.js";

const MERKE = "openspec.leitstand", ANSICHTEN = [["entscheidungen", "Entscheidungen", "⌘1"], ["cockpit", "Cockpit", "⌘2"], ["klassisch", "Klassisch", "⌘3"], ["backlog", "Backlog", "⌘4"]];
const ICON = "mods/workspace-chrome/", START_FRIST = 90000, BILDER = "openspec-bilder";
const SPUR = ["Kontext", "Analyse", "Spezifikation", "Freigegeben", "Tests", "Bau", "Gegenprüfung", "Abnahme"]; // Phasenspur (#1317), 8 Segmente
// Gibt die Bildmaße aus, weil die App ein Bild ohne Höhe nicht zeigt. Werte kommen nur als $1 (Pfad bei GitHub), $2 (Dateiname) und $3 (Ordner) hinein.
const BILD_LADEN = 'mkdir -p "$3" && find "$3" -type f -mtime +14 -delete; [ -s "$3/$2" ] || '
  + '{ gh api -H "Accept: application/vnd.github.raw" "$1" > "$3/$2.tmp" && mv "$3/$2.tmp" "$3/$2"; } && sips -g pixelWidth -g pixelHeight "$3/$2"';
const stand = () => {
  const s = { zahl: 0, ...shared(MERKE) };
  return { ...s, ansicht: ANSICHTEN.some(([id]) => id === s.ansicht) ? s.ansicht : "cockpit" }; // „beide“ bis 4.84
};
// GitHub-Ziel je Arbeitskopie aus <Wurzel>/.git/config auf dem Rechner der Sitzung, je Wurzel einmal gelesen (#1264).
let gitStand = 0; // zählt fertige Lesevorgänge, jede Ansicht zeichnet danach neu
const GIT = repoZwischenspeicher(async (pfad, rechner) => {
  try { return await readTextFile(pfad, { on: rechner || null }); } finally { gitStand += 1; }
});
const merke = neu => { if (Object.entries(neu).some(([k, v]) => stand()[k] !== v)) setShared(MERKE, { ...stand(), ...neu }); };
// `ruf` holt die Tastatur zur Bühne; in „Klassisch“ bekommt sie die Sitzung.
const zeigen = (ansicht, pane = focused()?.pane) => {
  const klassisch = ansicht === "klassisch";
  merke({ ansicht, ruf: Date.now() });
  run("layout.select", { stack: "leitstand", child: klassisch ? "arbeit" : "buehne" });
  if (klassisch && pane) run("pane.focus", { pane });
};
const oeffnen = s => (s.pane ? zeigen("klassisch", s.pane) : run("terminal.peek", { terminal: s.address }));

export default class OpenspecCockpit extends View {
  init(_props, cx) {
    Object.assign(this, { teil: props()?.teil ?? "buehne", lesen: {}, unterwegs: new Set(), weg: new Set(), spaeter: {}, vorn: null,
      gesendet: [], meldung: "", anders: null, projekt: null, zoom: null, filter: null, github: null, ghFehler: false, rechnerJson: null, auslastung: null, auslastungLetzter: {}, auslastungZeit: 0,
      breite: 1300, epicsAuf: {}, fokus: null, ruf: null, issues: {}, bilder: {}, hoehe: null,
      rolle: null, zuordnung: {}, schreibt: false, auswahl: false, grund: "", gelesen: null, leseStand: null, leseBis: 0,
      bl: { github: null, fehler: false, um: 0, stand: 0, laedt: false, sichtbar: false, filter: {}, auf: {}, alle: null, wahl: null, projekt: null } });
    this.h = cx.focus_handle();
    const buehne = this.teil === "buehne", leiste = this.teil === "leiste";
    if (buehne) {
      this.feld = InputState.new({ placeholder: "Deine Antwort, Enter sendet" });
      this.feld.on("submit", (_e, cx) => {
        const x = this.stapel().find(e => e.id === this.anders), text = this.feld.value().trim();
        if (x && text) this.antworten(x, { text }, cx);
      });
    }
    if (leiste) {
      this.eingabe = InputState.new({ placeholder: "Frage oder Auftrag, Enter sendet", value: stand().entwurf ?? "" });
      this.eingabe.on("submit", (_e, cx) => this.abschicken(cx));
      this.eingabe.on("focus", (_e, cx) => { this.schreibt = true; merke({ ruf: 0 }); cx.notify(); }); // die Bühne nimmt die Tastatur nicht mehr weg
      this.eingabe.on("blur", (_e, cx) => { this.schreibt = false; cx.notify(); });
      if (stand().nachricht?.phase === "zustellung") { // die App endete mitten im Senden
        merke({ nachricht: null });
        this.grund = "Ob deine letzte Nachricht ankam, ist offen. Sieh vor dem erneuten Senden im Gespräch nach.";
      }
    }
    if (checking()) return;
    cx.spawn(async cx => { for (;;) { this.befehl(await nextCommand()); cx.notify(); } });
    if (this.teil === "kopf") {
      if (!globalThis.openspecLeitstandGestartet) zeigen("cockpit"); // einmal je App-Lauf, nicht nach jedem Neuladen des Mods
      globalThis.openspecLeitstandGestartet = true;
      cx.timer.every(500, cx => { if (this.gemessen && this.ticketSchalten()) cx.notify(); });
      return;
    }
    this.rechnerLaden(cx);
    cx.timer.every(60000, cx => { if (fenster()?.visible) this.rechnerLaden(cx); });
    cx.timer.every(30000, cx => { if (fenster()?.visible) cx.notify(); });
    if (this.teil === "ticket") return this.ticketStarten(cx);
    if (leiste) {
      cx.timer.every(500, () => merke({ entwurf: this.eingabe.value() }));
      cx.timer.every(2000, cx => { this.startPruefen(cx); if (fenster()?.visible) this.antwortLesen(cx); this.gitPruefen(cx); });
      return;
    }
    this.githubLaden(cx);
    cx.timer.every(60000, cx => { if (fenster()?.visible) this.githubLaden(cx); });
    cx.timer.every(500, cx => { this.fokusPruefen(); this.issueLaden(cx); this.backlogPruefen(cx); });
    cx.timer.every(2000, cx => { if (fenster()?.visible) this.bildschirmeLesen(cx); const alle = this.alle(); merke({ zahl: this.stapel(alle).length }); this.namenMerken(this.bild(alle));
      this.gitPruefen(cx); });
  }

  // Jede gezeigte Kopie bekommt jeden Befehl: Der Kopf schaltet um, Bühne und Leiste holen sich nur die Tastatur.
  befehl(name) {
    const ansicht = ANSICHTEN.some(([id]) => id === name);
    if (this.teil === "kopf") { if (ansicht) zeigen(name); return; }
    if (this.teil === "leiste") { if (name === "fragen" || name === "focus") this.eingabe.focus(); return; }
    if (this.teil === "ticket") return; // die Leiste nimmt der Sitzung nie die Tastatur
    if (name === "focus" || (ansicht && name !== "klassisch")) this.h.focus();
  }

  // Wählt der PO anderswo eine Sitzung (Mitteilung, Suche), kommt sie nach vorn statt hinter der Bühne zu bleiben.
  fokusPruefen() {
    const jetzt = focused()?.terminal ?? null;
    if (stand().ansicht !== "klassisch" && nachVorn(this.fokus, jetzt, terminals())) zeigen("klassisch");
    if (jetzt) this.fokus = jetzt;
    const { ruf, ansicht } = stand();
    if (ruf === this.ruf) return;
    this.ruf = ruf;
    if (ruf && ansicht !== "klassisch") this.h.focus();
  }

  rechnerLaden(cx) {
    cx.spawn(async cx => {
      try {
        const d = JSON.parse(await readTextFile(`${appHome()}/mods/openspec-cockpit/installation.json`) ?? "{}").dirigent ?? {};
        const pfad = (d.pfad || ".openspec/dirigent/lagebild.json").replace(/[^/]*$/, "rechner.json");
        this.rechnerJson = await readTextFile(d.rechner ? pfad : `${home()}/${pfad}`, { on: d.rechner ?? null });
        anzeigeSetzen(this.rechnerJson); // Anzeigenamen der Projektgruppen (#1264)
      } catch { /* Projekte dann nur nach Ordner */ }
      try { this.rolle = rolleAus(await readTextFile(`${home()}/.config/herdr-core/leitstand-agent.json`)); } catch { this.rolle = null; }
      try { this.zuordnung = JSON.parse(await readTextFile(`${appHome()}/mods/openspec-leitstand/installation.json`) ?? "{}").maschinen ?? {}; } catch { this.zuordnung = {}; }
      cx.notify();
    });
    this.auslastungMessen(cx);
  }

  // Auslastung der Rechner (#1262) in eigenem Lauf, damit die Messung (bis 45 s) nichts aufhält; nie zwei zugleich.
  auslastungMessen(cx) {
    if (this.messt) return;
    this.messt = true;
    cx.spawn(async cx => {
      try {
        const pfad = JSON.parse(await readTextFile(`${appHome()}/mods/openspec-cockpit/installation.json`) ?? "{}").auslastung;
        const m = pfad ? JSON.parse((await exec("python3", [pfad], { timeout: 45000 })).stdout) : null;
        if (m && typeof m === "object" && m.rechner) {
          Object.assign(this, { auslastung: m, auslastungLetzter: merken(this.auslastungLetzter, m, Date.now()), auslastungZeit: Date.now() });
          cx.notify();
        }
      } catch { /* bei Fehler bleibt der alte Stand, sonst die bisherigen Rechnerzahlen */ } finally { this.messt = false; }
    });
  }

  githubLaden(cx) {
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

  // Issue einer Frage; null, wenn sie zu keinem gehört.
  issueVon(x, nr = x.ticket) {
    const repos = issueRepos(x, this.rechnerJson, this.github?.repos); // Reihenfolge aus der Einstellung, sonst das Repo der Gruppe
    return /^\d+$/.test(nr) ? { repos, nr, key: `${repos.join(",")}#${nr}` } : null;
  }

  // Ticket-Leiste (#1278): echte Repo-Namen einmal, dann nur das Issue der gewählten Sitzung.
  ticketStarten(cx) {
    this.githubLaden(cx);
    cx.timer.every(60000, cx => { if (fenster()?.visible && !this.github) this.githubLaden(cx); });
    cx.timer.every(500, cx => { this.waehlen(cx); this.issueLaden(cx); this.gitPruefen(cx); });
  }

  // Gewählte Sitzung der Ticket-Leiste (#1278); im Eingabefeld bleibt die zuletzt gewählte.
  waehlen(cx) {
    const s = gewaehlteSitzung(focused()?.terminal ?? null, this.gewaehlt, this.alle());
    if ((s?.address ?? null) !== this.gewaehlt) { this.gewaehlt = s?.address ?? null; cx.notify(); }
  }

  // Lädt das Issue der gezeigten Frage, der Backlog-Wahl oder der gewählten Sitzung (#1278), höchstens einmal je Minute, nach einem Fehler nach 15 Sekunden.
  issueLaden(cx) {
    const { ansicht, ticketAn } = stand(), bereit = this.github || this.ghFehler; // erst die echten Repo-Namen
    const fall = this.teil === "ticket" ? ansicht === "klassisch" && ticketAn && bereit && "ticket"
      : ansicht === "backlog" ? "backlog" : ansicht === "entscheidungen" && bereit && "frage";
    if (!fenster()?.visible || !fall) return;
    const x = fall === "ticket" ? gewaehlteSitzung(focused()?.terminal ?? null, this.gewaehlt, this.alle()) : fall === "frage" && this.stapel()[0];
    if (fall === "frage" && x?.tickets?.length > 1) x.tickets.slice(1).forEach(nr => this.issueHolen(this.issueVon(x, nr), cx)); // weitere genannte Tickets (#1300)
    this.issueHolen(fall === "backlog" ? this.blIssue() : x && this.issueVon(x), cx);
    if (fall === "frage" && x?.label) this.grundlageLaden(x, cx);
  }

  // Grundlage der gezeigten Frage (#1297): Datei vom Rechner der Sitzung, je Frage gemerkt; unvollständige nach 15 s erneut.
  grundlageLaden(x, cx) {
    const g = (this.grundlagen ??= {}), c = g[x.id], fertig = c?.daten && !pruefen(c.daten).length;
    if (x.grundlagePfad && (!c || (!c.laedt && !fertig && Date.now() - c.um > 15000))) {
      g[x.id] = { ...c, laedt: true };
      const a = x.sitzung.address, schnitt = a.lastIndexOf("/");
      cx.spawn(async cx => {
        let roh = null, erreichbar = true, daten = null;
        try { roh = await readTextFile(x.grundlagePfad, { on: schnitt > 0 ? a.slice(0, schnitt) : null }); } catch { erreichbar = schnitt <= 0; }
        try { daten = JSON.parse(roh ?? "null"); } catch { daten = null; }
        g[x.id] = { daten, erreichbar, um: Date.now() };
        cx.notify();
      });
    }
    for (const b of g[x.id]?.daten?.bilder ?? []) { const r = bildVon(b?.url); if (r) this.bildLaden(r, cx); } // Vorschaubilder (#1343)
    for (const t of g[x.id]?.daten?.tickets ?? []) this.issueHolen(this.issueVon({ repo: t.repo }, String(t.nr)), cx);
  }

  // Kartenmodell nur für abgelegte Entscheidungen; ohne Grundlage-Label wie fehlend (AC-7).
  kartenModell(x) {
    const g = this.grundlagen?.[x.id];
    if (!x.label || (x.grundlagePfad && !g?.um)) return null; // noch nicht gelesen
    const zusammenfassungen = Object.fromEntries((g?.daten?.tickets ?? []).map(t => [`${t.repo}#${t.nr}`, this.issues[this.issueVon({ repo: t.repo }, String(t.nr))?.key]?.issue]));
    return kartenmodell({ grundlage: g?.daten ?? null, zusammenfassungen, rechner: x.sitzung.rechner, erreichbar: g?.erreichbar ?? true, gesucht: Boolean(x.grundlagePfad) });
  }

  grundlageAnfordern(x, fehlend, cx) {
    const text = `Zu deiner Frage „${x.frage}“ fehlt die Grundlage: ${fehlend.join(", ")}. Lege sie mit scripts/entscheidung.py ablegen ab.`;
    cx.spawn(async cx => {
      let ok = false;
      try { ok = (await hc(["send", "--json", x.sitzung.address, text])).code === 0; } catch { ok = false; }
      this.meldung = ok ? "Grundlage angefordert." : "Anforderung nicht angekommen.";
      cx.notify();
    });
  }

  issueHolen(i, cx) {
    if (!i) return;
    const e = this.issues[i.key] ??= { um: 0 };
    if (e.laedt || Date.now() - e.um < (e.art === "getrennt" ? 15000 : 60000)) return;
    e.laedt = true;
    cx.spawn(async cx => {
      const neu = await issueSuche(i.repos, async (besitzer, repo) => {
        try { return ergebnis(await exec("gh", ["api", "graphql", "-f", `query=${ISSUE_ABFRAGE}`, "-f", `owner=${besitzer}`, "-f", `repo=${repo}`, "-F", `nr=${i.nr}`], { timeout: 20000 })); } catch { return ergebnis(null); }
      }), um = Date.now();
      Object.assign(e, { art: neu.art, um, laedt: false }, neu.art === "getrennt" ? {} : { issue: neu.issue ?? null, repo: neu.repo, geladen: um });
      for (const b of this.teil === "ticket" ? [] : neu.issue?.bilder ?? []) this.bildLaden(b, cx); // keine Entwurfsbilder in der Ticket-Leiste
      cx.notify();
    });
  }

  // Backlog (#1265): beim Einschalten der Ansicht und alle 5 Minuten, solange sie zu sehen ist; der letzte Stand bleibt stehen.
  backlogPruefen(cx) {
    const an = stand().ansicht === "backlog" && Boolean(fenster()?.visible), b = this.bl;
    if (an && !b.laedt && (!b.sichtbar || Date.now() - b.um > 300000)) this.backlogLaden(cx);
    b.sichtbar = an;
  }

  backlogLaden(cx, rest = null) {
    const b = this.bl;
    b.laedt = true;
    cx.spawn(async cx => {
      let r = null;
      try { r = await exec("gh", ["api", "graphql", "-f", `query=${rest ? restAbfrage(rest.repo, rest.weiter) : BACKLOG}`], { timeout: 30000 }); } catch { r = null; }
      const neu = r?.code === 0 ? (rest ? anhaengen(b.github, r.stdout) : backlogAus(r.stdout)) : null;
      Object.assign(b, { laedt: false, fehler: !neu }, rest ? {} : { um: Date.now() }, neu ? { github: neu, stand: Date.now() } : {});
      cx.notify();
    });
  }

  blIssue() { const w = this.bl.wahl; return w ? { repos: [`henemm/${w.repo}`], nr: w.nr, key: `henemm/${w.repo}#${w.nr}` } : null; }

  bildLaden({ datei, pfad }, cx) {
    if (this.bilder[datei] && this.bilder[datei] !== "fehlt") return;
    this.bilder[datei] = "laedt";
    cx.spawn(async cx => {
      let mass = null;
      try { mass = (await exec("sh", ["-c", BILD_LADEN, "sh", pfad, datei, `${appHome()}/${BILDER}`], { timeout: 30000 })).stdout.match(/pixelWidth: (\d+)\s+pixelHeight: (\d+)/); } catch { mass = null; }
      this.bilder[datei] = mass ? mass[2] / mass[1] : "fehlt"; // Höhe je Breite
      if (mass) (this.masse ??= {})[datei] = { breite: Number(mass[1]), hoehe: Number(mass[2]) };
      cx.notify();
    });
  }

  alle() { return sitzungen(agents(), terminals(), panes(), this.rechnerJson, home(), GIT.repo); }
  stapel(alle = this.alle()) {
    return stapel(alle, this.lesen, { jetzt: Date.now(), weg: this.weg, spaeter: this.spaeter, vorn: this.vorn }).map(x => { // Antworten aus der Grundlage (#1297)
      const g = this.grundlagen?.[x.id]?.daten;
      return x.label && g && !pruefen(g).length ? { ...x, antworten: grundlageAntworten(g) } : x;
    });
  }
  bild(alle = this.alle()) { return cockpit(alle, this.stapel(alle), this.github, stand().namen ?? {}); }
  gitPruefen(cx) { if (this.gitGesehen !== gitStand) { this.gitGesehen = gitStand; cx.notify(); } }
  // Zuletzt gesehener Ordnername je Repo, damit die Zeile nach dem Ende der Sitzungen ihren Namen behält (#1264).
  namenMerken(bild) {
    const namen = { ...(stand().namen ?? {}), ...bild.namen };
    if (JSON.stringify(namen) !== JSON.stringify(stand().namen ?? {})) merke({ namen });
  }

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
    const vorher = stand().nachricht ?? null, s = e.sitzung, ziel = { ...zielVon(e), adresse: e.adresse };
    const n = { text, projekt: e.projekt, repo: e.repo ?? null, adresse: e.adresse, um: Date.now(), turn: s?.terminal.turn ?? 0, arbeitete: s?.status === "working",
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
    const ziel = zielVon(n), e = empfaengerVon(empfaenger(this.alle(), this.rechnerJson, machines(), this.zuordnung), ziel, machines());
    if (e.sitzung) {
      merke({ nachricht: { ...n, phase: "da", adresse: e.adresse }, ...(gleicheGruppe(stand().ziel, ziel) ? { ziel: { ...ziel, adresse: e.adresse } } : {}) });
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
      const vorher = antwortFuer(n, this.gelesen, stand().antwort), alt = vorher.antwort || vorher.gelesen ? vorher : null, g = gehoert(n, s) ? antwortVom(text, n.text) : { gelesen: false, antwort: "" };
      this.gelesen = { um: n.um, gelesen: g.gelesen || Boolean(alt?.gelesen), antwort: g.antwort || (s.status === "working" && alt?.antwort) || "" };
      if (endgueltig(n, s, { antwort: this.gelesen.antwort })) merke({ antwort: { um: n.um, text: this.gelesen.antwort } });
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
    const m = e.modifiers ?? {}, { ansicht } = stand(), druck = e.key;
    if (e.is_held || m.platform || m.control || m.alt) return;
    if (druck === "escape" && ansicht === "backlog" && (this.bl.wahl || this.bl.projekt)) { Object.assign(this.bl, { wahl: null, projekt: null }); this.h.focus(); cx.notify(); return; }
    if (druck === "escape" && ansicht === "cockpit" && this.projekt && !this.anders) { this.zurueck(cx); return; } // Escape: eine Zoomstufe zurück (#1317)
    if (druck === "escape") { Object.assign(this,{ projekt: null, zoom: null, anders: null, filter: null }); this.bl.filter = {}; this.h.focus(); cx.notify(); return; }
    if (this.anders) return;
    if (ansicht !== "entscheidungen") {
      const p = ansicht === "cockpit" && /^[1-9]$/.test(druck) && auswahl(this.bild().projekte, this.filter).liste[Number(druck) - 1];
      if (p) this.aufschlagen(p, cx);
      return;
    }
    const x = this.stapel()[0], t = taste(druck, x);
    if (t?.wahl) this.antworten(x, t.wahl, cx); else if (t) this.tun(t.tun, x, cx);
  }

  // Klick, Ziffer und Merker treffen dieselbe Gruppe wie Filter und Eingabefeld (#1264).
  aufschlagen(p, cx) {
    const ziel = zielVon(p), offen = gleicheGruppe(this.projekt, ziel);
    if (!offen) merke({ ziel });
    Object.assign(this, { projekt: offen ? null : ziel, zoom: null }); this.h.focus(); cx.notify();
  }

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

  still(t, s) { return div().text_size(12.5).text_color(t.muted).child(s); }
  abschnitt(t, titel, ...kinder) { return v_flex().w_full().gap(6).child(this.label(t, titel)).children(kinder); }
  mdText(t, id, s) {
    return div().w_full().text_size(13).text_color(t.foreground).child(TextView.markdown(`lw-${id}`, s.replace(/\n(?!\n)/g, "  \n")).raw_html(false).selectable(true));
  }

  // Bausteine eines Issues für „Entscheidungen“, Backlog und die Ticket-Leiste (#1278): Nummer, Projekt, Titel; Epic; letzter Stand.
  issueKopf(t, i, e, auf = "Ganzes Issue öffnen") {
    const d = e.issue, oeffne = (_e, cx) => cx.open_url(d.url);
    return v_flex().w_full().gap(8).items_start().child(this.still(t, `Issue #${d.nr} · ${e.repo ?? i.repos[0]}`))
      .child(div().id("lw-i-titel").w_full().text_size(16).line_height("21px").font_semibold().text_color(t.foreground).cursor_pointer().hover(s => s.opacity(0.75)).on_click(oeffne).child(d.titel))
      .child(this.knopf(t, "lw-i-auf", auf, oeffne));
  }
  epicBlock(t, d) {
    return this.abschnitt(t, "Epic", ...(d.epic ? [div().text_size(13).text_color(t.foreground).child(`#${d.epic.nr} ${d.epic.titel} · ${d.epic.fertig} von ${d.epic.gesamt} fertig`),
      this.strecke(t, { strecke: [{ zustand: "fertig", n: d.epic.fertig }, { zustand: "offen", n: d.epic.gesamt - d.epic.fertig }].filter(g => g.n > 0) })]
      : [this.still(t, "Gehört zu keinem Epic.")]));
  }
  standBlock(t, i, d) {
    const tag = ms => { const z = new Date(ms); return `${z.getDate()}.${z.getMonth() + 1}., ${uhr(ms)}`; };
    return this.abschnitt(t, d.stand ? `Letzter Stand · ${tag(d.stand.um)}` : "Letzter Stand", d.stand ? this.mdText(t, `stand-${i.key}`, d.stand.text) : this.still(t, "Noch kein Kommentar."));
  }

  strecke(t, v) {
    return h_flex().mt(7).gap(3).w_full().children(v.strecke.map(g => div().h(7).rounded(3).flex_basis(0).flex_grow(g.n)
      .when(g.zustand === "steht", el => el.border(1.5).border_dashed().border_color(t.working))
      .when(g.zustand !== "steht", el => el.bg(this.farbe(t, g.zustand)))));
  }

  // --- Entscheidungen --------------------------------------------------------------------------------
  antwort(t, x, a) {
    const emp = a.empfohlen, fg = emp ? t.solid_foreground : t.foreground;
    return h_flex().id(`lw-a-${a.n}`).w_full().min_h(54).px(14).py(8).gap(12).items_center().rounded(11).cursor_pointer()
      .border(1).border_color(emp ? t.solid : t.border).bg(emp ? t.solid : t.raised).hover(s => s.opacity(0.85))
      .on_click((_e, cx) => this.antworten(x, { antwort: a }, cx))
      .child(v_flex().flex_1().min_w(0).child(div().text_size(14.5).font_semibold().text_color(fg).child(a.text))
        .when(Boolean(a.beschreibung) || emp, el => el.child(div().text_size(12).text_color(fg).opacity(0.65)
          .child([emp && "Empfehlung", a.beschreibung].filter(Boolean).join(": ")))))
      .child(this.kappe(t, emp ? "⏎" : String(a.n), emp ? t.solid_foreground : t.dim));
  }

  // Entscheidungskarte (#1297): Abschnitte und Bilder der Grundlage, sonst der Kasten oder der Hinweis auf den Rechner.
  grundlageTeile(t, x, k, kasten) {
    if (k.art === "unerreichbar") return [this.still(t, k.unerreichbar)];
    if (k.art === "fehlt") return !kasten ? [] : [v_flex().w_full().gap(6).p(14).rounded(11).border(1).border_color(t.blocked)
      .child(div().text_size(14).font_semibold().text_color(t.foreground).child(k.kasten.text))
      .children(k.kasten.fehlend.map(f => this.still(t, `• ${f}`)))
      .child(h_flex().gap(8).mt(4)
        .child(this.knopf(t, "lw-g-anfordern", "Grundlage anfordern", (_e, cx) => this.grundlageAnfordern(x, k.kasten.fehlend, cx), "voll"))
        .child(this.knopf(t, "lw-g-trotzdem", "Trotzdem antworten", (_e, cx) => { this.trotzdem[x.id] = true; cx.notify(); })))];
    return [...k.abschnitte.map((a, n) => this.abschnitt(t, a.titel, this.mdText(t, `g-${n}-${x.label}`, a.text))),
      ...(k.bilder.length ? [h_flex().w_full().gap(8).items_start().children(k.bilder.map((b, n) => this.kartenBild(t, b, n, k.bilder.length)))] : [])];
  }

  // Ein Bild der Entscheidungskarte (#1343): Vorschau mit Titel, Klick öffnet es groß (Dialog aus #1311); ohne ladbares Bild die Titelkachel.
  kartenBild(t, b, n, anzahl) {
    const r = bildVon(b.url), v = r && this.bilder[r.datei], m = r && this.masse?.[r.datei];
    const gross = (_e, cx) => (m ? openOverlay({ mod: "openspec-bild", kind: "dialog", width: 0.9, height: 0.9, props: { pfad: `${BILDER}/${r.datei}`, ...m } })
      : /^https?:\/\//i.test(b.url) && cx.open_url(b.url));
    const kachel = div().id(`lw-g-bild-${n}`).flex_1().min_w(0).rounded(8).border(1).border_color(t.border).overflow_hidden().cursor_pointer().hover(s => s.bg(t.hover)).on_click(gross);
    if (!(v > 0)) return kachel.px(10).py(8).text_size(12.5).text_color(t.foreground).truncate().child(b.titel);
    const breite = Math.max(120, Math.floor(560 / anzahl) - 4);
    return kachel.child(v_flex().gap(4).child(image(`${BILDER}/${r.datei}`).w(breite).h(breite * v))
      .child(div().px(10).pb(6).text_size(12.5).text_color(t.foreground).truncate().child(b.titel)));
  }

  // Rechte Spalte „Betroffene Tickets“ der Entscheidungskarte (#1297).
  betroffene(t, x) {
    const k = x && this.kartenModell(x);
    if (!k || k.art === "unerreichbar") return [];
    return [this.abschnitt(t, "Betroffene Tickets", ...(k.tickets.length ? k.tickets.map((tk, n) => v_flex().w_full().gap(4).child(this.still(t, tk.kopf))
      .when(Boolean(tk.titel), el => el.child(div().text_size(13.5).font_semibold().text_color(t.foreground).child(tk.titel)))
      .child(div().text_size(13).text_color(tk.ziel ? t.foreground : t.muted).child(tk.ziel ?? tk.text))
      .when(Boolean(tk.url), el => el.child(this.knopf(t, `lw-g-t-${n}`, tk.oeffnen, (_e, cx) => /^https?:\/\//i.test(tk.url) && cx.open_url(tk.url), "leer")))) : [this.still(t, k.ticketsLeer)]))];
  }

  karte(t, x) {
    const ohne = !x.antworten.length, k = this.kartenModell(x), kasten = k?.art === "fehlt" && !(this.trotzdem ??= {})[x.id];
    return v_flex().w_full().gap(12)
      .child(h_flex().gap(6).text_size(12).text_color(t.muted)
        .child(div().flex_none().font_semibold().text_color(x.steht ? t.working : t.blocked).child(x.art))
        .child(div().flex_1().min_w(0).truncate().child(["", x.projekt, x.ticket && `#${x.ticket}`, x.dauer].filter((s, i) => !i || s).join(" · ")))
        .child(div().flex_none().child(x.sitzung.rechner)))
      .child(div().text_size(25).line_height("31px").font_semibold().text_color(t.foreground).child(x.frage))
      .when(x.sitzung.titel !== x.frage, el => el.child(div().text_size(13).text_color(t.muted).child(`Sitzung „${x.sitzung.titel}“ wartet auf deine Antwort.`)))
      .children(k ? this.grundlageTeile(t, x, k, kasten) : [])
      .child(v_flex().mt(4).gap(7).children(x.antworten.map(a => this.antwort(t, x, a))))
      .when(x.dialog && ohne, el => el.child(div().text_size(12.5).text_color(t.muted).child("Diese Frage beantwortest du direkt in der Sitzung.")))
      .when(this.anders === x.id, el => el.child(Input.new(this.feld).w_full().h(36).px(12).rounded(9).border(1).border_color(t.accent)
        .text_size(13).text_color(t.foreground)))
      .child(h_flex().gap(8).mt(2)
        .when(!x.dialog && !kasten, el => el.child(this.knopf(t, "lw-anders", ohne ? "Antworten …" : "Anders …", (_e, cx) => this.tun("anders", x, cx), ohne ? "voll" : "")))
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
    const laufend = bild.projekte.flatMap(p => p.laeuft);
    const links = v_flex().id("lw-links").w(210).h_full().flex_none().p(14).gap(20).border_r(1).border_color(t.border).overflow_y_scrollbar()
      .child(block("Projekte", bild.projekte.map(p => zeile(`lw-p-${p.name}`, () => { this.projekt = zielVon(p); this.zoom = null; merke({ ziel: this.projekt }); zeigen("cockpit"); })
        .child(div().flex_none().size(8).mx(2).rounded_full().bg({ wartet: t.blocked, steht: t.working, laeuft: t.working }[p.zustand] ?? t.muted))
        .child(div().flex_1().min_w(0).truncate().font_semibold().child(p.name))
        .child(div().flex_none().text_size(11).text_color(t.dim).child(epicAnzahl(p) === 1 ? "1 Epic" : `${epicAnzahl(p)} Epics`)))))
      .child(block("Läuft von selbst", laufend.map(s => zeile(`lw-l-${s.address}`, () => oeffnen(s)).child(this.laeuft(t))
        .child(div().flex_1().min_w(0).truncate().child([s.ticket && `#${s.ticket}`, s.titel].filter(Boolean).join(" "))))));
    const mitte = v_flex().id("lw-mitte").flex_1().min_w(0).h_full().px(28).pt(26).pb(80).items_center().overflow_y_scrollbar()
      .child(v_flex().w_full().max_w(780).gap(18)
        .child(h_flex().gap(12).items_center().child(div().flex_none().text_size(22).font_semibold().text_color(t.foreground).child("Deine Entscheidungen"))
          .child(div().flex_1().text_size(13).text_color(t.muted).child(liste.length ? `noch ${liste.length}` : ""))
          .child(div().min_w(0).truncate().text_size(11.5).text_color(t.dim).child("⏎ Empfehlung · Ziffer andere · ⌫ rückgängig")))
        .child(v_flex().w_full().p(28).rounded(18).border(1).border_color(t.border).bg(t.surface).shadow_lg()
          .child(liste.length ? this.karte(t, liste[0]) : this.leer(t)))
        .when(liste.length > 1, el => el.child(this.danach(t, liste.slice(1)))));
    return h_flex().size_full().items_start().when(this.breite >= 1150, el => el.child(links)).child(mitte)
      .child(this.kontext(t, liste[0], Math.max(300, Math.min(420, this.breite * 0.28))));
  }

  // Das Issue zur gezeigten Frage, damit der PO nicht im Browser nachsehen muss.
  kontext(t, x, breite, i = x && this.issueVon(x), wort = {}) {
    const e = (i && this.issues[i.key]) ?? {}, d = e.issue, innen = breite - 33;
    const leise = s => this.still(t, s), block = (titel, ...kinder) => this.abschnitt(t, titel, ...kinder), md = (id, s) => this.mdText(t, `${id}-${i.key}`, s);
    const lage = !x ? wort.leer ?? "Sobald eine Frage auf dich wartet, steht hier, worum es geht." : !i ? "Diese Frage gehört zu keinem Issue." : issueLage(i, e);
    const bildText = b => (this.bilder[b.datei] === "fehlt" ? "Bild lässt sich gerade nicht laden." : "Bild wird geladen …");
    const teile = () => [
      this.issueKopf(t, i, e, wort.auf),
      block("Worum es geht", d.worum ? md("worum", d.worum) : leise("Im Issue steht keine Beschreibung.")),
      block(wort.ziel ?? "Ziel", d.ziel ? md("ziel", d.ziel) : leise("Im Issue steht kein Ziel.")),
      this.epicBlock(t, d), this.standBlock(t, i, d),
      ...(d.bilder.length ? [block("Entwurfsbilder", ...d.bilder.map((b, n) => (this.bilder[b.datei] > 0
        ? div().id(`lw-i-bild-${n}`).w_full().rounded(8).border(1).border_color(t.border).overflow_hidden().cursor_pointer()
          .on_click((_e, cx) => /^https?:\/\//i.test(b.url) && cx.open_url(b.url)).child(image(`${BILDER}/${b.datei}`).w(innen - 2).h((innen - 2) * this.bilder[b.datei])) : leise(bildText(b)))))] : []),
    ];
    const weitere = (x?.tickets ?? []).slice(1).map(nr => this.issueVon(x, nr)).filter(Boolean);
    return v_flex().id(`lw-kontext-${i?.key ?? ""}`).w(breite).h_full().flex_none().p(16).gap(18).border_l(1).border_color(t.border).overflow_y_scrollbar()
      .children(this.betroffene(t, x)).children(lage ? [leise(lage)] : []).children(d ? teile() : [])
      .children(weitere.length ? [block("Weitere genannte Tickets", ...weitere.map(w => leise(`#${w.nr} ${this.issues[w.key]?.issue?.titel ?? issueLage(w, this.issues[w.key]) ?? ""}`)))] : []);
  }

  // --- Ticket-Leiste in „Klassisch“ (#1278) -------------------------------------------------------------
  ticketSeite(t, alle) {
    const s = gewaehlteSitzung(focused()?.terminal ?? null, this.gewaehlt, alle), i = s && this.issueVon(s), e = (i && this.issues[i.key]) ?? {};
    const { lage, hinweis, inhalt } = ticketLage(i, i ? this.issues[i.key] : undefined), k = e.issue?.kurz;
    const satz = (id, s, gross) => div().id(id).w_full().text_size(gross ? 17 : 13).line_height(gross ? "23px" : "19px").when(gross, el => el.font_semibold()).text_color(t.foreground).child(s);
    const kurz = !k ? [] : [satz("lw-t-ziel", k.ziel, true), ...(k.warum ? [this.abschnitt(t, "Warum", satz("lw-t-warum", k.warum))] : []),
      ...(k.aendert.length ? [this.abschnitt(t, "Was sich ändert", ...k.aendert.map((p, n) => satz(`lw-t-p${n}`, `• ${p}`)))] : []),
      ...(k.nicht ? [this.abschnitt(t, "Nicht dabei", satz("lw-t-nicht", k.nicht))] : [])];
    const aus = (_e, cx) => { merke(stand().ticketBreit === false ? { ticketTrotzdem: false } : { ticket: false }); cx.notify(); }; // schmal: nur „trotzdem“ zurück
    return v_flex().id("lw-ticket").size_full().overflow_hidden().bg(t.background).text_color(t.foreground).border_l(1).border_color(t.border)
      .child(h_flex().flex_none().w_full().h(40).pl(16).pr(8).gap(8).items_center().border_b(1).border_color(t.border)
        .child(div().flex_1().min_w(0).truncate().text_size(12.5).font_semibold().text_color(t.muted).child("Ticket dieser Sitzung"))
        .child(this.knopf(t, "lw-t-aus", "Ausblenden", aus, "leer")))
      .child(v_flex().id(`lw-t-${i?.key ?? ""}`).flex_1().min_h(0).w_full().p(16).gap(16).overflow_y_scrollbar()
        .children(ticketProjekt(s) ? [div().id("lw-t-projekt").w_full().text_size(22).line_height("28px").font_semibold().text_color(t.foreground).child(ticketProjekt(s))] : [])
        .children(lage ? [this.still(t, lage)] : [])
        .children(inhalt ? [...(hinweis ? [this.still(t, hinweis)] : kurz), div().flex_none().h(1).w_full().bg(t.border),
          this.issueKopf(t, i, e), this.epicBlock(t, e.issue), this.standBlock(t, i, e.issue)] : []));
  }

  // Ein- und Ausblenden der Ticket-Leiste (Kopf, #1278): nur bei einem Wechsel. Das automatische Weichen ändert die gemerkte Wahl nie.
  ticketSchalten() {
    const breit = this.breite >= 1200, s = stand(), trotzdem = !breit && Boolean(s.ticketTrotzdem);
    const an = ticketSichtbar({ gemerkt: s.ticket, breite: this.breite, trotzdem });
    merke({ ticketBreit: breit, ticketAn: an, ...(breit ? { ticketTrotzdem: false } : {}) }); // im wieder breiten Fenster gilt die gemerkte Wahl
    if (an === this.ticketAn) return false;
    this.ticketAn = an;
    run(an ? "layout.show" : "layout.hide", { id: "leitstand-ticket" });
    return true;
  }

  // --- Cockpit ---------------------------------------------------------------------------------------
  zahl(t, z, eng, aktiv) {
    const an = aktiv === z.id, rot = z.id === "wartet" && z.n > 0;
    return h_flex().id(`lw-z-${z.id}`).flex_1().min_w(0).h(58).px(eng ? 10 : 13).gap(eng ? 7 : 10).items_center().rounded(12).border(1).cursor_pointer()
      .border_color(an ? t.accent : rot ? `${t.blocked}77` : t.border).bg(rot ? `${t.blocked}1c` : t.raised).hover(s => s.opacity(0.85))
      .on_click((_e, cx) => { if (!waehlbar(z, aktiv)) return; this.filter = an ? null : z.id; this.h.focus(); cx.notify(); })
      .child(div().flex_none().text_size(eng ? 22 : 26).line_height("28px").font_semibold()
        .text_color(rot ? t.blocked : z.id === "steht" && z.n ? t.working : t.foreground).child(z.n === null ? "–" : String(z.n)))
      .child(v_flex().flex_1().min_w(0).child(div().truncate().text_size(12.5).font_semibold().text_color(t.foreground).child(z.text))
        .when(Boolean(z.zusatz), el => el.child(div().truncate().text_size(11).text_color(t.muted).child(z.zusatz))));
  }

  frage(t, x, i = 0) {
    return h_flex().w_full().px(11).py(8).gap(8).items_center().rounded(10).bg(`${x.steht ? t.working : t.blocked}22`)
      .child(v_flex().flex_1().min_w(0).child(div().max_h(32).overflow_hidden().text_size(12.5).line_height("16px").font_semibold().text_color(t.foreground).child(x.frage))
        .child(div().truncate().text_size(11).text_color(t.muted).child([x.ticket && `#${x.ticket}`, x.art, x.dauer].filter(Boolean).join(" · "))))
      .child(this.knopf(t, `lw-f-${i}-${x.sitzung.address}`, "Antworten", (_e, cx) => {
        Object.assign(this, { vorn: x.id, projekt: null, zoom: null });
        zeigen("entscheidungen");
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

  // Spaltenbreiten; bei offener Schublade entfällt „Als Nächstes“, bei wenig Platz auch „Läuft gerade“.
  spalten(schublade, breite) {
    const voll = !schublade && breite > 1120;
    return { voll, laeuft: !schublade && breite > 700, epics: el => el.flex_1(),
      frage: el => el.flex_none().w(voll ? 270 : Math.min(250, breite * 0.36)), lauf: el => el.flex_none().w(voll ? 230 : 195), mehr: el => el.flex_none().w(160) };
  }

  // Eine Epic-Zeile (#1282, Entwurf A): Titel, „<f> von <g> fertig“, Balken; daneben Frage, laufende Arbeit und nächster Schritt dieses Epics.
  epicZeile(t, p, z, sp) {
    const strich = () => div().text_color(t.dim).child("–"), zelle = (b, kind) => b(v_flex().min_w(0)).child(kind), ohne = !z.nr;
    const mehr = n => (n > 0 ? [div().px(4).text_size(11).text_color(t.dim).child(`+ ${n} weitere`)] : []), k = !ohne && balken(z);
    return h_flex().flex_none().w_full().min_h(44).pl(24 + (z.tiefe ?? 0) * 20).py(5).gap(18).items_center()
      .child(zelle(sp.epics, v_flex().gap(4).child(h_flex().gap(8).text_size(12.5)
        .child(div().flex_1().min_w(0).truncate().font_semibold().text_color(ohne ? t.muted : t.foreground).child(ohne ? "Ohne Epic" : z.titel))
        .when(!ohne, el => el.child(div().flex_none().text_size(11.5).text_color(t.muted).child(k.text))))
        .when(!ohne, el => el.child(this.blBalken(t, `lw-eb-${p.name}-${z.nr}`, z, epicHilfe(z))))))
      .child(zelle(sp.frage, z.wartet.length ? v_flex().gap(3).child(this.frage(t, z.wartet[0], z.nr || "o")).children(mehr(z.wartet.length - 1)) : strich()))
      .when(sp.laeuft, el => el.child(zelle(sp.lauf, z.laeuft.length
        ? v_flex().children(z.laeuft.slice(0, 2).map(s => this.laufzeile(t, s, z.nr || "o"))).children(mehr(z.laeuft.length - 2)) : strich())))
      .when(sp.voll, el => el.child(zelle(sp.mehr, z.naechstes ? v_flex().child(div().text_size(12.5).text_color(t.foreground).child(`#${z.naechstes.nr}`))
        .child(div().truncate().text_size(11.5).text_color(t.muted).child(z.naechstes.titel)) : strich())));
  }

  // Projekt als Überschrift, darunter seine Epics; ein ruhendes Projekt steht auf einer Zeile, seine Epics nach Klick auf den Pfeil.
  zeile(t, p, i, sp, hell) {
    const auf = Boolean(this.epicsAuf[p.name]), klapp = (_e, cx) => { cx.stop_propagation(); this.epicsAuf[p.name] = !auf; this.h.focus(); cx.notify(); };
    const ruht = Boolean(p.ruhText), zeilen = ruht ? (auf ? p.epics : []) : auf ? p.epics : p.sichtbar;
    const ohne = p.ohneEpic.wartet.length + p.ohneEpic.laeuft.length ? [{ wartet: p.ohneEpic.wartet, laeuft: p.ohneEpic.laeuft, naechstes: null }] : [];
    const knopf = (id, text) => div().id(id).px(24).py(4).text_size(11.5).text_color(t.accent).cursor_pointer().hover(s => s.opacity(0.75)).on_click(klapp).child(text);
    const kopf = h_flex().h(ruht ? 40 : 34).gap(8).items_center()
      .when(ruht && p.epics.length > 0, el => el.child(this.pfeil(t, `lw-rp-${p.name}`, auf, klapp)))
      .child(div().flex_none().text_size(14.5).font_semibold().text_color(t.foreground).child(p.name))
      .child(div().flex_1().min_w(0).truncate().text_size(11.5).text_color(p.zustand === "steht" ? t.working : t.muted)
        .child(ruht ? p.ruhText : p.epics.length ? p.zustandText : `${p.zustandText} · Kein Epic offen`))
      .when(p.heute.length > 0, el => el.child(div().flex_none().text_size(11.5).text_color(t.muted).child(`heute ${p.heute.length} fertig`)))
      .when(i < 9, el => el.child(this.kappe(t, String(i + 1))));
    return v_flex().id(`lw-r-${p.name}`).flex_none().w_full().px(12).py(4).border_t(1).border_color(t.border).cursor_pointer()
      .when(hell, el => el.bg(t.selected).rounded(11)).hover(s => s.bg(t.hover)).on_click((_e, cx) => this.aufschlagen(p, cx))
      .child(kopf).children([...zeilen, ...ohne].map(z => this.epicZeile(t, p, z, sp)))
      .when(!ruht && p.weitere > 0 && !auf, el => el.child(knopf(`lw-rw-${p.name}`, p.weitereText)))
      .when(auf && (ruht ? p.epics.length > 0 : p.epics.length > p.sichtbar.length), el => el.child(knopf(`lw-rw-${p.name}`, "weniger zeigen")));
  }

  // Legende unten, dauerhaft: die Farbe ist nie die einzige Auskunft.
  legende(t) {
    const feld = (art, wort) => h_flex().flex_none().gap(5).items_center().child(art === "arbeit"
      ? h_flex().w(14).h(7).overflow_hidden().rounded(2).border(1).border_color(t.working).children(Array.from({ length: 4 }, () => div().flex_none().w(2).h_full().mr(2).bg(t.working)))
      : div().w(14).h(7).rounded(2).bg(art === "fertig" ? t.ansi2 : t.selected)).child(wort);
    return h_flex().flex_none().gap(12).items_center().child(feld("fertig", "fertig")).child(feld("arbeit", "in Arbeit")).child(feld("offen", "offen"));
  }

  cockpitSeite(t, bild, schublade, breite, hell) {
    const sp = this.spalten(schublade, breite), kopf = (b, text) => b(div().min_w(0)).child(this.label(t, text)), { filter, liste } = auswahl(bild.projekte, this.filter), nur = bild.zahlen.find(z => z.id === filter);
    const az = auslastungZeilen(this.auslastung, bild.projekte.flatMap(p => p.sitzungen ?? []), Date.now(), this.auslastungLetzter);
    return v_flex().flex_1().min_w(0).h_full().px(18).pt(16)
      .child(h_flex().flex_none().gap(8).children(bild.zahlen.map(z => this.zahl(t, z, schublade, filter))))
      .when(Boolean(nur), el => el.child(h_flex().flex_none().mt(8).px(12).gap(10).items_center().text_size(12.5).text_color(t.foreground)
        .child(div().min_w(0).truncate().child(`Nur: ${nur.text}`))
        .child(this.knopf(t, "lw-alle", "Alle anzeigen", (_e, cx) => { this.filter = null; this.h.focus(); cx.notify(); }, "leer"))))
      .when(this.ghFehler, el => el.child(div().pt(8).text_size(12).text_color(t.blocked).child("GitHub ist gerade nicht erreichbar, Fortschritt und „Heute fertig“ können veraltet sein.")))
      .child(h_flex().flex_none().h(34).mt(6).px(12).gap(18).items_center().child(kopf(sp.epics, "Projekt und Epics")).child(kopf(sp.frage, "Braucht dich"))
        .when(sp.laeuft, el => el.child(kopf(sp.lauf, "Läuft gerade")))
        .when(sp.voll, el => el.child(kopf(sp.mehr, "Als Nächstes"))))
      .child(v_flex().id("lw-zeilen").flex_1().min_h(0).overflow_y_scrollbar()
        .children(liste.map((p, i) => this.zeile(t, p, i, sp, gleicheGruppe(p, hell))))
        .when(!liste.length, el => el.child(div().p(12).text_size(13).text_color(t.dim).child("Kein Projekt passt dazu."))))
      .child(h_flex().flex_none().h(38).px(12).gap(16).items_center().border_t(1).border_color(t.border).text_size(11.5).text_color(t.muted)
        .child(div().flex_1().min_w(0).truncate().child(filter ? "Auswahl aktiv, esc zeigt wieder alle" : "Klick auf ein Projekt zeigt die Einzelheiten"))
        .child(this.legende(t))
        .when(!az.length, el => el.children(bild.rechner.map(r => h_flex().flex_none().gap(5).items_center().child(this.rechner(t, r.name)).child(`${r.name} ${r.n}`)))))
      .when(az.length > 0, el => el.child(this.auslastungTabelle(t, az)));
  }

  // Tabelle „Auslastung der Rechner“ (#1262), eine Zeile je Rechner; Klick filtert auf dessen Sitzungen.
  auslastungTabelle(t, zeilen) {
    const breiten = [150, 170, 150, 90, 230], zelle = (i, kind) => (i < breiten.length ? div().flex_none().w(breiten[i]) : div().flex_1()).min_w(0).child(kind);
    const kopf = ["Rechner", "Plätze", "Prozessor", "Speicher", "Sitzungen", "Zustand"];
    const alter = Math.max(0, Math.round((Date.now() - this.auslastungZeit) / 1000));
    return v_flex().flex_none().px(12).pt(8).pb(10).gap(2).border_t(1).border_color(t.border)
      .child(div().pb(4).child(this.label(t, `Auslastung der Rechner · gemessen vor ${alter} s`)))
      .child(h_flex().h(22).gap(10).items_center().children(kopf.map((x, i) => zelle(i, this.label(t, x)))))
      .children(zeilen.map(z => this.auslastungZeile(t, z, zelle)));
  }

  auslastungZeile(t, z, zelle) {
    const id = `rechner:${z.namen.join("|")}`, an = this.filter === id, aus = z.zustand === "aus", zahl = x => String(x).replace(".", ",");
    const prozessor = [z.prozent != null ? `${z.prozent} %` : "", z.load != null && z.kerne ? `${zahl(Math.round(z.load * 10) / 10)} von ${z.kerne}` : ""].filter(Boolean).join(" · ") || "–";
    const voll = z.plaetze > 0 ? Math.min(z.belegt, z.plaetze) : 0, farbe = { frei: t.ansi2, voll: t.working, ausgelastet: t.blocked, aus: t.dim }[z.zustand];
    const platz = h_flex().gap(8).items_center().child(h_flex().w(70).h(7).rounded(3).overflow_hidden().bg(t.selected)
      .when(voll > 0, el => el.child(div().h(7).flex_basis(0).flex_grow(voll).bg(aus ? t.dim : farbe))).when(z.plaetze > voll, el => el.child(div().h(7).flex_basis(0).flex_grow(z.plaetze - voll))))
      .child(`${z.belegt} von ${z.plaetze}`);
    const sitz = h_flex().gap(4).child(`${z.arbeiten} arbeiten · ${z.wartet} wartet · `)
      .child(div().text_color(z.ruht > 0 && z.zustand === "voll" ? t.working : aus ? t.dim : t.foreground).when(z.ruht > 0 && z.zustand === "voll", el => el.font_semibold()).child(`${z.ruht} ruhen`));
    const zustand = h_flex().gap(6).items_center().child(div().flex_none().font_semibold().text_color(farbe).child(aus ? "nicht erreichbar" : z.zustand))
      .when(Boolean(z.hinweis) && !aus, el => el.child(div().min_w(0).truncate().text_color(t.muted).child(z.hinweis)))
      .when(aus, el => el.child(div().min_w(0).truncate().text_color(t.dim).child(z.hinweis.replace(/^nicht erreichbar,?\s*/, ""))));
    return h_flex().id(`lw-ra-${z.name}`).h(26).px(4).gap(10).items_center().rounded(6).cursor_pointer().text_size(12).text_color(aus ? t.dim : t.foreground)
      .when(an, el => el.bg(t.selected)).hover(s => s.bg(t.raised))
      .on_click((_e, cx) => { this.filter = an ? null : id; this.h.focus(); cx.notify(); })
      .child(zelle(0, h_flex().gap(5).items_center().child(this.rechner(t, z.name)).child(div().truncate().font_semibold().child(z.name))))
      .child(zelle(1, platz)).child(zelle(2, div().truncate().child(prozessor))).child(zelle(3, div().child(z.druck ?? "–")))
      .child(zelle(4, sitz)).child(zelle(5, zustand));
  }

  // Rechte Ansicht (#1314): je Epic eine Karte; ohne Sitzung oder Frage nur eine Zeile.
  sitzungsZeile(t, s, id) {
    return h_flex().gap(8).items_start().child(this.laeuft(t))
      .child(v_flex().flex_1().min_w(0).child(div().text_size(12.5).text_color(t.foreground).child(sitzungSatz(s)))
        .child(div().text_size(11).text_color(t.muted).child(sitzungMeta(s, Date.now()))))
      .child(this.knopf(t, `lw-so-${id}-${s.address}`, "öffnen ›", (_e, cx) => { cx.stop_propagation(); oeffnen(s); }, "leer"));
  }

  schrittZeile(t, s) {
    const wort = { fertig: "fertig", wartet: "wartet auf dich", steht: "steht", laeuft: "läuft", offen: "offen" };
    return h_flex().h(24).gap(8).items_center().text_size(12).child(div().flex_1().min_w(0).truncate().text_color(s.zustand === "fertig" ? t.muted : t.foreground).child(`#${s.nr} ${s.titel}`))
      .child(div().flex_none().text_size(11).text_color(t.dim).child(wort[s.zustand]));
  }

  epicKarte(t, p, z, unter) {
    const klick = (k, text, fertig) => {
      const key = `k:${p.name}:${z.nr}:${k}`, auf = Boolean(this.epicsAuf[key]);
      return [h_flex().id(`lw-k-${key}`).h(24).gap(6).items_center().text_size(12).text_color(t.accent).cursor_pointer()
        .on_click((_e, cx) => { this.epicsAuf[key] = !auf; this.h.focus(); cx.notify(); }).child(`${auf ? "▾" : "▸"} ${text}`),
      ...(auf ? z.schritte.filter(s => (s.zustand === "fertig") === fertig).map(s => this.schrittZeile(t, s)) : [])];
    };
    const offen = z.schritte.filter(s => s.zustand !== "fertig").length, fertig = z.schritte.length - offen, hilfe = epicHilfe(z)[0];
    return v_flex().gap(6).p(11).rounded(10).border(1).border_color(t.border)
      .child(div().text_size(13.5).font_semibold().text_color(t.foreground).child(z.titel))
      .when(Boolean(z.ziel), el => el.child(div().text_size(12).text_color(t.muted).child(z.ziel)))
      .child(this.blBalken(t, `lw-db-${p.name}-${z.nr}`, z, epicHilfe(z)))
      .child(div().text_size(11.5).text_color(t.muted).child(`${balken(z).text} · ${hilfe}`))
      .children([...z.wartet, ...unter.flatMap(u => u.wartet)].map(x => this.frage(t, x, z.nr)))
      .children([...z.laeuft, ...unter.flatMap(u => u.laeuft)].map(s => this.sitzungsZeile(t, s, z.nr)))
      .when(Boolean(z.naechstes), el => el.child(div().text_size(12).text_color(t.muted).child(`Als Nächstes: ${z.naechstes?.titel}`)))
      .children(unter.map(u => div().text_size(12).text_color(t.muted).child(`Unter-Epic · ${u.titel} · ${u.gesamt - u.fertig} offen · ${u.fertig} fertig`)))
      .children([...klick("offen", `${offen} offen`, false), ...klick("fertig", `${fertig} fertig`, true)]);
  }

  details(t, p) {
    const zeilen = p.epics, unterVon = i => zeilen.slice(i + 1).filter((_z, j, a) => a.slice(0, j + 1).every(x => x.tiefe > 0));
    const ohne = p.ohneEpic.wartet.length + p.ohneEpic.laeuft.length > 0;
    return v_flex().gap(14)
      .child(h_flex().items_start().child(v_flex().flex_1().min_w(0).child(div().truncate().text_size(21).font_semibold().text_color(t.foreground).child(p.name))
        .child(div().text_size(12).text_color(t.muted).child(rechtsKopf(p))))
        .child(this.knopf(t, "lw-zu", "Schließen · esc", (_e, cx) => { Object.assign(this, { projekt: null, zoom: null }); this.h.focus(); cx.notify(); }, "leer")))
      .children(zeilen.flatMap((z, i) => {
        if (z.tiefe) return [];
        const unter = unterVon(i);
        return [z.aktiv || unter.some(u => u.aktiv) ? this.epicKarte(t, p, z, unter)
        : h_flex().gap(8).px(11).py(4).text_size(12.5).child(div().flex_1().min_w(0).truncate().text_color(t.foreground).child(z.titel))
          .child(div().flex_none().text_size(11.5).text_color(t.muted).child(balken(z).text))];
      }))
      .when(ohne, el => el.child(v_flex().gap(6).p(11).rounded(10).border(1).border_color(t.border).child(this.label(t, "Ohne Epic"))
        .children(p.ohneEpic.wartet.map(x => this.frage(t, x, "o"))).children(p.ohneEpic.laeuft.map(s => this.sitzungsZeile(t, s, "o")))))
      .child(div().text_size(11).text_color(t.dim).child(rechtsFuss(p)));
  }

  // --- Hineinzoomen (#1317): Stufe 1 Übersicht, 2 ein Projekt, 3 ein Epic; Escape und „‹ Zurück · esc“ gehen eine Stufe zurück ----
  zurueck(cx) { Object.assign(this, zoomZurueck(this)); this.h.focus(); cx.notify(); } // vom Unter-Epic erst zum Epic darüber
  zuStufe(stufe) { return (_e, cx) => { cx.stop_propagation(); this.zoom = null; if (stufe < 2) this.projekt = null; this.h.focus(); cx.notify(); }; }

  // Epics samt ihren Unter-Epics; Fragen und Sitzungen der Unter-Epics zählen beim Epic darüber, damit nichts verloren geht.
  // `alle`: auch je Unter-Epic eine Gruppe (Stufe 3 eines Unter-Epics).
  epicGruppen(p, alle = false) {
    const z = p.epics;
    return z.flatMap((e, i) => {
      if (e.tiefe && !alle) return [];
      const ende = z.findIndex((x, j) => j > i && x.tiefe <= e.tiefe), unter = z.slice(i + 1, ende < 0 ? z.length : ende);
      const wartet = [...e.wartet, ...unter.flatMap(u => u.wartet)], laeuft = [...e.laeuft, ...unter.flatMap(u => u.laeuft)];
      return [{ z: e, unter, titel: e.titel, wartet, laeuft, aktiv: wartet.length + laeuft.length > 0 }];
    });
  }

  zoomSeite(t, p, breite) {
    const g = this.zoom && this.epicGruppen(p, true).find(x => x.z.nr === this.zoom.epic), oben = [];
    if (!g) this.zoom = null; // Epic nach dem Neuladen verschwunden: Stufe 2 gilt, Esc geht von dort zurück
    for (let v = g && this.zoom.von; v; v = v.von) { const z = p.epics.find(x => x.nr === v.epic); if (z) oben.unshift({ z, zoom: v }); } // Epics darüber
    return g ? this.epicZoom(t, p, g, oben) : this.projektZoom(t, p, breite);
  }

  brotkrume(t, p, z, oben = []) {
    const teil = (id, text, tun) => div().id(id).flex_none().cursor_pointer().hover(s => s.opacity(0.75)).on_click(tun).child(text);
    const pfeil = () => div().flex_none().text_color(t.dim).child("›"), hier = s => div().min_w(0).truncate().font_semibold().text_color(t.foreground).child(s);
    return h_flex().flex_none().h(40).gap(8).items_center().text_size(12).text_color(t.muted)
      .child(this.knopf(t, "lw-zz", "‹ Zurück · esc", (_e, cx) => this.zurueck(cx), "leer"))
      .child(teil("lw-zk-1", "Alle Projekte", this.zuStufe(1))).child(pfeil())
      .child(z ? teil("lw-zk-2", p.name, this.zuStufe(2)) : hier(p.name))
      .children(oben.flatMap(o => [pfeil(), teil(`lw-zk-${o.z.nr}`, o.z.titel, (_e, cx) => { cx.stop_propagation(); this.zoom = o.zoom; this.h.focus(); cx.notify(); })]))
      .when(Boolean(z), el => el.child(pfeil()).child(hier(z?.titel)));
  }

  spaltenKopf(t, namen, b) {
    return h_flex().flex_none().h(34).px(12).gap(18).items_center().border_b(1).border_color(t.border)
      .children(namen.split(" / ").map((n, i) => b[i](div().min_w(0)).child(this.label(t, n))));
  }

  zoomFuss(t, text) {
    return h_flex().flex_none().h(38).px(12).gap(16).items_center().border_t(1).border_color(t.border).text_size(11.5).text_color(t.muted)
      .child(div().flex_1().min_w(0).truncate().child(text)).child(this.legende(t));
  }

  // Stufe 2: das Projekt, laufende Epics oben, danach die ruhenden.
  projektZoom(t, p, breite) {
    const eng = breite < 900, b = [el => el.flex_1(), el => el.flex_none().w(eng ? 170 : 230), el => el.flex_none().w(eng ? 190 : 230), el => el.flex_none().w(eng ? 200 : 250)];
    const gruppen = this.epicGruppen(p), aktiv = gruppen.filter(g => g.aktiv), still = gruppen.filter(g => !g.aktiv);
    const ohne = p.ohneEpic.wartet.length + p.ohneEpic.laeuft.length ? [{ z: null, titel: "Ohne Epic", wartet: p.ohneEpic.wartet, laeuft: p.ohneEpic.laeuft, aktiv: true }] : [];
    return v_flex().flex_1().min_w(0).h_full().px(18).pt(8).child(this.brotkrume(t, p, null))
      .child(h_flex().flex_none().px(12).py(8).gap(12).items_end()
        .child(v_flex().flex_1().min_w(0).child(div().truncate().text_size(21).font_semibold().text_color(t.foreground).child(p.name))
          .child(div().truncate().text_size(12).text_color(t.muted).child(`${p.zustandText} · ${rechtsKopf(p)}`)))
        .child(div().flex_none().text_size(12).text_color(t.muted).child(`Heute fertig: ${p.heute.length}`)))
      .child(this.spaltenKopf(t, "Epic / Fortschritt / Braucht dich / Läuft gerade", b))
      .child(v_flex().id("lw-zoom2").flex_1().min_h(0).overflow_y_scrollbar()
        .children([...aktiv, ...ohne].map(g => this.zoomEpic(t, p, g, b)))
        .when(still.length > 0, el => el.child(div().flex_none().px(12).pt(12).pb(4).text_size(11.5).font_semibold().text_color(t.dim).child("Ruhen · kein Issue in Arbeit")))
        .children(still.map(g => this.zoomEpic(t, p, g, b))))
      .child(this.zoomFuss(t, "Klick auf ein Epic zeigt seine Issues"));
  }

  zoomEpic(t, p, g, b) {
    const strich = () => div().text_color(t.dim).child("–"), zelle = (i, kind) => b[i](v_flex().min_w(0)).child(kind), e = g.z, id = e?.nr ?? "o";
    const lauf = s => v_flex().child(h_flex().gap(7).items_center().child(this.laeuft(t)).child(div().flex_1().min_w(0).text_size(12.5).text_color(t.foreground)
      .child([s.ticket && `#${s.ticket}`, s.schritt || s.titel].filter(Boolean).join(" ")))) // Schritt nie abgeschnitten, Rechner darunter
      .child(h_flex().pl(19).gap(5).items_center().child(this.rechner(t, s.rechner)).child(div().text_size(11).text_color(t.muted).child(s.rechner)));
    return h_flex().id(`lw-ze-${id}`).flex_none().w_full().min_h(g.aktiv ? 64 : 44).px(12).py(6).gap(18).items_center().border_b(1).border_color(t.border)
      .when(Boolean(e), el => el.cursor_pointer().hover(s => s.bg(t.hover)).on_click((_e, cx) => { this.zoom = { epic: e.nr }; this.h.focus(); cx.notify(); }))
      .child(zelle(0, v_flex().child(div().truncate().text_size(13).font_semibold().text_color(e ? t.foreground : t.muted).child(g.titel))
        .when(Boolean(e), el => el.child(div().text_size(11).text_color(t.muted).child(`#${id}`)))))
      .child(zelle(1, e ? h_flex().gap(10).items_center().child(this.blBalken(t, `lw-zb-${p.name}-${id}`, e, epicHilfe(e)))
        .child(div().flex_none().text_size(11.5).text_color(t.muted).child(balken(e).text)) : strich()))
      .child(zelle(2, g.wartet.length ? v_flex().gap(3).children(g.wartet.map((x, i) => this.frage(t, x, `z${id}-${i}`))) : strich()))
      .child(zelle(3, g.laeuft.length ? v_flex().gap(2).children(g.laeuft.map(lauf)) : strich()));
  }

  // Stufe 3: die Issues des Epics; wartend, laufend, höchstens drei offene, danach die Unter-Epics.
  epicZoom(t, p, g, oben = []) {
    const e = g.z, b = [el => el.flex_none().w(56), el => el.flex_1(), el => el.flex_none().w(230), el => el.flex_none().w(180)];
    const direkt = g.unter.filter(u => u.tiefe === e.tiefe + 1), unterNr = new Set(direkt.map(u => u.nr)), issues = e.schritte.filter(i => !unterNr.has(i.nr));
    const art = s => issues.filter(i => i.stand === s), offen = art("offen"), fertig = art("fertig"), key = `z3:${p.name}:${e.nr}`, alle = Boolean(this.epicsAuf[key]);
    const mehr = alle ? "weniger zeigen" : [offen.length > 3 && `+ ${offen.length - 3} weitere offene Issues`, fertig.length && `▶ ${fertig.length} fertig`].filter(Boolean).join(" · ");
    const klapp = (_e, cx) => { this.epicsAuf[key] = !alle; this.h.focus(); cx.notify(); };
    return v_flex().flex_1().min_w(0).h_full().px(18).pt(8).child(this.brotkrume(t, p, e, oben))
      .child(v_flex().flex_none().px(12).py(8).gap(6).child(div().text_size(21).font_semibold().text_color(t.foreground).child(e.titel))
        .when(Boolean(e.ziel), el => el.child(div().text_size(12.5).text_color(t.muted).child(e.ziel)))
        .child(h_flex().gap(10).items_center().child(this.blBalken(t, `lw-z3b-${p.name}-${e.nr}`, e, epicHilfe(e)))
          .child(div().flex_none().text_size(11.5).text_color(t.muted).child(balken(e).text)))
        .child(div().text_size(11.5).text_color(t.muted).child(epicHilfe(e)[0])))
      .child(this.spaltenKopf(t, "Nr. / Issue / Stand / Wer arbeitet daran", b))
      .child(v_flex().id("lw-zoom3").flex_1().min_h(0).overflow_y_scrollbar()
        .children([...art("wartet"), ...art("laeuft"), ...(alle ? [...offen, ...fertig] : offen.slice(0, 3))].map(i => this.issueZeile(t, i, b)))
        .when(Boolean(mehr), el => el.child(div().id(`lw-z3m-${e.nr}`).flex_none().px(12).py(8).pl(86).text_size(12).text_color(t.accent).cursor_pointer().on_click(klapp).child(mehr)))
        .children(direkt.map(u => h_flex().id(`lw-z3z-${u.nr}`).flex_none().w_full().min_h(42).px(12).gap(18).items_center().border_b(1).border_color(t.border)
          .cursor_pointer().hover(s => s.bg(t.hover)).on_click((_e, cx) => { this.zoom = { epic: u.nr, von: this.zoom }; this.h.focus(); cx.notify(); }) // Stufe 3 des Unter-Epics
          .child(b[0](div()).text_size(12).text_color(t.muted).child(`#${u.nr}`))
          .child(b[1](h_flex().min_w(0).gap(8)).child(div().min_w(0).truncate().text_size(12.5).font_semibold().text_color(t.foreground).child(u.titel))
            .child(div().flex_none().text_size(11).text_color(t.muted).child("Unter-Epic")))
          .child(b[2](h_flex().min_w(0)).child(this.blBalken(t, `lw-z3u-${p.name}-${u.nr}`, u, epicHilfe(u))))
          .child(b[3](div()).text_size(11.5).text_color(t.muted).child(balken(u).text)))))
      .child(this.zoomFuss(t, "Zurück zeigt wieder das ganze Projekt"));
  }

  issueZeile(t, i, b) {
    const arbeit = i.stand === "wartet" || i.stand === "laeuft", farbe = { wartet: t.blocked, laeuft: t.working, fertig: t.ansi2 }[i.stand] ?? t.dim;
    const n = i.phase === "Auslieferung" ? SPUR.length - 1 : SPUR.indexOf(i.phase);
    return h_flex().flex_none().w_full().min_h(arbeit ? 58 : 40).px(12).py(5).gap(18).items_center().border_b(1).border_color(t.border)
      .child(b[0](div()).text_size(12).text_color(t.muted).child(`#${i.nr}`))
      .child(b[1](v_flex().min_w(0)).child(div().truncate().text_size(12.5).when(arbeit, el => el.font_semibold()).text_color(i.stand === "fertig" ? t.muted : t.foreground).child(i.titel))
        .when(arbeit, el => el.child(h_flex().mt(5).gap(2).children(SPUR.map((_s, k) => div().flex_none().w(15).h(4).rounded(2).bg(k <= n ? t.working : t.selected))))))
      .child(b[2](h_flex().min_w(0)).child(div().min_w(0).truncate().px(8).py(2).rounded(6).bg(`${farbe}22`).text_size(11.5).text_color(farbe).child(standText(i))))
      .child(b[3](div().min_w(0)).child(i.wer ? div().truncate().text_size(12).text_color(t.foreground).child([i.wer.rechner, dauer(i.wer.since, Date.now())].filter(Boolean).join(" · "))
        : div().text_color(t.dim).child("–")));
  }

  // --- Backlog (#1265) -------------------------------------------------------------------------------
  // Aufgeklappt: mit Filter alles, sonst „Alles auf-/zuklappen“ und der einzelne Klick; Projekte stehen anfangs offen, Epics zu.
  istAuf(k, projekt) { const b = this.bl; return Object.keys(b.filter).length > 0 || (b.auf[k] ?? b.alle ?? projekt); }
  klappen(k, projekt) { return (_e, cx) => { cx.stop_propagation(); this.bl.auf[k] = !this.istAuf(k, projekt); this.h.focus(); cx.notify(); }; }
  blWahl(i) { return (_e, cx) => { cx.stop_propagation(); this.bl.wahl = { repo: i.repo, nr: i.nr }; this.h.focus(); cx.notify(); }; }

  verteilung(t, k, titel, werte, zahlen) {
    const b = this.bl, farben = { prio: [t.blocked, t.working, t.accent, t.dim], art: [t.blocked, t.accent, t.dim], alter: [t.ansi2, t.working, t.blocked],
      stand: [t.blocked, t.working, t.ansi2, t.dim] }[k];
    return v_flex().flex_1().min_w(0).gap(6).child(this.label(t, titel))
      .child(h_flex().h(7).gap(2).w_full().children(werte.filter(w => zahlen[w]).map(w => div().h(7).rounded(2).flex_basis(0).flex_grow(zahlen[w]).bg(farben[werte.indexOf(w)]))))
      .child(v_flex().gap(1).children(werte.map((w, n) => h_flex().id(`lw-bf-${k}-${n}`).px(4).gap(5).items_center().rounded(5).cursor_pointer()
        .text_size(12).text_color(t.muted).hover(s => s.bg(t.hover)).when(b.filter[k] === w, el => el.bg(t.selected).border(1).border_color(t.accent))
        .on_click((_e, cx) => { if (b.filter[k] === w) delete b.filter[k]; else b.filter[k] = w; this.h.focus(); cx.notify(); })
        .child(div().flex_none().size(7).rounded(2).bg(farben[n])).child(div().font_semibold().text_color(t.foreground).child(String(zahlen[w]))).child(w))));
  }

  blZeile(t, id, tiefe, kinder, rechts, tun, gewaehlt = false) {
    return h_flex().id(id).flex_none().w_full().h(30).pl(10 + tiefe * 20).pr(12).gap(8).items_center().rounded(7).cursor_pointer()
      .when(gewaehlt, el => el.bg(t.selected)).hover(s => s.bg(t.hover)).on_click(tun).children(kinder)
      .child(div().flex_none().text_size(11.5).text_color(t.muted).child(rechts));
  }
  pfeil(t, id, auf, tun) { return div().id(id).flex_none().w(14).text_size(10).text_color(t.dim).cursor_pointer().on_click(tun).child(auf ? "▼" : "▶"); }

  blIssueZeile(t, i, tiefe) {
    const w = this.bl.wahl, prio = { hoch: t.blocked, mittel: t.working, niedrig: t.accent }[i.prio];
    return this.blZeile(t, `lw-bi-${i.repo}-${i.nr}`, tiefe, [div().flex_none().w(14),
      div().flex_none().w(prio ? 7 : 0).h(7).rounded_full().when(Boolean(prio), el => el.bg(prio)),
      div().flex_none().text_size(12).text_color(t.dim).child(`#${i.nr}`),
      div().flex_1().min_w(0).truncate().text_size(12.5).text_color(t.foreground).child(i.titel),
      ...(i.herkunft ? [this.kappe(t, i.herkunft)] : []), ...(i.art === "Sonstiges" ? [] : [this.kappe(t, i.art)])],
    i.stand === "frei" ? i.alter : i.stand, this.blWahl(i), w?.repo === i.repo && w?.nr === i.nr);
  }

  blEpic(t, e, tiefe, gefiltert) {
    const k = `e:${e.repo}#${e.nr}`, auf = this.istAuf(k, false), w = this.bl.wahl;
    return [this.blZeile(t, `lw-be-${e.repo}-${e.nr}`, tiefe, [this.pfeil(t, `lw-bp-${e.repo}-${e.nr}`, auf, this.klappen(k, false)), this.kappe(t, "Epic", t.accent),
      div().flex_none().text_size(12).text_color(t.dim).child(`#${e.nr}`), div().flex_1().min_w(0).truncate().text_size(12.5).font_semibold().text_color(t.foreground).child(e.titel)],
    gefiltert ? e.zahl : this.blFortschritt(t, e), this.blWahl(e), w?.repo === e.repo && w?.nr === e.nr)
      .when(this.blStrich === `${e.repo}#${e.nr}`, el => el.border_l(2).border_color(t.accent)),
    ...(auf ? [...e.unter.flatMap(u => this.blEpic(t, u, tiefe + 1, gefiltert)), ...e.issues.map(i => this.blIssueZeile(t, i, tiefe + 1))] : [])];
  }

  blProjekt(t, p, gefiltert) {
    const k = `p:${p.name}`, auf = this.istAuf(k, true), ko = `o:${p.name}`, ohneAuf = this.istAuf(ko, true);
    const kopf = this.blZeile(t, `lw-bpr-${p.name}`, 0, [this.pfeil(t, `lw-bpp-${p.name}`, auf, this.klappen(k, true)),
      div().flex_1().min_w(0).truncate().text_size(14).font_semibold().text_color(t.foreground).child(p.name)],
    gefiltert ? p.zahl : p.offen ? `${p.offen} offen` : "nichts offen", (_e, cx) => {
      Object.assign(this.bl, { projekt: gleicheGruppe(p, this.bl.projekt) && !this.bl.wahl ? null : zielVon(p), wahl: null }); this.h.focus(); cx.notify(); },
    gleicheGruppe(p, this.bl.projekt) && !this.bl.wahl);
    if (!auf) return [kopf];
    const ohne = p.ohneEpic.length ? [this.blZeile(t, `lw-bo-${p.name}`, 1, [this.pfeil(t, `lw-bop-${p.name}`, ohneAuf, this.klappen(ko, true)),
      div().flex_1().text_size(12.5).font_semibold().text_color(t.muted).child("Ohne Epic")], `${p.ohneEpic.length} offen`, this.klappen(ko, true)),
    ...(ohneAuf ? p.ohneEpic.map(i => this.blIssueZeile(t, i, 2)) : [])] : [];
    return [kopf, ...p.epics.flatMap(e => this.blEpic(t, e, 1, gefiltert)), ...ohne];
  }

  // --- Backlog: Auswahl und Fortschritt (#1290) ---------------------------------------------------------
  // Ein durchgehender Balken aus balken.js; „in Arbeit“ gestreift, damit es nicht allein an der Farbe hängt. Hilfe beim Darüberfahren.
  blBalken(t, id, z, hilfe = balken(z).hilfe) {
    const k = balken(z), streifen = () => Array.from({ length: 60 }, () => div().flex_none().w(2).h_full().mr(2).bg(t.working));
    return h_flex().id(id).flex_1().min_w(0).h(7).gap(2).rounded(3).overflow_hidden().tooltip(hilfe.join("\n")).when(!k.teile.length, el => el.bg(t.selected))
      .children(k.teile.map(s => (s.art === "arbeit"
        ? h_flex().h(7).flex_basis(0).flex_grow(s.n).min_w(4).overflow_hidden().rounded(2).border(1).border_color(t.working).children(streifen())
        : div().h(7).flex_basis(0).flex_grow(s.n).rounded(2).bg(s.art === "fertig" ? t.ansi2 : t.selected))));
  }

  // Rechts in der Epic-Zeile: Balken und „<f> von <g> fertig“; die Projektzeile bleibt ohne Balken.
  blFortschritt(t, e) {
    const z = fortschritt(e), k = balken(z), voll = z.gesamt > 0 && z.fertig === z.gesamt;
    return h_flex().w(voll ? 330 : 230).gap(8).items_center().child(this.blBalken(t, `lw-bb-${e.repo}-${e.nr}`, z))
      .child(div().flex_none().text_color(voll ? t.ansi2 : t.muted).child(voll ? `${k.text} · alles fertig, Epic noch offen` : k.text));
  }

  // Was gerade gewählt ist: Auswahl samt Projekt, Epic und Issue als Objekte der Gliederung.
  blSicht(alleP) {
    const b = this.bl, a = blAuswahl(alleP, b.projekt, b.wahl), issues = alleIssues(alleP), finde = k => (k ? issues.find(i => `${i.repo}#${i.nr}` === k) ?? null : null);
    return { a, p: alleP.find(x => gleicheGruppe(x, { name: a.projekt })) ?? null, e: finde(a.epic), i: finde(a.issue) };
  }

  blErklaerung({ a, e }, n) {
    const unter = e?.unter ?? [];
    if (a.art === "alle") return `Auswertung für alle ${n} Projekte`;
    if (a.art === "projekt") return "Auswertung nur für dieses Projekt, mit „Ohne Epic“";
    if (a.art === "issue") return "Auswertung für das Epic des gewählten Issues";
    if (a.art === "issue-ohne-epic") return "Auswertung für das Projekt des gewählten Issues (es hat kein Epic)";
    if (unter.length === 1) return `Auswertung nur für dieses Epic, das Unter-Epic „${unter[0].titel}“ zählt mit`;
    return unter.length ? `Auswertung nur für dieses Epic, die Unter-Epics ${unter.map(u => `„${u.titel}“`).join(", ")} zählen mit` : "Auswertung nur für dieses Epic";
  }

  // Zeile oben: jedes Glied anklickbar, das Glied, für das gerechnet wird, unterstrichen; daneben Erklärung und „← Alle Projekte“.
  blPfad(t, sicht, n) {
    const b = this.bl, { a, p, e, i } = sicht, setze = (projekt, wahl) => (_e, cx) => { Object.assign(b, { projekt, wahl }); this.h.focus(); cx.notify(); };
    const glieder = [["Alle Projekte", setze(null, null), a.art === "alle"]];
    if (p) glieder.push([p.name, setze(zielVon(p), null), a.art === "projekt" || a.art === "issue-ohne-epic"]);
    if (e) glieder.push([e.titel, setze(null, { repo: e.repo, nr: e.nr }), a.art === "epic" || a.art === "issue"]);
    else if (i) glieder.push(["Ohne Epic", setze(zielVon(p), null), false]);
    if (i) glieder.push([`#${i.nr}`, setze(null, { repo: i.repo, nr: i.nr }), false]);
    return h_flex().flex_none().h(30).mb(8).gap(6).items_center().text_size(12.5).text_color(t.muted)
      .children(glieder.flatMap(([text, tun, an], k) => [...(k ? [div().flex_none().text_color(t.dim).child("›")] : []),
        div().id(`lw-bg-${k}`).flex_none().max_w(260).truncate().px(2).rounded(4).cursor_pointer().hover(s => s.bg(t.hover)).on_click(tun)
          .when(an, el => el.border_b(1.5).border_color(t.foreground).text_color(t.foreground).font_semibold()).child(text)]))
      .child(div().flex_1().min_w(0).truncate().pl(8).text_size(12).text_color(t.dim).child(this.blErklaerung(sicht, n)))
      .when(a.art !== "alle", el => el.child(this.knopf(t, "lw-ba", "← Alle Projekte · esc", setze(null, null), "leer")));
  }

  // Erste Kachel: Name, „<n> offen“, bei Epic „<f> von <g> fertig“ mit Balken, sonst „<n> ohne Epic“.
  blKachel(t, { a, p, e }, fp, ohne) {
    const k = fp && balken(fp), voll = fp && fp.gesamt > 0 && fp.fertig === fp.gesamt, klein = (x, farbe = t.muted) => div().text_size(12).text_color(farbe).child(x);
    return v_flex().flex_none().w(170).gap(4).child(this.label(t, e ? e.titel : p ? p.name : "Alle Projekte").truncate())
      .child(h_flex().gap(6).items_center().child(div().text_size(24).line_height("26px").font_semibold().text_color(t.foreground).child(String(a.menge.length)))
        .child(div().text_size(12.5).text_color(t.muted).child("offen")))
      .child(!e ? klein(`${ohne} ohne Epic`) : voll ? klein(k.text, t.ansi2)
        : v_flex().gap(4).child(klein(k.text)).child(h_flex().w_full().child(this.blBalken(t, "lw-bkb", fp))));
  }

  // Treffer des Filters in der Auswahl und in der Liste.
  blFilterText({ a, p, e }, f, gesamt) {
    const name = e?.titel ?? p?.name, liste = new Set(f.liste), treffer = a.menge.filter(i => liste.has(i)).length;
    if (a.art === "alle" || !name) return f.kopf;
    if (!treffer) return `Kein Issue in „${name}“ passt zum Filter.`;
    return `${treffer} von ${a.menge.length} Issues in „${name}“ · ${f.liste.length} von ${gesamt} in der Liste`;
  }

  blLeiste(t, sicht, f, gesamt, gefiltert) {
    const b = this.bl, klein = x => div().flex_none().text_size(12).text_color(t.dim).child(x);
    return h_flex().flex_none().h(38).mt(6).px(4).gap(12).items_center().text_size(12.5).text_color(t.foreground)
      .when(gefiltert, el => el.child(div().min_w(0).truncate().child(this.blFilterText(sicht, f, gesamt)))
        .child(this.knopf(t, "lw-bfa", "Filter aufheben", (_e, cx) => { b.filter = {}; this.h.focus(); cx.notify(); }, "leer"))
        .child(klein("Der Filter bleibt, wenn du etwas anderes auswählst.")))
      .when(!gefiltert, el => el.child(klein("Klick auf eine Zeile wählt sie aus, die Auswertung oben folgt.")))
      .child(div().flex_1())
      .when(!gefiltert, el => el.child(this.knopf(t, "lw-bk", b.alle === false ? "Alles aufklappen" : "Alles zuklappen", (_e, cx) => {
        Object.assign(b, { alle: b.alle === false, auf: {} }); this.h.focus(); cx.notify(); }, "leer")));
  }

  backlogSeite(t, alle, liste) {
    const b = this.bl, alleP = gliedern(b.github, alle, liste, Date.now(), stand().namen ?? {}), sicht = this.blSicht(alleP), a = sicht.a;
    const gefiltert = Object.keys(b.filter).length > 0, f = filtern(alleP, b.filter), zahlen = auswertung(a.menge), gesamt = alleIssues(alleP).length;
    const ohneIds = new Set(alleP.flatMap(p => p.ohneEpic)), ohne = a.menge.filter(i => ohneIds.has(i)).length, leise = s => div().text_size(12.5).text_color(t.muted).child(s);
    const fp = sicht.e && fortschritt(sicht.e), fertigOffen = fp && fp.gesamt > 0 && fp.fertig === fp.gesamt;
    this.blStrich = a.art === "issue" ? a.epic : null;
    const meldung = (id, text, knopf, tun) => h_flex().flex_none().mt(8).px(12).py(6).gap(10).items_center().rounded(9).border(1).border_color(t.border).bg(t.raised)
      .child(div().flex_none().size(7).rounded_full().bg(t.working)).child(div().flex_1().min_w(0).text_size(12.5).text_color(t.foreground).child(text))
      .children(knopf ? [this.knopf(t, id, knopf, tun)] : []);
    const neu = (_e, cx) => this.backlogLaden(cx), hinweise = hinweiseFuer(alleP, a);
    const fehler = b.fehler ? [meldung("lw-bn", b.github ? `GitHub ist nicht erreichbar. Stand von ${uhr(b.stand)} Uhr.` : "GitHub ist nicht erreichbar.", "Neu laden", neu)] : [];
    const fertig = fertigOffen ? [meldung("lw-bfo", `Nichts mehr offen: alle ${fp.gesamt} Teile sind fertig. Das Epic selbst ist noch offen.`)] : [];
    const zeilen = !b.github ? [leise(b.fehler ? "" : "Backlog wird geladen …")] : gefiltert && !f.liste.length ? [leise("Kein Issue passt dazu.")]
      : (gefiltert ? f.projekte : alleP).flatMap(p => this.blProjekt(t, p, gefiltert));
    const haupt = v_flex().flex_1().min_w(0).h_full().px(18).pt(16)
      .when(Boolean(b.github), el => el.child(this.blPfad(t, sicht, alleP.length)))
      .child(h_flex().flex_none().gap(22).items_start().child(this.blKachel(t, sicht, fp, ohne))
        .children(VERTEILUNGEN.map(([k, titel, werte]) => this.verteilung(t, k, titel, werte, zahlen[k]))))
      .children(fehler).children(fertig).children(hinweise.map((h, n) => meldung(`lw-br-${n}`, h.text, "Rest laden", (_e, cx) => { if (h.weiter && !b.laedt) this.backlogLaden(cx, h); })))
      .child(this.blLeiste(t, sicht, f, gesamt, gefiltert))
      .child(v_flex().id("lw-bl").flex_1().min_h(0).pb(80).border_t(1).border_color(t.border).overflow_y_scrollbar().children(zeilen));
    return h_flex().size_full().items_start().child(haupt).child(this.kontext(t, b.wahl, Math.max(300, Math.min(420, this.breite * 0.28)), this.blIssue(),
      { leer: "Klick auf ein Issue zeigt hier, worum es geht.", ziel: "Fertig, wenn", auf: "Auf GitHub öffnen" }));
  }

  // --- Rahmen ----------------------------------------------------------------------------------------
  kopfzeile(t) {
    const { ansicht, zahl } = stand(), zeige = (_e, cx) => { merke(this.breite >= 1200 ? { ticket: true } : { ticketTrotzdem: true }); this.ticketSchalten(); cx.notify(); };
    return h_flex().size_full().pl(84).pr(10).gap(10).items_center().bg(t.chrome)
      .on_size_change((g, cx) => { const b = g.width / (settings()?.zoom || 1); if (this.gemessen && Math.abs(b - this.breite) <= 1) return;
        Object.assign(this, { breite: b, gemessen: true }); this.ticketSchalten(); cx.notify(); })
      .child(h_flex().flex_none().p(2).gap(2).rounded(9).border(1).border_color(t.border).bg(t.hover).children(ANSICHTEN.map(([id, name, kuerzel]) => h_flex().id(`lw-k-${id}`)
        .h(24).px(10).gap(7).items_center().rounded(7).cursor_pointer().text_size(12).font_semibold().hover(s => s.text_color(t.foreground))
        .text_color(id === ansicht ? t.foreground : t.muted).when(id === ansicht, el => el.bg(t.selected)).on_click(() => zeigen(id)).child(name)
        .when(id === "entscheidungen" && zahl > 0, el => el.child(div().px(6).rounded(8).bg(t.blocked).text_color(t.background).text_size(10.5).child(String(zahl))))
        .child(div().text_size(10.5).text_color(t.dim).child(kuerzel)))))
      .child(div().flex_1().min_w(0).truncate().text_size(12).text_color(t.muted).child(ansicht === "klassisch" ? "Ein Klick links führt zurück" : ""))
      .when(ansicht === "klassisch" && this.ticketAn === false, el => el.child(this.knopf(t, "lw-t-an", "Ticket zeigen", zeige)))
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
      .on_click((_e, cx) => { merke({ ziel: { ...zielVon(e), adresse: e.adresse } }); Object.assign(this, { auswahl: false, grund: "" }); this.eingabe.focus(); cx.notify(); })
      .child(this.punkt(t, lage(e).art)).child(div().flex_none().text_size(13).font_semibold().text_color(t.foreground).child(e.projekt))
      .child(div().flex_1().min_w(0).truncate().text_size(11.5).text_color(t.muted).child([e.sitzung && e.rechner, lage(e).text].filter(Boolean).join(" · ")));
    return v_flex().id("lw-empfaenger").w_full().max_h(260).p(6).rounded(10).border(1).border_color(t.border).bg(t.raised).overflow_y_scrollbar()
      .children(empfaenger(alle, this.rechnerJson, machines(), this.zuordnung).map(zeile));
  }

  gespraech(t, n, alle) {
    const s = alle.find(s => s.address === n.adresse), g = antwortFuer(n, this.gelesen, stand().antwort), st = nachrichtStand(n, s, g);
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

  // Esc: die Tastatur geht an die Bühne oder die Sitzung. Bis die Bühne sie nimmt, bleibt sie im Feld, nie bei einer verdeckten Sitzung.
  verlassen(cx) {
    this.auswahl = false;
    if (stand().ansicht !== "klassisch") merke({ ruf: Date.now() });
    else { const pane = focused()?.pane; this.eingabe.blur(); if (pane) run("pane.focus", { pane }); }
    cx.notify();
  }

  // Der Layoutblock wächst mit dem Inhalt. Gemeldet werden Fensterpixel, das Layout rechnet wie der Mod ohne Zoom.
  groesse(g, cx) {
    const zoom = settings()?.zoom || 1, px = Math.ceil(g.height / zoom), breite = g.width / zoom;
    if (Math.abs(breite - this.breite) > 1) { this.breite = breite; cx.notify(); }
    if (px > 0 && px !== this.hoehe) { this.hoehe = px; run("layout.resize", { id: "leitstand-leiste", px }); }
  }

  leiste(t, alle) {
    const e = this.empfaenger(alle), l = e && lage(e), { nachricht: n, offen } = stand(), wartet = this.unterwegsZumLeitstand();
    const hinweis = this.grund || (e ? `${e.sitzung ? `${e.rechner} · ` : ""}${l.text}` : "Kein Leitstand läuft, und die Rechnerliste zum Starten fehlt.");
    return v_flex().id("lw-leiste").flex_none().w_full().px(18).pt(10).pb(12).gap(8).border_t(1).border_color(t.border).bg(t.surface)
      .on_size_change((g, cx) => this.groesse(g, cx))
      .when(Boolean(n) && offen, el => el.child(this.gespraech(t, n, alle))).when(this.auswahl, el => el.child(this.empfaengerAuswahl(t, alle)))
      .child(h_flex().w_full().gap(10).items_center().child(div().flex_none().text_size(13).font_semibold().text_color(t.foreground).child("Leitstand fragen oder beauftragen")).child(this.kappe(t, "⌘L"))
        .child(div().flex_1().min_w(0).truncate().text_size(12).text_color(this.grund ? t.blocked : t.muted).child(hinweis))
        .when(Boolean(n) && !offen, el => el.child(this.knopf(t, "lw-an", "Letzte Antwort zeigen", (_e, cx) => { merke({ offen: true }); this.leseStand = null; cx.notify(); }, "leer"))))
      .child(h_flex().w_full().gap(10).items_center()
        .child(h_flex().id("lw-an-wen").flex_none().max_w(this.breite * 0.35).h(42).px(12).gap(8).items_center().rounded(10).border(1).border_color(t.border).bg(t.raised).cursor_pointer()
          .hover(s => s.bg(t.hover)).on_click((_e, cx) => { this.auswahl = !this.auswahl; this.eingabe.focus(); cx.notify(); }).child(this.punkt(t, l?.art))
          .child(div().min_w(0).truncate().text_size(13).font_semibold().text_color(t.foreground).child(e ? `An Leitstand ${e.projekt}` : "Kein Empfänger"))
          .child(div().flex_none().text_size(11).text_color(t.dim).child(this.auswahl ? "▴" : "▾")))
        .child(div().flex_1().min_w(0).on_key_down((e, cx) => { if (e.key === "escape") this.verlassen(cx); })
          .child(Input.new(this.eingabe).w_full().min_w(0).h(42).px(14).rounded(10).border(1.5).border_color(this.schreibt ? t.accent : t.input).bg(t.background)
          .text_size(14).text_color(t.foreground)))
        .when(Boolean(l?.knopf), el => el.child(this.knopf(t, "lw-senden", wartet ? "Wird gesendet …" : `${l.knopf} ⏎`, (_e, cx) => this.abschicken(cx), "voll").h(42).px(16).when(wartet, k => k.opacity(0.5)))));
  }

  schublade(t, p, breite) {
    return v_flex().id("lw-schublade").w(breite).h_full().flex_none().p(20).pb(80).border_l(1).border_color(t.border).bg(t.surface)
      .overflow_y_scrollbar().child(this.details(t, p));
  }

  render() {
    const t = theme();
    if (this.teil === "kopf") return this.kopfzeile(t);
    const alle = this.alle();
    if (this.teil === "ticket") return this.ticketSeite(t, alle);
    if (this.teil === "leiste") return v_flex().size_full().overflow_hidden().bg(t.surface).text_color(t.foreground).child(this.leiste(t, alle));
    const liste = this.stapel(alle), bild = cockpit(alle, liste, this.github, stand().namen ?? {}), p = bild.projekte.find(q => gleicheGruppe(q, this.projekt));
    const rechts = p ? Math.max(330, Math.min(470, this.breite * 0.34)) : 0;
    const seite = stand().ansicht === "entscheidungen" ? this.stapelSeite(t, bild, liste) : stand().ansicht === "backlog" ? this.backlogSeite(t, alle, liste)
      : h_flex().size_full().items_start().child(p ? this.zoomSeite(t, p, this.breite - rechts - 36) : this.cockpitSeite(t, bild, false, this.breite - rechts - 36, p))
        .when(Boolean(p), el => el.child(this.schublade(t, p, rechts)));
    return v_flex().id("openspec-cockpit").size_full().overflow_hidden().bg(t.background).text_color(t.foreground).track_focus(this.h)
      .on_size_change((g, cx) => { const b = g.width / (settings()?.zoom || 1); if (Math.abs(b - this.breite) > 1) { this.breite = b; cx.notify(); } })
      .on_key_down((e, cx) => this.tastendruck(e, cx))
      .child(div().relative().flex_1().min_h(0).w_full().overflow_hidden().child(seite).children(this.hinweis(t)));
  }
}
