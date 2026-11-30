"""Themenseite „Bauen und Stadtentwicklung“ (pipeline/themenseiten/bauen.py, Entscheidungen vom 27.11.2026):
Gremium-Tor über zwei Fachausschüsse (§ 9 und § 22, Kennung zur Laufzeit), höchstens drei Ausschüsse,
Ausschluss vor allen Regeln, Wortregeln mit Treffern und Gegenproben, Abgrenzung zu Verkehr (Straßenbau bleibt Verkehr),
Kölner Straßennamen ohne Treffer; nach dem Prüfbogen vom 27.11.2026 Planfeststellungen und Autobahnen zugelassen,
Energiewörter sperren das Tor; Freigabe mit Prüfvermerk. Alle Vorlagen, Drucksachen, Gremien und Orte sind erfunden;
keine Anfragen nach außen."""
import json
import re

import pytest

from pipeline import config, dossier, ebenen, kontext, themenseiten
from pipeline.themenseiten import bauen, verkehr
from test_themenseiten_koeln import O, gremien_daten, station, vorlage

T = bauen.THEMA
BAU = ("bau-9a", "[Testdaten] Ausschuss für Bauen und Wohnen")
STEA = ("stea-22b", "[Testdaten] Ausschuss für Stadtentwicklung und regionale Zusammenarbeit")
BV = ("bv1", "Bezirksvertretung 1 (Innenstadt)")
TERMS = [{"start": "2025-11-01", "end": None}]


def gd(mit_bau=True, mit_stea=True, weitere_ausschuesse=0):
    """gremien.json wie in test_themenseiten_koeln (Rat, Haupt-, Finanz-, Mobilitätsausschuss, Bezirksvertretung), dazu
    die beiden Fachausschüsse, Liegenschafts- und Rechnungsprüfungsausschuss (öffnen nie ein Tor) und weitere
    erfundene Ausschüsse aus1, aus2, …"""
    g = gremien_daten(weitere_ausschuesse=weitere_ausschuesse)
    if mit_bau:
        g["gremien"].append({"key": BAU[0], "name": BAU[1], "gruppe": "ausschuss", "paragraf": 9, "source_object": O + "bau"})
    if mit_stea:
        g["gremien"].append({"key": STEA[0], "name": STEA[1], "gruppe": "ausschuss", "paragraf": 22,
                             "source_object": O + "stea"})
    g["gremien"] += [{"key": "lie", "name": "[Testdaten] Liegenschaftsausschuss", "gruppe": "ausschuss", "paragraf": 16,
                      "source_object": O + "lie"},
                     {"key": "rpa", "name": "[Testdaten] Rechnungsprüfungsausschuss", "gruppe": "ausschuss",
                      "paragraf": 18, "source_object": O + "rpa"}]
    return g


LAUF = dossier.lauf(T, gd(), TERMS)


def zu(name, stationen=(), lauf=LAUF, t=T, **k):
    return dossier.zuordnen(t, vorlage("1/2026", name, stationen=stationen, **k), lauf)


def bau(tag="2026-04-01", **k):
    return station(*BAU, tag, "beschlossen", **k)


# --- Gremium-Tor -------------------------------------------------------------------------------------------------------

def test_tor_zwei_fachausschuesse_zur_laufzeit():
    """Die Kennungen kommen aus gremien.json (Gruppe „ausschuss“, § 9 und § 22), in der Reihenfolge der Beschreibung."""
    assert dossier.tor_auswahl(T) == (bauen.BAU, bauen.STEA)
    assert LAUF.tore == (BAU, STEA) and LAUF.seit == "2025-11-01"
    assert zu("Sachstandsbericht", [bau()]) == ("weitere", f"Beratung im {BAU[1]}")
    assert zu("Sachstandsbericht", [station(*STEA, "2026-04-01")]) == ("weitere", f"Beratung im {STEA[1]}")
    assert zu("Sachstandsbericht", [bau(), station(*STEA, "2026-05-01")]) == (
        "weitere", f"Beratung im {BAU[1]} und im {STEA[1]}")
    anders = dossier.lauf(T, json.loads(json.dumps(gd()).replace(BAU[0], "bau-neu")), TERMS)
    assert anders.tore[0] == ("bau-neu", BAU[1])
    assert zu("Sachstandsbericht", [station("bau-neu", BAU[1], "2026-04-01")], anders)[0] == "weitere"


