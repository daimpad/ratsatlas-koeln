"""Themenseite „Soziales, Wohnen und Gesundheit“ (thema/soziales-wohnen-und-gesundheit/) nach den Entscheidungen vom
27.11.2026; Prüfbogen an echten Vorlagen im Gespräch am 27.11.2026 (tools/themen_pruefbogen.py; Ergebnis in
pruefung_text, Regeln unverändert), freigegeben am 27.11.2026 (config.THEMENSEITEN_FREIGEGEBEN).

Zuordnung wie bei Verkehr (dossier.zuordnen) nur über die Beratung im Ausschuss Soziales, Gesundheit, Seniorinnen und
Senioren (Gremium-Tor: Gruppe „ausschuss“ und § 20 der Zuständigkeitsordnung, Kennung zur Laufzeit; nur bei Vorlagen,
die höchstens drei Ausschüsse beraten), Wörter im Titel und Folgevorlagen; Zeitraum ab Beginn der Wahlperiode. Wohnen nur
über Wörter im Titel: Der Ausschuss für Bauen und Wohnen (§ 9) gehört zu „Bauen und Stadtentwicklung“ und öffnet hier kein
Tor; die Wortliste zum Wohnen nennt Wohnraum, Mieten und geförderten Wohnungsbau, nicht Bauleitplanung („Wohnungsbau-
Turbo“, Bebauungspläne). Namen von Ausschüssen im Titel („Ausschuss Soziales, Gesundheit, Seniorinnen und Senioren“,
„Ausschuss für Bauen und Wohnen“) treffen kein Wort. Datenschutz: keine Angaben über einzelne Klientinnen und Klienten;
Titel stehen wie auf der übrigen Seite.
Farben und Symbol wie die Seite „Soziales“ in daimpad/ratsatlas-bonn (nur Gestaltung)."""
import re

from ..dossier import TOR, Auswahl, Regel, Thema
from ..topics import THEMES
from .bildung import ORGA, TOR_FREMD, VERKEHR_VORRANG
from .verkehr import PERSONALIEN

# Maßnahmen des Verkehrs (Parken, Querungen, Haltestellen und Ähnliches, bildung.VERKEHR_VORRANG) gehören zu „Verkehr und
# Mobilität“, auch wenn der Titel Barrierefreiheit, Senioren oder Pflegedienste nennt
AUSSCHLUSS = re.compile(PERSONALIEN + "|" + ORGA + "|" + VERKEHR_VORRANG, re.I)

# Wohnen und Mieten: Wohnraum, Mieten, geförderter und bezahlbarer Wohnungsbau, Belegungsbindungen, Wohnraumschutz und
# Zweckentfremdung, Wohnungsmarkt und Wohnungsnot (nicht Anmietung durch die Stadt, Mietwagen, Mietsysteme, Mietverträge;
# nicht „Wohnen“ im Namen des Ausschusses für Bauen und Wohnen)
WOHNEN = re.compile(r"Wohnraum|(?<![\w-])Mieten(?![\w-])|Mietpreis|Mietwucher|Mietspiegel|Mieterschutz|Mieterhöhung|"
                    r"Angebotsmieten|Mietwohnung|(?<![\w-])Mieter(?:innen)?(?![\w-])|Miet-Mafia|Vermieter|"
                    r"[Gg]eförderte[nrm]? Wohn|[Bb]ezahlbar(?:e[nrm]?)? (?:Bauen und )?Wohn|[Gg]enossenschaftliche[nrm]? Wohn|"
                    r"Sozialwohnung|I-Wohnen|[Ll]eerstehende[nr]? Wohnungen|Wohnungen der|Wohnraumförderung|Belegungs\w*|"
                    r"Belegrecht\w*|Zweckentfremdung|Wohnungsnot|Wohnungsmarkt|Wohnungsleerst|Wohnungsangebot|"
                    r"Wohnungsbestand|Wohnungspolitik|Wohnungswesen|Wohnungssituation|Wohnsituation|Wohngeld|"
                    r"Wohnberechtigungsschein|Wohngenossenschaft|Wohnungsgenossenschaft|Wohnungsbaugesellschaft|"
                    r"Wohnungsgesellschaft|Wohnformen|Wohnheim|(?<!Bauen und )(?<![\w-])Wohnen(?![\w-])")
