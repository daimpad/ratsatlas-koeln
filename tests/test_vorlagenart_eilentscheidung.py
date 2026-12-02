"""Entscheidung 02.12.2026 (1) (2) A (i): Die Kölner Vorlagenarten „Eilentscheidung Hauptausschuss“ und
„Haushaltsrechtl. Unterrichtung d. Rates“ gelten als Verwaltungsvorlagen (geocode.VORLAGENART_PUNKT, Wortteile
„eilentscheidung“ und „unterrichtung“): Hauskoordinate möglich, die Titelmaske blendet ihre Hausnummer nicht mehr aus.
Gegenprobe: Eingaben, Einwohneranfragen und Arten aus der Einwohnerschaft mit „Unterrichtung“ oder „Eilentscheidung“ in
Art oder Titel bleiben ohne Hauskoordinate und in der Titelmaske, ebenso eine Eilentscheidung, die mit einer Eingabe
verbunden ist. Nur erfundene Vorlagen („[Testdaten]“, Drucksachen ab 9001/2026); keine Anfragen an die Stadt."""
import importlib.util
import json
import re
import sqlite3
import sys
from pathlib import Path

import pytest

from pipeline import build, chat, check, config, export, geocode, kontext, maske
from pipeline.geocode import hausnummer_punkt_erlaubt, punkt_ausschluss

ROOT = Path(__file__).resolve().parents[1]
B = "https://example.invalid/oparl"
PUNKT, STRASSE_HNR = "strasse+hausnummer_punkt", "strasse+hausnummer"
EIL, UNT = "Eilentscheidung Hauptausschuss", "Haushaltsrechtl. Unterrichtung d. Rates"
WEICH = chr(0x00AD)

# erkannt: die beiden Kölner Arten, auch in anderer Schreibung (Vergleichstexte)
NEU_ERKANNT = [EIL, UNT, "Eilentscheidung", "Eilentscheidung des Hauptausschusses", "EILENTSCHEIDUNG HAUPTAUSSCHUSS",
               "Haushaltsrechtliche Unterrichtung des Rates", "Unterrichtung des Rates", "  haushaltsrechtl. "
               "unterrichtung d. rates ", "Eil" + WEICH + "entscheidung Hauptausschuss",
               "Unter" + WEICH + "richtung d. Rates"]
# Gegenprobe Vorlagenart: Eingaben (Grund „eingabe“) und Arten aus der Einwohnerschaft oder von Privatpersonen
# (Grund „vorlagenart“, ART_PERSONEN) bleiben ohne Hauskoordinate, auch mit einem der neuen Wortteile
ART_EINGABE = ["Unterrichtung über eine Einwohneranfrage", "Eilentscheidung zur Eingabe nach § 24 GO",
               "Unterrichtung zur Petition", "Eilentscheidung (Bürgerantrag)", "Beantwortung e. Einwohneranfrage "
               "(Unterrichtung)", "Unterrichtung zu Anregungen und Beschwerden"]
ART_PERSONEN = ["Unterrichtung der Einwohnerschaft", "Eilentscheidung Anwohner", "Unterrichtung (privat)",
                "Eilentscheidung Bauantrag", "Unterrichtung einer Bürgerin"]
# Gegenprobe Titel: Eingabe oder Einwohneranfrage im Titel einer der beiden Arten
TITEL_EINGABE = ["[Testdaten] Eingabe nach § 24 GO: Musterweg 3", "[Testdaten] Einwohneranfrage zur Unterrichtung über "
                 "den Musterweg 3", "[Testdaten] Eilentscheidung zur Beschwerde Musterweg 3",
                 "[Testdaten] Unterrichtung über die Bürgeranfrage zum Musterweg 3"]


def _vv(art, **felder):
    return {"reference": "9001/2026", "name": "[Testdaten] Sitzbänke am Musterweg 3", "paperType": art, **felder}


# --- Regel ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("art", NEU_ERKANNT)
def test_neue_arten_erkannt(art):
    assert geocode.vorlagenart_erkannt(_vv(art))
    assert punkt_ausschluss(_vv(art)) is None and hausnummer_punkt_erlaubt(_vv(art))
    assert not maske.ausgang_punktregel(_vv(art))   # kein Ausgangspunkt der Titelmaske mehr
    assert not maske.titel_ohne_hausnummer(art, _vv(art)["name"])


def test_vorher_nicht_erkannt():
    """Gegenprobe zur Änderung: Mit dem Muster ohne die beiden Wortteile (Stand bis 01.12.2026) waren die Arten nicht
    erkennbar (Grund „vorlagenart“, Ausgangspunkt der Titelmaske)."""
    alt = geocode.VORLAGENART_PUNKT.pattern.replace("|eilentscheidung|unterrichtung", "")
    assert alt != geocode.VORLAGENART_PUNKT.pattern
    rx = re.compile(alt, geocode.VORLAGENART_PUNKT.flags)
    for art in (EIL, UNT):
        assert not rx.search(art.lower()) and geocode.VORLAGENART_PUNKT.search(art.lower())


