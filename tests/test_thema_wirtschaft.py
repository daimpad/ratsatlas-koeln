"""Themenseite „Wirtschaft und Finanzen“ (pipeline/themenseiten/wirtschaft.py, nach den Entscheidungen vom
27.11.2026, freigegeben): Treffer und Gegenproben je Regel, Gremium-Tor nur über den Ausschuss für Wirtschaft und Digitalisierung
(§ 23), nie über den Finanzausschuss (§ 11), Grenze von drei Ausschüssen, Haushalt und Wirtschaftspläne als eigener
Strang, Ausschluss und Personalien, Kölner Straßennamen, Daten und Seite. Nur erfundene Titel; Gremien aus
tests/test_thema_kultur.py (gremien_koeln)."""
import json

import pytest

from pipeline import config, dossier, themenseiten
from pipeline.themenseiten import wirtschaft
from test_thema_kultur import BV1, RAT, TERMS, ausschuss, gremien_koeln, viele, zu
from test_themenseiten_koeln import station, vorlage

T = wirtschaft.THEMA
WIRT, FINANZ, HAUPT = ausschuss(23), ausschuss(11), ausschuss(7)


def z(name, *st):
    return zu(T, name, st or [station(*BV1, "2026-04-01")])


@pytest.mark.parametrize("titel, strang, wort", [
    ("Haushaltssatzung der Stadt für die Haushaltsjahre 2027/2028", "haushalt", "Haushaltssatzung"),
    ("Beratung des Haushaltsplan-Entwurfs im Stadtbezirk Probestadt", "haushalt", "Haushaltsplan-Entwurfs"),
    ("Überplanmäßige Aufwendungen im Teilplan Probestadt", "haushalt", "Überplanmäßige"),
    ("Jahresabschluss der Probebetriebe", "haushalt", "Jahresabschluss"),
    ("Wirtschaftsplan der Probebühnen", "haushalt", "Wirtschaftsplan"),
    ("Festsetzung der bezirksorientierten Haushaltsmittel", "haushalt",
     "Festsetzung der bezirksorientierten Haushaltsmittel"),
    ("Stellenplan 2027/2028", "haushalt", "Stellenplan"),
    ("Hebesätze der Grundsteuer", "abgaben", "Hebesätze"),
    ("Änderung der Hundesteuersatzung", "abgaben", "Hundesteuersatzung"),
    ("Satzung über die Abfallgebühren", "abgaben", "Abfallgebühren"),
    ("Neue Entgeltordnung der Probeschule", "abgaben", "Entgeltordnung"),
    ("Entwicklung der Gewerbesteuer", "abgaben", "Gewerbesteuer"),
    ("Beteiligungsbericht 2026", "unternehmen", "Beteiligungsbericht"),
    ("Stadtwerke: Verwendung des Jahresüberschusses", "unternehmen", "Stadtwerke"),
    ("Probebäder GmbH: Änderung des Gesellschaftsvertrages", "unternehmen", "Gesellschaftsvertrages"),
    ("Eigenbetriebsähnliche Einrichtung Probepark: Quartalsbericht", "unternehmen", "Eigenbetriebsähnliche"),
    ("Breitbandausbau in Probestadt", "digital", "Breitbandausbau"),
    ("Bericht zur IT-Sicherheit in der Verwaltung", "digital", "IT-Sicherheit"),
    ("Einsatz von KI bei der Prüfung von Bauanträgen", "digital", "KI"),
    ("Prozesskosten im IT-Bereich", "digital", "IT-Bereich"),
    ("Förderprogramm Unterstützung Handel", "wirtschaft", "Handel"),
    ("Wochenmarkt in Probestadt", "wirtschaft", "Wochenmarkt"),
    ("Entwicklung von Handwerkerhöfen im Gewerbegebiet Probestadt", "wirtschaft", "Handwerkerhöfen"),
    ("Regeln für die Außengastronomie", "wirtschaft", "Außengastronomie"),
    ("Branchenprofil Einzelhandel: Beschäftigungsentwicklung", "wirtschaft", "Branchenprofil"),
    ("Fachdialog Wirtschaft und Stadtentwicklung", "weitere", "Wirtschaft"),
    ("Finanzsituation der Probevereine", "weitere", "Finanzsituation"),
])
def test_treffer_je_regel(titel, strang, wort):
    assert z(titel) == (strang, f"Titel: „{wort}“")