# Wohnungslosigkeit, Unterbringung und Geflüchtete (Obdachlose, Notschlafstellen, Unterkünfte; „Unterbringung“ nur von
# Menschen, nicht etwa einer Feuerwache)
UNTERBRINGUNG = re.compile(r"Obdach|Wohnungslos|Notschlaf|Notunterk|Einfachhotel|Unterbringungs\w|"
                           r"städtische[nr]? Unterbringung|"
                           r"Unterbringung(?= (?:von |und Betreuung (?:von )?)?(?:Geflüchtet|obdach|wohnungslos|Menschen))|"
                           r"(?<!Kosten der )Unterkunft|Unterkünft|"
                           r"Großunterkunft|Flüchtlingsunterk|Geflüchtet|Flüchtling|Asyl|Leichtbauhalle|Wohncontainer|"
                           r"Winterhilfe|Kältehilfe|Auszugsmanagement", re.I)
# Gesundheit, Pflege und Sucht (nicht „Gesundheit“ im Namen des Ausschusses; Pflege nur als Pflege von Menschen, nicht
# Grün-, Denkmal-, Landschafts- oder Objektpflege, nicht Pflegekinder und Pflegefamilien, die zu „Kinder“ gehören)
GESUNDHEIT = re.compile(r"(?<!Soziales, )(?<!Klima, )(?<![\w-])Gesundheit\w*|(?<=[a-zäöüß])gesundheit\w*|Frauen-gesundheit|"
                        r"Krankenh|Kranken(?:schein|kasse|versicherung|pflege|haus)|Suchtkrank|Kinderklinik|Kliniken|"
                        r"(?<![\w-])Klinik|-Klinik|Rehabilitationsklinik|(?<![\w-])Pflege(?:heim|dienst|einrichtung|"
                        r"bedürftig|kräfte|stützpunkt|beratung|platz|plätze|infrastruktur|bedarf|planung|kosten|"
                        r"versicherung|reform|stufe|wohn|konferenz|kasse)\w*|Altenpflege|Kurzzeitpflege|"
                        r"(?<![\w-])Tagespflege(?!person)|(?<![\w-])Sucht\w*|Drogen(?!depot|handel|deal|kriminal)\w*|"
                        r"Crack|Substitution\w*|Konsumraum|"
                        r"(?<![\w-])DKR(?![\w-])|(?<![\w-])HIV|(?<![\w-])Aids|(?<![\w-])AIDS|Impf\w*|Hebamme|"
                        r"Beleghebamme|Hospiz|[Pp]sychiatr|[Pp]sychotherap|[Pp]sychisch|PsychKG|Medizin|medizinisch|"
                        r"[Ää]rztlich|Ärzt|Notfallversorgung(?! mit Menstruation)|Ersthelfer|Hitzeschutz|"
                        r"Hitzeaktionsplan|Hitzetelefon|"
                        r"Schwangerschaft|Verhütung|Heimaufsicht|WTG-Behörde|Infektion|Desinfekt|Pandemie|"
                        r"Gesundheitsamt|Gesundheitskonferenz|Krankenschein|Patient")
