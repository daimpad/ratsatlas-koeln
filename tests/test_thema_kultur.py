"""Themenseite „Kultur und Sport“ (pipeline/themenseiten/kultur.py, nach den Entscheidungen vom 27.11.2026, freigegeben):
Treffer und Gegenproben je Regel, Gremium-Tor über zwei Fachausschüsse (§ 15, § 21) mit der Grenze von drei Ausschüssen,
Ausschluss und Personalien, Folgevorlagen, Zeitraum, Kölner Straßennamen, Daten und Seite. Nur erfundene Titel
(Probestraße, Probestadt); die Gremien in gremien_koeln() sind erfundene Einträge mit den Kölner Paragrafen.
gremien_koeln() und zu() nutzen auch tests/test_thema_wirtschaft.py und tests/test_thema_beteiligung.py."""
import json
import re

import pytest

from pipeline import config, dossier, ebenen, themenseiten
from pipeline.themenseiten import kultur
from test_themenseiten_koeln import O, _sitzung, station, vorlage

T = kultur.THEMA
TERMS = [{"start": "2025-11-01", "end": None}]

# Ausschüsse mit Paragraf der Zuständigkeitsordnung (Kennung „pNN“), Rat, zwei Bezirksvertretungen und zwei Gremien der
# Gruppe „uebrige“ (Integrationsrat, Betriebsausschuss); Kennungen erfunden, Paragrafen wie in Köln
AUSSCHUESSE = {7: "Hauptausschuss", 8: "Ausschuss Allgemeine Verwaltung und Rechtsfragen / Vergabe / Internationales",
               10: "Ausschuss für Bürgerbeteiligung, Anregungen und Beschwerden", 11: "Finanzausschuss",
               12: "Ausschuss für die Gleichstellung von Frauen und Männern", 15: "Ausschuss Kunst und Kultur",
               16: "Liegenschaftsausschuss", 17: "Mobilitätsausschuss", 18: "Rechnungsprüfungsausschuss",
               19: "Ausschuss Schule und Weiterbildung", 21: "Sportausschuss",
               23: "Ausschuss für Wirtschaft und Digitalisierung"}
UEBRIGE = {"integ": "Ausschuss für Chancengerechtigkeit und Integration", "bbue": "Betriebsausschuss Bühnen der Stadt Köln"}
BV1 = ("bv1", "Bezirksvertretung 1 (Innenstadt)")
BV2 = ("bv2", "Bezirksvertretung 2 (Rodenkirchen)")
RAT = ("rat", "Rat")


def gremien_koeln():
    """Inhalt von gremien.json in der Form von gremien.daten (erfundene Einträge, Datenstand 21.11.2026)."""
    g = [{"key": "rat", "name": "Rat", "gruppe": "rat", "sitzungen_12m": 9, "vorlagen_12m": 200,
          "naechste_sitzung": _sitzung("2026-12-03"), "source_object": O + "rat"}]
    g += [{"key": f"p{nr}", "name": name, "gruppe": "ausschuss", "paragraf": nr, "sitzungen_12m": 5, "vorlagen_12m": 40,
           "web": "https://example.invalid/gremium", "naechste_sitzung": _sitzung(f"2026-12-{nr - 5:02d}"),
           "source_object": O + f"p{nr}"} for nr, name in AUSSCHUESSE.items()]
    g += [{"key": k, "name": name, "gruppe": "uebrige", "sitzungen_12m": 4, "vorlagen_12m": 20,
           "naechste_sitzung": _sitzung("2026-12-01"), "source_object": O + k} for k, name in UEBRIGE.items()]
    g += [{"key": k, "name": name, "gruppe": "bezirksvertretung", "stadtbezirk": name.split("(")[1].rstrip(")"),
           "sitzungen_12m": 8, "vorlagen_12m": 90, "naechste_sitzung": _sitzung("2026-11-26"), "source_object": O + k}
          for k, name in (BV1, BV2)]
    meta = {"datenstand": "2026-11-21", "zeitraum": {"seit": "2025-11-21", "bis": "2026-11-21"},
            "namensnennung": config.NAMENSNENNUNG,
            "zustaendigkeitsordnung": {"titel": "Zuständigkeitsordnung der Stadt Köln vom 02.06.2026",
                                       "url": "https://www.stadt-koeln.de/mediaasset/content/satzungen/"
                                              "zustaendigkeitsordnung_2026-06-02.pdf"}}
    return {"meta": meta, "gremien": g}


