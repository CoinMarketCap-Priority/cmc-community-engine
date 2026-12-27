import json
from pathlib import Path

from cmc_community_engine.radar import run_radar

FIX = Path(__file__).parent / "fixtures"


def test_radar_filters_dead_rooms_and_flags_collisions():
    trending = json.loads((FIX / "unified_trending_1h.json").read_text())
    active = json.loads((FIX / "topic_latest.json").read_text())

    def mock_fetch(url, payload, headers):
        if "unified-trending" in url:
            return trending
        if "topic-detail" in url:
            if payload["topic"] == "nvidia-tokenized-stock-ondo":
                return {"data": {"tweetDTOList": []}}
            return active
        raise AssertionError(f"unexpected url: {url}")

    snap = run_radar(intervals=("1h",), top=10, fetcher=mock_fetch)
    syms = [t["symbol"] for t in snap["tokens"]]
    assert "ETH" in syms
    assert "AERO" in syms
    assert "NVDAON" not in syms
    assert "USDT" not in syms
    assert snap["skipped_dead_rooms"] == 1
    aero = next(t for t in snap["tokens"] if t["symbol"] == "AERO")
    assert aero["cashtag_collision"] == "grupo-aeromexico-s-a-b-de-c-v"