def test_ohne_eintrag_kein_tor_des_ausschusses():
    """Fehlt ein Fachausschuss in gremien.json, öffnet nur der andere das Tor (kein Rückfall auf den Namen)."""
    lauf = dossier.lauf(T, gd(mit_bau=False), TERMS)
    assert lauf.tore == (STEA,) and dossier.tor_nicht_eindeutig(T, gd(mit_bau=False)) == 1
    assert zu("Sachstandsbericht", [bau()], lauf) is None
    assert zu("Sachstandsbericht", [station(*STEA, "2026-04-01")], lauf)[0] == "weitere"


@pytest.mark.parametrize("st", [station("rat", "Rat", "2026-04-01"), station("ha", "Hauptausschuss", "2026-04-01"),
                                station("fa", "Finanzausschuss", "2026-04-01"), station(*BV, "2026-04-01"),
                                station("lie", "[Testdaten] Liegenschaftsausschuss", "2026-04-01"),
                                station("rpa", "[Testdaten] Rechnungsprüfungsausschuss", "2026-04-01"),
                                station("mob-1a2b3c4d", "Mobilitätsausschuss", "2026-04-01")])
def test_andere_gremien_oeffnen_kein_tor(st):
    assert zu("Sachstandsbericht", [st]) is None
    assert zu("Entwicklung des Probeareals", [st]) is None


def test_abgesagte_sitzung_oeffnet_kein_tor():
    assert zu("Sachstandsbericht", [station(*BAU, "2026-04-01", cancelled=1)]) is None
    assert zu("Sachstandsbericht", [station(*BAU, "2026-04-01", hinweis="abgesagt")]) is None


def _ausschuesse(n):
    """Stationen in n verschiedenen Ausschüssen: Bauausschuss, Haupt-, Finanzausschuss, dann aus1, aus2, …"""
    andere = [("ha", "Hauptausschuss"), ("fa", "Finanzausschuss")] + [(f"aus{i}", f"[Testdaten] Ausschuss {i}")
                                                                      for i in range(1, 5)]
    return [bau()] + [station(k, name, "2026-03-20") for k, name in andere[:n - 1]]


@pytest.mark.parametrize("titel", ["Sachstandsbericht", "Entwicklung des Probeareals"])
def test_tor_hoechstens_drei_ausschuesse(titel):
    """Wie bei Verkehr: mit drei Ausschüssen öffnet das Tor, mit vier nicht (Querschnittsvorlagen); gezählt werden die
    Ausschüsse aus gremien.json einschließlich der Fachausschüsse."""
    lauf = dossier.lauf(T, gd(weitere_ausschuesse=4), TERMS)
    assert T.tor_hoechstens == 3 and T.tor_gremien == dossier.Auswahl(gruppe="ausschuss")
    assert zu(titel, _ausschuesse(3), lauf)[0] == "weitere"
    assert zu(titel, _ausschuesse(4), lauf) is None
    assert zu(titel, _ausschuesse(3) + [station(*STEA, "2026-06-01")], lauf) is None


def test_woerter_im_titel_auch_bei_vier_ausschuessen():
    lauf = dossier.lauf(T, gd(weitere_ausschuesse=4), TERMS)
    assert zu("Aufstellung des Bebauungsplanes Probefeld", _ausschuesse(5), lauf) == (
        "bauleitplanung", f"Beratung im {BAU[1]}; Titel: „Bebauungsplanes“")


def test_mehrdeutig_nur_mit_tor():
    assert zu("Entwicklung des Probeareals", [bau()]) == ("weitere", f"Beratung im {BAU[1]}; Titel: „Probeareals“")
    assert zu("Entwicklung des Probeareals") is None
    assert zu("Konzept für das Probegelände", [station(*BV, "2026-04-01")]) is None


@pytest.mark.parametrize("titel", ["Haushaltsplanentwurf 2027: Teilplan Probe", "Wirtschaftsplan der Probe-GmbH",
                                   "Stellenplan des Probeamtes", "Geschäftsordnung des Probebeirates",
                                   "Radweg am Probeplatz", "Umbau der Probestraße", "Neue Haltestelle am Probeplatz",
                                   "Parkraumkonzept für das Probeviertel", "Mobilitätskonzept für das Probeareal",
                                   "Sanierung der Probebrücke"])