def ausschuss(nr):
    """(Kennung, Name) des Ausschusses mit Paragraf nr aus gremien_koeln()."""
    return f"p{nr}", AUSSCHUESSE[nr]


def zu(t, name, stationen=(), **k):
    """Zuordnung einer erfundenen Vorlage (Lauf aus gremien_koeln(), Beginn der Wahlperiode 01.11.2025)."""
    return dossier.zuordnen(t, vorlage("1/2026", name, stationen=list(stationen), **k),
                            dossier.lauf(t, gremien_koeln(), TERMS))


def viele(n, *tor, tag="2026-03-20"):
    """Stationen in den Tor-Ausschüssen `tor` und so vielen weiteren Ausschüssen, dass n verschiedene beraten."""
    andere = [ausschuss(nr) for nr in (7, 11, 19, 16, 18, 8) if f"p{nr}" not in {k for k, _ in tor}]
    return [station(*a, tag, "beschlossen") for a in tor] + [station(*a, tag) for a in andere[:n - len(tor)]]


KUK, SPORT = ausschuss(15), ausschuss(21)


def z(name, *st):
    return zu(T, name, st or [station(*BV1, "2026-04-01")])


# --- Treffer je Regel -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("titel, strang, wort", [
    ("Sonderausstellung im Probemuseum", "museen", "Sonderausstellung"),
    ("Sanierung des Stadtmuseums Probestadt", "museen", "Stadtmuseums"),
    ("Konservierung von Archivgut aus dem Stadtarchiv", "museen", "Archivgut"),
    ("Stolpersteine in Probestadt", "museen", "Stolpersteine"),
    ("Denkmalschutz für die Probehalle", "museen", "Denkmalschutz"),
    ("Zuschuss zur Erhaltung des Kölner Domes", "museen", "Kölner Domes"),
    ("Sanierung der Oper", "buehnen", "Oper"),
    ("Quartalsbericht der Bühnen", "buehnen", "Bühnen"),
    ("Förderung des Brauchtums in den Veedeln", "buehnen", "Brauchtums"),
    ("Zuschuss für den Rosenmontagszug", "buehnen", "Rosenmontagszug"),
    ("Filmfestival für junge Menschen in Probestadt", "buehnen", "Filmfestival"),
    ("Eigenbetriebsähnliche Einrichtung Veranstaltungszentrum: Quartalsbericht", "buehnen", "Veranstaltungszentrum"),
    ("Atelierhaus in Probestadt", "kunst", "Atelierhaus"),
    ("Förderprogramm für die Freie Szene", "kunst", "Freie Szene"),
    ("Kunst im öffentlichen Raum am Probeplatz", "kunst", "Kunst"),
    ("Kulturelle Bildung in Schulen", "kunst", "Kulturelle Bildung"),
    ("Graffitikunst an der Probebrücke", "kunst", "Graffitikunst"),
    ("Öffnungszeiten der Stadtteilbibliothek Probestadt", "bibliotheken", "Stadtteilbibliothek"),
    ("Kunstrasen für die Bezirkssportanlage Probestadt", "sport", "Kunstrasen"),
    ("Sanierung der Sporthalle an der Probestraße", "sport", "Sporthalle"),
    ("Neubau von zwei 3-Feld-Sporthallen für die Probeschule", "sport", "3-Feld-Sporthallen"),
    ("Öffnungszeiten des Probestadtbades", "sport", "Probestadtbades"),
    ("Wiederinbetriebnahme des Hallenbades Probestadt", "sport", "Hallenbades"),
    ("Bewerbung um Olympische und Paralympische Spiele", "sport", "Olympische"),
    ("Neubau einer Schießsportstätte in Probestadt", "sport", "Schießsportstätte"),
    ("Sachstand Kulturbaumaßnahmen", "weitere", "Kulturbaumaßnahmen"),
    ("Kulturbeirat im Stadtbezirk Probestadt", "weitere", "Kulturbeirat"),
])
def test_treffer_je_regel(titel, strang, wort):
    """Je Regel Treffer mit dem ganzen Wort im Grund; ohne Beratung in einem Fachausschuss nur „Titel: …“."""
    assert z(titel) == (strang, f"Titel: „{wort}“")


