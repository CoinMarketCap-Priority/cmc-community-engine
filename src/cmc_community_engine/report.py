"""Rolling-median traction scoring and reporting."""

from __future__ import annotations

import collections
import json
import statistics
from typing import Any


def load_metrics_jsonl(path: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def latest_snapshots(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    for r in rows:
        pid = str(r.get("post_id") or "")
        if not pid or r.get("impressions") is None:
            continue
        ts = r.get("measured_at_utc") or r.get("measured_at_msk") or ""
        prev = by_id.get(pid)
        prev_ts = (prev.get("measured_at_utc") or prev.get("measured_at_msk") or "") if prev else ""
        if prev is None or ts >= prev_ts:
            by_id[pid] = r
    return list(by_id.values())


def group_scores(rows: list[dict[str, Any]], field: str, global_median: float) -> list[dict[str, Any]]:
    buckets: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for r in rows:
        val = r.get(field)
        if val:
            buckets[str(val)].append(r)
    out = []
    for key, items in buckets.items():
        imps = [int(i["impressions"]) for i in items]
        med = statistics.median(imps)
        mean = statistics.mean(imps)
        hit500 = sum(1 for i in imps if i >= 500)
        out.append(
            {
                "key": key,
                "count": len(items),
                "median_impressions": round(med, 1),
                "mean_impressions": round(mean, 1),
                "hit_rate_500_pct": round(hit500 / len(items) * 100, 1),
                "relative_to_median": round(med / global_median, 2) if global_median > 0 else 0.0,
            }
        )
    out.sort(key=lambda x: (-x["median_impressions"], -x["count"]))
    return out


def build_report(rows: list[dict[str, Any]]) -> dict[str, Any]:
    latest = latest_snapshots(rows)
    if not latest:
        return {"posts": 0, "total_impressions": 0, "median_impressions": 0.0}
    imps = [int(r["impressions"]) for r in latest]
    med = statistics.median(imps)
    top_sorted = sorted(imps, reverse=True)
    total = sum(imps)
    return {
        "posts": len(latest),
        "total_impressions": total,
        "median_impressions": round(med, 1),
        "mean_impressions": round(statistics.mean(imps), 1),
        "max_impressions": max(imps),
        "posts_gte_500": sum(1 for i in imps if i >= 500),
        "posts_lt_50": sum(1 for i in imps if i < 50),
        "top_10_share_pct": round(sum(top_sorted[:10]) / total * 100, 1) if total else 0.0,
        "primary_cashtag_collisions": sum(
            1 for r in latest if r.get("primary_cashtag_resolution") == "stock_rwa"
        ),
        "by_language": group_scores(latest, "language", med),
        "by_side": group_scores(latest, "side", med),
        "by_slot_type": group_scores(latest, "slot_type", med),
    }


def format_markdown(report: dict[str, Any]) -> str:
    if report.get("posts", 0) == 0:
        return "# Traction Report\n\nNo metrics recorded.\n"
    lines = [
        f"# Traction Report ({report['posts']} posts)",
        "",
        f"- **Total impressions:** {report['total_impressions']:,}",
        f"- **Median / Mean / Max:** {report['median_impressions']} / {report['mean_impressions']} / {report['max_impressions']:,}",
        f"- **>=500 impressions:** {report['posts_gte_500']} | **<50 impressions:** {report['posts_lt_50']}",
        f"- **Primary stock/RWA cashtag collisions:** {report['primary_cashtag_collisions']}",
    ]
    for title, key in [("By Language", "by_language"), ("By Side", "by_side"), ("By Slot Type", "by_slot_type")]:
        rows = report.get(key) or []
        if rows:
            lines += ["", f"## {title}", "", "| Segment | Posts | Median | Relative | >=500 Rate |", "|---|---:|---:|---:|---:|"]
            for r in rows:
                lines.append(
                    f"| {r['key']} | {r['count']} | {r['median_impressions']} | {r['relative_to_median']}x | {r['hit_rate_500_pct']}% |"
                )
    return "\n".join(lines) + "\n"
