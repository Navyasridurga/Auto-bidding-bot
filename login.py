"""One-time manual login. Opens a real browser; you log in by hand;
cookies persist in browser_data/<platform> and are reused by the bots.

Usage:  python python/login.py linkedin
        python python/login.py x
"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

URLS = {
    "linkedin": "https://www.linkedin.com/login",
    "x": "https://x.com/login",
}


def main(platform: str) -> None:
    if platform not in URLS:
        sys.exit(f"Unknown platform: {platform}")
    data_dir = Path(os.getenv("BROWSER_DATA_DIR", "browser_data")) / platform
    data_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(data_dir),
            headless=False,
            viewport={"width": 1280, "height": 800},
        )
        page = ctx.new_page()
        page.goto(URLS[platform])
        print("Log in manually, then press Enter here to save the session...")
        input()
        try:
            ctx.close()
        except Exception:
            pass
        
        print(f"Session stored in {data_dir}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "linkedin")
