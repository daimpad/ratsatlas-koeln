"""Themenseite „Beteiligung, Integration und Internationales“ (pipeline/themenseiten/beteiligung.py, nach den
Entscheidungen vom 27.11.2026, freigegeben): Strang „Anregungen und Beschwerden“ für Eingaben nach § 24 GO NRW (Titel ohne
Hausnummer, nie ein Punkt, im Prüfbogen ohne Titel), Treffer und Gegenproben je Regel, Gremium-Tor über § 10 und § 12
mit der Grenze von drei Ausschüssen, kein Tor über den Integrationsrat und § 8, Ausschluss und Personalien, Kölner
Straßennamen, Daten und Seite. Nur erfundene Titel; Gremien aus tests/test_thema_kultur.py (gremien_koeln)."""
import json

import pytest

from pipeline import config, dossier, geocode, themenseiten
from pipeline.themenseiten import beteiligung
from test_thema_kultur import BV1, BV2, RAT, TERMS, UEBRIGE, ausschuss, gremien_koeln, viele, zu
from test_themenseiten_koeln import station, vorlage

T = beteiligung.THEMA
BAB, GLEICH = ausschuss(10), ausschuss(12)
INTEG = ("integ", UEBRIGE["integ"])


def z(name, *st, **k):
    return zu(T, name, st or [station(*BV1, "2026-04-01")], **k)


# --- Anregungen und Beschwerden ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("titel, wort", [
    ("Bürgereingabe nach § 24 GO NRW - Sitzbänke an der Probestraße", "Bürgereingabe"),
    ("Mitteilung zur Eingabe nach § 24 GO NRW: Probepark", "Eingabe"),
    ("Anregung nach § 24 GO NRW: Tempo 30 in der Probestraße", "§ 24"),
    ("Anregung gemäß §24 GO NRW: Probeplatz", "§24"),
    ("Beschwerde über die Beleuchtung im Probepark", "Beschwerde"),
    ("Petition zum Erhalt der Probewiese", "Petition"),
])
def test_eingaben_im_strang_anregungen(titel, wort):
    """Eingaben nach § 24 GO NRW stehen im Strang „Anregungen und Beschwerden“, auch wenn nur eine Bezirksvertretung oder
    nur der Ausschuss nach § 10 berät und auch wenn der Titel ein Wort eines anderen Strangs nennt."""
    assert z(titel) == ("anregungen", f"Titel: „{wort}“")
    assert z(titel, station(*BAB, "2026-04-01")) == (
        "anregungen", f"Beratung im Ausschuss für Bürgerbeteiligung, Anregungen und Beschwerden; Titel: „{wort}“")
    assert geocode.eingabe("Mitteilung BV", titel)


@pytest.mark.parametrize("titel", [
    "Anregung der Bezirksvertretung Probestadt an den Rat: Tempo 30", "Anregung des Ausschusses für Probefragen",
    "Beschluss über Anregungen und Stellungnahmen zum Bebauungsplan Probefeld",
    "Ausgang einer Kommunalverfassungsbeschwerde", "Aufgaben des Ausschusses für Bürgerbeteiligung, Anregungen und "
    "Beschwerden", "Einwohneranfrage zum Probepark",
])
def test_keine_eingabe_nach_paragraf_24(titel):
    """Anregungen von Bezirksvertretungen oder Ausschüssen an den Rat, Anregungen zu Bebauungsplänen,
    Verfassungsbeschwerden, der Name des Ausschusses und Einwohnerfragen sind keine Eingabe im Sinne des Strangs."""
    hit = z(titel)
    assert hit is None or hit[0] != "anregungen"


