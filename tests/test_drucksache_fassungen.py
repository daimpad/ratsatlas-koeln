"""Entscheidung 02.12.2026 (1) (2) A („anerkennen, mit Sicherung“): Das Drucksachenschema für Hauskoordinaten
(geocode.REFERENZ_PUNKT) erkennt auch die Fassungen NNNN/JJJJ/N und AN/NNNN/JJJJ/N (Zusatz mit ein oder zwei Ziffern);
solche Verwaltungsvorlagen und politischen Vorlagen können eine Hauskoordinate bekommen, alle übrigen Sperren gelten
unverändert. Sicherung: Stammdrucksache und Fassungen gelten als dieselbe Drucksache (geocode.stammdrucksache in
geocode.sperrmenge, eine Regel für Aufbau, check.erlaubnis und Titelmaske maske.kette): Ist die Stammdrucksache oder
eine Fassung gesperrt, sind es alle, auch ohne Beziehung. Nur erfundene Vorlagen („[Testdaten]“, Drucksachen ab
9101/2026); keine Anfragen an die Stadt."""
import json
import re
import sqlite3
import sys

import pytest

from pipeline import build, check, config, export, geocode, kontext, maske
from pipeline.geocode import hausnummer_punkt_erlaubt, punkt_ausschluss, stammdrucksache

from test_vorlagenart_eilentscheidung import _adresse, _ortsbezuege, _tool

B = "https://example.invalid/oparl"
PUNKT, STRASSE_HNR = "strasse+hausnummer_punkt", "strasse+hausnummer"
BV, ANTRAG = "Beschlussvorlage Rat bzw. Hauptausschuss", "Antrag nach § 3 der Geschäftsordnung des Rates"
MIT = "Mitteilung Ausschuss"
BAB = "Ausschuss Bürgerbeteiligung, Anregungen und Beschwerden"


# --- Regel ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("ref", ["9101/2026", "AN/9101/2026", "9101/2026/1", "9101/2026/12", "AN/9101/2026/1",
                                 "AN/9101/2026/12", "1/2026/3", "AN/12/2026/1"])
def test_schema_anerkannt(ref):
    assert geocode.REFERENZ_PUNKT.match(ref)
    assert punkt_ausschluss({"reference": ref, "paperType": BV, "name": "[Testdaten] Musterweg 3"}) is None


@pytest.mark.parametrize("ref", ["9101/2026/123", "9101/2026/", "9101/2026/a", "9101/2026/1a", "9101/2026/1/2",
                                 "9101-2026-1", "12345/2026/1", "AN/9101/26/1", "an/9101/2026/1", "B/9101/2026/1",
                                 "9101/2026 /1", "", None])
def test_anderes_schema_bleibt_ausgeschlossen(ref):
    assert punkt_ausschluss({"reference": ref, "paperType": BV, "name": "[Testdaten] Musterweg 3"}) == "drucksache"


def test_vorher_nicht_anerkannt():
    """Gegenprobe zur Änderung: Mit dem Muster bis 02.12.2026 hatten die Fassungen den Grund „drucksache“."""
    alt = re.compile(r"^(?:AN/)?\d{1,4}/\d{4}$")
    for ref in ("9101/2026/1", "AN/9101/2026/1", "9101/2026/12"):
        assert not alt.match(ref) and geocode.REFERENZ_PUNKT.match(ref)


@pytest.mark.parametrize("ref, stamm", [
    ("9101/2026/1", "9101/2026"), ("9101/2026/12", "9101/2026"), ("AN/9101/2026/1", "AN/9101/2026"),
    ("9101/2026", "9101/2026"), ("AN/9101/2026", "AN/9101/2026"),
    ("9101/2026/123", "9101/2026/123"), ("9101-2026-1", "9101-2026-1"), ("", ""), (None, None)])
def test_stammdrucksache(ref, stamm):
    assert stammdrucksache(ref) == stamm


