"""
content_generator.py — Generate platform-specific marketing captions.
"""

from pathlib import Path

CAPTIONS_DIR = Path(__file__).parent / "output" / "captions"

# ---------------------------------------------------------------------------
# Smart feature inference
# ---------------------------------------------------------------------------

_GENERIC_FEATURES = [
    "Premium build quality and durable materials",
    "Ergonomic design for everyday comfort",
    "Energy-efficient and eco-friendly",
    "Compatible with all major platforms",
    "Backed by manufacturer warranty",
]


def _get_features(product: dict, count: int = 6) -> list[str]:
    """Return scraped features or fall back to inferred generic ones."""
    features = product.get("features") or []
    if len(features) >= count:
        return features[:count]
    # pad with generic ones
    needed = count - len(features)
    return features + _GENERIC_FEATURES[:needed]


def _price_line(product: dict) -> str:
    current = product.get("current_price", "")
    original = product.get("original_price", "")
    discount = product.get("discount", "")

    parts = []
    if current:
        parts.append(f"💸 Price: ₹{current}" if not current.startswith("₹") else f"💸 Price: {current}")
    if original:
        parts.append(
            f"~~₹{original}~~" if not original.startswith("₹") else f"~~{original}~~"
        )
    if discount:
        parts.append(f"🏷️ {discount} OFF")
    return "  ".join(parts) if parts else "Check link for latest price"


def _rating_line(product: dict) -> str:
    rating = product.get("rating", "")
    if rating:
        return f"⭐ Rating: {rating}/5"
    return ""


# ---------------------------------------------------------------------------
# Platform caption builders
# ---------------------------------------------------------------------------

def _build_telegram(product: dict, affiliate_link: str) -> str:
    title = product.get("title", "Amazing Deal")
    features = _get_features(product, 6)
    current = product.get("current_price", "")
    original = product.get("original_price", "")
    discount = product.get("discount", "")
    rating = product.get("rating", "")

    price_now = f"₹{current}" if current and not current.startswith("₹") else current
    price_mrp = f"₹{original}" if original and not original.startswith("₹") else original

    price_block = ""
    if price_now:
        price_block += f"💰 *Price: {price_now}*"
    if price_mrp:
        price_block += f"  ~~{price_mrp}~~"
    if discount:
        price_block += f"\n🏷️ *{discount} OFF* — Limited time!"
    if not price_block:
        price_block = "Check link for latest price"

    rating_block = f"\n⭐ *Rating: {rating}/5*" if rating else ""
    feature_block = "\n".join(f"  ✅ {f}" for f in features)

    return f"""🔥 *DEAL ALERT — Don't Miss This!*

🛒 *{title}*{rating_block}

{price_block}

*Why you'll love it:*
{feature_block}

🛍️ [👉 Grab This Deal Now]({affiliate_link})

⚡ Limited stock — prices can change anytime!
📌 _Affiliate link | We may earn a small commission._"""


def _build_instagram(product: dict, affiliate_link: str) -> str:
    title = product.get("title", "Amazing Deal")
    features = _get_features(product, 5)
    current = product.get("current_price", "")
    original = product.get("original_price", "")
    discount = product.get("discount", "")
    rating = product.get("rating", "")

    price_now = f"₹{current}" if current and not current.startswith("₹") else current
    price_mrp = f"₹{original}" if original and not original.startswith("₹") else original

    price_block = ""
    if price_now:
        price_block += f"💸 NOW: {price_now}"
    if price_mrp:
        price_block += f"  |  MRP: {price_mrp}"
    if discount:
        price_block += f"\n🏷️ Save {discount} TODAY!"

    rating_block = f"⭐ Rated {rating}/5 by verified buyers\n" if rating else ""
    feature_block = "\n".join(f"✨ {f}" for f in features)

    hashtags = (
        "#deal #deals #onlineshopping #amazon #amazondeals #sale #discount "
        "#shopping #offer #dealhunter #savemoney #budgetshopping "
        "#affordablelife #mustbuy #trending #todaysdeal #flashsale #buynow"
    )

    return f"""🔥 DEAL DROP ALERT 🔥

💥 {title}

{price_block}
{rating_block}
✨ What makes it great:
{feature_block}

🔗 Link in bio to grab this deal!
(Affiliate link — we may earn a commission)

{hashtags}"""


def _build_whatsapp(product: dict, affiliate_link: str) -> str:
    title = product.get("title", "Amazing Deal")
    features = _get_features(product, 5)
    current = product.get("current_price", "")
    original = product.get("original_price", "")
    discount = product.get("discount", "")
    rating = product.get("rating", "")

    price_now = f"₹{current}" if current and not current.startswith("₹") else current
    price_mrp = f"₹{original}" if original and not original.startswith("₹") else original

    price_block = ""
    if price_now:
        price_block += f"💰 Price: *{price_now}*"
    if price_mrp:
        price_block += f"  (MRP: {price_mrp})"
    if discount:
        price_block += f"\n🏷️ *{discount} OFF!*"

    rating_str = f"⭐ Rating: {rating}/5\n" if rating else ""
    feature_block = "\n".join(f"  • {f}" for f in features)

    return f"""Hey! 👋 Check out this deal 🔥

*{title}*

{price_block}
{rating_str}
Key highlights:
{feature_block}

Buy here 👇
{affiliate_link}

Hurry — limited time offer! ⏳
_(Affiliate link)_"""


def _build_youtube(product: dict, affiliate_link: str) -> str:
    title = product.get("title", "Amazing Deal")
    features = _get_features(product, 6)
    current = product.get("current_price", "")
    original = product.get("original_price", "")
    discount = product.get("discount", "")
    rating = product.get("rating", "")

    price_now = f"₹{current}" if current and not current.startswith("₹") else current
    price_mrp = f"₹{original}" if original and not original.startswith("₹") else original

    price_block = ""
    if price_now:
        price_block += f"💰 Current Price: {price_now}\n"
    if price_mrp:
        price_block += f"📦 Original MRP:  {price_mrp}\n"
    if discount:
        price_block += f"🔖 You Save:      {discount}!\n"

    rating_block = f"⭐ Customer Rating: {rating}/5\n" if rating else ""
    feature_block = "\n".join(f"✅ {f}" for f in features)

    return f"""🚨 INSANE DEAL ALERT — You Don't Want to Miss This! 🚨

📦 {title}

{price_block}{rating_block}
🌟 Why This Product Rocks:
{feature_block}

🛒 Grab it before it's gone:
👉 {affiliate_link}

⚠️ Affiliate link — this helps support the channel at no extra cost to you!
🔔 Subscribe for daily deals and money-saving finds!"""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_captions(product: dict, affiliate_link: str) -> dict[str, str]:
    """
    Generate captions for all 4 platforms, save to /output/captions/,
    and return a dict of {platform: caption_text}.
    """
    CAPTIONS_DIR.mkdir(parents=True, exist_ok=True)

    captions = {
        "telegram": _build_telegram(product, affiliate_link),
        "instagram": _build_instagram(product, affiliate_link),
        "whatsapp": _build_whatsapp(product, affiliate_link),
        "youtube": _build_youtube(product, affiliate_link),
    }

    for platform, text in captions.items():
        path = CAPTIONS_DIR / f"{platform}.txt"
        path.write_text(text, encoding="utf-8")
        print(f"  [content] Saved {platform}.txt")

    return captions

