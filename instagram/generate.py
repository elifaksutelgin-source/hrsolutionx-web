#!/usr/bin/env python3
"""
HRSolutionX Instagram Editorial Generator (TR + EN)
Inspired by the dark-gradient editorial Reels + 4-slide Carousel system.
Renders:
  - 1080x1350 4-slide Carousels (Cover, 01 Insight, 02 Insider Tip, 4/4 CTA)
  - 1080x1920 Reels Covers + 3 Storyboard Scene frames (ready for CapCut/Instagram Reels or FFmpeg)
  - 1080x1080 Profile Avatar + Highlight Covers (TR & EN)
  - Interactive 3x3 Grid Preview HTML for both TR and EN
  - Ready-to-copy Captions Markdown for both TR and EN

Usage:
  python3 instagram/generate.py              # Render both TR and EN + branding
  python3 instagram/generate.py --lang tr    # Render Turkish only
  python3 instagram/generate.py --lang en    # Render English only
  python3 instagram/generate.py --post 02    # Render a single post ID
"""

import argparse
import base64
import html
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
BG_DIR = ROOT / "backgrounds"
OUT_DIR = ROOT / "output"
POSTS_FILE = ROOT / "posts.json"
LOGO_FILE = PROJECT_ROOT / "assets" / "images" / "logo.png"
LOGO_X_DARK_SVG = OUT_DIR / "branding" / "logo_x_dark.svg"
LOGO_X_WHITE_SVG = OUT_DIR / "branding" / "logo_x_white.svg"

FONT_STACK_SERIF = "'Playfair Display', 'Georgia', 'Baskerville', serif"
FONT_STACK_SANS = "'Inter', 'Avenir Next', 'Helvetica Neue', -apple-system, sans-serif"
FONT_STACK_MONO = "'Montserrat', 'Avenir Next', 'Helvetica Neue', sans-serif"


