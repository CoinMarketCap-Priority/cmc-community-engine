# Anonymized CoinMarketCap Community Benchmarks

Aggregate telemetry collected from **123 published CoinMarketCap Community posts** via public post endpoints (zero authentication required, all personal identifiers removed).

## 1. Reach Distribution (Power-Law Concentration)

| Metric | Value |
|---|---:|
| Published posts audited | 123 |
| Total impressions | 230,979 |
| Median impressions per post | 96 |
| Mean impressions per post | 1,878 |
| Peak single-post impressions | 13,608 |
| Posts reaching >=500 impressions | 54 (43.9%) |
| Posts under 50 impressions | 56 (45.5%) |
| Share of impressions from top 10 posts | 40.1% |
| Share of impressions from top 25 posts | 76.7% |

**Takeaway:** Impressions on CoinMarketCap Community follow a steep power law. Posting into active rooms at the right moment matters far more than raw volume alone.

## 2. Empirical Stock/RWA Cashtag Collision Study

CoinMarketCap's post JSON separates resolved tickers into `currencies[]` (crypto assets) and `rwas[]` (equities, ETFs, and tokenized stocks). Auditing all 123 posts revealed:

| Primary Cashtag Resolution | Posts | Share |
|---|---:|---:|
| Resolved to intended crypto asset (`currencies[]`) | 86 | 69.9% |
| Mis-mapped to stock / ETF / RWA (`rwas[]`) | 36 | 29.3% |
| Unlinked | 1 | 0.8% |

An additional **39 posts** had a secondary cashtag resolved to a stock/ETF. Notable collisions observed in production:

- `$PUMP` -> `propetro-holding-corp`
- `$AERO` -> `grupo-aeromexico-s-a-b-de-c-v`
- `$QNT` -> `quantinuum-inc`
- `$LINK` -> `interlink-electronics-inc`
- `$NEAR` -> `ishares-short-duration-bond-active-etf`
- `$ARB` -> `altshares-merger-arbitrage-etf`
- `$BCH` -> `banco-de-chileamerican`
- `$CAKE` -> `cheesecake-factory-incorporated`
- `$LTC` -> `ltc-properties-inc`
- `$VVV` -> `valvoline-inc`

**Engineering fix:** `cmc-engine lint` warns or blocks on known collisions before publishing, and `cmc-engine metrics` verifies post-publish resolution directly from the public post page.

## 3. Price Heat vs. Live Community Activity

Sampling 1h and 4h `unified-trending/listing` boards against `topic-detail/latest/query` showed that **appearing on the trending board does not guarantee an active community room**:
- Most tokenized-stock listings on the 1h/4h boards had **0 posts** in their community rooms.
- Active L1/infrastructure rooms (e.g., `ETH`, `SOL`, `LINK`) showed continuous multi-post 6-hour velocity, while select mid-cap rooms generated high per-post impressions with low posting competition.

**Engineering fix:** `cmc-engine radar` scores candidates by combining 1h/4h board rank with live 6-hour post velocity and recent impression sum, automatically skipping zero-post dead rooms.