@pytest.mark.parametrize("titel", [
    "Schutz von Naturdenkmälern im Stadtgebiet", "Tiefgarage am Dom: Betonsanierung", "Zufahrt Dom Hotel",
    "Altkleidersammlung in Probestadt", "Unterschriftensammlung für die Probeschule", "Kooperation mit der Probeschule", "Operation am offenen Herzen der Verwaltung",
    "Distanz zur Haltestelle", "Filter für Abluft", "Eingangsklassen am Musikzweig der Probeschule",
    "Klimafestival 2026", "Rheinboulevard zwischen Probebrücke und Tanzbrunnen", "Auskunft über die Zukunft der Probeschule",
    "Transporthalle der Abfallwirtschaft", "Sanierung der Fenster (exklusiv Sporthalle) der Probeschule",
    "Haltestelle Rheinenergie-Stadion: Kapazität", "Kleingärten am Südstadion erhalten", "Bad Probestadt",
    "Kultursensible Seniorenberatung", "Förderung Interkultureller Zentren", "Umgestaltung des Platzes der Kulturen",
    "Kulturlandschaft am Probebach", "Tauben am Probeplatz",
])
def test_gegenproben_ohne_zuordnung(titel):
    """Fallen der Wortlisten am Datenpaket vom 26.11.2026 (nachgebildet mit erfundenen Titeln): kein Strang."""
    assert z(titel) is None


def test_reihenfolge_der_regeln():
    """Die erste passende Regel gilt: Museen vor Bühnen, Bühnen vor Kunst, Kunst vor Sport."""
    assert z("Konzert im Probemuseum")[0] == "museen"
    assert z("Theater und Kunst in Probestadt")[0] == "buehnen"
    assert z("Kunst an der Sporthalle Probestadt")[0] == "kunst"
    assert z("Bibliothek in der Sporthalle")[0] == "bibliotheken"


def test_name_des_ausschusses_ist_kein_wort():
    """„aus der Sitzung des Ausschusses Kunst und Kultur“ und der Sportausschuss selbst sind kein Wort eines Strangs; mit
    Beratung im Ausschuss bleibt das Gremium-Tor (Strang „weitere“)."""
    for titel in ("Beantwortung einer Anfrage aus der Sitzung des Ausschusses Kunst und Kultur",
                  "Beantwortung einer Anfrage aus der Sitzung des Sportausschusses", "Status der Fachdienststellen des "
                  "Dezernats für Kunst und Kultur"):
        assert z(titel) is None
        assert z(titel, station(*KUK, "2026-04-01"))[0] == "weitere"
    assert z("Förderung von Kunst und Kultur in Probestadt") == ("kunst", "Titel: „Kunst“")


# --- Gremium-Tor -------------------------------------------------------------------------------------------------------

def test_tor_mit_jedem_der_beiden_ausschuesse():
    """Beratung im Ausschuss Kunst und Kultur (§ 15) oder im Sportausschuss (§ 21) öffnet das Tor; der Grund nennt jeden,
    in dem die Vorlage beraten ist. Kennungen zur Laufzeit aus gremien.json."""
    lauf = dossier.lauf(T, gremien_koeln(), TERMS)
    assert lauf.tore == (KUK, SPORT) and lauf.seit == "2025-11-01"
    assert z("Sachstandsbericht der Verwaltung", station(*KUK, "2026-04-01")) == (
        "weitere", "Beratung im Ausschuss Kunst und Kultur")
    assert z("Sachstandsbericht der Verwaltung", station(*SPORT, "2026-04-01")) == (
        "weitere", "Beratung im Sportausschuss")
    assert z("Sachstandsbericht der Verwaltung", station(*KUK, "2026-04-01"), station(*SPORT, "2026-05-01")) == (
        "weitere", "Beratung im Ausschuss Kunst und Kultur und im Sportausschuss")
    assert z("Sporthalle Probestadt", station(*SPORT, "2026-04-01")) == (
        "sport", "Beratung im Sportausschuss; Titel: „Sporthalle“")


