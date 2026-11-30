"""Themenseite „Sicherheit und Ordnung“ (thema/sicherheit-und-ordnung/) nach den Entscheidungen des Auftraggebers vom
27.11.2026; freigegeben am 27.11.2026 (config.THEMENSEITEN_FREIGEGEBEN).

Ohne Gremium-Tor (Thema.fachausschuss None, Entscheidung 27.11.2026): Kein Kölner Ausschuss trägt Sicherheit oder
Ordnung im Namen, und keiner öffnet für dieses Thema ein Tor. Zuordnung nur über
- Wörter im Titel (Wortlisten unten, in der Reihenfolge der Regeln geprüft) und
- Folgevorlagen über die veröffentlichten Beziehungen superordinated und subordinated (dossier.verfahren).
Keine Beratung in einem Gremium ist ein Beleg. Verkehrssicherheit, Schulwegsicherheit und andere Sicherheit im
Straßenverkehr bleiben bei „Verkehr und Mobilität“; IT-Sicherheit, Versorgungs- und Planungssicherheit gehören nicht
hierher. Geprüft mit erfundenen Titeln (tests/test_thema_sicherheit.py), am Datenpaket vom 26.11.2026 nachgezählt und
am 27.11.2026 mit dem Prüfbogen an echten Vorlagen (tools/themen_pruefbogen.py; Ergebnis in pruefung_text, Regeln
unverändert). Farben und Symbol nach der Seite „Sicherheit“ in daimpad/ratsatlas-bonn (nur Gestaltung)."""
import re

from ..dossier import Regel, Thema
from ..topics import THEMES
from . import verkehr

# vor allen Regeln, auch vor Folgevorlagen: Personalien und Sitzungsorganisation wie bei Verkehr (verkehr.PERSONALIEN),
# dazu Mitgliederwechsel, Berufungen und personelle Besetzungen (Beiräte): Solche Titel können Namen von Personen
# enthalten; Benennungen (auch nach Personen) wie bei Verkehr
PERSONALIEN = verkehr.PERSONALIEN + r"|Mitgliederwechsel|(?<![a-zäöüß])(?:Neu|Wieder)?[Bb]erufung|personelle\s+Besetzung"
AUSSCHLUSS = re.compile(r"(?:Um)?[Bb]enennung|" + PERSONALIEN, re.I)

# Feuerwehr und Rettungsdienst; nicht Brandschutzsanierung von Gebäuden und Haltestellen (Bauarbeiten), nicht eine alte
# oder ehemalige Feuerwache (Name eines Bürgerzentrums, Gelände)
FEUERWEHR = re.compile(r"Feuerwehr|(?<!Alte )(?<!Alten )(?<!ehemalige )(?<!ehemaligen )Feuerwache|Löschzug|"
                       r"Rettungsdienst|Rettungswache|Rettungswagen|Rettungsfahrzeug|Rettungsfähigkeit|Notarzt|"
                       r"Krankentransport|Rettungsleitstelle|Integrierte Leitstelle|Rettungsweg|Ersthelfer|"
                       r"Notfall-?[Hh]eld|Brandschutz(?!sanierung|maßnahme|ertüchtigung)|Brandbekämpfung|Löschwasser|"
                       r"Feuermelder|Rauchmelder|Brandmelder", re.I)
# Katastrophen- und Bevölkerungsschutz, Kampfmittel; nicht Schutzräume als Angebot für Frauen (Soziales)
BEVOELKERUNGSSCHUTZ = re.compile(r"Katastrophenschutz|Katastrophen- und|Zivilschutz|Bevölkerungsschutz|"
                                 r"Krisenmanagement|Krisenstab|Krisenvorsorge|Krisenbewältigung|Notfallvorsorge|"
                                 r"Notfalltreffpunkt|Warnsystem|Sirene|"
                                 r"Schutzr[aä]um(?![a-z]*\s+(?:und\s+Angebote|für\s+Frauen))|"
                                 r"Stromausfall|Blackout|"
                                 r"Kampfmittel|Bombenentschärfung|Blindgänger|Evakuierung", re.I)
