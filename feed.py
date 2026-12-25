"""Postcards from the .16 24h Feed (optional LAN service)."""
import io
import json
import os
import random
import urllib.request
import uuid


def manifest(feed_url: str) -> list[dict]:
    with urllib.request.urlopen(f"{feed_url}/api/feed/manifest?limit=12&order=desc", timeout=6) as r:
        return json.loads(r.read().decode("utf-8")).get("items") or []


def fetch_postcard(feed_url: str, drops_dir: str, newest: bool = False) -> tuple[int, str]:
    """Download one picture as a small PNG. Returns (seq, path); raises on any failure."""
    items = [it for it in manifest(feed_url) if it.get("webp_url")]
    if not items:
        raise LookupError("No images available from Box .16 Feed")
    pick = items[0] if newest else random.choice(items)
    with urllib.request.urlopen(f"{feed_url}{pick['webp_url']}", timeout=8) as r:
        raw = r.read(15 * 1024 * 1024)
    # Convert webp to png via PIL for universal mlx-vlm compatibility
    from PIL import Image
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.thumbnail((512, 512))
    os.makedirs(drops_dir, exist_ok=True)
    path = os.path.join(drops_dir, f"feed_{int(pick['seq'])}_{uuid.uuid4().hex[:5]}.png")
    im.save(path, "PNG")
    return pick["seq"], path
