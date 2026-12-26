#!/usr/bin/env python3
"""
HRSolutionX Bespoke Monochrome Editorial Generator (5 Distinct Archetypes)
Produces 5 visually distinct monochrome-light Instagram formats:
  - #11 (Reel): Archetype A — Swiss Executive Decision Blueprint
  - #12 (Reel): Archetype B — 20% vs 80% Iceberg / Layer Diagram
  - #13 (Reel): Archetype C — 2x2 Swiss Bento System Matrix
  - #07 (Reel): Archetype D — Confidential Board Dossier / NDA Protocol
  - #06 (Carousel): Archetype E — Monocle / HBR Framed-Photo Magazine Spread

Usage:
  python3 instagram/generate_bespoke.py
  python3 instagram/generate_bespoke.py --post 11
"""

import argparse
import base64
import html
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "output" / "tr"
BG_DIR = ROOT / "backgrounds"
AUDIO_DIR = ROOT / "audio"
SPIN_X_PNG = ROOT / "output" / "branding" / "logo_x_print_dark_300dpi.png"

SERIF = "'Playfair Display', 'Georgia', 'Baskerville', serif"
SANS = "'Inter', 'Avenir Next', 'Helvetica Neue', -apple-system, sans-serif"
MONO = "'JetBrains Mono', 'SF Mono', 'Menlo', monospace"

GOOGLE_FONTS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Playfair+Display:ital,wght@0,500;0,600;0,700;1,500&display=swap" rel="stylesheet">
"""

X_SVG = """
<svg viewBox="0 0 100 100" width="64" height="64" xmlns="http://www.w3.org/2000/svg">
  <line x1="18" y1="18" x2="82" y2="82" stroke="#111111" stroke-width="8.5" stroke-linecap="square"/>
  <line x1="82" y1="18" x2="18" y2="82" stroke="#111111" stroke-width="3.5" stroke-linecap="square"/>
</svg>
"""


def get_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("ffmpeg not found. Install ffmpeg or `pip install imageio-ffmpeg`.")


def file_to_data_uri(path: Path) -> str:
    if not path.exists():
        return ""
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def render_html(page, html_str: str, width: int, height: int, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    page.set_viewport_size({"width": width, "height": height})
    page.set_content(html_str, wait_until="load")
    page.evaluate("() => document.fonts.ready")
    page.wait_for_timeout(120)
    page.screenshot(path=str(out_path), type="png")


def build_reel_mp4(ffmpeg: str, frame_paths: list[Path], out_mp4: Path, audio_path: Path, durations: list[float], fade: float = 0.55):
    fps = 30
    inputs = []
    for img, dur in zip(frame_paths, durations):
        inputs += ["-loop", "1", "-t", f"{dur:.2f}", "-i", str(img)]

    has_music = audio_path.exists()
    has_spin_x = SPIN_X_PNG.exists()
    total_dur = sum(durations) - fade * (len(frame_paths) - 1)

    if has_music:
        for _ in range(3):
            inputs += ["-i", str(audio_path)]
    else:
        inputs += ["-f", "lavfi", "-t", f"{total_dur:.2f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]

    if has_spin_x:
        inputs += ["-loop", "1", "-t", f"{total_dur:.2f}", "-i", str(SPIN_X_PNG)]

    filters = []
    for i in range(len(frame_paths)):
        filters.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"fps={fps},format=yuv420p,setsar=1[v{i}]"
        )

    transitions = ["fade", "smoothleft", "fade", "smoothleft"]
    prev = "v0"
    offset = durations[0] - fade
    for i in range(1, len(frames := frame_paths)):
        out_lbl = f"xf{i}" if i < len(frames) - 1 else "vbase"
        tr = transitions[(i - 1) % len(transitions)]
        filters.append(f"[{prev}][v{i}]xfade=transition={tr}:duration={fade:.2f}:offset={offset:.2f}[{out_lbl}]")
        prev = out_lbl
        if i < len(frames) - 1:
            offset += durations[i] - fade

    audio_idx = len(frame_paths)
    if has_spin_x:
        x_idx = audio_idx + (3 if has_music else 1)
        filters.append(
            f"[{x_idx}:v]format=rgba,scale=88:88,"
            f"colorchannelmixer=aa=0.88,"
            f"rotate=2*PI*t/14:c=none:ow=88:oh=88[xspin]"
        )
        filters.append("[vbase][xspin]overlay=x=905:y=95:shortest=1,format=yuv420p[vout]")
    else:
        filters.append("[vbase]format=yuv420p[vout]")

    if has_music:
        a0, a1, a2 = audio_idx, audio_idx + 1, audio_idx + 2
        filters.append(
            f"[{a0}:a][{a1}:a]acrossfade=d=1.5:c1=qsin:c2=qsin[ax1];"
            f"[ax1][{a2}:a]acrossfade=d=1.5:c1=qsin:c2=qsin[aloop];"
            f"[aloop]atrim=0:{total_dur:.2f},afade=t=in:st=0:d=0.7,"
            f"afade=t=out:st={max(0, total_dur - 1.5):.2f}:d=1.5,volume=0.85[aout]"
        )
    else:
        filters.append(f"[{audio_idx}:a]atrim=0:{total_dur:.2f}[aout]")

    cmd = [
        ffmpeg, "-y", "-loglevel", "error",
        *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", "-shortest",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"  [MP4] {out_mp4.relative_to(ROOT)} ({size_mb:.2f} MB, {total_dur:.1f}s)")


def emblem_box_html(show_static_x: bool, border_color: str = "#D8D5CE", bg: str = "#FFFFFF") -> str:
    inner = X_SVG if show_static_x else ""
    return f"""
    <div style="position:absolute; top:84px; right:76px; width:110px; height:110px;
                border:1.5px solid {border_color}; background:{bg};
                display:flex; align-items:center; justify-content:center; z-index:20;">
      {inner}
    </div>
    """


def base_shell(width: int, height: int, extra_css: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
{GOOGLE_FONTS}
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px; height: {height}px; overflow: hidden;
    font-family: {SANS}; color: #111111; background: #FFFFFF;
    -webkit-font-smoothing: antialiased;
  }}
  {extra_css}
</style>
</head>
<body>
{body}
</body>
</html>"""


