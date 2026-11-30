"""Themenseite „Soziales, Wohnen und Gesundheit“ (Entscheidungen 27.11.2026, freigegeben): Zuordnung über den Ausschuss
Soziales, Gesundheit, Seniorinnen und Senioren (§ 20), Wörter im Titel und Folgevorlagen; Wohnen nur über Wörter (der
Ausschuss für Bauen und Wohnen, § 9, öffnet kein Tor); Namen von Ausschüssen im Titel sind keine Wörter; Ausschluss von
Personalien und Verkehr; Kölner Straßennamen ohne Treffer. Alle Titel, Drucksachen und Gremien sind erfunden."""
import json
import re

import pytest

from pipeline import config, dossier, ebenen, kontext, themenseiten
from pipeline.themenseiten import soziales

T = soziales.THEMA
O = "https://example.invalid/oparl/organizations/"
TOR = ("asgs-1a2b", "Ausschuss Soziales, Gesundheit, Seniorinnen und Senioren")
BAU = ("bau", "Ausschuss für Bauen und Wohnen")
BV = ("bv1", "Bezirksvertretung 1 (Innenstadt)")


def gremien_daten(weitere=0):
    g = [{"key": "rat", "name": "Rat", "gruppe": "rat"},
         {"key": "ha", "name": "Hauptausschuss", "gruppe": "ausschuss", "paragraf": 7},
         {"key": BAU[0], "name": BAU[1], "gruppe": "ausschuss", "paragraf": 9},
         {"key": "fa", "name": "Finanzausschuss", "gruppe": "ausschuss", "paragraf": 11},
         {"key": "lie", "name": "Liegenschaftsausschuss", "gruppe": "ausschuss", "paragraf": 16},
         {"key": "rpa", "name": "Rechnungsprüfungsausschuss", "gruppe": "ausschuss", "paragraf": 18},
         {"key": TOR[0], "name": TOR[1], "gruppe": "ausschuss", "paragraf": 20},
         {"key": BV[0], "name": BV[1], "gruppe": "bezirksvertretung", "stadtbezirk": "Innenstadt"}]
    g += [{"key": f"aus{i}", "name": f"[Testdaten] Ausschuss {i}", "gruppe": "ausschuss", "paragraf": 30 + i}
          for i in range(1, weitere + 1)]
    for e in g:
        e["source_object"] = O + e["key"]
    return {"meta": {"datenstand": "2026-11-21"}, "gremien": g}


LAUF = dossier.lauf(T, gremien_daten(3), [{"start": "2025-11-01", "end": None}])
NUR = "Beratung im Ausschuss Soziales, Gesundheit, Seniorinnen und Senioren"


def station(key, name, tag="2026-04-01", **zusatz):
    return {"gremium_key": key, "gremium": name, "start_date": f"{tag}T16:00:00+01:00", "cancelled": 0, "result": None,
            **zusatz}


def zu(name, stationen=(station(*BV),), tag="2026-03-02"):
    p = {"reference": "1/2026", "name": f"[Testdaten] {name}", "date": tag, "paper_type": "Beschlussvorlage",
         "process": list(stationen), "superordinated": [], "subordinated": [],
         "source_object": "https://example.invalid/oparl/papers/1"}
    return dossier.zuordnen(T, p, LAUF)


def test_tor_ueber_paragraf_20_zur_laufzeit():
    assert LAUF.tore == (TOR,) and dossier.tor_auswahl(T) == (soziales.SOZIALAUSSCHUSS,)


