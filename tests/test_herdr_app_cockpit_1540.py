"""#1540: Rechnerübersicht im Cockpit: Zeilen mit zweizeiligem Zustand überlagern sich nicht. Jede Zeile `lw-ra-<Name>` darf
im scrollenden Behälter nicht zusammengeschoben werden (`flex_none`), sonst bleibt sie einzeilig hoch und die Texte
liegen übereinander; Kopf `lw-ra-kopf` ebenso. Nur erfundene Daten (Harness aus #1370)."""
from test_herdr_app_cockpit_1229 import braucht_node
from test_herdr_app_cockpit_1370 import REIHE, finde, zeichnen, zeilen_ids  # noqa: F401
from test_herdr_app_cockpit_1262 import jsa, r  # noqa: F401


@braucht_node
def test_zeilen_der_rechnertabelle_werden_nicht_zusammengeschoben(tmp_path, monkeypatch):
    b = zeichnen(tmp_path, monkeypatch, geteilt={"rechnerOffen": True})[0]
    ids = zeilen_ids(b)
    assert ids, "Tabellenzeilen fehlen"
    for i in [*ids, "lw-ra-kopf"]:
        assert "flex_none" in finde(b["baum"], i)["s"], f"{i} kann schrumpfen und überlagert die Nachbarzeile"
