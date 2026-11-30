"""Themenseite „Bauen und Stadtentwicklung“ (thema/bauen-und-stadtentwicklung/) nach den Entscheidungen des
Auftraggebers vom 27.11.2026 (Fachausschüsse, Prüfbogen, Regeln); freigegeben am 27.11.2026
(config.THEMENSEITEN_FREIGEGEBEN).

Zuordnung wie bei „Verkehr und Mobilität“ (pipeline/themenseiten/verkehr.py) nur über
- die Beratung im Ausschuss für Bauen und Wohnen (§ 9 der Zuständigkeitsordnung) oder im Ausschuss für
  Stadtentwicklung und regionale Zusammenarbeit (§ 22), beide mit Gruppe „ausschuss“, Kennung zur Laufzeit aus
  gremien.json (Gremium-Tor; abgesagte Sitzungen zählen nicht; nur bei Vorlagen, die höchstens drei Ausschüsse beraten),
- Wörter im Titel (Wortlisten unten, in der Reihenfolge der Regeln geprüft) und
- Folgevorlagen über die veröffentlichten Beziehungen superordinated und subordinated (dossier.verfahren).
Rat, Hauptausschuss, Bezirksvertretungen, Liegenschafts-, Rechnungsprüfungs- und Finanzausschuss öffnen kein Tor.
Abgrenzung zu Verkehr (Entscheidung 27.11.2026): Straßenbau bleibt Verkehr. Bauen meint Hochbau, Bauleitplanung,
Wohnungsbau und Stadtentwicklung: Die Wortlisten nennen keine Straßen, Brücken oder Bahnen, Bauarbeiten zählen nur
zusammen mit einem Gebäude, und das Gremium-Tor öffnet nicht für Titel mit den Wörtern der Stränge von Verkehr und
Mobilität (TOR_AUSSCHLUSS). Planfeststellungen und Autobahnen sind seit dem Prüfbogen vom 27.11.2026 nicht mehr
ausgeschlossen (Entscheidung B): Sie stehen hier, wenn ein Wort im Titel, das Tor oder eine Folgevorlage sie zuordnet.
Wörter zu Energie und Klimaschutz sperren das Tor (TOR_ENERGIE, Entscheidung A): Solche Vorlagen ohne Wort zum Bauen
stehen nur unter „Umwelt, Grün und Klima“. Eine Vorlage kann zugleich auf einer anderen Themenseite stehen, wenn ihr
Titel Wörter beider Themen nennt.
Geprüft mit erfundenen Titeln (tests/test_thema_bauen.py) und am 27.11.2026 mit dem Prüfbogen an echten Vorlagen
(tools/themen_pruefbogen.py; Ergebnis in pruefung_text), danach Ausschluss und Tor-Sperre wie oben geändert. Farben und
Symbol nach der Seite „Wohnen“ in daimpad/ratsatlas-bonn (nur Gestaltung)."""
import re

from ..dossier import TOR, Auswahl, Regel, Thema
from ..topics import THEMES
from . import umwelt, verkehr

# vor allen Regeln, auch vor Folgevorlagen: Personalien und Sitzungsorganisation wie bei Verkehr (verkehr.PERSONALIEN),
# dazu Mitgliederwechsel, Berufungen und personelle Besetzungen (Jurys, Beiräte): Solche Titel können Namen von Personen
# enthalten; Benennungen (Straßen, Plätze, Mitglieder für den Gestaltungsbeirat, auch nach Personen) wie bei Verkehr.
# Planfeststellungen und Autobahnen nicht mehr (Prüfbogen vom 27.11.2026, Entscheidung B: zulassen)
PERSONALIEN = verkehr.PERSONALIEN + r"|Mitgliederwechsel|(?<![a-zäöüß])(?:Neu|Wieder)?[Bb]erufung|personelle\s+Besetzung"
AUSSCHLUSS = re.compile(r"(?:Um)?[Bb]enennung|Straßenname|" + PERSONALIEN, re.I)

