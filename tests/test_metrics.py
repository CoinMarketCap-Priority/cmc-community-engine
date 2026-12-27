from pathlib import Path

from cmc_community_engine.metrics import parse_post_html

FIX = Path(__file__).parent / "fixtures"


def test_parse_post_ok():
    html = (FIX / "post_page_ok.html").read_text()
    m = parse_post_html(html, post_id="380773738", expected_symbol="AVAX")
    assert m["impressions"] == 5276
    assert m["likes"] == 13
    assert m["comments"] == 2
    assert m["reposts"] == 1
    assert m["primary_cashtag_resolution"] == "ok"
    assert m["engagement_rate"] > 0


def test_parse_post_stock_collision():
    html = (FIX / "post_page_collision.html").read_text()
    m = parse_post_html(html, post_id="380770263", expected_symbol="BCH")
    assert m["impressions"] == 1191
    assert m["primary_cashtag_resolution"] == "stock_rwa"
    assert m["stock_rwa_links"] == [("BCH", "banco-de-chileamerican")]
