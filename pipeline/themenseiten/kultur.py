"""Themenseite „Kultur und Sport“ (thema/kultur-und-sport/) nach den Entscheidungen des Auftraggebers vom 27.11.2026;
freigegeben am 27.11.2026 (config.THEMENSEITEN_FREIGEGEBEN).

Zuordnung wie bei „Verkehr und Mobilität“ (pipeline/themenseiten/verkehr.py) nur über
- die Beratung im Ausschuss Kunst und Kultur (§ 15 der Zuständigkeitsordnung) oder im Sportausschuss (§ 21), beide
  Gruppe „ausschuss“ in gremien.json, Kennungen zur Laufzeit (Gremium-Tor; abgesagte Sitzungen zählen nicht; nur bei
  Vorlagen, die höchstens drei Ausschüsse beraten). Die Betriebsausschüsse der Bühnen, der Museen und des Orchesters
  (Gruppe „uebrige“), Rat, Hauptausschuss, Liegenschafts- und Rechnungsprüfungsausschuss und die Bezirksvertretungen
  öffnen kein Tor,
- Wörter im Titel (Wortlisten unten, in der Reihenfolge der Regeln geprüft) und
- Folgevorlagen über superordinated und subordinated (dossier.verfahren).
Nie über das abgeleitete Thema, die Federführung, relatedPaper oder Volltexte; Zeitraum ab Beginn der laufenden
Wahlperiode, auch für Folgevorlagen. Die Wortlisten sind am Datenpaket vom 26.11.2026 durchgesehen und geschärft (die
Treffer jeder Regel gelesen), mit erfundenen Titeln geprüft (tests/test_thema_kultur.py) und am 27.11.2026 mit dem
Prüfbogen an echten Vorlagen (tools/themen_pruefbogen.py; Ergebnis in pruefung_text, Regeln unverändert). Farben und
Symbol wie die Kulturseite in daimpad/ratsatlas-bonn (nur Gestaltung)."""
import re

from ..dossier import TOR, Auswahl, Regel, Thema
from ..topics import THEMES
from .verkehr import BV, HAUPT, PERSONALIEN, RAT, TOR_AUSSCHLUSS

# vor allen Regeln, auch vor Folgevorlagen: Personalien und Sitzungsorganisation wie bei Verkehr (verkehr.PERSONALIEN:
# Wahlen, Bestellungen von Personen, Um- und Neubesetzungen, Sitzungskalender, Niederschriften; solche Titel enthalten
# oft Namen von Personen), dazu Benennungen von Straßen, Plätzen und Einrichtungen (oft nach Personen), Ehrungen,
# Berufungen, Besetzungen, Mitgliederwechsel, die Zusammensetzung von Beiräten, Jurys und Ausschüssen, Sondersitzungen und
# Aufzeichnungen, Tonaufnahmen oder Live-Streaming der Sitzungen.
# Dieselbe Liste gilt für Wirtschaft und Finanzen und für Beteiligung, Integration und Internationales
AUSSCHLUSS = re.compile(r"(?:Um)?[Bb]enennung|Straßenname|Ehrung|Ehrenbürger|(?<![\w-])Berufung|(?<![\w-])Besetzung|"
                        r"Sondersitzung|Mitgliederwechsel|(?:[Aa]ufzeichnung|[Aa]ufnahme|Streaming)\w*\s+(?:der|von)\s+"
                        r"(?:den\s+)?Sitzung|"
                        r"Zusammensetzung\s+(?:des|der)\s+\S*(?:[Bb]eirat|[Aa]usschuss|[Jj]ury|[Gg]remium|[Kk]ommission)|"
                        + PERSONALIEN, re.I)