@pytest.mark.parametrize("titel, strang, grund", [
    ("Neue Belegungsvereinbarung für geförderte Wohnungen", "wohnen", "Titel: „Belegungsvereinbarung“"),
    ("Mietpreisüberhöhung bekämpfen", "wohnen", "Titel: „Mietpreisüberhöhung“"),
    ("Neubau im öffentlich geförderten Wohnungsbau, Probeweg", "wohnen", "Titel: „geförderten Wohnungsbau“"),
    ("Jahresbericht zur Zweckentfremdung", "wohnen", "Titel: „Zweckentfremdung“"),
    ("Förderung des genossenschaftlichen Wohnbaus", "wohnen", "Titel: „genossenschaftlichen Wohnbaus“"),
    ("Wohnen in Probestadt: Geschäftsbericht", "wohnen", "Titel: „Wohnen“"),
    ("Notschlafplätze in Probestadt", "unterbringung", "Titel: „Notschlafplätze“"),
    ("Winterhilfe für obdachlose Menschen", "unterbringung", "Titel: „Winterhilfe“"),
    ("Sachstandsbericht zur Unterbringung und Betreuung von Geflüchteten", "unterbringung", "Titel: „Unterbringung“"),
    ("Neue städtische Unterkunft in Probestadt", "unterbringung", "Titel: „Unterkunft“"),
    ("Erweiterung des Suchthilfekonzeptes", "gesundheit", "Titel: „Suchthilfekonzeptes“"),
    ("Öffnungszeiten im Drogenkonsumraum", "gesundheit", "Titel: „Drogenkonsumraum“"),
    ("Zukunft der Kliniken der Stadt", "gesundheit", "Titel: „Kliniken“"),
    ("Tätigkeitsbericht der Heimaufsicht", "gesundheit", "Titel: „Heimaufsicht“"),
    ("Pflegeplätze in Probestadt", "gesundheit", "Titel: „Pflegeplätze“"),
    ("Konzept für die SeniorenNetzwerke", "senioren", "Titel: „SeniorenNetzwerke“"),
    ("Kultursensible Senior*innenberatung", "senioren", "Titel: „Senior“"),
    ("Teilhabe von Menschen mit Behinderung", "senioren", "Titel: „mit Behinderung“"),
    ("Bericht der Behindertenbeauftragten", "senioren", "Titel: „Behindertenbeauftragten“"),
    ("Bericht des Jobcenter Probestadt", "armut", "Titel: „Jobcenter“"),
    ("Kosten der Unterkunft 2026", "armut", "Titel: „Kosten der Unterkunft“"),
    ("Sachstandsbericht zum Köln-Pass", "armut", "Titel: „Köln-Pass“"),
    ("Förderung von Selbsthilfegruppen", "weitere", "Titel: „Selbsthilfegruppen“"),
    ("Zielvereinbarungen der Bürgerzentren", "weitere", "Titel: „Bürgerzentren“"),
])
def test_straenge_treffer(titel, strang, grund):
    assert zu(titel) == (strang, grund)


@pytest.mark.parametrize("titel", [
    "Anmietung eines Bürogebäudes",                 # Anmietung durch die Stadt
    "Mindestbeförderungsentgelte für Mietwagen",
    "Wohnungsbau-Turbo: Einschätzung zum Vorhaben Probeweg",   # Bauleitplanung, Bauen und Stadtentwicklung
    "Einwohneranfrage zur Probestraße",
    "Vorschlag zur Unterbringung der Feuerwache",   # Unterbringung nur von Menschen
    "Pflegemaßnahmen im Naturschutzgebiet",          # keine Pflege von Menschen
    "Pflege der Grünflächen im Probepark",
    "Erkenntnisse zu Drogendepots im Probewald",
    "Behinderung energetischer Sanierungen durch eine Satzung",
    "Notfallversorgung mit Menstruationsprodukten in Verwaltungsgebäuden",
    "Förderschule emotionale und soziale Entwicklung: Sanierung",
    "Nationalsozialismus in Straßennamen",
    "Beantwortung einer Anfrage aus dem Ausschuss Soziales, Gesundheit, Seniorinnen und Senioren",
    "Anfrage aus dem Ausschuss für Bauen und Wohnen",
])
def test_gegenproben_ohne_zuordnung(titel):
    assert zu(titel) is None


def test_reihenfolge_unterbringung_armut_wohnen():
    """Erste passende Regel: Unterbringung vor Armut und Grundsicherung vor Wohnen."""
    assert zu("Bürgergeld für wohnungslose Menschen")[0] == "unterbringung"
    assert zu("Kosten der Unterkunft: angemessener Wohnraum")[0] == "armut"
    assert zu("Geflüchtete auf dem Wohnungsmarkt")[0] == "unterbringung"


@pytest.mark.parametrize("titel", [
    "Optimiertes Parken für Pflegedienste", "Barrierefreie Querung der Probestraße", "Tempo 30 auf der Probestraße",
    "Haltestelle am Seniorenzentrum", "Wahl der Seniorenvertretung", "Benennung von Mitgliedern der Gesundheitskonferenz",
    "Kliniken der Stadt: Entsendung in den Aufsichtsrat", "Vertretung der Stadt Köln im Vorstand der Probestiftung",
    "Bestellung der Schriftführung des Ausschusses", "Rederecht für soziale Träger",
])
def test_ausschluss_vor_allen_regeln(titel):
    assert zu(titel, [station(*TOR)]) is None


