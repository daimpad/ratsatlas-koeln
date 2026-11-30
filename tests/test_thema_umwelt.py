"""Themenseite „Umwelt, Grün und Klima“ (pipeline/themenseiten/umwelt.py, Entscheidungen vom 27.11.2026):
Gremium-Tor über den Ausschuss Klima, Umwelt und Grün (§ 14, Kennung zur Laufzeit), höchstens drei Ausschüsse,
Ausschluss vor allen Regeln, Wortregeln mit Treffern und Gegenproben (Namen von Ausschuss, Fraktion und Ratsgruppe),
Kölner Straßennamen ohne Treffer, Gegenprobe mit „Park“ nur als Grünanlage, Freigabe mit Prüfvermerk. Alle Vorlagen,
Drucksachen, Gremien und Orte sind erfunden; keine Anfragen nach außen."""
import json
import re

import pytest

from pipeline import config, dossier, ebenen, kontext, themenseiten
from pipeline.themenseiten import umwelt, verkehr
from test_themenseiten_koeln import O, gremien_daten, station, vorlage

T = umwelt.THEMA
UMW = ("umw-14c", "[Testdaten] Ausschuss Klima, Umwelt und Grün")
BV = ("bv1", "Bezirksvertretung 1 (Innenstadt)")
TERMS = [{"start": "2025-11-01", "end": None}]


def gd(mit_umw=True, weitere_ausschuesse=0):
    """gremien.json wie in test_themenseiten_koeln, dazu der Ausschuss nach § 14 und der Liegenschaftsausschuss."""
    g = gremien_daten(weitere_ausschuesse=weitere_ausschuesse)
    if mit_umw:
        g["gremien"].append({"key": UMW[0], "name": UMW[1], "gruppe": "ausschuss", "paragraf": 14,
                             "source_object": O + "umw"})
    g["gremien"].append({"key": "lie", "name": "[Testdaten] Liegenschaftsausschuss", "gruppe": "ausschuss",
                         "paragraf": 16, "source_object": O + "lie"})
    return g


LAUF = dossier.lauf(T, gd(), TERMS)


def zu(name, stationen=(), lauf=LAUF, **k):
    return dossier.zuordnen(T, vorlage("1/2026", name, stationen=stationen, **k), lauf)


def umw(tag="2026-04-01", **k):
    return station(*UMW, tag, "beschlossen", **k)


# --- Gremium-Tor -------------------------------------------------------------------------------------------------------

def test_tor_ueber_kennung_zur_laufzeit():
    assert dossier.tor_auswahl(T) == (umwelt.UMWELT,) and LAUF.tore == (UMW,)
    assert zu("Sachstandsbericht", [umw()]) == ("weitere", f"Beratung im {UMW[1]}")
    anders = dossier.lauf(T, json.loads(json.dumps(gd()).replace(UMW[0], "umw-neu")), TERMS)
    assert zu("Sachstandsbericht", [station("umw-neu", UMW[1], "2026-04-01")], anders)[0] == "weitere"
    ohne = dossier.lauf(T, gd(mit_umw=False), TERMS)
    assert ohne.tore == () and zu("Sachstandsbericht", [umw()], ohne) is None
    assert dossier.tor_nicht_eindeutig(T, gd(mit_umw=False)) == 1


@pytest.mark.parametrize("st", [station("rat", "Rat", "2026-04-01"), station("ha", "Hauptausschuss", "2026-04-01"),
                                station("fa", "Finanzausschuss", "2026-04-01"), station(*BV, "2026-04-01"),
                                station("lie", "[Testdaten] Liegenschaftsausschuss", "2026-04-01"),
                                station("mob-1a2b3c4d", "Mobilitätsausschuss", "2026-04-01")])
def test_andere_gremien_oeffnen_kein_tor(st):
    assert zu("Sachstandsbericht", [st]) is None and zu("Neue Bänke im Park am Probeweg", [st]) is None