def test_eingabe_nie_ein_punkt_und_ohne_titel_im_pruefbogen(tmp_path):
    """Datenschutz: Eingaben sind nie ein Punkt im Bild (dossier.punkt_art), auch als Beschlussvorlage; im Prüfbogen
    stehen sie ohne Titel. Auf der Seite steht der Titel wie im Export (Titelmaske ohne Hausnummer)."""
    titel = "[Testdaten] Bürgereingabe nach § 24 GO NRW - Sitzbänke an der Probestraße"
    assert not dossier.punkt_art("Beschlussvorlage Ausschuss", titel)
    ps = [vorlage(f"{i}/2026", "Bürgereingabe nach § 24 GO NRW - Sitzbänke an der Probestraße", art=art,
                  stationen=[station(*BAB, "2026-04-01", "beschlossen"), station(*RAT, "2026-05-01", "beschlossen")])
          for i, art in enumerate(("Beschlussvorlage Ausschuss", "Mitteilung Ausschuss", "Beschlussvorlage Rat"), 1)]
    cache = {p["source_object"]: p for p in ps}
    d = dossier.daten(T, cache, {k: "ortsteil:probestadt" for k in cache}, gremien_koeln(), {"note": "abgeleitet"}, TERMS)
    assert [s["key"] for s in d["straenge"]] == ["anregungen"] and d["punkte"] == []
    assert all(r["bezirk"] == "ohne Ortsbezug" for r in d["straenge"][0]["vorlagen"])
    bogen = dossier.stichprobe(T, cache, gremien_koeln(), tmp_path / "pb", TERMS)
    assert len(bogen) == 3 and all(z[3] == "" for z in bogen)


# --- übrige Stränge -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("titel, strang, wort", [
    ("Bürgerbeteiligungsportal nutzerfreundlicher gestalten", "beteiligung", "Bürgerbeteiligungsportal"),
    ("Frühzeitige Öffentlichkeitsbeteiligung zum Bebauungsplan Probefeld", "beteiligung", "Öffentlichkeitsbeteiligung"),
    ("Einwohneranfrage zum Probepark", "beteiligung", "Einwohneranfrage"),
    ("Ratsbürgerentscheid zur Probebewerbung", "beteiligung", "Ratsbürgerentscheid"),
    ("Evaluation des ersten Bürgerrats", "beteiligung", "Bürgerrats"),
    ("Beteiligung junger Menschen in der Bezirksvertretung", "beteiligung", "Beteiligung junger Menschen"),
    ("Entwicklung der Ehrenamtskarte", "beteiligung", "Ehrenamtskarte"),
    ("Förderprogramm Gleichstellung von Frauen und Männern", "gleichstellung", "Gleichstellung"),
    ("Baulicher Zustand des zweiten Frauenhauses", "gleichstellung", "Frauenhauses"),
    ("Umsetzung der Istanbul Konvention", "gleichstellung", "Istanbul Konvention"),
    ("LSBTI-Förderprogramm 2026", "gleichstellung", "LSBTI-Förderprogramm"),
    ("Drittes Diskriminierungsmonitoring", "gleichstellung", "Diskriminierungsmonitoring"),
    ("Gemeinsam gegen Antisemitismus", "gleichstellung", "Antisemitismus"),
    ("Kürzung der Mittel für Integrationskurse", "integration", "Integrationskurse"),
    ("Anfrage des Integrationsrates zur Mehrsprachigkeit", "integration", "Integrationsrates"),
    ("Projekt zur Integration von neuzugewanderten Familien", "integration", "Integration von neuzugewanderten"),
    ("Neunter Sachstandsbericht zur Unterbringung von Geflüchteten", "integration", "Geflüchteten"),
    ("Bearbeitungszeit im Ausländeramt", "integration", "Ausländeramt"),
    ("Förderung Interkultureller Zentren", "integration", "Interkultureller"),
    ("Gremien des Amts für Integration und Vielfalt und seines Integrationszentrums", "integration", "Integrationszentrums"),
    ("Neue Städtepartnerschaften der Stadt", "international", "Städtepartnerschaften"),
    ("Tätigkeitsbericht des Büros für Europa und Internationales", "international", "Europa"),
    ("Jugendaustausch mit der Partnerstadt", "international", "Jugendaustausch"),
])
def test_treffer_je_regel(titel, strang, wort):
    assert z(titel) == (strang, f"Titel: „{wort}“")


