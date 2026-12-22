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

function hash(text) { // FNV-1a, 32 Bit
  let h = 0x811c9dc5;
  for (const z of new TextEncoder().encode(text)) h = Math.imul(h ^ z, 0x01000193) >>> 0;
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
      openOverlay({ mod: "openspec-bild", kind: "dialog", width: 0.9, height: 0.9,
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
      deps.openOverlay({ mod: "openspec-bild", kind: "dialog", width: 0.9, height: 0.9,
                         props: { ...bild, liste, index: Math.max(0, liste.indexOf(quelle)) } });
      return "handled";
    }
  } catch { /* Rückfall unten */ }
  try { deps.notify(DATEI_MELDUNG); } catch { /* Meldung ist Zugabe */ }
  return "pass";
}
