"""Themenseite „Sicherheit und Ordnung“ (pipeline/themenseiten/sicherheit.py, Entscheidungen vom 27.11.2026): kein
Gremium-Tor (Thema.fachausschuss None), nur Wörter im Titel und Folgevorlagen; Ausschluss vor allen Regeln, Wortregeln
mit Treffern und Gegenproben (Sicherheit im Straßenverkehr bleibt Verkehr), Kölner Straßennamen ohne Treffer, Seite ohne
Abschnitt „Wer berät mit“, Freigabe mit Prüfvermerk. Alle Vorlagen, Drucksachen, Gremien und Orte sind erfunden; keine
Anfragen nach außen."""
import json
import re

import pytest

from pipeline import config, dossier, gebietsseiten, prozessbild, themenseiten
from pipeline.themenseiten import sicherheit, verkehr
from test_themenseiten_koeln import O, URL, gremien_daten, station, vorlage

T = sicherheit.THEMA
BV = ("bv1", "Bezirksvertretung 1 (Innenstadt)")
AVR = ("avr-8", "[Testdaten] Ausschuss Allgemeine Verwaltung und Rechtsfragen")
TERMS = [{"start": "2025-11-01", "end": None}]


def gd():
    g = gremien_daten()
    g["gremien"].append({"key": AVR[0], "name": AVR[1], "gruppe": "ausschuss", "paragraf": 8, "source_object": O + "avr"})
    return g


LAUF = dossier.lauf(T, gd(), TERMS)


def zu(name, stationen=(), lauf=LAUF, **k):
    return dossier.zuordnen(T, vorlage("1/2026", name, stationen=stationen, **k), lauf)


# --- kein Tor ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("st", [station(*AVR, "2026-04-01", "beschlossen"), station("rat", "Rat", "2026-04-01"),
                                station("ha", "Hauptausschuss", "2026-04-01"), station(*BV, "2026-04-01"),
                                station("mob-1a2b3c4d", "Mobilitätsausschuss", "2026-04-01")])
def test_kein_tor_nur_woerter_im_titel(st):
    """Ohne Fachausschuss (Entscheidung 27.11.2026) ist keine Beratung ein Beleg; Wörter im Titel gelten in jedem Gremium."""
    assert T.fachausschuss is None and dossier.tor_auswahl(T) == () and LAUF.tore == () and LAUF.tor is None
    assert T.tor_hoechstens is None and T.tor_gremien is None and T.tor_ausschluss is None
    assert not any(r.gremium_tor for r in T.regeln)
    assert zu("Sachstandsbericht", [st]) is None
    assert zu("Jahresbericht der Feuerwehr Probestadt", [st]) == ("feuerwehr", "Titel: „Feuerwehr“")


# --- Ausschluss ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("titel", ["Wahl der Mitglieder für den Probebeirat der Polizei",
                                   "Umbesetzung der Vertreter im Probebeirat der Polizei",
                                   "Mitgliederwechsel im Probeausschuss: Polizeipräsidium",
                                   "Wahl einer Beigeordneten für Sicherheit, Ordnung und Recht",
                                   "Benennung eines Platzes nach der Feuerwehr",
                                   "Neuberufung des Probebeirates für Kriminalprävention"])
def test_ausschluss_vor_allen_regeln(titel):
    assert T.ausschluss.search(f"[Testdaten] {titel}")
    assert zu(titel) is None


def test_personalien_wie_verkehr():
    assert sicherheit.PERSONALIEN.startswith(verkehr.PERSONALIEN)


def test_folgevorlagen_erben_nach_unten():
    wurzel = vorlage("10/2026", "Katastrophenschutz in Probestadt ausbauen", sub=["11/2026"])
    kind = vorlage("11/2026", "Stellungnahme der Verwaltung", sup=["10/2026"])
    papiere = {p["source_object"]: p for p in (wurzel, kind)}
    folge, _ = dossier.verfahren(T, papiere, LAUF)
    assert dossier.zuordnen(T, kind, LAUF, folge) == ("bevoelkerungsschutz", "Folgevorlage zu 10/2026")


