"""Themenseite „Schule und Bildung“ (Entscheidungen 27.11.2026, freigegeben): Zuordnung über den Ausschuss Schule und
Weiterbildung (§ 19), Wörter im Titel und Folgevorlagen; Abgrenzung zu Kitas, Verkehr und Umwelt; Ausschluss von
Personalien; Kölner Straßennamen ohne Treffer. Alle Titel, Drucksachen und Gremien sind erfunden."""
import json
import re

import pytest

from pipeline import config, dossier, ebenen, kontext, themenseiten
from pipeline.themenseiten import bildung

T = bildung.THEMA
O = "https://example.invalid/oparl/organizations/"
TOR = ("asw-1a2b", "Ausschuss Schule und Weiterbildung")
BV = ("bv1", "Bezirksvertretung 1 (Innenstadt)")


def gremien_daten(weitere=0):
    """gremien.json mit erfundenen Gremien: Rat, Haupt- (§ 7), Bau- (§ 9), Finanz- (§ 11), Liegenschafts- (§ 16) und
    Rechnungsprüfungsausschuss (§ 18), Schulausschuss (§ 19), eine Bezirksvertretung und `weitere` Ausschüsse."""
    g = [{"key": "rat", "name": "Rat", "gruppe": "rat"},
         {"key": "ha", "name": "Hauptausschuss", "gruppe": "ausschuss", "paragraf": 7},
         {"key": "bau", "name": "Ausschuss für Bauen und Wohnen", "gruppe": "ausschuss", "paragraf": 9},
         {"key": "fa", "name": "Finanzausschuss", "gruppe": "ausschuss", "paragraf": 11},
         {"key": "lie", "name": "Liegenschaftsausschuss", "gruppe": "ausschuss", "paragraf": 16},
         {"key": "rpa", "name": "Rechnungsprüfungsausschuss", "gruppe": "ausschuss", "paragraf": 18},
         {"key": TOR[0], "name": TOR[1], "gruppe": "ausschuss", "paragraf": 19},
         {"key": BV[0], "name": BV[1], "gruppe": "bezirksvertretung", "stadtbezirk": "Innenstadt"}]
    g += [{"key": f"aus{i}", "name": f"[Testdaten] Ausschuss {i}", "gruppe": "ausschuss", "paragraf": 30 + i}
          for i in range(1, weitere + 1)]
    for e in g:
        e["source_object"] = O + e["key"]
    return {"meta": {"datenstand": "2026-11-21"}, "gremien": g}


LAUF = dossier.lauf(T, gremien_daten(3), [{"start": "2025-11-01", "end": None}])


def station(key, name, tag="2026-04-01", **zusatz):
    return {"gremium_key": key, "gremium": name, "start_date": f"{tag}T16:00:00+01:00", "cancelled": 0, "result": None,
            **zusatz}


def zu(name, stationen=(station(*BV),), tag="2026-03-02", art="Beschlussvorlage"):
    p = {"reference": "1/2026", "name": f"[Testdaten] {name}", "date": tag, "paper_type": art, "process": list(stationen),
         "superordinated": [], "subordinated": [], "source_object": "https://example.invalid/oparl/papers/1"}
    return dossier.zuordnen(T, p, LAUF)


def test_tor_ueber_paragraf_19_zur_laufzeit():
    assert LAUF.tore == (TOR,) and dossier.tor_auswahl(T) == (bildung.SCHULAUSSCHUSS,)
    assert dossier.lauf(T, {"meta": {"datenstand": "2026-11-21"}, "gremien": []}).tore == ()