# Bebauungspläne (auch vorhabenbezogen) und Flächennutzungsplan, „B-Plan“ und „FNP“ als Abkürzung, Bauleitplanung und
# Veränderungssperre; Satzungs- und Aufstellungsbeschlüsse nicht allein (sie stehen fast immer zusammen mit dem Plan)
BAULEITPLANUNG = re.compile(r"Bebauungspl[aä]n|\bB-Pl[aä]n|Flächennutzungspl[aä]n|Flächennutzungsplanänderung|"
                            r"Flächennutzunsplan|\bFNP\b|Bauleitplan|Veränderungssperre|vorhabenbezogene[nrs]?(?=\s)",
                            re.I)
# Wohnungsbau und Wohnen; nicht Wohnungslosigkeit (Soziales), Bewohnerparken und wohnraumnahes Parken (Verkehr), Wohnsitz,
# Zweitwohnungssteuer, Wohngebiet (in Kölner Titeln zum Parken) und nicht der Name des Ausschusses für Bauen und Wohnen
WOHNEN = re.compile(r"Wohnungsbau|Wohnbau|Wohnraum(?!nah)|Wohnungsnot|"
                    r"(?<![\w-])Wohnungen\b|Wohnungsangebot|Wohnungsmarkt|Wohnungspolitik|Wohnungswesen|"
                    r"Wohnungsleerst|Leerstand|Wohngebäude|Wohnquartier|Wohnformen|Wohnprojekt|"
                    r"(?<![\w-])(?<!Ausschuss für Bauen und )(?<!Ausschusses für Bauen und )(?<!Ausschuss Bauen und )"
                    r"(?<!Ausschusses Bauen und )Wohnen\b|(?<![\w-])Miet(?:e|en|preis|spiegel|wohnung|erschutz|recht|wucher)\w*|"
                    r"Mietpreis|Belegungs(?:recht|bindung|vereinbarung)|Belegrecht|Zweckentfremdung|"
                    r"Erhaltungssatzung|Milieuschutz|Baulandmodell|Bau-?[Tt]urbo|Wohnungsbaugesellschaft|"
                    r"genossenschaftliche[nrs]?\s+Wohn|Wohnungsgenossenschaft|Studierendenwohn|Wohnheim", re.I)
# Bauarbeiten an Gebäuden (Hochbau): ein Wort zur Bauarbeit (HOCHBAU) zusammen mit einem Gebäude (GEBAEUDE); Straßen,
# Brücken, Haltestellen und Wege sind keine Gebäude (Straßenbau bleibt Verkehr). Nicht „Erweiterung“ allein
# (Öffnungszeiten, Bildungsgänge, Schulhöfe, Buslinien), nicht Planungs- und Bedarfsfeststellungsbeschlüsse allein
# (auch für Haltestellen), nicht „Zentrum“ allein (Bezirkszentrum als Ort)
HOCHBAU = re.compile(r"(?<![\w-])(?:Generalinstandsetzung|Generalsanierung|Instandsetzung|Sanierung|"
                     r"Teilsanierung|Neubau|Ersatzneubau|Erweiterungs(?:neu)?bau|Umbau|Rückbau|Abriss|"
                     r"Errichtung(?!\s+(?:des|eines)\s+(?:neuen\s+)?Bildungsgang)|Interimsbau|Modulbau)\w*|"
                     r"\w*(?:neubau|sanierung|erweiterungsbau)\w*|Bau(?:beschluss|maßnahme|projekt|vorhaben|arbeiten)\w*|"
                     r"(?<![\w-])Bau(?:es|s)?(?=\s+(?:der|des|einer|eines|von)\s)|Bauliche[nr]?\s+(?:Situation|Zustand)|"
                     r"(?:Schul|Kultur)bau\w*",
                     re.I)
GEBAEUDE = re.compile(r"Gebäude|Schule|schule\b|Gymnasium|Berufskolleg|Schulzentrum|Kita\b|Kindertagesstätte|"
                      r"Familienzentrum|Museum|Bühnen|Oper\b|Schauspiel|Philharmonie|Bibliothek|Rathaus(?!platz|str)|"
                      r"Verwaltungsgebäude|Bürgerhaus|Bürgerzentrum|Jugendzentrum|Sporthalle|Turnhalle|Halle\b|Hallen\b|"
                      r"Schwimmbad|Hallenbad|Feuerwache|Rettungswache|Trauerhalle|Wohnhaus|Unterkunft|Unterkünfte|"
                      r"Wohnheim|Hilfezentrum|Bildungszentrum|Konzertsaal|Gewächshaus|Orangerie|"
                      r"Bunker|Kirche\b|Gebäudeensemble|Schulbau|Kulturbau|familienh[aä]us|Reihenh[aä]us|Frauenhaus|"
                      r"Krankenhaus|Hochhaus|Nachbarschaftsheim|[Ss]iedlung",
                      re.I)