# Seniorinnen, Senioren und Menschen mit Behinderung (nicht im Namen des Ausschusses; nicht Behindertenparkplätze, die
# zu Verkehr gehören, nicht Verkehrsbehinderung und andere Behinderungen von Vorhaben, nur „mit“, „ohne“ oder „Grad
# der“ Behinderung; nicht „inklusive“ im Sinn von einschließlich)
SENIOREN = re.compile(r"(?<!Gesundheit, )(?<!Gesundheit,  )(?<!Seniorinnen und )(?<!Seniorinnen und  )"
                      r"(?<!Soziales, )(?<![\w-])Senior(?!enweg)\w*|(?<=[a-zäöüß-])[Ss]enior\w*|Altenarbeit|Altenhilfe|Altenbericht|"
                      r"Älterer? Menschen|ältere[rn]? Menschen|Hochaltrig|(?:mit|ohne|Grades? der) Behinderung\w*|"
                      r"(?<![\w-])Behindert(?!enpark)\w*|Schwerbehindert|Inklusion\w*|[Ii]nklusive[nrms]? Wohn|"
                      r"Gehörlos|Gebärdensprache|"
                      r"Blindenleit|Leichte Sprache|Einfache Sprache|Barrierefreiheit")
# Armut, Grundsicherung und Arbeit
ARMUT = re.compile(r"Grundsicherung|Bürgergeld|Sozialhilfe|Sozialleistung|Sozialstaat|Jobcenter|Köln-?Pass|"
                   r"(?<![\w-])Armut|\w+armut|Lebenslagenbericht|Erwerbslos|Arbeitslos|Langzeitarbeitslos|"
                   r"Beschäftigungsförderung|Beschäftigungsfähigkeit|KomProArBeit|Schuldnerberatung|Überschuldung|"
                   r"Bildungs- und Teilhabe|Kosten der Unterkunft|(?<![\w-])Tafel|Sozialticket|Existenzsicherung")
# Weitere: Sozial- (nicht im Namen des Ausschusses, nicht Schulsozialarbeit, nicht sozialindiziert, nicht
# Nationalsozialismus), Selbsthilfe, Bürgerhäuser und Bürgerzentren, Gemeinwesenarbeit, Lebenswerte Veedel,
# Betreuungsvereine und Betreuungsbehörde (rechtliche Betreuung), Stadtteilmütter, Verbraucherberatung
WEITERE = re.compile(r"(?<![\w-])[Ss]ozial(?!es, Gesundheit|es,  Gesundheit|indiz|index|e Entwicklung)\w*|Selbsthilfe|"
                     r"Bürgerh[aä]us|Bürgerzentr|Gemeinwesen|Lebenswerte Veedel|Betreuungsverein|Betreuungsbehörde|"
                     r"Stadtteilmütter|Verbraucherberatung|Verbraucherzentrale|Seniorennetzwerk")
# nur über das Gremium nie: Haushalt und Wirtschaftspläne, Bestellung und Geschäftsordnung wie bei Verkehr, dazu
# Bauleitplanung (Bebauungs- und Flächennutzungspläne gehören zu „Bauen und Stadtentwicklung“) und
# bildung.TOR_FREMD (Themen anderer Seiten)
TOR_AUSSCHLUSS = re.compile(r"Haushalt|Stellenplan|Jahresabschluss|Wirtschaftsplan|Beteiligungsbericht|"
                            r"Geschäftsordnung|Bestellung|Bebauungsplan|Flächennutzungsplan|(?<![\w-])FNP(?![\w-])|"
                            + TOR_FREMD, re.I)

SOZIALAUSSCHUSS = Auswahl(gruppe="ausschuss", paragraf=20)   # Ausschuss Soziales, Gesundheit, Seniorinnen und Senioren
HAUPT = Auswahl(gruppe="ausschuss", paragraf=7)
RAT = Auswahl(gruppe="rat")
BV = Auswahl(gruppe="bezirksvertretung")

