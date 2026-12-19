"""Antwort bleibt stehen (#1269) und Auswahl ohne Treffer (#1268). Logik über node."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_herdr_app_cockpit_1229 as basis  # noqa: E402
from test_herdr_app_anzeige_1264 import js, braucht_node  # noqa: E402,F401

pytestmark = braucht_node


def leitstand(status="idle", turn=4):
    return {"address": "imac/t1", "projekt": "shop", "rechner": "iMac", "status": status, "titel": "Leitstand shop",
            "terminal": {"turn": turn, "state": "live", "labels": {"openspec.rolle": "leitstand"}}}


def stand(js, s, g, **n):
    n = {"text": "x", "adresse": "imac/t1", "phase": "da", "turn": 4, "arbeitete": False, **n}
    return js("return g.standVon(d.n, d.s, d.g).art;", n=n, s=s, g=g)


DA = {"gelesen": True, "antwort": "Fertig."}


class TestAntwortBleibt:
    def test_beantwortet_und_arbeitet_weiter_zeigt_antwort(self, js):
        assert stand(js, leitstand("working", 5), DA) == "antwort"

    def test_noch_im_selben_zug_ist_die_antwort_nicht_fertig(self, js):
        assert stand(js, leitstand("working", 4), DA) == "arbeitet"

    def test_nachricht_kam_waehrend_der_arbeit_dann_nicht_vorschnell(self, js):
        assert stand(js, leitstand("working", 5), DA, arbeitete=True) == "arbeitet"

    def test_ohne_antworttext_arbeitet(self, js):
        assert stand(js, leitstand("working", 5), {"gelesen": True, "antwort": ""}) == "arbeitet"

    def test_rueckfrage_geht_vor(self, js):
        assert stand(js, leitstand("blocked", 5), DA) == "rueckfrage"

    def test_gemerkte_antwort_ueberlebt_neuladen(self, js):
        erg = js("return g.antwortFuer(d.n, null, d.g);", n={"um": 7}, g={"um": 7, "text": "Ja."})
        assert erg == {"um": 7, "gelesen": True, "antwort": "Ja."}

    def test_gemerkte_antwort_einer_anderen_nachricht_gilt_nicht(self, js):
        erg = js("return g.antwortFuer(d.n, null, d.g);", n={"um": 8}, g={"um": 7, "text": "Ja."})
        assert erg == {"gelesen": False, "antwort": ""}

    def test_gelesene_antwort_geht_vor_gemerkter(self, js):
        erg = js("return g.antwortFuer(d.n, d.l, d.g);", n={"um": 7}, l={"um": 7, "gelesen": True, "antwort": "Neu."}, g={"um": 7, "text": "Alt."})
        assert erg["antwort"] == "Neu."

    def test_endgueltig_nur_nach_neuem_zug(self, js):
        f = "return g.endgueltig(d.n, d.s, d.g);"
        n = {"turn": 4, "arbeitete": False}
        assert js(f, n=n, s=leitstand("working", 5), g=DA) is True
        assert js(f, n=n, s=leitstand("working", 4), g=DA) is False
        assert js(f, n=n, s=leitstand("idle", 5), g=DA) is True
        assert js(f, n={"turn": 4, "arbeitete": True}, s=leitstand("working", 5), g=DA) is False


def projekt(**k):
    return {"name": "a", "wartet": [], "laeuft": [], "heute": [], "vorhaben": [], **k}


class TestAuswahl:
    def test_kachel_mit_null_ist_nicht_waehlbar(self, js):
        f = "return [m.waehlbar({id:'wartet', n:0}, null), m.waehlbar({id:'wartet', n:null}, null), m.waehlbar({id:'wartet', n:2}, null)];"
        assert js(f) == [False, False, True]

    def test_aktive_auswahl_laesst_sich_abschalten(self, js):
        assert js("return m.waehlbar({id:'wartet', n:0}, 'wartet');") is True

    def test_auswahl_ohne_treffer_zeigt_alle(self, js):
        erg = js("return m.auswahl(d.p, 'wartet');", p=[projekt(), projekt(name="b")])
        assert erg["filter"] is None and len(erg["liste"]) == 2

    def test_auswahl_mit_treffer_bleibt(self, js):
        erg = js("return m.auswahl(d.p, 'wartet');", p=[projekt(), projekt(name="b", wartet=[{}])])
        assert erg["filter"] == "wartet" and [p["name"] for p in erg["liste"]] == ["b"]

    def test_ohne_auswahl_alle(self, js):
        erg = js("return m.auswahl(d.p, null);", p=[projekt()])
        assert erg["filter"] is None and len(erg["liste"]) == 1


def epic(nr, repo, teile):
    return {"number": nr, "title": f"Epic: E{nr}", "repository": {"name": repo},
            "subIssues": {"nodes": [{"number": n, "title": "t", "state": s, "repository": {"name": r}} for n, s, r in teile]}}


class TestGruppe:  # AC-8
    def test_unter_epic_steht_unter_dem_uebergeordneten(self, js):
        gh = {"data": {"epics": {"nodes": [epic(10, "repo-a", [(11, "OPEN", "repo-a"), (20, "OPEN", "repo-a")]), epic(20, "repo-a", [(21, "CLOSED", "repo-a")])]},
                       "heute": {"nodes": []}, "repos": {"repositories": {"nodes": []}}}}
        erg = js("const g = m.ausGithub(JSON.stringify(d.gh)); return [g.epics.map(e => e.nr), g.epics[0].teile.map(t => t.nr)];", gh=gh)
        assert erg == [["10"], ["11", "20"]]

    def test_gleiche_nummer_in_anderem_repo_bleibt_eigenes_epic(self, js):
        gh = {"data": {"epics": {"nodes": [epic(10, "repo-a", [(20, "OPEN", "repo-a")]), epic(20, "repo-b", [])]},
                       "heute": {"nodes": []}, "repos": {"repositories": {"nodes": []}}}}
        assert js("return m.ausGithub(JSON.stringify(d.gh)).epics.map(e => e.nr);", gh=gh) == ["10", "20"]

    def test_repo_ausserhalb_der_gruppe_bildet_eigene_zeile_nicht_teil_der_gruppe(self, js):
        r = json.dumps({"Laptop": {"ssh": "laptop", "anzeige": {"Gruppe": ["eins", "zwei"]}}})
        s = [dict(basis.sitzung("laptop/t1", projekt="eins", status="working", ticket=""), repo=None),
             dict(basis.sitzung("laptop/t2", projekt="fremd", status="working", ticket=""), repo=None)]
        erg = js("p.anzeigeSetzen(d.r); return m.cockpit(d.s, [], null, {}).projekte.map(x => [x.name, x.sitzungen.length]);", r=r, s=s)
        assert sorted(erg) == [["Gruppe", 1], ["fremd", 1]]


GRUPPE = json.dumps({"Laptop": {"ssh": "laptop", "ordner": {"eins": "~/Developer/eins", "zwei": "~/Developer/zwei"},
                                "anzeige": {"Die Gruppe": ["eins", "zwei"]}, "issues": {"eins": ["playground-x"]}}})


class TestEingabefeldUndLeiste:  # AC-6, AC-7
    def test_ein_empfaenger_je_gruppe_und_es_ist_der_laufende(self, js):
        s = [dict(leitstand(), projekt="eins", address="laptop/t1", rechner="Laptop", repo=None)]
        erg = js("p.anzeigeSetzen(d.r); return g.empfaenger(d.s, d.r, [{name:'laptop', layout:'ready'}]).map(e => [e.projekt, e.adresse]);", s=s, r=GRUPPE)
        assert erg == [["Die Gruppe", "laptop/t1"]]

    def test_ticket_der_gruppe_wird_im_issue_repo_gesucht(self, js):
        erg = js("p.anzeigeSetzen(d.r); return i.issueRepos({ projekt: 'zwei', repo: 'zwei' }, d.r, []);", r=GRUPPE)
        assert erg == ["henemm/playground-x"]
