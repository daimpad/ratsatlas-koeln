"""Themenseite „Kinder, Jugend und Familie“ (Entscheidungen 27.11.2026, freigegeben): Zuordnung über den
Jugendhilfeausschuss (§ 13), Wörter im Titel und Folgevorlagen; Abgrenzung Kita (hier) gegenüber Schule und Offenem
Ganztag (Bildung); Ausschluss von Personalien und Verkehr; Kölner Straßennamen ohne Treffer. Alle Titel, Drucksachen
und Gremien sind erfunden."""
import json
import re

import pytest

from pipeline import config, dossier, ebenen, kontext, themenseiten
from pipeline.themenseiten import bildung, kinder

T = kinder.THEMA
O = "https://example.invalid/oparl/organizations/"
TOR = ("jha-1a2b", "Jugendhilfeausschuss")
ASW = ("asw-1a2b", "Ausschuss Schule und Weiterbildung")
BV = ("bv1", "Bezirksvertretung 1 (Innenstadt)")


def gremien_daten(weitere=0):
    g = [{"key": "rat", "name": "Rat", "gruppe": "rat"},
         {"key": "ha", "name": "Hauptausschuss", "gruppe": "ausschuss", "paragraf": 7},
         {"key": "fa", "name": "Finanzausschuss", "gruppe": "ausschuss", "paragraf": 11},
         {"key": TOR[0], "name": TOR[1], "gruppe": "ausschuss", "paragraf": 13},
         {"key": "lie", "name": "Liegenschaftsausschuss", "gruppe": "ausschuss", "paragraf": 16},
         {"key": "rpa", "name": "Rechnungsprüfungsausschuss", "gruppe": "ausschuss", "paragraf": 18},
         {"key": ASW[0], "name": ASW[1], "gruppe": "ausschuss", "paragraf": 19},
         {"key": BV[0], "name": BV[1], "gruppe": "bezirksvertretung", "stadtbezirk": "Innenstadt"}]
    g += [{"key": f"aus{i}", "name": f"[Testdaten] Ausschuss {i}", "gruppe": "ausschuss", "paragraf": 30 + i}
          for i in range(1, weitere + 1)]
    for e in g:
        e["source_object"] = O + e["key"]
    return {"meta": {"datenstand": "2026-11-21"}, "gremien": g}


TERMS = [{"start": "2025-11-01", "end": None}]
LAUF = dossier.lauf(T, gremien_daten(3), TERMS)


def station(key, name, tag="2026-04-01", **zusatz):
    return {"gremium_key": key, "gremium": name, "start_date": f"{tag}T16:00:00+01:00", "cancelled": 0, "result": None,
            **zusatz}


def vorlage(name, stationen=(station(*BV),), tag="2026-03-02"):
    return {"reference": "1/2026", "name": f"[Testdaten] {name}", "date": tag, "paper_type": "Beschlussvorlage",
            "process": list(stationen), "superordinated": [], "subordinated": [],
            "source_object": "https://example.invalid/oparl/papers/1"}


def zu(name, stationen=(station(*BV),), t=T, lauf=LAUF, **k):
    return dossier.zuordnen(t, vorlage(name, stationen, **k), lauf)


def test_tor_ueber_paragraf_13_zur_laufzeit():
    assert LAUF.tore == (TOR,) and dossier.tor_auswahl(T) == (kinder.JHA,)
    assert dossier.bahnen(T)[1] == (dossier.TOR, "Jugendhilfe­ausschuss")