# Museen, Archive, Erinnerung und Denkmäler. Nicht die Straße „Am Schokoladenmuseum“; „Sammlung“ nur als Kunst-, Foto-
# oder Graphische Sammlung oder als eigenes Wort vor „des“, „der“, „von“ oder „im“ (nicht Altkleider- oder
# Unterschriftensammlung); „Archiv“ nur als eigenes Wort oder Stadt-, Bild-, Foto-, Film- und Medienarchiv, Archivgut;
# Denkmäler nicht als Naturdenkmäler (Umwelt); der Dom nur als „Kölner Dom“ (nicht Tiefgarage am Dom, Dom Hotel)
MUSEEN = re.compile(r"(?<!Am Schokoladen)Museum|Museen|museal|Ausstellung|Kunstsammlung|Fotosammlung|Graphische Sammlung|"
                    r"(?<![\w-])Sammlung\s+(?:des|der|von|im)\b|"
                    r"(?<![\w-])(?:Stadt|Bild|Foto|Film|Medien)?[Aa]rchiv(?:s|e|gut|bau|neubau)?(?![\w-])|"
                    r"Historische[sn]? Archiv|Archäolog|Bodendenkmal|Baudenkmal|Denkmalschutz|Denkmalpflege|"
                    r"Denkmalliste|Denkmalbereich|(?<![\w-])Denkmäler|Baudenkmäler|Bodendenkmäler|Stadtkonservator|"
                    r"Welterbe|UNESCO|Kulturerbe|Erinnerungskultur|Erinnerungsort|Gedenkstätte|Gedenkort|Stolperstein|"
                    r"NS-Dok|NS-Dokumentationszentrum|MiQua|Kölner Dom(?:es|s)?(?![\w-])|Dombau|Sakralbau", re.I)
# Bühnen, Musik, Film, Festivals und Brauchtum. „Oper“ nur als eigenes Wort (nicht Operation, Kooperation), „Bühne“,
# „Konzert“, „Musik“, „Tanz“ und „Film“ am Wortanfang (nicht Tribüne, Distanz, Filter); nicht Gürzenichstraße,
# Musikgasse, Tanzbrunnen (Ortsnamen), Musikzweig einer Schule, „musikfreie“ Zonen, Klimafestival
BUEHNEN = re.compile(r"(?<![\w-])Oper(?:n|nhaus|nquartier)?(?![\w-])|Schauspiel|(?<![\w-])Bühne|Theater|"
                     r"Veranstaltungszentrum|Philharmonie|(?<![\w-])Konzert|Orchester|Gürzenich(?!str)|"
                     r"(?<![\w-])Musik(?!frei|zweig|gasse)|Popmusik|Straßenmusik|Jazz|(?<![\w-])Tanz(?!brunnen)|"
                     r"(?<!Klima)(?<!Klima-)Festival|"
                     r"(?<![\w-])Film(?:e|s|festival|kultur|förderung|stiftung|haus|szene)?(?![\w-])|"
                     r"(?<![\w-])Kinos?(?![\w-])|"
                     r"Literatur|Lesung|Clubkultur|Popkultur|Karneval|Rosenmontag|Veedelszöch|Brauchtum|Zirkus|"
                     r"Puppenspiel|Kabarett|Kleinkunst|Spielstätte|Spielplan", re.I)
# Name des Ausschusses oder des Dezernats Kunst und Kultur (etwa „aus der Sitzung des Ausschusses Kunst und Kultur“):
# kein Wort eines Strangs, sonst stünde jede Antwort auf eine Anfrage aus dem Ausschuss unter Kunst
_GREMIUM_VOR = ("Ausschuss", "Ausschusses", "Ausschus", "Ausschuss für", "Ausschusses für", "Ausschus für", "Dezernat",
                "Dezernats", "Dezernat für", "Dezernats für")
