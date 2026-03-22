"""
telegram_poster.py — Post product image + caption to a Telegram channel/chat.
"""

import os
import requests
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

TELEGRAM_API = "https://api.telegram.org/bot{token}/{method}"


def _get_credentials() -> tuple[str, str]:
    token = os.getenv("BOT_TOKEN", "").strip()
    chat_id = os.getenv("CHAT_ID", "").strip()
    if not token or not chat_id:
        raise EnvironmentError(
            "BOT_TOKEN and CHAT_ID must be set in your .env file.\n"
            "Copy .env.example to .env and fill in your values."
        )
    return token, chat_id


def _api_url(token: str, method: str) -> str:
    return TELEGRAM_API.format(token=token, method=method)


def send_message(text: str) -> bool:
    """Send a plain text message (MarkdownV2 parse mode)."""
    try:
        token, chat_id = _get_credentials()
    except EnvironmentError as exc:
        print(f"  [telegram] Config error: {exc}")
        return False

    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": False,
    }

    try:
        resp = requests.post(_api_url(token, "sendMessage"), json=payload, timeout=30)
        data = resp.json()
        if data.get("ok"):
            print("  [telegram] Message sent successfully.")
            return True
        print(f"  [telegram] sendMessage failed: {data.get('description')}")
        return False
    except requests.RequestException as exc:
        print(f"  [telegram] Network error (sendMessage): {exc}")
        return False


def send_photo_with_caption(image_path: str, caption: str) -> bool:
    """Send a photo with a Markdown caption."""
    try:
        token, chat_id = _get_credentials()
    except EnvironmentError as exc:
        print(f"  [telegram] Config error: {exc}")
        return False

    path = Path(image_path)
    if not path.exists():
        print(f"  [telegram] Image not found: {image_path}. Sending text only.")
        return send_message(caption)

    # Telegram caption limit is 1024 chars; truncate gracefully
    safe_caption = caption[:1020] + "…" if len(caption) > 1024 else caption

    try:
        with open(path, "rb") as img_file:
            resp = requests.post(
                _api_url(token, "sendPhoto"),
                data={"chat_id": chat_id, "caption": safe_caption, "parse_mode": "Markdown"},
                files={"photo": (path.name, img_file, "image/jpeg")},
                timeout=60,
            )
        data = resp.json()
        if data.get("ok"):
            print("  [telegram] Photo + caption sent successfully.")
            return True
        print(f"  [telegram] sendPhoto failed: {data.get('description')}")
        # Fallback: send text only
        print("  [telegram] Falling back to text-only message…")
        return send_message(caption)
    except requests.RequestException as exc:
        print(f"  [telegram] Network error (sendPhoto): {exc}")
        return False


def post_to_telegram(image_paths: list[str], caption: str) -> bool:
    """
    Main entry point.
    Sends the first available image with the Telegram caption.
    Falls back to text-only if no images are available.
    """
    if image_paths:
        return send_photo_with_caption(image_paths[0], caption)
    else:
        print("  [telegram] No images found, sending text-only.")
        return send_message(caption)

