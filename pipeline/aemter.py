"""Ämtertabelle der Stadt Köln: Dezernate und Dienststellen aus dem Geschäfts- und Dezernatsverteilungsplan,
versioniert mit Gültigkeitsdatum (CLAUDE.md 3.2), und Zuordnung der Federführung (CLAUDE.md 5.3).

Tabelle `data/aemter/aemter_koeln.tsv`, erzeugt ohne Netz mit `tools/aemter_tabelle.py` aus dem PDF der Stadt. Je Plan
eine Gruppe von Zeilen mit demselben `gueltig_ab` (der „Stand“, den der Plan nennt); ein neuer Plan kommt als weitere
Gruppe dazu. Jede Zeile nennt ihre Fundstelle (Seite, Spalte, Eintrag), die Adresse, die Abrufzeit und die Prüfsumme
des PDFs. Übernommen sind nur Nummern und Bezeichnungen von Dezernaten und Dienststellen, keine Namen von Personen und
kein weiterer Text; die Kennung (Dezernat/Nummer) bildet tools/aemter_tabelle.py (NOTE_KENNUNG).

Zuordnung (`zuordnen`): Belegt ist ein Plan von seinem Stand bis zu seiner letzten Prüfung, dem Tag des jüngsten Abrufs
(`abgerufen`; ein erneuter Abruf mit `tools/aemter_tabelle.py` verlängert ihn, wenn die Stadt dasselbe PDF ausliefert),
höchstens bis zum Stand des nächsten Plans in der Tabelle. Eine Vorlage wird mit dem Plan verglichen, dessen Stand an
ihrem Datum der jüngste ist, und nur, wenn ihr Datum in diese Spanne fällt. Vorlagen vor dem ältesten Plan, nach der
letzten Prüfung des Plans (auch zwischen der Prüfung und dem Stand des nächsten Plans: ein dazwischen gültiger Plan ist
nicht ausgeschlossen) und ohne Datum bleiben ohne Zuordnung, der Status nennt den Grund: Zuschnitt und Bezeichnungen
ändern sich (CLAUDE.md 3.2 nennt den Stand 01.10.2026, die geladene Fassung den Stand 01.11.2026), weder belegt ein
jüngerer Plan den früheren Zuschnitt noch ein älterer den späteren.
Verglichen wird
- eine Kennung wie im Kopf der Verwaltungsvorlage („Dezernat, Dienststelle“, z. B. „VI/61“, „II/II/2“; auch „II/2“ und
  „VI/61/612“): Dezernat und Dienststelle müssen im Plan zusammenpassen, sonst „Dezernat weicht ab“. Die Form ist an
  Köpfen echter Vorlagen noch nicht gemessen; Kennungen mit drei oder mehr Teilen und einer Nummer an zweiter Stelle
  werden deshalb nur bis zur Dienststelle zugeordnet („eindeutig bis zur Dienststelle“), auch wenn der Plan eine
  Untereinheit in derselben Schreibweise führt (ob „51/1“ oder die Abteilung „511“ gemeint ist, bleibt offen). Ausnahme:
  Bei drei Teilen ist der dritte selbst eine Nummer des Plans unter dieser Dienststelle („VI/61/612“). „II/II/2“
  (Einheit des Dezernats, Beispiel aus CLAUDE.md 5.3) bleibt eindeutig;
- der Name der Organisation aus `underDirectionOf`: Nummer und Name („61 Stadtplanungsamt“, „61 - Stadtplanungsamt“),
  Nummer allein („Amt 61“), Kennung („VI/61“) oder Name allein („Stadtplanungsamt“, auch ohne Klammerzusatz wie
  „(e. E.)“ oder mit dem Kurznamen „DigIT“). Tragen mehrere Einträge des Plans denselben Namen („Verwaltung“), gilt das
  als mehrdeutig, ohne Zuordnung. Bestätigt der Name hinter einer dreiteiligen Kennung die Untereinheit in der
  Schreibweise des Plans („IX/37/1 Grundsätzliche Angelegenheiten der FF“), gilt sie als eindeutig.
Nur eindeutige Treffer zählen (ZUGEORDNET); alles andere bleibt wie zuvor und trägt nur den Status (Export
`responsibility[].aemtertabelle`, `audit_federfuehrung.tsv`). Im Export angeglichen an aemter.json (fuer_export, G12
Variante A seit dem 30.11.2026): Untereinheiten nur bis zur Dienststelle, Einträge mit „●“ ohne Dezernat, Kennung und
Ebene, kein `uebergeordnet`.

Schnittstelle für den Schritt „Dokumente“ (PDF-Köpfe, pipeline/dokumente.py, abgeschaltet bis zur Freigabe): Er legt
die erkannte Kennung je Vorlage in `paper_responsibility.kennung` ab; `export` ordnet sie über `zuordnen(kennung=…,
datum=…)` zu (`zuordnung_federfuehrung`), die Seite zeigt das Ergebnis wie bei `underDirectionOf` (site/app.js:
`federZeile`, `aemterZeile`). Wer die Kennung anders weiterreicht, ruft `zuordnen` direkt auf.
"""
import csv
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from . import config