def ensure_editorial_backgrounds(page):
    """Create 5 bespoke luxury architectural editorial backgrounds if custom photos aren't provided."""
    BG_DIR.mkdir(parents=True, exist_ok=True)
    specs = {
        "bg_boardroom.png": """
          <svg viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <linearGradient id="sky" x1="0" y1="0" x2="0.4" y2="1">
                <stop offset="0%" stop-color="#1E3A42"/>
                <stop offset="38%" stop-color="#122329"/>
                <stop offset="100%" stop-color="#0A0D0E"/>
              </linearGradient>
              <radialGradient id="glow" cx="72%" cy="22%" r="55%">
                <stop offset="0%" stop-color="#555555" stop-opacity="0.34"/>
                <stop offset="55%" stop-color="#111111" stop-opacity="0.14"/>
                <stop offset="100%" stop-color="#0A0D0E" stop-opacity="0"/>
              </radialGradient>
              <linearGradient id="beam" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#9BD0D5" stop-opacity="0.22"/>
                <stop offset="100%" stop-color="#111111" stop-opacity="0"/>
              </linearGradient>
            </defs>
            <rect width="1080" height="1920" fill="url(#sky)"/>
            <rect width="1080" height="1920" fill="url(#glow)"/>
            <!-- Architectural glass curtain wall mullions -->
            <g stroke="#555555" stroke-opacity="0.16" stroke-width="2">
              <line x1="180" y1="0" x2="180" y2="1920"/>
              <line x1="390" y1="0" x2="390" y2="1920"/>
              <line x1="600" y1="0" x2="600" y2="1920"/>
              <line x1="810" y1="0" x2="810" y2="1920"/>
              <line x1="0" y1="320" x2="1080" y2="320"/>
              <line x1="0" y1="640" x2="1080" y2="640"/>
              <line x1="0" y1="960" x2="1080" y2="960"/>
            </g>
            <!-- Diagonal window light reflection -->
            <polygon points="420,0 1080,0 1080,820 120,1280" fill="url(#beam)"/>
            <!-- Subtle distant skyline horizon -->
            <path d="M0,1040 L90,1040 L90,880 L165,880 L165,980 L240,980 L240,810 L330,810 L330,960 L430,960 L430,740 L535,740 L535,930 L640,930 L640,790 L740,790 L740,920 L860,920 L860,835 L960,835 L960,970 L1080,970 L1080,1920 L0,1920 Z" fill="#0B1113" fill-opacity="0.72"/>
            <!-- Subtle warm city lights -->
            <g fill="#D8ECEE" fill-opacity="0.32">
              <rect x="260" y="845" width="14" height="5"/><rect x="290" y="845" width="14" height="5"/>
              <rect x="260" y="875" width="14" height="5"/><rect x="455" y="775" width="18" height="5"/>
              <rect x="490" y="775" width="18" height="5"/><rect x="455" y="810" width="18" height="5"/>
              <rect x="665" y="825" width="16" height="5"/><rect x="698" y="825" width="16" height="5"/>
            </g>
          </svg>
        """,
        "bg_skyline.png": """
          <svg viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <linearGradient id="s2" x1="0" y1="0" x2="0.2" y2="1">
                <stop offset="0%" stop-color="#19343C"/>
                <stop offset="45%" stop-color="#122127"/>
                <stop offset="100%" stop-color="#090B0C"/>
              </linearGradient>
              <radialGradient id="g2" cx="28%" cy="20%" r="60%">
                <stop offset="0%" stop-color="#555555" stop-opacity="0.38"/>
                <stop offset="60%" stop-color="#111111" stop-opacity="0.12"/>
                <stop offset="100%" stop-color="#090B0C" stop-opacity="0"/>
              </radialGradient>
            </defs>
            <rect width="1080" height="1920" fill="url(#s2)"/>
            <rect width="1080" height="1920" fill="url(#g2)"/>
            <!-- Dramatic high-rise tower geometry (Levent/Maslak mood) -->
            <polygon points="110,1920 110,430 330,360 330,1920" fill="#132227" stroke="#555555" stroke-opacity="0.22" stroke-width="2"/>
            <polygon points="330,1920 330,360 440,420 440,1920" fill="#0C1619"/>
            <polygon points="520,1920 520,240 790,170 790,1920" fill="#162A30" stroke="#555555" stroke-opacity="0.25" stroke-width="2"/>
            <polygon points="790,1920 790,170 930,255 930,1920" fill="#0C1417"/>
            <!-- Tower floor lines -->
            <g stroke="#555555" stroke-opacity="0.18" stroke-width="1.5">
              <line x1="535" y1="300" x2="775" y2="245"/><line x1="535" y1="365" x2="775" y2="310"/>
              <line x1="535" y1="430" x2="775" y2="375"/><line x1="535" y1="495" x2="775" y2="440"/>
              <line x1="535" y1="560" x2="775" y2="505"/><line x1="535" y1="625" x2="775" y2="570"/>
              <line x1="535" y1="690" x2="775" y2="635"/><line x1="535" y1="755" x2="775" y2="700"/>
              <line x1="125" y1="490" x2="315" y2="435"/><line x1="125" y1="560" x2="315" y2="505"/>
              <line x1="125" y1="630" x2="315" y2="575"/><line x1="125" y1="700" x2="315" y2="645"/>
            </g>
          </svg>
        """,
        "bg_executive.png": """
          <svg viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <linearGradient id="s3" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#1E282B"/>
                <stop offset="48%" stop-color="#14191B"/>
                <stop offset="100%" stop-color="#0B0C0D"/>
              </linearGradient>
              <radialGradient id="g3" cx="80%" cy="18%" r="65%">
                <stop offset="0%" stop-color="#8BC4C9" stop-opacity="0.28"/>
                <stop offset="50%" stop-color="#111111" stop-opacity="0.16"/>
                <stop offset="100%" stop-color="#0B0C0D" stop-opacity="0"/>
              </radialGradient>
            </defs>
            <rect width="1080" height="1920" fill="url(#s3)"/>
            <rect width="1080" height="1920" fill="url(#g3)"/>
            <!-- Architectural louver shadow blinds -->
            <g fill="#555555" fill-opacity="0.09">
              <polygon points="0,120 1080,0 1080,75 0,195"/>
              <polygon points="0,280 1080,160 1080,235 0,355"/>
              <polygon points="0,440 1080,320 1080,395 0,515"/>
              <polygon points="0,600 1080,480 1080,555 0,675"/>
              <polygon points="0,760 1080,640 1080,715 0,835"/>
            </g>
            <!-- Quiet luxury architectural framing lines -->
            <rect x="64" y="64" width="952" height="1792" fill="none" stroke="#555555" stroke-opacity="0.14" stroke-width="1.5"/>
          </svg>
        """,
        "bg_bosphorus.png": """
          <svg viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <linearGradient id="s4" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="#183840"/>
                <stop offset="42%" stop-color="#1C4952"/>
                <stop offset="68%" stop-color="#102127"/>
                <stop offset="100%" stop-color="#090D0F"/>
              </linearGradient>
              <radialGradient id="g4" cx="50%" cy="44%" r="52%">
                <stop offset="0%" stop-color="#9CD1D6" stop-opacity="0.32"/>
                <stop offset="60%" stop-color="#111111" stop-opacity="0.12"/>
                <stop offset="100%" stop-color="#090D0F" stop-opacity="0"/>
              </radialGradient>
            </defs>
            <rect width="1080" height="1920" fill="url(#s4)"/>
            <rect width="1080" height="1920" fill="url(#g4)"/>
            <!-- Minimalist Bosphorus suspension bridge silhouette -->
            <g stroke="#8AC2C7" stroke-opacity="0.34" fill="none">
              <line x1="0" y1="760" x2="1080" y2="760" stroke-width="4"/>
              <line x1="250" y1="410" x2="250" y2="850" stroke-width="8"/>
              <line x1="830" y1="410" x2="830" y2="850" stroke-width="8"/>
              <path d="M0,715 Q125,650 250,425 Q540,745 830,425 Q955,650 1080,715" stroke-width="3.5"/>
              <line x1="340" y1="560" x2="340" y2="760" stroke-width="1.5"/>
              <line x1="440" y1="640" x2="440" y2="760" stroke-width="1.5"/>
              <line x1="540" y1="665" x2="540" y2="760" stroke-width="1.5"/>
              <line x1="640" y1="640" x2="640" y2="760" stroke-width="1.5"/>
              <line x1="740" y1="560" x2="740" y2="760" stroke-width="1.5"/>
            </g>
            <!-- Calm water horizon reflections -->
            <g stroke="#555555" stroke-opacity="0.2" stroke-width="2">
              <line x1="180" y1="890" x2="420" y2="890"/>
              <line x1="540" y1="935" x2="900" y2="935"/>
              <line x1="280" y1="985" x2="720" y2="985"/>
              <line x1="410" y1="1040" x2="660" y2="1040"/>
            </g>
          </svg>
        """,
        "bg_architecture.png": """
          <svg viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <linearGradient id="s5" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#1B464D"/>
                <stop offset="44%" stop-color="#122126"/>
                <stop offset="100%" stop-color="#0A0C0D"/>
              </linearGradient>
              <linearGradient id="shaft" x1="0" y1="0" x2="0.7" y2="1">
                <stop offset="0%" stop-color="#A5D6DA" stop-opacity="0.28"/>
                <stop offset="100%" stop-color="#111111" stop-opacity="0"/>
              </linearGradient>
            </defs>
            <rect width="1080" height="1920" fill="url(#s5)"/>
            <!-- Monumental geometric atrium ribs -->
            <polygon points="0,0 620,0 240,1920 0,1920" fill="url(#shaft)"/>
            <g stroke="#555555" stroke-opacity="0.2" fill="none" stroke-width="2">
              <path d="M0,180 L1080,540"/>
              <path d="M0,360 L1080,720"/>
              <path d="M0,540 L1080,900"/>
              <path d="M0,720 L1080,1080"/>
              <circle cx="840" cy="360" r="240" stroke-opacity="0.16"/>
              <circle cx="840" cy="360" r="380" stroke-opacity="0.1"/>
            </g>
          </svg>
        """,
    }
    for filename, svg_markup in specs.items():
        target = BG_DIR / filename
        if target.exists():
            continue
        html_doc = f"""<!DOCTYPE html><html><body style="margin:0;padding:0;overflow:hidden;background:#0A0D0E;">
        <div style="width:1080px;height:1920px;position:relative;">{svg_markup}</div>
        </body></html>"""
        render_page(page, html_doc, 1080, 1920, target)
        print(f"[BG] Created bespoke editorial background: {filename}")


