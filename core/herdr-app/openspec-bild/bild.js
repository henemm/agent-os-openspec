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
      openOverlay({ mod: "openspec-bild", kind: "dialog", width: 0.9, height: 0.9,
                    props: { pfad: `${anzeige ?? ordner}/${befehl.name}`, ...masse } });
      return "handled";
    }
  } catch { /* Rückfall unten */ }
  try { notify(MELDUNG); } catch { /* Meldung ist Zugabe */ }
  return "pass";
}