TABELLE = config.ROOT / "data" / "aemter" / "aemter_koeln.tsv"
SPALTEN = ("gueltig_ab", "dezernat", "dienststelle", "kennung", "ebene", "uebergeordnet", "name", "kurzname",
           "eigenbetriebsaehnlich", "markierung", "fundstelle", "quelle", "abgerufen", "sha256")
# Ebenen nach der Form der Nummer im Plan (tools/aemter_tabelle.py): Dezernat (Spaltenkopf), Einheit des Dezernats
# („VI/2“), Dienststelle („61“, Bürgerämter „02-1“), Untereinheit einer Dienststelle („612“, „64/1“, „02-6/4“),
# vierstellige Nummer mit Punkt („4511“; die Legende erklärt „•“ als Punktdienststelle)
EBENEN = ("dezernat", "dezernatseinheit", "dienststelle", "untereinheit", "punktdienststelle")
TITEL = "Geschäfts- und Dezernatsverteilungsplan der Stadt Köln"
METHODE = "aemtertabelle"

EINDEUTIG = "eindeutig"
NUR_DIENSTSTELLE = "eindeutig bis zur Dienststelle"   # Kennung genauer als der Plan („VI/61/9“): zugeordnet ist „61“
MEHRDEUTIG = "mehrdeutig"
KEIN_TREFFER = "kein Treffer"
DEZERNAT_WEICHT_AB = "Dezernat weicht ab"
NAME_WEICHT_AB = "Name weicht ab"
VOR_PLAN = "vor dem ältesten Plan"
NACH_PRUEFUNG = "nach der letzten Prüfung des Plans"   # Datum nach dem jüngsten Abruf des Plans, der dann gälte
OHNE_DATUM = "ohne Datum"
OHNE_ANGABE = "ohne Angabe"
ZUGEORDNET = (EINDEUTIG, NUR_DIENSTSTELLE)
STATUS = (EINDEUTIG, NUR_DIENSTSTELLE, MEHRDEUTIG, KEIN_TREFFER, DEZERNAT_WEICHT_AB, NAME_WEICHT_AB, VOR_PLAN,
          NACH_PRUEFUNG, OHNE_DATUM, OHNE_ANGABE)

