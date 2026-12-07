"""Read-only password-protected Render monitor panel for HRSolutionX Instagram automation."""
import json
import os
import secrets
from pathlib import Path
from flask import Flask, redirect, render_template_string, request, session, url_for

ROOT = Path(__file__).resolve().parent
POSTS_FILE = ROOT / "posts.json"
STATE_FILE = ROOT / "published.json"

app = Flask(__name__)
app.secret_key = os.getenv("PANEL_SESSION_SECRET") or secrets.token_hex(32)
PANEL_PASSWORD = os.getenv("PANEL_PASSWORD", "")

HTML = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HRSolutionX Instagram Panel</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, 'Inter', sans-serif; background:#0F1112; color:#F2F5F6; margin:0; padding:32px 20px; }
  .wrap { max-width:920px; margin:0 auto; }
  h1 { font-size:24px; margin:0 0 6px; }
  .sub { color:#70AFB5; font-size:14px; margin-bottom:28px; }
  .card { background:#171B1D; border:1px solid #262E31; border-radius:14px; padding:20px 24px; margin-bottom:18px; }
  table { width:100%; border-collapse:collapse; font-size:14px; }
  th, td { text-align:left; padding:10px 8px; border-bottom:1px solid #232A2D; }
  th { color:#70AFB5; font-weight:600; font-size:12px; letter-spacing:.08em; text-transform:uppercase; }
  .badge { display:inline-block; padding:3px 10px; border-radius:999px; font-size:11px; font-weight:700; }
  .done { background:#1B5B63; color:#fff; }
  .wait { background:#272F32; color:#9FB2B6; }
  input { padding:10px 14px; border-radius:8px; border:1px solid #303A3E; background:#0F1112; color:#fff; width:260px; }
  button { padding:10px 20px; border-radius:8px; border:none; background:#1B5B63; color:#fff; font-weight:600; cursor:pointer; }
</style></head><body><div class="wrap">
  <h1>HRSolutionX Instagram Otomasyon Paneli</h1>
  <div class="sub">GitHub Actions (instagrapi) · Salt-okunur durum ekranı</div>
  {% if not authed %}
    <div class="card">
      <form method="post" action="/login">
        <p style="margin-top:0;">Panele erişmek için <code>PANEL_PASSWORD</code> şifresini girin:</p>
        <input type="password" name="password" placeholder="Panel şifresi" required>
        <button type="submit">Giriş</button>
      </form>
    </div>
  {% else %}
    <div class="card">
      <strong>Toplam Gönderi:</strong> {{ posts|length }} &nbsp;|&nbsp;
      <strong>Yayınlanan (TR):</strong> {{ done_tr|length }} &nbsp;|&nbsp;
      <strong>Yayınlanan (EN):</strong> {{ done_en|length }}
    </div>
    <div class="card">
      <table>
        <thead><tr><th>#</th><th>Format</th><th>Başlık (TR)</th><th>TR Durum</th><th>EN Durum</th></tr></thead>
        <tbody>
        {% for p in posts %}
          <tr>
            <td>{{ p.id }}</td>
            <td>{{ p.format|upper }}</td>
            <td>{{ p.tr.title }}</td>
            <td><span class="badge {{ 'done' if p.id in done_tr else 'wait' }}">{{ 'YAYINLANDI' if p.id in done_tr else 'SIRADA' }}</span></td>
            <td><span class="badge {{ 'done' if p.id in done_en else 'wait' }}">{{ 'YAYINLANDI' if p.id in done_en else 'SIRADA' }}</span></td>
          </tr>
        {% endfor %}
        </tbody>
      </table>
    </div>
  {% endif %}
</div></body></html>"""


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/login")
def login():
    if PANEL_PASSWORD and request.form.get("password") == PANEL_PASSWORD:
        session["authed"] = True
    return redirect(url_for("index"))


@app.get("/")
def index():
    authed = (not PANEL_PASSWORD) or bool(session.get("authed"))
    posts = json.loads(POSTS_FILE.read_text(encoding="utf-8"))["posts"] if POSTS_FILE.exists() else []
    state = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {"published": []}
    done_tr = {x["id"] for x in state["published"] if x.get("lang") == "tr"}
    done_en = {x["id"] for x in state["published"] if x.get("lang") == "en"}
    return render_template_string(HTML, authed=authed, posts=posts, done_tr=done_tr, done_en=done_en)