# Stadtentwicklung und Städtebau; Denkmäler und Denkmalschutz, nicht Naturdenkmäler (Umwelt) und nicht ein Denkmal für
# Personen oder Ereignisse; nicht „öffentlicher Raum“ (in Kölner Titeln meist Ordnung, Sauberkeit oder Verkehr) und nicht
# der Masterplan Stadtgrün (Umwelt)
STADTENTWICKLUNG = re.compile(r"Stadtentwicklung(?!sausschuss|\s+und\s+regionale)|Stadtentwicklungskonzept|"
                              r"\bISEK\b|Städtebau|städtebaulich|Stadterneuerung|Stadtumbau|Sanierungsgebiet|"
                              r"vorbereitende[nr]?\s+Untersuchung|Entwicklungsmaßnahme|Quartiersentwicklung|"
                              r"Entwicklungskonzept|Rahmenplan|Masterplan\s+Innenstadt|Regionalplan|"
                              r"Zentrenkonzept|Einzelhandels- und Zentren|Qualifizierungsverfahren|"
                              r"Realisierungswettbewerb|Planungskonzept|Gestaltungsbeirat|Baukultur|Stadtbild|"
                              r"Lebenswerte Veedel|Soziale Stadt|Bestandsquartier|(?<![\w-])Neue[ns]? Quartier|"
                              r"Stadtquartier|(?<![\w-])Denkmal(?!e?\s+(?:für|zu))|(?<!Natur)denkmal(?!e?\s+(?:für|zu))", re.I)
# Bauaufsicht und Bauvorhaben ohne Gebäude im Titel; nicht ein Bauvorhaben, mit dem eine Querungshilfe zusammenhängt
# (Verkehr), nicht der Name des Ausschusses für Bauen und Wohnen
WEITERE = re.compile(r"Bauantr[aä]g|Baugenehmigung|Bauaufsicht|Bauordnung|Bauvoranfrage|"
                     r"(?<!mit dem )Bauvorhaben(?!s?\s+Querung)|Bauprojekt|Baugebot|Baustillstand|(?<![\w-])Baukosten|"
                     r"Bautätigkeit|Baufertigstellung|Bauland|Bauflächen|Baugebiet|(?<![\w-])Baurecht|(?<![\w-])baurechtlich|"
                     r"planungsrechtlich|"
                     r"Baustandard|(?<![\w-])(?<!Ausschuss für )(?<!Ausschusses für )(?<!Ausschuss )(?<!Ausschusses )"
                     r"Bauen\b|Bebauung|Brachfläche|Gewerbeflächen", re.I)
# mehrdeutige Wörter: nur zusammen mit der Beratung in einem der Fachausschüsse
MEHRDEUTIG = re.compile(r"Quartier|Areal|Gelände|Grundstück|Fläche|Vorhaben|Projekt|Konzept", re.I)
# Gremium-Tor nie: Haushalt und Wirtschaftspläne, Geschäftsordnung, Bestellung (wie verkehr.TOR_AUSSCHLUSS); Titel mit
# Wörtern der Stränge von Verkehr und Mobilität (VERKEHR_WOERTER, auch für wirtschaft.TOR_AUSSCHLUSS; Straßenbau bleibt
# Verkehr, Entscheidung 27.11.2026); Titel mit Wörtern zu Energie und Klimaschutz (TOR_ENERGIE: die Wörter des Strangs
# „Klimaschutz und Energie“ von Umwelt, Grün und Klima, umwelt.KLIMASCHUTZ, auch Solar und Windkraft im Namen einer
# Gesellschaft, dazu Energie und Wärme in jeder Form; Prüfbogen vom 27.11.2026, Entscheidung A: Wärmeplanung und
# Ähnliches ohne Wort zum Bauen nur unter Umwelt)
VERKEHR_WOERTER = "|".join(f"(?:{r.pattern})" if r is verkehr.STRASSENBAU else f"(?i:{r.pattern})"
                           for r in (verkehr.PARKEN, verkehr.BUS_BAHN, verkehr.STRASSENBAU, verkehr.RAD_FUSS,
                                     verkehr.TEMPO, verkehr.STRASSEN, verkehr.STRASSENRECHT, verkehr.WEITERE))
