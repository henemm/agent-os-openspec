// Leitstand (#1229): Cockpit mit den offenen Themen der Leitstände (#1380), die klassische Ansicht (#1261) oder der Backlog (#1265). Diese Datei zeichnet Kopf, Bühne und Leiste (props.teil).
// Antworten gehen nur auf Klick oder Taste des PO hinaus, und erst nach Ablauf der Frist für „Rückgängig“.
// Die Leiste unten ist das eine Eingabefeld für den Leitstand (#1257); es sendet sofort auf Enter.
import { View, div, svg, image } from "gpui-kit";
import { h_flex, v_flex, InputState, Input, TextView } from "gpui-base";
import { agents, terminals, terminalRows, panes, machines, focused, hc, exec, run, theme, settings, window as fenster, checking, readTextFile, writeTextFile, appHome, home,
  props, shared, setShared, nextCommand, openOverlay } from "herdr";
import { sitzungen, cockpit, beauftragt, auswahl, nachVorn, epicAnzahl, zoomZurueck, ausGithub, tagesbeginn, uhr, ABFRAGE, epicHilfe, standText, projektStand, favoritenSicht, SPUR, spurStand } from "./modell.js";
import { leisteTeile } from "./leiste.js";
import { stapel, lesauftraege, standVon, zustellen, FRIST, dauer } from "./entscheidungen.js";
import { empfaenger, empfaengerVon, lage, start, senden, doppelt, gehoert, antwortVom, endgueltig, antwortFuer, standVon as nachrichtStand } from "./gespraech.js";
import { ISSUE_ABFRAGE, issueRepos, issueSuche, ergebnis, issueLage, ticketLage, bildVon, ticketProjekt, ticketSichtbar, gewaehlteSitzung,
  verlaufNeu, verlaufErfassen, verlaufZiel, issueOrt, sitzungsTicket, spalteZustand, ticketKnopf, istLeitstand, issueFaellig, githubFaellig, standLage } from "./issue.js";
import { repoZwischenspeicher, zielVon, gleicheGruppe, anzeigeSetzen, ortVon, anzeigeName } from "./projekte.js";
import { rolleAus } from "./leitstand.js";
import { ABFRAGE as BACKLOG, restAbfrage, ausGithub as backlogAus, anhaengen, gliedern, auswertung, filtern, alleIssues, VERTEILUNGEN, auswahl as blAuswahl, fortschritt, hinweiseFuer, REIHENFOLGE as RF, epicIds, teileAbfrage, teileAus, dateiAus, idAbfrage, idsAus, schrittIds, aenderung } from "./backlog.js";
import * as rf from "./reihenfolge.js";
import { balken } from "./balken.js";
import { suchliste, sitzungsName, wartestelleSitzung, leseVerweis, verlinkeVerweise } from "./sitzung.js";
import { handleLink } from "./link.js";
import { bildklick, MARKE as BILD_MARKE } from "./bildklick.js";
import { zeilen as auslastungZeilen, merken, marke } from "./auslastung.js";
import { kartenmodell, briefingkarte } from "./karte.js";
import { pruefen, antworten as grundlageAntworten } from "./grundlage.js";
import { zeilen as themenZeilen, nachfragenText, wahlText, keineText, wegKennung, andersText, lesen as themenLesen, gleichesTicket, leitstandFuer } from "./themen.js";
import * as fd from "./fuerdich.js";
import { ansicht, speicherName, grossMasse, umschalten, sendeText, BILD_HOECHSTENS } from "./thema.js";

const MERKE = "openspec.leitstand", ANSICHTEN = [["cockpit", "Cockpit", "⌘1"], ["klassisch", "Klassisch", "⌘2"], ["backlog", "Backlog", "⌘3"]];
const SPRUNG_FRIST = 400; // so lange kann die App nach einem eigenen Sprung noch den alten Fokus melden (#1707)
const ICON = "mods/workspace-chrome/", START_FRIST = 90000, BILDER = "openspec-bilder";
// Gibt die Bildmaße aus, weil die App ein Bild ohne Höhe nicht zeigt. Werte kommen nur als $1 (Pfad bei GitHub), $2 (Dateiname) und $3 (Ordner) hinein.
const BILD_LADEN = 'mkdir -p "$3" && find "$3" -type f -mtime +14 -delete; [ -s "$3/$2" ] || '
  + '{ gh api -H "Accept: application/vnd.github.raw" "$1" > "$3/$2.tmp" && mv "$3/$2.tmp" "$3/$2"; } && sips -g pixelWidth -g pixelHeight "$3/$2"';
// Reihenfolge (#1266): $1 Inhalt, $2 sha (leer: neue Datei), $3 Repo, $4 Pfad, $5 Zweig; fehlt der Zweig, wird er einmal vom Hauptstand angelegt.
const RF_LESEN = `repos/${RF.repo}/contents/${RF.pfad}?ref=${RF.zweig}`;
const RF_SCHREIBEN = 'p() { gh api -X PUT "repos/$3/contents/$4" -f message="Backlog-Reihenfolge (#1266)" -f branch="$5" '
  + '-f content="$(printf %s "$1" | base64 | tr -d "\\n")" ${2:+-f sha="$2"} --jq .content.sha; }; p "$@" || { [ -z "$2" ] '
  + '&& gh api "repos/$3/git/refs" -f ref="refs/heads/$5" -f sha="$(gh api "repos/$3/commits/HEAD" --jq .sha)" >/dev/null && p "$@"; }';
// Alle thema.json (#1379) eines Rechners als [{ schluessel, text, live }]; eine unlesbare Datei kommt mit text null (#1380).
// #1502: Je offenem Thema mit offenem (oder fehlendem) Vorschlag der Live-Zustand per `hc get` (höchstens 5 s): bei Wartestelle
// {state, turn, status} der Arbeitssitzung, sonst {state, rolle} des ablegenden Leitstands; scheitert es, live null (themen.js wartetAufPO).
const THEMEN_LESEN = ["import json, os, pathlib, shutil, subprocess", "w = pathlib.Path(os.environ.get('OPENSPEC_THEMEN_DIR') or pathlib.Path.home() / '.openspec/themen')",
  "hc = os.environ.get('HC') or shutil.which('hc') or str(pathlib.Path.home() / '.local/bin/hc')",
  "def t(p):", "    try: return p.read_text(encoding='utf-8')", "    except (OSError, UnicodeDecodeError): return None",
  "def hole(a):", "    try:", "        r = subprocess.run([hc, 'get', a, '--json'], capture_output=True, text=True, timeout=5)",
  "        g = json.loads(r.stdout) if r.returncode == 0 else None", "    except Exception: return None",
  "    return g if isinstance(g, dict) else None",
  "def feld(g, k): return g.get(k) if isinstance(g.get(k), dict) else {}",
  "def live(s):", "    try: d = json.loads(s)", "    except Exception: return None",
  "    if not isinstance(d, dict) or d.get('zustand') != 'offen' or d.get('vorschlag') not in (None, 'offen'): return None",
  "    ws = feld(d, 'wartestelle'); a = ws.get('adresse') if ws else d.get('leitstand')",
  "    g = hole(a) if isinstance(a, str) and a else None", "    if g is None: return None",
  "    if ws: return {'state': g.get('state'), 'turn': g.get('turn'), 'status': feld(g, 'status').get('state')}",
  "    return {'state': g.get('state'), 'rolle': feld(g, 'labels').get('openspec.rolle')}",
  "def eins(p):", "    s = t(p)", "    return {'schluessel': p.parent.name, 'text': s, 'live': live(s) if s is not None else None}",
  "print(json.dumps([eins(p) for p in sorted(w.glob('*/thema.json'))]))"].join("\n");
// Ein Bild aus dem Themenordner (#1394), lokal per Kopie, sonst per `hc exec --on` vom Rechner des Leitstands (Base64), höchstens $6 Byte.
// Schlüssel „-“ (#1784): der Bildspeicher von „Für dich“. `touch`: Gezeigtes fällt nicht unter das Aufräumen nach 14 Tagen.
// $1 Rechner ("" = dieser Mac), $2 Schlüssel, $3 Datei (bilder/…), $4 Name im Bildspeicher, $5 Bildspeicher, $6 Höchstgröße, $7 BILD_FERN.
const BILD_FERN = 'q="${OPENSPEC_THEMEN_DIR:-$HOME/.openspec/themen}/$1/$2"; [ "$1" = - ] && q="$HOME/.openspec/fuer-dich/bilder/$2"; [ -f "$q" ] && [ $(wc -c < "$q") -le "$3" ] && base64 < "$q"';
const BILD_HOLEN = 'mkdir -p "$5" && find "$5" -type f -mtime +14 -delete; [ -s "$5/$4" ] || { if [ -z "$1" ]; then '
  + 'q="${OPENSPEC_THEMEN_DIR:-$HOME/.openspec/themen}/$2/$3"; [ "$2" = - ] && q="$HOME/.openspec/fuer-dich/bilder/$3"; [ -f "$q" ] && [ $(wc -c < "$q") -le "$6" ] && cp "$q" "$5/$4.tmp"; '
  + 'else PATH="$HOME/.local/bin:$PATH" hc exec --on "$1" -- sh -c "$7" sh "$2" "$3" "$6" | base64 -d > "$5/$4.tmp"; fi '
  + '&& [ -s "$5/$4.tmp" ] && [ $(wc -c < "$5/$4.tmp") -le "$6" ] && mv "$5/$4.tmp" "$5/$4" || { rm -f "$5/$4.tmp"; exit 1; }; } '
  + '&& touch "$5/$4" && sips -g pixelWidth -g pixelHeight "$5/$4"';
const maschineVon = a => (a?.includes("/") ? a.slice(0, a.lastIndexOf("/")) : ""); // "" = dieser Mac
const graphql = async q => {
  const r = await exec("gh", ["api", "graphql", "-H", "GraphQL-Features: sub_issues", "-f", `query=${q}`], { timeout: 30000 });
  if (r?.code !== 0) throw new Error(r?.stderr || "gh");
  return r.stdout;
};
const stand = () => {
  const s = { ...shared(MERKE) };
  return { ...s, ansicht: ANSICHTEN.some(([id]) => id === s.ansicht) ? s.ansicht : "cockpit" }; // „beide“ bis 4.84, „entscheidungen“ bis 4.110 (#1380)
};
// GitHub-Ziel je Arbeitskopie aus <Wurzel>/.git/config auf dem Rechner der Sitzung, je Wurzel einmal gelesen (#1264).
let gitStand = 0; // zählt fertige Lesevorgänge, jede Ansicht zeichnet danach neu
const GIT = repoZwischenspeicher(async (pfad, rechner) => {
  try { return await readTextFile(pfad, { on: rechner || null }); } finally { gitStand += 1; }
});
// Offenes Thema der Bühne (#1394, geteilter Merker `thema`), nur in der Übersicht; sonst null.
const themaAuf = () => { const s = stand(); return s.ansicht === "cockpit" && s.thema?.schluessel ? s.thema : null; };
const merke = neu => { if (Object.entries(neu).some(([k, v]) => stand()[k] !== v)) setShared(MERKE, { ...stand(), ...neu }); };
// `ruf` holt die Tastatur zur Bühne; in „Klassisch“ bekommt sie die Sitzung.
const zeigen = (ansicht, pane = focused()?.pane) => {
  const klassisch = ansicht === "klassisch";
  merke({ ansicht, ruf: Date.now() });
  run("layout.select", { stack: "leitstand", child: klassisch ? "arbeit" : "buehne" });
  if (klassisch && pane) run("pane.focus", { pane });
};
const oeffnen = s => (s.pane ? zeigen("klassisch", s.pane) : run("terminal.peek", { terminal: s.address }));
// Cockpit-Text (#1652): ein Klick auf `http://sitzung/<repo>/<ticket>` zeigt die Sitzung wie im Terminal, andere Links öffnet das System.
const markdown = (id, s) => TextView.markdown(id, verlinkeVerweise(s).replace(/\n(?!\n)/g, "  \n")).raw_html(false).selectable(true)
  .on_link_click((url, cx) => (leseVerweis(url) ? handleLink({ link: { kind: "url", raw: url, url } }) : cx.open_url(url)));