# ==============================================================================
# ARCHETYPE A: Post #11 — Swiss Executive Decision Blueprint
# ==============================================================================
def post11_html(frame_idx: int, show_static_x: bool) -> str:
    css = """
    .canvas {
      position: relative; width: 1080px; height: 1920px;
      background-color: #F8F7F3;
      background-image:
        linear-gradient(to right, #ECEAE4 1px, transparent 1px),
        linear-gradient(to bottom, #ECEAE4 1px, transparent 1px);
      background-size: 72px 72px;
      padding: 84px 76px 110px 76px;
      display: flex; flex-direction: column; justify-content: space-between;
    }
    .masthead {
      padding-right: 140px; border-bottom: 2px solid #111111; padding-bottom: 24px;
      display: flex; justify-content: space-between; align-items: flex-end;
    }
    .brand { font-family: """ + MONO + """; font-size: 21px; letter-spacing: 2.2px; font-weight: 600; color: #111111; }
    .meta { font-family: """ + MONO + """; font-size: 18px; letter-spacing: 1.5px; color: #5A5A58; }
    .footer {
      border-top: 1.5px solid #D8D5CE; padding-top: 26px;
      display: flex; justify-content: space-between; align-items: center;
      font-family: """ + SANS + """; font-size: 22px; color: #5A5A58;
    }
    .footer strong { color: #111111; font-weight: 600; }
    """
    masthead = """
    <div class="masthead">
      <div>
        <div class="brand">HRSOLUTIONX BRIEF · NO. 11</div>
        <div class="meta" style="margin-top:8px;">YÖNETİM KURULU NOTU · KARAR MİMARİSİ</div>
      </div>
    </div>
    """
    footer = """
    <div class="footer">
      <span>Yönetim Danışmanlığı · Kurumsal Yönetişim · Stratejik İK</span>
      <strong>hrsolutionx.com</strong>
    </div>
    """

    if frame_idx == 0:
        center = f"""
        <div style="flex:1; display:flex; flex-direction:column; justify-content:center; gap:52px;">
          <div>
            <div style="font-family:{MONO}; font-size:20px; letter-spacing:2px; color:#5A5A58; margin-bottom:22px;">
              01 / KARAR ÇERÇEVESİ
            </div>
            <h1 style="font-family:{SERIF}; font-size:94px; line-height:1.05; font-weight:700; letter-spacing:-1.5px;">
              Stratejiyi<br>Taşıyacak Lider
            </h1>
            <p style="font-size:32px; line-height:1.45; color:#4A4A48; margin-top:28px; max-width:860px;">
              Kritik bir pozisyonda belirleyici olan hız değil; kurumun mevcut stratejik evresini ileri taşıyacak yetkinlik mimarisidir.
            </p>
          </div>

          <div style="display:grid; grid-template-columns:1fr 1fr; gap:24px;">
            <div style="background:#FFFFFF; border:1.5px solid #D8D5CE; padding:38px 34px; display:flex; flex-direction:column; justify-content:space-between; min-height:380px;">
              <div>
                <div style="font-family:{MONO}; font-size:18px; letter-spacing:1.8px; color:#777774; margin-bottom:18px;">
                  ✕ YANLIŞ SORU
                </div>
                <div style="font-family:{SERIF}; font-size:38px; line-height:1.25; color:#5A5A58; text-decoration:line-through; text-decoration-thickness:2px;">
                  “Pozisyonu en hızlı kim doldurur?”
                </div>
              </div>
              <div style="font-size:22px; line-height:1.45; color:#777774; border-top:1px solid #ECEAE4; padding-top:20px;">
                Kısa vadeli hız odağı, stratejik uyumsuzluk riskini büyütür.
              </div>
            </div>

            <div style="background:#111111; color:#FFFFFF; border:1.5px solid #111111; padding:38px 34px; display:flex; flex-direction:column; justify-content:space-between; min-height:380px;">
              <div>
                <div style="font-family:{MONO}; font-size:18px; letter-spacing:1.8px; color:#B8B6B0; margin-bottom:18px;">
                  ✓ STRATEJİK SORU
                </div>
                <div style="font-family:{SERIF}; font-size:38px; line-height:1.25; color:#FFFFFF; font-weight:600;">
                  “Bu dönemin stratejisini hangi yetkinlik taşır?”
                </div>
              </div>
              <div style="font-size:22px; line-height:1.45; color:#D8D5CE; border-top:1px solid #2E2E2E; padding-top:20px;">
                Dönem ihtiyaçlarına göre kalibre edilmiş liderlik modeli.
              </div>
            </div>
          </div>
        </div>
        """
    elif frame_idx == 1:
        bars = [
            ("01", "Stratejik Hedeflerde Gecikme", "88%", "88%", "Büyüme ve dönüşüm takviminde çeyreklik sapmalar."),
            ("02", "Ekip İçi Güven Kaybı", "94%", "94%", "Kilit yöneticilerde yön belirsizliği ve motivasyon erozyonu."),
            ("03", "Kurum Kültüründe Aşınma", "96%", "96%", "Karar alma normlarının ve organizasyonel bütünlüğün zayıflaması."),
        ]
        rows = ""
        for num, label, pct, w, desc in bars:
            rows += f"""
            <div style="background:#FFFFFF; border:1.5px solid #D8D5CE; padding:36px 38px;">
              <div style="display:flex; justify-content:space-between; align-items:baseline; margin-bottom:14px;">
                <div style="font-family:{MONO}; font-size:19px; letter-spacing:1.5px; color:#5A5A58;">{num} / ETKİ ALANI</div>
                <div style="font-family:{MONO}; font-size:24px; font-weight:600; color:#111111;">{pct} RİSK</div>
              </div>
              <div style="font-family:{SERIF}; font-size:40px; font-weight:600; margin-bottom:18px;">{label}</div>
              <div style="width:100%; height:14px; background:#EFECE6; margin-bottom:18px;">
                <div style="width:{w}; height:14px; background:#111111;"></div>
              </div>
              <div style="font-size:24px; line-height:1.45; color:#5A5A58;">{desc}</div>
            </div>
            """
        center = f"""
        <div style="flex:1; display:flex; flex-direction:column; justify-content:center; gap:36px;">
          <div>
            <div style="font-family:{MONO}; font-size:20px; letter-spacing:2px; color:#5A5A58; margin-bottom:16px;">
              02 / KURUMSAL MALİYET ANALİZİ
            </div>
            <h2 style="font-family:{SERIF}; font-size:66px; line-height:1.1; font-weight:700;">
              Yanlış Liderlik Tercihinin 3 Görünmeyen Bedeli
            </h2>
          </div>
          <div style="display:flex; flex-direction:column; gap:24px;">
            {rows}
          </div>
        </div>
        """
    elif frame_idx == 2:
        center = f"""
        <div style="flex:1; display:flex; flex-direction:column; justify-content:center;">
          <div style="background:#FFFFFF; border:1.5px solid #D8D5CE; padding:72px 64px; position:relative;">
            <div style="font-family:{SERIF}; font-size:220px; line-height:0.6; color:#E5E2DA; position:absolute; top:56px; left:48px;">“</div>
            <div style="border-left:6px solid #111111; padding-left:44px; position:relative; z-index:2; margin-top:48px;">
              <div style="font-family:{MONO}; font-size:20px; letter-spacing:2px; color:#5A5A58; margin-bottom:28px;">
                03 / YÖNETİŞİM İLKESİ
              </div>
              <blockquote style="font-family:{SERIF}; font-size:58px; line-height:1.25; font-weight:600; color:#111111;">
                Kritik bir pozisyonda mesele hız değil; şirketin bulunduğu evreyi ileri taşıyacak liderlik mimarisidir.
              </blockquote>
              <div style="margin-top:44px; font-size:26px; line-height:1.5; color:#5A5A58;">
                Üst yönetim kadrosunun kalitesi, bilançodan önce kurumun karar hızını ve kültürel dayanıklılığını belirler.
              </div>
            </div>
          </div>
        </div>
        """
    else:
        center = f"""
        <div style="flex:1; display:flex; flex-direction:column; justify-content:center; align-items:center;">
          <div style="width:100%; background:#111111; color:#FFFFFF; padding:88px 68px; text-align:center;">
            <div style="font-family:{MONO}; font-size:20px; letter-spacing:3px; color:#B8B6B0; margin-bottom:28px;">
              HRSOLUTIONX · STRATEJİK İK DANIŞMANLIĞI
            </div>
            <div style="font-family:{SERIF}; font-size:68px; font-weight:700; line-height:1.12; margin-bottom:36px;">
              HR SOLUTION X
            </div>
            <div style="width:96px; height:2px; background:#FFFFFF; margin:0 auto 40px auto;"></div>
            <div style="font-size:28px; line-height:1.65; color:#E5E2DA; margin-bottom:48px;">
              Liderlik Değerlendirme<br>
              Kurumsal Yönetişim &amp; Halefiyet<br>
              Stratejik İK Sistem Tasarımı
            </div>
            <div style="display:inline-block; border:1.5px solid #FFFFFF; padding:18px 40px; font-family:{MONO}; font-size:24px; letter-spacing:2px;">
              hrsolutionx.com
            </div>
          </div>
        </div>
        """

    body = f'<div class="canvas">{emblem_box_html(show_static_x)}{masthead}{center}{footer}</div>'
    return base_shell(1080, 1920, css, body)