THEMA = Thema(
    key="soziales",
    pfad="thema/soziales-wohnen-und-gesundheit/",
    titel=dict(THEMES)["soziales"],
    lead="Welche Vorlagen betreffen Wohnen und Mieten, Wohnungslosigkeit und Unterbringung, Gesundheit und Pflege, "
         "Seniorinnen und Senioren, Menschen mit Behinderung sowie Armut und Grundsicherung in Köln? Diese Seite ordnet "
         "Vorlagen aus dem Ratsinformationssystem der Stadt seit Beginn der Wahlperiode ({seit}) und zeigt, wo die "
         "Verfahren stehen und wann darüber beraten wird.",
    seo_text="Soziales, Wohnen und Gesundheit in Köln: {vorlagen} aus dem Ratsinformationssystem zu Wohnen und Mieten, "
             "Unterbringung, Gesundheit, Senioren, Inklusion und Grundsicherung, mit den nächsten Sitzungen.",
    straenge=[
        ("wohnen", "Wohnen und Mieten",
         "Der Titel nennt Wohnraum, Mieten, geförderten, bezahlbaren oder genossenschaftlichen Wohnungsbau, "
         "Sozialwohnungen, Belegungsbindungen, Zweckentfremdung, Wohnungsnot, Wohnungsmarkt, leerstehende Wohnungen, "
         "Wohngeld, Wohnheime oder Wohnen (nicht im Namen des Ausschusses für Bauen und Wohnen), aber kein Wort der "
         "Stränge zu Unterbringung und zu Armut"),
        ("unterbringung", "Wohnungslosigkeit, Unterbringung und Geflüchtete",
         "Der Titel nennt Obdachlosigkeit, Wohnungslosigkeit, Notschlafstellen, Einfachhotels, die Unterbringung von "
         "Menschen, Unterkünfte (nicht Kosten der Unterkunft), Geflüchtete, Flüchtlinge oder Asyl"),
        ("gesundheit", "Gesundheit, Pflege und Sucht",
         "Der Titel nennt Gesundheit (nicht im Namen des Ausschusses), Gesundheitsamt, Krankenhaus, Kliniken, Pflege von "
         "Menschen (Pflegeheim, Pflegedienst und Ähnliches), Sucht, Drogen, Substitution, HIV, Impfungen, Hebammen, "
         "Psychiatrie, medizinische Versorgung, Notfallversorgung, Hitzeschutz oder Schwangerschaft, aber keines der "
         "Wörter der Stränge zu Unterbringung, Armut und Wohnen"),
        ("senioren", "Seniorinnen, Senioren und Menschen mit Behinderung",
         "Der Titel nennt Seniorinnen und Senioren (nicht im Namen des Ausschusses), Altenarbeit, ältere Menschen, "
         "Menschen mit Behinderung, Inklusion, Gebärdensprache, Leichte oder Einfache Sprache oder Barrierefreiheit, "
         "aber keines der Wörter der Stränge zu Unterbringung, Armut, Wohnen und Gesundheit"),
        ("armut", "Armut, Grundsicherung und Arbeit",
         "Der Titel nennt Grundsicherung, Bürgergeld, Sozialhilfe, Sozialleistungen, Jobcenter, Köln-Pass, Armut, "
         "Lebenslagenbericht, Erwerbs- oder Arbeitslosigkeit, Beschäftigungsförderung, Schuldnerberatung, das Bildungs- "
         "und Teilhabepaket oder Kosten der Unterkunft, aber kein Wort zu Wohnungslosigkeit und Unterbringung"),
        ("weitere", "Weitere Vorlagen zu Soziales, Wohnen und Gesundheit",
         "Der Titel nennt Soziales (nicht im Namen des Ausschusses), Selbsthilfe, Bürgerhäuser und Bürgerzentren, "
         "Gemeinwesenarbeit, Lebenswerte Veedel, Betreuungsvereine oder Verbraucherberatung, aber keines der Wörter der "
         "anderen Stränge; dazu Vorlagen mit Beratung im Ausschuss Soziales, Gesundheit, Seniorinnen und Senioren, die "
         "höchstens drei Ausschüsse beraten, ohne passendes Wort und nicht zu Haushalt, Wirtschaftsplänen, "
         "Bauleitplanung oder Themen anderer Seiten (etwa Integration und Aufenthalt, Vielfalt und Antidiskriminierung, "
         "Bevölkerungsstatistik, Feuerwehr und Rettungsdienst); nach Stadtbezirk"),
    ],
    regeln=[
        Regel("unterbringung", titel=UNTERBRINGUNG),
        Regel("armut", titel=ARMUT),
        Regel("wohnen", titel=WOHNEN),
        Regel("gesundheit", titel=GESUNDHEIT),
        Regel("senioren", titel=SENIOREN),
        Regel("weitere", titel=WEITERE),
        Regel("weitere", gremium_tor=True),
    ],
    ausschluss=AUSSCHLUSS,
    tor_ausschluss=TOR_AUSSCHLUSS,
    fachausschuss=SOZIALAUSSCHUSS,
    tor_hoechstens=3,
    tor_gremien=Auswahl(gruppe="ausschuss"),
    nach_bezirk=frozenset({"weitere"}),
    einklappen_ab=15,
    leer_ausblenden=frozenset({"wohnen", "unterbringung", "gesundheit", "senioren", "armut", "weitere"}),
    punkt_straenge=("wohnen", "unterbringung", "gesundheit", "senioren", "armut", "weitere"),
    punkt_gremien=(RAT, HAUPT, SOZIALAUSSCHUSS),
    punkt_text="im Rat, im Hauptausschuss oder im Ausschuss Soziales, Gesundheit, Seniorinnen und Senioren",
    bahnen=[("bv", "Bezirks\u00advertretungen"), (TOR, ""), ("fach", "andere Ausschüsse und Gremien"),
            ("rat", "Haupt\u00adausschuss und Rat")],
    bahn_regeln=(("bv", BV), ("rat", RAT), ("rat", HAUPT)),
    sitzungs_gremien=(SOZIALAUSSCHUSS, HAUPT, RAT, BV),
    sitzungen_text="Die nächste Sitzung des Ausschusses Soziales, Gesundheit, Seniorinnen und Senioren, des "
                   "Hauptausschusses, des Rates und jeder Bezirksvertretung laut Sitzungskalender der Stadt.",
    karten_links=(("ebene", "sozialraeume", "Sozialräume"), ("ebene", "lebenswerte_veedel", "Lebenswerte Veedel"),
                  ("ebene", "baupotenziale", "Wohnbaupotenziale"),
                  ("gremium", None, "Vorlagen des Ausschusses Soziales, Gesundheit, Seniorinnen und Senioren")),
    hinweis="Zuordnung zu den Strängen abgeleitet: feste Regeln aus der Beratung im Ausschuss Soziales, Gesundheit, "
            "Seniorinnen und Senioren, Wörtern im Titel und Folgevorlagen, je Vorlage mit Grund; keine Zitate",
    bild_titel="Zeitleiste: Soziales, Wohnen und Gesundheit in Bezirksvertretungen, Ausschuss Soziales, Gesundheit, "
               "Seniorinnen und Senioren, Hauptausschuss und Rat",
    feed_text="zu Soziales, Wohnen und Gesundheit",
    pruefung_text="Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von "
                  "Hand bestätigt: 15 passend, 1 nicht beurteilbar; in der Gegenprobe fehlte keine von 3 "
                  "beurteilbaren); die Regeln blieben unverändert.",
    pruefung_datum="2026-11-27",
    methode="Feste Regeln in dieser Reihenfolge: Ausschluss (Personalien wie Wahlen, Benennungen und Bestellungen von "
            "Personen, Sitzungsorganisation, Maßnahmen des Verkehrs wie Parken, Querungen und Haltestellen), Zeitraum, "
            "Folgevorlagen, Wörter im Titel je Strang (Unterbringung, dann Armut und Grundsicherung, dann Wohnen, "
            "Gesundheit, Senioren und Inklusion, weitere), zuletzt die Beratung im Ausschuss Soziales, Gesundheit, "
            "Seniorinnen und Senioren allein, aber nur, wenn höchstens drei Ausschüsse die Vorlage beraten und der "
            "Titel weder Haushalt, Wirtschaftspläne und Bauleitplanung noch Themen anderer Seiten nennt. Wohnen nur über "
            "Wörter im Titel; der Ausschuss für Bauen und Wohnen öffnet kein Tor.",
    nicht_gezeigt=[
        "<strong>Beträge:</strong> Kosten von Maßnahmen und Leistungen stehen in den Dokumenten der Vorlagen, nicht in "
        "den Daten des Ratsinformationssystems; die Seite nennt keine Beträge und keine Haushaltsdaten.",
        "<strong>Keine Verortung auf Hausnummern:</strong> Örtliche Vorgänge stehen nach Stadtbezirk; Sozialräume zeigt "
        "die Karte. Titel stehen wie im Ratsinformationssystem, bei Vorlagen aus der Einwohnerschaft (etwa Eingaben nach "
        "§ 24 GO NRW) ohne Hausnummer.",
        "<strong>Angaben über einzelne Menschen</strong> (Klientinnen und Klienten, Patientinnen und Patienten, "
        "Untergebrachte): keine; die Seite zählt und ordnet nur Vorlagen.",
        "<strong>Personalien und Sitzungsorganisation:</strong> Wahlen, Besetzungen, Bestellungen, Benennungen, "
        "Rederecht, Sitzungskalender und Niederschriften ordnet die Seite keinem Strang zu, auch wenn der Titel den "
        "Ausschuss nennt.",
        "<strong>Bauleitplanung für Wohnungen</strong> (Bebauungspläne, „Wohnungsbau-Turbo“) steht auf der Seite "
        "„Bauen und Stadtentwicklung“; hier steht Wohnen nur mit einem Wort zu Wohnraum, Mieten oder gefördertem "
        "Wohnungsbau im Titel.",
        "<strong>Vorlagen vieler Ausschüsse:</strong> Beraten mehr als drei Ausschüsse eine Vorlage (etwa Berichte für "
        "die ganze Stadt), genügt die Beratung im Ausschuss allein nicht; die Vorlage steht dann nur mit einem "
        "passenden Wort im Titel oder als Folgevorlage hier.",
        "<strong>Vorlagen des Ausschusses zu Themen anderer Seiten</strong> (etwa Integration und Aufenthalt, Vielfalt "
        "und Antidiskriminierung, Bevölkerungsstatistik, Feuerwehr und Rettungsdienst) ohne passendes Wort im Titel; "
        "Maßnahmen des Verkehrs stehen auf der Seite „Verkehr und Mobilität“.",
        "<strong>Nichtöffentliche Beratungen.</strong>",
        "<strong>Federführende Dienststelle:</strong> Sie steht in den Kölner Daten des Ratsinformationssystems nicht.",
        "<strong>Vorlagen nur in Bezirksvertretungen</strong> ohne passendes Wort im Titel.",
        "<strong>Inhalte der Dokumente:</strong> keine Zitate und keine Auszüge.",
        "<strong>Namen von Personen.</strong>",
    ],
    # Prüfbogen: je inhaltlichem Strang 2, „weitere“ 4 (davon 2 nur über das Gremium), 2 Folgevorlagen, 4 Gegenproben
    stichprobe_je_strang={"wohnen": 2, "unterbringung": 2, "gesundheit": 2, "senioren": 2, "armut": 2, "weitere": 4},
    stichprobe_nur_gremium=2,
    stichprobe_folge=2,
    stichprobe_ohne=4,
    kandidat=re.compile(r"Sozial|Wohn|Miet|Gesund|Pflege|Senior|Armut|Obdach|Kranken|Behinder|Sucht|Unterbring|Klinik",
                        re.I),
    farben=("#86198f", "#a21caf", "#e879f9"),  # Übersicht thema/: Schrift, Verlauf
    symbol='<path d="M12 20s-7-4.4-7-9.6A4 4 0 0 1 12 8a4 4 0 0 1 7 2.4C19 15.6 12 20 12 20z"/><path d="M12 11v4M10 13h4"/>',
)