@pytest.mark.parametrize("titel", [
    "Integration einer ergänzenden Nutzung im Vorhaben Probestraße", "Integration des Probemuseums in das Probezentrum",
    "Integration von Kindertagespflegepersonen in das System Probe", "Schulbegleitung und Integrationshilfe",
    "KinderWillkommen-Besuche bei Neugeborenen", "Schutz der Biodiversität am Probebach",
    "Bewilligung durch das Ministerium für Kinder, Jugend, Familie, Gleichstellung, Flucht und Integration", "Fluchtwege der Probeschule",
    "Sanierung der Europaschule", "Europaweite Ausschreibung der Probehallen", "Strukturförderung der Internationalen "
    "Probeszene", "Ehrenamtliche Bekämpfung der Probehornisse", "Kreisverkehr am Europaring",
])
def test_gegenproben_ohne_zuordnung(titel):
    """Fallen der Wortlisten am Datenpaket vom 26.11.2026 (nachgebildet mit erfundenen Titeln): kein Strang."""
    assert z(titel) is None


# --- Gremium-Tor ---------------------------------------------------------------------------------------------------------

def test_tor_mit_paragraf_10_und_12():
    lauf = dossier.lauf(T, gremien_koeln(), TERMS)
    assert lauf.tore == (BAB, GLEICH)
    assert z("Sachstandsbericht der Verwaltung", station(*BAB, "2026-04-01")) == (
        "weitere", "Beratung im Ausschuss für Bürgerbeteiligung, Anregungen und Beschwerden")
    assert z("Kampagne gegen Probegewalt", station(*GLEICH, "2026-04-01")) == (
        "weitere", "Beratung im Ausschuss für die Gleichstellung von Frauen und Männern")


@pytest.mark.parametrize("gremium", [INTEG, ausschuss(8), RAT, ausschuss(7), ausschuss(11), ausschuss(16),
                                     ausschuss(18), BV2])
def test_integrationsrat_und_internationales_kein_tor(gremium):
    """Integrationsrat (Gruppe „uebrige“), der Ausschuss mit Internationales (§ 8), Rat, Haupt-, Finanz-, Liegenschafts-
    und Rechnungsprüfungsausschuss und Bezirksvertretungen öffnen kein Tor; Wörter im Titel gelten."""
    assert z("Sachstandsbericht der Verwaltung", station(*gremium, "2026-04-01")) is None
    assert z("Bericht zur Situation Geflüchteter", station(*gremium, "2026-04-01")) == (
        "integration", "Titel: „Geflüchteter“")
    assert z("Sachstand Städtepartnerschaft", station(*gremium, "2026-04-01"))[0] == "international"


def test_tor_hoechstens_drei_ausschuesse():
    assert z("Sachstandsbericht der Verwaltung", *viele(3, BAB))[0] == "weitere"
    assert z("Sachstandsbericht der Verwaltung", *viele(4, GLEICH)) is None
    assert z("Gender Budgeting", *viele(5, GLEICH)) == (
        "gleichstellung", "Beratung im Ausschuss für die Gleichstellung von Frauen und Männern; Titel: „Gender“")


@pytest.mark.parametrize("titel", [
    "Wahl der Seniorenvertretung 2026", "Bestellung einer sachkundigen Einwohnerin für den Gleichstellungsausschuss",
    "Neubesetzung der Stadtarbeitsgemeinschaft Probepolitik", "Besetzung der Probekommission", "Aufzeichnungen der Sitzungen",
    "Live-Streaming von Sitzungen des Probeausschusses",
    "Benennung von zwei Mitgliedern für die Jury Migrantische Organisationen",
    "Bürgereingabe nach § 24 GO NRW - Benennung einer Straße nach einer Person", "Einrichtung der Arbeitskreise und "
    "Festlegung der Vorsitzenden", "Runder Tisch für Probefragen - Entsendung eines Mitglieds",
])
def test_ausschluss_und_personalien_vor_allen_regeln(titel):
    """Personalien, Wahlen, Benennungen (auch auf Anregung aus der Einwohnerschaft) vor allen Regeln."""
    assert z(titel, station(*BAB, "2026-04-01"), station(*GLEICH, "2026-04-02")) is None