@pytest.mark.parametrize("gremium", [RAT, ausschuss(7), ausschuss(11), ausschuss(16), ausschuss(18), BV1,
                                     ("bbue", UEBRIGE["bbue"]), ausschuss(17)])
def test_andere_gremien_oeffnen_kein_tor(gremium):
    """Rat, Haupt-, Finanz-, Liegenschafts-, Rechnungsprüfungs-, Mobilitätsausschuss, Bezirksvertretungen und der
    Betriebsausschuss der Bühnen (Gruppe „uebrige“) sind kein Beleg; dort zählen nur Wörter im Titel."""
    assert z("Sachstandsbericht der Verwaltung", station(*gremium, "2026-04-01")) is None
    assert z("Sanierung der Oper", station(*gremium, "2026-04-01")) == ("buehnen", "Titel: „Oper“")


def test_tor_hoechstens_drei_ausschuesse():
    """Mit vier verschiedenen beratenden Ausschüssen öffnet die Beratung im Fachausschuss allein kein Tor; Wörter im
    Titel gelten weiter. Die beiden Fachausschüsse zählen mit."""
    assert T.tor_hoechstens == 3 and T.tor_gremien == dossier.Auswahl(gruppe="ausschuss")
    assert z("Sachstandsbericht der Verwaltung", *viele(3, KUK))[0] == "weitere"
    assert z("Sachstandsbericht der Verwaltung", *viele(4, KUK)) is None
    assert z("Sachstandsbericht der Verwaltung", *viele(4, KUK, SPORT)) is None
    assert z("Sachstandsbericht der Verwaltung", *viele(3, KUK, SPORT))[0] == "weitere"
    assert z("Sanierung des Probemuseums", *viele(4, KUK)) == (
        "museen", "Beratung im Ausschuss Kunst und Kultur; Titel: „Probemuseums“")


@pytest.mark.parametrize("titel, erwartet", [
    ("Wirtschaftsplan 2027", None), ("Änderung der Geschäftsordnung", None), ("Haushaltsplanentwurf 2027/2028", None),
    ("Stellenplan des Kulturamts", ("kunst", "Beratung im Ausschuss Kunst und Kultur; Titel: „Kulturamts“")),
    ("Haushaltsplanentwurf 2027/2028: Teilplan Kultur", ("weitere", "Beratung im Ausschuss Kunst und Kultur; Titel: „Kultur“")),
])
def test_tor_ausschluss(titel, erwartet):
    """Haushalt, Stellenplan, Wirtschaftspläne und Geschäftsordnung öffnen das Tor nie (verkehr.TOR_AUSSCHLUSS); ein Wort
    eines Strangs im selben Titel gilt weiter."""
    assert z(titel, station(*KUK, "2026-04-01")) == erwartet


# --- Ausschluss, Zeitraum, Folgevorlagen --------------------------------------------------------------------------------

@pytest.mark.parametrize("titel", [
    "Bestellung der Mitglieder im Beirat Probekunst", "Bestellung der Jury-Mitglieder für den Probepreis",
    "Neuwahl des Probebeirats Tanz", "Umbesetzung im Kuratorium des Probemuseums", "Berufung der Vertreter für den "
    "Kunstbeirat", "Zusammensetzung des Fachbeirats Kulturelle Teilhabe", "Ehrung der Sportlerinnen und Sportler",
    "Benennung eines Mitglieds der Betriebsleitung des Orchesters", "Entsendung in den Aufsichtsrat der Probebäder GmbH",
    "Bestellung einer Schriftführung für den Sportausschuss", "Gemeinsame Sondersitzung des Ausschusses Kunst und Kultur",
    "Besetzung des Kunstbeirats", "Audioaufnahmen der Sitzungen des Sportausschusses", "Mitgliederwechsel im Probebeirat Museum", "Niederschrift der Sitzung des Sportausschusses",
])
def test_ausschluss_und_personalien_vor_allen_regeln(titel):
    """Personalien und Sitzungsorganisation (verkehr.PERSONALIEN und kultur.AUSSCHLUSS) vor allen Regeln, auch mit
    Beratung im Fachausschuss und Wort eines Strangs."""
    assert z(titel, station(*KUK, "2026-04-01"), station(*SPORT, "2026-04-02")) is None
    assert kultur.AUSSCHLUSS.search(titel)