@pytest.mark.parametrize("titel", [
    "Erweiterungsbau der Probeschule im Haushaltsjahr 2026", "Bereitstellung von Haushaltsmitteln für eine Toilette",
    "Wasserhaushalt im Probewald", "Wohnungslose Haushalte in Probestadt", "Steuerung der Probeplanung",
    "Annahme von Geldspenden Sparkasse für die Probeschule", "Sparkassenbus in Probestadt",
    "Zuschuss an die Probe gGmbH für ein Fest", "Digitale Spiele pädagogisch beurteilt",
    "Verwahrung digitaler Geräte", "Bevölkerungsvorausberechnung von IT.NRW", "Zufahrt zum Probehotel",
    "Leerstand des Hauses Probestraße 3 beenden", "Tauben am Großmarkt", "Verbot des Bettelns in Außengastronomien",
    "Vergabe bezirksorientierter Mittel an das Handwerkerinnenhaus", "Wirtschaftlichkeit der Altkleidersammlung",
    "Wirtschaftsweg am Probefeld", "Neumarkt: Toilette für alle",
])
def test_gegenproben_ohne_zuordnung(titel):
    """Fallen der Wortlisten am Datenpaket vom 26.11.2026 (nachgebildet mit erfundenen Titeln): kein Strang."""
    assert z(titel) is None


def test_rechtsform_nur_mit_bezug():
    """GmbH, AG oder KG nur zusammen mit einem Wort zur Gesellschaft."""
    assert z("Probe GmbH: Liquidation") == ("unternehmen", "Titel: „GmbH“ und „Liquidation“")
    assert z("Gründung der Probe AG") == ("unternehmen", "Titel: „AG“ und „Gründung“")
    assert z("Zuschuss an die Probe GmbH") is None


def test_name_des_ausschusses_ist_kein_wort():
    """„aus der Sitzung des Ausschusses für Wirtschaft und Digitalisierung“ ist kein Wort eines Strangs; mit Beratung im
    Ausschuss bleibt das Gremium-Tor."""
    titel = "Beantwortung einer Anfrage aus der Sitzung des Ausschusses für Wirtschaft und Digitalisierung"
    assert z(titel) is None
    assert z(titel, station(*WIRT, "2026-04-01")) == (
        "weitere", "Beratung im Ausschuss für Wirtschaft und Digitalisierung")
    assert z("Digitalisierung der Probeverwaltung") == ("digital", "Titel: „Digitalisierung“")


def test_tor_nur_wirtschaftsausschuss():
    """Gremium-Tor nur über § 23; der Finanzausschuss (§ 11) öffnet keines, auch nicht zusammen mit Rat oder
    Hauptausschuss. Haushalt und Wirtschaftspläne kommen über Wörter im Titel, auch nur im Finanzausschuss."""
    lauf = dossier.lauf(T, gremien_koeln(), TERMS)
    assert lauf.tore == (WIRT,) and dossier.tor_auswahl(T) == (wirtschaft.WIRTSCHAFTSAUSSCHUSS,)
    assert z("Sachstandsbericht der Verwaltung", station(*WIRT, "2026-04-01")) == (
        "weitere", "Beratung im Ausschuss für Wirtschaft und Digitalisierung")
    for st in (station(*FINANZ, "2026-04-01"), station(*HAUPT, "2026-04-01"), station(*RAT, "2026-04-01"),
               station(*ausschuss(16), "2026-04-01"), station(*ausschuss(18), "2026-04-01")):
        assert z("Sachstandsbericht der Verwaltung", st) is None
        assert z("Doppelhaushalt 2027/2028", st) == ("haushalt", "Titel: „Doppelhaushalt“")
    assert z("Wirtschaftsplan 2027 der Probebetriebe", station(*WIRT, "2026-04-01")) == (
        "haushalt", "Beratung im Ausschuss für Wirtschaft und Digitalisierung; Titel: „Wirtschaftsplan“")


