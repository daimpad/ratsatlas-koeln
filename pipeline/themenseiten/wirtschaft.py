"""Themenseite „Wirtschaft und Finanzen“ (thema/wirtschaft-und-finanzen/) nach den Entscheidungen des Auftraggebers vom
27.11.2026 (Fachausschuss, Prüfbogen, Regeln); freigegeben am 27.11.2026 (config.THEMENSEITEN_FREIGEGEBEN).

Zuordnung wie bei „Verkehr und Mobilität“ (pipeline/themenseiten/verkehr.py) nur über
- die Beratung im Ausschuss für Wirtschaft und Digitalisierung (§ 23 der Zuständigkeitsordnung, Gruppe „ausschuss“ in
  gremien.json, Kennung zur Laufzeit; Gremium-Tor wie bei Verkehr, nur bei Vorlagen, die höchstens drei Ausschüsse
  beraten). Der Finanzausschuss (§ 11) öffnet kein Tor: Finanzen nur über Wörter im Titel. Rat, Hauptausschuss,
  Liegenschafts- und Rechnungsprüfungsausschuss, Betriebsausschüsse und Bezirksvertretungen öffnen kein Tor,
- Wörter im Titel (Wortlisten unten, in der Reihenfolge der Regeln geprüft; Haushalt und Wirtschaftspläne sind hier ein
  eigener Strang über Wörter im Titel) und
- Folgevorlagen über superordinated und subordinated (dossier.verfahren).
Nie über das abgeleitete Thema, die Federführung, relatedPaper oder Volltexte; Zeitraum ab Beginn der laufenden
Wahlperiode, auch für Folgevorlagen. Die Wortlisten sind am Datenpaket vom 26.11.2026 durchgesehen und geschärft (die
Treffer jeder Regel gelesen), mit erfundenen Titeln geprüft (tests/test_thema_wirtschaft.py) und am 27.11.2026 mit dem
Prüfbogen an echten Vorlagen (tools/themen_pruefbogen.py; Ergebnis in pruefung_text); danach sperren Wörter zum Verkehr
das Gremium-Tor (TOR_AUSSCHLUSS, Entscheidung A). Farben und Symbol wie die Wirtschaftsseite in daimpad/ratsatlas-bonn
(nur Gestaltung)."""
import re

from ..dossier import TOR, Auswahl, Regel, Thema
from ..topics import THEMES
from .kultur import AUSSCHLUSS
from . import verkehr
from .bauen import VERKEHR_WOERTER
from .verkehr import BV, HAUPT, RAT

# Ausschluss vor allen Regeln wie bei Kultur und Sport (kultur.AUSSCHLUSS: Personalien und Sitzungsorganisation nach
# verkehr.PERSONALIEN, also auch Wahlen, Entsendungen und Bestellungen in Aufsichtsräte und Gesellschafterversammlungen,
# dazu Benennungen, Ehrungen, Berufungen, Besetzungen, Mitgliederwechsel, Sondersitzungen und Aufzeichnungen der
# Sitzungen)

# Haushalt, Wirtschaftspläne und Jahresabschlüsse. „Haushalt“ am Wortanfang (nicht Wasserhaushalt, Privathaushalte), nicht
# Haushalte als Wohnungen, Haushaltshilfe, Haushaltsjahr (Zeitangabe etwa in Förderungen und Bauvorhaben) und
# Haushaltsmittel für eine einzelne Sache (Bereitstellung, Vergabe); die Festsetzung oder Festlegung der
# Haushaltsmittel einer Bezirksvertretung gehört dazu
HAUSHALT = re.compile(r"(?<![\w-])Haushalt(?!e\b|en\b|shilfe|s?jahr|smittel|s-? und)|"
                      r"(?:Festsetzung|Festlegung)\s+(?:der\s+)?\S*\s*Haushaltsmittel|Nachtragshaushalt|Doppelhaushalt|"
                      r"[Üü]berplanmäßig|[Aa]ußerplanmäßig|Mehraufwendung|Mehrauszahlung|Jahresabschl|Gesamtabschl|"
                      r"Wirtschaftsplan|Wirtschaftspläne|Finanzplan|Ermächtigungsübertrag|Stellenplan|Eröffnungsbilanz|"
                      r"Kreditermächtigung|Liquiditätskredit", re.I)