def test_alle_sperren_gelten_fuer_fassungen():
    """Eine Fassung bekommt die Hauskoordinate nur wie jede andere Vorlage: Eingabe, Einwohneranfrage, Art aus der
    Einwohnerschaft, Ausschuss für Anregungen und Beschwerden, nicht erkennbare Art, Bauordnung oder Naturschutz und
    „Einwohner“ im Titel schließen sie weiter aus."""
    def p(art, titel="[Testdaten] Musterweg 3", ref="9101/2026/1"):
        return {"reference": ref, "paperType": art, "name": titel}
    assert hausnummer_punkt_erlaubt(p(BV)) and hausnummer_punkt_erlaubt(p(ANTRAG, ref="AN/9101/2026/1"))
    assert punkt_ausschluss(p("Eingabe nach § 24 GO")) == "eingabe"
    assert punkt_ausschluss(p("Einwohneranfrage nach § 39 Abs. 6", ref="AN/9101/2026/1")) == "eingabe"
    assert punkt_ausschluss(p("Anwohnerbrief")) == "vorlagenart"
    assert punkt_ausschluss(p("")) == "vorlagenart"
    assert punkt_ausschluss(p(BV), [BAB]) == "gremium"
    assert punkt_ausschluss(p(BV), amt="63-1 Bauaufsicht") == "maske"
    assert punkt_ausschluss(p(BV, "[Testdaten] Einwohnerversammlung Musterweg 3")) == "maske"


# --- Sicherung: Stammdrucksache und Fassungen sind dieselbe Drucksache ------------------------------------------------

# Gründe der Sperre an einer Vorlage: (Vorlagenart, Titel, Gremien, federführendes Amt)
SPERREN = {
    "eingabe": ("Eingabe nach § 24 GO", "[Testdaten] Anregung zum Musterweg 3", [], None),
    "einwohneranfrage": ("Einwohneranfrage nach § 39 Abs. 6", "[Testdaten] Musterweg 3", [], None),
    "einwohnerschaft": (BV, "[Testdaten] Einwohnerversammlung Musterweg 3", [], None),
    "person": ("Anwohnerbrief", "[Testdaten] Musterweg 3", [], None),
    "bauordnung": (BV, "[Testdaten] Musterweg 3", [], "63-1 Bauaufsicht"),
    "naturschutz": (MIT, "[Testdaten] Musterweg 3", [], "67-6 Untere Naturschutzbehörde"),
    "gremium": (MIT, "[Testdaten] Musterweg 3", [BAB], None),
}
SAUBER = (MIT, "[Testdaten] Sitzbänke am Musterweg 5", [], None)


def _urteil(vorlagen, beziehungen=()):
    """Menge ohne Hauskoordinate und Titelmaske wie im Aufbau (build._ohne_hauskoordinate, build._titelmaske_zeile):
    `vorlagen` [(ID, Drucksache, Art, Titel, Gremien, Amt)]."""
    start = {i for i, ref, art, titel, gremien, amt in vorlagen
             if punkt_ausschluss({"reference": ref, "paperType": art, "name": titel}, gremien, amt)}
    gesperrt = geocode.sperrmenge(start, list(beziehungen), {v[0]: v[1] for v in vorlagen})
    punktregel = [i for i, ref, art, titel, gremien, _ in vorlagen
                  if maske.ausgang_punktregel({"reference": ref, "paperType": art, "name": titel}, gremien)]
    kette = maske.kette([(i, ref, art, titel, amt) for i, ref, art, titel, _, amt in vorlagen], [], list(beziehungen),
                        punktregel=punktregel)
    return start, gesperrt, kette


@pytest.mark.parametrize("grund", sorted(SPERREN))
@pytest.mark.parametrize("stamm, fassungen", [("9101/2026", ("9101/2026/1", "9101/2026/12")),
                                              ("AN/9101/2026", ("AN/9101/2026/1", "AN/9101/2026/2"))])
def test_gesperrte_stammdrucksache_sperrt_fassungen(grund, stamm, fassungen):
    vorlagen = [("s", stamm, *SPERREN[grund])] + [(f"f{k}", ref, *SAUBER) for k, ref in enumerate(fassungen)]
    vorlagen += [("x", "9199/2026", *SAUBER), ("y", "9199/2026/1", *SAUBER)]   # andere Drucksache
    start, gesperrt, kette = _urteil(vorlagen)
    assert start == {"s"}
    assert set(gesperrt) == {"s", "f0", "f1"} and gesperrt["f0"] == gesperrt["f1"] == "drucksache"
    assert set(kette) == {"s", "f0", "f1"}   # Titelmaske: Hausnummer auch in den Fassungen ausgeblendet