def test_tor_hoechstens_drei_ausschuesse():
    """Vier verschiedene beratende Ausschüsse: kein Tor; Wörter im Titel gelten weiter."""
    assert z("Sachstandsbericht der Verwaltung", *viele(3, WIRT))[0] == "weitere"
    assert z("Sachstandsbericht der Verwaltung", *viele(4, WIRT)) is None
    assert z("Glasfaser für Probestadt", *viele(5, WIRT)) == (
        "digital", "Beratung im Ausschuss für Wirtschaft und Digitalisierung; Titel: „Glasfaser“")


@pytest.mark.parametrize("titel", ["Ladebordsteine am Probeplatz", "Probebericht zum Baustellenmanagement",
                                   "Probebilanz zum Adventsverkehr in Probestadt", "Parken im Probeviertel",
                                   "Ladeinfrastruktur für Probestadt", "Ladesäulen im Probeviertel",
                                   "Lieferverkehr in der Fußgängerzone", "Laden von Elektrofahrzeugen im Probeviertel"])
def test_verkehrswoerter_sperren_das_tor(titel):
    """Prüfbogen vom 27.11.2026, Entscheidung A: Wörter zum Verkehr sperren das Tor von § 23 (Ladebordsteine,
    Baustellen, Verkehr in jeder Zusammensetzung, Parken, Ladesäulen und die Wörter der Seite Verkehr und Mobilität)."""
    assert wirtschaft.TOR_AUSSCHLUSS.search(titel)
    assert z(titel, station(*WIRT, "2026-04-01")) is None


def test_verkehrswoerter_mit_wort_zur_wirtschaft_und_gegenproben():
    """Mit einem Wort zur Wirtschaft bleibt die Vorlage über die Wortregeln hier; Zahlungsverkehr und ein Laden (Geschäft)
    sind keine Verkehrswörter; eine Folgevorlage erbt nichts, wenn die Wurzel nur über das gesperrte Tor käme."""
    wirt = station(*WIRT, "2026-04-01")
    assert z("Baustellen und Einzelhandel in der Probestraße", wirt) == (
        "wirtschaft", "Beratung im Ausschuss für Wirtschaft und Digitalisierung; Titel: „Einzelhandel“")
    assert z("Parkgebühren im Probeviertel", wirt)[0] == "abgaben"
    for titel in ("Zahlungsverkehr der Probekasse", "Neuer Laden im Probeviertel"):
        assert z(titel, wirt) == ("weitere", "Beratung im Ausschuss für Wirtschaft und Digitalisierung")
    wurzel = vorlage("30/2026", "Probebilanz zum Adventsverkehr in Probestadt", stationen=[wirt], sub=["31/2026"])
    kind = vorlage("31/2026", "Ergänzung zur Vorlage", stationen=[wirt], sup=["30/2026"])
    papiere = {p["source_object"]: p for p in (wurzel, kind)}
    lauf = dossier.lauf(T, gremien_koeln(), TERMS)
    folge, _ = dossier.verfahren(T, papiere, lauf)
    assert dossier.zuordnen(T, wurzel, lauf, folge) is None
    assert dossier.zuordnen(T, kind, lauf, folge) == ("weitere", "Beratung im Ausschuss für Wirtschaft und Digitalisierung")


@pytest.mark.parametrize("titel", [
    "Probebäder GmbH: Entsendung in den Aufsichtsrat", "Probewerke AG: Vorschläge für die Wahl in den Aufsichtsrat",
    "Probe GmbH: Bestellung einer Arbeitnehmervertreterin in den Aufsichtsrat",
    "Bestellung einer Schriftführung des Ausschusses für Wirtschaft und Digitalisierung",
    "Umbesetzung im Aufsichtsrat der Probemesse GmbH", "Berufung in das Preisgericht für Cybersicherheit",
    "Mitgliederwechsel im Probeausschuss: Haushalt",
])
def test_ausschluss_und_personalien_vor_allen_regeln(titel):
    assert z(titel, station(*WIRT, "2026-04-01")) is None