def test_abgesagte_sitzung_oeffnet_kein_tor():
    assert zu("Sachstandsbericht", [station(*UMW, "2026-04-01", cancelled=1)]) is None


def _ausschuesse(n):
    andere = [("ha", "Hauptausschuss"), ("fa", "Finanzausschuss")] + [(f"aus{i}", f"[Testdaten] Ausschuss {i}")
                                                                      for i in range(1, 5)]
    return [umw()] + [station(k, name, "2026-03-20") for k, name in andere[:n - 1]]


@pytest.mark.parametrize("titel", ["Sachstandsbericht", "Neue Bänke im Park am Probeweg"])
def test_tor_hoechstens_drei_ausschuesse(titel):
    lauf = dossier.lauf(T, gd(weitere_ausschuesse=4), TERMS)
    assert T.tor_hoechstens == 3 and T.tor_gremien == dossier.Auswahl(gruppe="ausschuss")
    assert zu(titel, _ausschuesse(3), lauf)[0] == "weitere"
    assert zu(titel, _ausschuesse(4), lauf) is None


def test_woerter_im_titel_auch_bei_vier_ausschuessen():
    lauf = dossier.lauf(T, gd(weitere_ausschuesse=4), TERMS)
    assert zu("Klimaschutz in Probestadt", _ausschuesse(5), lauf) == (
        "klimaschutz", f"Beratung im {UMW[1]}; Titel: „Klimaschutz“")


def test_mehrdeutig_nur_mit_tor():
    assert zu("Neue Bänke im Park am Probeweg", [umw()]) == ("weitere", f"Beratung im {UMW[1]}; Titel: „Park“")
    assert zu("Neue Bänke im Park am Probeweg") is None
    assert zu("Wasser für den Probebrunnen") is None


@pytest.mark.parametrize("titel", ["Haushaltsabweichung im Produktbereich Probe", "Wirtschaftsplan der Probe-AöR",
                                   "Jahresabschluss des Probebetriebes", "Geschäftsordnung des Probebeirates"])
def test_tor_ausschluss_haushalt(titel):
    assert zu(titel, [umw()]) is None


# --- Ausschluss ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("titel", ["Wahl der Mitglieder des Naturschutzbeirates", "Benennung der Parkanlage am Probeweg",
                                   "Entsendung der Vertreterinnen und Vertreter in die Jury des Umweltschutzpreises",
                                   "Bestellung eines Schriftführers des Ausschusses Klima, Umwelt und Grün",
                                   "Niederschrift der Sitzung des Probebeirates Klimaschutz",
                                   "Mitgliederwechsel im Probebeirat Naturschutz"])
def test_ausschluss_vor_allen_regeln(titel):
    assert T.ausschluss.search(f"[Testdaten] {titel}")
    assert zu(titel) is None and zu(titel, [umw()]) is None


def test_personalien_wie_verkehr():
    assert umwelt.PERSONALIEN.startswith(verkehr.PERSONALIEN)


