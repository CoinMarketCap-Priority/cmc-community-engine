import random

from PIL import Image

from cmc_community_engine.media import check_series


def _make_rich_image(path, size=(1600, 900), seed=42):
    rng = random.Random(seed)
    w, h = size
    im = Image.new("RGB", (w, h))
    # Create high-frequency textured blocks so sharpness and unique colors pass realistic thresholds
    small = Image.new("RGB", (160, 90))
    px = [(rng.randint(0, 255), rng.randint(0, 255), rng.randint(0, 255)) for _ in range(160 * 90)]
    small.putdata(px)
    im = small.resize((w, h), Image.Resampling.NEAREST)
    im.save(path, format="JPEG", quality=92)


def test_media_series_passes_and_detects_duplicates(tmp_path):
    p1 = tmp_path / "img1.jpg"
    p2 = tmp_path / "img2.jpg"
    p3 = tmp_path / "dup1.jpg"
    _make_rich_image(p1, size=(1920, 1080), seed=1)
    _make_rich_image(p2, size=(3840, 2160), seed=99)
    _make_rich_image(p3, size=(1920, 1080), seed=1)

    ok_res = check_series([str(p1), str(p2)])
    assert ok_res["ok"] is True
    assert ok_res["images"][0]["tier"] == "hd_preferred"
    assert ok_res["images"][1]["tier"] == "4k"

    dup_res = check_series([str(p1), str(p3)])
    assert dup_res["ok"] is False
    assert any("perceptual duplicate" in e for e in dup_res["images"][1]["errors"])


def test_media_rejects_flat_and_small(tmp_path):
    flat = tmp_path / "flat.png"
    Image.new("RGB", (800, 600), color=(10, 20, 30)).save(flat)
    res = check_series([str(flat)])
    assert res["ok"] is False
    assert any("hard floor" in e for e in res["images"][0]["errors"])
