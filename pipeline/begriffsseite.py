"""Seite begriffe/: Begriffe des Ratsatlas in einfachen Worten (Entscheidung des Auftraggebers 02.11.2026), dazu das
Akkordeon „Begriffe auf dieser Seite“ für Themen- und Gebietsseiten.

Quelle ist das Glossar (pipeline/glossar.py, auch glossar.json für Karte und Ratsassistent). Die Erklärungen sind
allgemein und keine Rechtsberatung; je Begriff steht die Fundstelle. Ergebnistexte erscheinen in den Daten wörtlich wie
in der Quelle, die Erklärung daneben ist selbst formuliert. Keine Erzeugungszeitpunkte (stabile Ausgabe)."""
from html import escape

from . import glossar

PFAD = "begriffe/"
# Ortsstufen (Entscheidung 19.11.2026 (1) (C); Werte „hoch“, „mittel“, „niedrig“ in den Daten), wie in Legende, Filter,
# Tour und Dialog „Über“; je Stufe die Regeln aus pipeline/geocode.py, pipeline/plans.py und pipeline/build.py. Die
# Sprungmarken bleiben die der früheren Namen, damit vorhandene Links weiter treffen. Die Klammern bleiben; die
# Sonderfälle erklärt diese Seite (Entscheidung 19.11.2026 (3) (b)): Punkt aus der Ortsangabe der Stadt bei „Ort genau“
# (build: Punkt der Ortsangabe außerhalb von `grob` in einem Kölner Stadtteil, Methode oparl_location, hoch; außerhalb
# aller Stadtteile verworfen, Entscheidung 19.11.2026 (4) (d) und (e): dann zählt der Stadtteil laut Stadt, „Ort
# erkannt“, sonst „Ort unklar“), Widerspruch zu einer anderen Angabe und Ortsangabe ohne Kölner Stadtteil bei „Ort
# unklar“. Der Stadtbezirk aus der Bezirksvertretung gilt auch, wenn die Vorlage nur Ortsangaben der Stadt ohne Kölner
# Stadtteil hat (build._from_committee, Entscheidung 20.11.2026 (5)); daher „keinen Ort, den der Ratsatlas zuordnen
# kann“.
ORTSSTUFEN = [
    ("Ort genau",
     "Hausnummer oder Bebauungsplan im Titel. Steht im Titel eine Straße mit Hausnummer und ist das Haus im Verzeichnis "
     "„Adressen Köln“ eindeutig zu finden, liegt der Punkt auf dem Haus; das gilt nur für Vorlagen der Verwaltung sowie "
     "politische Anträge und Anfragen. Passt die Nummer eines Bebauungsplans im Titel zu genau einem Plan, gilt sein "
     "Geltungsbereich laut Bauleitplanung NRW (IT.NRW). Gibt die Ortsangabe der Stadt selbst einen Punkt in einem "
     "Kölner Stadtteil an, gilt der Ort ebenfalls als genau; auch das nur bei Vorlagen, bei denen ein Punkt auf einem "
     "Haus erlaubt ist.",
     "angabe-ort-gesichert"),
    ("Ort erkannt",
     "Name im Titel oder Stadtteil laut Stadt. Im Titel steht der Name einer Straße, eines Stadtteils oder eines "
     "Stadtbezirks, und die Regeln des Ratsatlas ordnen ihn einer Lage zu. Oder die Ortsangabe der Stadt nennt den "
     "Stadtteil oder einen Punkt in ihm. Nennt eine Vorlage selbst keinen Ort, übernimmt sie die Orte der "
     "übergeordneten Vorlage, höchstens als „Ort erkannt“.",
     "angabe-ort-erschlossen"),
    ("Ort unklar",
     "Mehrdeutig oder nur über das Gremium. Der Name im Titel passt zu mehreren Orten, etwa ein Straßenname, den es an "
     "mehreren Stellen in Köln gibt, ein allgemeiner Name wie „Markt“ oder eine Plannummer, die nicht genau zu einem "
     "Bebauungsplan passt; oder der Ort widerspricht einer anderen Angabe, etwa weil die Straße nicht im Stadtbezirk der "
     "beratenden Bezirksvertretung liegt. Oder nur das Gremium deutet auf einen Stadtbezirk: Die Vorlage nennt keinen "
     "Ort, den der Ratsatlas zuordnen kann, und wurde nur in einer Bezirksvertretung beraten. Oder die Ortsangabe der "
     "Stadt nennt einen Ort, den der Ratsatlas keinem Kölner Stadtteil zuordnen kann.",
     "angabe-ort-unsicher"),
]


def _dl(eintraege):
    """eintraege: (Begriff, Erklärung, Fundstelle oder None, Sprungmarke)"""
    zeilen = []
    for begriff, text, fundstelle, anker in eintraege:
        quelle = f' <span class="meta">Fundstelle: {escape(fundstelle)}</span>' if fundstelle else ""
        zeilen.append(f'      <dt id="{escape(anker)}">{escape(begriff)}</dt><dd>{escape(text)}{quelle}</dd>')
    return "    <dl class=\"begriffe\">\n" + "\n".join(zeilen) + "\n    </dl>"


