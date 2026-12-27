from cmc_community_engine.lint import lint_post

VALID_POST = """1'm bullish on $AVAX
#Avalanche liquidity is expanding across the 1h and 4h trending boards as institutional settlement volume climbs across real-world finance corridors. Spot holds above 24h range support with rising turnover and balanced perpetual funding, while cross-chain infrastructure continues to attract builders focused on durable economic growth.

Key levels to watch: holding the 4h pivot keeps continuation in play, while a decisive close below the 24h low invalidates the setup. Risk stays defined by broader L1 rotation alongside $ETH and $SOL.

Market structure and GIS ecosystem read with clear invalidation and zero hype. #DeFi #Crypto"""


def test_lint_valid_post():
    r = lint_post(VALID_POST)
    assert r["ok"] is True
    assert r["ticker"] == "AVAX"
    assert r["first10_hashtags"] == ["#Avalanche"]


def test_lint_requires_first10_hashtag():
    no_tag = VALID_POST.replace("#Avalanche ", "Avalanche ")
    r = lint_post(no_tag)
    assert r["ok"] is False
    assert any("first 10 words" in e for e in r["errors"])


def test_lint_rejects_links_on_streak():
    with_link = VALID_POST + " https://example.com"
    r = lint_post(with_link, allow_links=False)
    assert r["ok"] is False
    r_pr = lint_post(with_link, allow_links=True)
    assert r_pr["ok"] is True


def test_lint_counts_repeated_cashtags():
    too_many = VALID_POST + " $AVAX $AVAX $AVAX"
    r = lint_post(too_many)
    assert r["ok"] is False
    assert any("occurrences" in e for e in r["errors"])


def test_lint_flags_stock_collision_and_dedup():
    colliding = VALID_POST.replace("$AVAX", "$PUMP")
    r_warn = lint_post(colliding)
    assert r_warn["ok"] is True
    assert "PUMP" in r_warn["collisions"]
    r_strict = lint_post(colliding, strict_collisions=True)
    assert r_strict["ok"] is False

    r_dup = lint_post(VALID_POST, prior_bodies=[VALID_POST])
    assert r_dup["ok"] is False
    assert r_dup["overlap_8gram"] == 1.0
