"""
main.py — CLI entry point that orchestrates the entire affiliate posting pipeline.

Usage:
    python main.py               → interactive mode (prompts for URL + affiliate ID)
    python main.py --demo        → runs with built-in sample product (no Amazon needed)
    python main.py --no-telegram → skip Telegram posting, just save files locally
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

# ── load .env first so all sub-modules pick up env vars ──────────────────────
from dotenv import load_dotenv
load_dotenv()

from scraper import scrape_product
from affiliate import generate_affiliate_link
from image_downloader import download_images
from content_generator import generate_captions
from telegram_poster import post_to_telegram

OUTPUT_DIR = Path(__file__).parent / "output"

# ─────────────────────────────────────────────────────────────────────────────
# Demo product — used when running:  python main.py --demo
# ─────────────────────────────────────────────────────────────────────────────
DEMO_PRODUCT = {
    "title": "The Alchemist (English) | Paulo Coelho | Bestselling Novel | Penguin Books",
    "current_price": "199",
    "original_price": "399",
    "discount": "50%",
    "rating": "4.6",
    "images": [
        "https://m.media-amazon.com/images/I/51Z0nLAfLmL._SX330_BO1,204,203,200_.jpg",
        "https://m.media-amazon.com/images/I/41-sN-mzwKL.jpg",
    ],
    "features": [
        "International bestseller — over 65 million copies sold worldwide",
        "Inspirational story of following your dreams and Personal Legend",
        "Available in English Paperback — smooth reading experience",
        "Suitable for all age groups: teens, adults, professionals",
        "Perfect gift for readers, students, and self-help enthusiasts",
    ],
    "source_url": "https://www.amazon.in/dp/0143475495",
}
DEMO_URL = "https://www.amazon.in/dp/0143475495"


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _banner():
    print()
    print("╔══════════════════════════════════════════════════════╗")
    print("║        🛒  Affiliate Telegram Bot  🤖                ║")
    print("║   Scrape → Generate → Download → Post to Telegram   ║")
    print("╚══════════════════════════════════════════════════════╝")
    print()


def _step(number: int, total: int, message: str):
    print(f"\n[{number}/{total}] {message}")


def _prompt(label: str) -> str:
    try:
        value = input(f"  ➤  {label}: ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nAborted.")
        sys.exit(0)
    return value


def _save_data(data: dict):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / "data.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  [data] Saved → output/data.json")


def _parse_args():
    parser = argparse.ArgumentParser(
        description="Affiliate Telegram Bot — scrape Amazon, generate captions, post to Telegram.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py                  # interactive mode\n"
            "  python main.py --demo           # test run with sample product\n"
            "  python main.py --no-telegram    # save files only, skip Telegram\n"
            "  python main.py --demo --no-telegram  # test with no Telegram\n"
        ),
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run with a built-in sample product (The Alchemist). No Amazon scraping needed.",
    )
    parser.add_argument(
        "--no-telegram",
        action="store_true",
        dest="no_telegram",
        help="Skip Telegram posting. Captions and images are still saved locally.",
    )
    return parser.parse_args()


# ─────────────────────────────────────────────────────────────────────────────
# Main pipeline
# ─────────────────────────────────────────────────────────────────────────────

def run():
    args = _parse_args()
    _banner()

    TOTAL_STEPS = 5
    start_time = datetime.now()
    success_flags: dict[str, bool] = {}

    # ── Demo mode ─────────────────────────────────────────────────────────────
    if args.demo:
        print("  ℹ  Running in DEMO mode — using built-in sample product.")
        print(f"     Product : {DEMO_PRODUCT['title'][:60]}...")
        print(f"     URL     : {DEMO_URL}\n")
        product = DEMO_PRODUCT.copy()
        product_url = DEMO_URL
        success_flags["scrape"] = True

    # ── Interactive mode ──────────────────────────────────────────────────────
    else:
        product_url = _prompt("Enter product URL")
        if not product_url:
            print("  ✖  No URL entered. Exiting.")
            sys.exit(1)


        # ── Step 1: Scrape ────────────────────────────────────────────────────
        _step(1, TOTAL_STEPS, "Scraping product data…")
        product = scrape_product(product_url)

        if not product:
            print("\n  ✖  Scraping failed (Amazon may have blocked the request).")
            print("  ℹ  Tip: Try again in a minute, or use a different network/VPN.")
            print("  ℹ  Continuing with blank product data so other steps still run.\n")
            product = {
                "title": "Unknown Product",
                "current_price": "",
                "original_price": "",
                "discount": "",
                "rating": "",
                "images": [],
                "features": [],
                "source_url": product_url,
            }
            success_flags["scrape"] = False
        else:
            print(f"  ✔  Title    : {product['title'][:80]}")
            print(f"  ✔  Price    : {product['current_price'] or 'N/A'}")
            print(f"  ✔  Original : {product['original_price'] or 'N/A'}")
            print(f"  ✔  Discount : {product['discount'] or 'N/A'}")
            print(f"  ✔  Rating   : {product['rating'] or 'N/A'}")
            print(f"  ✔  Images   : {len(product['images'])} URL(s) found")
            if not product["images"]:
                print("  ⚠  No images scraped — Amazon may have served a partial page.")
                print("     Images step will be skipped.")
            success_flags["scrape"] = True

    # ── Step 2: Affiliate link ────────────────────────────────────────────────
    _step(2, TOTAL_STEPS, "Using affiliate link as provided…")
    try:
        affiliate_link = generate_affiliate_link(product_url)
        print(f"  ✔  {affiliate_link}")
        success_flags["affiliate"] = True
    except Exception as exc:
        print(f"  ✖  {exc}")
        affiliate_link = product_url
        success_flags["affiliate"] = False

    # ── Step 3: Download images ───────────────────────────────────────────────
    _step(3, TOTAL_STEPS, "Downloading images…")
    image_urls = product.get("images", [])

    if not image_urls:
        print("  ⚠  No image URLs available to download.")
        print("     Skipping image download. Telegram post will be text-only.")
        local_images: list[str] = []
        success_flags["images"] = False
    else:
        local_images = download_images(image_urls)
        if local_images:
            print(f"  ✔  {len(local_images)} image(s) saved → output/images/")
            for p in local_images:
                print(f"       📷  {Path(p).name}")
        else:
            print("  ⚠  Image download failed (URLs may have expired or be blocked).")
            print("     Telegram post will be text-only.")
        success_flags["images"] = len(local_images) > 0

    # ── Step 4: Generate captions ─────────────────────────────────────────────
    _step(4, TOTAL_STEPS, "Generating captions…")
    captions = generate_captions(product, affiliate_link)
    print(f"  ✔  Captions saved:")
    print(f"       📄  output/captions/telegram.txt")
    print(f"       📄  output/captions/instagram.txt")
    print(f"       📄  output/captions/whatsapp.txt")
    print(f"       📄  output/captions/youtube.txt")
    success_flags["captions"] = True

    # ── Save data.json ────────────────────────────────────────────────────────
    _save_data({
        "scraped_at": start_time.isoformat(),
        "product": product,
        "affiliate_link": affiliate_link,
        "local_images": local_images,
    })

    # ── Step 5: Post to Telegram ──────────────────────────────────────────────
    _step(5, TOTAL_STEPS, "Posting to Telegram…")
    if args.no_telegram:
        print("  ℹ  --no-telegram flag set. Skipping Telegram post.")
        success_flags["telegram"] = True
    else:
        telegram_ok = post_to_telegram(local_images, captions["telegram"])
        success_flags["telegram"] = telegram_ok

    # ── Summary ───────────────────────────────────────────────────────────────
    elapsed = (datetime.now() - start_time).seconds
    print()
    print("─" * 56)

    all_ok = all(success_flags.values())
    if all_ok:
        print(f"  Done ✅  All steps completed in {elapsed}s.")
    else:
        failed = [k for k, v in success_flags.items() if not v]
        print(f"  Done ⚠️   Completed with issues in: {', '.join(failed)}")

    print(f"\n  📁 All files saved in:")
    print(f"       {(OUTPUT_DIR / 'data.json').resolve()}")
    print(f"       {(OUTPUT_DIR / 'images').resolve()}/")
    print(f"       {(OUTPUT_DIR / 'captions').resolve()}/")
    print("─" * 56)
    print()


if __name__ == "__main__":
    run()