def abschnitte():
    """(Sprungmarke, Überschrift, Einleitung, Einträge) in der Reihenfolge der Seite."""
    g = glossar.glossar()
    out = []
    for key, titel in glossar.gruppen():   # mit Freigabe „strukturdaten“ auch deren Begriffe
        eintraege = [(b["begriff"], b["erklaerung"], b["fundstelle"], b["anker"]) for b in g["begriffe"] if b["gruppe"] == key]
        if eintraege:
            out.append((key, titel, "", eintraege))
    ergebnisse = [(k, v, glossar.ERGEBNISSE_FUNDSTELLE.get(k), glossar.anker(k)) for k, v in glossar.ERGEBNISSE.items()
                  if k not in glossar.ROLLEN]
    rollen = [(k, glossar.ERGEBNISSE[k], None, glossar.anker("rolle " + k)) for k in glossar.ROLLEN]
    out.append(("ergebnisse", "Ergebnisse der Beratung",
                "Die Ergebnisse stehen in der Prozesslinie wörtlich wie im Ratsinformationssystem; die "
                "Erklärung daneben ist allgemein formuliert.", ergebnisse))
    out.append(("rollen", "Rollen in der Beratungsfolge", "Jedes Gremium der Beratungsfolge hat eine Rolle.", rollen))
    out.append(("stand", "Stand eines Vorgangs",
                "Der Stand ist vom Ratsatlas aus der Beratungsfolge abgeleitet.",
                [(k, v, None, glossar.anker("stand " + k)) for k, v in glossar.STAENDE.items()]))
    out.append(("schritte", "Schritte der Prozesslinie", "",
                [(glossar.SCHRITTE[k], v, None, glossar.anker("schritt " + k)) for k, v in glossar.SCHRITTE_TEXT.items()]))
    sicher = [("belegt", glossar.EVIDENZ["belegt"]), ("abgeleitet", glossar.EVIDENZ["abgeleitet"]),
              ("nicht öffentlich", glossar.EVIDENZ["nicht_öffentlich"]), ("unklar", glossar.EVIDENZ["unklar"]),
              ("soll", glossar.EVIDENZ["soll"])]
    out.append(("sicherheit", "Wie verlässlich eine Angabe ist", "",
                [(k, v, None, glossar.anker("angabe " + k)) for k, v in sicher]
                + [(k, v, None, a) for k, v, a in ORTSSTUFEN]))
    return out


def body(root):
    teile = abschnitte()
    sprung = " · ".join(f'<a href="#{k}">{escape(t)}</a>' for k, t, _, _ in teile)
    html = [f"""    <h1>Begriffe</h1>
    <p class="lead">Was bedeuten die Wörter im Ratsatlas? Hier stehen Vorlagenarten, Gremien, Ergebnisse und Kürzel in einfachen Worten, jeweils mit Fundstelle.</p>
    <p class="meta">Die Erklärungen sind allgemein und keine Rechtsberatung. Maßgeblich sind die Gemeindeordnung NRW, die Geschäftsordnung des Rates und die Originale im Ratsinformationssystem. Wo eine Vorlagenart in keinem Regelwerk beschrieben ist, ist die Erklärung aus den Daten erschlossen; das steht bei der Fundstelle.</p>
    <nav class="thema-sprung" aria-label="Auf dieser Seite"><span>Auf dieser Seite:</span> {sprung}</nav>"""]
    for key, titel, einleitung, eintraege in teile:
        html.append(f'    <h2 id="{key}">{escape(titel)}</h2>')
        if einleitung:
            html.append(f"    <p>{escape(einleitung)}</p>")
        html.append(_dl(eintraege))
    html.append(f'    <p class="meta">Quelle: Glossar des Ratsatlas (<a href="{root}data/export/glossar.json">glossar.json</a>). '
                f'<a href="{root}">Zur Karte</a> · <a href="{root}gebiete/">Alle Gebiete</a></p>')
    return "\n".join(html)


def akkordeon(texte, root):
    """Eingeklapptes Akkordeon „Begriffe auf dieser Seite“: Vorlagenarten, Ergebnisse und Stände, die in texte
    vorkommen (Entscheidung 02.11.2026), mit Link auf begriffe/. Ohne Treffer leer."""
    g = glossar.glossar()
    begriffe = {b["anker"]: b for b in g["begriffe"]}
    texte = {t for t in texte if t}
    eintraege, gesehen = [], set()

    def neu(anker, begriff, text, ziel):
        if anker not in gesehen and text:
            gesehen.add(anker)
            eintraege.append((begriff, text, ziel))
    for t in sorted(texte):
        if t in g["arten"]:
            b = begriffe[g["arten"][t]]
            neu(b["anker"], t, b["erklaerung"], b["anker"])
    for t in sorted(texte):
        for teil in (x.strip() for x in t.split(" - ")):
            if teil in glossar.ERGEBNISSE and teil not in glossar.ROLLEN:
                neu(glossar.anker(teil), teil, glossar.ERGEBNISSE[teil], glossar.anker(teil))
    for t in sorted(texte):
        if t in glossar.STAENDE:
            neu(glossar.anker("stand " + t), f"Stand: {t}", glossar.STAENDE[t], glossar.anker("stand " + t))
    if not eintraege:
        return ""
    zeilen = "\n".join(f'        <dt><a href="{root}{PFAD}#{escape(z)}">{escape(b)}</a></dt><dd>{escape(e)}</dd>'
                       for b, e, z in eintraege)
    return f"""    <details class="begriffe-acc">
      <summary>Begriffe auf dieser Seite</summary>
      <dl class="begriffe">
{zeilen}
      </dl>
      <p class="meta">Erklärungen allgemein; Ergebnisse stehen wörtlich wie in der Quelle. <a href="{root}{PFAD}">Alle Begriffe</a></p>
    </details>
"""


def write(site, site_url, page):
    """Schreibt begriffe/index.html; gibt den Pfad für die Sitemap zurück."""
    out = site / PFAD / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(site_url, PFAD, "Begriffe – Ratsatlas Köln",
                        "Was bedeuten Beschlussvorlage, Stellungnahme der Verwaltung, „zur Kenntnis genommen“ oder ST? "
                        "Begriffe aus dem Ratsinformationssystem der Stadt Köln in einfachen Worten, mit Fundstelle.",
                        body("../"), "../"), encoding="utf-8")
    return [PFAD]
