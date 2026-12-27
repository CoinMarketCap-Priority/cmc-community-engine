"""Spacing-safe forward post queue (10-12 posts/day, >=60-120 min spacing)."""

from __future__ import annotations

import datetime as dt
import glob
import json
import os
import uuid
from typing import Any


def _parse_dt(value: str) -> dt.datetime:
    t = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=dt.UTC)


class PostQueue:
    def __init__(self, queue_dir: str) -> None:
        self.queue_dir = queue_dir
        os.makedirs(self.queue_dir, exist_ok=True)

    def load_all(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for p in sorted(glob.glob(os.path.join(self.queue_dir, "*.json"))):
            with open(p, encoding="utf-8") as f:
                items.append(json.load(f))
        items.sort(key=lambda x: x.get("scheduled_at") or "")
        return items

    def _save(self, item: dict[str, Any]) -> None:
        path = os.path.join(self.queue_dir, f"{item['id']}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(item, f, ensure_ascii=False, indent=2)

    def _anchor_times(self) -> list[dt.datetime]:
        times: list[dt.datetime] = []
        for it in self.load_all():
            if it.get("status") == "published" and it.get("published_at"):
                times.append(_parse_dt(it["published_at"]))
            elif it.get("status") == "pending" and it.get("scheduled_at"):
                times.append(_parse_dt(it["scheduled_at"]))
        times.sort()
        return times

    def _count_day(self, day: dt.date) -> int:
        return sum(1 for t in self._anchor_times() if t.date() == day)

    def schedule(
        self,
        *,
        symbol: str,
        side: str,
        body_path: str,
        images: list[str] | None = None,
        slot_type: str = "streak",
        language: str = "en",
        now: dt.datetime | None = None,
        requested_at: dt.datetime | None = None,
        min_gap_minutes: int = 60,
        target_gap_minutes: int = 120,
        max_per_day: int = 12,
    ) -> dict[str, Any]:
        cur = now or dt.datetime.now(dt.UTC)
        anchors = self._anchor_times()

        if requested_at is not None:
            sched = requested_at if requested_at.tzinfo else requested_at.replace(tzinfo=dt.UTC)
            for t in anchors:
                if abs((sched - t).total_seconds()) < min_gap_minutes * 60:
                    raise ValueError(f"requested time violates {min_gap_minutes} min spacing floor")
            if self._count_day(sched.date()) >= max_per_day:
                raise ValueError(f"daily cap of {max_per_day} reached for {sched.date()}")
        else:
            sched = cur
            if anchors:
                earliest = anchors[-1] + dt.timedelta(minutes=target_gap_minutes)
                if earliest > sched:
                    sched = earliest
            while self._count_day(sched.date()) >= max_per_day:
                next_day = sched.date() + dt.timedelta(days=1)
                sched = dt.datetime.combine(next_day, dt.time(8, 0), tzinfo=sched.tzinfo)

        qid = f"{sched.strftime('%Y%m%d-%H%M')}-{symbol.upper()}-{uuid.uuid4().hex[:6]}"
        item = {
            "id": qid,
            "status": "pending",
            "symbol": symbol.upper(),
            "side": side,
            "slot_type": slot_type,
            "language": language,
            "body_path": body_path,
            "images": images or [],
            "scheduled_at": sched.isoformat(timespec="seconds"),
            "created_at": cur.isoformat(timespec="seconds"),
            "permalink": None,
            "published_at": None,
        }
        self._save(item)
        return item

    def next_due(
        self,
        *,
        now: dt.datetime | None = None,
        min_gap_minutes: int = 60,
        max_per_day: int = 12,
    ) -> dict[str, Any] | None:
        cur = now or dt.datetime.now(dt.UTC)
        items = self.load_all()
        pub_times = sorted(
            _parse_dt(it["published_at"])
            for it in items
            if it.get("status") == "published" and it.get("published_at")
        )
        if sum(1 for t in pub_times if t.date() == cur.date()) >= max_per_day:
            return None
        if pub_times and (cur - pub_times[-1]).total_seconds() < min_gap_minutes * 60:
            return None
        for it in items:
            if it.get("status") == "pending" and _parse_dt(it["scheduled_at"]) <= cur:
                return it
        return None

    def mark_published(self, qid: str, permalink: str, now: dt.datetime | None = None) -> dict[str, Any]:
        path = os.path.join(self.queue_dir, f"{qid}.json")
        with open(path, encoding="utf-8") as f:
            item = json.load(f)
        item["status"] = "published"
        item["permalink"] = permalink
        item["published_at"] = (now or dt.datetime.now(dt.UTC)).isoformat(timespec="seconds")
        self._save(item)
        return item
