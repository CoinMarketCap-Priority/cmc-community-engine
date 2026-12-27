import datetime as dt

import pytest

from cmc_community_engine.queue import PostQueue


def test_queue_spacing_and_daily_cap(tmp_path):
    q = PostQueue(str(tmp_path))
    t0 = dt.datetime(2026, 12, 27, 8, 0, tzinfo=dt.UTC)

    it1 = q.schedule(symbol="AVAX", side="bullish", body_path="a.txt", now=t0, target_gap_minutes=120)
    it2 = q.schedule(symbol="ETH", side="bullish", body_path="b.txt", now=t0, target_gap_minutes=120)
    assert it1["scheduled_at"] == "2026-12-27T08:00:00+00:00"
    assert it2["scheduled_at"] == "2026-12-27T10:00:00+00:00"

    with pytest.raises(ValueError, match="spacing floor"):
        q.schedule(
            symbol="SOL",
            side="bullish",
            body_path="c.txt",
            requested_at=t0 + dt.timedelta(minutes=30),
            min_gap_minutes=60,
        )

    due = q.next_due(now=t0)
    assert due is not None and due["id"] == it1["id"]
    q.mark_published(it1["id"], "https://coinmarketcap.com/community/post/1/", now=t0)
    # 30 minutes later: still blocked by 60-min spacing floor
    assert q.next_due(now=t0 + dt.timedelta(minutes=30), min_gap_minutes=60) is None
    # 120 minutes later: second item is due
    due2 = q.next_due(now=t0 + dt.timedelta(minutes=120), min_gap_minutes=60)
    assert due2 is not None and due2["id"] == it2["id"]