# Kriminal- und Gewaltprävention, Polizei und öffentliche Sicherheit; nicht Zoll- oder Bundeskriminalamt als Ortsangabe,
# nicht IT-Sicherheitskonzepte, nicht „Verkehrssicherheit und Ordnung“
KRIMINAL = re.compile(r"Kriminal(?!amt)|Polizei|Videobeobachtung|Videoüberwachung|Waffenverbot|Messerverbot|"
                      r"Gewaltverbrechen|Gewaltkriminal|Gewaltprävention|Drogenszene|Drogenhandel|Drogendepot|"
                      r"Sicherheitsgefühl|Sicherheitsdienst|(?<![\w-])Sicherheitskonzept|Sicherheitspartnerschaft|"
                      r"Ordnungspartnerschaft|Kommunale[nr]? Sicherheit|Öffentliche[nr]? Sicherheit|"
                      r"(?<![\w-])Sicherheit und Ordnung|(?<![\w-])Sicherheit, Ordnung|Angstr[aä]um|"
                      r"Sichere öffentliche Räume", re.I)
# Ordnung im öffentlichen Raum; Ordnungsbehördliche Verordnungen nicht zu Naturdenkmälern und Sonntagsöffnungen
ORDNUNG = re.compile(r"Ordnungsamt|Ordnungsdienst|\bKOD\b|Ordnungswidrigkeit|Bußgeld|Verwarngeld|Stadtordnung|"
                     r"Ordnungsbehördliche[nr]?\s+Verordnung(?![^;:]*(?:Naturdenkm|Verkaufsstellen|Sonntag))|"
                     r"Alkohol(?:konsum|mitführ)?verbot|Glasverbot|Betteln|Wildpinkeln|Vandalismus|Verwahrlosung|"
                     r"Sperrzeit|Sperrstunde|Leinenpflicht|Hundeverordnung|Böllerverbot|Feuerwerk|Öffentliche[nr]? Ordnung|"
                     r"Sauberkeit und Ordnung|Ordnung und Sauberkeit", re.I)
# Sicherheit als eigenes Wort, nicht im Straßenverkehr (Verkehr und Mobilität: auch nicht vor einem Straßennamen auf
# -ring, -gürtel, -allee, -weg oder -platz), nicht IT-, Versorgungs- oder Planungssicherheit (zusammengesetzte Wörter
# treffen nicht), nicht Sicherheit in der Informationstechnik; Gefahrenabwehr nicht als Grund für Straßenarbeiten
WEITERE = re.compile(r"(?<![\w-])Sicherheit(?!s?lücke)(?![^;:]*(?:Verkehr|Fußg|Fahrr[aä]d|Radweg|Kreisel|Kreuzung|"
                     r"Querung|Straße|Str\.|(?:ring|gürtel|allee|weg|platz)\b|Schulweg|Haltestelle|Impf|"
                     r"Informationstechnik|Cyber))|(?<!zur )Gefahrenabwehr(?![^;:]*(?:Asphalt|Fahrbahn|Straße))", re.I)

HAUPT, RAT, BV = verkehr.HAUPT, verkehr.RAT, verkehr.BV

