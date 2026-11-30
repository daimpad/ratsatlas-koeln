"""Themenseite „Beteiligung, Integration und Internationales“ (thema/beteiligung-integration-und-internationales/)
nach den Entscheidungen des Auftraggebers vom 27.11.2026; freigegeben am 27.11.2026 (config.THEMENSEITEN_FREIGEGEBEN).

Zuordnung wie bei „Verkehr und Mobilität“ (pipeline/themenseiten/verkehr.py) nur über
- die Beratung im Ausschuss für Bürgerbeteiligung, Anregungen und Beschwerden (§ 10 der Zuständigkeitsordnung) oder im
  Ausschuss für die Gleichstellung von Frauen und Männern (§ 12), beide Gruppe „ausschuss“ in gremien.json, Kennungen
  zur Laufzeit (Gremium-Tor wie bei Verkehr, nur bei Vorlagen, die höchstens drei Ausschüsse beraten). Der
  Integrationsrat (Ausschuss für Chancengerechtigkeit und Integration) und die übrigen Gremien der Gruppe „uebrige“ und
  der Ausschuss mit Zuständigkeit für Internationales (§ 8) öffnen kein Tor, ebenso Rat, Hauptausschuss, Liegenschafts-
  und Rechnungsprüfungsausschuss und die Bezirksvertretungen: Integration und Internationales nur über Wörter im Titel,
- Wörter im Titel (Wortlisten unten, in der Reihenfolge der Regeln geprüft; zuerst Eingaben nach § 24 GO NRW, Strang
  „Anregungen und Beschwerden“) und
- Folgevorlagen über superordinated und subordinated (dossier.verfahren).
Nie über das abgeleitete Thema, die Federführung, relatedPaper oder Volltexte; Zeitraum ab Beginn der laufenden
Wahlperiode, auch für Folgevorlagen. Eingaben stammen oft von natürlichen Personen: Ihre Titel stehen wie auf der
übrigen Seite nach der Titelmaske ohne Hausnummer, sie sind nie ein Punkt im Bild (dossier.punkt_art), und der Prüfbogen
zeigt sie ohne Titel (dossier.stichprobe). Die Engine kennt keine Regel über die Vorlagenart, und die Kölner
Vorlagenarten nennen Eingaben nicht; Eingaben erkennt die Seite deshalb am Titel. Die Wortlisten sind am Datenpaket vom
26.11.2026 durchgesehen und geschärft (die Treffer jeder Regel gelesen, Titel von Eingaben nur zur Durchsicht) und mit
erfundenen Titeln geprüft (tests/test_thema_beteiligung.py) und am 27.11.2026 mit dem Prüfbogen an echten Vorlagen
(tools/themen_pruefbogen.py; Ergebnis in pruefung_text, Regeln unverändert).
Farben und Symbol neu im Stil der Themenseiten von daimpad/ratsatlas-bonn."""
import re

from ..dossier import TOR, Auswahl, Regel, Thema
from ..topics import THEMES
from .kultur import AUSSCHLUSS
from .verkehr import BV, HAUPT, RAT, TOR_AUSSCHLUSS

# Ausschluss vor allen Regeln wie bei Kultur und Sport (kultur.AUSSCHLUSS: Personalien und Sitzungsorganisation nach
# verkehr.PERSONALIEN, also auch Wahlen, etwa der Seniorenvertretung, und Wahlvorschläge, dazu Benennungen, auch auf
# Anregung aus der Einwohnerschaft und nach Personen, Ehrungen, Berufungen, Besetzungen, Mitgliederwechsel,
# Sondersitzungen und Aufzeichnungen der Sitzungen)