_NICHT_GREMIUM = "".join(f"(?<!{v} )" for v in _GREMIUM_VOR)
_NICHT_GREMIUM_KULTUR = "".join(f"(?<!{v} Kunst und )" for v in _GREMIUM_VOR)
# Kunst und Kulturförderung. „Kunst“ am Wortanfang, nicht Kunstrasen, Kunststoff (Sport, Bauen) und die Straßen Am
# Kunstfeld und Kunstfelder Straße
KUNST = re.compile(r"(?<![\w-])" + _NICHT_GREMIUM + r"Kunst(?!rasen|stoff|feld)|Künstler|Atelier|[Ff]reien? Szene|"
                   r"Kulturförderung|Kulturentwicklungsplan|Kulturraum|[Kk]ulturelle(?:n)? (?:Bildung|Teilhabe)|"
                   r"Kulturrucksack|Szenebericht|Förderstipendi|Graffitikunst|Street ?Art|Urban Art|Kulturpreis|"
                   r"Kultursoli|Kulturförderabgabe|Kulturamt", re.I)
BIBLIOTHEKEN = re.compile(r"Bibliothek|Bücherei|Bücherhalle", re.I)
# Sport und Bäder. „Sport“ am Wortanfang oder in den zusammengesetzten Wörtern unten (nicht Transport, Transporthalle;
# nicht „exklusiv Sporthalle“, nicht der Sportausschuss selbst, nicht die Straßen Sportstraße, Sportplatzstraße,
# Sportplatz Rath, Am Sportpark Müngersdorf); Bäder als Schwimm-, Hallen-, Frei- und Kombibad und als Name eines Bades
# auf -bad (Chorweilerbad), nicht „Bad“ allein; Stadion nicht als Name einer Haltestelle oder als Ortsangabe „am
# (Süd)Stadion“; Marathon und Olympia nicht in den Straßen Marathonweg und Olympiaweg
SPORT = re.compile(r"(?<![\w-])(?<!exklusiv )(?<!ohne )(?<!Am )Sport(?!ausschuss|platzstr|platz Rath|str)|"
                   r"(?:Breiten|Schul|Vereins|Leistungs|Freizeit|Behinderten|Wasser|Eis|Motor|Reit|Rad|Schwimm|Kampf|"
                   r"Trend|Spitzen|Hochschul|Betriebs|Senioren|Mädchen|Frauen|Bezirks|Inklusions)sport|"
                   r"(?<!tran)(?<!Am )(?<!exklusiv )(?<!ohne )sport(?:stätte|anlage|halle|platz(?!str| Rath)|plätze|verein|"
                   r"förderung|park|feld|fläche|bund|jugend)|"
                   r"Schwimmb[aä]d|Schwimmzeit|(?<=[a-zäöü])bad(?:es|s)?(?![\w-])|Hallenbad|Freibad|Kombibad|"
                   r"(?<![\w-])Bäder|Bäderkonzept|KölnBäder|Badestelle|Lehrschwimm|"
                   r"Schwimm(?:halle|unterricht|fähigkeit|kurs|verein|becken)|Fußball|Kunstrasen|Kunststoffrasen|"
                   r"(?<!am )(?<!am Süd)(?<!Haltestelle )(?<!Haltestelle Rheinenergie-)(?<!Haltestelle RheinEnergie)"
                   r"(?<!Sonderhaltestelle )Stadion(?!-Sonderhaltestelle)|Turnhalle|Turnverein|Bolzpl[aä]tz|Skate|"
                   r"Basketball|Volleyball|Handball|Hockey|Tennis|Leichtathletik|Marathon(?!weg)|Olympi(?!aweg)|"
                   r"Paralympi|Weltmeisterschaft|Europameisterschaft|(?<![\w-])EURO(?![\w-])|(?<![\w-])DFB|UEFA|"
                   r"Eishalle|Eisstadion|Kletterhalle|Calisthenics|Bewegungsraum|Bewegungspark", re.I)