# --- Wortregeln ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("titel, strang, wort", [
    ("Klimaschutz in Probestadt", "klimaschutz", "Klimaschutz"),
    ("Photovoltaik auf dem Dach der Probeschule", "klimaschutz", "Photovoltaik"),
    ("Kommunale Wärmeplanung für Probestadt", "klimaschutz", "Wärmeplanung"),
    ("Anfrage zum Fernkältenetz", "klimaschutz", "Fernkältenetz"),
    ("Energetische Sanierung des Probehauses", "klimaschutz", "Energetische"),
    ("Hitzeschutz im Probeviertel", "klimaanpassung", "Hitzeschutz"),
    ("Entsiegelung des Probeplatzes", "klimaanpassung", "Entsiegelung"),
    ("Hochwasserschutz am Probeufer", "klimaanpassung", "Hochwasserschutz"),
    ("Integriertes Klimaanpassungskonzept", "klimaanpassung", "Klimaanpassungskonzept"),
    ("Abwassergebührensatzung 2027", "klimaanpassung", "Abwassergebührensatzung"),
    ("Fällung von drei Bäumen am Probeweg", "gruen", "Fällung"),
    ("Zustand der Straßenbäume im Probeviertel", "gruen", "Straßenbäume"),
    ("Grünfläche am Probeweg erhalten", "gruen", "Grünfläche"),
    ("Kleingärten im Probeviertel erhalten", "gruen", "Kleingärten"),
    ("Bewirtschaftung des städtischen Waldes", "gruen", "Waldes"),
    ("Baumbestattungen auf dem Probefriedhof", "gruen", "Baumbestattungen"),
    ("Weiterplanung Grüngürtel Probestadt", "gruen", "Grüngürtel"),
    ("Ausweisung eines Naturschutzgebietes am Probebogen", "natur", "Naturschutzgebietes"),
    ("Betreute Taubenhäuser im Probeviertel", "natur", "Taubenhäuser"),
    ("Hundefreilauffläche im Probepark", "natur", "Hundefreilauffläche"),
    ("Futterstellen für Katzen am Probeweg", "natur", "Katzen"),
    ("Illegale Müllablagerungen am Probeweg", "abfall", "Müllablagerungen"),
    ("Lärmschutz an der Probestraße", "abfall", "Lärmschutz"),
    ("Luftqualität im Probeviertel", "abfall", "Luftqualität"),
    ("Masterplan Sauberkeit für Probestadt", "abfall", "Sauberkeit"),
    ("Umweltschutz im Probehafen", "weitere", "Umweltschutz"),
])
def test_treffer_mit_ganzem_wort(titel, strang, wort):
    assert zu(titel) == (strang, f"Titel: „{wort}“")


@pytest.mark.parametrize("titel", [
    "Beantwortung einer Anfrage aus der Sitzung des Ausschusses Klima, Umwelt und Grün",
    "Anfrage der Ratsgruppe GUT & KLIMA FREUNDE zum Probeplatz", "Antrag der Fraktion Bündnis 90/Die Grünen zum Probeplatz",
    "Sachstandsmitteilung zu den priorisierten Straßenbaumaßnahmen", "Parkplätze am Probepark",
    "Tennisanlage im Stadtwald", "Konzertsaal im Stadtgarten Probestadt", "Satzung zur Änderung der Hundesteuersatzung",
    "Schenkung einer Sammlung des 19. Jahrhunderts", "Regionalplan: Teilplan nichtenergetische Rohstoffe",
    "Probe Solar GmbH: Änderung des Gesellschaftsvertrags", "Konzert im Müllerhof Probestadt",
    "Vergabe bezirksorientierter Mittel an den Probeverein", "Erreichbarkeit des Standesamtes für Bestattungen",
    "Stadtentwässerungsbetriebe: Wirtschaftsplan", "Probe-Orchester am Florahof", "Verbraucherberatung im Quartier",
    "Nachhaltigkeit belohnen mit der Probe-App", "Sachstandsbericht",
])
def test_fehltreffer_ohne_zuordnung(titel):
    """Gegenproben ohne Tor: Namen von Ausschuss, Fraktion und Ratsgruppe, Parken und Straßenbau, Ortsangaben (Stadtwald,
    Stadtgarten), Hundesteuer, Wörter in längeren Wörtern (Jahrhundert, nichtenergetisch, Müller, bezirksorientiert)."""
    assert zu(titel) is None, zu(titel)


def test_koelner_strassennamen_allein_ohne_strang():
    """Ein Kölner Straßenname allein trifft keine Wortregel ohne Tor (etwa „Am Krausen Baum“, „Im Forst“, „Vorm Wald“,
    „Steinweg“, „Katzengasse“, „Franz-Hitze-Straße“)."""
    namen = json.loads(config.STRASSEN.read_text(encoding="utf-8"))["streets"]
    assert len(namen) > 5000
    treffer = {n for n in namen for r in T.regeln if r.titel and not r.gremium_tor and r.titel.search(n)
               and (not r.bedingung or r.bedingung.search(n))}
    assert not treffer, sorted(treffer)


