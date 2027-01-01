// Bild-Links (#1311): reine Logik ohne "herdr"-Import (läuft auch unter node).
// Regeln buchstabengleich mit "pattern" in mod.json (Rust-Regex, JS und Python gleich).
export const REGELN = [
  "^https://github\\.com/user-attachments/assets/[0-9A-Za-z-]+(?:[?#].*)?$",
  "^https://private-user-images\\.githubusercontent\\.com/.+",
  "^https://github\\.com/[^/]+/[^/]+/assets/[0-9]+/[0-9A-Za-z-]+(?:[?#].*)?$",
];
const MUSTER = REGELN.map(r => new RegExp(r));

export const istBild = url => typeof url === "string" && MUSTER.some(m => m.test(url));

const ohneAbfrage = url => String(url).split(/[?#]/, 1)[0];

function hash(text) { // FNV-1a, 32 Bit, über UTF-8; TextEncoder gibt es in der App nicht (#1772)
  let h = 0x811c9dc5;
  for (const t of encodeURIComponent(text).match(/%..|./g) ?? []) {
    const z = t.length === 3 ? parseInt(t.slice(1), 16) : t.charCodeAt(0);
    h = Math.imul(h ^ z, 0x01000193) >>> 0;
  }
  return h.toString(16).padStart(8, "0");
}

// Fester Name aus der Adresse (ohne Abfrageteil, der bei private-user-images wechselt).
export function dateiname(url) {
  const pfad = ohneAbfrage(url);
  const id = (pfad.split("/").pop() || "").replace(/[^0-9A-Za-z-]/g, "").slice(0, 64) || "bild";
  return `${id}-${hash(pfad)}`;
}

// POSIX sh: $1 Adresse, $2 Ordner, $3 Name. Das Token geht nur über die Pipe (printf ist eingebaut)
// als Kopfzeile an curl, nie als Argument, in eine Datei oder auf die Ausgabe; nur an github.com.
export const SKRIPT = `set -u
mkdir -p "$2" || exit 1
f="$2/$3"
if [ ! -s "$f" ]; then
  tmp=$(mktemp "$2/.laden.XXXXXX") || exit 1
  trap 'rm -f "$tmp"' EXIT
  trap 'exit 1' HUP INT TERM
  case $1 in
    https://github.com/*)
      tok=$(gh auth token) && [ -n "$tok" ] || exit 1
      printf 'Authorization: Bearer %s\\n' "$tok" | curl -fsSL --max-time 20 -H @- -o "$tmp" -- "$1" || exit 1
      tok= ;;
    *) curl -fsSL --max-time 20 -o "$tmp" -- "$1" < /dev/null || exit 1 ;;
  esac
  [ -s "$tmp" ] && mv -f "$tmp" "$f" || exit 1
fi
m=$(sips -g pixelWidth -g pixelHeight "$f" 2>/dev/null) || { rm -f "$f"; exit 1; }
b=$(printf '%s\\n' "$m" | sed -n 's/^ *pixelWidth: *\\([0-9][0-9]*\\).*/\\1/p')
h=$(printf '%s\\n' "$m" | sed -n 's/^ *pixelHeight: *\\([0-9][0-9]*\\).*/\\1/p')
[ -n "$b" ] && [ -n "$h" ] || { rm -f "$f"; exit 1; }
printf '%s %s\\n' "$b" "$h"
`;

export function ladeBefehl(url, ordner) {
  const name = dateiname(url);
  return { command: "sh", args: ["-c", SKRIPT, "sh", url, ordner, name], name };
}

export function parseMasse(stdout) {
  const t = typeof stdout === "string" ? stdout.trim().match(/^(\d+) (\d+)$/) : null;
  if (!t) return null;
  const breite = Number(t[1]), hoehe = Number(t[2]);
  return breite > 0 && hoehe > 0 ? { breite, hoehe } : null;
}

const positiv = x => typeof x === "number" && Number.isFinite(x) && x > 0;

// Nie größer als die Pixelmaße und die Fläche, Seitenverhältnis bleibt; ungültig: {0, 0}.
export function passt(breite, hoehe, flaecheB, flaecheH) {
  if (![breite, hoehe, flaecheB, flaecheH].every(positiv)) return { breite: 0, hoehe: 0 };
  const f = Math.min(1, flaecheB / breite, flaecheH / hoehe);
  return { breite: Math.min(breite, flaecheB, Math.round(breite * f)),
           hoehe: Math.min(hoehe, flaecheH, Math.round(hoehe * f)) };
}

const MELDUNG = { title: "Bild nicht geladen", body: "Es öffnet sich im Browser.", level: "error" };

// handleLink-Logik: "handled" mit Dialog, sonst "pass" (Browser), bei Fehlern mit Meldung.
// `ordner`: absoluter Zwischenspeicher für die Shell; `anzeige`: derselbe Ordner für image().
export async function behandle(click, { exec, openOverlay, notify, ordner, anzeige }) {
  const url = click?.link?.kind === "url" ? click.link.url : null;
  if (!istBild(url)) return "pass";
  const befehl = ladeBefehl(url, ordner);
  try {
    const lauf = await exec(befehl.command, befehl.args, { timeout: 25000 });
    const masse = lauf?.code === 0 ? parseMasse(lauf.stdout) : null;
    if (masse) {
      const pfad = `${anzeige ?? ordner}/${befehl.name}`;
      openOverlay({ mod: "openspec-bild", kind: "dialog", width: 1, height: 1,
                    props: { pfad, ...masse, liste: [pfad], index: 0 } });
      return "handled";
    }
  } catch { /* Rückfall unten */ }
  try { notify(MELDUNG); } catch { /* Meldung ist Zugabe */ }
  return "pass";
}

// --- Bild-Dateien, Zoom, Verschieben, Blättern (#1448) ---------------------------------
// Datei-Regel buchstabengleich mit mod.json (kind "file"); ohne (?i), das JS nicht kennt.
export const DATEI_REGEL = "\\.(?:[pP][nN][gG]|[jJ][pP][eE]?[gG]|[gG][iI][fF]|[wW][eE][bB][pP])$";
const DATEI_MUSTER = new RegExp(DATEI_REGEL);
const PFAD_IM_TEXT = /[^\s()[\]{}<>"'`,;|]+\.(?:png|jpe?g|gif|webp)(?![0-9A-Za-z_])/gi;

export const istBildPfad = pfad => typeof pfad === "string" && DATEI_MUSTER.test(pfad);

const endlich = x => typeof x === "number" && Number.isFinite(x);
const klemme = (x, min, max) => Math.min(max, Math.max(min, x));
export const ZOOM_MAX = 8;

// Neuer Zoomstand: 1 = passend, höchstens ZOOM_MAX; Schritt 0 oder ungültig: passend.
export function zoomen(stand, schritt) {
  if (!endlich(stand) || !endlich(schritt) || schritt === 0) return 1;
  return klemme(stand * schritt, 1, ZOOM_MAX);
}

// Versatz so, dass das vergrößerte Bild die Fläche nie freigibt; ohne Überstand mittig.
export function verschieben(zoom, versatz, bild, flaeche) {
  if (!endlich(zoom) || zoom <= 1) return { x: 0, y: 0 };
  const m = passt(bild?.breite, bild?.hoehe, flaeche?.breite, flaeche?.hoehe);
  const achse = (wert, groesse, platz) => {
    const ueber = Math.max(0, (groesse * zoom - platz) / 2);
    return endlich(wert) && ueber > 0 ? klemme(wert, -ueber, ueber) : 0;
  };
  return { x: achse(versatz?.x, m.breite, flaeche?.breite), y: achse(versatz?.y, m.hoehe, flaeche?.hoehe) };
}

// Nächster Index in Richtung (-1/+1), ohne Umlauf.
export function blaettern(liste, index, richtung) {
  const n = Array.isArray(liste) ? liste.length : 0;
  if (n <= 1) return 0;
  const i = endlich(index) ? Math.trunc(index) : 0;
  return klemme(i + Math.sign(endlich(richtung) ? richtung : 0), 0, n - 1);
}

function aufloesen(pfad, cwd) {
  if (typeof pfad !== "string" || !pfad) return null;
  if (pfad.startsWith("/")) return pfad;
  if (typeof cwd !== "string" || !cwd.startsWith("/")) return null;
  return `${cwd.replace(/\/+$/, "")}/${pfad.replace(/^(?:\.\/)+/, "")}`;
}

async function lesbarSicher(lesbar, pfad) {
  try { return Boolean(await lesbar(pfad)); } catch { return false; }
}

// Lesbare Bildpfade aus den Zeilen, einmal, in Reihenfolge; der geklickte ist immer dabei.
export async function bildpfade(zeilen, cwd, geklickt, lesbar) {
  const ziel = aufloesen(geklickt, cwd);
  const gesehen = new Set(), liste = [];
  for (const zeile of Array.isArray(zeilen) ? zeilen : []) {
    for (const treffer of String(zeile).match(PFAD_IM_TEXT) ?? []) {
      const p = aufloesen(treffer, cwd);
      if (!p || gesehen.has(p)) continue;
      gesehen.add(p);
      if (p === ziel || await lesbarSicher(lesbar, p)) liste.push(p);
    }
  }
  if (ziel && !liste.includes(ziel)) liste.push(ziel);
  return liste;
}

// POSIX sh: $1 Quelldatei, $2 Ordner, $3 Name; Maße wie beim Laden (sips).
const KOPIER_SKRIPT = `set -u
mkdir -p "$2" || exit 1
f="$2/$3"
tmp=$(mktemp "$2/.kopie.XXXXXX") || exit 1
trap 'rm -f "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
cp -- "$1" "$tmp" && [ -s "$tmp" ] && mv -f "$tmp" "$f" || exit 1
${SKRIPT.slice(SKRIPT.indexOf("m=$(sips"))}`;

const kopierName = pfad =>
  `${hash(pfad)}-${(pfad.split("/").pop() || "").replace(/[^0-9A-Za-z.-]/g, "").slice(0, 64) || "bild"}`;

// Kopiert eine lokale Bilddatei in den Zwischenspeicher; {pfad, breite, hoehe} oder null.
export async function kopiere(quelle, { exec, ordner, anzeige }) {
  const name = kopierName(quelle);
  const lauf = await exec("sh", ["-c", KOPIER_SKRIPT, "sh", quelle, ordner, name], { timeout: 15000 });
  const masse = lauf?.code === 0 ? parseMasse(lauf.stdout) : null;
  return masse ? { pfad: `${anzeige ?? ordner}/${name}`, ...masse } : null;
}

const DATEI_MELDUNG = { title: "Bild nicht geladen", body: "Es öffnet sich im Standardprogramm.", level: "error" };

// handleLink für Bild-Dateipfade: kopieren, Dialog mit Liste zum Blättern, sonst "pass".
export async function behandleDatei(click, deps) {
  const link = click?.link;
  const cwd = deps.cwd ?? click?.source?.cwd ?? null;
  const quelle = link?.kind === "file" && istBildPfad(link.path) ? aufloesen(link.path, cwd) : null;
  if (!quelle) return "pass";
  try {
    const bild = await kopiere(quelle, deps);
    if (bild) {
      const liste = await bildpfade(deps.zeilen, cwd, quelle, deps.lesbar);
      deps.openOverlay({ mod: "openspec-bild", kind: "dialog", width: 1, height: 1,
                         props: { ...bild, liste, index: Math.max(0, liste.indexOf(quelle)) } });
      return "handled";
    }
  } catch { /* Rückfall unten */ }
  try { deps.notify(DATEI_MELDUNG); } catch { /* Meldung ist Zugabe */ }
  return "pass";
}

// --- Bilder dieser Sitzung fenstergroß (#1693) -------------------------------------------
// Rechner einer Adresse "<rechner>/<id>", lokal null.
export function rechnerVon(adresse) {
  const i = typeof adresse === "string" ? adresse.indexOf("/") : -1;
  return i > 0 ? adresse.slice(0, i) : null;
}

// Terminal mit Tastaturfokus, sonst das der fokussierten Pane, sonst null.
export function zielTerminal(fokus, panes) {
  const gueltig = t => (typeof t === "string" && t ? t : null);
  if (gueltig(fokus?.terminal)) return fokus.terminal;
  const liste = Array.isArray(panes) ? panes : [];
  const pane = liste.find(p => (fokus?.pane ? p?.pane === fokus.pane : p?.focused === true));
  return gueltig(pane?.terminal);
}

// Python (python3 -I -c SUCHSKRIPT <terminal>): Bildpfade aus dem Claude-Verlauf der Sitzung im
// Terminal (mit Read gelesen oder mit SendUserFile geschickt), lesbar, je Pfad einmal, neuestes zuerst. Liest nur, gibt nur Pfade aus.
export const SUCHSKRIPT = `import glob, json, os, shutil, subprocess, sys
ENDUNGEN = (".png", ".jpg", ".jpeg", ".gif", ".webp")

def lauf(befehl):
    r = subprocess.run(befehl, capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)
    return r.stdout if r.returncode == 0 else ""

def sitzung(wurzel):
    kinder = {}
    for zeile in lauf(["ps", "-A", "-o", "pid=,ppid="]).splitlines():
        teile = zeile.split()
        if len(teile) == 2 and teile[0].isdigit() and teile[1].isdigit():
            kinder.setdefault(int(teile[1]), []).append(int(teile[0]))
    ordner = os.path.join(os.path.expanduser("~"), ".claude", "sessions")
    offen, gesehen = [wurzel], set()
    while offen:
        pid = offen.pop(0)
        if pid in gesehen:
            continue
        gesehen.add(pid)
        try:
            with open(os.path.join(ordner, "%d.json" % pid), encoding="utf-8") as f:
                sid = json.load(f).get("sessionId")
            if isinstance(sid, str) and sid and all(z.isalnum() or z == "-" for z in sid):
                return sid
        except Exception:
            pass
        offen.extend(kinder.get(pid, []))
    return None

def genannte(teil):
    eingabe = teil.get("input")
    if teil.get("type") != "tool_use" or not isinstance(eingabe, dict):
        return []
    if teil.get("name") == "Read":
        return [eingabe.get("file_path")]
    dateien = eingabe.get("files") if teil.get("name") == "SendUserFile" else None
    return dateien if isinstance(dateien, list) else []

def bilder(datei):
    zuletzt = {}
    with open(datei, encoding="utf-8", errors="replace") as f:
        for n, zeile in enumerate(f):
            try:
                eintrag = json.loads(zeile)
                inhalt = eintrag.get("message", {}).get("content")
            except Exception:
                continue
            for teil in inhalt if isinstance(inhalt, list) else []:
                for pfad in genannte(teil) if isinstance(teil, dict) else []:
                    if isinstance(pfad, str) and pfad.lower().endswith(ENDUNGEN):
                        pfad = os.path.normpath(os.path.join(str(eintrag.get("cwd") or ""), pfad))
                        if os.path.isabs(pfad):
                            zuletzt[pfad] = n
    return [p for p in sorted(zuletzt, key=zuletzt.get, reverse=True)
            if os.path.isfile(p) and os.access(p, os.R_OK)]

def main():
    hc = shutil.which("hc") or os.path.expanduser("~/.local/bin/hc")  # fern oft nicht im Suchpfad
    pid = int(json.loads(lauf([hc, "get", "--json", sys.argv[1]]))["pid"])
    sid = sitzung(pid)
    if not sid:
        return
    muster = os.path.join(os.path.expanduser("~"), ".claude", "projects", "*", sid + ".jsonl")
    for datei in sorted(glob.glob(muster), key=os.path.getmtime, reverse=True)[:1]:
        for pfad in bilder(datei):
            print(pfad)

try:
    main()
except Exception:
    pass
`;

export const BILD_HOECHSTENS = 10 * 1024 * 1024; // wie die Cockpit-Bilder (#1394)

// POSIX sh: $1 Rechner, $2 Pfad dort, $3 Ordner, $4 Name; höchstens BILD_HOECHSTENS Bytes, Maße per sips.
const FERN_SKRIPT = `set -u
mkdir -p "$3" || exit 1
f="$3/$4"
tmp=$(mktemp "$3/.fern.XXXXXX") || exit 1
rc="$tmp.rc"
trap 'rm -f "$tmp" "$rc"' EXIT
trap 'exit 1' HUP INT TERM
PATH="$PATH:$HOME/.local/bin"
{ hc exec --on "$1" --timeout 20 /bin/cat -- "$2" 2>/dev/null < /dev/null; echo $? > "$rc"; } | head -c ${BILD_HOECHSTENS + 1} > "$tmp"
[ "$(cat "$rc" 2>/dev/null)" = 0 ] || exit 1
n=$(wc -c < "$tmp" | tr -d ' ') && [ "$n" -gt 0 ] && [ "$n" -le ${BILD_HOECHSTENS} ] && mv -f "$tmp" "$f" || exit 1
${SKRIPT.slice(SKRIPT.indexOf("m=$(sips"))}`;

// Holt ein Bild in den Zwischenspeicher: lokal kopieren, fern über hc exec; {pfad, breite, hoehe} oder null.
export async function hole(quelle, rechner, deps) {
  if (!rechner) return kopiere(quelle, deps);
  const name = kopierName(`${rechner}:${quelle}`);
  const lauf = await deps.exec("sh", ["-c", FERN_SKRIPT, "sh", rechner, quelle, deps.ordner, name], { timeout: 25000 });
  const masse = lauf?.code === 0 ? parseMasse(lauf.stdout) : null;
  return masse ? { pfad: `${deps.anzeige ?? deps.ordner}/${name}`, ...masse } : null;
}

export const KEINE_SITZUNG = "Keine Sitzung gewählt", KEINE_BILDER = "Keine Bilder in dieser Sitzung";

// Bildpfade der Sitzung im Terminal, neuestes zuerst; ohne Verlauf lokal aus dem Terminaltext.
async function suche(terminal, rechner, deps) {
  const kennung = rechner ? terminal.slice(rechner.length + 1) : terminal;
  let liste = [];
  try {
    const lauf = await deps.exec("python3", ["-I", "-c", SUCHSKRIPT, kennung],
                                 rechner ? { timeout: 20000, on: rechner } : { timeout: 20000 });
    if (lauf?.code === 0) liste = String(lauf.stdout ?? "").split("\n").filter(p => p.startsWith("/"));
  } catch { /* Rückfall unten */ }
  if (liste.length || rechner) return liste;
  return (await bildpfade(deps.zeilen, deps.cwd, null, deps.lesbar).catch(() => [])).reverse();
}

// Klick auf die Lupe: genau das angeklickte Bild zuerst, nie ersatzweise ein anderes.
// {pfad, breite, hoehe, liste, index} oder null (mit Meldung).
export async function startbild(start, terminal, deps) {
  const bild = await hole(start[0], rechnerVon(terminal), deps).catch(() => null);
  if (bild) return { ...bild, liste: start, index: 0 };
  try { deps.notify({ title: "Bild nicht geladen", level: "error" }); } catch { /* Zugabe */ }
  return null;
}

// Die übrigen Bilder der Sitzung hinter den angeklickten, zum Blättern.
export async function ergaenze(start, terminal, deps) {
  return [...new Set([...start, ...await suche(terminal, rechnerVon(terminal), deps)])];
}

// Alle Bilder der Sitzung im Terminal, neuestes zuerst; das erste, das kommt, ist geladen.
// {pfad, breite, hoehe, liste, index} oder null (mit Meldung).
export async function sammle(terminal, deps) {
  const melde = title => { try { deps.notify({ title, level: "info" }); } catch { /* Zugabe */ } };
  if (typeof terminal !== "string" || !terminal) { melde(KEINE_SITZUNG); return null; }
  const rechner = rechnerVon(terminal);
  const liste = await suche(terminal, rechner, deps);
  for (let index = 0; index < liste.length; index++) {
    const bild = await hole(liste[index], rechner, deps).catch(() => null);
    if (bild) return { ...bild, liste, index };
  }
  melde(KEINE_BILDER);
  return null;
}
