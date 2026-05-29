"""LinkedIn assistant (safe version with manual approval)."""

import os
import random
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, Page

from config import KEYWORDS, DAILY_LIMITS, DELAY_RANGE
from db import already_processed, mark_processed, count_today
from ai import generate_bid

PLATFORM = "linkedin"

SEARCH_URL = (
    "https://www.linkedin.com/search/results/content/"
    "?keywords={kw}&sortBy=%22date_posted%22"
)


def human_delay(a=1.0, b=3.0):
    time.sleep(random.uniform(a, b))


def process_post(page: Page, post, seen) -> bool:
    try:
        text = (post.inner_text() or "").strip()
        if len(text) < 40:
            return False

        post_id = str(hash(text[:200]))

        if post_id in seen:
            return False
        seen.add(post_id)

        if already_processed(post_id, PLATFORM):
            return False

        # open comment box
        comment_btn = post.locator('button[aria-label*="Comment"]').first
        if not comment_btn:
            return False

        comment_btn.scroll_into_view_if_needed()
        human_delay(1, 2)
        comment_btn.click()

        page.wait_for_timeout(2000)

        # AI generates comment
        comment = generate_bid(text[:1500])

        print("\n==============================")
        print("POST FOUND:")
        print(text[:300])
        print("\nAI COMMENT SUGGESTION:")
        print(comment)
        print("==============================\n")

        # MANUAL CONFIRMATION
        choice = input("Post this comment? (y/n): ").strip().lower()
        if choice != "y":
            print("[skipped]")
            return False

        box = page.locator('div[contenteditable="true"]').first
        box.wait_for(state="visible", timeout=15000)

        box.fill(comment)
        page.keyboard.press("Enter")

        mark_processed(post_id, PLATFORM, comment)

        print("[linkedin] comment posted manually approved")

        return True

    except Exception as e:
        print("[linkedin error]", e)
        return False


def run():
    if count_today(PLATFORM) >= DAILY_LIMITS[PLATFORM]:
        print("[linkedin] daily limit reached")
        return

    data_dir = Path(os.getenv("BROWSER_DATA_DIR", "browser_data")) / PLATFORM

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(data_dir),
            headless=False,
            viewport={"width": 1280, "height": 900},
        )

        page = ctx.new_page()

        for kw in random.sample(KEYWORDS, len(KEYWORDS)):

            if page.is_closed():
                break

            if count_today(PLATFORM) >= DAILY_LIMITS[PLATFORM]:
                break

            url = SEARCH_URL.format(kw=kw.replace(" ", "%20"))

            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_timeout(5000)

            seen = set()

            for _ in range(4):
                page.mouse.wheel(0, 3000)
                page.wait_for_timeout(3000)

                posts = page.locator('div.feed-shared-update-v2').all()

                for post in posts:
                    process_post(page, post, seen)

        ctx.close()


if __name__ == "__main__":
    run()