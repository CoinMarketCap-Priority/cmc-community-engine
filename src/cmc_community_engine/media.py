"""Multi-image visual QA (4K/1600px+ preferred, 1200px floor) and 64-bit dHash dedup."""

from __future__ import annotations

import hashlib
import os
from typing import Any

from PIL import Image, ImageFilter, ImageStat


def dhash64(im: Image.Image) -> int:
    g = im.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    px = list(g.getdata())
    bits = 0
    for row in range(8):
        off = row * 9
        for col in range(8):
            bits = (bits << 1) | (1 if px[off + col] > px[off + col + 1] else 0)
    return bits


def hamming_distance(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def check_image(
    path: str,
    *,
    min_long: int = 1200,
    prefer_long: int = 1600,
    prior_dhashes: list[str] | None = None,
    max_hamming: int = 6,
) -> dict[str, Any]:
    res: dict[str, Any] = {"file": path, "errors": [], "warnings": []}
    try:
        im = Image.open(path)
        im.load()
    except Exception as e:
        res["ok"] = False
        res["errors"].append(f"unreadable image: {e}")
        return res

    w, h = im.size
    size_bytes = os.path.getsize(path)
    long_side, short_side = max(w, h), min(w, h)
    res.update(width=w, height=h, bytes=size_bytes, format=im.format)

    if long_side >= 3840:
        res["tier"] = "4k"
    elif long_side >= prefer_long:
        res["tier"] = "hd_preferred"
    elif long_side >= min_long:
        res["tier"] = "floor_ok"
        res["warnings"].append(f"long side {long_side}px < preferred {prefer_long}px")
    else:
        res["tier"] = "below_floor"
        res["errors"].append(f"long side {long_side}px < hard floor {min_long}px")

    if short_side < 600:
        res["errors"].append(f"short side {short_side}px < 600px")
    if size_bytes > 20 * 1024 * 1024:
        res["errors"].append("file > 20 MB (CMC upload limit)")

    ar = w / h
    res["aspect"] = round(ar, 3)
    if not 0.5 <= ar <= 2.5:
        res["errors"].append(f"aspect ratio {ar:.2f} outside 0.5..2.5")

    g = im.convert("L")
    scale = 1200 / long_side
    g = g.resize((max(1, int(w * scale)), max(1, int(h * scale))))
    sharp = ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).var[0]
    res["sharpness"] = round(sharp, 1)
    if sharp < 60:
        res["errors"].append(f"blurry/soft image (sharpness {sharp:.1f} < 60)")

    colors = len(set(im.convert("RGB").resize((256, 256)).getdata()))
    res["unique_colors_256"] = colors
    if colors < 2000:
        res["errors"].append(f"flat/synthetic card look ({colors} unique colors < 2000)")

    dh = dhash64(im)
    res["dhash"] = f"{dh:016x}"
    with open(path, "rb") as f:
        res["sha256"] = hashlib.sha256(f.read()).hexdigest()[:16]

    for prev_hex in prior_dhashes or []:
        try:
            dist = hamming_distance(dh, int(prev_hex, 16))
        except ValueError:
            continue
        if dist <= max_hamming:
            res["errors"].append(f"perceptual duplicate of prior image (dHash distance {dist} <= {max_hamming})")
            break

    res["ok"] = not res["errors"]
    return res


def check_series(
    paths: list[str],
    *,
    min_long: int = 1200,
    prefer_long: int = 1600,
    prior_dhashes: list[str] | None = None,
    max_hamming: int = 6,
) -> dict[str, Any]:
    series_errors: list[str] = []
    if not paths:
        series_errors.append("at least 1 image is required")
    if len(paths) > 4:
        series_errors.append(f"series has {len(paths)} images > 4 max")

    seen = list(prior_dhashes or [])
    items = []
    for p in paths:
        r = check_image(
            p,
            min_long=min_long,
            prefer_long=prefer_long,
            prior_dhashes=seen,
            max_hamming=max_hamming,
        )
        if r.get("dhash"):
            seen.append(r["dhash"])
        items.append(r)

    return {
        "ok": (not series_errors) and all(i["ok"] for i in items),
        "count": len(items),
        "series_errors": series_errors,
        "images": items,
    }
