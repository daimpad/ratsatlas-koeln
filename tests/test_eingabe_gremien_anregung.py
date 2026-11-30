"""Erkennung von Eingaben: Anregungen von Gremien sind keine Eingaben (Entscheidung des Auftraggebers 30.11.2026 (1)).
„Anregung(en) der/des“ mit einem Gremium als Absender (Bezirksvertretung, BV, Bezirks- und Stadtarbeitsgemeinschaft,
Integrationsrat, Seniorenvertretung, Jugendforum, Behindertenbeirat, Ausschuss, Rat) zählt in geocode.eingabe nicht
als Merkmal einer Eingabe, solange kein anderes Merkmal in Titel oder Vorlagenart steht. Gilt überall, wo eingabe()
genutzt wird: Hauskoordinate (geocode.punkt_ausschluss), Titelmaske (chat.aus_einwohnerschaft, maske) und Punkte der
Themenseiten (dossier.punkt_art). Jeder Test prüft paarweise (mit und ohne Merkmal bzw. Gremium), damit er gegen den
Stand vor der Entscheidung fehlschlägt. Nur erfundene Titel; keine Anfragen an die Stadt."""
import json
import sqlite3
import sys

import pytest

from pipeline import build, chat, check, config, dossier, export, kontext, maske
from pipeline.geocode import eingabe, hausnummer_punkt_erlaubt, punkt_ausschluss
from test_vorlagenart_punkt import B, PUNKT, STRASSE_HNR, _adresse, _ortsbezuege, _tool, _vorlage

WEICH = chr(0x00AD)
ART = "Beschlussvorlage Rat"

# erfundene Anregungen von Gremien (Absender unmittelbar hinter „Anregung(en) der/des“)
GREMIEN = [
    "Anregung der Bezirksvertretung Musterstadt zu einer Bank am Probeweg 3",
    "Anregungen der Bezirksvertretung Musterstadt zum Haushaltsplan-Entwurf",
    "Anregung der BV Musterstadt: Probeplatz neu gestalten",
    "Anregung der BV 9 zum Probepark",
    "Anregung der BV1 zur Probestraße 12",
    "Anregung der Bezirksarbeitsgemeinschaft Seniorenpolitik Musterstadt an die Bezirksvertretung Musterstadt",
    "Anregung der Stadtarbeitsgemeinschaft Probepolitik betreffend Probeticket",
    "Anregung des Integrationsrates zur Probeschule",
    "Anregung des Integrationsrats zum Probefest",
    "Anregung der Seniorenvertretung: Haltestelle Probeweg",
    "Anregung des Jugendforums Musterstadt zum Probeplatz",
    "Anregung des Jugendforum Musterstadt",
    "Anregung des Behindertenbeirates zur Probehalle",
    "Anregung des Ausschusses für Probefragen zum Haushalt",
    "Anregung des Ausschuss für Probefragen",
    "Anregung des Rates zur Probebrücke",
    "Änderungsantrag zu TOP 2.1 – Anregung der Bezirksvertretung Musterstadt, Probebrücke",
    "ANREGUNG DER BEZIRKSVERTRETUNG MUSTERSTADT",
]
# andere Merkmale einer Eingabe: mit ihnen bleibt auch eine Gremien-Anregung eine Eingabe
MERKMALE_TITEL = ["aufgrund einer Bürgereingabe", "nach § 24 GO NRW", "zur Beschwerde über den Probeweg",
                  "zur Petition Probewiese", "zum Einwohnerantrag Probepark", "zur Bürgerfrage Probeweg",
                  "zur Eingabe Probeweg 3", "nach Paragraf 24 GO NRW", "– Anregung an den Rat"]
MERKMALE_ART = ["Anregungen und Beschwerden", "Eingabe nach § 24 GO NRW", "Bürgerantrag", "Petition"]


