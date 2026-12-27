# cmc-community-engine

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

**Open-source CoinMarketCap Community intelligence, QA, scheduling, and traction-analytics engine.**

Built to solve real operational bottlenecks on CoinMarketCap Community:
1. **Live Community Velocity vs. Price Heat** — Combines 1h/4h/24h trending boards with live topic post velocity so creators skip dead or zero-post tokenized-stock rooms.
2. **Stock/RWA Cashtag Collision Guard** — Flags 25 empirically observed tickers (e.g., `$PUMP`, `$AERO`, `$QNT`, `$LINK`, `$NEAR`, `$ARB`, `$BCH`, `$CAKE`) that CoinMarketCap's composer can auto-link to equities/ETFs instead of the crypto asset.
3. **Creator Streak & v4 Copy Linter** — Enforces 500–2000 char bounds, first-10-words popular `#hashtag`, `<=5` cashtags (counting repeats), zero bare-domain auto-links on streak posts, and `<=30%` 8-gram deduplication.
4. **4K / Multi-Image Visual QA** — Validates 1–4 image series (`>=1600px` / 4K preferred, `>=1200px` floor), edge-variance sharpness, synthetic flat-card rejection, and 64-bit perceptual dHash deduplication.
5. **Spacing-Safe Forward Queue & Public Traction Telemetry** — Enforces `>=60–120 min` spacing and `10–12 posts/day` caps, then tracks public impressions, likes, comments, reposts, and exact cashtag resolution (`currencies` vs `rwas`) with zero login required.

## Architecture

```mermaid
flowchart LR
    A[Public CMC 1h/4h/24h Trending<br/>+ Optional CMC_PRO_API_KEY Quotes] --> B[cmc-engine radar]
    C[Live Topic Velocity<br/>topic-detail/latest/query] --> B
    B --> D[Collision & Active-Room Filter]
    D --> E[Draft + 1-4 Visuals]
    E --> F[cmc-engine lint<br/>8-gram dedup + Streak QA]
    E --> G[cmc-engine image-check<br/>4K/HD + dHash dedup]
    F --> H[cmc-engine queue<br/>60-120m spacing / daily cap]
    G --> H
    H -.->|Clean Boundary| I[Private Authenticated Publisher<br/>Kept outside OSS repo]
    I -.-> J[Public CMC Post URL]
    J --> K[cmc-engine metrics<br/>Impressions + Cashtag Audit]
    K --> L[cmc-engine report<br/>Rolling-Median Feedback Loop]
    L --> B
```

> **Clean Security Separation:** This repository contains **only** the zero-secret public data, QA, queueing, and analytics engine. Authenticated browser publishing and account sessions are strictly kept out of this codebase.

## Quickstart

```bash
pip install -e ".[dev]"

# 1. Discover hot AND active 1h/4h coin communities (no API key needed; optional CMC_PRO_API_KEY env var)
cmc-engine radar --intervals 1h 4h --top 20

# 2. Lint a post draft against Creator Streak + first-10-word hashtag + collision rules
cmc-engine lint draft.txt

# 3. Validate a 1-4 image 4K/HD series with perceptual dHash deduplication
cmc-engine image-check img1.jpg img2.jpg

# 4. Queue a post with 120-minute target spacing and 12/day cap
cmc-engine queue --dir .cmc-queue add --symbol AVAX --side bullish --body draft.txt --image img1.jpg

# 5. Measure public post impressions & cashtag resolution (no login required)
cmc-engine metrics 380773738 --symbol ARIA

# 6. Generate a rolling-median traction report
cmc-engine report metrics.jsonl
```

## Benchmarks & Empirical Findings

See [docs/BENCHMARKS.md](docs/BENCHMARKS.md) for anonymized aggregate telemetry across **123 published CoinMarketCap Community posts** (**230,979 total impressions**), including the discovery that **29.3% (36/123)** of primary cashtags silently resolved to equities/ETFs before automated collision checks were added.

## JSON Schemas

Machine-readable schemas live under `schemas/`:
- `schemas/snapshot.schema.json`
- `schemas/post.schema.json`
- `schemas/metrics.schema.json`

## Development & CI

```bash
ruff check src tests
pytest
```

A ready-to-enable GitHub Actions workflow (`docs/ci.yml.example`) runs `ruff check` and offline `pytest` across Python 3.11 and 3.12 on every push and pull request.