def test_tor_ausschluss_haushalt_und_verkehr(titel):
    """Haushalt, Wirtschafts- und Stellenplan, Geschäftsordnung (wie Verkehr) und Titel mit Wörtern der Verkehrsstränge
    (Straßenbau bleibt Verkehr) öffnen das Tor nie, auch nicht mit einem mehrdeutigen Wort."""
    assert bauen.TOR_AUSSCHLUSS.search(f"[Testdaten] {titel}")
    assert zu(titel, [bau()]) is None


def test_tor_ausschluss_laesst_woerter_im_titel_gelten():
    assert zu("Bebauungsplan Probefeld mit neuer Haltestelle", [bau()]) == (
        "bauleitplanung", f"Beratung im {BAU[1]}; Titel: „Bebauungsplan“")


# --- Ausschluss ----------------------------------------------------------------------------------------------------------

PERSONALIEN = ["Wahl der Mitglieder des Gestaltungsbeirates", "Neubesetzung von Mitgliedern des Gestaltungsbeirates",
               "Gestaltungsbeirat - personelle Besetzung", "Berufung der Mitglieder der Probejury Wohnungsbau",
               "Neuberufung des Probeforums Wohnungsbau", "Niederschrift zur Sitzung des Gestaltungsbeirates",
               "Bestellung einer Schriftführung für den Ausschuss für Bauen und Wohnen",
               "Sitzungskalender des Ausschusses für Stadtentwicklung", "Mitgliederwechsel im Probebeirat Wohnen"]
AUSSCHLUSS = ["Benennung einer Planstraße im Bebauungsplan Probefeld", "Umbenennung des Probeplatzes",
              "Benennung eines Mitgliedes der Bezirksvertretung für den Gestaltungsbeirat"]


@pytest.mark.parametrize("titel", PERSONALIEN + AUSSCHLUSS)
def test_ausschluss_vor_allen_regeln(titel):
    """Personalien, Sitzungsorganisation und Benennungen: nie zugeordnet, auch nicht über das Tor oder ein Wort im
    Titel."""
    assert T.ausschluss.search(f"[Testdaten] {titel}")
    assert zu(titel) is None and zu(titel, [bau()]) is None


@pytest.mark.parametrize("titel, ohne, mit", [
    ("Planfeststellung: Stellungnahme zum Bebauungsplan Probefeld", ("bauleitplanung", "Titel: „Bebauungsplan“"),
     ("bauleitplanung", f"Beratung im {BAU[1]}; Titel: „Bebauungsplan“")),
    ("BAB 4: Wohnungsbau am Probefeld", ("wohnen", "Titel: „Wohnungsbau“"),
     ("wohnen", f"Beratung im {BAU[1]}; Titel: „Wohnungsbau“")),
    ("Planfeststellungsverfahren für das Probevorhaben", None, ("weitere", f"Beratung im {BAU[1]}; Titel: „Probevorhaben“")),
    ("Ausbau der Autobahn bei Probestadt: Stellungnahme der Stadt", None, ("weitere", f"Beratung im {BAU[1]}")),
    ("Lärmschutz an der Autobahn bei Probestadt", None, ("weitere", f"Beratung im {BAU[1]}")),
])
def test_planfeststellung_und_autobahn_zugelassen(titel, ohne, mit):
    """Prüfbogen vom 27.11.2026, Entscheidung B: Planfeststellungen, Autobahnen und BAB schließt kein Ausschluss mehr aus;
    sie stehen hier über ein Wort im Titel oder das Tor (Verkehrswörter sperren das Tor weiter)."""
    assert not T.ausschluss.search(titel)
    assert zu(titel) == ohne and zu(titel, [bau()]) == mit
    assert zu("Planfeststellung für den Neubau des Probebahnhofs", [bau()]) is None   # Bahnhof: Verkehrswort


def test_planfeststellung_als_folgevorlage():
    wurzel = vorlage("20/2026", "Aufstellung des Bebauungsplanes Probefeld", sub=["21/2026"])
    kind = vorlage("21/2026", "Planfeststellungsverfahren an der Autobahn: Stellungnahme", sup=["20/2026"])
    papiere = {p["source_object"]: p for p in (wurzel, kind)}
    folge, _ = dossier.verfahren(T, papiere, LAUF)
    assert dossier.zuordnen(T, kind, LAUF, folge) == ("bauleitplanung", "Folgevorlage zu 20/2026")


