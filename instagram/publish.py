#!/usr/bin/env python3
"""
HRSolutionX Automated Instagram Publisher (instagrapi — NO Meta API)
Matches the exact istanbul-highlights-panel architecture:
  - Uses IG_USERNAME, IG_PASSWORD, and IG_SESSION (exported once via export_session.py)
  - Uploads 4-slide Carousels via client.album_upload()
  - Uploads Reels MP4 + custom Cover via client.clip_upload()
  - Tracks published posts in instagram/published.json

Usage:
  python3 instagram/publish.py --verify                     # Verify IG login only (no upload)
  python3 instagram/publish.py --status --lang tr           # Show queue status
  python3 instagram/publish.py --next --lang tr --dry-run   # Preview next post
  python3 instagram/publish.py --next --lang tr             # Publish next queued post
  python3 instagram/publish.py --post 01 --lang tr          # Publish specific post ID
"""

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from PIL import Image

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


def connect_instagram():
    username = os.getenv("IG_USERNAME", "").strip().lstrip("@")
    password = os.getenv("IG_PASSWORD", "").strip()
    session_raw = os.getenv("IG_SESSION", "").strip()

    if not username or (not password and not session_raw):
        raise RuntimeError("Missing IG_USERNAME and IG_SESSION/IG_PASSWORD environment variables.")

    from instagrapi import Client
    import urllib.parse

    client = Client()
    client.delay_range = [1, 3]
    sessionid = ""
    if session_raw:
        if session_raw.startswith("{"):
            settings = json.loads(session_raw)
            if not isinstance(settings, dict):
                raise ValueError("Invalid IG_SESSION JSON format.")
            client.set_settings(settings)
            sessionid = (settings.get("authorization_data") or {}).get("sessionid", "")
        else:
            # Accept raw browser sessionid cookie directly as well
            sessionid = urllib.parse.unquote(session_raw)

    if sessionid:
        try:
            client.login_by_sessionid(sessionid)
            actual = client.account_info().username.lower()
        except Exception as exc:
            if not password:
                raise
            print(f"Warning: IG_SESSION login failed ({type(exc).__name__}); trying IG_PASSWORD fallback...")
            client = Client()
            client.delay_range = [1, 3]
            client.login(username, password)
            actual = client.account_info().username.lower()
    else:
        client.login(username, password)
        actual = client.account_info().username.lower()

    if actual != username.lower():
        raise RuntimeError(f"Instagram account mismatch: expected @{username}, got @{actual}")
    return client, username


def png_to_temp_jpg(png_path: Path, tmp_dir: Path) -> Path:
    jpg_path = tmp_dir / (png_path.stem + ".jpg")
    im = Image.open(png_path).convert("RGB")
    im.save(jpg_path, "JPEG", quality=95)
    return jpg_path


def main():
    load_env()
    parser = argparse.ArgumentParser(description="HRSolutionX instagrapi Auto-Publisher")
    parser.add_argument("--lang", choices=["tr", "en"], default="tr")
    parser.add_argument("--post", default=None, help="Specific post ID (e.g. 01)")
    parser.add_argument("--next", action="store_true", help="Publish the next unpublished post")
    parser.add_argument("--once-per-day", action="store_true", help="Skip if a post was already published today (Europe/Istanbul)")
    parser.add_argument("--min-date", default="", help="Earliest Europe/Istanbul YYYY-MM-DD date to publish (e.g. 2026-12-28)")
    parser.add_argument("--status", action="store_true", help="Show publish queue status")
    parser.add_argument("--verify", action="store_true", help="Verify Instagram login without posting")
    parser.add_argument("--dry-run", action="store_true", help="Preview files & caption without posting")
    args = parser.parse_args()

    if args.verify:
        try:
            _, username = connect_instagram()
            print(f"Connection verified for @{username}. No publication was made.")
            return
        except Exception as exc:
            print(f"Connection not verified. Error type: {type(exc).__name__}: {exc}")
            sys.exit(1)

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

    target = None
    if args.post:
        matches = [p for p in posts if p["id"] == args.post]
        if not matches:
            sys.exit(f"Post ID {args.post} not found in posts.json")
        target = matches[0]
    elif args.next:
        ist_tz = timezone(timedelta(hours=3))
        today_ist = datetime.now(ist_tz).strftime("%Y-%m-%d")
        if args.min_date and today_ist < args.min_date:
            msg = f"Schedule starts on {args.min_date} (today is {today_ist} Istanbul)."
            if not args.dry_run:
                print(f"{msg} Skipping.")
                return
            print(f"[DRY RUN] Note: {msg} Previewing next queued post:")
        if args.once_per_day:
            for item in state["published"]:
                if item.get("lang") != args.lang:
                    continue
                pub_at = item.get("published_at", "")
                try:
                    dt = datetime.fromisoformat(pub_at.replace("Z", "+00:00")).astimezone(ist_tz)
                    if dt.strftime("%Y-%m-%d") == today_ist:
                        print(f"Already published Post #{item['id']} today ({today_ist} Istanbul). Skipping.")
                        return
                except ValueError:
                    pass
        for p in posts:
            if (p["id"], args.lang) not in done_keys:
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
        sys.exit(f"Rendered folder missing: {local_dir}")

    print(f"Preparing Post #{target['id']} [{args.lang.upper()} / {target['format'].upper()}]: {target[args.lang]['title']}")

    if target["format"] == "carousel":
        slide_names = ["01_cover.png", "02_insight.png", "03_tip.png", "04_cta.png"]
        slide_paths = [local_dir / s for s in slide_names]
        missing = [p.name for p in slide_paths if not p.exists()]
        if missing:
            sys.exit(f"Missing slides: {missing}")

        if args.dry_run:
            print("[DRY RUN] Carousel slides:")
            for p in slide_paths:
                print(f"  - {p}")
            print(f"[DRY RUN] Caption ({len(caption)} chars):\n{caption}")
            return

        client, username = connect_instagram()
        with tempfile.TemporaryDirectory() as td:
            jpg_paths = [png_to_temp_jpg(p, Path(td)) for p in slide_paths]
            media = client.album_upload(jpg_paths, caption=caption)
            media_id = str(media.pk)
    else:
        mp4_path = local_dir / "reel.mp4"
        cover_png = local_dir / "01_reel_cover.png"
        if not mp4_path.exists():
            sys.exit(f"Missing Reel video: {mp4_path}. Run `python3 instagram/build_reels.py` first.")

        if args.dry_run:
            print(f"[DRY RUN] Reel MP4: {mp4_path}")
            print(f"[DRY RUN] Reel Cover: {cover_png}")
            print(f"[DRY RUN] Caption ({len(caption)} chars):\n{caption}")
            return

        client, username = connect_instagram()
        with tempfile.TemporaryDirectory() as td:
            thumb_jpg = png_to_temp_jpg(cover_png, Path(td)) if cover_png.exists() else None
            media = client.clip_upload(mp4_path, caption=caption, thumbnail=thumb_jpg)
            media_id = str(media.pk)

    state["published"].append(
        {
            "id": target["id"],
            "lang": args.lang,
            "format": target["format"],
            "title": target[args.lang]["title"],
            "account": username,
            "media_id": media_id,
            "published_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    save_state(state)
    print(f"SUCCESS! Published to @{username} — Media PK: {media_id}")


if __name__ == "__main__":
    main()