# ==============================================================================
# ARCHETYPE B: Post #12 — 20% vs 80% Iceberg / Layer Diagram
# ==============================================================================
def post12_html(frame_idx: int, show_static_x: bool) -> str:
    css = """
    .frame {
      position: relative; width: 1080px; height: 1920px;
      background: #FFFFFF; padding: 48px;
    }
    .inner {
      position: relative; width: 100%; height: 100%;
      border: 2px solid #111111;
      padding: 64px 56px 56px 56px;
      display: flex; flex-direction: column; justify-content: space-between;
    }
    .topbar {
      padding-right: 130px;
      display: flex; justify-content: space-between; align-items: center;
      border-bottom: 1.5px solid #D8D5CE; padding-bottom: 22px;
    }
    .footer {
      border-top: 1.5px solid #D8D5CE; padding-top: 22px;
      display: flex; justify-content: space-between; align-items: center;
      font-size: 21px; color: #5A5A58;
    }
    """
    # Emblem sits inside the 48px frame cleanly at top:84 right:76 (global coords)
    topbar = f"""
    <div class="topbar">
      <span style="font-family:{MONO}; font-size:19px; letter-spacing:2px; font-weight:600;">MODEL · LİDERLİK DERİNLİĞİ</span>
      <span style="font-family:{MONO}; font-size:18px; color:#5A5A58;">12 / 04</span>
    </div>
    """
    footer = """
    <div class="footer">
      <span>Yönetim Danışmanlığı · Kurumsal Yönetişim · Stratejik İK</span>
      <strong style="color:#111111;">hrsolutionx.com</strong>
    </div>
    """

    if frame_idx == 0:
        center = f"""
        <div style="flex:1; display:flex; flex-direction:column; justify-content:center; gap:36px;">
          <div>
            <h1 style="font-family:{SERIF}; font-size:74px; line-height:1.08; font-weight:700;">
              Üst Düzey Liderlikte<br>Görünmeyen Kriterler
            </h1>
            <p style="font-size:28px; line-height:1.45; color:#5A5A58; margin-top:20px;">
              Deneyim ve teknik yetkinlik başlangıçtır; kalıcı başarıyı özgeçmişte yazmayan katman belirler.
            </p>
          </div>

          <div style="border:1.5px solid #111111; display:flex; flex-direction:column;">
            <!-- Upper 20% -->
            <div style="background:#F7F6F2; padding:38px 40px;">
              <div style="display:flex; justify-content:space-between; align-items:baseline; margin-bottom:16px;">
                <span style="font-family:{MONO}; font-size:20px; font-weight:600; letter-spacing:1.5px;">%20 · ÖZGEÇMİŞTE GÖRÜNEN</span>
                <span style="font-family:{MONO}; font-size:18px; color:#5A5A58;">BAŞLANGIÇ EŞİĞİ</span>
              </div>
              <div style="font-size:28px; line-height:1.5; color:#333331;">
                Geçmiş Unvanlar · Teknik Deneyim · Sektör Kıdemi
              </div>
            </div>

            <!-- Axis Divider -->
            <div style="position:relative; height:4px; background:#111111; display:flex; align-items:center; justify-content:center;">
              <div style="background:#FFFFFF; border:2px solid #111111; padding:8px 26px; font-family:{MONO}; font-size:17px; letter-spacing:2px; font-weight:600;">
                KARAR EŞİĞİ
              </div>
            </div>

            <!-- Lower 80% -->
            <div style="background:#141414; color:#FFFFFF; padding:52px 40px; display:flex; flex-direction:column; gap:26px;">
              <div style="display:flex; justify-content:space-between; align-items:baseline;">
                <span style="font-family:{MONO}; font-size:20px; font-weight:600; letter-spacing:1.5px; color:#D8D5CE;">%80 · BAŞARIYI BELİRLEYEN YETKİNLİKLER</span>
              </div>
              <div style="display:flex; flex-direction:column; gap:18px;">
                <div style="border-left:3px solid #FFFFFF; padding-left:22px;">
                  <div style="font-family:{MONO}; font-size:17px; color:#B8B6B0;">01 / ADAPTASYON</div>
                  <div style="font-family:{SERIF}; font-size:34px; font-weight:600; margin-top:4px;">Belirsizlik ve Değişim Yönetimi</div>
                </div>
                <div style="border-left:3px solid #FFFFFF; padding-left:22px;">
                  <div style="font-family:{MONO}; font-size:17px; color:#B8B6B0;">02 / UYUM</div>
                  <div style="font-family:{SERIF}; font-size:34px; font-weight:600; margin-top:4px;">Kurum Kültürü ve Değerlerle Uyum</div>
                </div>
                <div style="border-left:3px solid #FFFFFF; padding-left:22px;">
                  <div style="font-family:{MONO}; font-size:17px; color:#B8B6B0;">03 / HİZALAMA</div>
                  <div style="font-family:{SERIF}; font-size:34px; font-weight:600; margin-top:4px;">Ekipleri Ortak Hedef Etrafında Birleştirme</div>
                </div>
              </div>
            </div>
          </div>
        </div>
        """
    else:
        layers = [
            ("01", "BELİRSİZLİK VE DEĞİŞİM", "Belirsizlik Dönemlerini Yönetebilme Becerisi",
             "Kriz, büyüme veya yeniden yapılanma anlarında netlik üretebilmek; sadece öngörülebilir ortamlarda değil, yüksek belirsizlikte de karar kalitesini korumaktır."),
            ("02", "KURUM KÜLTÜRÜ UYUMU", "Kurum Kültürü ve Değerleriyle Uyum",
             "Liderin karar alma refleksi, şeffaflık anlayışı ve iletişim tonu kurumun yazılı olmayan değerleriyle örtüşmediğinde en güçlü teknik birikim dahi sonuç üretmez."),
            ("03", "ORTAK HEDEF LİDERLİĞİ", "Ekipleri Ortak Hedef Etrafında Birleştirmek",
             "Farklı fonksiyonları kendi ajandalarının ötesinde tek bir kurumsal strateji etrafında hizalamak, sürdürülebilir icra gücünün temel ölçütüdür."),
        ]
        idx = frame_idx - 1
        num, tag, title, desc = layers[idx]
        pills = ""
        for i, (n, _, _, _) in enumerate(layers):
            active = (i == idx)
            bg = "#111111" if active else "#F7F6F2"
            fg = "#FFFFFF" if active else "#5A5A58"
            pills += f'<div style="flex:1; background:{bg}; color:{fg}; border:1.5px solid #111111; padding:16px; text-align:center; font-family:{MONO}; font-size:18px; font-weight:600;">KATMAN {n}</div>'

        closing_note = ""
        if idx == 2:
            closing_note = f"""
            <div style="background:#111111; color:#FFFFFF; padding:34px 36px; margin-top:24px;">
              <div style="font-family:{MONO}; font-size:18px; letter-spacing:1.5px; color:#B8B6B0; margin-bottom:10px;">DEĞERLENDİRME YAKLAŞIMI</div>
              <div style="font-size:26px; line-height:1.45;">Yapılandırılmış Mülakat &amp; Çok Boyutlu Yetkinlik Değerlendirmesi · <strong>hrsolutionx.com</strong></div>
            </div>
            """

        center = f"""
        <div style="flex:1; display:flex; flex-direction:column; justify-content:center; gap:36px;">
          <div style="display:flex; gap:14px;">{pills}</div>
          <div style="background:#F7F6F2; border:1.5px solid #111111; padding:64px 52px;">
            <div style="font-family:{MONO}; font-size:22px; letter-spacing:2px; color:#5A5A58; margin-bottom:20px;">
              %80 KATMAN · {num} / {tag}
            </div>
            <h2 style="font-family:{SERIF}; font-size:62px; line-height:1.12; font-weight:700; margin-bottom:32px;">
              {title}
            </h2>
            <div style="width:84px; height:3px; background:#111111; margin-bottom:32px;"></div>
            <p style="font-size:32px; line-height:1.55; color:#333331;">
              {desc}
            </p>
          </div>
          {closing_note}
        </div>
        """

    body = f'<div class="frame">{emblem_box_html(show_static_x, border_color="#111111")}<div class="inner">{topbar}{center}{footer}</div></div>'
    return base_shell(1080, 1920, css, body)


