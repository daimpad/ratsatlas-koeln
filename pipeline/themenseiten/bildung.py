"""Themenseite „Schule und Bildung“ (thema/schule-und-bildung/) nach den Entscheidungen vom 27.11.2026; Prüfbogen an
echten Vorlagen im Gespräch am 27.11.2026 (tools/themen_pruefbogen.py; Ergebnis in pruefung_text, Regeln unverändert),
freigegeben am 27.11.2026 (config.THEMENSEITEN_FREIGEGEBEN).

Zuordnung wie bei Verkehr (pipeline/themenseiten/verkehr.py, dossier.zuordnen) nur über
- die Beratung im Ausschuss Schule und Weiterbildung (Gremium-Tor: Eintrag in gremien.json mit Gruppe „ausschuss“ und
  § 19 der Zuständigkeitsordnung, Kennung zur Laufzeit; abgesagte Sitzungen zählen nicht; nur bei Vorlagen, die
  höchstens drei Ausschüsse beraten),
- Wörter im Titel (Wortlisten unten, in der Reihenfolge der Regeln geprüft) und
- Folgevorlagen über superordinated und subordinated (dossier.verfahren).
Zeitraum ab Beginn der laufenden Wahlperiode, auch für Folgevorlagen.

Abgrenzung: Kitas, Kindertagespflege und Spielplätze gehören zu „Kinder, Jugend und Familie“ (kinder.py), nicht hierher;
der Offene Ganztag an Schulen (OGS) gehört hierher (Strang „ganztag“) und dort nicht zu den Wörtern. Maßnahmen des
Verkehrs an Schulen (Schulstraßen, Schulwege, Zebrastreifen, Tempo, Parken, Haltestellen und Ähnliches, VERKEHR_VORRANG)
gehören zu „Verkehr und Mobilität“ und stehen hier nicht, auch nicht über das Gremium; „Schulstraße“ ohne Hausnummer
gilt als Verkehrsmaßnahme. Kölner Straßennamen („Gymnasiumstraße“, „Hinter der Schule“, „Lasker-Schüler-Straße“) treffen
kein Wort (tests/test_thema_bildung.py).
Hochschulen, Musik- und Volkshochschule als „Schule“: Volkshochschule und Musikschule stehen im Strang „weiterbildung“,
Hochschulen, Fahr- und Fachschulen anderer Bereiche (Desinfektoren-, Rettungsdienstschule) nicht.
Farben und Symbol wie die Bildungsseite in daimpad/ratsatlas-bonn (nur Gestaltung)."""
import re

from ..dossier import TOR, Auswahl, Regel, Thema
from ..topics import THEMES
from .verkehr import PERSONALIEN

# Sitzungsorganisation über verkehr.PERSONALIEN hinaus (Rederecht für Vertretungen, Aufzeichnungen und Unterlagen der
# Sitzungen, Wechsel und Besetzung von Mitgliedern); gemeinsam mit kinder.py und soziales.py
ORGA = (r"Rederecht|Gastrecht|Gast- und Rederecht|Sitzungsunterlagen|Umdruck|(?:Ton)?[Aa]ufzeichnung(?:en)? der Sitzung|"
        r"Tonaufzeichnung|Mitgliederwechsel|(?<![a-zäöüß])Besetzung|Benennung|Namensgebung|Ehrung|Neukonstituierung|"
        r"Vertretung der Stadt(?: Köln)? (?:im|in)|(?:im|in den) Vorstand")
