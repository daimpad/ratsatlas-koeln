"""Themenseite „Umwelt, Grün und Klima“ (thema/umwelt-gruen-und-klima/) nach den Entscheidungen des Auftraggebers vom
27.11.2026 (Fachausschuss, Prüfbogen); freigegeben am 27.11.2026 (config.THEMENSEITEN_FREIGEGEBEN).

Zuordnung wie bei „Verkehr und Mobilität“ (pipeline/themenseiten/verkehr.py) nur über
- die Beratung im Ausschuss Klima, Umwelt und Grün (Gremium-Tor: Eintrag in gremien.json mit Gruppe „ausschuss“ und
  § 14 der Zuständigkeitsordnung, Kennung zur Laufzeit; abgesagte Sitzungen zählen nicht; nur bei Vorlagen, die
  höchstens drei Ausschüsse beraten),
- Wörter im Titel (Wortlisten unten, in der Reihenfolge der Regeln geprüft) und
- Folgevorlagen über die veröffentlichten Beziehungen superordinated und subordinated (dossier.verfahren).
Rat, Hauptausschuss, Bezirksvertretungen, Liegenschafts-, Rechnungsprüfungs- und Finanzausschuss öffnen kein Tor.
Kölner Titel nennen „Klima“, „Umwelt“ und „Grün“ oft nur im Namen des Ausschusses („aus der Sitzung des Ausschusses
Klima, Umwelt und Grün“), einer Fraktion („Bündnis 90/Die Grünen“) oder einer Ratsgruppe („GUT & KLIMA FREUNDE“); die
Wortlisten nennen diese Wörter deshalb nie allein, nur in Zusammensetzungen (Klimaschutz, Grünfläche, Umweltschutz).
Geprüft mit erfundenen Titeln (tests/test_thema_umwelt.py) und am 27.11.2026 mit dem Prüfbogen an echten Vorlagen
(tools/themen_pruefbogen.py; Ergebnis in pruefung_text); danach ist das Muster der Gegenprobe (kandidat) geschärft, die
Regeln blieben unverändert. Farben und Symbol nach der Seite „Klima“ in daimpad/ratsatlas-bonn (nur Gestaltung)."""
import re

from ..dossier import Auswahl, Regel, Thema
from ..topics import THEMES
from . import verkehr

# vor allen Regeln, auch vor Folgevorlagen: Personalien und Sitzungsorganisation wie bei Verkehr (verkehr.PERSONALIEN),
# dazu Mitgliederwechsel, Berufungen und personelle Besetzungen (Jurys, Beiräte): Solche Titel können Namen von Personen
# enthalten; Benennungen (Parks und Plätze, auch nach Personen) wie bei Verkehr
PERSONALIEN = verkehr.PERSONALIEN + r"|Mitgliederwechsel|(?<![a-zäöüß])(?:Neu|Wieder)?[Bb]erufung|personelle\s+Besetzung"
AUSSCHLUSS = re.compile(r"(?:Um)?[Bb]enennung|" + PERSONALIEN, re.I)

# Klimaschutz und Energie; nicht „Klima“ allein (Namen von Ausschuss und Ratsgruppe), nicht „nichtenergetisch“, nicht
# Solar und Windkraft im Namen einer Gesellschaft (Beteiligungen)
KLIMASCHUTZ = re.compile(r"Klimaschutz|Klimaneutral|Klimanotstand|Klimaziel|Klimabilanz|Klimastipend|Klima-?[Tt]aler|"
                         r"Klimafestival|Klima-Sanierungsgebiet|Treibhausgas|\bCO2|CO₂|Dekarbonisierung|"
                         r"Wärmeplanung|Wärmewende|Wärmeversorgung|Fernwärme|Nahwärme|Fernkälte|Wärmepumpe|"
                         r"Photovoltaik|Fotovoltaik|\bPV-|(?:Solar|Windkraft)(?!\s+GmbH)|Windenergie|Windrad|"
                         r"erneuerbare[nr]? Energie|"
                         r"Energieleitlinie|Energiebericht|Energiemanagement|Energieberatung|Energiemobil|"
                         r"Energieeffizien|Energiesparen|(?<![\w-])energetische[nr]?(?=\s)|Kompensationszahlung|Ressourceneffizien",
                         re.I)
