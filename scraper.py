"""
scraper.py — Scrape product data from Amazon product pages.
"""

import re
import json
import time
import random
import requests
from bs4 import BeautifulSoup

USER_AGENTS = [
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
]


def _get_headers() -> dict:
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "en-IN,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Accept": (
            "text/html,application/xhtml+xml,application/xml;"
            "q=0.9,image/avif,image/webp,*/*;q=0.8"
        ),
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "DNT": "1",
    }


def resolve_url(url: str) -> str:
    """
    If the URL is a short link (amzn.to / amzn.in), follow the redirect
    and return the full Amazon URL. Otherwise return as-is.
    """
    from urllib.parse import urlparse
    parsed = urlparse(url)
    if parsed.netloc in ("amzn.to", "amzn.in", "www.amzn.to", "www.amzn.in"):
        try:
            resp = requests.get(url, headers=_get_headers(), timeout=15, allow_redirects=True)
            final = resp.url
            print(f"  [scraper] Short URL resolved → {final}")
            return final
        except requests.RequestException as exc:
            print(f"  [scraper] Could not resolve short URL: {exc}")
    return url


def _fetch_page(url: str, retries: int = 3) -> str | None:
    """Fetch raw HTML with retry + backoff."""
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, headers=_get_headers(), timeout=15)
            if response.status_code == 200:
                return response.text
            print(f"  [scraper] HTTP {response.status_code} on attempt {attempt}/{retries}")
        except requests.RequestException as exc:
            print(f"  [scraper] Request error on attempt {attempt}/{retries}: {exc}")
        time.sleep(2 ** attempt + random.uniform(0, 1))
    return None


def _extract_title(soup: BeautifulSoup) -> str:
    tag = soup.find("span", id="productTitle")
    if tag:
        return tag.get_text(strip=True)
    tag = soup.find("h1", id="title")
    if tag:
        return tag.get_text(strip=True)
    return "Unknown Product"


def _extract_price(soup: BeautifulSoup, html: str) -> tuple[str, str]:
    """
    Return (current_price, original_price).
    current  = price you actually pay.
    original = struck-through MRP.
    """

    def _clean(text: str) -> str:
        return re.sub(r"[^\d,.]", "", text.replace("\u200b", "").replace("\xa0", ""))

    def _fmt(val: str) -> str:
        """Format a raw numeric string with commas (Indian style)."""
        try:
            return f"{int(float(val.replace(',', ''))):,}"
        except ValueError:
            return val

    current, original = "", ""

    # ── Strategy 1: JSON blobs in <script> tags ───────────────────────────────

    # priceAmount / listPriceAmount (newer pages)
    m = re.search(r'"priceAmount"\s*:\s*([\d.]+)', html)
    if m:
        current = _fmt(m.group(1))

    m = re.search(r'"listPriceAmount"\s*:\s*([\d.]+)', html)
    if m:
        original = _fmt(m.group(1))

    # "price":"₹X,XX,XXX"  style (used in some regional pages)
    if not current:
        m = re.search(r'"price"\s*:\s*"₹?([\d,]+(?:\.\d+)?)"', html)
        if m:
            current = _clean(m.group(1))

    # ── Strategy 2: DOM selectors ─────────────────────────────────────────────

    def _first(selectors: list[str]) -> str:
        for sel in selectors:
            for el in soup.select(sel):
                t = _clean(el.get_text(strip=True))
                if t and t not in ("", "."):
                    return t
        return ""

    if not current:
        current = _first([
            "#priceblock_dealprice",
            "#priceblock_ourprice",
            "#price_inside_buybox",
            ".apexPriceToPay span.a-offscreen",
            "#corePrice_feature_div span.a-price:not(.a-text-price) span.a-offscreen",
            "#corePriceDisplay_desktop_feature_div span.a-price:not(.a-text-price) span.a-offscreen",
            "#tp_price_block_total_price_ww span.a-offscreen",
            "span.priceToPay span.a-offscreen",
        ])

    if not original:
        original = _first([
            "#priceblock_listprice",
            "#listPrice",
            ".basisPrice span.a-offscreen",
            "#corePriceDisplay_desktop_feature_div span.a-text-price span.a-offscreen",
            "#corePrice_feature_div span.a-text-price span.a-offscreen",
            "span.a-text-price span.a-offscreen",
        ])

    # ── Strategy 3: scan ALL a-text-price spans for an MRP ───────────────────
    # These are the struck-through prices; pick the first plausible one.
    if not original:
        for el in soup.select("span.a-text-price"):
            offscreen = el.select_one("span.a-offscreen")
            if offscreen:
                t = _clean(offscreen.get_text(strip=True))
                if t and t not in ("", "."):
                    original = t
                    break

    # ── Strategy 4: regex scan on raw HTML for ₹ price patterns ──────────────
    if not current:
        m = re.search(
            r'class="[^"]*a-price-whole[^"]*"[^>]*>([\d,]+)<',
            html,
        )
        if m:
            current = m.group(1).replace(",", "")

    return current, original