DEZERNAT_ID = re.compile(r"^(?:OB|[IVX]+)$")
_DATUM = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_STRICHE = re.compile(r"[‐‑‒–—−]")
_KLAMMER_AM_ENDE = re.compile(r"\s*\([^()]*\)\.?$")
# Name einer Organisation: Nummer der Dienststelle vorn („61 Stadtplanungsamt“, „61 - Stadtplanungsamt“, „612: …“)
_NUMMER_NAME = re.compile(r"^(?P<code>\d{2}(?:-\d)?(?:/\d{1,2})?|\d{3,4})(?:\s*[-:]\s*|\s+)(?P<rest>\S.*)$")
_NUMMER = re.compile(r"^(?:(?:Amt|Dienststelle)\s+)?(?P<code>\d{2}(?:-\d)?(?:/\d{1,2})?|\d{3,4})$")
_KENNUNG_NAME = re.compile(r"^(?P<code>(?:OB|[IVX]+)(?:\s*/\s*[0-9A-Z][0-9A-Z-]*)+)(?:(?:\s*[-:]\s*|\s+)(?P<rest>\S.*))?$")
_DEZERNAT = re.compile(r"^Dezernat\s+(?P<code>OB|[IVX]+)$")


def norm(text):
    """Vergleichsform eines Namens: Unicode NFC, Binde- und Gedankenstriche als „-“, Leerraum zusammengefasst, ohne
    Groß- und Kleinschreibung."""
    t = _STRICHE.sub("-", unicodedata.normalize("NFC", text or ""))
    return re.sub(r"\s+", " ", t).strip().casefold()


def lesen(pfad=None):
    """Zeilen der Tabelle als Dicts (Spalten SPALTEN); fehlt die Datei, eine leere Liste."""
    pfad = Path(pfad or TABELLE)
    if not pfad.exists():
        return []
    with open(pfad, encoding="utf-8", newline="") as f:
        zeilen = list(csv.DictReader(f, delimiter="\t"))
    if zeilen and tuple(zeilen[0]) != SPALTEN:
        raise ValueError(f"{pfad}: Spalten {tuple(zeilen[0])} statt {SPALTEN}")
    return zeilen


def label(eintrag):
    """Anzeige eines Eintrags: „61 Stadtplanungsamt“, „VI/2 Stabsstelle Wirtschaftsförderung“, „Dezernat VI –
    Stadtentwicklung, Wirtschaft, Planen und Bauen“ (Dezernat ohne Bereich im Plan: „Dezernat OB“)."""
    if eintrag["ebene"] == "dezernat":
        return f"Dezernat {eintrag['dezernat']}" + (f" – {eintrag['name']}" if eintrag["name"] else "")
    return f"{eintrag['dienststelle']} {eintrag['name']}".strip()


def stand_text(iso):
    """„2026-11-01“ → „01.11.2026“."""
    j, m, t = iso.split("-")
    return f"{t}.{m}.{j}"


