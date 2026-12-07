#!/usr/bin/env python3
"""
Local private helper to export IG_SESSION JSON for GitHub Actions.
Never commit `instagram/private-connection/` to GitHub!

Usage:
  pip install instagrapi==3.0.20
  python3 instagram/export_session.py
"""

import getpass
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT_FILE = ROOT / "private-connection" / "session.json"


def main():
    from instagrapi import Client

    username = input("Instagram kullanıcı adı (@ olmadan): ").strip().lstrip("@")
    password = getpass.getpass("Instagram şifresi (görünmez): ").strip()

    client = Client()

    def challenge_handler(u, choice):
        return input(f"Instagram doğrulama kodu ({choice}): ").strip()

    client.challenge_code_handler = challenge_handler
    client.login(username, password)

    actual = client.account_info().username
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    settings = client.get_settings()
    OUT_FILE.write_text(json.dumps(settings, separators=(",", ":")), encoding="utf-8")

    print(f"\nBAŞARILI! @{actual} oturumu kaydedildi: {OUT_FILE}")
    print("Bu dosyanın içindeki JSON metnini GitHub -> Settings -> Secrets -> Actions -> IG_SESSION olarak yapıştırın.")


if __name__ == "__main__":
    main()
