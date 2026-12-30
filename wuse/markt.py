"""Kurse und Ausschüttungen für die Portfolioanalyse.

Der Cache enthält nur öffentliche Marktdaten. Auch bei einer fehlgeschlagenen
Abfrage bleibt der letzte erfolgreiche Abruf mit seinem Kursdatum erhalten.
"""

from datetime import datetime, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd


def yahoo(symbol, jetzt):
    """Liest Schlusskurs und Ausschüttungen gemeinsam aus der Tageshistorie.

    Der letzte Handelstag kann vor dem Abrufdatum liegen. Der Zeitraum der
    Dividenden endet am Stichtag und umfasst genau 365 Kalendertage.
    """
    import yfinance as yf

    ticker = yf.Ticker(symbol)
    historie = ticker.history(period="1y", auto_adjust=False, actions=True, timeout=10)
    kurse = historie["Close"].dropna()
    waehrung = ticker.history_metadata.get("currency")
    if waehrung != "EUR":
        raise ValueError(f"Kurswährung {waehrung}, EUR erwartet")
    if kurse.empty or not 0 < kurse.iloc[-1] < float("inf"):
        raise ValueError("kein gültiger Kurs")
    if kurse.index[-1].date() > jetzt.date():
        raise ValueError("Kursdatum liegt in der Zukunft")

    dd = historie.loc[historie["Dividends"] > 0, "Dividends"]
    dd = dd[dd.index.date > jetzt.date() - timedelta(days=365)]
    return dict(Symbol=symbol, Abruf=jetzt.isoformat(timespec="seconds"),
                Kursdatum=kurse.index[-1].date().isoformat(), Kurs=kurse.iloc[-1],
                Quelle="Yahoo Finance", YahooDD=dd.sum(),
                YahooDatum=dd.index[-1].date().isoformat() if len(dd) else "")


def marktdaten(verzeichnis: Path, symbole, jetzt: datetime, offline=False, neu=False):
    """Liefert eine Zeile je Symbol. Ein fehlender Kurs bleibt unbekannt.

    Die alte priceList.csv enthält nur das Abrufdatum. Sie dient als Reserve
    für die Anzeige. Handelslisten mit solchen Kursen sind entsprechend markiert.
    """
    cache = verzeichnis / "data" / "marktdaten.csv"
    daten = {}
    if cache.exists():
        for zeile in pd.read_csv(cache, keep_default_na=False).to_dict("records"):
            daten[zeile["Symbol"]] = zeile

    alt = verzeichnis / "priceList.csv"
    if alt.exists():
        for zeile in pd.read_csv(alt).itertuples():
            daten.setdefault(zeile.symbol, dict(
                Symbol=zeile.symbol, Abruf=zeile.timeStamp, Kursdatum="",
                Kurs=zeile.price, Quelle="priceList.csv", YahooDD=None, YahooDatum=""))

    geaendert = False
    ergebnis = []
    for symbol in dict.fromkeys(symbole):
        eintrag = daten.get(symbol)
        aktuell = (eintrag and eintrag["Quelle"] == "Yahoo Finance"
                   and timedelta(0) <= jetzt - datetime.fromisoformat(eintrag["Abruf"])
                   <= timedelta(minutes=30))
        fehler = ""
        if not offline and (neu or not aktuell):
            try:
                eintrag = yahoo(symbol, jetzt)
                daten[symbol] = eintrag
                geaendert = True
            except Exception as exc:
                # Ein defekter Ticker soll die übrigen Titel nicht blockieren.
                fehler = f"{type(exc).__name__} {exc}"
                print(f"  {symbol} | {fehler}")
        if eintrag is None:
            eintrag = dict(Symbol=symbol, Abruf="", Kursdatum="", Kurs=None,
                           Quelle="fehlt", YahooDD=None, YahooDatum="")
        ergebnis.append({**eintrag, "Abruffehler": fehler})

    if geaendert:
        cache.parent.mkdir(exist_ok=True)
        neu_daten = [z for z in daten.values() if z["Quelle"] == "Yahoo Finance"]
        with NamedTemporaryFile("w", dir=cache.parent, encoding="utf-8", delete=False) as tmp:
            pd.DataFrame(neu_daten).to_csv(tmp, index=False)
        Path(tmp.name).replace(cache)
    return pd.DataFrame(ergebnis)
