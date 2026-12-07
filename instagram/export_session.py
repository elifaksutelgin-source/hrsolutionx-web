#!/usr/bin/env python3
"""
Local private helper to export IG_SESSION JSON for GitHub Actions.
Never commit `instagram/private-connection/` to GitHub!

Supports:
  1) Browser `sessionid` cookie (RECOMMENDED — bypasses Instagram password_publickeys error & login challenges)
  2) Username + Password login

Usage:
  python3 /Users/cuneytelgin/Desktop/hrsolutionx/instagram/export_session.py
"""

import getpass
import json
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT_FILE = ROOT / "private-connection" / "session.json"


def save_session(client) -> str:
    actual = client.account_info().username
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    settings = client.get_settings()
    OUT_FILE.write_text(json.dumps(settings, separators=(",", ":")), encoding="utf-8")
    return actual


def main():
    from instagrapi import Client

    print("\nHRSolutionX Instagram Oturum Çıkarıcı")
    print("1) Tarayıcıdaki 'sessionid' çerezi ile bağlan (Önerilen — en sorunsuz)")
    print("2) Kullanıcı adı + şifre ile bağlan")
    mode = input("\nSeçiminiz [1]: ").strip() or "1"

    client = Client()
    client.delay_range = [1, 3]

    if mode == "1":
        print("\nTarayıcıda (instagram.com) açıkken:")
        print("  Sağ tık -> İncele (Inspect) -> Application -> Cookies -> https://www.instagram.com")
        print("  Listeden 'sessionid' satırının Value değerini kopyalayıp aşağıya yapıştırın.\n")
        raw_sid = getpass.getpass("sessionid (görünmez): ").strip()
        sessionid = urllib.parse.unquote(raw_sid)
        client.login_by_sessionid(sessionid)
    else:
        username = input("Instagram kullanıcı adı (@ olmadan): ").strip().lstrip("@")
        password = getpass.getpass("Instagram şifresi (görünmez): ").strip()

        def challenge_handler(u, choice):
            return input(f"Instagram doğrulama kodu ({choice}): ").strip()

        client.challenge_code_handler = challenge_handler
        client.login(username, password)

    actual = save_session(client)
    print(f"\nBAŞARILI! @{actual} oturumu kaydedildi:")
    print(f"  {OUT_FILE}")
    print("\nŞimdi bu komutu çalıştırarak JSON'u panoya kopyalayabilirsiniz:")
    print(f"  pbcopy < {OUT_FILE}")
    print("Sonra GitHub -> Settings -> Secrets -> Actions -> IG_SESSION olarak yapıştırın.")


if __name__ == "__main__":
    main()
