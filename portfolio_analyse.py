"""WUSE-Portfolioanalyse. Aufruf im Projektverzeichnis

    .venv/bin/python portfolio_analyse.py
    .venv/bin/python portfolio_analyse.py --offline

Die drei Rechenschritte liefern DataFrames. Im Notebook lassen sich z.B.
einzelne Buchungen mit journal.query("WKN == '646450'") untersuchen.
Alle Beträge in der Rechnung sind EUR, sofern die Spalte nichts anderes sagt.
"""

import argparse
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pandas as pd

from wuse.bericht import ausgeben
from wuse.helperFunctions import fct_markdownTable2dataFrame
from wuse.markt import marktdaten

ORDNER = Path(__file__).resolve().parent
STARTZIEL = 300
WACHSTUM = 0.06
MIN_NK = 50
SPERRMONATE = 3

# Strategiepapier, Aktien Typendefinition. Die Faktoren beziehen sich auf
# den Positionswert. Der Kaufanteil bezieht sich auf die tatsächliche Lücke.
REGELN = pd.DataFrame([
    # Typ, NK relativ, VK relativ, NK-Limit, Kaufanteil, Ziel nach VK, Soll in %
    ("A", -0.16, 0.50, 3, 1.0, 1.10, 50),
    ("B", -0.12, 0.25, 2, 1.0, 1.00, 35),
    ("C", -0.10, 0.20, 1, 0.5, 1.00, 15),
    ("D", None,  0.25, 0, 0.0, 0.00,  0),
], columns=["Typ", "NK_rel", "VK_rel", "Limit", "Kaufanteil", "Restfaktor", "Soll"]).set_index("Typ")

# alt/261004_matrixCalc.ipynb. Die Mittelwerte der Branchenintervalle
# werden auf insgesamt 100 % normiert, die Regionen summieren sich schon auf 100 %.
REGIONEN = pd.Series(dict(EUGB=30, USOA=25, CINA=10, JPKT=10, ROHL=10, SOIN=10, SOFL=5))
BRANCHEN = pd.Series(dict(INMB=17.5, RENG=15, BKON=12.5, FINZ=12.5,
                          GUPH=12.5, TECH=12.5, LUXS=7.5, ISTR=7.5))
SOLL_POSITIONEN = 100  # Zielanteile in 260916_PortfolioDiversifikation.md


def ganzzahl(text, faktor):
    """Wandelt Dezimaltext ohne Rundung in Cent oder Millionstel Anteile um."""
    wert = Decimal(text) * faktor
    if not wert.is_finite() or wert != int(wert):
        raise ValueError(f"{text!r} hat zu viele Nachkommastellen")
    return int(wert)


def einlesen(ordner, stichtag):
    """Prüft die manuell gepflegten Tabellen vor dem ersten Kursabruf."""
    titel = fct_markdownTable2dataFrame(ordner / "pfioParam.md")
    journal = fct_markdownTable2dataFrame(ordner / "pfioTransactionInput.md")
    if titel.empty or journal.empty:
        raise ValueError("Leere Stammdaten oder leeres Journal")
    if titel.WKN.duplicated().any() or not titel.WKN.str.fullmatch("[A-Z0-9]{6}").all():
        raise ValueError("WKN in pfioParam.md fehlt, ist doppelt oder ungültig")
    if not titel.Typ.isin([*REGELN.index, "ETF"]).all():
        raise ValueError("Unbekannter Titeltyp in pfioParam.md")
    if (titel[["Name", "Kurz", "Symbol"]] == "").any().any():
        raise ValueError("Name, Kurz und Symbol müssen ausgefüllt sein")
    aktien = titel[titel.Typ != "ETF"]
    if not (aktien.Region.isin(REGIONEN.index) & aktien.Branche.isin(BRANCHEN.index)).all():
        raise ValueError("Unbekannte Branche oder Region in pfioParam.md")

    # Typ bezeichnet in den beiden Eingabedateien unterschiedliche Dinge.
    journal = journal.rename(columns={"Typ": "Buchung", "N": "Menge"})
    journal["Nr"] = range(1, len(journal) + 1)
    journal["Datum"] = pd.to_datetime(journal.Datum, format="%y%m%d")
    if not journal.Datum.is_monotonic_increasing or journal.Datum.max() > stichtag:
        raise ValueError("Buchungsdatum außerhalb der Reihenfolge oder in der Zukunft")
    journal = journal.merge(titel[["WKN", "Kurz", "Name", "Typ"]], on="WKN", how="left")
    for b in journal.itertuples():
        if b.Buchung not in ("EK", "VK", "DD", "GB"):
            raise ValueError(f"Buchung {b.Nr} – unbekannte Art {b.Buchung}")
        if pd.isna(b.Typ) and (b.WKN or b.Buchung != "GB"):
            raise ValueError(f"Buchung {b.Nr} – unbekannte WKN {b.WKN!r}")
        if b.Buchung != "GB" and (not b.Menge or float(b.Menge) <= 0):
            raise ValueError(f"Buchung {b.Nr} – ungültige Stückzahl")
        if b.Buchung in ("EK", "VK") and (b.WRG != "EUR" or not float(b.Kurs) > 0):
            raise ValueError(f"Buchung {b.Nr} – EUR-Kurs erwartet")
    journal["Cent"] = journal.Pos.map(lambda x: ganzzahl(x, 100))
    journal["Mio"] = journal.Menge.map(lambda x: ganzzahl(x or "0", 1_000_000))
    falsch = ((journal.Buchung == "EK") & (journal.Cent >= 0)
              | (journal.Buchung == "VK") & (journal.Cent <= 0))
    if falsch.any():
        raise ValueError(f"Falsches Vorzeichen bei Buchung {journal.loc[falsch, 'Nr'].iloc[0]}")
    return titel, journal