# Klimaanpassung, Hitze und Wasser; Hitze nicht in Namen (Franz-Hitze-Straße, Hitzeler Straße)
KLIMAANPASSUNG = re.compile(r"Klimaanpassung|Klimawandelanpassung|Klimafolgen|Klimawandel|Stadtklima|klimaangepasst|"
                            r"(?<![\w-])Hitze(?!ler)|Starkregen|Hochwasser|Überflutung|Überschwemmung|Schwammstadt|"
                            r"Entsiegelung|Versiegelung|Regenwasser|Niederschlagswasser|Grundwasser|Gewässer|"
                            r"Trinkwasser(?:brunnen|spender)|Renaturierung|Abwasserbeseitigung|Abwassergebühr", re.I)
# Grünflächen, Bäume, Wald und Friedhöfe; nicht Parkplätze und andere Wörter zum Parken, nicht Namen von Straßen und
# Plätzen mit Baum, Park, Garten, Wald, Forst, Friedhof oder Wiese (Kölner Straßenverzeichnis, etwa „Am Krausen Baum“,
# „Im Forst“, „Vorm Wald“, „Am Botanischen Garten“), nicht Straßenbaumaßnahmen; nicht
# „Stadtwald“ und „Stadtgarten“ (in Kölner Titeln meist Ortsangaben für Sportanlagen, Straßen und eine Spielstätte)
GRUEN = re.compile(r"(?<![\w-])(?:Bäume|Bäumen|Baumes|Baums)\b|(?<![\w-])(?<!Krausen )Baum\b|"
                   r"Baum(?:fäll|pflanz|schutz|bestand|kataster|scheibe|beet|pflege|art|"
                   r"schein)|Stadtb[aä]um|Straßenb(?:äum|aum(?!aßnahm))|Großb[aä]um|Alleeb[aä]um|(?<![\w-])Alleen\b|"
                   r"Fällung|"
                   r"Grünfläche|Grünanlage|Grünzug|Grüngürtel(?!str)|Grünpflege|Grünunterhaltung|Grünentwicklung|"
                   r"Stadtgrün|Begrünung|begrünen|GRÜN hoch|Grünstreifen|Grünbeet|Grün- und Freifläche|"
                   r"Parkanlage|Stadtpark|(?<![\w-])Volkspark|Landschaftspark|Hybridpark|Kleingärt|Kleingarten(?!-Kolonie)|"
                   r"Urban Gardening|Essbare Stadt|Gemeinschaftsgarten|(?<!Am )(?<![\w-])Botanische[nr]? Garten|"
                   r"(?<![\w-])(?<!Vorm )Wald(?:es|s)?\b|Waldschutz|(?<![\w-])(?<!Im )(?<!Neuen )Forst(?!str|botani)|Stadtholz|"
                   r"Friedh[oö]f(?!s?(?:weg|straße|str\.|parkplatz))|Grabfeld|(?:naturnahe[nr]?\s+|Baum)[Bb]estattung|"
                   r"Bestattungsg[aä]rt|Bestattungswald|Trauerhalle|"
                   r"Wiesen(?:fläche|- und)|Blühwiese|Blühfläche|Kräuterfläche|Landschaftspflege", re.I)
# Natur- und Artenschutz, Tiere; nicht Hundesteuer (Steuern), nicht Straßennamen mit Katzen oder Tauben (Katzengasse,
# Taubenholzweg)
NATUR = re.compile(r"Naturschutz|Landschaftsschutz|Landschaftsplan|Naturdenkm|Artenschutz|Artenvielfalt|artenreich|"
                   r"Biodiversität|Insekten|Biotop|Moor(?!sled|weg)|Beweidung|Tierschutz|Tierheim|Wildtier|"
                   r"(?<![\w-])Tier(?:e|en)?\b|(?<![\w-])Tauben(?!gasse|holz)|Wildg[aä]ns|Nilg[aä]ns|Kanadag[aä]ns|Hornisse|"
                   r"(?<![\w-])Katzen\b|"
                   r"(?<![\w-])Hunde(?!steuer)|Pferde|Vögel|Vogelschutz|Fledermäus|Flora und Fauna|Naturerfahrung|"
                   r"Umweltbildung|Grünes Klassenzimmer", re.I)