class Plan:
    """Ein Plan (Zeilen mit demselben gueltig_ab): Einträge nach Nummer der Dienststelle (im Plan eindeutig), Dezernate
    und Namen (Vergleichsform → Einträge); `geprueft` ist der Tag des jüngsten Abrufs (UTC), bis zu dem der Plan belegt
    ist."""

    def __init__(self, stand, zeilen):
        self.stand, self.zeilen = stand, zeilen
        abrufe = {z["abgerufen"][:10] for z in zeilen}
        if not all(_DATUM.match(a) for a in abrufe):
            raise ValueError(f"Plan {stand}: Zeile ohne lesbare Abrufzeit ({sorted(abrufe)})")
        self.geprueft = max(abrufe)
        self.dezernate = {z["dezernat"]: z for z in zeilen if z["ebene"] == "dezernat"}
        self.nummern, self.namen = {}, {}
        for i, z in enumerate(zeilen):
            if z["ebene"] != "dezernat":
                if z["dienststelle"] in self.nummern:
                    raise ValueError(f"Plan {stand}: Nummer {z['dienststelle']} doppelt")
                self.nummern[z["dienststelle"]] = z
            for n in self._namen(z):
                self.namen.setdefault(n, {})[i] = z

    @staticmethod
    def _namen(z):
        """Vergleichsformen, unter denen ein Eintrag gefunden wird: Name, Name ohne Klammerzusätze am Ende („(e. E.)“,
        „(DigIT)“), Kurzname; beim Dezernat „Dezernat VI“ und sein Bereich."""
        namen = set()
        if z["name"]:
            namen.add(norm(z["name"]))
            ohne = z["name"]
            while _KLAMMER_AM_ENDE.search(ohne):
                ohne = _KLAMMER_AM_ENDE.sub("", ohne)
            if ohne:
                namen.add(norm(ohne))
        if z["kurzname"]:
            namen.add(norm(z["kurzname"]))
        if z["ebene"] == "dezernat":
            namen.add(norm(f"Dezernat {z['dezernat']}"))
        return namen

    def nach_name(self, name):
        treffer = list((self.namen.get(norm(name)) or {}).values())
        if len(treffer) == 1:
            return EINDEUTIG, treffer[0]
        return (MEHRDEUTIG if treffer else KEIN_TREFFER), None

    @staticmethod
    def _teile(kennung):
        return re.sub(r"\s+", "", kennung).upper().split("/")

    def nach_kennung(self, kennung):
        """(Status, Eintrag) für eine Kennung wie im Kopf der Vorlage (Regeln in der Modulbeschreibung)."""
        teile = self._teile(kennung)
        dez = teile[0]
        if dez not in self.dezernate or "" in teile:
            return KEIN_TREFFER, None
        if len(teile) == 1:
            return EINDEUTIG, self.dezernate[dez]

        def passt(z, status=EINDEUTIG):
            return (status, z) if z["dezernat"] == dez else (DEZERNAT_WEICHT_AB, None)

        ganz = self.nummern.get("/".join(teile))   # Einheit des Dezernats in der Schreibweise des Plans („II/2“)
        if ganz and ganz["ebene"] == "dezernatseinheit":
            return passt(ganz)
        if len(teile) == 2:
            z = self.nummern.get(teile[1])   # „VI/61“, „VI/612“
            return passt(z) if z else (KEIN_TREFFER, None)
        einheit = self.nummern.get("/".join(teile[1:]))   # „II/II/2“: Einheit des Dezernats
        if DEZERNAT_ID.match(teile[1]) and einheit and einheit["ebene"] == "dezernatseinheit":
            return passt(einheit)
        if len(teile) == 3:
            unter = self.nummern.get(teile[2])   # „VI/61/612“: der dritte Teil ist eine Nummer unter der Dienststelle
            if unter and unter["uebergeordnet"] == teile[1]:
                return passt(unter)
        # „VI/61/1“, „IV/51/1“, „I/02-6/4“: Bedeutung des Rests ungemessen, nur die Dienststelle
        ds = self.nummern.get(teile[1])
        if ds and ds["ebene"] == "dienststelle":
            return passt(ds, NUR_DIENSTSTELLE)
        return KEIN_TREFFER, None

    def _schreibweise_des_plans(self, kennung):
        """Eintrag, dessen Nummer im Plan dem Rest einer mindestens dreiteiligen Kennung gleicht („IX/37/1“ → „37/1“),
        mit demselben Dezernat; sonst None. Nur zusammen mit einem bestätigenden Namen verwendet."""
        teile = self._teile(kennung)
        z = self.nummern.get("/".join(teile[1:])) if len(teile) >= 3 else None
        return z if z and z["dezernat"] == teile[0] else None

    def nach_organisation(self, name):
        """(Status, Eintrag) für den Namen einer Organisation (Formen siehe Modulbeschreibung)."""
        s = re.sub(r"\s+", " ", _STRICHE.sub("-", unicodedata.normalize("NFC", name))).strip()
        if m := _DEZERNAT.match(s):
            return self.nach_kennung(m["code"])
        if m := _NUMMER.match(s):
            z = self.nummern.get(m["code"])
            return (EINDEUTIG, z) if z else (KEIN_TREFFER, None)
        for muster, nach in ((_KENNUNG_NAME, self.nach_kennung), (_NUMMER_NAME, self._nach_nummer)):
            if m := muster.match(s):
                status, z = nach(m["code"])
                if not m["rest"] or (z is not None and norm(m["rest"]) in self._namen(z)):
                    return status, z
                # der Name bestätigt die Untereinheit in der Schreibweise des Plans („IX/37/1 Grundsätzliche …“)
                w = self._schreibweise_des_plans(m["code"]) if muster is _KENNUNG_NAME else None
                if w is not None and norm(m["rest"]) in self._namen(w):
                    return EINDEUTIG, w
                return (status, None) if z is None else (NAME_WEICHT_AB, None)
        return self.nach_name(s)

    def _nach_nummer(self, code):
        z = self.nummern.get(code)
        return (EINDEUTIG, z) if z else (KEIN_TREFFER, None)