# --- Wortregeln ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("titel, strang, wort", [
    ("Jahresbericht der Feuerwehr Probestadt", "feuerwehr", "Feuerwehr"),
    ("Rettungsdienstbedarfsplan für Probestadt", "feuerwehr", "Rettungsdienstbedarfsplan"),
    ("Neubau der Feuerwache Probestadt-Nord", "feuerwehr", "Feuerwache"),
    ("Rauchmelder in städtischen Unterkünften", "feuerwehr", "Rauchmelder"),
    ("Durchfahrtsproblematik für Rettungsfahrzeuge im Probeviertel", "feuerwehr", "Rettungsfahrzeuge"),
    ("Katastrophenschutz in Probestadt ausbauen", "bevoelkerungsschutz", "Katastrophenschutz"),
    ("Bombenentschärfungen im Probeviertel", "bevoelkerungsschutz", "Bombenentschärfungen"),
    ("Schutzräume im Stadtbezirk Probe", "bevoelkerungsschutz", "Schutzräume"),
    ("Struktur der Krisenvorsorge der Stadt", "bevoelkerungsschutz", "Krisenvorsorge"),
    ("Kriminalpräventiver Rat für Probestadt", "kriminal", "Kriminalpräventiver"),
    ("Videobeobachtung am Probeplatz", "kriminal", "Videobeobachtung"),
    ("Sicherheitsgefühl im Probeviertel stärken", "kriminal", "Sicherheitsgefühl"),
    ("Waffenverbotszone am Probeplatz", "kriminal", "Waffenverbotszone"),
    ("Präsenz der Polizei im Probeviertel", "kriminal", "Polizei"),
    ("Kontrollen des Ordnungsamtes am Probeplatz", "ordnung", "Ordnungsamtes"),
    ("Ordnungsbehördliche Verordnung über ein Alkoholverbot am Probeplatz", "ordnung", "Ordnungsbehördliche Verordnung"),
    ("Ausweitung der Böllerverbotszone an Silvester", "ordnung", "Böllerverbotszone"),
    ("Bußgelder im Probeviertel", "ordnung", "Bußgelder"),
    ("Ergänzung der Stadtordnung um ein Verbot", "ordnung", "Stadtordnung"),
    ("Mehr Sauberkeit und Ordnung an zentralen Plätzen", "ordnung", "Sauberkeit und Ordnung"),
    ("Sicherheit im Probeviertel bei Nacht", "weitere", "Sicherheit"),
    ("Sicherheit der kritischen Infrastruktur", "weitere", "Sicherheit"),
])
def test_treffer_mit_ganzem_wort(titel, strang, wort):
    assert zu(titel) == (strang, f"Titel: „{wort}“")


@pytest.mark.parametrize("titel", [
    "Verkehrssicherheit an der Probestraße", "Sicherheit für Fußgänger am Probeplatz",
    "Mehr Sicherheit im Umgang mit gewerblich genutzten Fahrrädern", "Verbesserung der Sicherheit am Probering",
    "Sicherheit an der Haltestelle Probeplatz", "Sicherheit im Straßenverkehr durch Anzeigetafeln",
    "Erhöhung der Schulwegsicherheit an der Probeschule", "Verbesserung der Verkehrssicherheit und Ordnung am Probeweg",
    "IT-Sicherheitskonzept der Verwaltung", "Teilnahme am Projekt des Bundesamtes für Sicherheit in der Informationstechnik",
    "Planungssicherheit für Probevereine", "Überwachung der Impfstoffsicherheit",
    "Zielvereinbarung mit dem Bürgerzentrum Alte Feuerwache", "Nutzung des Geländes der ehemaligen Feuerwache",
    "Ampelanlage vor dem Zollkriminalamt", "Schutzräume und Angebote für Frauen im Probezentrum",
    "Brandschutzsanierung der Probeschule", "Ordnungsbehördliche Verordnung zum Schutz von Naturdenkmälern",
    "Ordnungsbehördliche Verordnung über das Offenhalten von Verkaufsstellen an Sonntagen",
    "Sanierung der Asphaltdecke zur Gefahrenabwehr an der Probestraße", "Geschäftsordnung des Probebeirates",
    "Planungsrechtliche Einordnung der Probefläche", "Sachstandsbericht",
])
def test_fehltreffer_ohne_zuordnung(titel):
    """Gegenproben: Sicherheit im Straßenverkehr (Verkehr und Mobilität), IT, Planungs- und Impfstoffsicherheit, alte
    und ehemalige Feuerwachen (Namen, Gelände), Ortsangaben, Schutzräume als soziales Angebot, Bauarbeiten,
    Verordnungen zu Naturdenkmälern und Sonntagsöffnungen, Geschäftsordnung und Einordnung."""
    assert zu(titel) is None, zu(titel)


def test_verkehrssicherheit_bleibt_verkehr():
    lauf_v = dossier.lauf(verkehr.THEMA, gremien_daten(), TERMS)
    titel = "Verkehrssicherheit an der Probestraße"
    assert dossier.zuordnen(verkehr.THEMA, vorlage("1/2026", titel), lauf_v)[0] == "tempo" and zu(titel) is None


def test_koelner_strassennamen_allein_ohne_strang():
    namen = json.loads(config.STRASSEN.read_text(encoding="utf-8"))["streets"]
    assert len(namen) > 5000
    treffer = {n for n in namen for r in T.regeln if r.titel and r.titel.search(n)}
    assert not treffer, sorted(treffer)


# --- Seite ohne „Wer berät mit“ ------------------------------------------------------------------------------------------

