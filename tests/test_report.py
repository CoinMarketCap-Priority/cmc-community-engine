from pathlib import Path

from cmc_community_engine.report import build_report, format_markdown, load_metrics_jsonl

FIX = Path(__file__).parent / "fixtures"


def test_report_scores_and_markdown():
    rows = load_metrics_jsonl(str(FIX / "metrics_sample.jsonl"))
    rep = build_report(rows)
    assert rep["posts"] == 4
    assert rep["total_impressions"] == 6275
    assert rep["primary_cashtag_collisions"] == 1
    md = format_markdown(rep)
    assert "# Traction Report (4 posts)" in md
    assert "By Language" in md
