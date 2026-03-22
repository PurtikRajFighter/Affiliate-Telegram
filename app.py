"""
app.py — Flask web UI for the Affiliate Telegram Bot.

Usage:
    python app.py
Then open http://localhost:8080 in your browser.
"""

import json
from pathlib import Path
from flask import Flask, render_template, request, Response, send_from_directory
from dotenv import load_dotenv

load_dotenv()

from scraper import scrape_product
from image_downloader import download_images
from content_generator import generate_captions
from telegram_poster import post_to_telegram

app = Flask(__name__)
OUTPUT_DIR = Path(__file__).parent / "output"


def _event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/image/<filename>")
def serve_image(filename):
    return send_from_directory(OUTPUT_DIR / "images", filename)


@app.route("/run")
def run():
    # The URL the user pastes IS the affiliate link — use it as-is
    affiliate_link = request.args.get("url", "").strip()
    skip_tg = request.args.get("skip_tg", "false").lower() == "true"

    def stream():
        if not affiliate_link:
            yield _event("error_msg", {"msg": "Please enter a product URL."})
            return

        # ── Step 1: Scrape ────────────────────────────────────────────────────
        yield _event("step", {"id": "s1", "state": "active"})
        product = scrape_product(affiliate_link)

        if not product:
            product = {
                "title": "Unknown Product",
                "current_price": "",
                "original_price": "",
                "discount": "",
                "rating": "",
                "images": [],
                "features": [],
                "source_url": affiliate_link,
            }
            yield _event("step", {"id": "s1", "state": "error"})
        else:
            yield _event("step", {"id": "s1", "state": "done"})

        # ── Step 2: Download images ───────────────────────────────────────────
        yield _event("step", {"id": "s2", "state": "active"})
        local_images = download_images(product.get("images", []))
        yield _event("step", {"id": "s2", "state": "done" if local_images else "error"})

        # ── Step 3: Generate captions ─────────────────────────────────────────
        yield _event("step", {"id": "s3", "state": "active"})
        captions = generate_captions(product, affiliate_link)
        yield _event("step", {"id": "s3", "state": "done"})

        # Save data.json
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        (OUTPUT_DIR / "data.json").write_text(
            json.dumps({
                "product": product,
                "affiliate_link": affiliate_link,
                "local_images": local_images,
            }, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        # ── Step 4: Telegram ──────────────────────────────────────────────────
        yield _event("step", {"id": "s4", "state": "active"})
        telegram_ok = False
        if skip_tg:
            yield _event("step", {"id": "s4", "state": "done"})
        else:
            telegram_ok = post_to_telegram(local_images, captions["telegram"])
            yield _event("step", {"id": "s4", "state": "done" if telegram_ok else "error"})

        # ── Send result ───────────────────────────────────────────────────────
        yield _event("result", {
            "title":          product.get("title", ""),
            "current_price":  product.get("current_price", ""),
            "original_price": product.get("original_price", ""),
            "discount":       product.get("discount", ""),
            "rating":         product.get("rating", ""),
            "affiliate_link": affiliate_link,
            "local_images":   local_images,
            "captions":       captions,
            "telegram_ok":    telegram_ok,
        })

    return Response(stream(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


if __name__ == "__main__":
    print()
    print("  🛒  Affiliate Telegram Bot")
    print("  ─────────────────────────────")
    print("  Open in browser → http://localhost:8080")
    print("  Press Ctrl+C to stop")
    print()
    app.run(debug=False, host="0.0.0.0", port=8080)