@pytest.mark.parametrize("art", ART_EINGABE)
def test_eingabe_mit_neuem_wortteil_bleibt_eingabe(art):
    assert punkt_ausschluss(_vv(art)) == "eingabe" and not hausnummer_punkt_erlaubt(_vv(art))
    assert chat.aus_einwohnerschaft(art, _vv(art)["name"])   # Titelmaske


@pytest.mark.parametrize("art", ART_PERSONEN)
def test_art_aus_der_einwohnerschaft_mit_neuem_wortteil_nicht_erkannt(art):
    assert geocode.art_von_personen(art)
    assert not geocode.vorlagenart_erkannt(_vv(art))
    assert punkt_ausschluss(_vv(art)) in ("eingabe", "vorlagenart") and not hausnummer_punkt_erlaubt(_vv(art))
    assert chat.aus_einwohnerschaft(art, _vv(art)["name"]) and maske.ausgang_punktregel(_vv(art))


@pytest.mark.parametrize("art", [EIL, UNT])
@pytest.mark.parametrize("titel", TITEL_EINGABE)
def test_eingabe_im_titel_bleibt_ohne_hauskoordinate(art, titel):
    p = _vv(art, name=titel)
    assert punkt_ausschluss(p) == "eingabe" and not hausnummer_punkt_erlaubt(p)
    assert maske.titel_ohne_hausnummer(art, titel)


@pytest.mark.parametrize("art", [EIL, UNT])
def test_gremium_und_drucksache_gehen_weiter_vor(art):
    """Beratung im Ausschuss für Anregungen und Beschwerden und eine Drucksache in nicht anerkanntem Schema (etwa
    NNNN/JJJJ/NNN; NNNN/JJJJ/N ist seit der Entscheidung 02.12.2026 (1) (2) A anerkannt, tests/test_drucksache_fassungen.py)
    schließen die Hauskoordinate weiter aus."""
    assert punkt_ausschluss(_vv(art), ["Ausschuss Bürgerbeteiligung, Anregungen und Beschwerden"]) == "gremium"
    assert punkt_ausschluss(_vv(art, reference="9001/2026/123")) == "drucksache"
    assert punkt_ausschluss(_vv(art, reference="9001/2026/1")) is None


def test_verbunden_mit_eingabe_in_kette_und_sperrmenge():
    """Eine Eilentscheidung, die mit einer Eingabe verbunden ist (Beziehung) oder deren Drucksache eine Eingabe trägt,
    bleibt in der Titelmaske und ohne Hauskoordinate (maske.kette, geocode.sperrmenge); eine allein stehende nicht."""
    vorlagen = [("e", "9002/2026", "Eingabe nach § 24 GO", "[Testdaten] Musterweg 3", None),
                ("v", "9003/2026", EIL, "[Testdaten] Musterweg 3", None),
                ("d1", "9004/2026", UNT, "[Testdaten] Einwohneranfrage Musterweg 5", None),
                ("d2", "9004/2026", UNT, "[Testdaten] Musterweg 5", None),
                ("f", "9005/2026", UNT, "[Testdaten] Musterweg 7", None)]
    weg = maske.kette(vorlagen, [], [("e", "v")])
    assert set(weg) == {"e", "v", "d1", "d2"}
    start = {pid for pid, ref, art, titel, _ in vorlagen
             if punkt_ausschluss({"reference": ref, "paperType": art, "name": titel})}
    assert start == {"e", "d1"}
    assert set(geocode.sperrmenge(start, [("e", "v")], {v[0]: v[1] for v in vorlagen})) == {"e", "v", "d1", "d2"}


# --- Aufbau, Export, Prüfung ------------------------------------------------------------------------------------------