export default class OpenspecCockpit extends View {
  init(_props, cx) {
    Object.assign(this, { teil: props()?.teil ?? "buehne", lesen: {}, unterwegs: new Set(), weg: new Set(), spaeter: {}, vorn: null,
      gesendet: [], meldung: "", anders: null, projekt: null, zoom: null, filter: null, jetztAlle: null, github: null, ghFehler: false, rechnerJson: null, auslastung: null, auslastungLetzter: {}, auslastungZeit: 0,
      breite: 1300, epicsAuf: {}, fokus: null, ruf: null, issues: {}, bilder: {}, hoehe: null,
      rolle: null, zuordnung: {}, schreibt: false, auswahl: false, grund: "", gelesen: null, leseStand: null, leseBis: 0,
      bl: { github: null, fehler: false, um: 0, stand: 0, laedt: false, sichtbar: false, filter: {}, auf: {}, alle: null, wahl: null, projekt: null,
        datei: null, sha: null, teile: {}, rfGeladen: false, vorlaeufig: null, speichert: false, letzte: null, nachricht: null, zieh: null, ziel: null, epicWahl: null, projekte: [] } });
    this.h = cx.focus_handle();
    Object.assign(this, { verlauf: verlaufNeu(), gesehen: null, sprung: 0 }); // gezeigte Sitzungen, zuletzt gesehener Fokus, Zeit des letzten Sprungs (#1707)
    Object.assign(this, { themen: { zeit: {}, roh: {} }, themaVorn: null, vorbelegt: stand().vorbelegung?.um ?? null }); // Themen der Leitstände (#1380)
    this.themaWeg = new Set(); // #1502: im Cockpit beantwortete Themenzeilen (wegKennung), sofort ausgeblendet
    Object.assign(this, { gemerkt: {}, orte: {} }); // je Sitzung: zuletzt bestätigtes Ticket samt Zweig, gelesener Ort (Zweig, Workflow, eigene Arbeitskopie) (#1367)
    const buehne = this.teil === "buehne", leiste = this.teil === "leiste";
    if (buehne) {
      this.feld = InputState.new({ placeholder: "Deine Antwort, Enter sendet" });
      this.feld.on("submit", (_e, cx) => {
        const x = this.stapel().find(e => e.id === this.anders), text = this.feld.value().trim();
        if (x && text) this.antworten(x, { text }, cx);
      });
      this.themaFeld = InputState.new({ placeholder: "Nachfragen, widersprechen oder eigene Idee …" });
      this.themaFeld.on("submit", (_e, cx) => this.themaEnter?.(cx)); // nur der getippte Text, nie eine Möglichkeit (#1394)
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
    if (this.teil === "offen") { // „Noch offen“ (#1780) zeichnet nur, was der Kopf liest
      cx.timer.every(500, cx => { const l = stand().offenListe; if (l !== this.offenGezeigt) { this.offenGezeigt = l; cx.notify(); } });
      return;
    }
    if (this.teil === "kopf") {
      Object.assign(this, { offene: {}, offenLauf: {} });
      if (!globalThis.openspecLeitstandGestartet) zeigen("cockpit"); // einmal je App-Lauf, nicht nach jedem Neuladen des Mods
      globalThis.openspecLeitstandGestartet = true;
      cx.timer.every(250, () => this.bildOeffnen()); // Lupe unter Bildern (#1693)
      cx.timer.every(500, cx => { this.leisteSchalten(); this.offenTakt(cx); const neu = this.zieleNeu(); if ((this.gemessen && this.ticketSchalten()) || neu) cx.notify(); });
      this.rechnerLesen(cx);
      cx.timer.every(60000, cx => this.rechnerLesen(cx));
      cx.timer.every(2000, cx => this.sucheSchreiben(cx)); // Kopfzeile: immer sichtbar (#1652)
      return;
    }
    this.rechnerLaden(cx);
    if (buehne) this.eigenenNamenLesen(cx);
    cx.timer.every(60000, cx => { if (fenster()?.visible) this.rechnerLaden(cx); });
    cx.timer.every(30000, cx => { if (fenster()?.visible) cx.notify(); });
    if (this.teil === "ticket") return this.ticketStarten(cx);
    if (leiste) {
      cx.timer.every(500, cx => { this.vorbelegen(cx); merke({ entwurf: this.eingabe.value() }); });
      cx.timer.every(2000, cx => { this.startPruefen(cx); if (fenster()?.visible) this.antwortLesen(cx); this.gitPruefen(cx); });
      return;
    }
    this.githubLaden(cx);
    cx.timer.every(60000, cx => { if (fenster()?.visible) this.githubLaden(cx); });
    cx.timer.every(500, cx => { this.fokusPruefen(); this.issueLaden(cx); this.backlogPruefen(cx); });
    cx.timer.every(2000, cx => { if (fenster()?.visible) { this.bildschirmeLesen(cx); this.themenLaden(cx); this.themaPruefen(cx); } this.namenMerken(this.bild());
      this.gitPruefen(cx); });
  }

  // So nennt ein Leitstand diesen Rechner in einer Wartestelle (#1652); ohne Antwort bleibt der Name leer.
  eigenenNamenLesen(cx) {
    cx.spawn(async cx => {
      try {
        const r = await exec("hostname", ["-s"], { timeout: 5000 });
        this.eigenerName = r?.code === 0 ? r.stdout.trim() : "";
      } catch { this.eigenerName = ""; }
      cx.notify();
    });
  }

  // Klick auf die Lupe unter einem Bild: Großansicht öffnen, dann die Marke löschen (das ist die Quittung).
  bildOeffnen() {
    const kurz = a => !panes().some(p => p.terminal === a) && Boolean(terminalRows(a, 0, 1)); // gezeigt, aber in keinem Tab
    const k = bildklick(terminals(), { aktiv: fenster()?.active, terminal: focused()?.terminal, kurz }, this.bildZuletzt);
    if (!k) return;
    this.bildZuletzt = k.n;
    try {
      openOverlay({ mod: "openspec-bild", kind: "dialog", width: 1, height: 1, props: { terminal: k.adresse, start: k.start } });
    } catch { return; } // ohne Quittung meldet sich die Lupe selbst
    hc(["label", k.adresse, `${BILD_MARKE}=`]).catch(() => {});
  }

  // Rechnernamen für die Kopfzeile, die sonst nichts liest.
  rechnerLesen(cx) {
    cx.spawn(async () => {
      try {
        const d = JSON.parse(await readTextFile(`${appHome()}/mods/openspec-cockpit/installation.json`) ?? "{}").dirigent ?? {};
        const pfad = (d.pfad || ".openspec/dirigent/rechner.json").replace(/[^/]*$/, "rechner.json");
        this.rechnerJson = await readTextFile(d.rechner ? pfad : `${home()}/${pfad}`, { on: d.rechner ?? null });
      } catch { /* dann die Namen aus der Adresse */ }
    });
  }

  // Einträge der Befehlssuche (#1652) in den Mod openspec-sitzung, nur bei geändertem Inhalt.
  sucheSchreiben(cx) {
    if (checking() || this.sucheLaeuft) return;
    this.sucheLaeuft = true;
    cx.spawn(async () => {
      try {
        const pfad = `${appHome()}/mods/openspec-sitzung/mod.json`;
        const palette = suchliste(terminals(), { repoVon: GIT.repo, rechnerJson: this.rechnerJson, agenten: agents() });
        const neu = JSON.stringify({ place: "none", title: "Sitzung", palette }), alt = await readTextFile(pfad);
        if (alt !== neu) await writeTextFile(pfad, neu, alt);
      } catch { /* nächster Takt */ } finally { this.sucheLaeuft = false; }
    });
  }

  // Jede gezeigte Kopie bekommt jeden Befehl: Der Kopf schaltet um, Bühne und Leiste holen sich nur die Tastatur.
  befehl(name) {
    const ansicht = ANSICHTEN.some(([id]) => id === name);
    if (this.teil === "kopf") { if (ansicht) zeigen(name); else if (name === "zurueck") this.springen(-1); else if (name === "vor") this.springen(1); return; }
    if (this.teil === "leiste") { if (name === "fragen" || name === "focus") this.eingabe.focus(); return; }
    if (this.teil === "offen") return;
    if (this.teil === "ticket") return; // die Leiste nimmt der Sitzung nie die Tastatur
    if (name === "focus" || (ansicht && name !== "klassisch")) this.h.focus();
  }

  // Verlauf der in „Klassisch“ gezeigten Sitzungen (#1707); Vorschauen ohne eigenes Fenster und der Fokus im Eingabefeld zählen nicht.
  // Kurz nach einem eigenen Sprung wird nichts erfasst.
  verlaufPruefen() {
    const jetzt = focused()?.terminal ?? null;
    if (stand().ansicht !== "klassisch" || !jetzt || jetzt === this.gesehen || Date.now() - this.sprung < SPRUNG_FRIST) return;
    this.gesehen = jetzt;
    if (panes().some(p => p.terminal === jetzt)) this.verlauf = verlaufErfassen(this.verlauf, { key: jetzt });
  }

  // Im Takt: erfasst und meldet, ob die Knöpfe neu zu zeichnen sind (anderes Ziel, neuer Name, Sitzung geschlossen).
  zieleNeu() {
    this.verlaufPruefen();
    const ziele = JSON.stringify([-1, 1].map(schritt => this.sprungZiel(schritt))), neu = ziele !== this.ziele;
    this.ziele = ziele;
    return neu;
  }

  // Ziel in Richtung `schritt` samt Fenster und Name, sonst null. Kurz nach einem Sprung gilt dessen Ziel als gezeigt.
  sprungZiel(schritt) {
    const alle = terminals(), felder = new Map(panes().map(p => [p.terminal, p.pane])), lebend = a => alle.find(t => t.address === a && t.state === "live");
    const aktuell = Date.now() - this.sprung < SPRUNG_FRIST ? this.verlauf.liste[this.verlauf.pos]?.key : focused()?.terminal;
    const z = verlaufZiel(this.verlauf, schritt, { lebt: a => Boolean(felder.get(a) && lebend(a)), aktuell });
    return z && { pos: z.pos, pane: felder.get(z.eintrag.key), name: sitzungsName(lebend(z.eintrag.key)) };
  }

  // ⌘Ö und ⌘Ä oder die Knöpfe < und >: nur in „Klassisch“, ohne Ziel wirkungslos.
  springen(schritt) {
    if (stand().ansicht !== "klassisch") return;
    this.verlaufPruefen(); // ein Wechsel seit dem letzten Takt zählt mit
    const z = this.sprungZiel(schritt);
    if (!z) return;
    Object.assign(this, { verlauf: { ...this.verlauf, pos: z.pos }, gesehen: null, sprung: Date.now() });
    run("pane.focus", { pane: z.pane });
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
        const pfad = (d.pfad || ".openspec/dirigent/rechner.json").replace(/[^/]*$/, "rechner.json");
        this.rechnerJson = await readTextFile(d.rechner ? pfad : `${home()}/${pfad}`, { on: d.rechner ?? null });
        anzeigeSetzen(this.rechnerJson); // Anzeigenamen der Projektgruppen (#1264)
      } catch { /* Projekte dann nur nach Ordner */ }
      try { this.rolle = rolleAus(await readTextFile(`${home()}/.config/herdr-core/leitstand-agent.json`)); } catch { this.rolle = null; }
      try { this.zuordnung = JSON.parse(await readTextFile(`${appHome()}/mods/openspec-leitstand/installation.json`) ?? "{}").maschinen ?? {}; } catch { this.zuordnung = {}; }
      cx.notify();
    });
    this.auslastungMessen(cx);
  }

  // Auslastung der Rechner (#1262) in eigenem Lauf, damit die Messung (bis 60 s, Zusatzrechner bis 20 s je Rechner, #1370) nichts aufhält; nie zwei zugleich.
  auslastungMessen(cx) {
    if (this.messt) return;
    this.messt = true;
    cx.spawn(async cx => {
      try {
        const pfad = JSON.parse(await readTextFile(`${appHome()}/mods/openspec-cockpit/installation.json`) ?? "{}").auslastung;
        const m = pfad ? JSON.parse((await exec("python3", [pfad], { timeout: 60000 })).stdout) : null;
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
      if (neu) this.githubUm = Date.now(); // Uhrzeit für „Stand von …“ (#1367)
      this.github = neu ?? this.github;
      cx.notify();
    });
  }

  // Issue einer Frage; null, wenn sie zu keinem gehört oder kein Repo bekannt ist (#1367 AC-2).
  issueVon(x, nr = x.ticket) { return issueOrt(x, nr, this.rechnerJson, this.github?.repos); } // Reihenfolge aus der Einstellung, sonst das Repo der Gruppe

  // Ticket-Leiste (#1278): echte Repo-Namen einmal, dann nur das Issue der gewählten Sitzung.
  ticketStarten(cx) {
    this.githubLaden(cx);
    cx.timer.every(60000, cx => { if (fenster()?.visible && githubFaellig({ github: this.github, leitstand: istLeitstand(this.ticketZiel(this.alle()).s) })) this.githubLaden(cx); });
    cx.timer.every(500, cx => { this.waehlen(cx); this.issueLaden(cx); this.gitPruefen(cx); });
    cx.timer.every(2000, cx => { if (fenster()?.visible && istLeitstand(this.ticketZiel(this.alle()).s)) this.bildschirmeLesen(cx); }); // Fragen für „Stand des Projekts“ (#1367)
  }

  // Gewählte Sitzung der Ticket-Leiste (#1278); im Eingabefeld bleibt die zuletzt gewählte. Sie meldet dem Kopf `ticketArt`
  // („da“, „offen“, „leer“) samt `ticketFuer` (Adresse); bei „leer“ klappt er die Spalte weg, bei „offen“ ist sie sichtbar (#1367).
  // Gemerkt wird je Sitzung das zuletzt bestätigte Ticket samt Zweig, erst wenn Zweig und Workflow gelesen sind (F009).
  waehlen(cx) {
    const s = this.gewaehlteOderZu(this.alle());
    if ((s?.address ?? null) !== this.gewaehlt) { this.gewaehlt = s?.address ?? null; cx.notify(); }
    if (s && !s.zu) this.ortLaden(s, cx);
    if (s) this.fuerDichLaden(s, cx);
    const w = s && !s.zu ? this.ticketWahl(s) : null;
    if (w) this.gemerkt = w.gemerkt;
    const art = this.fuerDich(s).zeigen ? "da" : s?.zu ? "leer" : spalteZustand({ s, wahl: w, bereit: this.github || this.ghFehler, ortGeladen: Boolean(s && this.orte[s.address]?.ort) });
    merke({ ticketArt: art, ticketFuer: focused()?.terminal ?? s?.address ?? "keine" });
  }

  // Links unter „Noch offen“ gewählte geschlossene Sitzung (#1780), bis der PO eine andere anklickt; sonst die Sitzung im Fokus.
  gewaehlteOderZu(alle) {
    const w = stand().offenWahl, fokus = focused()?.terminal ?? null;
    return w && (!fokus || fokus === w.fokus) ? { address: w.adresse, name: w.name, zu: true } : gewaehlteSitzung(fokus, this.gewaehlt, alle);
  }

  // Ticket einer Sitzung (#1367), Rangfolge in ticketKandidaten (issue.js); nur ein Ticket, das es gibt.
  ticketWahl(s) {
    return sitzungsTicket(s, { ort: this.orte[s.address]?.ort, gemerkt: this.gemerkt, issues: this.issues, issueVon: (x, nr) => this.issueVon(x, nr),
      getrennt: this.ghFehler && !this.github });
  }

  // Zweig und Workflow der gewählten Sitzung (#1367), vom Rechner der Sitzung gelesen, höchstens einmal je Minute.
  ortLaden(s, cx) {
    const o = (this.orte[s.address] ??= { um: 0 }), cwd = s.terminal?.cwd, schnitt = s.address.lastIndexOf("/");
    if (o.laedt || Date.now() - o.um < 60000) return;
    if (!cwd) return Object.assign(o, { ort: {}, um: Date.now() });
    o.laedt = true;
    cx.spawn(async cx => {
      let ort = null;
      try { ort = await ortVon(pfad => readTextFile(pfad, { on: schnitt > 0 ? s.address.slice(0, schnitt) : null }), cwd); } catch { ort = null; }
      Object.assign(o, { ort: ort ?? o.ort ?? {}, um: Date.now(), laedt: false });
      cx.notify();
    });
  }

  // Ablage „Für dich“ der gewählten Sitzung (#1779), vom Rechner der Sitzung, alle zwei Sekunden; bei einem Fehler bleibt der letzte Stand.
  fuerDich(s) { return fd.gliedern((s && this.ablagen?.[s.address]?.liste) || [], Date.now()); }
  fuerDichLaden(s, cx) {
    const a = ((this.ablagen ??= {})[s.address] ??= { um: 0, liste: [], haken: 0, fehler: "" }), haken = a.haken, r = maschineVon(s.address);
    if (a.laedt || Date.now() - a.um < 2000 || !fenster()?.visible || stand().ansicht !== "klassisch") return;
    a.laedt = true;
    cx.spawn(async cx => {
      try {
        const roh = await readTextFile(`${r ? "" : `${home()}/`}.openspec/fuer-dich/${fd.ablageName(s.address)}.json`, { on: r || null });
        const liste = roh === a.roh || haken !== a.haken ? null : fd.lesen(roh); // während des Lesens abgehakt: dieser Stand ist überholt
        if (liste) { Object.assign(a, { roh, liste }); cx.notify(); }
        this.fuerDichBilder(a.liste, r, cx);
      } catch { /* nicht erreichbar */ } finally { Object.assign(a, { laedt: false, um: Date.now() }); }
    });
  }

  // Bilder an den Karten (#1784) in den Bildspeicher holen: nach einem Fehler nach einer Minute erneut, sonst täglich auffrischen.
  fuerDichBilder(liste, rechner, cx) {
    const um = (this.bildUm ??= {}), jetzt = Date.now();
    for (const { datei } of liste.flatMap(e => fd.bilder(e, jetzt))) {
      if (this.bilder[datei] === "laedt" || jetzt - (um[datei] ?? 0) < (this.bilder[datei] === "fehlt" ? 60000 : 86400000)) continue;
      um[datei] = jetzt;
      this.themaBildLaden({ rechner, schluessel: "-" }, datei, datei, cx, true);
    }
  }

  fuerDichHaken(s, e, cx) {
    const a = this.ablagen[s.address], r = maschineVon(s.address);
    a.haken += 1;
    cx.spawn(async cx => {
      let liste = null;
      try {
        const x = await exec("python3", ["-c", fd.HAKEN, fd.ablageName(s.address), e.id, e.abgehakt ? "0" : "1"], { on: r || null, timeout: 20000 });
        liste = x?.code === 0 ? fd.lesen(x.stdout) : null;
      } catch { liste = null; }
      a.haken += 1;
      Object.assign(a, liste ? { liste, roh: undefined, fehler: "" } : { fehler: e.id });
      if (liste) merke({ offenNeu: Date.now() }); // links sofort neu zählen (#1780)
      cx.notify();
    });
  }

  // Was die Ticket-Leiste zeigt: immer das Ticket der gewählten Sitzung (#1707).
  ticketZiel(alle) {
    const s = this.gewaehlteOderZu(alle), w = s && !s.zu ? this.ticketWahl(s) : null;
    return { i: w?.i ?? null, liste: w?.liste ?? [], getrennt: Boolean(w?.getrennt), s, projekt: ticketProjekt(s) };
  }

  // Lädt das Issue der Backlog-Wahl oder der gewählten Sitzung (#1278), höchstens einmal je Minute, nach einem Fehler nach 15 Sekunden.
  issueLaden(cx) {
    const { ansicht } = stand(), bereit = this.github || this.ghFehler; // erst die echten Repo-Namen; die Leiste prüft auch ausgeblendet (#1367)
    const fall = this.teil === "ticket" ? ansicht === "klassisch" && bereit && "ticket" : ansicht === "backlog" && "backlog";
    if (!fenster()?.visible || !fall) return;
    if (fall === "ticket") { // die möglichen Tickets bis zum gezeigten (#1367)
      const z = this.ticketZiel(this.alle()), bis = z.liste.indexOf(z.i);
      return [...(bis < 0 ? z.liste : z.liste.slice(0, bis + 1)), z.i].forEach(k => this.issueHolen(k, cx));
    }
    this.issueHolen(this.blIssue(), cx);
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
        g[x.id] = { daten, roh, erreichbar, um: Date.now() }; // roh: Briefing (#1344)
        cx.notify();
      });
    }
    for (const b of g[x.id]?.daten?.bilder ?? []) { const r = bildVon(b?.url); if (r) this.bildLaden(r, cx); } // Vorschaubilder (#1343)
    for (const t of g[x.id]?.daten?.tickets ?? []) this.issueHolen(this.issueVon({ repo: t.repo }, String(t.nr)), cx);
  }

  // Kartenmodell nur für abgelegte Entscheidungen; ohne Grundlage-Label wie fehlend (AC-7).
  kartenModell(x) {
    const g = this.grundlagen?.[x.id];
    if (x.grundlagePfad && !g?.um) return null; // noch nicht gelesen
    if (!x.label) return x.grundlagePfad ? briefingkarte({ briefing: g.roh ?? null, rechner: x.sitzung.rechner, erreichbar: g.erreichbar ?? true,
      ganz: Boolean(this.ganz?.[x.id]) }) : null; // Briefing zur Freigabe (#1344)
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
    if (!issueFaellig(e, Date.now())) return;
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
    if (an && !b.laedt && !b.speichert && (!b.sichtbar || Date.now() - b.um > 300000)) this.backlogLaden(cx);
    b.sichtbar = an;
  }

  // Ein volles Laden holt auch die Reihenfolge (#1266); eine vorläufige Anzeige gilt bis dahin.
  backlogLaden(cx, rest = null) {
    const b = this.bl;
    b.laedt = true;
    cx.spawn(async cx => {
      let r = null;
      try { r = await exec("gh", ["api", "graphql", "-f", `query=${rest ? restAbfrage(rest.repo, rest.weiter) : BACKLOG}`], { timeout: 30000 }); } catch { r = null; }
      const neu = r?.code === 0 ? (rest ? anhaengen(b.github, r.stdout) : backlogAus(r.stdout)) : null;
      if (neu && !rest) await this.reihenfolgeLaden(neu);
      Object.assign(b, { laedt: false, fehler: !neu }, rest ? {} : { um: Date.now(), vorlaeufig: null }, neu ? { github: neu, stand: Date.now() } : {});
      cx.notify();
    });
  }

  // Datei samt sha und die Teile der geladenen Epics; fehlt eins, bleibt Ändern gesperrt.
  async reihenfolgeLaden(github) {
    const b = this.bl, epics = epicIds(github);
    let d = null, teile = null;
    try { d = await this.rfIo().lesen(); } catch { d = null; }
    try { teile = epics.length ? teileAus(await graphql(teileAbfrage(epics)), epics) : {}; } catch { teile = null; }
    Object.assign(b, { rfGeladen: Boolean(d && teile) }, d ? { datei: d.datei, sha: d.sha } : {}, teile ? { teile } : {});
  }

  // io für reihenfolge.speichern: Datei im Daten-Repo (sha gegen gleichzeitiges Schreiben), Unter-Issues über GraphQL.
  rfIo() {
    const fehler = (text, mehr = {}) => Object.assign(new Error(text), mehr);
    return {
      lesen: async () => {
        const r = await exec("gh", ["api", RF_LESEN, "--jq", "{sha, inhalt: (.content | @base64d)}"], { timeout: 20000 });
        if (r?.code !== 0) { if (/HTTP 404/.test(r?.stderr ?? "")) return { datei: null, sha: null }; throw fehler("lesen"); }
        const d = dateiAus(r.stdout);
        if (!d) throw fehler("unlesbar");
        return d;
      },
      schreiben: async (datei, sha) => {
        const r = await exec("sh", ["-c", RF_SCHREIBEN, "sh", JSON.stringify(datei), sha ?? "", RF.repo, RF.pfad, RF.zweig], { timeout: 40000 });
        if (r?.code === 0) return { sha: r.stdout.trim() || null };
        const e = r?.stderr ?? "";
        throw fehler("schreiben", /HTTP 409/.test(e) || (!sha && /HTTP 422/.test(e)) ? { status: 409 } : {});
      },
      gh: async (art, s) => {
        if (art === "teile") {
          const liste = teileAus(await graphql(teileAbfrage([s.epic])), [s.epic])?.[s.epic];
          if (!liste) throw fehler("teile");
          return liste;
        }
        const k = idsAus(await graphql(idAbfrage(schrittIds(s))), schrittIds(s)), m = k && aenderung(s, k);
        if (!k) throw fehler("ids");
        if (m) await graphql(m);
        return {};
      },
    };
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
    this.amLeitstand = new Set(); // #1378: Sitzungen, deren Frage beim Leitstand liegt
    const jetzt = Date.now(), lebend = new Set(themenZeilen(this.themen?.roh, jetzt, null, this.themaWeg).offen.map(x => x.grundlage)); // #1502
    return stapel(alle, this.lesen, { jetzt, lebend, weg: this.weg, spaeter: this.spaeter, vorn: this.vorn, amLeitstand: this.amLeitstand }).map(x => { // Antworten aus der Grundlage (#1297)
      const g = this.grundlagen?.[x.id]?.daten;
      return x.label && g && !pruefen(g).length ? { ...x, antworten: grundlageAntworten(g) } : x;
    });
  }
  bild(alle = this.alle()) { return cockpit(alle, this.stapel(alle), this.github, stand().namen ?? {}, beauftragt(terminals()), this.amLeitstand); }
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
        if (erg !== "fehler" && this.grundlagen) delete this.grundlagen[x.id]; // #1345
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
    if (!e.is_held && ansicht === "backlog" && this.blTaste(e, m, cx)) return;
    if (e.is_held || m.platform || m.control || m.alt) return;
    if (druck === "escape" && ansicht === "backlog" && (this.bl.wahl || this.bl.projekt)) { Object.assign(this.bl, { wahl: null, projekt: null }); this.h.focus(); cx.notify(); return; }
    if (druck === "escape" && ansicht === "cockpit" && this.projekt && !this.anders) { this.zurueck(cx); return; } // Escape: eine Zoomstufe zurück (#1317)
    if (druck === "escape") { Object.assign(this,{ projekt: null, zoom: null, anders: null, filter: null }); this.bl.filter = {}; this.h.focus(); cx.notify(); return; }
    if (this.anders || themaAuf()) return; // in der Themenansicht gehören Ziffern dem Textfeld (#1394)
    const p = ansicht === "cockpit" && /^[1-9]$/.test(druck) && favoritenSicht(auswahl(this.bild().projekte, this.filter).liste, stand().favoriten).bloecke[Number(druck) - 1]; // nur volle Blöcke (#1373)
    if (p) this.aufschlagen(p, cx);
  }

  // Backlog-Tasten (#1266) über reihenfolge.taste; true = erledigt. Bei offener Epic-Auswahl gehört die Tastatur dem Suchfeld.
  blTaste(e, m, cx) {
    if (this.bl.epicWahl) { if (e.key === "escape") this.epicZu(cx); return true; }
    const key = { up: "ArrowUp", down: "ArrowDown" }[e.key] ?? e.key;
    const a = rf.taste({ key, altKey: Boolean(m.alt), metaKey: Boolean(m.platform), shiftKey: Boolean(m.shift), ctrlKey: Boolean(m.control) }, this.blZustand());
    if (!a) return false;
    this.blAktion(a, cx);
    return true;
  }

  blZustand() {
    const b = this.bl, w = b.wahl;
    return { ansicht: stand().ansicht, projekte: b.projekte, gewaehlt: w ? `${w.repo}#${w.nr}` : null, filter: b.filter, erreichbar: !b.fehler,
      geladen: b.rfGeladen, stand: uhr(b.stand), letzte: b.letzte, speichert: b.speichert };
  }

  // Eine Aktion aus Taste, Knopf, Ziehen oder Epic-Auswahl.
  blAktion(a, cx) {
    const b = this.bl, z = this.blZustand();
    if (a?.art === "gesperrt") b.nachricht = { text: a.meldung };
    if (a?.art === "umordnen") this.blAendern(rf.umordnen(z.projekte, b.datei, a.id, a.platz), cx);
    if (a?.art === "zuordnen") this.blAendern(rf.zuordnen(z.projekte, a.id, a.epic, a.platz), cx);
    if (a?.art === "rueckgaengig") this.blAendern(rf.rueckgaengig(z.projekte, b.datei, b.letzte), cx, true);
    if (a?.art === "epic-waehlen") this.epicWaehlen(a.id);
    else this.h.focus();
    cx.notify();
  }

  // Anzeige sofort, bis zur Antwort keine zweite Änderung; bei Fehler zurück, bei Konflikt oder GitHub-Änderung den wirklichen Stand laden.
  blAendern(plan, cx, zurueck = false) {
    const b = this.bl;
    if (!plan || plan.fehler) { b.nachricht = plan?.fehler ? { text: plan.fehler } : null; return; }
    Object.assign(b, { vorlaeufig: rf.anwenden(b.projekte, b.datei, plan).projekte, speichert: true, nachricht: null });
    cx.spawn(async cx => {
      const r = await rf.speichern(plan, this.rfIo());
      b.speichert = false;
      if (r.ok) b.letzte = zurueck ? null : plan;
      const rueck = cx => this.blAktion(rf.taste({ key: "z", metaKey: true }, this.blZustand()), cx), nochmal = cx => this.blAendern(plan, cx, zurueck);
      b.nachricht = r.meldung ? { text: r.meldung, knopf: r.ok && zurueck ? null : r.knopf, tun: r.ok ? rueck : nochmal }
        : r.neuLaden ? { text: "Nicht alles gespeichert. Du siehst jetzt den wirklichen Stand." } : null;
      if (!r.ok) b.vorlaeufig = null;
      if (r.ok && plan.datei) Object.assign(b, { datei: r.datei, sha: r.sha, vorlaeufig: null });
      else if (r.art !== "fehler") this.backlogLaden(cx);
      cx.notify();
    });
  }

  epicWaehlen(id) {
    this.blSuche?.release();
    this.blSuche = InputState.new({ placeholder: rf.epicAuswahl(this.bl.projekte, id).suchfeld });
    this.blSuche.on("change", (_e, cx) => cx.notify());
    this.bl.epicWahl = { id, projekt: this.bl.projekte.find(p => alleIssues([p]).some(i => `${i.repo}#${i.nr}` === id))?.name };
    this.blSuche.focus();
  }
  epicZu(cx) { this.bl.epicWahl = null; this.blSuche?.release(); this.blSuche = null; this.h.focus(); cx.notify(); }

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
  // #1599: Rechnerart aus der Messung (sonst der letzten), nicht aus festen Namen; ohne Messung das Monitor-Symbol
  rechner(t, name) {
    const linux = (this.auslastung?.rechner?.[name]?.system ?? this.auslastungLetzter?.[name]?.stand?.system) === "linux";
    return svg(`${ICON}${linux ? "server" : "monitor"}.svg`).flex_none().size(13).text_color(t.dim);
  }
  farbe(t, zustand) { return { fertig: t.ansi2, wartet: t.blocked, steht: t.working, laeuft: t.working }[zustand] ?? t.selected; }

  still(t, s) { return div().text_size(12.5).text_color(t.muted).child(s); }
  abschnitt(t, titel, ...kinder) { return v_flex().w_full().gap(6).child(this.label(t, titel)).children(kinder); }
  mdText(t, id, s) {
    return div().w_full().text_size(13).text_color(t.foreground).child(markdown(`lw-${id}`, s));
  }

  // Bausteine eines Issues für „Entscheidungen“, Backlog und die Ticket-Leiste (#1278): Nummer, Projekt, Titel; Epic; letzter Stand.
  issueKopf(t, i, e, auf = "Ganzes Issue öffnen") {
    const d = e.issue, oeffne = (_e, cx) => cx.open_url(d.url);
    return v_flex().w_full().gap(8).items_start().child(this.still(t, `Issue #${d.nr} · ${e.repo ?? i.repos[0]}`))
      .child(div().id("lw-i-titel").w_full().text_size(16).line_height("21px").font_semibold().text_color(t.foreground).cursor_pointer().hover(s => s.opacity(0.75)).on_click(oeffne).child(d.titel))
      .child(this.knopf(t, "lw-i-auf", auf, oeffne));
  }
  // Phase der Sitzung als Spur mit Namen (#1600); ohne bekannte Phase gar nicht.
  phaseBlock(t, s) {
    const n = spurStand(s?.schritt);
    return n < 0 ? [] : [this.abschnitt(t, "Phase", div().text_size(13).text_color(t.foreground).child(s.schritt), this.spur(t, n, "lw-t-spur"))];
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
    if (k.art === "briefing") return k.hinweis ? [this.still(t, k.hinweis)] : [ // #1344
      ...k.abschnitte.map((a, n) => this.abschnitt(t, a.titel, this.mdText(t, `b-${n}`, a.text))), ...(k.voll ? [this.mdText(t, "b-voll", k.voll)] : []),
      h_flex().child(this.knopf(t, "lw-b-umschalten", k.umschalten, (_e, cx) => { (this.ganz ??= {})[x.id] = !this.ganz[x.id]; cx.notify(); }, "leer"))];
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
    if (!k || k.art === "unerreichbar" || k.art === "briefing") return []; // Briefing ohne rechte Spalte (#1344)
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
      .children(this.betroffene(t, x)).children(lage ? [leise(lage)] : [])
      .children(weitere.length ? [block("Weitere genannte Tickets", ...weitere.map(w => leise(`#${w.nr} ${this.issues[w.key]?.issue?.titel ?? issueLage(w, this.issues[w.key]) ?? ""}`)))] : []) // oben, nicht unter dem langen Issue-Text (#1300)
      .children(d ? teile() : []);
  }

  // --- Ticket-Leiste in „Klassisch“ (#1278) -------------------------------------------------------------
  ticketSeite(t, alle) {
    const ziel = this.ticketZiel(alle), { i, projekt } = ziel, e = (i && this.issues[i.key]) ?? {};
    const leit = istLeitstand(ziel.s), lageTicket = ticketLage(i, i ? this.issues[i.key] : undefined), k = e.issue?.kurz;
    const { hinweis, inhalt } = lageTicket; // ohne Ticket keine Meldung, die Spalte klappt weg (#1367)
    const lage = leit ? standLage({ ghFehler: this.ghFehler, github: this.github, um: this.githubUm }) : i ? lageTicket.lage : ziel.getrennt ? "GitHub ist gerade nicht erreichbar." : "";
    const satz = (id, s, gross) => div().id(id).w_full().text_size(gross ? 17 : 13).line_height(gross ? "23px" : "19px").when(gross, el => el.font_semibold()).text_color(t.foreground).child(s);
    const kurz = !k ? [] : [satz("lw-t-ziel", k.ziel, true), ...(k.warum ? [this.abschnitt(t, "Warum", satz("lw-t-warum", k.warum))] : []),
      ...(k.aendert.length ? [this.abschnitt(t, "Was sich ändert", ...k.aendert.map((p, n) => satz(`lw-t-p${n}`, `• ${p}`)))] : []),
      ...(k.nicht ? [this.abschnitt(t, "Nicht dabei", satz("lw-t-nicht", k.nicht))] : [])];
    const aus = (_e, cx) => { merke(stand().ticketBreit === false ? { ticketTrotzdem: false } : { ticket: false }); cx.notify(); }; // schmal: nur „trotzdem“ zurück
    const f = this.fuerDich(ziel.s), fuer = f.offen.length + f.alte.length > 0, unten = leit || lage || inhalt, name = leit ? "Stand des Projekts" : "Ticket dieser Sitzung"; // „Für dich“ steht darüber (#1779)
    const kopfText = s => div().min_w(0).truncate().text_size(12.5).font_semibold().text_color(t.muted).child(s);
    return v_flex().id("lw-ticket").on_size_change((g, cx) => { const b = g.width / (settings()?.zoom || 1); if (Math.abs(b - (this.spalte ?? 0)) > 1) { this.spalte = b; cx.notify(); } })
      .size_full().overflow_hidden().bg(t.background).text_color(t.foreground).border_l(1).border_color(t.border)
      .child(h_flex().flex_none().w_full().h(40).pl(12).pr(8).gap(8).items_center().border_b(1).border_color(t.border)
        .child(kopfText(fuer ? "Für dich" : name))
        .when(f.offen.length > 0, el => el.child(div().flex_none().px(6).py(1).rounded(10).bg(t.accent).text_size(11.5).font_semibold().text_color(t.background).child(String(f.offen.length))))
        .child(div().flex_1())
        .child(this.knopf(t, "lw-t-aus", "Ausblenden", aus, "leer")))
      .child(v_flex().id(`lw-t-${i?.key ?? ""}`).flex_1().min_h(0).w_full().p(16).gap(16).overflow_y_scrollbar()
        .children(ziel.s?.zu ? [this.zuKopf(t, ziel.s)] : [])
        .children(fuer ? this.fuerDichTeile(t, ziel.s, f) : [])
        .children(fuer && unten ? [div().flex_none().w_full().pt(12).border_t(1).border_color(t.border).child(kopfText(name))] : [])
        .children(projekt && (unten || !fuer) ? [div().id("lw-t-projekt").w_full().text_size(22).line_height("28px").font_semibold().text_color(t.foreground).child(projekt)] : [])
        .children(lage ? [this.still(t, lage)] : [])
        .children(leit ? this.projektTeile(t, projektStand(this.bild(alle), ziel.s))
          : inhalt ? [...(hinweis ? [this.still(t, hinweis)] : kurz), div().flex_none().h(1).w_full().bg(t.border),
            this.issueKopf(t, i, e), ...this.phaseBlock(t, ziel.s), this.epicBlock(t, e.issue), this.standBlock(t, i, e.issue)] : []));
  }

  // --- „Noch offen“ links unter der Sitzungsliste (#1780) ---------------------------------------------------
  // Läuft im Kopf, denn ein ausgeblendeter Block startet nicht und könnte sich nie selbst zeigen. Geschaltet wird nur bei Änderung.
  offenTakt(cx) {
    this.offenLaden(cx);
    const alle = this.alle(), da = this.bereite(), zeilen = fd.offeneZeilen(this.offene, a => this.laufende(a, alle), r => da.includes(r)), n = zeilen.length;
    const px = Math.min(260, 40 + n * 28 + (zeilen.some(z => z.zu) && zeilen.some(z => !z.zu) ? 26 : 0));
    merke({ offenListe: JSON.stringify(zeilen) });
    if (n && px !== this.offenPx) { this.offenPx = px; run("layout.resize", { id: "leitstand-offen", px }); }
    if (n > 0 !== this.offenDa) { this.offenDa = n > 0; run(n ? "layout.show" : "layout.hide", { id: "leitstand-offen" }); }
  }

  bereite() { return ["", ...machines().filter(m => m.name && m.layout === "ready").map(m => m.name)]; } // "" = dieser Rechner, in machines() mit Namen null

  // Je erreichbarem Rechner alle fünf Sekunden, nach einem Haken sofort; bei einem Fehler bleibt der letzte Stand.
  offenLaden(cx) {
    const { ansicht, offenNeu } = stand();
    if (!fenster()?.visible || ansicht !== "klassisch") return;
    for (const r of this.bereite()) {
      const l = (this.offenLauf[r] ??= { um: 0 });
      if (l.laedt || (Date.now() - l.um < 5000 && l.neu === offenNeu)) continue;
      Object.assign(l, { laedt: true, neu: offenNeu });
      cx.spawn(async () => {
        try {
          const x = await exec("python3", ["-c", fd.OFFENE], { on: r || null, timeout: 20000 });
          if (x?.code === 0) this.offene[r] = JSON.parse(x.stdout);
        } catch { /* nicht erreichbar */ } finally { Object.assign(l, { laedt: false, um: Date.now() }); }
      });
    }
  }

  // Laufende Sitzung an einer Adresse mit Name und Fenster, sonst null.
  laufende(adresse, alle) {
    const x = terminals().find(k => k.address === adresse && k.state === "live");
    return x ? alle.find(s => s.address === adresse)
      ?? { pane: panes().find(p => p.terminal === adresse)?.pane ?? null, name: String(x.labels?.where ?? "").replace(/ \/ \d+$/, "") } : null;
  }

  offenKlick(z, cx) {
    if (!z.zu) { merke({ offenWahl: null }); oeffnen({ address: z.adresse, pane: z.pane }); return; }
    merke({ offenWahl: { adresse: z.adresse, name: z.name, fokus: focused()?.terminal ?? null },
      ...(stand().ticketBreit === false ? { ticketTrotzdem: true } : { ticket: true }) }); // ausgeblendete Spalte zeigen
    zeigen("klassisch");
    cx.notify();
  }

  offenSeite(t) {
    const zeilen = JSON.parse(stand().offenListe ?? "[]"), schmal = this.breite < 120, zu = zeilen.filter(z => z.zu), auf = zeilen.filter(z => !z.zu);
    const zeile = z => h_flex().id(`lw-o-${z.adresse}`).flex_none().w_full().h(28).px(schmal ? 0 : 8).gap(8).items_center().rounded(6).cursor_pointer()
      .when(schmal, el => el.justify_center()).hover(s => s.bg(t.hover)).tooltip(z.name).on_click((_e, cx) => this.offenKlick(z, cx))
      .children(schmal ? [] : [div().flex_none().size(11).rounded(3).bg(z.zu ? t.dim : t.accent),
        div().flex_1().min_w(0).truncate().text_size(13).text_color(z.zu ? t.muted : t.foreground).child(z.name)])
      .child(div().flex_none().px(6).py(1).rounded(10).bg(z.zu ? t.dim : t.accent).text_size(11.5).font_semibold().text_color(t.background).child(String(z.n)));
    const titel = s => (schmal ? [] : [div().flex_none().w_full().px(8).pt(6).pb(4).child(this.label(t, s))]);
    return v_flex().id("lw-offen").size_full().px(schmal ? 4 : 8).py(4).bg(t.chrome).border_t(1).border_color(t.border).overflow_y_scrollbar()
      .on_size_change((g, cx) => { const b = g.width / (settings()?.zoom || 1); if (Math.abs(b - this.breite) > 1) { this.breite = b; cx.notify(); } })
      .children(auf.length ? titel("Noch offen") : []).children(auf.map(zeile))
      .children(zu.length ? titel("Geschlossen, noch offen") : []).children(zu.map(zeile));
  }

  // Rechts über den Karten einer geschlossenen Sitzung.
  zuKopf(t, s) {
    return h_flex().flex_none().w_full().gap(8).items_center()
      .child(v_flex().flex_1().min_w(0).gap(2).child(div().w_full().truncate().text_size(14).font_semibold().text_color(t.foreground).child(s.name)).child(this.still(t, "Diese Sitzung ist geschlossen.")))
      .child(this.knopf(t, "lw-f-zurueck", "Zurück", (_e, cx) => { merke({ offenWahl: null }); cx.notify(); }, "leer"));
  }

  // Karten von „Für dich“ (#1779, Entwurf A in #1768): Offenes, darunter auf Wunsch das Abgehakte zum Zurückholen.
  fuerDichTeile(t, s, { offen, alte }) {
    const auf = (this.fdAuf ??= {}), jetzt = Date.now(), alteAuf = auf[s.address];
    const klapp = id => (_e, cx) => { auf[id] = !auf[id]; cx.notify(); };
    const karte = e => {
      const k = fd.karte(e, jetzt), ganz = k.mehr && auf[e.id], farbe = e.art === "frage" ? t.working : t.accent;
      return div().id(`lw-f-${e.id}`).relative().flex_none().w_full().rounded(10).border(1).border_color(t.border).overflow_hidden().bg(t.background)
        .child(div().absolute().left(0).top(0).bottom(0).w(3).bg(farbe))
        .child(v_flex().w_full().pl(14).pr(12).py(10).gap(5)
          .child(h_flex().w_full().gap(8).text_size(12).child(div().flex_1().font_semibold().text_color(farbe).child(k.art)).child(div().flex_none().text_color(t.dim).child(k.um)))
          .children(k.vorig ? [this.still(t, "Aus der vorigen Sitzung")] : []) // Nachfolgerin übernahm es (#1781)
          .children(k.du ? [this.still(t, `Du: ${k.du}`).w_full().when(!ganz, el => el.truncate())] : [])
          .child(ganz ? this.mdText(t, `f-text-${e.id}`, k.ganz) : div().w_full().text_size(13.5).line_height("20px").text_color(t.foreground).child(k.kurz))
          .children(this.fuerDichKacheln(t, e, jetzt))
          .children(this.ablagen[s.address].fehler === e.id ? [this.still(t, `${e.abgehakt ? "Zurückholen" : "Abhaken"} hat gerade nicht geklappt.`)] : [])
          .child(h_flex().w_full().mt(4).items_center()
            .children(k.mehr ? [div().id(`lw-f-mehr-${e.id}`).flex_none().text_size(12.5).font_semibold().text_color(t.accent).cursor_pointer().hover(x => x.opacity(0.75))
              .on_click(klapp(e.id)).child(ganz ? "Weniger zeigen" : "Ganz zeigen")] : [])
            .child(div().flex_1()).child(this.knopf(t, `lw-f-ab-${e.id}`, e.abgehakt ? "Zurückholen" : "✓ Abhaken", (_e, cx) => this.fuerDichHaken(s, e, cx)))));
    };
    return [...(offen.length ? offen.map(karte) : [this.still(t, "Alles abgehakt")]),
      ...(alte.length ? [h_flex().w_full().child(this.knopf(t, "lw-f-alte", alteAuf ? "Abgehaktes ausblenden" : `Abgehaktes zeigen (${alte.length})`, klapp(s.address), "leer"))] : []),
      ...(alteAuf ? alte.map(karte) : [])];
  }

  // Bilder einer Karte (#1784, Entwurf A): zwei je Zeile, ein einzelnes in voller Breite; Klick öffnet groß, dort blättern alle der Karte.
  fuerDichKacheln(t, e, jetzt) {
    const alle = fd.bilder(e, jetzt), da = alle.filter(b => this.bilder[b.datei] > 0), innen = (this.spalte ?? 340) - 61; // Ränder von Spalte und Karte
    const gross = b => openOverlay({ mod: "openspec-bild", kind: "dialog", width: 1, height: 1, props: { pfad: `${BILDER}/${b.datei}`, ...this.masse[b.datei],
      liste: da.map(x => `${appHome()}/${BILDER}/${x.datei}`), index: da.indexOf(b) } });
    const kachel = (b, breite) => {
      const v = this.bilder[b.datei], rahmen = div().id(`lw-f-bild-${e.id}-${alle.indexOf(b)}`).flex_none().w(breite).rounded(8).border(1).border_color(t.border).overflow_hidden();
      const titel = div().w_full().px(8).py(5).text_size(12).text_color(t.foreground).truncate().child(b.titel);
      if (!(v > 0)) return rahmen.child(titel).child(div().px(8).pb(6).child(this.still(t, v === "fehlt" ? "Bild lässt sich gerade nicht laden." : "Bild wird geladen …")));
      const hoehe = Math.min(320, (breite - 2) * v); // ein Hochformat füllt nicht die ganze Spalte
      return rahmen.cursor_pointer().hover(x => x.bg(t.hover)).tooltip(b.titel).on_click(() => gross(b))
        .child(h_flex().w_full().justify_center().child(image(`${BILDER}/${b.datei}`).w(hoehe / v).h(hoehe))).child(titel);
    };
    return fd.bildZeilen(alle).map(z => (z.zu !== undefined ? this.still(t, z.zu)
      : h_flex().w_full().gap(8).items_start().children(z.bilder.map(b => kachel(b, z.einzeln ? innen : Math.floor((innen - 8) / 2))))));
  }

  // „Stand des Projekts“ einer Leitstand-Sitzung (#1367, Entwurf B): zuerst was wartet, dann was läuft, darunter die Epics nur mit Balken.
  projektTeile(t, st) {
    const zeile = (id, x, rechts, zustand) => h_flex().id(id).w_full().gap(8).items_center()
      .child(div().flex_none().size(8).rounded_full().bg(this.farbe(t, zustand)))
      .child(div().flex_1().min_w(0).truncate().text_size(13).text_color(t.foreground).child([x.nr && `#${x.nr}`, x.titel].filter(Boolean).join(" ")))
      .child(div().flex_none().text_size(12.5).text_color(t.muted).child(rechts || ""));
    const epic = e => v_flex().id(`lw-t-e-${e.nr}`).w_full().gap(2).child(div().text_size(14).font_semibold().text_color(t.foreground).child(`#${e.nr} ${e.titel}`))
      .child(this.strecke(t, { strecke: [{ zustand: "fertig", n: e.fertig }, { zustand: "offen", n: e.gesamt - e.fertig }].filter(g => g.n > 0) }))
      .child(this.still(t, e.text));
    return [
      this.abschnitt(t, st.wartetKopf, ...st.wartet.map((x, n) => zeile(`lw-t-w${n}`, x, x.dauer, "wartet"))),
      this.abschnitt(t, st.laeuftKopf, ...st.laeuft.map((x, n) => zeile(`lw-t-l${n}`, x, x.schritt, "laeuft"))),
      ...(st.epics.length ? [div().flex_none().h(1).w_full().bg(t.border), ...st.epics.map(epic)] : []),
    ];
  }

  // Ein- und Ausblenden der Ticket-Leiste (Kopf, #1278): nur bei einem Wechsel. Das automatische Weichen ändert die gemerkte Wahl nie.
  // Ohne Ticket („leer“) klappt sie weg. Solange die Leiste noch prüft („offen“), ist sie bewusst sichtbar (#1367): ob ein per
  // layout.hide versteckter Block weiterläuft und „leer“ zurücknehmen kann, ist unbelegt; sonst bliebe sie dauerhaft weg.
  // Kurzes Aufklappen ist das kleinere Übel.
  // Untere Eingabeleiste (#1257) aus, solange eine Themenansicht offen ist (#1394); der Kopf schaltet, weil er immer zu sehen ist.
  leisteSchalten() {
    const an = !themaAuf();
    if (an !== (this.leisteAn ?? true)) run(an ? "layout.show" : "layout.hide", { id: "leitstand-leiste" });
    this.leisteAn = an;
  }

  ticketSchalten() {
    const breit = this.breite >= 1200, s = stand(), trotzdem = !breit && Boolean(s.ticketTrotzdem);
    const fuer = s.ticketFuer, art = fuer && (focused()?.terminal ?? fuer) === fuer ? s.ticketArt : "offen"; // nur für die Sitzung, die die Leiste meldete (#1367)
    const an = ticketSichtbar({ gemerkt: s.ticket, breite: this.breite, trotzdem, leer: art === "leer" });
    merke({ ticketBreit: breit, ticketAn: an, ...(breit ? { ticketTrotzdem: false } : {}) }); // im wieder breiten Fenster gilt die gemerkte Wahl
    if (an === this.ticketAn && art === this.ticketArt) return false;
    if (an !== this.ticketAn) run(an ? "layout.show" : "layout.hide", { id: "leitstand-ticket" });
    Object.assign(this, { ticketAn: an, ticketArt: art }); // „Ticket zeigen“ nur bei art „da“ (ticketKnopf)
    return true;
  }

  // --- Cockpit ---------------------------------------------------------------------------------------
  // „Antworten“ (Leiste „Jetzt gerade“): in die Übersicht zum Block „Mit dir zu klären“, das Thema ihres Tickets zuerst (#1380);
  // ohne offenes Thema zu ihrem Ticket die Sitzung in „Klassisch“.
  zurFrage(x, cx) {
    const vorn = x.ticket ? `${x.repo ?? x.projekt}#${x.ticket}` : null, jetzt = Date.now(), [erstes] = themenZeilen(this.themen.roh, jetzt, vorn, this.themaWeg).offen;
    if (!vorn || !erstes || !gleichesTicket(erstes.ticket, vorn)) return x.sitzung ? oeffnen(x.sitzung) : zeigen("klassisch");
    Object.assign(this, { themaVorn: vorn, projekt: null, zoom: null });
    zeigen("cockpit");
    this.h.focus();
    cx.notify();
  }

  // --- Themen der Leitstände (#1380) -------------------------------------------------------------------
  leitstaende() { return empfaenger(this.alle(), this.rechnerJson, machines(), this.zuordnung).filter(e => e.sitzung); }

  // Je Rechner mit laufendem Leitstand, höchstens alle 15 s und nie für einen getrennten (themen.js); nie zwei Läufe zugleich.
  themenLaden(cx) {
    const liste = [...new Map(this.leitstaende().map(e => [maschineVon(e.adresse), { rechner: maschineVon(e.adresse), erreichbar: !maschineVon(e.adresse) || e.erreichbar }])).values()];
    if (this.themenLaeuft || !liste.length) return;
    this.themenLaeuft = true;
    const ausfuehren = async r => {
      const a = await (r ? hc(["exec", "--on", r, "python3", "-c", THEMEN_LESEN]) : exec("python3", ["-c", THEMEN_LESEN], { timeout: 20000 }));
      return a?.code === 0 ? JSON.parse(a.stdout) : null;
    };
    cx.spawn(async cx => {
      try { this.themen = await themenLesen(this.themen, liste, Date.now(), ausfuehren); } finally { this.themenLaeuft = false; }
      cx.notify();
    });
  }

  // Der Leitstand eines Themas (#1561): der abgelegte, sonst der des Projekts zum Ticket; nie der eines fremden Projekts.
  themaLeitstand(x) {
    return leitstandFuer(this.leitstaende().filter(e => maschineVon(e.adresse) === x.rechner), x, gleicheGruppe);
  }

  // Stellt das Eingabefeld (#1257, Teil „leiste“) auf den Leitstand und belegt es vor; `schicken` sendet sofort (Wahl einer Möglichkeit).
  feldStellen(e, text, schicken = false) {
    if (!e) { this.meldung = "Der Leitstand zu diesem Thema läuft gerade nicht."; return; }
    merke({ ziel: { ...zielVon(e), adresse: e.adresse }, vorbelegung: { text, schicken, um: Date.now() } });
  }

  // Leiste: übernimmt eine neue Vorbelegung der Bühne einmal, fokussiert das Feld oder schickt ab.
  vorbelegen(cx) {
    const v = stand().vorbelegung;
    if (!v?.um || v.um === this.vorbelegt) return;
    Object.assign(this, { vorbelegt: v.um, grund: "", auswahl: false });
    this.eingabe.set_value(v.text);
    if (v.schicken) this.abschicken(cx); else this.eingabe.focus();
    cx.notify();
  }

  // Über den Projekten der Übersicht: „Mit dir zu klären“ und „Für dich entschieden“; ohne Themen nichts (AC-2).
  themenBloecke(t) {
    const jetzt = Date.now(), { offen, entschieden } = themenZeilen(this.themen?.roh, jetzt, this.themaVorn, this.themaWeg);
    const block = (titel, kinder) => v_flex().w_full().gap(8).child(this.label(t, titel)).children(kinder);
    if (!offen.length && !entschieden.length) return [];
    return [v_flex().id("lw-themen").flex_initial().min_h(0).w_full().max_h(440).px(12).pb(12).gap(14).overflow_y_scroll()
      .when(offen.length > 0, el => el.child(block("Mit dir zu klären", offen.map(x => this.themaZeile(t, x)))))
      .when(entschieden.length > 0, el => el.child(block("Für dich entschieden", entschieden.map(x => this.entschiedenZeile(t, x)))))];
  }

  // „Ich wähle: …“ oder „Keine davon“ aus der Übersicht: sofort an den Leitstand, die Zeile verschwindet ohne Lesetakt (#1502).
  themaEntscheiden(x, text) {
    const e = this.themaLeitstand(x);
    this.feldStellen(e, text, true);
    if (e) this.themaWeg.add(wegKennung(x));
  }

  // „Sitzung öffnen ›“ (#1652), nur wenn die Wartestelle des Themas bekannt ist und lebt.
  themaSprung(t, x) {
    const datei = (this.themen?.roh?.[x.rechner] ?? []).find(f => f.schluessel === x.schluessel);
    let adresse = null;
    try { adresse = JSON.parse(datei.text).wartestelle?.adresse; } catch { adresse = null; }
    const ziel = wartestelleSitzung(terminals(), adresse, x.rechner, { eigen: this.eigenerName, fremde: machines().map(m => m.name) });
    if (!ziel) return null;
    const pane = panes().find(p => p.terminal === ziel.address)?.pane ?? null;
    return this.knopf(t, `lw-ts-${x.schluessel}`, "Sitzung öffnen ›", () => oeffnen({ address: ziel.address, pane }), "leer");
  }

  // Eine Zeile je Thema: alle Möglichkeiten gleich gezeichnet, die empfohlene nur mit „Empfehlung: <Grund>“ (AC-3).
  themaZeile(t, x) {
    const moeglich = (m, n) => v_flex().id(`lw-th-${x.schluessel}-${n}`).flex_1().min_w(0).px(12).py(8).gap(2).rounded(10).border(1).border_color(t.border).bg(t.raised)
      .cursor_pointer().hover(s => s.bg(t.hover)).on_click((_e, cx) => { this.themaEntscheiden(x, wahlText(x.schluessel, m.titel)); cx.notify(); })
      .child(div().text_size(13.5).font_semibold().text_color(t.foreground).child(m.titel))
      .when(Boolean(m.folge), el => el.child(div().text_size(12).text_color(t.muted).child(m.folge)))
      .when(Boolean(m.zusatz), el => el.child(div().text_size(12).text_color(t.muted).child(m.zusatz)));
    return v_flex().id(`lw-th-${x.schluessel}`).w_full().p(14).gap(8).rounded(12).border(1).border_color(t.blocked).bg(t.surface)
      .child(h_flex().w_full().gap(10).items_center()
        .child(div().flex_1().min_w(0).truncate().text_size(15).font_semibold().text_color(t.foreground).child(x.thema))
        .child(div().flex_none().text_size(12).text_color(t.muted).child([x.ticket, dauer(x.seit, Date.now()), x.von].filter(Boolean).join(" · ")))
        .children([this.themaSprung(t, x)].filter(Boolean))
        .child(this.knopf(t, `lw-th-n-${x.schluessel}`, "Nachfragen", (_e, cx) => { this.feldStellen(this.themaLeitstand(x), nachfragenText(x.schluessel)); cx.notify(); }))
        .child(this.knopf(t, `lw-th-k-${x.schluessel}`, "Keine davon", (_e, cx) => { this.themaEntscheiden(x, keineText(x.schluessel)); cx.notify(); }))
        .child(this.knopf(t, `lw-th-o-${x.schluessel}`, "Öffnen ›", (_e, cx) => { merke({ thema: { schluessel: x.schluessel, rechner: x.rechner } });
          Object.assign(this, { gross: null, themaGrund: "" }); this.themaPruefen(cx); cx.notify(); })))
      .child(h_flex().w_full().gap(8).items_start().children(x.moeglichkeiten.map(moeglich)));
  }

  // „<Thema>: <gewählte Möglichkeit>“ bzw. „<Thema>“, der Satz klein darunter (#1502).
  entschiedenZeile(t, x) {
    return h_flex().id(`lw-te-${x.schluessel}`).w_full().px(12).py(6).gap(10).items_center().rounded(8).border(1).border_color(t.border)
      .child(v_flex().flex_1().min_w(0).gap(2).child(div().truncate().text_size(13).text_color(t.foreground).child(x.titel))
        .child(div().truncate().text_size(12).text_color(t.muted).child(x.satz)))
      .child(div().flex_none().text_size(12).text_color(t.muted).child(x.ticket))
      .children([this.themaSprung(t, x)].filter(Boolean))
      .child(this.knopf(t, `lw-te-a-${x.schluessel}`, "Anders machen", (_e, cx) => { this.feldStellen(this.themaLeitstand(x), andersText(x.thema, x.ticket)); cx.notify(); }, "leer"));
  }

  // --- Themenansicht (#1394, Entwurf C) ----------------------------------------------------------------
  themaStand(wahl) { return ansicht(this.themen?.roh, Date.now(), wahl, { vorn: this.themaVorn, name: anzeigeName, weg: this.themaWeg }); }

  // Ist das Thema nach dem Lesen seines Rechners nicht mehr offen, gilt wieder die Übersicht; jedes Bild wird einmal geholt.
  themaPruefen(cx) {
    const wahl = themaAuf(), a = wahl && this.themaStand(wahl);
    if (wahl && !a && this.themen.zeit[wahl.rechner ?? ""] != null) { merke({ thema: null }); this.gross = null; cx.notify(); }
    for (const b of (a?.eintraege ?? []).flatMap(e => e.teile).filter(x => x.art === "bild")) {
      const name = b.datei && speicherName(a.rechner, a.schluessel, b.datei), r = !b.datei && b.url && bildVon(b.url);
      if (name) this.themaBildLaden(a, b.datei, name, cx); else if (r && this.bilder[r.datei] === undefined) this.bildLaden(r, cx); // GitHub: Bildweg #1343
    }
  }

  // Ein Bild aus dem Themenordner in den Bildspeicher, mit seinen Maßen; schlägt es fehl, bleibt die Unterschrift (zweiter Versuch nur mit `neu`).
  themaBildLaden(a, datei, name, cx, neu = false) {
    if (this.bilder[name] !== undefined && !neu) return;
    this.bilder[name] ??= "laedt";
    cx.spawn(async cx => {
      let mass = null;
      try {
        const r = await exec("sh", ["-c", BILD_HOLEN, "sh", a.rechner, a.schluessel, datei, name, `${appHome()}/${BILDER}`, String(BILD_HOECHSTENS), BILD_FERN], { timeout: 60000 });
        mass = r?.code === 0 ? r.stdout.match(/pixelWidth: (\d+)\s+pixelHeight: (\d+)/) : null;
      } catch { mass = null; }
      this.bilder[name] = mass ? mass[2] / mass[1] : "fehlt";
      if (mass) (this.masse ??= {})[name] = { breite: Number(mass[1]), hoehe: Number(mass[2]) };
      cx.notify();
    });
  }

  // Schickt genau `text` über `hc send` der App an den Leitstand des Themas; der getippte Text bleibt bis zur Bestätigung im Feld.
  // `entscheidet` (Wahl, „Keine davon“): angekommen, ist das Thema weg und die Übersicht gilt wieder (#1502).
  themaSenden(a, text, cx, feld = false, entscheidet = false) {
    const e = this.themaLeitstand(a);
    if (this.themaUnterwegs) return;
    if (!e) { this.themaGrund = "Der Leitstand zu diesem Thema läuft gerade nicht."; cx.notify(); return; }
    Object.assign(this, { themaUnterwegs: true, themaGrund: "" });
    cx.notify();
    cx.spawn(async cx => {
      this.themaGrund = await senden(e.adresse, text, hc) ?? "";
      this.themaUnterwegs = false;
      if (!this.themaGrund && feld && sendeText(a.schluessel, this.themaFeld.value()) === text) this.themaFeld.set_value("");
      if (!this.themaGrund && entscheidet) { this.themaWeg.add(wegKennung(a)); this.themaPruefen(cx); }
      cx.notify();
    });
  }

  // Die ganze Bühne: Kopf, Verlauf, Möglichkeiten und Textfeld; ein großes Bild steht links, der Dialog dann rechts in 420 Punkt.
  themaSeite(t, a) {
    const klick = id => (_e, cx) => { this.gross = umschalten(this.gross, id); cx.notify(); };
    const m = this.gross && this.masse?.[this.gross], g = m && grossMasse(this.breite, m.breite, m.hoehe);
    this.themaEnter = cx => { const text = sendeText(a.schluessel, this.themaFeld.value()); if (text) this.themaSenden(a, text, cx, true); };
    const moeglich = (x, n) => v_flex().id(`lw-tm-${n}`).flex_1().min_w(0).px(12).py(8).gap(2).rounded(10).border(1).border_color(t.border).bg(t.raised)
      .cursor_pointer().hover(s => s.bg(t.hover)).on_click((_e, cx) => this.themaSenden(a, wahlText(a.schluessel, x.titel), cx, false, true))
      .child(div().text_size(13.5).font_semibold().text_color(t.foreground).child(x.titel))
      .when(Boolean(x.folge), el => el.child(div().text_size(12).text_color(t.muted).child(x.folge)))
      .when(Boolean(x.zusatz), el => el.child(div().text_size(12).text_color(t.muted).child(x.zusatz)));
    const dialog = v_flex().id("lw-thema-dialog").size_full().min_w(0).px(18).py(14).gap(14).overflow_y_scrollbar()
      .children(a.eintraege.map((e, i) => this.themaEintrag(t, a, e, i, klick)))
      .child(h_flex().w_full().gap(8).items_start().children(a.moeglichkeiten.map(moeglich)))
      .child(h_flex().w_full().child(this.knopf(t, "lw-thema-keine", "Keine davon", (_e, cx) => this.themaSenden(a, keineText(a.schluessel), cx, false, true))))
      .child(h_flex().w_full().gap(10).items_center()
        .child(div().flex_1().min_w(0).child(Input.new(this.themaFeld).w_full().min_w(0).h(42).px(14).rounded(10).border(1.5).border_color(t.input).bg(t.background)
          .text_size(14).text_color(t.foreground)))
        .child(this.knopf(t, "lw-thema-senden", this.themaUnterwegs ? "Wird gesendet …" : "Senden", (_e, cx) => this.themaEnter(cx)).h(42).px(16)))
      .child(div().text_size(12).text_color(t.muted).child("Die Eingabetaste schickt nur deinen Text. Gewählt wird nur per Klick auf eine Möglichkeit."))
      .when(Boolean(this.themaGrund), el => el.child(div().text_size(12).text_color(t.blocked).child(this.themaGrund)));
    const kopf = h_flex().flex_none().w_full().px(18).py(12).gap(14).items_center().border_b(1).border_color(t.border)
      .child(this.knopf(t, "lw-thema-zurueck", "‹ Zu den Projekten", (_e, cx) => { merke({ thema: null }); this.gross = null; cx.notify(); }, "leer"))
      .child(v_flex().flex_1().min_w(0).gap(2).child(div().truncate().text_size(18).font_semibold().text_color(t.foreground).child(a.thema))
        .child(div().text_size(12).text_color(t.muted).child(`${a.ticket} · ${a.leitstand}`)))
      .children([this.themaSprung(t, a)].filter(Boolean))
      .when(Boolean(a.von), el => el.child(div().flex_none().text_size(12).text_color(t.muted).child(a.von)));
    const bild = g ? v_flex().id("lw-thema-gross").flex_1().min_w(0).h_full().p(18).gap(10).overflow_y_scrollbar()
      .child(h_flex().w_full().child(div().flex_1()).child(this.knopf(t, "lw-thema-zu", "Bild schließen", klick(this.gross))))
      .child(image(`${BILDER}/${this.gross}`).w(g.bild.breite).h(g.bild.hoehe)) : null;
    return v_flex().size_full().child(kopf).child(h_flex().flex_1().min_h(0).w_full()
      .child(bild ? h_flex().size_full().child(bild).child(div().flex_none().w(g.dialog).h_full().border_l(1).border_color(t.border).child(dialog)) : dialog));
  }

  // Ein Eintrag: Leitstand links mit Marke, PO rechts als Sprechblase; Text als Markdown wie in der Leiste, Bilder an ihren Stellen.
  themaEintrag(t, a, e, i, klick) {
    const kinder = e.teile.map((x, n) => (x.art === "text" ? this.mdText(t, `te-${a.schluessel}-${i}-${n}`, x.text) : this.themaBild(t, a, x, `${i}-${n}`, klick)));
    if (e.seite === "rechts") return h_flex().w_full().child(div().flex_1()).child(v_flex().max_w(560).px(14).py(10).gap(8).rounded(14).bg(t.raised).children(kinder));
    return v_flex().w_full().gap(8).child(h_flex().child(this.kappe(t, e.marke))).children(kinder);
  }

  // Ein Bild im Verlauf: geladen als Vorschau mit Unterschrift und „Groß zeigen“ (Klick schaltet das große Bild), sonst nur die Unterschrift;
  // eine Web-Adresse außerhalb von GitHub öffnet beim Klick den Browser.
  themaBild(t, a, b, n, klick) {
    const r = !b.datei && b.url ? bildVon(b.url) : null, id = b.datei ? speicherName(a.rechner, a.schluessel, b.datei) : r?.datei, v = id && this.bilder[id];
    const kachel = v_flex().id(`lw-tb-${n}`).w(320).rounded(8).border(1).border_color(id && id === this.gross ? t.accent : t.border).overflow_hidden()
      .cursor_pointer().hover(s => s.bg(t.hover));
    const unterschrift = h_flex().px(10).py(6).gap(8).items_center().child(div().flex_1().min_w(0).truncate().text_size(12.5).text_color(t.foreground).child(b.titel));
    if (!(v > 0)) return kachel.when(Boolean(b.url), el => el.on_click((_e, cx) => /^https?:\/\//i.test(b.url) && cx.open_url(b.url))).child(unterschrift);
    return kachel.on_click(klick(id)).child(image(`${BILDER}/${id}`).w(318).h(318 * v))
      .child(unterschrift.child(div().flex_none().text_size(12).text_color(t.muted).child("Groß zeigen")));
  }

  // Legende unten, dauerhaft: die Farbe ist nie die einzige Auskunft.
  legende(t) {
    const feld = (art, wort) => h_flex().flex_none().gap(5).items_center().child(art === "arbeit"
      ? h_flex().w(14).h(7).overflow_hidden().rounded(2).border(1).border_color(t.working).children(Array.from({ length: 4 }, () => div().flex_none().w(2).h_full().mr(2).bg(t.working)))
      : div().w(14).h(7).rounded(2).bg(art === "fertig" ? t.ansi2 : t.selected)).child(wort);
    return h_flex().flex_none().gap(12).items_center().child(feld("fertig", "fertig")).child(feld("arbeit", "in Arbeit")).child(feld("offen", "offen"));
  }

  // Auslastung unter der Landkarte (#1262); ohne Messung nichts, „Es arbeiten:“ steht in der Leiste.
  // #1370 (Entwurf B): eingeklappt eine Zeile mit Marken, „Details“ klappt die Tabelle auf; die Wahl steht im Merker.
  auslastungUnten(t, bild) {
    const az = auslastungZeilen(this.auslastung, bild.projekte.flatMap(p => p.sitzungen ?? []), Date.now(), this.auslastungLetzter);
    return !az.length ? [] : [stand().rechnerOffen === true ? this.auslastungTabelle(t, az) : this.auslastungLeiste(t, az)];
  }

  rechnerKlappen(offen) { return (_e, cx) => { cx.stop_propagation(); merke({ rechnerOffen: offen }); this.h.focus(); cx.notify(); }; }
  rechnerFarbe(t, zustand) { return { frei: t.ansi2, voll: t.working, ausgelastet: t.blocked, aus: t.dim }[zustand]; }

  // Eingeklappte Zeile (#1370): feste Reihenfolge, je Rechner eine Marke; Klick auf eine Marke filtert wie die Tabellenzeile.
  auslastungLeiste(t, zeilen) {
    const marken = zeilen.map(z => {
      const id = `rechner:${z.namen.join("|")}`, an = this.filter === id, m = marke(z, this.breite), farbe = this.rechnerFarbe(t, z.zustand);
      return h_flex().id(`lw-rm-${z.name}`).flex_none().h(22).px(8).gap(4).items_center().rounded(6).border(1).cursor_pointer()
        .border_color(z.zustand === "frei" ? t.border : `${farbe}66`).bg(an ? t.selected : z.zustand === "frei" ? t.background : `${farbe}1a`)
        .hover(s => s.bg(t.raised)).on_click((_e, cx) => { this.filter = an ? null : id; this.h.focus(); cx.notify(); })
        .child(div().font_semibold().text_color(z.zustand === "aus" ? t.dim : t.foreground).child(m.name))
        .child(div().text_color(z.zustand === "aus" ? t.dim : t.foreground).child(`${z.belegt}/${z.plaetze}`))
        .child(div().text_color(farbe).child(m.wort));
    });
    return h_flex().id("lw-rl").flex_none().min_w(0).overflow_hidden().px(12).pt(8).pb(10).gap(8).items_center().text_size(12).border_t(1).border_color(t.border)
      .children(marken).child(div().flex_1())
      .child(div().id("lw-rl-details").flex_none().cursor_pointer().text_color(t.accent).hover(s => s.text_color(t.foreground)).on_click(this.rechnerKlappen(true)).child("Details"));
  }

  // Tabelle „Auslastung der Rechner“ (#1262), eine Zeile je Rechner; Klick filtert auf dessen Sitzungen.
  auslastungTabelle(t, zeilen) {
    const breiten = [150, 170, 150, 90, 230], zelle = (i, kind) => (i < breiten.length ? div().flex_none().w(breiten[i]) : div().flex_1()).min_w(0).child(kind);
    const kopf = ["Rechner", "Plätze", "Prozessor", "Speicher", "Sitzungen", "Zustand"];
    const alter = Math.max(0, Math.round((Date.now() - this.auslastungZeit) / 1000));
    return v_flex().id("lw-ra").flex_initial().min_h(0).overflow_y_scroll().px(12).pt(8).pb(10).gap(2).border_t(1).border_color(t.border)
      .child(h_flex().id("lw-ra-kopf").flex_none().pb(4).gap(6).items_center().cursor_pointer().on_click(this.rechnerKlappen(false))
        .child(div().text_size(10.5).text_color(t.dim).child("▾")).child(this.label(t, `Auslastung der Rechner · gemessen vor ${alter} s`)))
      .child(h_flex().flex_none().h(22).gap(10).items_center().children(kopf.map((x, i) => zelle(i, this.label(t, x)))))
      .children(zeilen.map(z => this.auslastungZeile(t, z, zelle)));
  }

  auslastungZeile(t, z, zelle) {
    const id = `rechner:${z.namen.join("|")}`, an = this.filter === id, aus = z.zustand === "aus", zahl = x => String(x).replace(".", ",");
    const prozessor = [z.prozent != null ? `${z.prozent} %` : "", z.load != null && z.kerne ? `${zahl(Math.round(z.load * 10) / 10)} von ${z.kerne}` : ""].filter(Boolean).join(" · ") || "–";
    const voll = z.plaetze > 0 ? Math.min(z.belegt, z.plaetze) : 0, farbe = this.rechnerFarbe(t, z.zustand);
    const platz = h_flex().gap(8).items_center().child(h_flex().w(70).h(7).rounded(3).overflow_hidden().bg(t.selected)
      .when(voll > 0, el => el.child(div().h(7).flex_basis(0).flex_grow(voll).bg(aus ? t.dim : farbe))).when(z.plaetze > voll, el => el.child(div().h(7).flex_basis(0).flex_grow(z.plaetze - voll))))
      .child(`${z.belegt} von ${z.plaetze}`);
    const sitz = h_flex().gap(4).child(`${z.arbeiten} arbeiten · ${z.wartet} wartet · `)
      .child(div().text_color(z.ruht > 0 && z.zustand === "voll" ? t.working : aus ? t.dim : t.foreground).when(z.ruht > 0 && z.zustand === "voll", el => el.font_semibold()).child(`${z.ruht} ruhen`));
    const hinweis = aus ? z.hinweis.replace(/^nicht erreichbar,?\s*/, "") : z.hinweis; // #1370: vollständig in zweiter Zeile
    const zustand = v_flex().child(div().font_semibold().text_color(farbe).child(aus ? "nicht erreichbar" : z.zustand))
      .when(Boolean(hinweis), el => el.child(div().text_color(aus ? t.dim : t.muted).child(hinweis)));
    return h_flex().id(`lw-ra-${z.name}`).flex_none().min_h(26).py(3).px(4).gap(10).items_center().rounded(6).cursor_pointer().text_size(12).text_color(aus ? t.dim : t.foreground)
      .when(an, el => el.bg(t.selected)).hover(s => s.bg(t.raised))
      .on_click((_e, cx) => { this.filter = an ? null : id; this.h.focus(); cx.notify(); })
      .child(zelle(0, h_flex().gap(5).items_center().child(this.rechner(t, z.name)).child(div().truncate().font_semibold().child(z.name))))
      .child(zelle(1, platz)).child(zelle(2, div().truncate().child(prozessor))).child(zelle(3, div().child(z.druck ?? "–")))
      .child(zelle(4, sitz)).child(zelle(5, zustand));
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

  zoomSeite(t, bild, p) {
    const g = this.zoom && this.epicGruppen(p, true).find(x => x.z.nr === this.zoom.epic), oben = [];
    if (!g) this.zoom = null; // Epic nach dem Neuladen verschwunden: Stufe 2 gilt, Esc geht von dort zurück
    for (let v = g && this.zoom.von; v; v = v.von) { const z = p.epics.find(x => x.nr === v.epic); if (z) oben.unshift({ z, zoom: v }); } // Epics darüber
    return g ? this.epicZoom(t, p, g, oben) : this.projektKarte(t, bild, p);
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

  // Phasenspur (#1317, #1600): acht Segmente, gefüllt bis zur aktuellen Phase.
  spur(t, n, id) {
    const z = h_flex().mt(5).gap(2).children(SPUR.map((_s, k) => div().flex_none().w(15).h(4).rounded(2).bg(k <= n ? t.working : t.selected)));
    return id ? z.id(id) : z;
  }

  issueZeile(t, i, b) {
    const arbeit = i.stand === "wartet" || i.stand === "laeuft", farbe = { wartet: t.blocked, laeuft: t.working, fertig: t.ansi2 }[i.stand] ?? t.dim;
    const n = spurStand(i.phase);
    return h_flex().flex_none().w_full().min_h(arbeit ? 58 : 40).px(12).py(5).gap(18).items_center().border_b(1).border_color(t.border)
      .child(b[0](div()).text_size(12).text_color(t.muted).child(`#${i.nr}`))
      .child(b[1](v_flex().min_w(0)).child(div().truncate().text_size(12.5).when(arbeit, el => el.font_semibold()).text_color(i.stand === "fertig" ? t.muted : t.foreground).child(i.titel))
        .when(arbeit, el => el.child(this.spur(t, n))))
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

  // Ziehen (#1266): Griff am Zeilenanfang, Ziel beim Darüberfahren, Linie an der Zielzeile, Text unten in der Leiste.
  blGriff(t, k) {
    return div().id(`lw-bz-${k.repo}-${k.nr}`).flex_none().w(14).text_size(12).text_color(t.dim).cursor_grab().tooltip("verschieben").child("⠿")
      .on_mouse_down("left", (_e, cx) => { cx.stop_propagation(); Object.assign(this.bl, { zieh: { id: `${k.repo}#${k.nr}`, epic: Boolean(k.epic) }, ziel: null }); cx.notify(); });
  }
  blZiehbar(el, t, zeile, ort) {
    const b = this.bl, an = b.zieh && b.ziel?.zeile === zeile && b.ziel.ok;
    return el.on_hover((drueber, cx) => { if (drueber && b.zieh) { b.ziel = this.blZielVon(ort, zeile); cx.notify(); } })
      .when(Boolean(an), z => (b.ziel.unten ? z.border_b(2) : z.border_t(2)).border_color(t.accent));
  }
  // ort = { projekt, ohne (Zeile unter „Ohne Epic“), epicZeile }; Plätze aus der ungefilterten Gliederung.
  blZielVon(ort, zeile) {
    const b = this.bl, d = b.zieh, z = this.blZustand(), hier = zeile ? rf.wo(z.projekte, zeile) : { epic: null, platz: null };
    const ziel = ort.epicZeile && !d.epic ? { projekt: ort.projekt, epic: zeile, platz: null }
      : { projekt: ort.projekt, ...hier, ...(ort.ohne ? { gruppe: "ohneEpic" } : {}) };
    const von = rf.wo(z.projekte, d.id), a = rf.ziehen(z, d.id, ziel), ok = Boolean(a) && a.art !== "gesperrt";
    const unten = von.epic === ziel.epic && ziel.platz != null && von.platz != null && ziel.platz > von.platz;
    return { ...ziel, zeile, ok, unten, text: a?.art === "gesperrt" ? a.meldung : ok ? rf.vorschau(z.projekte, d.id, ziel) : null };
  }
  blLoslassen(cx) {
    const b = this.bl, d = b.zieh, ziel = b.ziel;
    if (!d) return;
    Object.assign(b, { zieh: null, ziel: null });
    if (ziel?.text) this.blAktion(rf.ziehen(this.blZustand(), d.id, ziel), cx);
    cx.notify();
  }

  blIssueZeile(t, i, tiefe, p, ohne = false) {
    const w = this.bl.wahl, prio = { hoch: t.blocked, mittel: t.working, niedrig: t.accent }[i.prio];
    return this.blZiehbar(this.blZeile(t, `lw-bi-${i.repo}-${i.nr}`, tiefe, [this.blGriff(t, i),
      div().flex_none().w(prio ? 7 : 0).h(7).rounded_full().when(Boolean(prio), el => el.bg(prio)),
      div().flex_none().text_size(12).text_color(t.dim).child(`#${i.nr}`),
      div().flex_1().min_w(0).truncate().text_size(12.5).text_color(t.foreground).child(i.titel),
      ...(i.herkunft ? [this.kappe(t, i.herkunft)] : []), ...(i.art === "Sonstiges" ? [] : [this.kappe(t, i.art)])],
    i.stand === "frei" ? i.alter : i.stand, this.blWahl(i), w?.repo === i.repo && w?.nr === i.nr), t, `${i.repo}#${i.nr}`, { projekt: p.name, ohne });
  }

  blEpic(t, e, tiefe, gefiltert, p) {
    const k = `e:${e.repo}#${e.nr}`, auf = this.istAuf(k, false), w = this.bl.wahl;
    return [this.blZiehbar(this.blZeile(t, `lw-be-${e.repo}-${e.nr}`, tiefe, [this.blGriff(t, e), this.pfeil(t, `lw-bp-${e.repo}-${e.nr}`, auf, this.klappen(k, false)), this.kappe(t, "Epic", t.accent),
      div().flex_none().text_size(12).text_color(t.dim).child(`#${e.nr}`), div().flex_1().min_w(0).truncate().text_size(12.5).font_semibold().text_color(t.foreground).child(e.titel)],
    gefiltert ? e.zahl : this.blFortschritt(t, e), this.blWahl(e), w?.repo === e.repo && w?.nr === e.nr)
      .when(this.blStrich === `${e.repo}#${e.nr}`, el => el.border_l(2).border_color(t.accent)), t, `${e.repo}#${e.nr}`, { projekt: p.name, epicZeile: true }),
    ...(auf ? [...e.unter.flatMap(u => this.blEpic(t, u, tiefe + 1, gefiltert, p)), ...e.issues.map(i => this.blIssueZeile(t, i, tiefe + 1, p))] : [])];
  }

  blProjekt(t, p, gefiltert) {
    const k = `p:${p.name}`, auf = this.istAuf(k, true), ko = `o:${p.name}`, ohneAuf = this.istAuf(ko, true);
    const kopf = this.blZeile(t, `lw-bpr-${p.name}`, 0, [this.pfeil(t, `lw-bpp-${p.name}`, auf, this.klappen(k, true)),
      div().flex_1().min_w(0).truncate().text_size(14).font_semibold().text_color(t.foreground).child(p.name)],
    gefiltert ? p.zahl : p.offen ? `${p.offen} offen` : "nichts offen", (_e, cx) => {
      Object.assign(this.bl, { projekt: gleicheGruppe(p, this.bl.projekt) && !this.bl.wahl ? null : zielVon(p), wahl: null }); this.h.focus(); cx.notify(); },
    gleicheGruppe(p, this.bl.projekt) && !this.bl.wahl);
    if (!auf) return [kopf];
    const ohne = p.ohneEpic.length ? [this.blZiehbar(this.blZeile(t, `lw-bo-${p.name}`, 1, [this.pfeil(t, `lw-bop-${p.name}`, ohneAuf, this.klappen(ko, true)),
      div().flex_1().text_size(12.5).font_semibold().text_color(t.muted).child("Ohne Epic")], `${p.ohneEpic.length} offen`, this.klappen(ko, true)), t, null, { projekt: p.name, ohne: true }),
    ...(ohneAuf ? p.ohneEpic.map(i => this.blIssueZeile(t, i, 2, p, true)) : [])] : [];
    return [kopf, ...p.epics.flatMap(e => this.blEpic(t, e, 1, gefiltert, p)), ...ohne];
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
      .when(!gefiltert || Boolean(b.zieh), el => el.child(klein(b.zieh ? b.ziel?.text ?? "" : "Klick auf eine Zeile wählt sie aus, die Auswertung oben folgt.")))
      .child(div().flex_1())
      .when(!gefiltert, el => el.child(this.knopf(t, "lw-bk", b.alle === false ? "Alles aufklappen" : "Alles zuklappen", (_e, cx) => {
        Object.assign(b, { alle: b.alle === false, auf: {} }); this.h.focus(); cx.notify(); }, "leer")));
  }

  backlogSeite(t, alle, liste) {
    const b = this.bl, alleP = b.vorlaeufig ?? rf.sortieren(gliedern(b.github, alle, liste, Date.now(), stand().namen ?? {}, this.amLeitstand), b.datei, b.teile);
    b.projekte = alleP;
    const sicht = this.blSicht(alleP), a = sicht.a, n = b.nachricht;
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
      .children(fehler).children(n ? [meldung("lw-brm", n.text, n.knopf, n.tun && ((_e, cx) => n.tun(cx)))] : []).children(fertig).children(hinweise.map((h, n) => meldung(`lw-br-${n}`, h.text, "Rest laden", (_e, cx) => { if (h.weiter && !b.laedt) this.backlogLaden(cx, h); })))
      .child(this.blLeiste(t, sicht, f, gesamt, gefiltert))
      .child(v_flex().id("lw-bl").flex_1().min_h(0).pb(80).border_t(1).border_color(t.border).overflow_y_scrollbar().children(zeilen)
        .on_window_mouse_up("left", (_e, cx) => this.blLoslassen(cx)).on_hover((drin, cx) => { if (!drin && b.zieh) { b.ziel = null; cx.notify(); } }));
    const breite = Math.max(300, Math.min(420, this.breite * 0.28));
    return h_flex().size_full().items_start().child(haupt).child(v_flex().flex_none().w(breite).h_full().children(this.blReihe(t))
      .child(this.kontext(t, b.wahl, breite, this.blIssue(), { leer: "Klick auf ein Issue zeigt hier, worum es geht.", ziel: "Fertig, wenn", auf: "Auf GitHub öffnen" })));
  }

  // Rechts über dem Issue (#1266): Platz, Knöpfe aus reihenfolge.knoepfe, die Epic-Auswahl mit Suchfeld.
  blReihe(t) {
    const b = this.bl, z = this.blZustand(), platz = z.gewaehlt && rf.platzText(z.projekte, z.gewaehlt);
    if (!platz) return [];
    return [v_flex().flex_none().w_full().gap(6).px(14).py(10).border_b(1).border_color(t.border).child(this.label(t, "Reihenfolge"))
      .child(this.still(t, "Was oben steht, kommt als Nächstes dran.")).child(div().text_size(12.5).text_color(t.foreground).child(platz))
      .child(h_flex().flex_wrap().gap(6).children(rf.knoepfe(z).map((x, k) => this.knopf(t, `lw-brk-${k}`, x.text, (_e, cx) => { if (x.aktion) this.blAktion(x.aktion, cx); })
        .when(!x.aktion, el => el.opacity(0.4)))))
      .children(b.epicWahl && this.blSuche ? [this.epicFenster(t)] : [])];
  }

  epicFenster(t) {
    const w = this.bl.epicWahl, a = rf.epicAuswahl(this.bl.projekte, w.id, this.blSuche.value());
    const waehle = x => (_e, cx) => { this.epicZu(cx); this.blAktion(rf.ziehen(this.blZustand(), w.id, { projekt: w.projekt, epic: x.epic, platz: null }), cx); };
    return v_flex().id("lw-bew").w_full().max_h(280).p(6).gap(2).rounded(10).border(1).border_color(t.border).bg(t.raised).overflow_y_scrollbar()
      .child(Input.new(this.blSuche).w_full().h(32).px(10).rounded(8).border(1).border_color(t.input).bg(t.background).text_size(13))
      .children(a.eintraege.map((x, k) => h_flex().id(`lw-bew-${k}`).flex_none().h(28).px(8).gap(8).items_center().rounded(6).cursor_pointer().hover(s => s.bg(t.hover))
        .on_click(waehle(x)).child(div().flex_1().min_w(0).truncate().text_size(12.5).child(x.titel)).children(x.hinweis ? [this.kappe(t, x.hinweis)] : [])));
  }

  // --- Rahmen ----------------------------------------------------------------------------------------
  // Knopf < oder > neben dem Umschalter (#1707); der Tooltip nennt Ziel und Kürzel, ohne Ziel ausgegraut und wirkungslos.
  sprungKnopf(t, schritt) {
    const z = this.sprungZiel(schritt), [id, zeichen, wort, ohne, kuerzel] = schritt < 0 ? ["lw-zurueck", "<", "Zurück", "Zurück", "⌘Ö"] : ["lw-vor", ">", "Vor", "Vorwärts", "⌘Ä"];
    return h_flex().id(id).flex_none().size(26).items_center().justify_center().rounded_full().border(1).border_color(t.border).text_size(13).font_semibold()
      .text_color(z ? t.foreground : t.dim).tooltip(z ? `${wort} zu ${z.name} (${kuerzel})` : ohne)
      .when(Boolean(z), el => el.cursor_pointer().hover(s => s.bg(t.hover)).on_click((_e, cx) => { this.springen(schritt); cx.notify(); }))
      .when(!z, el => el.opacity(0.4)).child(zeichen);
  }

  kopfzeile(t) {
    const { ansicht } = stand(), klassisch = ansicht === "klassisch", zeige = (_e, cx) => { merke(this.breite >= 1200 ? { ticket: true } : { ticketTrotzdem: true }); this.ticketSchalten(); cx.notify(); };
    return h_flex().size_full().pl(84).pr(10).gap(10).items_center().bg(t.chrome)
      .on_size_change((g, cx) => { const b = g.width / (settings()?.zoom || 1); if (this.gemessen && Math.abs(b - this.breite) <= 1) return;
        Object.assign(this, { breite: b, gemessen: true }); this.ticketSchalten(); cx.notify(); })
      .child(h_flex().flex_none().p(2).gap(2).rounded(9).border(1).border_color(t.border).bg(t.hover).children(ANSICHTEN.map(([id, name, kuerzel]) => h_flex().id(`lw-k-${id}`)
        .h(24).px(10).gap(7).items_center().rounded(7).cursor_pointer().text_size(12).font_semibold().hover(s => s.text_color(t.foreground))
        .text_color(id === ansicht ? t.foreground : t.muted).when(id === ansicht, el => el.bg(t.selected)).on_click(() => zeigen(id)).child(name)
        .child(div().text_size(10.5).text_color(t.dim).child(kuerzel)))))
      .children(klassisch ? [h_flex().flex_none().gap(6).children([-1, 1].map(schritt => this.sprungKnopf(t, schritt)))] : [])
      .child(div().flex_1())
      .when(klassisch && ticketKnopf({ an: this.ticketAn, zustand: this.ticketArt }), el => el.child(this.knopf(t, "lw-t-an", "Ticket zeigen", zeige)))
      .when(!klassisch, el => el.child(h_flex().id("lw-suche") // in „Klassisch“ sucht die Seitenleiste der App (#1707)
        .flex_none().h(26).w(230).px(10).items_center().rounded(8).border(1).border_color(t.border).cursor_pointer().text_size(12).text_color(t.dim)
        .hover(s => s.bg(t.hover)).on_click(() => run("app.palette")).child(div().flex_1().child("Suchen oder starten")).child("⇧⌘P")));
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
        .child(markdown(`lw-md-${n.um}`, g.antwort))));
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

  render() {
    const t = theme();
    if (this.teil === "kopf") return this.kopfzeile(t);
    if (this.teil === "offen") return this.offenSeite(t);
    const alle = this.alle();
    if (this.teil === "ticket") return this.ticketSeite(t, alle);
    if (this.teil === "leiste") return themaAuf() ? div() : v_flex().size_full().overflow_hidden().bg(t.surface).text_color(t.foreground).child(this.leiste(t, alle));
    const liste = this.stapel(alle), bild = cockpit(alle, liste, this.github, stand().namen ?? {}, beauftragt(terminals()), this.amLeitstand), p = bild.projekte.find(q => gleicheGruppe(q, this.projekt));
    const stapelt = this.breite < 760, rechts = Math.max(300, Math.min(420, Math.round(this.breite * 0.28))); // Leiste „Jetzt gerade“ immer da (#1334), schmal darunter
    const wahl = themaAuf(), a = wahl && this.themaStand(wahl);
    const seite = a ? this.themaSeite(t, a) : stand().ansicht === "backlog" ? this.backlogSeite(t, alle, liste)
      : (stapelt ? v_flex().size_full() : h_flex().size_full().items_start()).child(p ? this.zoomSeite(t, bild, p) : this.landkarte(t, bild)) // links zuerst: zoomSeite prüft das Epic
        .child(this.jetzt(t, bild, p, rechts, stapelt));
    return v_flex().id("openspec-cockpit").size_full().overflow_hidden().bg(t.background).text_color(t.foreground).track_focus(this.h)
      .on_size_change((g, cx) => { const b = g.width / (settings()?.zoom || 1); if (Math.abs(b - this.breite) > 1) { this.breite = b; cx.notify(); } })
      .on_key_down((e, cx) => this.tastendruck(e, cx))
      .child(div().relative().flex_1().min_h(0).w_full().overflow_hidden().child(seite).children(this.hinweis(t)));
  }
}

// Landkarte und Leiste „Jetzt gerade“ (#1334) liegen in leiste.js; sie bekommen die Bausteine von hier, damit leiste.js ohne gpui/herdr lädt.
Object.assign(OpenspecCockpit.prototype, leisteTeile({ div, h_flex, v_flex, oeffnen, merke, stand }));
