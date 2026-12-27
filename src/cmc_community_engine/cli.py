"""Command-line interface for cmc-community-engine (cmc-engine)."""

from __future__ import annotations

import argparse
import json
import sys

from cmc_community_engine.lint import lint_post
from cmc_community_engine.media import check_series
from cmc_community_engine.metrics import fetch_post_metrics
from cmc_community_engine.queue import PostQueue
from cmc_community_engine.radar import run_radar
from cmc_community_engine.report import build_report, format_markdown, load_metrics_jsonl


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="cmc-engine", description="CoinMarketCap Community growth & QA engine")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_rad = sub.add_parser("radar", help="Fetch 1h/4h/24h trending + live community velocity")
    p_rad.add_argument("--intervals", nargs="+", default=["1h", "4h"], choices=["1h", "4h", "24h"])
    p_rad.add_argument("--top", type=int, default=20)
    p_rad.add_argument("--no-velocity", action="store_true")
    p_rad.add_argument("--include-dead", action="store_true")

    p_met = sub.add_parser("metrics", help="Fetch public post metrics & cashtag resolution")
    p_met.add_argument("post_id")
    p_met.add_argument("--symbol", default=None)

    p_lint = sub.add_parser("lint", help="Lint a post draft against CMC Creator Streak & v4 rules")
    p_lint.add_argument("body_file")
    p_lint.add_argument("--allow-links", action="store_true")
    p_lint.add_argument("--no-first10", action="store_true")
    p_lint.add_argument("--strict-collisions", action="store_true")

    p_img = sub.add_parser("image-check", help="Validate 1-4 high-res visuals + perceptual dedup")
    p_img.add_argument("images", nargs="+")
    p_img.add_argument("--min-long", type=int, default=1200)
    p_img.add_argument("--prefer-long", type=int, default=1600)

    p_q = sub.add_parser("queue", help="Manage spacing-safe forward post queue")
    p_q.add_argument("--dir", default=".cmc-queue", dest="qdir")
    qsub = p_q.add_subparsers(dest="qcmd", required=True)
    qa = qsub.add_parser("add")
    qa.add_argument("--symbol", required=True)
    qa.add_argument("--side", choices=["bullish", "bearish"], required=True)
    qa.add_argument("--body", required=True)
    qa.add_argument("--image", action="append", default=[])
    qa.add_argument("--target-gap", type=int, default=120)
    qa.add_argument("--max-per-day", type=int, default=12)
    qsub.add_parser("list")
    qsub.add_parser("next")

    p_rep = sub.add_parser("report", help="Generate rolling-median traction report from JSONL")
    p_rep.add_argument("metrics_jsonl")
    p_rep.add_argument("--json", action="store_true", dest="as_json")

    return ap


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    a = ap.parse_args(argv)

    if a.cmd == "radar":
        res = run_radar(
            intervals=tuple(a.intervals),
            top=a.top,
            include_velocity=not a.no_velocity,
            skip_dead_rooms=not a.include_dead,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if a.cmd == "metrics":
        res = fetch_post_metrics(a.post_id, expected_symbol=a.symbol)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if a.cmd == "lint":
        with open(a.body_file, encoding="utf-8") as f:
            text = f.read()
        res = lint_post(
            text,
            allow_links=a.allow_links,
            require_first10_hashtag=not a.no_first10,
            strict_collisions=a.strict_collisions,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1

    if a.cmd == "image-check":
        res = check_series(a.images, min_long=a.min_long, prefer_long=a.prefer_long)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1

    if a.cmd == "queue":
        q = PostQueue(a.qdir)
        if a.qcmd == "add":
            item = q.schedule(
                symbol=a.symbol,
                side=a.side,
                body_path=a.body,
                images=a.image,
                target_gap_minutes=a.target_gap,
                max_per_day=a.max_per_day,
            )
            print(json.dumps(item, ensure_ascii=False, indent=2))
            return 0
        if a.qcmd == "list":
            print(json.dumps(q.load_all(), ensure_ascii=False, indent=2))
            return 0
        if a.qcmd == "next":
            nxt = q.next_due()
            print(json.dumps(nxt, ensure_ascii=False, indent=2))
            return 0 if nxt else 3

    if a.cmd == "report":
        rep = build_report(load_metrics_jsonl(a.metrics_jsonl))
        if a.as_json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            print(format_markdown(rep))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