# Maßnahmen des Verkehrs an Schulen und Kitas gehören zu „Verkehr und Mobilität“ (Entscheidung 27.11.2026: „Schulstraße“
# als Verkehrsmaßnahme gehört zu Verkehr, nicht zu Schule); gemeinsam mit kinder.py und soziales.py. „Schulstraße“ ohne
# Hausnummer und nicht als „Rather Schulstraße“ gilt als Verkehrsmaßnahme; „Poller“ nicht als Adjektiv zu Poll (wie
# verkehr.ZEICHEN)
VERKEHR_VORRANG = (r"(?<!Rather )Schulstr(?:a(?:ße|sse)n?|\.)?(?!\.?\s*\d)|Schulweg|Zebrastreifen|Fußgänger|Fußweg|"
                   r"Tempo(?![a-zäöüß])|Temposchwelle|"
                   r"Parkpl|Parksituation|Parken|Fahrradparken|Elterntaxi|Quartiersgarage|Verkehrssicherheit|"
                   r"Verkehrssituation|Verkehrsberuhig|Haltestelle|Buslinie|Querung|Durchfahrt|"
                   r"(?<![a-zäöüß])Poller(?!\s+(?-i:[A-ZÄÖÜ]))|"
                   r"Spielstraße|Verkehrsgutachten|verkehrliche")
# Themen anderer Seiten, die über das Gremium allein nie zugeordnet werden (Thema.tor_ausschluss; Vorlagen, die der
# Fachausschuss mitberät, deren Titel aber zu Geflüchteten (Soziales), Integration und Aufenthalt, Vielfalt und
# Antidiskriminierung, Bevölkerungsstatistik, Sicherheit, Feuerwehr und Rettungsdienst, Kulturförderung oder
# Stadtplanung gehört); gemeinsam mit kinder.py und soziales.py. Mit einem Wort eines Strangs im Titel bleiben sie
# zugeordnet
TOR_FREMD = (r"Bevölkerung|Zuzüge|Wanderung|LSBTI|Lesben|[Qq]ueer|Diversity|Vielfalt|Diskriminierung|Rassismus|ECCAR|"
             r"Interkulturell|Istanbul[- ]Konvention|Gleichstellung|Ausländer|Aufenthalt(?!squalit)|Bleiberecht|ausreisepflichtig|"
             r"Geflüchtet|Flüchtling|"
             r"Integrationskurs|Integrationsmanagement|Integrationslots|Kriminalität|Kommunale[nr]? Sicherheit|MaKoS|"
             r"Feuerwehr|Rettungsdienst|Grüngürtel|GRÜNGÜRTEL|Baulandmodell|Bautätigkeit|Fonds Kubik|Kulturszene|"
             r"Kulturinstitution|Freie[nr]? Szene|Ehrenamt|Stadtstrategie|Nachhaltigkeit|Stadtentwicklungskonzept")
# Bäume und Grünflächen an Schulen gehören zu „Umwelt, Grün und Klima“: Die Schule ist dort nur der Ort
UMWELT_VORRANG = r"(?<![\w-])Bäume|Baumbestand|Baumfällung|Grünfläche"
AUSSCHLUSS = re.compile(PERSONALIEN + "|" + ORGA + "|" + VERKEHR_VORRANG + "|" + UMWELT_VORRANG, re.I)

# Schule als Einrichtung: „Schule“ und „Schulen“ allein (nicht im Namen des Ausschusses „Schule und Weiterbildung“),
# Schulformen und benannte Schulen (Wort auf -schule oder „…-Schule“, nicht Hoch-, Volkshoch-, Musik-, Fahr-, Kunst-,
# Desinfektoren- oder Rettungsdienstschule, nicht „An der Rechtschule“), Gymnasium (nicht Gymnasiumstraße), Berufs- und
# Weiterbildungskolleg, Kürzel der Grundschulen (GGS, KGS, GHS, EGS); ohne re.I, Hauptwörter stehen groß
_NICHT_SCHULE = "".join(f"(?<!{w})" for w in ("Hoch", "hoch", "Musik", "Regional", "Fahr", "Kunst", "Tanz", "Hunde",
                                               "Desinfektoren", "Rettungsdienst", "Baum", "Recht", "Rechts", "Reit",
                                               "Koch", "Sprach", "Segel", "Ski", "Mal"))
