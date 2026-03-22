"""
affiliate.py — The URL the user provides IS the affiliate link. Return it as-is.
"""


def generate_affiliate_link(product_url: str) -> str:
    """Return the URL exactly as provided. No modifications."""
    return product_url.strip()