class Tabelle:
    """Alle Pläne der Tabelle, nach Stand sortiert."""

    def __init__(self, zeilen):
        gruppen = {}
        for z in zeilen:
            gruppen.setdefault(z["gueltig_ab"], []).append(z)
        self.plaene = [Plan(s, gruppen[s]) for s in sorted(gruppen)]

    def plan(self, datum):
        """Plan, dessen Stand am Datum der jüngste ist (Stand ≤ Datum), sonst None; ob er an diesem Datum belegt ist,
        sagt `geprueft` (zuordnen)."""
        tag = (datum or "")[:10]
        gilt = [p for p in self.plaene if p.stand <= tag]
        return gilt[-1] if gilt else None

    def zuordnen(self, name=None, kennung=None, datum=None):
        """Zuordnung einer Federführung: {status, methode („kennung“ oder „name“), stand (gueltig_ab des Plans oder
        None), geprueft (Tag der letzten Prüfung dieses Plans oder None), eintrag (Zeile der Tabelle oder None)}. Hat die
        Angabe eine Kennung, zählt sie vor dem Namen. Liegt das Datum nach der letzten Prüfung des Plans, wird nicht
        verglichen (NACH_PRUEFUNG, mit Stand und Prüfung)."""
        methode = "kennung" if kennung else "name" if name else None
        aus = {"status": OHNE_ANGABE, "methode": methode, "stand": None, "geprueft": None, "eintrag": None}
        if not methode:
            return aus
        tag = (datum or "")[:10]
        if not _DATUM.match(tag):
            return {**aus, "status": OHNE_DATUM}
        plan = self.plan(tag)
        if plan is None:
            return {**aus, "status": VOR_PLAN}
        aus = {**aus, "stand": plan.stand, "geprueft": plan.geprueft}
        if tag > plan.geprueft:
            return {**aus, "status": NACH_PRUEFUNG}
        status, z = plan.nach_kennung(kennung) if kennung else plan.nach_organisation(name)
        return {**aus, "status": status, "eintrag": z}

    def neuester(self):
        """Jüngster Plan der Tabelle (für Quellenangaben: Stand und letzte Prüfung), sonst None."""
        return self.plaene[-1] if self.plaene else None

    def dezernat(self, stand, dez):
        return next(p for p in self.plaene if p.stand == stand).dezernate[dez]


@lru_cache(maxsize=4)
def tabelle(pfad=None):
    """Tabelle aus data/aemter/aemter_koeln.tsv (einmal je Pfad gelesen)."""
    return Tabelle(lesen(pfad))


def zuordnen(name=None, kennung=None, datum=None, pfad=None):
    """Zuordnung mit der Tabelle aus dem Repository (Tabelle.zuordnen)."""
    return tabelle(pfad).zuordnen(name=name, kennung=kennung, datum=datum)


def quellenangabe(pfad=None):
    """„Stand 01.11.2026, zuletzt geprüft am 13.11.2026“ für den jüngsten Plan der Tabelle (Quellenangaben auf der
    Technikseite); ohne Tabelle None."""
    p = tabelle(pfad).neuester()
    return f"Stand {stand_text(p.stand)}, zuletzt geprüft am {stand_text(p.geprueft)}" if p else None


