"""Themenseite „Kinder, Jugend und Familie“ (thema/kinder-jugend-und-familie/) nach den Entscheidungen vom
27.11.2026; Prüfbogen an echten Vorlagen im Gespräch am 27.11.2026 (tools/themen_pruefbogen.py; Ergebnis in
pruefung_text, Regeln unverändert), freigegeben am 27.11.2026 (config.THEMENSEITEN_FREIGEGEBEN).

Zuordnung wie bei Verkehr (dossier.zuordnen) nur über die Beratung im Jugendhilfeausschuss (Gremium-Tor: Gruppe
„ausschuss“ und § 13 der Zuständigkeitsordnung, Ausschuss für Kinder, Jugend und Familie; Kennung zur Laufzeit; nur bei
Vorlagen, die höchstens drei Ausschüsse beraten), Wörter im Titel und Folgevorlagen; Zeitraum ab Beginn der Wahlperiode.

Abgrenzung: Kitas und Kindertagespflege gehören hierher (Strang „kita“), Schulen und der Offene Ganztag an Schulen zu
„Schule und Bildung“ (bildung.py): OGS ist hier kein Wort, eine Vorlage dazu steht hier nur über den Jugendhilfeausschuss
(Strang „weitere“). Maßnahmen des Verkehrs an Kitas und Spielstraßen gehören zu „Verkehr und Mobilität“
(bildung.VERKEHR_VORRANG). Kölner Straßennamen („Am Kindergarten“, „Kindergartengässchen“, „Platz der Kinderrechte“,
„Weltjugendtagsweg“) treffen kein Wort (tests/test_thema_kinder.py). Datenschutz: Die Seite nennt keine Angaben über
einzelne Kinder oder Familien; Titel stehen wie auf der übrigen Seite.
Farben und Symbol wie die Seite „Kinder und Jugend“ in daimpad/ratsatlas-bonn (nur Gestaltung)."""
import re

from ..dossier import TOR, Auswahl, Regel, Thema
from ..topics import THEMES
from .bildung import ORGA, TOR_FREMD, VERKEHR_VORRANG
from .verkehr import PERSONALIEN

AUSSCHLUSS = re.compile(PERSONALIEN + "|" + ORGA + "|" + VERKEHR_VORRANG, re.I)

# Kitas und Kindertagespflege (nicht die Kölner Straßen „Am Kindergarten“ und „Kindergartengässchen“; Familienzentren
# sind in Nordrhein-Westfalen Kitas, Familiengrundschulzentren gehören zur Schule)
KITA = re.compile(r"(?<![a-zäöüß])(?:plus)?[Kk]i[Tt][Aa]s?(?![a-zäöüß])|KITA|Kita-|Kindertages\w*|"
                  r"(?<!Am )Kinderg[aä]rten(?!gäss)\w*|Kinderbetreuung|Kinderbildungsgesetz|Kinderbil-dungsgesetz|"
                  r"KiBiz|Familienzentr|Elternbeitr|Betreuungspl[aä]tz|(?<![\w-])U3(?![\w-])|Tagesmütter|Tagesväter|"
                  r"Kindertagespflege")
# Spielplätze und Bewegungsräume (nicht Spielstraße: Verkehr; nicht Geldspielgeräte, Spielzeit, Schauspiel)
SPIELEN = re.compile(r"Spielpl[aä]tz|Spielfl[aä]che|Spielbereich|Spielpunkt|Spielgerät(?<!Geldspielgerät)|"
                     r"Spiel- und Bolzplatz|Bolzpl[aä]tz|Skate\w*|Spielraum für Kinder|Abenteuerspiel|Wasserspiel|"
                     r"Jugendpark|Kinderspiel|Spielmobil|Spielewerkstatt", re.I)
# Jugendarbeit und Jugendeinrichtungen, Beteiligung junger Menschen, Mädchenarbeit
JUGEND = re.compile(r"Jugendzentr|Jugendeinrichtung|Jugendtreff|Kindertreff|Jugendarbeit|Jugendförder|"
                    r"Kinder- und Jugendförder|Jugendbeteiligung|Kinder- und Jugendbeteiligung|Beteiligung junger|"
                    r"Jugendforum|Jugendvertret|Jugendparlament|Tag der Jugend|Jugendbüro|[Jj]ugendpflege|Jugendhaus|"
                    r"Jugendkultur|Jugendserver|Jugendinformation|Ferienangebot|Ferienfreizeit|Ferienprogramm|"
                    r"Medienpädagog|Mädchenarbeit|Jungenarbeit|Streetwork|Jugendberatung|Jugendschutz")