@pytest.mark.parametrize("titel, strang, grund", [
    ("Ausbau der Kindertagesbetreuung in Probestadt", "kita", "Titel: „Kindertagesbetreuung“"),
    ("Schließung der Kita Probeweg", "kita", "Titel: „Kita“"),
    ("Sanierung der KiTa Probeweg", "kita", "Titel: „KiTa“"),
    ("plusKITA-Einrichtungen: Mitteilung", "kita", "Titel: „plusKITA-Einrichtungen“"),
    ("Satzung über die Kindertagespflege", "kita", "Titel: „Kindertagespflege“"),
    ("Neue Familienzentren im Kindergartenjahr", "kita", "Titel: „Familienzentren“"),
    ("Elternbeitragssatzung", "kita", "Titel: „Elternbeitragssatzung“"),
    ("Umgestaltung des Spielplatzes Probepark", "spielen", "Titel: „Spielplatzes“"),
    ("Ballfangzaun am Bolzplatz Probeweg", "spielen", "Titel: „Bolzplatz“"),
    ("Beleuchtung im Skaterpark Probestadt", "spielen", "Titel: „Skaterpark“"),
    ("Kriseninterventionskonzepte in Jugendzentren", "jugend", "Titel: „Jugendzentren“"),
    ("Einrichtung einer Jugendvertretung in der Bezirksvertretung", "jugend", "Titel: „Jugendvertretung“"),
    ("Personal in der Bezirksjugendpflege", "jugend", "Titel: „Bezirksjugendpflege“"),
    ("Fachbeirat Mädchenarbeit", "jugend", "Titel: „Mädchenarbeit“"),
    ("Netzwerk Kinderschutz", "schutz", "Titel: „Kinderschutz“"),
    ("Mehrbedarf bei den Hilfen zur Erziehung", "schutz", "Titel: „Hilfen zur Erziehung“"),
    ("Personal im Allgemeinen Sozialen Dienst", "schutz", "Titel: „Allgemeinen Sozialen Dienst“"),
    ("Prävention von Kinderarmutsfolgen", "schutz", "Titel: „Kinderarmutsfolgen“"),
    ("Anerkennung als Träger der freien Jugendhilfe", "weitere", "Titel: „Jugendhilfe“"),
    ("Partizipation von Kindern und Jugendlichen", "weitere", "Titel: „Kindern“"),
    ("Kinderfreundliche Kommune Probestadt", "weitere", "Titel: „Kinderfreundliche“"),
])
def test_straenge_treffer(titel, strang, grund):
    assert zu(titel) == (strang, grund)


@pytest.mark.parametrize("titel", [
    "Spielzeit der Bühnen",                       # kein Spielplatz
    "Satzung über Geldspielgeräte",
    "Olympische und Paralympische Spiele",
    "Neubau von 19 Einfamilienhäusern",
    "Potentiale von Menschen mit internationaler Familiengeschichte",
    "Familie-Probe-Stiftung: Wirtschaftsplan",     # Name einer Stiftung
    "Pflege der Grünflächen im Probepark",
    "Abholzeiten in der OGS",                      # Offener Ganztag: Bildung, hier nur über den Jugendhilfeausschuss
    "Fortschreibung der Schulentwicklungsplanung",
    "Anfrage aus der Sitzung des Jugendhilfeausschusses",   # Name des Ausschusses ist kein Wort
])
def test_gegenproben_ohne_zuordnung(titel):
    assert zu(titel) is None


def test_abgrenzung_kita_schule_ganztag():
    """Kita hier, Schule und OGS in Bildung; eine Vorlage zu beiden steht in beiden Themen, je in einem Strang; OGS steht
    hier nur über den Jugendhilfeausschuss."""
    tb = bildung.THEMA
    lb = dossier.lauf(tb, gremien_daten(), TERMS)
    beide = "Schließzeiten von Kindertagesstätten und Offenen Ganztagsschulen"
    assert zu(beide)[0] == "kita" and zu(beide, t=tb, lauf=lb)[0] == "ganztag"
    assert zu("Neubau einer Schule und Kindertagesstätte")[0] == "kita"
    assert zu("Neubau einer Schule und Kindertagesstätte", t=tb, lauf=lb)[0] == "schulbau"
    assert zu("Kita-Neubau an der Probestraße", t=tb, lauf=lb) is None
    assert zu("Umsetzung des OGS-Rechtsanspruchs") is None
    assert zu("Umsetzung des OGS-Rechtsanspruchs", [station(*TOR)]) == ("weitere", "Beratung im Jugendhilfeausschuss")
    assert zu("Umsetzung des OGS-Rechtsanspruchs", [station(*ASW)], t=tb, lauf=lb)[0] == "ganztag"


@pytest.mark.parametrize("titel", [
    "Tempo 30 vor der Kita Probeweg", "Verkehrssicherheit vor der KiTa Probeweg", "Einrichtung einer Spielstraße",
    "Besetzung des Jugendhilfeausschusses", "Mitgliederwechsel im Jugendhilfeausschuss",
    "Bestellung der Schriftführung für den Jugendhilfeausschuss", "Aufzeichnungen der Sitzungen des Ausschusses",
    "Digitaler Zugriff auf die Sitzungsunterlagen", "Jugendzentren gGmbH: Entsendung in den Aufsichtsrat",
    "Neubesetzung des Fachbeirates für Mädchenarbeit",
])
def test_ausschluss_vor_allen_regeln(titel):
    assert zu(titel, [station(*TOR)]) is None