ENERGIE = ["Wärmeplanung für Probestadt: Sachstand", "Fernwärme im Probeviertel", "Photovoltaik auf städtischen Dächern",
           "PV-Anlagen auf Probedächern", "Solarpflicht im Probegebiet", "Windkraft in Probestadt",
           "Klimaschutzkonzept für das Probeviertel", "Energetische Standards für das Probeareal",
           "Energieversorgung des Probequartiers"]


@pytest.mark.parametrize("titel", ENERGIE)
def test_energiewoerter_sperren_das_tor(titel):
    """Prüfbogen vom 27.11.2026, Entscheidung A: Wörter zu Energie und Klimaschutz sperren das Tor (auch mit einem
    mehrdeutigen Wort wie Areal oder Quartier); solche Vorlagen ohne Wort zum Bauen stehen nur unter Umwelt, Grün und
    Klima (Strang „Klimaschutz und Energie“ über Wörter oder dort über das Tor)."""
    assert bauen.TOR_ENERGIE.search(titel) and bauen.TOR_AUSSCHLUSS.search(titel)
    assert zu(titel, [bau()]) is None and zu(titel, [bau(), station(*STEA, "2026-05-01")]) is None


def test_energiewoerter_lassen_woerter_zum_bauen_gelten():
    assert zu("Energetische Sanierung der Probeschule", [bau()]) == (
        "hochbau", f"Beratung im {BAU[1]}; Titel: „Sanierung“ und „Probeschule“")
    assert zu("Wärmepumpen im Wohnungsbau", [bau()]) == ("wohnen", f"Beratung im {BAU[1]}; Titel: „Wohnungsbau“")
    from pipeline.themenseiten import umwelt
    assert umwelt.KLIMASCHUTZ.search("Wärmeplanung für Probestadt: Sachstand")


def test_personalien_wie_verkehr():
    assert bauen.PERSONALIEN.startswith(verkehr.PERSONALIEN)


def test_ausschluss_auch_fuer_folgevorlagen():
    wurzel = vorlage("10/2026", "Aufstellung des Bebauungsplanes Probefeld", sub=["11/2026", "12/2026"])
    kinder = [vorlage("11/2026", "Ergänzung zur Vorlage", sup=["10/2026"]),
              vorlage("12/2026", "Benennung einer Planstraße im Plangebiet", sup=["10/2026"]),
              vorlage("13/2026", "Ergänzung vor der Wahlperiode", tag="2025-06-01", sup=["10/2026"])]
    wurzel["subordinated"].append({"reference": "13/2026"})
    papiere = {p["source_object"]: p for p in [wurzel, *kinder]}
    folge, _ = dossier.verfahren(T, papiere, LAUF)
    hits = {p["reference"]: dossier.zuordnen(T, p, LAUF, folge) for p in papiere.values()}
    assert hits == {"10/2026": ("bauleitplanung", "Titel: „Bebauungsplanes“"),
                    "11/2026": ("bauleitplanung", "Folgevorlage zu 10/2026"), "12/2026": None, "13/2026": None}