def _extract_discount(current: str, original: str, soup: BeautifulSoup) -> str:
    badge = soup.select_one(".savingsPercentage, #savingsPercentage")
    if badge:
        text = badge.get_text(strip=True)
        if "%" in text:
            return text.lstrip("-").strip()

    def _parse(s: str) -> float | None:
        cleaned = re.sub(r"[^\d.]", "", s.replace(",", ""))
        try:
            return float(cleaned)
        except ValueError:
            return None

    c, o = _parse(current), _parse(original)
    if c and o and o > c:
        return f"{round((o - c) / o * 100)}%"
    return ""


def _extract_rating(soup: BeautifulSoup) -> str:
    tag = soup.select_one("#acrPopover, #averageCustomerReviews .a-icon-alt")
    if tag:
        title = tag.get("title", "") or tag.get_text(strip=True)
        match = re.search(r"[\d.]+", title)
        if match:
            return match.group()
    return ""


def _extract_images(soup: BeautifulSoup, html: str) -> list[str]:
    images: list[str] = []

    # Strategy 1: hiRes JSON blob in page scripts (best quality)
    pattern = re.compile(r'"hiRes"\s*:\s*"(https://[^"]+)"')
    found = pattern.findall(html)
    if found:
        seen: set[str] = set()
        for url in found:
            if url not in seen:
                images.append(url)
                seen.add(url)
        return images

    # Strategy 2: data-a-dynamic-image attribute
    for img in soup.select("img[data-a-dynamic-image]"):
        try:
            url_map = json.loads(img.get("data-a-dynamic-image", "{}"))
            for url in url_map:
                if url not in images:
                    images.append(url)
        except (json.JSONDecodeError, AttributeError):
            pass
    if images:
        return images

    # Strategy 3: landing image tag
    main_img = soup.select_one("#landingImage, #imgBlkFront, #main-image")
    if main_img:
        src = main_img.get("data-old-hires") or main_img.get("src") or main_img.get("data-src")
        if src and not src.startswith("data:"):
            images.append(src)

    # Strategy 4: og:image meta tag
    og = soup.find("meta", property="og:image")
    if og:
        src = og.get("content", "")
        if src and src not in images:
            images.append(src)

    # Strategy 5: CDN regex scan
    if not images:
        cdn_pat = re.compile(
            r'(https://m\.media-amazon\.com/images/I/[A-Za-z0-9%._+\-]+\.(?:jpg|jpeg|png))'
        )
        seen2: set[str] = set()
        for url in cdn_pat.findall(html):
            if url not in seen2:
                images.append(url)
                seen2.add(url)

    return images


def _extract_features(soup: BeautifulSoup) -> list[str]:
    features = []
    for li in soup.select("#feature-bullets ul li span.a-list-item"):
        text = li.get_text(strip=True)
        if text and len(text) > 5:
            features.append(text)
    return features[:6]


def scrape_product(url: str) -> dict | None:
    """
    Resolve short URL if needed, then scrape the Amazon product page.
    Returns structured dict or None on failure.
    """
    url = resolve_url(url)

    html = _fetch_page(url)
    if not html:
        print("  [scraper] Failed to fetch page after all retries.")
        return None

    if "Enter the characters you see below" in html or "robot check" in html.lower():
        print("  [scraper] Amazon returned a CAPTCHA page. Scraping blocked.")
        return None

    soup = BeautifulSoup(html, "lxml")

    title = _extract_title(soup)
    current_price, original_price = _extract_price(soup, html)
    discount = _extract_discount(current_price, original_price, soup)
    rating = _extract_rating(soup)
    images = _extract_images(soup, html)
    features = _extract_features(soup)

    return {
        "title": title,
        "current_price": current_price,
        "original_price": original_price,
        "discount": discount,
        "rating": rating,
        "images": images,
        "features": features,
        "source_url": url,
    }
