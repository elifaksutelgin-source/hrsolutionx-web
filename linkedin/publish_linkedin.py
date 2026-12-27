#!/usr/bin/env python3
"""
HRSolutionX Automated LinkedIn Publisher (Company Page + Personal Profile)
Uses the official LinkedIn REST API (`https://api.linkedin.com/rest/...`).

Features:
  - Converts each post's monochrome light slides into a native LinkedIn swipeable PDF Document
    (the highest organic-reach format on LinkedIn!)
  - Publishes to BOTH:
      1) HRSolutionX Company Page (`LINKEDIN_ORG_URN`, e.g. urn:li:organization:12345678)
      2) Founder Personal Profile (`LINKEDIN_PERSON_URN`, e.g. urn:li:person:AbCdEf123)
  - Tracks published posts in `linkedin/published_linkedin.json` with `--once-per-day` guard.

Usage:
  python3 linkedin/publish_linkedin.py --verify                     # Verify token & print URNs
  python3 linkedin/publish_linkedin.py --next --lang tr --dry-run   # Preview next post & PDF
  python3 linkedin/publish_linkedin.py --next --lang tr             # Publish next queued post
"""

import argparse
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
POSTS_FILE = PROJECT_ROOT / "instagram" / "posts.json"
IG_OUT_DIR = PROJECT_ROOT / "instagram" / "output"
STATE_FILE = ROOT / "published_linkedin.json"
LI_VERSION = "202504"


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"published": []}


def save_state(state: dict):
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def li_request(method: str, url: str, token: str, payload=None, raw_bytes=None, content_type="application/json"):
    headers = {
        "Authorization": f"Bearer {token}",
        "Linkedin-Version": LI_VERSION,
        "X-Restli-Protocol-Version": "2.0.0",
    }
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    elif raw_bytes is not None:
        headers["Content-Type"] = content_type
        data = raw_bytes

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            res_id = resp.headers.get("x-restli-id", "")
            return resp.status, (json.loads(body) if body.strip().startswith("{") else body), res_id
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"LinkedIn API Error ({e.code}) on {url}: {err}") from e


def adapt_caption_for_linkedin(caption: str) -> str:
    # Replace Instagram-specific phrasing ("biodaki bağlantı", "@hrsolutionx") with clean LinkedIn executive copy
    txt = caption
    txt = re.sub(r"\(\s*@hrsolutionx\s*\)", "(hrsolutionx.com)", txt)
    txt = txt.replace("@hrsolutionx", "HRSolutionX")
    txt = txt.replace("biodaki bağlantıdan", "hrsolutionx.com üzerinden")
    txt = txt.replace("biodaki bağlantıda", "hrsolutionx.com adresinde")
    txt = txt.replace("biodaki bağlantıyı", "hrsolutionx.com adresini")
    txt = txt.replace("bioda", "hrsolutionx.com adresinde")
    txt = txt.replace("in our bio", "at hrsolutionx.com")
    txt = txt.replace("via our bio", "at hrsolutionx.com")
    txt = re.sub(r"hrsolutionx\.com (adresinde|üzerinden|adresini)\s*\(hrsolutionx\.com\)", r"hrsolutionx.com \1", txt)
    return txt.strip()


def build_slide_pdf(png_paths: list, out_pdf: Path):
    imgs = [Image.open(p).convert("RGB") for p in png_paths]
    imgs[0].save(out_pdf, "PDF", resolution=150.0, save_all=True, append_images=imgs[1:])
    return out_pdf


def upload_pdf_document(token: str, owner_urn: str, pdf_path: Path) -> str:
    init_url = "https://api.linkedin.com/rest/documents?action=initializeUpload"
    _, data, _ = li_request(
        "POST",
        init_url,
        token,
        payload={"initializeUploadRequest": {"owner": owner_urn}},
    )
    upload_url = data["value"]["uploadUrl"]
    doc_urn = data["value"]["document"]

    pdf_bytes = pdf_path.read_bytes()
    li_request("PUT", upload_url, token, raw_bytes=pdf_bytes, content_type="application/pdf")
    return doc_urn


def create_document_post(token: str, author_urn: str, doc_urn: str, title: str, commentary: str) -> str:
    payload = {
        "author": author_urn,
        "commentary": commentary,
        "visibility": "PUBLIC",
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": [],
        },
        "content": {
            "media": {
                "title": title[:200],
                "id": doc_urn,
            }
        },
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }
    _, _, post_id = li_request("POST", "https://api.linkedin.com/rest/posts", token, payload=payload)
    return post_id


def verify_token(token: str):
    status, data, _ = li_request("GET", "https://api.linkedin.com/v2/userinfo", token)
    print(f"LinkedIn OAuth verified (HTTP {status}):")
    if isinstance(data, dict):
        sub = data.get("sub", "")
        print(f"  Name: {data.get('name')}")
        print(f"  LINKEDIN_PERSON_URN: urn:li:person:{sub}")