# Abfall, Sauberkeit, Lärm und Luft; nicht „Müller“ (Namen), nicht „Steinweg“ (Einweg)
ABFALL = re.compile(r"Abfall|(?<![\w-])Müll(?!er)|Wildmüll|Sperrmüll|"
                    r"Vermüllung|Sauberkeit|Stadtreinigung|Straßenreinigung|Wertstoff|Recycling|Mehrweg|(?<![\w-])Einweg|"
                    r"Plastik|Kreislaufwirtschaft|Deponie|Altlast|Bodenverunreinigung|Gaswerksrückstände|"
                    r"Lärmschutz|Lärmaktionsplan|Lärmbelastung|Lärmmess|Fluglärm|Verkehrslärm|Lärmminderung|"
                    r"Luftreinhalt|Luftqualität|Luftschadstoff|Feinstaub|Stickoxid|Umweltzone", re.I)
# nicht der Name des Ausschusses („Ausschuss Klima, Umwelt und Grün“, „Ausschuss Umwelt, Klima und Grün“); nicht
# „Nachhaltigkeit“ allein (auch Haushalt, Tourismus) und nicht Verbraucherberatung (über das Gremium-Tor)
WEITERE = re.compile(r"Umweltschutz|Umweltpreis|Umweltbericht|Umweltverträglich|Umweltprüfung|Umweltamt|"
                     r"Umweltbelastung|Umwelt- und|Naturhaushalt|nachhaltige[nr]? Entwicklung", re.I)
# mehrdeutige Wörter: nur zusammen mit der Beratung im Ausschuss Klima, Umwelt und Grün
MEHRDEUTIG = re.compile(r"(?<![\w-])Park\b|Garten|Energie|Wasser|Fläche|Konzept|Strategie", re.I)
TOR_AUSSCHLUSS = verkehr.TOR_AUSSCHLUSS   # Haushalt, Stellenplan, Wirtschaftspläne, Geschäftsordnung, Bestellung

UMWELT = Auswahl(gruppe="ausschuss", paragraf=14)   # Ausschuss Klima, Umwelt und Grün, § 14 der Zuständigkeitsordnung
HAUPT, RAT, BV = verkehr.HAUPT, verkehr.RAT, verkehr.BV