def test_zeitraum_und_folgevorlagen():
    """Vor Beginn der Wahlperiode keine Zuordnung, auch nicht als Folgevorlage; eine untergeordnete Vorlage erbt den Strang
    ihrer Wurzel."""
    assert zu(T, "Sanierung der Oper", [station(*BV1, "2025-09-01")], tag="2025-10-01") is None
    ps = {p["source_object"]: p for p in (
        vorlage("1/2026", "Sanierung der Oper", stationen=[station(*BV1, "2026-02-01")], sub=["2/2026"]),
        vorlage("2/2026", "Ergänzung zur Vorlage", sup=["1/2026"], stationen=[station(*RAT, "2026-03-01")]),
        vorlage("3/2026", "Ergänzung vor der Wahlperiode", tag="2025-10-01", sup=["1/2026"]))}
    ps[next(iter(ps))]["subordinated"].append({"reference": "3/2026"})
    lauf = dossier.lauf(T, gremien_koeln(), TERMS)
    folge, _ = dossier.verfahren(T, ps, lauf)
    hits = {p["reference"]: dossier.zuordnen(T, p, lauf, folge) for p in ps.values()}
    assert hits["2/2026"] == ("buehnen", "Folgevorlage zu 1/2026") and hits["3/2026"] is None


def test_koelner_strassennamen_allein_ohne_strang():
    """Ein Kölner Straßenname allein (data/geo/strassen_koeln.json) trifft keine Wortregel, außer Namen einer
    Sportanlage (eine Sportanlage auch als Ort im Titel)."""
    namen = json.loads(config.STRASSEN.read_text(encoding="utf-8"))["streets"]
    assert len(namen) > 5000
    treffer = {n for n in namen for r in T.regeln if r.titel and r.titel.search(n)
               and (not r.bedingung or r.bedingung.search(n))}
    assert all(n.endswith("Sportanlage") for n in treffer), sorted(treffer)


# --- Beschreibung, Daten und Seite --------------------------------------------------------------------------------------

def test_freigabe_mit_pruefung():
    """Registriert, freigegeben und geprüft (27.11.2026); Kartenlinks nur auf vorhandene Ebenen, nie auf ?thema=."""
    assert T in themenseiten.ALLE and themenseiten.JE_SCHLUESSEL["kultur"] is T
    # Freigabe am 27.11.2026 nach dem Prüfbogen im Gespräch (Prüfvermerk wie entschieden)
    if not config.themen_pruefung():
        assert "kultur" in config.THEMENSEITEN_FREIGEGEBEN and T in themenseiten.freigegeben()
        assert T not in themenseiten.entwuerfe()
    assert themenseiten.geprueft(T) and T.pruefung_datum == "2026-11-27"
    assert T.pruefung_text == (
        "Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von Hand "
        "bestätigt: 16 passend; in der Gegenprobe fehlte keine von 4); die Regeln blieben unverändert.")
    assert [s for a, s, _ in T.karten_links if a == "ebene"] == ["denkmaeler"] and "denkmaeler" in ebenen.QUELLEN
    assert dossier.tor_auswahl(T) == (kultur.KULTURAUSSCHUSS, kultur.SPORTAUSSCHUSS)
    assert sum(T.stichprobe_je_strang.values()) + T.stichprobe_folge + T.stichprobe_ohne == 20
    texte = " ".join([T.lead, T.seo_text, T.hinweis, T.methode, *T.nicht_gezeigt, *(r for _, _, r in T.straenge)])
    assert "?thema=" not in texte and not re.search(r"(?i)\bbald\b|demnächst|künftig", texte)


