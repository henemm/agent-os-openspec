# Vorläufig (#1772): schreibt in die eingerichtete Kopie des Mods eine Spur der Werte zur Laufzeit.
import sys
from pathlib import Path

ziel = Path(sys.argv[1]).resolve()
datei = Path.home() / ".config/herdr-app/mods/openspec-bild/main.js"
text = datei.read_text(encoding="utf-8")
alt = "const fokus = focused(), terminal = zielTerminal(fokus, panes());"
assert text.count(alt) == 1
neu = alt + """
      const spur = {};
      try { spur.fokus = fokus; } catch (e) { spur.fokus = String(e); }
      try { spur.panes = panes(); } catch (e) { spur.panes = String(e); }
      spur.terminal = terminal;
      const probe = async (name, c, a) => {
        try { spur[name] = await exec(c, a, { timeout: 20000 }); } catch (e) { spur[name] = "FEHLER " + String(e); }
      };
      await probe("orte", "sh", ["-c", "command -v python3 hc sips; pwd"]);
      await probe("get", "hc", ["get", "--json", String(terminal)]);
      await probe("suche", "python3", ["-I", "-c", SUCHSKRIPT, String(terminal)]);
      await exec("sh", ["-c", 'printf "%s" "$1" > "$2"', "sh", JSON.stringify(spur, null, 1), "ZIEL"], {});
""".replace("ZIEL", str(ziel))
text = text.replace(alt, neu).replace('rechnerVon } from "./bild.js"', 'rechnerVon, SUCHSKRIPT } from "./bild.js"')
datei.write_text(text, encoding="utf-8")