@pytest.mark.parametrize("grund", sorted(SPERREN))
def test_gesperrte_fassung_sperrt_stammdrucksache_und_andere_fassungen(grund):
    """Umgekehrt, ohne Beziehung: Eine gesperrte Fassung sperrt Stammdrucksache und Schwesterfassungen samt deren
    verbundenen Vorlagen."""
    vorlagen = [("s", "9102/2026", *SAUBER), ("f1", "9102/2026/1", *SPERREN[grund]),
                ("f2", "9102/2026/2", *SAUBER), ("u", "9103/2026", *SAUBER), ("x", "9104/2026/1", *SAUBER)]
    start, gesperrt, kette = _urteil(vorlagen, [("s", "u")])
    assert start == {"f1"}
    assert set(gesperrt) == {"f1", "s", "f2", "u"} and gesperrt["u"] == "beziehung"
    assert set(kette) == {"f1", "s", "f2", "u"}


def test_antrag_und_verwaltungsvorlage_mit_gleichen_ziffern_bleiben_getrennt():
    """AN/NNNN/JJJJ und NNNN/JJJJ sind verschiedene Drucksachen, auch als Fassungen."""
    vorlagen = [("a", "AN/9105/2026", *SPERREN["einwohneranfrage"]), ("a1", "AN/9105/2026/1", *SAUBER),
                ("v", "9105/2026", *SAUBER), ("v1", "9105/2026/1", *SAUBER)]
    _, gesperrt, kette = _urteil(vorlagen)
    assert set(gesperrt) == set(kette) == {"a", "a1"}


def test_gegenprobe_ohne_sicherung():
    """Gegenprobe: Ohne die Sicherung (Drucksache nur bei gleicher Schreibung gleich) bekämen die Fassungen einer
    Eingabe die Hauskoordinate und zeigten ihre Hausnummer im Titel; die Regel steht an einer Stelle."""
    vorlagen = [("s", "9106/2026", *SPERREN["eingabe"]), ("f", "9106/2026/1", *SAUBER)]
    assert set(_urteil(vorlagen)[1]) == {"s", "f"}
    alt = geocode.stammdrucksache
    try:
        geocode.stammdrucksache = lambda ref: ref
        _, gesperrt, kette = _urteil(vorlagen)
    finally:
        geocode.stammdrucksache = alt
    assert set(gesperrt) == set(kette) == {"s"}


# --- Aufbau, Export, Prüfung ------------------------------------------------------------------------------------------

@pytest.fixture
def testdaten(oparl, monkeypatch):
    monkeypatch.setattr(config, "HAUSNUMMERN", config.GEO / "hausnummern_koeln.json")
    monkeypatch.setattr(sys, "argv", ["testdaten.py", "--anzahl", "40"])
    _tool("testdaten").main()


def _vorlage(nr, ref, titel, art, gremium="rat", **felder):
    p = {"id": f"{B}/papers/fs-{nr}", "reference": ref, "name": titel, "paperType": art, "date": "2026-10-01",
         "web": "https://example.invalid/vorlage", "modified": "2026-10-01T10:00:00+02:00", "location": [],
         "consultation": [{"id": f"{B}/consultations/fs-{nr}", "role": "Entscheidung",
                           "organization": [f"{B}/organizations/{gremium}"], "authoritative": True}]}
    p.update(felder)
    return p


def _faelle(ort):
    # (Nummer, Drucksache, Titel, Art, Hauskoordinate erwartet)
    return [
        (1, "9101/2026/1", f"[Testdaten] Sitzbänke an der {ort}", BV, True),
        (2, "AN/9102/2026/1", f"[Testdaten] Radweg an der {ort}", ANTRAG, True),
        (3, "9103/2026", "[Testdaten] Anregung nach § 24 GO", "Eingabe nach § 24 GO", False),
        (4, "9103/2026/1", f"[Testdaten] Stellungnahme zur {ort}", MIT, False),          # Fassung einer Eingabe
        (5, "9105/2026/1", f"[Testdaten] Einwohneranfrage zur {ort}", "Einwohneranfrage nach § 39 Abs. 6", False),
        (6, "9105/2026", f"[Testdaten] Laterne an der {ort}", BV, False),                # Stamm einer Fassung
        (7, "9105/2026/2", f"[Testdaten] Baum an der {ort}", MIT, False),                # Schwesterfassung
        (8, "AN/9108/2026", "[Testdaten] Einwohneranfrage", "Einwohneranfrage nach § 39 Abs. 6", False),
        (9, "AN/9108/2026/1", f"[Testdaten] Ampel an der {ort}", ANTRAG, False),
        (10, "9108/2026", f"[Testdaten] Hecke an der {ort}", BV, True),                 # andere Drucksache
        (11, "9111/2026/12", f"[Testdaten] Brunnen an der {ort}", BV, True),
    ]