def zielwert(beginn, datum, faktor):
    """Ziel nach vollen Jahren seit dem Erstkauf und tatsächlich gebuchten Verkäufen.

    Bei einem Erstkauf am 29. Februar gilt in Nichtschaltjahren der 28. Februar.
    Der Faktor ist das Produkt der Zielanpassungen durch bisherige Verkäufe.
    """
    jahre = datum.year - beginn.year
    if datum < beginn + pd.DateOffset(years=jahre):
        jahre -= 1
    return STARTZIEL * (1 + WACHSTUM) ** jahre * faktor


def buchhaltung(titel, journal, stichtag):
    """Berechnet den Zustand unmittelbar nach jeder Buchung und zum Stichtag.

    Der Bestand und beide IVST-Summen sind kumulative Summen. Der Nachkaufzähler
    und der Beginn einer neuen Position hängen dagegen vom vorherigen Zustand ab.
    Deshalb ist der zweite Teil eine einfache Schleife in Buchungsreihenfolge.
    """
    j = journal.copy()
    vorzeichen = j.Buchung.map({"EK": 1, "VK": -1, "DD": 0, "GB": 0})
    j["Bestand"] = (j.Mio * vorzeichen).groupby(j.WKN).cumsum()
    if (j.Bestand < 0).any():
        raise ValueError(f"Negativer Bestand bei Buchung {j.loc[j.Bestand < 0, 'Nr'].iloc[0]}")
    j["N"] = j.Bestand / 1_000_000
    j["IVST"] = j.Cent.groupby(j.WKN).cumsum().where(j.WKN != "") / 100
    j["Gesamt"] = j.Cent.cumsum() / 100
    j["Abweichung"] = (j.Buchung == "DD") & (j.Mio != j.Bestand)
    j["Ziel"] = float("nan")
    j["NK"] = pd.Series(index=j.index, dtype="Int64")
    j["FreiAb"] = pd.NaT

    p = titel.copy().set_index("WKN")
    p["N"] = 0.0
    p["IVST"] = 0.0
    p["Ziel"] = float("nan")
    p["NK"] = pd.Series(index=p.index, dtype="Int64")
    p["FreiAb"] = pd.NaT
    p["Erstkauf"] = pd.NaT
    p["LetzterEK"] = pd.NaT
    for wkn, buchungen in j[j.WKN != ""].groupby("WKN", sort=False):
        typ = p.at[wkn, "Typ"]
        beginn = None
        nk = 0
        faktor = 1.0
        frei_ab = pd.NaT
        for b in buchungen.itertuples():
            if b.Buchung == "EK":
                if b.Bestand == b.Mio:
                    # Erstkauf oder Wiedereröffnung nach vollständigem Verkauf.
                    beginn = b.Datum
                    faktor = 1.0
                    nk = 0
                    p.at[wkn, "Erstkauf"] = beginn
                else:
                    nk += 1
                p.at[wkn, "LetzterEK"] = b.Datum
                frei_ab = b.Datum + pd.DateOffset(months=SPERRMONATE)
            if b.Buchung == "VK":
                nk = 0
                if typ == "A":
                    faktor *= REGELN.at[typ, "Restfaktor"]
            if b.Bestand == 0:
                beginn = None
            if beginn is not None and typ != "ETF":
                j.at[b.Index, "Ziel"] = zielwert(beginn, b.Datum, faktor)
                j.at[b.Index, "NK"] = nk
                if typ in ("A", "B", "C"):
                    j.at[b.Index, "FreiAb"] = frei_ab

        p.at[wkn, "N"] = b.N
        p.at[wkn, "IVST"] = b.IVST
        if beginn is not None and typ != "ETF":
            # Der Jahrestag kann auch nach der letzten Buchung liegen.
            p.at[wkn, "Ziel"] = zielwert(beginn, stichtag, faktor)
            p.at[wkn, "NK"] = nk
            if typ in ("A", "B", "C"):
                p.at[wkn, "FreiAb"] = frei_ab

    dd = j[j.Buchung == "DD"]
    p["DD"] = dd.groupby("WKN").Cent.sum() / 100
    p["DDdatum"] = dd.groupby("WKN").Datum.max()
    letzte = dd[dd.Datum > stichtag - pd.Timedelta(days=365)]
    p["DD365"] = letzte.groupby("WKN").Cent.sum().reindex(p.index, fill_value=0) / 100
    return p.reset_index(), j