def _cache():
    return {p["source_object"]: p for p in [
        vorlage("1/2026", "Jahresbericht der Feuerwehr Probestadt", art="Mitteilung",
                stationen=[station(*AVR, "2026-03-10", "Kenntnis genommen")]),
        vorlage("2/2026", "Katastrophenschutz in Probestadt ausbauen", art="Antrag nach § 3 der Geschäftsordnung des Rates",
                stationen=[station("rat", "Rat", "2026-04-02", "beschlossen")], stand="entschieden"),
        vorlage("3/2026", "Sachstandsbericht", stationen=[station(*AVR, "2026-05-01", "Kenntnis genommen")]),
        vorlage("4/2026", "Bußgelder im Probeviertel", stationen=[station(*BV, "2026-05-02")],
                locations=[{"stadtbezirk": "Innenstadt", "level": "stadtteil"}]),
    ]}


def test_daten_und_seite_ohne_tor(tmp_path):
    """Kein Abschnitt „Wer berät mit“, kein Sprungziel, keine Bahn TOR, kein Link auf die Vorlagen eines Gremiums, kein
    Link auf ?thema=; Bahnen Bezirksvertretungen, Ausschüsse, Haupt­ausschuss und Rat."""
    g = gd()
    cache = _cache()
    d = dossier.daten(T, cache, {k: "ortsteil:probestadt" for k in cache}, g, {"note": "abgeleitet"}, TERMS)
    assert "wer_beraet_mit" not in d and dossier.wer_beraet_mit(T, g) is None
    je = {s["key"]: [r["reference"] for r in s["vorlagen"]] for s in d["straenge"]}
    assert je == {"feuerwehr": ["1/2026"], "bevoelkerungsschutz": ["2/2026"], "ordnung": ["4/2026"]}
    assert [k for k, _ in dossier.bahnen(T)] == ["bv", "fach", "rat"]
    assert all(p["bahn"] in ("bv", "fach", "rat") for p in d["punkte"] + d["sitzungen"])
    site = tmp_path / "_site"
    ziel = site / "data" / "export" / config.STADT / "dossiers"
    ziel.mkdir(parents=True)
    (ziel / "sicherheit.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    assert dossier.write(T, site, URL, gebietsseiten._page) == [T.pfad]
    html = (site / T.pfad / "index.html").read_text(encoding="utf-8")
    assert 'id="fachausschuss"' not in html and "Wer berät mit" not in html and "?gremium_filter=" not in html
    assert "?thema=" not in html and "Fach­ausschu" not in html
    assert html.count('<span class="pb-bahn">') == 3
    nav = re.search(r'<nav class="thema-sprung thema-nav".*?</nav>', html, re.S).group(0)
    assert "fachausschuss" not in nav
    assert "kachel-sitzung" not in dossier._kachel(T, d)
    assert prozessbild.hoehe(T) == prozessbild.hoehe(themenseiten.JE_SCHLUESSEL["verkehr"]) - prozessbild.BAHN


# --- Beschreibung, Freigabe -----------------------------------------------------------------------------------------------

def test_freigabe_mit_pruefung():
    assert T in themenseiten.ALLE and themenseiten.JE_SCHLUESSEL["sicherheit"] is T
    # Freigabe am 27.11.2026 nach dem Prüfbogen im Gespräch (Prüfvermerk wie entschieden)
    if not config.themen_pruefung():
        assert "sicherheit" in config.THEMENSEITEN_FREIGEGEBEN and T in themenseiten.freigegeben()
        assert T not in themenseiten.entwuerfe()
    assert themenseiten.geprueft(T) and T.pruefung_datum == "2026-11-27"
    assert T.pruefung_text == (
        "Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von Hand "
        "bestätigt: 15 passend, 1 ohne angezeigten Titel nicht beurteilbar; in der Gegenprobe fehlte keine von 4); "
        "die Regeln blieben unverändert.")


def test_beschreibung():
    assert [k for k, _, _ in T.straenge] == ["feuerwehr", "bevoelkerungsschutz", "kriminal", "ordnung", "weitere"]
    assert T.titel == "Sicherheit und Ordnung" and T.pfad == "thema/sicherheit-und-ordnung/"
    assert T.punkt_gremien == (verkehr.RAT, verkehr.HAUPT) and T.karten_links == ()
    assert sum(T.stichprobe_je_strang.values()) + T.stichprobe_folge + T.stichprobe_ohne == 20
    assert T.stichprobe_nur_gremium == 0
    assert T.kandidat.search("Sicherheit am Probeplatz") and not T.kandidat.search("Geschäftsordnung des Rates")
    for text in [T.lead, T.seo_text, T.hinweis, T.methode, *T.nicht_gezeigt, *(r for _, _, r in T.straenge)]:
        assert not re.search(r"(?i)bald|demnächst|in Kürze|folgt|geplant ist", text), text