# Anregungen und Beschwerden: Eingaben nach § 24 GO NRW, erkannt an „§ 24“ (wie geocode.EINGABE, nicht § 240),
# Bürgereingabe, Eingabe, Beschwerde, Petition oder Bürgeranregung im Titel; ohne Einwohnerfragen (Strang
# Bürgerbeteiligung), ohne Verfassungsbeschwerden der Stadt und nicht der Name des Ausschusses selbst („Ausschuss für
# Bürgerbeteiligung, Anregungen und Beschwerden“). „Anregung“ allein nicht: Am Datenpaket vom 26.11.2026 waren das
# ausschließlich Anregungen von Bezirksvertretungen, Ausschüssen und Arbeitsgemeinschaften an den Rat und Anregungen zu
# Bebauungsplänen, keine Eingabe nach § 24
ANREGUNGEN = re.compile(r"§\s*24(?!\d)|Bürger(?:innen)?eingabe|Einwohner(?:innen)?eingabe|(?<![\w-])Eingabe|"
                        r"(?<!Anregungen und )(?<![Vv]erfassungs)Beschwerde|Petition|Bürger(?:innen)?anregung", re.I)
# Bürgerbeteiligung und Mitwirkung, auch Öffentlichkeitsbeteiligung in der Bauleitplanung, Bürgerbegehren und
# Bürgerentscheide, Einwohnerfragen; „Ehrenamt“ nicht als „ehrenamtlich“ allein (ehrenamtliche Gruppenleitung,
# ehrenamtliche Bekämpfung von Schädlingen), nur ehrenamtliches Engagement und ehrenamtliche Initiativen
BETEILIGUNG = re.compile(r"Bürger(?:innen)?beteiligung|Öffentlichkeitsbeteiligung|Beteiligungs(?:verfahren|prozess|"
                         r"format|portal|kultur|leitlinien|konzept|werkstatt|haushalt)|Bürgerhaushalt|Bürgerbegehren|"
                         r"Bürgerentscheid|Einwohner(?:innen)?antrag|Einwohner(?:innen)?(?:an)?frage|Einwohnerfragestunde|"
                         r"Bürgerrat|Bürgerversammlung|Bürgerdialog|Bürgerforum|Jugendbeteiligung|"
                         r"Kinder- und Jugendbeteiligung|Beteiligung (?:von |junger )?(?:Kindern|Jugendlichen|"
                         r"junger Menschen|Bürgerinnen|Bürger)|Seniorenvertretung|Jugendforum|Partizipation|"
                         r"Bürgerschaftliche[sn]? Engagement|Bürgerengagement|Ehrenamt(?!lich)|"
                         r"[Ee]hrenamtliche[sn]? (?:Engagement|Initiativen)", re.I)
# Gleichstellung, Vielfalt und Antidiskriminierung. Nicht das Landesministerium „für Kinder, Jugend, Familie,
# Gleichstellung …“ als Geldgeber; „Frauen“, „Mädchen“, „Diversität“ und „Vielfalt“ am Wortanfang (nicht Artenvielfalt,
# Biodiversität, die Straße „Zum Milchmädchen“) und nicht im Namen des Amts für Integration und Vielfalt
# (Strang Integration)
GLEICHSTELLUNG = re.compile(r"(?<!Familie, )Gleichstellung|(?<![\w-])Frauen|(?<![\w-])Mädchen|Gender|[Gg]eschlecht|"
                            r"Gewaltschutz|[Hh]äusliche[rn]? Gewalt|[Ss]exualisierte[rn]? Gewalt|Femizid|"
                            r"Istanbul[- ]Konvention|Stalking|Catcalling|Menstruation|(?<![\w-])trans\*|LSBT|LGBT|"
                            r"[Qq]ueer|[Ii]ntergeschlechtlich|(?<![\w-])CSD(?![\w-])|Antidiskriminierung|Diskriminierung|"
                            r"Rassismus|[Rr]assistisch|Antisemitismus|[Aa]ntisemitisch|Antiziganismus|Muslimfeindlich|"
                            r"Sexismus|(?<![\w-])Diversität|Diversity|(?<![\w-])(?<!Integration und )Vielfalt", re.I)