SCHULE = (r"(?<!Hinter der )(?<![\w-])Schulen?(?![\w-])(?! und Weiterbildung)|"
          r"(?<![\w-])[A-ZÄÖÜ][\w-]*?" + _NICHT_SCHULE + r"(?:-S|s)chulen?(?![\w-])|"
          r"[Gg]ymnasi(?:ums?|en)(?![a-zäöüß])|Berufskolleg|Weiterbildungskolleg|Schulzentrum|Schulcampus|Schulstandort|"
          r"(?<![\w-])(?:GGS|KGS|GHS|EGS)(?![\w-])")
SCHULE_RX = re.compile(SCHULE)

# Schulplätze und Schulentwicklung: Planung, Zügigkeit, Eingangsklassen, Klassenrichtzahl, Anmeldeverfahren,
# Teilstandorte, Bildungsgänge (Berufskollegs), schulrechtliche Änderungen, Schülerströme, Schulplätze
SCHULPLAETZE = re.compile(r"Schulentwicklung(?!spreis)|Schullandschaft|Schulpl[aä]tz|Schulplatz|Zügigkeit|"
                          r"(?:von|auf)\s+(?:\d[\d,]*|zwei|drei|vier|fünf|sechs)\s+Züge|Eingangsklasse|Klassenrichtzahl|"
                          r"Anmeldeverfahren|Teilstandort|Bildungsg[aä]ng|[Ss]chulrechtlich|Schüler\*?(?:innen)?ströme|"
                          r"Gesamtschulbedarf|Schulnummer")
# Schulbau: Wörter des Schulbaus allein; sonst Bauarbeit (SCHULBAU_WORT) zusammen mit einer Schule (SCHULE)
SCHULBAU = re.compile(r"Schulbau|Schulneubau|(?<!ehemaligen )Schulgebäude|Schulersatzbau|Schulgrundstück|Schulhof|Schulhöfe|"
                      r"Schultoilette|Schulmieten|Schulcontainer|Schulpavillon")
SCHULBAU_WORT = re.compile(r"(?<![\w-])(?:Neubau|Neubaus|Erweiterungsbau\w*|Erweiterung|Anbau|Umbau|Ersatzbau\w*|"
                           r"Modulbau\w*|Interim\w*|(?:General|Teil)?[Ss]anierung\w*|(?:General)?[Ii]nstandsetzung\w*|"
                           r"Bedarfsfeststellung\w*|Baubeschluss|Planungsbeschluss|Baumaßnahme\w*|Bauarbeiten|"
                           r"Bauantrag|Abriss|Rückbau|Fenster|Fassaden?|Brandschutz\w*|Schadstoff\w*|Schimmel\w*|"
                           r"Mängel\w*|Baugerüst|Gerüst(?:es)?|Hitzeschutz\w*|Mensa|(?:Ein|Zwei|Drei|Vier|Fünf)?fach"
                           r"(?:sport|turn)halle|Sporthalle\w*|Turnhalle\w*|Mittelfreigabe\w*|Einrichtungs- und)"
                           r"(?![\w-])|marode")
# Schulorganisation mit einer Schule: Errichtung, Auflösung, Umwandlung, Schließung, Kapazität (nach dem Schulbau, damit
# „Errichtung eines Erweiterungsbaus“ zum Schulbau gehört)
SCHULORGANISATION = re.compile(r"(?<![\w-])(?:Errichtung|Auflösung|Umwandlung|Schließung|Zusammenlegung|Fusion|"
                               r"Änderung|Kapazität\w*|Aufnahme\w*)(?![\w-])")
# Offener Ganztag und Betreuung an Schulen (auch Verpflegung und Familiengrundschulzentren)
GANZTAG = re.compile(r"(?<![\w-])OGS(?![a-zäöüß])|Offene[nrs]? Ganztag|Ganztag|Übermittag|Schulverpflegung|"
                     r"Verpflegung von Schüler|Mittagessen|Familiengrundschulzentr|Hausaufgaben", re.I)