def main():
    parser = argparse.ArgumentParser(description="HRSolutionX LinkedIn Auto-Publisher")
    parser.add_argument("--lang", choices=["tr", "en"], default="tr")
    parser.add_argument("--post", default=None)
    parser.add_argument("--next", action="store_true")
    parser.add_argument("--once-per-day", action="store_true")
    parser.add_argument("--min-date", default="", help="Earliest Europe/Istanbul YYYY-MM-DD date to publish")
    parser.add_argument("--status", action="store_true", help="Show LinkedIn publish queue status")
    parser.add_argument("--export-pdfs", action="store_true", help="Export swipeable PDF decks for all pending posts")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    token = os.getenv("LINKEDIN_ACCESS_TOKEN", "").strip()
    person_urn = os.getenv("LINKEDIN_PERSON_URN", "").strip()
    org_urn = os.getenv("LINKEDIN_ORG_URN", "").strip() or "urn:li:organization:145579186"

    if args.verify:
        if not token:
            sys.exit("Missing LINKEDIN_ACCESS_TOKEN")
        verify_token(token)
        return

    posts = json.loads(POSTS_FILE.read_text(encoding="utf-8"))["posts"]
    state = load_state()
    done_keys = {(x["id"], x["lang"]) for x in state["published"]}

    if args.status:
        print(f"LinkedIn Queue Status ({args.lang.upper()}):")
        for p in posts:
            mark = "PUBLISHED" if (p["id"], args.lang) in done_keys else "PENDING  "
            print(f"  [{mark}] #{p['id']} ({p['format']:8s}) — {p[args.lang]['title']}")
        return

    if args.export_pdfs:
        pdf_out_dir = ROOT / "output" / args.lang
        pdf_out_dir.mkdir(parents=True, exist_ok=True)
        exported = 0
        for p in posts:
            if (p["id"], args.lang) in done_keys:
                continue
            folder = f"{p['id']}_{p['format']}_{p['slug']}"
            local_dir = IG_OUT_DIR / args.lang / folder
            slides = sorted(local_dir.glob("[0-9][0-9]_*.png"))
            if not slides:
                print(f"  [MISS] No numbered slides in {local_dir}")
                continue
            pdf_path = pdf_out_dir / f"{p['id']}_{p['slug']}.pdf"
            build_slide_pdf(slides, pdf_path)
            exported += 1
            print(f"  [PDF] {pdf_path.relative_to(PROJECT_ROOT)} ({len(slides)} slides, {pdf_path.stat().st_size / 1024:.1f} KB)")
        print(f"Done! Exported {exported} LinkedIn PDF decks.")
        return

    target = None
    if args.post:
        matches = [p for p in posts if p["id"] == args.post]
        if not matches:
            sys.exit(f"Post {args.post} not found")
        target = matches[0]
    elif args.next:
        ist_tz = timezone(timedelta(hours=3))
        today_ist = datetime.now(ist_tz).strftime("%Y-%m-%d")
        if args.min_date and today_ist < args.min_date:
            msg = f"LinkedIn schedule starts on {args.min_date} (today is {today_ist} Istanbul)."
            if not args.dry_run:
                print(f"{msg} Skipping.")
                return
            print(f"[DRY RUN] Note: {msg} Previewing next queued post:")
        if args.once_per_day:
            for item in state["published"]:
                if item.get("lang") != args.lang:
                    continue
                try:
                    dt = datetime.fromisoformat(item["published_at"].replace("Z", "+00:00")).astimezone(ist_tz)
                    if dt.strftime("%Y-%m-%d") == today_ist:
                        print(f"Already published LinkedIn Post #{item['id']} today ({today_ist}). Skipping.")
                        return
                except Exception:
                    pass
        for p in posts:
            if (p["id"], args.lang) not in done_keys:
                target = p
                break
        if not target:
            print(f"All LinkedIn posts for '{args.lang}' have already been published!")
            return
    else:
        parser.print_help()
        return

    folder = f"{target['id']}_{target['format']}_{target['slug']}"
    local_dir = IG_OUT_DIR / args.lang / folder
    slides = sorted(local_dir.glob("[0-9][0-9]_*.png"))
    if not slides:
        sys.exit(f"No slides found in {local_dir}")

    title = target[args.lang]["title"]
    commentary = adapt_caption_for_linkedin(target[args.lang]["caption"])

    print(f"Preparing LinkedIn Document Post #{target['id']} [{args.lang.upper()}]: {title}")
    print(f"  Slides ({len(slides)}): {[s.name for s in slides]}")

    if args.dry_run:
        with tempfile.TemporaryDirectory() as td:
            pdf = build_slide_pdf(slides, Path(td) / "deck.pdf")
            print(f"  [DRY RUN] Built PDF deck: {pdf.stat().st_size / 1024:.1f} KB")
        print(f"  [DRY RUN] Targets: person={person_urn or 'not set'}, org={org_urn or 'not set'}")
        print(f"  [DRY RUN] Commentary:\n{commentary}")
        return

    if not token:
        sys.exit("Missing LINKEDIN_ACCESS_TOKEN")
    targets = [(lbl, urn) for lbl, urn in [("company", org_urn), ("personal", person_urn)] if urn]
    if not targets:
        sys.exit("Set at least one of LINKEDIN_ORG_URN or LINKEDIN_PERSON_URN")

    published_ids = {}
    with tempfile.TemporaryDirectory() as td:
        pdf_path = build_slide_pdf(slides, Path(td) / f"hrsolutionx_{target['id']}.pdf")
        for lbl, author_urn in targets:
            print(f"  -> Uploading PDF & publishing to {lbl} ({author_urn})...")
            doc_urn = upload_pdf_document(token, author_urn, pdf_path)
            post_id = create_document_post(token, author_urn, doc_urn, title, commentary)
            published_ids[lbl] = post_id
            print(f"     SUCCESS ({lbl}): {post_id}")

    state["published"].append(
        {
            "id": target["id"],
            "lang": args.lang,
            "title": title,
            "post_ids": published_ids,
            "published_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    save_state(state)
    print("Done! LinkedIn publication recorded.")


if __name__ == "__main__":
    main()