# Steuern, Gebühren, Entgelte und Beiträge. „Steuer“ am Wortanfang (nicht Steuerung, steuern) oder als Grund-, Gewerbe-,
# Hunde-, Vergnügung-, Zweitwohnung-, Beherbergung-, Verpackung-, Wett- oder Spielgerätesteuer
ABGABEN = re.compile(r"(?<![\w-])Steuer(?!ung|n\b|t\b|ungs|gruppe|kreis|elemente)|"
                     r"(?:Grund|Gewerbe|Hunde|Vergnügung|Zweitwohnung|Beherbergung|Verpackung|Wett|Spielgeräte)s?steuer|"
                     r"Hebesatz|Hebesätze|Gebühr|Entgelt|Kulturförderabgabe|Abgabensatzung|Kommunalabgaben|"
                     r"Grundbesitzabgaben|Erschließungsbeitr|Straßenbaubeitr|Beitragssatzung|Elternbeitr", re.I)
# Städtische Unternehmen und Beteiligungen: Beteiligungsbericht und Ähnliches, Stadtwerke, Gesellschaftsrecht,
# Eigenbetriebe, Kapital, Bürgschaften, Sparkasse (nicht die Straße „An der Sparkasse“, Spenden der Sparkasse und den
# Sparkassenbus); GmbH, AG oder KG nur zusammen mit einem Wort zur Gesellschaft (UNTERNEHMEN_BEZUG), also nicht etwa
# Zuschüsse an eine gGmbH
UNTERNEHMEN = re.compile(r"Beteiligungsbericht|Beteiligungsgesellschaft|Beteiligungsmanagement|Beteiligungsverwaltung|"
                         r"Beteiligungsunternehmen|Unternehmensbeteiligung|[Kk]ommunalen? Unternehmen|"
                         r"[Ss]tädtischen? Unternehmen|Stadtwerke|(?<![\w-])SWK(?![\w-])|Gesellschafterversammlung|"
                         r"Gesellschaftervertrag|Gesellschaftsvertrag|Gesellschafterbeschluss|Kapitalerhöhung|"
                         r"Kapitaleinlage|Stammkapital|Eigenbetrieb|eigenbetriebsähnlich|Anstalt des öffentlichen Rechts|"
                         r"(?<![\w-])AöR(?![\w-])|Betrauungsakt|Bürgschaft|Gewinnabführung|Verlustausgleich|"
                         r"(?<!An der )(?<!Geldspenden )Sparkasse(?!nbus)|Koelnmesse", re.I)
RECHTSFORM = re.compile(r"(?<![\w-])g?GmbH(?![\w-])|(?<![\w-])AG(?![\w-])|(?<![\w-])KG(?![\w-])")
UNTERNEHMEN_BEZUG = re.compile(r"Gründung|Satzung|Gesellschaft(?!lich)|Beteiligung|Anteil|Kapital|Verschmelzung|"
                               r"Umwandlung|Fusion|Liquidation|Auflösung|Erwerb|Veräußerung|Beitritt|Austritt", re.I)
# Digitalisierung (Teil der Zuständigkeit des Ausschusses für Wirtschaft und Digitalisierung). Nicht der Name des
# Ausschusses selbst („aus der Sitzung des Ausschusses für Wirtschaft und Digitalisierung“), nicht das Digitale
# Berichtswesen (dossier.BERICHTSWESEN), digitale Spiele und digitale Geräte; „IT“ nur groß und als eigenes Wort (nicht
# IT.NRW, das Statistische Landesamt)
DIGITAL = re.compile(r"(?<!Wirtschaft und )Digitalisierung|"
                     r"(?<![\w-])[Dd]igital(?:e|en|er|es)?(?! Berichtswesen| Spiele| Geräte)(?![\w-])|Digitalstrategie|"
                     r"Breitband|Glasfaser|W-?LAN|(?<![\w-])5G(?![\w-])|Smart City|Open Data|Offene Daten|E-Government|"
                     r"Onlinezugangsgesetz|(?<![\w-])OZG(?![\w-])|IT-(?:Sicherheit|Infrastruktur|Ausstattung|Dienst|"
                     r"Strategie|Projekt|Bereich)|(?<![\w-])(?-i:IT)(?![\w.-])|Informationstechnik|Rechenzentrum|Cyber|"
                     r"[Kk]ünstliche[rn]? Intelligenz|(?<![\w-])KI(?![\w-])|"
                     r"Online-?(?:dienst|antrag|portal|service|terminvergabe)|Software|(?<![\w-])SAP(?![\w-])|"
                     r"Microsoft|Registermodernisierung|Ratsinformationssystem", re.I)
