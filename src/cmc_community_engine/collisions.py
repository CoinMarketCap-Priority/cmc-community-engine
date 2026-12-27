"""Empirically observed CoinMarketCap stock/ETF/RWA cashtag collisions."""

from __future__ import annotations

KNOWN_STOCK_COLLISIONS: dict[str, str] = {
    "AERO": "grupo-aeromexico-s-a-b-de-c-v",
    "AI": "c3-ai-inc",
    "AIN": "albany-international-corp",
    "ARB": "altshares-merger-arbitrage-etf",
    "ATL": "atlant-cmc-id-2136",
    "BCH": "banco-de-chileamerican",
    "CAKE": "cheesecake-factory-incorporated",
    "CC": "the-chemours-company",
    "DASH": "doordash",
    "DRV": "direxion-daily-real-estate-bear-3x-etf",
    "LINK": "interlink-electronics-inc",
    "LTC": "ltc-properties-inc",
    "NEAR": "ishares-short-duration-bond-active-etf",
    "NMR": "nomura-holdings-inc",
    "NVDA": "nvidia",
    "PI": "impinj-inc",
    "PUMP": "propetro-holding-corp",
    "Q": "qnity-electronics-inc",
    "QNT": "quantinuum-inc",
    "SUI": "sun-communities-inc",
    "TRX": "trx-gold-corporation",
    "UP": "wheels-up-experience-inc",
    "VVV": "valvoline-inc",
    "W": "wayfair-inc",
    "WAL": "western-alliance-bancorporation",
}


def find_collisions(symbols: list[str] | set[str]) -> dict[str, str]:
    """Return mapping of symbol -> colliding stock/RWA slug for known collisions."""
    out: dict[str, str] = {}
    for sym in sorted({s.upper() for s in symbols}):
        if sym in KNOWN_STOCK_COLLISIONS:
            out[sym] = KNOWN_STOCK_COLLISIONS[sym]
    return out
