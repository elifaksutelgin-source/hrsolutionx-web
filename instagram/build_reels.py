#!/usr/bin/env python3
"""
HRSolutionX Reels MP4 Video Builder (TR + EN)
Converts each Reel's 4 vertical 1080x1920 PNG frames into a smooth,
Instagram-compliant H.264/AAC MP4 (subtle zoom-in + cross-dissolve transitions).

Optional background music:
  Place any royalty-free track at `instagram/audio/bg.mp3` and re-run.
  If absent, a clean silent AAC audio track is muxed for Meta Graph API compatibility.

Usage:
  python3 instagram/build_reels.py              # Build all TR + EN reel.mp4 files
  python3 instagram/build_reels.py --lang tr    # Build TR only
  python3 instagram/build_reels.py --post 01    # Build Post #01 only
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
POSTS_FILE = ROOT / "posts.json"
OUT_DIR = ROOT / "output"
AUDIO_FILE = ROOT / "audio" / "bg.mp3"


def get_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("ffmpeg not found. Install ffmpeg or `pip install imageio-ffmpeg`.")


def build_reel_mp4(ffmpeg: str, post_dir: Path, durations=(2.8, 3.3, 3.3, 3.6), fade=0.45):
    frames = sorted(post_dir.glob("*.png"))
    if len(frames) < 2:
        print(f"  [SKIP] Not enough frames in {post_dir}")
        return

    fps = 30
    out_mp4 = post_dir / "reel.mp4"
    durs = list(durations[: len(frames)])
    while len(durs) < len(frames):
        durs.append(3.2)

    inputs = []
    for img, dur in zip(frames, durs):
        inputs += ["-loop", "1", "-t", f"{dur:.2f}", "-i", str(img)]

    has_music = AUDIO_FILE.exists()
    total_dur = sum(durs) - fade * (len(frames) - 1)
    if has_music:
        inputs += ["-stream_loop", "-1", "-i", str(AUDIO_FILE)]
    else:
        inputs += ["-f", "lavfi", "-t", f"{total_dur:.2f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]

    # Build smooth subtle zoom-in + crossfade filter graph
    filters = []
    for i, dur in enumerate(durs):
        n_frames = int(round(dur * fps))
        # Subtle 1.00 -> 1.045 Ken Burns zoom centered at 1080x1920
        filters.append(
            f"[{i}:v]scale=1160:2062:force_original_aspect_ratio=increase,crop=1160:2062,"
            f"zoompan=z='min(1.045,1+0.045*on/{n_frames})':d={n_frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps={fps},"
            f"format=yuv420p,setsar=1[v{i}]"
        )

    # Chain xfade transitions
    prev = "v0"
    offset = durs[0] - fade
    for i in range(1, len(frames)):
        out_lbl = f"xf{i}" if i < len(frames) - 1 else "vout"
        filters.append(
            f"[{prev}][v{i}]xfade=transition=fade:duration={fade:.2f}:offset={offset:.2f}[{out_lbl}]"
        )
        prev = out_lbl
        if i < len(frames) - 1:
            offset += durs[i] - fade

    audio_idx = len(frames)
    if has_music:
        filters.append(
            f"[{audio_idx}:a]atrim=0:{total_dur:.2f},afade=t=in:st=0:d=0.6,"
            f"afade=t=out:st={max(0, total_dur - 1.0):.2f}:d=1.0,volume=0.35[aout]"
        )
    else:
        filters.append(f"[{audio_idx}:a]atrim=0:{total_dur:.2f}[aout]")

    cmd = [
        ffmpeg,
        "-y",
        "-loglevel", "error",
        *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        "-shortest",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"  [MP4] Built {out_mp4.relative_to(ROOT)} ({size_mb:.2f} MB, {total_dur:.1f}s)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lang", choices=["tr", "en", "all"], default="all")
    parser.add_argument("--post", default=None)
    args = parser.parse_args()

    ffmpeg = get_ffmpeg()
    data = json.loads(POSTS_FILE.read_text(encoding="utf-8"))
    reels = [p for p in data["posts"] if p["format"] == "reel"]
    if args.post:
        reels = [p for p in reels if p["id"] == args.post]

    langs = ["tr", "en"] if args.lang == "all" else [args.lang]
    for lang in langs:
        for post in reels:
            folder = f"{post['id']}_{post['format']}_{post['slug']}"
            post_dir = OUT_DIR / lang / folder
            if not post_dir.exists():
                print(f"  [MISS] {post_dir} not found. Run generate.py first.")
                continue
            build_reel_mp4(ffmpeg, post_dir)
    print("Done! All Reel MP4 videos built successfully.")


if __name__ == "__main__":
    main()
