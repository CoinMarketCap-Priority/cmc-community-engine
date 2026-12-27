"""Public CoinMarketCap Community post metrics & cashtag-resolution parser."""

from __future__ import annotations

import datetime as dt
import json
import re
import urllib.request
from typing import Any

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0 Safari/537.36"


def parse_post_html(html: str, post_id: str, expected_symbol: str | None = None) -> dict[str, Any]:
    """Extract impressions, likes, comments, reposts, and cashtag resolution from public post HTML."""
    idx = html.find(f'"gravityId":"{post_id}"')
    seg = html[idx : idx + 24000] if idx >= 0 else html

    def num(key: str) -> int | None:
        m = re.search(r'"' + key + r'"\s*:\s*"?(\d+)', seg)
        return int(m.group(1)) if m else None

    def arr(key: str) -> list[Any]:
        m = re.search(r'"' + key + r'":(\[.*?\])', seg)
        if not m:
            return []
        try:
            return json.loads(m.group(1))
        except Exception:
            return []

    impressions = num("impressionCount")
    likes = num("likeCount") or 0
    comments = num("commentCount") or 0
    reposts = num("repostCount") or 0
    currencies = [(c.get("symbol"), c.get("slug")) for c in arr("currencies") if isinstance(c, dict)]
    rwas = [(c.get("symbol"), c.get("slug")) for c in arr("rwas") if isinstance(c, dict)]
    topics = [t for t in arr("topics") if isinstance(t, str)]

    primary_resolution = "unknown"
    if expected_symbol:
        sym = expected_symbol.upper()
        cur_syms = {(c[0] or "").upper() for c in currencies}
        rwa_syms = {(c[0] or "").upper() for c in rwas}
        if sym in cur_syms:
            primary_resolution = "ok"
        elif sym in rwa_syms:
            primary_resolution = "stock_rwa"
        else:
            primary_resolution = "unlinked"

    engagement_rate = (
        round((likes + 2 * comments + 2 * reposts) / impressions, 6)
        if impressions and impressions > 0
        else 0.0
    )

    return {
        "post_id": str(post_id),
        "permalink": f"https://coinmarketcap.com/community/post/{post_id}/",
        "impressions": impressions,
        "likes": likes,
        "comments": comments,
        "reposts": reposts,
        "engagement_rate": engagement_rate,
        "currencies": currencies,
        "stock_rwa_links": rwas,
        "topics": topics,
        "primary_cashtag_resolution": primary_resolution,
        "measured_at_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
    }


def fetch_post_metrics(post_id: str, expected_symbol: str | None = None, timeout: int = 25) -> dict[str, Any]:
    url = f"https://coinmarketcap.com/community/post/{post_id}/"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        html = resp.read().decode("utf-8", "ignore")
    return parse_post_html(html, post_id=post_id, expected_symbol=expected_symbol)