def file_to_data_uri(path: Path) -> str:
    if not path.exists():
        return ""
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def base_css() -> str:
    return f"""
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    html, body {{
      width: 100%;
      height: 100%;
      overflow: hidden;
      background: #111111;
      -webkit-font-smoothing: antialiased;
      font-family: {FONT_STACK_SANS};
    }}
    .brand-wordmark {{
      display: inline-flex;
      align-items: baseline;
      gap: 4px;
      font-family: {FONT_STACK_MONO};
      letter-spacing: 0.14em;
      text-transform: uppercase;
    }}
    .brand-wordmark .hr {{ font-weight: 700; color: #FFFFFF; }}
    .brand-wordmark .sol {{ font-weight: 400; color: rgba(255,255,255,0.86); }}
    .brand-wordmark .x {{ font-weight: 700; color: #555555; margin-left: 2px; }}
    .brand-wordmark.dark .hr {{ color: #111111; }}
    .brand-wordmark.dark .sol {{ color: #444444; }}
    .brand-wordmark.dark .x {{ color: #111111; }}
    """


def render_editorial_cover_html(
    width: int,
    height: int,
    bg_uri: str,
    logo_uri: str,
    badge: str,
    title: str,
    subtitle: str,
    cta: str,
    handle: str,
    is_reel: bool = False,
    bg_pos: str = "center",
    x_svg: str = "",
) -> str:
    # Reels need extra safe-zone padding at top (210px) and bottom (320px) for Instagram UI overlays
    pad_top = 210 if is_reel else 76
    pad_bottom = 320 if is_reel else 78
    pad_x = 76
    title_size = 74 if is_reel else 70
    subtitle_size = 30 if is_reel else 28
    bg_css = (
        f"background-image: url('{bg_uri}'); background-size: cover; background-position: {bg_pos};"
        if bg_uri
        else "background: linear-gradient(180deg, #F5F5F5 0%, #FFFFFF 100%);"
    )
    # On static Carousel covers, show subtle signature X watermark; on Reels, FFmpeg overlays the LIVE spinning X!
    watermark_html = (
        f'<div class="static-x">{x_svg}</div>'
        if (x_svg and not is_reel)
        else ""
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
{base_css()}
html, body {{ background: #FFFFFF; }}
.canvas {{
  position: relative;
  width: {width}px;
  height: {height}px;
  background-color: #FFFFFF;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: {pad_top}px {pad_x}px {pad_bottom}px {pad_x}px;
  color: #111111;
  overflow: hidden;
}}
.photo-bg {{
  position: absolute;
  top: 0; left: 0; right: 0;
  height: {"56%" if is_reel else "52%"};
  {bg_css}
  opacity: 0.42;
  filter: brightness(1.18) grayscale(100%);
  z-index: 0;
}}
.scrim {{
  position: absolute;
  inset: 0;
  background: linear-gradient(
    180deg,
    rgba(255, 255, 255, 0.35) 0%,
    rgba(250, 250, 250, 0.62) 28%,
    rgba(255, 255, 255, 0.94) 48%,
    #FFFFFF 60%,
    #FFFFFF 100%
  );
  z-index: 1;
}}
.static-x {{
  position: absolute;
  top: 150px;
  right: 54px;
  width: 340px;
  height: 340px;
  opacity: 0.14;
  z-index: 1;
  pointer-events: none;
}}
.static-x svg {{ width: 100%; height: 100%; }}
.top-row, .bottom-block {{ position: relative; z-index: 2; }}
.top-row {{
  display: flex;
  justify-content: space-between;
  align-items: center;
}}
.pill-badge {{
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 12px 24px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.92);
  border: 1.5px solid rgba(17, 17, 17, 0.28);
  box-shadow: 0 8px 24px rgba(17, 17, 17, 0.05);
  font-family: {FONT_STACK_MONO};
  font-size: 18px;
  font-weight: 600;
  letter-spacing: 0.16em;
  color: #111111;
  text-transform: uppercase;
}}
.pill-dot {{
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #111111;
}}
.format-tag {{
  font-family: {FONT_STACK_MONO};
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0.18em;
  color: #555555;
  text-transform: uppercase;
}}
.teal-rule {{
  width: 88px;
  height: 4px;
  background: #111111;
  margin-bottom: 30px;
}}
h1 {{
  font-family: {FONT_STACK_SERIF};
  font-size: {title_size}px;
  font-weight: 600;
  line-height: 1.13;
  letter-spacing: -0.015em;
  color: #111111;
  margin-bottom: 28px;
}}
.subtitle {{
  font-family: {FONT_STACK_SANS};
  font-size: {subtitle_size}px;
  font-weight: 400;
  line-height: 1.5;
  color: #444444;
  max-width: 92%;
  margin-bottom: 44px;
}}
.footer-bar {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 28px;
  border-top: 1px solid #E5E5E5;
}}
.brand-attr {{
  display: flex;
  flex-direction: column;
  gap: 8px;
}}
.brand-attr .logo-img {{
  height: 40px;
  width: auto;
  object-fit: contain;
  object-position: left center;
}}
.brand-attr .handle {{
  font-family: {FONT_STACK_MONO};
  font-size: 19px;
  font-weight: 600;
  letter-spacing: 0.1em;
  color: #111111;
}}
.cta-pill {{
  display: inline-flex;
  align-items: center;
  padding: 15px 28px;
  border-radius: 999px;
  background: #111111;
  font-family: {FONT_STACK_MONO};
  font-size: 17px;
  font-weight: 600;
  letter-spacing: 0.13em;
  color: #FFFFFF;
  text-transform: uppercase;
}}
</style></head>
<body>
  <div class="canvas">
    <div class="photo-bg"></div>
    <div class="scrim"></div>
    {watermark_html}
    <div class="top-row">
      <div class="pill-badge"><span class="pill-dot"></span>{html.escape(badge)}</div>
      <div class="format-tag">{"REEL" if is_reel else "01 / 04"}</div>
    </div>
    <div class="bottom-block">
      <div class="teal-rule"></div>
      <h1>{html.escape(title).replace("C-Level", "C&#8209;Level")}</h1>
      <p class="subtitle">{html.escape(subtitle).replace("C-Level", "C&#8209;Level")}</p>
      <div class="footer-bar">
        <div class="brand-attr">
          <img class="logo-img" src="{logo_uri}" alt="HRSolutionX" />
          <span class="handle">{html.escape(handle)}</span>
        </div>
        <div class="cta-pill">{html.escape(cta)}</div>
      </div>
    </div>
  </div>
</body></html>"""


def render_split_card_html(
    bg_uri: str,
    step_label: str,
    slide_num: str,
    heading: str,
    body: str,
    handle: str,
    swipe_label: str,
    bg_pos: str = "center",
) -> str:
    bg_css = (
        f"background-image: url('{bg_uri}'); background-size: cover; background-position: {bg_pos};"
        if bg_uri
        else "background: linear-gradient(135deg, #111111 0%, #111111 100%);"
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
{base_css()}
.canvas {{
  width: 1080px;
  height: 1350px;
  background: #FFFFFF;
  display: flex;
  flex-direction: column;
  position: relative;
}}
.photo-top {{
  position: relative;
  height: 540px;
  width: 100%;
  {bg_css}
}}
.photo-fade {{
  position: absolute;
  inset: 0;
  background: linear-gradient(
    180deg,
    rgba(17, 17, 17, 0.45) 0%,
    rgba(17, 17, 17, 0.15) 45%,
    rgba(255, 255, 255, 0.85) 88%,
    #FFFFFF 100%
  );
}}
.top-meta {{
  position: relative;
  z-index: 2;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 64px 76px 0 76px;
}}
.step-pill {{
  padding: 11px 22px;
  border-radius: 999px;
  background: rgba(17, 17, 17, 0.68);
  border: 1px solid rgba(112, 175, 181, 0.5);
  font-family: {FONT_STACK_MONO};
  font-size: 17px;
  font-weight: 600;
  letter-spacing: 0.15em;
  color: #FFFFFF;
  text-transform: uppercase;
}}
.page-num {{
  font-family: {FONT_STACK_MONO};
  font-size: 17px;
  font-weight: 600;
  letter-spacing: 0.16em;
  color: rgba(255,255,255,0.88);
}}
.content-panel {{
  flex: 1;
  padding: 36px 82px 72px 82px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}}
.teal-bar {{
  width: 72px;
  height: 4px;
  background: #111111;
  margin-bottom: 30px;
}}
h2 {{
  font-family: {FONT_STACK_SERIF};
  font-size: 62px;
  font-weight: 600;
  line-height: 1.16;
  color: #111111;
  margin-bottom: 32px;
}}
.body-text {{
  font-family: {FONT_STACK_SANS};
  font-size: 33px;
  font-weight: 400;
  line-height: 1.58;
  color: #333333;
}}
.footer {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 32px;
  border-top: 1px solid #E5E5E5;
}}
.handle {{
  font-family: {FONT_STACK_MONO};
  font-size: 18px;
  font-weight: 600;
  letter-spacing: 0.1em;
  color: #111111;
}}
.swipe {{
  font-family: {FONT_STACK_MONO};
  font-size: 17px;
  font-weight: 600;
  letter-spacing: 0.14em;
  color: #111111;
}}
</style></head>
<body>
  <div class="canvas">
    <div class="photo-top">
      <div class="photo-fade"></div>
      <div class="top-meta">
        <div class="step-pill">{html.escape(step_label)}</div>
        <div class="page-num">{html.escape(slide_num)}</div>
      </div>
    </div>
    <div class="content-panel">
      <div>
        <div class="teal-bar"></div>
        <h2>{html.escape(heading)}</h2>
        <p class="body-text">{html.escape(body)}</p>
      </div>
      <div class="footer">
        <span class="handle">{html.escape(handle)}</span>
        <span class="swipe">{html.escape(swipe_label)}</span>
      </div>
    </div>
  </div>
</body></html>"""


def render_cta_card_html(
    bg_uri: str,
    logo_uri: str,
    badge: str,
    heading: str,
    body: str,
    button_text: str,
    handle: str,
) -> str:
    bg_css = (
        f"background-image: url('{bg_uri}'); background-size: cover; background-position: center;"
        if bg_uri
        else "background: linear-gradient(135deg, #111111 0%, #111111 100%);"
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
{base_css()}
.bg-blur {{
  position: absolute;
  inset: -40px;
  {bg_css}
  filter: blur(26px) brightness(1.35) grayscale(100%);
  opacity: 0.35;
  z-index: 1;
}}
.canvas {{
  position: relative;
  width: 1080px;
  height: 1350px;
  background: #F6F6F6;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}}
.top-meta {{
  position: absolute;
  top: 64px;
  left: 76px;
  right: 76px;
  z-index: 3;
  display: flex;
  justify-content: space-between;
  font-family: {FONT_STACK_MONO};
  font-size: 18px;
  font-weight: 600;
  letter-spacing: 0.14em;
  color: #111111;
}}
.card {{
  position: relative;
  z-index: 2;
  width: 860px;
  background: #FFFFFF;
  border-radius: 36px;
  padding: 82px 72px;
  text-align: center;
  box-shadow: 0 36px 90px rgba(0, 0, 0, 0.45);
  display: flex;
  flex-direction: column;
  align-items: center;
}}
.logo-hero {{
  height: 92px;
  width: auto;
  max-width: 460px;
  object-fit: contain;
  margin-bottom: 34px;
}}
.badge {{
  display: inline-block;
  padding: 10px 22px;
  border-radius: 999px;
  background: #F2F2F2;
  color: #111111;
  font-family: {FONT_STACK_MONO};
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  margin-bottom: 30px;
}}
h2 {{
  font-family: {FONT_STACK_SERIF};
  font-size: 56px;
  font-weight: 600;
  line-height: 1.18;
  color: #111111;
  margin-bottom: 26px;
}}
p {{
  font-family: {FONT_STACK_SANS};
  font-size: 28px;
  line-height: 1.55;
  color: #4A4A4A;
  margin-bottom: 46px;
  max-width: 680px;
}}
.cta-btn {{
  display: inline-block;
  padding: 24px 48px;
  border-radius: 999px;
  background: #111111;
  color: #FFFFFF;
  font-family: {FONT_STACK_MONO};
  font-size: 21px;
  font-weight: 600;
  letter-spacing: 0.1em;
}}
.sub-wordmark {{
  margin-top: 38px;
  font-size: 18px;
}}
</style></head>
<body>
  <div class="canvas">
    <div class="bg-blur"></div>
    <div class="top-meta">
      <span>4 / 4 · {html.escape(handle)}</span>
      <span>HRSOLUTIONX</span>
    </div>
    <div class="card">
      <img class="logo-hero" src="{logo_uri}" alt="HRSolutionX" />
      <div class="badge">{html.escape(badge)}</div>
      <h2>{html.escape(heading)}</h2>
      <p>{html.escape(body)}</p>
      <div class="cta-btn">{html.escape(button_text)}</div>
    </div>
  </div>
</body></html>"""


def render_reel_scene_html(
    bg_uri: str,
    logo_uri: str,
    badge: str,
    step: str,
    heading: str,
    body: str,
    handle: str,
    scene_idx: int,
    total_scenes: int,
    bg_pos: str = "center",
) -> str:
    bg_css = (
        f"background-image: url('{bg_uri}'); background-size: cover; background-position: {bg_pos};"
        if bg_uri
        else "background: linear-gradient(160deg, #F5F5F5 0%, #FFFFFF 100%);"
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
{base_css()}
html, body {{ background: #FFFFFF; }}
.canvas {{
  position: relative;
  width: 1080px;
  height: 1920px;
  background-color: #FFFFFF;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 210px 78px 340px 78px;
  color: #111111;
  overflow: hidden;
}}
.photo-bg {{
  position: absolute;
  inset: 0;
  {bg_css}
  opacity: 0.24;
  filter: brightness(1.22) grayscale(100%);
  z-index: 0;
}}
.scrim {{
  position: absolute;
  inset: 0;
  background: linear-gradient(
    180deg,
    rgba(255, 255, 255, 0.55) 0%,
    rgba(250, 250, 250, 0.88) 45%,
    rgba(255, 255, 255, 0.98) 100%
  );
  z-index: 1;
}}
.top, .center, .bottom {{ position: relative; z-index: 2; }}
.top {{
  display: flex;
  justify-content: space-between;
  align-items: center;
}}
.badge {{
  padding: 11px 22px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.92);
  border: 1.5px solid rgba(17, 17, 17, 0.28);
  font-family: {FONT_STACK_MONO};
  font-size: 17px;
  font-weight: 600;
  letter-spacing: 0.16em;
  color: #111111;
}}
.counter {{
  font-family: {FONT_STACK_MONO};
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 0.16em;
  color: #111111;
}}
.center {{
  background: rgba(255, 255, 255, 0.94);
  border: 1.5px solid #E4E4E4;
  border-radius: 32px;
  padding: 64px 58px;
  box-shadow: 0 28px 70px rgba(17, 17, 17, 0.08);
}}
.step {{
  font-family: {FONT_STACK_MONO};
  font-size: 20px;
  font-weight: 700;
  letter-spacing: 0.18em;
  color: #111111;
  margin-bottom: 22px;
}}
h2 {{
  font-family: {FONT_STACK_SERIF};
  font-size: 60px;
  font-weight: 600;
  line-height: 1.18;
  color: #111111;
  margin-bottom: 28px;
}}
p {{
  font-family: {FONT_STACK_SANS};
  font-size: 34px;
  font-weight: 400;
  line-height: 1.55;
  color: #3A3A3A;
}}
.bottom {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 24px;
  border-top: 1px solid #E5E5E5;
}}
.handle {{
  font-family: {FONT_STACK_MONO};
  font-size: 20px;
  font-weight: 600;
  letter-spacing: 0.12em;
  color: #111111;
}}
</style></head>
<body>
  <div class="canvas">
    <div class="photo-bg"></div>
    <div class="scrim"></div>
    <div class="top">
      <div class="badge">{html.escape(badge)}</div>
      <div class="counter">{scene_idx:02d} / {total_scenes:02d}</div>
    </div>
    <div class="center">
      <div class="step">{html.escape(step)}</div>
      <h2>{html.escape(heading)}</h2>
      <p>{html.escape(body)}</p>
    </div>
    <div class="bottom">
      <img src="{logo_uri}" alt="HRSolutionX" style="height: 36px; width: auto;" />
      <span class="handle">{html.escape(handle)}</span>
    </div>
  </div>
</body></html>"""


def render_avatar_html(svg_markup: str, light: bool = False) -> str:
    bg = (
        "background: #FFFFFF;"
        if light
        else "background: radial-gradient(circle at 30% 25%, #1E3236 0%, #111111 68%);"
    )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
{base_css()}
.canvas {{
  width: 1080px;
  height: 1080px;
  {bg}
  display: flex;
  align-items: center;
  justify-content: center;
}}
.x-wrap {{
  width: 720px;
  height: 720px;
  display: flex;
  align-items: center;
  justify-content: center;
}}
.x-wrap svg {{
  width: 100%;
  height: 100%;
  display: block;
}}
</style></head>
<body>
  <div class="canvas">
    <div class="x-wrap">{svg_markup}</div>
  </div>
</body></html>"""


def render_print_png(page, svg_markup: str, out_path: Path, size: int = 3000):
    from PIL import Image
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html_doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    * {{ margin: 0; padding: 0; }}
    html, body {{ width: {size}px; height: {size}px; background: transparent; overflow: hidden; }}
    svg {{ width: {size}px; height: {size}px; display: block; }}
    </style></head><body>{svg_markup}</body></html>"""
    page.set_viewport_size({"width": size, "height": size})
    page.set_content(html_doc, wait_until="load")
    page.screenshot(path=str(out_path), type="png", omit_background=True)
    # Stamp 300 DPI metadata for print shops
    im = Image.open(out_path)
    im.save(out_path, dpi=(300, 300))


def render_highlight_cover_html(label: str, sub: str) -> str:
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
{base_css()}
.canvas {{
  width: 1080px;
  height: 1920px;
  background: radial-gradient(circle at 50% 45%, #1B4248 0%, #111111 65%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 120px;
}}
.circle {{
  width: 680px;
  height: 680px;
  border-radius: 50%;
  border: 4px solid rgba(112, 175, 181, 0.55);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px;
  gap: 20px;
}}
.kicker {{
  font-family: {FONT_STACK_MONO};
  font-size: 24px;
  font-weight: 600;
  letter-spacing: 0.24em;
  color: #555555;
  text-transform: uppercase;
}}
.label {{
  font-family: {FONT_STACK_SERIF};
  font-size: 76px;
  font-weight: 600;
  line-height: 1.15;
  color: #FFFFFF;
}}
.bar {{
  width: 72px;
  height: 4px;
  background: #555555;
}}
</style></head>
<body>
  <div class="canvas">
    <div class="circle">
      <div class="kicker">{html.escape(sub)}</div>
      <div class="bar"></div>
      <div class="label">{html.escape(label)}</div>
    </div>
  </div>
</body></html>"""


def render_page(page, html_str: str, width: int, height: int, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    page.set_viewport_size({"width": width, "height": height})
    page.set_content(html_str, wait_until="load")
    page.screenshot(path=str(out_path), type="png")


def build_grid_preview(lang: str, posts: list, out_lang_dir: Path):
    tiles = []
    # Reverse order so newest (10) appears top-left like Instagram grid
    for post in reversed(posts):
        post_dir = f"{post['id']}_{post['format']}_{post['slug']}"
        cover_rel = (
            f"{post_dir}/01_reel_cover.png"
            if post["format"] == "reel"
            else f"{post_dir}/01_cover.png"
        )
        badge = "REEL" if post["format"] == "reel" else "CAROUSEL"
        tiles.append(
            f"""
            <div class="tile">
              <img src="{cover_rel}" alt="{html.escape(post[lang]['title'])}" />
              <span class="tag">{badge} · #{post['id']}</span>
            </div>"""
        )

    bio = (
        "Üst Düzey Yönetici Seçimi & Stratejik İK Danışmanlığı<br>C-Level işe alım, liderlik ve organizasyonel dönüşüm içgörüleri.<br><strong>Yetenek Havuzu & Raporlar ↓</strong><br><a href='https://www.hrsolutionx.com'>hrsolutionx.com</a>"
        if lang == "tr"
        else "Executive Search & Strategic HR Advisory<br>C-Level recruitment, boardroom & organizational transformation insights.<br><strong>Executive Talent Pool & Reports ↓</strong><br><a href='https://www.hrsolutionx.com/en'>hrsolutionx.com/en</a>"
    )
    html_doc = f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><title>HRSolutionX Instagram Grid Preview ({lang.upper()})</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Inter', sans-serif; background: #0E0F10; color: #FFFFFF; margin: 0; padding: 40px 20px; }}
  .phone {{ max-width: 935px; margin: 0 auto; }}
  .header {{ display: flex; gap: 36px; align-items: center; padding-bottom: 32px; border-bottom: 1px solid #26292B; margin-bottom: 24px; }}
  .avatar {{ width: 132px; height: 132px; border-radius: 50%; border: 3px solid #111111; object-fit: cover; }}
  .meta h1 {{ font-size: 24px; margin: 0 0 8px 0; font-weight: 600; }}
  .meta .name {{ font-size: 15px; color: #555555; font-weight: 600; margin-bottom: 10px; }}
  .meta .bio {{ font-size: 14px; line-height: 1.55; color: #D4D8DA; }}
  .meta a {{ color: #555555; text-decoration: none; }}
  .grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }}
  .tile {{ position: relative; aspect-ratio: 4 / 5; overflow: hidden; background: #1A1C1E; }}
  .tile img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .tag {{ position: absolute; top: 10px; right: 10px; background: rgba(17,17,17,0.78); color: #555555; font-size: 11px; font-weight: 700; letter-spacing: 0.08em; padding: 4px 9px; border-radius: 999px; }}
</style></head>
<body>
  <div class="phone">
    <div class="header">
      <img class="avatar" src="../branding/profile_avatar.png" alt="HRSolutionX" />
      <div class="meta">
        <h1>@hrsolutionx <span style="font-weight:400; color:#555555; font-size:14px;">({lang.upper()} PREVIEW)</span></h1>
        <div class="name">HRSolutionX | Executive Search &amp; Strategic HR</div>
        <div class="bio">{bio}</div>
      </div>
    </div>
    <div class="grid">
      {''.join(tiles)}
    </div>
  </div>
</body></html>"""
    (out_lang_dir / f"grid_preview_{lang}.html").write_text(html_doc, encoding="utf-8")


def write_captions_markdown(lang: str, posts: list, out_lang_dir: Path):
    lines = [
        f"# HRSolutionX Instagram Launch Package — Captions ({lang.upper()})\n",
        "Kopyala-yapıştır için hazır 10 gönderilik lansman metinleri.\n"
        if lang == "tr"
        else "Ready-to-paste 10-post launch captions and hashtags.\n",
    ]
    for post in posts:
        d = post[lang]
        folder = f"{post['id']}_{post['format']}_{post['slug']}"
        lines.append(f"## Post #{post['id']} — {post['format'].upper()} ({post['day']})")
        lines.append(f"- **Klasör / Folder:** `output/{lang}/{folder}/`")
        lines.append(f"- **Başlık / Title:** {d['title']}\n")
        lines.append("```text")
        lines.append(d["caption"])
        lines.append("```\n---\n")
    (out_lang_dir / f"captions_{lang}.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lang", choices=["tr", "en", "all"], default="all")
    parser.add_argument("--post", default=None, help="Specific post ID, e.g. 01")
    args = parser.parse_args()

    data = json.loads(POSTS_FILE.read_text(encoding="utf-8"))
    handle = data["brand"]["handle"]
    posts = data["posts"]
    if args.post:
        posts = [p for p in posts if p["id"] == args.post]

    langs = ["tr", "en"] if args.lang == "all" else [args.lang]

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(device_scale_factor=1)

        # 0. Ensure bespoke editorial backgrounds exist & load official logo
        ensure_editorial_backgrounds(page)
        logo_uri = file_to_data_uri(LOGO_FILE)
        svg_dark = LOGO_X_DARK_SVG.read_text(encoding="utf-8")
        svg_white = LOGO_X_WHITE_SVG.read_text(encoding="utf-8")

        # 1. Branding assets (Vector Avatars + 300 DPI Print PNGs + Highlight Covers)
        brand_dir = OUT_DIR / "branding"
        render_page(page, render_avatar_html(svg_white, light=False), 1080, 1080, brand_dir / "profile_avatar.png")
        render_page(page, render_avatar_html(svg_dark, light=True), 1080, 1080, brand_dir / "profile_avatar_light.png")
        render_print_png(page, svg_dark, brand_dir / "logo_x_print_dark_300dpi.png", size=3000)
        render_print_png(page, svg_white, brand_dir / "logo_x_print_white_300dpi.png", size=3000)

        highlights = {
            "tr": [
                ("yetenek_havuzu", "Yetenek Havuzu", "NDA · VIP"),
                ("c_level", "C-Level", "EXECUTIVE"),
                ("ik_yapilanma", "İK Yapılanma", "STRATEJİ"),
                ("raporlar", "Raporlar", "2026"),
                ("hakkimizda", "Hakkımızda", "HRSOLUTIONX"),
            ],
            "en": [
                ("talent_pool", "Talent Pool", "NDA · VIP"),
                ("c_level", "C-Level", "EXECUTIVE"),
                ("hr_advisory", "HR Advisory", "STRATEGY"),
                ("reports", "Reports", "2026"),
                ("about_us", "About Us", "HRSOLUTIONX"),
            ],
        }
        for lang in langs:
            for slug, label, sub in highlights[lang]:
                render_page(
                    page,
                    render_highlight_cover_html(label, sub),
                    1080,
                    1920,
                    brand_dir / f"highlights_{lang}" / f"{slug}.png",
                )

        # 2. Posts
        for lang in langs:
            out_lang_dir = OUT_DIR / lang
            out_lang_dir.mkdir(parents=True, exist_ok=True)
            swipe_label = "KAYDIR →" if lang == "tr" else "SWIPE →"

            for post in posts:
                if post.get("prebuilt") or post.get("bespoke"):
                    continue
                d = post[lang]
                bg_uri = file_to_data_uri(BG_DIR / post["bg"])
                bg_pos = post.get("bg_pos", "center")
                post_dir = out_lang_dir / f"{post['id']}_{post['format']}_{post['slug']}"

                if post["format"] == "carousel":
                    # Slide 1: Cover (1080x1350)
                    render_page(
                        page,
                        render_editorial_cover_html(
                            1080, 1350, bg_uri, logo_uri, d["badge"], d["title"], d["subtitle"], d["cta"], handle, is_reel=False, bg_pos=bg_pos, x_svg=svg_dark
                        ),
                        1080,
                        1350,
                        post_dir / "01_cover.png",
                    )
                    # Slide 2: 01 Insight split card
                    render_page(
                        page,
                        render_split_card_html(
                            bg_uri, d["slide2"]["step"], "02 / 04", d["slide2"]["heading"], d["slide2"]["body"], handle, swipe_label, bg_pos=bg_pos
                        ),
                        1080,
                        1350,
                        post_dir / "02_insight.png",
                    )
                    # Slide 3: 02 Insider tip split card
                    render_page(
                        page,
                        render_split_card_html(
                            bg_uri, d["slide3"]["step"], "03 / 04", d["slide3"]["heading"], d["slide3"]["body"], handle, swipe_label, bg_pos=bg_pos
                        ),
                        1080,
                        1350,
                        post_dir / "03_tip.png",
                    )
                    # Slide 4: 4/4 CTA Card
                    render_page(
                        page,
                        render_cta_card_html(
                            bg_uri, logo_uri, d["badge"], d["slide4"]["heading"], d["slide4"]["body"], d["slide4"]["button"], handle
                        ),
                        1080,
                        1350,
                        post_dir / "04_cta.png",
                    )
                else:
                    # Reel Cover (1080x1920)
                    render_page(
                        page,
                        render_editorial_cover_html(
                            1080, 1920, bg_uri, logo_uri, d["badge"], d["title"], d["subtitle"], d["cta"], handle, is_reel=True, bg_pos=bg_pos
                        ),
                        1080,
                        1920,
                        post_dir / "01_reel_cover.png",
                    )
                    # Reel Scene Storyboards (1080x1920) — use distinct per-scene backgrounds when provided
                    scenes = d.get("scenes", [])
                    scene_bgs = post.get("scene_bgs", [])
                    for idx, scene in enumerate(scenes, start=1):
                        s_bg_file = scene_bgs[idx - 1] if idx - 1 < len(scene_bgs) else post["bg"]
                        s_bg_uri = file_to_data_uri(BG_DIR / s_bg_file)
                        s_bg_pos = "46% 24%" if s_bg_file == "bg_room_front.jpg" else ("90% 22%" if s_bg_file == "bg_room_angled.jpg" else "center")
                        render_page(
                            page,
                            render_reel_scene_html(
                                s_bg_uri, logo_uri, d["badge"], scene["step"], scene["heading"], scene["body"], handle, idx, len(scenes), bg_pos=s_bg_pos
                            ),
                            1080,
                            1920,
                            post_dir / f"{idx + 1:02d}_scene_{idx}.png",
                        )

                print(f"[{lang.upper()}] Rendered Post #{post['id']} ({post['format']}): {post_dir.name}")

            if not args.post:
                build_grid_preview(lang, data["posts"], out_lang_dir)
                write_captions_markdown(lang, data["posts"], out_lang_dir)

        browser.close()
    print("Done! All Instagram assets rendered successfully.")


if __name__ == "__main__":
    main()