def handel(portfolio, kurse, stichtag):
    """Berechnet Schwellen und Signal getrennt. Auch gesperrte Positionen
    behalten ihre Schwellen. Verglichen wird mit ungerundeten Beträgen.
    """
    p = portfolio.merge(kurse, how="left", on="Symbol", validate="many_to_one")
    p = p.join(REGELN, on="Typ")
    # Yahoo liefert teilweise 32-Bit-Kurse wie 3.078000068664551.
    # Die letzten Stellen sind binäre Darstellungsfehler.
    p["Kurs"] = pd.to_numeric(p.Kurs).round(6)
    p["Wert"] = (p.N * p.Kurs).where(p.N > 0, 0)
    p["NK_regel"] = p.Ziel * (1 + p.NK_rel)
    # Bei C muss die halbe Lücke 50 EUR erreichen, also die ganze Lücke 100 EUR.
    mindestgrenze = p.Ziel - MIN_NK / p.Kaufanteil.where(p.Kaufanteil > 0)
    p["NK_eff"] = p.NK_regel.clip(upper=mindestgrenze)
    p["VK_grenze"] = p.Ziel * (1 + p.VK_rel)
    p["Status"] = "Halten"
    p["Grund"] = ""
    p["Betrag"] = float("nan")
    p["Rest"] = float("nan")
    for b in p.itertuples():
        if b.N == 0:
            p.at[b.Index, "Status"] = "Geschlossen" if pd.notna(b.Erstkauf) else "Ohne Bestand"
        elif b.Typ == "ETF":
            p.at[b.Index, "Status"] = "ETF"
        elif pd.isna(b.Wert):
            p.at[b.Index, "Status"] = "Kurs fehlt"
        # Toleranz ausschließlich für Gleitkommafehler an der exakten Grenze.
        elif b.Wert >= b.VK_grenze - 1e-9:
            rest = b.Ziel * b.Restfaktor
            p.at[b.Index, "Status"] = "Verkauf"
            p.at[b.Index, "Betrag"] = b.Wert - rest
            p.at[b.Index, "Rest"] = rest
        elif b.Wert <= b.NK_regel + 1e-9:
            betrag = (b.Ziel - b.Wert) * b.Kaufanteil
            gruende = []
            if b.Wert > b.NK_eff + 1e-9:
                gruende.append(f"unter {MIN_NK} € Mindestbetrag")
            if b.NK >= b.Limit:
                gruende.append("NK-Limit erreicht, Freigabe erst nach VK")
            if stichtag < b.FreiAb:
                gruende.append(f"Zeitsperre bis {b.FreiAb:%d.%m.%Y}")
            p.at[b.Index, "Status"] = "Gesperrt" if gruende else "Nachkauf"
            p.at[b.Index, "Grund"] = " · ".join(gruende)
            p.at[b.Index, "Betrag"] = betrag
            p.at[b.Index, "Rest"] = b.Wert + betrag
    return p