@pytest.mark.parametrize("titel", GREMIEN)
def test_gremien_anregung_keine_eingabe(titel):
    """Gremien-Anregung allein: keine Eingabe, kein Ausgangspunkt der Titelmaske; mit einem Merkmal einer Eingabe im
    Titel („Bürgereingabe“, „§ 24“, „Beschwerde“ …) bleibt sie Eingabe."""
    assert not eingabe(ART, titel)
    assert not chat.aus_einwohnerschaft(ART, titel)
    for merkmal in MERKMALE_TITEL:
        assert eingabe(ART, f"{titel} {merkmal}"), merkmal
        assert chat.aus_einwohnerschaft(ART, f"{titel} {merkmal}"), merkmal


@pytest.mark.parametrize("art", MERKMALE_ART)
def test_merkmal_in_der_vorlagenart(art):
    """Ein Merkmal in der Vorlagenart macht auch eine Gremien-Anregung im Titel zur Eingabe."""
    titel = GREMIEN[0]
    assert not eingabe(ART, titel)
    assert eingabe(art, titel)
    assert chat.aus_einwohnerschaft(art, titel)


@pytest.mark.parametrize("titel, gremium", [
    ("Anregungen zum Bebauungsplan Probefeld",
     "Anregungen der Bezirksvertretung Musterstadt zum Bebauungsplan Probefeld"),
    ("Anregung an den Rat: Probebrücke", "Anregung des Rates: Probebrücke"),
    ("Anregung an den Ausschuss für Probefragen", "Anregung des Ausschusses für Probefragen"),
    ("Anregung zur Probestraße 3", "Anregung der BV 3 zur Probestraße 3"),
    ("Anregungen aus der Öffentlichkeitsbeteiligung Probefeld",
     "Anregungen der Seniorenvertretung zur Öffentlichkeitsbeteiligung Probefeld"),
    # Absender, die kein Gremium sind oder Personen: bleiben vorsichtig Eingabe
    ("Anregung der Initiative Probeveedel", "Anregung der Bezirksvertretung Probeveedel"),
    ("Anregung des Ratsmitglieds Muster", "Anregung des Rats Muster"),
    ("Bürgeranregung der BV Musterstadt", "Anregung der BV Musterstadt"),
    ("Bürger-Anregung der BV Musterstadt", "Anregung der BV Musterstadt"),
    ("Bürger Anregung der BV Musterstadt", "Anregung der BV Musterstadt"),
    ("Einwohner*innen-Anregung der BV Musterstadt", "Anregung der BV Musterstadt"),
    # zwei Anregungen: die zweite ohne Gremium
    ("Anregung der BV Musterstadt: Anregung zum Probeweg", "Anregung der BV Musterstadt: Probeweg"),
    ("Anregung des Ausschusses für Anregungen und Beschwerden", "Anregung des Ausschusses für Probefragen"),
])
def test_uebrige_anregung_bleibt_eingabe(titel, gremium):
    """„Anregung“ ohne Gremium als Absender bleibt vorsichtig Eingabe; das Gegenstück mit Gremium nicht."""
    assert eingabe(ART, titel) and chat.aus_einwohnerschaft(ART, titel)
    assert not eingabe(ART, gremium) and not chat.aus_einwohnerschaft(ART, gremium)


def test_weiches_trennzeichen_und_andere_schreibung():
    """Weiches Trennzeichen, Zeichen ohne Breite und mehrfacher Leerraum wie bei den übrigen Vergleichstexten."""
    for titel in ("Anre" + WEICH + "gung der Bezirks" + WEICH + "vertretung Musterstadt",
                  "Anregung" + chr(0x200B) + " der  BV Musterstadt", "Anregung\nder Bezirksvertretung Musterstadt",
                  "Anregung des Integrations" + WEICH + "rates"):
        assert not eingabe(ART, titel), titel
        assert not chat.aus_einwohnerschaft(ART, titel), titel
        assert eingabe(ART, titel + " – Bürger" + WEICH + "eingabe"), titel
        assert eingabe(ART, titel + " nach Paragraf 24 GO"), titel