# Kinderschutz, Erziehungshilfen und Unterstützung von Familien
SCHUTZ = re.compile(r"Kinderschutz|Landeskinderschutz|Kindeswohl|Hilfen? zur Erziehung|Erziehungshilfe|"
                    r"Erziehungsberatung|Familienberatung|Frühe Hilfen|Inobhutnahme|Pflegekind|Pflegefamilie|Adoption|"
                    r"Vormundschaft|Allgemeine[nr]? Soziale[nr]? Dienst|(?<![\w-])ASD(?![\w-])|Gefährdungsmeldung|"
                    r"Jugendgerichtshilfe|Haus des Jugendrechts|Kinderarmut|Familienarmut|KinderWillkommen|"
                    r"Familienhebamme|Elterngeld|Unterhaltsvorschuss|Familienbüro|Familienkarte|Alleinerziehend|"
                    r"(?<!Platz der )Kinderrechte|Kinderschutzentwicklung|Jugendhilfe im Strafverfahren")
# Weitere: Kinder, Jugend, Familien, Eltern allgemein (nicht Jugendhilfeausschuss im Titel, nicht Mehr- und
# Einfamilienhäuser, nicht Familiengeschichte, nicht Namen wie „Familie-…-Stiftung“)
WEITERE = re.compile(r"(?<!Platz der )(?<![a-zäöüß])Kinder(?!garten)\w*|(?<![a-zäöüß])Kindern?(?![a-zäöüß])|"
                     r"(?<![a-zäöüß])Jugend(?!hilfeausschuss)\w*|(?<![a-zäöüß])Familie(?!ngeschicht|-[A-ZÄÖÜ])\w*|"
                     r"(?<![a-zäöüß])Eltern\w*|Mädchen|Jugendliche|Jugendamt|kinderfreundlich|jugendfreundlich|"
                     r"Säugling|Neugeboren")
# nur über das Gremium nie: Haushalt und Wirtschaftspläne, Bestellung und Geschäftsordnung wie bei Verkehr, dazu
# Bauleitplanung (Bebauungs- und Flächennutzungspläne gehören zu „Bauen und Stadtentwicklung“) und
# bildung.TOR_FREMD (Themen anderer Seiten)
TOR_AUSSCHLUSS = re.compile(r"Haushalt|Stellenplan|Jahresabschluss|Wirtschaftsplan|Beteiligungsbericht|"
                            r"Geschäftsordnung|Bestellung|Bebauungsplan|Flächennutzungsplan|(?<![\w-])FNP(?![\w-])|"
                            + TOR_FREMD, re.I)

JHA = Auswahl(gruppe="ausschuss", paragraf=13)   # Jugendhilfeausschuss, § 13 (Ausschuss für Kinder, Jugend und Familie)
HAUPT = Auswahl(gruppe="ausschuss", paragraf=7)
RAT = Auswahl(gruppe="rat")
BV = Auswahl(gruppe="bezirksvertretung")

