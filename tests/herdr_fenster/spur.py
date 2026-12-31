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
      await probe("orte", "sh", ["-c", "for p in python3 hc sips; do command -v $p || echo fehlt $p; done; echo $PATH"]);
      await probe("get", "hc", ["get", "--json", String(terminal)]);
      await probe("suche", "python3", ["-I", "-c", SUCHSKRIPT, String(terminal)]);
      spur.deps = deps();
      const protokoll = [];
      const exec2 = async (c, a, o) => { try { const r = await exec(c, a, o); protokoll.push([a.slice(-3), o, r]); return r; } catch (e) { protokoll.push([a.slice(-3), o, "FEHLER " + String(e)]); throw e; } };
      try { spur.hole = await hole("/home/runner/probe/bild3.png", null, { ...deps(), exec: exec2 }); } catch (e) { spur.hole = "FEHLER " + String(e); }
      spur.protokoll = protokoll;
      await exec("sh", ["-c", 'printf "%s" "$1" > "$2"', "sh", JSON.stringify(spur, null, 1), "ZIEL"], {});
""".replace("ZIEL", str(ziel))
text = text.replace(alt, neu).replace('rechnerVon } from "./bild.js"', 'rechnerVon, SUCHSKRIPT } from "./bild.js"')
datei.write_text(text, encoding="utf-8")