THEMA = Thema(
    key="sicherheit",
    pfad="thema/sicherheit-und-ordnung/",
    titel=dict(THEMES)["sicherheit"],
    lead="Welche Vorlagen betreffen Feuerwehr und Rettungsdienst, Katastrophen- und Bevölkerungsschutz, "
         "Kriminalprävention und Polizei sowie Ordnung im öffentlichen Raum in Köln? Diese Seite ordnet Vorlagen aus "
         "dem Ratsinformationssystem der Stadt seit Beginn der Wahlperiode ({seit}) und zeigt, wo die Verfahren stehen "
         "und wann darüber beraten wird.",
    seo_text="Sicherheit und Ordnung in Köln: {vorlagen} aus dem Ratsinformationssystem zu Feuerwehr und "
             "Rettungsdienst, Bevölkerungsschutz, Kriminalprävention und Ordnung im öffentlichen Raum, mit den nächsten "
             "Sitzungen.",
    straenge=[
        ("feuerwehr", "Feuerwehr und Rettungsdienst",
         "Der Titel nennt Feuerwehr, Feuerwache (nicht eine alte oder ehemalige), Rettungsdienst, Rettungswache, "
         "Rettungsfahrzeuge, Notarzt, Krankentransport, Rettungsleitstelle, Rettungswege, Ersthelfer, Brandschutz "
         "(nicht Brandschutzsanierung eines Gebäudes), Feuer- und Rauchmelder oder Löschwasser"),
        ("bevoelkerungsschutz", "Katastrophen- und Bevölkerungsschutz",
         "Der Titel nennt Katastrophen-, Zivil- oder Bevölkerungsschutz, Krisenmanagement, Krisenstab, "
         "Notfallvorsorge, Warnsysteme und Sirenen, Schutzräume, Stromausfall, Kampfmittel, Bombenentschärfung oder "
         "Evakuierung, aber keines der Wörter zu Feuerwehr und Rettungsdienst"),
        ("kriminal", "Kriminalprävention, Polizei und öffentliche Sicherheit",
         "Der Titel nennt Kriminalität oder Kriminalprävention, Gewaltverbrechen und Gewaltprävention, Polizei, "
         "Drogenszene und Drogenhandel, Videobeobachtung, Waffen- oder Messerverbot, Sicherheitsgefühl, "
         "Sicherheitsdienste, Sicherheitskonzepte (nicht IT), Ordnungspartnerschaften, kommunale oder öffentliche "
         "Sicherheit, Sicherheit und Ordnung oder Angsträume, aber keines der Wörter der Stränge davor"),
        ("ordnung", "Ordnung im öffentlichen Raum",
         "Der Titel nennt Ordnungsamt, Ordnungsdienst, Ordnungswidrigkeiten, Bußgelder, die Kölner Stadtordnung, eine "
         "Ordnungsbehördliche Verordnung (nicht zu Naturdenkmälern und Sonntagsöffnungen), Alkohol- oder "
         "Glasverbote, Böllerverbote und Feuerwerk, Betteln, Wildpinkeln, Vandalismus, Verwahrlosung, Sperrzeiten, "
         "Leinenpflicht, öffentliche Ordnung oder Sauberkeit und Ordnung, aber keines der Wörter der Stränge davor"),
        ("weitere", "Weitere Vorlagen zu Sicherheit und Ordnung",
         "Der Titel nennt Sicherheit als eigenes Wort (nicht vor Wörtern zu Verkehr, Fußgängern, Fahrrädern, "
         "Radwegen, Kreuzungen, Haltestellen, Straßen, Plätzen oder Schulwegen, nicht in der Informationstechnik und "
         "nicht zusammengesetzt wie Verkehrssicherheit oder IT-Sicherheit) oder Gefahrenabwehr (nicht für "
         "Straßenarbeiten), aber keines der Wörter der anderen Stränge; nach Stadtbezirk"),
    ],
    regeln=[
        Regel("feuerwehr", titel=FEUERWEHR),
        Regel("bevoelkerungsschutz", titel=BEVOELKERUNGSSCHUTZ),
        Regel("kriminal", titel=KRIMINAL),
        Regel("ordnung", titel=ORDNUNG),
        Regel("weitere", titel=WEITERE),
    ],
    ausschluss=AUSSCHLUSS,
    fachausschuss=None,
    nach_bezirk=frozenset({"weitere"}),
    einklappen_ab=15,
    leer_ausblenden=frozenset({"feuerwehr", "bevoelkerungsschutz", "kriminal", "ordnung", "weitere"}),
    punkt_straenge=("feuerwehr", "bevoelkerungsschutz", "kriminal", "ordnung", "weitere"),
    punkt_gremien=(RAT, HAUPT),
    punkt_text="im Rat oder im Hauptausschuss",
    bahnen=[("bv", "Bezirks­vertretungen"), ("fach", "Ausschüsse und andere Gremien"),
            ("rat", "Haupt­ausschuss und Rat")],
    bahn_regeln=(("bv", BV), ("rat", RAT), ("rat", HAUPT)),
    sitzungs_gremien=(HAUPT, RAT, BV),
    sitzungen_text="Die nächste Sitzung des Hauptausschusses, des Rates und jeder Bezirksvertretung laut "
                   "Sitzungskalender der Stadt.",
    karten_links=(),
    hinweis="Zuordnung zu den Strängen abgeleitet: feste Regeln aus Wörtern im Titel und Folgevorlagen, je Vorlage mit "
            "Grund; keine Zitate",
    bild_titel="Zeitleiste: Sicherheit und Ordnung in Bezirksvertretungen, Ausschüssen, Hauptausschuss und Rat",
    feed_text="zu Sicherheit und Ordnung",
    pruefung_text="Eine Stichprobe von 20 Vorlagen wurde am 27.11.2026 geprüft (Vorschlag einer KI, im Gespräch von "
                  "Hand bestätigt: 15 passend, 1 ohne angezeigten Titel nicht beurteilbar; in der Gegenprobe fehlte "
                  "keine von 4); die Regeln blieben unverändert.",
    pruefung_datum="2026-11-27",
    methode="Feste Regeln in dieser Reihenfolge: Ausschluss (Personalien wie Wahlen, Bestellungen und Berufungen von "
            "Personen, Sitzungsorganisation, Benennungen), Zeitraum, Folgevorlagen, Wörter im Titel je Strang. Die "
            "Beratung in einem Gremium ist kein Beleg: Das Thema hat keinen Fachausschuss.",
    nicht_gezeigt=[
        "<strong>Einsätze und Lagen:</strong> Einsatzzahlen von Feuerwehr, Rettungsdienst, Ordnungsdienst und Polizei "
        "stehen in Berichten und Dokumenten, nicht in den Daten des Ratsinformationssystems.",
        "<strong>Keine Verortung auf Hausnummern:</strong> Örtliche Vorgänge stehen nach Stadtbezirk; Straßen und Orte "
        "zeigt die Karte. Titel stehen wie im Ratsinformationssystem, bei Vorlagen aus der Einwohnerschaft (etwa "
        "Eingaben nach § 24 GO NRW) ohne Hausnummer.",
        "<strong>Sicherheit im Straßenverkehr:</strong> Verkehrssicherheit, Schulwege und Tempo stehen auf der Seite "
        "„Verkehr und Mobilität“.",
        "<strong>Personalien und Sitzungsorganisation:</strong> Wahlen, Besetzungen, Berufungen, Bestellungen von "
        "Vertreterinnen und Vertretern, Mitgliedern und Schriftführungen, Sitzungskalender und Niederschriften ordnet "
        "die Seite keinem Strang zu, ebenso Benennungen.",
        "<strong>Vorlagen ohne passendes Wort im Titel:</strong> Ohne Fachausschuss ordnet die Seite nur über "
        "Wörter im Titel und Folgevorlagen zu; Vorlagen zum Thema mit anderem Titel fehlen.",
        "<strong>Nichtöffentliche Beratungen.</strong>",
        "<strong>Federführende Dienststelle:</strong> Sie steht in den Kölner Daten des Ratsinformationssystems nicht.",
        "<strong>Inhalte der Dokumente:</strong> keine Zitate und keine Auszüge.",
        "<strong>Namen von Personen.</strong>",
    ],
    stichprobe_je_strang={"feuerwehr": 3, "bevoelkerungsschutz": 3, "kriminal": 3, "ordnung": 3, "weitere": 2},
    stichprobe_nur_gremium=0,
    stichprobe_folge=2,
    stichprobe_ohne=4,
    kandidat=re.compile(r"Sicherheit|(?<![\w-])Ordnung|Feuer|Rettung|Notfall|Gefahr|Krise|Gewalt|Drogen|Polizei|"
                        r"Kriminal|Kontrolle", re.I),
    farben=("#991b1b", "#dc2626", "#f97316"),  # Übersicht thema/: Schrift, Verlauf
    symbol='<path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6l7-3z"/><path d="M9 12l2 2 4-4"/>',
)