# --- Wortregeln ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("titel, strang, wort", [
    ("Aufstellung des Bebauungsplanes Probefeld-Nord", "bauleitplanung", "Bebauungsplanes"),
    ("Mitteilung über die Veröffentlichung des Bebauungsplanentwurfs Probefeld", "bauleitplanung", "Bebauungsplanentwurfs"),
    ("Änderung des Flächennutzungsplanes im Probebezirk", "bauleitplanung", "Flächennutzungsplanes"),
    ("Satzung über eine Veränderungssperre im Probeviertel", "bauleitplanung", "Veränderungssperre"),
    ("Verkehrsgutachten aus dem B-Planverfahren Probeschule", "bauleitplanung", "B-Planverfahren"),
    ("Geförderter Wohnungsbau in Probestadt", "wohnen", "Wohnungsbau"),
    ("Mieten runter in Probestadt", "wohnen", "Mieten"),
    ("Neue Belegungsvereinbarung für geförderte Wohnungen", "wohnen", "Belegungsvereinbarung"),
    ("Jahresbericht zur Zweckentfremdung von Wohnraum", "wohnen", "Zweckentfremdung"),
    ("Soziale Erhaltungssatzung für das Probeviertel", "wohnen", "Erhaltungssatzung"),
    ("Wohnungsbau-Turbo: Vorhaben am Probeweg", "wohnen", "Wohnungsbau-Turbo"),
    ("Grundsatzbeschluss zum Bau-Turbo", "wohnen", "Bau-Turbo"),
    ("Bezahlbar Bauen und Wohnen in Probestadt", "wohnen", "Wohnen"),
    ("Generalsanierung der Probeschule", "hochbau", "Generalsanierung"),
    ("Neubau einer Kita am Probeplatz", "hochbau", "Neubau"),
    ("Baubeschluss für die Sporthalle am Probeweg", "hochbau", "Baubeschluss"),
    ("Abriss der Probesiedlung", "hochbau", "Abriss"),
    ("Sachstand zum Bau der Probeschule", "hochbau", "Bau"),
    ("Baulicher Zustand des Probehauses für Frauen (Frauenhaus)", "hochbau", "Baulicher Zustand"),
    ("Statusbericht zur Schulbaumaßnahmenliste", "hochbau", "Schulbaumaßnahmenliste"),
    ("Integriertes Stadtentwicklungskonzept Probestadt-Mitte", "stadtentwicklung", "Stadtentwicklungskonzept"),
    ("Städtebaulicher Wettbewerb für das Probeareal", "stadtentwicklung", "Städtebaulicher"),
    ("Ergebnis des Qualifizierungsverfahrens Probequartier", "stadtentwicklung", "Qualifizierungsverfahrens"),
    ("Denkmalschutz für das Probehaus", "stadtentwicklung", "Denkmalschutz"),
    ("Unterstützung der AG Bodendenkmal Probewäldchen", "stadtentwicklung", "Bodendenkmal"),
    ("Bauantrag für ein Bürogebäude am Probeweg", "weitere", "Bauantrag"),
    ("Anfrage zum Baugebiet Probefeld", "weitere", "Baugebiet"),
    ("Kölner Baustandards", "weitere", "Baustandards"),
])
def test_treffer_mit_ganzem_wort(titel, strang, wort):
    """Grund mit dem ganzen Wort; bei Bauarbeiten an Gebäuden zusätzlich das Gebäude (test_hochbau_nennt_beide_woerter)."""
    hit = zu(titel)
    assert hit and hit[0] == strang and (hit[1] == f"Titel: „{wort}“" or strang == "hochbau" and hit[1].startswith(
        f"Titel: „{wort}“ und „")), hit


def test_hochbau_nennt_beide_woerter():
    assert zu("Erweiterungsbau für das Probegymnasium") == ("hochbau", "Titel: „Erweiterungsbau“ und „Probegymnasium“")


@pytest.mark.parametrize("titel", [
    "Wohnungslosigkeit in Probestadt", "Bewohnerparken im Probeviertel", "Wohnraumnahe Parkmöglichkeiten am Probeweg",
    "Quartiersgarage für das Wohngebiet Probefeld",
    "Beantwortung einer Anfrage aus der Sitzung des Ausschusses für Bauen und Wohnen",
    "Erweiterung der Öffnungszeiten der Probebibliothek", "Erweiterung des Schulhofes der Probeschule",
    "Errichtung des Bildungsgangs Probetechnik am Berufskolleg", "Errichtung eines Zebrastreifens im Bezirkszentrum",
    "Planungsbeschluss für den Ausbau der Haltestelle am Probe-Rathaus",
    "Generalinstandsetzung der Probestraße", "Sanierung der Probebrücke", "Neubau des Probetunnels",
    "Schutz des Naturdenkmals Probeeiche", "Masterplan Stadtgrün im Probebezirk",
    "Zustellkästen im öffentlichen Raum", "Kritische Überprüfung der Erbbaurechtspraxis",
    "Gedenktafel und Denkmal für die Opfer des Probeunglücks",
    "Errichtung einer Querungshilfe im Zusammenhang mit dem Bauvorhaben Probehof",
    "Kosten der Umbaukosten für die Anmietung Probeweg", "Sachstandsbericht",
])
def test_fehltreffer_ohne_zuordnung(titel):
    """Gegenproben ohne Tor: Wörter anderer Themen, der Name des Ausschusses, Straßenbau (Verkehr), Naturdenkmäler,
    Erweiterung ohne Gebäude, Denkmäler für Personen oder Ereignisse."""
    assert zu(titel) is None, zu(titel)