# ==============================================================================
# ARCHETYPE C: Post #13 — 2x2 Swiss Bento System Matrix
# ==============================================================================
def post13_html(frame_idx: int, show_static_x: bool) -> str:
    css = """
    .canvas {
      position: relative; width: 1080px; height: 1920px;
      background: #F5F3EE; padding: 84px 76px 100px 76px;
      display: flex; flex-direction: column; justify-content: space-between;
    }
    .header { padding-right: 140px; }
    .footer {
      border-top: 1.5px solid #D8D5CE; padding-top: 24px;
      display: flex; justify-content: space-between; align-items: center;
      font-size: 22px; color: #5A5A58;
    }
    """
    quads = [
        ("01", "Üst Yönetim Sahipliği", "Sistemin yalnızca İK tarafından değil, tüm yöneticiler tarafından sahiplenilmesi."),
        ("02", "Performans–Kariyer–Ücret Bağı", "Performans, kariyer ve ücret kararlarının tutarlı biçimde bağlantılı olması."),
        ("03", "Şeffaf ve Adil Çerçeve", "Çalışanlar için anlaşılır, öngörülebilir ve adil ölçütler sunulması."),
        ("04", "Stratejik Gözden Geçirme", "Şirket stratejisi ve büyüme hedefleriyle uyumlu düzenli revizyon."),
    ]
    active_idx = None if frame_idx == 0 else frame_idx - 1

    cards_html = ""
    for i, (num, title, desc) in enumerate(quads):
        is_active = (active_idx == i)
        bg = "#111111" if is_active else "#FFFFFF"
        fg = "#FFFFFF" if is_active else "#111111"
        sub_fg = "#D8D5CE" if is_active else "#5A5A58"
        border = "#111111" if is_active else "#D8D5CE"
        cards_html += f"""
        <div style="background:{bg}; color:{fg}; border:1.5px solid {border}; padding:44px 36px;
                    display:flex; flex-direction:column; justify-content:space-between; min-height:430px;">
          <div>
            <div style="font-family:{MONO}; font-size:20px; letter-spacing:2px; color:{sub_fg}; margin-bottom:20px;">
              UNSUR {num}
            </div>
            <div style="font-family:{SERIF}; font-size:38px; line-height:1.2; font-weight:700;">
              {title}
            </div>
          </div>
          <div style="font-size:24px; line-height:1.45; color:{sub_fg}; border-top:1px solid {('#2D2D2D' if is_active else '#ECEAE4')}; padding-top:20px;">
            {desc}
          </div>
        </div>
        """

    subtitle_text = (
        "Tasarım kadar belirleyici olan şey, sistemin organizasyon içinde nasıl benimsendiğidir."
        if frame_idx == 0
        else f"Odak {quads[active_idx][0]} / 04 · {quads[active_idx][1]}"
    )

    body = f"""
    <div class="canvas">
      {emblem_box_html(show_static_x)}
      <div class="header">
        <div style="font-family:{MONO}; font-size:19px; letter-spacing:2px; color:#5A5A58; margin-bottom:16px;">
          SİSTEM MİMARİSİ · 2×2 MATRİS
        </div>
        <h1 style="font-family:{SERIF}; font-size:68px; line-height:1.08; font-weight:700;">
          İK Sistemlerini Sürdürülebilir Kılan 4 Unsur
        </h1>
        <p style="font-size:27px; line-height:1.45; color:#5A5A58; margin-top:20px;">
          {subtitle_text}
        </p>
      </div>

      <div style="position:relative; display:grid; grid-template-columns:1fr 1fr; gap:20px; margin:20px 0;">
        {cards_html}
        <div style="position:absolute; top:50%; left:50%; transform:translate(-50%, -50%);
                    width:92px; height:92px; border-radius:50%; background:#111111; color:#FFFFFF;
                    border:4px solid #F5F3EE; display:flex; align-items:center; justify-content:center;
                    font-family:{MONO}; font-size:26px; font-weight:600; z-index:10;">
          X
        </div>
      </div>

      <div class="footer">
        <span>Yönetim Danışmanlığı · Kurumsal Yönetişim · Stratejik İK</span>
        <strong style="color:#111111;">hrsolutionx.com</strong>
      </div>
    </div>
    """
    return base_shell(1080, 1920, css, body)