# Integration, Migration und Geflüchtete. Nicht der Name des Landesministeriums („… Gleichstellung, Flucht und
# Integration“, siehe GLEICHSTELLUNG). „Integration“ nur als Integrationsrat, -kurs, -management, -lotsen und
# Ähnliches (nicht Integrationshilfe oder -helfer: Schule, Eingliederungshilfe), als „… und Integration“ (Name des
# Integrationsrates) oder als Integration von Geflüchteten, Zugewanderten oder Migrantinnen und Migranten, nicht als
# Integration einer Nutzung, eines Museums oder einer Software; „Flucht“ nicht als Fluchtweg; „Willkommen“ als eigenes
# Wort (nicht KinderWillkommen-Besuche bei Neugeborenen); „kultursensibel“ und interkulturell gehören hierher, nicht zur
# Kultur
INTEGRATION = re.compile(r"(?<![\w-])Integrations(?!helfer|hilfe|fachdienst|kraft|kräfte|assistenz)[\w-]|"
                         r"(?<!Flucht )und Integration(?![\w-])|"
                         r"Integration\s+(?:von\s+|der\s+)?(?:\S+\s+){0,2}(?:[\w-]*[Gg]eflüchtet|[\w-]*[Zz]ugewandert|"
                         r"[Mm]igrant|Menschen mit)|Migration|Migrant|Zuwander|Einwander|Geflüchtete|Flüchtling|"
                         r"(?<![\w-])(?<!Gleichstellung, )Flucht(?!weg)|Asyl|Schutzsuchend|Einbürgerung|Ausländer|"
                         r"Aufenthaltsrecht|(?<![\w-])Willkommen|[Ii]nterkulturell|Chancengerechtigkeit|[Kk]ultursensib|"
                         r"internationaler Familiengeschichte|Einwanderungsgeschichte|(?<![\w-])Roma(?![\w-])|Sinti",
                         re.I)
# Internationales und Städtepartnerschaften. „Europa“ nicht in europaweit, Europaschule und Straßennamen (Europaplatz,
# Europaring); „international“ nur mit Zusammenarbeit, Beziehungen, Angelegenheiten oder Kooperation (nicht
# Internationale Photoszene und andere Namen)
INTERNATIONAL = re.compile(r"Städtepartnerschaft|Partnerst(?:adt|ädte)|Städtefreundschaft|Projektpartnerschaft|"
                           r"Städtenetzwerk|Eurocities|[Ii]nternationale[nr]? (?:Zusammenarbeit|Beziehungen|"
                           r"Angelegenheiten|Kooperation)|(?<![\w-])Europa(?!weit|schule|platz|str|allee|ring)|"
                           r"Europäische[nr]? Union|Entwicklungszusammenarbeit|Entwicklungspolitik|Eine[- ]Welt|"
                           r"Fair ?[Tt]rade|Konsulat|Delegationsreise|Auslandsreise|[Jj]ugendaustausch|Schüleraustausch|"
                           r"Fachaustausch|Agenda 2030|Nachhaltigkeitsziele", re.I)

BETEILIGUNGSAUSSCHUSS = Auswahl(gruppe="ausschuss", paragraf=10)    # Bürgerbeteiligung, Anregungen und Beschwerden, § 10
GLEICHSTELLUNGSAUSSCHUSS = Auswahl(gruppe="ausschuss", paragraf=12)  # Gleichstellung von Frauen und Männern, § 12