def test_koelner_strassennamen_allein_ohne_strang():
    """Kein Kölner Straßenname allein trifft eine Wortregel (etwa „An der Sparkasse“, „Im Gewerbegebiet Pesch“)."""
    namen = json.loads(config.STRASSEN.read_text(encoding="utf-8"))["streets"]
    treffer = {n for n in namen for r in T.regeln if r.titel and r.titel.search(n)
               and (not r.bedingung or r.bedingung.search(n))}
    assert treffer == set()


def test_freigabe_und_beschreibung():
    # Freigabe am 27.11.2026 nach dem Prüfbogen im Gespräch (Prüfvermerk wie entschieden)
    if not config.themen_pruefung():
        assert "wirtschaft" in config.THEMENSEITEN_FREIGEGEBEN and T in themenseiten.freigegeben()
        assert T not in themenseiten.entwuerfe()
    assert themenseiten.geprueft(T) and T.pruefung_datum == "2026-11-27"
    assert T.pruefung_text == (
        "Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von Hand "
        "bestätigt: 12 passend, 3 teilweise, 1 unpassend; in der Gegenprobe fehlte keine von 4), danach wurden die "
        "Regeln ergänzt.")
    assert [a for a, _, _ in T.karten_links] == ["gremium"]
    assert sum(T.stichprobe_je_strang.values()) + T.stichprobe_folge + T.stichprobe_ohne == 20
    # Punkte nie über den Finanzausschuss; seine Sitzungen stehen in „Nächste Sitzungen“
    assert wirtschaft.FINANZ not in T.punkt_gremien and wirtschaft.FINANZ in T.sitzungs_gremien


def test_daten_und_seite():
    """Daten: ein Fachausschuss („Wer berät mit“ ein Eintrag), Punkte nur mit Beratung in Rat, Hauptausschuss oder
    Wirtschaftsausschuss (nicht nur Finanzausschuss), Sitzungen mit dem Finanzausschuss."""
    ps = [vorlage("1/2026", "Haushaltssatzung 2027/2028", stationen=[station(*FINANZ, "2026-03-01", "empfohlen"),
                                                                    station(*RAT, "2026-04-02", "beschlossen")]),
          vorlage("2/2026", "Satzung über die Abfallgebühren", stationen=[station(*FINANZ, "2026-03-01", "beschlossen")]),
          vorlage("3/2026", "Sachstand Probepark", art="Mitteilung", stationen=[station(*WIRT, "2026-05-01")]),
          vorlage("4/2026", "Sachstand Probepark", stationen=[station(*FINANZ, "2026-05-01")])]
    cache = {p["source_object"]: p for p in ps}
    d = dossier.daten(T, cache, {k: "ortsteil:probestadt" for k in cache}, gremien_koeln(), {"note": "abgeleitet"}, TERMS)
    je = {s["key"]: [r["reference"] for r in s["vorlagen"]] for s in d["straenge"]}
    assert je == {"haushalt": ["1/2026"], "abgaben": ["2/2026"], "weitere": ["3/2026"]}
    assert [p["reference"] for p in d["punkte"]] == ["1/2026"]
    assert isinstance(d["wer_beraet_mit"], dict) and d["wer_beraet_mit"]["key"] == "p23"
    assert {m["key"] for m in d["sitzungen"]} == {"rat", "p7", "p11", "p23", "bv1", "bv2"}
    assert dict(dossier.bahnen(T))[dossier.TOR] == "Wirtschafts\u00adausschuss"
    html = dossier.body(T, d, "../../")
    assert "Haushalt, Wirtschaftspläne und Jahresabschlüsse (1)" in html and "Finanzausschuss" in html