# Unterricht, Inklusion und Schulalltag
SCHULALLTAG = re.compile(r"Schulsozialarbeit|Schulbegleitung|Integrationshilfe|Lernmittel|Schulbetriebsmittel|"
                         r"Startchancen|Bildungsmonitoring|Unterricht(?!ung)|Herkunftssprach|Schulschwimm|Schwimmförderung|"
                         r"Endgeräte|digitale[nr]? (?:Schule|Bildung|Lernen)|[GB]YOD|Schüler(?:\*?innen)?vertret|"
                         r"Bezirksschüler|Schulleitung|Schulpersonal|Schulhausmeister|Hausmeister|Lehrkr[aä]ft|"
                         r"Schulpsycholog|Schulgesundheit|Schuleschwänz|Schulabsentismus|Schulpflicht|Schulerfolg|"
                         r"Schülerticket|Deutschlandticket Schule|Schulbus|Schülerbeförderung|Lernförder|Abitur|"
                         r"Schulabschl|Lesef[öo]rder|ABC-Klasse|Vorschul|Einschulung|Schuleingang")
# Inklusion, Mehrsprachigkeit und Sprachförderung nur zusammen mit einer Schule (SCHULE): sonst oft Kultur, Kitas,
# Ämter oder der Inklusionsbericht der Stadt (Soziales)
INKLUSION = re.compile(r"Inklusion|Mehrsprachigkeit|Sprachförder")
# Weiterbildung, Volkshochschule und Musikschule (nicht „Weiterbildung“ im Namen des Ausschusses)
WEITERBILDUNG = re.compile(r"Volkshochschule|(?<![\w-])VHS(?![\w-])|Musikschule|Weiterbildungskolleg|"
                           r"(?<!Schule und )(?<!Schule und  )Weiterbildung(?!sausschuss)|Erwachsenenbildung|"
                           r"Grundbildung|Alphabetisierung|(?<![\w-])DaF(?![\w-])|Deutsch als Fremdsprache|Bildungsurlaub")
# Weitere: Schule und Schüler allgemein, Zusammensetzungen mit Bildungs- (nicht Umweltbildungszentrum, nicht
# „Bildung eines …“ im Sinn von gründen, nicht „Bildungs- und Teilhabepaket“, das zu „Soziales“ gehört)
WEITERE = re.compile(SCHULE + r"|(?<!Lasker-)Schüler|[Ss]chulische[nmrs]?(?![\w-])|Bildungs- und Betreuungs|"
                     r"(?<![\w-])Bildung (?:für|von) (?:Kinder|Jugendliche|Geflüchtete)|"
                     r"(?<![\w-])Bildungs(?:angebot|chancen|gerechtigkeit|landschaft|standort|"
                     r"politik|bericht|einrichtung|campus|zugang|erfolg|arbeit|beteiligung|region|netzwerk|büro|"
                     r"partner|konferenz|übergang|wege)\w*")
# nur über das Gremium nie: Haushalt und Wirtschaftspläne, Bestellung und Geschäftsordnung wie bei Verkehr, dazu
# Bauleitplanung (Bebauungs- und Flächennutzungspläne gehören zu „Bauen und Stadtentwicklung“) und TOR_FREMD
TOR_AUSSCHLUSS = re.compile(r"Haushalt|Stellenplan|Jahresabschluss|Wirtschaftsplan|Beteiligungsbericht|"
                            r"Geschäftsordnung|Bestellung|Bebauungsplan|Flächennutzungsplan|(?<![\w-])FNP(?![\w-])|"
                            + TOR_FREMD, re.I)

SCHULAUSSCHUSS = Auswahl(gruppe="ausschuss", paragraf=19)   # Ausschuss Schule und Weiterbildung, § 19
HAUPT = Auswahl(gruppe="ausschuss", paragraf=7)
RAT = Auswahl(gruppe="rat")
BV = Auswahl(gruppe="bezirksvertretung")