THEMA = Thema(
    key="umwelt",
    pfad="thema/umwelt-gruen-und-klima/",
    titel=dict(THEMES)["umwelt"],
    lead="Welche Vorlagen betreffen Klimaschutz und Energie, Klimaanpassung, Grünflächen und Bäume, Natur- und "
         "Artenschutz sowie Abfall, Lärm und Luft in Köln? Diese Seite ordnet Vorlagen aus dem Ratsinformationssystem "
         "der Stadt seit Beginn der Wahlperiode ({seit}) und zeigt, wo die Verfahren stehen und wann darüber beraten "
         "wird.",
    seo_text="Umwelt, Grün und Klima in Köln: {vorlagen} aus dem Ratsinformationssystem zu Klimaschutz, Klimaanpassung, "
             "Grünflächen und Bäumen, Natur- und Artenschutz, Abfall, Lärm und Luft, mit den nächsten Sitzungen.",
    straenge=[
        ("klimaschutz", "Klimaschutz und Energie",
         "Der Titel nennt Klimaschutz, Klimaneutralität, Treibhausgase oder CO2, Wärmeplanung, Fernwärme, Fernkälte, "
         "Photovoltaik, Solar, Windenergie, erneuerbare Energien, Energieberichte, Energieberatung oder energetische "
         "Sanierung (nicht „Klima“ allein, etwa im Namen des Ausschusses oder einer Ratsgruppe, und nicht Solar und "
         "Windkraft im Namen einer Gesellschaft)"),
        ("klimaanpassung", "Klimaanpassung, Hitze und Wasser",
         "Der Titel nennt Klimaanpassung, Klimawandel, Stadtklima, Hitze, Starkregen, Hochwasser, Überflutung, "
         "Entsiegelung, Regen- oder Grundwasser, Gewässer, Trinkwasserbrunnen, Renaturierung oder Abwassergebühren, "
         "aber keines der Wörter zum Klimaschutz"),
        ("gruen", "Grünflächen, Bäume, Wald und Friedhöfe",
         "Der Titel nennt Bäume, Fällungen, Alleen, Grünflächen, Grünanlagen, Grünzüge, den Grüngürtel, Begrünung, "
         "Parkanlagen, Kleingärten, die Essbare Stadt, Wald und Forst, Friedhöfe und Baumbestattungen, Blühwiesen "
         "oder Landschaftspflege (nicht Parkplätze, nicht Straßenbaumaßnahmen und nicht Straßennamen wie "
         "Friedhofsweg), aber keines der Wörter der Stränge davor"),
        ("natur", "Natur- und Artenschutz, Tiere",
         "Der Titel nennt Naturschutz, Landschaftsschutz, den Landschaftsplan, Naturdenkmäler, Artenschutz, "
         "Biodiversität, Insekten, Moore, Beweidung, Tiere und Tierschutz (nicht die Hundesteuer) oder "
         "Umweltbildung, aber keines der Wörter der Stränge davor"),
        ("abfall", "Abfall, Sauberkeit, Lärm und Luft",
         "Der Titel nennt Abfall, Müll, Sauberkeit, Stadt- und Straßenreinigung, Wertstoffe, Recycling, Mehrweg, "
         "Deponien, Altlasten, Lärmschutz, Fluglärm, Verkehrslärm, Luftreinhaltung, Luftqualität oder Feinstaub, aber "
         "keines der Wörter der Stränge davor"),
        ("weitere", "Weitere Vorlagen zu Umwelt, Grün und Klima",
         "Der Titel nennt Umweltschutz, Umweltprüfung oder nachhaltige Entwicklung, aber keines der Wörter der "
         "anderen Stränge; dazu Vorlagen mit Beratung im Ausschuss Klima, Umwelt und Grün, die höchstens drei "
         "Ausschüsse beraten: mit Park, Garten, Energie, Wasser, Fläche, Konzept oder Strategie im Titel oder ohne "
         "passendes Wort, beides nicht zu Haushalt und Wirtschaftsplänen; nach Stadtbezirk"),
    ],
    regeln=[
        Regel("klimaschutz", titel=KLIMASCHUTZ),
        Regel("klimaanpassung", titel=KLIMAANPASSUNG),
        Regel("gruen", titel=GRUEN),
        Regel("natur", titel=NATUR),
        Regel("abfall", titel=ABFALL),
        Regel("weitere", titel=WEITERE),
        Regel("weitere", titel=MEHRDEUTIG, gremium_tor=True),
        Regel("weitere", gremium_tor=True),
    ],
    ausschluss=AUSSCHLUSS,
    tor_ausschluss=TOR_AUSSCHLUSS,
    fachausschuss=UMWELT,
    tor_hoechstens=3,
    tor_gremien=Auswahl(gruppe="ausschuss"),
    nach_bezirk=frozenset({"weitere"}),
    einklappen_ab=15,
    leer_ausblenden=frozenset({"klimaschutz", "klimaanpassung", "gruen", "natur", "abfall", "weitere"}),
    punkt_straenge=("klimaschutz", "klimaanpassung", "gruen", "natur", "abfall", "weitere"),
    punkt_gremien=(RAT, HAUPT, UMWELT),
    punkt_text="im Rat, im Hauptausschuss oder im Ausschuss Klima, Umwelt und Grün",
    bahnen=[("bv", "Bezirks­vertretungen"), ("umwelt", "Ausschuss Klima, Umwelt und Grün"),
            ("fach", "andere Ausschüsse und Gremien"), ("rat", "Haupt­ausschuss und Rat")],
    bahn_regeln=(("bv", BV), ("umwelt", UMWELT), ("rat", RAT), ("rat", HAUPT)),
    sitzungs_gremien=(UMWELT, HAUPT, RAT, BV),
    sitzungen_text="Die nächste Sitzung des Ausschusses Klima, Umwelt und Grün, des Hauptausschusses, des Rates und "
                   "jeder Bezirksvertretung laut Sitzungskalender der Stadt.",
    karten_links=(("ebene", "naturschutz", "Natur- und Landschaftsschutzgebiete"),
                  ("ebene", "hochwasser", "Hochwassergefahr"),
                  ("gremium", None, "Vorlagen des Ausschusses Klima, Umwelt und Grün")),
    hinweis="Zuordnung zu den Strängen abgeleitet: feste Regeln aus der Beratung im Ausschuss Klima, Umwelt und Grün, "
            "Wörtern im Titel und Folgevorlagen, je Vorlage mit Grund; keine Zitate",
    bild_titel="Zeitleiste: Umwelt, Grün und Klima in Bezirksvertretungen, Ausschuss Klima, Umwelt und Grün, "
               "Hauptausschuss und Rat",
    feed_text="zu Umwelt, Grün und Klima",
    pruefung_text="Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von Hand "
                  "bestätigt: 13 passend, 3 ohne angezeigten Titel nicht beurteilbar; in der Gegenprobe fehlte keine "
                  "von 4), danach wurde die Gegenprobe geschärft.",
    pruefung_datum="2026-11-27",
    methode="Feste Regeln in dieser Reihenfolge: Ausschluss (Personalien wie Wahlen, Bestellungen und Berufungen von "
            "Personen, Sitzungsorganisation, Benennungen), Zeitraum, Folgevorlagen, Wörter im Titel je Strang "
            "(„Klima“, „Umwelt“ und „Grün“ nur in Zusammensetzungen), zuletzt die Beratung im Ausschuss Klima, "
            "Umwelt und Grün allein, "
            "aber nur, wenn höchstens drei Ausschüsse die Vorlage beraten und der Titel weder Haushalt noch "
            "Wirtschaftspläne nennt.",
    nicht_gezeigt=[
        "<strong>Beträge:</strong> Kosten von Maßnahmen stehen in den Dokumenten der Vorlagen, nicht in den Daten des "
        "Ratsinformationssystems; die Seite nennt keine Beträge und keine Haushaltsdaten.",
        "<strong>Keine Verortung auf Hausnummern:</strong> Örtliche Vorgänge stehen nach Stadtbezirk; Straßen und Orte "
        "zeigt die Karte. Titel stehen wie im Ratsinformationssystem, bei Vorlagen aus der Einwohnerschaft (etwa "
        "Eingaben nach § 24 GO NRW) ohne Hausnummer.",
        "<strong>Messwerte:</strong> Werte zu Luft, Lärm, Wasser oder Treibhausgasen stehen in den Dokumenten und bei "
        "den Fachstellen, nicht in den Daten des Ratsinformationssystems.",
        "<strong>Personalien und Sitzungsorganisation:</strong> Wahlen, Besetzungen, Berufungen, Bestellungen von "
        "Vertreterinnen und Vertretern, Mitgliedern und Schriftführungen, Sitzungskalender und Niederschriften ordnet "
        "die Seite keinem Strang zu, ebenso Benennungen.",
        "<strong>Vorlagen vieler Ausschüsse:</strong> Beraten mehr als drei Ausschüsse eine Vorlage (etwa Pläne und "
        "Berichte für die ganze Stadt), genügt die Beratung im Ausschuss Klima, Umwelt und Grün allein nicht; die "
        "Vorlage steht dann nur mit einem passenden Wort im Titel oder als Folgevorlage hier.",
        "<strong>Nichtöffentliche Beratungen.</strong>",
        "<strong>Federführende Dienststelle:</strong> Sie steht in den Kölner Daten des Ratsinformationssystems nicht.",
        "<strong>Inhalte der Dokumente:</strong> keine Zitate und keine Auszüge.",
        "<strong>Namen von Personen.</strong>",
    ],
    stichprobe_je_strang={"klimaschutz": 3, "klimaanpassung": 2, "gruen": 3, "natur": 2, "abfall": 2, "weitere": 2},
    stichprobe_nur_gremium=1,
    stichprobe_folge=2,
    stichprobe_ohne=4,
    # Gegenprobe: „Park“ nur als Grünanlage (Prüfbogen vom 27.11.2026: vorher trafen Parken, Parkplatz, Parkhaus und
    # Ähnliches, und die Gegenprobe zog fast nur Verkehrsvorlagen): als eigenes Wort (nicht Park and Ride), Parks,
    # Parkanlage oder am Ende eines Namens wie Stadtpark, Volkspark, Rheinpark (nicht Gewerbe-, Technologie-, Sport-,
    # Wohn-, Wind- oder Solarpark und Ähnliches)
    kandidat=re.compile(r"Klima|Umwelt|Grün(?!e\b|en\b)|Energie|Wärme|B[aä]um|Natur|"
                        r"(?<![\w-])Parks?(?![\w-])(?!\s*(?:&|and|\+)\s*Ride)|Parkanlage|"
                        r"(?<=[a-zäöüß])(?<!gewerbe)(?<!industrie)(?<!technologie)(?<!business)(?<!innovations)"
                        r"(?<!sport)(?<!wohn)(?<!wind)(?<!solar)(?<!fuhr)(?<!fahrzeug)(?<!auto)(?<!freizeit)"
                        r"park(?:s)?(?![\w-])|"
                        r"Garten|(?<![\w-])Wald|Wasser|(?<![\w-])Tier|Müll|Lärm|Luft", re.I),
    farben=("#047857", "#059669", "#84cc16"),  # Übersicht thema/: Schrift, Verlauf
    symbol='<path d="M5 19C5 10 11 5 20 4c-1 9-6 15-15 15z"/><path d="M5 19 13 11"/>',
)