# ==============================================================================
# ARCHETYPE D: Post #07 — Confidential Board Dossier / NDA Protocol
# ==============================================================================
def post07_html(frame_idx: int, show_static_x: bool) -> str:
    css = """
    .canvas {
      position: relative; width: 1080px; height: 1920px;
      background: #F7F6F2; padding: 84px 76px 100px 76px;
      display: flex; flex-direction: column; justify-content: space-between;
    }
    .dossier-top {
      padding-right: 140px; border-top: 4px solid #111111; border-bottom: 1.5px solid #111111;
      padding-top: 20px; padding-bottom: 20px;
      display: flex; justify-content: space-between; align-items: center;
      font-family: """ + MONO + """; font-size: 18px; letter-spacing: 1.5px;
    }
    .footer {
      border-top: 1.5px solid #D8D5CE; padding-top: 24px;
      display: flex; justify-content: space-between; align-items: center;
      font-size: 22px; color: #5A5A58;
    }
    """
    topbar = """
    <div class="dossier-top">
      <span>DOSYA NO: HRX-2026/NDA</span>
      <span>YÖNETİM KURULU PROTOKOLÜ</span>
    </div>
    """
    footer = """
    <div class="footer">
      <span>Yönetim Danışmanlığı · Kurumsal Yönetişim · Stratejik İK</span>
      <strong style="color:#111111;">hrsolutionx.com</strong>
    </div>
    """

    if frame_idx == 0:
        center = f"""
        <div style="flex:1; display:flex; flex-direction:column; justify-content:center; gap:44px;">
          <div>
            <div style="display:inline-block; border:2px solid #111111; padding:10px 22px;
                        font-family:{MONO}; font-size:20px; font-weight:600; letter-spacing:2.5px; margin-bottom:28px;">
              NDA KORUMALI · GİZLİ
            </div>
            <h1 style="font-family:{SERIF}; font-size:78px; line-height:1.08; font-weight:700;">
              Organizasyonel Dönüşümde NDA Neden Kritik?
            </h1>
            <p style="font-size:30px; line-height:1.45; color:#5A5A58; margin-top:24px;">
              Üst yönetim ve organizasyon tasarımında gizlilik, stratejik güvenin temelidir.
            </p>
          </div>

          <div style="background:#FFFFFF; border:1.5px solid #111111; padding:42px 40px;">
            <div style="font-family:{MONO}; font-size:18px; letter-spacing:1.8px; color:#5A5A58; margin-bottom:26px; border-bottom:1px solid #ECEAE4; padding-bottom:14px;">
              KORUNAN KURUMSAL VERİ KATMANLARI
            </div>
            <div style="display:flex; flex-direction:column; gap:24px; font-family:{MONO}; font-size:23px;">
              <div style="display:flex; justify-content:space-between; align-items:center;">
                <span style="font-weight:600;">01 · ÜCRET BANTLARI</span>
                <span style="background:#111111; color:#111111; padding:4px 18px; letter-spacing:2px;">████████████</span>
              </div>
              <div style="display:flex; justify-content:space-between; align-items:center;">
                <span style="font-weight:600;">02 · RACI MATRİSLERİ</span>
                <span style="background:#111111; color:#111111; padding:4px 18px; letter-spacing:2px;">██████████</span>
              </div>
              <div style="display:flex; justify-content:space-between; align-items:center;">
                <span style="font-weight:600;">03 · HALEFİYET PLANI</span>
                <span style="background:#111111; color:#111111; padding:4px 18px; letter-spacing:2px;">██████████████</span>
              </div>
            </div>
          </div>
        </div>
        """
    else:
        clauses = [
            ("PROTOKOL 01", "VERİ GİZLİLİĞİ", "Ücret Bantları ve RACI Matrisleri",
             "Organizasyon şemaları, ücretlendirme mimarisi ve rol dağılımları rekabet açısından kritik kurumsal verilerdir."),
            ("PROTOKOL 02", "KURUL GÜNDEMİ", "Yeniden Yapılanma ve Halefiyet",
             "Yönetim kurulu düzeyindeki dönüşüm ve halefiyet planlamaları yalnızca yetkili paydaşlarla paylaşılmalıdır."),
            ("PROTOKOL 03", "YÖNETİŞİM STANDARDI", "Çift Taraflı Sözleşmesel Güvence",
             "Her danışmanlık süreci, çift taraflı gizlilik sözleşmesi (NDA) ve net veri koruma protokolleriyle yürütülür."),
        ]
        p_num, p_tag, p_title, p_desc = clauses[frame_idx - 1]
        center = f"""
        <div style="flex:1; display:flex; flex-direction:column; justify-content:center; gap:32px;">
          <div style="background:#FFFFFF; border:1.5px solid #111111; padding:64px 54px;">
            <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1.5px solid #111111; padding-bottom:22px; margin-bottom:36px;">
              <span style="font-family:{MONO}; font-size:21px; font-weight:600; letter-spacing:2px;">{p_num}</span>
              <span style="font-family:{MONO}; font-size:19px; color:#5A5A58;">{p_tag}</span>
            </div>
            <h2 style="font-family:{SERIF}; font-size:62px; line-height:1.12; font-weight:700; margin-bottom:32px;">
              {p_title}
            </h2>
            <p style="font-size:33px; line-height:1.55; color:#333331;">
              {p_desc}
            </p>
          </div>
          <div style="background:#111111; color:#FFFFFF; padding:26px 36px; display:flex; justify-content:space-between; align-items:center; font-family:{MONO}; font-size:20px;">
            <span>GİZLİLİK STANDARTLARI · BİODA</span>
            <span>→</span>
          </div>
        </div>
        """

    body = f'<div class="canvas">{emblem_box_html(show_static_x)}{topbar}{center}{footer}</div>'
    return base_shell(1080, 1920, css, body)