TOR_ENERGIE = re.compile(umwelt.KLIMASCHUTZ.pattern + r"|Solar|Windkraft|Energie|energetisch|Wärme", re.I)
TOR_AUSSCHLUSS = re.compile(f"(?i:{verkehr.TOR_AUSSCHLUSS.pattern})|{VERKEHR_WOERTER}|(?i:{TOR_ENERGIE.pattern})")

BAU = Auswahl(gruppe="ausschuss", paragraf=9)    # Ausschuss für Bauen und Wohnen, § 9 der Zuständigkeitsordnung
STEA = Auswahl(gruppe="ausschuss", paragraf=22)  # Ausschuss für Stadtentwicklung und regionale Zusammenarbeit, § 22
HAUPT, RAT, BV = verkehr.HAUPT, verkehr.RAT, verkehr.BV

THEMA = Thema(
    key="bauen",
    pfad="thema/bauen-und-stadtentwicklung/",
    titel=dict(THEMES)["bauen"],
    lead="Welche Vorlagen betreffen Bebauungspläne, Wohnungsbau, Neubau und Sanierung von Gebäuden und die Entwicklung "
         "von Stadtteilen in Köln? Diese Seite ordnet Vorlagen aus dem Ratsinformationssystem der Stadt seit Beginn "
         "der Wahlperiode ({seit}) und zeigt, wo die Verfahren stehen und wann darüber beraten wird.",
    seo_text="Bauen und Stadtentwicklung in Köln: {vorlagen} aus dem Ratsinformationssystem zu Bebauungsplänen, "
             "Wohnungsbau, Gebäuden und Stadtentwicklung, mit den nächsten Sitzungen.",
    straenge=[
        ("bauleitplanung", "Bebauungspläne und Flächennutzungsplan",
         "Der Titel nennt einen Bebauungsplan (auch vorhabenbezogen oder als B-Plan), den Flächennutzungsplan (FNP), "
         "die Bauleitplanung oder eine Veränderungssperre"),
        ("wohnen", "Wohnungsbau und Wohnen",
         "Der Titel nennt Wohnungsbau, Wohnraum, Wohnungen, Wohnen (nicht im Namen des Ausschusses für Bauen und "
         "Wohnen), Mieten, Belegungsrechte, Leerstand, Zweckentfremdung, Erhaltungssatzung, Baulandmodell, Bau-Turbo, "
         "Wohngebäude, Wohnquartiere oder Wohnheime, aber keines der Wörter zu Bebauungsplänen"),
        ("hochbau", "Neubau und Sanierung von Gebäuden",
         "Der Titel nennt eine Bauarbeit (Neubau, Erweiterungsbau, Sanierung, Generalinstandsetzung, Umbau, Rückbau, "
         "Abriss, Errichtung, Baubeschluss, Baumaßnahme, Bau eines …, baulicher Zustand) zusammen mit einem Gebäude "
         "(Schule, Kita, Museum, Bühnen, Bibliothek, Halle, Feuerwache, Unterkunft, Wohnhaus, Siedlung und "
         "Ähnliches) oder Schul- und Kulturbau, aber keines der Wörter der Stränge davor; Straßen, Brücken und "
         "Haltestellen sind keine Gebäude (Verkehr und Mobilität)"),
        ("stadtentwicklung", "Stadtentwicklung und Städtebau",
         "Der Titel nennt Stadtentwicklung, Städtebau, Stadterneuerung, Sanierungsgebiete, Entwicklungskonzepte, "
         "Rahmenpläne, Regionalplan, Zentrenkonzept, städtebauliche Wettbewerbe und Planungskonzepte, neue Quartiere, "
         "den Gestaltungsbeirat, Baukultur oder Denkmäler und Denkmalschutz (nicht Naturdenkmäler), aber keines der "
         "Wörter der Stränge davor"),
        ("weitere", "Weitere Vorlagen zu Bauen und Stadtentwicklung",
         "Der Titel nennt Bauanträge, Baugenehmigungen, Bauaufsicht, Bauvorhaben, Bauprojekte, Baukosten, Bauland, "
         "Baugebiete, Baurecht, Baustandards, Bebauung oder Gewerbeflächen, aber keines der Wörter der anderen "
         "Stränge; dazu Vorlagen mit Beratung im "
         "Ausschuss für Bauen und Wohnen oder im Ausschuss für Stadtentwicklung und regionale Zusammenarbeit, die "
         "höchstens drei Ausschüsse beraten: mit Quartier, Areal, Gelände, Grundstück, Fläche, Vorhaben, Projekt oder "
         "Konzept im Titel oder ohne passendes Wort, beides nicht zu Haushalt und Wirtschaftsplänen und nicht mit "
         "Wörtern der Stränge von Verkehr und Mobilität oder zu Energie und Klimaschutz; nach Stadtbezirk"),
    ],
    regeln=[
        Regel("bauleitplanung", titel=BAULEITPLANUNG),
        Regel("wohnen", titel=WOHNEN),
        Regel("hochbau", titel=HOCHBAU, bedingung=GEBAEUDE),
        Regel("stadtentwicklung", titel=STADTENTWICKLUNG),
        Regel("weitere", titel=WEITERE),
        Regel("weitere", titel=MEHRDEUTIG, gremium_tor=True),
        Regel("weitere", gremium_tor=True),
    ],
    ausschluss=AUSSCHLUSS,
    tor_ausschluss=TOR_AUSSCHLUSS,
    fachausschuss=(BAU, STEA),
    tor_hoechstens=3,
    tor_gremien=Auswahl(gruppe="ausschuss"),
    nach_bezirk=frozenset({"weitere"}),
    einklappen_ab=15,
    leer_ausblenden=frozenset({"bauleitplanung", "wohnen", "hochbau", "stadtentwicklung", "weitere"}),
    punkt_straenge=("bauleitplanung", "wohnen", "hochbau", "stadtentwicklung", "weitere"),
    punkt_gremien=(RAT, HAUPT, BAU, STEA),
    punkt_text="im Rat, im Hauptausschuss, im Ausschuss für Bauen und Wohnen oder im Ausschuss für Stadtentwicklung "
               "und regionale Zusammenarbeit",
    bahnen=[("bv", "Bezirks­vertretungen"), (TOR, ""), ("fach", "andere Ausschüsse und Gremien"),
            ("rat", "Haupt­ausschuss und Rat")],
    bahn_regeln=(("bv", BV), ("rat", RAT), ("rat", HAUPT)),
    sitzungs_gremien=(BAU, STEA, HAUPT, RAT, BV),
    sitzungen_text="Die nächste Sitzung des Ausschusses für Bauen und Wohnen, des Ausschusses für Stadtentwicklung und "
                   "regionale Zusammenarbeit, des Hauptausschusses, des Rates und jeder Bezirksvertretung laut "
                   "Sitzungskalender der Stadt.",
    karten_links=(("ebene", "baupotenziale", "Wohnbaupotenziale"), ("ebene", "lebenswerte_veedel", "Lebenswerte Veedel"),
                  ("ebene", "denkmaeler", "Baudenkmäler"), ("gremium", None, "Vorlagen des Fachausschusses")),
    hinweis="Zuordnung zu den Strängen abgeleitet: feste Regeln aus der Beratung im Ausschuss für Bauen und Wohnen oder "
            "im Ausschuss für Stadtentwicklung und regionale Zusammenarbeit, Wörtern im Titel und Folgevorlagen, je "
            "Vorlage mit Grund; keine Zitate",
    bild_titel="Zeitleiste: Bauen und Stadtentwicklung in Bezirksvertretungen, Fachausschüssen, Hauptausschuss und Rat",
    feed_text="zu Bauen und Stadtentwicklung",
    pruefung_text="Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von Hand "
                  "bestätigt: 15 passend, 1 teilweise; in der Gegenprobe fehlte keine von 4), danach wurden die Regeln "
                  "geändert.",
    pruefung_datum="2026-11-27",
    methode="Feste Regeln in dieser Reihenfolge: Ausschluss (Personalien wie Wahlen, Bestellungen und Berufungen von "
            "Personen, Sitzungsorganisation, Benennungen), Zeitraum, Folgevorlagen, Wörter im Titel je Strang "
            "(Bauarbeiten nur zusammen mit einem Gebäude), zuletzt die Beratung im Ausschuss für Bauen und Wohnen oder "
            "im Ausschuss für Stadtentwicklung und regionale Zusammenarbeit allein, aber nur, wenn höchstens drei "
            "Ausschüsse die Vorlage beraten und der Titel weder Haushalt noch Wirtschaftspläne noch Wörter der Stränge "
            "von Verkehr und Mobilität noch Wörter zu Energie und Klimaschutz nennt. Nach der Stichprobe vom "
            "27.11.2026 geändert: Planfeststellungen und Autobahnen sind nicht mehr ausgeschlossen, Wörter zu Energie "
            "und Klimaschutz sperren die Beratung in den Fachausschüssen allein.",
    nicht_gezeigt=[
        "<strong>Beträge:</strong> Kosten von Maßnahmen stehen in den Dokumenten der Vorlagen, nicht in den Daten des "
        "Ratsinformationssystems; die Seite nennt keine Beträge und keine Haushaltsdaten.",
        "<strong>Keine Verortung auf Hausnummern:</strong> Örtliche Vorgänge stehen nach Stadtbezirk; Straßen und Orte "
        "zeigt die Karte. Titel stehen wie im Ratsinformationssystem, bei Vorlagen aus der Einwohnerschaft (etwa "
        "Eingaben nach § 24 GO NRW) ohne Hausnummer.",
        "<strong>Straßen, Brücken und Bahnen:</strong> Sie stehen auf der Seite „Verkehr und Mobilität“; die Beratung "
        "in den Fachausschüssen allein ordnet solche Vorlagen hier nicht zu.",
        "<strong>Energie und Klimaschutz:</strong> Vorlagen etwa zur Wärmeplanung, zu Fernwärme oder Photovoltaik "
        "stehen ohne Wort zum Bauen im Titel auf der Seite „Umwelt, Grün und Klima“; die Beratung in den "
        "Fachausschüssen allein ordnet sie hier nicht zu.",
        "<strong>Personalien und Sitzungsorganisation:</strong> Wahlen, Besetzungen, Berufungen, Bestellungen von "
        "Vertreterinnen und Vertretern, Mitgliedern und Schriftführungen, Sitzungskalender und Niederschriften ordnet "
        "die Seite keinem Strang zu, ebenso Benennungen von Straßen, Plätzen und Mitgliedern.",
        "<strong>Vorlagen vieler Ausschüsse:</strong> Beraten mehr als drei Ausschüsse eine Vorlage (etwa Pläne und "
        "Berichte für die ganze Stadt), genügt die Beratung in einem der Fachausschüsse allein nicht; die Vorlage steht "
        "dann nur mit einem passenden Wort im Titel oder als Folgevorlage hier.",
        "<strong>Nichtöffentliche Beratungen.</strong>",
        "<strong>Federführende Dienststelle:</strong> Sie steht in den Kölner Daten des Ratsinformationssystems nicht.",
        "<strong>Inhalte der Dokumente:</strong> keine Zitate und keine Auszüge.",
        "<strong>Namen von Personen.</strong>",
    ],
    stichprobe_je_strang={"bauleitplanung": 3, "wohnen": 3, "hochbau": 3, "stadtentwicklung": 3, "weitere": 2},
    stichprobe_nur_gremium=1,
    stichprobe_folge=2,
    stichprobe_ohne=4,
    kandidat=re.compile(r"\bBau|bau\b|Wohn|Stadtentwicklung|Quartier|Gebäude|Plan\b|Planung|Fläche|Siedlung|Areal",
                        re.I),
    farben=("#be123c", "#e11d48", "#fb7185"),  # Übersicht thema/: Schrift, Verlauf
    symbol='<path d="M3 11 12 4l9 7"/><path d="M5 9.5V20h14V9.5"/><path d="M10 20v-6h4v6"/>',
)