def korrekturen_einlesen(pfad):
    """Liest die Verschiebungen als ganze Sollpositionen je Matrixfeld.

    Die Textdatei beginnt mit der Region. Der Index der Matrix beginnt
    mit der Branche. Die Reihenfolge wird deshalb hier einmal umgedreht.
    """
    felder = pd.MultiIndex.from_product([BRANCHEN.index, REGIONEN.index],
                                        names=["Branche", "Region"])
    korrektur = pd.Series(0, index=felder, dtype="int64")
    if not pfad.exists():
        return korrektur
    for nr, zeile in enumerate(pfad.read_text(encoding="utf-8-sig").splitlines(), 1):
        eintrag = zeile.partition("#")[0].strip().upper()
        if not eintrag:
            continue
        fund = re.fullmatch(r"([A-Z]+)\s*,\s*([A-Z]+)\s+([+-]\d+)", eintrag)
        if not fund:
            raise ValueError(f"{pfad.name}, Zeile {nr} – Format wie JPKT, RENG -1 erwartet")
        region, branche, anzahl = fund.groups()
        if (branche, region) not in felder:
            raise ValueError(f"{pfad.name}, Zeile {nr} – unbekannte Region oder Branche {eintrag}")
        korrektur.at[branche, region] += int(anzahl)
    if korrektur.sum() != 0:
        raise ValueError(f"{pfad.name} – Summe der Korrekturen ist {korrektur.sum():+d}. "
                         "Bitte die Gegenbuchung ergänzen, damit das Soll 100 % bleibt.")
    return korrektur


def diversifikation(p, korrektur=None):
    """Vergleicht alle 56 Felder nach Marktwert der gehaltenen Aktien.

    Die Lücke in EUR bezieht sich auf den heutigen Gesamtwert. Die Rangfolge
    folgt der Differenz Soll minus Ist in Prozentpunkten wie im Notebook.
    """
    aktien = p[(p.N > 0) & (p.Typ != "ETF")]
    if korrektur is None:
        korrektur = korrekturen_einlesen(ORDNER / "diversifikation.txt")
    felder = korrektur.index
    m = pd.DataFrame(index=felder)
    m["Basis"] = [BRANCHEN[b] / BRANCHEN.sum() * REGIONEN[r] for b, r in felder]
    m["Korrektur"] = korrektur
    # Das Raster ist fest. Ein zusätzlicher Kauf ändert nur den Ist-Anteil.
    m["Soll"] = m.Basis + m.Korrektur * 100 / SOLL_POSITIONEN
    for branche, region in m.index[m.Soll < 0]:
        raise ValueError(f"diversifikation.txt – {region}, {branche} ergibt ein negatives "
                         f"Soll von {m.at[(branche, region), 'Soll']:.2f} %")
    gruppen = aktien.groupby(["Branche", "Region"])
    m["Titel"] = gruppen.Kurz.agg(", ".join).reindex(felder, fill_value="")
    m["Wert"] = gruppen.Wert.sum().reindex(felder, fill_value=0)
    if aktien.Wert.isna().any() or aktien.empty:
        # Eine unvollständige Summe würde sämtliche Ist-Prozente verfälschen.
        m[["Ist", "Luecke", "Fehlbetrag"]] = float("nan")
    else:
        gesamt = aktien.Wert.sum()
        m["Ist"] = m.Wert / gesamt * 100
        m["Luecke"] = m.Soll - m.Ist
        m["Fehlbetrag"] = m.Luecke * gesamt / 100
    return m.reset_index()


def analyse(jetzt, offline=False, neu=False):
    """Gibt Titelübersicht, Transaktionen und Diversifikationsmatrix zurück."""
    stichtag = pd.Timestamp(jetzt.date())
    titel, journal = einlesen(ORDNER, stichtag)
    p, journal = buchhaltung(titel, journal, stichtag)
    korrektur = korrekturen_einlesen(ORDNER / "diversifikation.txt")
    kurse = marktdaten(ORDNER, p.loc[p.N > 0, "Symbol"], jetzt, offline, neu)
    p = handel(p, kurse, stichtag)
    return p, journal, diversifikation(p, korrektur)


def main():
    """Kommandozeile für den täglichen Lauf."""
    parser = argparse.ArgumentParser(description=__doc__)
    modus = parser.add_mutually_exclusive_group()
    modus.add_argument("--offline", action="store_true", help="nur lokale Kurse verwenden")
    modus.add_argument("--neu", action="store_true", help="alle Kurse neu abrufen")
    args = parser.parse_args()
    jetzt = datetime.now()
    try:
        p, journal, matrix = analyse(jetzt, args.offline, args.neu)
        ausgeben(ORDNER / "portfolio_analyse.html", jetzt, p, journal, matrix,
                 REGELN, MIN_NK, SPERRMONATE, STARTZIEL, WACHSTUM)
    except (ValueError, KeyError, OSError, ArithmeticError) as exc:
        parser.exit(1, f"Fehler bei der Analyse – {exc}\n")


if __name__ == "__main__":
    main()
