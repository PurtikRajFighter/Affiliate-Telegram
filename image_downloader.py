"""
image_downloader.py — Download product images and save them to /output/images/.
"""

import os
import re
import shutil
import time
import random
import requests
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent / "output" / "images"


def _sanitise_filename(url: str, index: int) -> str:
    """Derive a clean filename from the image URL + index."""
    # Strip query string first, then look for extension in the path
    path_part = url.split("?")[0].split("#")[0]
    match = re.search(r"\.(jpg|jpeg|png|webp|gif)", path_part, re.IGNORECASE)
    ext = match.group(1).lower() if match else "jpg"
    return f"product_{index + 1}.{ext}"


def download_images(image_urls: list[str]) -> list[str]:
    """
    Download each image URL to OUTPUT_DIR.
    Clears the folder first so stale images from previous runs are removed.
    Returns a list of local file paths that were successfully saved.
    """
    # ── Wipe previous images so old product photos don't linger ──────────────
    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    saved_paths: list[str] = []

    if not image_urls:
        print("  [downloader] No image URLs provided.")
        return saved_paths

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Referer": "https://www.amazon.in/",
    }

    for idx, url in enumerate(image_urls):
        filename = _sanitise_filename(url, idx)
        dest = OUTPUT_DIR / filename


        try:
            response = requests.get(url, headers=headers, timeout=20, stream=True)
            response.raise_for_status()

            with open(dest, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            file_size = os.path.getsize(dest)
            print(f"  [downloader] Saved {filename} ({file_size / 1024:.1f} KB)")
            saved_paths.append(str(dest))

        except requests.RequestException as exc:
            print(f"  [downloader] Failed to download image {idx + 1}: {exc}")

        # polite delay between downloads
        time.sleep(random.uniform(0.3, 0.8))

    return saved_paths