def test_gremium_tor_mit_ausschuss_und_grenze():
    assert zu("Sachstandsbericht der Verwaltung", [station(*TOR)]) == ("weitere", NUR)
    vier = [station(*TOR), station("ha", "Hauptausschuss"), station("aus1", "A1"), station("aus2", "A2")]
    assert zu("Sachstandsbericht der Verwaltung", vier) is None
    assert zu("Sachstandsbericht der Verwaltung", vier[:3]) == ("weitere", NUR)
    assert zu("Bericht des Jobcenter Probestadt", vier) == ("armut", f"{NUR}; Titel: „Jobcenter“")
    assert zu("Sachstandsbericht", [station(*TOR, cancelled=1)]) is None


@pytest.mark.parametrize("titel", ["Haushaltsplanentwurf 2027", "Bebauungsplan Probeweg", "Bearbeitungszeit im Ausländeramt",
                                   "Drittes Diskriminierungsmonitoring", "Bevölkerungsbewegungen 2025",
                                   "Jahresbericht der Feuerwehr", "Anpassung der Rettungsdienstsatzung"])
def test_tor_ausschluss(titel):
    assert zu(titel, [station(*TOR)]) is None


@pytest.mark.parametrize("key, name", [("rat", "Rat"), ("ha", "Hauptausschuss"), ("fa", "Finanzausschuss"),
                                       ("lie", "Liegenschaftsausschuss"), ("rpa", "Rechnungsprüfungsausschuss"),
                                       BAU, BV])
def test_andere_gremien_oeffnen_kein_tor(key, name):
    """Auch der Ausschuss für Bauen und Wohnen (§ 9) öffnet kein Tor: Wohnen nur über Wörter im Titel."""
    assert zu("Sachstandsbericht der Verwaltung", [station(key, name)]) is None
    assert zu("Neue Wohnraumschutzsatzung", [station(key, name)]) == ("wohnen", "Titel: „Wohnraumschutzsatzung“")


def test_koelner_strassennamen_allein_ohne_strang():
    """Seniorenweg und andere Kölner Straßennamen treffen kein Wort; der Ausschluss trifft nur „Schulstraße“."""
    namen = json.loads(config.STRASSEN.read_text(encoding="utf-8"))["streets"]
    treffer = {n for n in namen for r in T.regeln if r.titel and not r.gremium_tor and r.titel.search(n)
               and (not r.bedingung or r.bedingung.search(n))}
    assert treffer == set(), sorted(treffer)
    assert {n for n in namen if T.ausschluss.search(n)} <= {"Schulstraße"}


def test_freigabe_und_beschreibung():
    assert T in themenseiten.ALLE
    # Freigabe am 27.11.2026 nach dem Prüfbogen im Gespräch (Prüfvermerk wie entschieden)
    if not config.themen_pruefung():
        assert "soziales" in config.THEMENSEITEN_FREIGEGEBEN and T in themenseiten.freigegeben()
        assert T not in themenseiten.entwuerfe()
    assert themenseiten.geprueft(T) and T.pruefung_datum == "2026-11-27"
    assert T.pruefung_text == (
        "Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von Hand "
        "bestätigt: 15 passend, 1 nicht beurteilbar; in der Gegenprobe fehlte keine von 3 beurteilbaren); die Regeln "
        "blieben unverändert.")
    assert T.tor_hoechstens == 3 and T.einklappen_ab == 15 and T.nach_bezirk == {"weitere"}
    assert [r.strang for r in T.regeln if r.gremium_tor] == ["weitere"]
    da = set(ebenen.QUELLEN) | set(kontext.PUNKTE)
    assert all(k in da for art, k, _ in T.karten_links if art == "ebene")
    assert {k for art, k, _ in T.karten_links if art == "ebene"} >= {"sozialraeume", "lebenswerte_veedel"}
    assert not any("thema=" in str(x) for x in T.karten_links)
    n = sum(T.stichprobe_je_strang.values()) + T.stichprobe_folge + T.stichprobe_ohne
    assert 18 <= n <= 22 and len(T.straenge) - 1 in range(4, 7)
    texte = [T.lead, T.seo_text, T.hinweis, T.methode, *T.nicht_gezeigt, *(r for _, _, r in T.straenge)]
    assert not any(re.search(r"(?i)bonn|demnächst|bald|in kürze", x) for x in texte)
    assert any("Angaben über einzelne Menschen" in x for x in T.nicht_gezeigt)