def test_gremium_tor_mit_ausschuss_und_grenze():
    assert zu("Sachstandsbericht der Verwaltung", [station(*TOR)]) == ("weitere", "Beratung im Jugendhilfeausschuss")
    vier = [station(*TOR), station(*ASW), station("aus1", "A1"), station("aus2", "A2")]
    assert zu("Sachstandsbericht der Verwaltung", vier) is None
    assert zu("Sachstandsbericht der Verwaltung", vier[:3])[0] == "weitere"
    assert zu("Statusbericht zum Ausbau der Kitas", vier) == (
        "kita", "Beratung im Jugendhilfeausschuss; Titel: „Kitas“")
    assert zu("Sachstandsbericht", [station(*TOR, hinweis="abgesagt")]) is None


@pytest.mark.parametrize("titel", ["Haushaltsplanentwurf 2027", "Flächennutzungsplan: Änderung",
                                   "Bericht zur Situation Geflüchteter", "Kriminalitätsbericht 2025",
                                   "Bestandsaufnahme zur Istanbul-Konvention", "Fonds Kubik: Juryentscheid"])
def test_tor_ausschluss(titel):
    assert zu(titel, [station(*TOR)]) is None


@pytest.mark.parametrize("key, name", [("rat", "Rat"), ("ha", "Hauptausschuss"), ("fa", "Finanzausschuss"),
                                       ("lie", "Liegenschaftsausschuss"), ("rpa", "Rechnungsprüfungsausschuss"),
                                       ASW, BV])
def test_andere_gremien_oeffnen_kein_tor(key, name):
    assert zu("Sachstandsbericht der Verwaltung", [station(key, name)]) is None


def test_koelner_strassennamen_allein_ohne_strang():
    """Am Kindergarten, Kindergartengässchen, Platz der Kinderrechte, Weltjugendtagsweg und andere Kölner Straßennamen
    treffen kein Wort; der Ausschluss trifft nur „Schulstraße“ (bildung.VERKEHR_VORRANG)."""
    namen = json.loads(config.STRASSEN.read_text(encoding="utf-8"))["streets"]
    treffer = {n for n in namen for r in T.regeln if r.titel and not r.gremium_tor and r.titel.search(n)
               and (not r.bedingung or r.bedingung.search(n))}
    assert treffer == set(), sorted(treffer)
    assert {n for n in namen if T.ausschluss.search(n)} <= {"Schulstraße"}


def test_freigabe_und_beschreibung():
    assert T in themenseiten.ALLE
    # Freigabe am 27.11.2026 nach dem Prüfbogen im Gespräch (Prüfvermerk wie entschieden)
    if not config.themen_pruefung():
        assert "kinder" in config.THEMENSEITEN_FREIGEGEBEN and T in themenseiten.freigegeben()
        assert T not in themenseiten.entwuerfe()
    assert themenseiten.geprueft(T) and T.pruefung_datum == "2026-11-27"
    assert T.pruefung_text == (
        "Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von Hand "
        "bestätigt: 14 passend, 1 teilweise, 1 nicht beurteilbar; in der Gegenprobe fehlte keine von 4); die Regeln "
        "blieben unverändert.")
    assert T.tor_hoechstens == 3 and T.einklappen_ab == 15 and T.nach_bezirk == {"weitere"}
    assert [r.strang for r in T.regeln if r.gremium_tor] == ["weitere"]
    da = set(ebenen.QUELLEN) | set(kontext.PUNKTE)
    assert all(k in da for art, k, _ in T.karten_links if art == "ebene") and ("ebene", "kitas", "Kitas") in T.karten_links
    assert not any("thema=" in str(x) for x in T.karten_links)
    n = sum(T.stichprobe_je_strang.values()) + T.stichprobe_folge + T.stichprobe_ohne
    assert 18 <= n <= 22 and len(T.straenge) - 1 in range(4, 7)
    texte = [T.lead, T.seo_text, T.hinweis, T.methode, *T.nicht_gezeigt, *(r for _, _, r in T.straenge)]
    assert not any(re.search(r"(?i)bonn|demnächst|bald|in kürze", x) for x in texte)
    assert any("einzelne Kinder" in x for x in T.nicht_gezeigt)