def _tool(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def testdaten(oparl, monkeypatch):
    monkeypatch.setattr(config, "HAUSNUMMERN", config.GEO / "hausnummern_koeln.json")
    monkeypatch.setattr(sys, "argv", ["testdaten.py", "--anzahl", "40"])
    _tool("testdaten").main()


def _adresse():
    """Straße mit genau einer Lage und eine Hausnummer dort (Hauskoordinate eindeutig; wie in test_vorlagenart_punkt)."""
    hnr = json.loads(config.HAUSNUMMERN.read_text())["punkte"]
    strasse = next(s for s in sorted(hnr) if s.endswith("straße") and len(hnr[s]) == 1)
    lage = next(iter(hnr[strasse]))
    return strasse, sorted(hnr[strasse][lage], key=lambda n: (len(n), n))[0]


def _vorlage(nr, titel, art, **felder):
    p = {"id": f"{B}/papers/eil-{nr}", "reference": f"{9000 + nr}/2026", "name": titel, "paperType": art,
         "date": "2026-10-01", "web": "https://example.invalid/vorlage", "modified": "2026-10-01T10:00:00+02:00",
         "location": [], "consultation": [{"id": f"{B}/consultations/eil-{nr}", "role": "Entscheidung",
                                           "organization": [f"{B}/organizations/rat"], "authoritative": True}]}
    p.update(felder)
    return p


def _ortsbezuege(db, pid):
    return {r for r in db.execute("SELECT l.level, pl.method FROM paper_location pl JOIN location l "
                                  "ON l.id = pl.location_id WHERE pl.paper_id = ?", (pid,))}


def test_aufbau_hauskoordinate_und_titelmaske(testdaten, capsys):
    """Ende zu Ende: Eilentscheidung und Unterrichtung mit Straße und Hausnummer im Titel → Hauskoordinate, Titel mit
    Hausnummer in suche.json, beide als erkannte Arten im Log; Eingabe oder Einwohneranfrage im Titel, Art aus der
    Einwohnerschaft und Verbindung mit einer Eingabe → Straßenabschnitt, Hausnummer ausgeblendet. check ohne Befund."""
    strasse, nr = _adresse()
    ort = f"{strasse} {nr}"
    # (Nummer, Titel, Art, weitere Felder, Hauskoordinate erwartet)
    faelle = [
        (1, f"[Testdaten] Sitzbänke an der {ort}", EIL, {}, True),
        (2, f"[Testdaten] Mehrkosten Schule an der {ort}", UNT, {}, True),
        (3, f"[Testdaten] Eingabe nach § 24 GO zur {ort}", EIL, {}, False),
        (4, f"[Testdaten] Einwohneranfrage zur {ort}", UNT, {}, False),
        (5, f"[Testdaten] Laterne an der {ort}", "Unterrichtung über eine Einwohneranfrage", {}, False),
        (6, f"[Testdaten] Baum an der {ort}", "Unterrichtung der Einwohnerschaft", {}, False),
        (7, f"[Testdaten] Bank an der {ort}", EIL, {"superordinatedPaper": [f"{B}/papers/eil-8"]}, False),
        (8, "[Testdaten] Anregung nach § 24 GO", "Eingabe nach § 24 GO", {}, False),
    ]
    with open(config.PAPERS, "a", encoding="utf-8") as f:
        for n, titel, art, felder, _ in faelle:
            f.write(json.dumps(_vorlage(n, titel, art, **felder), ensure_ascii=False) + "\n")
    build.build()
    aus_build = capsys.readouterr().out
    export.export()
    kontext.write()
    capsys.readouterr()
    check.check()
    aus_check = capsys.readouterr().out
    assert "Alle Prüfungen durchgeführt, keine Befunde." in aus_check
    db = sqlite3.connect(config.DB)
    je_id = check.erlaubnis(db)[0]
    m = maske.aus_db(db)
    db_orte = {n: _ortsbezuege(db, f"{B}/papers/eil-{n}") for n, *_ in faelle}
    db.close()
    suche = {r[0]: r[1] for r in json.loads((config.EXPORT / config.STADT / "suche.json").read_text())["rows"]}
    for n, titel, art, _, punkt in faelle:
        ref = f"{9000 + n}/2026"
        if n == 8:
            assert je_id[f"{B}/papers/eil-{n}"] is False and ref in m.refs
            continue
        if punkt:
            assert db_orte[n] == {("adresse", PUNKT)}, (n, art)
            assert je_id[f"{B}/papers/eil-{n}"] is True, n
            assert ref not in m.refs and suche[ref] == titel, n
        else:
            assert ("strasse", STRASSE_HNR) in db_orte[n] and PUNKT not in {x[1] for x in db_orte[n]}, (n, art)
            assert je_id[f"{B}/papers/eil-{n}"] is False, n
            assert ref in m.refs and suche[ref].endswith(maske.OHNE_NR) and nr not in suche[ref][-12:], (n, suche[ref])
    for aus in (aus_build, aus_check):
        zeile = next(z for z in aus.splitlines() if z.startswith("Vorlagenart erkannt, Hauskoordinate möglich"))
        assert f"„{EIL}“ 2" in zeile and f"„{UNT}“ 1" in zeile, zeile
        assert "Sitzbänke" not in aus and ort not in aus   # Protokolle ohne Titel und Anschrift
        nicht = next(z for z in aus.splitlines() if z.startswith("Vorlagenart nicht erkennbar"))
        assert EIL not in nicht and UNT not in nicht and "„Unterrichtung der Einwohnerschaft“ 1" in nicht, nicht