def namensnennung(pfad=None):
    """„Stadt Köln, Geschäfts- und Dezernatsverteilungsplan, Stand 01.11.2026“ für den jüngsten Plan der Tabelle
    (aemter.json `meta.quellenangabe`, Rechtehinweis im DCAT, publish._teil_plan); ohne Tabelle None."""
    p = tabelle(pfad).neuester()
    return f"Stadt Köln, Geschäfts- und Dezernatsverteilungsplan, Stand {stand_text(p.stand)}" if p else None


def fundstelle(eintrag):
    """„Geschäfts- und Dezernatsverteilungsplan der Stadt Köln, Stand 01.11.2026, Seite 1, Spalte Dezernat VI,
    Eintrag 12“."""
    return f"{TITEL}, Stand {stand_text(eintrag['gueltig_ab'])}, {eintrag['fundstelle']}"


def fuer_export(ergebnis, pfad=None):
    """Angaben einer Zuordnung für den Export (`responsibility[].aemtertabelle`, `audit_federfuehrung.tsv`), angeglichen
    an aemter.json (Entscheidung 21.11.2026 (3) (G12), Variante A laut Entscheidung 30.11.2026 (2)): bei einem Treffer
    Kennung, Dezernat (mit Bereich), Dienststelle, Name, Ebene, Fundstelle und Adresse des Plans; sonst nur Status,
    Methode und – falls ein Plan in Frage kam – sein Stand und der Tag seiner letzten Prüfung.
    - Treffer auf eine Untereinheit (aemter.json führt keine): zugeordnet ist ihre Dienststelle, Status
      NUR_DIENSTSTELLE wie bei einer Kennung, die genauer ist als der Plan (dienststelle_der_untereinheit).
    - Treffer auf einen Eintrag mit „●“ (OHNE_ZUORDNUNG): nur die Felder von `ohne_zuordnung` in aemter.json
      (FELDER_OHNE_ZUORDNUNG: Nummer, Name, `label`, Markierung, Fundstelle), ohne Dezernat, Kennung und Ebene.
    - `uebergeordnet` entfällt immer (auch bei vierstelligen Nummern mit „•“; aus den ersten beiden Ziffern abgeleitet).
    Bis zum 30.11.2026 standen Untereinheiten, Dezernat und Ebene der Einträge mit „●“ und `uebergeordnet` im Export.
    Tabelle.zuordnen bleibt unverändert (Treffer im Plan); erst hier wird angeglichen."""
    aus = {"status": ergebnis["status"], "methode": ergebnis["methode"]}
    if ergebnis["stand"]:
        aus["stand"] = ergebnis["stand"]
        aus["geprueft"] = ergebnis["geprueft"]
    z = ergebnis["eintrag"]
    if ergebnis["status"] not in ZUGEORDNET or z is None:
        return aus
    t = tabelle(pfad)
    if z["ebene"] == "untereinheit":
        z = dienststelle_der_untereinheit(z, pfad)
        aus["status"] = NUR_DIENSTSTELLE
    if z["markierung"] == OHNE_ZUORDNUNG:
        aus.update({"nummer": z["dienststelle"], "name": z["name"], "label": label(z), "markierung": z["markierung"],
                    "fundstelle": fundstelle(z)})
        return aus
    dez = t.dezernat(z["gueltig_ab"], z["dezernat"])
    aus.update({"kennung": z["kennung"], "dezernat": z["dezernat"], "dezernat_name": dez["name"],
                "dienststelle": z["dienststelle"], "name": z["name"], "ebene": z["ebene"], "label": label(z),
                "dezernat_label": label(dez), "fundstelle": fundstelle(z), "quelle": z["quelle"]})
    return aus