# weitere: Kultur am Wortanfang (Kulturdezernat, Kulturetat, Kulturbauten, kulturell) und Sub-, Jugend-, Sozio-, Stadt-,
# Musik-, Theater-, Tanz- und Kinderkultur; nicht Kulturlandschaft (Umwelt), kultursensibel und Interkultur (Integration),
# Platz der Kulturen (Ortsname) und nicht der Name des Ausschusses oder Dezernats Kunst und Kultur
WEITERE = re.compile(r"(?<![\w-])" + _NICHT_GREMIUM_KULTUR + r"[Kk]ultur(?!landschaft|sensib|en\b)|"
                     r"(?:Sub|Jugend|Sozio|Stadt|Musik|Theater|Tanz|Kinder)kultur", re.I)

KULTURAUSSCHUSS = Auswahl(gruppe="ausschuss", paragraf=15)   # Ausschuss Kunst und Kultur, § 15
SPORTAUSSCHUSS = Auswahl(gruppe="ausschuss", paragraf=21)    # Sportausschuss, § 21

THEMA = Thema(
    key="kultur",
    pfad="thema/kultur-und-sport/",
    titel=dict(THEMES)["kultur"],
    lead="Welche Vorlagen betreffen Museen, Archive und Denkmäler, Bühnen, Musik und Brauchtum, Kunst und "
         "Kulturförderung, Bibliotheken sowie Sport und Bäder in Köln? Diese Seite ordnet Vorlagen aus dem "
         "Ratsinformationssystem der Stadt seit Beginn der Wahlperiode ({seit}) und zeigt, wo die Verfahren stehen und "
         "wann darüber beraten wird.",
    seo_text="Kultur und Sport in Köln: {vorlagen} aus dem Ratsinformationssystem zu Museen, Denkmälern, Bühnen, "
             "Musik, Kulturförderung, Bibliotheken, Sport und Bädern, mit den nächsten Sitzungen.",
    straenge=[
        ("museen", "Museen, Archive und Denkmäler",
         "Der Titel nennt Museum, Ausstellung, eine Kunst- oder Fotosammlung, ein Archiv oder Archivgut, Archäologie, "
         "Bau- oder Bodendenkmäler, Denkmalschutz oder Denkmalpflege (nicht Naturdenkmäler), Welterbe, Kulturerbe, "
         "Erinnerungskultur, Gedenkstätte, Stolpersteine, das NS-Dokumentationszentrum, MiQua oder den Kölner Dom"),
        ("buehnen", "Bühnen, Musik, Film und Brauchtum",
         "Der Titel nennt Oper, Schauspiel, Bühnen, Theater, das Veranstaltungszentrum, Philharmonie, Konzert, "
         "Orchester, Musik, Jazz, Tanz, Festival, Film, Kino, Literatur, Clubkultur, Popkultur, Karneval, Rosenmontag, "
         "Veedelszöch, Brauchtum, Zirkus oder Puppenspiel, aber keines der Wörter zu Museen, Archiven und Denkmälern"),
        ("kunst", "Kunst, freie Szene und Kulturförderung",
         "Der Titel nennt Kunst (nicht Kunstrasen und nicht nur den Namen des Ausschusses Kunst und Kultur), "
         "Künstlerinnen und Künstler, Ateliers, die freie Szene, Kulturförderung, Kulturentwicklungsplanung, "
         "Kulturräume, kulturelle Bildung oder Teilhabe, Kulturrucksack, Szeneberichte, Förderstipendien, Graffitikunst "
         "oder das Kulturamt, aber keines der Wörter der Stränge davor"),
        ("bibliotheken", "Bibliotheken",
         "Der Titel nennt Bibliothek oder Bücherei, aber keines der Wörter der Stränge davor"),
        ("sport", "Sport und Bäder",
         "Der Titel nennt Sport (auch Sportanlagen, Sporthallen, Schul- und Vereinssport, nicht nur den Namen des "
         "Sportausschusses), Schwimm-, Hallen- oder Freibad und andere Bäder, Badestellen, Fußball, Kunstrasen, "
         "Stadion, Turnhalle, Bolzplatz, eine Sportart, Olympia oder Meisterschaften, aber keines der Wörter der Stränge "
         "zur Kultur"),
        ("weitere", "Weitere Vorlagen zu Kultur und Sport",
         "Der Titel nennt Kultur (etwa Kulturdezernat, Kulturbauten, kulturell; nicht Interkultur und kultursensibel), "
         "aber keines der Wörter der anderen Stränge; dazu Vorlagen mit Beratung im Ausschuss Kunst und Kultur oder im "
         "Sportausschuss ohne passendes Wort, wenn höchstens drei Ausschüsse sie beraten und der Titel weder Haushalt "
         "noch Wirtschaftspläne nennt; nach Stadtbezirk"),
    ],
    regeln=[
        Regel("museen", titel=MUSEEN),
        Regel("buehnen", titel=BUEHNEN),
        Regel("kunst", titel=KUNST),
        Regel("bibliotheken", titel=BIBLIOTHEKEN),
        Regel("sport", titel=SPORT),
        Regel("weitere", titel=WEITERE),
        Regel("weitere", gremium_tor=True),
    ],
    ausschluss=AUSSCHLUSS,
    tor_ausschluss=TOR_AUSSCHLUSS,
    fachausschuss=(KULTURAUSSCHUSS, SPORTAUSSCHUSS),
    # Gremium-Tor nur bei höchstens drei beratenden Ausschüssen (wie Verkehr, Entscheidung 25.11.2026 (2))
    tor_hoechstens=3,
    tor_gremien=Auswahl(gruppe="ausschuss"),
    nach_bezirk=frozenset({"weitere"}),
    einklappen_ab=15,
    leer_ausblenden=frozenset({"museen", "buehnen", "kunst", "bibliotheken", "sport", "weitere"}),
    punkt_straenge=("museen", "buehnen", "kunst", "bibliotheken", "sport", "weitere"),
    # Punkte nur mit Beratung in Rat, Hauptausschuss oder einem der beiden Fachausschüsse
    punkt_gremien=(RAT, HAUPT, KULTURAUSSCHUSS, SPORTAUSSCHUSS),
    punkt_text="im Rat, im Hauptausschuss, im Ausschuss Kunst und Kultur oder im Sportausschuss",
    bahnen=[("bv", "Bezirks\u00advertretungen"), (TOR, "Kultur- und Sport\u00adausschüsse"),
            ("fach", "andere Ausschüsse und Gremien"), ("rat", "Haupt\u00adausschuss und Rat")],
    bahn_regeln=(("bv", BV), ("rat", RAT), ("rat", HAUPT)),
    sitzungs_gremien=(KULTURAUSSCHUSS, SPORTAUSSCHUSS, HAUPT, RAT, BV),
    sitzungen_text="Die nächste Sitzung des Ausschusses Kunst und Kultur, des Sportausschusses, des Hauptausschusses, "
                   "des Rates und jeder Bezirksvertretung laut Sitzungskalender der Stadt.",
    karten_links=(("ebene", "denkmaeler", "Baudenkmäler"), ("gremium", None, "Vorlagen des Ausschusses")),
    hinweis="Zuordnung zu den Strängen abgeleitet: feste Regeln aus der Beratung im Ausschuss Kunst und Kultur oder im "
            "Sportausschuss, Wörtern im Titel und Folgevorlagen, je Vorlage mit Grund; keine Zitate",
    bild_titel="Zeitleiste: Kultur und Sport in Bezirksvertretungen, Ausschuss Kunst und Kultur, Sportausschuss, "
               "Hauptausschuss und Rat",
    feed_text="zu Kultur und Sport",
    pruefung_text="Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von "
                  "Hand bestätigt: 16 passend; in der Gegenprobe fehlte keine von 4); die Regeln blieben unverändert.",
    pruefung_datum="2026-11-27",
    methode="Feste Regeln in dieser Reihenfolge: Ausschluss (Personalien wie Wahlen, Berufungen und Bestellungen von "
            "Personen, Besetzungen von Beiräten und Jurys, Sitzungsorganisation, Benennungen und Ehrungen), Zeitraum, "
            "Folgevorlagen, Wörter im Titel je Strang (Museen, Archive und Denkmäler vor Bühnen, Musik, Film und "
            "Brauchtum, dann Kunst und Kulturförderung, Bibliotheken, Sport und Bäder, zuletzt Kultur allgemein), "
            "zuletzt die Beratung im Ausschuss Kunst und Kultur oder im Sportausschuss allein, aber nur, wenn höchstens "
            "drei Ausschüsse die Vorlage beraten und der Titel weder Haushalt noch Wirtschaftspläne nennt.",
    nicht_gezeigt=[
        "<strong>Beträge:</strong> Zuschüsse und Kosten stehen in den Dokumenten der Vorlagen, nicht in den Daten des "
        "Ratsinformationssystems; die Seite nennt keine Beträge und keine Haushaltsdaten.",
        "<strong>Keine Verortung auf Hausnummern:</strong> Örtliche Vorgänge stehen nach Stadtbezirk; Orte zeigt die "
        "Karte. Titel stehen wie im Ratsinformationssystem, bei Vorlagen aus der Einwohnerschaft (etwa Eingaben nach "
        "§ 24 GO NRW) ohne Hausnummer.",
        "<strong>Personalien und Sitzungsorganisation:</strong> Wahlen, Berufungen, Besetzungen von Beiräten und Jurys, "
        "Bestellungen von Mitgliedern und Schriftführungen, Benennungen, Ehrungen, Sitzungskalender und "
        "Niederschriften ordnet die Seite keinem Strang zu, auch wenn der Titel einen der beiden Ausschüsse nennt.",
        "<strong>Vorlagen vieler Ausschüsse:</strong> Beraten mehr als drei Ausschüsse eine Vorlage, genügt die Beratung "
        "im Ausschuss Kunst und Kultur oder im Sportausschuss allein nicht; die Vorlage steht dann nur mit einem Wort "
        "zu Kultur oder Sport im Titel oder als Folgevorlage hier.",
        "<strong>Betriebsausschüsse:</strong> Beratungen in den Betriebsausschüssen der Bühnen, der Museen und des "
        "Orchesters sind kein Beleg; dort zählen nur Wörter im Titel.",
        "<strong>Nichtöffentliche Beratungen.</strong>",
        "<strong>Federführende Dienststelle:</strong> Sie steht in den Kölner Daten des Ratsinformationssystems nicht.",
        "<strong>Vorlagen nur in Bezirksvertretungen</strong> ohne Wort zu Kultur oder Sport im Titel.",
        "<strong>Inhalte der Dokumente:</strong> keine Zitate und keine Auszüge.",
        "<strong>Namen von Personen.</strong>",
    ],
    # Prüfbogen (tools/themen_pruefbogen.py): 14 Vorlagen aus den Strängen (im Strang „weitere“ davon eine nur über das
    # Gremium), 2 Folgevorlagen und 4 nicht zugeordnete mit Wort zu Kultur oder Sport im Titel oder Beratung in einem der
    # beiden Ausschüsse (Gegenprobe): zusammen 20
    stichprobe_je_strang={"museen": 3, "buehnen": 3, "kunst": 2, "bibliotheken": 1, "sport": 3, "weitere": 2},
    stichprobe_nur_gremium=1,
    stichprobe_folge=2,
    stichprobe_ohne=4,
    kandidat=re.compile(r"Kultur|Kunst|Museum|Theater|Musik|Denkmal|Archiv|Bibliothek|Sport|Bad\b|Bäder|Schwimm|Halle|"
                        r"Verein|Veranstaltung|Festival|Brauchtum", re.I),
    farben=("#6d28d9", "#7c3aed", "#db2777"),  # Übersicht thema/: Schrift, Verlauf (wie die Kulturseite der Vorlage)
    symbol='<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>',
)