def test_hauskoordinate_nur_bei_erkannter_vorlagenart():
    """Gremien-Anregung mit Hausnummer im Titel: Hauskoordinate nur bei erkannter Vorlagenart (Entscheidung
    10.11.2026); mit einem Merkmal einer Eingabe nie; Titelmaske und Themenseiten folgen derselben Regel."""
    titel = "Anregung der Bezirksvertretung Musterstadt: Sitzbank am Probeweg 3"
    v = {"reference": "1234/2026", "name": titel}
    assert punkt_ausschluss({**v, "paperType": "Beschlussvorlage"}) is None
    assert hausnummer_punkt_erlaubt({**v, "paperType": "Mitteilung BV"})
    assert punkt_ausschluss({**v, "paperType": "Antrag nach § 3 BV2 (CDU)", "reference": "AN/1234/2026"}) is None
    assert punkt_ausschluss({**v, "paperType": ""}) == "vorlagenart"
    assert punkt_ausschluss({**v, "paperType": None}) == "vorlagenart"
    assert punkt_ausschluss({**v, "paperType": "Sonstiges"}) == "vorlagenart"
    assert punkt_ausschluss({**v, "paperType": "Beschlussvorlage", "name": titel + " (Bürgereingabe)"}) == "eingabe"
    assert punkt_ausschluss({**v, "paperType": "Anregungen und Beschwerden"}) == "eingabe"
    # Beratung im Ausschuss für Anregungen und Beschwerden bleibt ausgeschlossen
    assert punkt_ausschluss({**v, "paperType": "Beschlussvorlage"},
                            ["Ausschuss Bürgerbeteiligung, Anregungen und Beschwerden"]) == "gremium"
    assert not maske.titel_ohne_hausnummer("Beschlussvorlage", titel)
    assert maske.titel_ohne_hausnummer("Beschlussvorlage", titel + " nach § 24 GO NRW")
    assert dossier.punkt_art("Beschlussvorlage Ausschuss", titel)
    assert not dossier.punkt_art("Beschlussvorlage Ausschuss", titel + " – Beschwerde")


@pytest.fixture
def testdaten(oparl, monkeypatch):
    """Erfundene Vorlagen aus tools/testdaten.py in den temporären Pfaden der Fixture `oparl` (wie in
    test_vorlagenart_punkt)."""
    monkeypatch.setattr(config, "HAUSNUMMERN", config.GEO / "hausnummern_koeln.json")
    monkeypatch.setattr(sys, "argv", ["testdaten.py", "--anzahl", "60"])
    _tool("testdaten").main()


def test_ende_zu_ende(testdaten, capsys):
    """Aufbau, Export und Prüfung mit erfundenen Vorlagen: Gremien-Anregung als Beschlussvorlage → Hauskoordinate und
    Hausnummer im Titel; dieselbe mit leerer Vorlagenart → Straßenabschnitt; mit „Bürgereingabe“ → Straßenabschnitt
    und Titel ohne Hausnummer. check (samt check.datenschutz) ohne Befund."""
    strasse, nr = _adresse()
    titel = f"[Testdaten] Anregung der Bezirksvertretung Musterstadt: Sitzbänke an der {strasse} {nr}"
    faelle = [(60, {"paperType": "Beschlussvorlage"}, "adresse", titel),
              (61, {"paperType": ""}, "strasse", titel),
              (62, {"paperType": "Beschlussvorlage"}, "strasse", titel + " (Bürgereingabe)")]
    with open(config.PAPERS, "a", encoding="utf-8") as f:
        for n, felder, _, t in faelle:
            f.write(json.dumps(_vorlage(n, t, **felder), ensure_ascii=False) + "\n")
    build.build()
    export.export()
    kontext.write()
    capsys.readouterr()
    check.check()
    assert "Alle Prüfungen durchgeführt, keine Befunde." in capsys.readouterr().out
    db = sqlite3.connect(config.DB)
    gebiete = {p["reference"]: p for f in sorted((config.EXPORT / config.STADT / "ortsteile").glob("*.json"))
               for p in json.loads(f.read_text())["papers"]}
    for n, _, ebene, _ in faelle:
        pid = f"{B}/papers/art-{n}"
        ref = db.execute("SELECT reference FROM paper WHERE id = ?", (pid,)).fetchone()[0]
        methode = PUNKT if ebene == "adresse" else STRASSE_HNR
        assert _ortsbezuege(db, pid) == {(ebene, methode)}, n
        name = gebiete[ref]["name"]
        assert (f"{strasse} {nr}" in name) is (n == 60), (n, name)
    db.close()