@pytest.mark.parametrize("titel, strang, grund", [
    ("Neubau der Grundschule Probestraße", "schulbau", "Titel: „Neubau“ und „Grundschule“"),
    ("Sanierung der Fenster am Probe-Gymnasium", "schulbau", "Titel: „Sanierung“ und „Probe-Gymnasium“"),
    ("Erweiterungsbau für das Probegymnasium", "schulbau", "Titel: „Erweiterungsbau“ und „Probegymnasium“"),
    ("Kölner Schulbaugesellschaft: Sachstand", "schulbau", "Titel: „Schulbaugesellschaft“"),
    ("Entsiegelung von Schulhöfen in Probestadt", "schulbau", "Titel: „Schulhöfen“"),
    ("Fortschreibung der Schulentwicklungsplanung", "schulplaetze", "Titel: „Schulentwicklungsplanung“"),
    ("Zügigkeitserweiterung der GGS Probeweg", "schulplaetze", "Titel: „Zügigkeitserweiterung“"),
    ("Änderung der Probeschule von 3 auf 2 Züge", "schulplaetze", "Titel: „auf 2 Züge“"),
    ("Umwandlung der Probe-Hauptschule", "schulplaetze", "Titel: „Umwandlung“ und „Probe-Hauptschule“"),
    ("Errichtung eines Bildungsgangs am Probe-Berufskolleg", "schulplaetze", "Titel: „Bildungsgangs“"),
    ("Abholzeiten in der OGS", "ganztag", "Titel: „OGS“"),
    ("Ausbau des Offenen Ganztags in Probestadt", "ganztag", "Titel: „Offenen Ganztags“"),
    ("Schulsozialarbeit an Probeschulen", "schulalltag", "Titel: „Schulsozialarbeit“"),
    ("Digitale Endgeräte für Probeschulen", "schulalltag", "Titel: „Endgeräte“"),
    ("Inklusion an Kölner Schulen", "schulalltag", "Titel: „Inklusion“ und „Schulen“"),
    ("Herkunftssprachlicher Unterricht", "schulalltag", "Titel: „Herkunftssprachlicher“"),
    ("Kurse der Volkshochschule", "weiterbildung", "Titel: „Volkshochschule“"),
    ("Satzung der Musikschule", "weiterbildung", "Titel: „Musikschule“"),
    ("Annahme einer Schenkung für die Probe-Realschule", "weitere", "Titel: „Probe-Realschule“"),
    ("Trinkwasserspender an Schulen", "weitere", "Titel: „Schulen“"),
])
def test_straenge_treffer(titel, strang, grund):
    assert zu(titel) == (strang, grund)


@pytest.mark.parametrize("titel", [
    "Haushaltsrechtliche Unterrichtung des Rates",       # Unterrichtung ist kein Unterricht
    "Inklusion in der freien Kulturszene",              # Inklusion nur mit Schule
    "Aktionsplan Mehrsprachigkeit für Ämter",           # Mehrsprachigkeit nur mit Schule
    "Sanierung der Probebrücke",                       # Bauarbeit ohne Schule
    "Entgeltordnung der Desinfektorenschule",          # Fachschule anderer Bereiche
    "Sporthochschule: Betriebskosten",
    "Kita-Neubau an der Probestraße",                   # Kitas gehören zu Kinder, Jugend und Familie
    "Bildung eines Beirats für Probestadt",             # „Bildung“ im Sinn von gründen
    "Umweltbildungszentrum im Probewald",
    "Altschuldenentlastung des Landes",
    "Mittelbewirtschaftung im Bildungs- und Teilhabepaket",   # gehört zu Soziales
    "Kulturelle Bildung im Veedel",
])
def test_gegenproben_ohne_zuordnung(titel):
    assert zu(titel) is None


@pytest.mark.parametrize("titel", [
    "Schulstraße am Standort Probeweg",                # Verkehrsmaßnahme
    "Einrichtung von Schulstraßen",
    "Schulwegsicherung an der Grundschule Probeweg",
    "Zebrastreifen vor der Probeschule",
    "Tempo 30 vor der Gesamtschule",
    "Parkplätze am Probe-Berufskolleg",
    "Fahrradparken am Probe-Gymnasium",
    "Haltestelle an der Probeschule",
    "Baumbestand am Probe-Berufskolleg erhalten",       # Umwelt
    "Bestellung sachkundiger Einwohner in den Ausschuss Schule und Weiterbildung",   # Personalien
    "Wahl der Vertretungen der Schulen",
    "Namensgebung der Gemeinschaftsgrundschule Probeweg",
    "Gast- und Rederecht im Ausschuss Schule und Weiterbildung",
    "Umdruck Sitzungsunterlagen",
])
def test_ausschluss_vor_allen_regeln(titel):
    """Verkehr und Umwelt an Schulen, Personalien und Sitzungsorganisation: keine Zuordnung, auch nicht über das Tor."""
    assert zu(titel, [station(*TOR)]) is None


def test_ausschluss_nicht_fuer_temporaer_und_adresse():
    """„Temporär“ ist kein Tempo; „Schulstr. 18“ mit Hausnummer ist eine Adresse, keine Schulstraße."""
    assert zu("Temporäre Kapazitätseinschränkung der Probe-Gesamtschule")[0] == "schulplaetze"
    assert zu("Baubeschluss für das Gymnasium Probestadt, Schulstr. 18") == (
        "schulbau", "Titel: „Baubeschluss“ und „Gymnasium“")


def test_gremium_tor_mit_ausschuss_und_grenze():
    """Nur über das Gremium in „weitere“ mit Grund; nicht bei mehr als drei Ausschüssen, nicht bei abgesagter Sitzung;
    mit Wort eines Strangs bleibt die Zuordnung auch bei vielen Ausschüssen."""
    assert zu("Sachstandsbericht der Verwaltung", [station(*TOR)]) == (
        "weitere", "Beratung im Ausschuss Schule und Weiterbildung")
    vier = [station(*TOR), station("ha", "Hauptausschuss"), station("aus1", "A1"), station("aus2", "A2")]
    assert zu("Sachstandsbericht der Verwaltung", vier) is None
    assert zu("Sachstandsbericht der Verwaltung", vier[:3]) == ("weitere", "Beratung im Ausschuss Schule und Weiterbildung")
    assert zu("Neubau der Probeschule", vier)[0] == "schulbau"
    assert zu("Sachstandsbericht", [station(*TOR, cancelled=1)]) is None