def dienststelle_der_untereinheit(z, pfad=None):
    """Dienststelle (Zeile der Tabelle) einer Untereinheit: ihre übergeordnete Nummer im selben Plan, die Ebene
    „dienststelle“ haben muss (Stand 01.11.2026: bei allen 222 Untereinheiten so); sonst Abbruch statt stiller Fehler."""
    plan = next(p for p in tabelle(pfad).plaene if p.stand == z["gueltig_ab"])
    ds = plan.nummern.get(z["uebergeordnet"])
    if ds is None or ds["ebene"] != "dienststelle":
        raise ValueError(f"Plan {plan.stand}: Untereinheit {z['dienststelle']} ohne Dienststelle "
                         f"({z['uebergeordnet']!r})")
    return ds


def zuordnung_federfuehrung(r, datum, pfad=None):
    """Zuordnung einer Zeile der Federführung (kind „federfuehrend“) aus dem Export: Kennung aus dem Kopf der Vorlage
    (Spalte `kennung`, Schritt „Dokumente“), sonst der Name der Organisation aus `underDirectionOf` (`name`)."""
    return zuordnen(name=r.get("name"), kennung=r.get("kennung"), datum=datum, pfad=pfad)


# --- Aufbau der Verwaltung für „Wer entscheidet“ (Entscheidung 21.11.2026 (2) (F8), Pull Request 4a) ----------------

DATEI_AUFBAU = "aemter.json"
# Einträge unter einem Dezernat in aemter.json: Einheiten des Dezernats („VI/2“; dem Dezernat unmittelbar zugeordnet, in
# der Spalte des Dezernats wie die Dienststellen, keine Untereinheit einer Dienststelle), Dienststellen („61“) und
# Punktdienststellen mit „•“ (die Legende erklärt „•“ als Punktdienststelle). Nicht aufgenommen sind die Untereinheiten
# der Dienststellen („612“, „64/1“; nicht vollständig von Hand auf Namen von Personen geprüft) und die übergeordnete
# Dienststelle vierstelliger Nummern, die nur aus den ersten beiden Ziffern abgeleitet ist (`uebergeordnet`).
EBENEN_AUFBAU = ("dezernatseinheit", "dienststelle", "punktdienststelle")
# Einträge mit „●“ (Museen, Jobcenter, Puppenspiele): Die Legende erklärt „●“ nicht, die übergeordnete Dienststelle ist
# abgeleitet (TECHNIK.md, „Federführung und Ämtertabelle“, Offen); in aemter.json eine eigene Gruppe ohne Zuordnung, also
# ohne Dezernat, Kennung und Ebene
OHNE_ZUORDNUNG = "●"
# Felder in aemter.json, sonst keine (keine Namen von Personen, keine Zahlen von Vorlagen); check.aemter_aufbau meldet
# jedes andere Feld
FELDER_DEZERNAT = ("dezernat", "kennung", "name", "label", "fundstelle", "einheiten")
FELDER_EINHEIT = ("nummer", "kennung", "name", "kurzname", "label", "ebene", "eigenbetriebsaehnlich", "fundstelle")
FELDER_OHNE_ZUORDNUNG = ("nummer", "name", "label", "markierung", "fundstelle")
# „Nummern“, nicht „Kennungen“: Übernommen sind die Nummern des Plans („61“); das Feld `kennung` bildet
# tools/aemter_tabelle.py aus Dezernat und Nummer, der Plan führt diese Schreibweise nicht (Entscheidung 21.11.2026 (3)
# (G5); Nachprüfung: vorher nannte LIZENZ_AUFBAU die Kennungen übernommen, im Widerspruch zu NOTE_KENNUNG)
LIZENZ_AUFBAU = ("im Plan keine Lizenz angegeben; übernommen sind nur Nummern und Bezeichnungen (Tatsachenangaben), "
                 "keine Textauszüge; Klärung mit der Stadt offen")
NOTE_KENNUNG = ("Das Feld „kennung“ bildet das Projekt aus Dezernat und Nummer (Dezernat/Nummer, etwa „VI/61“; beim "
                "Dezernat das Dezernat allein); es ist keine Schreibweise des Plans.")