def _schreiben(faelle):
    with open(config.PAPERS, "a", encoding="utf-8") as f:
        for n, ref, titel, art, _ in faelle:
            f.write(json.dumps(_vorlage(n, ref, titel, art), ensure_ascii=False) + "\n")


def test_aufbau_hauskoordinate_und_titelmaske(testdaten, capsys):
    """Ende zu Ende: Fassungen von Verwaltungsvorlagen und Anträgen bekommen die Hauskoordinate und zeigen den Titel
    mit Hausnummer; Fassungen einer Eingabe-Stammdrucksache, die Stammdrucksache einer Einwohneranfrage-Fassung und
    deren Schwesterfassung bleiben ohne Hauskoordinate und in der Titelmaske, ohne jede Beziehung. check ohne Befund,
    keine Fassung im Hinweis „ohne Hauskoordinate außerhalb der Titelmaske“."""
    strasse, nr = _adresse()
    ort = f"{strasse} {nr}"
    faelle = _faelle(ort)
    _schreiben(faelle)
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
    db_orte = {n: _ortsbezuege(db, f"{B}/papers/fs-{n}") for n, *_ in faelle}
    erg = check.datenschutz(db)
    aus_ds = capsys.readouterr().out
    db.close()
    assert erg["befunde"] == [], erg["befunde"]
    suche = {r[0]: r[1] for r in json.loads((config.EXPORT / config.STADT / "suche.json").read_text())["rows"]}
    for n, ref, titel, art, punkt in faelle:
        assert je_id[f"{B}/papers/fs-{n}"] is punkt, (n, ref)
        if n in (3, 8):   # Eingaben ohne Anschrift im Titel
            assert ref in m.refs
            continue
        if punkt:
            assert db_orte[n] == {("adresse", PUNKT)}, (n, ref)
            assert ref not in m.refs and suche[ref] == titel, n
        else:
            assert ("strasse", STRASSE_HNR) in db_orte[n] and PUNKT not in {x[1] for x in db_orte[n]}, (n, ref)
            assert ref in m.refs and suche[ref].endswith(maske.OHNE_NR) and nr not in suche[ref][-12:], (n, suche[ref])
    eigene = {ref for _, ref, *_ in faelle}
    for aus in (aus_check, aus_ds):
        hinweis = [z for z in aus.splitlines() if z.startswith("Hinweis (kein Befund): Vorlagen ohne Hauskoordinate")]
        assert not [z for z in hinweis if eigene & set(re.findall(r"(?:AN/)?\d+/\d{4}(?:/\d+)?", z))], hinweis
        assert "weder NNNN/JJJJ noch AN/NNNN/JJJJ" in aus or not hinweis
    zeile = next(z for z in aus_build.splitlines() if z.startswith("Ohne Erlaubnis für Hauskoordinaten"))
    assert int(re.search(r"mit derselben Drucksache wie eine davon (\d+)", zeile).group(1)) >= 4, zeile
    assert strasse not in aus_build and strasse not in aus_check   # Protokolle ohne Anschrift


def test_gegenprobe_aufbau_ohne_sicherung(testdaten, capsys):
    """Gegenprobe: Baut der Aufbau ohne die Sicherung (Fassung einer Eingabe bekommt die Hauskoordinate, Hausnummer im
    Titel), meldet check mit der Regel Befunde: Hauskoordinate ohne Erlaubnis und Titel ohne Maske."""
    strasse, nr = _adresse()
    ort = f"{strasse} {nr}"
    _schreiben([f for f in _faelle(ort) if f[0] in (3, 4)])
    alt = geocode.stammdrucksache
    try:
        geocode.stammdrucksache = lambda ref: ref
        build.build()
        export.export()
    finally:
        geocode.stammdrucksache = alt
    db = sqlite3.connect(config.DB)
    assert _ortsbezuege(db, f"{B}/papers/fs-4") == {("adresse", PUNKT)}
    suche = {r[0]: r[1] for r in json.loads((config.EXPORT / config.STADT / "suche.json").read_text())["rows"]}
    assert suche["9103/2026/1"].endswith(ort)
    capsys.readouterr()
    erg = check.datenschutz(db)
    db.close()
    befunde = " | ".join(erg["befunde"])
    assert "9103/2026/1" in befunde and "Hauskoordinate" in befunde, erg["befunde"]
    assert any("9103/2026/1" in b and "Titeln" in b and "maske.py" in b for b in erg["befunde"]), erg["befunde"]