@pytest.mark.parametrize("titel", ["Haushaltsplanentwurf 2027", "Bebauungsplan Probeweg", "Wirtschaftsplan 2027",
                                   "Bericht zur Situation Geflüchteter", "Bevölkerungsvorausberechnung",
                                   "LSBTI-Förderprogramm", "Kriminalitätsbericht", "Fonds Kubik Juryentscheid"])
def test_tor_ausschluss(titel):
    """Haushalt, Wirtschaftspläne, Bauleitplanung und Themen anderer Seiten nie nur über das Gremium."""
    assert zu(titel, [station(*TOR)]) is None


@pytest.mark.parametrize("key, name", [("rat", "Rat"), ("ha", "Hauptausschuss"), ("fa", "Finanzausschuss"),
                                       ("lie", "Liegenschaftsausschuss"), ("rpa", "Rechnungsprüfungsausschuss"),
                                       ("bau", "Ausschuss für Bauen und Wohnen"), BV])
def test_andere_gremien_oeffnen_kein_tor(key, name):
    assert zu("Sachstandsbericht der Verwaltung", [station(key, name)]) is None


def test_name_des_ausschusses_ist_kein_wort():
    """„Schule und Weiterbildung“ im Namen des Ausschusses trifft weder „Schule“ noch „Weiterbildung“."""
    assert zu("Anfrage aus der Sitzung des Ausschusses Schule und Weiterbildung") is None
    assert zu("Weiterbildung für Erwachsene")[0] == "weiterbildung"


def test_koelner_strassennamen_allein_ohne_strang():
    """Kölner Straßennamen (data/geo/strassen_koeln.json) wie Schulstraße, Gymnasiumstraße, „Hinter der Schule“ oder
    Lasker-Schüler-Straße treffen kein Wort; der Ausschluss trifft nur „Schulstraße“ (ohne Hausnummer gilt sie als
    Verkehrsmaßnahme), nicht „Rather Schulstraße“ und nicht die Straßen in Poll."""
    namen = json.loads(config.STRASSEN.read_text(encoding="utf-8"))["streets"]
    assert len(namen) > 5000
    treffer = {n for n in namen for r in T.regeln if r.titel and not r.gremium_tor and r.titel.search(n)
               and (not r.bedingung or r.bedingung.search(n))}
    assert treffer == set(), sorted(treffer)
    assert {n for n in namen if T.ausschluss.search(n)} <= {"Schulstraße"}


def test_freigabe_und_beschreibung():
    """Freigegeben und geprüft (27.11.2026); Strang „weitere“ mit Tor; Karten-Links nur auf vorhandene Ebenen; kein
    Link auf ?thema=; Prüfbogen rund 20 Zeilen."""
    assert T in themenseiten.ALLE
    # Freigabe am 27.11.2026 nach dem Prüfbogen im Gespräch (Prüfvermerk wie entschieden)
    if not config.themen_pruefung():
        assert "bildung" in config.THEMENSEITEN_FREIGEGEBEN and T in themenseiten.freigegeben()
        assert T not in themenseiten.entwuerfe()
    assert themenseiten.geprueft(T) and T.pruefung_datum == "2026-11-27"
    assert T.pruefung_text == (
        "Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von Hand "
        "bestätigt: 14 passend, 1 teilweise, 1 ohne angezeigten Titel nicht beurteilbar; in der Gegenprobe fehlte "
        "keine von 4); die Regeln blieben unverändert.")
    assert T.tor_hoechstens == 3 and T.einklappen_ab == 15 and T.nach_bezirk == {"weitere"}
    assert [r.strang for r in T.regeln if r.gremium_tor] == ["weitere"]
    da = set(ebenen.QUELLEN) | set(kontext.PUNKTE)
    assert all(k in da for art, k, _ in T.karten_links if art == "ebene")
    assert not any("thema=" in str(x) for x in T.karten_links)
    n = sum(T.stichprobe_je_strang.values()) + T.stichprobe_folge + T.stichprobe_ohne
    assert 18 <= n <= 22 and len(T.straenge) - 1 in range(4, 7)
    for text in [T.lead, T.seo_text, T.hinweis, T.methode, *T.nicht_gezeigt, *(r for _, _, r in T.straenge)]:
        assert not re.search(r"(?i)bonn|demnächst|bald|in kürze", text)