def _einheit(z):
    e = {"nummer": z["dienststelle"], "kennung": z["kennung"], "name": z["name"]}
    if z["kurzname"]:
        e["kurzname"] = z["kurzname"]
    e.update({"label": label(z), "ebene": z["ebene"]})
    if z["eigenbetriebsaehnlich"]:
        e["eigenbetriebsaehnlich"] = True
    e["fundstelle"] = z["fundstelle"]
    return e


def aufbau(pfad=None):
    """Inhalt von aemter.json aus dem jüngsten Plan der Tabelle (Tabelle.neuester): `dezernate` in der Reihenfolge der
    Tabelle, je mit `einheiten` der Ebenen EBENEN_AUFBAU ohne „●“, und `ohne_zuordnung` mit den Einträgen mit „●“; `meta`
    mit Quelle (Titel, Adresse, Stand, letzte Prüfung, Prüfsumme), Quellenangabe und Lizenz. `fundstelle` je Eintrag
    ist die Stelle im Plan wie in der Tabelle (Seite, Spalte, Eintrag), Titel und Stand stehen einmal in `meta`. Ohne
    Plan None."""
    plan = tabelle(pfad).neuester()
    if plan is None:
        return None
    dezernate, ohne = {}, []
    for z in plan.zeilen:
        if z["ebene"] == "dezernat":
            dezernate[z["dezernat"]] = {"dezernat": z["dezernat"], "kennung": z["kennung"], "name": z["name"],
                                        "label": label(z), "fundstelle": z["fundstelle"], "einheiten": []}
    for z in plan.zeilen:
        if z["markierung"] == OHNE_ZUORDNUNG:
            ohne.append({"nummer": z["dienststelle"], "name": z["name"], "label": label(z),
                         "markierung": z["markierung"], "fundstelle": z["fundstelle"]})
        elif z["ebene"] in EBENEN_AUFBAU:
            dezernate[z["dezernat"]]["einheiten"].append(_einheit(z))
        elif z["ebene"] not in ("dezernat", "untereinheit"):
            raise ValueError(f"Plan {plan.stand}: unbekannte Ebene {z['ebene']!r}")
    erste = plan.zeilen[0]
    return {"meta": {"quelle": {"titel": TITEL, "url": erste["quelle"], "stand": plan.stand,
                                "geprueft": plan.geprueft, "sha256": erste["sha256"]},
                     "quellenangabe": namensnennung(pfad),
                     "lizenz": LIZENZ_AUFBAU,
                     "note": "Dezernate mit ihren Einheiten, Dienststellen und Punktdienststellen („•“) aus dem Plan, ohne "
                             "die Untereinheiten der Dienststellen; Einträge mit „●“ ohne Zuordnung (im Plan nicht "
                             "erklärt). Nur Nummern und Bezeichnungen, keine Namen von Personen, keine Zahlen von "
                             "Vorlagen. " + NOTE_KENNUNG},
            "dezernate": list(dezernate.values()), "ohne_zuordnung": ohne}


def zeile_aufbau(daten, pfad=None):
    """Zeile im Log von `export`, nur Zahlen: Dezernate, Einträge je Ebene, ohne Zuordnung („●“) und die nicht
    aufgenommenen Untereinheiten des jüngsten Plans."""
    einheiten = [e for d in daten["dezernate"] for e in d["einheiten"]]
    je = {eb: sum(e["ebene"] == eb for e in einheiten) for eb in EBENEN_AUFBAU}
    unter = sum(z["ebene"] == "untereinheit" for z in tabelle(pfad).neuester().zeilen)
    return (f"Ämter ({DATEI_AUFBAU}, Stand {daten['meta']['quelle']['stand']}): Dezernate {len(daten['dezernate'])}, "
            f"Einheiten der Dezernate {je['dezernatseinheit']}, Dienststellen {je['dienststelle']}, Punktdienststellen "
            f"{je['punktdienststelle']}, ohne Zuordnung („●“) {len(daten['ohne_zuordnung'])}, Untereinheiten nicht "
            f"aufgenommen {unter}")