THEMA = Thema(
    key="beteiligung",
    pfad="thema/beteiligung-integration-und-internationales/",
    titel=dict(THEMES)["beteiligung"],
    lead="Welche Vorlagen betreffen Anregungen und Beschwerden, Bürgerbeteiligung, Gleichstellung und "
         "Antidiskriminierung, Integration und Geflüchtete sowie Städtepartnerschaften in Köln? Diese Seite ordnet "
         "Vorlagen aus dem Ratsinformationssystem der Stadt seit Beginn der Wahlperiode ({seit}) und zeigt, wo die "
         "Verfahren stehen und wann darüber beraten wird.",
    seo_text="Beteiligung, Integration und Internationales in Köln: {vorlagen} aus dem Ratsinformationssystem zu "
             "Anregungen und Beschwerden, Bürgerbeteiligung, Gleichstellung, Integration und Städtepartnerschaften, mit "
             "den nächsten Sitzungen.",
    straenge=[
        ("anregungen", "Anregungen und Beschwerden",
         "Der Titel nennt eine Eingabe nach § 24 GO NRW: „§ 24“, Bürgereingabe, Eingabe, Beschwerde oder Petition (nicht "
         "nur den Namen des Ausschusses für Bürgerbeteiligung, Anregungen und Beschwerden und nicht Anregungen von "
         "Bezirksvertretungen oder Ausschüssen an den Rat); Titel ohne Hausnummer, nach Stadtbezirk"),
        ("beteiligung", "Bürgerbeteiligung und Mitwirkung",
         "Der Titel nennt Bürgerbeteiligung, Öffentlichkeitsbeteiligung, Beteiligungsverfahren oder -portal, "
         "Bürgerhaushalt, Bürgerbegehren, Bürgerentscheid, Einwohnerantrag, Einwohnerfragen, Bürgerrat, "
         "Bürgerversammlung, Bürgerdialog, die Beteiligung von Kindern, Jugendlichen oder Bürgerinnen und Bürgern, "
         "Seniorenvertretung, Partizipation, bürgerschaftliches Engagement oder Ehrenamt, aber keines der Wörter zu "
         "Anregungen und Beschwerden"),
        ("gleichstellung", "Gleichstellung, Vielfalt und Antidiskriminierung",
         "Der Titel nennt Gleichstellung, Frauen, Mädchen, Gender, Geschlecht, Gewaltschutz, häusliche oder "
         "sexualisierte Gewalt, die Istanbul-Konvention, Stalking, LSBTIQ*, queer, Antidiskriminierung, Diskriminierung, "
         "Rassismus, Antisemitismus, Sexismus, Diversität oder Vielfalt (nicht Artenvielfalt), aber keines der Wörter "
         "der Stränge davor"),
        ("integration", "Integration, Migration und Geflüchtete",
         "Der Titel nennt den Integrationsrat, Integrationskurse und andere Angebote der Integration (nicht "
         "Integrationshilfe und nicht die Integration einer Sache), Migration, Zuwanderung, Geflüchtete, Flüchtlinge, "
         "Flucht, Asyl, Einbürgerung, Ausländerbehörde oder Ausländeramt, Willkommen, interkulturell, kultursensibel "
         "oder Chancengerechtigkeit, aber keines der Wörter der Stränge davor"),
        ("international", "Internationales und Städtepartnerschaften",
         "Der Titel nennt Städtepartnerschaft, Partnerstadt, Städtenetzwerk, internationale Zusammenarbeit oder "
         "Beziehungen, Europa (nicht europaweit), Europäische Union, Entwicklungszusammenarbeit, Eine Welt, Fairtrade, "
         "Konsulat, Delegationsreise, Jugend- oder Fachaustausch oder die Agenda 2030, aber keines der Wörter der "
         "Stränge davor"),
        ("weitere", "Weitere Vorlagen zu Beteiligung, Integration und Internationales",
         "Vorlagen mit Beratung im Ausschuss für Bürgerbeteiligung, Anregungen und Beschwerden oder im Ausschuss für "
         "die Gleichstellung von Frauen und Männern ohne Wort eines anderen Strangs, wenn höchstens drei Ausschüsse sie "
         "beraten und der Titel weder Haushalt noch Wirtschaftspläne nennt; nach Stadtbezirk"),
    ],
    regeln=[
        Regel("anregungen", titel=ANREGUNGEN),
        Regel("beteiligung", titel=BETEILIGUNG),
        Regel("gleichstellung", titel=GLEICHSTELLUNG),
        Regel("integration", titel=INTEGRATION),
        Regel("international", titel=INTERNATIONAL),
        Regel("weitere", gremium_tor=True),
    ],
    ausschluss=AUSSCHLUSS,
    tor_ausschluss=TOR_AUSSCHLUSS,
    fachausschuss=(BETEILIGUNGSAUSSCHUSS, GLEICHSTELLUNGSAUSSCHUSS),
    # Gremium-Tor nur bei höchstens drei beratenden Ausschüssen (wie Verkehr, Entscheidung 25.11.2026 (2))
    tor_hoechstens=3,
    tor_gremien=Auswahl(gruppe="ausschuss"),
    # Eingaben betreffen oft einen Ort: nach Stadtbezirk wie „weitere“
    nach_bezirk=frozenset({"anregungen", "weitere"}),
    einklappen_ab=15,
    leer_ausblenden=frozenset({"anregungen", "beteiligung", "gleichstellung", "integration", "international",
                               "weitere"}),
    # Eingaben und Einwohnerfragen sind nie ein Punkt (dossier.punkt_art), auch nicht im Strang der Anregungen; dort
    # können Beschlussvorlagen und Anträge ohne Merkmal einer Eingabe stehen, etwa als Folgevorlage
    punkt_straenge=("anregungen", "beteiligung", "gleichstellung", "integration", "international", "weitere"),
    # Punkte nur mit Beratung in Rat, Hauptausschuss oder einem der beiden Fachausschüsse
    punkt_gremien=(RAT, HAUPT, BETEILIGUNGSAUSSCHUSS, GLEICHSTELLUNGSAUSSCHUSS),
    punkt_text="im Rat, im Hauptausschuss, im Ausschuss für Bürgerbeteiligung, Anregungen und Beschwerden oder im "
               "Ausschuss für die Gleichstellung von Frauen und Männern",
    # Bahn der beiden Fachausschüsse ohne eigene Beschriftung: „Fachausschüsse“ (dossier.bahnen)
    bahnen=[("bv", "Bezirks\u00advertretungen"), (TOR, ""), ("fach", "andere Ausschüsse und Gremien"),
            ("rat", "Haupt\u00adausschuss und Rat")],
    bahn_regeln=(("bv", BV), ("rat", RAT), ("rat", HAUPT)),
    sitzungs_gremien=(BETEILIGUNGSAUSSCHUSS, GLEICHSTELLUNGSAUSSCHUSS, HAUPT, RAT, BV),
    sitzungen_text="Die nächste Sitzung des Ausschusses für Bürgerbeteiligung, Anregungen und Beschwerden, des "
                   "Ausschusses für die Gleichstellung von Frauen und Männern, des Hauptausschusses, des Rates und jeder "
                   "Bezirksvertretung laut Sitzungskalender der Stadt.",
    karten_links=(("gremium", None, "Vorlagen des Ausschusses"),),
    hinweis="Zuordnung zu den Strängen abgeleitet: feste Regeln aus der Beratung im Ausschuss für Bürgerbeteiligung, "
            "Anregungen und Beschwerden oder im Gleichstellungsausschuss, Wörtern im Titel und Folgevorlagen, je "
            "Vorlage mit Grund; keine Zitate",
    bild_titel="Zeitleiste: Beteiligung, Integration und Internationales in Bezirksvertretungen, Fachausschüssen, "
               "Hauptausschuss und Rat",
    feed_text="zu Beteiligung, Integration und Internationales",
    pruefung_text="Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von "
                  "Hand bestätigt: 9 passend, 1 teilweise, 6 ohne angezeigten Titel nicht beurteilbar; in der "
                  "Gegenprobe fehlte keine von 3 beurteilbaren); die Regeln blieben unverändert.",
    pruefung_datum="2026-11-27",
    methode="Feste Regeln in dieser Reihenfolge: Ausschluss (Personalien wie Wahlen und Bestellungen von Personen, "
            "Besetzungen, Sitzungsorganisation, Benennungen und Ehrungen), Zeitraum, Folgevorlagen, Wörter im Titel je "
            "Strang (Eingaben nach § 24 GO NRW vor Bürgerbeteiligung, dann Gleichstellung, Integration und "
            "Internationales), zuletzt die Beratung im Ausschuss für Bürgerbeteiligung, Anregungen und Beschwerden oder "
            "im Ausschuss für die Gleichstellung von Frauen und Männern allein, aber nur, wenn höchstens drei Ausschüsse "
            "die Vorlage beraten und der Titel weder Haushalt noch Wirtschaftspläne nennt. Eingaben erkennt die Seite am "
            "Titel, weil die Vorlagenarten der Stadt sie nicht nennen. Integrationsrat und internationale Gremien sind "
            "kein Beleg, nur Wörter im Titel.",
    nicht_gezeigt=[
        "<strong>Personen hinter Eingaben:</strong> Anregungen und Beschwerden stammen oft von einzelnen Menschen. Die "
        "Seite nennt keine Namen, zeigt Titel ohne Hausnummer und setzt Eingaben nicht als Punkt ins Bild; die Karte "
        "verortet sie höchstens auf Straße oder Stadtteil.",
        "<strong>Inhalte der Eingaben und Dokumente:</strong> keine Zitate und keine Auszüge.",
        "<strong>Eingaben ohne Merkmal im Titel:</strong> Nennt der Titel weder „§ 24“ noch Eingabe, Beschwerde oder "
        "Petition, erkennt die Seite die Eingabe nicht; sie steht dann nur über ein anderes Wort oder die Beratung im "
        "Ausschuss hier.",
        "<strong>Personalien, Wahlen und Sitzungsorganisation:</strong> Titel mit Wahl oder Wahlen (auch der "
        "Seniorenvertretung), Besetzungen, Benennungen, Bestellungen von Mitgliedern und Schriftführungen, "
        "Sitzungskalender und Niederschriften ordnet die Seite keinem Strang zu, auch wenn der Titel einen der "
        "Ausschüsse nennt.",
        "<strong>Integrationsrat und internationale Gremien:</strong> Ihre Beratung allein ordnet keine Vorlage zu; "
        "dort zählen nur Wörter im Titel.",
        "<strong>Vorlagen vieler Ausschüsse:</strong> Beraten mehr als drei Ausschüsse eine Vorlage, genügt die Beratung "
        "in einem der beiden Fachausschüsse allein nicht; die Vorlage steht dann nur mit einem passenden Wort im Titel "
        "oder als Folgevorlage hier.",
        "<strong>Nichtöffentliche Beratungen.</strong>",
        "<strong>Federführende Dienststelle:</strong> Sie steht in den Kölner Daten des Ratsinformationssystems nicht.",
        "<strong>Namen von Personen.</strong>",
    ],
    # Prüfbogen (tools/themen_pruefbogen.py): 14 Vorlagen aus den Strängen (im Strang „weitere“ beide nur über das
    # Gremium; Eingaben ohne Titel), 2 Folgevorlagen und 4 nicht zugeordnete mit passendem Wort im Titel oder Beratung in
    # einem der beiden Ausschüsse (Gegenprobe): zusammen 20
    stichprobe_je_strang={"anregungen": 3, "beteiligung": 3, "gleichstellung": 2, "integration": 2, "international": 2,
                          "weitere": 2},
    stichprobe_nur_gremium=2,
    stichprobe_folge=2,
    stichprobe_ohne=4,
    kandidat=re.compile(r"Bürger|Einwohner|Beteiligung|Anregung|Beschwerde|Eingabe|Frauen|Gleichstellung|Integration|"
                        r"Migration|Flüchtling|Geflüchtete|International|Partner|Europa|Vielfalt", re.I),
    farben=("#0f766e", "#0d9488", "#f59e0b"),  # Übersicht thema/: Schrift, Verlauf (Petrol zu Bernstein)
    symbol='<circle cx="8" cy="8" r="3"/><circle cx="16" cy="8" r="3"/><path d="M2.5 19c.8-3.2 3-5 5.5-5s4.7 1.8 5.5 5"/>'
           '<path d="M13.6 14.6c.7-.4 1.5-.6 2.4-.6 2.5 0 4.7 1.8 5.5 5"/>',
)