# Wirtschaftsförderung, Handel, Tourismus und Arbeit. „Handel“ als eigenes Wort (nicht handeln, Handlung); Märkte nur
# als Wochen-, Weihnachts-, Abend-, Feierabend-, Bauern-, Floh- und Trödelmärkte, Großmarkt (nicht „am Großmarkt“ als
# Ortsangabe) und Marktwesen, nicht Neumarkt, Heumarkt, Alter Markt; „Messe“ als eigenes Wort (nicht messen, Messung);
# Leerstand nur von Läden und Gewerbe (nicht Wohnungen); Handwerk nicht im Namen des Handwerkerinnenhauses (Verein der
# Jugendhilfe); nicht die Straße „Im Gewerbegebiet Pesch“
WIRTSCHAFT = re.compile(r"Wirtschaftsförderung|Wirtschaftsstandort|Wirtschaftsfläche|KölnBusiness|"
                        r"(?<!Im )Gewerbegebiet|Gewerbefläche|Gewerbepark|Gewerbehof|Gewerbetreibend|Gewerbe- und|"
                        r"Industriegebiet|Industriefläche|(?<![\w-])Industrie(?![\w-])|Einzelhandel|Großhandel|"
                        r"Onlinehandel|(?<![\w-])Handels?(?![\w-])|Handwerk(?!erinnenhaus)|Wochenm[aä]rkt|"
                        r"Weihnachtsm[aä]rkt|(?:Abend|Feierabend|Bauern|Floh|Trödel)m[aä]rkt|"
                        r"(?<!am )Großmarkt(?!gelände|halle)|Frische- und Ernährungszentrum|Marktwesen|Marktsatzung|"
                        r"verkaufsoffen|Ladenöffnung|Verkaufsstellen an Sonntagen|Tourismus|[Tt]ouristisch|"
                        r"(?<![\w-])(?<!Bettelns in )Gastronomie|(?<!Bettelns in )Außengastronomie|"
                        r"(?<![\w-])Messe(?:n|gelände|halle)?(?![\w-])|Kongress|Start-?[Uu]ps?|Gründer|Existenzgründ|"
                        r"Fachkräfte|Arbeitsmarkt|Beschäftigungsförderung|Beschäftigungsentwicklung|Branchenprofil|"
                        r"Branchenstruktur|Kreativwirtschaft|Medienstandort|Ladenleerstand|Leerstandsmanagement|"
                        r"Gewerbeleerstand", re.I)
# weitere: Wirtschaft am Wortanfang (nicht Wirtschaftsweg, Wirtschaftlichkeit, Abfall-, Wasser-, Forst-, Land- oder
# Gebäudewirtschaft und nicht der Name des Ausschusses für Wirtschaft und Digitalisierung), Finanzen, Finanzlage,
# Kämmerei, Cash Pool
WEITERE = re.compile(r"(?<![\w-])(?<!Ausschuss für )(?<!Ausschusses für )(?<!Ausschus für )"
                     r"[Ww]irtschaft(?!sweg|lichkeit)|(?<![\w-])Finanzen|Finanzlage|Finanzsituation|Kämmerei|Cash ?Pool",
                     re.I)

# Gremium-Tor nie: Haushalt und Wirtschaftspläne, Geschäftsordnung, Bestellung (verkehr.TOR_AUSSCHLUSS; Haushalt und
# Wirtschaftspläne stehen ohnehin über Wörter im Strang „haushalt“) und, seit dem Prüfbogen vom 27.11.2026
# (Entscheidung A), Wörter zum Verkehr: die Wörter der Stränge von Verkehr und Mobilität (bauen.VERKEHR_WOERTER, also
# auch Ladesäulen, Ladeinfrastruktur, Ladezonen und Parken), dazu Verkehr in jeder Zusammensetzung (Adventsverkehr; nicht
# Zahlungs-, Geschäfts-, Kapital-, Waren-, Daten-, Rechts- und Schriftverkehr), Baustellen und Ladebordsteine. Mit einem
# Wort zur Wirtschaft im Titel bleiben solche Vorlagen über die Wortregeln hier
TOR_VERKEHR = re.compile(r"(?<!zahlungs)(?<!geschäfts)(?<!kapital)(?<!waren)(?<!daten)(?<!rechts)(?<!schrift)verkehr|"
                         r"Baustelle|Ladebordstein|(?<![\w-])Lade(?:punkt|möglichkeit|zone|säule|station)|"
                         r"(?<![\w-])Laden\s+von\s+(?:E-|Elektro)", re.I)
