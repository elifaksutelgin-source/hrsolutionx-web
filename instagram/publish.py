#!/usr/bin/env python3
"""
HRSolutionX Automated Instagram Publisher (Official Meta Graph API)

Publishes 4-slide Carousels and Reels from instagram/posts.json + instagram/output/
using the official Instagram Graph API. Tracks published posts in instagram/published.json.

Usage:
  python3 instagram/publish.py --next --lang tr --dry-run   # Preview next queued post
  python3 instagram/publish.py --next --lang tr             # Publish next queued TR post
  python3 instagram/publish.py --post 04 --lang tr          # Publish specific post ID
  python3 instagram/publish.py --status                     # Show queue & published history
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
POSTS_FILE = ROOT / "posts.json"
OUT_DIR = ROOT / "output"
STATE_FILE = ROOT / "published.json"
ENV_FILE = ROOT / ".env"


def load_env():
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"published": []}


def save_state(state: dict):
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def graph_request(method: str, path: str, params: dict, api_version: str) -> dict:
    url = f"https://graph.facebook.com/{api_version}/{path.lstrip('/')}"
    if method == "GET":
        qs = urllib.parse.urlencode(params)
        req = urllib.request.Request(f"{url}?{qs}", method="GET")
    else:
        data = urllib.parse.urlencode(params).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Meta Graph API Error ({e.code}): {body}") from e


def wait_until_finished(container_id: str, token: str, api_version: str, timeout_s: int = 180):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        res = graph_request(
            "GET",
            container_id,
            {"fields": "status_code,status", "access_token": token},
            api_version,
        )
        code = res.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Container {container_id} failed: {res}")
        time.sleep(4)
    raise TimeoutError(f"Container {container_id} timed out after {timeout_s}s")


def publish_carousel(ig_user_id: str, token: str, api_version: str, image_urls: list, caption: str) -> str:
    child_ids = []
    for idx, img_url in enumerate(image_urls, start=1):
        print(f"  -> Creating carousel slide {idx}/{len(image_urls)}: {img_url}")
        res = graph_request(
            "POST",
            f"{ig_user_id}/media",
            {
                "image_url": img_url,
                "is_carousel_item": "true",
                "access_token": token,
            },
            api_version,
        )
        cid = res["id"]
        wait_until_finished(cid, token, api_version)
        child_ids.append(cid)

    print("  -> Creating carousel parent container...")
    parent = graph_request(
        "POST",
        f"{ig_user_id}/media",
        {
            "media_type": "CAROUSEL",
            "children": ",".join(child_ids),
            "caption": caption,
            "access_token": token,
        },
        api_version,
    )
    parent_id = parent["id"]
    wait_until_finished(parent_id, token, api_version)

    print("  -> Publishing carousel...")
    pub = graph_request(
        "POST",
        f"{ig_user_id}/media_publish",
        {"creation_id": parent_id, "access_token": token},
        api_version,
    )
    return pub["id"]


def publish_reel(ig_user_id: str, token: str, api_version: str, video_url: str, cover_url: str, caption: str) -> str:
    print(f"  -> Creating Reel container: {video_url}")
    res = graph_request(
        "POST",
        f"{ig_user_id}/media",
        {
            "media_type": "REELS",
            "video_url": video_url,
            "cover_url": cover_url,
            "share_to_feed": "true",
            "caption": caption,
            "access_token": token,
        },
        api_version,
    )
    cid = res["id"]
    print("  -> Waiting for Meta video processing...")
    wait_until_finished(cid, token, api_version, timeout_s=300)

    print("  -> Publishing Reel...")
    pub = graph_request(
        "POST",
        f"{ig_user_id}/media_publish",
        {"creation_id": cid, "access_token": token},
        api_version,
    )
    return pub["id"]


def fetch_published_captions(ig_user_id: str, token: str, api_version: str) -> list:
    """Fetch recent live captions from Instagram so stateless Render Cron Jobs never double-post."""
    if not ig_user_id or not token:
        return []
    try:
        res = graph_request(
            "GET",
            f"{ig_user_id}/media",
            {"fields": "id,caption", "limit": "50", "access_token": token},
            api_version,
        )
        return [item.get("caption", "") for item in res.get("data", [])]
    except Exception as exc:
        print(f"  (Warning: could not fetch remote IG history: {exc})")
        return []


def main():
    load_env()
    parser = argparse.ArgumentParser(description="HRSolutionX Instagram Auto-Publisher")
    parser.add_argument("--lang", choices=["tr", "en"], default="tr")
    parser.add_argument("--post", default=None, help="Specific post ID (e.g. 01)")
    parser.add_argument("--next", action="store_true", help="Publish the next unpublished post in queue")
    parser.add_argument("--status", action="store_true", help="Show publish queue status")
    parser.add_argument("--dry-run", action="store_true", help="Validate URLs & payload without calling Meta API")
    args = parser.parse_args()

    posts_data = json.loads(POSTS_FILE.read_text(encoding="utf-8"))
    posts = posts_data["posts"]
    state = load_state()
    done_keys = {(item["id"], item["lang"]) for item in state["published"]}

    if args.status:
        print(f"Queue Status ({args.lang.upper()}):")
        for p in posts:
            mark = "PUBLISHED" if (p["id"], args.lang) in done_keys else "PENDING  "
            print(f"  [{mark}] #{p['id']} ({p['format']:8s}) — {p[args.lang]['title']}")
        return

    base_url = os.environ.get("MEDIA_BASE_URL", "https://www.hrsolutionx.com/instagram/output").rstrip("/")
    ig_user_id = os.environ.get("IG_USER_ID", "")
    token = os.environ.get("IG_ACCESS_TOKEN", "")
    api_version = os.environ.get("IG_API_VERSION", "v21.0")

    target = None
    if args.post:
        matches = [p for p in posts if p["id"] == args.post]
        if not matches:
            sys.exit(f"Post ID {args.post} not found in posts.json")
        target = matches[0]
    elif args.next:
        remote_captions = [] if args.dry_run else fetch_published_captions(ig_user_id, token, api_version)
        for p in posts:
            if (p["id"], args.lang) in done_keys:
                continue
            title_line = p[args.lang]["title"]
            if any(title_line in cap for cap in remote_captions):
                continue
            target = p
            break
        if not target:
            print(f"All posts for language '{args.lang}' have already been published!")
            return
    else:
        parser.print_help()
        return

    folder = f"{target['id']}_{target['format']}_{target['slug']}"
    local_dir = OUT_DIR / args.lang / folder
    caption = target[args.lang]["caption"]

    if not local_dir.exists():
        sys.exit(f"Rendered folder missing: {local_dir}. Run `python3 instagram/generate.py` first.")

    print(f"Preparing Post #{target['id']} [{args.lang.upper()} / {target['format'].upper()}]: {target[args.lang]['title']}")

    if target["format"] == "carousel":
        slides = ["01_cover.png", "02_insight.png", "03_tip.png", "04_cta.png"]
        missing = [s for s in slides if not (local_dir / s).exists()]
        if missing:
            sys.exit(f"Missing slide files in {local_dir}: {missing}")
        urls = [f"{base_url}/{args.lang}/{folder}/{s}" for s in slides]
        if args.dry_run:
            print("[DRY RUN] Carousel URLs:")
            for u in urls:
                print(f"  - {u}")
            print(f"[DRY RUN] Caption ({len(caption)} chars):\n{caption}")
            return
        if not ig_user_id or not token:
            sys.exit("Missing IG_USER_ID or IG_ACCESS_TOKEN in instagram/.env")
        media_id = publish_carousel(ig_user_id, token, api_version, urls, caption)
    else:
        mp4_path = local_dir / "reel.mp4"
        cover_url = f"{base_url}/{args.lang}/{folder}/01_reel_cover.png"
        if mp4_path.exists():
            video_url = f"{base_url}/{args.lang}/{folder}/reel.mp4"
            if args.dry_run:
                print(f"[DRY RUN] Reel video_url: {video_url}")
                print(f"[DRY RUN] Reel cover_url: {cover_url}")
                print(f"[DRY RUN] Caption ({len(caption)} chars):\n{caption}")
                return
            if not ig_user_id or not token:
                sys.exit("Missing IG_USER_ID or IG_ACCESS_TOKEN in instagram/.env")
            media_id = publish_reel(ig_user_id, token, api_version, video_url, cover_url, caption)
        else:
            # Fallback: publish storyboard frames as a 4-slide vertical carousel if reel.mp4 isn't built yet
            frames = sorted(p.name for p in local_dir.glob("*.png"))
            urls = [f"{base_url}/{args.lang}/{folder}/{f}" for f in frames]
            print("  (Note: reel.mp4 not found — falling back to 4-slide Carousel publish)")
            if args.dry_run:
                print("[DRY RUN] Fallback Carousel URLs:")
                for u in urls:
                    print(f"  - {u}")
                print(f"[DRY RUN] Caption ({len(caption)} chars):\n{caption}")
                return
            if not ig_user_id or not token:
                sys.exit("Missing IG_USER_ID or IG_ACCESS_TOKEN in instagram/.env")
            media_id = publish_carousel(ig_user_id, token, api_version, urls, caption)

    state["published"].append(
        {
            "id": target["id"],
            "lang": args.lang,
            "format": target["format"],
            "media_id": media_id,
            "published_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    save_state(state)
    print(f"SUCCESS! Published Instagram Media ID: {media_id}")


if __name__ == "__main__":
    main()