# ==============================================================================
# ARCHETYPE E: Post #06 — Monocle / HBR Magazine Carousel (1080x1350)
# ==============================================================================
def post06_slide_html(slide_idx: int, photo_uri: str) -> str:
    css = """
    .canvas {
      position: relative; width: 1080px; height: 1350px;
      background: #FFFFFF; padding: 48px;
      display: flex; flex-direction: column; justify-content: space-between;
    }
    .footer {
      border-top: 1.5px solid #D8D5CE; padding-top: 22px;
      display: flex; justify-content: space-between; align-items: center;
      font-size: 20px; color: #5A5A58;
    }
    """
    footer = f"""
    <div class="footer">
      <span><strong>@hrsolutionx</strong> · Yönetim Danışmanlığı · Stratejik İK</span>
      <span style="font-family:{MONO}; font-size:18px;">0{slide_idx + 1} / 04</span>
    </div>
    """

    if slide_idx == 0:
        body = f"""
        <div class="canvas">
          <div style="width:100%; height:640px; border:1.5px solid #111111; overflow:hidden; position:relative;">
            <img src="{photo_uri}" style="width:100%; height:100%; object-fit:cover; filter:grayscale(100%) contrast(1.06);" />
            <div style="position:absolute; top:24px; left:24px; background:#FFFFFF; border:1.5px solid #111111;
                        padding:10px 20px; font-family:{MONO}; font-size:17px; letter-spacing:2px; font-weight:600;">
              STRATEJİK İK · DOSYA 06
            </div>
          </div>

          <div style="flex:1; display:flex; flex-direction:column; justify-content:center; padding:18px 0;">
            <h1 style="font-family:{SERIF}; font-size:66px; line-height:1.08; font-weight:700; margin-bottom:20px;">
              Kurumsal Çeviklikte<br>İK'nın Dönüştürücü Rolü
            </h1>
            <div style="display:flex; justify-content:space-between; align-items:flex-end; gap:24px;">
              <p style="font-size:26px; line-height:1.45; color:#5A5A58; max-width:640px;">
                Hantal yıllık süreçlerden hızlı, ölçülebilir ve tutarlı organizasyonlara geçiş rehberi.
              </p>
              <div style="background:#111111; color:#FFFFFF; padding:18px 34px; border-radius:999px;
                          font-family:{MONO}; font-size:19px; letter-spacing:1.5px; white-space:nowrap;">
                KAYDIR →
              </div>
            </div>
          </div>
          {footer}
        </div>
        """
    elif slide_idx in (1, 2):
        if slide_idx == 1:
            roman, tag, title, quote, tip = (
                "I.",
                "01 · NEDEN ÖNEMLİ?",
                "Çevik İK Nedir?",
                "Yıllık performans bürokrasisi yerine hızlı geribildirim döngüleri ve iş çıktısı odaklı esnek yapı kurmaktır.",
                "Pazar koşulları çeyrekler içinde değişirken, yılda bir güncellenen İK sistemleri kurumun karar hızını düşürür."
            )
        else:
            roman, tag, title, quote, tip = (
                "II.",
                "02 · İÇERİDEN İPUCU",
                "Önce Karar Hızını Ölçün",
                "Dönüşüme unvanları değiştirerek değil, kritik bir kararın kaç onay kademesinden geçtiğini sadeleştirerek başlayın.",
                "Çeviklik bir yazılım projesi değil; liderlik, yetki devri ve RACI mimarisi tasarımıdır."
            )
        body = f"""
        <div class="canvas" style="background:#F7F6F2; padding:64px;">
          <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:2px solid #111111; padding-bottom:20px;">
            <span style="font-family:{MONO}; font-size:19px; letter-spacing:2px; font-weight:600;">{tag}</span>
            <span style="font-family:{MONO}; font-size:18px; color:#5A5A58;">KURUMSAL ÇEVİKLİK</span>
          </div>

          <div style="flex:1; display:grid; grid-template-columns:220px 1fr; gap:44px; align-items:center; padding:32px 0;">
            <div style="font-family:{SERIF}; font-size:170px; font-weight:700; line-height:1; color:#111111; border-right:1.5px solid #D8D5CE; padding-right:24px;">
              {roman}
            </div>
            <div style="display:flex; flex-direction:column; gap:28px;">
              <h2 style="font-family:{SERIF}; font-size:56px; line-height:1.12; font-weight:700;">
                {title}
              </h2>
              <p style="font-size:30px; line-height:1.5; color:#222220;">
                {quote}
              </p>
              <div style="background:#FFFFFF; border:1.5px solid #111111; padding:28px 30px; font-size:24px; line-height:1.5; color:#5A5A58;">
                <strong style="color:#111111;">Analitik Not:</strong> {tip}
              </div>
            </div>
          </div>
          {footer}
        </div>
        """
    else:
        body = f"""
        <div class="canvas" style="background:#F7F6F2; padding:64px;">
          <div style="border:2px solid #111111; background:#FFFFFF; flex:1; margin-bottom:28px;
                      padding:72px 64px; display:flex; flex-direction:column; justify-content:center; align-items:center; text-align:center;">
            <div style="font-family:{MONO}; font-size:20px; letter-spacing:2.5px; color:#5A5A58; margin-bottom:28px;">
              HRSOLUTIONX · MAKALE SERİSİ
            </div>
            <h2 style="font-family:{SERIF}; font-size:62px; line-height:1.12; font-weight:700; margin-bottom:28px;">
              Organizasyonel Dönüşüm Rehberi
            </h2>
            <p style="font-size:28px; line-height:1.55; color:#5A5A58; max-width:720px; margin-bottom:44px;">
              Kurumsal Çeviklik makalemizin tamamı, RACI modelleri ve İK yapılanması danışmanlığı için web sitemizi ziyaret edin.
            </p>
            <div style="background:#111111; color:#FFFFFF; padding:22px 48px; font-family:{MONO}; font-size:22px; letter-spacing:2px;">
              hrsolutionx.com
            </div>
          </div>
          {footer}
        </div>
        """
    return base_shell(1080, 1350, css, body)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--post", default=None, help="Render single post ID (11, 12, 13, 07, 06)")
    parser.add_argument("--reels-only", action="store_true", help="Only rebuild Reel MP4s using existing scene PNGs")
    args = parser.parse_args()

    targets = {args.post} if args.post else {"11", "12", "13", "07", "06"}
    ffmpeg = get_ffmpeg()

    # Photo for #06
    photo_path = BG_DIR / "bg_travertine_light.png"
    if not photo_path.exists():
        photo_path = BG_DIR / "bg_room_angled.jpg"
    photo_uri = file_to_data_uri(photo_path)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()

        reel_specs = {
            "11": ("11_reel_stratejiyi-tasiyacak-lider", post11_html, 4, AUDIO_DIR / "aralik_1.mp3", [5.6, 6.0, 5.4, 4.6]),
            "12": ("12_reel_ust-duzey-secimde-gorunmeyen-kriterler", post12_html, 4, AUDIO_DIR / "aralik_2.mp3", [6.0, 5.6, 5.6, 5.8]),
            "13": ("13_reel_ik-sistemlerini-surdurulebilir-kilan-unsurlar", post13_html, 5, AUDIO_DIR / "aralik_3.mp3", [5.6, 4.8, 4.8, 4.8, 4.8]),
            "07": ("07_reel_nda-gizlilik-neden-kritik", post07_html, 4, AUDIO_DIR / "bg.mp3", [5.6, 5.6, 5.6, 5.6]),
        }

        for pid, (folder, fn, count, audio_file, durs) in reel_specs.items():
            if pid not in targets:
                continue
            post_dir = OUT_DIR / folder
            post_dir.mkdir(parents=True, exist_ok=True)
            if not args.reels_only:
                # Cover PNG (static X for grid thumbnail)
                render_html(page, fn(0, True), 1080, 1920, post_dir / "01_reel_cover.png")

            with tempfile.TemporaryDirectory() as td:
                td_path = Path(td)
                video_frames = []
                # Frame 0 without static X so FFmpeg spinning X has zero ghosting
                v0 = td_path / "01_video.png"
                render_html(page, fn(0, False), 1080, 1920, v0)
                video_frames.append(v0)

                for i in range(1, count):
                    scene_path = post_dir / f"{i + 1:02d}_scene_{i}.png"
                    if not (args.reels_only and scene_path.exists()):
                        render_html(page, fn(i, False), 1080, 1920, scene_path)
                    video_frames.append(scene_path)

                build_reel_mp4(ffmpeg, video_frames, post_dir / "reel.mp4", audio_file, durs)
            print(f"[TR] Bespoke Reel #{pid} ready: {folder}")

        if "06" in targets and not args.reels_only:
            post_dir = OUT_DIR / "06_carousel_kurumsal-ceviklik-ik-rolu"
            post_dir.mkdir(parents=True, exist_ok=True)
            names = ["01_cover.png", "02_insight.png", "03_tip.png", "04_cta.png"]
            for i, name in enumerate(names):
                render_html(page, post06_slide_html(i, photo_uri), 1080, 1350, post_dir / name)
            print(f"[TR] Bespoke Carousel #06 ready: {post_dir.name}")

        browser.close()

    print("Done! All 5 bespoke monochrome archetypes rendered.")


if __name__ == "__main__":
    main()