THEMA = Thema(
    key="kinder",
    pfad="thema/kinder-jugend-und-familie/",
    titel=dict(THEMES)["kinder"],
    lead="Welche Vorlagen betreffen Kitas und Kindertagespflege, Spielplätze, Jugendarbeit, Kinderschutz und Hilfen "
         "für Familien in Köln? Diese Seite ordnet Vorlagen aus dem Ratsinformationssystem der Stadt seit Beginn der "
         "Wahlperiode ({seit}) und zeigt, wo die Verfahren stehen und wann darüber beraten wird.",
    seo_text="Kinder, Jugend und Familie in Köln: {vorlagen} aus dem Ratsinformationssystem zu Kitas, Spielplätzen, "
             "Jugendarbeit, Kinderschutz und Hilfen für Familien, mit den nächsten Sitzungen.",
    straenge=[
        ("kita", "Kitas und Kindertagespflege",
         "Der Titel nennt Kita, Kindertagesstätte, Kindertageseinrichtung, Kindertagesbetreuung, Kindergarten, "
         "Kindertagespflege, Kinderbetreuung, Kinderbildungsgesetz (KiBiz), Familienzentren, Elternbeiträge oder "
         "Betreuungsplätze"),
        ("spielen", "Spielplätze und Bewegungsräume",
         "Der Titel nennt Spielplatz, Spielfläche, Spielgeräte, Bolzplatz, Skateanlage, Wasserspielplatz oder "
         "Jugendpark (nicht Spielstraße, Spielzeit oder Geldspielgeräte), aber kein Wort zu Kitas"),
        ("jugend", "Jugendarbeit und Jugendeinrichtungen",
         "Der Titel nennt Jugendzentrum, Jugendeinrichtung, Jugend- oder Kindertreff, Jugendarbeit, Jugendförderung, "
         "Beteiligung junger Menschen (etwa Jugendforum, Jugendvertretung, Tag der Jugend), Ferienangebote, "
         "Medienpädagogik, Mädchenarbeit, Streetwork oder Jugendschutz, aber keines der Wörter der Stränge davor"),
        ("schutz", "Kinderschutz und Hilfen für Familien",
         "Der Titel nennt Kinderschutz, Kindeswohl, Hilfen zur Erziehung, Erziehungs- oder Familienberatung, Frühe "
         "Hilfen, Inobhutnahme, Pflegekinder und Pflegefamilien, Adoption, den Allgemeinen Sozialen Dienst, "
         "Jugendgerichtshilfe, Kinderarmut, Willkommensbesuche, Elterngeld, Unterhaltsvorschuss oder Kinderrechte, aber "
         "keines der Wörter der Stränge davor"),
        ("weitere", "Weitere Vorlagen zu Kinder, Jugend und Familie",
         "Der Titel nennt Kinder, Jugend, Jugendliche, Familien, Eltern, Mädchen oder das Jugendamt (nicht im Namen des "
         "Jugendhilfeausschusses), aber keines der Wörter der anderen Stränge; dazu Vorlagen mit Beratung im "
         "Jugendhilfeausschuss, die höchstens drei Ausschüsse beraten, ohne passendes Wort und nicht zu Haushalt, "
         "Wirtschaftsplänen, Bauleitplanung oder Themen anderer Seiten (etwa Integration und Aufenthalt, Vielfalt, "
         "Kriminalität, Kulturförderung); nach Stadtbezirk"),
    ],
    regeln=[
        Regel("kita", titel=KITA),
        Regel("spielen", titel=SPIELEN),
        Regel("jugend", titel=JUGEND),
        Regel("schutz", titel=SCHUTZ),
        Regel("weitere", titel=WEITERE),
        Regel("weitere", gremium_tor=True),
    ],
    ausschluss=AUSSCHLUSS,
    tor_ausschluss=TOR_AUSSCHLUSS,
    fachausschuss=JHA,
    tor_hoechstens=3,
    tor_gremien=Auswahl(gruppe="ausschuss"),
    nach_bezirk=frozenset({"weitere"}),
    einklappen_ab=15,
    leer_ausblenden=frozenset({"kita", "spielen", "jugend", "schutz", "weitere"}),
    punkt_straenge=("kita", "spielen", "jugend", "schutz", "weitere"),
    punkt_gremien=(RAT, HAUPT, JHA),
    punkt_text="im Rat, im Hauptausschuss oder im Jugendhilfeausschuss",
    bahnen=[("bv", "Bezirks\u00advertretungen"), (TOR, "Jugendhilfe\u00adausschuss"),
            ("fach", "andere Ausschüsse und Gremien"), ("rat", "Haupt\u00adausschuss und Rat")],
    bahn_regeln=(("bv", BV), ("rat", RAT), ("rat", HAUPT)),
    sitzungs_gremien=(JHA, HAUPT, RAT, BV),
    sitzungen_text="Die nächste Sitzung des Jugendhilfeausschusses, des Hauptausschusses, des Rates und jeder "
                   "Bezirksvertretung laut Sitzungskalender der Stadt.",
    karten_links=(("ebene", "kitas", "Kitas"), ("gremium", None, "Vorlagen des Jugendhilfeausschusses")),
    hinweis="Zuordnung zu den Strängen abgeleitet: feste Regeln aus der Beratung im Jugendhilfeausschuss, Wörtern im "
            "Titel und Folgevorlagen, je Vorlage mit Grund; keine Zitate",
    bild_titel="Zeitleiste: Kinder, Jugend und Familie in Bezirksvertretungen, Jugendhilfeausschuss, Hauptausschuss "
               "und Rat",
    feed_text="zu Kinder, Jugend und Familie",
    pruefung_text="Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von "
                  "Hand bestätigt: 14 passend, 1 teilweise, 1 nicht beurteilbar; in der Gegenprobe fehlte keine von "
                  "4); die Regeln blieben unverändert.",
    pruefung_datum="2026-11-27",
    methode="Feste Regeln in dieser Reihenfolge: Ausschluss (Personalien wie Wahlen und Bestellungen von Personen, "
            "Sitzungsorganisation, Benennungen, Maßnahmen des Verkehrs an Kitas wie Tempo, Zebrastreifen und Parken), "
            "Zeitraum, Folgevorlagen, Wörter im Titel je Strang (Kitas zuerst), zuletzt die Beratung im "
            "Jugendhilfeausschuss allein, aber nur, wenn höchstens drei Ausschüsse die Vorlage beraten und der Titel "
            "weder Haushalt, Wirtschaftspläne und Bauleitplanung noch Themen anderer Seiten nennt. Schulen und der "
            "Offene Ganztag an Schulen gehören zur Seite "
            "„Schule und Bildung“; hier stehen sie nur über den Jugendhilfeausschuss.",
    nicht_gezeigt=[
        "<strong>Beträge:</strong> Kosten von Maßnahmen stehen in den Dokumenten der Vorlagen, nicht in den Daten des "
        "Ratsinformationssystems; die Seite nennt keine Beträge und keine Haushaltsdaten.",
        "<strong>Keine Verortung auf Hausnummern:</strong> Örtliche Vorgänge stehen nach Stadtbezirk; Kitas und Orte "
        "zeigt die Karte. Titel stehen wie im Ratsinformationssystem, bei Vorlagen aus der Einwohnerschaft (etwa "
        "Eingaben nach § 24 GO NRW) ohne Hausnummer.",
        "<strong>Angaben über einzelne Kinder, Jugendliche und Familien:</strong> keine; die Seite zählt und ordnet nur "
        "Vorlagen.",
        "<strong>Personalien und Sitzungsorganisation:</strong> Wahlen, Besetzungen und Mitgliederwechsel, Bestellungen, "
        "Benennungen, Rederecht, Sitzungskalender und Niederschriften ordnet die Seite keinem Strang zu, auch wenn der "
        "Titel den Jugendhilfeausschuss nennt.",
        "<strong>Schulen und Offener Ganztag</strong> stehen auf der Seite „Schule und Bildung“, Verkehr an Kitas und "
        "Spielstraßen auf der Seite „Verkehr und Mobilität“.",
        "<strong>Vorlagen vieler Ausschüsse:</strong> Beraten mehr als drei Ausschüsse eine Vorlage (etwa Berichte für "
        "die ganze Stadt), genügt die Beratung im Jugendhilfeausschuss allein nicht; die Vorlage steht dann nur mit "
        "einem passenden Wort im Titel oder als Folgevorlage hier. Ebenso Vorlagen des Ausschusses zu Themen anderer "
        "Seiten (etwa Integration, Vielfalt, Kriminalität, Kulturförderung).",
        "<strong>Nichtöffentliche Beratungen.</strong>",
        "<strong>Federführende Dienststelle:</strong> Sie steht in den Kölner Daten des Ratsinformationssystems nicht.",
        "<strong>Vorlagen nur in Bezirksvertretungen</strong> ohne passendes Wort im Titel.",
        "<strong>Inhalte der Dokumente:</strong> keine Zitate und keine Auszüge.",
        "<strong>Namen von Personen.</strong>",
    ],
    # Prüfbogen: je inhaltlichem Strang 3, „weitere“ 2 + 2 nur über das Gremium, 2 Folgevorlagen, 4 Gegenproben
    stichprobe_je_strang={"kita": 3, "spielen": 2, "jugend": 3, "schutz": 2, "weitere": 4},
    stichprobe_nur_gremium=2,
    stichprobe_folge=2,
    stichprobe_ohne=4,
    kandidat=re.compile(r"Kind|Kita|Jugend|Famili|Eltern|Spiel|Mädchen|Erzieh|Betreuung", re.I),
    farben=("#0f766e", "#0d9488", "#5eead4"),  # Übersicht thema/: Schrift, Verlauf
    symbol='<circle cx="8" cy="5" r="2.5"/><path d="M8 8v7M5 11h6M8 15l-2 5M8 15l2 5"/><circle cx="17" cy="10" r="2"/>'
           '<path d="M17 12v4M15 14h4M17 16l-1.5 4M17 16l1.5 4"/>',
)
