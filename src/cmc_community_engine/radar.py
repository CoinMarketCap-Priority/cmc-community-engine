"""CoinMarketCap 1h/4h/24h heat radar with live community velocity and collision detection."""

from __future__ import annotations

import datetime as dt
import json
import os
import time
import urllib.request
from collections.abc import Callable
from typing import Any

from cmc_community_engine.collisions import KNOWN_STOCK_COLLISIONS

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0 Safari/537.36"
STABLES = {
    "USDT", "USDC", "DAI", "FDUSD", "USDE", "TUSD", "PYUSD", "USD1", "USDS", "RLUSD", "BUSD", "USDD",
}

Fetcher = Callable[[str, dict[str, Any] | None, dict[str, str] | None], dict[str, Any]]


def default_http_json(
    url: str,
    payload: dict[str, Any] | None = None,
    extra_headers: dict[str, str] | None = None,
    timeout: int = 25,
) -> dict[str, Any]:
    headers = {
        "User-Agent": UA,
        "Accept": "application/json",
        "Origin": "https://coinmarketcap.com",
        "Referer": "https://coinmarketcap.com/",
    }
    if extra_headers:
        headers.update(extra_headers)
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST" if body else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def fetch_trending(interval: str, size: int = 20, fetcher: Fetcher = default_http_json) -> list[dict[str, Any]]:
    data = fetcher(
        "https://api.coinmarketcap.com/data-api/v3/unified-trending/listing",
        {"interval": interval, "pageNum": 1, "pageSize": size},
        None,
    )
    return (data.get("data") or {}).get("list") or []


def fetch_spotlight(limit: int = 10, fetcher: Fetcher = default_http_json) -> dict[str, list[dict[str, Any]]]:
    data = fetcher(
        f"https://api.coinmarketcap.com/data-api/v3/cryptocurrency/spotlight?dataType=2&limit={limit}&rankRange=0",
        None,
        None,
    )
    d = data.get("data") or {}
    return {"gainers": d.get("gainerList") or [], "losers": d.get("loserList") or []}


def fetch_topic_velocity(
    slug: str,
    now_ms: float | None = None,
    fetcher: Fetcher = default_http_json,
) -> dict[str, Any]:
    data = fetcher(
        "https://api.coinmarketcap.com/gravity/v3/gravity/topic-detail/latest/query",
        {"topic": slug},
        None,
    )
    posts = ((data.get("data") or {}).get("tweetDTOList")) or []
    now = now_ms if now_ms is not None else time.time() * 1000.0
    times = [int(p["postTime"]) for p in posts if p.get("postTime")]
    imps = [int(p.get("impressionCount") or 0) for p in posts]
    posts_6h = sum(1 for t in times if (now - t) <= 6 * 3_600_000)
    span_h = round((max(times) - min(times)) / 3_600_000, 1) if len(times) > 1 else None
    return {
        "sample_posts": len(posts),
        "posts_6h": posts_6h,
        "impressions_sum": sum(imps),
        "impressions_max": max(imps) if imps else 0,
        "span_hours": span_h,
        "is_active": len(posts) > 0 and (posts_6h > 0 or sum(imps) >= 5000),
    }


def fetch_pro_quotes(
    cmc_ids: list[int],
    api_key: str | None = None,
    fetcher: Fetcher = default_http_json,
) -> dict[str, dict[str, Any]]:
    key = api_key or os.environ.get("CMC_PRO_API_KEY", "").strip()
    if not key or not cmc_ids:
        return {}
    ids_qs = ",".join(str(i) for i in cmc_ids)
    data = fetcher(
        f"https://pro-api.coinmarketcap.com/v2/cryptocurrency/quotes/latest?id={ids_qs}",
        None,
        {"X-CMC_PRO_API_KEY": key},
    )
    return data.get("data") or {}


def score_candidate(token: dict[str, Any]) -> float:
    """Rank hot + active communities while penalizing dead rooms."""
    boards = token.get("boards") or {}
    board_score = sum(max(0, 25 - rank) for rank in boards.values())
    if len(boards) >= 2:
        board_score += 15.0
    vel = token.get("community") or {}
    if not vel.get("sample_posts"):
        return round(board_score * 0.1, 2)
    vel_score = vel.get("posts_6h", 0) * 6.0 + min(vel.get("impressions_sum", 0) / 2500.0, 40.0)
    return round(board_score + vel_score, 2)


def run_radar(
    intervals: tuple[str, ...] = ("1h", "4h"),
    top: int = 20,
    include_velocity: bool = True,
    skip_dead_rooms: bool = True,
    pro_api_key: str | None = None,
    fetcher: Fetcher = default_http_json,
    delay: float = 0.0,
) -> dict[str, Any]:
    tokens: dict[int, dict[str, Any]] = {}
    for iv in intervals:
        for idx, item in enumerate(fetch_trending(iv, size=top, fetcher=fetcher), 1):
            cid = item.get("cryptoId")
            if item.get("type") != "listing" or not cid or not item.get("slug"):
                continue
            sym = (item.get("tokenSymbol") or "").upper()
            if sym in STABLES:
                continue
            t = tokens.setdefault(
                int(cid),
                {
                    "cmc_id": int(cid),
                    "symbol": sym,
                    "name": item.get("tokenName"),
                    "slug": item["slug"],
                    "boards": {},
                    "price_usd": item.get("priceUsd"),
                    "pct_1h": item.get("pricePercentageChange1h"),
                    "pct_24h": item.get("pricePercentageChange24h"),
                    "volume_24h": item.get("volume24h"),
                    "market_cap": item.get("marketCap"),
                    "topic_url": f"https://coinmarketcap.com/community/topics/{item['slug']}/latest/",
                    "cashtag_collision": KNOWN_STOCK_COLLISIONS.get(sym),
                },
            )
            t["boards"][iv] = idx

    if pro_api_key or os.environ.get("CMC_PRO_API_KEY"):
        quotes = fetch_pro_quotes(list(tokens.keys()), api_key=pro_api_key, fetcher=fetcher)
        for cid, t in tokens.items():
            q = quotes.get(str(cid))
            if q and q.get("quote", {}).get("USD"):
                u = q["quote"]["USD"]
                t["cmc_rank"] = q.get("cmc_rank")
                t["price_usd"] = u.get("price", t["price_usd"])
                t["pct_1h"] = u.get("percent_change_1h", t["pct_1h"])
                t["pct_24h"] = u.get("percent_change_24h", t["pct_24h"])
                t["volume_24h"] = u.get("volume_24h", t["volume_24h"])
                t["market_cap"] = u.get("market_cap", t["market_cap"])

    results = []
    skipped_dead = 0
    for t in tokens.values():
        if include_velocity:
            t["community"] = fetch_topic_velocity(t["slug"], fetcher=fetcher)
            if delay > 0:
                time.sleep(delay)
            if skip_dead_rooms and not t["community"]["is_active"]:
                skipped_dead += 1
                continue
        t["heat_score"] = score_candidate(t)
        results.append(t)

    results.sort(key=lambda x: (-x["heat_score"], min(x["boards"].values())))
    return {
        "generated_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "intervals": list(intervals),
        "candidates": len(results),
        "skipped_dead_rooms": skipped_dead,
        "tokens": results,
    }