# --- Beschreibung, Freigabe -----------------------------------------------------------------------------------------------

def test_freigabe_mit_pruefung():
    assert T in themenseiten.ALLE and themenseiten.JE_SCHLUESSEL["umwelt"] is T
    # Freigabe am 27.11.2026 nach dem Prüfbogen im Gespräch (Prüfvermerk wie entschieden)
    if not config.themen_pruefung():
        assert "umwelt" in config.THEMENSEITEN_FREIGEGEBEN and T in themenseiten.freigegeben()
        assert T not in themenseiten.entwuerfe()
    assert themenseiten.geprueft(T) and T.pruefung_datum == "2026-11-27"
    assert T.pruefung_text == (
        "Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von Hand "
        "bestätigt: 13 passend, 3 ohne angezeigten Titel nicht beurteilbar; in der Gegenprobe fehlte keine von 4), "
        "danach wurde die Gegenprobe geschärft.")


def test_beschreibung():
    assert [k for k, _, _ in T.straenge] == ["klimaschutz", "klimaanpassung", "gruen", "natur", "abfall", "weitere"]
    assert T.titel == "Umwelt, Grün und Klima" and T.pfad == "thema/umwelt-gruen-und-klima/"
    assert [k for k, _ in dossier.bahnen(T)] == ["bv", "umwelt", "fach", "rat"]
    gremien_je = {e["key"]: e for e in gd()["gremien"]}
    assert dossier.bahn(T, UMW[0], UMW[1], gremien_je) == "umwelt"
    assert dossier.bahn(T, "lie", "[Testdaten] Liegenschaftsausschuss", gremien_je) == "fach"
    assert T.punkt_gremien == (verkehr.RAT, verkehr.HAUPT, umwelt.UMWELT)
    assert sum(T.stichprobe_je_strang.values()) + T.stichprobe_folge + T.stichprobe_ohne == 20
    assert T.kandidat.search("Grünfläche am Probeweg") and not T.kandidat.search("Antrag der Grünen")
    for text in [T.lead, T.seo_text, T.hinweis, T.methode, *T.nicht_gezeigt, *(r for _, _, r in T.straenge)]:
        assert not re.search(r"(?i)bald|demnächst|in Kürze|folgt|geplant ist", text), text


@pytest.mark.parametrize("titel", ["Parken in der Probestraße", "Neuer Parkplatz am Probeweg", "Parkhaus Probestadt",
                                   "Parkraumkonzept Probeviertel", "Bewohnerparken in Probestadt",
                                   "Park and Ride am Probeweg", "Park & Ride Probestadt", "Parkgebühren im Probeviertel",
                                   "Gewerbepark Probestadt", "Sportpark am Probeweg", "Fahrradparken am Probeplatz"])
def test_gegenprobe_ohne_parken(titel):
    """Prüfbogen vom 27.11.2026: Das Muster der Gegenprobe (kandidat) trifft „Park“ nur als Grünanlage, nicht Parken,
    Parkplätze, Parkhäuser oder Park and Ride (vorher zog die Gegenprobe fast nur Verkehrsvorlagen)."""
    assert not T.kandidat.search(titel)


@pytest.mark.parametrize("titel", ["Pflege im Probepark", "Spielgeräte im Park am Probeweg", "Parks in Probestadt",
                                   "Neue Parkanlage am Probeweg", "Stadtpark Probestadt", "Rheinpark: Pflegekonzept"])
def test_gegenprobe_mit_gruenanlage(titel):
    assert T.kandidat.search(titel)


def test_karten_links_nur_auf_vorhandene_ebenen():
    for art, schluessel, text in T.karten_links:
        assert art in ("ebene", "gremium") and "thema=" not in text
        if art == "ebene":
            assert (schluessel in ebenen.QUELLEN and not ebenen.QUELLEN[schluessel].get("gesperrt")) or \
                schluessel in kontext.PUNKTE, schluessel