def _cache():
    ps = [
        vorlage("1/2026", "Sanierung der Oper", stationen=[station(*KUK, "2026-03-10", "beschlossen"),
                                                          station(*RAT, "2026-04-02", "beschlossen")], stand="entschieden"),
        vorlage("2/2026", "Kunstrasen für die Sportanlage Probestadt", art="Beschlussvorlage Bezirksvertretung",
                stationen=[station(*BV2, "2026-05-02", "beschlossen")], locations=[{"stadtbezirk": "Rodenkirchen"}]),
        vorlage("3/2026", "Sachstandsbericht der Verwaltung", art="Mitteilung",
                stationen=[station(*SPORT, "2026-06-01", "Kenntnis genommen")],
                locations=[{"stadtbezirk": "Innenstadt"}]),
        vorlage("4/2026", "Bürgereingabe nach § 24 GO NRW: Sitzbänke am Probemuseum", art="Mitteilung BV",
                stationen=[station(*BV1, "2026-06-02", "Kenntnis genommen")]),
        vorlage("5/2026", "Verlängerung der Konzeptionsförderung Tanz", art="Beschlussvorlage Ausschuss",
                stationen=[station(*KUK, "2026-12-09")]),
    ]
    return {p["source_object"]: p for p in ps}


def test_daten_und_seite():
    """dossier.daten und dossier.body mit dem Thema: Stränge, Punkte nur für Beschlussvorlagen und Anträge mit Beratung
    in Rat, Hauptausschuss oder einem Fachausschuss, „Wer berät mit“ mit beiden Fachausschüssen, Bahn der
    Fachausschüsse mit eigener Beschriftung, nächste Sitzungen der Gremien des Themas."""
    cache = _cache()
    d = dossier.daten(T, cache, {k: "ortsteil:probestadt" for k in cache}, gremien_koeln(), {"note": "abgeleitet"}, TERMS)
    je = {s["key"]: [r["reference"] for r in s["vorlagen"]] for s in d["straenge"]}
    assert je == {"museen": ["4/2026"], "buehnen": ["5/2026", "1/2026"], "sport": ["2/2026"], "weitere": ["3/2026"]}
    assert [p["reference"] for p in d["punkte"]] == ["1/2026", "5/2026"]
    assert {p["reference"]: p["bahn"] for p in d["punkte"]} == {"1/2026": "rat", "5/2026": dossier.TOR}
    assert [a["key"] for a in dossier.wer_liste(d)] == ["p15", "p21"]
    assert {m["key"] for m in d["sitzungen"]} == {"rat", "p7", "p15", "p21", "bv1", "bv2"}
    assert dict(dossier.bahnen(T))[dossier.TOR] == "Kultur- und Sport\u00adausschüsse"
    html = dossier.body(T, d, "../../")
    assert "Kultur und Sport" in html and "Museen, Archive und Denkmäler (1)" in html and "Sport und Bäder (1)" in html
    assert "Bezirksvertretungen" in html and "Was diese Seite nicht zeigt" in html


def test_pruefbogen(tmp_path):
    """Prüfbogen mit dem Thema (dossier.stichprobe): je Strang aus der Beschreibung, Eingaben ohne Titel, höchstens 20
    Zeilen."""
    bogen = dossier.stichprobe(T, _cache(), gremien_koeln(), tmp_path / "pb", TERMS)
    assert 0 < len(bogen) <= 20
    eingabe = [z for z in bogen if z[2] == "Mitteilung BV"]
    assert eingabe and all(z[3] == "" for z in eingabe)
    assert (tmp_path / "pb" / "zahlen_kultur.tsv").exists()


def test_ein_fachausschuss_fehlt():
    """Fehlt ein Fachausschuss in gremien.json, öffnet nur der andere das Tor (Befund in check)."""
    gd = gremien_koeln()
    gd["gremien"] = [e for e in gd["gremien"] if e.get("paragraf") != 21]
    lauf = dossier.lauf(T, gd, TERMS)
    assert lauf.tore == (KUK,) and dossier.tor_nicht_eindeutig(T, gd) == 1
    p = vorlage("1/2026", "Sachstandsbericht", stationen=[station(*SPORT, "2026-04-01")])
    assert dossier.zuordnen(T, p, lauf) is None
    assert dossier.zuordnen(T, vorlage("1/2026", "Sachstandsbericht", stationen=[station(*KUK, "2026-04-01")]), lauf)