def test_koelner_strassennamen_allein_ohne_strang():
    namen = json.loads(config.STRASSEN.read_text(encoding="utf-8"))["streets"]
    treffer = {n for n in namen for r in T.regeln if r.titel and r.titel.search(n)
               and (not r.bedingung or r.bedingung.search(n))}
    assert treffer == set()


def test_freigabe_und_beschreibung():
    # Freigabe am 27.11.2026 nach dem Prüfbogen im Gespräch (Prüfvermerk wie entschieden)
    if not config.themen_pruefung():
        assert "beteiligung" in config.THEMENSEITEN_FREIGEGEBEN and T in themenseiten.freigegeben()
        assert T not in themenseiten.entwuerfe()
    assert themenseiten.geprueft(T) and T.pruefung_datum == "2026-11-27"
    assert T.pruefung_text == (
        "Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von Hand "
        "bestätigt: 9 passend, 1 teilweise, 6 ohne angezeigten Titel nicht beurteilbar; in der Gegenprobe fehlte "
        "keine von 3 beurteilbaren); die Regeln blieben unverändert.")
    assert [a for a, _, _ in T.karten_links] == ["gremium"]
    assert sum(T.stichprobe_je_strang.values()) + T.stichprobe_folge + T.stichprobe_ohne == 20
    nicht = " ".join(T.nicht_gezeigt)
    assert "keine Namen" in nicht and "ohne Hausnummer" in nicht and "nicht als Punkt" in nicht
    assert dict(dossier.bahnen(T))[dossier.TOR] == "Fach\u00adausschüsse"


def test_daten_und_seite():
    ps = [vorlage("1/2026", "Bürgereingabe nach § 24 GO NRW - Probepark", art="Beschlussvorlage Ausschuss",
                  stationen=[station(*BAB, "2026-03-01", "abgelehnt")], locations=[{"stadtbezirk": "Innenstadt"}]),
          vorlage("2/2026", "Förderprogramm Gleichstellung 2026", stationen=[station(*GLEICH, "2026-03-01", "beschlossen")]),
          vorlage("3/2026", "Sachstandsbericht", art="Mitteilung", stationen=[station(*BAB, "2026-05-01")]),
          vorlage("4/2026", "Sachstand der Unterbringung Geflüchteter", art="Mitteilung",
                  stationen=[station(*INTEG, "2026-05-01")])]
    cache = {p["source_object"]: p for p in ps}
    d = dossier.daten(T, cache, {k: "ortsteil:probestadt" for k in cache}, gremien_koeln(), {"note": "abgeleitet"}, TERMS)
    je = {s["key"]: [(r["reference"], r.get("bezirk")) for r in s["vorlagen"]] for s in d["straenge"]}
    assert je == {"anregungen": [("1/2026", "Innenstadt")], "gleichstellung": [("2/2026", None)],
                  "integration": [("4/2026", None)], "weitere": [("3/2026", "ohne Ortsbezug")]}
    assert [p["reference"] for p in d["punkte"]] == ["2/2026"] and d["punkte"][0]["bahn"] == dossier.TOR
    assert [a["key"] for a in dossier.wer_liste(d)] == ["p10", "p12"]
    assert {m["key"] for m in d["sitzungen"]} == {"rat", "p7", "p10", "p12", "bv1", "bv2"}
    html = dossier.body(T, d, "../../")
    assert "Anregungen und Beschwerden (1)" in html and "Innenstadt (1)" in html and "Personen hinter Eingaben" in html
