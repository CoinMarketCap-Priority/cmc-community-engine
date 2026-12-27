"""Quality-assurance linter and 8-gram deduplicator for CMC Community posts."""

from __future__ import annotations

import re
from typing import Any

from cmc_community_engine.collisions import find_collisions

TOK_RE = re.compile(
    r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]|"
    r"[^\W\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+",
    re.U,
)
STRIP_RE = re.compile(
    r"https?://\S+|www\.\S+|\b[\w-]+\.(?:com|io|xyz|net|org|ai|app|fun|money|finance)\b(?:/\S*)?|[@#$][\w-]+",
    re.I,
)
LINK_RE = re.compile(
    r"https?://\S+|www\.\S+|\b[\w-]+\.(?:com|io|xyz|net|org|ai|app|fun|money|finance)\b(?:/\S*)?",
    re.I,
)
PROMISE_RE = re.compile(
    r"\bguarantee\w*|\bprice target\b|\b\d+x\b|\bmoon\b|\bpresale\b|\bairdrop\b|\bROI\b",
    re.I,
)


def tokenize(text: str) -> list[str]:
    lines = text.strip().splitlines()
    if lines and re.match(r"^1'm (bullish|bearish) on \$\w+", lines[0].strip()):
        lines = lines[1:]
    cleaned = STRIP_RE.sub(" ", "\n".join(lines)).lower()
    cleaned = re.sub(r"[+-]?\d[\d.,]*", " 0 ", cleaned)
    return TOK_RE.findall(cleaned)


def ngrams(text: str, n: int = 8) -> set[tuple[str, ...]]:
    toks = tokenize(text)
    return {tuple(toks[i : i + n]) for i in range(len(toks) - n + 1)}


def max_overlap(body: str, prior_bodies: list[str], n: int = 8) -> float:
    g = ngrams(body, n=n)
    if not g:
        return 0.0
    best = 0.0
    for prev in prior_bodies:
        pg = ngrams(prev, n=n)
        if not pg:
            continue
        ratio = len(g & pg) / len(g)
        if ratio > best:
            best = ratio
    return round(best, 4)


def lint_post(
    body: str,
    *,
    allow_links: bool = False,
    require_first10_hashtag: bool = True,
    require_signature: bool = True,
    strict_collisions: bool = False,
    prior_bodies: list[str] | None = None,
    max_ngram_overlap: float = 0.30,
) -> dict[str, Any]:
    text = body.strip()
    lines = text.splitlines()
    first = lines[0].strip() if lines else ""
    errors: list[str] = []
    warnings: list[str] = []

    sig = re.fullmatch(r"1'm (bullish|bearish) on \$([A-Z0-9]{1,12})(?:\s+#[A-Za-z]\w*)?", first)
    if require_signature and not sig:
        errors.append("first line must open with: 1'm bullish|bearish on $TICKER (digit 1)")

    n = len(text)
    if n < 500:
        errors.append(f"{n} chars < 500 (Creator Streak minimum)")
    if n > 2000:
        errors.append(f"{n} chars > 2000 (CMC editor max)")
    if 500 <= n < 700 or 1500 < n <= 2000:
        warnings.append(f"{n} chars outside 700-1500 target")
    if len(lines) > 50:
        errors.append("more than 50 lines (CMC editor max)")

    first_10 = re.findall(r"\S+", text)[:10]
    first_10_tags = [w for w in first_10 if re.match(r"^#[A-Za-z]\w*", w)]
    if require_first10_hashtag and not first_10_tags:
        errors.append("include a popular community #hashtag within the first 10 words")

    links = LINK_RE.findall(text)
    if links and not allow_links:
        errors.append(f"links or bare domains disallowed in streak posts: {links}")

    hashtags = re.findall(r"(?<![\w&])#([A-Za-z]\w*)", text)
    num_tags = re.findall(r"(?<![\w&])#(\d+)", text)
    if num_tags:
        errors.append(f"'#<number>' is parsed as a hashtag by CMC: {num_tags}")

    cashtags = re.findall(r"(?<![\w])\$([A-Z][A-Z0-9]{1,11})\b", text)
    if not cashtags:
        errors.append("at least one $CASHTAG is required")
    if len(set(cashtags)) > 5:
        errors.append(f">5 distinct cashtags: {sorted(set(cashtags))}")
    if len(cashtags) > 5:
        errors.append(f">5 cashtag occurrences (CMC counts repeats): {cashtags}")
    if len(set(hashtags)) > 5:
        errors.append(f">5 hashtags: {sorted(set(hashtags))}")

    collisions = find_collisions(cashtags)
    if collisions:
        detail = ", ".join("$" + k + "->" + v for k, v in collisions.items())
        msg = f"stock/RWA cashtag collision risk ({detail})"
        (errors if strict_collisions else warnings).append(msg)

    hype = PROMISE_RE.findall(text)
    if hype:
        errors.append(f"price-promise/return-claim wording disallowed: {sorted(set(hype))}")

    overlap = max_overlap(text, prior_bodies or [])
    if overlap > max_ngram_overlap:
        errors.append(f"8-gram overlap {overlap:.0%} exceeds max {max_ngram_overlap:.0%}")
    elif overlap > 0.15:
        warnings.append(f"8-gram overlap {overlap:.0%} is elevated; consider rewording")

    return {
        "ok": not errors,
        "chars": n,
        "side": sig.group(1) if sig else None,
        "ticker": sig.group(2) if sig else None,
        "first10_hashtags": first_10_tags,
        "hashtags": hashtags,
        "cashtags": cashtags,
        "collisions": collisions,
        "overlap_8gram": overlap,
        "errors": errors,
        "warnings": warnings,
    }