TOR_AUSSCHLUSS = re.compile(f"(?i:{verkehr.TOR_AUSSCHLUSS.pattern})|{VERKEHR_WOERTER}|(?i:{TOR_VERKEHR.pattern})")

WIRTSCHAFTSAUSSCHUSS = Auswahl(gruppe="ausschuss", paragraf=23)   # Ausschuss für Wirtschaft und Digitalisierung, § 23
FINANZ = Auswahl(gruppe="ausschuss", paragraf=11)                 # Finanzausschuss, § 11: nur Sitzungen, kein Tor

THEMA = Thema(
    key="wirtschaft",
    pfad="thema/wirtschaft-und-finanzen/",
    titel=dict(THEMES)["wirtschaft"],
    lead="Welche Vorlagen betreffen den Haushalt, Steuern und Gebühren, städtische Unternehmen, Digitalisierung sowie "
         "Wirtschaftsförderung, Handel und Tourismus in Köln? Diese Seite ordnet Vorlagen aus dem "
         "Ratsinformationssystem der Stadt seit Beginn der Wahlperiode ({seit}) und zeigt, wo die Verfahren stehen und "
         "wann darüber beraten wird.",
    seo_text="Wirtschaft und Finanzen in Köln: {vorlagen} aus dem Ratsinformationssystem zu Haushalt, Steuern und "
             "Gebühren, städtischen Unternehmen, Digitalisierung, Wirtschaftsförderung, Handel und Tourismus, mit den "
             "nächsten Sitzungen.",
    straenge=[
        ("haushalt", "Haushalt, Wirtschaftspläne und Jahresabschlüsse",
         "Der Titel nennt den Haushalt (etwa Haushaltsplan, Haushaltssatzung, Haushaltssperre, Nachtragshaushalt; nicht "
         "Haushaltsjahr, Haushaltsmittel für eine einzelne Sache und Haushalte als Wohnungen), über- oder "
         "außerplanmäßige Aufwendungen, Mehraufwendungen, Jahresabschluss, Gesamtabschluss, Wirtschaftsplan, "
         "Finanzplanung, Ermächtigungsübertragung oder Stellenplan"),
        ("abgaben", "Steuern, Gebühren und Entgelte",
         "Der Titel nennt eine Steuer (nicht Steuerung), Hebesätze, Gebühren, Entgelte, die Kulturförderabgabe, "
         "Abgaben- oder Beitragssatzungen, Erschließungs-, Straßenbau- oder Elternbeiträge, aber keines der Wörter zum "
         "Haushalt"),
        ("unternehmen", "Städtische Unternehmen und Beteiligungen",
         "Der Titel nennt Beteiligungsbericht, Beteiligungsgesellschaften, städtische oder kommunale Unternehmen, "
         "Stadtwerke, Gesellschafterversammlung, Gesellschaftsvertrag, Kapitalerhöhung, Eigenbetrieb oder "
         "eigenbetriebsähnliche Einrichtung, Anstalt des öffentlichen Rechts, Betrauungsakt, Bürgschaft, Sparkasse oder "
         "Koelnmesse, oder eine GmbH, AG oder KG zusammen mit Gründung, Satzung, Gesellschaft, Beteiligung, Anteilen, "
         "Kapital oder Liquidation, aber keines der Wörter der Stränge davor"),
        ("digital", "Digitalisierung",
         "Der Titel nennt Digitalisierung (nicht nur den Namen des Ausschusses für Wirtschaft und Digitalisierung), "
         "digital, Breitband, Glasfaser, WLAN, Smart City, Open Data, E-Government, Onlinezugangsgesetz, IT, "
         "IT-Sicherheit, Rechenzentrum, Cyber, künstliche Intelligenz, Software, Onlinedienste oder das "
         "Ratsinformationssystem, aber keines der Wörter der Stränge davor"),
        ("wirtschaft", "Wirtschaftsförderung, Handel und Tourismus",
         "Der Titel nennt Wirtschaftsförderung, Wirtschaftsstandort, KölnBusiness, Gewerbe- oder Industriegebiete, "
         "Handel und Einzelhandel, Handwerk, Wochen-, Weihnachts-, Abend- oder Trödelmärkte, den Großmarkt, "
         "Ladenöffnung an Sonntagen, Tourismus, Gastronomie, Messe, Kongress, Start-ups, Gründerinnen und Gründer, "
         "Fachkräfte, Arbeitsmarkt, Beschäftigung und Branchen, Kreativwirtschaft oder Ladenleerstand, aber keines der "
         "Wörter der Stränge davor"),
        ("weitere", "Weitere Vorlagen zu Wirtschaft und Finanzen",
         "Der Titel nennt Wirtschaft (nicht Wirtschaftswege, Wirtschaftlichkeit und nicht nur den Namen des "
         "Ausschusses), Finanzen, Finanzlage, Kämmerei oder Cash Pool, aber keines der Wörter der anderen Stränge; dazu "
         "Vorlagen mit Beratung im Ausschuss für Wirtschaft und Digitalisierung ohne passendes Wort, wenn höchstens "
         "drei Ausschüsse sie beraten und der Titel keine Geschäftsordnung, keine Bestellung und kein Wort zum Verkehr "
         "nennt (etwa Verkehr, Baustellen, Parken, Ladesäulen oder Ladebordsteine; die Beratung im Finanzausschuss "
         "allein genügt nie); nach Stadtbezirk"),
    ],
    regeln=[
        Regel("haushalt", titel=HAUSHALT),
        Regel("abgaben", titel=ABGABEN),
        Regel("unternehmen", titel=UNTERNEHMEN),
        Regel("unternehmen", titel=RECHTSFORM, bedingung=UNTERNEHMEN_BEZUG),
        Regel("digital", titel=DIGITAL),
        Regel("wirtschaft", titel=WIRTSCHAFT),
        Regel("weitere", titel=WEITERE),
        Regel("weitere", gremium_tor=True),
    ],
    ausschluss=AUSSCHLUSS,
    tor_ausschluss=TOR_AUSSCHLUSS,
    fachausschuss=WIRTSCHAFTSAUSSCHUSS,
    # Gremium-Tor nur bei höchstens drei beratenden Ausschüssen (wie Verkehr, Entscheidung 25.11.2026 (2))
    tor_hoechstens=3,
    tor_gremien=Auswahl(gruppe="ausschuss"),
    nach_bezirk=frozenset({"weitere"}),
    einklappen_ab=15,
    leer_ausblenden=frozenset({"haushalt", "abgaben", "unternehmen", "digital", "wirtschaft", "weitere"}),
    punkt_straenge=("haushalt", "abgaben", "unternehmen", "digital", "wirtschaft", "weitere"),
    # Punkte nur mit Beratung in Rat, Hauptausschuss oder im Ausschuss für Wirtschaft und Digitalisierung (nicht im
    # Finanzausschuss: er ist kein Tor-Ausschuss)
    punkt_gremien=(RAT, HAUPT, WIRTSCHAFTSAUSSCHUSS),
    punkt_text="im Rat, im Hauptausschuss oder im Ausschuss für Wirtschaft und Digitalisierung",
    bahnen=[("bv", "Bezirks\u00advertretungen"), (TOR, "Wirtschafts\u00adausschuss"),
            ("fach", "andere Ausschüsse und Gremien"), ("rat", "Haupt\u00adausschuss und Rat")],
    bahn_regeln=(("bv", BV), ("rat", RAT), ("rat", HAUPT)),
    # „Nächste Sitzungen“ und Kalender mit dem Finanzausschuss (Haushalt, Steuern und Gebühren), obwohl er kein Tor öffnet
    sitzungs_gremien=(WIRTSCHAFTSAUSSCHUSS, FINANZ, HAUPT, RAT, BV),
    sitzungen_text="Die nächste Sitzung des Ausschusses für Wirtschaft und Digitalisierung, des Finanzausschusses, des "
                   "Hauptausschusses, des Rates und jeder Bezirksvertretung laut Sitzungskalender der Stadt.",
    karten_links=(("gremium", None, "Vorlagen des Ausschusses für Wirtschaft und Digitalisierung"),),
    hinweis="Zuordnung zu den Strängen abgeleitet: feste Regeln aus der Beratung im Ausschuss für Wirtschaft und "
            "Digitalisierung, Wörtern im Titel und Folgevorlagen, je Vorlage mit Grund; keine Zitate",
    bild_titel="Zeitleiste: Wirtschaft und Finanzen in Bezirksvertretungen, Ausschuss für Wirtschaft und "
               "Digitalisierung, Hauptausschuss und Rat",
    feed_text="zu Wirtschaft und Finanzen",
    pruefung_text="Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von Hand "
                  "bestätigt: 12 passend, 3 teilweise, 1 unpassend; in der Gegenprobe fehlte keine von 4), danach "
                  "wurden die Regeln ergänzt.",
    pruefung_datum="2026-11-27",
    methode="Feste Regeln in dieser Reihenfolge: Ausschluss (Personalien wie Wahlen, Entsendungen und Bestellungen von "
            "Personen, auch in Aufsichtsräte, Sitzungsorganisation, Benennungen und Ehrungen), Zeitraum, "
            "Folgevorlagen, Wörter im Titel je Strang (Haushalt vor Steuern und Gebühren, dann städtische Unternehmen, "
            "Digitalisierung, Wirtschaftsförderung, zuletzt Wirtschaft und Finanzen allgemein), zuletzt die Beratung im "
            "Ausschuss für Wirtschaft und Digitalisierung allein, aber nur, wenn höchstens drei Ausschüsse die Vorlage "
            "beraten und der Titel kein Wort zum Verkehr nennt. Die Beratung im Finanzausschuss ist kein Beleg. Nach "
            "der Stichprobe vom 27.11.2026 ergänzt: Wörter zum Verkehr (Verkehr, Baustellen, Parken, Ladesäulen, "
            "Ladebordsteine und die Wörter der Seite „Verkehr und Mobilität“) sperren die Beratung im Ausschuss allein.",
    nicht_gezeigt=[
        "<strong>Beträge und Haushaltsdaten:</strong> Zahlen des Haushalts, Steuersätze und Gebühren stehen in den "
        "Dokumenten der Vorlagen, nicht in den Daten des Ratsinformationssystems; die Seite nennt keine Beträge.",
        "<strong>Keine Verortung auf Hausnummern:</strong> Örtliche Vorgänge stehen nach Stadtbezirk; Orte zeigt die "
        "Karte. Titel stehen wie im Ratsinformationssystem, bei Vorlagen aus der Einwohnerschaft (etwa Eingaben nach "
        "§ 24 GO NRW) ohne Hausnummer.",
        "<strong>Personalien und Sitzungsorganisation:</strong> Wahlen, Entsendungen und Bestellungen von Vertreterinnen "
        "und Vertretern, Mitgliedern, Geschäftsführungen und Prüfern, Sitzungskalender und Niederschriften ordnet die "
        "Seite keinem Strang zu, auch wenn der Titel eine Gesellschaft oder einen Ausschuss nennt.",
        "<strong>Finanzausschuss:</strong> Die Beratung im Finanzausschuss allein ordnet keine Vorlage zu; dort zählen "
        "nur Wörter im Titel.",
        "<strong>Vorlagen vieler Ausschüsse:</strong> Beraten mehr als drei Ausschüsse eine Vorlage, genügt die Beratung "
        "im Ausschuss für Wirtschaft und Digitalisierung allein nicht; die Vorlage steht dann nur mit einem passenden "
        "Wort im Titel oder als Folgevorlage hier.",
        "<strong>Nichtöffentliche Beratungen.</strong>",
        "<strong>Federführende Dienststelle:</strong> Sie steht in den Kölner Daten des Ratsinformationssystems nicht.",
        "<strong>Inhalte der Dokumente:</strong> keine Zitate und keine Auszüge.",
        "<strong>Namen von Personen.</strong>",
    ],
    # Prüfbogen (tools/themen_pruefbogen.py): 14 Vorlagen aus den Strängen (im Strang „weitere“ davon eine nur über das
    # Gremium), 2 Folgevorlagen und 4 nicht zugeordnete mit Wort zu Wirtschaft oder Finanzen im Titel oder Beratung im
    # Ausschuss (Gegenprobe): zusammen 20
    stichprobe_je_strang={"haushalt": 3, "abgaben": 2, "unternehmen": 2, "digital": 2, "wirtschaft": 3, "weitere": 2},
    stichprobe_nur_gremium=1,
    stichprobe_folge=2,
    stichprobe_ohne=4,
    kandidat=re.compile(r"Wirtschaft|Finanz|Haushalt|Steuer|Gebühr|Entgelt|GmbH|Gesellschaft|Unternehmen|Digital|"
                        r"Gewerbe|Handel|Markt|Tourismus|Messe|Kosten|Mittel", re.I),
    farben=("#3730a3", "#4f46e5", "#818cf8"),  # Übersicht thema/: Schrift, Verlauf (Indigo, wie die Vorlage)
    symbol='<path d="M3 20h18"/><path d="M6 16v-3M10.5 16V9M15 16v-5M19.5 16V5"/><path d="M5 9l5-4 4 3 6-5"/>',
)