THEMA = Thema(
    key="bildung",
    pfad="thema/schule-und-bildung/",
    titel=dict(THEMES)["bildung"],
    lead="Welche Vorlagen betreffen Schulbau, Schulplätze, den Offenen Ganztag, den Schulalltag und die Weiterbildung "
         "in Köln? Diese Seite ordnet Vorlagen aus dem Ratsinformationssystem der Stadt seit Beginn der Wahlperiode "
         "({seit}) und zeigt, wo die Verfahren stehen und wann darüber beraten wird.",
    seo_text="Schule und Bildung in Köln: {vorlagen} aus dem Ratsinformationssystem zu Schulbau, Schulplätzen, Offenem "
             "Ganztag, Schulalltag und Weiterbildung, mit den nächsten Sitzungen.",
    straenge=[
        ("schulbau", "Schulbau, Sanierung und Schulhöfe",
         "Der Titel nennt Schulbau, Schulneubau, Schulgebäude, Schulgrundstück, Schulhof oder Schultoiletten, oder eine "
         "Bauarbeit (Neubau, Erweiterung, Sanierung, Instandsetzung, Modulbau, Interim, Bedarfsfeststellung, Abriss, "
         "Fenster und Fassaden, Brandschutz, Sporthalle, Mensa und Ähnliches) zusammen mit einer Schule, aber kein Wort "
         "zu Schulplätzen und Schulentwicklung"),
        ("schulplaetze", "Schulplätze und Schulentwicklung",
         "Der Titel nennt Schulentwicklung, Schullandschaft, Schulplätze, Zügigkeit oder Züge, Eingangsklassen, "
         "Klassenrichtzahl, Anmeldeverfahren, Teilstandort, Bildungsgang, schulrechtliche Änderungen oder "
         "Schülerströme; oder Errichtung, Auflösung, Umwandlung, Schließung, Änderung oder Kapazität einer Schule ohne "
         "Wort zum Schulbau"),
        ("ganztag", "Offener Ganztag und Betreuung an Schulen",
         "Der Titel nennt OGS, Offenen Ganztag, Ganztag, Übermittagbetreuung, Schulverpflegung, Mittagessen, "
         "Hausaufgaben oder Familiengrundschulzentren, aber keines der Wörter der Stränge davor"),
        ("schulalltag", "Unterricht, Inklusion und Schulalltag",
         "Der Titel nennt Schulsozialarbeit, Schulbegleitung, Lernmittel, Schulbetriebsmittel, "
         "Startchancen, Bildungsmonitoring, Unterricht, Schulschwimmen, digitale Endgeräte, Schülervertretung, "
         "Schulleitung, Hausmeister, Lehrkräfte, Schülerticket oder Schulbus; oder Inklusion, Mehrsprachigkeit oder "
         "Sprachförderung zusammen mit einer Schule; aber keines der Wörter der Stränge davor"),
        ("weiterbildung", "Weiterbildung, Volkshochschule und Musikschule",
         "Der Titel nennt Volkshochschule, VHS, Musikschule, Weiterbildung (nicht im Namen des Ausschusses), "
         "Weiterbildungskolleg, Erwachsenenbildung, Grundbildung oder Deutsch als Fremdsprache, aber keines der Wörter "
         "der Stränge davor"),
        ("weitere", "Weitere Vorlagen zu Schule und Bildung",
         "Der Titel nennt eine Schule, Schülerinnen und Schüler oder Bildungsangebote, Bildungschancen und Ähnliches, "
         "aber keines der Wörter der anderen Stränge; dazu Vorlagen mit Beratung im Ausschuss Schule und Weiterbildung, "
         "die höchstens drei Ausschüsse beraten, ohne passendes Wort und nicht zu Haushalt, Wirtschaftsplänen, "
         "Bauleitplanung oder Themen anderer Seiten (etwa Integration und Aufenthalt, Vielfalt, Bevölkerungsstatistik, "
         "Sicherheit, Kulturförderung); nach Stadtbezirk"),
    ],
    regeln=[
        Regel("schulplaetze", titel=SCHULPLAETZE),
        Regel("schulbau", titel=SCHULBAU),
        Regel("schulbau", titel=SCHULBAU_WORT, bedingung=SCHULE_RX),
        Regel("schulplaetze", titel=SCHULORGANISATION, bedingung=SCHULE_RX),
        Regel("ganztag", titel=GANZTAG),
        Regel("schulalltag", titel=SCHULALLTAG),
        Regel("schulalltag", titel=INKLUSION, bedingung=SCHULE_RX),
        Regel("weiterbildung", titel=WEITERBILDUNG),
        Regel("weitere", titel=WEITERE),
        Regel("weitere", gremium_tor=True),
    ],
    ausschluss=AUSSCHLUSS,
    tor_ausschluss=TOR_AUSSCHLUSS,
    fachausschuss=SCHULAUSSCHUSS,
    tor_hoechstens=3,
    tor_gremien=Auswahl(gruppe="ausschuss"),
    nach_bezirk=frozenset({"weitere"}),
    einklappen_ab=15,
    leer_ausblenden=frozenset({"schulbau", "schulplaetze", "ganztag", "schulalltag", "weiterbildung", "weitere"}),
    punkt_straenge=("schulbau", "schulplaetze", "ganztag", "schulalltag", "weiterbildung", "weitere"),
    punkt_gremien=(RAT, HAUPT, SCHULAUSSCHUSS),
    punkt_text="im Rat, im Hauptausschuss oder im Ausschuss Schule und Weiterbildung",
    bahnen=[("bv", "Bezirks\u00advertretungen"), (TOR, ""), ("fach", "andere Ausschüsse und Gremien"),
            ("rat", "Haupt\u00adausschuss und Rat")],
    bahn_regeln=(("bv", BV), ("rat", RAT), ("rat", HAUPT)),
    sitzungs_gremien=(SCHULAUSSCHUSS, HAUPT, RAT, BV),
    sitzungen_text="Die nächste Sitzung des Ausschusses Schule und Weiterbildung, des Hauptausschusses, des Rates und "
                   "jeder Bezirksvertretung laut Sitzungskalender der Stadt.",
    karten_links=(("ebene", "schulen", "Schulen"), ("gremium", None, "Vorlagen des Ausschusses Schule und Weiterbildung")),
    hinweis="Zuordnung zu den Strängen abgeleitet: feste Regeln aus der Beratung im Ausschuss Schule und Weiterbildung, "
            "Wörtern im Titel und Folgevorlagen, je Vorlage mit Grund; keine Zitate",
    bild_titel="Zeitleiste: Schule und Bildung in Bezirksvertretungen, Ausschuss Schule und Weiterbildung, "
               "Hauptausschuss und Rat",
    feed_text="zu Schule und Bildung",
    pruefung_text="Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von "
                  "Hand bestätigt: 14 passend, 1 teilweise, 1 ohne angezeigten Titel nicht beurteilbar; in der "
                  "Gegenprobe fehlte keine von 4); die Regeln blieben unverändert.",
    pruefung_datum="2026-11-27",
    methode="Feste Regeln in dieser Reihenfolge: Ausschluss (Personalien wie Wahlen und Bestellungen von Personen, "
            "Sitzungsorganisation, Benennungen und Namensgebungen, Maßnahmen des Verkehrs an Schulen wie Schulstraßen, "
            "Schulwege, Zebrastreifen, Tempo und Parken, Bäume und Grünflächen an Schulen), Zeitraum, Folgevorlagen, "
            "Wörter im Titel je Strang "
            "(Schulplätze vor Schulbau, Bauarbeiten nur zusammen mit einer Schule), zuletzt die Beratung im Ausschuss "
            "Schule und Weiterbildung allein, aber nur, wenn höchstens drei Ausschüsse die Vorlage beraten und der Titel "
            "weder Haushalt, Wirtschaftspläne und Bauleitplanung noch Themen anderer Seiten nennt. Kitas gehören zur "
            "Seite „Kinder, Jugend und Familie“, der "
            "Offene Ganztag an Schulen hierher.",
    nicht_gezeigt=[
        "<strong>Beträge:</strong> Kosten von Maßnahmen stehen in den Dokumenten der Vorlagen, nicht in den Daten des "
        "Ratsinformationssystems; die Seite nennt keine Beträge und keine Haushaltsdaten.",
        "<strong>Keine Verortung auf Hausnummern:</strong> Örtliche Vorgänge stehen nach Stadtbezirk; Schulen und Orte "
        "zeigt die Karte. Titel stehen wie im Ratsinformationssystem, bei Vorlagen aus der Einwohnerschaft (etwa "
        "Eingaben nach § 24 GO NRW) ohne Hausnummer.",
        "<strong>Personalien und Sitzungsorganisation:</strong> Wahlen, Besetzungen, Bestellungen, Benennungen und "
        "Namensgebungen, Rederecht, Sitzungskalender und Niederschriften ordnet die Seite keinem Strang zu, auch wenn "
        "der Titel den Ausschuss Schule und Weiterbildung nennt.",
        "<strong>Verkehr und Grün an Schulen:</strong> Schulstraßen, Schulwege, Zebrastreifen, Tempo, Parken und "
        "Haltestellen an Schulen stehen auf der Seite „Verkehr und Mobilität“, Bäume und Grünflächen an Schulen auf "
        "der Seite „Umwelt, Grün und Klima“, nicht hier.",
        "<strong>Kitas und Kindertagespflege</strong> stehen auf der Seite „Kinder, Jugend und Familie“.",
        "<strong>Vorlagen vieler Ausschüsse:</strong> Beraten mehr als drei Ausschüsse eine Vorlage (etwa Berichte für "
        "die ganze Stadt), genügt die Beratung im Ausschuss Schule und Weiterbildung allein nicht; die Vorlage steht "
        "dann nur mit einem Wort zur Schule im Titel oder als Folgevorlage hier. Ebenso Vorlagen des Ausschusses zu "
        "Themen anderer Seiten (etwa Integration, Vielfalt, Bevölkerungsstatistik, Kulturförderung).",
        "<strong>Nichtöffentliche Beratungen.</strong>",
        "<strong>Federführende Dienststelle:</strong> Sie steht in den Kölner Daten des Ratsinformationssystems nicht.",
        "<strong>Vorlagen nur in Bezirksvertretungen</strong> ohne Wort zur Schule im Titel.",
        "<strong>Inhalte der Dokumente:</strong> keine Zitate und keine Auszüge.",
        "<strong>Angaben über einzelne Schülerinnen, Schüler und Familien</strong> und Namen von Personen.",
    ],
    # Prüfbogen (tools/themen_pruefbogen.py): je inhaltlichem Strang 2, „weitere“ 4 (davon 2 nur über das Gremium),
    # 2 Folgevorlagen, 4 Gegenproben: rund 20 Zeilen
    stichprobe_je_strang={"schulbau": 2, "schulplaetze": 2, "ganztag": 2, "schulalltag": 2, "weiterbildung": 2,
                          "weitere": 4},
    stichprobe_nur_gremium=2,
    stichprobe_folge=2,
    stichprobe_ohne=4,
    kandidat=re.compile(r"Schul|Schüler|Bildung|Gymnas|Kolleg|Unterricht|Lern|Ganztag|\bOGS\b|\bVHS\b|Klasse", re.I),
    farben=("#b45309", "#d97706", "#f59e0b"),  # Übersicht thema/: Schrift, Verlauf
    symbol='<path d="M2 9 12 4l10 5-10 5z"/><path d="M6 11v5c0 1.5 3 3 6 3s6-1.5 6-3v-5M22 9v5"/>',
)