@pytest.mark.parametrize("titel", ["Generalinstandsetzung der Probestraße", "Sanierung der Probebrücke",
                                   "Baubeschluss für den Umbau der Probestraße"])
def test_strassenbau_bleibt_verkehr(titel):
    """Abgrenzung (Entscheidung 27.11.2026): Straßenbau steht auf der Verkehrsseite, nicht hier, auch mit Beratung im
    Bauausschuss."""
    lauf_v = dossier.lauf(verkehr.THEMA, gremien_daten(), TERMS)
    assert dossier.zuordnen(verkehr.THEMA, vorlage("1/2026", titel), lauf_v)[0] == "strassen"
    assert zu(titel) is None and zu(titel, [bau()]) is None


def test_reihenfolge_bauleitplanung_vor_wohnen():
    assert zu("Bebauungsplan für ein Wohnquartier am Probeweg")[0] == "bauleitplanung"
    assert zu("Neubau eines Wohngebäudes im geförderten Wohnungsbau")[0] == "wohnen"


def test_koelner_strassennamen_allein_ohne_strang():
    """Ein Kölner Straßenname allein (Straßenverzeichnis data/geo/strassen_koeln.json) trifft keine Wortregel."""
    namen = json.loads(config.STRASSEN.read_text(encoding="utf-8"))["streets"]
    assert len(namen) > 5000
    treffer = {n for n in namen for r in T.regeln if r.titel and not r.gremium_tor and r.titel.search(n)
               and (not r.bedingung or r.bedingung.search(n))}
    assert not treffer, sorted(treffer)


# --- Beschreibung, Freigabe -----------------------------------------------------------------------------------------------

def test_freigabe_mit_pruefung():
    assert T in themenseiten.ALLE and themenseiten.JE_SCHLUESSEL["bauen"] is T
    # Freigabe am 27.11.2026 nach dem Prüfbogen im Gespräch (Prüfvermerk wie entschieden)
    if not config.themen_pruefung():
        assert "bauen" in config.THEMENSEITEN_FREIGEGEBEN and T in themenseiten.freigegeben()
        assert T not in themenseiten.entwuerfe()
    assert themenseiten.geprueft(T) and T.pruefung_datum == "2026-11-27"
    assert T.pruefung_text == (
        "Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von Hand "
        "bestätigt: 15 passend, 1 teilweise; in der Gegenprobe fehlte keine von 4), danach wurden die Regeln "
        "geändert.")


def test_beschreibung():
    straenge = [k for k, _, _ in T.straenge]
    assert straenge == ["bauleitplanung", "wohnen", "hochbau", "stadtentwicklung", "weitere"]
    assert T.titel == "Bauen und Stadtentwicklung" and T.pfad == "thema/bauen-und-stadtentwicklung/"
    assert [k for k, _ in dossier.bahnen(T)] == ["bv", dossier.TOR, "fach", "rat"]
    assert dict(dossier.bahnen(T))[dossier.TOR] == "Fach­ausschüsse"
    assert T.punkt_gremien == (verkehr.RAT, verkehr.HAUPT, bauen.BAU, bauen.STEA)
    assert T.einklappen_ab == 15 and T.nach_bezirk == {"weitere"} and T.folgevorlagen
    assert sum(T.stichprobe_je_strang.values()) + T.stichprobe_folge + T.stichprobe_ohne == 20
    assert T.stichprobe_folge == 2 and T.stichprobe_ohne == 4
    assert T.kandidat.search("Wohnen am Probeweg") and not T.kandidat.search("Radweg am Probeplatz")
    for text in [T.lead, T.seo_text, T.hinweis, T.methode, *T.nicht_gezeigt, *(r for _, _, r in T.straenge)]:
        assert not re.search(r"(?i)bald|demnächst|in Kürze|folgt|geplant ist", text), text


def test_karten_links_nur_auf_vorhandene_ebenen():
    """Kartenlinks nur auf Ebenen, die pipeline/ebenen.py lädt (nicht gesperrt) oder Punkte aus den Kontextdaten; kein
    Link auf ?thema=."""
    for art, schluessel, text in T.karten_links:
        assert art in ("ebene", "gremium") and "thema=" not in text
        if art == "ebene":
            assert (schluessel in ebenen.QUELLEN and not ebenen.QUELLEN[schluessel].get("gesperrt")) or \
                schluessel in kontext.PUNKTE, schluessel
